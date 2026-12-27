import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import charger_config_utilisateur, chemin_config_utilisateur


class UserConfigTests(unittest.TestCase):
    def test_user_config_path_uses_appdata(self):
        with tempfile.TemporaryDirectory() as appdata:
            with patch.dict(os.environ, {"APPDATA": appdata}):
                self.assertEqual(
                    chemin_config_utilisateur(),
                    Path(appdata) / "MidiVisual" / "config.json",
                )

    def test_loading_user_config_overrides_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(
                json.dumps({"largeur": 1408, "hauteur": 836}),
                encoding="utf-8",
            )
            params = {"largeur": 1280, "hauteur": 760, "fps": 60}

            charger_config_utilisateur(params, config_path)

        self.assertEqual(params, {"largeur": 1408, "hauteur": 836, "fps": 60})

    def test_loading_unknown_user_config_keys_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(
                json.dumps({"unknown_setting": True}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "unknown_setting"):
                charger_config_utilisateur({"largeur": 1280}, config_path)


if __name__ == "__main__":
    unittest.main()
