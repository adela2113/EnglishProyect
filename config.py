# config.py
"""
Configuracion centralizada de AirPhonics Studio.

Toda constante de diseno (colores, fuentes, tamanos) y de comportamiento
(cooldowns, velocidades de voz) vive aqui. Esto evita numeros/colores
"magicos" repetidos en varios archivos (principio de Clean Code:
'single source of truth') y facilita cambiar el tema visual completo
del programa modificando un solo archivo.
"""

# --------------------------------------------------------------------------
# VENTANA Y RENDIMIENTO
# --------------------------------------------------------------------------
WIDTH, HEIGHT = 1180, 750
FPS = 30

# --------------------------------------------------------------------------
# TIPOGRAFIA (fuentes redondeadas y amigables -> se ve como app educativa)
# --------------------------------------------------------------------------
FONT_FAMILY = "Poppins,Baloo 2,Comic Sans MS,Segoe UI,Verdana,Arial"

TITLE_FONT_SIZE = 40
SUBTITLE_FONT_SIZE = 15
BUTTON_FONT_SIZE = 15
SMALL_BUTTON_FONT_SIZE = 13
PANEL_TITLE_FONT_SIZE = 14
CAM_LABEL_FONT_SIZE = 13

WORD_MAX_SIZE = 34
WORD_MIN_SIZE = 22

# --------------------------------------------------------------------------
# GEOMETRIA / LAYOUT
# --------------------------------------------------------------------------
TEXT_PANEL_RATIO = 0.66          # Ancho del "pizarron" de texto
CONTROL_PANEL_WIDTH = 260        # Ancho de la barra lateral de controles

CAM_BOX_W, CAM_BOX_H = 220, 130
CAM_BOX_MARGIN = 24
CAM_BORDER_RADIUS = 24

HEADER_HEIGHT = 118
PANEL_MARGIN = 40

# --------------------------------------------------------------------------
# PALETA DE COLORES
# "Llamativo pero no fosforescente": tonos saturados de diseno (Tailwind-like)
# en vez de colores neon puros.
# --------------------------------------------------------------------------
COLOR_BG_TOP        = (237, 233, 254)   # Lavanda muy claro
COLOR_BG_BOTTOM     = (219, 234, 254)   # Celeste muy claro

COLOR_TITLE         = (76, 29, 149)     # Morado profundo
COLOR_SUBTITLE      = (79, 70, 150)     # Morado grisaceo
COLOR_DIVIDER       = (196, 181, 253)   # Lavanda medio

# Pizarron de texto
COLOR_PANEL         = (49, 46, 129)     # Indigo oscuro
COLOR_PANEL_BORDER  = (99, 102, 241)    # Indigo vibrante
COLOR_TEXT          = (241, 245, 249)   # Blanco marfil

# Resaltado de palabra (vibrante, calido, sin ser neon)
COLOR_HIGHLIGHT_BG  = (251, 146, 60)    # Naranja calido
COLOR_HIGHLIGHT_SHD = (234, 88, 12)     # Naranja oscuro (sombra)
COLOR_HIGHLIGHT_TXT = (49, 46, 129)     # Indigo oscuro

# Camara
COLOR_CAM_FRAME     = (13, 148, 136)    # Teal

# Puntero de mano
COLOR_POINTER_CORE  = (244, 63, 94)     # Rosa/rojo vibrante
COLOR_POINTER_GLOW  = (251, 191, 36)    # Ambar calido

# Tarjeta del panel de control lateral
COLOR_CARD_BG       = (255, 255, 255)
COLOR_CARD_BORDER   = (221, 214, 254)
COLOR_CARD_TITLE    = (91, 33, 182)

# Botones de navegacion (Anterior / Siguiente)
COLOR_BTN_NAV_BG    = (124, 58, 237)
COLOR_BTN_NAV_HOV   = (109, 40, 217)
COLOR_BTN_NAV_TXT   = (255, 255, 255)

