"""El diagnóstico del giro (decisión 32 del spec docs/specs/active/ECOSISTEMA_SOLO.md). Las preguntas, escritas antes de
medir, y lo medido, en docs/qa/AnalisisQA.md#eco-giro.

PPO come lo que pide el criterio, pero gira hacia la manzana que ve a un costado en menos del 0,50 de esos ticks. Para
cada cerebro, el examen (el mundo A: los 4 mapas y los 64 lugares, sorteando con el azar del examen, como `examinar`) se
juega con una copia de `examen._jugar` que, en cada tick con una manzana a un costado, anota una fila: el rayo y la
distancia de la manzana, la más cercana en los 2 rayos del centro, el árbol más cercano, si tiene el hacha y si chocó,
lo que decidió, lo que decidiría con la salida más alta, lo que haría el recolector, y la probabilidad de girar hacia
ella y la de no girar (el softmax del grupo de girar, sin sortear).

Los cerebros, por semilla: el cerebro al azar (`foto_0.npz` de la segunda vuelta, el mismo de la primera) y los del
3.000.000 de la primera vuelta y de la segunda. Escribe en results/eco_diag_giro/, nunca en las carpetas de las tandas.
No cambia src/eco/: usa sus funciones tal cual, con `ParametrosEco()` (el rebrote de 300, como el examen).

El control: por episodio, las filas anotadas dan `costado` y `giro_hacia`, y los 256 episodios dan las filas de
examen.csv del tick de la foto, en la carpeta de la foto. Si no, se corta antes de escribir.

Uso:
    python mediciones/diagnostico_giro.py [--salida results/eco_diag_giro] [--semillas 1,2,3,4,5]
Deja ticks.csv (una fila por tick con una manzana a un costado), resumen.csv (las cuentas de cada pregunta, por semilla
y cerebro) y log.txt, e imprime el SHA-256 de cada CSV.
"""
import argparse
import csv
import math
import os
import sys
import time

import numpy as np
from numba import njit

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "mediciones"))

import diagnostico_eco as de  # noqa: E402
from src.eco import examen as ex  # noqa: E402
from src.eco.cerebro import sortear  # noqa: E402
from src.eco.corrida import leer_foto  # noqa: E402
from src.eco.examen import (M_ARBOLES, M_BALANCE, M_COSTADO, M_ENERGIA, M_GIRO, M_GOLPES, M_GOLPES_HACHA,  # noqa: E402
                            M_GOLPES_HACHA_ARBOL, M_MANZANAS, M_TICK_HACHA, M_TICKS_VIVO)
from src.eco.mundo import (C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, N_CUENTAS, NUNCA, actuar_agente,  # noqa: E402
                           poner_manzana, rebrotar)
from src.eco.programados import POLITICA_SORTEO, RECOLECTOR, decidir_programado  # noqa: E402
from src.eco.vision import (T_ARBOL, T_MANZANA, desvios_rayos, lado_rayo, llenar_grilla, rayo_mas_cercano,  # noqa: E402
                            rayos_agente)

P = de.P
# (nombre, carpeta con {s} en lugar de la semilla, tick de la foto)
CEREBROS = [
    ("azar", "results/eco_s{s}_ppo_techo150_rebrote100", 0),
    ("vuelta1", "results/eco_s{s}_ppo_techo150", 3_000_000),
    ("vuelta2", "results/eco_s{s}_ppo_techo150_rebrote100", 3_000_000),
]

# Las columnas de una fila anotada. Decisión, salida más alta y recolector, respecto del lado de la manzana: 1 hacia,
# 0 no gira, −1 al otro lado. Las distancias, en px (las muestras van cada 3 px); −1 si no hay
R_TICK = 0
R_RAYO = 1
R_DISTANCIA = 2
R_CENTRO = 3        # la manzana más cercana en los 2 rayos del centro
R_ARBOL = 4         # el árbol más cercano, en cualquier rayo
R_HACHA = 5
R_CHOCO = 6
R_DECISION = 7
R_MAS_ALTA = 8
R_RECOLECTOR = 9
R_P_HACIA = 10
R_P_NADA = 11
N_R = 12
COLUMNAS_R = ["tick", "rayo", "distancia", "centro", "arbol", "hacha", "choco", "decision", "mas_alta", "recolector",
              "p_hacia", "p_nada"]
