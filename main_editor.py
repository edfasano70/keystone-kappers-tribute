from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PyQt6.QtCore import QRect, Qt, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

PROGRAM_NAME = "kkle"
PROGRAM_TITLE = "Keystone Kappers Level Editor"
ABOUT_TITLE = "Keystone Kappers\nEditor de Niveles"
PROGRAM_VERSION = "0.1.0"
PROGRAM_DESCRIPTION = "Editor de niveles para Keystone Kappers Tribute"

BASE_DIR = Path(__file__).resolve().parent
RESOURCES_DIR = BASE_DIR / "resources"
ICONS_DIR = RESOURCES_DIR / "icons"
LOGO_FILE = BASE_DIR / "icon.png"

CONFIG_FILE = BASE_DIR / "config.xml"
BLOQUES_FILE = BASE_DIR / "bloques.json"
PROYECTO_FILE = BASE_DIR / "proyecto.json"
NIVEL_FILE = BASE_DIR / "nivel.json"
NIVELES_DIR = BASE_DIR / "niveles"

CONEXIONES = ("izquierda", "derecha", "arriba", "abajo")
CAPAS_NIVEL = ("background", "main", "foreground")
CAPAS_SELECCION = ("fondo", "background", "main", "foreground")
ETIQUETAS_CAPA = {
    "fondo": "Fondo (color)",
    "background": "Background",
    "main": "Main",
    "foreground": "Foreground",
}

TAM_BLOQUE = 32
COLS = 20
FILAS = 15

NUM_BLOQUES = 16
VACIO = -1
CLAVES_BLOQUE = [format(numero, "X") for numero in range(NUM_BLOQUES)]
COLOR_FONDO_INICIAL = (50, 205, 50)

PALETA_RETRO = [
    (210, 95, 25),
    (225, 195, 55),
    (45, 130, 220),
    (85, 200, 90),
    (215, 50, 65),
    (165, 85, 215),
    (240, 240, 240),
    (55, 65, 85),
    (255, 105, 180),
    (0, 200, 200),
    (180, 230, 70),
    (140, 90, 55),
    (0, 150, 130),
    (25, 45, 120),
    (250, 220, 90),
    (15, 15, 20),
]

TIPOS_BLOQUE = [
    "Sprite",
    "Platform",
    "Decorative",
    "Background",
    "Enemy",
    "Collectible",
    "Trigger",
    "Hazard",
]
TIPO_DEFAULT = TIPOS_BLOQUE[0]

BLOQUES_DEFAULT = {
    clave: {
        "letra": clave,
        "color": list(PALETA_RETRO[indice % len(PALETA_RETRO)]),
        "tipo": TIPO_DEFAULT,
        "colisionable": False,
        "imagen": "",
        "descripcion": "",
        "redimensionar": False,
    }
    for indice, clave in enumerate(CLAVES_BLOQUE)
}

DARK_STYLE = """
    QMainWindow, QWidget, QDialog { background-color: #1e1e1e; color: #e0e0e0; }
    QMenuBar { background-color: #2d2d2d; color: #e0e0e0; }
    QMenuBar::item { padding: 4px 8px; }
    QMenuBar::item:selected { background-color: #3d3d3d; }
    QMenu { background-color: #2d2d2d; color: #e0e0e0; }
    QMenu::item:selected { background-color: #FF9800; color: #1e1e1e; }
    QLabel { color: #e0e0e0; }
    QPushButton { background-color: #3d3d3d; border: 1px solid #555;
        border-radius: 3px; padding: 4px 8px; color: #e0e0e0; }
    QPushButton:hover { background-color: #4d4d4d; }
    QLineEdit, QSpinBox, QComboBox { background-color: #2d2d2d; color: #e0e0e0;
        border: 1px solid #555; padding: 2px; }
    QCheckBox { color: #e0e0e0; }
    QTabWidget::pane { border: 1px solid #3d3d3d; }
    QTabBar::tab { background-color: #2d2d2d; color: #e0e0e0; padding: 6px 12px; }
    QTabBar::tab:selected { background-color: #FF9800; color: #1e1e1e; }
"""


def _icon(name: str) -> QIcon:
    path = ICONS_DIR / f"{name}.svg"
    if path.is_file():
        return QIcon(str(path))
    return QIcon()


def _logo_icon() -> QIcon:
    if LOGO_FILE.is_file():
        return QIcon(str(LOGO_FILE))
    return QIcon()


def clave_bloque(numero: int) -> str:
    return format(numero, "X")


def _a_bool(valor) -> bool:
    if isinstance(valor, str):
        return valor.strip().lower() in {"true", "1", "si", "sí", "yes"}
    return bool(valor)


def _ruta_imagen(valor: str) -> Path | None:
    if not valor:
        return None
    ruta = Path(valor)
    if not ruta.is_absolute():
        ruta = BASE_DIR / ruta
    if ruta.suffix.lower() not in {".png", ".gif", ".jpeg", ".jpg"}:
        return None
    return ruta if ruta.is_file() else None


def _normalizar_bloques(bloques: dict) -> dict:
    normal = {}
    for clave, base in BLOQUES_DEFAULT.items():
        actual = bloques.get(clave, base)
        if not isinstance(actual, dict):
            actual = base
        letra = str(actual.get("letra", base["letra"]))[:1] or base["letra"]
        color = list(actual.get("color", base["color"]))[:3]
        color += [0] * (3 - len(color))
        try:
            valores = [max(0, min(255, int(canal))) for canal in color]
        except (TypeError, ValueError):
            valores = list(base["color"])
        tipo = actual.get("tipo", base["tipo"])
        if tipo not in TIPOS_BLOQUE:
            tipo = base["tipo"]
        colisionable = _a_bool(actual.get("colisionable", base["colisionable"]))
        imagen = actual.get("imagen", base["imagen"])
        if not isinstance(imagen, str):
            imagen = ""
        descripcion = actual.get("descripcion", base["descripcion"])
        if not isinstance(descripcion, str):
            descripcion = ""
        redimensionar = _a_bool(actual.get("redimensionar", base["redimensionar"]))
        normal[clave] = {
            "letra": letra,
            "color": valores,
            "tipo": tipo,
            "colisionable": colisionable,
            "imagen": imagen,
            "descripcion": descripcion,
            "redimensionar": redimensionar,
        }
    return normal


