# speech.py
"""
Encapsula TODO lo relacionado a texto-a-voz: pronunciar una palabra
suelta al señalarla, leer un texto completo con fluidez natural
(como el "Leer en voz alta" de Word), elegir la voz y ajustar la
velocidad.

IMPORTANTE sobre pyttsx3 (aprendido a las malas):
pyttsx3 tiene un bug conocido y bien documentado: un mismo motor
(`engine = pyttsx3.init()`) solo puede usarse para UN `runAndWait()`
de forma confiable. Si se reutiliza el mismo motor para una segunda
llamada, en muchos sistemas (sobre todo Windows/SAPI5) simplemente se
queda mudo la segunda vez, sin lanzar ningun error. Por eso el
proyecto original creaba un motor nuevo para cada palabra: no era un
error de diseño, era la forma correcta de evitar ese bug.

Aqui se mantiene ese mismo patron seguro (un motor pyttsx3.init()
nuevo por cada turno de habla), pero se corrigen los dos problemas
reales que si eran bugs:

1) "Algunas palabras no sonaban": el codigo anterior usaba un
   candado NO bloqueante (`lock.acquire(blocking=False)`) y, si el
   motor seguia ocupado con la palabra anterior, la nueva peticion se
   descartaba en silencio. Ahora hay un solo hilo de fondo con una
   "bandeja" de la ULTIMA palabra pedida: si llegan varias peticiones
   mientras se habla, no se pierden, se atiende siempre la mas
   reciente en cuanto el motor libera el turno anterior
   (interrumpiendolo con engine.stop() para que se sienta inmediato).

2) "No sonaba fluido al leer todo": antes se decia palabra por
   palabra (una oracion de motor por palabra). Ahora se arma el
   parrafo (o cada oracion, ver mas abajo) completo y se manda a decir
   de una sola vez, usando el evento nativo 'started-word' del motor
   para saber que palabra resaltar sin perder la fluidez. Si el
   sistema no soporta ese evento se cae a leer oracion por oracion
   completa (cada oracion con su propio motor nuevo, por la razon de
   arriba), que sigue sonando mucho mas natural que palabra por
   palabra.
"""

import re
import threading

import pyttsx3

import config

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


class VoiceCatalog:
    """Responsable UNICO de inspeccionar las voces instaladas en el
    sistema y clasificarlas por idioma/genero. Aisla toda la logica de
    'adivinar' el genero de una voz (pyttsx3 no siempre expone esa
    metadata de forma confiable entre Windows/Mac/Linux)."""

    def __init__(self, engine):
        self._voices_by_gender = {"female": None, "male": None}
        self._any_english_voice = None
        self._classify(engine)

    def _classify(self, engine):
        try:
            voices = engine.getProperty("voices") if engine else []
        except Exception:
            voices = []

        for voice in voices:
            voice_id = (voice.id or "").lower()
            voice_name = (voice.name or "").lower()
            haystack = f"{voice_id} {voice_name}"

            is_english = any(k in haystack for k in config.VOICE_ENGLISH_KEYWORDS) or self._has_english_lang(voice)
            if is_english and self._any_english_voice is None:
                self._any_english_voice = voice.id

            if any(k in haystack for k in config.VOICE_FEMALE_KEYWORDS):
                if self._voices_by_gender["female"] is None:
                    self._voices_by_gender["female"] = voice.id
            if any(k in haystack for k in config.VOICE_MALE_KEYWORDS):
                if self._voices_by_gender["male"] is None:
                    self._voices_by_gender["male"] = voice.id

        for gender in ("female", "male"):
            if self._voices_by_gender[gender] is None:
                self._voices_by_gender[gender] = self._any_english_voice

    @staticmethod
    def _has_english_lang(voice):
        try:
            for lang in (voice.languages or []):
                if isinstance(lang, bytes):
                    lang = lang.decode("utf-8", errors="ignore")
                if "en" in lang.lower():
                    return True
        except Exception:
            pass
        return False

    def voice_id_for(self, gender):
        return self._voices_by_gender.get(gender) or self._any_english_voice

    def has_distinct_genders(self):
        female = self._voices_by_gender.get("female")
        male = self._voices_by_gender.get("male")
        return bool(female) and bool(male) and female != male


