import json
import xml.etree.ElementTree as ET

from PyQt6.QtCore import QPoint, QSize
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QLabel, QPushButton

import main_editor as main
from main_editor import AboutDialog, HelpDialog, MainWindow


def _menu_titles(window):
    return [action.text() for action in window.menuBar().actions()]


def _action_texts(window, menu_index):
    menu = window.menuBar().actions()[menu_index].menu()
    return [action.text() for action in menu.actions()]


def test_menus(qapp):
    window = MainWindow()
    assert _menu_titles(window) == ["Archivo", "Configuración", "Ver", "Ayuda"]


def test_file_menu_has_exit(qapp):
    window = MainWindow()
    assert "Salir" in _action_texts(window, 0)


def test_view_menu_has_dark_mode_toggle(qapp):
    window = MainWindow()
    assert "Alternar modo oscuro/claro" in _action_texts(window, 2)


def test_help_menu_actions(qapp):
    window = MainWindow()
    assert _action_texts(window, 3) == ["Instrucciones", "Acerca de..."]


def test_toggle_dark_mode(qapp):
    window = MainWindow()
    assert window.dark_mode is False
    window.toggle_dark_mode()
    assert window.dark_mode is True
    assert window.styleSheet() != ""
    window.toggle_dark_mode()
    assert window.dark_mode is False
    assert window.styleSheet() == ""


def test_dialogs_construct(qapp):
    assert AboutDialog(dark_mode=True).windowTitle() == "Acerca de"
    assert HelpDialog().windowTitle() == "Instrucciones"


def test_preferences_persisted(qapp):
    window = MainWindow()
    window.resize(333, 444)
    window.move(11, 22)
    window.toggle_dark_mode()
    window._save_preferences()

    root = ET.parse(main.CONFIG_FILE).getroot()
    assert root.findtext("window/width") == "333"
    assert root.findtext("window/height") == "444"
    assert root.findtext("window/x") == "11"
    assert root.findtext("window/y") == "22"
    assert root.findtext("settings/dark_mode") == "true"

    restored = MainWindow()
    assert restored.width() == 333
    assert restored.height() == 444
    assert restored.dark_mode is True
    assert restored.styleSheet() != ""


def test_menu_actions_have_icons(qapp):
    window = MainWindow()
    for menu_index in range(4):
        for action in window.menuBar().actions()[menu_index].menu().actions():
            assert not action.icon().isNull(), action.text()


def test_logo_used_as_app_icon(qapp):
    assert main.LOGO_FILE.is_file()
    assert not MainWindow().windowIcon().isNull()
    assert not AboutDialog().windowIcon().isNull()


def test_about_title_en_espanol_dos_lineas(qapp):
    dialogo = AboutDialog()
    textos = [etiqueta.text() for etiqueta in dialogo.findChildren(QLabel)]
    assert main.ABOUT_TITLE == "Keystone Kappers\nEditor de Niveles"
    assert main.ABOUT_TITLE in textos


def test_palette_has_16_hex_blocks(qapp):
    window = MainWindow()
    selector = window.palette_editor.slot_selector
    assert selector.count() == 16
    assert [selector.itemText(i) for i in range(16)] == list("0123456789ABCDEF")
    for bloque in window.palette_editor.bloques.values():
        assert bloque["tipo"] in main.TIPOS_BLOQUE
        assert bloque["colisionable"] is False
        assert bloque["imagen"] == ""
        assert bloque["descripcion"] == ""
        assert bloque["redimensionar"] is False


def test_cargar_proyecto_conserva_indices_altos(qapp, monkeypatch):
    vacia = [[main.VACIO for _ in range(main.COLS)] for _ in range(main.FILAS)]
    matriz = [fila[:] for fila in vacia]
    matriz[0][0] = 16
    proyecto = {
        "bloques": {str(indice): {} for indice in range(17)},
        "pantallas": [
            {
                "nombre": "alta",
                "capas": {
                    "background": [fila[:] for fila in vacia],
                    "main": matriz,
                    "foreground": [fila[:] for fila in vacia],
                },
                "conexiones": {},
                "fondo": [0, 0, 0],
            }
        ],
        "personaje_principal": "",
        "teleports": [],
    }
    main.PROYECTO_FILE.write_text(json.dumps(proyecto), encoding="utf-8")
    monkeypatch.setattr(main, "CLAVES_BLOQUE", [])

    cargado = main.cargar_proyecto()

    assert cargado["pantallas"][0]["capas"]["main"][0][0] == 16


