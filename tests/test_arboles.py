"""
Tests de El hacha y los árboles (spec HACHA_Y_ARBOLES, docs/specs/active/HACHA_Y_ARBOLES.md).

`TREE_HITS_TO_CUT` manda (decisión 7): el árbol se corta con el golpe número `TREE_HITS_TO_CUT` que le cuenta, puesto
en 3. Antes, el 3 estaba fijo en `world.py` y `config.py` decía 2 sin que nadie lo leyera (LEC-010). Los dos tests se
corrieron una vez contra ese código y fallaron: es su control.

El argumento `hacha` de `mediciones/medir_puerta.py` solo mide (decisión 6): con y sin él, la misma corrida corta da el
mismo CSV de `main.py` byte a byte y las mismas columnas de antes. En dos generaciones sin evolución, alguno agarra el
hacha y pasa cerca de un árbol, pero nadie golpea uno: la predicción de los golpes y los cortes se controla con la
referencia (NT, semilla 4, que corta en la generación 9), demasiado larga para un test (docs/qa/AnalisisQA.md#hacha-referencia).

El argumento `llegadas` (va con `hacha`, Sesión 3) también solo mide: suma ar_llegadas y ar_llegadas_golpe a agentes_*.csv
y deja todo lo demás igual que con `hacha` solo. Cada pasada a golpe de un árbol empieza con una llegada.
"""

import csv
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from config import SimulationConfig  # noqa: E402
from src.agents.advanced_agent import AdvancedAgent  # noqa: E402
from src.world.world import World  # noqa: E402

# Un tick quieto y golpeando (sin moverse, sin girar, sin comer)
GOLPE = {"move_forward": 0.0, "turn_left": 0.0, "turn_right": 0.0, "eat": 0.0, "hit": 1.0}
# Lejos del arranque, y golpes separados más que todas las esperas (la del agente y la del árbol, 120; la del mapa, 30)
TICK_INICIAL = 1000
ENTRE_GOLPES = 200
RADIO_GOLPE = 25  # el de world.process_tree_hit, medido contra la esquina del árbol


@pytest.fixture
def mundo():
    random.seed(11)
    np.random.seed(11)
    return World(SimulationConfig.get_game_area_width(), SimulationConfig.SCREEN_HEIGHT,
                 SimulationConfig.FOOD_COUNT)


