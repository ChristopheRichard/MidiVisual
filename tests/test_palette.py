import json
import os
import tempfile
import unittest
from unittest.mock import mock_open, patch
from pathlib import Path

import pygame

from config import PARAMS
from palette import PALETTES
from ui_reglages import (
    PanneauReglages,
    SLIDERS_CONFIG,
    normaliser_valeur_slider,
)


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
        self.rapport_taille_original = PARAMS["rapport_taille_graves_aigus"]
        self.addCleanup(
            PARAMS.__setitem__,
            "rapport_taille_graves_aigus",
            self.rapport_taille_original,
        )
        self.intensite_pulsation_originale = PARAMS["intensite_pulsation"]
        self.addCleanup(
            PARAMS.__setitem__,
            "intensite_pulsation",
            self.intensite_pulsation_originale,
        )
        self.reverberation_originale = PARAMS["reverberation"]
        self.addCleanup(
            PARAMS.__setitem__,
            "reverberation",
            self.reverberation_originale,
        )
        self.tempo_pulsation_original = PARAMS["tempo_pulsation"]
        self.addCleanup(
            PARAMS.__setitem__,
            "tempo_pulsation",
            self.tempo_pulsation_original,
        )
        self.temps_par_mesure_original = PARAMS["temps_par_mesure"]
        self.addCleanup(
            PARAMS.__setitem__,
            "temps_par_mesure",
            self.temps_par_mesure_original,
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
            "rayon_min_aigu",
            "rayon_max_grave",
        }

        self.assertTrue(removed_keys.isdisjoint(slider_keys))

    def test_bass_treble_size_ratio_has_a_single_slider(self):
        ratio_sliders = [
            (index, key)
            for index, (key, *_rest) in enumerate(SLIDERS_CONFIG)
            if key == "rapport_taille_graves_aigus"
        ]

        self.assertEqual(len(ratio_sliders), 1)
        slider_index, _ = ratio_sliders[0]
        panneau = PanneauReglages()
        slider_y = panneau.y_depart + slider_index * panneau.espacement_y

        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(20, slider_y),
            )
        )

        self.assertEqual(PARAMS["rapport_taille_graves_aigus"], 1.05)

        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(panneau.largeur - 20, slider_y),
            )
        )

        self.assertEqual(PARAMS["rapport_taille_graves_aigus"], 36.0)

    def test_slider_values_normalize_to_zero_one_range(self):
        self.assertEqual(normaliser_valeur_slider(1.0, 1.0, 12.0), 0.0)
        self.assertAlmostEqual(normaliser_valeur_slider(6.5, 1.0, 12.0), 0.5)
        self.assertEqual(normaliser_valeur_slider(12.0, 1.0, 12.0), 1.0)

    def test_pulse_intensity_and_tempo_can_be_adjusted(self):
        panneau = PanneauReglages()
        for key, expected_value in (
            ("intensite_pulsation", 1.0),
            ("reverberation", 1.0),
            ("tempo_pulsation", 200),
        ):
            slider_index = next(
                index
                for index, (slider_key, *_rest) in enumerate(SLIDERS_CONFIG)
                if slider_key == key
            )
            slider_y = panneau.y_depart + slider_index * panneau.espacement_y
            panneau.gerer_evenement(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=(panneau.largeur - 20, slider_y),
                )
            )

            self.assertEqual(PARAMS[key], expected_value)

    def test_beats_per_measure_slider_updates_parameter(self):
        slider_index = next(
            index
            for index, (key, *_rest) in enumerate(SLIDERS_CONFIG)
            if key == "temps_par_mesure"
        )
        panneau = PanneauReglages()
        slider_y = panneau.y_depart + slider_index * panneau.espacement_y

        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(20, slider_y),
            )
        )

        self.assertEqual(PARAMS["temps_par_mesure"], 1)
        panneau.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(panneau.largeur - 20, slider_y),
            )
        )

        self.assertEqual(PARAMS["temps_par_mesure"], 8)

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
        self.assertIn(
            "from config_storage import charger_config_utilisateur, "
            "chemin_config_utilisateur",
            contenu,
        )
        compile(contenu, "config.py", "exec")

    def test_saving_pending_resolution_does_not_apply_it_to_current_session(self):
        largeur_actuelle = PARAMS["largeur"]
        hauteur_actuelle = PARAMS["hauteur"]
        panneau = PanneauReglages()
        panneau.resolution_a_sauvegarder = (1408, 836)
        file_mock = mock_open()

        with patch("ui_reglages.Path.open", file_mock):
            panneau.sauvegarder_config()

        contenu = "".join(
            call.args[0]
            for call in file_mock().write.call_args_list
        )
        self.assertIn("'largeur': 1408", contenu)
        self.assertIn("'hauteur': 836", contenu)
        self.assertEqual(PARAMS["largeur"], largeur_actuelle)
        self.assertEqual(PARAMS["hauteur"], hauteur_actuelle)

    def test_frozen_settings_are_saved_to_user_appdata(self):
        largeur_actuelle = PARAMS["largeur"]
        hauteur_actuelle = PARAMS["hauteur"]
        panneau = PanneauReglages()
        panneau.resolution_a_sauvegarder = (1408, 836)

        with tempfile.TemporaryDirectory() as appdata:
            with (
                patch("ui_reglages.sys.frozen", True, create=True),
                patch.dict(os.environ, {"APPDATA": appdata}),
            ):
                panneau.sauvegarder_config()

            config_path = Path(appdata) / "MidiVisual" / "config.json"
            with config_path.open("r", encoding="utf-8") as fichier:
                params_enregistres = json.load(fichier)

        self.assertEqual(params_enregistres["largeur"], 1408)
        self.assertEqual(params_enregistres["hauteur"], 836)
        self.assertEqual(PARAMS["largeur"], largeur_actuelle)
        self.assertEqual(PARAMS["hauteur"], hauteur_actuelle)


if __name__ == "__main__":
    unittest.main()
