"""
Tests del sensor al árbol (SENSOR_ARBOL, --sensor-arbol; spec HACHA_Y_ARBOLES, sección "El sensor al árbol").

Prendido, la red tiene 13 entradas: la 12 y la 13 son la dirección (relativa al rumbo, en [−1, 1]) y la distancia (sobre
la visión, hasta 1) al punto a SENSOR_ARBOL_AFUERA px afuera de la esquina de arriba a la izquierda (desde donde se mide el
golpe), en diagonal, del árbol que se puede cortar con ese punto más cerca; solo con el hacha: sin ella, o sin árbol, 0 y
1. Apagado, nada cambia: la red sigue de 11 entradas y el CSV de
main._simular es el de antes del switch (lo controla test_fortalezas_moviles.py,
test_apagado_el_csv_es_el_de_antes_del_switch, con los valores por defecto).

El argumento sensor-arbol de mediciones/medir_puerta.py recalcula los sensores 12 y 13 aparte en cada percepción: una
corrida corta sin evolución tiene que terminar sin inconsistencias y con el árbol a la vista de alguno con el hacha
(LEC-029: prendido se ve).
"""

import csv
import math
import random
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import main  # noqa: E402 (main importa pygame y todo el resto)
from config import SimulationConfig  # noqa: E402
from src.agents.advanced_agent import AdvancedAgent  # noqa: E402
from src.analytics.boletin import armar_boletin  # noqa: E402
from src.analytics.registro import RegistroDeLaCorrida  # noqa: E402
from src.evolution.genetic_algorithm import GeneticAlgorithm  # noqa: E402
from src.ui.stats import datos_de_la_generacion  # noqa: E402
from src.world.obstacles import Obstacle  # noqa: E402
from src.world.world import Tree  # noqa: E402

VISION = SimulationConfig.VISION_RANGE


def _arbol(x, y, se_puede=True, cortado=False):
    """Un árbol de 20 × 20 con la esquina de arriba a la izquierda en (x, y), como los del mapa."""
    arbol = Tree(x, y, Obstacle(x, y, 20, 20, "tree"))
    arbol.can_be_cut = se_puede
    if cortado:
        arbol.cut()
    return arbol


def _mundo(*arboles):
    """Un mundo con solo esos árboles, con lo que lee perceive()."""
    return SimpleNamespace(obstacles=[a.obstacle for a in arboles], trees=list(arboles), food_items=[],
                           perimeter_obstacles=[], pond_obstacles=[], door=None, door_iron=None, red_key=None,
                           gold_key=None, chest=None, screen_width=960, screen_height=800)


def _agente(x, y, angulo=0.0, hacha=True):
    agente = AdvancedAgent(x, y)
    agente.x, agente.y, agente.angle, agente.tiene_hacha = float(x), float(y), angulo, hacha
    return agente


def _prender(monkeypatch):
    monkeypatch.setattr(SimulationConfig, "SENSOR_ARBOL", True)


def test_apagado_por_defecto_y_los_flags(capsys):
    import experimento  # noqa: E402
    assert SimulationConfig.SENSOR_ARBOL is False
    assert SimulationConfig.entradas() == SimulationConfig.INPUT_SIZE == 11
    for modulo in (main, experimento):
        assert modulo._leer_argumentos([]).sensor_arbol is False
        assert modulo._leer_argumentos(["--sensor-arbol"]).sensor_arbol is True
        capsys.readouterr()
        with pytest.raises(SystemExit):
            modulo._leer_argumentos(["--help"])
        assert "--sensor-arbol" in capsys.readouterr().out, modulo.__name__


def test_apagado_la_red_y_los_sensores_son_los_de_antes():
    agente = _agente(100, 100)
    assert agente.brain.input_size == 11
    assert len(agente.perceive(_mundo(_arbol(130, 100)), [])) == 11


# --- El sensor ---

