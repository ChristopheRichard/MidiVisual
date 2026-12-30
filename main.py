import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import mido
import pygame
import math
import sys
import webbrowser
from pathlib import Path
from queue import Empty, SimpleQueue
from time import perf_counter
from config import PARAMS
from palette import PALETTES
from pulse import PulseTracker
from render_shaders import ShadersRenderer
from menu_application import MenuApplication, normaliser_evenement_souris
from localization import tr
from midi_cleanup import fermer_ports_midi
from midi_file_player import MidiFileDialogError, MidiFilePlayer, choisir_fichier_midi
from startup_errors import afficher_erreur_demarrage
from ui_reglages import PanneauReglages
from visualisation import (
    calculer_amortissement_relache,
    calculer_energie_apres_temps,
    calculer_facteur_croissance,
    calculer_position_orbitale,
    calculer_rayon_octave,
    calculer_volume_global,
    creer_note_redeclenchee,
    reactiver_note_redeclenchee,
)

NOTE_REDECLENCHEMENT_DELAI_MAX = 1.0


def chemin_ressource(nom):
    dossier_base = Path(
        getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    )
    return dossier_base / nom


# --- 1. CONNEXION AU CLAVIER MIDI (Entrée physique + Relais vers Pianoteq) ---
if PARAMS["palette_active"] not in PALETTES:
    raise ValueError(f"Palette inconnue dans config.py : {PARAMS['palette_active']}")

language = PARAMS.get("language", "fr")
tr(language, "app_title")
midi_file_output = PARAMS.get("sortie_midi_fichier", "none")
if midi_file_output not in ("none", "PianoteqIn"):
    raise ValueError(f"Sortie MIDI fichier inconnue : {midi_file_output}")
PARAMS["sortie_midi_fichier"] = midi_file_output
midi_output_unavailable_at_start = False

in_ports = mido.get_input_names()
print("Ports d'entrée disponibles :", in_ports)

if not in_ports:
    message = tr(language, "no_midi_input_startup")
    afficher_erreur_demarrage(message, tr(language, "app_title"))
    raise SystemExit(message)

if PARAMS["port_clavier"]:
    port_clavier = next((p for p in in_ports if PARAMS["port_clavier"].lower() in p.lower()), in_ports[0])
else:
    port_clavier = next(
        (p for p in in_ports if PARAMS["port_sortie_audio"] not in p and "MOTU" not in p),
        in_ports[0]
    )
PARAMS["port_clavier"] = port_clavier

out_ports = mido.get_output_names()
port_audio = next((p for p in out_ports if PARAMS["port_sortie_audio"] in p), None)
outport = mido.open_output(port_audio) if port_audio else None
if midi_file_output == "PianoteqIn" and outport is None:
    midi_output_unavailable_at_start = True
    midi_file_output = "none"
    PARAMS["sortie_midi_fichier"] = midi_file_output

print(f"Clavier lu : {port_clavier}  --->  Son envoyé vers : {port_audio}")

notes_state = {
    i: {
        "active": False,
        "sustain": False,
        "energie": 0.0,
        "velocite": 0.0,
        "age_visuel": 0.0,
        "instant_onset": None,
        "phase_mesure_onset": None,
    }
    for i in range(128)
}

pedales_state = {
    "sustain": False,   # CC 64
    "una_corda": False, # CC 67
}

pulse_tracker = PulseTracker(PARAMS["tempo_pulsation"])
pulse_onsets = SimpleQueue()
note_onset_events = SimpleQueue()
note_animation_events = SimpleQueue()
midi_activity = {"messages": 0, "notes_on": 0}