# Botones del panel de control (cada accion con un acento propio,
# asi el usuario identifica rapido cada funcion -> "herramienta didactica")
COLOR_BTN_VOICE_BG  = (219, 39, 119)    # Rosa
COLOR_BTN_VOICE_HOV = (190, 24, 93)

COLOR_BTN_SPEED_BG  = (217, 119, 6)     # Ambar
COLOR_BTN_SPEED_HOV = (180, 83, 9)

COLOR_BTN_READALL_BG  = (124, 58, 237)  # Morado (accion principal)
COLOR_BTN_READALL_HOV = (109, 40, 217)
COLOR_BTN_READALL_ACTIVE = (220, 38, 38)   # Rojo mientras se puede detener

COLOR_BTN_CHANGE_BG  = (13, 148, 136)   # Teal (a juego con el marco de camara)
COLOR_BTN_CHANGE_HOV = (15, 118, 110)

COLOR_BTN_TXT       = (255, 255, 255)
COLOR_BTN_DISABLED  = (203, 213, 225)

COLOR_GESTURE_FLASH = (217, 119, 6)     # Aviso "seña detectada"

# Mensajes de estado (confirmacion / error) tras cargar o pegar texto
COLOR_STATUS_OK      = (5, 150, 105)    # Verde esmeralda
COLOR_STATUS_ERROR   = (220, 38, 38)    # Rojo

# --------------------------------------------------------------------------
# TEXTO A VOZ (Text To Speech)
# --------------------------------------------------------------------------
DEFAULT_VOICE_GENDER = "female"   # "female" | "male"

# Niveles de velocidad seleccionables por el usuario (palabras por minuto aprox.)
SPEED_LEVELS = [
    ("Lento", 120),
    ("Normal", 170),
    ("Rapido", 220),
]
DEFAULT_SPEED_INDEX = 1  # "Normal"

VOICE_FEMALE_KEYWORDS = ["zira", "hazel", "susan", "samantha", "victoria", "female", "helena"]
VOICE_MALE_KEYWORDS = ["david", "mark", "daniel", "male", "alex", "fred", "george"]
VOICE_ENGLISH_KEYWORDS = ["en-us", "en-gb", "english", "en_"]

# --------------------------------------------------------------------------
# GESTOS DE MANO (navegacion de paginas sin botones)
# --------------------------------------------------------------------------
# Numero de cuadros consecutivos que se debe sostener el gesto para
# confirmarlo (evita falsos positivos por temblor de la mano).
GESTURE_CONFIRM_FRAMES = 6
# Tiempo minimo (ms) entre dos activaciones de gesto, ademas de exigir que
# la mano vuelva a una posicion neutral antes de poder disparar de nuevo.
# Esto es lo que evita que "corra" y pase muchas hojas de golpe.
GESTURE_MIN_COOLDOWN_MS = 500

# --------------------------------------------------------------------------
# BOTONES DE PAGINA (anterior / siguiente) por puntero
# --------------------------------------------------------------------------
PAGE_BUTTON_COOLDOWN_MS = 700

# --------------------------------------------------------------------------
# TIEMPOS DE ESPERA SOSTENIDA (dwell time) PARA BOTONES DEL PANEL LATERAL
# --------------------------------------------------------------------------
# El usuario debe sostener el puntero (mano o mouse) sobre el boton
# durante estos milisegundos antes de que se confirme la accion.
# "Leer todo el texto" usa un tiempo mayor a proposito (tiene mas
# consecuencia e interrumpe la lectura si se toca sin querer).
HOLD_MS_READ_ALL = 1800
HOLD_MS_VOICE_TOGGLE = 900
HOLD_MS_SPEED_STEP = 600
HOLD_MS_CHANGE_TEXT = 1400

# --------------------------------------------------------------------------
# SELECTOR DE CONTENIDO (pantalla superpuesta para elegir el texto a leer)
# --------------------------------------------------------------------------
HOLD_MS_MENU_OPTION = 1400
HOLD_MS_CONFIRM = 1400
HOLD_MS_CANCEL = 900
