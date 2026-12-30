import math
import unittest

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


class VolumeGlobalTests(unittest.TestCase):
    def test_silence_has_no_visual_volume(self):
        notes = {
            60: {"velocite": 0.0, "energie": 0.0},
            64: {"velocite": 0.8, "energie": 0.01},
        }

        self.assertEqual(calculer_volume_global(notes), 0.0)

    def test_volume_uses_nonlinear_velocity_and_squared_note_energy(self):
        full = calculer_volume_global(
            {60: {"velocite": 1.0, "energie": 1.0}}
        )
        half_velocity = calculer_volume_global(
            {60: {"velocite": 0.5, "energie": 1.0}}
        )
        half_energy = calculer_volume_global(
            {60: {"velocite": 1.0, "energie": 0.5}}
        )

        self.assertAlmostEqual((half_velocity / full) ** 2, 0.5**3.5)
        self.assertAlmostEqual(half_energy / full, 0.5)

    def test_volume_sums_power_of_each_active_note(self):
        notes = {
            60: {"velocite": 1.0, "energie": 1.0},
            64: {"velocite": 0.5, "energie": 0.5},
        }

        self.assertAlmostEqual(
            calculer_volume_global(notes),
            math.sqrt(0.38297950360713984),
        )

    def test_low_notes_contribute_more_to_global_volume_than_high_notes(self):
        notes_graves = {
            note: {"velocite": 0.8, "energie": 1.0}
            for note in (30, 36)
        }
        notes_aigues = {
            note: {"velocite": 0.8, "energie": 1.0}
            for note in (84, 90)
        }

        volume_graves = calculer_volume_global(notes_graves)
        volume_aigues = calculer_volume_global(notes_aigues)

        self.assertAlmostEqual(volume_graves, math.sqrt(0.4293250516792393))
        self.assertAlmostEqual(volume_aigues, math.sqrt(0.2575950311916464))
        self.assertGreater(volume_graves, volume_aigues)

    def test_volume_is_capped_when_many_notes_are_active(self):
        notes = {
            note: {"velocite": 1.0, "energie": 1.0}
            for note in range(8)
        }

        self.assertEqual(calculer_volume_global(notes), 1.0)

    def test_zero_energy_notes_do_not_change_global_volume(self):
        notes = {
            note: {"velocite": 1.0, "energie": 0.0}
            for note in range(128)
        }
        notes[60]["energie"] = 0.75

        self.assertEqual(
            calculer_volume_global(notes),
            calculer_volume_global(
                {60: {"velocite": 1.0, "energie": 0.75}}
            ),
        )


class NoteRetriggerTests(unittest.TestCase):
    def test_retrigger_copies_an_in_flight_note_without_resetting_it(self):
        previous = {
            "active": False,
            "sustain": False,
            "energie": 0.8,
            "velocite": 0.7,
            "age_visuel": 1.2,
            "instant_onset": 3.0,
            "phase_mesure_onset": 0.4,
        }

        animation = creer_note_redeclenchee(67, previous)

        self.assertEqual(animation["note"], 67)
        self.assertEqual(animation["instant_onset"], 3.0)
        self.assertEqual(animation["age_visuel"], 1.2)
        self.assertEqual(animation["phase_mesure_onset"], 0.4)
        self.assertIsNot(animation, previous)
        previous["age_visuel"] = 0.0
        self.assertEqual(animation["age_visuel"], 1.2)

    def test_retrigger_does_not_copy_an_invisible_note(self):
        self.assertIsNone(
            creer_note_redeclenchee(67, {"energie": 0.0})
        )

    def test_quick_retrigger_preserves_the_previous_note_energy(self):
        animation = {"active": False, "sustain": False, "energie": 0.9}

        reactivated = reactiver_note_redeclenchee(
            animation,
            {"energie": 1.0},
            delai=0.3,
            delai_max=1.0,
        )

        self.assertTrue(reactivated)
        self.assertTrue(animation["active"])
        self.assertEqual(animation["energie"], 1.0)

    def test_late_retrigger_does_not_restore_released_note_energy(self):
        animation = {"active": False, "sustain": False, "energie": 0.6}

        reactivated = reactiver_note_redeclenchee(
            animation,
            {"energie": 1.0},
            delai=1.2,
            delai_max=1.0,
        )

        self.assertFalse(reactivated)
        self.assertFalse(animation["active"])
        self.assertEqual(animation["energie"], 0.6)


