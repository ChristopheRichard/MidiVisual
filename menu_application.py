import pygame
from pathlib import Path

from localization import tr

LOOPMIDI_URL = "https://www.tobias-erichsen.de/software/loopmidi.html"
APP_VERSION = "1.1"


def normaliser_evenement_souris(event, taille_logique, taille_fenetre):
    if event.type not in (
        pygame.MOUSEBUTTONDOWN,
        pygame.MOUSEBUTTONUP,
        pygame.MOUSEMOTION,
    ):
        return event

    largeur_logique, hauteur_logique = taille_logique
    largeur_fenetre, hauteur_fenetre = taille_fenetre
    if (largeur_logique, hauteur_logique) == (largeur_fenetre, hauteur_fenetre):
        return event

    event_data = event.dict.copy()
    x, y = event_data["pos"]
    event_data["pos"] = (
        int(x * largeur_logique / largeur_fenetre),
        int(y * hauteur_logique / hauteur_fenetre),
    )
    return pygame.event.Event(event.type, event_data)


class MenuApplication:
    BAR_HEIGHT = 34
    ITEM_HEIGHT = 32
    RESOLUTION_OPTIONS = (
        (1280, 760),
        (1344, 798),
        (1408, 836),
    )

    def __init__(
        self,
        width,
        height,
        midi_ports,
        selected_port,
        language="fr",
        midi_file_output="none",
    ):
        if language not in ("fr", "en"):
            raise ValueError(f"Langue inconnue : {language}")
        if midi_file_output not in ("none", "PianoteqIn"):
            raise ValueError(f"Sortie MIDI fichier inconnue : {midi_file_output}")

        self.width = width
        self.height = height
        self.resolution_options = list(self.RESOLUTION_OPTIONS)
        if (width, height) not in self.resolution_options:
            self.resolution_options.append((width, height))
        self.selected_resolution = (width, height)
        self.midi_ports = tuple(midi_ports)
        self.selected_port = selected_port
        self.language = language
        self.midi_file_output = midi_file_output
        self.fullscreen = False
        self.open_menu = None
        self.open_submenu = None
        self.notice = None
        self.notice_until = 0
        self.midi_file_name = None
        self.playing = False
        self.font = pygame.font.SysFont("segoeui", 15)
        self.top_rects = {}
        self.transport_rects = {}
        self.root_rows = {}
        self.submenu_rows = {}
        self.menu_rect = None
        self.submenu_rect = None
        self._layout_top_menus()

    def set_midi_ports(self, midi_ports):
        self.midi_ports = tuple(midi_ports)

    def set_selected_port(self, port_name):
        self.selected_port = port_name

    def set_fullscreen(self, fullscreen):
        self.fullscreen = fullscreen

    def set_midi_file(self, path):
        self.midi_file_name = Path(path).name
        self.playing = False

    def set_playing(self, playing):
        self.playing = playing

    def set_midi_file_output(self, output_name):
        if output_name not in ("none", "PianoteqIn"):
            raise ValueError(f"Sortie MIDI fichier inconnue : {output_name}")
        self.midi_file_output = output_name

    def set_notice(self, message, duration_ms=5000):
        self.notice = message
        self.notice_until = pygame.time.get_ticks() + duration_ms

    def gerer_evenement(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.open_menu is not None:
                self._close_menus()
                return True, None

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False, None

        self._layout_top_menus()
        for key, rect in self.top_rects.items():
            if rect.collidepoint(event.pos):
                if self.open_menu == key:
                    self._close_menus()
                else:
                    self.open_menu = key
                    self.open_submenu = None
                return True, None

        for key, rect in self.transport_rects.items():
            if rect.collidepoint(event.pos):
                self._close_menus()
                if key == "play" and self.midi_file_name and not self.playing:
                    return True, ("midi_play", None)
                if key == "stop" and self.playing:
                    return True, ("midi_stop", None)
                return True, None

        if self.open_menu is not None:
            self._layout_open_menu()

            if self.submenu_rect and self.submenu_rect.collidepoint(event.pos):
                for key, rect in self.submenu_rows.items():
                    if rect.collidepoint(event.pos):
                        if key.startswith("port:"):
                            self._close_menus()
                            return True, ("midi_port", key[len("port:"):])
                        if key.startswith("language:"):
                            language = key[len("language:"):]
                            self.language = language
                            self._layout_top_menus()
                            self._close_menus()
                            return True, ("language", language)
                        if key.startswith("output:"):
                            self._close_menus()
                            return True, ("midi_output", key[len("output:"):])
                        resolution_keys = {
                            f"resolution:{width}x{height}": (width, height)
                            for width, height in self.resolution_options
                        }
                        if key in resolution_keys:
                            resolution = resolution_keys[key]
                            self.selected_resolution = resolution
                            self._close_menus()
                            return True, ("resolution", resolution)
                return True, None

            if self.menu_rect and self.menu_rect.collidepoint(event.pos):
                for key, rect in self.root_rows.items():
                    if rect.collidepoint(event.pos):
                        if key in ("keyboard", "output", "language", "resolution"):
                            self.open_submenu = {
                                "keyboard": "midi",
                                "output": "output",
                                "language": "language",
                                "resolution": "resolution",
                            }[key]
                            self._layout_open_menu()
                            return True, None
                        if key == "quit":
                            self._close_menus()
                            return True, ("quit", None)
                        if key == "import_midi":
                            self._close_menus()
                            return True, ("import_midi", None)
                        if key == "fullscreen":
                            self._close_menus()
                            return True, ("fullscreen", None)
                        if key == "about_loopmidi":
                            self._close_menus()
                            return True, ("open_url", LOOPMIDI_URL)
                        return True, None
                return True, None

            self._close_menus()

        return False, None

    def dessiner(self, surface):
        self._layout_top_menus()
        pygame.draw.rect(surface, (24, 24, 36), (0, 0, self.width, self.BAR_HEIGHT))
        pygame.draw.line(
            surface,
            (75, 75, 100),
            (0, self.BAR_HEIGHT - 1),
            (self.width, self.BAR_HEIGHT - 1),
            1,
        )

        for key, rect in self.top_rects.items():
            if key == self.open_menu:
                pygame.draw.rect(surface, (52, 52, 72), rect, border_radius=4)
            label = self.font.render(tr(self.language, key), True, (235, 235, 245))
            surface.blit(label, (rect.x + 12, rect.y + 8))

        for key, rect in self.transport_rects.items():
            enabled = self.midi_file_name is not None and (
                (key == "play" and not self.playing)
                or (key == "stop" and self.playing)
            )
            color = (42, 105, 78) if enabled and key == "play" else (110, 56, 55)
            if not enabled:
                color = (54, 54, 68)
            pygame.draw.rect(surface, color, rect, border_radius=4)
            label = self.font.render(tr(self.language, key), True, (235, 235, 245))
            surface.blit(
                label,
                (rect.centerx - label.get_width() // 2, rect.y + 6),
            )

        if self.midi_file_name:
            label_x = max(rect.right for rect in self.transport_rects.values()) + 12
            available_width = max(0, self.width - label_x - 8)
            file_name = self.midi_file_name
            while file_name and self.font.size(file_name)[0] > available_width:
                file_name = file_name[:-4] + "..." if len(file_name) > 4 else ""
            if file_name:
                label = self.font.render(file_name, True, (190, 190, 205))
                surface.blit(label, (label_x, 10))

        if self.open_menu is not None:
            self._layout_open_menu()
            self._draw_root_menu(surface)
            self._draw_submenu(surface)

        if self.notice and pygame.time.get_ticks() < self.notice_until:
            label = self.font.render(self.notice, True, (255, 225, 190))
            background = pygame.Rect(
                max(8, surface.get_width() - label.get_width() - 28),
                surface.get_height() - label.get_height() - 16,
                min(surface.get_width() - 16, label.get_width() + 20),
                label.get_height() + 8,
            )
            pygame.draw.rect(surface, (75, 38, 30), background, border_radius=4)
            surface.blit(label, (background.x + 10, background.y + 4))

    def _layout_top_menus(self):
        self.top_rects = {}
        x = 8
        for key in ("file", "view", "settings", "about"):
            label = self.font.render(tr(self.language, key), True, (235, 235, 245))
            rect = pygame.Rect(x, 2, label.get_width() + 24, self.BAR_HEIGHT - 4)
            self.top_rects[key] = rect
            x = rect.right + 4
        x += 12
        self.transport_rects = {
            "play": pygame.Rect(x, 3, 88, self.BAR_HEIGHT - 6),
            "stop": pygame.Rect(x + 94, 3, 72, self.BAR_HEIGHT - 6),
        }

    def _root_menu_items(self):
        if self.open_menu == "file":
            return [
                ("import_midi", self.ITEM_HEIGHT, False),
                ("separator", 9, True),
                ("quit", self.ITEM_HEIGHT, False),
            ]
        if self.open_menu == "view":
            return [("fullscreen", self.ITEM_HEIGHT, False)]
        if self.open_menu == "settings":
            return [
                ("keyboard", self.ITEM_HEIGHT, False),
                ("output", self.ITEM_HEIGHT, False),
                ("resolution", self.ITEM_HEIGHT, False),
                ("language", self.ITEM_HEIGHT, False),
            ]
        if self.open_menu == "about":
            return [
                ("about_version", self.ITEM_HEIGHT, False),
                ("about_description", self.ITEM_HEIGHT, False),
                ("about_license", self.ITEM_HEIGHT, False),
                ("about_loopmidi", self.ITEM_HEIGHT, False),
            ]
        return []

    def _root_item_label(self, key):
        if key == "about_version":
            return tr(self.language, "about_version").format(version=APP_VERSION)
        if key == "keyboard":
            return tr(self.language, "midi_keyboard") + "  >"
        if key == "language":
            return tr(self.language, "language") + "  >"
        if key == "output":
            return tr(self.language, "midi_output") + "  >"
        if key == "resolution":
            return tr(self.language, "resolution") + "  >"
        if key == "fullscreen":
            return tr(self.language, "fullscreen")
        return tr(self.language, key)

    def _layout_open_menu(self):
        items = self._root_menu_items()
        menu_width = max(
            (
                self.font.size(self._root_item_label(key))[0]
                + (48 if key == "fullscreen" else 30)
                for key, _, _ in items
                if key != "separator"
            ),
            default=170,
        )
        menu_width = max(170, menu_width)
        x = self.top_rects[self.open_menu].left
        x = min(x, max(0, self.width - menu_width))
        y = self.BAR_HEIGHT
        self.root_rows = {}
        for key, height, _ in items:
            if key != "separator":
                self.root_rows[key] = pygame.Rect(x, y, menu_width, height)
            y += height
        self.menu_rect = pygame.Rect(x, self.BAR_HEIGHT, menu_width, y - self.BAR_HEIGHT)

        self.submenu_rows = {}
        self.submenu_rect = None
        if self.open_menu != "settings" or self.open_submenu is None:
            return

        parent_key = {
            "midi": "keyboard",
            "output": "output",
            "language": "language",
            "resolution": "resolution",
        }[self.open_submenu]
        parent_rect = self.root_rows[parent_key]
        child_items = self._submenu_items()
        child_width = max(
            (self.font.size(label)[0] + 38 for _, label in child_items),
            default=190,
        )
        child_width = max(190, min(child_width, self.width - 8))
        child_x = parent_rect.right
        if child_x + child_width > self.width:
            child_x = max(0, self.menu_rect.left - child_width)
        child_y = min(
            parent_rect.top,
            max(0, self.height - len(child_items) * self.ITEM_HEIGHT),
        )
        y = child_y
        for key, _ in child_items:
            self.submenu_rows[key] = pygame.Rect(child_x, y, child_width, self.ITEM_HEIGHT)
            y += self.ITEM_HEIGHT
        self.submenu_rect = pygame.Rect(child_x, child_y, child_width, y - child_y)

    def _submenu_items(self):
        if self.open_submenu == "midi":
            if not self.midi_ports:
                return [("none", tr(self.language, "no_midi_ports"))]
            return [
                (
                    "port:" + name,
                    ("[x] " if name == self.selected_port else "[ ] ") + name,
                )
                for name in self.midi_ports
            ]
        if self.open_submenu == "output":
            return [
                (
                    "output:none",
                    ("[x] " if self.midi_file_output == "none" else "[ ] ")
                    + tr(self.language, "midi_output_none"),
                ),
                (
                    "output:PianoteqIn",
                    ("[x] " if self.midi_file_output == "PianoteqIn" else "[ ] ")
                    + "PianoteqIn",
                ),
            ]
        if self.open_submenu == "resolution":
            return [
                (
                    f"resolution:{width}x{height}",
                    ("[x] " if (width, height) == self.selected_resolution else "[ ] ")
                    + f"{width} x {height}",
                )
                for width, height in self.resolution_options
            ]
        return [
            ("language:fr", tr(self.language, "french")),
            ("language:en", tr(self.language, "english")),
        ]

    def _draw_root_menu(self, surface):
        if self.menu_rect is None:
            return
        pygame.draw.rect(surface, (31, 31, 45), self.menu_rect, border_radius=4)
        pygame.draw.rect(surface, (85, 85, 110), self.menu_rect, 1, border_radius=4)

        for key, rect in self.root_rows.items():
            label_color = (
                (130, 190, 255)
                if key == "about_loopmidi"
                else (235, 235, 245)
            )
            label = self.font.render(self._root_item_label(key), True, label_color)
            if key == "fullscreen":
                checkbox = pygame.Rect(rect.x + 12, rect.y + 8, 16, 16)
                pygame.draw.rect(
                    surface,
                    (190, 190, 205),
                    checkbox,
                    1,
                    border_radius=2,
                )
                if self.fullscreen:
                    pygame.draw.lines(
                        surface,
                        (100, 220, 150),
                        False,
                        (
                            (checkbox.x + 3, checkbox.y + 8),
                            (checkbox.x + 6, checkbox.y + 11),
                            (checkbox.x + 13, checkbox.y + 4),
                        ),
                        2,
                    )
                surface.blit(label, (rect.x + 36, rect.y + 7))
            else:
                surface.blit(label, (rect.x + 12, rect.y + 7))
                if key == "about_loopmidi":
                    pygame.draw.line(
                        surface,
                        label_color,
                        (rect.x + 12, rect.y + 25),
                        (rect.x + 12 + label.get_width(), rect.y + 25),
                    )

        if self.open_menu == "file":
            separator_y = self.root_rows["quit"].top - 5
            pygame.draw.line(
                surface,
                (75, 75, 95),
                (self.menu_rect.x + 8, separator_y),
                (self.menu_rect.right - 8, separator_y),
                1,
            )

    def _draw_submenu(self, surface):
        if self.submenu_rect is None:
            return
        pygame.draw.rect(surface, (31, 31, 45), self.submenu_rect, border_radius=4)
        pygame.draw.rect(surface, (85, 85, 110), self.submenu_rect, 1, border_radius=4)
        for key, rect in self.submenu_rows.items():
            disabled = key == "none"
            color = (145, 145, 155) if disabled else (235, 235, 245)
            label = self.font.render(dict(self._submenu_items())[key], True, color)
            surface.blit(label, (rect.x + 12, rect.y + 7))

    def _close_menus(self):
        self.open_menu = None
        self.open_submenu = None
        self.menu_rect = None
        self.submenu_rect = None
        self.root_rows = {}
        self.submenu_rows = {}
