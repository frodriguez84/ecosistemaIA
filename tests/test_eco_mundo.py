"""Las reglas del mundo nuevo ("El mundo", "Las acciones y la energía" y "La población", spec ECOSISTEMA_SOLO;
QA ECO-03).

Cada test arma un mundo chico, sin nada de lo que no prueba, y fija las decisiones con `paso(decisiones=...)`.
"""
import math

import numpy as np
import pytest

from src.eco.mundo import (C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, C_HAMBRE, C_INMIGRANTES, C_NACIMIENTOS,
                           C_VEJEZ, E_MANZANAS, Mundo)
from src.eco.parametros import ParametrosEco

P = ParametrosEco()
VIVIR = P.costo_vivir


def mundo_vacio(semilla=1, herencia=True, **cambios):
    """Sin árboles, hachas, manzanas, agentes ni inmigrantes, y sin manzanas que aparezcan (salvo `cambios`)."""
    base = dict(arboles=0, hachas=0, manzanas_inicio=0, poblacion_inicio=0, manzanas_tope=0, poblacion_min=0)
    base.update(cambios)
    return Mundo(P._replace(**base), semilla=semilla, herencia=herencia)


def poner_manzana(m, x, y):
    n = m.n_manzanas
    m.man_x[n] = x
    m.man_y[n] = y
    m.estado[E_MANZANAS] = n + 1


def poner_arbol(m, t, x, y):
    m.arbol_x[t] = x
    m.arbol_y[t] = y
    m.arbol_en_pie[t] = True
    m.arbol_cortado[t] = -1


def decisiones(m, avanzar=0, girar=0, golpear=0):
    """Las mismas decisiones para todos (o arreglos por agente)."""
    n = m.p.techo
    return (np.broadcast_to(avanzar, n).copy(), np.broadcast_to(girar, n).copy(),
            np.broadcast_to(golpear, n).copy())


# --- Avanzar, girar y los choques -------------------------------------------------------------

def test_avanzar_mueve_3_px_por_el_rumbo_y_cuesta():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 0.5)
    m.paso(decisiones(m, avanzar=1))
    assert math.isclose(m.x[a], 400 + 3 * math.cos(0.5))
    assert math.isclose(m.y[a], 400 + 3 * math.sin(0.5))
    assert math.isclose(m.energia[a], 50 - VIVIR - P.costo_avanzar)
    assert not m.choco[a]


def test_girar_cambia_el_rumbo_0_1_y_cuesta():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 1.0)
    b = m.agregar_agente(500.0, 400.0, 1.0)
    girar = np.zeros(m.p.techo, dtype=np.int64)
    girar[a], girar[b] = -1, 1
    m.paso(decisiones(m, girar=girar))
    assert math.isclose(m.rumbo[a], 0.9) and math.isclose(m.rumbo[b], 1.1)
    assert math.isclose(m.energia[a], 50 - VIVIR - P.costo_girar)
    assert (m.x[a], m.y[a]) == (400.0, 400.0)


def test_quieto_solo_paga_vivir_y_envejece():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 0.0)
    for _ in range(10):
        m.paso(decisiones(m))
    assert math.isclose(m.energia[a], 50 - 10 * VIVIR)
    assert m.edad[a] == 10


def test_de_frente_contra_el_borde_choca_y_paga_igual():
    m = mundo_vacio()
    a = m.agregar_agente(7.0, 400.0, math.pi)
    m.paso(decisiones(m, avanzar=1))
    assert m.choco[a]
    assert (m.x[a], m.y[a]) == (7.0, 400.0)
    assert math.isclose(m.energia[a], 50 - VIVIR - P.costo_avanzar)
    m.paso(decisiones(m))  # sin avanzar, no choca
    assert not m.choco[a]


def test_en_diagonal_contra_el_borde_desliza():
    """Contra la pared de la izquierda, en diagonal: el paso entero choca, solo en y no, y se desliza."""
    m = mundo_vacio()
    a = m.agregar_agente(7.0, 400.0, math.radians(135))
    m.paso(decisiones(m, avanzar=1))
    assert not m.choco[a]
    assert m.x[a] == 7.0
    assert math.isclose(m.y[a], 400 + 3 * math.sin(math.radians(135)))


