"""Los programados de la calibración y `--calibrar` ("La calibración (fase 0)", spec ECOSISTEMA_SOLO; QA ECO-07).

Los programados deciden con las 63 entradas: cada test arma lo que ven a mano.
"""
import csv
import os

import numpy as np

import ecosistema
from src.eco.corrida import COLUMNAS_CALIBRACION, calibrar, chequeos_programados
from src.eco.examen import COLUMNAS_RESUMEN
from src.eco.parametros import ParametrosEco
from src.eco.programados import GOLPEA_SIEMPRE, RECOLECTOR, TALADOR, decidir_programado
from src.eco.vision import T_ARBOL, T_HACHA, T_MANZANA, lado_rayo, rayo_mas_cercano

P = ParametrosEco()
NV = P.rayos * P.tipos


def ve(*cosas, hacha=False, choco=False):
    """Las 63 entradas: cada cosa es (rayo, tipo, distancia en px)."""
    e = np.zeros(P.entradas)
    for rayo, tipo, d in cosas:
        e[rayo * P.tipos + tipo] = 1.0 - d / P.alcance
    e[NV] = 0.5
    e[NV + 1] = 1.0 if hacha else 0.0
    e[NV + 2] = 1.0 if choco else 0.0
    return e


def test_el_rayo_mas_cercano_y_su_lado():
    assert rayo_mas_cercano(ve((3, T_MANZANA, 90), (8, T_MANZANA, 40)), T_MANZANA, P)[0] == 8
    assert rayo_mas_cercano(ve((3, T_ARBOL, 20)), T_MANZANA, P) == (-1, 0.0)
    # Con empate, el más cercano al centro: el 5 (centro) antes que el 4 (izquierda), el 6 antes que el 7
    assert rayo_mas_cercano(ve((4, T_MANZANA, 30), (5, T_MANZANA, 30)), T_MANZANA, P)[0] == 5
    assert rayo_mas_cercano(ve((7, T_MANZANA, 30), (6, T_MANZANA, 30)), T_MANZANA, P)[0] == 6
    assert [lado_rayo(r, P) for r in range(12)] == [-1] * 5 + [0, 0] + [1] * 5
    assert lado_rayo(-1, P) == 0


def test_el_recolector_va_hacia_la_manzana_mas_cercana_y_no_golpea():
    assert decidir_programado(RECOLECTOR, ve((2, T_MANZANA, 50), (9, T_MANZANA, 80)), P) == (1, -1, 0)
    assert decidir_programado(RECOLECTOR, ve((10, T_MANZANA, 50)), P) == (1, 1, 0)
    assert decidir_programado(RECOLECTOR, ve((6, T_MANZANA, 50)), P) == (1, 0, 0)
    assert decidir_programado(RECOLECTOR, ve((1, T_ARBOL, 10)), P) == (1, 0, 0)
    # Si chocó, gira a la derecha aunque vea una manzana a la izquierda
    assert decidir_programado(RECOLECTOR, ve((2, T_MANZANA, 50), choco=True), P) == (1, 1, 0)
    # Con el hacha y un árbol al lado, el recolector no golpea
    assert decidir_programado(RECOLECTOR, ve((5, T_ARBOL, 9), hacha=True), P) == (1, 0, 0)


