# gesture_navigator.py
"""
Responsable UNICO de reconocer la sena de la mano para controlar la
lectura sin usar los botones:

  - Seña de "Paz" (indice + medio extendidos, en V)  -> pagina siguiente
  - Seña de "Like" (pulgar hacia arriba, puno cerrado) -> pagina anterior
  - Palma abierta (los 5 dedos extendidos)            -> detener lectura

Ninguna de las tres necesita entrenamiento: se calculan con geometria
simple sobre los 21 landmarks que ya entrega MediaPipe. Se eligieron
deliberadamente para que ninguna se confunda con el gesto de "senalar"
una palabra (que solo usa el dedo indice extendido) - por eso "senalar"
por si solo nunca clasifica como ninguna de las tres senas de aqui.

Para que "no corra y dispare varias veces seguidas", cada gesto debe:
  1) Sostenerse varios cuadros seguidos (evita falsos positivos), y
  2) La mano debe volver a una posicion neutral antes de poder
     disparar otra vez. Esto obliga a un gesto explicito cada vez, en
     vez de que se dispare en cadena mientras el usuario mantiene la
     mano en la misma postura.
"""

import math
import time

import config

FINGER_TIPS = [8, 12, 16, 20]     # indice, medio, anular, menique
FINGER_PIPS = [6, 10, 14, 18]

THUMB_TIP = 4
THUMB_IP = 3
THUMB_MCP = 2
PINKY_MCP = 17

GESTURE_LABELS = {
    "peace": "Seña de Paz -> Siguiente",
    "like": "Seña de Like -> Anterior",
    "stop": "Palma abierta -> Detener lectura",
}

GESTURE_ACTIONS = {
    "peace": "next",
    "like": "prev",
    "stop": "stop_reading",
}


class GestureNavigator:
    def __init__(self, confirm_frames=config.GESTURE_CONFIRM_FRAMES,
                 min_cooldown_ms=config.GESTURE_MIN_COOLDOWN_MS):
        self.confirm_frames = confirm_frames
        self.min_cooldown_ms = min_cooldown_ms

        self._streak_gesture = None
        self._streak_count = 0
        self._armed = True
        self._last_trigger_ms = 0

        self.last_gesture_label = None
        self.last_trigger_time = 0

    @staticmethod
    def _finger_extended(landmarks, tip_idx, pip_idx):
        return landmarks[tip_idx].y < landmarks[pip_idx].y - 0.02

    @staticmethod
    def _thumb_extended_outward(landmarks):
        """El pulgar se considera 'afuera' de la palma si la punta esta
        mas lejos del nudillo base del menique que la articulacion
        media del pulgar. Funciona para mano izquierda o derecha, sin
        depender de la orientacion de la camara."""
        tip = landmarks[THUMB_TIP]
        ip = landmarks[THUMB_IP]
        pinky_mcp = landmarks[PINKY_MCP]
        dist_tip = math.hypot(tip.x - pinky_mcp.x, tip.y - pinky_mcp.y)
        dist_ip = math.hypot(ip.x - pinky_mcp.x, ip.y - pinky_mcp.y)
        return dist_tip > dist_ip + 0.02

    @staticmethod
    def _thumb_points_up(landmarks):
        return landmarks[THUMB_TIP].y < landmarks[THUMB_MCP].y - 0.04

    @classmethod
    def _classify(cls, landmarks):
        """Clasifica la postura de la mano en 'peace', 'like', 'stop' u
        'other'."""
        index_ext = cls._finger_extended(landmarks, 8, 6)
        middle_ext = cls._finger_extended(landmarks, 12, 10)
        ring_ext = cls._finger_extended(landmarks, 16, 14)
        pinky_ext = cls._finger_extended(landmarks, 20, 18)
        extended_count = sum([index_ext, middle_ext, ring_ext, pinky_ext])

        # Palma abierta: los 4 dedos (sin pulgar) extendidos -> "stop".
        if extended_count >= 3:
            return "stop"

        # Paz / V: solo indice y medio extendidos.
        if index_ext and middle_ext and not ring_ext and not pinky_ext:
            return "peace"

        # Like: puno cerrado (0 dedos, sin contar el pulgar) con el
        # pulgar extendido hacia afuera y hacia arriba.
        if extended_count == 0:
            if cls._thumb_extended_outward(landmarks) and cls._thumb_points_up(landmarks):
                return "like"

        return "other"

    def update(self, landmarks):
        """Debe llamarse una vez por cuadro con los landmarks actuales
        (o None si no hay mano visible). Retorna 'next', 'prev',
        'stop_reading' o None."""
        now_ms = time.time() * 1000

        if landmarks is None:
            self._reset_streak()
            self._armed = True
            return None

        gesture = self._classify(landmarks)

        if gesture == "other":
            self._reset_streak()
            self._armed = True
            return None

        if gesture == self._streak_gesture:
            self._streak_count += 1
        else:
            self._streak_gesture = gesture
            self._streak_count = 1

        ready = self._streak_count >= self.confirm_frames
        cooldown_ok = (now_ms - self._last_trigger_ms) >= self.min_cooldown_ms

        if ready and cooldown_ok and self._armed:
            self._armed = False
            self._last_trigger_ms = now_ms
            self.last_trigger_time = now_ms
            self.last_gesture_label = GESTURE_LABELS[gesture]
            return GESTURE_ACTIONS[gesture]

        return None

    def _reset_streak(self):
        self._streak_gesture = None
        self._streak_count = 0

    def recently_triggered(self, now_ms=None, window_ms=1400):
        now_ms = now_ms if now_ms is not None else time.time() * 1000
        return (now_ms - self.last_trigger_time) < window_ms
