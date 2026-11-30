from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import pygame
from PIL import Image, ImageSequence

BASE_DIR = Path(__file__).resolve().parent
BLOQUES_FILE = BASE_DIR / "bloques.json"
NIVELES_DIR = BASE_DIR / "niveles"
LOGO_FILE = BASE_DIR / "icon.png"
SONIDOS_DIR = BASE_DIR / "assets" / "sounds"
EXTENSIONES_SONIDO = {".wav", ".ogg", ".mp3"}
SPRITE_CARRERA = BASE_DIR / "assets" / "sprites" / "k_run.gif"
SPRITE_REPOSO = BASE_DIR / "assets" / "sprites" / "k_rest.gif"
SPRITE_SALTO = BASE_DIR / "assets" / "sprites" / "k_jump.gif"
ESCALA_DURACION_REPOSO = 2.0

COLS = 20
FILAS = 15
TAM_BLOQUE = 32
VACIO = -1
ANCHO = COLS * TAM_BLOQUE
ALTO = FILAS * TAM_BLOQUE

CLAVES_BLOQUE = [format(numero, "X") for numero in range(16)]
VALOR_PELOTA = 2
CLAVE_PELOTA = CLAVES_BLOQUE[VALOR_PELOTA]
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
EXTENSIONES_IMAGEN = {".png", ".gif", ".jpeg", ".jpg"}
NIVEL_INICIAL = "nivel1"

COLOR_FONDO_INICIAL = (50, 205, 50)
COLOR_BORDE = (38, 38, 48)
COLOR_BARRAS = (0, 0, 0)

VELOCIDAD = 200.0
GRAVEDAD = 1200.0
ALTURA_SALTO = 40.0
VELOCIDAD_SALTO = math.sqrt(2.0 * GRAVEDAD * ALTURA_SALTO)
VELOCIDAD_LATERAL_PELOTA = -100.0
SILENCIO_ENTRE_PASOS = 0.020
DT_MAXIMO = 0.05
FPS = 60
TAMANO_INICIAL = (960, 720)


def _a_bool(valor) -> bool:
    if isinstance(valor, str):
        return valor.strip().lower() in {"true", "1", "si", "sí", "yes"}
    return bool(valor)


def _color_contraste(color: tuple[int, int, int]) -> tuple[int, int, int]:
    return (25, 25, 30) if sum(color) > 420 else (245, 245, 245)


def _normalizar_bloque(clave: str, datos, indice: int) -> dict:
    if not isinstance(datos, dict):
        datos = {}
    letra = str(datos.get("letra", clave))[:1] or clave
    color = datos.get("color", PALETA_RETRO[indice])
    if not isinstance(color, (list, tuple)) or len(color) < 3:
        color = PALETA_RETRO[indice]
    try:
        color = tuple(max(0, min(255, int(canal))) for canal in list(color)[:3])
    except (TypeError, ValueError):
        color = PALETA_RETRO[indice]
    imagen = datos.get("imagen", "")
    if not isinstance(imagen, str):
        imagen = ""
    return {
        "letra": letra,
        "color": color,
        "colisionable": _a_bool(datos.get("colisionable", False)),
        "imagen": imagen,
        "redimensionar": _a_bool(datos.get("redimensionar", False)),
    }