def test_palette_tipo_y_colisionable_persist(qapp, tmp_path):
    window = MainWindow()
    palette = window.palette_editor
    assert palette.tipo_selector.count() == len(main.TIPOS_BLOQUE)
    assert palette.tipo_selector.currentText() == main.TIPO_DEFAULT

    palette.tipo_selector.setCurrentText("Enemy")
    palette.colisionable_check.setChecked(True)
    palette.descripcion_input.setText("Enemigo que patrulla")
    palette.redimensionar_check.setChecked(True)
    assert palette.bloques[palette.slot]["tipo"] == "Enemy"
    assert palette.bloques[palette.slot]["colisionable"] is True
    assert palette.bloques[palette.slot]["descripcion"] == "Enemigo que patrulla"
    assert palette.bloques[palette.slot]["redimensionar"] is True

    ruta = tmp_path / "bloques_test.json"
    main.guardar_bloques(palette.bloques, ruta)
    recargados = main.cargar_bloques(ruta)
    assert recargados[palette.slot]["tipo"] == "Enemy"
    assert recargados[palette.slot]["colisionable"] is True
    assert recargados[palette.slot]["descripcion"] == "Enemigo que patrulla"
    assert recargados[palette.slot]["redimensionar"] is True


def test_editor_teleports_crea_conexion(qapp):
    vacia = [[main.VACIO for _ in range(main.COLS)] for _ in range(main.FILAS)]
    matriz_uno = [fila[:] for fila in vacia]
    matriz_dos = [fila[:] for fila in vacia]
    matriz_uno[1][1] = 0
    matriz_dos[2][2] = 1
    proyecto = {
        "bloques": {
            "T1": {
                "letra": "T1",
                "color": [90, 0, 90],
                "tipo": "Sprite",
                "colisionable": False,
                "imagen": "",
                "descripcion": "Teleport",
                "redimensionar": False,
            },
            "T2": {
                "letra": "T2",
                "color": [0, 90, 90],
                "tipo": "Teleport",
                "colisionable": False,
                "imagen": "",
                "descripcion": "",
                "redimensionar": False,
            },
        },
        "pantallas": [
            {
                "nombre": "uno",
                "capas": {
                    "background": [fila[:] for fila in vacia],
                    "main": matriz_uno,
                    "foreground": [fila[:] for fila in vacia],
                },
                "conexiones": {},
                "fondo": [0, 0, 0],
            },
            {
                "nombre": "dos",
                "capas": {
                    "background": [fila[:] for fila in vacia],
                    "main": matriz_dos,
                    "foreground": [fila[:] for fila in vacia],
                },
                "conexiones": {},
                "fondo": [0, 0, 0],
            },
        ],
        "personaje_principal": "",
        "teleports": [],
    }
    main.guardar_proyecto(proyecto)

    dialog = main.TeleportEditorDialog()
    assert dialog.salida_selector.count() == 2
    salida = next(
        indice
        for indice in range(dialog.salida_selector.count())
        if dialog.salida_selector.itemData(indice)["pantalla"] == "uno"
    )
    entrada = next(
        indice
        for indice in range(dialog.entrada_selector.count())
        if dialog.entrada_selector.itemData(indice)["pantalla"] == "dos"
    )
    dialog.salida_selector.setCurrentIndex(salida)
    dialog.entrada_selector.setCurrentIndex(entrada)
    dialog.cambiar_sentido_check.setChecked(True)
    dialog._agregar()
    assert len(dialog.enlaces) == 1
    dialog._guardar()

    recargado = main.cargar_proyecto()
    assert recargado["teleports"] == [
        {
            "salida": {"pantalla": "uno", "fila": 1, "col": 1},
            "entrada": {"pantalla": "dos", "fila": 2, "col": 2},
            "cambiar_sentido": True,
        }
    ]


def test_level_starts_empty_and_paints_hex_block(qapp):
    window = MainWindow()
    for fila in window.level_editor.matriz:
        assert all(valor == main.VACIO for valor in fila)

    window.level_editor._seleccionar_slot(10)
    window.level_editor.canvas._pintar(QPoint(0, 0), False)
    assert window.level_editor.matriz[0][0] == 10
    assert main.clave_bloque(window.level_editor.matriz[0][0]) == "A"

    window.level_editor.canvas._pintar(QPoint(0, 0), True)
    assert window.level_editor.matriz[0][0] == main.VACIO

    window.level_editor.capa_selector.setCurrentText("Fondo (color)")
    window.level_editor._seleccionar_slot(10)
    window.level_editor.canvas._pintar(QPoint(0, 0), False)
    assert window.level_editor.matriz[0][0] == main.VACIO


