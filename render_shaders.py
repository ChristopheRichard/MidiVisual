import math

import pygame
from OpenGL.GL import (
    GL_BLEND,
    GL_CLAMP_TO_EDGE,
    GL_COLOR_BUFFER_BIT,
    GL_COMPILE_STATUS,
    GL_FRAGMENT_SHADER,
    GL_LINEAR,
    GL_LINK_STATUS,
    GL_ONE,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_TRIANGLE_FAN,
    GL_UNSIGNED_BYTE,
    GL_VERTEX_SHADER,
    GL_ONE_MINUS_SRC_ALPHA,
    glAttachShader,
    glBindTexture,
    glBlendFunc,
    glClear,
    glClearColor,
    glCompileShader,
    glCreateProgram,
    glCreateShader,
    glDeleteProgram,
    glDeleteShader,
    glDeleteTextures,
    glEnable,
    glGenTextures,
    glGetProgramInfoLog,
    glGetProgramiv,
    glGetShaderInfoLog,
    glGetShaderiv,
    glLinkProgram,
    glShaderSource,
    glTexImage2D,
    glTexParameteri,
    glTexSubImage2D,
    glUniform1f,
    glUniform1i,
    glUseProgram,
    glVertex2f,
    glViewport,
    glBegin,
    glEnd,
    glColor4f,
    glGetUniformLocation,
    glTexCoord2f,
)


_VERTEX_SHADER = """
#version 120
varying vec2 v_uv;
varying vec4 v_color;

void main() {
    gl_Position = gl_Vertex;
    v_uv = gl_MultiTexCoord0.xy;
    v_color = gl_Color;
}
"""

_FRAGMENT_SHADER = """
#version 120
uniform int u_mode;
uniform float u_aspect;
uniform float u_energy;
uniform float u_phase;
uniform sampler2D u_ui_texture;
varying vec2 v_uv;
varying vec4 v_color;

void main() {
    if (u_mode == 0) {
        float distance_from_center = length(v_uv);
        float core = 1.0 - smoothstep(0.985, 1.0, distance_from_center);
        float edge_shadow = exp(-pow((distance_from_center - 0.96) * 70.0, 2.0));
        float alpha = u_energy * v_color.a * core;
        vec3 note_color = v_color.rgb * (1.0 - edge_shadow * 0.20);
        gl_FragColor = vec4(note_color, alpha);
    } else if (u_mode == 4) {
        float distance_from_center = length(v_uv);
        float glow = exp(-distance_from_center * distance_from_center * 5.0);
        gl_FragColor = vec4(v_color.rgb, u_energy * v_color.a * glow);
    } else if (u_mode == 1) {
        vec2 point = (v_uv * 2.0 - 1.0) * vec2(u_aspect, 1.0);
        float radius = length(point);
        float angle = atan(point.y, point.x);
        float depth = -log(radius + 0.035);
        float rings = pow(max(0.0, cos(depth * 8.0 - u_phase * 6.2831853)), 18.0);
        float rays = pow(max(0.0, cos(angle * 18.0
                                      + sin(depth * 2.0 - u_phase * 6.2831853) * 0.18)), 14.0);
        float beat = pow(max(0.0, cos(u_phase * 6.2831853)), 12.0);
        float falloff = exp(-radius * 0.48);
        float structure = rings * 0.46 + rays * 0.20 + beat * rings * 0.34;
        float alpha = u_energy * falloff * structure * 0.18;
        gl_FragColor = vec4(vec3(1.0), alpha);
    } else if (u_mode == 2) {
        float distance_from_center = length(v_uv);
        float core = 1.0 - smoothstep(0.78, 0.94, distance_from_center);
        float rim = exp(-pow((distance_from_center - 0.78) * 18.0, 2.0));
        float glow = exp(-distance_from_center * distance_from_center * 3.2);
        float alpha = u_energy
                    * clamp(core * 0.76 + rim * 0.36 + glow * 0.30, 0.0, 1.0);
        gl_FragColor = vec4(vec3(1.0), alpha);
    } else {
        gl_FragColor = texture2D(u_ui_texture, v_uv);
    }
}
"""


