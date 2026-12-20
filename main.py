import mido
import pygame
import random
import math
from queue import Empty, SimpleQueue
from time import perf_counter
from config import PARAMS
from palette import PALETTES
from pulse import PulseTracker
from ui_reglages import PanneauReglages


# --- 1. CONNEXION AU CLAVIER MIDI (Entrée physique + Relais vers Pianoteq) ---
if PARAMS["palette_active"] not in PALETTES:
    raise ValueError(f"Palette inconnue dans config.py : {PARAMS['palette_active']}")

in_ports = mido.get_input_names()
print("Ports d'entrée disponibles :", in_ports)

if not in_ports:
    raise SystemExit("Aucun port MIDI d'entrée disponible. Connectez le clavier puis relancez l'application.")

if PARAMS["port_clavier"]:
    port_clavier = next((p for p in in_ports if PARAMS["port_clavier"].lower() in p.lower()), in_ports[0])
else:
    port_clavier = next(
        (p for p in in_ports if PARAMS["port_sortie_audio"] not in p and "MOTU" not in p),
        in_ports[0]
    )

out_ports = mido.get_output_names()
port_audio = next((p for p in out_ports if PARAMS["port_sortie_audio"] in p), None)
outport = mido.open_output(port_audio) if port_audio else None

print(f"Clavier lu : {port_clavier}  --->  Son envoyé vers : {port_audio}")