class SpeechEngine:
    """Cada turno de habla (una palabra suelta, o la lectura completa)
    usa su PROPIO motor pyttsx3 (pyttsx3.init()) recien creado -
    ver nota del modulo sobre por que NO se reutiliza un motor entre
    turnos. Todo corre en un unico hilo de fondo dedicado, con una
    bandeja de "ultima palabra pedida" para no perder ninguna."""

    def __init__(self, volume=1.0, voice_gender=config.DEFAULT_VOICE_GENDER,
                 speed_index=config.DEFAULT_SPEED_INDEX):
        self.volume = volume
        self.voice_gender = voice_gender
        self.speed_index = speed_index

        self.is_reading_all = False
        self._stop_sequence_event = threading.Event()
        self._word_boundary_supported = True

        self._current_engine = None  # motor que esta hablando AHORA MISMO (para poder interrumpirlo)

        self._pending_word_lock = threading.Lock()
        self._pending_word = None
        self._pending_sequence = None
        self._wake_event = threading.Event()

        self._tts_available = True
        try:
            probe_engine = pyttsx3.init()
        except Exception as exc:
            probe_engine = None
            self._tts_available = False
            print(f"[AirPhonics][TTS] No se pudo iniciar el motor de voz: {exc}")

        self.voice_catalog = VoiceCatalog(probe_engine)
        if probe_engine is not None:
            try:
                probe_engine.stop()
            except Exception:
                pass

        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    # ------------------------------------------------------------
    # Configuracion de voz / velocidad
    # ------------------------------------------------------------
    @property
    def rate(self):
        return config.SPEED_LEVELS[self.speed_index][1]

    @property
    def speed_label(self):
        return config.SPEED_LEVELS[self.speed_index][0]

    def increase_speed(self):
        self.speed_index = min(self.speed_index + 1, len(config.SPEED_LEVELS) - 1)

    def decrease_speed(self):
        self.speed_index = max(self.speed_index - 1, 0)

    def toggle_voice_gender(self):
        self.voice_gender = "male" if self.voice_gender == "female" else "female"

    def has_voice_choice(self):
        return self.voice_catalog.has_distinct_genders()

    # ------------------------------------------------------------
    # Hilo de fondo
    # ------------------------------------------------------------
    def _worker_loop(self):
        while True:
            self._wake_event.wait()
            self._wake_event.clear()

            sequence_job = self._pending_sequence
            self._pending_sequence = None
            if sequence_job is not None:
                words, on_word_start, on_finish = sequence_job
                self._run_sequence(words, on_word_start, on_finish)
                continue

            with self._pending_word_lock:
                text = self._pending_word
                self._pending_word = None
            if text:
                self._run_single_word(text)

    def _new_engine(self):
        engine = pyttsx3.init()
        engine.setProperty("rate", self.rate)
        engine.setProperty("volume", self.volume)
        voice_id = self.voice_catalog.voice_id_for(self.voice_gender)
        if voice_id:
            engine.setProperty("voice", voice_id)
        return engine

    def _interrupt_current(self):
        engine = self._current_engine
        if engine is not None:
            try:
                engine.stop()
            except Exception:
                pass

    # ------------------------------------------------------------
    # Pronunciar UNA palabra (al senalarla con el dedo)
    # ------------------------------------------------------------
    def speak(self, text: str):
        if not text or self.is_reading_all or not self._tts_available:
            return
        with self._pending_word_lock:
            self._pending_word = text
        self._interrupt_current()
        self._wake_event.set()

    def _run_single_word(self, text):
        engine = None
        try:
            engine = self._new_engine()
            self._current_engine = engine
            engine.say(text)
            engine.runAndWait()
        except Exception as exc:
            print(f"[AirPhonics][TTS] Error al pronunciar '{text}': {exc}")
        finally:
            if engine is not None:
                try:
                    engine.stop()
                except Exception:
                    pass
            if self._current_engine is engine:
                self._current_engine = None

    # ------------------------------------------------------------
    # Leer todo el texto de corrido, con fluidez de oracion
    # ------------------------------------------------------------
    def speak_all(self, words, on_word_start=None, on_finish=None):
        if self.is_reading_all:
            self.stop_reading_all()
            return
        if not self._tts_available:
            if on_finish:
                on_finish()
            return

        self._stop_sequence_event.clear()
        self.is_reading_all = True
        self._pending_sequence = (list(words), on_word_start, on_finish)
        self._interrupt_current()
        self._wake_event.set()

    def stop_reading_all(self):
        self._stop_sequence_event.set()
        self._interrupt_current()

    def _run_sequence(self, words, on_word_start, on_finish):
        try:
            if words and self._word_boundary_supported:
                self._speak_fluid_with_highlight(words, on_word_start)
            elif words:
                self._speak_by_sentences(words, on_word_start)
        except Exception as exc:
            print(f"[AirPhonics][TTS] Error leyendo el texto: {exc}")
        finally:
            self.is_reading_all = False
            if on_finish:
                on_finish()

    def _speak_fluid_with_highlight(self, words, on_word_start):
        """Dice el PARRAFO COMPLETO en una sola pasada, con un solo
        motor nuevo (fluidez real, igual que 'Leer en voz alta' de
        Word), y usa el evento nativo 'started-word' del motor para
        resaltar la palabra exacta que se esta pronunciando."""
        full_text = " ".join(words)

        offsets = []
        pos = 0
        for w in words:
            offsets.append(pos)
            pos += len(w) + 1

        boundary_hits = {"count": 0}

        def _on_boundary(name=None, location=0, length=0):
            if self._stop_sequence_event.is_set():
                return
            boundary_hits["count"] += 1
            idx = 0
            for i, off in enumerate(offsets):
                if off <= location:
                    idx = i
                else:
                    break
            if on_word_start:
                on_word_start(idx)

        engine = None
        try:
            engine = self._new_engine()
            self._current_engine = engine
            connection = None
            try:
                connection = engine.connect("started-word", _on_boundary)
            except Exception:
                connection = None

            engine.say(full_text)
            engine.runAndWait()

            if connection is not None:
                try:
                    engine.disconnect(connection)
                except Exception:
                    pass
        finally:
            if engine is not None:
                try:
                    engine.stop()
                except Exception:
                    pass
            if self._current_engine is engine:
                self._current_engine = None

        if boundary_hits["count"] == 0 and not self._stop_sequence_event.is_set():
            # El driver de voz de este sistema no soporta el evento de
            # limite de palabra (ocurre en algunos drivers de Linux).
            # A partir de ahora, todas las lecturas usan el modo por
            # oraciones: sigue siendo mucho mas fluido que decir cada
            # palabra por separado.
            self._word_boundary_supported = False

    def _speak_by_sentences(self, words, on_word_start):
        """Alternativa cuando el motor no soporta resaltado por
        palabra: agrupa el texto por oraciones completas (fluidez
        natural dentro de cada oracion, un motor nuevo por oracion) y
        resalta todas las palabras de la oracion en cuanto empieza a
        decirla."""
        full_text = " ".join(words)
        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(full_text) if s.strip()]

        word_cursor = 0
        for sentence in sentences:
            if self._stop_sequence_event.is_set():
                break
            sentence_word_count = len(sentence.split())
            if on_word_start:
                on_word_start(word_cursor)

            engine = None
            try:
                engine = self._new_engine()
                self._current_engine = engine
                engine.say(sentence)
                engine.runAndWait()
            except Exception as exc:
                print(f"[AirPhonics][TTS] Error leyendo oracion: {exc}")
            finally:
                if engine is not None:
                    try:
                        engine.stop()
                    except Exception:
                        pass
                if self._current_engine is engine:
                    self._current_engine = None

            word_cursor += sentence_word_count
