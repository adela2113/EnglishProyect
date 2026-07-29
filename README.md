# AirPhonics Studio

Aplicación educativa de accesibilidad para practicar lectura en inglés, controlada completamente **con gestos de mano** — sin necesidad de mouse ni teclado.

## Descripción

AirPhonics Studio permite leer textos en inglés de forma inmersiva: el usuario navega la interfaz señalando con la mano frente a una cámara, escucha cada palabra pronunciada en voz alta al pasar el puntero sobre ella, y puede pasar de página con gestos simples (puño cerrado / mano abierta). Está pensada como herramienta didáctica para el aprendizaje de vocabulario en inglés y como ejercicio de accesibilidad manos-libres.

## Características principales

- **Navegación por gestos de mano**, detectados en tiempo real mediante la cámara web (sin controles físicos).

- **Puntero visual** que sigue la mano del usuario con suavizado de movimiento.

- **Texto a voz (TTS)** por palabra: al señalar una palabra, se pronuncia en inglés; incluye lectura completa de la página con resaltado sincronizado.

- **Selector de contenido dentro de la app**, con tres opciones:

  - Usar un cuento predeterminado.

  - Cargar un archivo (`.txt`, `.docx`, `.pdf`) desde el computador.

  - Escribir o pegar texto propio (con soporte real de portapapeles: Ctrl+V / Ctrl+C).

- **Panel de control lateral** con botones de voz (femenina/masculina), velocidad de lectura y cambio de texto, todos activables por "dwell click" (sostener el puntero encima).

- Paginación automática del texto según el tamaño de pantalla disponible.

## Requisitos

- Python 3.9 o superior

- Cámara web

- Sistema operativo con salida de audio (para texto a voz)

## Instalación

```bash

git clone https://github.com/VALX-JNZ/AirPhonics.git

cd AirPhonics

pip install -r requirements.txt

```

> **Nota sobre mediapipe:** el proyecto fija la versión `mediapipe==0.10.21`, ya que versiones más recientes eliminaron la API usada (`mp.solutions.hands`).

Las dependencias para cargar archivos `.docx` y `.pdf` (`python-docx`, `pypdf`) son opcionales: si no se instalan, la app sigue funcionando normal con archivos `.txt`.

## Uso

```bash

python main.py

```

Al iniciar, la aplicación abre directamente la pantalla para elegir el texto a leer. Desde ahí:

1. Selecciona el cuento predeterminado, carga un archivo, o escribe/pega tu propio texto.

2. Señala con la mano frente a la cámara para mover el puntero por la pantalla.

3. Pasa el puntero sobre una palabra para escucharla.

4. Usa los gestos de mano o los botones de navegación para cambiar de página.

5. Ajusta voz y velocidad desde el panel de control lateral.

## Estructura del proyecto

| Archivo | Responsabilidad |

|---|---|

| `main.py` | Punto de entrada del programa |

| `app.py` | Clase orquestadora: conecta todos los módulos |

| `hand_tracker.py` | Detección de mano con la cámara (MediaPipe) |

| `gesture_navigator.py` | Reconocimiento de gestos (puño / mano abierta) |

| `visual_pointer.py` | Puntero visual suavizado |

| `text_panel.py` | Paginación y resaltado del texto |

| `speech.py` | Motor de texto a voz |

| `content_loader.py` | Carga y conversión de texto (.txt, .docx, .pdf) |

| `content_selector.py` | Pantalla para elegir el texto a leer |

| `ui_widgets.py` | Botones y caja de texto reutilizables |

| `control_panel.py` / `navigation_bar.py` | Controles laterales y de navegación |

| `config.py` | Configuración centralizada (colores, tiempos, tamaños) |

## Tecnologías utilizadas

- **Python**

- **Pygame** — interfaz gráfica

- **OpenCV** — captura de cámara

- **MediaPipe** — detección de manos

- **pyttsx3** — texto a voz

- **python-docx / pypdf** — lectura de archivos Word y PDF
