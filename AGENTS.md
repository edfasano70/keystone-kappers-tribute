# AGENTS.md

## What this is
Single-file PyQt6 desktop level editor for "Keystone Kappers Tribute", in `main_editor.py`.
The main window opens directly on the level editor (`LevelEditorWidget` + `LevelCanvas`) and shows the active project filename in the title bar. There are no tabs and no clear/reload buttons in the main window. The blocks editor (`PaletteEditorWidget`) opens as a popup dialog from the **Abrir editor de bloques** button. It edits bloques nombrados e ilimitados en `Level01.json["bloques"]`; cada bloque tiene nombre, letra (iniciales de cada palabra), color elegido con `QColorDialog`, tipo (incluye `Player One`), colisionable, descripción, imagen y `redimensionar`. El preview de color/letra y la miniatura comparten tamaño.
**Nivel** (`LevelEditorWidget` + `LevelCanvas`): each level has four layers: `fondo` color, `background`, `main`, and `foreground` tile matrices (20x15 / 32px). A layer selector chooses what to edit: `Fondo (color)` shows only the background color and disables tile painting; the three tile layers show only the active layer over a checkerboard and accept paint/erase. `limpiar()` clears the active layer (or resets the background color) when invoked programmatically. Layers render in the order `fondo`, `background`, `main`, `foreground`. "Vista previa" renders all tile layers to a 640x480 `QPixmap` (`renderizar_nivel()`): tiles with a usable slot image draw only the image (no color/letter/border), otherwise only the block color. Images render above the tile background; when `redimensionar` is false and the image exceeds 32x32, it is drawn at native size anchored to the tile's top-left.

`PLANTILLA.md` is a reference guide/template for the PyQt6 structure; it is not application code.

Python >=3.10 (running 3.12). Runtime deps: PyQt6, pygame and Pillow.

## Setup (no venv)
```
python3 -m pip install --user --break-system-packages PyQt6 pygame Pillow pytest ruff
```
`--break-system-packages` is required on Debian/Ubuntu (PEP 668); deps live in `~/.local`.

## Run
```
python3 main_editor.py   # editor
python3 main.py          # juego pygame
```
Needs a display. Importing the editor builds no widgets, so headless runs only prove import.

## Paquete .deb
```
./packaging/build_deb.sh   # PyInstaller + dpkg-deb; escribe deb/keystone-kappers_<version>_<arch>.deb
```
El paquete instala `keystone-kappers` (juego) y `keystone-kappers-editor`. PyInstaller usa `--onefile`: cada ejecutable incluye Python y sus dependencias en un solo binario. `rutas_app.py`
resuelve los datos desde `KEYSTONE_BASE_DIR`; el lanzador los copia a
`~/.local/share/keystone-kappers`. El lanzador compara `data_version` con
`~/.local/share/keystone-kappers/.data_version` y actualiza `Level01.json` y los niveles
cuando cambian los datos empaquetados.

## Test / lint
```
pytest                                  # whole suite (offscreen, 56 tests)
pytest tests/test_main.py::test_menus   # single test
ruff check .                            # clean
ruff format --check .                   # clean
```
`tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen`, provides the session `qapp` fixture, and the autouse `_isolated_config` fixture redirects `CONFIG_FILE`, `PROYECTO_FILE`, and `NIVELES_DIR` to `tmp_path`. The JSON helpers read those module constants at call time, so keep that pattern (do not bind paths as default arguments) or tests will write real files. No pytest-qt/qtbot; call `.click()` directly. Never construct widgets at import time.