def _golpes_hasta_cortar(mundo, maximo=5):
    """Un agente con hacha, parado en la esquina de un árbol sin otro árbol ni casita a distancia de golpe, golpea cada
    ENTRE_GOLPES ticks. Devuelve con qué golpe lo cortó (None si no lo cortó en `maximo`); cada golpe tiene que contar."""
    for manzana in mundo.food_items:  # sin comida, los árboles se pueden cortar
        manzana['eaten'] = True
    mundo.update_tree_cutting_status()
    casitas = [o for o in mundo.obstacles if o.type == "hut"]
    arbol = next(t for t in mundo.trees
                 if all(math.dist((t.x, t.y), (o.x, o.y)) >= RADIO_GOLPE for o in mundo.trees if o is not t)
                 and all(math.dist((t.x, t.y), (c.x + c.width // 2, c.y + c.height // 2)) >= RADIO_GOLPE
                         for c in casitas))
    agente = AdvancedAgent(arbol.x, arbol.y)
    agente.tiene_hacha = True
    tick = TICK_INICIAL
    for golpe in range(1, maximo + 1):
        agente.act(dict(GOLPE), mundo, [], tick)
        corto = agente._try_cut_tree(mundo, tick)
        assert arbol.hit_count == golpe  # el golpe contó
        if corto:
            assert arbol.is_cut and sum(t.is_cut for t in mundo.trees) == 1
            return golpe
        assert not arbol.is_cut
        tick += ENTRE_GOLPES
    return None


def test_tree_hits_to_cut_vale_3_y_el_arbol_se_corta_con_el_tercer_golpe(mundo):
    assert SimulationConfig.TREE_HITS_TO_CUT == 3
    assert _golpes_hasta_cortar(mundo) == 3


def test_el_arbol_lee_tree_hits_to_cut(monkeypatch, mundo):
    # Con el 3 fijo en el código, el árbol pedía 3 golpes aunque config.py dijera otra cosa
    monkeypatch.setattr(SimulationConfig, "TREE_HITS_TO_CUT", 2)
    assert _golpes_hasta_cortar(mundo) == 2


# La medición: una corrida corta sin evolución, con los árboles cortables siempre (el umbral de NU y NUB0), con y sin hacha
MEDIR = ["mediciones/medir_puerta.py", ".", None, "1", "sin_evolucion", "2", "pesos=TREE_CUTTING_THRESHOLD:9999"]
TIMEOUT_S = 300


def _leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


@pytest.fixture(scope="module")
def medicion(tmp_path_factory):
    """Las dos corridas, a la vez; da, por nombre, el código de salida, la carpeta y el log."""
    carpeta = tmp_path_factory.mktemp("hacha")
    lanzadas = {}
    for nombre, extra in (("sin", []), ("con", ["hacha"]), ("llegadas", ["hacha", "llegadas"])):
        comando = [sys.executable, *MEDIR[:2], str(carpeta / nombre), *MEDIR[3:], *extra]
        log = open(carpeta / f"{nombre}.log", "wb")
        lanzadas[nombre] = (subprocess.Popen(comando, cwd=RAIZ, stdout=log, stderr=subprocess.STDOUT), log)
    resultados = {}
    for nombre, (proceso, log) in lanzadas.items():
        try:
            codigo = proceso.wait(timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            proceso.kill()
            codigo = f"timeout de {TIMEOUT_S} s"
        log.close()
        resultados[nombre] = dict(codigo=codigo, carpeta=carpeta / nombre,
                                  log=(carpeta / f"{nombre}.log").read_text(encoding="utf-8", errors="replace"))
    return resultados


def _csv(corrida, tipo):
    """El único CSV de ese tipo (corrida, agentes o geometria) de la carpeta de la corrida."""
    (ruta,) = corrida["carpeta"].glob(f"{tipo}_*.csv")
    return ruta


def test_la_medicion_del_hacha_termina_sin_inconsistencias(medicion):
    for nombre, corrida in medicion.items():
        assert corrida["codigo"] == 0, f"{nombre}:\n{corrida['log'][-2000:]}"
        assert "MEDICION inconsistencias=0 filas=120" in corrida["log"], nombre


def test_con_y_sin_hacha_el_csv_de_main_es_el_mismo(medicion):
    sin, con = (_csv(medicion[n], "corrida") for n in ("sin", "con"))
    assert sin.name == con.name  # el argumento no cambia el nombre
    assert sin.read_bytes() == con.read_bytes()


def test_hacha_suma_sus_columnas_y_no_cambia_las_de_antes(medicion):
    for tipo, propias in (("agentes", {"ar_t_hacha", "ar_golpes", "ar_cortes", "ar_ticks_25", "ar_ticks_golpe_25",
                                       "ar_ticks", "ar_ticks_golpe", "ar_bloq_agente", "ar_bloq_mapa", "ar_bloq_arbol",
                                       "ar_casitas"}),
                          ("geometria", {"ar_arboles"})):
        sin, con = (_leer(_csv(medicion[n], tipo)) for n in ("sin", "con"))
        assert not any(k.startswith("ar_") for k in sin[0])
        assert set(con[0]) - set(sin[0]) == propias, tipo
        assert [{k: f[k] for k in sin[0]} for f in con] == sin, tipo


def test_la_medicion_del_hacha_ve_a_los_que_la_agarran(medicion):
    # Que la corrida ejercite la medición (LEC-029): alguno agarra el hacha y pasa a golpe de un árbol. Por generación,
    # los cortes de cada uno suman los árboles cortados del CSV de main.py
    agentes = _leer(_csv(medicion["con"], "agentes"))
    corrida = _leer(_csv(medicion["con"], "corrida"))
    con_hacha = [f for f in agentes if f["ar_t_hacha"] != ""]
    assert con_hacha and sum(int(f["ar_ticks_25"]) for f in con_hacha) > 0
    assert all(int(f["ar_ticks"]) == 0 for f in agentes if f["ar_t_hacha"] == "")
    # Los ticks a golpe de un árbol son parte de los ticks con el hacha, y los de golpear, de cada uno
    assert all(int(f["ar_ticks_golpe_25"]) <= int(f["ar_ticks_25"]) <= int(f["ar_ticks"]) and
               int(f["ar_ticks_golpe_25"]) <= int(f["ar_ticks_golpe"]) <= int(f["ar_ticks"]) for f in agentes)
    for fila in corrida:
        cortes = sum(int(f["ar_cortes"]) for f in agentes if f["generacion"] == fila["generacion"])
        assert cortes == int(fila["arboles_cortados"])
    assert all(int(g["ar_arboles"]) > 0 for g in _leer(_csv(medicion["con"], "geometria")))


def test_llegadas_suma_sus_dos_columnas_y_deja_lo_demas_como_con_hacha(medicion):
    for tipo in ("corrida", "geometria"):
        assert _csv(medicion["llegadas"], tipo).read_bytes() == _csv(medicion["con"], tipo).read_bytes(), tipo
    con, lleg = (_leer(_csv(medicion[n], "agentes")) for n in ("con", "llegadas"))
    assert set(lleg[0]) - set(con[0]) == {"ar_llegadas", "ar_llegadas_golpe"}
    assert [{k: f[k] for k in con[0]} for f in lleg] == con


def test_cada_pasada_a_golpe_de_un_arbol_empieza_con_una_llegada(medicion):
    # Prendido se ve (LEC-029): hay llegadas, y menos que ticks a golpe (alguna pasada dura más de un tick)
    agentes = _leer(_csv(medicion["llegadas"], "agentes"))
    assert all((int(f["ar_llegadas"]) > 0) == (int(f["ar_ticks_25"]) > 0) for f in agentes)
    assert all(int(f["ar_llegadas_golpe"]) <= min(int(f["ar_llegadas"]), int(f["ar_ticks_golpe_25"])) for f in agentes)
    assert 0 < sum(int(f["ar_llegadas"]) for f in agentes) < sum(int(f["ar_ticks_25"]) for f in agentes)


def test_llegadas_sin_hacha_no_corre():
    r = subprocess.run([sys.executable, *MEDIR[:2], "x", *MEDIR[3:], "llegadas"], cwd=RAIZ, capture_output=True,
                       timeout=60)
    assert r.returncode != 0 and "llegadas va con hacha" in r.stderr.decode("utf-8", "replace")
