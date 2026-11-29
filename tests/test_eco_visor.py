"""El visor del núcleo nuevo y la foto de la que parte ("El visor (fase 1)", spec ECOSISTEMA_SOLO; QA ECO-08).

Con SDL_VIDEODRIVER=dummy: no abre ninguna ventana. Los sprites de v1 se cargan con rutas relativas a la raíz del
repo, así que los tests que dibujan corren desde ahí. La corrida corta usa una semilla que no está en results/, así
el visor no encuentra una línea base que no sea la del test.
"""
import os
import shutil
import threading
from pathlib import Path

import numpy as np
import pygame
import pytest

import ecosistema
from src.eco.corrida import correr, guardar_foto, leer_foto
from src.eco.mundo import Mundo
from src.eco.parametros import ParametrosEco
from src.eco.vision import T_MANZANA, T_PARED
from src.eco import visor as visor_mod
from src.eco.visor import NADA, Visor, leer_curvas, rayos_de
from src.ui import fuentes
from src.ui.stats import FONDO

RAIZ = Path(__file__).resolve().parent.parent
SEMILLA = 424242  # no está en results/
# Una corrida corta: filas y fotos cada 500 ticks, numeradas cada 1.000, y un examen chico
P_CORTA = ParametrosEco()._replace(examen_cada=500, foto_cada=1000, examen_cerebros=4, examen_ticks=100)


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    """La carpeta de una corrida de 2.000 ticks: corrida.csv con 5 exámenes y las fotos de los ticks 0, 1.000 y
    2.000, y foto_ultima.npz."""
    carpeta = tmp_path_factory.mktemp("eco") / "corrida"
    correr(SEMILLA, ticks=2000, salida=str(carpeta), p=P_CORTA, eco=lambda _texto: None)
    return carpeta


@pytest.fixture
def pantalla(monkeypatch):
    """Una pantalla de mentira de 1.200×800, desde la raíz del repo (los sprites)."""
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.chdir(RAIZ)
    fuentes.olvidar()
    pygame.init()
    superficie = pygame.display.set_mode((1200, 800))
    yield superficie
    pygame.quit()
    fuentes.olvidar()


def _visor(ruta, reloj=lambda: 0.0, semilla=3):
    eco = []
    return Visor(str(ruta), P_CORTA, semilla=semilla, reloj=reloj, eco=eco.append), eco


def _tecla(key, unicode=""):
    return pygame.event.Event(pygame.KEYDOWN, key=key, unicode=unicode)


def _archivos(carpeta):
    """Cada archivo de la carpeta, con su contenido."""
    return {nombre: (carpeta / nombre).read_bytes() for nombre in sorted(os.listdir(carpeta))}


# --- La foto ---

def test_un_mundo_desde_la_foto_es_el_de_la_foto(tmp_path):
    """Cada agente vuelve a su número, con todo su estado: lo que ve es lo mismo que en el mundo original."""
    mundo = Mundo(P_CORTA, semilla=5)
    for _ in range(1500):  # con muertes y nacimientos: los números de los vivos ya no son 0 a n−1
        mundo.paso()
    vivos = np.flatnonzero(mundo.vivo)
    assert vivos[-1] >= vivos.size
    ruta = str(tmp_path / "foto.npz")
    guardar_foto(mundo, ruta, "evolucion")
    copia = Mundo.desde_foto(leer_foto(ruta), semilla=99, p=P_CORTA)
    assert copia.tick == mundo.tick and copia.herencia
    assert copia.n_vivos == mundo.n_vivos and copia.n_manzanas == mundo.n_manzanas
    assert np.array_equal(copia.vivo, mundo.vivo)
    for campo in ("x", "y", "rumbo", "energia", "edad", "hacha", "choco", "ultimo_golpe", "pesos"):
        assert np.array_equal(getattr(copia, campo)[vivos], getattr(mundo, campo)[vivos]), campo
    for campo in ("arbol_x", "arbol_y", "arbol_en_pie", "arbol_golpes", "arbol_cortado", "hacha_x", "hacha_y"):
        assert np.array_equal(getattr(copia, campo), getattr(mundo, campo)), campo
    n = mundo.n_manzanas
    assert np.array_equal(copia.man_x[:n], mundo.man_x[:n]) and np.array_equal(copia.man_y[:n], mundo.man_y[:n])
    mundo.ver()
    copia.ver()
    assert np.array_equal(copia.entradas[vivos], mundo.entradas[vivos])
    for _ in range(200):  # y sigue andando con las reglas del mundo
        copia.paso()
    assert copia.tick == mundo.tick + 200 and copia.n_vivos >= P_CORTA.poblacion_min


