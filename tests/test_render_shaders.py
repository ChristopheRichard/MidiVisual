import unittest
from unittest.mock import Mock, patch

import pygame

from render_shaders import ShadersRenderer


class FullscreenRendererTests(unittest.TestCase):
    def test_toggle_fullscreen_updates_state_and_viewport(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.fullscreen = False
        display_surface = Mock()
        display_surface.get_size.return_value = (1920, 1080)

        with (
            patch("render_shaders.pygame.display.toggle_fullscreen", return_value=True),
            patch("render_shaders.pygame.display.get_surface", return_value=display_surface),
            patch("render_shaders.glViewport") as viewport,
        ):
            renderer.toggle_fullscreen()

        self.assertTrue(renderer.fullscreen)
        viewport.assert_called_once_with(0, 0, 1920, 1080)

    def test_unsupported_fullscreen_toggle_reports_error(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.fullscreen = False

        with patch("render_shaders.pygame.display.toggle_fullscreen", return_value=False):
            with self.assertRaises(pygame.error):
                renderer.toggle_fullscreen()

        self.assertFalse(renderer.fullscreen)


if __name__ == "__main__":
    unittest.main()
