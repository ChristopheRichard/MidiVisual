import math
import unittest

from visualisation import (
    calculer_energie_apres_temps,
    calculer_facteur_croissance,
    calculer_position_orbitale,
    calculer_volume_global,
)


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


class PositionOrbitaleTests(unittest.TestCase):
    def test_pitch_sets_position_around_center(self):
        top = calculer_position_orbitale(24, 0, 24, 95, 200, 200, 20, 10)
        right = calculer_position_orbitale(42, 0, 24, 95, 200, 200, 20, 10)

        self.assertAlmostEqual(top[0], 100)
        self.assertAlmostEqual(top[1], 80)
        self.assertAlmostEqual(right[0], 120)
        self.assertAlmostEqual(right[1], 100)

    def test_notes_progress_outward_over_time(self):
        near = calculer_position_orbitale(48, 0, 24, 95, 200, 200, 20, 10)
        far = calculer_position_orbitale(48, 3, 24, 95, 200, 200, 20, 10)

        near_distance = math.dist(near, (100, 100))
        far_distance = math.dist(far, (100, 100))
        self.assertAlmostEqual(near_distance, 20)
        self.assertAlmostEqual(far_distance, 50)

    def test_tunnel_width_setting_changes_horizontal_note_spread(self):
        default_width = calculer_position_orbitale(
            42, 0, 24, 96, 400, 200, 100, 0
        )
        narrowed_width = calculer_position_orbitale(
            42, 0, 24, 96, 400, 200, 100, 0, marge_x=50
        )

        self.assertAlmostEqual(default_width[0], 400, delta=0.1)
        self.assertAlmostEqual(narrowed_width[0], 350, delta=0.1)
        self.assertEqual(default_width[1], narrowed_width[1])


class NoteAnimationTests(unittest.TestCase):
    def test_note_growth_reaches_normal_size_quickly(self):
        self.assertAlmostEqual(calculer_facteur_croissance(0), 0.48)
        self.assertGreater(calculer_facteur_croissance(0.18), 0.98)
        self.assertEqual(calculer_facteur_croissance(-1), 0.48)

    def test_note_energy_decay_does_not_depend_on_frame_partition(self):
        one_step = calculer_energie_apres_temps(1.0, 0.91, 1.0, 60)
        six_steps = 1.0
        for _ in range(6):
            six_steps = calculer_energie_apres_temps(six_steps, 0.91, 1 / 6, 60)

        self.assertAlmostEqual(one_step, six_steps)


if __name__ == "__main__":
    unittest.main()
