# Keystone Kappers - Editor y Juego

Editor de niveles en PyQt6 y juego en pygame para Keystone Kappers Tribute.

## Capturas

### Juego
![Juego](docs/juego.png)

### Paleta de bloques
![Pestaña Paleta](docs/paleta.png)

### Editor de niveles
![Pestaña Nivel](docs/nivel.png)

### Vista previa del nivel
![Vista previa del nivel](docs/vista_previa.png)

## Estructura

```
main.py            # juego pygame
main_editor.py     # editor PyQt6
assets/sounds/     # efectos de sonido (jump, step, take, loose)
assets/sprites/    # sprites del juego (K, pelota, suelo, ciudad...)
bloques.json       # paleta y configuración de los 16 bloques
proyecto.json      # configuración global (primera pantalla)
niveles/           # pantallas guardadas como <nombre>.json
icon.png           # icono de la app
resources/         # iconos SVG del editor
src/               # reservado para futuros módulos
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

El juego carga la pantalla indicada en `proyecto.json` (`primera_pantalla`). Si el archivo
no existe, la pantalla no es válida o el nivel no está guardado, usa `nivel1` (que debe
existir). También acepta otra pantalla por línea de comandos:

```bash
python3 main.py nombre_del_nivel
```

La primera pantalla actual es `screen00`:

```json
{
  "primera_pantalla": "screen00"
}
```

### Controles del juego

- `←` / `→`: mover a K horizontalmente.
- `Espacio`: saltar.
- `↓`: en el suelo, agacharse; en el aire, caída rápida.
- `F1` / `H`: mostrar u ocultar la ayuda (pausa el juego).
- `F11`: alternar pantalla completa.
- `F2`: reiniciar la partida desde la primera pantalla.
- `Esc`: cerrar la ayuda o salir.

La ventana es redimensionable y se puede maximizar. El juego se renderiza a 640×480 y se
escala manteniendo la proporción 4:3 con letterboxing.

## Juego

- Animaciones de K: `k_rest.gif` en reposo, `k_run.gif` al caminar y `k_jump.gif` en el aire.
- Los sprites de K se dibujan a su tamaño nativo (por ejemplo 32x64) cuando
  **Redimensionar imagen a 32x32** está desactivado; la caja y la máscara de colisión se
  ajustan a ese tamaño. Si la casilla está activa, se escalan a 32x32.
- Con `↓` en el suelo K se agacha usando `k_down.gif`, dibujado a 32x64, y puede
  desplazarse agachado; su altura de colisión se reduce a 32 px. Al soltar `↓` se levanta
  si hay espacio.
- Los bloques con GIF animado, como el biplano, reproducen sus frames en el juego.
  En los bloques estáticos la colisión usa el primer frame; la miniatura y la vista previa
  del editor muestran también el primer frame.
- El biplano se desplaza de izquierda a derecha a 200 px/s y, al salir por la derecha,
  reaparece por la izquierda. Su máscara de colisión sigue el movimiento y la animación.
- La bolsa de oro (bloque `A`) y la maleta (bloque `9`) caen por gravedad y se detienen
  sobre el terreno. Si K las toca, desaparecen y suena `take.wav`.
- El radio (bloque `B`) también cae por gravedad; al tocarlo desaparece, suena `loose.wav`
  y K queda sin control durante 3 segundos, pero sigue cayendo por gravedad.
- Cronómetro regresivo de 60 segundos en la esquina superior izquierda; al llegar a 0 el
  juego se detiene y queda congelado. `F2` reinicia la partida y el cronómetro.
- Puntuación en la esquina superior derecha; cada maleta o bolsa de oro recogida suma
  50 puntos.
- El bloque **finish** (`E`) termina el nivel y añade 100 puntos por cada segundo restante.
- Al iniciar se cargan y pre-renderizan todas las pantallas. Lo recogido o eliminado no
  reaparece al volver. Las pelotas y los biplanos que siguen en la pantalla reinician su
  posición y movimiento al entrar en ella. `F2` reconstruye los estados desde los JSON.
- El cronómetro y la puntuación ocupan como máximo 32 px de alto y quedan dentro de la
  franja superior de 32 px.
- Sonidos desde `assets/sounds/`: salto y pasos al caminar, `take.wav` al recoger y
  `loose.wav` al activar el radio.
- Colisiones por máscara de píxeles visibles (alpha > 0), tanto para K como para los
  bloques colisionables y la pelota.
- La pelota rebota en el suelo, se desplaza lateralmente y hace wrap horizontal.
- Si K toca la pelota o un biplano, el objeto desaparece, suena `loose.wav` y K queda
  sin control durante 3 segundos, pero sigue cayendo por gravedad.
- Si K sale por un lado y ese lado tiene una pantalla conectada, cambia a ella
  conservando la altura y la velocidad; si no hay conexión, el borde actúa como pared.
  Las pantallas de destino no necesitan tener otro bloque K.
- Cada nivel usa su propio color de fondo (`fondo` en el JSON); si no existe, se usa el
  verde lima inicial `[50, 205, 50]`.

### Pantallas conectadas

El proyecto incluye las pantallas `screen00`, `screen01` y `screen02`, conectadas así:

| Pantalla | Conexión izquierda | Conexión derecha |
| --- | --- | --- |
| `screen00` | `screen01` | — |
| `screen01` | `screen02` | `screen00` |
| `screen02` | — | `screen01` |

Cuando K cruza un borde, entra por el lado opuesto de la pantalla conectada. Las pantallas
de destino pueden omitir el bloque K: se conserva el estado de K (posición, velocidad,
dirección y sprite). Si no hay conexión, el borde funciona como pared.

## Editor

### Paleta

Edita letra, color, tipo (`Sprite`, `Platform`, `Decorative`, etc.), colisionable,
descripción e imagen (`.png`, `.gif`, `.jpeg`) de los 16 bloques (`0`-`9` y `A`-`F`) en
`bloques.json`, con una paleta rápida de 16 colores predeterminados. La vista previa muestra
el color + letra y, aparte, una miniatura de la imagen. La casilla **Redimensionar imagen a
32x32** ajusta la miniatura al tamaño de tile.

### Nivel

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

**Limpiar** vacía la capa activa; si está seleccionado Fondo, restablece el color inicial.

Cada nivel se guarda con un nombre en `niveles/<nombre>.json`:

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
- Usa **Guardar**, **Guardar como** y **Abrir** para gestionar los niveles.
- **Primera pantalla** abre un selector de niveles y guarda la elección en `proyecto.json`;
  el juego la usa al arrancar sin argumentos.
- Las **Conexiones** (`izquierda`, `derecha`, `arriba`, `abajo`) indican a qué pantalla
  se pasa al salir por ese lado; si están vacías, el juego mantiene a K en la pantalla.
- El lienzo de edición muestra solo la capa activa y las letras de sus bloques.
- La **Vista previa** y el juego componen todas las capas en orden.

## Persistencia

- `config.xml` (ignorado por git): geometría de la ventana, tema oscuro, último directorio
  de imágenes y último nivel abierto.
- `bloques.json`: paleta y configuración de bloques.
- `proyecto.json`: configuración global del juego; por ahora `primera_pantalla`.
- `niveles/<nombre>.json`: capas de tiles, conexiones y color de fondo de cada pantalla.

## Test / Lint

```bash
pytest
pytest tests/test_main.py::test_menus
ruff check .
ruff format --check .
```
