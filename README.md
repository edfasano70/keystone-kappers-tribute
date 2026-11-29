# Keystone Kappers - Editor de Niveles

Editor de niveles para Keystone Kappers Tribute.

## Capturas

### Paleta de bloques
![Pestaña Paleta](docs/paleta.png)

### Editor de niveles
![Pestaña Nivel](docs/nivel.png)

### Vista previa del nivel
![Vista previa del nivel](docs/vista_previa.png)

Estructura plana: todo el código en `main_editor.py`, los recursos en `resources/` y
`src/` reservado para futuros módulos.

```
main_editor.py     # toda la aplicación (MainWindow, pestañas Paleta/Nivel, diálogos, main())
icon.png           # icono de la app y de "Acerca de"
resources/         # icons/*.svg
src/               # vacío (para módulos futuros)
tests/             # pytest
pyproject.toml     # ruff + pytest + metadatos
```

## Setup

No se usa entorno virtual. Solo necesitas PyQt6, pytest y ruff en tu usuario:

```bash
python3 -m pip install --user --break-system-packages PyQt6 pytest ruff
```

`--user` escribe en `~/.local` y `--break-system-packages` es necesario en Debian/Ubuntu
(regla PEP 668). No hace falta instalar el proyecto: `python3 main_editor.py` y `pytest`
funcionan directamente desde la raíz.

## Run

```bash
python3 main_editor.py
```

## Test / Lint

```bash
pytest
pytest tests/test_main.py::test_menus
ruff check .
ruff format .
```

## Persistencia

La geometría de la ventana y el tema se guardan en `config.xml` en la raíz del proyecto
(ignorado por git). También se recuerdan el último directorio usado para elegir imágenes y
el último nivel abierto, que se carga automáticamente al iniciar (o el nivel guardado más
reciente si todavía no hay ninguno registrado).

La pestaña **Paleta** edita letra, color, tipo (`Sprite`, `Platform`, `Decorative`, etc.),
colisionable, descripción e imagen (`.png`, `.gif`, `.jpeg`) de los 16 bloques (`0`-`9` y
`A`-`F`) en `bloques.json`, con una paleta rápida de 16 colores predeterminados. La vista
previa muestra el cuadro de color + letra y, aparte, una miniatura de la imagen; la casilla
**Redimensionar imagen a 32x32** muestra esa miniatura al tamaño de tile. El editor de
niveles dibuja solo color + letra.

La pestaña **Nivel** pinta una matriz de 20x15 celdas (clic izquierdo pinta, clic derecho
borra). Cada nivel se guarda con un nombre en `niveles/<nombre>.json` e incluye sus
conexiones `izquierda`, `derecha`, `arriba` y `abajo`. Usa **Guardar**, **Guardar como** y
**Abrir** para gestionar los niveles. **Vista previa** genera una imagen 640x480 del nivel
usando las imágenes de los bloques: si un bloque tiene imagen, se dibuja solo la imagen; si
no, color + letra. Si la imagen supera 32x32 y no está marcada como redimensionable, se
dibuja a tamaño original desde la esquina superior izquierda del bloque. Permite guardarla
como PNG/JPEG.
