# ui_widgets.py
"""
Widgets de interfaz reutilizables.

HoverButton encapsula TODO lo que necesita un boton controlado por el
puntero de mano: su rectangulo, su color, su tiempo de espera propio
("dwell time": cuantos milisegundos hay que sostener el puntero encima
para confirmar la accion), un anillo de progreso que se dibuja mientras
se sostiene, y su logica de "armado" para no repetirse solo. Antes esta
logica estaba repetida y mezclada dentro de app.py; ahora es una sola
clase reutilizada por la barra de navegacion y por el panel de control
lateral (principio POO: encapsulamiento + reutilizacion).

Por que "dwell time" y no "cooldown":
Con el diseno anterior el boton se disparaba apenas el puntero lo
tocaba, y volvia a dispararse solo cada "cooldown_ms" mientras la mano
siguiera encima. Eso provocaba que, por ejemplo, el boton de "Leer
todo el texto" se detuviera y volviera a arrancar solo, o que al cerrar
el dialogo de "Cargar archivo" / "Pegar texto" se volviera a abrir de
inmediato porque la mano seguia sobre el boton. Ahora el boton exige
sostener el puntero encima un tiempo minimo (con feedback visual de
progreso) y, una vez disparado, queda "desarmado" hasta que el puntero
salga del boton y vuelva a entrar. Esto imita el "dwell click" tipico
de las interfaces de accesibilidad manos-libres.
"""

import pygame

try:
    import pygame.scrap as scrap
    _SCRAP_IMPORT_OK = True
except Exception:
    scrap = None
    _SCRAP_IMPORT_OK = False