def cargar_bloques() -> dict[str, dict]:
    try:
        with open(BLOQUES_FILE, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (FileNotFoundError, json.JSONDecodeError):
        datos = {}
    if not isinstance(datos, dict):
        datos = {}
    return {
        clave: _normalizar_bloque(clave, datos.get(clave, {}), indice)
        for indice, clave in enumerate(CLAVES_BLOQUE)
    }


def _matriz_vacia() -> list[list[int]]:
    return [[VACIO for _ in range(COLS)] for _ in range(FILAS)]


def _matriz_valida(matriz) -> bool:
    if not isinstance(matriz, list) or len(matriz) != FILAS:
        return False
    for fila in matriz:
        if not isinstance(fila, list) or len(fila) != COLS:
            return False
        for valor in fila:
            if not isinstance(valor, int) or not (VACIO <= valor < len(CLAVES_BLOQUE)):
                return False
    return True


def _normalizar_color_fondo(valor) -> tuple[int, int, int]:
    if not isinstance(valor, (list, tuple)) or len(valor) < 3:
        return COLOR_FONDO_INICIAL
    try:
        return tuple(max(0, min(255, int(canal))) for canal in list(valor)[:3])
    except (TypeError, ValueError):
        return COLOR_FONDO_INICIAL


def _nivel_vacio() -> dict:
    return {"matriz": _matriz_vacia(), "fondo": COLOR_FONDO_INICIAL}


def cargar_nivel(nombre: str) -> dict:
    if not nombre or nombre != nombre.strip() or nombre.startswith("."):
        return _nivel_vacio()
    if set(nombre) & {"/", "\\"}:
        return _nivel_vacio()
    ruta = NIVELES_DIR / f"{nombre}.json"
    try:
        with open(ruta, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (FileNotFoundError, json.JSONDecodeError):
        return _nivel_vacio()
    matriz = datos.get("matriz") if isinstance(datos, dict) else None
    if not _matriz_valida(matriz):
        return _nivel_vacio()
    fondo = _normalizar_color_fondo(datos.get("fondo"))
    return {"matriz": [fila[:] for fila in matriz], "fondo": fondo}


def _ruta_imagen(valor: str) -> Path | None:
    if not valor:
        return None
    ruta = Path(valor)
    if not ruta.is_absolute():
        ruta = BASE_DIR / ruta
    if ruta.suffix.lower() not in EXTENSIONES_IMAGEN:
        return None
    return ruta if ruta.is_file() else None


def _cargar_frames_gif(ruta: Path) -> tuple[list[pygame.Surface], list[float]]:
    if not ruta.is_file():
        return [], []
    try:
        with Image.open(ruta) as imagen:
            frames = []
            duraciones = []
            for frame in ImageSequence.Iterator(imagen):
                rgba = frame.convert("RGBA")
                superficie = pygame.image.fromstring(
                    rgba.tobytes(), rgba.size, "RGBA"
                ).convert_alpha()
                if superficie.get_size() != (TAM_BLOQUE, TAM_BLOQUE):
                    superficie = pygame.transform.smoothscale(superficie, (TAM_BLOQUE, TAM_BLOQUE))
                frames.append(superficie)
                duracion = frame.info.get("duration", 100)
                duraciones.append(max(0.01, float(duracion) / 1000.0))
            return frames, duraciones
    except (OSError, ValueError, pygame.error):
        return [], []


def calcular_destino(ancho_ventana: int, alto_ventana: int) -> tuple[int, int, int, int]:
    ancho_ventana = max(1, ancho_ventana)
    alto_ventana = max(1, alto_ventana)
    escala = min(ancho_ventana / ANCHO, alto_ventana / ALTO)
    ancho_destino = max(1, int(round(ANCHO * escala)))
    alto_destino = max(1, int(round(ALTO * escala)))
    x = (ancho_ventana - ancho_destino) // 2
    y = (alto_ventana - alto_destino) // 2
    return x, y, ancho_destino, alto_destino


@dataclass
class Pelota:
    x: float
    base_y: float
    y: float
    vy: float
    vx: float


class Juego:
    def __init__(self, nombre_nivel: str = NIVEL_INICIAL) -> None:
        self.nombre_nivel = nombre_nivel
        self.bloques = cargar_bloques()
        nivel = cargar_nivel(nombre_nivel)
        self.matriz = nivel["matriz"]
        self.color_fondo = nivel["fondo"]
        self.clave_jugador = ""
        self.x = 0
        self.y = 0
        self._buscar_jugador()
        if not self.clave_jugador:
            raise SystemExit(f'El nivel "{nombre_nivel}" no contiene ningún bloque con letra K.')
        self.pelotas: list[Pelota] = []
        for fila in range(FILAS):
            for col in range(COLS):
                if self.matriz[fila][col] == VALOR_PELOTA:
                    self.pelotas.append(
                        Pelota(
                            x=float(col * TAM_BLOQUE),
                            base_y=float(fila * TAM_BLOQUE),
                            y=float(fila * TAM_BLOQUE),
                            vy=-VELOCIDAD_SALTO,
                            vx=VELOCIDAD_LATERAL_PELOTA,
                        )
                    )
                    self.matriz[fila][col] = VACIO
        self.velocidad_y = 0.0
        self.acumulado_x = 0.0
        self.acumulado_y = 0.0
        self.invertido_horizontal = False
        self.teclas: set[int] = set()
        self.fuente = pygame.font.SysFont("monospace", 18, bold=True)
        self.sonidos = self._cargar_sonidos()
        sonido_paso = self.sonidos.get("step")
        duracion_paso = sonido_paso.get_length() if sonido_paso is not None else 0.0
        self.intervalo_paso = duracion_paso + SILENCIO_ENTRE_PASOS
        self.tiempo_paso = self.intervalo_paso
        self.cache_imagenes: dict[str, pygame.Surface | None] = {}
        self.superficies_bloques = self._preparar_bloques()
        self.superficie_pelota, self.offset_pelota = self.superficies_bloques.get(
            CLAVE_PELOTA, (None, (0, 0))
        )
        self.superficie_jugador, self.offset_jugador = self.superficies_bloques.get(
            self.clave_jugador, (None, (0, 0))
        )
        self.superficie_jugador_espejo = (
            pygame.transform.flip(self.superficie_jugador, True, False)
            if self.superficie_jugador is not None
            else None
        )
        self.frames_carrera, self.duraciones_carrera = _cargar_frames_gif(SPRITE_CARRERA)
        self.frames_carrera_espejo = [
            pygame.transform.flip(frame, True, False) for frame in self.frames_carrera
        ]
        self.indice_frame_carrera = 0
        self.tiempo_frame_carrera = 0.0
        self.frames_reposo, self.duraciones_reposo = _cargar_frames_gif(SPRITE_REPOSO)
        self.duraciones_reposo = [
            duracion * ESCALA_DURACION_REPOSO for duracion in self.duraciones_reposo
        ]
        self.frames_reposo_espejo = [
            pygame.transform.flip(frame, True, False) for frame in self.frames_reposo
        ]
        self.indice_frame_reposo = 0
        self.tiempo_frame_reposo = 0.0
        self.frames_salto, self.duraciones_salto = _cargar_frames_gif(SPRITE_SALTO)
        self.frames_salto_espejo = [
            pygame.transform.flip(frame, True, False) for frame in self.frames_salto
        ]
        self.indice_frame_salto = 0
        self.tiempo_frame_salto = 0.0
        self.en_aire = False
        self.caminando = False
        self.fondo = self._renderizar_fondo()
        self.superficie_juego = pygame.Surface((ANCHO, ALTO)).convert()
        self.superficie_escalada: pygame.Surface | None = None
        self.reloj = pygame.time.Clock()
        self.corriendo = True
        pygame.display.set_caption(
            f"Keystone Kappers - {nombre_nivel} - ←/→: mover · Espacio: saltar"
        )

    def _buscar_jugador(self) -> None:
        for fila in range(FILAS):
            for col in range(COLS):
                valor = self.matriz[fila][col]
                if valor == VACIO:
                    continue
                clave = CLAVES_BLOQUE[valor]
                bloque = self.bloques[clave]
                if str(bloque["letra"]).upper() == "K":
                    self.clave_jugador = clave
                    self.matriz[fila][col] = VACIO
                    self.x = col * TAM_BLOQUE
                    self.y = fila * TAM_BLOQUE
                    return

    def _cargar_imagen(self, ruta: Path) -> pygame.Surface | None:
        clave = str(ruta)
        if clave in self.cache_imagenes:
            return self.cache_imagenes[clave]
        try:
            imagen = pygame.image.load(clave).convert_alpha()
        except (pygame.error, OSError):
            imagen = None
        self.cache_imagenes[clave] = imagen
        return imagen

    def _cargar_sonidos(self) -> dict[str, pygame.mixer.Sound]:
        sonidos = {}
        if not pygame.mixer.get_init() or not SONIDOS_DIR.is_dir():
            return sonidos
        for ruta in sorted(SONIDOS_DIR.iterdir()):
            if not ruta.is_file() or ruta.suffix.lower() not in EXTENSIONES_SONIDO:
                continue
            try:
                sonidos[ruta.stem.lower()] = pygame.mixer.Sound(str(ruta))
            except pygame.error:
                continue
        return sonidos

    def _preparar_imagen(self, bloque: dict) -> tuple[pygame.Surface | None, tuple[int, int]]:
        ruta = _ruta_imagen(bloque["imagen"])
        if ruta is None:
            return None, (0, 0)
        imagen = self._cargar_imagen(ruta)
        if imagen is None:
            return None, (0, 0)
        ancho, alto = imagen.get_size()
        if ancho <= 0 or alto <= 0:
            return None, (0, 0)
        if bloque["redimensionar"]:
            return pygame.transform.smoothscale(imagen, (TAM_BLOQUE, TAM_BLOQUE)), (0, 0)
        if ancho > TAM_BLOQUE or alto > TAM_BLOQUE:
            return imagen, (0, 0)
        escala = min(TAM_BLOQUE / ancho, TAM_BLOQUE / alto)
        nuevo_ancho = max(1, int(ancho * escala))
        nuevo_alto = max(1, int(alto * escala))
        escalada = pygame.transform.smoothscale(imagen, (nuevo_ancho, nuevo_alto))
        offset = ((TAM_BLOQUE - nuevo_ancho) // 2, (TAM_BLOQUE - nuevo_alto) // 2)
        return escalada, offset

    def _preparar_bloques(self) -> dict[str, tuple[pygame.Surface, tuple[int, int]]]:
        preparadas = {}
        for clave, bloque in self.bloques.items():
            imagen, offset = self._preparar_imagen(bloque)
            if imagen is not None:
                preparadas[clave] = (imagen, offset)
        return preparadas

    def _renderizar_fondo(self) -> pygame.Surface:
        fondo = pygame.Surface((ANCHO, ALTO)).convert()
        fondo.fill(self.color_fondo)
        imagenes = []
        for fila in range(FILAS):
            for col in range(COLS):
                valor = self.matriz[fila][col]
                rect = pygame.Rect(col * TAM_BLOQUE, fila * TAM_BLOQUE, TAM_BLOQUE, TAM_BLOQUE)
                if valor == VACIO:
                    continue
                clave = CLAVES_BLOQUE[valor]
                bloque = self.bloques[clave]
                preparada = self.superficies_bloques.get(clave)
                if preparada is not None:
                    imagen, offset = preparada
                    imagenes.append((imagen, rect.x + offset[0], rect.y + offset[1]))
                    continue
                color = bloque["color"]
                pygame.draw.rect(fondo, color, rect)
                texto = self.fuente.render(str(bloque["letra"])[:1], True, _color_contraste(color))
                fondo.blit(texto, texto.get_rect(center=rect.center))
        for imagen, x, y in imagenes:
            fondo.blit(imagen, (x, y))
        return fondo

    def _bloque_solido(self, fila: int, col: int) -> bool:
        if not (0 <= fila < FILAS and 0 <= col < COLS):
            return True
        valor = self.matriz[fila][col]
        if valor == VACIO:
            return False
        bloque = self.bloques[CLAVES_BLOQUE[valor]]
        return bool(bloque["colisionable"])

    def _colision(self, x: int, y: int) -> bool:
        col_ini = x // TAM_BLOQUE
        col_fin = (x + TAM_BLOQUE - 1) // TAM_BLOQUE
        fila_ini = y // TAM_BLOQUE
        fila_fin = (y + TAM_BLOQUE - 1) // TAM_BLOQUE
        for fila in range(fila_ini, fila_fin + 1):
            for col in range(col_ini, col_fin + 1):
                if self._bloque_solido(fila, col):
                    return True
        return False

    def _mover_pixeles(self, dx: int, dy: int) -> tuple[int, int]:
        hechos_x = 0
        if dx:
            paso = 1 if dx > 0 else -1
            for _ in range(abs(dx)):
                if self._colision(self.x + paso, self.y):
                    break
                self.x += paso
                hechos_x += paso
        hechos_y = 0
        if dy:
            paso = 1 if dy > 0 else -1
            for _ in range(abs(dy)):
                if self._colision(self.x, self.y + paso):
                    break
                self.y += paso
                hechos_y += paso
        return hechos_x, hechos_y

    @staticmethod
    def _avanzar_frames(
        frames: list[pygame.Surface],
        duraciones: list[float],
        indice: int,
        tiempo: float,
        dt: float,
    ) -> tuple[int, float]:
        if not frames:
            return 0, 0.0
        tiempo += dt
        while True:
            duracion = duraciones[indice]
            if tiempo < duracion:
                break
            tiempo -= duracion
            indice = (indice + 1) % len(frames)
        return indice, tiempo

    def _reproducir_sonido(self, nombre: str) -> None:
        sonido = self.sonidos.get(nombre)
        if sonido is not None:
            sonido.play()

    def _iniciar_salto(self) -> None:
        if self.velocidad_y < 0 or not self._colision(self.x, self.y + 1):
            return
        self.velocidad_y = -VELOCIDAD_SALTO
        self.acumulado_y = 0.0
        self._reproducir_sonido("jump")

    def _actualizar_pelotas(self, dt: float) -> None:
        for pelota in self.pelotas:
            pelota.x += pelota.vx * dt
            if pelota.x + TAM_BLOQUE <= 0:
                pelota.x += ANCHO
            elif pelota.x >= ANCHO:
                pelota.x -= ANCHO
            pelota.vy += GRAVEDAD * dt
            pelota.y += pelota.vy * dt
            if pelota.y >= pelota.base_y:
                pelota.y = pelota.base_y
                pelota.vy = -VELOCIDAD_SALTO

    def _actualizar(self, dt: float) -> None:
        self._actualizar_pelotas(dt)
        vx = 0.0
        if pygame.K_LEFT in self.teclas:
            vx -= 1.0
        if pygame.K_RIGHT in self.teclas:
            vx += 1.0
        if vx < 0:
            self.invertido_horizontal = True
        elif vx > 0:
            self.invertido_horizontal = False
        if vx:
            self.acumulado_x += vx * VELOCIDAD * dt
        else:
            self.acumulado_x = 0.0

        self.velocidad_y += GRAVEDAD * dt
        if pygame.K_DOWN in self.teclas and self.velocidad_y > 0:
            self.velocidad_y += GRAVEDAD * dt
        self.acumulado_y += self.velocidad_y * dt

        pasos_x = int(self.acumulado_x)
        self.acumulado_x -= pasos_x
        pasos_y = int(self.acumulado_y)
        self.acumulado_y -= pasos_y

        hechos_x = 0
        if pasos_x or pasos_y:
            hechos_x, hechos_y = self._mover_pixeles(pasos_x, pasos_y)
            if hechos_x != pasos_x:
                self.acumulado_x = 0.0
            if hechos_y != pasos_y:
                self.acumulado_y = 0.0
                self.velocidad_y = 0.0

        en_suelo = self.velocidad_y >= 0 and self._colision(self.x, self.y + 1)
        self.en_aire = not en_suelo
        self.caminando = bool(vx) and en_suelo
        if self.en_aire:
            self.indice_frame_salto, self.tiempo_frame_salto = self._avanzar_frames(
                self.frames_salto,
                self.duraciones_salto,
                self.indice_frame_salto,
                self.tiempo_frame_salto,
                dt,
            )
            self.indice_frame_carrera = 0
            self.tiempo_frame_carrera = 0.0
            self.indice_frame_reposo = 0
            self.tiempo_frame_reposo = 0.0
        elif self.caminando:
            self.indice_frame_carrera, self.tiempo_frame_carrera = self._avanzar_frames(
                self.frames_carrera,
                self.duraciones_carrera,
                self.indice_frame_carrera,
                self.tiempo_frame_carrera,
                dt,
            )
            self.indice_frame_reposo = 0
            self.tiempo_frame_reposo = 0.0
            self.indice_frame_salto = 0
            self.tiempo_frame_salto = 0.0
        else:
            self.indice_frame_carrera = 0
            self.tiempo_frame_carrera = 0.0
            self.indice_frame_reposo, self.tiempo_frame_reposo = self._avanzar_frames(
                self.frames_reposo,
                self.duraciones_reposo,
                self.indice_frame_reposo,
                self.tiempo_frame_reposo,
                dt,
            )
            self.indice_frame_salto = 0
            self.tiempo_frame_salto = 0.0
        if bool(hechos_x) and en_suelo:
            self.tiempo_paso += dt
            if self.tiempo_paso >= self.intervalo_paso:
                self.tiempo_paso -= self.intervalo_paso
                self._reproducir_sonido("step")
        else:
            self.tiempo_paso = self.intervalo_paso

    def _manejar_eventos(self) -> None:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.corriendo = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    self.corriendo = False
                elif evento.key == pygame.K_LEFT:
                    self.teclas.add(pygame.K_LEFT)
                    self.invertido_horizontal = True
                elif evento.key == pygame.K_RIGHT:
                    self.teclas.add(pygame.K_RIGHT)
                    self.invertido_horizontal = False
                elif evento.key == pygame.K_DOWN:
                    self.teclas.add(pygame.K_DOWN)
                elif evento.key == pygame.K_SPACE:
                    self._iniciar_salto()
            elif evento.type == pygame.KEYUP:
                self.teclas.discard(evento.key)
            elif evento.type == pygame.WINDOWFOCUSLOST:
                self.teclas.clear()

    def _dibujar_pelotas(self, superficie: pygame.Surface) -> None:
        for pelota in self.pelotas:
            x = int(round(pelota.x))
            y = int(round(pelota.y))
            if self.superficie_pelota is not None:
                offset_x, offset_y = self.offset_pelota
                superficie.blit(self.superficie_pelota, (x + offset_x, y + offset_y))
                continue
            bloque = self.bloques[CLAVE_PELOTA]
            rect = pygame.Rect(x, y, TAM_BLOQUE, TAM_BLOQUE)
            pygame.draw.rect(superficie, bloque["color"], rect)
            texto = self.fuente.render(
                str(bloque["letra"])[:1], True, _color_contraste(bloque["color"])
            )
            superficie.blit(texto, texto.get_rect(center=rect.center))

    def _dibujar_jugador(self, superficie: pygame.Surface) -> None:
        if self.en_aire and self.frames_salto:
            frames = self.frames_salto_espejo if self.invertido_horizontal else self.frames_salto
            superficie.blit(frames[self.indice_frame_salto], (self.x, self.y))
            return
        if self.caminando and self.frames_carrera:
            frames = (
                self.frames_carrera_espejo if self.invertido_horizontal else self.frames_carrera
            )
            superficie.blit(frames[self.indice_frame_carrera], (self.x, self.y))
            return
        if self.frames_reposo:
            frames = self.frames_reposo_espejo if self.invertido_horizontal else self.frames_reposo
            superficie.blit(frames[self.indice_frame_reposo], (self.x, self.y))
            return
        if self.superficie_jugador is not None:
            imagen = (
                self.superficie_jugador_espejo
                if self.invertido_horizontal
                else self.superficie_jugador
            )
            offset_x, offset_y = self.offset_jugador
            superficie.blit(imagen, (self.x + offset_x, self.y + offset_y))
            return
        bloque = self.bloques[self.clave_jugador]
        rect = pygame.Rect(self.x, self.y, TAM_BLOQUE, TAM_BLOQUE)
        pygame.draw.rect(superficie, bloque["color"], rect)
        texto = self.fuente.render(
            str(bloque["letra"])[:1], True, _color_contraste(bloque["color"])
        )
        superficie.blit(texto, texto.get_rect(center=rect.center))
        pygame.draw.rect(superficie, COLOR_BORDE, rect, 1)

    def _dibujar(self) -> None:
        self.superficie_juego.blit(self.fondo, (0, 0))
        self._dibujar_pelotas(self.superficie_juego)
        self._dibujar_jugador(self.superficie_juego)

        pantalla = pygame.display.get_surface()
        if pantalla is None:
            return
        ancho_ventana, alto_ventana = pantalla.get_size()
        x, y, ancho_destino, alto_destino = calcular_destino(ancho_ventana, alto_ventana)
        pantalla.fill(COLOR_BARRAS)
        if (ancho_destino, alto_destino) == (ANCHO, ALTO):
            imagen = self.superficie_juego
        else:
            if self.superficie_escalada is None or self.superficie_escalada.get_size() != (
                ancho_destino,
                alto_destino,
            ):
                self.superficie_escalada = pygame.Surface((ancho_destino, alto_destino)).convert()
            pygame.transform.scale(
                self.superficie_juego,
                (ancho_destino, alto_destino),
                self.superficie_escalada,
            )
            imagen = self.superficie_escalada
        pantalla.blit(imagen, (x, y))
        pygame.display.flip()

    def ejecutar(self) -> None:
        while self.corriendo:
            dt = min(self.reloj.tick(FPS) / 1000.0, DT_MAXIMO)
            self._manejar_eventos()
            if not self.corriendo:
                break
            self._actualizar(dt)
            self._dibujar()


def main() -> int:
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    pygame.display.set_caption("Keystone Kappers")
    if LOGO_FILE.is_file():
        try:
            pygame.display.set_icon(pygame.image.load(str(LOGO_FILE)))
        except pygame.error:
            pass
    pygame.display.set_mode(TAMANO_INICIAL, pygame.RESIZABLE)
    nombre = sys.argv[1] if len(sys.argv) > 1 else NIVEL_INICIAL
    try:
        Juego(nombre).ejecutar()
    finally:
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
