"""La visión del núcleo nuevo: la grilla y los rayos ("La visión", spec ECOSISTEMA_SOLO; QA ECO-04)."""
import math

import numpy as np

from src.eco.parametros import ParametrosEco
from src.eco.vision import (AGENTE0, ARBOL, MANZANA, T_AGENTE, T_ARBOL, T_MANZANA, T_PARED, desvios_rayos,
                            llenar_grilla, rayos_agente)

P = ParametrosEco()
VACIO_F = np.zeros(0)
VACIO_B = np.zeros(0, dtype=np.bool_)


def _ver(x, y, rumbo, arboles=(), manzanas=(), agentes=(), propio=0, p=P):
    """Las 60 entradas de la visión de un agente en (x, y), con lo que se le ponga alrededor.

    `agentes` son (x, y) de los agentes vivos, con sus números desde 0; `propio` es el número del que ve.
    """
    grilla = np.zeros((int(p.alto / p.celda), int(p.ancho / p.celda)), dtype=np.int16)
    ax = np.array([a[0] for a in arboles], dtype=float)
    ay = np.array([a[1] for a in arboles], dtype=float)
    mx = np.array([m[0] for m in manzanas], dtype=float)
    my = np.array([m[1] for m in manzanas], dtype=float)
    gx = np.array([g[0] for g in agentes], dtype=float)
    gy = np.array([g[1] for g in agentes], dtype=float)
    llenar_grilla(grilla, p, ax, ay, np.ones(len(arboles), dtype=np.bool_), VACIO_F, VACIO_F, mx, my, len(manzanas),
                  gx, gy, np.ones(len(agentes), dtype=np.bool_))
    co, so = desvios_rayos(p)
    salida = np.zeros(p.rayos * p.tipos)
    rayos_agente(grilla, p, co, so, x, y, rumbo, propio, salida)
    return salida.reshape(p.rayos, p.tipos), grilla


def _distancia(valor):
    return (1.0 - valor) * P.alcance


def test_los_rayos_van_de_menos_82_5_a_82_5_grados():
    co, so = desvios_rayos(P)
    angulos = np.degrees(np.arctan2(so, co))
    assert np.allclose(angulos, np.arange(-82.5, 90, 15))


def test_una_manzana_en_la_direccion_del_rayo_de_7_5_grados_la_ve_ese_rayo():
    """ECO-04. A 100 px la ve el rayo 6 (+7,5°) y ningún otro, a 93, 96 o 99 px: el borde de la manzana está
    a 95 px, y la celda de 4 px corre el primer toque hasta 2,8 px (media diagonal). En 2.000 lugares al
    azar dio 96 el 72%, 99 el 25% y 93 el 2%."""
    rng = np.random.default_rng(7)
    for _ in range(200):
        x, y, rumbo = 200 + 400 * rng.random(), 200 + 400 * rng.random(), 2 * math.pi * rng.random()
        ang = rumbo + math.radians(7.5)
        vista, _ = _ver(x, y, rumbo, manzanas=[(x + 100 * math.cos(ang), y + 100 * math.sin(ang))])
        assert vista[6, T_MANZANA] > 0
        assert round(_distancia(vista[6, T_MANZANA]), 6) in (93.0, 96.0, 99.0)
        assert np.count_nonzero(vista) == 1


def test_un_arbol_en_el_medio_tapa_la_manzana():
    """ECO-04: con un árbol en el medio, el rayo ve el árbol (su borde, a ~36 px), no la manzana."""
    x, y, rumbo = 300.0, 400.0, 0.0
    ang = math.radians(7.5)
    direccion = (math.cos(ang), math.sin(ang))
    arbol = (x + 50 * direccion[0], y + 50 * direccion[1])
    manzana = (x + 100 * direccion[0], y + 100 * direccion[1])
    vista, _ = _ver(x, y, rumbo, arboles=[arbol], manzanas=[manzana])
    assert vista[6, T_MANZANA] == 0
    assert 50 - 14 - 3 <= _distancia(vista[6, T_ARBOL]) <= 50 - 14 + 3


def test_el_propio_cuerpo_no_se_ve_y_otro_agente_si():
    """ECO-04. Con los rayos desde el centro (inicio 0), el propio cuerpo no se ve; otro agente, sí."""
    p = P._replace(inicio_rayo=0.0)
    vista, grilla = _ver(480.0, 400.0, 0.0, agentes=[(480.0, 400.0)], propio=0, p=p)
    assert grilla[100, 120] == AGENTE0 + 0
    assert np.count_nonzero(vista) == 0
    ang = math.radians(-7.5)
    otro = (480.0 + 60 * math.cos(ang), 400.0 + 60 * math.sin(ang))
    vista, _ = _ver(480.0, 400.0, 0.0, agentes=[(480.0, 400.0), otro], propio=0, p=p)
    assert vista[5, T_AGENTE] > 0
    assert np.count_nonzero(vista) == 1


def test_afuera_del_mapa_es_pared():
    """De frente al borde izquierdo a 50 px: los rayos del centro ven la pared en la primera muestra afuera."""
    vista, _ = _ver(50.0, 400.0, math.pi)
    # El rayo de ±7,5° sale del mapa cuando d·cos(7,5°) > 50: la primera muestra es la de 51 px
    assert math.isclose(_distancia(vista[5, T_PARED]), 51.0)
    assert math.isclose(_distancia(vista[6, T_PARED]), 51.0)
    # La ven los rayos con cos(desvío) · 150 > 50: los 10 de ±67,5° para adentro
    assert np.count_nonzero(vista[:, T_PARED]) == 10
    assert vista[0, T_PARED] == 0 and vista[11, T_PARED] == 0


def test_sin_nada_a_150_px_todo_da_cero():
    vista, _ = _ver(480.0, 400.0, 1.0)
    assert np.count_nonzero(vista) == 0


def test_la_grilla_estampa_en_orden_y_el_agente_pisa_a_la_manzana():
    """Árboles, hachas, manzanas y agentes: lo último pisa lo anterior."""
    _, grilla = _ver(10.0, 10.0, 0.0, arboles=[(100.0, 100.0)], manzanas=[(300.0, 300.0)],
                     agentes=[(300.0, 300.0)])
    assert grilla[25, 25] == ARBOL
    assert grilla[75, 75] == AGENTE0
    _, grilla = _ver(10.0, 10.0, 0.0, manzanas=[(300.0, 300.0)])
    assert grilla[75, 75] == MANZANA


def test_una_manzana_ocupa_las_celdas_cuyo_centro_queda_adentro():
    """Una manzana de radio 5 en el centro de una celda: esa celda y sus 4 vecinas (a 4 px), no las diagonales."""
    _, grilla = _ver(10.0, 10.0, 0.0, manzanas=[(402.0, 402.0)])
    assert np.count_nonzero(grilla) == 5
    assert grilla[100, 100] == MANZANA and grilla[99, 100] == MANZANA and grilla[100, 101] == MANZANA
