# AirPhonics Studio — Cambios realizados

## 1. Bug critico: "Cargar archivo" y "Pegar texto" no llegaban al programa

**Causa real:** `HoverButton` disparaba la accion apenas el puntero tocaba
el boton, y se repetia sola cada pocos milisegundos mientras la mano
siguiera encima (`cooldown_ms`). Al cerrar el dialogo de pegar texto o
de elegir archivo, si la mano seguia cerca del boton, el mismo se
volvia a activar de inmediato reabriendo el dialogo vacio — por eso el
texto escrito "se quedaba" sin llegar nunca al panel principal. El
mismo mecanismo hacia que "Leer todo el texto" se detuviera y volviera
a arrancar solo.

**Solucion (`ui_widgets.py`):** el boton ahora exige sostener el
puntero encima un tiempo minimo (dwell time) antes de confirmar la
accion, muestra una barra de progreso mientras se sostiene, y una vez
disparado queda "desarmado" hasta que el puntero sale del boton y
vuelve a entrar. Ya no se puede repetir solo.

**Ademas (`content_loader.py`):**
- Las ventanas de Windows/Tkinter ahora se fuerzan a abrir siempre al
  frente y a tomar el foco de teclado (`topmost`, `lift`,
  `focus_force`), evitando que queden ocultas detras de la ventana del
  programa.