def test_un_tronco_es_obstaculo_y_se_desliza_por_el_costado():
    m = mundo_vacio(arboles=1)
    poner_arbol(m, 0, 400.0, 400.0)
    a = m.agregar_agente(400.0 - 21.0, 400.0, 0.0)  # tocando casi el tronco, de frente
    m.paso(decisiones(m, avanzar=1))
    assert m.choco[a] and m.x[a] == 379.0
    m.rumbo[a] = math.radians(30)  # en diagonal: solo en x choca, solo en y no
    m.paso(decisiones(m, avanzar=1))
    assert not m.choco[a]
    assert m.x[a] == 379.0 and m.y[a] > 400.0
    assert math.hypot(m.x[a] - 400, m.y[a] - 400) >= 20.0


def test_los_agentes_no_chocan_entre_si():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 0.0)
    m.agregar_agente(403.0, 400.0, 0.0)
    avanzar = np.zeros(m.p.techo, dtype=np.int64)
    avanzar[a] = 1
    m.paso(decisiones(m, avanzar=avanzar))
    assert math.isclose(m.x[a], 403.0) and not m.choco[a]


# --- Comer -------------------------------------------------------------------------------------

def test_come_la_mas_cercana_a_menos_de_20_px_una_por_tick():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 0.0)
    poner_manzana(m, 415.0, 400.0)
    poner_manzana(m, 390.0, 400.0)  # la más cercana
    poner_manzana(m, 420.0, 400.0)  # a 20 px justo: no
    m.paso(decisiones(m))
    assert m.n_manzanas == 2
    assert math.isclose(m.energia[a], 50 + 10 - VIVIR)
    assert sorted(m.man_x[:2]) == [415.0, 420.0]
    m.paso(decisiones(m))
    assert m.n_manzanas == 1 and m.man_x[0] == 420.0


def test_comer_no_pasa_de_200():
    m = mundo_vacio(techo=1)  # con 199,98 tendría un hijo
    a = m.agregar_agente(400.0, 400.0, 0.0, energia=195.0)
    poner_manzana(m, 400.0, 405.0)
    m.paso(decisiones(m))
    assert math.isclose(m.energia[a], 200 - VIVIR)
    assert m.n_manzanas == 0


def test_la_manzana_disputada_la_reparte_el_orden_al_azar():
    """Dos agentes a la misma distancia de una manzana: según la semilla, la come uno u otro."""
    ganadores = set()
    for semilla in range(20):
        m = mundo_vacio(semilla=semilla)
        a = m.agregar_agente(390.0, 400.0, 0.0)
        b = m.agregar_agente(410.0, 400.0, 0.0)
        poner_manzana(m, 400.0, 400.0)
        m.paso(decisiones(m))
        ganadores.add(a if m.energia[a] > m.energia[b] else b)
    assert ganadores == {a, b}


# --- Golpear, el hacha y talar -----------------------------------------------------------------

def test_golpear_cuesta_0_5_y_uno_cada_10_ticks():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 0.0)
    for _ in range(25):
        m.paso(decisiones(m, golpear=1))
    assert m.cuentas[C_GOLPES] == 3  # ticks 1, 11 y 21
    assert math.isclose(m.energia[a], 50 - 25 * VIVIR - 3 * P.costo_golpe)


def test_el_hacha_se_agarra_por_contacto_y_queda_en_el_mapa():
    m = mundo_vacio(hachas=1)
    m.hacha_x[0], m.hacha_y[0] = 400.0, 400.0
    a = m.agregar_agente(400.0, 420.0, 0.0)  # a 20 px: no
    b = m.agregar_agente(400.0, 381.0, 0.0)  # a 19 px: sí
    m.paso(decisiones(m))
    assert not m.hacha[a] and m.hacha[b]
    assert (m.hacha_x[0], m.hacha_y[0]) == (400.0, 400.0)
    m.y[a] = 410.0
    m.paso(decisiones(m))
    assert m.hacha[a]


def test_las_hachas_se_mudan_cada_tanto_con_sus_reglas():
    m = mundo_vacio(hachas=3, arboles=40, hacha_mudanza=10)
    antes = list(zip(m.hacha_x, m.hacha_y))
    for _ in range(9):
        m.paso(decisiones(m))
    assert list(zip(m.hacha_x, m.hacha_y)) == antes
    m.paso(decisiones(m))
    assert all(h not in antes for h in zip(m.hacha_x, m.hacha_y))
    for x, y in zip(m.hacha_x, m.hacha_y):
        assert 20 <= x <= 940 and 20 <= y <= 780
        assert np.hypot(m.arbol_x - x, m.arbol_y - y).min() >= 24


def _talador(m, x, y, rumbo=0.0):
    a = m.agregar_agente(x, y, rumbo)
    m.hacha[a] = True
    return a