# Las filas de examinar_giro llevan antes el mapa y el lugar
F_MAPA = 0
F_LUGAR = 1
COLUMNAS_TICKS = ["semilla", "cerebro", "mapa", "lugar"] + COLUMNAS_R


@njit(cache=True)
def _distancia(v, p):
    """La distancia de una entrada de visión (1 − d/150), en px enteros; −1 si la entrada es 0."""
    if v <= 0.0:
        return -1.0
    return math.floor(p.alcance * (1.0 - v) + 0.5)


@njit(cache=True)
def _fila(p, entradas, salidas, t, r, v, lado, gi, fila):
    """La fila de un tick con una manzana a un costado (las columnas R_*): la manzana más cercana la ve el rayo r, con la
    entrada v, del lado `lado`, y la decisión sorteada fue `gi`. `salidas` tiene las 7 salidas de la red en ese tick (las
    deja `sortear`)."""
    nv = p.rayos * p.tipos
    n_lado = (p.rayos - p.rayos_centro) // 2
    centro = 0.0
    for rc in range(n_lado, p.rayos - n_lado):
        centro = max(centro, entradas[rc * p.tipos + T_MANZANA])
    arbol = 0.0
    for ra in range(p.rayos):
        arbol = max(arbol, entradas[ra * p.tipos + T_ARBOL])
    # El grupo de girar (izquierda, nada, derecha): el softmax, como `cerebro._elegir`, y la salida más alta, con la
    # regla de `cerebro.decidir` (con empate, la primera)
    y_izq, y_nada, y_der = salidas[2], salidas[3], salidas[4]
    m = max(y_izq, max(y_nada, y_der))
    e_izq, e_nada, e_der = math.exp(y_izq - m), math.exp(y_nada - m), math.exp(y_der - m)
    total = e_izq + e_nada + e_der
    if y_izq >= y_nada and y_izq >= y_der:
        mas_alta = -1
    elif y_nada >= y_der:
        mas_alta = 0
    else:
        mas_alta = 1
    _av, gi_recolector, _go = decidir_programado(RECOLECTOR, entradas, p)
    fila[R_TICK] = t
    fila[R_RAYO] = r
    fila[R_DISTANCIA] = _distancia(v, p)
    fila[R_CENTRO] = _distancia(centro, p)
    fila[R_ARBOL] = _distancia(arbol, p)
    fila[R_HACHA] = entradas[nv + 1]
    fila[R_CHOCO] = entradas[nv + 2]
    fila[R_DECISION] = gi * lado
    fila[R_MAS_ALTA] = mas_alta * lado
    fila[R_RECOLECTOR] = gi_recolector * lado
    fila[R_P_HACIA] = (e_der if lado == 1 else e_izq) / total
    fila[R_P_NADA] = e_nada / total