## Files / data contracts
Everything resolves from the repo root via `Path(__file__).resolve().parent`, or from
`KEYSTONE_BASE_DIR` when it is set (the .deb launcher points it at
`~/.local/share/keystone-kappers`):
- `Level01.json` — global project file and source of truth: `{"bloques": {...}, "pantallas": [...], "personaje_principal": <str>, "teleports": [...]}`. Each pantalla has `nombre`, `capas`, `conexiones`, `fondo`. Each teleport link stores `salida` and `entrada` as `{pantalla, fila, col}` plus `cambiar_sentido`. Written/read by the editor and game; **Archivo → Cargar nivel** selects another project JSON.
- `niveles/<nombre>.json` — one file per named level: `{"nombre": <str>, "capas": {"background": <15x20 ints>, "main": <15x20 ints>, "foreground": <15x20 ints>}, "conexiones": {"izquierda": <str>, "derecha": <str>, "arriba": <str>, "abajo": <str>}, "fondo": [r,g,b]}`. `-1` (`VACIO`) empty; each integer is an index into the order of `Level01.json["bloques"]`. Legacy files with `"matriz"` (or a bare matrix) load it as the `main` layer; new saves use `"capas"`. Invalid names/corrupt files fall back to an empty level. The pygame game in `main.py` reads the same layers and draws `background` and `main` below K/the ball, then `foreground` above them. When K leaves through a side, `main.py` uses that side's `conexiones` entry to load the connected level and enters from the opposite edge; an empty/invalid connection blocks K at the border. Destination levels may omit the K block because K's state/assets are preserved.
- `config.xml` — gitignored; stores window geometry, `dark_mode`, `last_image_dir`, and `last_level`. Managed by `MainWindow`; a real app run writes it, and startup reopens the last saved level (or the most recently modified one when no `last_level` is stored).
- `icon.png` (256x256 app icon + About image) + `resources/icons/*.svg` (orange `#FF9800` menu/button icons).
- `assets/sprites/symbols.gif` — optional 5-frame GIF in the order `!`, `(`, `)`, `/`, `?`, same 32x16 cell size as `alphabet.gif`; if absent, the game draws those symbols procedurally. The game uses no TTF fonts.

