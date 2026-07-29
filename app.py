# app.py
"""
AirPhonicsApp es la clase orquestadora (composition root): no contiene
logica de negocio propia, solo crea los objetos especializados
(camara, voz, texto, gestos, botones) y conecta lo que cada uno le
devuelve con el siguiente paso a seguir. Cada responsabilidad especifica
vive en su propia clase/archivo (SRP), lo cual facilita mantener y
extender el proyecto sin tocar todo el codigo cada vez.
"""

import pygame

import config
from content_selector import ContentSelector
from control_panel import ControlPanel
from gesture_navigator import GestureNavigator
from hand_tracker import HandTracker
from navigation_bar import NavigationBar
from speech import SpeechEngine
from text_panel import TextPanel
from vision import cv_frame_to_surface, make_rounded
from visual_pointer import VisualPointer


class AirPhonicsApp:
    def __init__(self, paragraph: str):
        pygame.init()
        pygame.display.set_caption("AirPhonics Studio")
        self.screen = pygame.display.set_mode((config.WIDTH, config.HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_title = pygame.font.SysFont(config.FONT_FAMILY, config.TITLE_FONT_SIZE, bold=True)
        self.font_subtitle = pygame.font.SysFont(config.FONT_FAMILY, config.SUBTITLE_FONT_SIZE)
        self.font_btn = pygame.font.SysFont(config.FONT_FAMILY, config.BUTTON_FONT_SIZE, bold=True)
        self.font_small_btn = pygame.font.SysFont(config.FONT_FAMILY, config.SMALL_BUTTON_FONT_SIZE, bold=True)
        self.font_panel_title = pygame.font.SysFont(config.FONT_FAMILY, config.PANEL_TITLE_FONT_SIZE, bold=True)
        self.font_cam_label = pygame.font.SysFont(config.FONT_FAMILY, config.CAM_LABEL_FONT_SIZE, bold=True)

        self._build_geometry_rects()

        self.tracker = HandTracker(config.WIDTH, config.HEIGHT)
        self.pointer = VisualPointer(initial_x=config.WIDTH / 2, initial_y=config.HEIGHT / 2, smoothing=0.28)
        self.text_panel = TextPanel(self.text_panel_rect, paragraph)
        self.speech = SpeechEngine()
        self.nav_bar = NavigationBar(config.WIDTH)
        self.control_panel = ControlPanel(self.control_panel_rect)
        self.gesture_navigator = GestureNavigator()
        self.content_selector = ContentSelector(
            (config.WIDTH, config.HEIGHT),
            self.font_panel_title, self.font_small_btn, self.font_small_btn, self.font_small_btn,
        )
        # Se abre de una vez al arrancar: reemplaza la pregunta que antes
        # se hacia por consola. El usuario puede volver a abrirlo cuando
        # quiera con el boton "Cambiar texto" del panel de control.
        self.content_selector.open()

        self.control_panel.set_voice_label("Femenina" if self.speech.voice_gender == "female" else "Masculina")
        self.control_panel.set_voice_enabled(self.speech.has_voice_choice())
        self.control_panel.set_speed_label(self.speech.speed_label)
        if not self.speech._tts_available:
            self.control_panel.set_status_message(
                "No se pudo iniciar el motor de voz de este equipo", ok=False, visible_ms=8000,
            )

    def _build_geometry_rects(self):
        panel_x, panel_y = config.PANEL_MARGIN, 130
        panel_w = int(config.WIDTH * config.TEXT_PANEL_RATIO) - panel_x
        panel_h = config.HEIGHT - panel_y - 40
        self.text_panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)

        cam_x = config.WIDTH - config.CAM_BOX_W - config.CAM_BOX_MARGIN
        cam_y = config.HEIGHT - config.CAM_BOX_H - config.CAM_BOX_MARGIN
        self.cam_box_rect = pygame.Rect(cam_x, cam_y, config.CAM_BOX_W, config.CAM_BOX_H)

        control_x = self.text_panel_rect.right + 20
        control_w = config.WIDTH - control_x - config.PANEL_MARGIN + 10
        control_h = self.cam_box_rect.top - 20 - panel_y
        self.control_panel_rect = pygame.Rect(control_x, panel_y, control_w, control_h)

    # ----------------------------------------------------------------
    # Bucle principal
    # ----------------------------------------------------------------
    def run(self):
        running = True
        while running:
            running = self._handle_events()

            frame, raw_pos, landmarks = self.tracker.process_frame()
            pointer_pos = self.pointer.update_position(raw_pos)
            now_ms = pygame.time.get_ticks()

            if self.content_selector.is_open:
                self.content_selector.update(now_ms)
                chosen_text = self.content_selector.update_by_hover(pointer_pos, now_ms)
                if chosen_text:
                    self._apply_new_text(chosen_text)
            else:
                self._handle_gesture_navigation(landmarks, now_ms)
                self._handle_hover_actions(pointer_pos, now_ms)
                self._handle_word_hover_speech(pointer_pos)

            self._draw_scene(frame, pointer_pos)
            self.clock.tick(config.FPS)
        self._shutdown()

    # ----------------------------------------------------------------
    # Gestos (puno cerrado / mano abierta) para pasar de pagina
    # ----------------------------------------------------------------
    def _handle_gesture_navigation(self, landmarks, now_ms):
        action = self.gesture_navigator.update(landmarks)
        if action == "next":
            self._go_to_page("next")
        elif action == "prev":
            self._go_to_page("prev")
        elif action == "stop_reading":
            self._stop_reading_from_gesture()

        if self.gesture_navigator.recently_triggered(now_ms):
            self.control_panel.set_gesture_message(self.gesture_navigator.last_gesture_label)
        else:
            self.control_panel.set_gesture_message(None)

    def _stop_reading_from_gesture(self):
        if self.speech.is_reading_all:
            self.speech.stop_reading_all()
            self.control_panel.set_reading_all(False)

    def _go_to_page(self, direction):
        if self.speech.is_reading_all:
            self.speech.stop_reading_all()
        if direction == "next":
            self.text_panel.next_page()
        else:
            self.text_panel.prev_page()

    # ----------------------------------------------------------------
    # Botones (navegacion y panel de control) activados por hover
    # ----------------------------------------------------------------
    def _handle_hover_actions(self, pointer_pos, now_ms):
        action = self.nav_bar.update_by_hover(pointer_pos, now_ms)
        if action is None:
            action = self.control_panel.update_by_hover(pointer_pos, now_ms)
        if action:
            self._dispatch_action(action)

    def _dispatch_action(self, action):
        if action == "prev":
            self._go_to_page("prev")
        elif action == "next":
            self._go_to_page("next")
        elif action == "toggle_voice":
            self.speech.toggle_voice_gender()
            self.control_panel.set_voice_label("Femenina" if self.speech.voice_gender == "female" else "Masculina")
        elif action == "speed_minus":
            self.speech.decrease_speed()
            self.control_panel.set_speed_label(self.speech.speed_label)
        elif action == "speed_plus":
            self.speech.increase_speed()
            self.control_panel.set_speed_label(self.speech.speed_label)
        elif action == "read_all":
            self._toggle_read_all()
        elif action == "change_text":
            self.content_selector.open()

    def _apply_new_text(self, new_text):
        """Reemplaza el texto que se esta leyendo por el que el usuario
        acaba de elegir en el selector grafico (predeterminado, archivo,
        o escrito/pegado a mano)."""
        if self.speech.is_reading_all:
            self.speech.stop_reading_all()
            self.control_panel.set_reading_all(False)
        self.text_panel.reload_text(new_text)
        self.control_panel.set_status_message("Texto actualizado correctamente.", ok=True)

    def _toggle_read_all(self):
        if self.speech.is_reading_all:
            self.speech.stop_reading_all()
            self.control_panel.set_reading_all(False)
            return

        words = self.text_panel.current_words()
        self.control_panel.set_reading_all(True)
        self.speech.speak_all(
            words,
            on_word_start=self.text_panel.highlight_word,
            on_finish=self._on_read_all_finished,
        )

    def _on_read_all_finished(self):
        self.text_panel.clear_highlight()
        self.control_panel.set_reading_all(False)

    # ----------------------------------------------------------------
    # Pronunciacion de una palabra al pasar el dedo por encima
    # ----------------------------------------------------------------
    def _handle_word_hover_speech(self, pointer_pos):
        over_controls = self.nav_bar.is_pointer_over_any(pointer_pos) or self.control_panel.is_pointer_over_any(pointer_pos)
        if pointer_pos and not over_controls and not self.speech.is_reading_all:
            word_to_speak = self.text_panel.check_collision(pointer_pos)
            if word_to_speak:
                self.speech.speak(word_to_speak)
        elif not self.speech.is_reading_all:
            self.text_panel.hovered_index = None

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if self.content_selector.is_open:
                self._handle_event_for_selector(event)
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                action = self.nav_bar.update_by_click(event.pos)
                if action is None:
                    action = self.control_panel.update_by_click(event.pos)
                if action:
                    self._dispatch_action(action)
        return True

    def _handle_event_for_selector(self, event):
        """Mientras el selector de texto esta abierto, la ventana entera
        le pertenece a el: Escape lo cierra (en vez de cerrar el
        programa), el teclado le llega para escribir/pegar (Ctrl+V), y
        los clicks de mouse activan sus propios botones."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.content_selector.close()
            return
        if event.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
            self.content_selector.handle_key_event(event)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            chosen_text = self.content_selector.update_by_click(event.pos)
            if chosen_text:
                self._apply_new_text(chosen_text)

    # ----------------------------------------------------------------
    # Dibujo
    # ----------------------------------------------------------------
    def _draw_scene(self, camera_frame, pointer_pos):
        self._draw_background()
        self._draw_header(pointer_pos)

        self.text_panel.draw(self.screen)
        self.control_panel.draw(self.screen, self.font_panel_title, self.font_small_btn, self.font_small_btn, pointer_pos)
        self._draw_camera_panel(camera_frame)
        self.pointer.draw(self.screen, pointer_pos)
        self.content_selector.draw(self.screen, pointer_pos)

        pygame.display.flip()

    def _draw_background(self):
        top, bottom = config.COLOR_BG_TOP, config.COLOR_BG_BOTTOM
        for y in range(config.HEIGHT):
            t = y / config.HEIGHT
            color = (
                int(top[0] + (bottom[0] - top[0]) * t),
                int(top[1] + (bottom[1] - top[1]) * t),
                int(top[2] + (bottom[2] - top[2]) * t),
            )
            pygame.draw.line(self.screen, color, (0, y), (config.WIDTH, y))

    def _draw_header(self, pointer_pos):
        title = self.font_title.render("AirPhonics Studio", True, config.COLOR_TITLE)
        self.screen.blit(title, (config.PANEL_MARGIN, 20))

        info_pag = f"Pag. {self.text_panel.current_page + 1} de {len(self.text_panel.pages_data)}"
        subtitle = self.font_subtitle.render(
            f"{info_pag}  |  Señala una palabra para escucharla  |  Ver señas en el panel de control ->",
            True, config.COLOR_SUBTITLE,
        )
        self.screen.blit(subtitle, (config.PANEL_MARGIN + 2, 84))
        pygame.draw.line(self.screen, config.COLOR_DIVIDER, (config.PANEL_MARGIN, 115), (config.WIDTH - config.PANEL_MARGIN, 115), 2)

        self.nav_bar.draw(self.screen, self.font_btn, pointer_pos)

    def _draw_camera_panel(self, camera_frame):
        frame_rect = self.cam_box_rect.inflate(10, 10)
        pygame.draw.rect(self.screen, config.COLOR_DIVIDER, frame_rect.move(0, 6), border_radius=config.CAM_BORDER_RADIUS + 2)
        pygame.draw.rect(self.screen, config.COLOR_CAM_FRAME, frame_rect, border_radius=config.CAM_BORDER_RADIUS + 2)

        if camera_frame is not None:
            surf = cv_frame_to_surface(camera_frame)
            rounded = make_rounded(surf, self.cam_box_rect.size, config.CAM_BORDER_RADIUS)
            self.screen.blit(rounded, self.cam_box_rect.topleft)
        else:
            placeholder = pygame.Surface(self.cam_box_rect.size, pygame.SRCALPHA)
            pygame.draw.rect(placeholder, config.COLOR_PANEL, placeholder.get_rect(), border_radius=config.CAM_BORDER_RADIUS)
            self.screen.blit(placeholder, self.cam_box_rect.topleft)
            msg = self.font_cam_label.render("Buscando camara...", True, (255, 255, 255))
            self.screen.blit(msg, msg.get_rect(center=self.cam_box_rect.center))

        label_bg = pygame.Rect(0, 0, 75, 22)
        label_bg.topleft = (self.cam_box_rect.x + 10, self.cam_box_rect.y - 28)
        pygame.draw.rect(self.screen, (255, 255, 255), label_bg, border_radius=6)
        pygame.draw.rect(self.screen, config.COLOR_CAM_FRAME, label_bg, width=2, border_radius=6)

        label = self.font_cam_label.render("LIVE", True, config.COLOR_CAM_FRAME)
        self.screen.blit(label, label.get_rect(center=label_bg.center))

    def _shutdown(self):
        self.speech.stop_reading_all()
        self.tracker.close()
        pygame.quit()