- Ahora se maneja el error de archivos vacios o con codificacion rara,
  y **siempre** se muestra un mensaje de confirmacion o error en el
  panel de control ("Texto cargado: archivo.txt", "El archivo esta
  vacio", "No escribiste ningun texto"), asi el usuario nunca se queda
  sin saber si su accion funciono.

## 2. Velocidad de reaccion de los botones

Se agrego un tiempo de espera configurable por boton
(`config.HOLD_MS_*`): 1.8 segundos para Cargar archivo, Pegar texto y
Leer todo (acciones con mas consecuencia), y tiempos mas cortos para
voz/velocidad. Esto ademas resuelve el problema de que "se buguee y
repita".

## 3. Senas de mano actualizadas

Antes el codigo solo reconocia puno cerrado / mano abierta, pero la
interfaz ya mencionaba senas de Paz y Like que no estaban realmente
implementadas. Se reescribio `gesture_navigator.py`:

- **Seña de Paz** (indice + medio extendidos) -> pagina siguiente
- **Seña de Like** (puno cerrado + pulgar extendido hacia arriba) -> pagina anterior
- **Palma abierta** (los 4 dedos extendidos) -> detener lectura (nueva)

Ninguna necesita entrenamiento (se calculan con geometria simple sobre
los landmarks de MediaPipe) y ninguna se confunde con "senalar" una
palabra (que usa solo el dedo indice), a diferencia de lo que pasaba
antes.

Se agrego ademas una **leyenda fija y visible** en el panel de control
con las 3 senas (antes no estaban indicadas en ningun lado de la
interfaz).

## 4. Otros ajustes menores

- Se corrigio un uso incorrecto de canal alfa en la barra de progreso
  (pygame ignora el canal alfa en superficies normales).
- Se acortan automaticamente los nombres de archivo muy largos en el
  mensaje de confirmacion.
- Se quitaron emojis del texto en pantalla (no siempre se renderizan
  bien con `pygame.font.SysFont` segun el sistema); se reemplazaron por
  texto + un punto de color, mas seguro para una demo en vivo.

## 5. Segunda ronda de correcciones (tras probar en tu equipo)

### 5.1 Carga de texto: se volvio a consola
Los botones de "Cargar archivo" y "Pegar texto" dentro de la ventana
seguian dando problemas (dependian de que Windows abriera una ventana
de Tkinter por encima de pygame y le diera foco, algo poco confiable
controlado solo con la mano). Se quitaron esos dos botones del panel y
ahora, tal como pediste, el programa pregunta por **consola** al
arrancar (`python main.py`):

```
1) Usar el cuento predeterminado
2) Cargar un archivo .txt desde una ruta
3) Escribir o pegar mi propio texto
```

Para la opcion 3, se escribe/pega el texto (puede tener varias lineas)
y se termina escribiendo `FIN` en una linea sola. Si algo falla (ruta
invalida, archivo vacio, texto en blanco), el programa siempre cae de
vuelta al cuento predeterminado en vez de romperse. Se probo con
entradas simuladas y los tres caminos funcionan correctamente.

### 5.2 "Algunas palabras suenan, otras no" — corregido
La causa: cada vez que se senalaba una palabra, el codigo creaba un
motor de voz (`pyttsx3.init()`) NUEVO desde cero. Si el usuario pasaba
a otra palabra antes de que ese proceso (lento) terminara, la palabra
nueva se descartaba en silencio.

Ahora hay un UNICO motor de voz persistente, vivo durante toda la
ejecucion, en su propio hilo. Al senalar una palabra nueva se
interrumpe la anterior de inmediato (`engine.stop()`) y se dice la
nueva — ya no se pierde ninguna.

### 5.3 Falta de fluidez al leer todo el texto — corregido
Antes se decia palabra por palabra, cada una con un motor nuevo (por
eso sonaba cortado). Ahora se arma el parrafo completo y se manda a
decir de una sola vez, igual que el "Leer en voz alta" de Word, usando
el evento nativo del motor de voz (`started-word`) para saber que
palabra se esta diciendo en cada instante y resaltarla en pantalla sin
perder la fluidez de la oracion completa. Si el sistema no soporta ese
evento, se cae automaticamente a leer oracion por oracion completa
(sigue sonando mucho mas natural que antes, aunque el resaltado
avance por oracion en vez de por palabra exacta).

## 6. Tercera ronda: se corrigio un bug real de la libreria pyttsx3

Al probarlo, dejo de sonar cualquier cosa despues de la primera
palabra. La causa: **pyttsx3 tiene un bug conocido** donde un mismo
motor de voz (`pyttsx3.init()`) solo puede usarse para un
`runAndWait()` de forma confiable; si se reutiliza para un segundo
turno, se queda mudo sin dar ningun error. En la ronda anterior se
habia "optimizado" el codigo para reutilizar un solo motor persistente
pensando que era mas rapido, y eso fue justo lo que lo rompio. El
diseño ORIGINAL del proyecto (un motor nuevo por cada turno de habla)
no era un error, era la forma correcta de evitar este bug.

Se corrigio volviendo a un motor nuevo por cada turno de habla (cada
palabra señalada, y cada lectura completa), pero sin el otro bug real
que si habia (el candado no bloqueante que descartaba palabras en
silencio): ahora hay una sola "bandeja" con la ultima palabra pedida,
para que nunca se pierda ninguna aunque el usuario señale rapido. Se
probo con un motor de voz simulado que reproduce el bug de pyttsx3 a
proposito, incluyendo el caso que antes fallaba (varias lecturas
completas seguidas), y ahora funciona en todos los casos.

## 7. Cargar archivo: ahora busca automaticamente

Ya no hay que escribir la ruta completa a mano. Al elegir la opcion 2,
el programa busca archivos `.txt` en la carpeta del proyecto y en la
carpeta desde donde se ejecuta, y los muestra en una lista numerada
para elegir con un solo numero. Si el archivo que quieres no aparece
en la lista, sigue existiendo la opcion de escribir la ruta a mano
(opcion "0").

## Que se recomienda probar en tu maquina

1. `python main.py` y probar las 3 senas con tu propia mano — el umbral
   de "dedo extendido" puede necesitar un ajuste fino segun el angulo
   de tu camara (se ajusta en `gesture_navigator.py`).
2. Señalar varias palabras rapido seguidas y confirmar que TODAS
   suenan ahora.
3. Usar "Leer todo el texto" dos o tres veces seguidas (deteniendo y
   volviendo a arrancar) para confirmar que sigue funcionando siempre,
   no solo la primera vez.
4. Probar la opcion 2 del menu de consola con un archivo .txt puesto
   en la misma carpeta del proyecto: deberia aparecer en la lista
   numerada sin tener que escribir la ruta.

## 8. Cuarta ronda: soporte para adjuntar Word (.docx) y PDF

Ahora la opcion 2 del menu tambien acepta archivos `.docx` (Word) y
`.pdf`, ademas de `.txt`: el programa detecta el tipo de archivo por su
extension y extrae el texto automaticamente (parrafo por parrafo en
Word, pagina por pagina en PDF). Se probo con un .docx y un .pdf
reales (no simulados) y ambos se leyeron correctamente.

Esto requiere dos paquetes nuevos, ya agregados a `requirements.txt`:
`python-docx` y `pypdf`. Si no los instalas, el programa NO se rompe:
sigue funcionando normal con `.txt`, y si intentas abrir un `.docx` o
`.pdf` sin tenerlos instalados, te avisa exactamente que ejecutar
(`pip install python-docx` o `pip install pypdf`) en vez de fallar sin
explicacion. Tambien se probo ese caso a proposito.

Un PDF escaneado (que es solo una foto de texto, sin texto real
seleccionable) no se puede convertir asi — el programa te avisa de eso
tambien en vez de darte un texto vacio o con errores.

## 9. Quinta ronda: mas claridad en la busqueda de archivos

Se aclaro que al elegir "Cargar un archivo" se pide una RUTA de
archivo en el propio computador, no un enlace de internet (con
ejemplos de como se ve una ruta en Windows y en Mac/Linux). Ademas,
ahora la busqueda automatica tambien revisa el Escritorio y la carpeta
de Descargas (donde la mayoria de la gente guarda sus archivos), no
solo la carpeta del programa. La lista ahora muestra de que carpeta
viene cada archivo, por ejemplo: `leccion.txt   [Escritorio]`.

**Importante:** si ves el menu con el texto viejo ("Cargar un archivo
.txt (se buscan cerca automaticamente)") es porque estas corriendo una
carpeta de una version anterior. Asegurate de descomprimir SIEMPRE el
ultimo .zip que se te entrega, reemplazando la carpeta vieja por
completo (no solo copiando encima), para no mezclar archivos de
distintas versiones.

## 10. Sexta ronda: la seleccion de texto vuelve a la ventana (ya no es por consola)

Para el concurso, las opciones deben verse y elegirse DENTRO del
programa, no en la terminal. Se creo `content_selector.py`: una pantalla
superpuesta (overlay), dibujada encima de todo lo demas dentro de la
misma ventana de pygame, con:

- Un menu con 3 botones (predeterminado / cargar archivo / escribir o
  pegar texto), controlables con la mano (hover + tiempo sostenido,
  igual que el resto de botones del programa) o con el mouse.
- Un explorador de archivos que reutiliza la busqueda automatica que ya
  existia (Escritorio, Descargas, carpeta del programa) y los muestra
  como botones para elegir con un clic/hover, no escribiendo una ruta.
- Una caja de texto (`TextInputBox`, en `ui_widgets.py`) que vive DENTRO
  de pygame: se escribe con el teclado y se PEGA con Ctrl+V normal,
  usando el evento nativo `TEXTINPUT` de pygame/SDL (el mismo evento
  entrega tanto lo escrito como lo pegado del portapapeles).

**Por que antes fallaba al intentarlo directamente en el programa:** las
versiones anteriores dependian de abrir una ventana externa de
Windows/Tkinter por encima de pygame para pegar el texto o elegir el
archivo. Esa ventana externa necesitaba tener el foco de teclado para
que Enter, pegar, etc. funcionaran, y pygame + Tkinter compitiendo por
el foco es justo lo que causaba que el texto "se pegara" pero no se
guardara, o que la carga/descarga de archivo fallara. La solucion ahora
es no salir nunca de la ventana de pygame: todo el texto y los botones
viven en la misma superficie, con el mismo bucle de eventos.

Se puede volver a abrir el selector en cualquier momento con el nuevo
boton **"Cambiar texto"** del panel de control (no hace falta cerrar el
programa para leer un texto distinto). `main.py` ya no importa ni llama
nada de consola; `content_loader.py` se mantiene como la unica libreria
que sabe buscar/leer archivos, ahora reutilizada por la pantalla grafica
en vez de por la consola (principio POO: una responsabilidad, dos
interfaces que la consumen sin duplicar codigo).

## 11. Septima ronda: copiar/pegar real y mas claridad al "Cargar archivo"

**Pegar/copiar (`ui_widgets.py`):** el pegado con Ctrl+V dependia de que
SDL generara automaticamente un evento `TEXTINPUT` con el contenido del
portapapeles, lo cual no siempre se dispara igual en todos los equipos
(por eso a veces solo dejaba escribir a mano, pero no pegar). Ahora
`TextInputBox` atiende Ctrl+V y Ctrl+C de forma explicita con
`pygame.scrap` (el portapapeles real del sistema operativo), asi que
pegar y copiar el texto de la caja funcionan siempre igual, sin depender
de que SDL lo dispare solo. No se toco la forma de escribir a mano ni el
resto del selector.

**Claridad en "Cargar un archivo" (`content_loader.py` /
`content_selector.py`):** la pantalla de elegir archivo ya limitaba la
lista a los primeros 6 encontrados (`_MAX_FILES_SHOWN`), asi que nunca
se iba a "colapsar" aunque hubiera muchos archivos compatibles cerca;
lo que faltaba era que el usuario lo supiera. Ahora el panel muestra en
que carpetas exactas se esta buscando (carpeta del programa, carpeta
actual, Escritorio, Descargas — solo las que existan en ese equipo) y,
si de verdad hay mas archivos de los que se muestran, avisa cuantos se
encontraron en total y recuerda la opcion de escribir la ruta a mano.
La logica de busqueda de archivos no cambio en nada.


