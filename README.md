# Keystone Kappers - Editor y Juego

Editor de niveles en PyQt6 y juego en pygame para Keystone Kappers Tribute.

Versión actual: **1.0.5**.

## Novedades en 1.0.5

- Ayuda `F1` / `H` en inglés, dibujada con `alphabet.gif`, `numbers.gif` y `symbols.gif`;
  ya no requiere fuentes TTF.
- Confirmación de salida `ARE YOU SURE? (Y/N)` y textos de `GAME OVER` y
  `LEVEL XX COMPLETE!` con sprites.
- Contador de nivel de dos dígitos y nuevo icono de la aplicación.

## Capturas

### Juego
![Juego](docs/juego.png)

### Editor de bloques (ventana emergente)
![Editor de bloques](docs/paleta.png)

### Editor de niveles
![Editor de niveles](docs/nivel.png)

### Editor de teleports
![Editor de teleports](docs/teleports.png)

### Vista previa del nivel
![Vista previa del nivel](docs/vista_previa.png)

Las capturas del juego, el editor y la vista previa usan `screen07` para mostrar las
escaleras decorativas colocadas en la capa `Foreground`.

## Estructura

```
main.py            # juego pygame
main_editor.py     # editor PyQt6
rutas_app.py       # resolución de rutas de datos/recursos
assets/sounds/     # efectos de sonido (jump, step, take, loose)
assets/sprites/    # sprites del juego (K, pelota, suelo, ciudad, escaleras...)
Level01.json      # proyecto completo: bloques, pantallas y personaje principal
niveles/           # espejo de cada pantalla como <nombre>.json
icon.png           # icono de la app
resources/         # iconos SVG del editor
packaging/         # scripts para generar el paquete .deb
tests/             # pytest
docs/              # capturas del README
pyproject.toml     # metadatos, dependencias y configuración de ruff/pytest
```

## Setup

No se usa entorno virtual. Instala las dependencias en tu usuario:

```bash
python3 -m pip install --user --break-system-packages PyQt6 pygame Pillow pytest ruff
```

`--user` escribe en `~/.local` y `--break-system-packages` es necesario en Debian/Ubuntu
(regla PEP 668). No hace falta instalar el proyecto: los dos programas y `pytest`
funcionan directamente desde la raíz.

## Run

```bash
python3 main_editor.py   # editor de niveles
python3 main.py          # juego
```

El juego arranca en la pantalla que contiene el bloque de tipo `Player One`. Si no la
encuentra, usa `nivel1` y, si tampoco existe, la primera pantalla disponible. También
acepta otra pantalla por línea de comandos:

```bash
python3 main.py nombre_del_nivel
```

La pantalla inicial de este proyecto es `screen00`.

### Controles del juego

- `←` / `→`: mover a K horizontalmente.
- `Espacio`: saltar.
- `↓`: en el suelo, agacharse; en el aire, caída rápida.
- `F1` / `H`: mostrar u ocultar la ayuda (pausa el juego).
- `F11`: alternar pantalla completa.
- `F2`: reiniciar la partida desde la pantalla inicial.
- `Esc`: cerrar la ayuda o pedir confirmación para salir; en el diálogo, `Y` sale y
  `N` (o `Esc`) cancela.

La ayuda de `F1` / `H` se muestra en inglés: el título `CONTROLS` y el pie `ESC TO CLOSE`
usan tamaño completo; el resto usa las letras de `alphabet.gif` y los dígitos de
`numbers.gif` al 50%. El juego no usa fuentes TTF: la puntuación y la simbología salen de
`alphabet.gif`, `numbers.gif` y `symbols.gif` (5 frames: `!`, `(`, `)`, `/`, `?`; o de
glifos procedurales si falta).

La ventana es redimensionable y se puede maximizar. El juego se renderiza a 640×480 y se
escala manteniendo la proporción 4:3 con letterboxing.

## Paquete .deb

Genera un paquete instalable con PyInstaller y `dpkg-deb`:

```bash
./packaging/build_deb.sh
```

