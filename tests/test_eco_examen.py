"""El examen de cerebros congelados ("El examen", spec ECOSISTEMA_SOLO; QA ECO-05 y la sesión 2 de la fase 0).

Los exámenes de estos tests son chicos (pocos cerebros y pocos ticks), salvo donde se dice.
"""
import math

import numpy as np

from src.eco import examen
from src.eco.cerebro import cerebro_al_azar
from src.eco.mundo import N_CUENTAS, NUNCA, Mundo
from src.eco.parametros import ParametrosEco
from src.eco.programados import POLITICA_RED, RECOLECTOR
from src.eco.vision import desvios_rayos

P = ParametrosEco()
P_CHICO = P._replace(examen_ticks=300)


def pesos_fijos(avanzar=0, girar=0, golpear=0, cuantos=1, p=P):
    """Cerebros que deciden siempre lo mismo: los pesos en 0 y los sesgos de salida eligen."""
    pesos = np.zeros((cuantos, p.n_parametros))
    b2 = p.entradas * p.oculta + p.oculta + p.oculta * p.salidas
    pesos[:, b2 + avanzar] = 1.0           # avanzar: no (0), sí (1)
    pesos[:, b2 + 2 + girar + 1] = 1.0     # girar: izquierda (2), nada (3), derecha (4)
    pesos[:, b2 + 5 + golpear] = 1.0       # golpear: no (5), sí (6)
    return pesos


def al_azar(cuantos, semilla=7, p=P):
    rng = np.random.Generator(np.random.PCG64(semilla))
    return np.array([cerebro_al_azar(rng, p) for _ in range(cuantos)])


# --- Los mapas y los lugares de salida ----------------------------------------------------------

def test_los_4_mapas_son_fijos_y_cumplen_las_reglas_del_mundo():
    mapas = examen.mapas_examen(P)
    assert len(mapas) == 4
    for m, (ax, ay, hx, hy, mx, my) in enumerate(mapas):
        assert len(ax) == 40 and len(hx) == 3 and len(mx) == 70
        assert ax.min() >= 30 and ax.max() <= 930 and ay.min() >= 30 and ay.max() <= 770
        d_arboles = np.hypot(ax[:, None] - ax[None, :], ay[:, None] - ay[None, :]) + np.eye(40) * 1e9
        assert d_arboles.min() >= 50
        assert np.hypot(mx[:, None] - ax[None, :], my[:, None] - ay[None, :]).min() >= 21
        assert np.hypot(hx[:, None] - ax[None, :], hy[:, None] - ay[None, :]).min() >= 24
        # La semilla del mapa los arma: el mismo mundo, sin caché
        otro = Mundo(P._replace(manzanas_inicio=70), semilla=9001 + m, poblacion=0)
        assert np.array_equal(otro.arbol_x, ax) and np.array_equal(otro.man_y[:70], my)
    assert not np.array_equal(mapas[0][0], mapas[1][0])


def test_el_lugar_de_salida_es_un_lugar_para_un_agente_y_depende_del_mapa_y_del_cerebro():
    ax, ay = examen.mapas_examen(P)[0][:2]
    lugares = set()
    for k in range(64):
        _rng, x, y, rumbo = examen.salida_examen(P, ax, ay, 0, k)
        assert 6 <= x <= 954 and 6 <= y <= 794 and 0 <= rumbo < 2 * math.pi
        assert np.hypot(ax - x, ay - y).min() >= 21
        lugares.add((x, y))
        assert examen.salida_examen(P, ax, ay, 0, k)[1:] == (x, y, rumbo)
    assert len(lugares) == 64
    assert examen.salida_examen(P, ax, ay, 1, 0)[1:] != examen.salida_examen(P, ax, ay, 0, 0)[1:]


# --- Un episodio --------------------------------------------------------------------------------

def test_el_mismo_cerebro_en_el_mismo_lugar_juega_el_mismo_episodio():
    """Lo que da el cerebro k no depende de los otros cerebros de la muestra."""
    a, b, c = al_azar(3)
    m1 = examen.examinar_cerebros(P_CHICO, np.array([a, b]))
    m2 = examen.examinar_cerebros(P_CHICO, np.array([a, c]))
    assert np.array_equal(m1[0], m2[0])
    assert not np.array_equal(m1[1], m2[1])


def test_quieto_solo_paga_vivir_y_el_balance_cierra():
    m = examen.examinar_cerebros(P_CHICO, pesos_fijos(cuantos=3))
    e = m.reshape(-1, examen.N_MEDIDAS)
    assert (e[:, examen.M_TICKS_VIVO] == 300).all()
    assert (e[:, examen.M_GOLPES] == 0).all() and (e[:, examen.M_TICK_HACHA] == -1).all()
    # Come solo si salió con una manzana a menos de 20 px; el balance es lo comido menos vivir
    balance = 10 * e[:, examen.M_MANZANAS] - 0.02 * 300
    assert np.allclose(e[:, examen.M_BALANCE], balance)
    assert np.allclose(e[:, examen.M_ENERGIA], np.minimum(100 + balance, 200))