def test_la_foto_de_una_corrida_sin_herencia_sigue_sin_herencia(tmp_path):
    mundo = Mundo(P_CORTA, semilla=5, herencia=False)
    ruta = str(tmp_path / "foto.npz")
    guardar_foto(mundo, ruta, "evolucion")
    assert not Mundo.desde_foto(leer_foto(ruta), semilla=1, p=P_CORTA).herencia


def test_leer_foto_no_deja_la_foto_abierta(tmp_path):
    """En Windows, un archivo abierto no se puede reemplazar: la corrida tiene que poder pisar la foto que el
    visor acaba de leer."""
    mundo = Mundo(P_CORTA, semilla=5)
    ruta = str(tmp_path / "foto_ultima.npz")
    guardar_foto(mundo, ruta, "evolucion")
    foto = leer_foto(ruta)
    otra = str(tmp_path / "otra.npz")
    guardar_foto(mundo, otra, "evolucion")
    os.replace(otra, ruta)
    assert int(foto["tick"]) == 0


def test_guardar_foto_espera_si_alguien_la_tiene_abierta(tmp_path):
    """Si el visor está leyendo la foto justo cuando la corrida la reemplaza, la corrida reintenta en lugar de
    caerse (en Windows; en otro sistema, el reemplazo anda de una)."""
    mundo = Mundo(P_CORTA, semilla=5)
    ruta = str(tmp_path / "foto_ultima.npz")
    guardar_foto(mundo, ruta, "evolucion")
    abierta = open(ruta, "rb")  # la cierra el hilo, a los 0,3 s
    hilo = threading.Timer(0.3, abierta.close)
    hilo.start()
    mundo.tick = 7
    guardar_foto(mundo, ruta, "evolucion")
    hilo.join()
    assert int(leer_foto(ruta)["tick"]) == 7


# --- Abrir, andar y seguir ---

def test_abre_una_carpeta_o_una_foto(corrida):
    visor, eco = _visor(corrida)
    assert visor.carpeta == str(corrida) and visor.ruta_foto.endswith("foto_ultima.npz")
    assert visor.tick_foto == 2000 and visor.mundo.tick == 2000
    assert eco[0].startswith("📸 Foto del tick 2.000") and f"semilla {SEMILLA}" in eco[0]
    visor, eco = _visor(corrida / "foto_1000.npz")
    assert visor.carpeta is None and visor.tick_foto == 1000
    assert not visor.revisar()  # una foto sola no se sigue


def test_anda_con_su_propio_azar_y_no_toca_la_corrida(corrida):
    antes = _archivos(corrida)
    a, _ = _visor(corrida, semilla=3)
    b, _ = _visor(corrida, semilla=3)
    c, _ = _visor(corrida, semilla=4)
    for visor in (a, b, c):
        visor.avanzar(300)
    assert a.mundo.tick == 2300 and len(a.eventos) == 300
    for campo in ("x", "y", "energia", "edad", "vivo"):  # el mismo azar del visor, el mismo andar
        assert np.array_equal(getattr(a.mundo, campo), getattr(b.mundo, campo)), campo
    # Otro azar: en este mundo (20 cerebros al azar y el mapa lleno de manzanas) casi no se nota en 300 ticks,
    # pero los números sorteados son otros
    assert not np.array_equal(a.mundo.azar, c.mundo.azar)
    assert _archivos(corrida) == antes  # no guarda nada


def test_los_ultimos_1000_ticks(corrida):
    visor, _ = _visor(corrida)
    visor.avanzar(1200)
    assert len(visor.eventos) == P_CORTA.visor_ventana
    assert visor.ultimos() == tuple(sum(c) for c in zip(*visor.eventos))
    # Las cuentas del mundo se vacían en cada tick: el visor no escribe corrida.csv
    assert not visor.mundo.cuentas.any()


