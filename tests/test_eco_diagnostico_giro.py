"""El diagnóstico del giro, `mediciones/diagnostico_giro.py` (decisión 32 del spec ECOSISTEMA_SOLO).

Que la copia del examen sea el examen y que sus filas cierren contra él (el control puede fallar, LEC-029), que la fila
de un tick diga lo que ve y lo que decide, y que el resumen cuente cada grupo.
"""
import csv
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from src.eco import examen as ex
from src.eco.cerebro import cerebro_al_azar
from src.eco.corrida import _redondear
from src.eco.programados import POLITICA_SORTEO
from src.eco.vision import T_ARBOL, T_MANZANA

RAIZ = Path(__file__).resolve().parent.parent
# En sys.modules antes de cargarlo, como diagnostico_eco: sus kernels van al caché de numba con el nombre del módulo
if "diagnostico_giro" not in sys.modules:
    _spec = importlib.util.spec_from_file_location("diagnostico_giro", RAIZ / "mediciones" / "diagnostico_giro.py")
    sys.modules["diagnostico_giro"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["diagnostico_giro"])
dg = sys.modules["diagnostico_giro"]
de = dg.de
P = dg.P


def _examen_csv(carpeta, medidas, tick):
    """Un examen.csv como el de la corrida, con las filas de esas medidas."""
    with open(carpeta / "examen.csv", "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(ex.COLUMNAS_EXAMEN)
        for fila in ex.filas_examen(medidas, 1, "ppo", True, tick):
            escritor.writerow(_redondear(fila))


def test_la_copia_del_examen_es_el_examen_y_sus_filas_cierran(tmp_path):
    rng = np.random.Generator(np.random.PCG64(5))
    pesos = np.array([cerebro_al_azar(rng, P) for _ in range(2)])
    medidas, filas = dg.examinar_giro(P, pesos)
    assert np.array_equal(medidas, ex.examinar_cerebros(P, pesos, POLITICA_SORTEO))
    _examen_csv(tmp_path, medidas, 0)
    filas_csv = de.leer_examen_tick(str(tmp_path), 0)
    assert dg.controlar(medidas, filas, filas_csv, 1, 0) == 2 * P.examen_mapas
    # Que el caso esté ejercitado (LEC-029): ticks a un costado, las tres decisiones, otra adelante, un árbol a la vista
    f = filas[:, 2:]
    assert f.shape[0] == medidas[:, :, ex.M_COSTADO].sum() > 0
    assert set(f[:, dg.R_DECISION]) == {-1.0, 0.0, 1.0}
    assert (f[:, dg.R_CENTRO] > f[:, dg.R_DISTANCIA]).any() and (f[:, dg.R_CENTRO] == -1).any()
    assert (f[:, dg.R_ARBOL] >= 0).any()
    assert ((f[:, dg.R_P_HACIA] > 0) & (f[:, dg.R_P_HACIA] + f[:, dg.R_P_NADA] < 1)).all()
    # El control puede fallar: una decisión cambiada en las filas, o un costado cambiado en examen.csv
    otras = filas.copy()
    otras[np.flatnonzero(otras[:, 2 + dg.R_DECISION] == 1)[0], 2 + dg.R_DECISION] = 0
    with pytest.raises(AssertionError):
        dg.controlar(medidas, otras, filas_csv, 1, 0)
    filas_csv[3]["costado"] += 1
    with pytest.raises(AssertionError):
        dg.controlar(medidas, filas, filas_csv, 1, 0)


def _entradas(choco):
    """Una manzana en el rayo 2 (a la izquierda, a 52,5°) a 60 px, otra en el rayo 6 (del centro) a 90, un árbol en el
    rayo 9 a 30, con el hacha."""
    e = np.zeros(P.entradas)
    e[2 * P.tipos + T_MANZANA] = 1.0 - 60 / P.alcance
    e[6 * P.tipos + T_MANZANA] = 1.0 - 90 / P.alcance
    e[9 * P.tipos + T_ARBOL] = 1.0 - 30 / P.alcance
    nv = P.rayos * P.tipos
    e[nv + 1] = 1.0
    e[nv + 2] = 1.0 if choco else 0.0
    return e


def test_la_fila_de_un_tick_dice_lo_que_ve_y_lo_que_decide():
    salidas = np.array([0.0, 0.0, 1.0, 0.0, -1.0, 0.0, 0.0])  # girar: la izquierda es la más alta
    total = math.exp(1.0) + 1.0 + math.exp(-1.0)
    fila = np.zeros(dg.N_R)
    dg._fila(P, _entradas(False), salidas, 7, 2, 1.0 - 60 / P.alcance, -1, -1, fila)
    assert list(fila[:dg.R_P_HACIA]) == [7, 2, 60, 90, 30, 1, 0, 1, 1, 1]
    assert fila[dg.R_P_HACIA] == pytest.approx(math.exp(1.0) / total)
    assert fila[dg.R_P_NADA] == pytest.approx(1.0 / total)
    # Si sigue derecho, la decisión es 0; si chocó, el recolector gira a la derecha: al otro lado
    dg._fila(P, _entradas(True), salidas, 8, 2, 1.0 - 60 / P.alcance, -1, 0, fila)
    assert fila[dg.R_DECISION] == 0 and fila[dg.R_CHOCO] == 1 and fila[dg.R_RECOLECTOR] == -1
    assert fila[dg.R_MAS_ALTA] == 1


def _f(rayo, distancia, decision, centro=-1, arbol=-1, hacha=0, choco=0):
    f = np.zeros(dg.N_R)
    f[[dg.R_RAYO, dg.R_DISTANCIA, dg.R_DECISION, dg.R_CENTRO, dg.R_ARBOL, dg.R_HACHA, dg.R_CHOCO]] = \
        rayo, distancia, decision, centro, arbol, hacha, choco
    f[dg.R_P_HACIA] = 0.5
    return f


def test_el_resumen_cuenta_cada_grupo():
    f = np.array([
        _f(4, 30, 0),                    # 22,5° a 30 px: la pasa a 11,5 px, al paso
        _f(0, 120, 1, centro=140),       # 82,5° a la izquierda, con otra adelante
        _f(11, 60, -1, hacha=1),         # 82,5° a la derecha, con el hacha
        _f(8, 100, 1, arbol=50),         # 37,5° a 100 px, con un árbol más cerca, sin motivo
    ])
    assert list(dg.motivos(f)) == ["al paso", "adelante", "hacha", "ninguno"]
    filas = {(r["grupo"], r["valor"]): r for r in dg.resumir(1, "vuelta2", f)}
    todo = filas[("todo", "")]
    assert (todo["ticks"], todo["giro"], todo["nada"], todo["otro"], todo["p_hacia"]) == (4, 0.5, 0.25, 0.25, 0.5)
    assert filas[("angulo", "82.5")]["ticks"] == 2 and filas[("angulo", "52.5")]["ticks"] == 0
    assert filas[("distancia", "100-150")]["ticks"] == 2 and filas[("distancia", "100-150")]["giro"] == 1.0
    assert filas[("angulo_distancia", "82.5 100-150")]["ticks"] == 1
    assert filas[("al_paso", "si")]["ticks"] == 1 and filas[("adelante", "si")]["ticks"] == 1
    assert filas[("hacha_arbol", "sin el hacha, arbol antes")]["ticks"] == 1
    assert filas[("lado", "izquierda")]["parte"] == 0.5
    # Un grupo sin ticks deja las proporciones vacías
    assert filas[("choco", "si")]["ticks"] == 0 and filas[("choco", "si")]["giro"] == ""