def test_sin_hacha_golpear_un_arbol_no_hace_nada():
    m = mundo_vacio(arboles=1)
    poner_arbol(m, 0, 400.0, 400.0)
    m.agregar_agente(400.0 - 21.0, 400.0, 0.0)
    for _ in range(31):
        m.paso(decisiones(m, golpear=1))
    assert m.cuentas[C_GOLPES] == 4 and m.cuentas[C_GOLPES_ARBOL] == 0
    assert m.arbol_en_pie[0] and m.arbol_golpes[0] == 0


def test_talar_son_3_golpes_con_el_hacha_y_suelta_6_manzanas():
    m = mundo_vacio(arboles=1)
    poner_arbol(m, 0, 400.0, 400.0)
    a = _talador(m, 400.0 - 26.0, 400.0)  # a 26 px del centro: alcanza
    for _ in range(21):
        m.paso(decisiones(m, golpear=1))
    assert not m.arbol_en_pie[0]
    assert m.cuentas[C_CORTADOS] == 1 and m.cuentas[C_GOLPES_ARBOL] == 3
    assert m.arbol_cortado[0] == 21
    # Una de las 6 se la puede comer el talador, si cayó a menos de 20 px
    comidas = round((m.energia[a] - (50 - 21 * VIVIR - 3 * P.costo_golpe)) / 10)
    assert m.n_manzanas + comidas == 6
    d = np.hypot(m.man_x[:m.n_manzanas] - 400, m.man_y[:m.n_manzanas] - 400)
    assert ((d >= 20) & (d <= 35)).all()


def test_a_27_px_no_alcanza():
    m = mundo_vacio(arboles=1)
    poner_arbol(m, 0, 400.0, 400.0)
    _talador(m, 400.0 - 27.0, 400.0)
    m.paso(decisiones(m, golpear=1))
    assert m.cuentas[C_GOLPES] == 1 and m.cuentas[C_GOLPES_ARBOL] == 0


def test_los_golpes_de_cualquiera_suman_y_el_corte_es_del_tercero():
    m = mundo_vacio(arboles=1)
    poner_arbol(m, 0, 400.0, 400.0)
    a = _talador(m, 400.0 - 25.0, 400.0)
    b = _talador(m, 400.0 + 25.0, 400.0)
    golpear = np.zeros(m.p.techo, dtype=np.int64)
    golpear[a] = golpear[b] = 1
    m.paso(decisiones(m, golpear=golpear))  # dos golpes en el mismo tick
    assert m.arbol_golpes[0] == 2 and m.arbol_en_pie[0]
    for _ in range(10):
        m.paso(decisiones(m, golpear=golpear))
    assert not m.arbol_en_pie[0] and m.cuentas[C_CORTADOS] == 1
    assert m.cuentas[C_GOLPES_ARBOL] == 3  # el cuarto golpe del tick 11 no tiene árbol


def test_con_dos_arboles_a_alcance_golpea_el_mas_cercano():
    m = mundo_vacio(arboles=2)
    poner_arbol(m, 0, 400.0, 400.0)
    poner_arbol(m, 1, 450.0, 400.0)
    _talador(m, 424.0, 400.0)  # a 24 del primero y a 26 del segundo
    m.paso(decisiones(m, golpear=1))
    assert list(m.arbol_golpes) == [1, 0]


def test_el_arbol_cortado_vuelve_a_los_300_ticks_con_sus_reglas():
    m = mundo_vacio(arboles=40, hachas=3)
    m.arbol_en_pie[0] = False  # el árbol 0, cortado en el tick 0
    m.arbol_cortado[0] = 0
    for _ in range(299):
        m.paso(decisiones(m))
    assert not m.arbol_en_pie[0]
    m.paso(decisiones(m))
    assert m.arbol_en_pie[0] and m.arbol_cortado[0] == -1 and m.arbol_golpes[0] == 0
    x, y = m.arbol_x[0], m.arbol_y[0]
    assert 30 <= x <= 930 and 30 <= y <= 770
    otros = np.hypot(m.arbol_x[1:] - x, m.arbol_y[1:] - y)
    assert otros.min() >= 50
    assert np.hypot(m.hacha_x - x, m.hacha_y - y).min() > 35


