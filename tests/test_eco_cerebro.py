"""El cerebro del núcleo nuevo: la red, los pesos al azar y la mutación ("El cerebro", spec ECOSISTEMA_SOLO)."""
import math

import numpy as np

from src.eco.cerebro import cerebro_al_azar, decidir, mutar
from src.eco.parametros import ParametrosEco

P = ParametrosEco()
E, O, S = P.entradas, P.oculta, P.salidas


def _partes(pesos):
    w1 = pesos[:E * O].reshape(E, O)
    b1 = pesos[E * O:E * O + O]
    w2 = pesos[E * O + O:E * O + O + O * S].reshape(O, S)
    b2 = pesos[E * O + O + O * S:]
    return w1, b1, w2, b2


def _decidir_numpy(pesos, x):
    w1, b1, w2, b2 = _partes(pesos)
    y = b2 + np.tanh(b1 + x @ w1) @ w2
    return int(np.argmax(y[0:2])), int(np.argmax(y[2:5])) - 1, int(np.argmax(y[5:7]))


def test_63_entradas_y_2279_parametros():
    assert E == 63
    assert P.n_parametros == 2279


def test_los_pesos_al_azar_tienen_la_escala_de_tanh_y_los_sesgos_en_cero():
    rng = np.random.default_rng(1)
    partes = [_partes(cerebro_al_azar(rng, P)) for _ in range(50)]
    w1 = np.array([pt[0] for pt in partes])
    w2 = np.array([pt[2] for pt in partes])
    assert math.isclose(w1.std(), 1 / math.sqrt(63), rel_tol=0.03)
    assert math.isclose(w2.std(), 1 / math.sqrt(32), rel_tol=0.05)
    assert not any(pt[1].any() or pt[3].any() for pt in partes)


def test_la_mutacion_suma_un_ruido_de_desvio_0_02_y_no_toca_al_padre():
    rng = np.random.default_rng(2)
    padre = cerebro_al_azar(rng, P)
    copia = padre.copy()
    hijo = mutar(rng, padre, P)
    assert np.array_equal(padre, copia)
    ruido = hijo - padre
    assert math.isclose(ruido.std(), 0.02, rel_tol=0.05)
    assert abs(ruido.mean()) < 0.002
    assert np.count_nonzero(ruido) == P.n_parametros  # también los sesgos


def test_la_red_decide_lo_mismo_que_la_cuenta_con_numpy():
    """La red de numba, contra la cuenta directa, con entradas como las de verdad (muchos ceros)."""
    rng = np.random.default_rng(3)
    oculta = np.zeros(O)
    for _ in range(300):
        pesos = cerebro_al_azar(rng, P)
        pesos[E * O:E * O + O] = rng.normal(0, 0.1, O)  # sesgos distintos de cero, para probarlos
        pesos[-S:] = rng.normal(0, 0.1, S)
        x = np.where(rng.random(E) < 0.3, rng.random(E), 0.0)
        assert decidir(pesos, x, oculta, P) == _decidir_numpy(pesos, x)


def test_con_los_pesos_en_cero_decide_lo_que_dicen_los_sesgos_de_salida():
    """Lo que usan los tests del mundo para fijar las decisiones."""
    pesos = np.zeros(P.n_parametros)
    pesos[-S:] = [0, 1, 0, 0, 1, 1, 0]  # avanza, gira a la derecha, no golpea
    assert decidir(pesos, np.ones(E), np.zeros(O), P) == (1, 1, 0)
    pesos[-S:] = [1, 0, 1, 0, 0, 0, 1]  # no avanza, gira a la izquierda, golpea
    assert decidir(pesos, np.ones(E), np.zeros(O), P) == (0, -1, 1)
