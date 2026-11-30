"""El diagnóstico de la evolución, `mediciones/diagnostico_eco.py` (decisión 23 del spec ECOSISTEMA_SOLO).

Que el tick medido sea el de `Mundo.paso` y que sus cuentas cierren, y que el examen en otros mapas sea el examen con
los mapas del examen. El mundo de la pregunta b vuelve en la lectura de PPO (decisión 26).
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

from src.eco import examen as ex
from src.eco.cerebro import cerebro_al_azar
from src.eco.mundo import C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, Mundo

RAIZ = Path(__file__).resolve().parent.parent
# En sys.modules antes de cargarlo: sus kernels van al caché de numba con el nombre del módulo; sin él, con "<dynamic>",
# y la próxima corrida que los lee del caché falla (sesión 6)
if "diagnostico_eco" not in sys.modules:
    _spec = importlib.util.spec_from_file_location("diagnostico_eco", RAIZ / "mediciones" / "diagnostico_eco.py")
    sys.modules["diagnostico_eco"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["diagnostico_eco"])
de = sys.modules["diagnostico_eco"]
P = de.P


def _taladores(semilla=3):
    """Un mundo donde todos avanzan, giran a la izquierda y golpean siempre, con el hacha y con los árboles con un
    golpe "de antes": hay golpes en árboles, cortes y manzanas de árbol de todos los orígenes."""
    mundo = Mundo(P, semilla=semilla)
    vivos = np.flatnonzero(mundo.vivo)
    b2 = P.entradas * P.oculta + P.oculta + P.oculta * P.salidas  # los sesgos de las 7 salidas
    mundo.pesos[vivos] = 0.0
    mundo.pesos[vivos, b2 + 1] = 1.0   # avanzar
    mundo.pesos[vivos, b2 + 2] = 1.0   # girar a la izquierda
    mundo.pesos[vivos, b2 + 6] = 1.0   # golpear
    mundo.hacha[vivos] = True
    mundo.arbol_golpes[:] = 1
    return mundo


def test_el_tick_medido_es_el_del_mundo_y_sus_cuentas_cierran():
    medido, ref = _taladores(), _taladores()
    med = de.Medidor(medido, 400)
    for _ in range(400):
        de.paso_medido(medido, med)
        ref.paso()
    assert de.diferencias(medido, ref) == []
    assert not med.errores.any()
    total = med.cuenta[:med.siguiente].sum(axis=0)
    assert total[de.A_GOLPES] == ref.cuentas[C_GOLPES]
    assert total[de.A_GOLPES_HACHA_ARBOL] == ref.cuentas[C_GOLPES_ARBOL]
    assert total[de.A_CORTES] == ref.cuentas[C_CORTADOS] == med.n_ev[0]
    # Que el caso esté ejercitado (LEC-029): cortes y manzanas de cada origen
    assert ref.cuentas[C_CORTADOS] > 0
    for origen in (de.A_SOLA, de.A_PROPIA, de.A_AJENA, de.A_DUDOSA, de.A_FOTO):
        assert total[origen] > 0
    assert med.siguiente > P.techo  # nacieron y tienen su número


def test_la_comparacion_de_mundos_ve_otra_semilla():
    m1, m2 = Mundo(P, semilla=3), Mundo(P, semilla=4)
    assert "x" in de.diferencias(m1, m2)


def test_examinar_en_con_los_mapas_del_examen_es_el_examen():
    rng = np.random.Generator(np.random.PCG64(5))
    pesos = np.array([cerebro_al_azar(rng, P) for _ in range(2)])
    mapas = de.mapas_mundo("A", None)
    assert np.array_equal(de.examinar_en(P, pesos, mapas), ex.examinar_cerebros(P, pesos))
    # Y la salida con todos en pie es la del examen
    ax, ay = mapas[0][0], mapas[0][1]
    _r, x, y, rumbo = de.salida_en(P, ax, ay, mapas[0][2], 0, 1)
    _r2, x2, y2, rumbo2 = ex.salida_examen(P, ax, ay, 0, 1)
    assert (x, y, rumbo) == (x2, y2, rumbo2)


def test_el_mundo_c_completa_hasta_70_y_el_b_deja_lo_de_la_foto():
    mundo = Mundo(P, semilla=7, poblacion=0)
    en_pie = mundo.arbol_en_pie.copy()
    en_pie[::3] = False
    foto = {"semilla": 7, "tick": 100, "arbol_x": mundo.arbol_x, "arbol_y": mundo.arbol_y, "arbol_en_pie": en_pie,
            "hacha_x": mundo.hacha_x, "hacha_y": mundo.hacha_y, "manzana_x": mundo.man_x[:10],
            "manzana_y": mundo.man_y[:10]}
    b = de.mapas_mundo("B", foto)
    c = de.mapas_mundo("C", foto)
    assert len(b) == len(c) == P.examen_mapas
    assert b[0][5].shape[0] == 10 and c[0][5].shape[0] == P.examen_manzanas
    assert np.array_equal(c[0][5][:10], foto["manzana_x"])
    assert np.array_equal(b[0][2], en_pie) and np.array_equal(c[0][2], en_pie)


def test_con_tanda_las_fotos_de_ppo_salen_de_otras_carpetas():
    """--tanda (sesión 9): la carpeta de cada foto, con la semilla en lugar de {s}; sin --tanda, la de siempre. Con la
    evolución no va: su pregunta c lee la semilla 2 de --raiz."""
    assert de.carpeta_corrida(3, "ppo", "results") == str(Path("results") / "eco_s3_ppo")
    assert de.carpeta_corrida(3, "ppo", "results", "results/eco_s{s}_ppo_techo150") == "results/eco_s3_ppo_techo150"
    with pytest.raises(SystemExit):
        de.main(["--tanda", "results/eco_s{s}_evolucion"])
