import tempfile
import unittest
from pathlib import Path

import mido

from midi_file_player import MidiFilePlayer


class MidiFilePlayerTests(unittest.TestCase):
    def save_midi(self, midi_file, directory):
        path = Path(directory) / "test.mid"
        midi_file.save(path)
        return str(path)

    def test_messages_follow_file_timing_and_complete_once(self):
        midi_file = mido.MidiFile()
        track = mido.MidiTrack(
            [
                mido.Message("note_on", note=60, velocity=100, time=0),
                mido.Message("note_off", note=60, time=480),
                mido.MetaMessage("end_of_track", time=0),
            ]
        )
        midi_file.tracks.append(track)
        player = MidiFilePlayer()

        with tempfile.TemporaryDirectory() as directory:
            player.load(self.save_midi(midi_file, directory))

        self.assertTrue(player.start(10.0))
        messages, finished = player.poll(10.0)
        self.assertEqual([message.type for message in messages], ["note_on"])
        self.assertFalse(finished)

        messages, finished = player.poll(10.49)
        self.assertEqual(messages, ())
        self.assertFalse(finished)

        messages, finished = player.poll(10.5)
        self.assertEqual([message.type for message in messages], ["note_off"])
        self.assertTrue(finished)
        self.assertFalse(player.is_playing)

    def test_stop_releases_held_notes_and_playback_can_restart(self):
        midi_file = mido.MidiFile()
        midi_file.tracks.append(
            mido.MidiTrack(
                [
                    mido.Message("note_on", note=64, velocity=90, time=0),
                    mido.MetaMessage("end_of_track", time=960),
                ]
            )
        )
        player = MidiFilePlayer()

        with tempfile.TemporaryDirectory() as directory:
            player.load(self.save_midi(midi_file, directory))

        self.assertTrue(player.start(2.0))
        messages, finished = player.poll(2.0)
        self.assertEqual([message.type for message in messages], ["note_on"])
        self.assertFalse(finished)

        messages = player.stop()
        self.assertEqual([message.type for message in messages], ["note_off"])
        self.assertFalse(player.is_playing)
        self.assertTrue(player.start(5.0))

    def test_empty_midi_file_cannot_start(self):
        player = MidiFilePlayer()
        midi_file = mido.MidiFile()
        midi_file.tracks.append(mido.MidiTrack([mido.MetaMessage("end_of_track")]))

        with tempfile.TemporaryDirectory() as directory:
            player.load(self.save_midi(midi_file, directory))

        self.assertFalse(player.start(0.0))


if __name__ == "__main__":
    unittest.main()
