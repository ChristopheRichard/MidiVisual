import unittest

from visualisation import calculer_volume_global


class VolumeGlobalTests(unittest.TestCase):
    def test_silence_has_no_visual_volume(self):
        notes = {
            60: {"velocite": 0.0, "energie": 0.0},
            64: {"velocite": 0.8, "energie": 0.01},
        }

        self.assertEqual(calculer_volume_global(notes), 0.0)

    def test_volume_uses_note_velocity_and_active_energy(self):
        notes = {
            60: {"velocite": 1.0, "energie": 1.0},
            64: {"velocite": 0.5, "energie": 0.5},
        }

        self.assertAlmostEqual(calculer_volume_global(notes), 0.3125)

    def test_volume_is_capped_when_many_notes_are_active(self):
        notes = {
            note: {"velocite": 1.0, "energie": 1.0}
            for note in range(8)
        }

        self.assertEqual(calculer_volume_global(notes), 1.0)


if __name__ == "__main__":
    unittest.main()