def midi_callback(msg, relay_audio=True):
    midi_activity["messages"] += 1

    # 1. Relais immédiat vers Pianoteq
    if relay_audio and outport:
        outport.send(msg)

    # 2. Écoute des pédales (CC 64 = Sustain, CC 67 = Una Corda)
    if msg.type == 'control_change':
        if msg.control == 64:
            if msg.value >= PARAMS["seuil_pedale_on"]:
                pedales_state["sustain"] = True
            elif msg.value <= PARAMS["seuil_pedale_off"]:
                pedales_state["sustain"] = False
                for note_data in notes_state.values():
                    note_data["sustain"] = False
        elif msg.control == 67:
            if msg.value >= PARAMS["seuil_pedale_on"]:
                pedales_state["una_corda"] = True
            elif msg.value <= PARAMS["seuil_pedale_off"]:
                pedales_state["una_corda"] = False

    # 3. Analyse des notes pour la visualisation
    elif msg.type == 'note_on' and msg.velocity > 0:
        midi_activity["notes_on"] += 1
        instant_onset = perf_counter()
        pulse_onsets.put(instant_onset)
        n = msg.note
        vel_norm = msg.velocity / 127.0

        animation_precedente = creer_note_redeclenchee(n, notes_state[n])
        if animation_precedente is not None:
            note_animation_events.put(
                {
                    "type": "retrigger",
                    "data": animation_precedente,
                    "instant": instant_onset,
                }
            )
        notes_state[n]["active"] = True
        notes_state[n]["sustain"] = False
        notes_state[n]["velocite"] = vel_norm
        notes_state[n]["energie"] = 1.0
        notes_state[n]["age_visuel"] = 0.0
        notes_state[n]["instant_onset"] = instant_onset
        notes_state[n]["phase_mesure_onset"] = None
        note_onset_events.put((n, vel_norm, instant_onset))

    elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
        notes_state[msg.note]["active"] = False
        notes_state[msg.note]["sustain"] = pedales_state["sustain"]
        donnees_relachement = notes_state[msg.note].copy()
        note_animation_events.put(
            {
                "type": "release",
                "note": msg.note,
                "instant": perf_counter(),
                "sustain": pedales_state["sustain"],
                "data": donnees_relachement,
            }
        )

inport = mido.open_input(port_clavier, callback=midi_callback)


# --- 2. INITIALISATION GRAPHIQUE ---
pygame.init()
renderer = ShadersRenderer(PARAMS["largeur"], PARAMS["hauteur"])
pygame.display.set_caption(tr(language, "app_title"))
pygame.display.set_icon(
    pygame.image.load(str(chemin_ressource(Path("assets") / "midivisual.ico")))
)
clock = pygame.time.Clock()
surface_ui = pygame.Surface((PARAMS["largeur"], PARAMS["hauteur"]), pygame.SRCALPHA)

# --- 3. BOUCLE DE RENDU ---
running = True

panneau_ui = PanneauReglages()
menu_ui = MenuApplication(
    PARAMS["largeur"],
    PARAMS["hauteur"],
    in_ports,
    port_clavier,
    language,
    midi_file_output,
)
midi_file_player = MidiFilePlayer()
pulse_font = pygame.font.SysFont("segoeui", 15, bold=True)
fullscreen_hint_font = pygame.font.SysFont("segoeui", 24, bold=True)
fullscreen_hint_until = 0
last_frame_time = perf_counter()
notes_evenements_visuels = []
notes_redeclenchees = []
relachements_en_attente = {}
if midi_output_unavailable_at_start:
    message = tr(language, "midi_output_unavailable")
    print(message)
    menu_ui.set_notice(message)

def traiter_messages_fichier(messages):
    relay_audio = PARAMS["sortie_midi_fichier"] == "PianoteqIn"
    for message in messages:
        midi_callback(message, relay_audio=relay_audio)


def reinitialiser_pedales_fichier():
    pedales_state["sustain"] = False
    pedales_state["una_corda"] = False
    for note_data in notes_state.values():
        note_data["sustain"] = False


def arreter_lecture_fichier():
    traiter_messages_fichier(midi_file_player.stop())
    reinitialiser_pedales_fichier()
    menu_ui.set_playing(False)


