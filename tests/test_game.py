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


@pytest.fixture(autouse=True)
def _proyecto_aislado(tmp_path, monkeypatch):
    monkeypatch.setattr(juego, "PROYECTO_FILE", tmp_path / "Level01.json")
    monkeypatch.setattr(juego, "RECORD_FILE", tmp_path / "record.json")


@pytest.fixture(scope="module")
def pygame_display():
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


def _escribir_proyecto(bloques, teleports=None):
    juego.PROYECTO_FILE.write_text(
        json.dumps(
            {
                "bloques": bloques,
                "pantallas": [],
                "personaje_principal": "",
                "teleports": teleports or [],
            }
        ),
        encoding="utf-8",
    )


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


def test_ruta_imagen_absoluta_rebasa_assets_a_base_dir(monkeypatch, tmp_path):
    base = tmp_path / "instalado"
    sprite = base / "assets" / "sprites" / "city.gif"
    sprite.parent.mkdir(parents=True)
    sprite.write_bytes(b"GIF89a")
    monkeypatch.setattr(juego, "BASE_DIR", base)

    assert juego._ruta_imagen("assets/sprites/city.gif") == sprite
    assert juego._ruta_imagen("/home/otro/keystone/assets/sprites/city.gif") == sprite

    externa = tmp_path / "externa.gif"
    externa.write_bytes(b"GIF89a")
    assert juego._ruta_imagen(str(externa)) == externa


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
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    _escribir_proyecto(bloques)

    matrices = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matrices[0][0] = 1
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matrices)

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
    vacia = [[juego.VACIO for _ in range(COLS)] for _ in range(FILAS)]
    main_capa = [[juego.VACIO for _ in range(COLS)] for _ in range(FILAS)]
    main_capa[0][0] = 0
    proyecto = tmp_path / "Level01.json"
    proyecto.write_text(
        json.dumps(
            {
                "bloques": {
                    "Kelly": {
                        "letra": "K",
                        "tipo": "Player One",
                        "color": [1, 2, 3],
                        "imagen": "",
                        "redimensionar": False,
                    }
                },
                "pantallas": [
                    {
                        "nombre": "screen00",
                        "capas": {
                            "background": vacia,
                            "main": main_capa,
                            "foreground": vacia,
                        },
                        "conexiones": {},
                        "fondo": [0, 0, 0],
                    }
                ],
                "personaje_principal": "Kelly",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(juego, "PROYECTO_FILE", proyecto)
    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)

    assert juego.cargar_primera_pantalla() == "screen00"

    proyecto.write_text(
        json.dumps({"bloques": {}, "pantallas": [], "personaje_principal": ""}),
        encoding="utf-8",
    )
    assert juego.cargar_primera_pantalla() == "screen00"


def test_cambio_de_pantalla_por_conexion(pygame_display, monkeypatch, tmp_path):
    gif = _crear_gif(tmp_path / "k.gif")
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    _escribir_proyecto(bloques)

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


def test_bloque_gif_animado_avanza(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    biplano = _crear_gif(tmp_path / "biplano.gif", tamano=(32, 32))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "8": {
            "letra": "B",
            "color": [0, 255, 0],
            "imagen": str(biplano),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][1] = 8
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert pygame.display.get_caption()[0] == (f"{juego.TITULO_JUEGO} - {juego.PROYECTO_FILE.stem}")
    frames, duraciones, _offset = partida.animaciones_bloques["8"]
    assert len(frames) == 2
    assert duraciones == [0.1, 0.1]
    assert partida.indices_animacion["8"] == 0

    partida._actualizar_animaciones(0.11)
    assert partida.indices_animacion["8"] == 1

    partida._actualizar_animaciones(0.10)
    assert partida.indices_animacion["8"] == 0

    assert len(partida.bloques_moviles) == 1
    assert partida.capas["main"][0][1] == VACIO
    movil = partida.bloques_moviles[0]
    assert (movil.clave, movil.capa, movil.x, movil.y) == ("8", "main", 32.0, 0)

    partida._actualizar_bloques_moviles(0.1)
    assert movil.x == 32.0 + juego.VELOCIDAD_BIPLANO * 0.1

    movil.x = juego.ANCHO - 10
    partida._actualizar_bloques_moviles(0.1)
    assert movil.x == -juego.TAM_BLOQUE

    movil.x = 16
    partida._actualizar_mascara_moviles()
    sonidos = []
    monkeypatch.setattr(partida, "_reproducir_sonido", sonidos.append)
    partida._recoger()
    assert partida.bloques_moviles == []
    assert sonidos == ["loose"]
    assert partida.tiempo_detenido == juego.TIEMPO_DETENIDO


def test_market_car_se_mueve_mas_lento(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    market_car = _crear_gif(tmp_path / "market_car.gif", tamano=(32, 32))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "MC",
            "descripcion": "Market Car",
            "color": [222, 221, 218],
            "imagen": str(market_car),
            "redimensionar": True,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][3] = 2
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert juego.CLAVE_MARKET_CAR == "2"
    assert juego.VELOCIDAD_MARKET_CAR < juego.VELOCIDAD_BIPLANO
    assert partida.capas["main"][0][3] == VACIO

    movil = next(movil for movil in partida.bloques_moviles if movil.clave == "2")
    assert movil.velocidad == juego.VELOCIDAD_MARKET_CAR
    x_inicial = movil.x
    partida._actualizar_bloques_moviles(0.1)
    assert movil.x == x_inicial + juego.VELOCIDAD_MARKET_CAR * 0.1


def test_reinicio_automatico_conserva_puntuacion_y_acelera_moviles(
    pygame_display, monkeypatch, tmp_path
):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    ball_gif = _crear_gif(tmp_path / "ball.gif", tamano=(32, 32))
    biplane_gif = _crear_gif(tmp_path / "biplane.gif", tamano=(32, 32))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "B",
            "descripcion": "Pelota",
            "color": [255, 255, 255],
            "imagen": str(ball_gif),
            "redimensionar": True,
            "colisionable": True,
        },
        "8": {
            "letra": "P",
            "descripcion": "Biplano",
            "color": [0, 0, 255],
            "imagen": str(biplane_gif),
            "redimensionar": True,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][3] = 8
    matriz[0][5] = 2
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    partida.puntuacion = 500
    partida.vidas = 2
    partida.tiempo_restante = 10.0
    partida._terminar_nivel()

    assert partida.puntuacion == 500 + 10 * juego.PUNTOS_POR_SEGUNDO
    assert partida.tiempo_reinicio == juego.ESPERA_REINICIO_NIVEL
    assert partida.nivel == 2

    partida._actualizar(2.9)
    assert partida.juego_terminado is True

    partida._actualizar(0.2)
    assert partida.juego_terminado is False
    assert partida.nivel_completado is False
    assert partida.puntuacion == 500 + 10 * juego.PUNTOS_POR_SEGUNDO
    assert partida.vidas == 2
    assert partida.nivel == 2
    assert partida.nivel_completado_numero == 0
    assert partida.tiempo_restante == juego.TIEMPO_INICIAL
    assert partida.multiplicador_velocidad_moviles == pytest.approx(juego.FACTOR_VELOCIDAD_MOVILES)

    movil = next(movil for movil in partida.bloques_moviles if movil.clave == "8")
    assert movil.velocidad == pytest.approx(
        juego.VELOCIDAD_BIPLANO * juego.FACTOR_VELOCIDAD_MOVILES
    )
    pelota = partida.pelotas[0]
    assert pelota.vx == pytest.approx(120.0 * juego.FACTOR_VELOCIDAD_MOVILES)


def test_hh_avanza_y_termina_nivel_al_tocar_k(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    hh_gif = _crear_gif(tmp_path / "harry.gif", tamano=(32, 64))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "HH",
            "tipo": "Enemy",
            "descripcion": "Harry Hooligan",
            "color": [30, 30, 60],
            "imagen": str(hh_gif),
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][2] = 2
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert partida.hh is not None
    assert (partida.hh.pantalla, partida.hh.x, partida.hh.y) == ("test", 64.0, 0.0)
    assert partida.capas["main"][0][2] == VACIO

    partida._actualizar_hh(0.1)
    assert partida.hh.x == 64.0 + juego.VELOCIDAD_HH * 0.1

    partida.hh.x = juego.ANCHO - 32
    partida._actualizar_hh(0.0)
    assert partida.hh.x == juego.ANCHO - 32

    partida.hh.x = partida.x
    partida.hh.y = partida.y
    partida.tiempo_restante = 10.2
    partida.puntuacion = 0
    partida._actualizar_hh(0.0)

    assert partida.hh is None
    assert partida.bonus_hh_restante == 11
    assert partida.juego_terminado is False
    assert partida.tiempo_restante == 10.2
    for incremento in range(1, 12):
        partida._actualizar(0.02)
        assert partida.puntuacion == incremento * juego.PUNTOS_POR_SEGUNDO

    assert partida.juego_terminado is True
    assert partida.nivel_completado is True
    assert partida.tiempo_restante == 0.0
    assert partida.tiempo_reinicio == juego.ESPERA_REINICIO_NIVEL
    assert partida.nivel == 2
    assert partida.nivel_completado_numero == 1


def test_hh_colision_con_finish_provoca_game_over(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    hh_gif = _crear_gif(tmp_path / "harry.gif", tamano=(32, 64))
    finish_gif = _crear_gif(tmp_path / "finish.gif", tamano=(32, 32), frames=1)
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "HH",
            "tipo": "Enemy",
            "descripcion": "Harry Hooligan",
            "color": [30, 30, 60],
            "imagen": str(hh_gif),
            "redimensionar": False,
            "colisionable": False,
        },
        "3": {
            "letra": "F",
            "tipo": "Finish",
            "descripcion": "finish",
            "color": [255, 255, 255],
            "imagen": str(finish_gif),
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][2] = 2
    matriz[0][4] = 3
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert juego.CLAVE_HH == "2"
    assert juego.CLAVE_FINISH == "3"
    assert partida.vidas > 0

    partida.hh.x = 4 * juego.TAM_BLOQUE
    partida.hh.y = 0.0
    partida._comprobar_colision_hh()

    assert partida.vidas == 0
    assert partida.juego_terminado is True
    assert partida.nivel_completado is False
    assert partida.puntuacion == 0


def test_hh_colision_ignora_pixeles_transparentes(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    hh_png = tmp_path / "harry_transparente.png"
    imagen = Image.new("RGBA", (32, 64), (0, 0, 0, 0))
    imagen.paste((30, 30, 60, 255), (0, 32, 32, 64))
    imagen.save(hh_png)
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "HH",
            "tipo": "Enemy",
            "descripcion": "Harry Hooligan",
            "color": [30, 30, 60],
            "imagen": str(hh_png),
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][2] = 2
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    partida.x = 64
    partida.y = -32
    partida.hh.x = 64.0
    partida.hh.y = 0.0
    partida._comprobar_colision_hh()
    assert partida.juego_terminado is False

    partida.y = 0
    partida._comprobar_colision_hh()
    assert partida.hh is None
    assert partida.bonus_hh_restante > 0
    assert partida.juego_terminado is False


def test_hh_teleport_y_bordes(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    hh_gif = _crear_gif(tmp_path / "harry.gif", tamano=(32, 64))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "HH",
            "tipo": "Enemy",
            "descripcion": "Harry Hooligan",
            "color": [30, 30, 60],
            "imagen": str(hh_gif),
            "redimensionar": False,
            "colisionable": False,
        },
        "3": {
            "letra": "T",
            "tipo": "Sprite",
            "descripcion": "Teleport",
            "color": [90, 0, 90],
            "imagen": "",
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(
        bloques,
        teleports=[
            {
                "salida": {"pantalla": "test", "fila": 0, "col": 4},
                "entrada": {"pantalla": "destino", "fila": 4, "col": 5},
                "cambiar_sentido": True,
            }
        ],
    )

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][2] = 2
    matriz[0][4] = 3
    vacia = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz, nombre="test")
    _escribir_nivel(
        niveles / "destino.json",
        vacia,
        nombre="destino",
        conexiones={"izquierda": "origen"},
    )

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    partida._actualizar_hh(0.8)
    assert partida.hh.pantalla == "destino"
    assert (partida.hh.x, partida.hh.y) == (160.0, 128.0)
    assert partida.hh.direccion == -1
    assert partida.hh_cooldown == juego.HH_TELEPORT_COOLDOWN

    partida._actualizar_hh(0.1)
    assert partida.hh.x == 160.0 - juego.VELOCIDAD_HH * 0.1


def test_teleport_colisiona_con_toda_la_imagen(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    hh_gif = _crear_gif(tmp_path / "harry.gif", tamano=(32, 64))
    teleport = tmp_path / "teleport.png"
    Image.new("RGBA", (64, 64), (0, 0, 0, 0)).save(teleport)
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "HH",
            "tipo": "Enemy",
            "descripcion": "Harry Hooligan",
            "color": [30, 30, 60],
            "imagen": str(hh_gif),
            "redimensionar": False,
            "colisionable": False,
        },
        "3": {
            "letra": "T",
            "tipo": "Sprite",
            "descripcion": "Teleport",
            "color": [90, 0, 90],
            "imagen": str(teleport),
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(
        bloques,
        teleports=[
            {
                "salida": {"pantalla": "test", "fila": 0, "col": 4},
                "entrada": {"pantalla": "destino", "fila": 4, "col": 5},
                "cambiar_sentido": False,
            }
        ],
    )

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][2] = 2
    matriz[0][4] = 3
    vacia = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz, nombre="test")
    _escribir_nivel(niveles / "destino.json", vacia, nombre="destino")

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert partida._teleport_rect_en("test", 0, 4) == pygame.Rect(128, 0, 64, 64)

    partida.hh.x = 170.0
    partida._actualizar_hh(0.0)
    assert partida.hh.pantalla == "destino"
    assert (partida.hh.x, partida.hh.y) == (160.0, 128.0)


