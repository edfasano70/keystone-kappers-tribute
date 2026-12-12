from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PyQt6.QtCore import QRect, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPixmap,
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
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from rutas_app import resolver_base_dir, resolver_ruta_recurso

PROGRAM_NAME = "kkle"
PROGRAM_TITLE = "Keystone Kappers Level Editor"
ABOUT_TITLE = "Keystone Kappers\nEditor de Niveles"
PROGRAM_VERSION = "1.0.5"
PROGRAM_DESCRIPTION = "Editor de niveles para Keystone Kappers Tribute"

BASE_DIR = resolver_base_dir()
RESOURCES_DIR = BASE_DIR / "resources"
ICONS_DIR = RESOURCES_DIR / "icons"
LOGO_FILE = BASE_DIR / "icon.png"

CONFIG_FILE = BASE_DIR / "config.xml"
PROYECTO_FILE = BASE_DIR / "Level01.json"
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

VACIO = -1
CLAVES_BLOQUE: list[str] = []
COLOR_FONDO_INICIAL = (50, 205, 50)

TIPOS_BLOQUE = [
    "Sprite",
    "Platform",
    "Decorative",
    "Background",
    "Enemy",
    "Collectible",
    "Trigger",
    "Teleport",
    "Hazard",
    "Player One",
]
TIPO_DEFAULT = TIPOS_BLOQUE[0]


def iniciales_bloque(nombre: str) -> str:
    partes = [parte for parte in nombre.split() if parte]
    return "".join(parte[0].upper() for parte in partes) or "?"


def _es_bloque_teleport(clave: object, bloque: dict) -> bool:
    if not isinstance(bloque, dict):
        return False
    if bloque.get("tipo") == "Teleport":
        return True
    if str(bloque.get("descripcion", "")).strip().lower() == "teleport":
        return True
    return str(clave).strip().lower() == "teleport"


