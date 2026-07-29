# text_panel.py
"""
Responsable UNICO del "pizarron" de texto: paginar el parrafo, dibujar
las palabras, detectar sobre cual palabra esta el puntero y resaltar la
palabra que se este leyendo (ya sea por hover o por lectura completa).
"""

import pygame

import config
from layout import fit_paragraph_font, offset_layout


class TextPanel:
    def __init__(self, rect, full_paragraph):
        self.rect = rect
        self.hovered_index = None
        self.current_page = 0
        self.pages_data = []
        self.word_font = None
        self._paginate(full_paragraph)

    def reload_text(self, new_paragraph):
        """Reemplaza el texto que se esta mostrando por uno nuevo (usado
        cuando el usuario elige un archivo o escribe/pega su propio texto
        desde content_selector), sin tener que cerrar y volver a abrir el
        programa. Vuelve siempre a la primera pagina."""
        self.current_page = 0
        self.hovered_index = None
        self._paginate(new_paragraph)

    def _paginate(self, full_paragraph):
        """Calcula el tamano de letra y reparte el texto en paginas segun
        el espacio disponible. Es la misma logica que antes vivia solo en
        __init__; ahora es un metodo aparte para poder repetirla cada vez
        que el texto cambia (ver reload_text)."""
        raw_words = full_paragraph.split()
        usable_width = self.rect.width - (2 * config.PANEL_MARGIN)

        self.word_font, _ = fit_paragraph_font(
            full_paragraph, usable_width, self.rect.height,
            config.FONT_FAMILY, config.WORD_MIN_SIZE, config.WORD_MAX_SIZE,
        )

        current_chunk = []
        line_height = self.word_font.get_height() + 16
        self.pages_data = []

        for word in raw_words:
            test_chunk = current_chunk + [word]
            _, total_h = self._measure_temporary_layout(test_chunk, usable_width, line_height)

            if total_h > self.rect.height - config.PANEL_MARGIN:
                self.pages_data.append(current_chunk)
                current_chunk = [word]
            else:
                current_chunk = test_chunk

        if current_chunk:
            self.pages_data.append(current_chunk)

        if not self.pages_data:
            self.pages_data = [["..."]]

        self._build_page_layout()

    def _measure_temporary_layout(self, words, max_width, line_height):
        x, y = 0, 0
        for word in words:
            w, _ = self.word_font.size(word)
            if x > 0 and x + w > max_width:
                x = 0
                y += line_height
            x += w + 10
        return y, (y + line_height + config.PANEL_MARGIN)

    def _build_page_layout(self):
        words_of_page = self.pages_data[self.current_page]
        line_height = self.word_font.get_height() + 16
        x, y = 0, 0
        raw_layout = []

        for word in words_of_page:
            w, h = self.word_font.size(word)
            if x > 0 and x + w > (self.rect.width - (2 * config.PANEL_MARGIN)):
                x = 0
                y += line_height
            raw_layout.append({"word": word, "rect": pygame.Rect(x, y, w, h)})
            x += w + 10

        self.word_layout = offset_layout(
            raw_layout,
            self.rect.x + config.PANEL_MARGIN,
            self.rect.y + config.PANEL_MARGIN,
        )

    def next_page(self):
        if self.current_page < len(self.pages_data) - 1:
            self.current_page += 1
            self.hovered_index = None
            self._build_page_layout()

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.hovered_index = None
            self._build_page_layout()

    def current_words(self):
        """Palabras (en orden) de la pagina que se esta mostrando ahora;
        usado por la lectura completa del texto."""
        return list(self.pages_data[self.current_page])

    def highlight_word(self, index):
        if 0 <= index < len(self.word_layout):
            self.hovered_index = index

    def clear_highlight(self):
        self.hovered_index = None

    def check_collision(self, pointer_pos):
        new_hover = None
        if pointer_pos and self.rect.collidepoint(pointer_pos):
            for i, item in enumerate(self.word_layout):
                if item["rect"].collidepoint(pointer_pos):
                    new_hover = i
                    break

        if new_hover != self.hovered_index:
            self.hovered_index = new_hover
            if new_hover is not None:
                return self.word_layout[new_hover]["word"]
        return None

    def draw(self, surface):
        pygame.draw.rect(surface, config.COLOR_DIVIDER, self.rect.move(0, 10), border_radius=24)
        pygame.draw.rect(surface, config.COLOR_PANEL, self.rect, border_radius=24)

        for i, item in enumerate(self.word_layout):
            if i == self.hovered_index:
                bubble = item["rect"].inflate(16, 10)
                pygame.draw.rect(surface, config.COLOR_HIGHLIGHT_SHD, bubble.move(0, 3), border_radius=12)
                pygame.draw.rect(surface, config.COLOR_HIGHLIGHT_BG, bubble, border_radius=12)
                surf = self.word_font.render(item["word"], True, config.COLOR_HIGHLIGHT_TXT)
            else:
                surf = self.word_font.render(item["word"], True, config.COLOR_TEXT)
            surface.blit(surf, item["rect"].topleft)

        pygame.draw.rect(surface, config.COLOR_PANEL_BORDER, self.rect, width=3, border_radius=24)
