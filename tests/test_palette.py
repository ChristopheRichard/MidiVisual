import unittest
from unittest.mock import mock_open, patch

import pygame

from config import PARAMS
from palette import PALETTES
from ui_reglages import PanneauReglages, SLIDERS_CONFIG


class PaletteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    @classmethod
    def tearDownClass(cls):
        pygame.font.quit()

    def setUp(self):
        self.palette_originale = PARAMS["palette_active"]
        self.addCleanup(PARAMS.__setitem__, "palette_active", self.palette_originale)
        self.visibilite_portail_originale = PARAMS["visibilite_portail"]
        self.addCleanup(
            PARAMS.__setitem__,
            "visibilite_portail",
            self.visibilite_portail_originale,
        )

    def test_palettes_cover_all_pitch_classes_with_rgb_values(self):
        for palette in PALETTES.values():
            self.assertEqual(set(palette), set(range(12)))
            for couleur in palette.values():
                self.assertEqual(len(couleur), 3)
                self.assertTrue(all(0 <= canal <= 255 for canal in couleur))

    def test_tab_panel_can_select_and_draw_a_palette(self):
        panneau = PanneauReglages()
        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=panneau.palette_selector_rect.center,
            )
        )
        second_option = panneau.palette_option_rects[1]
        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=second_option.center,
            )
        )

        self.assertEqual(PARAMS["palette_active"], panneau.palette_names[1])
        self.assertLessEqual(
            panneau.y_bouton_save + 32,
            PARAMS["hauteur"],
        )
        panneau.dessiner(
            pygame.Surface((panneau.largeur, PARAMS["hauteur"])),
            {"sustain": False, "una_corda": False},
        )
        panneau.dessiner(
            pygame.Surface((panneau.largeur, PARAMS["hauteur"])),
            {"sustain": False, "una_corda": False},
            "en",
        )

    def test_portal_visibility_slider_updates_parameter_in_realtime(self):
        panneau = PanneauReglages()
        slider_index = next(
            index
            for index, (key, *_rest) in enumerate(SLIDERS_CONFIG)
            if key == "visibilite_portail"
        )
        slider_y = panneau.y_depart + slider_index * panneau.espacement_y

        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(panneau.largeur - 20, slider_y),
            )
        )

        self.assertEqual(PARAMS["visibilite_portail"], 0.5)
        self.assertLessEqual(
            panneau.y_bouton_save + 32,
            PARAMS["hauteur"],
        )

    def test_low_impact_controls_are_not_shown_in_settings_panel(self):
        slider_keys = {key for key, *_rest in SLIDERS_CONFIG}
        removed_keys = {
            "marge_x",
            "seuil_ff",
            "boost_blanc_ff",
            "amortissement_relache",
            "sourdine_brightness",
            "intensite_pulsation",
        }

        self.assertTrue(removed_keys.isdisjoint(slider_keys))

    def test_saving_settings_keeps_palette_choice_without_serializing_palettes(self):
        PARAMS["palette_active"] = "Contraste max"
        PARAMS["visibilite_portail"] = 0.37
        panneau = PanneauReglages()
        file_mock = mock_open()

        with patch("ui_reglages.Path.open", file_mock):
            panneau.sauvegarder_config()

        contenu = "".join(
            call.args[0]
            for call in file_mock().write.call_args_list
        )
        self.assertIn("'palette_active': 'Contraste max'", contenu)
        self.assertIn("'visibilite_portail': 0.37", contenu)
        self.assertNotIn("PALETTE_SCRIABINE", contenu)


if __name__ == "__main__":
    unittest.main()