El paquete se escribe en `deb/keystone-kappers_<versión>_<arquitectura>.deb`. Incluye el
juego, el editor, los accesos directos y los datos base. Los ejecutables del juego y del
editor son binarios únicos de PyInstaller (`--onefile`) que incluyen Python y todas las
dependencias; no requieren Python instalado. Al arrancar, los datos editables se copian a
`~/.local/share/keystone-kappers`; los assets y recursos se actualizan desde
`/usr/share/keystone-kappers`. El lanzador guarda un hash de los datos empaquetados y,
cuando cambia, actualiza `Level01.json` y los niveles de la copia local (los niveles extra
se conservan).

Comandos instalados:

```bash
keystone-kappers          # juego
keystone-kappers-editor   # editor de niveles
```

Requiere PyInstaller:

```bash
python3 -m pip install --user --break-system-packages pyinstaller
```

## Juego

La ventana se titula **Keystone Kappers Tribute - <proyecto sin extensión>**.

- Animaciones de K: `k_rest.gif` en reposo, `k_run.gif` al caminar y `k_jump.gif` en el aire.
- K se desplaza horizontalmente a **225 px/s**.
- Los sprites de K se dibujan a su tamaño nativo (por ejemplo 32x64) cuando
  **Redimensionar imagen a 32x32** está desactivado; la caja y la máscara de colisión se
  ajustan a ese tamaño. Si la casilla está activa, se escalan a 32x32.
- Con `↓` en el suelo K se agacha usando `k_down.gif`, dibujado a 32x64, y no puede
  desplazarse lateralmente; su altura de colisión se reduce a 32 px. Al soltar `↓` se levanta
  si hay espacio.
- Los bloques con GIF multi-frame reproducen sus frames en el juego, tanto si son
  entidades dinámicas como si están fijos en una capa. La colisión usa el primer frame;
  la miniatura y la vista previa del editor muestran también el primer frame.
- Las escaleras decorativas (`Stairs Decorative Left` y `Stairs Decorative Right`) son
  bloques decorativos no colisionables y se dibujan sobre el escenario.
- El biplano se mueve a 250 px/s hacia la derecha si su posición inicial está en la
  mitad izquierda de la pantalla, o hacia la izquierda si está en la mitad derecha; al
  salir por un borde reaparece por el contrario. Su máscara de colisión sigue el
  movimiento y la animación, y el sprite se voltea horizontalmente cuando avanza hacia
  la izquierda.
- El coche de mercado (`MC`) se comporta igual que el biplano, con la misma regla de
  dirección inicial y volteo del sprite, pero a 150 px/s.
- La bolsa de oro (`Bag of Gold`) y la maleta (`Suitcase`) caen por gravedad y se detienen
  sobre el terreno. Si K las toca, desaparecen y suena `take.wav`.
- El radio (`Radio`) también cae por gravedad; al tocarlo desaparece, suena `loose.wav`,
  K queda sin control durante 1 segundo (sigue cayendo por gravedad) y el cronómetro
  pierde 10 segundos con una animación de descuento.
- Cronómetro regresivo de 90 segundos, dibujado con los frames de
  `assets/sprites/numbers.gif` (0–9) en la fila 1, columna 6. Cuando llega a 0,
  K pierde una vida y el nivel se reinicia conservando la puntuación, las vidas
  restantes y el multiplicador de velocidad actual (sin aumentar la velocidad de los
  enemigos). `F2` reinicia la partida completa.
- K empieza con **3 vidas** (máximo 3), mostradas con `k_live.gif` en la fila 1,
  columnas 0–2. Solo se pierde una vida al agotarse el cronómetro; los choques con
  pelota, biplano, Market Car o radio ya no restan vidas. Al perder la última vida
  aparece **GAME OVER** centrado en pantalla y el juego se detiene (`F2` reinicia).
- Puntuación en la fila 0, columna 7, dibujada con los mismos frames de `numbers.gif`
  teñidos de blanco; cada maleta o bolsa de oro recogida suma 50 puntos.
- El récord se guarda en `record.json` y se muestra como **HI** seguido de la mejor
  puntuación en la esquina superior derecha, con las letras de `alphabet.gif` y los
  frames de `numbers.gif`.