def test_el_arbol_que_vuelve_borra_las_manzanas_de_adentro_y_no_nace_sobre_un_vivo():
    m = mundo_vacio(arboles=1, manzanas_capacidad=8000)
    m.arbol_en_pie[0] = False
    m.arbol_cortado[0] = 0
    m.tick = 299
    for x in np.arange(10.0, 950.0, 12.0):
        for y in np.arange(10.0, 790.0, 12.0):
            poner_manzana(m, x, y)
    vivos = [m.agregar_agente(x, 400.0, 0.0) for x in range(50, 950, 100)]
    antes = m.n_manzanas
    m.paso(decisiones(m))
    x, y = m.arbol_x[0], m.arbol_y[0]
    assert m.arbol_en_pie[0]
    d = np.hypot(m.man_x[:m.n_manzanas] - x, m.man_y[:m.n_manzanas] - y)
    assert d.min() >= 14
    assert m.n_manzanas < antes
    assert min(math.hypot(m.x[a] - x, m.y[a] - y) for a in vivos) > 35


# --- Las manzanas que aparecen -----------------------------------------------------------------

def test_aparecen_1_o_2_por_tick_hasta_el_tope_y_lejos_de_los_arboles():
    m = mundo_vacio(arboles=40, manzanas_tope=300)
    cuantas = []
    for _ in range(150):
        antes = m.n_manzanas
        m.paso(decisiones(m))
        cuantas.append(m.n_manzanas - antes)
    assert set(cuantas) == {1, 2}
    assert 1.35 <= np.mean(cuantas) <= 1.65
    for _ in range(200):
        m.paso(decisiones(m))
    assert m.n_manzanas in (300, 301)
    n = m.n_manzanas
    mx, my = m.man_x[:n], m.man_y[:n]
    assert ((mx >= 5) & (mx <= 955) & (my >= 5) & (my <= 795)).all()
    d = np.hypot(mx[:, None] - m.arbol_x[None, :], my[:, None] - m.arbol_y[None, :])
    assert d.min() >= 21


def test_las_manzanas_nuevas_aparecen_lejos_de_los_vivos():
    m = mundo_vacio(manzanas_tope=300)
    vivos = [m.agregar_agente(x, y, 0.0) for x in range(100, 900, 200) for y in range(100, 800, 200)]
    for _ in range(100):
        m.paso(decisiones(m))
    n = m.n_manzanas
    for a in vivos:
        assert np.hypot(m.man_x[:n] - m.x[a], m.man_y[:n] - m.y[a]).min() > 35


# --- Nacer, morir, los inmigrantes y el techo --------------------------------------------------

def test_con_150_tiene_un_hijo_que_nace_con_50_cerca_y_hereda_el_cerebro_mutado():
    m = mundo_vacio()
    padre_pesos = np.random.default_rng(5).normal(0, 0.1, m.p.n_parametros)
    a = m.agregar_agente(400.0, 400.0, 0.0, energia=160.0, pesos=padre_pesos)
    m.hacha[a] = True
    m.paso(decisiones(m))
    assert m.cuentas[C_NACIMIENTOS] == 1 and m.n_vivos == 2
    h = [i for i in np.flatnonzero(m.vivo) if i != a][0]
    assert math.isclose(m.energia[a], 160.0 - VIVIR - 100.0)
    assert m.energia[h] == 50.0 and m.edad[h] == 0 and not m.hacha[h]
    assert 15 <= math.hypot(m.x[h] - 400, m.y[h] - 400) <= 25
    ruido = m.pesos[h] - padre_pesos
    assert math.isclose(ruido.std(), 0.02, rel_tol=0.1)


def test_sin_herencia_el_hijo_nace_con_un_cerebro_al_azar():
    m = mundo_vacio(herencia=False)
    padre_pesos = np.random.default_rng(5).normal(0, 0.1, m.p.n_parametros)
    a = m.agregar_agente(400.0, 400.0, 0.0, energia=160.0, pesos=padre_pesos)
    m.paso(decisiones(m))
    h = [i for i in np.flatnonzero(m.vivo) if i != a][0]
    e, o = m.p.entradas, m.p.oculta
    w1 = m.pesos[h][:e * o]
    assert math.isclose(w1.std(), 1 / math.sqrt(63), rel_tol=0.1)
    assert abs(np.corrcoef(w1, padre_pesos[:e * o])[0, 1]) < 0.1


def test_con_menos_de_150_no_tiene_hijos():
    m = mundo_vacio()
    m.agregar_agente(400.0, 400.0, 0.0, energia=150.0)  # paga vivir y queda en 149,98
    m.paso(decisiones(m))
    assert m.cuentas[C_NACIMIENTOS] == 0 and m.n_vivos == 1


def test_con_el_techo_lleno_no_nace_nadie_y_la_energia_sigue_hasta_200():
    m = mundo_vacio(techo=3)
    for x in (100.0, 300.0, 500.0):
        m.agregar_agente(x, 400.0, 0.0, energia=180.0)
    poner_manzana(m, 100.0, 405.0)
    m.paso(decisiones(m))
    assert m.cuentas[C_NACIMIENTOS] == 0 and m.n_vivos == 3
    assert math.isclose(m.energia[0], 190.0 - VIVIR)