K's animated sprites (`assets/sprites/k_rest.gif`, `k_run.gif`, `k_jump.gif`) keep their native size when the K block's `redimensionar` is false, and the game derives K's collision box/mask from the frame size (for example 32x64). When `redimensionar` is true they are scaled to 32x32. Holding `↓` on the ground crouches K with `k_down.gif` rendered at 32x64: the collision box becomes 32x32, K cannot move laterally while crouched, and releasing `↓` stands up only if there is room. Other block images with multi-frame GIFs also animate in the game using their native durations; collision uses the first frame. Block `8` (`biplane.gif`) is extracted from the tile matrix as a moving entity: it starts moving right at 250 px/s when its initial x is at or left of the screen center, and left at 250 px/s when it starts on the right half; it wraps to the opposite edge, its sprite and collision mask flip horizontally when moving left, and its collision mask follows the current animation frame. The market car (`MC`, `market_car.gif`) behaves the same but at 150 px/s. Blocks `9` (suitcase) and `A` (bag of gold) are extracted as collectibles: they fall with gravity, stop on terrain, and disappear with `take.wav` when K touches them. Block `B` (radio) also falls; on K contact it disappears, plays `loose.wav`, and removes K's control for 1 second and applies an animated 10-second countdown penalty while gravity continues to act on K. The ball and biplane are not solid obstacles for K: touching either removes it, plays `loose.wav`, and removes K's control for 1 second and applies an animated 10-second countdown penalty while gravity continues. At startup `Juego` preloads every `niveles/*.json` into an `EstadoPantalla`, pre-rendering static `fondo`, `capa_main` and `frente` surfaces and storing the per-screen dynamic lists (`recogibles`, `pelotas`, `bloques_moviles`). Transitions reuse these cached states, so collected/removed objects do not reappear. Remaining balls, biplanes and market cars are reset to their initial positions/velocities when K enters a screen. F2 restarts from the initial screen and rebuilds everything from disk. A 90-second countdown HUD is drawn at the top-left with `numbers.gif` digit frames (0–9), tinted black; when it reaches 0, K loses one life and the level restarts automatically (preserving score, remaining lives and the current speed multiplier, without increasing enemy speeds); if that was the last life, `GAME OVER` is shown and updates stop (F2 restarts). K starts with 3 lives shown as animated `k_live.gif` icons in the second HUD row; collisions with a ball, biplane, market car or radio no longer remove lives; a life is lost only when the countdown reaches 0, and losing the last life draws `GAME OVER` centered while `juego_terminado` stops updates (F2 restarts). A score is drawn at the top-right with the same digit frames, tinted white, and increases by 50 per suitcase/bag of gold collected. A persistent top score is loaded from `record.json` in `BASE_DIR` and drawn as `HI <record>` at the top-right, with the `HI` letters coming from `alphabet.gif` and the digits from the white `numbers.gif` frames; it updates whenever the current score exceeds it. A two-digit level counter is centered in the top row, starts at `01`, and increments up to `99` whenever K completes a level through the finish block or by catching HH; it is preserved across automatic level restarts and resets with F2. During the 3-second completion pause, `LEVEL XX COMPLETE!` is drawn centered (letters from `alphabet.gif`, digits from `numbers.gif`), using the completed level number. The `F1`/`H` help overlay is in English: the `CONTROLS` title and the footer `ESC TO CLOSE` use full-size `alphabet.gif` letters, and the rest renders with half-size `alphabet.gif` letters and `numbers.gif` digits (16x8); punctuation uses `symbols.gif` when present or procedural glyphs otherwise. Pressing `Esc` (with the help closed) pauses updates and draws the overlay `ARE YOU SURE? (Y/N)`, using `alphabet.gif` letters and `symbols.gif`/procedural punctuation; `Y` exits, while `N` or `Esc` cancels. The score, timer and lives HUD elements are capped to the top 32 px strip. Touching the finish block (`E`) ends the level, adds 100 points per remaining second, and sets `nivel_completado`/`juego_terminado`. After 3 seconds the level restarts automatically, preserving score and lives, resetting the timer, and increasing ball/biplane/market-car/HH speeds by 10% cumulatively (K's speed is unchanged). Harry Hooligan (`HH`, `harry.gif`) is a single global actor extracted from any screen: it moves at 75 px/s without terrain collisions, follows the connection on the edge it reaches, stops at that edge when there is none, and teleports when it overlaps the full image rectangle of a `Teleport` block linked as a salida to an entrada (transparent pixels count); the link can reverse its direction. Touching K with a visible-pixel mask starts a fast countdown to 0, adding 100 points per second removed; when it reaches 0 the level ends like the finish block and restarts automatically. Touching the finish block with a visible-pixel mask triggers GAME OVER immediately (all lives lost, no score bonus). `tests/test_game.py` covers these with SDL dummy drivers.

**Configuración → Personaje principal** elige el bloque `Player One` y lo guarda en `Level01.json["personaje_principal"]`; la pantalla inicial es la que contiene ese bloque. Guardar los bloques emite `bloques_actualizados`, que refresca el editor de nivel. El editor de nivel abre los bloques con "Abrir editor de bloques" (ventana emergente). En el editor de nivel se añaden/eliminan pantallas dinámicamente; `Archivo` ofrece Cargar/Guardar/Guardar como nivel. Las conexiones se eligen con desplegables dispuestos en cruz alrededor de una miniatura de la pantalla actual; la primera opción es `None` (sin conexión, se guarda como cadena vacía) y el resto son nombres de pantalla guardados en `conexiones`. El botón "Editor de teleports" abre una herramienta que detecta los bloques `Teleport` colocados y permite unir una salida con una entrada, con opción de cambiar el sentido de la velocidad de HH.

## Conventions
- 4-space indent, ruff style (line-length 100; lint selects E,F,I,UP,B).
- Code, comments, identifiers, and UI text are Spanish.
- PyQt6: scoped enums (`Qt.AlignmentFlag.AlignCenter`), `app.exec()` not `exec_()`, `QAction` in `QtGui`.
- Menús: `Archivo`, `Configuración`, `Ver`, `Ayuda`; los tests comprueban títulos, acciones e iconos.
- Solo puede haber un bloque `Player One` en todo el proyecto.

## Repo state
Git repo initialized; no CI. Los artefactos de `build/`, `dist/` y `deb/` no se versionan.
