"""PPO, el segundo aprendiz ("PPO (fase 3)", spec ECOSISTEMA_SOLO; QA ECO-05 en PPO).

La red de torch contra `cerebro.decidir`, la recompensa y los episodios, GAE con un caso armado a mano, la
reproducibilidad y la foto con el cerebro compartido. Las corridas usan tandas de 64 ticks y minilotes de 512, para
que aprenda varias veces en pocos ticks; la reproducibilidad de 20.000 ticks con la tanda del spec se corre con el
comando (en la bitácora del spec).
"""
import csv
import importlib.util
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

import ecosistema
from src.eco import examen as ex
from src.eco.cerebro import cerebro_al_azar, decidir, sortear
from src.eco.corrida import _redondear, correr, leer_foto
from src.eco.mundo import E_MANZANAS, Mundo
from src.eco.parametros import ParametrosEco
from src.eco.ppo import GRUPOS, PPO, Red, gae, pesos_a_red, red_a_pesos
from src.eco.programados import POLITICA_RED, POLITICA_SORTEO
from src.eco.visor import Visor

# Como en test_eco_diagnostico: en sys.modules antes de cargarlo, por el caché de numba
if "diagnostico_eco" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "diagnostico_eco", Path(__file__).resolve().parent.parent / "mediciones" / "diagnostico_eco.py")
    sys.modules["diagnostico_eco"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["diagnostico_eco"])
diagnostico = sys.modules["diagnostico_eco"]

P = ParametrosEco()
E, O, S = P.entradas, P.oculta, P.salidas
# Filas y fotos cada 500 ticks, un examen chico, y tandas cortas: aprende 23 veces en 1.500 ticks
P_PPO = P._replace(examen_cada=500, foto_cada=1000, examen_cerebros=4, examen_ticks=100, ppo_tanda=64,
                   ppo_minilote=512)
TICKS = 1500


def _sin_salida(_texto):
    return None


def _filas(ruta):
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.reader(archivo))


@pytest.fixture(scope="module")
def corridas(tmp_path_factory):
    """Tres corridas de PPO de 1.500 ticks: dos con la semilla 1 y una con la 2."""
    raiz = tmp_path_factory.mktemp("ppo")
    return {nombre: correr(semilla, ticks=TICKS, salida=str(raiz / nombre), p=P_PPO, aprendiz="ppo",
                           eco=_sin_salida)
            for nombre, semilla in (("a", 1), ("b", 1), ("c", 2))}


# --- La red ---

def test_la_red_de_torch_con_la_salida_mas_alta_decide_lo_mismo_que_cerebro_decidir():
    rng = np.random.default_rng(3)
    oculta = np.zeros(O)
    red = Red(P)
    for _ in range(20):
        pesos = cerebro_al_azar(rng, P)
        pesos[E * O:E * O + O] = rng.normal(0, 0.1, O)  # sesgos distintos de cero, para probarlos
        pesos[-S:] = rng.normal(0, 0.1, S)
        pesos_a_red(red, pesos, P)
        assert np.array_equal(red_a_pesos(red), pesos)
        x = np.where(rng.random((50, E)) < 0.3, rng.random((50, E)), 0.0)  # como las de verdad: muchos ceros
        with torch.no_grad():
            logits, valor = red(torch.from_numpy(x))
        assert not valor.any()  # el valor arranca en 0
        mas_alta = [logits[:, a:b].argmax(dim=1).numpy() for a, b in GRUPOS]
        for i in range(x.shape[0]):
            assert decidir(pesos, x[i], oculta, P) == (mas_alta[0][i], mas_alta[1][i] - 1, mas_alta[2][i])


def test_sortear_sigue_el_softmax_de_cada_grupo():
    """La política de PPO en el examen y en el mundo de su foto (decisión 27): con 20.000 sorteos, las frecuencias de
    cada grupo son las del softmax de sus salidas."""
    rng = np.random.default_rng(5)
    pesos = cerebro_al_azar(rng, P)
    pesos[-S:] = [0.3, -0.2, 1.0, 0.0, -1.0, -0.5, 0.4]  # los sesgos de salida; la red, en cero, no los toca
    pesos[:E * O] = 0.0
    salidas = np.zeros(S)
    cuentas = np.zeros(S)
    for u in rng.random((20000, 3)):
        av, gi, go = sortear(pesos, np.zeros(E), np.zeros(O), salidas, P, u)
        cuentas[av] += 1
        cuentas[2 + gi + 1] += 1
        cuentas[5 + go] += 1
    for a, b in GRUPOS:
        esperado = np.exp(pesos[-S:][a:b]) / np.exp(pesos[-S:][a:b]).sum()
        np.testing.assert_allclose(cuentas[a:b] / 20000, esperado, atol=0.012)


