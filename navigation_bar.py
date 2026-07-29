# navigation_bar.py
"""
Responsable UNICO de los botones de pagina (Anterior / Siguiente) en el
encabezado. Usa HoverButton para no repetir logica de deteccion de
hover/cooldown (esa logica ya vive una sola vez en ui_widgets.py).
"""

import pygame

import config
from ui_widgets import HoverButton


class NavigationBar:
    def __init__(self, width):
        btn_w, btn_h = 130, 45
        self.btn_prev = HoverButton(
            rect=(width - 320, 35, btn_w, btn_h),
            label="< Anterior", action="prev",
            bg_color=config.COLOR_BTN_NAV_BG, hover_color=config.COLOR_BTN_NAV_HOV,
            text_color=config.COLOR_BTN_NAV_TXT, cooldown_ms=config.PAGE_BUTTON_COOLDOWN_MS,
        )
        self.btn_next = HoverButton(
            rect=(width - 170, 35, btn_w, btn_h),
            label="Siguiente >", action="next",
            bg_color=config.COLOR_BTN_NAV_BG, hover_color=config.COLOR_BTN_NAV_HOV,
            text_color=config.COLOR_BTN_NAV_TXT, cooldown_ms=config.PAGE_BUTTON_COOLDOWN_MS,
        )
        self.buttons = [self.btn_prev, self.btn_next]

    def is_pointer_over_any(self, pointer_pos):
        return any(btn.is_hovered(pointer_pos) for btn in self.buttons)

    def update_by_hover(self, pointer_pos, now_ms):
        for btn in self.buttons:
            action = btn.try_trigger_by_hover(pointer_pos, now_ms)
            if action:
                return action
        return None

    def update_by_click(self, click_pos):
        for btn in self.buttons:
            action = btn.try_trigger_by_click(click_pos)
            if action:
                return action
        return None

    def draw(self, surface, font, pointer_pos):
        for btn in self.buttons:
            btn.draw(surface, font, pointer_pos)
