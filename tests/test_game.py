import json
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest
from PIL import Image

import main as juego

VACIO = juego.VACIO
COLS = juego.COLS
FILAS = juego.FILAS


@pytest.fixture(scope="module")
def pygame_display():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


def _crear_gif(ruta, tamano=(32, 64), frames=2):
    imagenes = [Image.new("RGBA", tamano, (255, indice * 80, 0, 255)) for indice in range(frames)]
    imagenes[0].save(
        ruta,
        save_all=True,
        append_images=imagenes[1:],
        duration=100,
        loop=0,
    )
    return ruta


def _escribir_nivel(ruta, matriz, nombre="test", conexiones=None):
    capas = {
        capa: [[VACIO for _ in range(COLS)] for _ in range(FILAS)] for capa in juego.CAPAS_NIVEL
    }
    capas["main"] = matriz
    ruta.write_text(
        json.dumps(
            {
                "nombre": nombre,
                "capas": capas,
                "conexiones": conexiones or {},
                "fondo": [0, 0, 0],
            }
        ),
        encoding="utf-8",
    )


def test_cargar_frames_gif_conserva_tamano_nativo(pygame_display, tmp_path):
    ruta = _crear_gif(tmp_path / "k.gif")
    frames, _ = juego._cargar_frames_gif(ruta)
    assert [frame.get_size() for frame in frames] == [(32, 64)] * 2

    escalados, _ = juego._cargar_frames_gif(ruta, redimensionar=True)
    assert [frame.get_size() for frame in escalados] == [(32, 32)] * 2


def test_jugador_32x64_usa_mascara_nativa(pygame_display, monkeypatch, tmp_path):
    gif = _crear_gif(tmp_path / "k.gif")
    bloques = {
        "1": {
            "letra": "K",
            "color": [255, 0, 0],
            "imagen": str(gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    bloques_file = tmp_path / "bloques.json"
    bloques_file.write_text(json.dumps(bloques), encoding="utf-8")

    matrices = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matrices[0][0] = 1
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matrices)

    monkeypatch.setattr(juego, "BLOQUES_FILE", bloques_file)
    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert partida.frames_reposo[0].get_size() == (32, 64)
    assert partida.mascara_jugador.get_size() == (32, 64)
    assert (partida.ancho_jugador, partida.alto_jugador) == (32, 64)


def test_cargar_primera_pantalla_desde_proyecto(pygame_display, monkeypatch, tmp_path):
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    (niveles / "screen00.json").write_text("{}", encoding="utf-8")
    proyecto = tmp_path / "proyecto.json"
    proyecto.write_text('{"primera_pantalla": "screen00"}', encoding="utf-8")
    monkeypatch.setattr(juego, "PROYECTO_FILE", proyecto)
    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)

    assert juego.cargar_primera_pantalla() == "screen00"

    proyecto.write_text('{"primera_pantalla": "no_existe"}', encoding="utf-8")
    assert juego.cargar_primera_pantalla() == juego.NIVEL_INICIAL


def test_cambio_de_pantalla_por_conexion(pygame_display, monkeypatch, tmp_path):
    gif = _crear_gif(tmp_path / "k.gif")
    bloques = {
        "1": {
            "letra": "K",
            "color": [255, 0, 0],
            "imagen": str(gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    bloques_file = tmp_path / "bloques.json"
    bloques_file.write_text(json.dumps(bloques), encoding="utf-8")

    origen = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    origen[0][0] = 1
    destino = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(
        niveles / "origen.json",
        origen,
        nombre="origen",
        conexiones={"izquierda": "destino"},
    )
    _escribir_nivel(
        niveles / "destino.json",
        destino,
        nombre="destino",
        conexiones={"derecha": "origen"},
    )

    monkeypatch.setattr(juego, "BLOQUES_FILE", bloques_file)
    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("origen")
    partida.y = 10
    assert partida._colision(-1, partida.y) is False

    partida.x = juego.ANCHO - partida.ancho_jugador + 1
    assert partida._colision(partida.x, partida.y) is True
    assert partida._intentar_cambio_pantalla() is False
    assert partida.nombre_nivel == "origen"

    partida.x = -partida.ancho_jugador
    assert partida._intentar_cambio_pantalla() is True
    assert partida.nombre_nivel == "destino"
    assert partida.x == juego.ANCHO - partida.ancho_jugador
    assert partida.y == 10
    assert partida.clave_jugador == "1"