@njit(cache=True)
def _jugar_giro(t, p, co, so, grilla, pesos, entradas, oculta, x, y, rumbo, energia, edad, hacha, choco,
                ultimo_golpe, vivo, sin_agentes, arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado, man_x,
                man_y, man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas, medidas, udec, filas, n_filas):
    """`examen._jugar` con POLITICA_SORTEO, paso por paso, más la fila de cada tick con una manzana a un costado (en
    `filas`, desde `n_filas[0]`). Devuelve (t, n_man, cursor, terminado)."""
    margen = (p.arboles * p.rebrote_intentos * 2 + p.manzanas_arbol * p.suelta_intentos * 2
              + p.manzana_intentos * 2)
    nv = p.rayos * p.tipos
    salidas = np.zeros(p.salidas)
    llenar_grilla(grilla, p, arbol_x, arbol_y, arbol_en_pie, hacha_x, hacha_y, man_x, man_y, n_man,
                  x, y, sin_agentes)
    while t < p.examen_ticks:
        if azar.shape[0] - cursor < margen:
            return t, n_man, cursor, False
        t += 1
        entradas[:] = 0.0
        rayos_agente(grilla, p, co, so, x[0], y[0], rumbo[0], 0, entradas)
        entradas[nv] = energia[0] / p.energia_max
        entradas[nv + 1] = 1.0 if hacha[0] else 0.0
        entradas[nv + 2] = 1.0 if choco[0] else 0.0
        av, gi, go = sortear(pesos, entradas, oculta, salidas, p, udec[t])
        r, v = rayo_mas_cercano(entradas, T_MANZANA, p)
        lado = lado_rayo(r, p)
        if lado != 0:
            medidas[M_COSTADO] += 1
            if gi == lado:
                medidas[M_GIRO] += 1
            _fila(p, entradas, salidas, t, r, v, lado, gi, filas[n_filas[0]])
            n_filas[0] += 1
        tenia_hacha = hacha[0]
        cortados = cuentas[C_CORTADOS]
        n_man, cursor, comida, gasto = actuar_agente(
            0, t, p, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe, av, gi, go, arbol_x, arbol_y,
            arbol_en_pie, arbol_golpes, arbol_cortado, man_x, man_y, man_suelta, n_man, hacha_x, hacha_y, azar,
            cursor, cuentas)
        cambio = cuentas[C_CORTADOS] != cortados
        if tenia_hacha and ultimo_golpe[0] == t:
            medidas[M_GOLPES_HACHA] += 1
        medidas[M_GOLPES] = cuentas[C_GOLPES]
        medidas[M_GOLPES_HACHA_ARBOL] = cuentas[C_GOLPES_ARBOL]
        medidas[M_ARBOLES] = cuentas[C_CORTADOS]
        if hacha[0] and not tenia_hacha:
            medidas[M_TICK_HACHA] = t
        medidas[M_BALANCE] -= gasto
        if comida > 0:
            medidas[M_MANZANAS] += 1
            medidas[M_BALANCE] += p.energia_manzana
            cambio = True
        medidas[M_ENERGIA] = energia[0]
        medidas[M_TICKS_VIVO] = t
        if energia[0] <= 0.0:
            vivo[0] = False
            return t, n_man, cursor, True
        n_man, cursor, vueltos = rebrotar(t, p, arbol_x, arbol_y, arbol_en_pie, arbol_cortado, x, y, vivo,
                                          hacha_x, hacha_y, man_x, man_y, man_suelta, n_man, azar, cursor)
        if vueltos > 0:
            cambio = True
        if comida == 1:
            n_man, cursor = poner_manzana(p, arbol_x, arbol_y, arbol_en_pie, x, y, vivo, man_x, man_y,
                                          man_suelta, n_man, azar, cursor)
        if cambio:
            llenar_grilla(grilla, p, arbol_x, arbol_y, arbol_en_pie, hacha_x, hacha_y, man_x, man_y, n_man,
                          x, y, sin_agentes)
    return t, n_man, cursor, True


