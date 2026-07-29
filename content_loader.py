# content_loader.py
"""
Responsable UNICO de conseguir el texto que se va a leer, ANTES de que
arranque la aplicacion grafica: el parrafo por defecto, uno cargado
desde un archivo .txt, o uno escrito/pegado a mano por el usuario.

Este modulo solo CONSIGUE y CONVIERTE texto (buscar archivos cercanos,
leer .txt/.docx/.pdf, tener el cuento predeterminado a mano); no sabe
nada de pygame ni de como se le pregunta al usuario. Esto permite
reutilizar exactamente esta misma logica desde dos interfaces sin
duplicar codigo:

- La pantalla superpuesta DENTRO de la ventana de pygame
  (`content_selector.py`), que es la que usa el programa actualmente:
  se ve y se controla con la mano/mouse, no con la consola.
- Las funciones de consola de mas abajo (`choose_content_console`), que
  quedan en el archivo por si se quieren usar para pruebas rapidas desde
  una terminal, pero `main.py` YA NO las llama.
"""

import os

DEFAULT_PARAGRAPH = (
    "Once upon a time, in a small village near the mountains, there lived a curious girl named Mia. "
    "Every morning, she woke up early and walked through the green forest behind her house. "
    "She loved listening to the birds singing and watching the sunlight pass through the tall trees. "
    "One day, Mia found a tiny wooden box hidden under an old oak tree. Inside the box, there was a golden key "
    "and a small note written in strange letters. She felt excited and a little nervous, but she decided to keep "
    "the key safe in her pocket. That night, she told her grandmother about the discovery. Her grandmother smiled "
    "and explained that the forest was full of magical secrets waiting to be found by brave and kind children. "
    "The next morning, Mia returned to the forest with her best friend, Leo. Together they searched for the door "
    "that matched the golden key. After a long walk, they found an old stone wall covered with leaves and flowers. "
    "Behind the leaves, there was a small wooden door. Mia's hands were shaking with excitement as she placed the "
    "key into the lock. The door opened slowly, revealing a beautiful garden full of colorful butterflies and singing birds. "
    "From that day, Mia and Leo visited the secret garden every weekend, learning new English words for every flower, "
    "animal, and color they discovered along the way."
)

_END_MARKER = "FIN"
_IGNORED_FILENAMES = {"requirements.txt", "cambios.md", "readme.md"}
_SUPPORTED_EXTENSIONS = (".txt", ".md", ".csv", ".log", ".docx", ".pdf")


def _existing_search_dirs():
    """Arma la lista de (carpeta, etiqueta) donde se va a buscar:
    la carpeta del proyecto, la carpeta desde donde se ejecuto el
    programa, el Escritorio y la carpeta de Descargas -- solo las que
    de verdad existen en este computador. Separada de
    _find_nearby_readable_files() para poder reutilizar esta misma
    lista tanto para buscar archivos como para MOSTRARLE al usuario en
    que carpetas se esta buscando (ver search_locations_summary)."""
    search_dirs = []  # lista de (carpeta, etiqueta a mostrar)
    project_dir = os.path.dirname(os.path.abspath(__file__))
    search_dirs.append((project_dir, "carpeta del programa"))

    cwd = os.getcwd()
    if os.path.abspath(cwd) not in {os.path.abspath(d) for d, _ in search_dirs}:
        search_dirs.append((cwd, "carpeta actual"))

    for folder_name, label in (
        ("Desktop", "Escritorio"), ("Escritorio", "Escritorio"),
        ("Downloads", "Descargas"), ("Descargas", "Descargas"),
    ):
        candidate_dir = os.path.expanduser(os.path.join("~", folder_name))
        already_added = os.path.abspath(candidate_dir) in {os.path.abspath(d) for d, _ in search_dirs}
        if os.path.isdir(candidate_dir) and not already_added:
            search_dirs.append((candidate_dir, label))

    return search_dirs


