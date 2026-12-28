import math
import unittest
from unittest.mock import Mock, patch

import pygame
from OpenGL.GL import GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_SRC_ALPHA

from render_shaders import ShadersRenderer


class NoteColorBlendTests(unittest.TestCase):
    def test_note_draws_a_soft_additive_halo_before_its_unchanged_core(self):
        renderer = object.__new__(ShadersRenderer)

        with (
            patch("render_shaders.glBlendFunc") as blend_func,
            patch("render_shaders.glColor4f"),
            patch.object(renderer, "_set_mode") as set_mode,
            patch.object(renderer, "_quad") as draw_quad,
        ):
            renderer.draw_note(100, 120, 10, (200, 100, 50), 0.5)

        self.assertEqual(
            [call.args for call in blend_func.call_args_list],
            [
                (GL_SRC_ALPHA, GL_ONE),
                (GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA),
            ],
        )
        self.assertEqual(set_mode.call_args_list[0].args[0], 4)
        self.assertAlmostEqual(set_mode.call_args_list[0].args[1], 0.09)
        self.assertEqual(set_mode.call_args_list[1].args, (0, 0.5))
        self.assertGreater(
            draw_quad.call_args_list[0].args[2],
            draw_quad.call_args_list[1].args[2],
        )

    def test_chord_halo_intensity_scales_from_off_to_slightly_above_current(self):
        renderer = object.__new__(ShadersRenderer)

        with (
            patch("render_shaders.glBlendFunc"),
            patch("render_shaders.glColor4f"),
            patch.object(renderer, "_set_mode") as set_mode,
            patch.object(renderer, "_quad"),
        ):
            renderer.draw_note(100, 120, 10, (200, 100, 50), 0.5, 0.0)
            renderer.draw_note(100, 120, 10, (200, 100, 50), 0.5, 1.0)

        self.assertEqual(set_mode.call_args_list[0].args, (4, 0.0))
        self.assertEqual(set_mode.call_args_list[1].args, (0, 0.5))
        self.assertEqual(set_mode.call_args_list[2].args, (4, 0.1125))
        self.assertEqual(set_mode.call_args_list[3].args, (0, 0.5))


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
            patch("render_shaders.pygame.mouse.set_visible") as set_visible,
        ):
            renderer.toggle_fullscreen()

        self.assertTrue(renderer.fullscreen)
        viewport.assert_called_once_with(0, 0, 1920, 1080)
        set_visible.assert_called_once_with(False)

    def test_false_toggle_return_uses_actual_display_fullscreen_state(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.fullscreen = False
        display_surface = Mock()
        display_surface.get_size.return_value = (1920, 1080)
        display_surface.get_flags.side_effect = [
            pygame.FULLSCREEN,
            0,
        ]

        with (
            patch("render_shaders.pygame.display.toggle_fullscreen", return_value=False),
            patch("render_shaders.pygame.display.get_surface", return_value=display_surface),
            patch("render_shaders.glViewport") as viewport,
            patch("render_shaders.pygame.mouse.set_visible") as set_visible,
        ):
            renderer.toggle_fullscreen()
            self.assertTrue(renderer.fullscreen)
            renderer.toggle_fullscreen()

        self.assertFalse(renderer.fullscreen)
        viewport.assert_not_called()
        self.assertEqual(
            [call.args[0] for call in set_visible.call_args_list],
            [False, True],
        )

    def test_unsupported_fullscreen_toggle_reports_error(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.fullscreen = False
        display_surface = Mock()
        display_surface.get_flags.return_value = 0

        with (
            patch("render_shaders.pygame.display.toggle_fullscreen", return_value=False),
            patch("render_shaders.pygame.display.get_surface", return_value=display_surface),
        ):
            with self.assertRaises(pygame.error):
                renderer.toggle_fullscreen()

        self.assertFalse(renderer.fullscreen)


class VolumeRendererTests(unittest.TestCase):
    def test_full_volume_portal_fills_nearly_the_window_height(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.width = 1280
        renderer.height = 760
        renderer.program = 1

        with (
            patch("render_shaders.glClear"),
            patch("render_shaders.glUseProgram"),
            patch("render_shaders.glColor4f"),
            patch.object(renderer, "_set_mode"),
            patch.object(renderer, "_draw_screen_quad"),
            patch.object(renderer, "_quad") as draw_quad,
        ):
            renderer.begin_frame(1.0, 0.0, amplification_volume=2.0)

        center_radius = renderer.height * 0.60
        args = draw_quad.call_args.args
        self.assertAlmostEqual(args[0], renderer.width / 2.0 - center_radius)
        self.assertAlmostEqual(args[1], renderer.height / 2.0 - center_radius)
        self.assertAlmostEqual(args[2], center_radius * 2.0)
        self.assertAlmostEqual(args[3], center_radius * 2.0)

    def test_portal_size_scales_progressively_with_global_volume(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.width = 1280
        renderer.height = 760
        renderer.program = 1

        with (
            patch("render_shaders.glClear"),
            patch("render_shaders.glUseProgram"),
            patch("render_shaders.glColor4f"),
            patch.object(renderer, "_set_mode"),
            patch.object(renderer, "_draw_screen_quad"),
            patch.object(renderer, "_quad") as draw_quad,
        ):
            renderer.begin_frame(0.4, 0.0, amplification_volume=2.0)
            radius_at_40_percent = draw_quad.call_args.args[2] / 2.0
            renderer.begin_frame(1.0, 0.0, amplification_volume=2.0)
            radius_at_full_volume = draw_quad.call_args.args[2] / 2.0

        self.assertAlmostEqual(radius_at_40_percent, radius_at_full_volume * 0.4)
        self.assertLess(radius_at_40_percent, renderer.height * 0.60)

    def test_center_portal_pulses_with_each_beat(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.width = 1280
        renderer.height = 760
        renderer.program = 1

        with (
            patch("render_shaders.glClear"),
            patch("render_shaders.glUseProgram"),
            patch("render_shaders.glColor4f"),
            patch.object(renderer, "_set_mode"),
            patch.object(renderer, "_draw_screen_quad"),
            patch.object(renderer, "_quad") as draw_quad,
        ):
            renderer.begin_frame(1.0, 0.0, intensite_pulsation=0.0)
            unpulsed_on_beat_diameter = draw_quad.call_args.args[2]
            renderer.begin_frame(1.0, 0.5, intensite_pulsation=0.0)
            unpulsed_off_beat_diameter = draw_quad.call_args.args[2]
            renderer.begin_frame(1.0, 0.0, intensite_pulsation=1.0)
            on_beat_diameter = draw_quad.call_args.args[2]
            renderer.begin_frame(1.0, 0.5, intensite_pulsation=1.0)
            off_beat_diameter = draw_quad.call_args.args[2]

        self.assertAlmostEqual(unpulsed_on_beat_diameter, unpulsed_off_beat_diameter)
        self.assertGreater(on_beat_diameter, off_beat_diameter)
        self.assertAlmostEqual(off_beat_diameter, on_beat_diameter * 0.30)

    def test_portal_remains_visible_at_low_global_volume(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.width = 1280
        renderer.height = 760
        renderer.program = 1

        with (
            patch("render_shaders.glClear"),
            patch("render_shaders.glUseProgram"),
            patch("render_shaders.glColor4f"),
            patch.object(renderer, "_set_mode") as set_mode,
            patch.object(renderer, "_draw_screen_quad"),
            patch.object(renderer, "_quad"),
        ):
            renderer.begin_frame(0.2, 0.0, visibilite_portail=0.4)

        portal_call = next(
            call.args for call in set_mode.call_args_list if call.args[0] == 2
        )
        self.assertAlmostEqual(portal_call[1], 0.4 * math.sqrt(0.2))

    def test_silence_draws_no_tunnel_or_portal(self):
        renderer = object.__new__(ShadersRenderer)
        renderer.width = 1280
        renderer.height = 760
        renderer.program = 1

        with (
            patch("render_shaders.glClear"),
            patch("render_shaders.glUseProgram"),
            patch.object(renderer, "_set_mode") as set_mode,
            patch.object(renderer, "_draw_screen_quad") as draw_background,
            patch.object(renderer, "_quad") as draw_portal,
        ):
            renderer.begin_frame(0.0, 0.0)

        set_mode.assert_not_called()
        draw_background.assert_not_called()
        draw_portal.assert_not_called()


if __name__ == "__main__":
    unittest.main()