def examinar_giro(p, pesos):
    """`examen.examinar_cerebros` sorteando (PPO), con las filas de los ticks con una manzana a un costado. Devuelve
    (medidas, filas): las medidas, (cerebros, mapas, N_MEDIDAS), y las filas, (n, 2 + N_R), con el mapa y el lugar
    adelante."""
    n = pesos.shape[0]
    medidas = np.zeros((n, p.examen_mapas, ex.N_MEDIDAS))
    co, so = desvios_rayos(p)
    grilla = np.zeros((int(round(p.alto / p.celda)), int(round(p.ancho / p.celda))), dtype=np.int16)
    entradas = np.zeros(p.entradas)
    oculta = np.zeros(p.oculta)
    x, y, rumbo, energia = np.zeros(1), np.zeros(1), np.zeros(1), np.zeros(1)
    edad = np.zeros(1, dtype=np.int64)
    ultimo_golpe = np.zeros(1, dtype=np.int64)
    hacha, choco, vivo = np.zeros(1, dtype=np.bool_), np.zeros(1, dtype=np.bool_), np.zeros(1, dtype=np.bool_)
    sin_agentes = np.zeros(1, dtype=np.bool_)
    arbol_x, arbol_y = np.zeros(p.arboles), np.zeros(p.arboles)
    arbol_en_pie = np.zeros(p.arboles, dtype=np.bool_)
    arbol_golpes = np.zeros(p.arboles, dtype=np.int64)
    arbol_cortado = np.zeros(p.arboles, dtype=np.int64)
    man_x, man_y = np.zeros(p.manzanas_capacidad), np.zeros(p.manzanas_capacidad)
    man_suelta = np.zeros(p.manzanas_capacidad, dtype=np.bool_)
    hacha_x, hacha_y = np.zeros(p.hachas), np.zeros(p.hachas)
    cuentas = np.zeros(N_CUENTAS, dtype=np.int64)
    filas_ep = np.zeros((p.examen_ticks + 1, N_R))
    n_filas = np.zeros(1, dtype=np.int64)
    bloques = []
    for m, (ax, ay, hx, hy, mx, my) in enumerate(ex.mapas_examen(p)):
        for k in range(n):
            rng, x0, y0, r0 = ex.salida_examen(p, ax, ay, m, k)
            arbol_x[:], arbol_y[:] = ax, ay
            arbol_en_pie[:] = True
            arbol_golpes[:] = 0
            arbol_cortado[:] = -1
            n_man = mx.shape[0]
            man_x[:n_man], man_y[:n_man] = mx, my
            man_suelta[:] = False
            hacha_x[:], hacha_y[:] = hx, hy
            x[0], y[0], rumbo[0], energia[0] = x0, y0, r0, p.examen_energia
            edad[0] = 0
            ultimo_golpe[0] = NUNCA
            hacha[0], choco[0], vivo[0] = False, False, True
            cuentas[:] = 0
            med = medidas[k, m]
            med[M_TICK_HACHA] = -1
            med[M_ENERGIA] = p.examen_energia
            azar = rng.random(ex.BLOQUE_AZAR)
            udec = ex.azar_sorteo(p, m, k, POLITICA_SORTEO)
            n_filas[0] = 0
            cursor = 0
            t = 0
            while True:
                t, n_man, cursor, terminado = _jugar_giro(
                    t, p, co, so, grilla, pesos[k], entradas, oculta, x, y, rumbo, energia, edad, hacha, choco,
                    ultimo_golpe, vivo, sin_agentes, arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado,
                    man_x, man_y, man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas, med, udec, filas_ep,
                    n_filas)
                if terminado:
                    break
                azar = np.concatenate([azar[cursor:], rng.random(ex.BLOQUE_AZAR)])
                cursor = 0
            bloque = np.empty((n_filas[0], 2 + N_R))
            bloque[:, F_MAPA] = m
            bloque[:, F_LUGAR] = k
            bloque[:, 2:] = filas_ep[:n_filas[0]]
            bloques.append(bloque)
    return medidas, np.concatenate(bloques)


def controlar(medidas, filas, filas_csv, semilla, tick):
    """El control: por episodio, las filas dan `costado` y `giro_hacia`; y las medidas dan las filas de examen.csv del
    tick (`filas_csv`, de `diagnostico_eco.leer_examen_tick`). Si no, AssertionError."""
    n, mapas = medidas.shape[0], medidas.shape[1]
    episodio = filas[:, F_LUGAR].astype(np.int64) * mapas + filas[:, F_MAPA].astype(np.int64)
    costado = np.bincount(episodio, minlength=n * mapas)
    giro = np.bincount(episodio, weights=filas[:, 2 + R_DECISION] == 1, minlength=n * mapas)
    if not (np.array_equal(costado, medidas[:, :, M_COSTADO].reshape(-1))
            and np.array_equal(giro, medidas[:, :, M_GIRO].reshape(-1))):
        raise AssertionError(f"S{semilla} {tick}: las filas anotadas no dan costado y giro_hacia de cada episodio")
    return de.control_examen(de.filas_dict(medidas), filas_csv, semilla, tick)


# --- El resumen ----------------------------------------------------------------------------------