try:
    while running:
        frame_time = perf_counter()
        delta_time = min(0.1, max(0.0, frame_time - last_frame_time))
        last_frame_time = frame_time

        while True:
            try:
                pulse_tracker.note_on(pulse_onsets.get_nowait())
            except Empty:
                break
        while True:
            try:
                note, velocite, instant_onset = note_onset_events.get_nowait()
            except Empty:
                break
            notes_evenements_visuels.append(
                {
                    "note": note,
                    "velocite": velocite,
                    "instant_onset": instant_onset,
                    "age_visuel": 0.0,
                    "phase_mesure_onset": None,
                }
            )

        pulse_phase, pulse_value, pulse_bpm, pulse_auto = pulse_tracker.update(
            delta_time,
            frame_time,
            PARAMS["tempo_pulsation"],
        )
        phase_mesure = pulse_tracker.phase_mesure(PARAMS["temps_par_mesure"])
        while True:
            try:
                animation_event = note_animation_events.get_nowait()
            except Empty:
                break
            if animation_event["type"] == "retrigger":
                note = animation_event["data"]["note"]
                relachement = relachements_en_attente.pop(note, None)
                if relachement is not None:
                    delai = animation_event["instant"] - relachement["instant"]
                    reactiver_note_redeclenchee(
                        animation_event["data"],
                        relachement["data"],
                        delai,
                        NOTE_REDECLENCHEMENT_DELAI_MAX,
                    )
                notes_redeclenchees.append(animation_event["data"])
            else:
                relachements_en_attente[animation_event["note"]] = animation_event

        instant_courant = perf_counter()
        for note, relachement in list(relachements_en_attente.items()):
            if (
                instant_courant - relachement["instant"]
                > NOTE_REDECLENCHEMENT_DELAI_MAX
            ):
                del relachements_en_attente[note]

        if not pedales_state["sustain"]:
            for note_data in notes_redeclenchees:
                if not note_data["active"]:
                    note_data["sustain"] = False

        for note_data in notes_state.values():
            if (
                note_data["instant_onset"] is not None
                and note_data["phase_mesure_onset"] is None
            ):
                note_data["phase_mesure_onset"] = (
                    pulse_tracker.phase_mesure_depuis_onset(
                        phase_mesure,
                        frame_time - note_data["instant_onset"],
                        PARAMS["temps_par_mesure"],
                    )
                )
        for note_data in notes_redeclenchees:
            if note_data["phase_mesure_onset"] is None:
                note_data["phase_mesure_onset"] = (
                    pulse_tracker.phase_mesure_depuis_onset(
                        phase_mesure,
                        frame_time - note_data["instant_onset"],
                        PARAMS["temps_par_mesure"],
                    )
                )
        for evenement in notes_evenements_visuels:
            if evenement["phase_mesure_onset"] is None:
                evenement["phase_mesure_onset"] = (
                    pulse_tracker.phase_mesure_depuis_onset(
                        phase_mesure,
                        frame_time - evenement["instant_onset"],
                        PARAMS["temps_par_mesure"],
                    )
                )
        motion_amount = max(0.0, min(1.0, PARAMS["intensite_pulsation"]))
        pulse_angle = math.sin(pulse_phase * 2.0 * math.pi) * 0.035 * motion_amount
        pulse_zoom = 1.0 + 0.055 * motion_amount * pulse_value
        pulse_sway_x = math.sin(pulse_phase * 2.0 * math.pi) * 18.0 * motion_amount
        pulse_sway_y = math.cos(pulse_phase * 2.0 * math.pi) * 12.0 * motion_amount

        for raw_event in pygame.event.get():
            event = normaliser_evenement_souris(
                raw_event,
                (PARAMS["largeur"], PARAMS["hauteur"]),
                pygame.display.get_window_size(),
            )
            if event.type == pygame.QUIT:
                running = False
                continue

            if renderer.fullscreen:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    try:
                        renderer.toggle_fullscreen()
                    except pygame.error as exc:
                        message = f"{tr(language, 'fullscreen_failed')}: {exc}"
                        print(message)
                        menu_ui.set_notice(message)
                    else:
                        menu_ui.set_fullscreen(renderer.fullscreen)
                        fullscreen_hint_until = 0
                continue

            menu_consumed, menu_action = menu_ui.gerer_evenement(event)
            if menu_consumed:
                panneau_ui.palette_dropdown_open = False

            if menu_action:
                action, value = menu_action
                if action == "quit":
                    running = False
                    break
                elif action == "fullscreen":
                    try:
                        renderer.toggle_fullscreen()
                    except pygame.error as exc:
                        message = f"{tr(language, 'fullscreen_failed')}: {exc}"
                        print(message)
                        menu_ui.set_notice(message)
                    else:
                        menu_ui.set_fullscreen(renderer.fullscreen)
                        fullscreen_hint_until = (
                            pygame.time.get_ticks() + 5000
                            if renderer.fullscreen
                            else 0
                        )
                elif action == "open_url":
                    try:
                        opened = webbrowser.open(value)
                    except (webbrowser.Error, OSError) as exc:
                        message = f"{tr(language, 'about_link_failed')}: {exc}"
                        print(message)
                        menu_ui.set_notice(message)
                    else:
                        if not opened:
                            message = tr(language, "about_link_failed")
                            print(message)
                            menu_ui.set_notice(message)
                elif action == "language":
                    language = value
                    PARAMS["language"] = language
                    pygame.display.set_caption(tr(language, "app_title"))
                    menu_ui.set_notice(tr(language, "settings_changed"))
                elif action == "resolution":
                    if value == (renderer.width, renderer.height):
                        panneau_ui.resolution_a_sauvegarder = None
                        menu_ui.set_notice(tr(language, "resolution_already_active"))
                    else:
                        panneau_ui.resolution_a_sauvegarder = value
                        menu_ui.set_notice(tr(language, "resolution_restart_required"))
                elif action == "midi_output":
                    if value not in ("none", "PianoteqIn"):
                        raise ValueError(f"Sortie MIDI fichier inconnue : {value}")
                    if value == "PianoteqIn" and outport is None:
                        menu_ui.set_notice(tr(language, "midi_output_unavailable"))
                    elif value != PARAMS["sortie_midi_fichier"]:
                        arreter_lecture_fichier()
                        PARAMS["sortie_midi_fichier"] = value
                        menu_ui.set_midi_file_output(value)
                        menu_ui.set_notice(tr(language, "settings_changed"))
                elif action == "import_midi":
                    arreter_lecture_fichier()
                    try:
                        file_path = choisir_fichier_midi(
                            tr(language, "open_midi_dialog")
                        )
                    except MidiFileDialogError as exc:
                        message = f"{tr(language, 'midi_dialog_error')}: {exc}"
                        print(message)
                        menu_ui.set_notice(message)
                    else:
                        if file_path:
                            try:
                                midi_file_player.load(file_path)
                            except (OSError, EOFError, ValueError, TypeError) as exc:
                                message = f"{tr(language, 'midi_file_error')}: {exc}"
                                print(message)
                                menu_ui.set_notice(message)
                            else:
                                menu_ui.set_midi_file(file_path)
                                menu_ui.set_notice(
                                    f"{tr(language, 'midi_file_loaded')}: "
                                    f"{menu_ui.midi_file_name}"
                                )
                elif action == "midi_play":
                    if midi_file_player.start(perf_counter()):
                        pulse_tracker.reset(PARAMS["tempo_pulsation"])
                        menu_ui.set_playing(True)
                    else:
                        menu_ui.set_notice(tr(language, "midi_file_empty"))
                elif action == "midi_stop":
                    arreter_lecture_fichier()
                elif action == "midi_port" and value != port_clavier:
                    try:
                        nouvel_inport = mido.open_input(value, callback=midi_callback)
                    except OSError as exc:
                        message = f"{tr(language, 'midi_open_failed')} {value}: {exc}"
                        print(message)
                        menu_ui.set_notice(message)
                    else:
                        ancien_inport = inport
                        inport = nouvel_inport
                        port_clavier = value
                        PARAMS["port_clavier"] = value
                        menu_ui.set_selected_port(value)
                        ancien_inport.close()
                        for note_data in notes_state.values():
                            note_data["active"] = False
                            note_data["sustain"] = False
                        for note_data in notes_redeclenchees:
                            note_data["active"] = False
                            note_data["sustain"] = False
                        pedales_state["sustain"] = False
                        pedales_state["una_corda"] = False
                        menu_ui.set_notice(tr(language, "settings_changed"))

            if not menu_consumed:
                panneau_ui.gerer_evenement(event)

        playback_messages, playback_finished = midi_file_player.poll(perf_counter())
        traiter_messages_fichier(playback_messages)
        if playback_finished:
            reinitialiser_pedales_fichier()
            menu_ui.set_playing(False)

        if not running:
            break

        una_corda_actif = pedales_state["una_corda"]
        duree_mesure = pulse_tracker.period * max(
            1,
            min(8, int(PARAMS["temps_par_mesure"])),
        )
        notes_evenements_visuels = [
            evenement
            for evenement in notes_evenements_visuels
            if frame_time - evenement["instant_onset"] < duree_mesure
        ]
        marqueurs_rythme = []
        for evenement in notes_evenements_visuels:
            evenement["age_visuel"] += delta_time * (
                PARAMS["sourdine_vitesse"] if una_corda_actif else 1.0
            )
            x_marqueur, y_marqueur = calculer_position_orbitale(
                evenement["note"],
                evenement["age_visuel"],
                PARAMS["note_min"],
                PARAMS["note_max"],
                PARAMS["largeur"],
                PARAMS["hauteur"],
                0.0,
                PARAMS["tempo_pulsation"],
                PARAMS["marge_x"],
                phase_mesure=evenement["phase_mesure_onset"],
            )
            centre_x = PARAMS["largeur"] / 2
            centre_y = PARAMS["hauteur"] / 2
            dx = x_marqueur - centre_x
            dy = y_marqueur - centre_y
            x_marqueur = (
                centre_x + dx * pulse_zoom - dy * pulse_angle + pulse_sway_x
            )
            y_marqueur = (
                centre_y + dx * pulse_angle + dy * pulse_zoom + pulse_sway_y
            )
            ratio_duree = max(
                0.0,
                1.0
                - (frame_time - evenement["instant_onset"]) / duree_mesure,
            )
            r_marqueur, g_marqueur, b_marqueur = PALETTES[PARAMS["palette_active"]][
                evenement["note"] % 12
            ]
            marqueurs_rythme.append(
                (
                    x_marqueur,
                    y_marqueur,
                    (r_marqueur, g_marqueur, b_marqueur),
                    evenement["velocite"]
                    * ratio_duree
                    * 0.7
                    * PARAMS["brillance_noyau_rythmique"],
                )
            )

        # D'abord les notes relâchées, puis les notes tenues (ou maintenues au sustain) au premier plan
        notes_a_dessiner = [
            (note, notes_state[note]) for note in range(128)
        ]
        notes_a_dessiner.extend(
            (note_data["note"], note_data) for note_data in notes_redeclenchees
        )
        notes_a_dessiner.sort(
            key=lambda item: (
                item[1]["active"] or item[1]["sustain"],
                item[0],
            )
        )
        notes_rendu = []

        for note, data in notes_a_dessiner:
            if not data["active"] and data["energie"] == 0.0:
                continue

            # 1. Enveloppe avec prise en compte de la pédale Sustain (CC 64)
            if data["active"]:
                amortissement = PARAMS["amortissement_tenu"]
            elif data["sustain"]:
                amortissement = PARAMS["amortissement_sustain"]
            else:
                amortissement = calculer_amortissement_relache(
                    PARAMS["amortissement_relache"],
                    PARAMS["reverberation"],
                    note,
                    PARAMS["note_min"],
                    PARAMS["note_max"],
                )
            data["energie"] = calculer_energie_apres_temps(
                data["energie"],
                amortissement,
                delta_time,
                PARAMS["fps"],
            )

            if data["energie"] > PARAMS["seuil_energie_visible"]:
                facteur_vitesse = PARAMS["sourdine_vitesse"] if una_corda_actif else 1.0
                data["age_visuel"] += delta_time * facteur_vitesse
                x_orbite, y_orbite = calculer_position_orbitale(
                    note,
                    data["age_visuel"],
                    PARAMS["note_min"],
                    PARAMS["note_max"],
                    PARAMS["largeur"],
                    PARAMS["hauteur"],
                    0.0,
                    PARAMS["tempo_pulsation"],
                    PARAMS["marge_x"],
                    phase_mesure=data["phase_mesure_onset"],
                )
                centre_x = PARAMS["largeur"] / 2
                centre_y = PARAMS["hauteur"] / 2
                dx = x_orbite - centre_x
                dy = y_orbite - centre_y
                x_rendu = centre_x + dx * pulse_zoom - dy * pulse_angle + pulse_sway_x
                y_rendu = centre_y + dx * pulse_angle + dy * pulse_zoom + pulse_sway_y

                rayon_octave = calculer_rayon_octave(
                    note,
                    PARAMS["note_min"],
                    PARAMS["note_max"],
                    PARAMS["rapport_taille_graves_aigus"],
                )
                facteur_fin = PARAMS["ratio_taille_min_fin"] + (1.0 - PARAMS["ratio_taille_min_fin"]) * data["energie"]
                facteur_profondeur = min(1.8, 1.0 + data["age_visuel"] * 0.08)
                facteur_croissance = calculer_facteur_croissance(data["age_visuel"])
                rayon = max(
                    5,
                    int(
                        rayon_octave
                        * facteur_fin
                        * facteur_profondeur
                        * facteur_croissance
                    ),
                )

                r_base, g_base, b_base = PALETTES[PARAMS["palette_active"]][note % 12]
                vel_courbe = data["velocite"] ** PARAMS["exposant_velocite"]
                b_min = PARAMS["brightness_min"]
                brightness = b_min + (1.0 - b_min) * vel_courbe

                if una_corda_actif:
                    brightness *= PARAMS["sourdine_brightness"]

                # Couleur externe (riche et saturée)
                r = max(0, min(255, int(r_base * brightness)))
                g = max(0, min(255, int(g_base * brightness)))
                b = max(0, min(255, int(b_base * brightness)))

                # Cœur incandescent si vélocité > seuil_ff (110) et sans sourdine
                seuil_ff_norm = PARAMS["seuil_ff"] / 127.0
                if data["velocite"] > seuil_ff_norm and not una_corda_actif:
                    intensite_ff = (data["velocite"] - seuil_ff_norm) / (1.0 - seuil_ff_norm)
                    mix_blanc = intensite_ff * PARAMS["boost_blanc_ff"]
                    r_coeur = max(0, min(255, int(r + (255 - r) * mix_blanc)))
                    g_coeur = max(0, min(255, int(g + (255 - g) * mix_blanc)))
                    b_coeur = max(0, min(255, int(b + (255 - b) * mix_blanc)))
                else:
                    r_coeur, g_coeur, b_coeur = r, g, b

                facteur_transp = PARAMS["attenuation_grand_cercle"] if rayon > PARAMS["seuil_grand_cercle"] else 1.0
                alpha_base = int((PARAMS["alpha_base_min"] + PARAMS["alpha_base_max"] * vel_courbe) * data["energie"] * facteur_transp)
                if una_corda_actif:
                    alpha_base = int(alpha_base * PARAMS["sourdine_brightness"])
                alpha_base = int(alpha_base * (1.0 + 0.25 * motion_amount * pulse_value))

                notes_rendu.append(
                    (
                        x_rendu,
                        y_rendu,
                        rayon,
                        (r_coeur, g_coeur, b_coeur),
                        alpha_base / 100.0,
                    )
                )

        duree_trajectoire_max = (
            math.hypot(PARAMS["largeur"] / 2, PARAMS["hauteur"] / 2)
            / max(1.0, PARAMS["tempo_pulsation"])
        )
        notes_redeclenchees = [
            note_data
            for note_data in notes_redeclenchees
            if (
                note_data["energie"] > PARAMS["seuil_energie_visible"]
                and note_data["age_visuel"] < duree_trajectoire_max
            )
        ]
        volume_global = calculer_volume_global(
            notes_state,
            PARAMS["notes_reference_volume"],
            note_min=PARAMS["note_min"],
            note_max=PARAMS["note_max"],
        )
        if volume_global == 0.0:
            notes_rendu.clear()
        bpm_mode = "AUTO" if pulse_auto else tr(language, "bpm_manual")
        renderer.begin_frame(
            volume_global,
            pulse_phase,
            PARAMS["amplification_volume_central"],
            PARAMS["visibilite_portail"],
            PARAMS["intensite_pulsation"],
        )
        for x_rendu, y_rendu, rayon, couleur, intensite in notes_rendu:
            renderer.draw_note(
                x_rendu,
                y_rendu,
                rayon,
                couleur,
                intensite,
                intensite_halo=PARAMS["intensite_halo_accords"],
            )
        for x_marqueur, y_marqueur, couleur, intensite in marqueurs_rythme:
            renderer.draw_note(
                x_marqueur,
                y_marqueur,
                4,
                couleur,
                intensite,
                intensite_halo=PARAMS["intensite_halo_accords"],
            )

        surface_ui.fill((0, 0, 0, 0))
        if renderer.fullscreen:
            if pygame.time.get_ticks() < fullscreen_hint_until:
                hint = fullscreen_hint_font.render(
                    tr(language, "fullscreen_escape_hint"),
                    True,
                    (245, 245, 255),
                )
                hint_rect = hint.get_rect(
                    center=(PARAMS["largeur"] // 2, PARAMS["hauteur"] - 56)
                )
                background_rect = hint_rect.inflate(36, 20)
                pygame.draw.rect(
                    surface_ui,
                    (24, 24, 36, 220),
                    background_rect,
                    border_radius=8,
                )
                surface_ui.blit(hint, hint_rect)
        else:
            if volume_global > 0.0 or panneau_ui.visible:
                panneau_ui.dessiner(surface_ui, pedales_state, language)
            if panneau_ui.visible:
                notes_actives = sum(
                    1 for data in notes_state.values()
                    if data["active"] or data["sustain"]
                )
                midi_label = pulse_font.render(
                    f"MIDI {midi_activity['messages']} | {tr(language, 'status_notes')} "
                    f"{notes_actives} | {tr(language, 'status_volume')} {volume_global:.2f}",
                    True,
                    (190, 210, 255),
                )
                bpm_status_label = pulse_font.render(
                    f"{tr(language, 'status_bpm')} {pulse_bpm:.0f} {bpm_mode}",
                    True,
                    (190, 210, 255),
                )
                status_line_height = pulse_font.get_linesize()
                status_y = PARAMS["hauteur"] - 2 * status_line_height - 4
                surface_ui.blit(midi_label, (12, status_y))
                surface_ui.blit(
                    bpm_status_label,
                    (12, status_y + status_line_height),
                )
            menu_ui.dessiner(surface_ui)
        renderer.draw_ui(surface_ui)
        renderer.present()

        clock.tick(PARAMS["fps"])

finally:
    renderer.close()
    pygame.quit()
    fermeture_expiree, erreurs_fermeture = fermer_ports_midi(inport, outport)
    if fermeture_expiree:
        print(tr(language, "midi_close_timeout"))
    for erreur in erreurs_fermeture:
        print(f"{tr(language, 'midi_close_failed')}: {erreur}")