def test_prendido_apunta_8_px_afuera_de_la_esquina_del_arbol_mas_cercano(monkeypatch):
    _prender(monkeypatch)
    assert SimulationConfig.SENSOR_ARBOL_AFUERA == 8
    # El árbol de la esquina (138, 108) tiene su punto en (130, 100): a 30 px, justo a la derecha. El de la esquina
    # (100, 64) tiene la esquina más cerca (36 px contra 39), pero su punto, (92, 56), está a 45
    mundo = _mundo(_arbol(100, 64), _arbol(138, 108))
    agente = _agente(100, 100)
    p = agente.perceive(mundo, [])
    assert len(p) == 13
    assert p[11] == np.float32(0.0) and p[12] == np.float32(30 / VISION)
    agente.angle = math.pi / 2  # mirando hacia abajo: el punto, a la derecha del mapa, queda a −90° del rumbo
    assert agente.perceive(mundo, [])[11] == np.float32(-0.5)
    # Lee SENSOR_ARBOL_AFUERA: con 0, apunta a la esquina, y la más cercana es la de (100, 64), 36 px arriba
    agente.angle = 0.0
    monkeypatch.setattr(SimulationConfig, "SENSOR_ARBOL_AFUERA", 0)
    assert list(agente.perceive(mundo, [])[11:]) == [np.float32(-0.5), np.float32(36 / VISION)]
    monkeypatch.setattr(SimulationConfig, "SENSOR_ARBOL_AFUERA", 8)
    # Los 11 primeros son los del switch apagado
    monkeypatch.setattr(SimulationConfig, "SENSOR_ARBOL", False)
    assert np.array_equal(agente.perceive(mundo, []), p[:11])


def test_sin_hacha_o_sin_arbol_es_lejos_y_mas_alla_de_la_vision_la_distancia_es_1(monkeypatch):
    _prender(monkeypatch)
    lejos = [np.float32(0.0), np.float32(1.0)]
    assert list(_agente(100, 100, hacha=False).perceive(_mundo(_arbol(130, 100)), [])[11:]) == lejos
    assert list(_agente(100, 100).perceive(_mundo(), [])[11:]) == lejos
    for arbol in (_arbol(130, 100, cortado=True), _arbol(130, 100, se_puede=False)):
        assert list(_agente(100, 100).perceive(_mundo(arbol), [])[11:]) == lejos
    # Con uno cortado más cerca, cuenta el que está en pie: su punto, 300 px abajo, fuera de la visión, con la dirección
    p = _agente(100, 100).perceive(_mundo(_arbol(130, 100, cortado=True), _arbol(108, 408)), [])
    assert p[11] == np.float32(0.5) and p[12] == np.float32(1.0)


def test_prendido_la_red_tiene_13_entradas_donde_se_crea_un_cerebro(monkeypatch, capsys):
    _prender(monkeypatch)
    assert SimulationConfig.entradas() == 13 and SimulationConfig.INPUT_SIZE == 11
    assert SimulationConfig.get_neural_params()["input_size"] == 13
    assert _agente(0, 0).brain.input_size == 13
    for cruce in (0.0, 1.0):  # todos copia, todos cruce; la generación 6 trae inmigrantes
        ga = GeneticAlgorithm(population_size=10, crossover_rate=cruce, elitism=1, selection_method="meeting_pool")
        poblacion = ga._create_random_population()
        assert {a.brain.input_size for a in poblacion} == {13}
        assert {a.brain.input_size for a in ga.evolve(poblacion, generation=6)} == {13}
    capsys.readouterr()
    # decide() en los dos modos: la red recibe las 13
    agente = _agente(100, 100)
    for modo in ("autonomo", "guiado"):
        monkeypatch.setattr(SimulationConfig, "MODO", modo)
        decisiones = agente.decide(_mundo(_arbol(130, 100)), [], None)
        assert set(decisiones) == {"move_forward", "turn_left", "turn_right", "eat", "hit"}, modo


# --- La corrida, la ruta, el panel, el boletín y el experimento ---

def _correr_adentro(monkeypatch, capsys, arbol, modo):
    """La simulación de main.py, sin ventana, 2 generaciones de 60 ticks. Devuelve las filas del CSV."""
    for nombre, valor in (("HEADLESS_MODE", True), ("MAX_GENERATIONS", 2), ("BASE_TICKS", 60),
                          ("MODO", modo), ("SENSOR_ARBOL", arbol)):
        monkeypatch.setattr(SimulationConfig, nombre, valor, raising=False)
    random.seed(7)
    np.random.seed(7)
    filas = []
    capsys.readouterr()
    main._simular(7, True, filas.append)
    capsys.readouterr()
    return filas


def test_prendido_cambia_la_corrida_en_los_dos_modos_y_la_misma_semilla_da_lo_mismo(monkeypatch, capsys):
    for modo in ("autonomo", "guiado"):
        apagado = _correr_adentro(monkeypatch, capsys, False, modo)
        prendido = _correr_adentro(monkeypatch, capsys, True, modo)
        assert prendido != apagado, modo
        assert _correr_adentro(monkeypatch, capsys, True, modo) == prendido, modo
    assert "sensor_arbol" not in main.COLUMNAS_CSV