def test_si_muere_el_resto_del_episodio_cuenta_como_nada():
    """Sin manzanas ni hachas: avanzando, girando y golpeando siempre (0,095 por tick) muere a los ~1.050."""
    p = P._replace(examen_manzanas=0, hachas=0)
    m = examen.examinar_cerebros(p, pesos_fijos(avanzar=1, girar=1, golpear=1, p=p))
    for e in m[0]:
        vivio = int(e[examen.M_TICKS_VIVO])
        assert 1000 < vivio < 1100
        assert e[examen.M_ENERGIA] <= 0
        assert e[examen.M_MANZANAS] == 0
        assert math.isclose(e[examen.M_BALANCE], e[examen.M_ENERGIA] - 100, abs_tol=1e-9)
        # Un golpe cada 10 ticks, desde el primero, hasta que murió
        assert e[examen.M_GOLPES] == (vivio - 1) // 10 + 1


def _jugar_a_mano(manzanas, suelta, ticks=1):
    """Un agente quieto en (400, 400), sin árboles ni hachas, con estas manzanas. Devuelve las que quedan."""
    p = P._replace(arboles=0, hachas=0, examen_ticks=ticks)
    co, so = desvios_rayos(p)
    man_x = np.zeros(64)
    man_y = np.zeros(64)
    man_suelta = np.zeros(64, dtype=np.bool_)
    for i, (mx, my) in enumerate(manzanas):
        man_x[i], man_y[i], man_suelta[i] = mx, my, suelta[i]
    medidas = np.zeros(examen.N_MEDIDAS)
    vacio_f = np.zeros(0)
    _t, n_man, _cursor, terminado = examen._jugar(
        0, p, co, so, np.zeros((200, 240), dtype=np.int16), POLITICA_RED, pesos_fijos(p=p)[0],
        np.zeros(p.entradas), np.zeros(p.oculta), np.array([400.0]), np.array([400.0]), np.array([0.0]),
        np.array([100.0]), np.zeros(1, dtype=np.int64), np.zeros(1, dtype=np.bool_), np.zeros(1, dtype=np.bool_),
        np.array([NUNCA]), np.ones(1, dtype=np.bool_), np.zeros(1, dtype=np.bool_), vacio_f, vacio_f,
        np.zeros(0, dtype=np.bool_), np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), man_x, man_y,
        man_suelta, len(manzanas), vacio_f, vacio_f, np.random.default_rng(1).random(4096), 0,
        np.zeros(N_CUENTAS, dtype=np.int64), medidas, np.zeros((0, 3)))
    assert terminado
    return [(man_x[i], man_y[i], man_suelta[i]) for i in range(n_man)], medidas


def test_la_manzana_comida_que_aparecio_sola_reaparece_lejos_del_agente():
    quedan, medidas = _jugar_a_mano([(410.0, 400.0)], [False])
    assert medidas[examen.M_MANZANAS] == 1
    assert len(quedan) == 1
    x, y, suelta = quedan[0]
    assert not suelta and math.hypot(x - 400, y - 400) > 35


def test_la_que_solto_un_arbol_no_reaparece():
    quedan, medidas = _jugar_a_mano([(410.0, 400.0), (700.0, 700.0)], [True, False])
    assert medidas[examen.M_MANZANAS] == 1
    assert quedan == [(700.0, 700.0, False)]


def test_el_giro_hacia_la_manzana_separa_al_recolector_del_que_no_gira():
    """El recolector gira hacia cada manzana a un costado (salvo cuando chocó); el que nunca gira, nunca."""
    rec = examen.examinar_cerebros(P_CHICO, np.zeros((4, P.n_parametros)), RECOLECTOR)
    recto = examen.examinar_cerebros(P_CHICO, pesos_fijos(avanzar=1, cuantos=4))
    r_rec = examen.resumir(rec, P_CHICO)
    r_recto = examen.resumir(recto, P_CHICO)
    assert r_rec["examen_costado"] > 100 and r_rec["examen_giro"] > 0.9
    assert r_recto["examen_costado"] > 0 and r_recto["examen_giro"] == 0


# --- El resumen y las filas ---------------------------------------------------------------------

