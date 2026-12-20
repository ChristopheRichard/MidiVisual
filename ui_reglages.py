# ui_reglages.py — Panneau de calibrage en direct (touche Tab pour afficher/masquer)
import pygame
import pprint
from config import PARAMS, PALETTE_SCRIABINE

# Liste des curseurs disponibles : (clé_dans_PARAMS, label_affiché, min, max, est_entier)
SLIDERS_CONFIG = [
    ("alpha_fondu",           "Traînée fond (alpha)",     5,    80,   True),
    ("marge_x",               "Recentrer largeur",       50,   520,  True),
    ("rayon_min_aigu",        "Taille min aigus",        8,    60,   True),
    ("rayon_max_grave",       "Taille max graves",       80,   420,  True),
    ("exposant_octave",       "Écart entre octaves",     0.8,  3.0,  False),
    ("exposant_velocite",     "Courbe vélocité",         0.5,  3.0,  False),
    ("seuil_ff",              "Seuil éclat FF",          80,   126,  True),
    ("boost_blanc_ff",        "Intensité blanc FF",      0.0,  1.0,  False),
    ("alpha_base_min",        "Opacité jeu doux",        2,    40,   True),
    ("alpha_base_max",        "Opacité jeu fort",        10,   120,  True),
    ("amortissement_relache", "Extinction sans pédale",  0.70, 0.98, False),
    ("sourdine_brightness",   "Atténuation Una Corda",   0.20, 1.00, False),
    ("nb_couches_max",        "Couches halo grave",      4,    16,   True),
]

class PanneauReglages:
    def __init__(self):
        self.visible = True
        self.largeur = 315
        self.slider_actif = None
        self.message_sauvegarde = 0
        self.font = pygame.font.SysFont("segoeui", 13)
        self.font_titre = pygame.font.SysFont("segoeui", 15, bold=True)

        # Espacement vertical généreux entre chaque slider
        self.y_depart = 64
        self.espacement_y = 44
        self.y_bouton_save = self.y_depart + len(SLIDERS_CONFIG) * self.espacement_y + 10

    def gerer_evenement(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.visible = not self.visible
                return True
            elif event.key == pygame.K_s and self.visible:
                self.sauvegarder_config()
                return True

        if not self.visible:
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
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
        with open("config.py", "w", encoding="utf-8") as f:
            f.write("# config.py — Généré/sauvegardé depuis le tableau de contrôle\n\n")
            f.write("PARAMS = ")
            f.write(pprint.pformat(PARAMS, indent=4, sort_dicts=False))
            f.write("\n\nPALETTE_SCRIABINE = ")
            f.write(pprint.pformat(PALETTE_SCRIABINE, indent=4, sort_dicts=False))
            f.write("\n")
        self.message_sauvegarde = 120
        print("Paramètres sauvegardés dans config.py !")

    def dessiner(self, screen, pedales_state):
        if not self.visible:
            hint = self.font.render("[Tab] Réglages", True, (130, 130, 150))
            screen.blit(hint, (12, 10))
            return

        panneau = pygame.Surface((self.largeur, PARAMS["hauteur"]), pygame.SRCALPHA)
        panneau.fill((18, 18, 28, 215))
        pygame.draw.line(panneau, (70, 70, 95, 255), (self.largeur - 1, 0), (self.largeur - 1, PARAMS["hauteur"]), 1)

        # Titre + ordre réel du pédalier (Una Corda à gauche, Sustain à droite)
        titre = self.font_titre.render("CALIBRAGE VISUEL  [Tab]", True, (235, 235, 245))
        panneau.blit(titre, (20, 12))

        c_una = (100, 190, 255) if pedales_state["una_corda"] else (90, 90, 110)
        c_sus = (80, 230, 130) if pedales_state["sustain"] else (90, 90, 110)
        panneau.blit(self.font.render("Una Corda (67)", True, c_una), (20, 34))
        panneau.blit(self.font.render("Sustain (64)", True, c_sus), (165, 34))

        # Dessin de chaque slider avec espacement net
        x_debut, x_fin = 20, self.largeur - 20
        largeur_barre = x_fin - x_debut

        for idx, (cle, label, vmin, vmax, est_int) in enumerate(SLIDERS_CONFIG):
            y = self.y_depart + idx * self.espacement_y
            val = PARAMS.get(cle, vmin)
            ratio = max(0.0, min(1.0, (val - vmin) / (vmax - vmin)))

            texte_val = f"{val}" if est_int else f"{val:.2f}"
            lbl = self.font.render(f"{label} : {texte_val}", True, (210, 210, 225))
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
        txt_btn = "Sauvegardé dans config.py !" if self.message_sauvegarde > 0 else "Sauvegarder [S]"
        if self.message_sauvegarde > 0:
            self.message_sauvegarde -= 1
        lbl_btn = self.font_titre.render(txt_btn, True, (255, 255, 255))
        panneau.blit(lbl_btn, (rect_btn.centerx - lbl_btn.get_width() // 2, rect_btn.y + 5))

        screen.blit(panneau, (0, 0))