- Un contador de nivel de dos dígitos, centrado en la fila 0, empieza en **01** y sube
  hasta **99** cada vez que K completa un nivel. Al completarlo se muestra en el centro
  de la pantalla `LEVEL XX COMPLETE!` con las letras de `alphabet.gif`.
- El bloque **finish** termina el nivel y añade 100 puntos por cada segundo restante.
- Al completar el nivel, tras 3 segundos se reinicia automáticamente conservando la
  puntuación y las vidas; el cronómetro vuelve a 90 s y las pelotas, biplanos, Market
  Car y HH aumentan su velocidad un 10 % acumulativo por cada reinicio (K mantiene la
  suya).
- Al iniciar se cargan y pre-renderizan todas las pantallas. Lo recogido o eliminado no
  reaparece al volver. Las pelotas, los biplanos y los coches de mercado que siguen en la
  pantalla reinician su posición y velocidad inicial al entrar en ella. `F2` reconstruye
  los estados desde los JSON.
- La puntuación ocupa la fila 0; el cronómetro y las vidas se dibujan en la fila 1,
  dentro de la franja superior de 64 px.
- Sonidos desde `assets/sounds/`: salto y pasos al caminar, `take.wav` al recoger y
  `loose.wav` al activar el radio.
- Colisiones por máscara de píxeles visibles (alpha > 0) para K, HH, los bloques
  colisionables y la pelota.
- La pelota rebota en el suelo y se mueve a 120 px/s hacia la derecha si su posición
  inicial está en la mitad izquierda de la pantalla, o hacia la izquierda si está en la
  mitad derecha. Hace wrap horizontal y, al reaparecer por el borde opuesto, recupera su
  altura inicial.
- Si K toca la pelota o un biplano, el objeto desaparece, suena `loose.wav`, K queda
  sin control durante 1 segundo (sigue cayendo por gravedad) y el cronómetro pierde
  10 segundos con una animación de descuento.
- Harry Hooligan (`HH`) se mueve a 75 px/s sin gravedad ni colisiones de terreno. Al
  llegar a un borde usa la conexión de esa pantalla; si no existe, se detiene. Si toca un
  bloque `Teleport` enlazado como salida, aparece en el teleport de entrada y puede
  invertir su dirección.
- Si K atrapa a HH, se inicia una cuenta regresiva rápida del cronómetro hasta 0; por
  cada segundo descontado se suman 100 puntos. Al llegar a 0 termina el nivel y se
  reinicia automáticamente como con el bloque `E`.
- Si HH toca el bloque finish (`E`) con píxeles visibles, se provoca GAME OVER inmediato:
  K pierde todas las vidas y no se suman puntos.
- Si K sale por un lado y ese lado tiene una pantalla conectada, cambia a ella. Las
  transiciones horizontales conservan la altura y la velocidad vertical; las verticales
  reinician la velocidad vertical para que el salto sea consistente. Si no hay conexión,
  el borde actúa como pared.
- Las pantallas de destino no necesitan tener otro bloque K: se conserva el estado de K.
- Cada nivel usa su propio color de fondo (`fondo` en el JSON); si no existe, se usa el
  verde lima inicial `[50, 205, 50]`.

### Pantallas conectadas

El proyecto incluye las pantallas `screen00` a `screen07`, conectadas horizontalmente:

| Pantalla | Conexión izquierda | Conexión derecha |
| --- | --- | --- |
| `screen00` | `screen01` | — |
| `screen01` | `screen02` | `screen00` |
| `screen02` | `screen03` | `screen01` |
| `screen03` | `screen04` | `screen02` |
| `screen04` | `screen05` | `screen03` |
| `screen05` | `screen06` | `screen04` |
| `screen06` | `screen07` | `screen05` |
| `screen07` | — | `screen06` |

Cuando K cruza un borde, entra por el lado opuesto de la pantalla conectada. Las pantallas
de destino pueden omitir el bloque K: se conserva el estado de K (posición, velocidad,
dirección y sprite).

## Editor

La ventana principal abre directamente el editor de niveles; no hay pestañas y el nombre
del proyecto activo aparece en la barra de título.