def test_hh_usa_conexion_derecha(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    hh_gif = _crear_gif(tmp_path / "harry.gif", tamano=(32, 64))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "HH",
            "tipo": "Enemy",
            "descripcion": "Harry Hooligan",
            "color": [30, 30, 60],
            "imagen": str(hh_gif),
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(bloques)

    origen = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    origen[0][0] = 1
    origen[0][2] = 2
    vacia = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    niveles = tmp_path / "niveles_borde"
    niveles.mkdir()
    _escribir_nivel(
        niveles / "origen.json",
        origen,
        nombre="origen",
        conexiones={"derecha": "destino"},
    )
    _escribir_nivel(
        niveles / "destino.json",
        vacia,
        nombre="destino",
        conexiones={"izquierda": "origen"},
    )

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("origen")
    assert partida.hh.pantalla == "origen"
    partida.hh.x = juego.ANCHO - 32
    partida._actualizar_hh(0.1)
    assert partida.hh.pantalla == "destino"
    assert partida.hh.x == 0.0

    partida.hh.direccion = -1
    partida.hh.x = 0.0
    partida._actualizar_hh(0.1)
    assert partida.hh.pantalla == "origen"
    assert partida.hh.x == juego.ANCHO - 32


def test_tile_estatico_gif_animado_se_dibuja(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    escalera = _crear_gif(tmp_path / "stairs.gif", tamano=(32, 32))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "5": {
            "letra": "S",
            "color": [0, 255, 0],
            "imagen": str(escalera),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[5][5] = 5
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert "5" in partida.animaciones_bloques

    superficie = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    centro = (5 * juego.TAM_BLOQUE + 16, 5 * juego.TAM_BLOQUE + 16)
    partida.indices_animacion["5"] = 0
    partida._dibujar_tiles_animados(superficie, "main")
    color_0 = superficie.get_at(centro)
    superficie.fill((0, 0, 0, 0))
    partida.indices_animacion["5"] = 1
    partida._dibujar_tiles_animados(superficie, "main")
    color_1 = superficie.get_at(centro)

    assert color_0.a > 0
    assert color_1.a > 0
    assert color_0 != color_1


def test_recogibles_caen_y_se_recogen(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    floor = _crear_gif(tmp_path / "floor.gif", tamano=(32, 32), frames=1)
    suitcase = _crear_gif(tmp_path / "suitcase.gif", tamano=(32, 32), frames=1)
    bolsa = _crear_gif(tmp_path / "bag.gif", tamano=(32, 32), frames=1)
    bloques = {
        "0": {
            "letra": "P",
            "color": [0, 0, 0],
            "imagen": str(floor),
            "redimensionar": False,
            "colisionable": True,
        },
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "9": {
            "letra": "s",
            "color": [0, 0, 255],
            "imagen": str(suitcase),
            "redimensionar": False,
            "colisionable": True,
        },
        "A": {
            "letra": "G",
            "color": [255, 215, 0],
            "imagen": str(bolsa),
            "redimensionar": False,
            "colisionable": False,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][2] = 9
    matriz[0][3] = 10
    matriz[2] = [0] * COLS
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert partida.puntuacion == 0
    assert len(partida.recogibles) == 2
    assert partida.capas["main"][0][2] == VACIO
    assert partida.capas["main"][0][3] == VACIO

    for _ in range(120):
        partida._actualizar_recogibles(1 / 60)
    assert all(31 <= recogible.y <= 33 for recogible in partida.recogibles)

    sonidos = []
    monkeypatch.setattr(partida, "_reproducir_sonido", sonidos.append)
    recogible = partida.recogibles[0]
    partida.x = int(round(recogible.x))
    partida.y = int(round(recogible.y))
    partida._recoger()

    assert len(partida.recogibles) == 1
    assert sonidos == ["take"]
    assert partida.puntuacion == juego.PUNTOS_RECOGIBLE

    recogible = partida.recogibles[0]
    partida.x = int(round(recogible.x))
    partida.y = int(round(recogible.y))
    partida._recoger()

    assert partida.recogibles == []
    assert sonidos == ["take", "take"]
    assert partida.puntuacion == juego.PUNTOS_RECOGIBLE * 2


def test_radio_suena_loose_y_detiene_k(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    radio = _crear_gif(tmp_path / "radio.gif", tamano=(32, 32))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "B": {
            "letra": "R",
            "color": [15, 15, 20],
            "imagen": str(radio),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][1] = 11
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert len(partida.recogibles) == 1
    sonidos = []
    monkeypatch.setattr(partida, "_reproducir_sonido", sonidos.append)
    radio = partida.recogibles[0]
    partida.x = int(round(radio.x))
    partida.y = int(round(radio.y))
    partida._recoger()

    assert partida.recogibles == []
    assert sonidos == ["loose"]
    assert partida.tiempo_detenido == juego.TIEMPO_DETENIDO
    assert partida.puntuacion == 0
    assert partida.vidas == juego.VIDAS_INICIALES

    x, y = partida.x, partida.y
    partida._actualizar(0.5)
    assert partida.x == x
    assert partida.y > y
    assert partida.tiempo_detenido == 0.5
    assert partida.penalizacion_restante == pytest.approx(5.0)

    partida._actualizar(0.6)
    assert partida.tiempo_detenido == 0.0
    assert partida.penalizacion_restante == 0.0

    partida.vidas = 1
    partida._perder_vida()
    assert partida.vidas == 0
    assert partida.juego_terminado is True
    superficie = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    partida._dibujar_game_over(superficie)
    assert superficie.get_bounding_rect().width > 0


def test_pelota_desaparece_y_aturde(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    pelota = _crear_gif(tmp_path / "ball.gif", tamano=(32, 32), frames=1)
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "P",
            "color": [255, 0, 0],
            "imagen": str(pelota),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][1] = 2
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert len(partida.pelotas) == 1
    sonidos = []
    monkeypatch.setattr(partida, "_reproducir_sonido", sonidos.append)
    pelota = partida.pelotas[0]
    partida.x = int(round(pelota.x))
    partida.y = int(round(pelota.y))
    partida._recoger()

    assert partida.pelotas == []
    assert sonidos == ["loose"]
    assert partida.tiempo_detenido == juego.TIEMPO_DETENIDO


def test_k_se_agacha_y_se_levanta(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    k_down = _crear_gif(tmp_path / "k_down.gif", tamano=(16, 32), frames=1)
    floor = _crear_gif(tmp_path / "floor.gif", tamano=(32, 32), frames=1)
    bloques = {
        "0": {
            "letra": "P",
            "color": [0, 0, 0],
            "imagen": str(floor),
            "redimensionar": False,
            "colisionable": True,
        },
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[2] = [0] * COLS
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_down)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert partida.agachado is False
    assert partida.alto_jugador == 64
    assert partida.frames_agachado[0].get_size() == (32, 64)

    partida.teclas.add(pygame.K_DOWN)
    partida._actualizar(1 / 60)
    assert partida.agachado is True
    assert partida.alto_jugador == 32
    assert partida.mascara_jugador.get_size() == (32, 32)
    assert partida.y == 32

    x_agachado = partida.x
    partida.teclas.add(pygame.K_RIGHT)
    partida._actualizar(1 / 60)
    assert partida.x == x_agachado
    partida.teclas.discard(pygame.K_RIGHT)

    partida.teclas.discard(pygame.K_DOWN)
    partida._actualizar(1 / 60)
    assert partida.agachado is False
    assert partida.alto_jugador == 64
    assert partida.mascara_jugador.get_size() == (32, 64)
    assert partida.y == 0


def test_cronometro_regresivo_detiene_juego(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    assert partida.tiempo_restante == juego.TIEMPO_INICIAL
    assert partida.vidas == juego.VIDAS_INICIALES
    assert partida._x_cronometro() > 4
    assert len(partida.frames_numeros) == 10
    assert partida.frames_numeros[0].get_size() == (32, 16)
    frame_blanco = partida._frame_digito_hud(0, (255, 255, 255))
    assert frame_blanco is not None
    assert frame_blanco.get_at((8, 1))[:3] == (255, 255, 255)
    assert frame_blanco.get_at((0, 0))[3] == 0
    partida.puntuacion = 12345
    hud = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    partida._dibujar_vidas(hud)
    partida._dibujar_cronometro(hud)
    partida._dibujar_puntuacion(hud)
    assert hud.get_bounding_rect().bottom <= juego.ALTO
    assert not hud.get_bounding_rect().width == 0

    partida.frames_numeros = []
    partida.cache_digitos.clear()
    hud_sin_digitos = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    partida._dibujar_cronometro(hud_sin_digitos)
    partida._dibujar_puntuacion(hud_sin_digitos)
    assert hud_sin_digitos.get_bounding_rect().width == 0

    partida._actualizar(1.0)
    assert partida.tiempo_restante == juego.TIEMPO_INICIAL - 1.0

    vidas_antes = partida.vidas
    partida.tiempo_restante = 0.01
    partida._actualizar(0.02)
    assert partida.juego_terminado is False
    assert partida.vidas == vidas_antes - 1
    assert partida.tiempo_restante == juego.TIEMPO_INICIAL

    partida.vidas = 1
    partida.tiempo_restante = 0.01
    partida._actualizar(0.02)
    assert partida.vidas == 0
    assert partida.juego_terminado is True
    assert partida.tiempo_restante == 0.0

    x, y = partida.x, partida.y
    partida._actualizar(1.0)
    assert (partida.x, partida.y) == (x, y)


def test_record_persistente_y_hud_top(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")
    juego.RECORD_FILE.write_text(json.dumps({"puntuacion": 400}), encoding="utf-8")

    partida = juego.Juego("test")
    assert partida.record == 400
    assert partida.puntuacion == 0

    partida.puntuacion = 450
    partida._sumar_puntos(120)
    assert partida.puntuacion == 570
    assert partida.record == 570
    assert json.loads(juego.RECORD_FILE.read_text(encoding="utf-8")) == {"puntuacion": 570}

    recargada = juego.Juego("test")
    assert recargada.record == 570
    assert recargada.nivel == 1
    assert len(recargada.frames_alfabeto) == 26
    assert len(recargada.frames_simbolos) == 5
    assert [frame.get_size() for frame in recargada.frames_simbolos] == [(32, 16)] * 5
    letra_t = recargada._frame_letra_hud("T", (255, 255, 255))
    assert letra_t is not None
    assert letra_t.get_size() == recargada.frames_numeros[0].get_size()
    simbolo = recargada._frame_simbolo_hud("!", (255, 255, 255))
    assert simbolo is not None
    assert simbolo.get_size() == (32, 16)
    simbolo_media = recargada._frame_simbolo_hud("!", (255, 255, 255), 0.5)
    assert simbolo_media is not None
    assert simbolo_media.get_size() == (16, 8)
    assert recargada._frame_simbolo_hud("?", (255, 255, 255)) is not None

    letra_t_media = recargada._frame_letra_hud("T", (255, 255, 255), 0.5)
    assert letra_t_media is not None
    assert letra_t_media.get_size() == (16, 8)
    piezas_f1 = recargada._piezas_texto_alfabeto("F1", (255, 255, 255), 0.5)
    assert [ancho for _, ancho in piezas_f1] == [16, 16]
    piezas_simbolos = recargada._piezas_texto_alfabeto("!()/?", (255, 255, 255))
    assert all(ancho > 0 for _, ancho in piezas_simbolos)
    piezas_confirmacion = recargada._piezas_texto_alfabeto("ARE YOU SURE? (Y/N)", (255, 255, 255))
    assert all(ancho > 0 for _, ancho in piezas_confirmacion)
    pantalla_ayuda = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    recargada._dibujar_ayuda(pantalla_ayuda)

    hud_nivel = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    recargada._dibujar_nivel(hud_nivel)
    rect_nivel = hud_nivel.get_bounding_rect()
    assert rect_nivel.centerx == juego.ANCHO // 2
    assert rect_nivel.bottom <= juego.ALTO_FRANJA_HUD

    hud = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    recargada._dibujar_record(hud)
    rect = hud.get_bounding_rect()
    assert rect.width > 0
    assert rect.bottom <= juego.ALTO_FRANJA_HUD
    assert rect.right <= juego.ANCHO


def test_escape_pide_confirmacion_de_salida(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        }
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    partida._manejar_eventos()
    assert partida.confirmando_salida is True
    assert partida.corriendo is True

    tiempo = partida.tiempo_restante
    partida._actualizar(1.0)
    assert partida.tiempo_restante == tiempo

    velo = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    partida._dibujar_confirmacion_salida(velo)
    assert velo.get_bounding_rect().width > 0

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_n))
    partida._manejar_eventos()
    assert partida.confirmando_salida is False
    assert partida.corriendo is True

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    partida._manejar_eventos()
    assert partida.confirmando_salida is True
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_y))
    partida._manejar_eventos()
    assert partida.corriendo is False


def test_finish_termina_nivel_y_suma_tiempo(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    finish = _crear_gif(tmp_path / "finish.gif", tamano=(32, 32), frames=1)
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "E": {
            "letra": "F",
            "color": [255, 0, 0],
            "imagen": str(finish),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    matriz = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    matriz[0][0] = 1
    matriz[0][1] = 14
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(niveles / "test.json", matriz)

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("test")
    partida.tiempo_restante = 10.2
    partida.puntuacion = 0
    partida.x = 32
    partida.y = 0

    partida._recoger()

    assert partida.juego_terminado is True
    assert partida.nivel_completado is True
    assert partida.puntuacion == 11 * juego.PUNTOS_POR_SEGUNDO
    assert partida.tiempo_restante == 10.2
    assert partida.nivel == 2
    assert partida.nivel_completado_numero == 1

    mensaje = pygame.Surface((juego.ANCHO, juego.ALTO), pygame.SRCALPHA)
    partida._dibujar_nivel_completado(mensaje)
    rect_mensaje = mensaje.get_bounding_rect()
    assert rect_mensaje.width > 0
    assert abs(rect_mensaje.centerx - juego.ANCHO // 2) <= juego.TAM_BLOQUE // 4

    partida.juego_terminado = False
    partida.nivel = 99
    partida._terminar_nivel()
    assert partida.nivel == 99
    assert partida.nivel_completado_numero == 99


def test_estado_de_pantalla_persiste_al_volver(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    suitcase = _crear_gif(tmp_path / "suitcase.gif", tamano=(32, 32), frames=1)
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "9": {
            "letra": "s",
            "color": [0, 0, 255],
            "imagen": str(suitcase),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    origen = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    origen[0][0] = 1
    origen[0][1] = 9
    destino = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(
        niveles / "origen.json",
        origen,
        nombre="origen",
        conexiones={"derecha": "destino"},
    )
    _escribir_nivel(
        niveles / "destino.json",
        destino,
        nombre="destino",
        conexiones={"izquierda": "origen"},
    )

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("origen")
    assert set(partida.estados_pantalla) == {"origen", "destino"}
    recogible = partida.recogibles[0]
    partida.x = int(round(recogible.x))
    partida.y = int(round(recogible.y))
    partida._recoger()
    assert partida.recogibles == []
    assert partida.puntuacion == juego.PUNTOS_RECOGIBLE

    partida.x = juego.ANCHO
    assert partida._intentar_cambio_pantalla() is True
    assert partida.nombre_nivel == "destino"

    partida.x = -partida.ancho_jugador
    assert partida._intentar_cambio_pantalla() is True
    assert partida.nombre_nivel == "origen"
    assert partida.recogibles == []
    assert partida.puntuacion == juego.PUNTOS_RECOGIBLE


def test_objetos_dinamicos_reinician_al_entrar(pygame_display, monkeypatch, tmp_path):
    k_gif = _crear_gif(tmp_path / "k.gif", tamano=(32, 64))
    ball = _crear_gif(tmp_path / "ball.gif", tamano=(32, 32), frames=1)
    biplane = _crear_gif(tmp_path / "biplane.gif", tamano=(32, 32))
    bloques = {
        "1": {
            "letra": "K",
            "tipo": "Player One",
            "color": [255, 0, 0],
            "imagen": str(k_gif),
            "redimensionar": False,
            "colisionable": True,
        },
        "2": {
            "letra": "P",
            "color": [255, 0, 0],
            "imagen": str(ball),
            "redimensionar": False,
            "colisionable": True,
        },
        "8": {
            "letra": "B",
            "color": [0, 255, 0],
            "imagen": str(biplane),
            "redimensionar": False,
            "colisionable": True,
        },
    }
    _escribir_proyecto(bloques)

    origen = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    origen[0][0] = 1
    origen[0][2] = 2
    origen[1][2] = 8
    destino = [[VACIO for _ in range(COLS)] for _ in range(FILAS)]
    niveles = tmp_path / "niveles"
    niveles.mkdir()
    _escribir_nivel(
        niveles / "origen.json",
        origen,
        nombre="origen",
        conexiones={"derecha": "destino"},
    )
    _escribir_nivel(
        niveles / "destino.json",
        destino,
        nombre="destino",
        conexiones={"izquierda": "origen"},
    )

    monkeypatch.setattr(juego, "NIVELES_DIR", niveles)
    monkeypatch.setattr(juego, "SPRITE_REPOSO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_CARRERA", k_gif)
    monkeypatch.setattr(juego, "SPRITE_SALTO", k_gif)
    monkeypatch.setattr(juego, "SPRITE_AGACHADO", k_gif)
    monkeypatch.setattr(juego, "SONIDOS_DIR", tmp_path / "sounds")

    partida = juego.Juego("origen")
    pelota = partida.pelotas[0]
    movil = partida.bloques_moviles[0]
    pelota_inicial = (pelota.x, pelota.y)
    movil_inicial = movil.x

    partida._actualizar_pelotas(0.5)
    partida._actualizar_bloques_moviles(0.5)
    assert (pelota.x, pelota.y) != pelota_inicial
    assert movil.x != movil_inicial

    partida.x = juego.ANCHO
    assert partida._intentar_cambio_pantalla() is True
    partida.x = -partida.ancho_jugador
    assert partida._intentar_cambio_pantalla() is True

    assert (partida.pelotas[0].x, partida.pelotas[0].y) == pelota_inicial
    assert partida.bloques_moviles[0].x == movil_inicial