notes_state = {
    i: {"active": False, "sustain": False, "energie": 0.0, "velocite": 0.0, "x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0}
    for i in range(128)
}

pedales_state = {
    "sustain": False,   # CC 64
    "una_corda": False, # CC 67
}

pulse_tracker = PulseTracker(PARAMS["tempo_pulsation"])
pulse_onsets = SimpleQueue()


def midi_callback(msg):
    # 1. Relais immédiat vers Pianoteq
    if outport:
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

    # 3. Analyse des notes pour Pygame
    elif msg.type == 'note_on' and msg.velocity > 0:
        pulse_onsets.put(perf_counter())
        n = msg.note
        vel_norm = msg.velocity / 127.0
        plage_notes = max(1, PARAMS["note_max"] - PARAMS["note_min"])
        ratio_x = max(0.0, min(1.0, (n - PARAMS["note_min"]) / plage_notes))

        largeur = PARAMS["largeur"]
        hauteur = PARAMS["hauteur"]
        marge = PARAMS["marge_x"]
        disp_y = PARAMS["dispersion_y"]

        notes_state[n]["active"] = True
        notes_state[n]["sustain"] = False
        notes_state[n]["velocite"] = vel_norm
        notes_state[n]["energie"] = 1.0
        notes_state[n]["x"] = marge + ratio_x * (largeur - 2 * marge)
        notes_state[n]["y"] = hauteur * PARAMS["position_y_base"] + random.uniform(-disp_y, disp_y)
        notes_state[n]["vx"] = random.uniform(-PARAMS["vitesse_x_max"], PARAMS["vitesse_x_max"])
        notes_state[n]["vy"] = random.uniform(PARAMS["vitesse_y_min"], PARAMS["vitesse_y_max"])

    elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
        notes_state[msg.note]["active"] = False
        notes_state[msg.note]["sustain"] = pedales_state["sustain"]

inport = mido.open_input(port_clavier, callback=midi_callback)


# --- 2. INITIALISATION GRAPHIQUE ---
pygame.init()
screen = pygame.display.set_mode((PARAMS["largeur"], PARAMS["hauteur"]))
pygame.display.set_caption("Visualiseur MIDI - Scriabine")
clock = pygame.time.Clock()

voile_fondu = pygame.Surface((PARAMS["largeur"], PARAMS["hauteur"]))
voile_fondu.fill(PARAMS["couleur_fond"])

rayon_surface_max = max(5, int(PARAMS["rayon_min_aigu"] + PARAMS["rayon_max_grave"]))
surf_note = pygame.Surface((rayon_surface_max * 2, rayon_surface_max * 2), pygame.SRCALPHA)

# --- 3. BOUCLE DE RENDU ---
running = True
temps = 0.0

panneau_ui = PanneauReglages()
pulse_font = pygame.font.SysFont("segoeui", 15, bold=True)
last_frame_time = perf_counter()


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

        pulse_phase, pulse_value, pulse_bpm, pulse_auto = pulse_tracker.update(
            delta_time,
            frame_time,
            PARAMS["tempo_pulsation"],
        )
        motion_amount = max(0.0, min(1.0, PARAMS["intensite_pulsation"]))
        pulse_angle = math.sin(pulse_phase * 2.0 * math.pi) * 0.035 * motion_amount
        pulse_zoom = 1.0 + 0.055 * motion_amount * pulse_value
        pulse_sway_x = math.sin(pulse_phase * 2.0 * math.pi) * 18.0 * motion_amount
        pulse_sway_y = math.cos(pulse_phase * 2.0 * math.pi) * 12.0 * motion_amount

        temps += PARAMS["vitesse_temps"]
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            panneau_ui.gerer_evenement(event)

        voile_fondu.set_alpha(PARAMS["alpha_fondu"])
        screen.blit(voile_fondu, (0, 0))

        plage_notes = max(1, PARAMS["note_max"] - PARAMS["note_min"])
        sustain_actif = pedales_state["sustain"]
        una_corda_actif = pedales_state["una_corda"]
  

        # D'abord les notes relâchées, puis les notes tenues (ou maintenues au sustain) au premier plan
        notes_a_dessiner = sorted(
            range(128),
            key=lambda n: (notes_state[n]["active"] or notes_state[n]["sustain"], n)
        )

        for note in notes_a_dessiner:
            data = notes_state[note]

            # 1. Enveloppe avec prise en compte de la pédale Sustain (CC 64)
            if data["active"]:
                data["energie"] *= PARAMS["amortissement_tenu"]
            elif data["sustain"]:
                data["energie"] *= PARAMS["amortissement_sustain"]
            else:
                data["energie"] *= PARAMS["amortissement_relache"]

            if data["energie"] > PARAMS["seuil_energie_visible"]:
                facteur_vitesse = PARAMS["sourdine_vitesse"] if una_corda_actif else 1.0
                data["x"] += (data["vx"] + math.sin(temps + note) * PARAMS["amplitude_ondulation"]) * facteur_vitesse
                data["y"] += data["vy"] * facteur_vitesse
                centre_x = PARAMS["largeur"] / 2
                centre_y = PARAMS["hauteur"] / 2
                dx = data["x"] - centre_x
                dy = data["y"] - centre_y
                x_rendu = centre_x + dx * pulse_zoom - dy * pulse_angle + pulse_sway_x
                y_rendu = centre_y + dx * pulse_angle + dy * pulse_zoom + pulse_sway_y

                # Taille exponentielle selon l'octave
                ratio_grave = max(0.0, min(1.0, (PARAMS["note_max"] - note) / plage_notes))
                rayon_octave = PARAMS["rayon_min_aigu"] + (ratio_grave ** PARAMS["exposant_octave"]) * PARAMS["rayon_max_grave"]
                facteur_fin = PARAMS["ratio_taille_min_fin"] + (1.0 - PARAMS["ratio_taille_min_fin"]) * data["energie"]
                rayon = max(5, int(rayon_octave * facteur_fin))

                # 2. Courbe de vélocité nerveuse + Boost Fortissimo (vélocité > 110)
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

                taille = rayon * 2
                zone_note = pygame.Rect(
                    rayon_surface_max - rayon,
                    rayon_surface_max - rayon,
                    taille,
                    taille,
                )
                surf_note.set_clip(zone_note)
                surf_note.fill((0, 0, 0, 0), zone_note)

                facteur_transp = PARAMS["attenuation_grand_cercle"] if rayon > PARAMS["seuil_grand_cercle"] else 1.0
                alpha_base = int((PARAMS["alpha_base_min"] + PARAMS["alpha_base_max"] * vel_courbe) * data["energie"] * facteur_transp)
                if una_corda_actif:
                    alpha_base = int(alpha_base * PARAMS["sourdine_brightness"])
                alpha_base = int(alpha_base * (1.0 + 0.25 * motion_amount * pulse_value))

                                # Nombre de couches proportionnel au rayon (5 dans l'aigu -> 11 dans le grave)
                r_min_ref = PARAMS.get("rayon_min_aigu", 24)
                r_max_ref = PARAMS.get("rayon_max_grave", 230)
                ratio_rayon = max(0.0, min(1.0, (rayon - r_min_ref) / max(1, r_max_ref - r_min_ref)))

                c_min = PARAMS.get("nb_couches_min", 5)
                c_max = PARAMS.get("nb_couches_max", 11)
                nb_couches = int(round(c_min + ratio_rayon * (c_max - c_min)))


                # Dégradé multi-couches (nb_couches_halo) du bord doux vers le cœur incandescent
                if alpha_base > 0:
                    for i in range(nb_couches):
                        t = i / max(1, nb_couches - 1) if nb_couches > 1 else 1.0
                        rayon_couche = max(1, int(rayon * (1.0 - t * 0.82)))
                        alpha_couche = max(0, min(255, int(alpha_base * (0.35 + (t ** 1.6) * 1.9))))

                        rc = max(0, min(255, int(r + (r_coeur - r) * (t ** 2))))
                        gc = max(0, min(255, int(g + (g_coeur - g) * (t ** 2))))
                        bc = max(0, min(255, int(b + (b_coeur - b) * (t ** 2))))

                        if alpha_couche > 0:
                            pygame.draw.circle(
                                surf_note,
                                (rc, gc, bc, alpha_couche),
                                (rayon_surface_max, rayon_surface_max),
                                rayon_couche,
                            )

                    screen.blit(
                        surf_note,
                        (int(x_rendu - rayon), int(y_rendu - rayon)),
                        zone_note,
                    )
                surf_note.set_clip(None)

        panneau_ui.dessiner(screen, pedales_state)
        pulse_label = pulse_font.render(
            f"{pulse_bpm:.0f} BPM  {'AUTO' if pulse_auto else 'MANUEL'}",
            True,
            (190, 210, 255),
        )
        screen.blit(pulse_label, (PARAMS["largeur"] - pulse_label.get_width() - 14, 12))
        pygame.display.flip()

        clock.tick(PARAMS["fps"])

finally:
    if outport:
        outport.close()
    inport.close()
    pygame.quit()