def test_las_teclas(corrida):
    visor, eco = _visor(corrida)
    visor.cuadro()
    assert visor.mundo.tick == 2001  # ×1: un tick por cuadro, a 30 cuadros por segundo
    assert visor.tecla(_tecla(pygame.K_SPACE))
    assert visor.pausa and eco[-1].startswith("⏸️ Pausa")
    visor.cuadro()
    assert visor.mundo.tick == 2001
    visor.tecla(_tecla(pygame.K_SPACE))
    assert not visor.pausa and eco[-1].startswith("▶️ Sigue")
    visor.tecla(_tecla(pygame.K_PLUS, "+"))
    assert eco[-1] == "⏩ Velocidad ×4 (120 ticks por segundo)"
    visor.cuadro()
    assert visor.mundo.tick == 2005
    visor.tecla(_tecla(pygame.K_KP_PLUS))
    visor.tecla(_tecla(pygame.K_UNKNOWN, "+"))  # el + de otro teclado
    assert eco[-1] == "⏩ Velocidad ×16 (480 ticks por segundo)"  # no pasa de la última
    visor.cuadro()
    assert visor.mundo.tick == 2021
    for _ in range(3):
        visor.tecla(_tecla(pygame.K_MINUS, "-"))
    assert eco[-1] == "⏩ Velocidad ×1 (30 ticks por segundo)"
    assert not visor.tecla(_tecla(pygame.K_ESCAPE)) and eco[-1] == "👋 Salir"


def test_sigue_la_carpeta_cada_10_segundos(corrida, tmp_path):
    carpeta = tmp_path / "siguiendo"
    shutil.copytree(corrida, carpeta)
    ahora = [0.0]
    visor, eco = _visor(carpeta, reloj=lambda: ahora[0])
    visor.avanzar(50)
    ahora[0] = 10.0
    assert not visor.revisar()  # la foto no cambió
    # La corrida pisa la foto, como lo hace ella: un temporal y un reemplazo
    shutil.copy(carpeta / "foto_1000.npz", carpeta / "nueva.tmp")
    os.replace(carpeta / "nueva.tmp", carpeta / "foto_ultima.npz")
    ahora[0] = 15.0
    assert not visor.revisar() and visor.tick_foto == 2000  # todavía no pasaron 10 s desde la última vez
    ahora[0] = 20.0
    assert visor.revisar()
    assert eco[-2] == "🔄 La foto de la carpeta cambió: salto a la nueva"
    assert eco[-1].startswith("📸 Foto del tick 1.000")
    assert visor.tick_foto == 1000 and visor.mundo.tick == 1000 and not visor.eventos
    ahora[0] = 30.0
    assert not visor.revisar()
    # Si en una revisión no se puede leer, avisa y prueba otra vez a los 10 s
    os.remove(carpeta / "foto_ultima.npz")
    ahora[0] = 40.0
    assert not visor.revisar() and eco[-1].startswith("⚠️ No se pudo leer la foto")
    assert visor.tick_foto == 1000


# --- El agente elegido y sus rayos ---

def test_un_clic_elige_al_agente_mas_cercano(corrida):
    visor, eco = _visor(corrida)
    m = visor.mundo
    a = int(np.flatnonzero(m.vivo)[0])
    visor.clic((m.x[a] + 3, m.y[a] - 4))
    assert visor.elegido == a
    assert eco[-1].startswith(f"🔎 Agente {a}: energía ") and eco[-1].count(",") >= 12
    visor.clic((int(P_CORTA.ancho) + 50, 100))  # en el panel: no cambia nada
    assert visor.elegido == a
    # Lejos de todos: no elige a nadie
    libre = next((x, y) for x in range(10, 950, 7) for y in range(10, 790, 7)
                 if ((m.x[m.vivo] - x) ** 2 + (m.y[m.vivo] - y) ** 2).min() > 40 ** 2)
    visor.clic(libre)
    assert visor.elegido is None and eco[-1] == "🔎 Ningún agente elegido"


def test_si_el_elegido_muere_deja_de_estar_elegido(corrida):
    visor, eco = _visor(corrida)
    m = visor.mundo
    a = int(np.flatnonzero(m.vivo)[0])
    visor.clic((m.x[a], m.y[a]))
    m.edad[a] = P_CORTA.edad_max - 1  # el tick que viene, muere de vejez
    visor.avanzar(1)
    assert visor.elegido is None and eco[-1].startswith(f"💀 Murió el agente elegido ({a})")