def test_el_talador_busca_el_hacha_y_despues_los_arboles():
    # Sin el hacha: va hacia la más cercana; si no ve ninguna, recolecta
    assert decidir_programado(TALADOR, ve((10, T_HACHA, 100), (2, T_MANZANA, 30)), P) == (1, 1, 0)
    assert decidir_programado(TALADOR, ve((2, T_MANZANA, 30), (6, T_ARBOL, 9)), P) == (1, -1, 0)
    # Con el hacha: un árbol a 12 px o menos, golpea (y sigue hacia él); más lejos, va hacia él sin golpear
    assert decidir_programado(TALADOR, ve((6, T_ARBOL, 12), hacha=True), P) == (1, 0, 1)
    assert decidir_programado(TALADOR, ve((1, T_ARBOL, 9), hacha=True), P) == (1, -1, 1)
    assert decidir_programado(TALADOR, ve((6, T_ARBOL, 15), hacha=True), P) == (1, 0, 0)
    assert decidir_programado(TALADOR, ve((1, T_ARBOL, 60), (9, T_MANZANA, 20), hacha=True), P) == (1, -1, 0)
    # Con el hacha y sin árboles a la vista, recolecta
    assert decidir_programado(TALADOR, ve((9, T_MANZANA, 20), hacha=True), P) == (1, 1, 0)
    # Si chocó, gira a la derecha, salvo pegado a un árbol (golpea)
    assert decidir_programado(TALADOR, ve((1, T_ARBOL, 60), hacha=True, choco=True), P) == (1, 1, 0)
    assert decidir_programado(TALADOR, ve((5, T_ARBOL, 9), hacha=True, choco=True), P) == (1, 0, 1)


def test_golpea_siempre_es_el_talador_que_golpea_en_todos_los_ticks():
    casos = [ve((10, T_HACHA, 100)), ve((2, T_MANZANA, 30)), ve((1, T_ARBOL, 60), hacha=True), ve(choco=True),
             ve((6, T_ARBOL, 12), hacha=True)]
    for e in casos:
        av, gi, go = decidir_programado(GOLPEA_SIEMPRE, e, P)
        assert go == 1 and (av, gi) == decidir_programado(TALADOR, e, P)[:2]


def _resumen(**valores):
    r = {c: 0.0 for c in COLUMNAS_RESUMEN}
    r.update(valores)
    return r


def test_los_chequeos_a_a_d_siguen_sus_condiciones():
    base = {
        "azar": [_resumen(examen_balance=-5.0)] * 5,
        "recolector": [_resumen(examen_manzanas=13.0, examen_balance=20.0)],
        "talador": [_resumen(examen_arboles=3.0, examen_balance=30.0)],
        "golpea_siempre": [_resumen(examen_precision=0.2, examen_balance=10.0)],
    }
    assert [c[3] for c in chequeos_programados(base, P)] == [True, True, True, True]
    mal = dict(base)
    mal["azar"] = [_resumen(examen_balance=-5.0)] * 4 + [_resumen(examen_balance=0.0)]
    mal["recolector"] = [_resumen(examen_manzanas=11.9, examen_balance=20.0)]
    mal["talador"] = [_resumen(examen_arboles=3.0, examen_balance=29.9)]
    mal["golpea_siempre"] = [_resumen(examen_precision="", examen_balance=10.0)]
    assert [c[3] for c in chequeos_programados(mal, P)] == [False, False, False, False]
    # El d, releído por Fer: la precisión debajo de la condicional del criterio 16 (0,50), no de 0,20
    releido = dict(base)
    releido["golpea_siempre"] = [_resumen(examen_precision=0.371, examen_balance=10.0)]
    assert chequeos_programados(releido, P)[3][3]
    releido["golpea_siempre"] = [_resumen(examen_precision=0.5, examen_balance=10.0)]
    assert not chequeos_programados(releido, P)[3][3]


def test_calibrar_deja_una_fila_por_programado_y_juego(tmp_path):
    p = P._replace(examen_cerebros=2, examen_ticks=50)
    chequeos = calibrar(p, salida=str(tmp_path), eco=lambda _texto: None)
    assert [c[0] for c in chequeos] == ["a", "b", "c", "d"]
    with open(os.path.join(tmp_path, "calibracion.csv"), newline="", encoding="utf-8") as archivo:
        filas = list(csv.reader(archivo))
    assert filas[0] == COLUMNAS_CALIBRACION
    assert [f[:2] for f in filas[1:]] == [["azar", str(s)] for s in range(1, 6)] + [
        ["recolector", "1"], ["talador", "1"], ["golpea_siempre", "1"]]
    assert all(f[2] == "2" for f in filas[1:])  # examen_cerebros
    assert "Chequeo d" in (tmp_path / "log.txt").read_text(encoding="utf-8")


def test_el_comando_acepta_calibrar():
    assert ecosistema._argumentos(["--calibrar"]).calibrar
