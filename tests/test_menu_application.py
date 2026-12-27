import unittest

import pygame

from menu_application import MenuApplication, normaliser_evenement_souris


class ApplicationMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    @classmethod
    def tearDownClass(cls):
        pygame.font.quit()

    def setUp(self):
        self.menu = MenuApplication(
            1280,
            760,
            ["UMMK-88", "Virtual MIDI"],
            "UMMK-88",
        )
        self.surface = pygame.Surface((1280, 760))

    def click(self, rect):
        return self.menu.gerer_evenement(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=rect.center,
            )
        )

    def open_submenu(self, submenu_key):
        self.click(self.menu.top_rects["settings"])
        self.menu.dessiner(self.surface)
        self.click(self.menu.root_rows[submenu_key])
        self.menu.dessiner(self.surface)

    def test_selecting_midi_port_returns_the_chosen_port(self):
        self.open_submenu("keyboard")

        consumed, action = self.click(self.menu.submenu_rows["port:Virtual MIDI"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("midi_port", "Virtual MIDI"))

    def test_selecting_midi_file_output_returns_the_choice(self):
        self.open_submenu("output")

        consumed, action = self.click(self.menu.submenu_rows["output:PianoteqIn"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("midi_output", "PianoteqIn"))

    def test_selecting_resolution_returns_the_startup_resolution(self):
        self.open_submenu("resolution")

        consumed, action = self.click(
            self.menu.submenu_rows["resolution:1408x836"]
        )

        self.assertTrue(consumed)
        self.assertEqual(action, ("resolution", (1408, 836)))
        self.assertEqual(self.menu.selected_resolution, (1408, 836))

    def test_about_menu_opens_the_loopmidi_website(self):
        self.click(self.menu.top_rects["about"])
        self.menu.dessiner(self.surface)

        self.assertIn("about_version", self.menu.root_rows)
        self.assertIn("about_description", self.menu.root_rows)
        self.assertIn("about_license", self.menu.root_rows)
        self.assertEqual(self.menu._root_item_label("about_version"), "Version 1.0")
        consumed, action = self.click(self.menu.root_rows["about_loopmidi"])

        self.assertTrue(consumed)
        self.assertEqual(
            action,
            (
                "open_url",
                "https://www.tobias-erichsen.de/software/loopmidi.html",
            ),
        )

    def test_language_selection_updates_menu_language(self):
        self.open_submenu("language")

        consumed, action = self.click(self.menu.submenu_rows["language:en"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("language", "en"))
        self.assertEqual(self.menu.language, "en")

    def test_file_import_and_quit_return_their_actions(self):
        self.click(self.menu.top_rects["file"])
        self.menu.dessiner(self.surface)
        consumed, action = self.click(self.menu.root_rows["import_midi"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("import_midi", None))

        self.click(self.menu.top_rects["file"])
        self.menu.dessiner(self.surface)
        consumed, action = self.click(self.menu.root_rows["quit"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("quit", None))

    def test_transport_buttons_are_available_after_loading_a_file(self):
        consumed, action = self.click(self.menu.transport_rects["play"])

        self.assertTrue(consumed)
        self.assertIsNone(action)

        self.menu.set_midi_file("test.mid")
        consumed, action = self.click(self.menu.transport_rects["play"])
        self.assertEqual(action, ("midi_play", None))

        self.menu.set_playing(True)
        consumed, action = self.click(self.menu.transport_rects["stop"])
        self.assertEqual(action, ("midi_stop", None))

    def test_fullscreen_menu_returns_toggle_action(self):
        self.click(self.menu.top_rects["view"])
        self.menu.dessiner(self.surface)

        consumed, action = self.click(self.menu.root_rows["fullscreen"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("fullscreen", None))

    def test_fullscreen_menu_checkbox_tracks_fullscreen_state(self):
        self.menu.set_fullscreen(True)
        self.click(self.menu.top_rects["view"])
        self.menu.dessiner(self.surface)
        fullscreen_rect = self.menu.root_rows["fullscreen"]
        check_pixel = (fullscreen_rect.x + 15, fullscreen_rect.y + 16)

        self.assertEqual(self.surface.get_at(check_pixel)[:3], (100, 220, 150))

        self.menu.set_fullscreen(False)
        self.menu.dessiner(self.surface)

        self.assertNotEqual(self.surface.get_at(check_pixel)[:3], (100, 220, 150))

    def test_quit_click_is_translated_from_fullscreen_window_coordinates(self):
        logical_size = (1280, 760)
        window_size = (1920, 1080)

        def click_in_window(rect):
            x = round(rect.centerx * window_size[0] / logical_size[0])
            y = round(rect.centery * window_size[1] / logical_size[1])
            event = pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(x, y),
            )
            normalized = normaliser_evenement_souris(
                event,
                logical_size,
                window_size,
            )
            return self.menu.gerer_evenement(normalized)

        click_in_window(self.menu.top_rects["file"])
        self.menu.dessiner(self.surface)
        consumed, action = click_in_window(self.menu.root_rows["quit"])

        self.assertTrue(consumed)
        self.assertEqual(action, ("quit", None))


if __name__ == "__main__":
    unittest.main()