def test_el_examen_sorteando_repite_y_con_salidas_marcadas_es_el_de_la_salida_mas_alta():
    """El mismo cerebro en el mismo lugar juega el mismo episodio sorteando, y otro que con la salida más alta. El control
    que puede fallar: con las salidas multiplicadas por 10⁹, sortear es elegir la más alta, y da su examen (con 1.000
    no alcanza: en 3.600 decisiones hay salidas que difieren en menos de 0,005, y esas se siguen sorteando)."""
    p = P._replace(examen_cerebros=3, examen_ticks=300)
    rng = np.random.default_rng(6)
    pesos = np.array([cerebro_al_azar(rng, p) for _ in range(3)])
    sorteo = ex.examinar_cerebros(p, pesos, POLITICA_SORTEO)
    assert np.array_equal(sorteo, ex.examinar_cerebros(p, pesos, POLITICA_SORTEO))
    assert not np.array_equal(sorteo, ex.examinar_cerebros(p, pesos))
    marcados = pesos.copy()
    marcados[:, E * O + O:] *= 1e9
    assert np.array_equal(ex.examinar_cerebros(p, marcados, POLITICA_SORTEO), ex.examinar_cerebros(p, marcados))


# --- La recompensa y los episodios ---

def test_la_recompensa_es_lo_comido_menos_lo_gastado_sobre_10_y_morir_termina_el_episodio():
    """Una manzana vale +1 también con la energía en el tope; lo que paga por un hijo no cuenta; el que muere termina,
    y el recién nacido que toma su lugar empieza otro episodio."""
    base = dict(arboles=0, hachas=0, manzanas_inicio=0, poblacion_inicio=0, manzanas_tope=0, poblacion_min=0)
    m = Mundo(P._replace(**base), semilla=1, compartido=True)
    come = m.agregar_agente(400.0, 400.0, 0.0, pesos=m.compartido)
    muere = m.agregar_agente(600.0, 400.0, 0.0, energia=0.001, pesos=m.compartido)
    padre = m.agregar_agente(200.0, 400.0, 0.0, energia=160.0, pesos=m.compartido)
    lleno = m.agregar_agente(800.0, 400.0, 0.0, energia=P.energia_max, pesos=m.compartido)
    for a in (come, lleno):
        n = m.n_manzanas
        m.man_x[n], m.man_y[n] = m.x[a], m.y[a]
        m.estado[E_MANZANAS] = n + 1
    alumno = PPO(m, 1)
    m.paso(alumno.decidir)
    alumno.anotar(m)
    avanzar, girar, golpear = alumno.dec
    gasto = P.costo_vivir + P.costo_avanzar * avanzar + P.costo_girar * (girar != 0) + P.costo_golpe * golpear
    r = alumno.recompensa[0]
    assert math.isclose(r[come], (P.energia_manzana - gasto[come]) / 10)
    assert math.isclose(r[lleno], (P.energia_manzana - gasto[lleno]) / 10)
    assert math.isclose(r[padre], -gasto[padre] / 10)
    assert math.isclose(m.energia[padre], 160.0 - gasto[padre] - P.costo_hijo)  # el hijo se pagó
    assert m.vivo[muere] and m.edad[muere] == 0  # el hijo nació en el lugar del que murió
    assert list(alumno.terminado[0, :5]) == [0.0, 1.0, 0.0, 0.0, 1.0]  # el lugar 4 no tuvo a nadie
    assert r[4] == 0.0


