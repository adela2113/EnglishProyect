# hand_tracker.py
"""
Responsable UNICO de hablar con la camara y con MediaPipe: captura el
frame, detecta la mano y traduce los landmarks crudos en dos cosas que
el resto de la app necesita: (1) la posicion del dedo indice (para el
puntero) y (2) la lista completa de landmarks (para que GestureNavigator
reconozca gestos como puno cerrado o mano abierta).
"""

import cv2
import mediapipe as mp


class HandTracker:
    def __init__(self, screen_width, screen_height):
        self.width = screen_width
        self.height = screen_height
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.65,
        )
        self.cap = cv2.VideoCapture(0)
        if self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        else:
            print("[AirPhonics] Aviso: no se detecto camara web disponible.")

    def process_frame(self):
        """Lee la camara y retorna:
        - frame procesado (para mostrarlo en el recuadro de video)
        - raw_pointer: coordenadas (x, y) del dedo indice en espacio de pantalla
        - landmarks: lista de los 21 landmarks normalizados de la mano, o None
        """
        if not self.cap.isOpened():
            return None, None, None

        ok, frame = self.cap.read()
        if not ok:
            return None, None, None

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
        raw_pointer = None
        landmarks = None

        if results.multi_hand_landmarks:
            landmarks = results.multi_hand_landmarks[0].landmark
            tip = landmarks[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            raw_pointer = (tip.x * self.width, tip.y * self.height)

            fh, fw = frame.shape[:2]
            cv2.circle(frame, (int(tip.x * fw), int(tip.y * fh)), 8, (101, 138, 255), -1)

        return frame, raw_pointer, landmarks

    def close(self):
        if self.cap.isOpened():
            self.cap.release()
        self.hands.close()
