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
niveles/           # niveles guardados como <nombre>.json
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

El juego carga `niveles/nivel1.json` por defecto. También acepta otro nivel:

```bash
python3 main.py nombre_del_nivel
```

### Controles del juego

- `←` / `→`: mover a K horizontalmente.
- `Espacio`: saltar.
- `↓`: caída rápida.
- `Esc`: salir.

La ventana es redimensionable y se puede maximizar. El juego se renderiza a 640×480 y se
escala manteniendo la proporción 4:3 con letterboxing.

## Juego

- Animaciones de K: `k_rest.gif` en reposo, `k_run.gif` al caminar y `k_jump.gif` en el aire.
- Sonidos desde `assets/sounds/`: salto y pasos al caminar.
- Colisiones por máscara de píxeles visibles (alpha > 0), tanto para K como para los
  bloques colisionables y la pelota.
- La pelota rebota en el suelo, se desplaza lateralmente y hace wrap horizontal.
- Cada nivel usa su propio color de fondo (`fondo` en el JSON); si no existe, se usa el
  verde lima inicial `[50, 205, 50]`.

## Editor

### Paleta

Edita letra, color, tipo (`Sprite`, `Platform`, `Decorative`, etc.), colisionable,
descripción e imagen (`.png`, `.gif`, `.jpeg`) de los 16 bloques (`0`-`9` y `A`-`F`) en
`bloques.json`, con una paleta rápida de 16 colores predeterminados. La vista previa muestra
el color + letra y, aparte, una miniatura de la imagen. La casilla **Redimensionar imagen a
32x32** ajusta la miniatura al tamaño de tile.

### Nivel

Pinta una matriz de 20×15 celdas (clic izquierdo pinta, clic derecho borra). Cada nivel se
guarda con un nombre en `niveles/<nombre>.json` e incluye:

```json
{
  "nombre": "nivel1",
  "matriz": "15x20 enteros",
  "conexiones": {
    "izquierda": "",
    "derecha": "",
    "arriba": "",
    "abajo": ""
  },
  "fondo": [50, 205, 50]
}
```

- El grupo **Fondo** permite elegir el color de fondo del nivel con un selector de color.
- **Vista previa** genera una imagen 640×480 usando las imágenes de los bloques. Si un
  bloque no tiene imagen, se dibuja solo con su color, sin letra.
- Si una imagen supera 32×32 y no está marcada como redimensionable, se dibuja a tamaño
  original desde la esquina superior izquierda del bloque.
- Usa **Guardar**, **Guardar como** y **Abrir** para gestionar los niveles.
- El lienzo de edición sigue mostrando las letras para facilitar la edición.

## Persistencia

- `config.xml` (ignorado por git): geometría de la ventana, tema oscuro, último directorio
  de imágenes y último nivel abierto.
- `bloques.json`: paleta y configuración de bloques.
- `niveles/<nombre>.json`: matriz, conexiones y color de fondo de cada nivel.

## Test / Lint

```bash
pytest
pytest tests/test_main.py::test_menus
ruff check .
ruff format --check .
```