class ShadersRenderer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.fullscreen = False
        self.program = None
        self.ui_texture = None

        pygame.display.set_mode((width, height), pygame.OPENGL | pygame.DOUBLEBUF)
        pygame.display.set_caption("Visualiseur MIDI - Scriabine")
        glViewport(0, 0, width, height)
        glClearColor(0.0, 0.0, 0.0, 1.0)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        vertex_shader = self._compile_shader(GL_VERTEX_SHADER, _VERTEX_SHADER)
        fragment_shader = self._compile_shader(GL_FRAGMENT_SHADER, _FRAGMENT_SHADER)
        self.program = glCreateProgram()
        glAttachShader(self.program, vertex_shader)
        glAttachShader(self.program, fragment_shader)
        glLinkProgram(self.program)

        if not glGetProgramiv(self.program, GL_LINK_STATUS):
            message = glGetProgramInfoLog(self.program)
            glDeleteProgram(self.program)
            self.program = None
            glDeleteShader(vertex_shader)
            glDeleteShader(fragment_shader)
            raise RuntimeError(f"Impossible de lier le programme GLSL : {message}")

        glDeleteShader(vertex_shader)
        glDeleteShader(fragment_shader)
        self._uniforms = {
            name: glGetUniformLocation(self.program, name)
            for name in ("u_mode", "u_aspect", "u_energy", "u_phase", "u_ui_texture")
        }
        glUseProgram(self.program)
        glUniform1i(self._uniforms["u_ui_texture"], 0)
        glUseProgram(0)

        self.ui_texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.ui_texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            width,
            height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            None,
        )

    def toggle_fullscreen(self):
        toggle_succeeded = pygame.display.toggle_fullscreen()
        display_surface = pygame.display.get_surface()
        if toggle_succeeded:
            self.fullscreen = not self.fullscreen
            glViewport(0, 0, *display_surface.get_size())
        else:
            fullscreen_active = bool(
                display_surface.get_flags() & pygame.FULLSCREEN
            )
            if fullscreen_active == self.fullscreen:
                raise pygame.error(
                    "Le mode plein écran n'est pas pris en charge par cet affichage."
                )
            self.fullscreen = fullscreen_active
        pygame.mouse.set_visible(not self.fullscreen)

    @staticmethod
    def _compile_shader(shader_type, source):
        shader = glCreateShader(shader_type)
        glShaderSource(shader, source)
        glCompileShader(shader)
        if not glGetShaderiv(shader, GL_COMPILE_STATUS):
            message = glGetShaderInfoLog(shader)
            glDeleteShader(shader)
            raise RuntimeError(f"Impossible de compiler un shader GLSL : {message}")
        return shader

    def _set_mode(self, mode, energy=0.0, phase=0.0):
        glUniform1i(self._uniforms["u_mode"], mode)
        glUniform1f(self._uniforms["u_aspect"], self.width / self.height)
        glUniform1f(self._uniforms["u_energy"], energy)
        glUniform1f(self._uniforms["u_phase"], phase)

    def _quad(self, x, y, width, height, uv_min, uv_max):
        u0, v0 = uv_min
        u1, v1 = uv_max
        glBegin(GL_TRIANGLE_FAN)
        glTexCoord2f(u0, v0)
        glVertex2f(x * 2.0 / self.width - 1.0, 1.0 - y * 2.0 / self.height)
        glTexCoord2f(u1, v0)
        glVertex2f(
            (x + width) * 2.0 / self.width - 1.0,
            1.0 - y * 2.0 / self.height,
        )
        glTexCoord2f(u1, v1)
        glVertex2f(
            (x + width) * 2.0 / self.width - 1.0,
            1.0 - (y + height) * 2.0 / self.height,
        )
        glTexCoord2f(u0, v1)
        glVertex2f(x * 2.0 / self.width - 1.0, 1.0 - (y + height) * 2.0 / self.height)
        glEnd()

    def _draw_screen_quad(self, x, y, width, height, uv_min, uv_max):
        glBegin(GL_TRIANGLE_FAN)
        for px, py, u, v in (
            (x, y, uv_min[0], uv_min[1]),
            (x + width, y, uv_max[0], uv_min[1]),
            (x + width, y + height, uv_max[0], uv_max[1]),
            (x, y + height, uv_min[0], uv_max[1]),
        ):
            glTexCoord2f(u, v)
            glVertex2f(px * 2.0 / self.width - 1.0, 1.0 - py * 2.0 / self.height)
        glEnd()

    def begin_frame(
        self,
        volume,
        phase,
        amplification_volume=1.0,
        visibilite_portail=0.22,
        intensite_pulsation=1.0,
    ):
        glClear(GL_COLOR_BUFFER_BIT)
        glUseProgram(self.program)
        if volume > 0.0:
            self._set_mode(1, volume, phase)
            glColor4f(1.0, 1.0, 1.0, 1.0)
            self._draw_screen_quad(0, 0, self.width, self.height, (0.0, 0.0), (1.0, 1.0))

            beat = (1.0 + math.cos(phase * 2.0 * math.pi)) * 0.5
            pulse_strength = 0.70 * max(0.0, min(1.0, intensite_pulsation))
            radius = (
                min(self.width, self.height)
                * 0.60
                * volume
                * (1.0 - pulse_strength * (1.0 - beat))
                * min(1.0, max(0.0, amplification_volume / 2.0))
            )
            portal_intensity = max(0.0, min(1.0, visibilite_portail)) * math.sqrt(volume)
            self._set_mode(2, portal_intensity, phase)
            self._quad(
                self.width / 2.0 - radius,
                self.height / 2.0 - radius,
                radius * 2.0,
                radius * 2.0,
                (-1.0, -1.0),
                (1.0, 1.0),
            )

    def draw_note(self, x, y, radius, color, intensity, intensite_halo=0.8):
        outer_radius = radius * 1.3
        glow_radius = outer_radius * 2.0
        facteur_halo = 0.225 * max(0.0, min(1.0, intensite_halo))
        self._set_mode(4, intensity * facteur_halo)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glColor4f(color[0] / 255.0, color[1] / 255.0, color[2] / 255.0, 1.0)
        self._quad(
            x - glow_radius,
            y - glow_radius,
            glow_radius * 2.0,
            glow_radius * 2.0,
            (-1.0, -1.0),
            (1.0, 1.0),
        )
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self._set_mode(0, intensity)
        self._quad(
            x - outer_radius,
            y - outer_radius,
            outer_radius * 2.0,
            outer_radius * 2.0,
            (-1.0, -1.0),
            (1.0, 1.0),
        )

    def draw_ui(self, surface):
        glBindTexture(GL_TEXTURE_2D, self.ui_texture)
        glTexSubImage2D(
            GL_TEXTURE_2D,
            0,
            0,
            0,
            self.width,
            self.height,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            pygame.image.tostring(surface, "RGBA"),
        )
        self._set_mode(3)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        self._draw_screen_quad(0, 0, self.width, self.height, (0.0, 0.0), (1.0, 1.0))

    def present(self):
        glUseProgram(0)
        pygame.display.flip()

    def close(self):
        if self.ui_texture is not None:
            glDeleteTextures([self.ui_texture])
            self.ui_texture = None
        if self.program is not None:
            glDeleteProgram(self.program)
            self.program = None