DISTANCIAS = [(9, 49, "9-49"), (50, 99, "50-99"), (100, 150, "100-150")]
COLUMNAS_RESUMEN = ["semilla", "cerebro", "grupo", "valor", "ticks", "parte", "giro", "nada", "otro", "p_hacia",
                    "p_nada", "mas_alta_hacia", "recolector_hacia"]


def angulo_rayo(rayo, p=P):
    """El ángulo del rayo respecto del rumbo, en grados y sin signo (22,5 a 82,5 en los de los costados)."""
    return np.abs(np.degrees(-p.campo / 2.0 + p.campo * (np.asarray(rayo) + 0.5) / p.rayos))


def motivos(f, p=P):
    """Por qué no haría falta girar hacia la manzana, el primero que aplica: "al paso" (siguiendo derecho la pasa a
    menos del radio de comer: d · sen(ángulo) < 20, sobre el rayo), "adelante" (ve otra en los 2 rayos del centro),
    "hacha" (tiene el hacha), "choco" (chocó) o "ninguno". `f` son las columnas R_* (sin el mapa y el lugar)."""
    al_paso = f[:, R_DISTANCIA] * np.sin(np.radians(angulo_rayo(f[:, R_RAYO], p))) < p.radio_comer
    salida = np.full(f.shape[0], "ninguno", dtype=object)
    for nombre, cond in reversed([("al paso", al_paso), ("adelante", f[:, R_CENTRO] >= 0),
                                  ("hacha", f[:, R_HACHA] > 0.5), ("choco", f[:, R_CHOCO] > 0.5)]):
        salida[cond] = nombre
    return salida


