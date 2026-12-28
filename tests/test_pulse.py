import unittest

from pulse import PulseTracker


class PulseTrackerTests(unittest.TestCase):
    def test_manual_tempo_drives_pulse_without_note_history(self):
        tracker = PulseTracker(manual_bpm=120)

        phase, pulse, bpm, auto_active = tracker.update(0.1, 0.1, 120)

        self.assertAlmostEqual(bpm, 120)
        self.assertFalse(auto_active)
        self.assertGreater(phase, 0)
        self.assertLess(pulse, 1)

    def test_measure_phase_advances_by_one_sector_per_beat(self):
        tracker = PulseTracker(manual_bpm=60)
        tracker.note_on(0.0)

        tracker.update(1.0, 1.0, 60)

        self.assertAlmostEqual(tracker.phase_mesure(4), 0.25)
        self.assertAlmostEqual(tracker.phase_mesure(1), 0.0)

    def test_measure_phase_clamps_beats_per_measure_to_one_through_eight(self):
        tracker = PulseTracker(manual_bpm=60)
        tracker.note_on(0.0)
        tracker.update(0.5, 0.5, 60)

        self.assertAlmostEqual(tracker.phase_mesure(0), 0.5)
        self.assertAlmostEqual(tracker.phase_mesure(9), 0.0625)

    def test_onset_phase_backtracks_by_the_note_timing(self):
        tracker = PulseTracker(manual_bpm=120)

        phase_16th_before = tracker.phase_mesure_depuis_onset(0.25, 0.125, 4)
        phase_16th_after_wrap = tracker.phase_mesure_depuis_onset(0.05, 0.5, 4)

        self.assertAlmostEqual(phase_16th_before, 0.1875)
        self.assertAlmostEqual(phase_16th_after_wrap, 0.8)

    def test_sixteenth_note_onsets_are_evenly_spaced_within_a_four_beat_measure(self):
        tracker = PulseTracker(manual_bpm=120)
        onset_phases = [
            tracker.phase_mesure_depuis_onset(0.25, elapsed, 4)
            for elapsed in (0.375, 0.25, 0.125, 0.0)
        ]

        self.assertEqual(onset_phases, [0.0625, 0.125, 0.1875, 0.25])

    def test_repeated_note_attacks_select_automatic_tempo(self):
        tracker = PulseTracker(manual_bpm=90)
        for timestamp in (0.0, 0.5, 1.0, 1.5):
            tracker.note_on(timestamp)

        now = 1.5
        for _ in range(120):
            _, _, bpm, auto_active = tracker.update(1 / 60, now, 90)
            now += 1 / 60

        self.assertTrue(auto_active)
        self.assertAlmostEqual(bpm, 120, delta=2)

    def test_chord_attacks_do_not_create_extra_beats(self):
        tracker = PulseTracker(manual_bpm=90)
        for timestamp in (0.0, 0.02, 0.5, 1.0, 1.5):
            tracker.note_on(timestamp)

        now = 1.5
        for _ in range(120):
            _, _, bpm, auto_active = tracker.update(1 / 60, now, 90)
            now += 1 / 60

        self.assertTrue(auto_active)
        self.assertAlmostEqual(bpm, 120, delta=2)

    def test_inactivity_returns_to_manual_tempo(self):
        tracker = PulseTracker(manual_bpm=90)
        for timestamp in (0.0, 0.5, 1.0, 1.5):
            tracker.note_on(timestamp)

        now = 1.5
        for _ in range(120):
            tracker.update(1 / 60, now, 90)
            now += 1 / 60

        _, _, _, auto_active = tracker.update(0.1, 10.0, 90)
        self.assertFalse(auto_active)

    def test_reset_clears_tempo_history_and_restarts_beat_phase(self):
        tracker = PulseTracker(manual_bpm=90)
        for timestamp in (0.0, 0.5, 1.0, 1.5):
            tracker.note_on(timestamp)
        tracker.update(0.1, 1.6, 90)

        tracker.reset(manual_bpm=120)
        phase, _, bpm, auto_active = tracker.update(0.0, 1.6, 120)

        self.assertEqual(phase, 0.0)
        self.assertEqual(bpm, 120)
        self.assertFalse(auto_active)


if __name__ == "__main__":
    unittest.main()
