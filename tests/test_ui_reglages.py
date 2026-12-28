import unittest
from unittest.mock import patch

from config import PARAMS
from ui_reglages import PanneauReglages, SLIDERS_CONFIG


class RhythmCoreBrightnessSliderTests(unittest.TestCase):
    def test_slider_covers_invisible_to_current_brightness(self):
        slider = next(
            item for item in SLIDERS_CONFIG
            if item[0] == "brillance_noyau_rythmique"
        )
        self.assertEqual(slider[2:4], (0.0, 1.0))

        panel = object.__new__(PanneauReglages)
        panel.largeur = 315
        with patch.dict(PARAMS):
            panel._mettre_a_jour_valeur(20, slider[0], *slider[2:])
            self.assertEqual(PARAMS["brillance_noyau_rythmique"], 0.0)

            panel._mettre_a_jour_valeur(295, slider[0], *slider[2:])
            self.assertEqual(PARAMS["brillance_noyau_rythmique"], 1.0)

    def test_chord_halo_slider_covers_off_to_slightly_above_current(self):
        slider = next(
            item for item in SLIDERS_CONFIG
            if item[0] == "intensite_halo_accords"
        )
        self.assertEqual(slider[2:4], (0.0, 1.0))

        panel = object.__new__(PanneauReglages)
        panel.largeur = 315
        with patch.dict(PARAMS):
            panel._mettre_a_jour_valeur(20, slider[0], *slider[2:])
            self.assertEqual(PARAMS["intensite_halo_accords"], 0.0)

            panel._mettre_a_jour_valeur(295, slider[0], *slider[2:])
            self.assertEqual(PARAMS["intensite_halo_accords"], 1.0)


if __name__ == "__main__":
    unittest.main()