def test_los_rayos_del_elegido_son_los_de_la_vision():
    """ECO-04 en el visor: una manzana a 100 px en la dirección del rayo de +7,5° la ve ese rayo, a 93-99 px, y
    los demás no ven nada; hacia un borde, la pared."""
    p = P_CORTA
    mundo = Mundo(p, semilla=1, poblacion=0)
    mundo.arbol_en_pie[:] = False
    mundo.hacha_x[:] = -100.0  # afuera: no se estampan
    a = mundo.agregar_agente(480.0, 400.0, 0.0)
    angulo = np.radians(7.5)
    mundo.man_x[0], mundo.man_y[0] = 480.0 + 100 * np.cos(angulo), 400.0 + 100 * np.sin(angulo)
    mundo.estado[0] = 1  # una sola manzana
    rayos = rayos_de(mundo, a)
    assert len(rayos) == p.rayos
    assert rayos[6][0] == T_MANZANA and 93 <= round(rayos[6][1], 6) <= 99
    assert all(tipo == NADA and d == p.alcance for r, (tipo, d) in enumerate(rayos) if r != 6)
    mundo.x[a] = 900.0  # a 60 px del borde de la derecha
    rayos = rayos_de(mundo, a)
    assert rayos[6][0] == T_PARED and 60 <= rayos[6][1] <= 63


# --- El panel y el dibujo ---

def test_las_curvas_salen_de_corrida_csv(corrida, tmp_path):
    curvas = leer_curvas(str(corrida / "corrida.csv"))
    assert [t for t, _, _ in curvas] == [0, 500, 1000, 1500, 2000]
    assert leer_curvas(str(tmp_path / "no_existe.csv")) == []
    sin_examen = tmp_path / "sin_examen"
    correr(SEMILLA, ticks=500, salida=str(sin_examen), p=P_CORTA, examen=False, eco=lambda _texto: None)
    assert leer_curvas(str(sin_examen / "corrida.csv")) == []


def test_el_panel_encuentra_la_linea_base_de_la_misma_semilla(corrida, tmp_path, monkeypatch):
    visor, eco = _visor(corrida)
    assert visor.curvas and not visor.curvas_base and "línea base" not in eco[0]
    base = tmp_path / "results" / f"eco_s{SEMILLA}_evolucion_sin_herencia"
    base.mkdir(parents=True)
    shutil.copy(corrida / "corrida.csv", base / "corrida.csv")
    monkeypatch.chdir(tmp_path)  # results/ es relativa a donde se corre, como en ecosistema.py
    visor, eco = _visor(corrida)
    assert len(visor.curvas_base) == 5 and "y 5 en la línea base" in eco[0]
    # Si la foto es de la línea base misma, no la dibuja dos veces
    shutil.copy(corrida / "foto_ultima.npz", base / "foto_ultima.npz")
    visor, _ = _visor(base)
    assert visor.curvas and not visor.curvas_base


def test_dibuja_el_mapa_y_el_panel(corrida, pantalla, tmp_path):
    visor, _ = _visor(corrida)
    visor.dibujar(pantalla)
    assert tuple(pantalla.get_at((int(P_CORTA.ancho) + 120, 790)))[:3] == FONDO
    m = visor.mundo
    a = int(np.flatnonzero(m.vivo)[0])
    visor.clic((m.x[a], m.y[a]))
    visor.tecla(_tecla(pygame.K_SPACE))
    visor.dibujar(pantalla)
    visor.curvas_base = visor.curvas  # con la línea base
    visor.dibujar(pantalla)
    visor.curvas, visor.curvas_base = [], []  # sin exámenes: lo dice en lugar de las curvas
    visor.dibujar(pantalla)
    visor.curvas = [(0, 0.2, 0.0)]  # con un solo examen, un punto
    visor.dibujar(pantalla)


def test_abrir_la_ventana_y_cerrarla(corrida, monkeypatch):
    """El loop de la ventana: un cuadro y se cierra (el QUIT llega en el primer cuadro)."""
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.chdir(RAIZ)
    monkeypatch.setattr(visor_mod.pygame.event, "get", lambda: [pygame.event.Event(pygame.QUIT)])
    visor_mod.abrir(str(corrida), P_CORTA, semilla=1)
    assert not pygame.get_init()


def test_el_comando_avisa_si_la_ruta_no_existe(tmp_path, capsys):
    assert ecosistema.main(["--visor", str(tmp_path / "no_existe")]) == 1
    assert "No existe" in capsys.readouterr().out
