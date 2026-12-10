from __future__ import annotations

import os
import sys
from pathlib import Path


def resolver_base_dir() -> Path:
    ruta = os.environ.get("KEYSTONE_BASE_DIR")
    if ruta:
        return Path(ruta).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resolver_ruta_recurso(valor: str, base_dir: Path | str) -> Path:
    ruta = Path(valor)
    base = Path(base_dir)
    if not ruta.is_absolute():
        return base / ruta
    if "assets" in ruta.parts:
        indice = ruta.parts.index("assets")
        candidata = base.joinpath(*ruta.parts[indice:])
        if candidata.is_file():
            return candidata
    return ruta