def test_la_ruta_el_panel_y_el_boletin_nombran_el_sensor(monkeypatch):
    for nombre, valor in (("MODO", "autonomo"), ("RECOMPENSA_ACERCARSE", False), ("CURRICULO", False),
                          ("DESLIZAR", False), ("FORTALEZAS_MOVILES", False), ("BRUJULA_CAMINO", False),
                          ("FITNESS_SIN_TOPE", False), ("COMIDA_REBROTA", True), ("SENSOR_ARBOL", True)):
        monkeypatch.setattr(SimulationConfig, nombre, valor, raising=False)
    assert main._ruta_csv_por_defecto(3, False) == str(
        Path("results") / "corrida_s3_autonomo_rebrota_sensor_arbol_sin_evolucion.csv")
    assert dict(datos_de_la_generacion(1, [], SimpleNamespace(food_items=[]), 0))["Sensor"] == "al árbol"

    registro = RegistroDeLaCorrida(960, 800, 16)
    mejor = SimpleNamespace(id=1, x=50.0, y=50.0, alive=True, etapa=0, etapa_inicial=0, fitness=20.0,
                            food_eaten=1, distance_traveled=100.0, age=960)
    fila = dict.fromkeys(main.COLUMNAS_CSV, 0)
    fila.update(semilla=7, evolucion=1, modo="autonomo", generacion=1, ticks=960)
    registro.cerrar_generacion(fila, 960, [mejor])
    assert "comida que rebrota · sensor al árbol · con evolución" in armar_boletin(registro)["subtitulo"]

    monkeypatch.setattr(SimulationConfig, "SENSOR_ARBOL", False)
    assert main._ruta_csv_por_defecto(3, False) == str(Path("results") / "corrida_s3_autonomo_rebrota_sin_evolucion.csv")
    assert "Sensor" not in dict(datos_de_la_generacion(1, [], SimpleNamespace(food_items=[]), 0))
    assert "sensor al árbol" not in armar_boletin(registro)["subtitulo"]


def test_experimento_pasa_el_flag_y_lo_nombra(monkeypatch, tmp_path):
    import experimento  # noqa: E402
    comandos = []

    def correr(comando, **_):
        comandos.append(comando)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(experimento.subprocess, "run", correr)
    resultado = experimento._correr(1, "autonomo", True, 10, tmp_path, rebrota=True, arbol=True)
    assert "--sensor-arbol" in comandos[0]
    assert resultado["csv"].name == "corrida_s1_autonomo_rebrota_sensor_arbol_evolucion.csv"
    experimento._correr(1, "autonomo", False, 10, tmp_path)
    assert "--sensor-arbol" not in comandos[1]

    assert "**Sensor al árbol:**" in experimento.resumen_markdown([], [], "", arbol=True)
    assert "Sensor al árbol" not in experimento.resumen_markdown([], [], "")


# --- La medición ---

MEDIR = ["mediciones/medir_puerta.py", ".", None, "1", "sin_evolucion", "2", "pesos=TREE_CUTTING_THRESHOLD:9999",
         "hacha", "sensor-arbol"]
TIMEOUT_S = 300


def _leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


@pytest.fixture(scope="module")
def medicion(tmp_path_factory):
    """Una corrida corta sin evolución con el sensor, los árboles cortables siempre y la medición del hacha."""
    carpeta = tmp_path_factory.mktemp("sensor_arbol")
    comando = [sys.executable, *MEDIR[:2], str(carpeta), *MEDIR[3:]]
    try:
        proceso = subprocess.run(comando, cwd=RAIZ, capture_output=True, timeout=TIMEOUT_S)
        codigo, log = proceso.returncode, proceso.stdout.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        codigo, log = f"timeout de {TIMEOUT_S} s", ""
    return dict(codigo=codigo, carpeta=carpeta, log=log)


def test_la_medicion_del_sensor_controla_los_sensores_y_lo_ve(medicion):
    assert medicion["codigo"] == 0, medicion["log"][-2000:]
    assert "MEDICION inconsistencias=0 filas=120" in medicion["log"]
    (vistas,) = re.findall(r"SENSOR_ARBOL percepciones con el hacha: (\d+), con el árbol a la vista: (\d+)",
                           medicion["log"])
    con_hacha, a_la_vista = map(int, vistas)
    assert 0 < a_la_vista <= con_hacha  # prendido se ve (LEC-029)
    for tipo in ("corrida", "agentes", "geometria"):
        (ruta,) = medicion["carpeta"].glob(f"{tipo}_*.csv")
        assert "_arbol_" in ruta.name, tipo
        if tipo != "corrida":
            assert {f["sensor_arbol"] for f in _leer(ruta)} == {"1"}, tipo