class HoverButton:
    """Boton que se activa cuando el puntero (dedo o mouse) permanece
    encima el tiempo suficiente (hold_ms), mostrando un anillo de
    progreso mientras tanto. Evita disparos repetidos accidentales
    exigiendo que el puntero salga y vuelva a entrar para re-disparar."""

    def __init__(self, rect, label, action, bg_color, hover_color,
                 text_color=(255, 255, 255), hold_ms=900, enabled=True,
                 cooldown_ms=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        # 'cooldown_ms' se mantiene como alias por compatibilidad con
        # llamadas antiguas, pero ahora representa el tiempo de espera
        # sostenida (dwell time) necesario para confirmar la accion.
        self.hold_ms = cooldown_ms if cooldown_ms is not None else hold_ms
        self.enabled = enabled

        self._hover_start_ms = None
        self._fired = False
        self.progress = 0.0  # 0.0 a 1.0, usado para dibujar el anillo

    def set_label(self, new_label):
        self.label = new_label

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        if not enabled:
            self._reset_hover_state()

    def is_hovered(self, pointer_pos):
        return bool(pointer_pos) and self.enabled and self.rect.collidepoint(pointer_pos)

    def _reset_hover_state(self):
        self._hover_start_ms = None
        self._fired = False
        self.progress = 0.0

    def try_trigger_by_hover(self, pointer_pos, now_ms):
        """Debe llamarse una vez por cuadro. Devuelve self.action SOLO
        la primera vez que el puntero completa hold_ms sostenido encima
        del boton. Mientras tanto actualiza self.progress (0..1) para
        que draw() pueda mostrar el anillo de avance. Si el puntero sale
        del boton, se reinicia todo: hay que volver a entrar y sostener
        de nuevo para disparar otra vez (no se repite solo)."""
        if not self.is_hovered(pointer_pos):
            self._reset_hover_state()
            return None

        if self._hover_start_ms is None:
            self._hover_start_ms = now_ms

        elapsed = now_ms - self._hover_start_ms
        self.progress = min(1.0, elapsed / self.hold_ms) if self.hold_ms > 0 else 1.0

        if self._fired:
            return None

        if elapsed >= self.hold_ms:
            self._fired = True
            return self.action

        return None

    def try_trigger_by_click(self, click_pos):
        """Disparo inmediato por click de mouse real (accion deliberada
        del usuario, no necesita tiempo de espera)."""
        if self.enabled and click_pos and self.rect.collidepoint(click_pos):
            return self.action
        return None

    def draw(self, surface, font, pointer_pos=None, disabled_color=(203, 213, 225)):
        hovered = self.is_hovered(pointer_pos)
        if not self.enabled:
            color = disabled_color
        else:
            color = self.hover_color if hovered else self.bg_color
        pygame.draw.rect(surface, color, self.rect, border_radius=12)

        if hovered and self.enabled and not self._fired and self.progress > 0:
            self._draw_progress_ring(surface)

        text_surf = font.render(self.label, True, self.text_color)
        surface.blit(text_surf, text_surf.get_rect(center=self.rect.center))

    def _draw_progress_ring(self, surface):
        """Dibuja una barra de progreso fina en el borde inferior del
        boton, para que el usuario vea cuanto falta para que se
        confirme la accion (feedback esencial en control manos-libres).
        Se usan colores solidos (no alpha) porque pygame.draw ignora el
        canal alfa sobre superficies normales sin SRCALPHA."""
        bar_h = 5
        track_color = (255, 255, 255)
        fill_color = (17, 24, 39)  # gris casi negro, buen contraste sobre cualquier boton
        bar_rect = pygame.Rect(self.rect.x, self.rect.bottom - bar_h, self.rect.width, bar_h)
        pygame.draw.rect(surface, track_color, bar_rect, border_radius=3)
        filled_w = max(0, int(self.rect.width * self.progress))
        if filled_w > 0:
            fill_rect = pygame.Rect(self.rect.x, self.rect.bottom - bar_h, filled_w, bar_h)
            pygame.draw.rect(surface, fill_color, fill_rect, border_radius=3)


class TextInputBox:
    """Caja de texto multilinea que vive DENTRO de la ventana de pygame:
    permite escribir con el teclado o pegar con Ctrl+V, sin abrir ninguna
    ventana de Windows/Tkinter por encima del juego (que era la causa de
    que "Pegar texto" fallara antes: dependia de que esa ventana externa
    tuviera el foco).

    Usa los eventos nativos de pygame/SDL:
    - pygame.key.start_text_input() activa el modo de entrada de texto.
    - El evento TEXTINPUT entrega lo que el usuario ESCRIBE tecla por
      tecla.
    - Ctrl+V (pegar) y Ctrl+C (copiar) NO se dejan en manos del TEXTINPUT
      automatico de SDL, porque en algunos equipos ese pegado automatico
      no llega a dispararse (dependia de que SDL generara el TEXTINPUT
      por si solo, y eso no es confiable en todos los sistemas). En vez
      de eso, aqui se leen/escriben directamente con pygame.scrap, que es
      el portapapeles real del sistema operativo, asi que Ctrl+V y Ctrl+C
      funcionan siempre igual sin importar el equipo.
    """

    def __init__(self, rect, font, max_chars=6000):
        self.rect = pygame.Rect(rect)
        self.font = font
        self.max_chars = max_chars
        self.text = ""
        self.active = False
        self._cursor_visible = True
        self._cursor_blink_ms = 0
        self._scrap_ready = False

    def activate(self):
        self.text = ""
        self.active = True
        self._cursor_visible = True
        self._cursor_blink_ms = 0
        pygame.key.start_text_input()
        pygame.key.set_text_input_rect(self.rect)

    def deactivate(self):
        self.active = False
        pygame.key.stop_text_input()

    def handle_event(self, event):
        if not self.active:
            return

        if event.type == pygame.KEYDOWN:
            mods = pygame.key.get_mods()
            ctrl_held = bool(mods & (pygame.KMOD_CTRL | pygame.KMOD_META))

            if ctrl_held and event.key == pygame.K_v:
                self._paste_from_clipboard()
                return
            if ctrl_held and event.key == pygame.K_c:
                self._copy_to_clipboard()
                return
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
                return
            if event.key == pygame.K_RETURN:
                if len(self.text) < self.max_chars:
                    self.text += " "
                return
            return

        if event.type == pygame.TEXTINPUT:
            mods = pygame.key.get_mods()
            if mods & (pygame.KMOD_CTRL | pygame.KMOD_META):
                # Evita duplicar el texto: un Ctrl+V ya se maneja arriba,
                # en KEYDOWN, asi que aqui se ignora cualquier TEXTINPUT
                # que llegue mientras Ctrl siga presionado.
                return
            if len(self.text) + len(event.text) <= self.max_chars:
                self.text += event.text

    def _ensure_scrap(self):
        """Prepara pygame.scrap (el portapapeles real del sistema) la
        primera vez que se necesita. Si el sistema no tiene soporte de
        portapapeles disponible, la caja de texto sigue funcionando
        normal para escribir a mano; solo Ctrl+V/Ctrl+C quedan sin
        efecto."""
        if not _SCRAP_IMPORT_OK or self._scrap_ready:
            return self._scrap_ready
        try:
            scrap.init()
            self._scrap_ready = True
        except Exception:
            self._scrap_ready = False
        return self._scrap_ready

    def _paste_from_clipboard(self):
        if not self._ensure_scrap():
            return
        try:
            raw = scrap.get(pygame.SCRAP_TEXT)
            if not raw:
                return
            pasted = raw.decode("utf-8", errors="ignore").replace("\x00", "")
        except Exception:
            return
        if not pasted:
            return
        space_left = self.max_chars - len(self.text)
        if space_left > 0:
            self.text += pasted[:space_left]

    def _copy_to_clipboard(self):
        if not self._ensure_scrap():
            return
        try:
            scrap.put(pygame.SCRAP_TEXT, self.text.encode("utf-8"))
        except Exception:
            pass

    def update(self, now_ms):
        if now_ms - self._cursor_blink_ms > 500:
            self._cursor_blink_ms = now_ms
            self._cursor_visible = not self._cursor_visible

    def _wrapped_lines(self):
        max_width = self.rect.width - 24
        words = self.text.split(" ")
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if self.font.size(candidate)[0] > max_width and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
        return lines

    def draw(self, surface, text_color=(255, 255, 255), bg_color=(49, 46, 129), border_color=(99, 102, 241)):
        pygame.draw.rect(surface, bg_color, self.rect, border_radius=12)
        pygame.draw.rect(surface, border_color, self.rect, width=2, border_radius=12)

        pad = 12
        line_h = self.font.get_height() + 6
        lines = self._wrapped_lines()
        max_lines = max(1, (self.rect.height - 2 * pad) // line_h)
        visible = lines[-max_lines:]

        y = self.rect.y + pad
        for line in visible:
            surf = self.font.render(line, True, text_color)
            surface.blit(surf, (self.rect.x + pad, y))
            y += line_h

        if not self.text:
            placeholder = self.font.render("Escribe aqui, pega con Ctrl+V o copia con Ctrl+C...", True, (180, 180, 220))
            surface.blit(placeholder, (self.rect.x + pad, self.rect.y + pad))

        if self.active and self._cursor_visible and visible:
            last_w, _ = self.font.size(visible[-1])
            cursor_x = self.rect.x + pad + last_w + 2
            cursor_y = y - line_h
            pygame.draw.line(surface, text_color, (cursor_x, cursor_y + 2), (cursor_x, cursor_y + line_h - 6), 2)