class PositionOrbitaleTests(unittest.TestCase):
    def test_pitch_sets_position_around_center(self):
        top = calculer_position_orbitale(24, 0, 24, 95, 200, 200, 20, 10)
        right = calculer_position_orbitale(42, 0, 24, 95, 200, 200, 20, 10)

        self.assertAlmostEqual(top[0], 100)
        self.assertAlmostEqual(top[1], 80)
        self.assertAlmostEqual(right[0], 120)
        self.assertAlmostEqual(right[1], 100)

    def test_measure_phase_controls_angle_independently_of_pitch(self):
        on_beat = calculer_position_orbitale(
            24, 0, 24, 95, 200, 200, 20, 10, phase_mesure=0.0
        )
        between_beats = calculer_position_orbitale(
            95, 0, 24, 95, 200, 200, 20, 10, phase_mesure=0.25
        )

        self.assertAlmostEqual(on_beat[0], 100)
        self.assertAlmostEqual(on_beat[1], 80)
        self.assertAlmostEqual(between_beats[0], 120)
        self.assertAlmostEqual(between_beats[1], 100)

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

    def test_trajectory_spacing_controls_distance_between_note_paths(self):
        default_spacing_positions = [
            calculer_position_orbitale(note, 0, 24, 96, 200, 200, 20, 0)
            for note in (24, 42)
        ]
        compressed_spacing_positions = [
            calculer_position_orbitale(
                note,
                0,
                24,
                96,
                200,
                200,
                20,
                0,
                ecart_trajectoires=0.1,
            )
            for note in (24, 42)
        ]

        default_distance = math.dist(*default_spacing_positions)
        compressed_distance = math.dist(*compressed_spacing_positions)
        self.assertLess(compressed_distance, default_distance)

    def test_trajectory_spacing_can_exceed_current_spread(self):
        current_positions = [
            calculer_position_orbitale(note, 0, 24, 96, 200, 200, 20, 0)
            for note in (24, 42)
        ]
        wider_positions = [
            calculer_position_orbitale(
                note,
                0,
                24,
                96,
                200,
                200,
                20,
                0,
                ecart_trajectoires=1.5,
            )
            for note in (24, 42)
        ]

        self.assertGreater(math.dist(*wider_positions), math.dist(*current_positions))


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

    def test_reverb_extends_release_but_zero_preserves_current_decay(self):
        current_decay = calculer_amortissement_relache(0.91, 0.0, 96, 24, 96)
        high_note_decay = calculer_amortissement_relache(0.91, 1.0, 96, 24, 96)
        low_note_decay = calculer_amortissement_relache(0.91, 1.0, 24, 24, 96)

        self.assertEqual(current_decay, 0.91)
        self.assertAlmostEqual(high_note_decay, 0.992)
        self.assertAlmostEqual(low_note_decay, 0.997)
        self.assertGreater(
            calculer_energie_apres_temps(1.0, high_note_decay, 1.0, 60),
            calculer_energie_apres_temps(1.0, current_decay, 1.0, 60),
        )
        self.assertGreater(
            calculer_energie_apres_temps(1.0, low_note_decay, 1.0, 60),
            calculer_energie_apres_temps(1.0, high_note_decay, 1.0, 60),
        )


class NoteSizeTests(unittest.TestCase):
    def test_size_ratio_controls_bass_to_treble_difference(self):
        treble_radius = calculer_rayon_octave(96, 24, 96, 17.6)
        bass_radius = calculer_rayon_octave(24, 24, 96, 17.6)

        self.assertEqual(treble_radius, 10)
        self.assertEqual(bass_radius, 176)
        self.assertAlmostEqual(bass_radius / treble_radius, 17.6)

    def test_size_ratio_between_octaves_is_constant(self):
        radii = [
            calculer_rayon_octave(note, 24, 96, 17.6)
            for note in range(24, 97, 12)
        ]
        octave_ratios = [
            radii[index] / radii[index + 1]
            for index in range(len(radii) - 1)
        ]

        for ratio in octave_ratios[1:]:
            self.assertAlmostEqual(ratio, octave_ratios[0])

    def test_slider_endpoints_cover_subtle_to_nearly_screen_height_sizes(self):
        slight_bass_radius = calculer_rayon_octave(24, 24, 96, 1.05)
        slight_treble_radius = calculer_rayon_octave(96, 24, 96, 1.05)
        large_bass_radius = calculer_rayon_octave(24, 24, 96, 36.0)
        treble_radius = calculer_rayon_octave(96, 24, 96, 36.0)

        self.assertAlmostEqual(slight_bass_radius / slight_treble_radius, 1.05)
        self.assertAlmostEqual(large_bass_radius * 2 / 760, 720 / 760)
        self.assertEqual(treble_radius, 10)

    def test_size_ratio_of_one_gives_all_notes_the_reference_radius(self):
        for note in (24, 60, 96):
            self.assertEqual(calculer_rayon_octave(note, 24, 96, 1.0), 10)


if __name__ == "__main__":
    unittest.main()
