# main.py
"""
Punto de entrada. La aplicacion arranca directamente con el cuento
predeterminado y, ya DENTRO de la propia ventana de pygame, muestra la
pantalla de "Elige el texto a leer" (ver content_selector.py) para que
el usuario escoja seguir con el predeterminado, cargar un archivo o
escribir/pegar su propio texto -- todo con botones dentro del programa,
sin consola y sin ventanas externas de Windows/Tkinter.
"""

from app import AirPhonicsApp
from content_loader import DEFAULT_PARAGRAPH


def main():
    app = AirPhonicsApp(DEFAULT_PARAGRAPH)
    app.run()


if __name__ == "__main__":
    main()