def test_el_resumen_es_por_1000_ticks_y_suma_las_proporciones():
    p = P._replace(examen_ticks=500, examen_mapas=2)
    m = np.zeros((2, 2, examen.N_MEDIDAS))
    m[:, :, examen.M_TICK_HACHA] = -1
    m[0, 0, [examen.M_MANZANAS, examen.M_COSTADO, examen.M_GIRO, examen.M_ARBOLES]] = [4, 10, 9, 2]
    m[1, 1, [examen.M_MANZANAS, examen.M_COSTADO, examen.M_GIRO, examen.M_TICK_HACHA]] = [2, 30, 1, 77]
    m[1, 1, [examen.M_GOLPES_HACHA, examen.M_GOLPES_HACHA_ARBOL, examen.M_BALANCE]] = [8, 2, -20.0]
    r = examen.resumir(m, p)
    assert r["examen_cerebros"] == 2
    assert math.isclose(r["examen_manzanas"], (4 + 2) / 4 * 2)      # por episodio, sobre 0,5 (500 ticks)
    assert math.isclose(r["examen_giro"], 10 / 40) and r["examen_costado"] == 40
    assert r["examen_hacha"] == 0.25
    assert math.isclose(r["examen_arboles"], 2 / 4 * 2)
    assert r["examen_precision"] == 0.25 and r["examen_golpes_hacha"] == 8
    assert math.isclose(r["examen_balance"], -20 / 4 * 2)


def test_sin_golpes_con_el_hacha_la_precision_queda_vacia():
    m = np.zeros((1, 4, examen.N_MEDIDAS))
    r = examen.resumir(m, P)
    assert r["examen_precision"] == "" and r["examen_giro"] == "" and r["examen_golpes_hacha"] == 0
    vacio = examen.resumir(np.zeros((0, 4, examen.N_MEDIDAS)), P)
    assert vacio["examen_cerebros"] == 0 and vacio["examen_manzanas"] == ""


def test_examinar_toma_64_al_azar_entre_los_vivos_y_no_toca_el_azar_de_la_corrida():
    p = P._replace(examen_ticks=20)
    mundo = Mundo(p, semilla=3)
    for _ in range(5):
        mundo.paso()
    antes = (mundo.rng.bit_generator.state, mundo.azar.copy(), mundo.estado.copy(), mundo.pesos.copy(),
             mundo.x.copy(), mundo.energia.copy(), mundo.man_x.copy(), mundo.arbol_en_pie.copy())
    resumen, filas = examen.examinar(mundo, "evolucion")
    despues = (mundo.rng.bit_generator.state, mundo.azar, mundo.estado, mundo.pesos, mundo.x, mundo.energia,
               mundo.man_x, mundo.arbol_en_pie)
    assert antes[0] == despues[0]
    for a, b in zip(antes[1:], despues[1:]):
        assert np.array_equal(a, b)
    assert resumen["examen_cerebros"] == 64 and len(filas) == 64 * 4
    assert [f[4] for f in filas[:5]] == [0, 0, 0, 0, 1] and [f[5] for f in filas[:5]] == [0, 1, 2, 3, 0]
    assert filas[0][:4] == [3, "evolucion", 1, 5]
    assert len(filas[0]) == len(examen.COLUMNAS_EXAMEN)
    # El mismo examen otra vez, lo mismo
    assert examen.examinar(mundo, "evolucion") == (resumen, filas)


def test_con_menos_de_64_vivos_examina_a_todos():
    p = P._replace(examen_ticks=10, poblacion_inicio=12, poblacion_min=0)
    resumen, filas = examen.examinar(Mundo(p, semilla=1), "evolucion")
    assert resumen["examen_cerebros"] == 12 and len(filas) == 12 * 4


def test_con_otro_rebrote_el_arbol_vuelve_a_sus_n_ticks_en_la_corrida_y_a_los_300_en_el_examen(monkeypatch):
    """`--rebrote N` (decisión 30) cambia el rebrote de la corrida, no el del examen: si no, cambiarían el examen y su
    piso (LEC-041)."""
    p = P._replace(examen_ticks=10, poblacion_inicio=12, poblacion_min=0, rebrote=100)
    mundo = Mundo(p, semilla=1)
    mundo.arbol_en_pie[0] = False  # el árbol 0, cortado en el tick 0
    mundo.arbol_cortado[0] = 0
    for _ in range(99):
        mundo.paso()
    assert not mundo.arbol_en_pie[0]
    mundo.paso()
    assert mundo.arbol_en_pie[0]
    # El examen juega con los parámetros de la corrida, salvo el rebrote
    recibidos = []
    real = examen.examinar_cerebros
    monkeypatch.setattr(examen, "examinar_cerebros", lambda q, *resto: recibidos.append(q) or real(q, *resto))
    examen.examinar(mundo, "evolucion")
    assert recibidos == [p._replace(rebrote=P.rebrote)]