def test_gae_con_un_caso_armado_a_mano():
    """El lugar 0 vive los 3 ticks; en el 1, uno muere en el tick 1 y el lugar queda vacío: el valor siguiente de ese
    lugar (el de otro cuerpo) no cuenta."""
    recompensa = np.array([[1.0, 0.2], [0.0, -0.1], [0.5, 0.0]])
    valor = np.array([[0.2, 0.5], [0.3, 0.4], [0.4, 0.0]])
    terminado = np.array([[0.0, 0.0], [0.0, 1.0], [0.0, 1.0]])
    ventajas, retornos = gae(recompensa, valor, terminado, np.array([0.6, 0.9]), gamma=0.5, lam=0.5)
    # Lugar 0: δ2 = 0,5 + 0,5·0,6 − 0,4 = 0,4; δ1 = 0 + 0,5·0,4 − 0,3 = −0,1, A1 = −0,1 + 0,25·0,4 = 0;
    # δ0 = 1 + 0,5·0,3 − 0,2 = 0,95, A0 = 0,95 + 0,25·0 = 0,95
    # Lugar 1: A2 = 0; δ1 = −0,1 − 0,4 = −0,5 (termina); δ0 = 0,2 + 0,5·0,4 − 0,5 = −0,1, A0 = −0,1 + 0,25·(−0,5)
    np.testing.assert_allclose(ventajas, [[0.95, -0.225], [0.0, -0.5], [0.4, 0.0]], atol=1e-12)
    np.testing.assert_allclose(retornos, ventajas + valor, atol=1e-12)


# --- La corrida ---

def test_la_misma_semilla_da_los_mismos_csv_byte_a_byte(corridas):
    """ECO-05 en PPO. El control que puede fallar: otra semilla da otra corrida, y el cerebro aprendió (cambió)."""
    for nombre in ("corrida.csv", "examen.csv"):
        with open(os.path.join(corridas["a"], nombre), "rb") as fa, open(os.path.join(corridas["b"], nombre), "rb") as fb:
            assert fa.read() == fb.read()
    a = _filas(os.path.join(corridas["a"], "corrida.csv"))
    c = _filas(os.path.join(corridas["c"], "corrida.csv"))
    assert a[-1][4:] != c[-1][4:]
    final = leer_foto(os.path.join(corridas["a"], "foto_ultima.npz"))["pesos"][0]
    inicial = Mundo(P_PPO, semilla=1, compartido=True).compartido
    assert not np.allclose(final, inicial)
    with open(os.path.join(corridas["a"], "log.txt"), encoding="utf-8") as archivo:
        assert f"PPO: {TICKS // P_PPO.ppo_tanda} actualizaciones" in archivo.read()


def test_el_examen_de_ppo_es_el_cerebro_compartido_en_todos_los_lugares(corridas):
    """En examen.csv, sorteando (el del criterio), y en examen_mas_alta.csv, con la salida más alta (decisión 27)."""
    for nombre in ("examen.csv", "examen_mas_alta.csv"):
        filas = _filas(os.path.join(corridas["a"], nombre))
        col = filas[0]
        por_tick = {}
        for f in filas[1:]:
            por_tick.setdefault(f[col.index("tick")], set()).add(f[col.index("cerebro")])
        assert por_tick == {str(t): {"0", "1", "2", "3"} for t in range(0, TICKS + 1, 500)}
        assert {f[col.index("aprendiz")] for f in filas[1:]} == {"ppo"}
    assert not os.path.exists(os.path.join(correr(1, ticks=10, salida=os.path.join(corridas["a"], "evo"), p=P_PPO,
                                                  eco=_sin_salida), "examen_mas_alta.csv"))
    # Con menos vivos que lugares, igual los 4
    m = Mundo(P_PPO, semilla=1, compartido=True, poblacion=2)
    resumen, _filas_examen = ex.examinar(m, "ppo")
    assert resumen["examen_cerebros"] == P_PPO.examen_cerebros


def test_sin_herencia_va_solo_con_la_evolucion(tmp_path):
    with pytest.raises(ValueError):
        correr(1, ticks=10, herencia=False, salida=str(tmp_path / "x"), p=P_PPO, aprendiz="ppo", eco=_sin_salida)
    with pytest.raises(SystemExit):
        ecosistema.main(["--aprendiz", "ppo", "--sin-herencia", "--ticks", "10", "--salida", str(tmp_path / "y")])


# --- La foto ---

