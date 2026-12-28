import io
import sys
import unittest
from unittest.mock import patch

from startup_errors import afficher_erreur_demarrage


class StartupErrorTests(unittest.TestCase):
    @patch("startup_errors.ctypes.windll.user32.MessageBoxW")
    def test_windows_startup_error_uses_a_native_message_box(self, message_box):
        afficher_erreur_demarrage("No MIDI input", "MidiVisual")

        message_box.assert_called_once_with(None, "No MIDI input", "MidiVisual", 0x10)

    def test_non_windows_startup_error_is_written_to_stderr(self):
        stderr = io.StringIO()
        with (
            patch("startup_errors.sys.platform", "linux"),
            patch("startup_errors.sys.stderr", stderr),
        ):
            afficher_erreur_demarrage("No MIDI input", "MidiVisual")

        self.assertEqual(stderr.getvalue(), "No MIDI input\n")


if __name__ == "__main__":
    unittest.main()
