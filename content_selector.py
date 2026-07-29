# content_selector.py
"""
Responsable UNICO de la pantalla superpuesta ("overlay") con la que el
usuario elige el texto a leer: el cuento predeterminado, un archivo
(.txt/.docx/.pdf) o texto escrito/pegado a mano. Todo ocurre DENTRO de
la ventana de pygame, con sus propios botones (HoverButton, igual que el
resto del programa) y una caja de texto propia (TextInputBox); ya no se
usa la consola ni ventanas externas de Windows/Tkinter, que dependian de
que esa ventana externa tuviera el foco y resultaban poco confiables
controladas con la mano.

Esta clase NO duplica la logica de buscar o leer archivos: la reutiliza
de content_loader.py (unico responsable de "conseguir texto"). Aqui solo
vive el COMO SE MUESTRA y SE ELIGE ese texto en pantalla.
"""

import os

import pygame

import config
import content_loader
from ui_widgets import HoverButton, TextInputBox

STATE_MENU = "menu"
STATE_BROWSE = "browse"
STATE_PASTE = "paste"

_MAX_FILES_SHOWN = 6


class ContentSelector:
    def __init__(self, screen_size, font_title, font_btn, font_small, font_text):
        self.screen_w, self.screen_h = screen_size
        self.font_title = font_title
        self.font_btn = font_btn
        self.font_small = font_small

        self.is_open = False
        self.state = STATE_MENU
        self.status_message = None
        self.status_ok = True

        # 'text' -> el texto escrito/pegado ES el contenido a leer.
        # 'path' -> el texto escrito/pegado es la RUTA de un archivo.
        self._paste_mode = "text"

        panel_w, panel_h = 640, 460
        self.panel_rect = pygame.Rect(
            (self.screen_w - panel_w) // 2, (self.screen_h - panel_h) // 2, panel_w, panel_h,
        )

        self._menu_buttons = []
        self._browse_buttons = []
        self._file_candidates = []
        self._total_files_found = 0

        self.text_box = TextInputBox(self._paste_box_rect(), font_text)
        self._paste_buttons = []

        self._build_menu_buttons()
        self._build_paste_buttons()

    # ------------------------------------------------------------------
    # Apertura / cierre
    # ------------------------------------------------------------------
    def open(self):
        self.is_open = True
        self.state = STATE_MENU
        self.status_message = None

    def close(self):
        self.is_open = False
        self.text_box.deactivate()

    # ------------------------------------------------------------------
    # Construccion de botones
    # ------------------------------------------------------------------
    def _paste_box_rect(self):
        return (
            self.panel_rect.x + 40, self.panel_rect.y + 96,
            self.panel_rect.width - 80, 230,
        )

    def _build_menu_buttons(self):
        x = self.panel_rect.x + 40
        w = self.panel_rect.width - 80
        y = self.panel_rect.y + 110
        h = 56
        gap = 16

        specs = [
            ("Usar el cuento predeterminado", "use_default",
             config.COLOR_BTN_NAV_BG, config.COLOR_BTN_NAV_HOV),
            ("Cargar un archivo (.txt, .docx, .pdf)", "browse_file",
             config.COLOR_BTN_VOICE_BG, config.COLOR_BTN_VOICE_HOV),
            ("Escribir o pegar mi texto", "paste_text",
             config.COLOR_BTN_READALL_BG, config.COLOR_BTN_READALL_HOV),
        ]
        for label, action, bg, hov in specs:
            self._menu_buttons.append(
                HoverButton((x, y, w, h), label, action, bg, hov, hold_ms=config.HOLD_MS_MENU_OPTION)
            )
            y += h + gap

        y += 8
        self._menu_buttons.append(
            HoverButton((x, y, w, 46), "Cerrar", "close", (100, 100, 116), (75, 75, 90), hold_ms=config.HOLD_MS_CANCEL)
        )

    def _build_paste_buttons(self):
        box_x, box_y, box_w, box_h = self._paste_box_rect()
        btn_y = box_y + box_h + 20
        btn_w = (box_w - 20) // 2
        self._paste_buttons = [
            HoverButton(
                (box_x, btn_y, btn_w, 50), "Aceptar", "confirm_paste",
                config.COLOR_BTN_READALL_BG, config.COLOR_BTN_READALL_HOV, hold_ms=config.HOLD_MS_CONFIRM,
            ),
            HoverButton(
                (box_x + btn_w + 20, btn_y, btn_w, 50), "Cancelar", "cancel",
                (100, 100, 116), (75, 75, 90), hold_ms=config.HOLD_MS_CANCEL,
            ),
        ]

    def _build_browse_buttons(self):
        all_candidates = content_loader.find_nearby_readable_files()
        self._file_candidates = all_candidates
        self._total_files_found = len(all_candidates)
        self._browse_buttons = []

        x = self.panel_rect.x + 40
        w = self.panel_rect.width - 80
        y = self.panel_rect.y + 100
        h = 42
        gap = 10

        for i, (path, label) in enumerate(self._file_candidates[:_MAX_FILES_SHOWN]):
            display = f"{os.path.basename(path)}   [{label}]"
            self._browse_buttons.append(
                HoverButton((x, y, w, h), display, f"file:{i}",
                            config.COLOR_BTN_VOICE_BG, config.COLOR_BTN_VOICE_HOV, hold_ms=config.HOLD_MS_MENU_OPTION)
            )
            y += h + gap

        self._browse_buttons.append(
            HoverButton((x, y, w, 42), "Escribir la ruta de otro archivo", "manual_path",
                        config.COLOR_BTN_CHANGE_BG, config.COLOR_BTN_CHANGE_HOV, hold_ms=config.HOLD_MS_MENU_OPTION)
        )
        y += 42 + gap
        self._browse_buttons.append(
            HoverButton((x, y, w, 44), "Cancelar", "cancel", (100, 100, 116), (75, 75, 90), hold_ms=config.HOLD_MS_CANCEL)
        )

    # ------------------------------------------------------------------
    # Entrada (puntero de mano/mouse y teclado)
    # ------------------------------------------------------------------
    def _active_buttons(self):
        if self.state == STATE_MENU:
            return self._menu_buttons
        if self.state == STATE_BROWSE:
            return self._browse_buttons
        if self.state == STATE_PASTE:
            return self._paste_buttons
        return []

    def update(self, now_ms):
        if self.is_open and self.state == STATE_PASTE:
            self.text_box.update(now_ms)

    def update_by_hover(self, pointer_pos, now_ms):
        if not self.is_open:
            return None
        for btn in self._active_buttons():
            action = btn.try_trigger_by_hover(pointer_pos, now_ms)
            if action:
                return self._handle_action(action)
        return None

    def update_by_click(self, click_pos):
        if not self.is_open:
            return None
        for btn in self._active_buttons():
            action = btn.try_trigger_by_click(click_pos)
            if action:
                return self._handle_action(action)
        return None

    def handle_key_event(self, event):
        """Eventos de teclado (TEXTINPUT/KEYDOWN): solo se usan cuando la
        caja de texto esta activa (escribir o pegar con Ctrl+V)."""
        if self.is_open and self.state == STATE_PASTE:
            self.text_box.handle_event(event)

    # ------------------------------------------------------------------
    # Logica de acciones -> retorna el texto final elegido, o None si
    # todavia se esta navegando dentro del selector.
    # ------------------------------------------------------------------
    def _handle_action(self, action):
        if action == "use_default":
            self.close()
            return content_loader.DEFAULT_PARAGRAPH

        if action == "browse_file":
            self._build_browse_buttons()
            self.state = STATE_BROWSE
            return None

        if action == "paste_text":
            self._paste_mode = "text"
            self.text_box.activate()
            self.state = STATE_PASTE
            return None

        if action == "manual_path":
            self._paste_mode = "path"
            self.text_box.activate()
            self.state = STATE_PASTE
            return None

        if action == "cancel":
            self.state = STATE_MENU
            self.text_box.deactivate()
            return None

        if action == "close":
            self.close()
            return None

        if action == "confirm_paste":
            return self._confirm_paste()

        if action.startswith("file:"):
            return self._load_selected_file(action)

        return None

    def _confirm_paste(self):
        raw_text = self.text_box.text.strip()
        self.text_box.deactivate()

        if not raw_text:
            self.status_message = "No escribiste ni pegaste ningun texto."
            self.status_ok = False
            self.state = STATE_MENU
            return None

        if self._paste_mode == "path":
            path = raw_text.strip('"')
            text, error = content_loader.load_any_supported_file(path)
            if error:
                self.status_message = error
                self.status_ok = False
                self.state = STATE_MENU
                return None
            self.close()
            return text

        self.close()
        return raw_text

    def _load_selected_file(self, action):
        index = int(action.split(":", 1)[1])
        path, _ = self._file_candidates[index]
        text, error = content_loader.load_any_supported_file(path)
        if error:
            self.status_message = error
            self.status_ok = False
            self.state = STATE_MENU
            return None
        self.close()
        return text

    # ------------------------------------------------------------------
    # Ayuda de dibujo
    # ------------------------------------------------------------------
    def _draw_wrapped_lines(self, surface, text, color, top_y):
        """Parte 'text' en varias lineas cortas para que quepa dentro del
        ancho del panel (en vez de una sola linea larga que se saldria
        del recuadro), y las dibuja una debajo de otra empezando en
        top_y."""
        max_width = self.panel_rect.width - 80
        words = text.split(" ")
        lines, current = [], ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if self.font_small.size(candidate)[0] > max_width and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)

        y = top_y
        for line in lines:
            surf = self.font_small.render(line, True, color)
            surface.blit(surf, (self.panel_rect.x + 40, y))
            y += 18

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def draw(self, surface, pointer_pos):
        if not self.is_open:
            return

        dim = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
        dim.fill((15, 15, 30, 190))
        surface.blit(dim, (0, 0))

        pygame.draw.rect(surface, (255, 255, 255), self.panel_rect, border_radius=20)
        pygame.draw.rect(surface, config.COLOR_PANEL_BORDER, self.panel_rect, width=3, border_radius=20)

        titles = {
            STATE_MENU: "Elige el texto a leer",
            STATE_BROWSE: "Elige un archivo",
            STATE_PASTE: "Escribe la ruta del archivo" if self._paste_mode == "path"
                         else "Escribe o pega tu texto (Ctrl+V)",
        }
        title_surf = self.font_title.render(titles[self.state], True, config.COLOR_CARD_TITLE)
        surface.blit(title_surf, (self.panel_rect.x + 30, self.panel_rect.y + 24))

        for btn in self._active_buttons():
            btn.draw(surface, self.font_btn, pointer_pos)

        if self.state == STATE_BROWSE:
            locations = content_loader.search_locations_summary()

            if not self._file_candidates:
                self._draw_wrapped_lines(
                    surface, f"No se encontro ningun archivo compatible en: {locations}.",
                    config.COLOR_STATUS_ERROR, top_y=self.panel_rect.y + 96,
                )
            else:
                lines = [f"Buscando en: {locations}."]
                if self._total_files_found > len(self._file_candidates[:_MAX_FILES_SHOWN]):
                    lines.append(
                        f"Mostrando {_MAX_FILES_SHOWN} de {self._total_files_found} encontrados; "
                        "si el tuyo no aparece, usa 'Escribir la ruta de otro archivo'."
                    )
                bottom_y = self.panel_rect.bottom - 18 - (len(lines) * 18)
                self._draw_wrapped_lines(surface, " ".join(lines), config.COLOR_CARD_TITLE, top_y=bottom_y)

        if self.state == STATE_PASTE:
            self.text_box.draw(surface)

        if self.status_message and self.state == STATE_MENU:
            color = config.COLOR_STATUS_OK if self.status_ok else config.COLOR_STATUS_ERROR
            msg_surf = self.font_small.render(self.status_message, True, color)
            surface.blit(msg_surf, (self.panel_rect.x + 40, self.panel_rect.bottom - 30))
