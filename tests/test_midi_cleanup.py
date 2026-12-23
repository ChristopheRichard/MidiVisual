import unittest
from threading import Event

from midi_cleanup import fermer_ports_midi


class MidiCleanupTests(unittest.TestCase):
    def test_blocking_port_close_does_not_block_application_shutdown(self):
        close_started = Event()
        allow_close = Event()
        close_finished = Event()

        class BlockingPort:
            def close(self):
                close_started.set()
                allow_close.wait(2)
                close_finished.set()

        expired, errors = fermer_ports_midi(
            BlockingPort(),
            None,
            delai=0.01,
        )

        self.assertTrue(expired)
        self.assertEqual(errors, ())
        self.assertTrue(close_started.wait(1))
        allow_close.set()
        self.assertTrue(close_finished.wait(1))

    def test_close_errors_are_reported(self):
        expected = OSError("port failed")

        class FailingPort:
            def close(self):
                raise expected

        expired, errors = fermer_ports_midi(FailingPort(), None)

        self.assertFalse(expired)
        self.assertEqual(errors, (expected,))


if __name__ == "__main__":
    unittest.main()