def _bloque_default(nombre: str) -> dict:
    return {
        "letra": iniciales_bloque(nombre),
        "color": [150, 150, 150],
        "tipo": TIPO_DEFAULT,
        "colisionable": False,
        "imagen": "",
        "descripcion": "",
        "redimensionar": False,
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
    if 0 <= numero < len(CLAVES_BLOQUE):
        return CLAVES_BLOQUE[numero]
    return format(numero, "X")


def _a_bool(valor) -> bool:
    if isinstance(valor, str):
        return valor.strip().lower() in {"true", "1", "si", "sí", "yes"}
    return bool(valor)


def _ruta_imagen(valor: str) -> Path | None:
    if not valor:
        return None
    ruta = resolver_ruta_recurso(valor, BASE_DIR)
    if ruta.suffix.lower() not in {".png", ".gif", ".jpeg", ".jpg"}:
        return None
    return ruta if ruta.is_file() else None


def _ruta_imagen_guardada(valor: str) -> str:
    if not valor:
        return ""
    ruta = resolver_ruta_recurso(valor, BASE_DIR)
    try:
        return str(ruta.resolve().relative_to(BASE_DIR))
    except ValueError:
        return valor


def _normalizar_bloques(bloques: dict[str, dict]) -> dict[str, dict]:
    normal: dict[str, dict] = {}
    for clave, base in bloques.items():
        if not isinstance(base, dict):
            base = {}
        inicial = iniciales_bloque(str(clave))
        letra = str(base.get("letra", inicial)).strip() or inicial
        color = list(base.get("color", [150, 150, 150]))[:3]
        color += [0] * (3 - len(color))
        try:
            valores = [max(0, min(255, int(c))) for c in color]
        except (TypeError, ValueError):
            valores = [150, 150, 150]
        tipo = base.get("tipo", TIPO_DEFAULT)
        if tipo not in TIPOS_BLOQUE:
            tipo = TIPO_DEFAULT
        colisionable = _a_bool(base.get("colisionable", False))
        imagen = base.get("imagen", "")
        if not isinstance(imagen, str):
            imagen = ""
        imagen = _ruta_imagen_guardada(imagen)
        descripcion = base.get("descripcion", "")
        if not isinstance(descripcion, str):
            descripcion = ""
        redimensionar = _a_bool(base.get("redimensionar", False))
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


def _leer_json(ruta: Path):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _proyecto_vacio() -> dict:
    return {"bloques": {}, "pantallas": [], "personaje_principal": "", "teleports": []}


def _normalizar_teleport_punto(datos) -> dict | None:
    if not isinstance(datos, dict):
        return None
    pantalla = datos.get("pantalla", "")
    if not isinstance(pantalla, str) or not pantalla.strip():
        return None
    try:
        fila = int(datos.get("fila", 0))
        col = int(datos.get("col", 0))
    except (TypeError, ValueError):
        return None
    if not (0 <= fila < FILAS and 0 <= col < COLS):
        return None
    return {"pantalla": pantalla.strip(), "fila": fila, "col": col}


def _normalizar_teleports(datos) -> list[dict]:
    if not isinstance(datos, list):
        return []
    enlaces = []
    for item in datos:
        if not isinstance(item, dict):
            continue
        salida = _normalizar_teleport_punto(item.get("salida"))
        entrada = _normalizar_teleport_punto(item.get("entrada"))
        if salida is None or entrada is None:
            continue
        enlaces.append(
            {
                "salida": salida,
                "entrada": entrada,
                "cambiar_sentido": _a_bool(item.get("cambiar_sentido", False)),
            }
        )
    return enlaces


def migrar_proyecto() -> dict:
    """Construye el proyecto unificado desde los niveles existentes."""
    proyecto = _proyecto_vacio()
    if NIVELES_DIR.is_dir():
        for ruta in sorted(NIVELES_DIR.glob("*.json")):
            datos = _leer_json(ruta)
            if isinstance(datos, dict):
                pantalla = _normalizar_pantalla(datos)
                if not pantalla["nombre"]:
                    pantalla["nombre"] = ruta.stem
                proyecto["pantallas"].append(pantalla)
    return proyecto


def cargar_proyecto() -> dict:
    if PROYECTO_FILE.is_file():
        datos = _leer_json(PROYECTO_FILE)
        if isinstance(datos, dict):
            proyecto = _proyecto_vacio()
            bloques = datos.get("bloques")
            if isinstance(bloques, dict):
                proyecto["bloques"] = _normalizar_bloques(bloques)
            pantallas = datos.get("pantallas")
            if isinstance(pantallas, list):
                proyecto["pantallas"] = [
                    _normalizar_pantalla(p) for p in pantallas if isinstance(p, dict)
                ]
            personaje = datos.get("personaje_principal")
            if isinstance(personaje, str):
                proyecto["personaje_principal"] = personaje.strip()
            teleports = datos.get("teleports")
            if isinstance(teleports, list):
                proyecto["teleports"] = _normalizar_teleports(teleports)
            return proyecto
    return migrar_proyecto()


def guardar_proyecto(proyecto: dict) -> Path:
    payload = {
        "bloques": _normalizar_bloques(proyecto.get("bloques", {})),
        "pantallas": [
            _normalizar_pantalla(p) for p in proyecto.get("pantallas", []) if isinstance(p, dict)
        ],
        "personaje_principal": str(proyecto.get("personaje_principal", "")),
        "teleports": _normalizar_teleports(proyecto.get("teleports", [])),
    }
    PROYECTO_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(PROYECTO_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return PROYECTO_FILE


def _ordenar_claves_bloques(bloques: dict[str, dict]) -> list[str]:
    hexset = set("0123456789ABCDEF")
    if bloques and all(len(clave) == 1 and clave in hexset for clave in bloques):
        for clave in "0123456789ABCDEF":
            bloques.setdefault(clave, _bloque_default(clave))
        return list("0123456789ABCDEF")
    return list(bloques.keys())


def cargar_bloques(ruta: Path | None = None) -> dict[str, dict]:
    if ruta is not None:
        data = _leer_json(ruta)
        bloques = _normalizar_bloques(data) if isinstance(data, dict) else {}
    else:
        proyecto = cargar_proyecto()
        bloques = proyecto.get("bloques", {})
    if not bloques:
        bloques = {clave: _bloque_default(clave) for clave in "0123456789ABCDEF"}
    bloques = _normalizar_bloques(bloques)
    global CLAVES_BLOQUE
    CLAVES_BLOQUE = _ordenar_claves_bloques(bloques)
    return bloques


def guardar_bloques(bloques: dict[str, dict], ruta: Path | None = None) -> None:
    if ruta is not None:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(_normalizar_bloques(bloques), f, indent=2, ensure_ascii=False)
        return
    proyecto = cargar_proyecto()
    proyecto["bloques"] = _normalizar_bloques(bloques)
    guardar_proyecto(proyecto)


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
            if not isinstance(valor, int) or valor < VACIO:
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


def _clonar_capas(capas: dict[str, list[list[int]]]) -> dict[str, list[list[int]]]:
    return {capa: [fila[:] for fila in capas[capa]] for capa in CAPAS_NIVEL}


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


def _normalizar_pantalla(pantalla) -> dict:
    return normalizar_nivel(pantalla)


def ruta_nivel(nombre: str) -> Path:
    return NIVELES_DIR / f"{nombre}.json"


def nombre_nivel_valido(nombre: str) -> bool:
    if not nombre or nombre != nombre.strip() or nombre.startswith("."):
        return False
    return not (set(nombre) & {"/", "\\"})


def cargar_personaje_principal() -> str:
    return cargar_proyecto().get("personaje_principal", "")


def guardar_personaje_principal(nombre: str) -> Path:
    proyecto = cargar_proyecto()
    proyecto["personaje_principal"] = nombre.strip()
    return guardar_proyecto(proyecto)


def listar_niveles() -> list[str]:
    proyecto = cargar_proyecto()
    nombres = [p["nombre"] for p in proyecto["pantallas"] if p.get("nombre")]
    if nombres:
        return nombres
    if NIVELES_DIR.is_dir():
        return sorted(ruta.stem for ruta in NIVELES_DIR.glob("*.json") if ruta.is_file())
    return []


def cargar_nivel(nombre: str | None = None) -> dict:
    proyecto = cargar_proyecto()
    pantallas = proyecto["pantallas"]
    if nombre:
        for pantalla in pantallas:
            if pantalla["nombre"] == nombre:
                return pantalla
        datos = _leer_json(ruta_nivel(nombre))
        if isinstance(datos, dict):
            nivel = normalizar_nivel(datos)
            nivel["nombre"] = nombre
            return nivel
        nivel = normalizar_nivel(None)
        nivel["nombre"] = nombre
        return nivel
    if pantallas:
        return pantallas[0]
    nivel = normalizar_nivel(None)
    return nivel


def guardar_nivel(nivel: dict, nombre: str | None = None) -> Path:
    nombre = nombre if nombre is not None else str(nivel.get("nombre", ""))
    if not nombre_nivel_valido(nombre):
        raise ValueError("Nombre de nivel inválido")
    proyecto = cargar_proyecto()
    pantalla = normalizar_nivel({**nivel, "nombre": nombre})
    for indice, actual in enumerate(proyecto["pantallas"]):
        if actual["nombre"] == nombre:
            proyecto["pantallas"][indice] = pantalla
            break
    else:
        proyecto["pantallas"].append(pantalla)
    guardar_proyecto(proyecto)
    # Espejo por pantalla para compatibilidad con herramientas previas
    NIVELES_DIR.mkdir(parents=True, exist_ok=True)
    ruta = ruta_nivel(nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(pantalla, f, indent=2, ensure_ascii=False)
    return ruta


def eliminar_nivel(nombre: str) -> None:
    if not nombre:
        return
    proyecto = cargar_proyecto()
    proyecto["pantallas"] = [p for p in proyecto["pantallas"] if p["nombre"] != nombre]
    guardar_proyecto(proyecto)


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
        self.setFixedSize(390, 300)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(f"Cómo usar {PROGRAM_TITLE}")
        title_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(title_label)

        instructions = (
            "1. Abre el <b>editor de bloques</b> para crear bloques y elegir su color.<br>"
            "2. Pinta el mapa y gestiona pantallas en la ventana principal.<br>"
            "3. Usa el <b>editor de teleports</b> para conectar salidas y entradas.<br>"
            "4. Usa <b>Configuración &rarr; Personaje principal</b> para elegir el jugador.<br>"
            "5. Usa <b>Ver &rarr; Alternar modo oscuro/claro</b> para cambiar el tema."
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


class TeleportEditorDialog(QDialog):
    """Conecta teleports de salida con teleports de entrada."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Editor de teleports")
        self.setWindowIcon(_logo_icon())
        self.resize(780, 560)
        self.proyecto = _proyecto_vacio()
        self.ubicaciones: list[dict] = []
        self.enlaces: list[dict] = []
        self._build_ui()
        self.recargar()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        ayuda = QLabel(
            "Cada conexión une un teleport de salida con uno de entrada. "
            "Marca «Cambiar sentido» para invertir la dirección de HH al llegar."
        )
        ayuda.setWordWrap(True)
        layout.addWidget(ayuda)

        layout.addWidget(QLabel("Conexiones:"))
        self.lista = QListWidget()
        layout.addWidget(self.lista)

        form = QGridLayout()
        form.addWidget(QLabel("Salida"), 0, 0)
        self.salida_selector = QComboBox()
        form.addWidget(self.salida_selector, 0, 1)
        form.addWidget(QLabel("Entrada"), 1, 0)
        self.entrada_selector = QComboBox()
        form.addWidget(self.entrada_selector, 1, 1)
        self.cambiar_sentido_check = QCheckBox("Cambiar sentido de la velocidad")
        form.addWidget(self.cambiar_sentido_check, 2, 0, 1, 2)
        layout.addLayout(form)

        botones = QHBoxLayout()
        agregar = QPushButton("Añadir conexión")
        agregar.clicked.connect(self._agregar)
        eliminar = QPushButton("Eliminar seleccionada")
        eliminar.clicked.connect(self._eliminar)
        guardar = QPushButton(_icon("save"), "Guardar")
        guardar.clicked.connect(self._guardar)
        cerrar = QPushButton("Cerrar")
        cerrar.clicked.connect(self.close)
        botones.addWidget(agregar)
        botones.addWidget(eliminar)
        botones.addStretch()
        botones.addWidget(guardar)
        botones.addWidget(cerrar)
        layout.addLayout(botones)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def _buscar_ubicaciones(self) -> list[dict]:
        claves = list(self.proyecto.get("bloques", {}).keys())
        bloques = self.proyecto.get("bloques", {})
        teleport_keys = {
            clave for clave, bloque in bloques.items() if _es_bloque_teleport(clave, bloque)
        }
        ubicaciones: dict[tuple[str, int, int], dict] = {}
        for pantalla in self.proyecto.get("pantallas", []):
            nombre = str(pantalla.get("nombre", ""))
            capas = pantalla.get("capas", {})
            for capa in CAPAS_NIVEL:
                matriz = capas.get(capa, [])
                for fila, fila_datos in enumerate(matriz):
                    for col, valor in enumerate(fila_datos):
                        if not isinstance(valor, int) or not (0 <= valor < len(claves)):
                            continue
                        if claves[valor] not in teleport_keys:
                            continue
                        ubicaciones[(nombre, fila, col)] = {
                            "pantalla": nombre,
                            "fila": fila,
                            "col": col,
                        }
        return [ubicaciones[clave] for clave in sorted(ubicaciones)]

    @staticmethod
    def _etiqueta(ubicacion: dict) -> str:
        return f"{ubicacion['pantalla']} · fila {ubicacion['fila']} · col {ubicacion['col']}"

    def _llenar_selector(self, combo: QComboBox) -> None:
        combo.blockSignals(True)
        combo.clear()
        for ubicacion in self.ubicaciones:
            combo.addItem(self._etiqueta(ubicacion), ubicacion)
        combo.blockSignals(False)

    def recargar(self) -> None:
        self.proyecto = cargar_proyecto()
        self.ubicaciones = self._buscar_ubicaciones()
        self.enlaces = [
            {
                "salida": dict(enlace["salida"]),
                "entrada": dict(enlace["entrada"]),
                "cambiar_sentido": bool(enlace["cambiar_sentido"]),
            }
            for enlace in self.proyecto.get("teleports", [])
        ]
        self._llenar_selector(self.salida_selector)
        self._llenar_selector(self.entrada_selector)
        self._refrescar_lista()
        if not self.ubicaciones:
            self.status.setText(
                "No hay bloques de tipo Teleport. Colócalos en el editor de niveles."
            )
        else:
            self.status.setText(f"{len(self.ubicaciones)} teleport(s) encontrados.")

    def _refrescar_lista(self) -> None:
        self.lista.clear()
        for enlace in self.enlaces:
            texto = f"{self._etiqueta(enlace['salida'])} → {self._etiqueta(enlace['entrada'])}"
            if enlace["cambiar_sentido"]:
                texto += "  [cambia sentido]"
            self.lista.addItem(texto)

    def _agregar(self) -> None:
        salida = self.salida_selector.currentData()
        entrada = self.entrada_selector.currentData()
        if not salida or not entrada:
            QMessageBox.information(self, "Editor de teleports", "No hay teleports disponibles.")
            return
        if salida == entrada:
            QMessageBox.warning(
                self, "Conexión inválida", "La salida y la entrada deben ser distintas."
            )
            return
        if any(enlace["salida"] == salida for enlace in self.enlaces):
            QMessageBox.warning(
                self, "Conexión existente", "Ese teleport de salida ya tiene conexión."
            )
            return
        self.enlaces.append(
            {
                "salida": dict(salida),
                "entrada": dict(entrada),
                "cambiar_sentido": self.cambiar_sentido_check.isChecked(),
            }
        )
        self._refrescar_lista()
        self.status.setText(f"Conexión añadida ({len(self.enlaces)}).")

    def _eliminar(self) -> None:
        fila = self.lista.currentRow()
        if fila < 0:
            return
        del self.enlaces[fila]
        self._refrescar_lista()
        self.status.setText(f"Conexión eliminada ({len(self.enlaces)}).")

    def _guardar(self) -> None:
        proyecto = cargar_proyecto()
        proyecto["teleports"] = [
            {
                "salida": dict(enlace["salida"]),
                "entrada": dict(enlace["entrada"]),
                "cambiar_sentido": bool(enlace["cambiar_sentido"]),
            }
            for enlace in self.enlaces
        ]
        try:
            guardar_proyecto(proyecto)
        except OSError as error:
            QMessageBox.warning(self, "No se pudo guardar", str(error))
            return
        self.proyecto = proyecto
        self.status.setText("Conexiones de teleport guardadas.")


class PaletteEditorWidget(QWidget):
    """Editor de bloques nombrados e ilimitados."""

    bloques_actualizados = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.ventana_principal: QWidget | None = None
        self.bloques = cargar_bloques()
        self.slot = CLAVES_BLOQUE[0] if CLAVES_BLOQUE else ""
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
        self.preview.setFixedSize(128, 128)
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
        fila_slot.addWidget(QLabel("Bloque:"))
        self.slot_selector = QComboBox()
        self._refrescar_slots()
        self.slot_selector.currentIndexChanged.connect(self._on_slot_changed)
        fila_slot.addWidget(self.slot_selector)
        agregar_btn = QPushButton("Añadir")
        agregar_btn.clicked.connect(self.agregar_bloque)
        eliminar_btn = QPushButton("Eliminar")
        eliminar_btn.clicked.connect(self.eliminar_bloque)
        fila_slot.addWidget(agregar_btn)
        fila_slot.addWidget(eliminar_btn)
        fila_slot.addStretch()
        derecha.addLayout(fila_slot)

        fila_nombre = QHBoxLayout()
        fila_nombre.addWidget(QLabel("Nombre:"))
        self.nombre_input = QLineEdit()
        self.nombre_input.textEdited.connect(self._on_nombre_changed)
        fila_nombre.addWidget(self.nombre_input)
        derecha.addLayout(fila_nombre)

        fila_color = QHBoxLayout()
        fila_color.addWidget(QLabel("Color:"))
        self.color_muestra = QLabel()
        self.color_muestra.setFixedSize(32, 32)
        fila_color.addWidget(self.color_muestra)
        self.color_btn = QPushButton("Seleccionar color...")
        self.color_btn.clicked.connect(self._elegir_color)
        fila_color.addWidget(self.color_btn)
        fila_color.addStretch()
        derecha.addLayout(fila_color)

        fila_letra = QHBoxLayout()
        fila_letra.addWidget(QLabel("Letra:"))
        self.letter_input = QLineEdit()
        self.letter_input.setReadOnly(True)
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

    def _refrescar_slots(self) -> None:
        seleccionado = self.slot
        self.slot_selector.blockSignals(True)
        self.slot_selector.clear()
        for nombre in self.bloques:
            self.slot_selector.addItem(nombre, nombre)
        if seleccionado in self.bloques:
            self.slot_selector.setCurrentIndex(self.slot_selector.findData(seleccionado))
        elif self.bloques:
            self.slot = next(iter(self.bloques))
            self.slot_selector.setCurrentIndex(0)
        else:
            self.slot = ""
        self.slot_selector.blockSignals(False)

    def _cargar_slot(self) -> None:
        if not self.slot or self.slot not in self.bloques:
            return
        bloque = self.bloques[self.slot]
        self.nombre_input.blockSignals(True)
        self.nombre_input.setText(self.slot)
        self.nombre_input.blockSignals(False)
        self.letter_input.setText(bloque["letra"])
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
        self._actualizar_preview()

    def _on_slot_changed(self, index: int) -> None:
        datos = self.slot_selector.itemData(index)
        if datos is None:
            return
        self.slot = datos
        self._cargar_slot()

    def _on_nombre_changed(self, texto: str) -> None:
        nuevo = texto.strip()
        if not nuevo or nuevo == self.slot or nuevo in self.bloques:
            return
        reemplazado = False
        nuevos: dict[str, dict] = {}
        for clave, bloque in self.bloques.items():
            if clave == self.slot:
                copia = dict(bloque)
                copia["letra"] = iniciales_bloque(nuevo)
                nuevos[nuevo] = copia
                reemplazado = True
            else:
                nuevos[clave] = bloque
        if not reemplazado:
            return
        self.bloques = nuevos
        self.slot = nuevo
        global CLAVES_BLOQUE
        CLAVES_BLOQUE = list(self.bloques.keys())
        self._refrescar_slots()
        self._cargar_slot()

    def _on_tipo_changed(self, texto: str) -> None:
        if not self.slot or self.slot not in self.bloques:
            return
        self.bloques[self.slot]["tipo"] = texto
        if texto == "Player One":
            for nombre, bloque in self.bloques.items():
                if nombre != self.slot and bloque["tipo"] == "Player One":
                    bloque["tipo"] = TIPO_DEFAULT
            guardar_personaje_principal(self.slot)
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
        ventana = self.ventana_principal or self.window()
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
        ruta_guardada = _ruta_imagen_guardada(ruta)
        self.bloques[self.slot]["imagen"] = ruta_guardada
        self.imagen_input.setText(ruta_guardada)
        self._actualizar_preview()
        self.status.setText("Imagen asignada (guarda los bloques para conservarla)")

    def _quitar_imagen(self) -> None:
        self.bloques[self.slot]["imagen"] = ""
        self.imagen_input.clear()
        self._actualizar_preview()

    def _elegir_color(self) -> None:
        if not self.slot or self.slot not in self.bloques:
            return
        color_actual = QColor(*self.bloques[self.slot]["color"])
        color = QColorDialog.getColor(color_actual, self, "Color del bloque")
        if not color.isValid():
            return
        self._aplicar_color([color.red(), color.green(), color.blue()])

    def _aplicar_color(self, color) -> None:
        if not self.slot or self.slot not in self.bloques:
            return
        self.bloques[self.slot]["color"] = [int(canal) for canal in color][:3]
        self._actualizar_preview()

    def agregar_bloque(self) -> None:
        nombre, aceptado = QInputDialog.getText(self, "Nuevo bloque", "Nombre del bloque:")
        nombre = nombre.strip()
        if not aceptado or not nombre:
            return
        if nombre in self.bloques:
            QMessageBox.warning(self, "Bloque existente", f"Ya existe el bloque '{nombre}'.")
            return
        self.bloques[nombre] = _bloque_default(nombre)
        self.slot = nombre
        global CLAVES_BLOQUE
        CLAVES_BLOQUE = list(self.bloques.keys())
        self._refrescar_slots()
        self._cargar_slot()
        self.status.setText(f"Bloque '{nombre}' añadido")

    def eliminar_bloque(self) -> None:
        if not self.slot or self.slot not in self.bloques:
            return
        if len(self.bloques) <= 1:
            QMessageBox.information(self, "Eliminar bloque", "Debe quedar al menos un bloque.")
            return
        nombres = list(self.bloques.keys())
        indice = nombres.index(self.slot)
        nombre = self.slot
        del self.bloques[nombre]
        self._remap_indices_bloques(indice)
        self.slot = next(iter(self.bloques))
        global CLAVES_BLOQUE
        CLAVES_BLOQUE = list(self.bloques.keys())
        self._refrescar_slots()
        self._cargar_slot()
        self.status.setText(f"Bloque '{nombre}' eliminado")

    def _remap_indices_bloques(self, indice_eliminado: int) -> None:
        proyecto = cargar_proyecto()
        for pantalla in proyecto["pantallas"]:
            for capa in CAPAS_NIVEL:
                matriz = pantalla["capas"][capa]
                for fila in matriz:
                    for col, valor in enumerate(fila):
                        if valor == indice_eliminado:
                            fila[col] = VACIO
                        elif valor > indice_eliminado:
                            fila[col] = valor - 1
        guardar_proyecto(proyecto)

    def _actualizar_preview(self) -> None:
        if not self.slot or self.slot not in self.bloques:
            return
        bloque = self.bloques[self.slot]
        r, g, b = bloque["color"]
        letra = bloque["letra"] or " "
        contraste = _color_contraste(bloque["color"])
        self.color_muestra.setStyleSheet(
            f"background-color: rgb({r},{g},{b}); border: 1px solid #555;"
        )
        self.preview.setPixmap(QPixmap())
        self.preview.setStyleSheet(
            f"background-color: rgb({r},{g},{b});"
            f" color: rgb({contraste.red()},{contraste.green()},{contraste.blue()});"
            " border: 2px solid #e6e6f0; font-size: 48px; font-weight: bold;"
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
            f"Bloque: {self.slot} | Letra: '{letra}' | RGB: {bloque['color']}\n"
            f"Tipo: {bloque['tipo']} | Colisionable: {colisionable}\n"
            f"Imagen: {imagen}"
        )

    def guardar(self) -> None:
        guardar_bloques(self.bloques)
        self.status.setText(f"Bloques guardados en {PROYECTO_FILE.name}")
        self.bloques_actualizados.emit()

    def recargar(self) -> None:
        self.bloques = cargar_bloques()
        if self.slot not in self.bloques:
            self.slot = CLAVES_BLOQUE[0] if CLAVES_BLOQUE else ""
        self._refrescar_slots()
        self._cargar_slot()
        self.status.setText(f"Bloques recargados desde {PROYECTO_FILE.name}")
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
                            str(bloque["letra"]),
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
        self.editor.colocar_bloque(fila, col, nuevo)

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
                bloque = bloques.get(clave, _bloque_default(clave))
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
    """Editor de niveles con pantallas dinámicas y conexiones."""

    proyecto_cargado = pyqtSignal()
    editar_bloques = pyqtSignal()
    editar_teleports = pyqtSignal()

    def __init__(
        self,
        parent=None,
        nombre_inicial: str = "",
    ) -> None:
        super().__init__(parent)
        self.bloques = cargar_bloques()
        nombres = listar_niveles()
        if nombre_inicial and nombre_inicial in nombres:
            nivel = cargar_nivel(nombre_inicial)
        elif nombres:
            nivel = cargar_nivel(nombres[0])
        else:
            nivel = cargar_nivel()
        self.nombre_nivel = nivel["nombre"]
        self.capas = _normalizar_capas(nivel)
        self.conexiones = nivel["conexiones"]
        self.fondo = _normalizar_color_fondo(nivel.get("fondo"))
        self.capa_activa = "main"
        self.slot_activo = 0
        self.mostrar_letras = True
        self.conexion_inputs: dict[str, QComboBox] = {}
        self._timer_miniatura = QTimer(self)
        self._timer_miniatura.setSingleShot(True)
        self._timer_miniatura.setInterval(150)
        self._timer_miniatura.timeout.connect(self._actualizar_miniatura_conexiones)
        self._build_ui()
        self._actualizar_slots()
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

        fila_pantalla = QHBoxLayout()
        fila_pantalla.addWidget(QLabel("Pantalla:"))
        self.pantalla_selector = QComboBox()
        self.pantalla_selector.currentIndexChanged.connect(self._on_pantalla_changed)
        fila_pantalla.addWidget(self.pantalla_selector)
        agregar_pantalla_btn = QPushButton("Añadir")
        agregar_pantalla_btn.clicked.connect(self.agregar_pantalla)
        eliminar_pantalla_btn = QPushButton("Eliminar")
        eliminar_pantalla_btn.clicked.connect(self.eliminar_pantalla)
        fila_pantalla.addWidget(agregar_pantalla_btn)
        fila_pantalla.addWidget(eliminar_pantalla_btn)
        fila_pantalla.addStretch()
        controles.addLayout(fila_pantalla)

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
        cruz = QGridLayout(grupo_conexiones)
        posiciones = {
            "arriba": (0, 1),
            "izquierda": (1, 0),
            "derecha": (1, 2),
            "abajo": (2, 1),
        }
        for nombre, (fila, columna) in posiciones.items():
            caja = QVBoxLayout()
            etiqueta = QLabel(nombre.capitalize())
            etiqueta.setAlignment(Qt.AlignmentFlag.AlignCenter)
            caja.addWidget(etiqueta)
            combo = QComboBox()
            combo.setMinimumWidth(140)
            self.conexion_inputs[nombre] = combo
            caja.addWidget(combo)
            cruz.addLayout(caja, fila, columna)

        centro = QVBoxLayout()
        centro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.miniatura_conexiones = QLabel()
        self.miniatura_conexiones.setFixedSize(160, 120)
        self.miniatura_conexiones.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.miniatura_conexiones.setStyleSheet("border: 1px solid #555;")
        centro.addWidget(self.miniatura_conexiones, 0, Qt.AlignmentFlag.AlignCenter)
        cruz.addLayout(centro, 1, 1)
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
        self.slot_selector = QComboBox()
        self.slot_selector.currentIndexChanged.connect(self._on_slot_combo_changed)
        controles.addWidget(self.slot_selector)

        fila_preview = QHBoxLayout()
        columna_color = QVBoxLayout()
        columna_color.addWidget(QLabel("Color / letra"))
        self.bloque_preview = QLabel()
        self.bloque_preview.setFixedSize(64, 64)
        self.bloque_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        columna_color.addWidget(self.bloque_preview)
        columna_imagen = QVBoxLayout()
        columna_imagen.addWidget(QLabel("Miniatura"))
        self.bloque_thumbnail = QLabel()
        self.bloque_thumbnail.setFixedSize(64, 64)
        self.bloque_thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        columna_imagen.addWidget(self.bloque_thumbnail)
        fila_preview.addLayout(columna_color)
        fila_preview.addLayout(columna_imagen)
        fila_preview.addStretch()
        controles.addLayout(fila_preview)

        self.check_letras = QCheckBox("Mostrar letras")
        self.check_letras.setChecked(True)
        self.check_letras.toggled.connect(self._on_toggle_letras)
        controles.addWidget(self.check_letras)

        abrir_editor_btn = QPushButton(_icon("edit"), "Abrir editor de bloques")
        abrir_editor_btn.clicked.connect(self.editar_bloques.emit)
        controles.addWidget(abrir_editor_btn)
        teleports_btn = QPushButton("Editor de teleports")
        teleports_btn.clicked.connect(self.editar_teleports.emit)
        controles.addWidget(teleports_btn)
        controles.addStretch()
        layout.addLayout(controles)

    def _actualizar_slots(self) -> None:
        self.slot_selector.blockSignals(True)
        self.slot_selector.clear()
        for numero, clave in enumerate(CLAVES_BLOQUE):
            bloque = self.bloques.get(clave, _bloque_default(clave))
            self.slot_selector.addItem(f"{clave}: '{bloque['letra']}'", numero)
        if 0 <= self.slot_activo < self.slot_selector.count():
            self.slot_selector.setCurrentIndex(self.slot_activo)
        self.slot_selector.blockSignals(False)
        self._actualizar_preview_bloque()

    def _on_slot_combo_changed(self, indice: int) -> None:
        numero = self.slot_selector.itemData(indice)
        if numero is None:
            return
        self._seleccionar_slot(numero)

    def _seleccionar_slot(self, numero: int) -> None:
        if not (0 <= numero < len(CLAVES_BLOQUE)):
            return
        self.slot_activo = numero
        self._actualizar_slots()
        if self.capa_activa == "fondo":
            self.status.setText("Capa Fondo: elige un color; no se colocan bloques")
        else:
            self.status.setText(
                f"Bloque {clave_bloque(numero)} seleccionado · "
                f"Capa: {ETIQUETAS_CAPA[self.capa_activa]}"
            )

    def _actualizar_preview_bloque(self) -> None:
        self.bloque_preview.setPixmap(QPixmap())
        self.bloque_thumbnail.setPixmap(QPixmap())
        self.bloque_preview.setText("")
        self.bloque_thumbnail.setText("")
        if not (0 <= self.slot_activo < len(CLAVES_BLOQUE)):
            return
        clave = CLAVES_BLOQUE[self.slot_activo]
        bloque = self.bloques.get(clave, _bloque_default(clave))
        color = bloque["color"]
        contraste = _color_contraste(color)
        self.bloque_preview.setStyleSheet(
            f"background-color: rgb({color[0]},{color[1]},{color[2]});"
            f" color: rgb({contraste.red()},{contraste.green()},{contraste.blue()});"
            " border: 2px solid #e6e6f0; font-size: 24px; font-weight: bold;"
        )
        self.bloque_preview.setText(bloque["letra"] or " ")

        ruta_imagen = _ruta_imagen(bloque.get("imagen", ""))
        pixmap = QPixmap(str(ruta_imagen)) if ruta_imagen is not None else QPixmap()
        if not pixmap.isNull():
            self.bloque_thumbnail.setStyleSheet("border: 2px solid #e6e6f0;")
            if bloque["redimensionar"]:
                self.bloque_thumbnail.setPixmap(
                    pixmap.scaled(
                        32,
                        32,
                        Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            else:
                self.bloque_thumbnail.setPixmap(
                    pixmap.scaled(
                        self.bloque_thumbnail.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        else:
            self.bloque_thumbnail.setStyleSheet("border: 2px dashed #777; color: #999;")
            self.bloque_thumbnail.setText("Sin imagen")

    def _indice_player_one(self) -> int | None:
        for indice, clave in enumerate(CLAVES_BLOQUE):
            bloque = self.bloques.get(clave)
            if bloque and bloque.get("tipo") == "Player One":
                return indice
        return None

    def _limpiar_player_one_global(self) -> None:
        indice = self._indice_player_one()
        if indice is None:
            return
        for nombre_capa in CAPAS_NIVEL:
            for fila_datos in self.capas[nombre_capa]:
                for col, valor in enumerate(fila_datos):
                    if valor == indice:
                        fila_datos[col] = VACIO
        proyecto = cargar_proyecto()
        for pantalla in proyecto["pantallas"]:
            if pantalla.get("nombre") == self.nombre_nivel:
                pantalla["capas"] = _clonar_capas(self.capas)
                continue
            for nombre_capa in CAPAS_NIVEL:
                for fila_datos in pantalla["capas"][nombre_capa]:
                    for col, valor in enumerate(fila_datos):
                        if valor == indice:
                            fila_datos[col] = VACIO
        guardar_proyecto(proyecto)

    def colocar_bloque(self, fila: int, col: int, nuevo: int) -> None:
        if self.capa_activa not in CAPAS_NIVEL:
            return
        if nuevo != VACIO and nuevo == self._indice_player_one():
            self._limpiar_player_one_global()
        matriz = self.capas[self.capa_activa]
        if matriz[fila][col] != nuevo:
            matriz[fila][col] = nuevo
            self.canvas.update()
            self._programar_miniatura()

    def _actualizar_estado_capa(self) -> None:
        habilitado = self.capa_activa != "fondo"
        self.slot_selector.setEnabled(habilitado)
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
        ventana = self.window()
        nombre = PROYECTO_FILE.name or "Level01.json"
        if hasattr(ventana, "setWindowTitle"):
            ventana.setWindowTitle(f"{PROGRAM_TITLE} - {nombre}")

    def _actualizar_lista_pantallas(self) -> None:
        nombres = listar_niveles()
        self.pantalla_selector.blockSignals(True)
        self.pantalla_selector.clear()
        for nombre in nombres:
            self.pantalla_selector.addItem(nombre, nombre)
        if self.nombre_nivel in nombres:
            self.pantalla_selector.setCurrentIndex(
                self.pantalla_selector.findData(self.nombre_nivel)
            )
        self.pantalla_selector.blockSignals(False)
        self._actualizar_conexiones(nombres)

    def _actualizar_conexiones(self, nombres: list[str]) -> None:
        for nombre, combo in self.conexion_inputs.items():
            valor = self.conexiones.get(nombre, "")
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("None", "")
            for pantalla in nombres:
                combo.addItem(pantalla, pantalla)
            if valor and combo.findData(valor) < 0:
                combo.addItem(valor, valor)
            indice = combo.findData(valor)
            combo.setCurrentIndex(indice if indice >= 0 else 0)
            combo.blockSignals(False)

    def _programar_miniatura(self) -> None:
        self._timer_miniatura.start()

    def _actualizar_miniatura_conexiones(self) -> None:
        if not hasattr(self, "miniatura_conexiones"):
            return
        pixmap = renderizar_nivel(self.capas, self.bloques, self.fondo)
        self.miniatura_conexiones.setPixmap(
            pixmap.scaled(
                self.miniatura_conexiones.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self.miniatura_conexiones.setToolTip(self.nombre_nivel)

    def _on_pantalla_changed(self, indice: int) -> None:
        nombre = self.pantalla_selector.itemData(indice)
        if not nombre or nombre == self.nombre_nivel:
            return
        self._aplicar_nivel(cargar_nivel(nombre))

    def agregar_pantalla(self) -> None:
        nombre, aceptado = QInputDialog.getText(self, "Nueva pantalla", "Nombre de la pantalla:")
        nombre = nombre.strip()
        if not aceptado or not nombre:
            return
        if not nombre_nivel_valido(nombre):
            QMessageBox.warning(
                self,
                "Nombre inválido",
                "El nombre no puede estar vacío ni contener barras o empezar por punto.",
            )
            return
        if nombre in listar_niveles():
            QMessageBox.warning(self, "Pantalla existente", f"Ya existe '{nombre}'.")
            return
        nuevo = normalizar_nivel(None)
        nuevo["nombre"] = nombre
        try:
            guardar_nivel(nuevo, nombre)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo crear", str(error))
            return
        self._aplicar_nivel(cargar_nivel(nombre))
        self.status.setText(f"Pantalla '{nombre}' añadida")

    def eliminar_pantalla(self) -> None:
        if not self.nombre_nivel:
            return
        if len(listar_niveles()) <= 1:
            QMessageBox.information(self, "Eliminar pantalla", "Debe quedar al menos una pantalla.")
            return
        respuesta = QMessageBox.question(
            self,
            "Eliminar pantalla",
            f"¿Eliminar la pantalla '{self.nombre_nivel}'?",
        )
        if respuesta != QMessageBox.StandardButton.Yes:
            return
        nombre = self.nombre_nivel
        eliminar_nivel(nombre)
        restantes = listar_niveles()
        if restantes:
            self._aplicar_nivel(cargar_nivel(restantes[0]))
        else:
            self._aplicar_nivel(normalizar_nivel(None))
        self.status.setText(f"Pantalla '{nombre}' eliminada")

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
        self._programar_miniatura()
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
        self._actualizar_nombre()
        self._actualizar_lista_pantallas()
        self._actualizar_muestra_fondo()
        self._actualizar_miniatura_conexiones()
        self.canvas.update()

    @property
    def matriz(self) -> list[list[int]]:
        return self.capas["main"]

    def _leer_conexiones(self) -> dict[str, str]:
        return {
            nombre: (combo.currentData() or "") for nombre, combo in self.conexion_inputs.items()
        }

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
        self._actualizar_lista_pantallas()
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
        if nombre != self.nombre_nivel and nombre in listar_niveles():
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
        global PROYECTO_FILE
        ventana = self.window()
        directorio = getattr(ventana, "last_project_dir", "") or str(PROYECTO_FILE.parent)
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Cargar proyecto",
            directorio,
            "Proyecto Keystone (*.json);;Todos los archivos (*)",
        )
        if not ruta:
            return
        ruta_path = Path(ruta)
        datos = _leer_json(ruta_path)
        if not isinstance(datos, dict) or "pantallas" not in datos:
            QMessageBox.warning(
                self,
                "Archivo inválido",
                "El archivo seleccionado no es un proyecto válido.",
            )
            return
        PROYECTO_FILE = ruta_path
        if hasattr(ventana, "last_project_dir"):
            ventana.last_project_dir = str(ruta_path.parent)
        self.bloques = cargar_bloques()
        nombres = listar_niveles()
        if self.nombre_nivel in nombres:
            nivel = cargar_nivel(self.nombre_nivel)
        elif nombres:
            nivel = cargar_nivel(nombres[0])
        else:
            nivel = normalizar_nivel(None)
        self._actualizar_slots()
        self._aplicar_nivel(nivel)
        self.proyecto_cargado.emit()
        self.status.setText(f"Proyecto '{ruta_path.name}' cargado")

    def limpiar(self) -> None:
        if self.capa_activa == "fondo":
            self.fondo = list(COLOR_FONDO_INICIAL)
            self._actualizar_muestra_fondo()
            self.canvas.update()
            self._programar_miniatura()
            self.status.setText("Fondo restablecido al color inicial")
            return
        if self.capa_activa not in CAPAS_NIVEL:
            return
        self.capas[self.capa_activa] = matriz_vacia()
        self.canvas.update()
        self._programar_miniatura()
        self.status.setText(f"Capa {ETIQUETAS_CAPA[self.capa_activa]} limpiada")

    def recargar_bloques(self) -> None:
        self.bloques = cargar_bloques()
        self._actualizar_slots()
        self.canvas.update()
        self._programar_miniatura()
        self.status.setText("Bloques recargados desde el proyecto")


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.dark_mode = False
        self.last_image_dir = ""
        self.last_project_dir = ""
        self.last_level = ""
        self.setWindowTitle(PROGRAM_TITLE)
        self.setWindowIcon(_logo_icon())
        self.resize(1000, 720)
        self._build_menus()
        self._load_preferences()
        self._build_central()
        self.statusBar().showMessage("Listo")

    def _build_central(self) -> None:
        self.palette_editor = PaletteEditorWidget()
        self.palette_editor.ventana_principal = self
        self.bloques_dialog: QDialog | None = None
        self.teleports_dialog: TeleportEditorDialog | None = None
        self.level_editor = LevelEditorWidget(nombre_inicial=self.last_level)
        self.palette_editor.bloques_actualizados.connect(self.level_editor.recargar_bloques)
        self.level_editor.proyecto_cargado.connect(self.palette_editor.recargar)
        self.level_editor.editar_bloques.connect(self.abrir_editor_bloques)
        self.level_editor.editar_teleports.connect(self.abrir_editor_teleports)
        self.setCentralWidget(self.level_editor)
        self.level_editor._actualizar_nombre()

    def abrir_editor_bloques(self) -> None:
        if self.bloques_dialog is None:
            self.bloques_dialog = QDialog(self)
            self.bloques_dialog.setWindowTitle("Editor de bloques")
            self.bloques_dialog.resize(900, 700)
            layout = QVBoxLayout(self.bloques_dialog)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self._scroll(self.palette_editor))
        self.bloques_dialog.show()
        self.bloques_dialog.raise_()
        self.bloques_dialog.activateWindow()

    def abrir_editor_teleports(self) -> None:
        if self.teleports_dialog is None:
            self.teleports_dialog = TeleportEditorDialog(self)
        self.teleports_dialog.recargar()
        self.teleports_dialog.show()
        self.teleports_dialog.raise_()
        self.teleports_dialog.activateWindow()

    def _scroll(self, widget: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(widget)
        return area

    def _build_menus(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Archivo")
        cargar_action = QAction(_icon("folder_open"), "Cargar nivel", self)
        cargar_action.triggered.connect(lambda: self.level_editor.abrir())
        file_menu.addAction(cargar_action)
        guardar_action = QAction(_icon("save"), "Guardar nivel", self)
        guardar_action.setShortcut("Ctrl+S")
        guardar_action.triggered.connect(lambda: self.level_editor.guardar())
        file_menu.addAction(guardar_action)
        guardar_como_action = QAction(_icon("save_as"), "Guardar nivel como", self)
        guardar_como_action.triggered.connect(lambda: self.level_editor.guardar_como())
        file_menu.addAction(guardar_como_action)
        exit_action = QAction(_icon("exit_to_app"), "Salir", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        config_menu = menu_bar.addMenu("Configuración")
        personaje_action = QAction(_icon("info"), "Personaje principal", self)
        personaje_action.triggered.connect(self.elegir_personaje_principal)
        config_menu.addAction(personaje_action)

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

    def elegir_personaje_principal(self) -> None:
        bloques = cargar_bloques()
        if not bloques:
            QMessageBox.information(self, "Personaje principal", "No hay bloques definidos.")
            return
        nombres = list(bloques.keys())
        actual = next(
            (nombre for nombre, bloque in bloques.items() if bloque.get("tipo") == "Player One"),
            "",
        )
        indice = nombres.index(actual) if actual in nombres else 0
        nombre, aceptado = QInputDialog.getItem(
            self,
            "Personaje principal",
            "Bloque del personaje principal:",
            nombres,
            indice,
            False,
        )
        if not aceptado or not nombre:
            return
        for clave, bloque in bloques.items():
            if clave == nombre:
                bloque["tipo"] = "Player One"
            elif bloque.get("tipo") == "Player One":
                bloque["tipo"] = TIPO_DEFAULT
        guardar_bloques(bloques)
        guardar_personaje_principal(nombre)
        self.palette_editor.bloques = bloques
        self.palette_editor.slot = nombre
        self.palette_editor._refrescar_slots()
        self.palette_editor._cargar_slot()
        self.statusBar().showMessage(f"Personaje principal: {nombre}")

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

    def _nivel_mas_reciente(self) -> str:
        nombres = listar_niveles()
        if not nombres:
            return ""
        try:
            return max(nombres, key=lambda nombre: ruta_nivel(nombre).stat().st_mtime)
        except OSError:
            return nombres[0]

    def _load_preferences(self) -> None:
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
        self.last_project_dir = root.findtext("settings/last_project_dir") or ""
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
        ET.SubElement(settings, "last_project_dir").text = self.last_project_dir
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