def grupos(f, p=P):
    """Los grupos de cada pregunta: (grupo, valor, máscara). `f` son las columnas R_*."""
    ang = angulo_rayo(f[:, R_RAYO], p)
    d = f[:, R_DISTANCIA]
    hacha = f[:, R_HACHA] > 0.5
    arbol_antes = (f[:, R_ARBOL] >= 0) & (f[:, R_ARBOL] < d)
    lado = np.where(f[:, R_RAYO] < p.rayos // 2, "izquierda", "derecha")
    al_paso = d * np.sin(np.radians(ang)) < p.radio_comer
    mot = motivos(f, p)
    salida = [("todo", "", np.ones(f.shape[0], dtype=np.bool_))]
    n_lado = (p.rayos - p.rayos_centro) // 2
    angulos = sorted(set(np.round(angulo_rayo(np.arange(n_lado), p), 1)))
    salida += [("angulo", f"{a:.1f}", np.isclose(ang, a)) for a in angulos]
    salida += [("distancia", nombre, (d >= lo) & (d <= hi)) for lo, hi, nombre in DISTANCIAS]
    salida += [("angulo_distancia", f"{a:.1f} {nombre}", np.isclose(ang, a) & (d >= lo) & (d <= hi))
               for a in angulos for lo, hi, nombre in DISTANCIAS]
    salida += [("al_paso", "si", al_paso), ("al_paso", "no", ~al_paso)]
    salida += [("adelante", "si", f[:, R_CENTRO] >= 0), ("adelante", "no", f[:, R_CENTRO] < 0)]
    salida += [("hacha_arbol", "con el hacha", hacha), ("hacha_arbol", "sin el hacha, arbol antes", ~hacha & arbol_antes),
               ("hacha_arbol", "sin el hacha, sin arbol antes", ~hacha & ~arbol_antes)]
    salida += [("choco", "si", f[:, R_CHOCO] > 0.5), ("choco", "no", f[:, R_CHOCO] < 0.5)]
    salida += [("lado", v, lado == v) for v in ("izquierda", "derecha")]
    salida += [("motivo", v, mot == v) for v in ("al paso", "adelante", "hacha", "choco", "ninguno")]
    return salida


def resumir(semilla, cerebro, f, p=P):
    """Las filas de resumen.csv de un cerebro: por grupo, cuántos ticks, qué parte del total, el giro (decidió hacia),
    no girar, girar al otro lado, la probabilidad media de girar hacia y de no girar, en cuántos "hacia" es la salida
    más alta y en cuántos giraría hacia el recolector. Un grupo sin ticks queda con las proporciones vacías."""
    filas = []
    for grupo, valor, mascara in grupos(f, p):
        g = f[mascara]
        n = g.shape[0]
        fila = {"semilla": semilla, "cerebro": cerebro, "grupo": grupo, "valor": valor, "ticks": n,
                "parte": n / f.shape[0] if f.shape[0] else ""}
        for col, vals in (("giro", g[:, R_DECISION] == 1), ("nada", g[:, R_DECISION] == 0),
                          ("otro", g[:, R_DECISION] == -1), ("p_hacia", g[:, R_P_HACIA]), ("p_nada", g[:, R_P_NADA]),
                          ("mas_alta_hacia", g[:, R_MAS_ALTA] == 1), ("recolector_hacia", g[:, R_RECOLECTOR] == 1)):
            fila[col] = float(vals.mean()) if n else ""
        filas.append(fila)
    return filas


def filas_ticks(semilla, cerebro, filas):
    """Las filas de ticks.csv: los enteros como enteros y las probabilidades con 4 cifras."""
    enteros = filas[:, :-2].astype(np.int64).tolist()
    probs = np.round(filas[:, -2:], 4).tolist()
    return [[semilla, cerebro] + a + b for a, b in zip(enteros, probs)]


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="El diagnóstico del giro (decisión 32): el examen de PPO, tick por tick, "
                                                 "con una manzana a un costado")
    parser.add_argument("--salida", default=os.path.join("results", "eco_diag_giro"))
    parser.add_argument("--semillas", default="1,2,3,4,5")
    args = parser.parse_args(argv)
    semillas = [int(s) for s in args.semillas.split(",")]
    os.makedirs(args.salida, exist_ok=True)
    ruta_ticks = os.path.join(args.salida, "ticks.csv")
    ruta_resumen = os.path.join(args.salida, "resumen.csv")
    with open(os.path.join(args.salida, "log.txt"), "w", encoding="utf-8") as f_log:

        def anotar(texto):
            print(texto, flush=True)
            f_log.write(texto + "\n")
            f_log.flush()

        anotar(f"Diagnóstico del giro: semillas {semillas}, cerebros {[c[0] for c in CEREBROS]} -> {args.salida}")
        resumen = []
        with open(ruta_ticks, "w", newline="", encoding="utf-8") as f_ticks:
            escritor = csv.writer(f_ticks)
            escritor.writerow(COLUMNAS_TICKS)
            for semilla in semillas:
                for nombre, carpeta, tick in CEREBROS:
                    carpeta = carpeta.format(s=semilla)
                    foto = leer_foto(os.path.join(carpeta, f"foto_{tick}.npz"))
                    if int(foto["semilla"]) != semilla or int(foto["tick"]) != tick or str(foto["aprendiz"]) != "ppo":
                        raise AssertionError(f"{carpeta}/foto_{tick}.npz no es de PPO, semilla {semilla}, tick {tick}")
                    inicio = time.perf_counter()
                    medidas, filas = examinar_giro(P, de.muestra_examen(foto, P))
                    k = controlar(medidas, filas, de.leer_examen_tick(carpeta, tick), semilla, tick)
                    f = filas[:, 2:]
                    anotar(f"S{semilla} {nombre} ({carpeta}, tick {tick}): {filas.shape[0]} ticks con una manzana a "
                           f"un costado, giro {np.mean(f[:, R_DECISION] == 1):.4f}, en "
                           f"{time.perf_counter() - inicio:.0f} s; control: las filas dan costado y giro_hacia de "
                           f"cada episodio, y las medidas, las {k} filas de examen.csv del tick {tick}")
                    escritor.writerows(filas_ticks(semilla, nombre, filas))
                    resumen += resumir(semilla, nombre, f)
        de.escribir(ruta_resumen, COLUMNAS_RESUMEN, resumen)
        for ruta in (ruta_ticks, ruta_resumen):
            anotar(f"{os.path.basename(ruta)}: SHA-256 {de.sha256(ruta)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