def test_nombre_nivel_valido():
    assert main.nombre_nivel_valido("nivel1")
    assert main.nombre_nivel_valido("nivel con espacios")
    assert not main.nombre_nivel_valido("")
    assert not main.nombre_nivel_valido("../fuera")
    assert not main.nombre_nivel_valido("a/b")
    assert not main.nombre_nivel_valido(".oculto")


def test_guardar_y_abrir_nivel_con_conexiones(qapp):
    window = MainWindow()
    editor = window.level_editor
    editor._seleccionar_slot(3)
    editor.canvas._pintar(QPoint(0, 0), False)
    editor.capa_selector.setCurrentText("Background")
    editor._seleccionar_slot(2)
    editor.canvas._pintar(QPoint(32, 0), False)
    editor.capa_selector.setCurrentText("Foreground")
    editor._seleccionar_slot(4)
    editor.canvas._pintar(QPoint(64, 0), False)
    editor.capa_selector.setCurrentText("Main")
    for nombre, destino in {
        "izquierda": "nivel_oeste",
        "derecha": "nivel_este",
        "arriba": "nivel_norte",
        "abajo": "nivel_sur",
    }.items():
        combo = editor.conexion_inputs[nombre]
        combo.addItem(destino, destino)
        combo.setCurrentIndex(combo.count() - 1)
    editor.fondo = [12, 34, 56]

    assert editor._guardar_en("nivel1") is True
    ruta = main.ruta_nivel("nivel1")
    assert ruta.is_file()
    data = json.loads(ruta.read_text(encoding="utf-8"))
    assert data["nombre"] == "nivel1"
    assert data["capas"]["main"][0][0] == 3
    assert data["capas"]["background"][0][1] == 2
    assert data["capas"]["foreground"][0][2] == 4
    assert "matriz" not in data
    assert data["conexiones"] == {
        "izquierda": "nivel_oeste",
        "derecha": "nivel_este",
        "arriba": "nivel_norte",
        "abajo": "nivel_sur",
    }
    assert data["fondo"] == [12, 34, 56]
    assert main.listar_niveles() == ["nivel1"]

    editor.limpiar()
    editor.conexion_inputs["izquierda"].setCurrentIndex(0)
    editor._aplicar_nivel(main.cargar_nivel("nivel1"))
    assert editor.nombre_nivel == "nivel1"
    assert editor.capas["main"][0][0] == 3
    assert editor.capas["background"][0][1] == 2
    assert editor.capas["foreground"][0][2] == 4
    assert editor.matriz[0][0] == 3
    assert editor.conexion_inputs["izquierda"].currentData() == "nivel_oeste"
    assert editor.fondo == [12, 34, 56]


def test_conexiones_desplegables_en_cruz(qapp):
    window = MainWindow()
    editor = window.level_editor
    for nombre in main.CONEXIONES:
        combo = editor.conexion_inputs[nombre]
        assert combo.itemText(0) == "None"
        assert combo.itemData(0) == ""
    assert editor.miniatura_conexiones.pixmap() is not None
    assert not editor.miniatura_conexiones.pixmap().isNull()
    editor.conexion_inputs["izquierda"].setCurrentIndex(0)
    assert editor._leer_conexiones()["izquierda"] == ""


def test_save_buttons_have_icons(qapp):
    window = MainWindow()
    paleta = {boton.text(): boton for boton in window.palette_editor.findChildren(QPushButton)}
    nivel = {boton.text(): boton for boton in window.level_editor.findChildren(QPushButton)}
    assert not nivel["Guardar"].icon().isNull()
    assert not nivel["Guardar como"].icon().isNull()
    assert not paleta["Guardar"].icon().isNull()
    assert not paleta["Recargar"].icon().isNull()
    assert not nivel["Abrir editor de bloques"].icon().isNull()


