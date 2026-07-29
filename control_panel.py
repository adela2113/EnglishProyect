# control_panel.py
"""
Responsable UNICO del panel lateral de controles (el espacio libre que
queda arriba del recuadro de la camara): elegir voz, elegir velocidad y
leer el texto completo. Compone varios HoverButton y sabe donde
dibujarlos; no sabe nada de camara, de reconocimiento de manos ni de
texto-a-voz (eso lo maneja app.py conectando las acciones que este
panel devuelve).

Nota: la seleccion de texto (predeterminado / archivo / pegado) ya no
vive aqui ni se hace por consola: el boton "Cambiar texto" de este panel
abre la pantalla superpuesta de content_selector.py, DENTRO de la misma
ventana de pygame. Los botones de "Cargar archivo" y "Pegar texto" que
en una version anterior vivian sueltos en este panel se quitaron porque
dependian de abrir ventanas de Windows/Tkinter por encima de pygame, que
resultaban poco confiables controladas con la mano; ahora todo el flujo
usa los mismos HoverButton (y la misma logica de "sostener para
confirmar") que el resto del programa.
"""

import pygame

import config
from ui_widgets import HoverButton


class ControlPanel:
    def __init__(self, rect):
        self.rect = pygame.Rect(rect)

        pad = 14
        btn_h = 46
        gap = 14
        x = self.rect.x + pad
        w = self.rect.width - 2 * pad
        y = self.rect.y + 50

        self.btn_voice = HoverButton(
            (x, y, w, btn_h), "Voz: Femenina", "toggle_voice",
            config.COLOR_BTN_VOICE_BG, config.COLOR_BTN_VOICE_HOV, hold_ms=config.HOLD_MS_VOICE_TOGGLE,
        )
        y += btn_h + gap

        minus_w, plus_w = 58, 58
        self.btn_speed_minus = HoverButton(
            (x, y, minus_w, btn_h), "-", "speed_minus",
            config.COLOR_BTN_SPEED_BG, config.COLOR_BTN_SPEED_HOV, hold_ms=config.HOLD_MS_SPEED_STEP,
        )
        self.btn_speed_plus = HoverButton(
            (x + w - plus_w, y, plus_w, btn_h), "+", "speed_plus",
            config.COLOR_BTN_SPEED_BG, config.COLOR_BTN_SPEED_HOV, hold_ms=config.HOLD_MS_SPEED_STEP,
        )
        self.speed_label_rect = pygame.Rect(x + minus_w + 6, y, w - minus_w - plus_w - 12, btn_h)
        self._speed_label = "Normal"
        y += btn_h + gap

        self.btn_read_all = HoverButton(
            (x, y, w, btn_h), "Leer todo el texto", "read_all",
            config.COLOR_BTN_READALL_BG, config.COLOR_BTN_READALL_HOV, hold_ms=config.HOLD_MS_READ_ALL,
        )
        y += btn_h + gap

        self.btn_change_text = HoverButton(
            (x, y, w, btn_h), "Cambiar texto", "change_text",
            config.COLOR_BTN_CHANGE_BG, config.COLOR_BTN_CHANGE_HOV, hold_ms=config.HOLD_MS_CHANGE_TEXT,
        )
        y += btn_h + gap + 6

        self.gesture_status_rect = pygame.Rect(x, y, w, 30)
        self._gesture_text = None
        y += 34

        # Leyenda fija de las 3 senas de mano (antes no estaban
        # indicadas en ningun lado de la interfaz). Se usa texto plano
        # con un punto de color en vez de emojis: los emojis no siempre
        # se renderizan bien con pygame.font.SysFont en todos los
        # sistemas, y una demo en concurso no se puede arriesgar a
        # mostrar cuadros vacios en su lugar.
        self._legend_line_h = 24
        self.legend_lines = [
            (config.COLOR_BTN_NAV_BG, "Seña de Paz = Siguiente"),
            (config.COLOR_BTN_VOICE_BG, "Seña de Like = Anterior"),
            (config.COLOR_BTN_READALL_ACTIVE, "Palma abierta = Detener lectura"),
        ]
        self.legend_rect = pygame.Rect(x, y, w, self._legend_line_h * len(self.legend_lines))

        self._status_text = None
        self._status_color = config.COLOR_STATUS_OK
        self._status_until_ms = 0

        self._all_buttons = [
            self.btn_voice, self.btn_speed_minus, self.btn_speed_plus, self.btn_read_all,
            self.btn_change_text,
        ]

    # ------------------------------------------------------------------
    # Estado visual dinamico (etiquetas que cambian segun el motor de voz)
    # ------------------------------------------------------------------
    def set_voice_label(self, gender_label: str):
        self.btn_voice.set_label(f"Voz: {gender_label}")

    def set_voice_enabled(self, enabled: bool):
        self.btn_voice.set_enabled(enabled)

    def set_speed_label(self, label: str):
        self._speed_label = label

    def set_reading_all(self, is_reading: bool):
        if is_reading:
            self.btn_read_all.set_label("Detener lectura")
            self.btn_read_all.bg_color = config.COLOR_BTN_READALL_ACTIVE
            self.btn_read_all.hover_color = config.COLOR_BTN_READALL_ACTIVE
        else:
            self.btn_read_all.set_label("Leer todo el texto")
            self.btn_read_all.bg_color = config.COLOR_BTN_READALL_BG
            self.btn_read_all.hover_color = config.COLOR_BTN_READALL_HOV

    def set_gesture_message(self, text):
        self._gesture_text = text

    def set_status_message(self, text, ok=True, visible_ms=2600):
        """Muestra un mensaje temporal (por ejemplo, si el motor de voz
        no pudo iniciarse)."""
        self._status_text = text
        self._status_color = config.COLOR_STATUS_OK if ok else config.COLOR_STATUS_ERROR
        self._status_until_ms = pygame.time.get_ticks() + visible_ms

    # ------------------------------------------------------------------
    # Entrada (puntero de mano o mouse)
    # ------------------------------------------------------------------
    def is_pointer_over_any(self, pointer_pos):
        return any(btn.is_hovered(pointer_pos) for btn in self._all_buttons)

    def update_by_hover(self, pointer_pos, now_ms):
        for btn in self._all_buttons:
            action = btn.try_trigger_by_hover(pointer_pos, now_ms)
            if action:
                return action
        return None

    def update_by_click(self, click_pos):
        for btn in self._all_buttons:
            action = btn.try_trigger_by_click(click_pos)
            if action:
                return action
        return None

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def draw(self, surface, font_title, font_btn, font_small, pointer_pos):
        pygame.draw.rect(surface, config.COLOR_CARD_BG, self.rect, border_radius=20)
        pygame.draw.rect(surface, config.COLOR_CARD_BORDER, self.rect, width=2, border_radius=20)

        title = font_title.render("Panel de control", True, config.COLOR_CARD_TITLE)
        surface.blit(title, (self.rect.x + 16, self.rect.y + 12))

        for btn in self._all_buttons:
            btn.draw(surface, font_btn, pointer_pos)

        speed_surf = font_small.render(self._speed_label, True, config.COLOR_CARD_TITLE)
        surface.blit(speed_surf, speed_surf.get_rect(center=self.speed_label_rect.center))

        status_active = self._status_text and pygame.time.get_ticks() < self._status_until_ms
        if status_active:
            status_surf = font_small.render(self._status_text, True, self._status_color)
            surface.blit(status_surf, status_surf.get_rect(center=self.gesture_status_rect.center))
        elif self._gesture_text:
            gest_surf = font_small.render(self._gesture_text, True, config.COLOR_GESTURE_FLASH)
            surface.blit(gest_surf, gest_surf.get_rect(center=self.gesture_status_rect.center))

        self._draw_legend(surface, font_small)

    def _draw_legend(self, surface, font_small):
        pygame.draw.line(
            surface, config.COLOR_CARD_BORDER,
            (self.legend_rect.x, self.legend_rect.y - 6),
            (self.legend_rect.x + self.legend_rect.width, self.legend_rect.y - 6), 1,
        )
        row_y = self.legend_rect.y
        for dot_color, text in self.legend_lines:
            dot_center = (self.legend_rect.x + 6, row_y + self._legend_line_h // 2 - 4)
            pygame.draw.circle(surface, dot_color, dot_center, 5)
            line_surf = font_small.render(text, True, config.COLOR_CARD_TITLE)
            surface.blit(line_surf, (self.legend_rect.x + 16, row_y))
            row_y += self._legend_line_h
