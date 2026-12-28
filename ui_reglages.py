# ui_reglages.py — Panneau de calibrage en direct (touche Tab pour afficher/masquer)
import json
import pprint
import pygame
import sys
from pathlib import Path
from config import PARAMS, chemin_config_utilisateur
from palette import PALETTES
from localization import tr

# Liste des curseurs disponibles : (clé_dans_PARAMS, label_affiché, min, max, est_entier)
SLIDERS_CONFIG = [
    ("notes_reference_volume", "slider_notes_for_max_volume", 1.0, 12.0, False),
    ("visibilite_portail", "slider_portal_visibility", 0.0, 0.5, False),
    ("intensite_pulsation", "slider_pulse_intensity", 0.0, 1.0, False),
    ("brillance_noyau_rythmique", "slider_rhythm_core_brightness", 0.0, 1.0, False),
    ("intensite_halo_accords", "slider_chord_halo", 0.0, 1.0, False),
    ("reverberation", "slider_reverberation", 0.0, 1.0, False),
    ("rapport_taille_graves_aigus", "slider_bass_treble_size_ratio", 1.05, 36.0, False),
    ("exposant_velocite", "slider_velocity_curve", 0.5, 3.0, False),
    ("alpha_base_min", "slider_soft_opacity", 2, 40, True),
    ("alpha_base_max", "slider_loud_opacity", 10, 120, True),
    ("tempo_pulsation", "slider_tempo_tunnel_speed", 40, 200, True),
    ("temps_par_mesure", "slider_beats_per_measure", 1, 8, True),
]


def normaliser_valeur_slider(valeur, minimum, maximum):
    return max(0.0, min(1.0, (valeur - minimum) / (maximum - minimum)))