def cargar_bloques(ruta: Path | None = None) -> dict:
    ruta = BLOQUES_FILE if ruta is None else ruta
    try:
        with open(ruta, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data:
            return _normalizar_bloques(data)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return _normalizar_bloques({})


def guardar_bloques(bloques: dict, ruta: Path | None = None) -> None:
    ruta = BLOQUES_FILE if ruta is None else ruta
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(_normalizar_bloques(bloques), f, indent=2, ensure_ascii=False)


def ajustar_rgb(color, idx: int, delta: int) -> list[int]:
    copia = list(color)
    copia[idx] = max(0, min(255, copia[idx] + delta))
    return copia


def matriz_vacia() -> list[list[int]]:
    return [[VACIO for _ in range(COLS)] for _ in range(FILAS)]


def conexiones_vacias() -> dict[str, str]:
    return {nombre: "" for nombre in CONEXIONES}


def _matriz_valida(data) -> bool:
    if not isinstance(data, list) or len(data) != FILAS:
        return False
    for fila in data:
        if not isinstance(fila, list) or len(fila) != COLS:
            return False
        for valor in fila:
            if not isinstance(valor, int) or not (VACIO <= valor < NUM_BLOQUES):
                return False
    return True


def _normalizar_conexiones(data) -> dict[str, str]:
    normal = conexiones_vacias()
    if isinstance(data, dict):
        for nombre in CONEXIONES:
            valor = data.get(nombre, "")
            normal[nombre] = valor.strip() if isinstance(valor, str) else ""
    return normal


def _normalizar_color_fondo(valor) -> list[int]:
    if not isinstance(valor, (list, tuple)) or len(valor) < 3:
        return list(COLOR_FONDO_INICIAL)
    try:
        return [max(0, min(255, int(canal))) for canal in list(valor)[:3]]
    except (TypeError, ValueError):
        return list(COLOR_FONDO_INICIAL)


def capas_vacias() -> dict[str, list[list[int]]]:
    return {capa: matriz_vacia() for capa in CAPAS_NIVEL}


def _normalizar_capas(data) -> dict[str, list[list[int]]]:
    capas = capas_vacias()
    if _matriz_valida(data):
        capas["main"] = [fila[:] for fila in data]
        return capas
    if isinstance(data, dict):
        fuente = data.get("capas")
        main_desde_capas = False
        if isinstance(fuente, dict):
            for capa in CAPAS_NIVEL:
                if _matriz_valida(fuente.get(capa)):
                    capas[capa] = [fila[:] for fila in fuente[capa]]
                    if capa == "main":
                        main_desde_capas = True
        if not main_desde_capas and _matriz_valida(data.get("matriz")):
            capas["main"] = [fila[:] for fila in data["matriz"]]
    return capas


def normalizar_nivel(data) -> dict:
    capas = _normalizar_capas(data)
    nombre = ""
    conexiones = conexiones_vacias()
    fondo = list(COLOR_FONDO_INICIAL)
    if isinstance(data, dict):
        conexiones = _normalizar_conexiones(data.get("conexiones"))
        fondo = _normalizar_color_fondo(data.get("fondo"))
        if isinstance(data.get("nombre"), str):
            nombre = data["nombre"]
    return {"nombre": nombre, "capas": capas, "conexiones": conexiones, "fondo": fondo}


def ruta_nivel(nombre: str) -> Path:
    return NIVELES_DIR / f"{nombre}.json"


def nombre_nivel_valido(nombre: str) -> bool:
    if not nombre or nombre != nombre.strip() or nombre.startswith("."):
        return False
    return not (set(nombre) & {"/", "\\"})


def cargar_primera_pantalla() -> str:
    try:
        with open(PROYECTO_FILE, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (FileNotFoundError, json.JSONDecodeError):
        return ""
    if not isinstance(datos, dict):
        return ""
    nombre = datos.get("primera_pantalla", "")
    if not isinstance(nombre, str):
        return ""
    nombre = nombre.strip()
    if not nombre_nivel_valido(nombre) or not ruta_nivel(nombre).is_file():
        return ""
    return nombre


def guardar_primera_pantalla(nombre: str) -> Path:
    if not nombre_nivel_valido(nombre):
        raise ValueError("Nombre de pantalla inválido")
    datos = {}
    if PROYECTO_FILE.is_file():
        try:
            with open(PROYECTO_FILE, encoding="utf-8") as archivo:
                datos = json.load(archivo)
        except (FileNotFoundError, json.JSONDecodeError):
            datos = {}
        if not isinstance(datos, dict):
            datos = {}
    datos["primera_pantalla"] = nombre
    PROYECTO_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(PROYECTO_FILE, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, indent=2, ensure_ascii=False)
    return PROYECTO_FILE


def listar_niveles() -> list[str]:
    if not NIVELES_DIR.is_dir():
        return []
    return sorted(ruta.stem for ruta in NIVELES_DIR.glob("*.json") if ruta.is_file())


def cargar_nivel(nombre: str | None = None) -> dict:
    ruta = NIVEL_FILE if nombre is None else ruta_nivel(nombre)
    try:
        with open(ruta, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        nivel = normalizar_nivel(None)
        nivel["nombre"] = nombre or ""
        return nivel
    nivel = normalizar_nivel(data)
    nivel["nombre"] = nombre or nivel["nombre"]
    return nivel


def guardar_nivel(nivel: dict, nombre: str | None = None) -> Path:
    nombre = nombre if nombre is not None else str(nivel.get("nombre", ""))
    if not nombre_nivel_valido(nombre):
        raise ValueError("Nombre de nivel inválido")
    capas = _normalizar_capas({"capas": nivel.get("capas"), "matriz": nivel.get("matriz")})
    payload = {
        "nombre": nombre,
        "capas": capas,
        "conexiones": _normalizar_conexiones(nivel.get("conexiones")),
        "fondo": _normalizar_color_fondo(nivel.get("fondo")),
    }
    NIVELES_DIR.mkdir(parents=True, exist_ok=True)
    ruta = ruta_nivel(nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return ruta


def _color_contraste(color) -> QColor:
    if sum(color) > 420:
        return QColor(15, 15, 20)
    return QColor(245, 245, 250)


class AboutDialog(QDialog):
    """Diálogo modal 'Acerca de'."""

    def __init__(self, parent=None, dark_mode: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle("Acerca de")
        self.setWindowIcon(_logo_icon())
        self.setFixedSize(300, 320)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(15, 15, 15, 15)

        pixmap = QPixmap(str(LOGO_FILE))
        if not pixmap.isNull():
            logo_label = QLabel()
            logo_label.setPixmap(
                pixmap.scaled(
                    120,
                    120,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(logo_label)

        name_label = QLabel(ABOUT_TITLE)
        name_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(name_label)

        version_label = QLabel(f"v{PROGRAM_VERSION}")
        version_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version_label)

        desc_label = QLabel(PROGRAM_DESCRIPTION)
        desc_label.setFont(QFont("Arial", 9))
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        close_btn = QPushButton("Cerrar")
        close_btn.setFixedWidth(90)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        if dark_mode:
            self.setStyleSheet(DARK_STYLE)


class HelpDialog(QDialog):
    """Diálogo modal con las instrucciones de uso."""

    def __init__(self, parent=None, dark_mode: bool = False) -> None:
        super().__init__(parent)
        self.setWindowTitle("Instrucciones")
        self.setWindowIcon(_logo_icon())
        self.setFixedSize(390, 260)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(f"Cómo usar {PROGRAM_TITLE}")
        title_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(title_label)

        instructions = (
            "1. Usa la pestaña <b>Paleta</b> para editar letras y colores de los bloques.<br>"
            "2. Usa la pestaña <b>Nivel</b> para pintar el mapa y elegir la primera pantalla.<br>"
            "3. Usa <b>Ver &rarr; Alternar modo oscuro/claro</b> para cambiar el tema.<br>"
            "4. Consulta <b>Ayuda &rarr; Acerca de...</b> para ver la versión."
        )
        text_label = QLabel(instructions)
        text_label.setFont(QFont("Arial", 9))
        text_label.setWordWrap(True)
        layout.addWidget(text_label)

        layout.addStretch()

        close_btn = QPushButton("Cerrar")
        close_btn.setFixedWidth(90)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        if dark_mode:
            self.setStyleSheet(DARK_STYLE)


class PaletteEditorWidget(QWidget):
    """Editor de la paleta de bloques (equivalente a editor2.py)."""

    bloques_actualizados = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.bloques = cargar_bloques()
        self.slot = CLAVES_BLOQUE[0]
        self.rgb_spins: list[QSpinBox] = []
        self._build_ui()
        self._cargar_slot()

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        izquierda = QVBoxLayout()
        previews = QHBoxLayout()

        columna_color = QVBoxLayout()
        columna_color.addWidget(QLabel("Color / letra"))
        self.preview = QLabel()
        self.preview.setFixedSize(192, 192)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        columna_color.addWidget(self.preview)
        columna_color.addStretch()

        columna_imagen = QVBoxLayout()
        columna_imagen.addWidget(QLabel("Miniatura"))
        self.thumbnail = QLabel()
        self.thumbnail.setFixedSize(128, 128)
        self.thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        columna_imagen.addWidget(self.thumbnail)
        columna_imagen.addStretch()

        previews.addLayout(columna_color)
        previews.addLayout(columna_imagen)
        izquierda.addLayout(previews)

        self.resumen = QLabel()
        self.resumen.setWordWrap(True)
        izquierda.addWidget(self.resumen)
        izquierda.addStretch()

        derecha = QVBoxLayout()

        fila_slot = QHBoxLayout()
        fila_slot.addWidget(QLabel("Slot:"))
        self.slot_selector = QComboBox()
        for clave in CLAVES_BLOQUE:
            self.slot_selector.addItem(clave, clave)
        self.slot_selector.currentIndexChanged.connect(self._on_slot_changed)
        fila_slot.addWidget(self.slot_selector)
        fila_slot.addStretch()
        derecha.addLayout(fila_slot)

        fila_letra = QHBoxLayout()
        fila_letra.addWidget(QLabel("Letra:"))
        self.letter_input = QLineEdit()
        self.letter_input.setMaxLength(1)
        self.letter_input.textChanged.connect(self._on_letter_changed)
        fila_letra.addWidget(self.letter_input)
        fila_letra.addStretch()
        derecha.addLayout(fila_letra)

        fila_imagen = QHBoxLayout()
        fila_imagen.addWidget(QLabel("Imagen:"))
        self.imagen_input = QLineEdit()
        self.imagen_input.setReadOnly(True)
        self.imagen_input.setPlaceholderText("sin imagen")
        fila_imagen.addWidget(self.imagen_input)
        elegir_btn = QPushButton("Elegir...")
        elegir_btn.clicked.connect(self._elegir_imagen)
        quitar_btn = QPushButton("Quitar")
        quitar_btn.clicked.connect(self._quitar_imagen)
        fila_imagen.addWidget(elegir_btn)
        fila_imagen.addWidget(quitar_btn)
        derecha.addLayout(fila_imagen)

        self.redimensionar_check = QCheckBox("Redimensionar imagen a 32x32")
        self.redimensionar_check.toggled.connect(self._on_redimensionar_changed)
        derecha.addWidget(self.redimensionar_check)

        fila_tipo = QHBoxLayout()
        fila_tipo.addWidget(QLabel("Tipo:"))
        self.tipo_selector = QComboBox()
        self.tipo_selector.addItems(TIPOS_BLOQUE)
        self.tipo_selector.currentTextChanged.connect(self._on_tipo_changed)
        fila_tipo.addWidget(self.tipo_selector)
        fila_tipo.addStretch()
        derecha.addLayout(fila_tipo)

        self.colisionable_check = QCheckBox("Colisionable")
        self.colisionable_check.toggled.connect(self._on_colisionable_changed)
        derecha.addWidget(self.colisionable_check)

        fila_descripcion = QHBoxLayout()
        fila_descripcion.addWidget(QLabel("Descripción:"))
        self.descripcion_input = QLineEdit()
        self.descripcion_input.setPlaceholderText("función del bloque en el juego")
        self.descripcion_input.textChanged.connect(self._on_descripcion_changed)
        fila_descripcion.addWidget(self.descripcion_input)
        derecha.addLayout(fila_descripcion)

        for nombre, idx in (("R", 0), ("G", 1), ("B", 2)):
            fila_rgb = QHBoxLayout()
            fila_rgb.addWidget(QLabel(nombre))
            spin = QSpinBox()
            spin.setRange(0, 255)
            spin.valueChanged.connect(lambda valor, i=idx: self._on_rgb_changed(i, valor))
            fila_rgb.addWidget(spin)
            self.rgb_spins.append(spin)
            derecha.addLayout(fila_rgb)

        paleta_grid = QGridLayout()
        paleta_grid.addWidget(QLabel("Paleta:"), 0, 0, 1, 4)
        for idx, color in enumerate(PALETA_RETRO):
            boton = QPushButton()
            boton.setFixedSize(54, 54)
            boton.setStyleSheet(
                f"background-color: rgb({color[0]},{color[1]},{color[2]});"
                " border: 1px solid #dcdce6;"
            )
            boton.clicked.connect(lambda _checked=False, c=tuple(color): self._aplicar_color(c))
            paleta_grid.addWidget(boton, 1 + idx // 4, idx % 4)
        derecha.addLayout(paleta_grid)

        fila_botones = QHBoxLayout()
        guardar_btn = QPushButton(_icon("save"), "Guardar")
        guardar_btn.clicked.connect(self.guardar)
        recargar_btn = QPushButton(_icon("refresh"), "Recargar")
        recargar_btn.clicked.connect(self.recargar)
        fila_botones.addWidget(guardar_btn)
        fila_botones.addWidget(recargar_btn)
        derecha.addLayout(fila_botones)

        self.status = QLabel("")
        derecha.addWidget(self.status)
        derecha.addStretch()

        layout.addLayout(izquierda)
        layout.addLayout(derecha)

    def _cargar_slot(self) -> None:
        bloque = self.bloques[self.slot]
        self.letter_input.blockSignals(True)
        self.letter_input.setText(bloque["letra"])
        self.letter_input.blockSignals(False)
        self.tipo_selector.blockSignals(True)
        self.tipo_selector.setCurrentText(bloque["tipo"])
        self.tipo_selector.blockSignals(False)
        self.colisionable_check.blockSignals(True)
        self.colisionable_check.setChecked(bloque["colisionable"])
        self.colisionable_check.blockSignals(False)
        self.imagen_input.setText(bloque["imagen"])
        self.descripcion_input.blockSignals(True)
        self.descripcion_input.setText(bloque["descripcion"])
        self.descripcion_input.blockSignals(False)
        self.redimensionar_check.blockSignals(True)
        self.redimensionar_check.setChecked(bloque["redimensionar"])
        self.redimensionar_check.blockSignals(False)
        for spin, valor in zip(self.rgb_spins, bloque["color"], strict=False):
            spin.blockSignals(True)
            spin.setValue(valor)
            spin.blockSignals(False)
        self._actualizar_preview()

    def _on_slot_changed(self, index: int) -> None:
        datos = self.slot_selector.itemData(index)
        if datos is None:
            return
        self.slot = datos
        self._cargar_slot()

    def _on_letter_changed(self, texto: str) -> None:
        self.bloques[self.slot]["letra"] = texto[:1] or " "
        self._actualizar_preview()

    def _on_tipo_changed(self, texto: str) -> None:
        self.bloques[self.slot]["tipo"] = texto
        self._actualizar_preview()

    def _on_colisionable_changed(self, activo: bool) -> None:
        self.bloques[self.slot]["colisionable"] = activo
        self._actualizar_preview()

    def _on_descripcion_changed(self, texto: str) -> None:
        self.bloques[self.slot]["descripcion"] = texto

    def _on_redimensionar_changed(self, activo: bool) -> None:
        self.bloques[self.slot]["redimensionar"] = activo
        self._actualizar_preview()

    def _elegir_imagen(self) -> None:
        ventana = self.window()
        directorio = getattr(ventana, "last_image_dir", "") or str(BASE_DIR)
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen",
            directorio,
            "Imágenes (*.png *.gif *.jpeg *.jpg)",
        )
        if not ruta:
            return
        if hasattr(ventana, "last_image_dir"):
            ventana.last_image_dir = str(Path(ruta).parent)
        self.bloques[self.slot]["imagen"] = ruta
        self.imagen_input.setText(ruta)
        self._actualizar_preview()
        self.status.setText("Imagen asignada (guarda la paleta para conservarla)")

    def _quitar_imagen(self) -> None:
        self.bloques[self.slot]["imagen"] = ""
        self.imagen_input.clear()
        self._actualizar_preview()

    def _on_rgb_changed(self, idx: int, valor: int) -> None:
        self.bloques[self.slot]["color"][idx] = valor
        self._actualizar_preview()

    def _aplicar_color(self, color) -> None:
        self.bloques[self.slot]["color"] = [int(canal) for canal in color]
        for spin, valor in zip(self.rgb_spins, self.bloques[self.slot]["color"], strict=False):
            spin.blockSignals(True)
            spin.setValue(valor)
            spin.blockSignals(False)
        self._actualizar_preview()

    def _actualizar_preview(self) -> None:
        bloque = self.bloques[self.slot]
        r, g, b = bloque["color"]
        letra = bloque["letra"] or " "
        contraste = _color_contraste(bloque["color"])
        self.preview.setPixmap(QPixmap())
        self.preview.setStyleSheet(
            f"background-color: rgb({r},{g},{b});"
            f" color: rgb({contraste.red()},{contraste.green()},{contraste.blue()});"
            " border: 2px solid #e6e6f0; font-size: 64px; font-weight: bold;"
        )
        self.preview.setText(letra)

        ruta_imagen = _ruta_imagen(bloque.get("imagen", ""))
        pixmap = QPixmap(str(ruta_imagen)) if ruta_imagen is not None else QPixmap()
        if not pixmap.isNull():
            self.thumbnail.setStyleSheet("border: 2px solid #e6e6f0;")
            self.thumbnail.setText("")
            if bloque["redimensionar"]:
                self.thumbnail.setPixmap(
                    pixmap.scaled(
                        32,
                        32,
                        Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            else:
                self.thumbnail.setPixmap(
                    pixmap.scaled(
                        self.thumbnail.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        else:
            self.thumbnail.setPixmap(QPixmap())
            self.thumbnail.setStyleSheet("border: 2px dashed #777; color: #999;")
            self.thumbnail.setText("Sin imagen")

        colisionable = "Sí" if bloque["colisionable"] else "No"
        imagen = Path(bloque["imagen"]).name if bloque.get("imagen") else "(ninguna)"
        self.resumen.setText(
            f"Slot {self.slot} | Letra: '{letra}' | RGB: {bloque['color']}\n"
            f"Tipo: {bloque['tipo']} | Colisionable: {colisionable}\n"
            f"Imagen: {imagen}"
        )

    def guardar(self) -> None:
        guardar_bloques(self.bloques)
        self.status.setText("Paleta guardada en bloques.json")
        self.bloques_actualizados.emit()

    def recargar(self) -> None:
        self.bloques = cargar_bloques()
        self._cargar_slot()
        self.status.setText("Paleta recargada desde bloques.json")
        self.bloques_actualizados.emit()


class LevelCanvas(QWidget):
    """Lienzo 20x15 que dibuja y edita la matriz del nivel."""

    def __init__(self, editor: LevelEditorWidget) -> None:
        super().__init__(editor)
        self.editor = editor
        self.setFixedSize(COLS * TAM_BLOQUE, FILAS * TAM_BLOQUE)
        self._fuente = QFont("monospace", 12, QFont.Weight.Bold)

    def _pintar_cuadros(self, painter: QPainter) -> None:
        lado = TAM_BLOQUE // 2
        for y in range(0, self.height(), lado):
            for x in range(0, self.width(), lado):
                color = (
                    QColor(242, 242, 244)
                    if (x // lado + y // lado) % 2 == 0
                    else QColor(224, 224, 230)
                )
                painter.fillRect(x, y, lado, lado, color)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        capa = self.editor.capa_activa
        if capa == "fondo":
            painter.fillRect(self.rect(), QColor(*self.editor.fondo))
        else:
            self._pintar_cuadros(painter)
        painter.setPen(QColor(38, 38, 48))
        for fila in range(FILAS):
            for col in range(COLS):
                painter.drawRect(QRect(col * TAM_BLOQUE, fila * TAM_BLOQUE, TAM_BLOQUE, TAM_BLOQUE))
        if capa in CAPAS_NIVEL:
            matriz = self.editor.capas[capa]
            for fila in range(FILAS):
                for col in range(COLS):
                    valor = matriz[fila][col]
                    if valor == VACIO:
                        continue
                    rect = QRect(col * TAM_BLOQUE, fila * TAM_BLOQUE, TAM_BLOQUE, TAM_BLOQUE)
                    clave = clave_bloque(valor)
                    bloque = self.editor.bloques.get(
                        clave, {"letra": "?", "color": [150, 150, 150]}
                    )
                    color = bloque["color"]
                    painter.fillRect(rect, QColor(color[0], color[1], color[2]))
                    painter.setPen(QColor(30, 30, 38))
                    painter.drawRect(rect)
                    if self.editor.mostrar_letras:
                        painter.setPen(_color_contraste(color))
                        painter.setFont(self._fuente)
                        painter.drawText(
                            rect,
                            Qt.AlignmentFlag.AlignCenter,
                            str(bloque["letra"])[:1],
                        )
        painter.end()

    def _pintar(self, punto, borrar: bool) -> None:
        if self.editor.capa_activa not in CAPAS_NIVEL:
            return
        col = punto.x() // TAM_BLOQUE
        fila = punto.y() // TAM_BLOQUE
        if not (0 <= col < COLS and 0 <= fila < FILAS):
            return
        nuevo = VACIO if borrar else self.editor.slot_activo
        matriz = self.editor.capas[self.editor.capa_activa]
        if matriz[fila][col] != nuevo:
            matriz[fila][col] = nuevo
            self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pintar(event.position().toPoint(), False)
        elif event.button() == Qt.MouseButton.RightButton:
            self._pintar(event.position().toPoint(), True)

    def mouseMoveEvent(self, event) -> None:
        botones = event.buttons()
        if botones & Qt.MouseButton.LeftButton:
            self._pintar(event.position().toPoint(), False)
        elif botones & Qt.MouseButton.RightButton:
            self._pintar(event.position().toPoint(), True)


def _capas_para_render(capas) -> dict[str, list[list[int]]]:
    if isinstance(capas, dict) and "capas" in capas:
        return _normalizar_capas(capas)
    if isinstance(capas, dict):
        return _normalizar_capas({"capas": capas})
    return _normalizar_capas(capas)


def renderizar_nivel(capas, bloques: dict, fondo: list[int] | None = None) -> QPixmap:
    capas_norm = _capas_para_render(capas)
    pixmap = QPixmap(COLS * TAM_BLOQUE, FILAS * TAM_BLOQUE)
    color_fondo = QColor(*_normalizar_color_fondo(fondo))
    pixmap.fill(color_fondo)
    painter = QPainter(pixmap)
    for capa in CAPAS_NIVEL:
        matriz = capas_norm[capa]
        imagenes: list[tuple[QRect, QPixmap, dict]] = []
        for fila in range(FILAS):
            for col in range(COLS):
                valor = matriz[fila][col]
                if valor == VACIO:
                    continue
                rect = QRect(col * TAM_BLOQUE, fila * TAM_BLOQUE, TAM_BLOQUE, TAM_BLOQUE)
                clave = clave_bloque(valor)
                bloque = bloques.get(clave, BLOQUES_DEFAULT.get(clave, {}))
                ruta_imagen = _ruta_imagen(bloque.get("imagen", ""))
                imagen = QPixmap(str(ruta_imagen)) if ruta_imagen is not None else QPixmap()
                if not imagen.isNull():
                    imagenes.append((rect, imagen, bloque))
                    continue
                color = bloque.get("color", [150, 150, 150])
                painter.fillRect(rect, QColor(color[0], color[1], color[2]))
        for rect, imagen, bloque in imagenes:
            if bloque.get("redimensionar"):
                escalada = imagen.scaled(
                    TAM_BLOQUE,
                    TAM_BLOQUE,
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                painter.drawPixmap(rect.topLeft(), escalada)
            elif imagen.width() > TAM_BLOQUE or imagen.height() > TAM_BLOQUE:
                painter.drawPixmap(rect.topLeft(), imagen)
            else:
                escalada = imagen.scaled(
                    TAM_BLOQUE,
                    TAM_BLOQUE,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                x = rect.x() + (TAM_BLOQUE - escalada.width()) // 2
                y = rect.y() + (TAM_BLOQUE - escalada.height()) // 2
                painter.drawPixmap(x, y, escalada)
    painter.end()
    return pixmap


class LevelPreviewDialog(QDialog):
    """Muestra una imagen renderizada del nivel actual."""

    def __init__(self, pixmap: QPixmap, nombre: str, parent=None, dark_mode: bool = False) -> None:
        super().__init__(parent)
        self.pixmap = pixmap
        self.nombre = nombre or "nivel"
        self.setWindowTitle("Vista previa del nivel")
        self.setWindowIcon(_logo_icon())

        layout = QVBoxLayout(self)
        titulo = QLabel(f"Nivel: {self.nombre}")
        titulo.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        layout.addWidget(titulo)

        imagen_label = QLabel()
        imagen_label.setPixmap(pixmap)
        imagen_label.setFixedSize(pixmap.size())
        layout.addWidget(imagen_label, alignment=Qt.AlignmentFlag.AlignCenter)

        botones = QHBoxLayout()
        guardar_btn = QPushButton(_icon("save"), "Guardar imagen...")
        guardar_btn.clicked.connect(self.guardar_imagen)
        cerrar_btn = QPushButton("Cerrar")
        cerrar_btn.clicked.connect(self.accept)
        botones.addStretch()
        botones.addWidget(guardar_btn)
        botones.addWidget(cerrar_btn)
        layout.addLayout(botones)

        self.resize(680, 560)
        if dark_mode:
            self.setStyleSheet(DARK_STYLE)

    def guardar_imagen(self) -> None:
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar imagen del nivel",
            f"{self.nombre}.png",
            "PNG (*.png);;JPEG (*.jpg *.jpeg)",
        )
        if not ruta:
            return
        ruta_path = Path(ruta)
        if not ruta_path.suffix:
            ruta_path = ruta_path.with_suffix(".png")
        if not self.pixmap.save(str(ruta_path)):
            QMessageBox.warning(self, "No se pudo guardar", f"No se pudo escribir {ruta_path}.")


class LevelEditorWidget(QWidget):
    """Editor de niveles con nombre y conexiones."""

    primera_pantalla_cambiada = pyqtSignal(str)

    def __init__(
        self,
        parent=None,
        nombre_inicial: str = "",
        primera_pantalla_inicial: str = "",
    ) -> None:
        super().__init__(parent)
        self.bloques = cargar_bloques()
        if nombre_inicial and ruta_nivel(nombre_inicial).is_file():
            nivel = cargar_nivel(nombre_inicial)
        else:
            nivel = cargar_nivel()
        self.nombre_nivel = nivel["nombre"]
        self.primera_pantalla = primera_pantalla_inicial
        self.capas = _normalizar_capas(nivel)
        self.conexiones = nivel["conexiones"]
        self.fondo = _normalizar_color_fondo(nivel.get("fondo"))
        self.capa_activa = "main"
        self.slot_activo = 0
        self.mostrar_letras = True
        self.slot_buttons: list[QPushButton] = []
        self.conexion_inputs: dict[str, QLineEdit] = {}
        self._build_ui()
        self._actualizar_slots()
        self._actualizar_primera_pantalla()
        self._aplicar_nivel(nivel)

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        columna_lienzo = QVBoxLayout()
        self.canvas = LevelCanvas(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setWidget(self.canvas)
        scroll.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        columna_lienzo.addWidget(scroll)
        self.status = QLabel(
            "Clic izquierdo: pintar | Clic derecho: borrar | 0-9/A-F: elegir bloque"
        )
        columna_lienzo.addWidget(self.status)
        layout.addLayout(columna_lienzo)

        controles = QVBoxLayout()

        fila_nombre = QHBoxLayout()
        fila_nombre.addWidget(QLabel("Nivel:"))
        self.nombre_label = QLabel()
        fila_nombre.addWidget(self.nombre_label)
        fila_nombre.addStretch()
        controles.addLayout(fila_nombre)

        fila_primera_pantalla = QHBoxLayout()
        fila_primera_pantalla.addWidget(QLabel("Primera pantalla:"))
        self.primera_pantalla_label = QLabel()
        fila_primera_pantalla.addWidget(self.primera_pantalla_label)
        self.boton_primera_pantalla = QPushButton(_icon("preview"), "Elegir...")
        self.boton_primera_pantalla.clicked.connect(self.elegir_primera_pantalla)
        fila_primera_pantalla.addWidget(self.boton_primera_pantalla)
        fila_primera_pantalla.addStretch()
        controles.addLayout(fila_primera_pantalla)

        fila_capa = QHBoxLayout()
        fila_capa.addWidget(QLabel("Capa activa:"))
        self.capa_selector = QComboBox()
        for capa in CAPAS_SELECCION:
            self.capa_selector.addItem(ETIQUETAS_CAPA[capa], capa)
        self.capa_selector.currentIndexChanged.connect(self._on_capa_changed)
        fila_capa.addWidget(self.capa_selector)
        fila_capa.addStretch()
        controles.addLayout(fila_capa)

        archivo_grid = QGridLayout()
        abrir_btn = QPushButton(_icon("folder_open"), "Abrir")
        abrir_btn.clicked.connect(self.abrir)
        guardar_btn = QPushButton(_icon("save"), "Guardar")
        guardar_btn.clicked.connect(self.guardar)
        guardar_como_btn = QPushButton(_icon("save_as"), "Guardar como")
        guardar_como_btn.clicked.connect(self.guardar_como)
        preview_btn = QPushButton(_icon("preview"), "Vista previa")
        preview_btn.clicked.connect(self.vista_previa)
        archivo_grid.addWidget(abrir_btn, 0, 0)
        archivo_grid.addWidget(guardar_btn, 0, 1)
        archivo_grid.addWidget(guardar_como_btn, 1, 0, 1, 2)
        archivo_grid.addWidget(preview_btn, 2, 0, 1, 2)
        controles.addLayout(archivo_grid)

        grupo_conexiones = QGroupBox("Conexiones")
        form = QGridLayout(grupo_conexiones)
        for fila, nombre in enumerate(CONEXIONES):
            campo = QLineEdit()
            campo.setPlaceholderText("nombre del nivel")
            self.conexion_inputs[nombre] = campo
            form.addWidget(QLabel(nombre.capitalize()), fila, 0)
            form.addWidget(campo, fila, 1)
        controles.addWidget(grupo_conexiones)

        grupo_fondo = QGroupBox("Fondo")
        fondo_layout = QHBoxLayout(grupo_fondo)
        self.muestra_fondo = QLabel()
        self.muestra_fondo.setFixedSize(24, 24)
        self.boton_fondo = QPushButton("Elegir color...")
        self.boton_fondo.clicked.connect(self._elegir_fondo)
        fondo_layout.addWidget(self.muestra_fondo)
        fondo_layout.addWidget(self.boton_fondo)
        controles.addWidget(grupo_fondo)

        controles.addWidget(QLabel("Bloque activo:"))
        grid = QGridLayout()
        for numero, clave in enumerate(CLAVES_BLOQUE):
            boton = QPushButton()
            boton.setCheckable(True)
            boton.clicked.connect(lambda _checked=False, n=numero: self._seleccionar_slot(n))
            grid.addWidget(boton, numero // 4, numero % 4)
            self.slot_buttons.append(boton)

            atajo = QShortcut(QKeySequence(clave), self)
            atajo.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            atajo.activated.connect(lambda n=numero: self._seleccionar_slot(n))
        controles.addLayout(grid)

        self.check_letras = QCheckBox("Mostrar letras")
        self.check_letras.setChecked(True)
        self.check_letras.toggled.connect(self._on_toggle_letras)
        controles.addWidget(self.check_letras)

        limpiar_btn = QPushButton(_icon("delete"), "Limpiar")
        limpiar_btn.clicked.connect(self.limpiar)
        recargar_btn = QPushButton(_icon("refresh"), "Recargar bloques")
        recargar_btn.clicked.connect(self.recargar_bloques)
        controles.addWidget(limpiar_btn)
        controles.addWidget(recargar_btn)
        controles.addStretch()
        layout.addLayout(controles)

    def _actualizar_slots(self) -> None:
        for numero, boton in enumerate(self.slot_buttons):
            clave = CLAVES_BLOQUE[numero]
            bloque = self.bloques.get(clave, BLOQUES_DEFAULT[clave])
            boton.setText(f"{clave}: '{bloque['letra']}'")
            boton.setChecked(numero == self.slot_activo)

    def _seleccionar_slot(self, numero: int) -> None:
        self.slot_activo = numero
        self._actualizar_slots()
        if self.capa_activa == "fondo":
            self.status.setText("Capa Fondo: elige un color; no se colocan bloques")
        else:
            self.status.setText(
                f"Bloque {clave_bloque(numero)} seleccionado · "
                f"Capa: {ETIQUETAS_CAPA[self.capa_activa]}"
            )

    def _actualizar_estado_capa(self) -> None:
        habilitado = self.capa_activa != "fondo"
        for boton in self.slot_buttons:
            boton.setEnabled(habilitado)
        self.check_letras.setEnabled(habilitado)

    def _on_capa_changed(self, _indice: int) -> None:
        capa = self.capa_selector.currentData()
        if capa not in CAPAS_SELECCION:
            return
        self.capa_activa = capa
        self._actualizar_estado_capa()
        if capa == "fondo":
            self.status.setText("Capa Fondo: elige un color; no se colocan bloques")
        else:
            self.status.setText(f"Capa activa: {ETIQUETAS_CAPA[capa]}")
        self.canvas.update()

    def _on_toggle_letras(self, activo: bool) -> None:
        self.mostrar_letras = activo
        self.canvas.update()

    def _actualizar_nombre(self) -> None:
        self.nombre_label.setText(self.nombre_nivel or "(sin guardar)")

    def _actualizar_primera_pantalla(self) -> None:
        self.primera_pantalla_label.setText(self.primera_pantalla or "(sin definir)")

    def elegir_primera_pantalla(self) -> None:
        nombres = listar_niveles()
        if not nombres:
            QMessageBox.information(
                self,
                "Primera pantalla",
                "Todavía no hay niveles guardados para elegir.",
            )
            return
        indice = nombres.index(self.primera_pantalla) if self.primera_pantalla in nombres else 0
        nombre, aceptado = QInputDialog.getItem(
            self,
            "Primera pantalla",
            "Nombre de la pantalla inicial:",
            nombres,
            indice,
            False,
        )
        if not aceptado or not nombre:
            return
        try:
            guardar_primera_pantalla(nombre)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo guardar", str(error))
            return
        self.primera_pantalla = nombre
        self._actualizar_primera_pantalla()
        self.status.setText(f"Primera pantalla: {nombre}")
        self.primera_pantalla_cambiada.emit(nombre)

    def _actualizar_muestra_fondo(self) -> None:
        rojo, verde, azul = self.fondo
        self.muestra_fondo.setStyleSheet(
            f"background-color: rgb({rojo}, {verde}, {azul}); border: 1px solid #555;"
        )
        self.muestra_fondo.setToolTip(QColor(rojo, verde, azul).name())

    def _elegir_fondo(self) -> None:
        color = QColorDialog.getColor(QColor(*self.fondo), self, "Color de fondo del nivel")
        if not color.isValid():
            return
        self.fondo = [color.red(), color.green(), color.blue()]
        self._actualizar_muestra_fondo()
        self.canvas.update()
        self.status.setText(f"Color de fondo: {color.name()}")

    def _aplicar_nivel(self, nivel: dict) -> None:
        self.nombre_nivel = str(nivel.get("nombre", ""))
        self.capas = _normalizar_capas(nivel)
        self.conexiones = nivel.get("conexiones", conexiones_vacias())
        self.fondo = _normalizar_color_fondo(nivel.get("fondo"))
        if self.capa_activa not in CAPAS_SELECCION:
            self.capa_activa = "main"
        indice = self.capa_selector.findData(self.capa_activa)
        if indice >= 0:
            self.capa_selector.blockSignals(True)
            self.capa_selector.setCurrentIndex(indice)
            self.capa_selector.blockSignals(False)
        self._actualizar_estado_capa()
        for nombre, campo in self.conexion_inputs.items():
            campo.setText(self.conexiones.get(nombre, ""))
        self._actualizar_nombre()
        self._actualizar_muestra_fondo()
        self.canvas.update()

    @property
    def matriz(self) -> list[list[int]]:
        return self.capas["main"]

    def _leer_conexiones(self) -> dict[str, str]:
        return {nombre: campo.text().strip() for nombre, campo in self.conexion_inputs.items()}

    def _guardar_en(self, nombre: str) -> bool:
        self.conexiones = self._leer_conexiones()
        nivel = {
            "nombre": nombre,
            "capas": self.capas,
            "conexiones": self.conexiones,
            "fondo": self.fondo,
        }
        try:
            guardar_nivel(nivel, nombre)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo guardar", str(error))
            return False
        self.nombre_nivel = nombre
        self._actualizar_nombre()
        self.status.setText(f"Nivel '{nombre}' guardado")
        return True

    def guardar(self) -> None:
        if not self.nombre_nivel:
            self.guardar_como()
            return
        self._guardar_en(self.nombre_nivel)

    def guardar_como(self) -> None:
        sugerido = self.nombre_nivel or "nivel1"
        nombre, aceptado = QInputDialog.getText(
            self, "Guardar como", "Nombre del nivel:", text=sugerido
        )
        if not aceptado:
            return
        nombre = nombre.strip()
        if not nombre_nivel_valido(nombre):
            QMessageBox.warning(
                self,
                "Nombre inválido",
                "El nombre no puede estar vacío ni contener barras o empezar por punto.",
            )
            return
        if nombre != self.nombre_nivel and ruta_nivel(nombre).exists():
            respuesta = QMessageBox.question(
                self,
                "Sobrescribir",
                f"El nivel '{nombre}' ya existe. ¿Sobrescribirlo?",
            )
            if respuesta != QMessageBox.StandardButton.Yes:
                return
        self._guardar_en(nombre)

    def _sincronizar_bloques_paleta(self) -> None:
        palette = getattr(self.window(), "palette_editor", None)
        if palette is None:
            return
        self.bloques = palette.bloques
        self._actualizar_slots()
        self.canvas.update()

    def vista_previa(self) -> None:
        self._sincronizar_bloques_paleta()
        pixmap = renderizar_nivel(self.capas, self.bloques, self.fondo)
        ventana = self.window()
        dark_mode = bool(getattr(ventana, "dark_mode", False))
        LevelPreviewDialog(pixmap, self.nombre_nivel, self, dark_mode=dark_mode).exec()

    def abrir(self) -> None:
        nombres = listar_niveles()
        if not nombres:
            QMessageBox.information(self, "Abrir nivel", "Todavía no hay niveles guardados.")
            return
        indice = nombres.index(self.nombre_nivel) if self.nombre_nivel in nombres else 0
        nombre, aceptado = QInputDialog.getItem(
            self, "Abrir nivel", "Nivel:", nombres, indice, False
        )
        if not aceptado or not nombre:
            return
        self._aplicar_nivel(cargar_nivel(nombre))
        self.status.setText(f"Nivel '{nombre}' abierto")

    def limpiar(self) -> None:
        if self.capa_activa == "fondo":
            self.fondo = list(COLOR_FONDO_INICIAL)
            self._actualizar_muestra_fondo()
            self.canvas.update()
            self.status.setText("Fondo restablecido al color inicial")
            return
        if self.capa_activa not in CAPAS_NIVEL:
            return
        self.capas[self.capa_activa] = matriz_vacia()
        self.canvas.update()
        self.status.setText(f"Capa {ETIQUETAS_CAPA[self.capa_activa]} limpiada")

    def recargar_bloques(self) -> None:
        self.bloques = cargar_bloques()
        self._actualizar_slots()
        self.canvas.update()
        self.status.setText("Bloques recargados desde bloques.json")


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.dark_mode = False
        self.last_image_dir = ""
        self.last_level = ""
        self.primera_pantalla = ""
        self.setWindowTitle(PROGRAM_TITLE)
        self.setWindowIcon(_logo_icon())
        self.resize(1000, 720)
        self._build_menus()
        self._load_preferences()
        self._build_central()
        self.statusBar().showMessage("Listo")

    def _build_central(self) -> None:
        self.tabs = QTabWidget()
        self.palette_editor = PaletteEditorWidget()
        self.level_editor = LevelEditorWidget(
            nombre_inicial=self.last_level,
            primera_pantalla_inicial=self.primera_pantalla,
        )
        self.palette_editor.bloques_actualizados.connect(self.level_editor.recargar_bloques)
        self.level_editor.primera_pantalla_cambiada.connect(self._on_primera_pantalla_cambiada)
        self.tabs.addTab(self._scroll(self.palette_editor), "Paleta")
        self.tabs.addTab(self.level_editor, "Nivel")
        self.setCentralWidget(self.tabs)

    def _scroll(self, widget: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(widget)
        return area

    def _build_menus(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Archivo")
        exit_action = QAction(_icon("exit_to_app"), "Salir", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = menu_bar.addMenu("Ver")
        self.dark_mode_action = QAction(_icon("brightness_6"), "Alternar modo oscuro/claro", self)
        self.dark_mode_action.triggered.connect(self.toggle_dark_mode)
        view_menu.addAction(self.dark_mode_action)

        help_menu = menu_bar.addMenu("Ayuda")
        instructions_action = QAction(_icon("help"), "Instrucciones", self)
        instructions_action.setShortcut("F1")
        instructions_action.triggered.connect(self.show_instructions)
        help_menu.addAction(instructions_action)

        about_action = QAction(_icon("info"), "Acerca de...", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def _apply_dark_mode(self, enabled: bool) -> None:
        self.dark_mode = enabled
        self.setStyleSheet(DARK_STYLE if enabled else "")

    def toggle_dark_mode(self) -> None:
        self._apply_dark_mode(not self.dark_mode)

    def _center(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        frame = self.frameGeometry()
        frame.moveCenter(screen.availableGeometry().center())
        self.move(frame.topLeft())

    def _on_primera_pantalla_cambiada(self, nombre: str) -> None:
        self.primera_pantalla = nombre
        self.statusBar().showMessage(f"Primera pantalla: {nombre}")

    def _nivel_mas_reciente(self) -> str:
        nombres = listar_niveles()
        if not nombres:
            return ""
        try:
            return max(nombres, key=lambda nombre: ruta_nivel(nombre).stat().st_mtime)
        except OSError:
            return nombres[0]

    def _load_preferences(self) -> None:
        self.primera_pantalla = cargar_primera_pantalla()
        if not CONFIG_FILE.exists():
            self._center()
            self.last_level = self._nivel_mas_reciente()
            return
        try:
            root = ET.parse(CONFIG_FILE).getroot()
        except ET.ParseError:
            self._center()
            self.last_level = self._nivel_mas_reciente()
            return

        window = root.find("window")
        if window is None:
            self._center()
        else:
            try:
                self.resize(int(window.findtext("width")), int(window.findtext("height")))
                self.move(int(window.findtext("x")), int(window.findtext("y")))
            except (TypeError, ValueError):
                self._center()

        dark_mode = root.findtext("settings/dark_mode")
        if dark_mode is not None:
            self._apply_dark_mode(dark_mode.lower() == "true")
        self.last_image_dir = root.findtext("settings/last_image_dir") or ""
        self.last_level = root.findtext("settings/last_level") or ""
        if not self.last_level:
            self.last_level = self._nivel_mas_reciente()

    def _save_preferences(self) -> None:
        root = ET.Element(PROGRAM_NAME)
        window = ET.SubElement(root, "window")
        ET.SubElement(window, "x").text = str(self.x())
        ET.SubElement(window, "y").text = str(self.y())
        ET.SubElement(window, "width").text = str(self.width())
        ET.SubElement(window, "height").text = str(self.height())
        settings = ET.SubElement(root, "settings")
        ET.SubElement(settings, "dark_mode").text = str(self.dark_mode).lower()
        ET.SubElement(settings, "last_image_dir").text = self.last_image_dir
        nivel = getattr(self, "level_editor", None)
        ET.SubElement(settings, "last_level").text = getattr(nivel, "nombre_nivel", "")
        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        tree.write(CONFIG_FILE, encoding="utf-8", xml_declaration=True)

    def closeEvent(self, event) -> None:
        self._save_preferences()
        event.accept()

    def show_instructions(self) -> None:
        HelpDialog(self, dark_mode=self.dark_mode).exec()

    def show_about(self) -> None:
        AboutDialog(self, dark_mode=self.dark_mode).exec()


def main() -> int:
    app = QApplication(sys.argv)
    app.setWindowIcon(_logo_icon())
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
