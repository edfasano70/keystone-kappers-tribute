# AGENTS.md

## What this is
Single-file PyQt6 desktop level editor for "Keystone Kappers Tribute", in `main_editor.py`.
The main window has two tabs:
- **Paleta** (`PaletteEditorWidget`) — edits letter + RGB of the 16 blocks (`0`-`9`, `A`-`F`) in `bloques.json`, with a 16-color preset palette (`PALETA_RETRO`), per-block type/collidable/description, and an optional image shown as a separate thumbnail.
- **Nivel** (`LevelEditorWidget` + `LevelCanvas`) — paints a 20x15 / 32px tile grid (left click paints the active block, right click erases) and saves/loads named levels under `niveles/`, with left/right/up/down connections. "Vista previa" renders the level to a 640x480 `QPixmap` (`renderizar_nivel()`): tiles with a usable slot image draw only the image (no color/letter/border), otherwise color + letter. Images render above the tile background; when `redimensionar` is false and the image exceeds 32x32, it is drawn at native size anchored to the tile's top-left.

`PLANTILLA.md` is a reference guide/template for the PyQt6 structure; it is not application code.

Python >=3.10 (running 3.12). Only runtime dep is PyQt6.

## Setup (no venv)
```
python3 -m pip install --user --break-system-packages PyQt6 pytest ruff
```
`--break-system-packages` is required on Debian/Ubuntu (PEP 668); deps live in `~/.local`.

## Run
```
python3 main_editor.py
```
Needs a display. Importing the module builds no widgets, so headless runs only prove import.

## Test / lint
```
pytest                                  # whole suite (offscreen, 25 tests)
pytest tests/test_main.py::test_menus   # single test
ruff check .                            # clean
ruff format --check .                   # clean
```
`tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen`, provides the session `qapp` fixture, and the autouse `_isolated_config` fixture redirects `CONFIG_FILE`, `BLOQUES_FILE`, `NIVEL_FILE`, and `NIVELES_DIR` to `tmp_path`. The JSON helpers read those module constants at call time, so keep that pattern (do not bind paths as default arguments) or tests will write real files. No pytest-qt/qtbot; call `.click()` directly. Never construct widgets at import time.

## Files / data contracts
Everything resolves from the repo root via `Path(__file__).resolve().parent`:
- `bloques.json` — live customized palette: object `"0"`..`"9"`, `"A"`..`"F"` -> `{"letra": <1 char>, "color": [r,g,b], "tipo": <one of TIPOS_BLOQUE>, "colisionable": <bool>, "imagen": <str path or "">, "descripcion": <str>, "redimensionar": <bool>}`. Written by the Paleta tab; read by the Nivel tab. Missing keys/fields fall back to defaults; do not reset the file blindly. `imagen` (PNG/GIF/JPEG) is only rendered as the Paleta thumbnail (scaled to 32x32 when `redimensionar` is true); the Nivel canvas always draws color + letter. `descripcion` is free text for the block's in-game role.
- `niveles/<nombre>.json` — one file per named level: `{"nombre": <str>, "matriz": <15x20 ints>, "conexiones": {"izquierda": <str>, "derecha": <str>, "arriba": <str>, "abajo": <str>}}`. `-1` (`VACIO`) empty, `0`..`15` index `bloques.json` (`clave_bloque()` converts an int to its hex key). Invalid names/corrupt files fall back to an empty level. Legacy bare-matrix `nivel.json` is still read at startup only.
- `config.xml` — gitignored; stores window geometry, `dark_mode`, `last_image_dir`, and `last_level`. Managed by `MainWindow`; a real app run writes it, and startup reopens the last saved level (or the most recently modified one when no `last_level` is stored).
- `icon.png` (256x256 app icon + About image) + `resources/icons/*.svg` (orange `#FF9800` menu/button icons).

Saving the palette emits `bloques_actualizados`, which refreshes the Nivel tab; the Nivel tab also has its own "Recargar bloques". Select blocks via the 4x4 button grid or by pressing `0`-`9` / `A`-`F` while the Nivel tab has focus. In the Nivel tab, "Guardar" overwrites the current named level (or asks a name if unsaved), "Guardar como" prompts for a new name, and "Abrir" picks from `listar_niveles()`; connection fields are free-text level names saved under `conexiones`.

## Conventions
- 4-space indent, ruff style (line-length 100; lint selects E,F,I,UP,B).
- Code, comments, identifiers, and UI text are Spanish.
- PyQt6: scoped enums (`Qt.AlignmentFlag.AlignCenter`), `app.exec()` not `exec_()`, `QAction` in `QtGui`.
- Keep the three existing menus exactly as-is (`Archivo`, `Ver`, `Ayuda`); tests assert their titles and actions and that every action has an icon.

## Repo state
No git repo initialized (`.gitignore` exists), no CI.