class PanneauReglages:
    def __init__(self):
        self.visible = True
        self.largeur = 315
        self.slider_actif = None
        self.message_sauvegarde = 0
        self.resolution_a_sauvegarder = None
        self.font = pygame.font.SysFont("segoeui", 13)
        self.font_titre = pygame.font.SysFont("segoeui", 15, bold=True)

        # Espacement vertical généreux entre chaque slider
        self.y_depart = 120
        self.espacement_y = 42
        self.y_bouton_save = self.y_depart + len(SLIDERS_CONFIG) * self.espacement_y + 10
        self.palette_dropdown_open = False
        self.palette_names = tuple(PALETTES)
        self.palette_selector_rect = pygame.Rect(112, 84, self.largeur - 132, 24)
        self.palette_option_rects = [
            pygame.Rect(
                self.palette_selector_rect.x,
                self.palette_selector_rect.bottom + idx * 24,
                self.palette_selector_rect.width,
                24,
            )
            for idx, _ in enumerate(self.palette_names)
        ]

    def gerer_evenement(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.visible = not self.visible
                self.palette_dropdown_open = False
                return True
            elif event.key == pygame.K_ESCAPE and self.palette_dropdown_open:
                self.palette_dropdown_open = False
                return True
            elif event.key == pygame.K_s and self.visible:
                self.sauvegarder_config()
                return True

        if not self.visible:
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.palette_selector_rect.collidepoint(mx, my):
                self.palette_dropdown_open = not self.palette_dropdown_open
                return True
            if self.palette_dropdown_open:
                for idx, rect in enumerate(self.palette_option_rects):
                    if rect.collidepoint(mx, my):
                        PARAMS["palette_active"] = self.palette_names[idx]
                        self.palette_dropdown_open = False
                        return True
                self.palette_dropdown_open = False

            if mx <= self.largeur:
                # Clic sur le bouton Sauvegarder
                if self.y_bouton_save <= my <= self.y_bouton_save + 32 and 20 <= mx <= self.largeur - 20:
                    self.sauvegarder_config()
                    return True
                # Vérifie quel slider est cliqué
                for idx, (cle, _, vmin, vmax, est_int) in enumerate(SLIDERS_CONFIG):
                    y_slider = self.y_depart + idx * self.espacement_y
                    if y_slider - 4 <= my <= y_slider + 30:
                        self.slider_actif = idx
                        self._mettre_a_jour_valeur(mx, cle, vmin, vmax, est_int)
                        return True

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.slider_actif = None

        elif event.type == pygame.MOUSEMOTION and self.slider_actif is not None:
            mx, _ = event.pos
            cle, _, vmin, vmax, est_int = SLIDERS_CONFIG[self.slider_actif]
            self._mettre_a_jour_valeur(mx, cle, vmin, vmax, est_int)
            return True

        return False

    def _mettre_a_jour_valeur(self, mx, cle, vmin, vmax, est_int):
        x_debut, x_fin = 20, self.largeur - 20
        ratio = max(0.0, min(1.0, (mx - x_debut) / (x_fin - x_debut)))
        val = vmin + ratio * (vmax - vmin)
        PARAMS[cle] = int(round(val)) if est_int else round(val, 3)

    def sauvegarder_config(self):
        params_a_sauvegarder = PARAMS.copy()
        if self.resolution_a_sauvegarder is not None:
            (
                params_a_sauvegarder["largeur"],
                params_a_sauvegarder["hauteur"],
            ) = self.resolution_a_sauvegarder
        if getattr(sys, "frozen", False):
            config_path = chemin_config_utilisateur()
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with config_path.open("w", encoding="utf-8") as f:
                json.dump(params_a_sauvegarder, f, ensure_ascii=False, indent=4)
                f.write("\n")
        else:
            config_path = Path(__file__).resolve().with_name("config.py")
            with config_path.open("w", encoding="utf-8") as f:
                f.write("# config.py — Généré/sauvegardé depuis le tableau de contrôle\n\n")
                f.write("import sys\n")
                f.write(
                    "from config_storage import "
                    "charger_config_utilisateur, chemin_config_utilisateur\n\n\n"
                )
                f.write("PARAMS = ")
                f.write(pprint.pformat(params_a_sauvegarder, indent=4, sort_dicts=False))
                f.write(
                    '\n\n\nif getattr(sys, "frozen", False):\n'
                    "    charger_config_utilisateur(PARAMS, chemin_config_utilisateur())\n"
                )
        self.message_sauvegarde = 120
        print(f"Paramètres sauvegardés dans {config_path} !")

    def dessiner(self, screen, pedales_state, language="fr"):
        if not self.visible:
            hint = self.font.render(tr(language, "hidden_settings_hint"), True, (130, 130, 150))
            screen.blit(hint, (12, 42))
            return

        panneau = pygame.Surface((self.largeur, PARAMS["hauteur"]), pygame.SRCALPHA)
        panneau.fill((18, 18, 28, 215))
        pygame.draw.line(panneau, (70, 70, 95, 255), (self.largeur - 1, 0), (self.largeur - 1, PARAMS["hauteur"]), 1)

        titre = self.font_titre.render(tr(language, "panel_title"), True, (235, 235, 245))
        panneau.blit(titre, (20, 42))

        c_una = (100, 190, 255) if pedales_state["una_corda"] else (90, 90, 110)
        c_sus = (80, 230, 130) if pedales_state["sustain"] else (90, 90, 110)
        panneau.blit(self.font.render(tr(language, "una_corda"), True, c_una), (20, 64))
        panneau.blit(self.font.render(tr(language, "sustain"), True, c_sus), (165, 64))

        pygame.draw.rect(panneau, (35, 35, 50), self.palette_selector_rect, border_radius=4)
        pygame.draw.rect(panneau, (90, 100, 130), self.palette_selector_rect, 1, border_radius=4)
        panneau.blit(self.font.render(tr(language, "palette"), True, (210, 210, 225)), (20, 88))
        palette_nom = PARAMS["palette_active"]
        if palette_nom not in PALETTES:
            raise ValueError(f"Palette inconnue dans config.py : {palette_nom}")
        panneau.blit(
            self.font.render(palette_nom + "  v", True, (235, 235, 245)),
            (self.palette_selector_rect.x + 8, self.palette_selector_rect.y + 5),
        )

        # Dessin de chaque slider avec espacement net
        x_debut, x_fin = 20, self.largeur - 20
        largeur_barre = x_fin - x_debut

        for idx, (cle, label, vmin, vmax, est_int) in enumerate(SLIDERS_CONFIG):
            y = self.y_depart + idx * self.espacement_y
            val = PARAMS.get(cle, vmin)
            ratio = normaliser_valeur_slider(val, vmin, vmax)

            texte_val = (
                str(val)
                if cle in ("tempo_pulsation", "temps_par_mesure")
                else f"{ratio:.2f}"
            )
            lbl = self.font.render(f"{tr(language, label)} : {texte_val}", True, (210, 210, 225))
            panneau.blit(lbl, (x_debut, y))

            # Rail placé 22 px sous le texte (aucun chevauchement avec le cercle)
            y_rail = y + 22
            pygame.draw.line(panneau, (65, 65, 85), (x_debut, y_rail), (x_fin, y_rail), 3)
            x_curseur = int(x_debut + ratio * largeur_barre)
            pygame.draw.line(panneau, (110, 175, 255), (x_debut, y_rail), (x_curseur, y_rail), 3)
            pygame.draw.circle(panneau, (240, 240, 255), (x_curseur, y_rail), 6)

        # Bouton Sauvegarder
        rect_btn = pygame.Rect(20, self.y_bouton_save, self.largeur - 40, 30)
        pygame.draw.rect(panneau, (45, 95, 155), rect_btn, border_radius=5)
        txt_btn = (
            tr(language, "saved_button")
            if self.message_sauvegarde > 0
            else tr(language, "save_button")
        )
        if self.message_sauvegarde > 0:
            self.message_sauvegarde -= 1
        lbl_btn = self.font_titre.render(txt_btn, True, (255, 255, 255))
        panneau.blit(lbl_btn, (rect_btn.centerx - lbl_btn.get_width() // 2, rect_btn.y + 5))

        if self.palette_dropdown_open:
            for name, rect in zip(self.palette_names, self.palette_option_rects):
                pygame.draw.rect(panneau, (35, 35, 50), rect)
                pygame.draw.rect(panneau, (90, 100, 130), rect, 1)
                text = self.font.render(name, True, (235, 235, 245))
                panneau.blit(text, (rect.x + 8, rect.y + 5))

        screen.blit(panneau, (0, 0))