def test_la_foto_de_ppo_guarda_el_cerebro_compartido(corridas):
    """Una sola fila de pesos. La leen `Mundo.desde_foto` (todos con ese cerebro, y el hijo también, y sortean),
    `muestra_examen` del diagnóstico (en los lugares del examen) y el visor. El control: ese cerebro, en el examen, da
    las filas de examen.csv (sorteando) y de examen_mas_alta.csv del tick de la foto."""
    foto = leer_foto(os.path.join(corridas["a"], "foto_ultima.npz"))
    assert str(foto["aprendiz"]) == "ppo" and int(foto["tick"]) == TICKS
    assert foto["pesos"].shape == (1, P.n_parametros) and foto["vivos"].shape[0] > 1
    cerebro = foto["pesos"][0]

    m = Mundo.desde_foto(foto, semilla=7, p=P_PPO)
    assert np.array_equal(m.compartido, cerebro)
    assert all(np.array_equal(m.pesos[a], cerebro) for a in np.flatnonzero(m.vivo))
    padre = int(np.flatnonzero(m.vivo)[0])
    m.energia[padre] = P.energia_max
    antes = m.vivo.copy()
    m.paso()
    nuevos = np.flatnonzero(m.vivo & ~antes)
    assert nuevos.size >= 1 and all(np.array_equal(m.pesos[h], cerebro) for h in nuevos)
    # Sortean: alguna decisión no es la de la salida más alta
    oculta = np.zeros(O)
    mas_alta = [decidir(m.pesos[a], m.entradas[a], oculta, P)[1] for a in antes.nonzero()[0]]
    assert mas_alta != list(m.dec_girar[antes])

    pesos = diagnostico.muestra_examen(foto, P_PPO)
    assert pesos.shape == (P_PPO.examen_cerebros, P.n_parametros) and (pesos == cerebro).all()
    leidas = {}
    for nombre, politica in (("examen.csv", POLITICA_SORTEO), ("examen_mas_alta.csv", POLITICA_RED)):
        medidas = ex.examinar_cerebros(P_PPO, pesos, politica)
        esperadas = [[str(v) for v in _redondear(f)] for f in ex.filas_examen(medidas, 1, "ppo", True, TICKS)]
        leidas[nombre] = [f for f in _filas(os.path.join(corridas["a"], nombre))[1:] if f[3] == str(TICKS)]
        assert leidas[nombre] == esperadas
    assert leidas["examen.csv"] != leidas["examen_mas_alta.csv"]

    eco = []
    visor = Visor(os.path.join(corridas["a"], "foto_ultima.npz"), P_PPO, semilla=3, eco=eco.append)
    assert visor.quien == "PPO" and "PPO" in eco[0]
    visor.avanzar(50)
    assert visor.mundo.tick == TICKS + 50


def test_el_diagnostico_examina_la_foto_de_ppo_sorteando_y_con_la_salida_mas_alta(corridas):
    """La pregunta b del diagnóstico con una foto de PPO (decisión 26): el cerebro compartido sorteando y con la salida
    más alta, en los mundos A, B y C, con los programados de referencia. Adentro, `diagnostico_b` controla que el mundo
    A dé las filas de examen.csv (sorteando) y de examen_mas_alta.csv; si no, levanta un error. El control puede
    fallar: las filas sorteando contra las del otro CSV."""
    foto = leer_foto(os.path.join(corridas["a"], "foto_ultima.npz"))
    # A los 1.500 ticks quedan más de 70 manzanas, y C las completa hasta 70: se dejan 60 (A no usa las de la foto)
    foto["manzana_x"], foto["manzana_y"] = foto["manzana_x"][:60], foto["manzana_y"][:60]
    eco = []
    episodios, resumenes = diagnostico.diagnostico_b(foto, 1, corridas["a"], eco.append, P_PPO)
    quienes = ["cerebros", "cerebros_mas_alta", "recolector", "talador", "azar"]
    assert [(r["mundo"], r["quien"]) for r in resumenes] == [(m, q) for m in diagnostico.MUNDOS for q in quienes]
    assert [t for t in eco if "control (" in t] == [
        f"  b: control ({q}): con los mapas del examen, examinar_en da lo mismo que examinar_cerebros, y el mundo A "
        f"da las {P_PPO.examen_cerebros * P_PPO.examen_mapas} filas de {nombre} del tick {TICKS}"
        for q, nombre in (("cerebros", "examen.csv"), ("cerebros_mas_alta", "examen_mas_alta.csv"))]
    assert len(episodios) == len(diagnostico.MUNDOS) * len(quienes) * P_PPO.examen_cerebros * P_PPO.examen_mapas
    sorteando = [{"cerebro": e[4], "mapa": e[5], **dict(zip(diagnostico.COLUMNAS_EPISODIO, e[6:]))}
                 for e in episodios if e[2] == "A" and e[3] == "cerebros"]
    with pytest.raises(AssertionError):
        diagnostico.control_examen(sorteando, diagnostico.leer_examen_tick(corridas["a"], TICKS, "examen_mas_alta.csv"),
                                   1, TICKS)