def test_palette_imagen_preview_y_persistencia(qapp, tmp_path):
    window = MainWindow()
    palette = window.palette_editor
    assert palette.bloques[palette.slot]["imagen"] == ""

    palette._aplicar_color([1, 2, 3])
    window.level_editor._sincronizar_bloques_paleta()
    assert window.level_editor.bloques[palette.slot]["color"] == [1, 2, 3]

    ruta_imagen = tmp_path / "bloque.png"
    pixmap = QPixmap(16, 16)
    pixmap.fill(QColor(10, 20, 30))
    assert pixmap.save(str(ruta_imagen))

    palette.bloques[palette.slot]["imagen"] = str(ruta_imagen)
    palette.imagen_input.setText(str(ruta_imagen))
    palette._actualizar_preview()
    assert not palette.thumbnail.pixmap().isNull()
    assert palette.preview.text() == palette.bloques[palette.slot]["letra"]

    palette.redimensionar_check.setChecked(True)
    assert palette.thumbnail.pixmap().size() == QSize(32, 32)
    palette.redimensionar_check.setChecked(False)
    assert palette.thumbnail.pixmap().size() != QSize(32, 32)

    palette._quitar_imagen()
    assert palette.bloques[palette.slot]["imagen"] == ""
    assert palette.imagen_input.text() == ""
    assert palette.thumbnail.pixmap().isNull()

    palette.bloques[palette.slot]["imagen"] = str(ruta_imagen)
    ruta_json = tmp_path / "bloques_test.json"
    main.guardar_bloques(palette.bloques, ruta_json)
    recargados = main.cargar_bloques(ruta_json)
    assert recargados[palette.slot]["imagen"] == str(ruta_imagen)


def test_ruta_imagen_editor_rebasa_assets_a_base_dir(monkeypatch, tmp_path):
    base = tmp_path / "instalado"
    sprite = base / "assets" / "sprites" / "city.gif"
    sprite.parent.mkdir(parents=True)
    sprite.write_bytes(b"GIF89a")
    monkeypatch.setattr(main, "BASE_DIR", base)

    absoluta = "/home/otro/keystone/assets/sprites/city.gif"
    assert main._ruta_imagen(absoluta) == sprite
    assert main._ruta_imagen_guardada(absoluta) == "assets/sprites/city.gif"