def search_locations_summary():
    """Texto corto y legible (p.ej. 'carpeta del programa, Escritorio y
    Descargas') para mostrarle al usuario EXACTAMENTE en que carpetas
    busca 'Cargar un archivo', y que no se sienta una caja negra."""
    labels = []
    for _, label in _existing_search_dirs():
        if label not in labels:
            labels.append(label)
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + " y " + labels[-1]


def _find_nearby_readable_files():
    """Busca archivos que el programa sabe convertir (.txt y similares,
    .docx, .pdf) en varios lugares donde la gente suele guardar sus
    archivos (ver _existing_search_dirs). Asi el usuario puede elegirlos
    por numero en vez de tener que escribir la ruta completa a mano.
    Retorna una lista de (ruta, etiqueta) para poder mostrar de donde
    viene cada archivo."""
    search_dirs = _existing_search_dirs()

    found = []
    seen_real_paths = set()
    for directory, label in search_dirs:
        try:
            names = os.listdir(directory)
        except Exception:
            continue
        for name in sorted(names):
            ext = os.path.splitext(name)[1].lower()
            if ext not in _SUPPORTED_EXTENSIONS or name.lower() in _IGNORED_FILENAMES:
                continue
            full_path = os.path.join(directory, name)
            real_path = os.path.realpath(full_path)
            if real_path in seen_real_paths or not os.path.isfile(full_path):
                continue
            seen_real_paths.add(real_path)
            found.append((full_path, label))

    return found


def _read_multiline_from_console():
    print()
    print("Escribe o pega tu texto en ingles. Puede tener varias lineas.")
    print(f"Cuando termines, escribe {_END_MARKER} solo en una linea y presiona Enter.")
    print("-" * 60)
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip().upper() == _END_MARKER:
            break
        lines.append(line)
    return " ".join(l.strip() for l in lines if l.strip()).strip()


def _load_plain_text_file(path):
    """Lee un archivo de texto plano (.txt, .md, .csv, .log, o
    cualquier otro), probando primero UTF-8 y despues Latin-1.
    Retorna (texto, error) - solo uno de los dos."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().strip()
    except UnicodeDecodeError:
        try:
            with open(path, "r", encoding="latin-1") as f:
                text = f.read().strip()
        except Exception as exc:
            return None, f"No se pudo leer ese archivo ({exc})."
    except Exception as exc:
        return None, f"No se pudo abrir ese archivo ({exc})."

    if not text:
        return None, "Ese archivo esta vacio."
    return text, None


def _load_docx_file(path):
    """Extrae el texto de un documento de Word (.docx). Requiere el
    paquete 'python-docx' (pip install python-docx)."""
    try:
        import docx
    except ImportError:
        return None, (
            "Para leer archivos .docx hace falta instalar un paquete: "
            "ejecuta 'pip install python-docx' y vuelve a intentar."
        )

    try:
        document = docx.Document(path)
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs).strip()
    except Exception as exc:
        return None, f"No se pudo leer ese documento de Word ({exc})."

    if not text:
        return None, "Ese documento de Word no tiene texto (¿estara vacio o son solo imagenes?)."
    return text, None


def _load_pdf_file(path):
    """Extrae el texto de un PDF. Requiere el paquete 'pypdf'
    (pip install pypdf)."""
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader  # nombre alternativo mas antiguo
        except ImportError:
            return None, (
                "Para leer archivos .pdf hace falta instalar un paquete: "
                "ejecuta 'pip install pypdf' y vuelve a intentar."
            )

    try:
        reader = PdfReader(path)
        pages_text = [(page.extract_text() or "") for page in reader.pages]
        text = "\n".join(pages_text).strip()
    except Exception as exc:
        return None, f"No se pudo leer ese PDF ({exc})."

    if not text:
        return None, "No se pudo extraer texto de ese PDF (puede ser un PDF escaneado, sin texto real)."
    return text, None


def _load_any_supported_file(path):
    """Detecta el tipo de archivo por su extension y lo convierte a
    texto plano listo para usar en el programa. Cualquier extension
    que no sea .docx/.pdf se intenta leer como texto plano (sirve para
    .txt, .md, .csv, .log, y en general cualquier archivo que ya sea
    texto)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return _load_docx_file(path)
    if ext == ".pdf":
        return _load_pdf_file(path)
    return _load_plain_text_file(path)