### Bloques (ventana emergente)

El botón **Abrir editor de bloques** abre el editor de bloques en una ventana aparte. Allí
se editan bloques ilimitados en `Level01.json["bloques"]`: nombre, letra, color, tipo
(`Sprite`, `Platform`, `Decorative`, `Teleport`, etc.), colisionable, descripción e imagen
(`.png`, `.gif`, `.jpeg`). La vista previa muestra el color + letra y, aparte, una
miniatura de la imagen. La casilla **Redimensionar imagen a 32x32** ajusta la miniatura al
tamaño de tile. Los teleports se colocan como un bloque más, sin parámetros adicionales.

### Editor de teleports

El botón **Editor de teleports** detecta los bloques llamados/descritos `Teleport` o de
tipo `Teleport`, y permite crear conexiones entre ellos. Cada conexión une un teleport de
**salida** con uno de **entrada**; la casilla **Cambiar sentido de la velocidad** invierte
la dirección de HH al llegar. Las conexiones se guardan en `Level01.json["teleports"]`.
La zona de activación de un teleport es todo el rectángulo de su imagen, incluidos los
píxeles transparentes.

Solo puede existir un bloque de tipo `Player One` en todo el proyecto. Se elige desde
**Configuración → Personaje principal**.

### Niveles

Cada nivel tiene cuatro capas, dibujadas en este orden:

1. **Fondo**: color plano del nivel.
2. **Background**: matriz de 20×15.
3. **Main**: matriz de 20×15.
4. **Foreground**: matriz de 20×15, por encima del jugador y la pelota.

En el selector **Capa activa** eliges qué capa editar. La cuadrícula muestra únicamente
los elementos de la capa activa:

- **Fondo (color)**: solo se muestra el color de fondo; no se pueden colocar bloques.
  Se edita con **Elegir color...**.
- **Background / Main / Foreground**: se muestra solo esa capa de tiles, con un fondo a
  cuadros para representar las zonas transparentes. Clic izquierdo pinta y clic derecho
  borra en la capa seleccionada.

Las pantallas se añaden o eliminan con **Añadir** y **Eliminar** junto al selector de
pantalla.

Las **Conexiones** se eligen con desplegables dispuestos en cruz alrededor de una
miniatura de la pantalla actual. La primera opción es **None** (sin conexión); el resto
son las pantallas guardadas.

Cada pantalla se guarda en `Level01.json["pantallas"]` y se espeja en
`niveles/<nombre>.json`:

```json
{
  "nombre": "screen00",
  "capas": {
    "background": "15x20 enteros",
    "main": "15x20 enteros",
    "foreground": "15x20 enteros"
  },
  "conexiones": {
    "izquierda": "screen01",
    "derecha": "",
    "arriba": "",
    "abajo": ""
  },
  "fondo": [50, 205, 50]
}
```

- Los niveles antiguos con `"matriz"` se cargan usando esa matriz como capa `main`.
- **Vista previa** genera una imagen 640×480 usando las tres capas de tiles. Si un bloque
  no tiene imagen, se dibuja solo con su color, sin letra.
- Si una imagen supera 32×32 y no está marcada como redimensionable, se dibuja a tamaño
  original desde la esquina superior izquierda del bloque.
- El juego dibuja Fondo → Background → Main → K/pelota → Foreground.
- `Archivo` ofrece **Cargar nivel** (elige otro archivo de proyecto), **Guardar nivel**,
  **Guardar nivel como** y **Salir**.
- El lienzo de edición muestra solo la capa activa y las letras de sus bloques.
- La **Vista previa** y el juego componen todas las capas en orden.

## Persistencia

- `config.xml` (ignorado por git): geometría de la ventana, tema oscuro, último
  directorio de imágenes, último directorio de proyectos y última pantalla abierta.
- `Level01.json`: proyecto completo: bloques, pantallas y personaje principal.
- `niveles/<nombre>.json`: espejo de las capas de tiles, conexiones y color de fondo de
  cada pantalla.

## Test / Lint

```bash
pytest
pytest tests/test_main.py::test_menus
ruff check .
ruff format --check .
```