def test_el_techo_corta_los_nacimientos_del_mismo_tick():
    m = mundo_vacio(techo=3)
    for x in (100.0, 300.0):
        m.agregar_agente(x, 400.0, 0.0, energia=180.0)
    m.paso(decisiones(m))
    assert m.cuentas[C_NACIMIENTOS] == 1 and m.n_vivos == 3


def test_muere_de_hambre_con_energia_0_y_de_vejez_a_los_3000():
    m = mundo_vacio()
    a = m.agregar_agente(400.0, 400.0, 0.0, energia=VIVIR)  # paga vivir y queda en 0
    b = m.agregar_agente(500.0, 400.0, 0.0)
    m.edad[b] = 2999
    c = m.agregar_agente(600.0, 400.0, 0.0)
    m.edad[c] = 2998
    m.paso(decisiones(m))
    assert not m.vivo[a] and not m.vivo[b] and m.vivo[c]
    assert m.cuentas[C_HAMBRE] == 1 and m.cuentas[C_VEJEZ] == 1
    assert m.n_vivos == 1


def test_con_menos_de_20_entran_inmigrantes_lejos_de_los_demas():
    m = mundo_vacio(poblacion_min=20, arboles=40)
    m.agregar_agente(400.0, 400.0, 0.0)
    m.paso(decisiones(m))
    assert m.n_vivos == 20 and m.cuentas[C_INMIGRANTES] == 19
    vivos = np.flatnonzero(m.vivo)
    x, y = m.x[vivos], m.y[vivos]
    d = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
    assert d[~np.eye(len(vivos), dtype=bool)].min() > 35
    assert (m.energia[vivos[1:]] == 50.0).all()
    assert np.hypot(x[:, None] - m.arbol_x[None, :], y[:, None] - m.arbol_y[None, :]).min() >= 21
    assert all(m.pesos[i].any() for i in vivos[1:])  # con cerebro al azar


# --- El comienzo -------------------------------------------------------------------------------

def test_el_comienzo_cumple_sus_reglas():
    m = Mundo(P, semilla=3)
    assert m.n_vivos == 100 and m.n_manzanas == 150
    assert m.arbol_en_pie.sum() == 40
    ax, ay = m.arbol_x, m.arbol_y
    assert ((ax >= 30) & (ax <= 930) & (ay >= 30) & (ay <= 770)).all()
    d = np.hypot(ax[:, None] - ax[None, :], ay[:, None] - ay[None, :])
    assert d[~np.eye(40, dtype=bool)].min() >= 50
    x, y = m.x[:100], m.y[:100]
    assert (m.energia[:100] == 50.0).all()
    assert np.hypot(x[:, None] - ax[None, :], y[:, None] - ay[None, :]).min() >= 21
    d = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
    assert d[~np.eye(100, dtype=bool)].min() > 35
    assert np.hypot(m.hacha_x[:, None] - ax[None, :], m.hacha_y[:, None] - ay[None, :]).min() >= 24


def test_la_misma_semilla_arma_el_mismo_mundo_y_otra_no():
    a, b, c = Mundo(P, semilla=4), Mundo(P, semilla=4), Mundo(P, semilla=5)
    for nombre in ("x", "y", "rumbo", "pesos", "arbol_x", "man_x", "hacha_x"):
        assert np.array_equal(getattr(a, nombre), getattr(b, nombre))
    assert not np.array_equal(a.x, c.x)


@pytest.mark.parametrize("herencia", [True, False])
def test_mil_ticks_con_las_redes_no_rompen_ninguna_regla(herencia):
    """Un mundo entero, con las redes al azar: los invariantes de siempre."""
    m = Mundo(P, semilla=2, herencia=herencia)
    for _ in range(1000):
        m.paso()
        assert m.n_vivos == int(m.vivo.sum())
        assert 20 <= m.n_vivos <= 400
    vivos = m.vivo
    assert (m.energia[vivos] > 0).all() and (m.energia[vivos] <= 200).all()
    assert (m.edad[vivos] < 3000).all()
    x, y = m.x[vivos], m.y[vivos]
    assert ((x >= 6) & (x <= 954) & (y >= 6) & (y <= 794)).all()
    en_pie = m.arbol_en_pie
    d = np.hypot(x[:, None] - m.arbol_x[None, en_pie], y[:, None] - m.arbol_y[None, en_pie])
    assert d.min() >= 20 - 1e-9