def _read_from_file_console():
    candidates = _find_nearby_readable_files()  # lista de (ruta, etiqueta)

    if candidates:
        print()
        print("Archivos encontrados en tu computador (.txt, .docx, .pdf):")
        for i, (path, label) in enumerate(candidates, start=1):
            print(f"  {i}) {os.path.basename(path)}   [{label}]")
        print("  0) Escribir la ruta de otro archivo a mano")
        print("-" * 60)

    for attempt in range(3):
        if candidates:
            raw = input("Elige un numero de la lista, o CANCELAR: ").strip()
        else:
            print()
            print("No se encontro ningun archivo compatible cerca. Escribe la")
            print("RUTA del archivo en TU COMPUTADOR (no es un enlace de internet).")
            print(r'Ejemplo en Windows:  C:\Users\TuNombre\Desktop\leccion.txt')
            print("Ejemplo en Mac/Linux: /home/tunombre/Escritorio/leccion.txt")
            raw = input("Ruta del archivo (.txt, .docx, .pdf) o CANCELAR: ").strip()

        if raw.upper() == "CANCELAR":
            return None

        if candidates and raw.isdigit():
            index = int(raw)
            if index == 0:
                print()
                print("Escribe la RUTA del archivo en tu computador (no un enlace de internet).")
                print(r'Ejemplo en Windows:  C:\Users\TuNombre\Desktop\leccion.txt')
                raw = input("Ruta completa del archivo: ").strip()
            elif 1 <= index <= len(candidates):
                raw = candidates[index - 1][0]
            else:
                print(f"Ese numero no esta en la lista (1 a {len(candidates)}). Intenta de nuevo.")
                continue

        path = raw.strip().strip('"')
        text, error = _load_any_supported_file(path)
        if error:
            print(f"{error} Intenta de nuevo.")
            continue
        return text

    print("Se agotaron los intentos, se usara el texto predeterminado.")
    return None


# ---------------------------------------------------------------------
# Alias publicos: mismos nombres, sin el guion bajo, para dejar claro
# que estas funciones son la API que usa `content_selector.py` (la
# pantalla grafica dentro de pygame). Evita duplicar la logica de
# busqueda y lectura de archivos en dos lugares distintos.
# ---------------------------------------------------------------------
find_nearby_readable_files = _find_nearby_readable_files
load_any_supported_file = _load_any_supported_file
# search_locations_summary ya se definio arriba sin guion bajo porque es
# de por si parte de la API publica (no repite logica de otra funcion).


def choose_content_console():
    """Muestra el menu por consola y retorna el texto elegido. Si el
    usuario cancela o algo falla, siempre cae de vuelta al texto
    predeterminado (el programa nunca se queda sin texto para leer)."""
    print("=" * 60)
    print("  AirPhonics Studio - Selecciona el texto a leer")
    print("=" * 60)
    print("  1) Usar el cuento predeterminado")
    print("  2) Cargar un archivo (.txt, .docx o .pdf)")
    print("  3) Escribir o pegar mi propio texto")
    print("-" * 60)

    choice = input("Elige una opcion (1/2/3): ").strip()

    if choice == "2":
        content = _read_from_file_console()
        if content:
            print("Texto cargado correctamente desde el archivo.\n")
            return content
        print("Se usara el texto predeterminado.\n")
        return DEFAULT_PARAGRAPH

    if choice == "3":
        content = _read_multiline_from_console()
        if content:
            print("Texto cargado correctamente.\n")
            return content
        print("No se escribio ningun texto, se usara el predeterminado.\n")
        return DEFAULT_PARAGRAPH

    print("Se usara el texto predeterminado.\n")
    return DEFAULT_PARAGRAPH