def test_renderizar_nivel_incluye_imagenes_y_colores(qapp, tmp_path):
    bloques = main.cargar_bloques()
    ruta_imagen = tmp_path / "rojo.png"
    pixmap = QPixmap(32, 32)
    pixmap.fill(QColor(255, 0, 0))
    assert pixmap.save(str(ruta_imagen))
    bloques["1"]["imagen"] = str(ruta_imagen)
    bloques["1"]["redimensionar"] = True

    matriz = main.matriz_vacia()
    matriz[0][0] = 1
    matriz[0][1] = 2
    imagen = main.renderizar_nivel(matriz, bloques)
    assert imagen.size() == QSize(main.COLS * main.TAM_BLOQUE, main.FILAS * main.TAM_BLOQUE)

    imagen_q = imagen.toImage()
    centro = imagen_q.pixelColor(main.TAM_BLOQUE // 2, main.TAM_BLOQUE // 2)
    assert (centro.red(), centro.green(), centro.blue()) == (255, 0, 0)

    color_bloque = bloques["2"]["color"]
    borde = imagen_q.pixelColor(main.TAM_BLOQUE + 2, 2)
    assert (borde.red(), borde.green(), borde.blue()) == tuple(color_bloque)

    vacio = imagen_q.pixelColor(2, main.TAM_BLOQUE + 2)
    assert (vacio.red(), vacio.green(), vacio.blue()) == main.COLOR_FONDO_INICIAL

    imagen_fondo = main.renderizar_nivel(matriz, bloques, [1, 2, 3])
    fondo_q = imagen_fondo.toImage().pixelColor(2, main.TAM_BLOQUE + 2)
    assert (fondo_q.red(), fondo_q.green(), fondo_q.blue()) == (1, 2, 3)

    capas = {capa: main.matriz_vacia() for capa in ("background", "main", "foreground")}
    capas["background"][0][0] = 5
    capas["main"][0][0] = 6
    capas["foreground"][0][0] = 7
    imagen_capas = main.renderizar_nivel(capas, bloques, [1, 2, 3])
    capas_q = imagen_capas.toImage().pixelColor(16, 16)
    assert (capas_q.red(), capas_q.green(), capas_q.blue()) == tuple(bloques["7"]["color"])


def test_level_has_preview_button(qapp):
    window = MainWindow()
    boton = next(
        (
            boton
            for boton in window.level_editor.findChildren(QPushButton)
            if boton.text() == "Vista previa"
        ),
        None,
    )
    assert boton is not None
    assert not boton.icon().isNull()


def test_abrir_editor_de_bloques_como_ventana(qapp):
    window = MainWindow()
    botones = window.level_editor.findChildren(QPushButton)
    textos = [boton.text() for boton in botones]
    assert "Abrir editor de bloques" in textos
    assert "Limpiar" not in textos
    assert "Recargar bloques" not in textos
    boton = next(boton for boton in botones if boton.text() == "Abrir editor de bloques")
    assert not boton.icon().isNull()
    boton.click()
    assert window.bloques_dialog is not None
    assert window.bloques_dialog.windowTitle() == "Editor de bloques"
    assert window.bloques_dialog.isVisible()


def test_titulo_muestra_el_proyecto(qapp):
    window = MainWindow()
    assert main.PROYECTO_FILE.name in window.windowTitle()
    assert main.PROGRAM_TITLE in window.windowTitle()


def test_renderizar_nivel_con_imagen_no_dibuja_bloque(qapp, tmp_path):
    bloques = main.cargar_bloques()
    ruta_imagen = tmp_path / "ancha.png"
    pixmap = QPixmap(32, 16)
    pixmap.fill(QColor(0, 0, 255))
    assert pixmap.save(str(ruta_imagen))
    bloques["3"]["imagen"] = str(ruta_imagen)
    bloques["3"]["redimensionar"] = False
    bloques["3"]["color"] = [255, 0, 0]

    matriz = main.matriz_vacia()
    matriz[0][0] = 3
    imagen = main.renderizar_nivel(matriz, bloques)
    imagen_q = imagen.toImage()

    arriba = imagen_q.pixelColor(main.TAM_BLOQUE // 2, 2)
    assert (arriba.red(), arriba.green(), arriba.blue()) == main.COLOR_FONDO_INICIAL
    esquina = imagen_q.pixelColor(0, 0)
    assert (esquina.red(), esquina.green(), esquina.blue()) == main.COLOR_FONDO_INICIAL
    centro = imagen_q.pixelColor(main.TAM_BLOQUE // 2, main.TAM_BLOQUE // 2)
    assert (centro.red(), centro.green(), centro.blue()) == (0, 0, 255)


def test_renderizar_nivel_imagen_grande_sin_redimensionar(qapp, tmp_path):
    bloques = main.cargar_bloques()
    ruta_imagen = tmp_path / "grande.png"
    pixmap = QPixmap(64, 48)
    pixmap.fill(QColor(0, 255, 0))
    assert pixmap.save(str(ruta_imagen))
    bloques["4"]["imagen"] = str(ruta_imagen)
    bloques["4"]["redimensionar"] = False
    bloques["4"]["color"] = [255, 0, 0]

    matriz = main.matriz_vacia()
    matriz[0][0] = 4
    imagen = main.renderizar_nivel(matriz, bloques)
    imagen_q = imagen.toImage()

    origen = imagen_q.pixelColor(0, 0)
    assert (origen.red(), origen.green(), origen.blue()) == (0, 255, 0)
    desborde = imagen_q.pixelColor(main.TAM_BLOQUE + 8, main.TAM_BLOQUE + 8)
    assert (desborde.red(), desborde.green(), desborde.blue()) == (0, 255, 0)


def test_ultimo_directorio_imagenes_se_recuerda(qapp):
    window = MainWindow()
    window.last_image_dir = "/tmp/imagenes"
    window._save_preferences()

    restored = MainWindow()
    assert restored.last_image_dir == "/tmp/imagenes"


def test_elegir_imagen_recuerda_directorio(qapp, monkeypatch, tmp_path):
    window = MainWindow()
    window.last_image_dir = "/tmp/imagenes_viejo"
    ruta_imagen = tmp_path / "img.png"
    ruta_imagen.write_bytes(b"")
    directorios = []

    def falso_get_open_file_name(parent, titulo, directorio, filtro):
        directorios.append(directorio)
        return str(ruta_imagen), ""

    monkeypatch.setattr(main.QFileDialog, "getOpenFileName", falso_get_open_file_name)
    window.palette_editor._elegir_imagen()

    assert directorios == ["/tmp/imagenes_viejo"]
    assert window.last_image_dir == str(tmp_path)


def test_ultimo_nivel_se_abre_al_iniciar(qapp):
    window = MainWindow()
    editor = window.level_editor
    editor._seleccionar_slot(2)
    editor.canvas._pintar(QPoint(0, 0), False)
    assert editor._guardar_en("recordado") is True
    window._save_preferences()

    restored = MainWindow()
    assert restored.level_editor.nombre_nivel == "recordado"
    assert restored.level_editor.matriz[0][0] == 2


def test_sin_config_abre_nivel_mas_reciente(qapp):
    window = MainWindow()
    assert window.level_editor._guardar_en("reciente") is True

    restored = MainWindow()
    assert restored.level_editor.nombre_nivel == "reciente"


def test_personaje_principal_se_guarda_en_proyecto(qapp, monkeypatch):
    window = MainWindow()
    nombres = list(window.palette_editor.bloques.keys())
    assert nombres
    elegido = nombres[0]
    monkeypatch.setattr(
        main.QInputDialog,
        "getItem",
        lambda *args, **kwargs: (elegido, True),
    )

    window.elegir_personaje_principal()

    datos = json.loads(main.PROYECTO_FILE.read_text(encoding="utf-8"))
    assert datos["personaje_principal"] == elegido
    assert window.palette_editor.bloques[elegido]["tipo"] == "Player One"


def test_agregar_pantalla_desde_editor(qapp, monkeypatch):
    window = MainWindow()
    editor = window.level_editor
    monkeypatch.setattr(
        main.QInputDialog,
        "getText",
        lambda *args, **kwargs: ("pantalla_nueva", True),
    )

    editor.agregar_pantalla()

    assert "pantalla_nueva" in main.listar_niveles()
    assert editor.nombre_nivel == "pantalla_nueva"


def test_solo_un_player_one_por_nivel(qapp):
    window = MainWindow()
    palette = window.palette_editor
    palette.slot = list(palette.bloques.keys())[0]
    palette._cargar_slot()
    palette.tipo_selector.setCurrentText("Player One")

    editor = window.level_editor
    editor._sincronizar_bloques_paleta()
    editor._seleccionar_slot(0)

    editor.canvas._pintar(QPoint(0, 0), False)
    assert editor.matriz[0][0] == 0

    editor.canvas._pintar(QPoint(main.TAM_BLOQUE, 0), False)
    assert editor.matriz[0][0] == main.VACIO
    assert editor.matriz[0][1] == 0


def test_nivel_desplegable_y_preview_bloque(qapp):
    window = MainWindow()
    editor = window.level_editor
    assert editor.slot_selector.count() == len(main.CLAVES_BLOQUE)

    editor._seleccionar_slot(3)
    clave = main.CLAVES_BLOQUE[3]
    assert editor.slot_selector.currentIndex() == 3
    assert editor.bloque_preview.text() == editor.bloques[clave]["letra"]


def test_cargar_proyecto_desde_archivo(qapp, monkeypatch, tmp_path):
    window = MainWindow()
    editor = window.level_editor
    vacia = [[main.VACIO for _ in range(main.COLS)] for _ in range(main.FILAS)]
    main_capa = [[main.VACIO for _ in range(main.COLS)] for _ in range(main.FILAS)]
    main_capa[0][0] = 0
    proyecto = tmp_path / "otro_proyecto.json"
    proyecto.write_text(
        json.dumps(
            {
                "bloques": {
                    "Jugador": {
                        "letra": "J",
                        "color": [1, 2, 3],
                        "tipo": "Player One",
                        "colisionable": True,
                        "imagen": "",
                        "descripcion": "",
                        "redimensionar": False,
                    }
                },
                "pantallas": [
                    {
                        "nombre": "nueva",
                        "capas": {
                            "background": vacia,
                            "main": main_capa,
                            "foreground": vacia,
                        },
                        "conexiones": {},
                        "fondo": [1, 2, 3],
                    }
                ],
                "personaje_principal": "Jugador",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(main, "PROYECTO_FILE", tmp_path / "proyecto_original.json")
    monkeypatch.setattr(
        main.QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(proyecto), ""),
    )

    editor.abrir()

    assert main.PROYECTO_FILE == proyecto
    assert editor.nombre_nivel == "nueva"
    assert editor.matriz[0][0] == 0
    assert "Jugador" in window.palette_editor.bloques
    assert proyecto.name in window.windowTitle()
