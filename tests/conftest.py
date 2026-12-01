import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(autouse=True)
def _isolated_config(tmp_path, monkeypatch):
    import main_editor

    monkeypatch.setattr(main_editor, "CONFIG_FILE", tmp_path / "config.xml")
    monkeypatch.setattr(main_editor, "BLOQUES_FILE", tmp_path / "bloques.json")
    monkeypatch.setattr(main_editor, "PROYECTO_FILE", tmp_path / "proyecto.json")
    monkeypatch.setattr(main_editor, "NIVEL_FILE", tmp_path / "nivel.json")
    monkeypatch.setattr(main_editor, "NIVELES_DIR", tmp_path / "niveles")
