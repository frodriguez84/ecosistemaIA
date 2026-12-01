"""El examen de cerebros congelados ("El examen", en el spec ECOSISTEMA_SOLO).

Cada 100.000 ticks (y en el 0), 64 cerebros al azar entre los vivos juegan solos 4 mapas fijos durante
2.000 ticks, con las reglas del mundo (`mundo.actuar_agente` y `mundo.rebrotar`): arrancan con 100 de
energía y sin hacha, no tienen hijos y, si mueren, el resto del episodio cuenta como nada. De cada
episodio sale una fila de examen.csv; del examen, el resumen de corrida.csv.

El azar del examen no toca el de la corrida:
- la muestra de cerebros sale de `SeedSequence([semilla, tick])`: un examen no depende de los anteriores;
- cada lugar del examen (el mapa m y el cerebro k de la muestra) tiene su generador,
  `SeedSequence([9001 + m, k])`: da el lugar y el rumbo de salida y, después, dónde reaparecen las
  manzanas y rebrotan los árboles. El mismo cerebro en el mismo lugar juega siempre el mismo episodio,
  en cualquier corrida, semilla o aprendiz;
- PPO decide sorteando (decisión 27): sus uniformes salen de otro generador por lugar,
  `SeedSequence([9001 + m, k, 1])` (`azar_sorteo`), así no corren el azar del mapa.

Los episodios se juegan de a uno, con una sola grilla: el agente está solo y no se ve, así que la grilla
se rehace solo cuando cambian las manzanas o los árboles.
"""
from functools import lru_cache

import numpy as np
from numba import njit

from src.eco.cerebro import decidir, sortear
from src.eco.mundo import (C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, DOS_PI, N_CUENTAS, NUNCA, Mundo, _lugar_agente,
                           actuar_agente, poner_manzana, rebrotar)
from src.eco.parametros import ParametrosEco
from src.eco.programados import POLITICA_RED, POLITICA_SORTEO, decidir_programado
from src.eco.vision import T_MANZANA, desvios_rayos, lado_rayo, llenar_grilla, rayo_mas_cercano, rayos_agente

# Lo que resume cada examen, en corrida.csv
COLUMNAS_RESUMEN = [
    "examen_cerebros", "examen_manzanas", "examen_giro", "examen_costado", "examen_hacha",
    "examen_arboles", "examen_precision", "examen_golpes_hacha", "examen_balance",
]

# Una fila por episodio, en examen.csv
COLUMNAS_EXAMEN = [
    "semilla", "aprendiz", "herencia", "tick", "cerebro", "mapa", "manzanas", "costado", "giro_hacia",
    "tick_hacha", "golpes", "golpes_hacha", "golpes_hacha_arbol", "arboles", "balance", "energia_final",
    "ticks_vivo",
]

# Las medidas de un episodio, en un arreglo
M_MANZANAS = 0
M_COSTADO = 1         # ticks con una manzana a un costado
M_GIRO = 2            # de esos, los que gira hacia ese lado
M_TICK_HACHA = 3      # −1 si no la agarra
M_GOLPES = 4
M_GOLPES_HACHA = 5
M_GOLPES_HACHA_ARBOL = 6
M_ARBOLES = 7
M_BALANCE = 8         # lo que ganó comiendo (sin el tope de 200) menos lo que gastó
M_ENERGIA = 9
M_TICKS_VIVO = 10
N_MEDIDAS = 11

BLOQUE_AZAR = 1 << 14  # uniformes por bloque de un episodio; cuántos no cambia el episodio


@njit(cache=True)
def _jugar(t, p, co, so, grilla, politica, pesos, entradas, oculta, x, y, rumbo, energia, edad, hacha, choco,
           ultimo_golpe, vivo, sin_agentes, arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado, man_x,
           man_y, man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas, medidas, udec):
    """Juega el episodio desde el tick t: hasta el final, hasta que muere o hasta que se acaba el azar ya
    sorteado (vuelve para que se sortee más y sigue). Con POLITICA_SORTEO, las decisiones del tick t salen de
    los uniformes udec[t] (`azar_sorteo`). Devuelve (t, n_man, cursor, terminado)."""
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
        # Ver: solo en el mapa, sin estamparse (un rayo no se ve a sí mismo)
        entradas[:] = 0.0
        rayos_agente(grilla, p, co, so, x[0], y[0], rumbo[0], 0, entradas)
        entradas[nv] = energia[0] / p.energia_max
        entradas[nv + 1] = 1.0 if hacha[0] else 0.0
        entradas[nv + 2] = 1.0 if choco[0] else 0.0
        # Decidir: la salida más alta de cada grupo, sorteando (PPO) o el programado
        if politica == POLITICA_RED:
            av, gi, go = decidir(pesos, entradas, oculta, p)
        elif politica == POLITICA_SORTEO:
            av, gi, go = sortear(pesos, entradas, oculta, salidas, p, udec[t])
        else:
            av, gi, go = decidir_programado(politica, entradas, p)
        # Una manzana a un costado (el rayo de la más cercana, fuera de los 2 del centro) y si gira hacia ella
        r, _v = rayo_mas_cercano(entradas, T_MANZANA, p)
        lado = lado_rayo(r, p)
        if lado != 0:
            medidas[M_COSTADO] += 1
            if gi == lado:
                medidas[M_GIRO] += 1
        # Actuar, con las reglas del mundo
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
        # Morir: el resto del episodio cuenta como nada
        if energia[0] <= 0.0:
            vivo[0] = False
            return t, n_man, cursor, True
        # El mundo: vuelven los árboles, y la manzana comida que había aparecido sola reaparece en otro
        # lugar (las que suelta un árbol, no)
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


@lru_cache(maxsize=4)
def mapas_examen(p):
    """Los 4 mapas fijos, con las reglas del mundo y las semillas 9001 a 9004: 40 árboles, 3 hachas y 70
    manzanas. Cada uno es (arbol_x, arbol_y, hacha_x, hacha_y, manzana_x, manzana_y); no se cambian."""
    mapas = []
    for m in range(p.examen_mapas):
        mundo = Mundo(p._replace(manzanas_inicio=p.examen_manzanas), semilla=p.examen_semilla_mapa + m, poblacion=0)
        n = mundo.n_manzanas
        mapas.append((mundo.arbol_x.copy(), mundo.arbol_y.copy(), mundo.hacha_x.copy(), mundo.hacha_y.copy(),
                      mundo.man_x[:n].copy(), mundo.man_y[:n].copy()))
    return tuple(mapas)


def salida_examen(p, arbol_x, arbol_y, m, k):
    """El lugar y el rumbo de salida del cerebro k en el mapa m, en un lugar para un agente. Devuelve
    (generador, x, y, rumbo): el generador sigue dando el azar de ese episodio."""
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([p.examen_semilla_mapa + m, k])))
    en_pie = np.ones(arbol_x.shape[0], dtype=np.bool_)
    b = p.lugar_borde
    while True:
        u = rng.random(2)
        cx = b + (p.ancho - 2 * b) * u[0]
        cy = b + (p.alto - 2 * b) * u[1]
        if _lugar_agente(cx, cy, p, arbol_x, arbol_y, en_pie):
            break
    return rng, cx, cy, DOS_PI * rng.random()


def azar_sorteo(p, m, k, politica):
    """Los uniformes de las decisiones del cerebro k en el lugar m, uno por grupo y por tick (la fila t, el
    tick t), de `SeedSequence([9001 + m, k, 1])`. Solo los usa POLITICA_SORTEO; las otras reciben un arreglo
    vacío de la misma forma."""
    if politica != POLITICA_SORTEO:
        return np.zeros((0, 3))
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([p.examen_semilla_mapa + m, k, 1])))
    return rng.random((p.examen_ticks + 1, 3))


def examinar_cerebros(p, pesos, politica=POLITICA_RED):
    """Cada cerebro (una fila de `pesos`) juega solo cada mapa, desde su lugar k. Con un programado,
    `pesos` solo dice cuántos son. Devuelve las medidas: (cerebros, mapas, N_MEDIDAS)."""
    n = pesos.shape[0]
    medidas = np.zeros((n, p.examen_mapas, N_MEDIDAS))
    co, so = desvios_rayos(p)
    grilla = np.zeros((int(round(p.alto / p.celda)), int(round(p.ancho / p.celda))), dtype=np.int16)
    entradas = np.zeros(p.entradas)
    oculta = np.zeros(p.oculta)
    x, y, rumbo, energia = np.zeros(1), np.zeros(1), np.zeros(1), np.zeros(1)
    edad = np.zeros(1, dtype=np.int64)
    ultimo_golpe = np.zeros(1, dtype=np.int64)
    hacha, choco, vivo = np.zeros(1, dtype=np.bool_), np.zeros(1, dtype=np.bool_), np.zeros(1, dtype=np.bool_)
    sin_agentes = np.zeros(1, dtype=np.bool_)  # la grilla no estampa al agente
    arbol_x, arbol_y = np.zeros(p.arboles), np.zeros(p.arboles)
    arbol_en_pie = np.zeros(p.arboles, dtype=np.bool_)
    arbol_golpes = np.zeros(p.arboles, dtype=np.int64)
    arbol_cortado = np.zeros(p.arboles, dtype=np.int64)
    man_x, man_y = np.zeros(p.manzanas_capacidad), np.zeros(p.manzanas_capacidad)
    man_suelta = np.zeros(p.manzanas_capacidad, dtype=np.bool_)
    hacha_x, hacha_y = np.zeros(p.hachas), np.zeros(p.hachas)
    cuentas = np.zeros(N_CUENTAS, dtype=np.int64)
    for m, (ax, ay, hx, hy, mx, my) in enumerate(mapas_examen(p)):
        for k in range(n):
            rng, x0, y0, r0 = salida_examen(p, ax, ay, m, k)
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
            azar = rng.random(BLOQUE_AZAR)
            udec = azar_sorteo(p, m, k, politica)
            cursor = 0
            t = 0
            while True:
                t, n_man, cursor, terminado = _jugar(
                    t, p, co, so, grilla, politica, pesos[k], entradas, oculta, x, y, rumbo, energia, edad, hacha,
                    choco, ultimo_golpe, vivo, sin_agentes, arbol_x, arbol_y, arbol_en_pie, arbol_golpes,
                    arbol_cortado, man_x, man_y, man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas, med,
                    udec)
                if terminado:
                    break
                azar = np.concatenate([azar[cursor:], rng.random(BLOQUE_AZAR)])
                cursor = 0
    return medidas


def resumir(medidas, p):
    """El resumen de un examen, para corrida.csv ("Lo que resume", en el spec). Las proporciones sin
    casos (el giro sin ticks a un costado, la precisión sin golpes con el hacha) quedan vacías."""
    n = medidas.shape[0]
    if n == 0:
        return {col: (0 if col == "examen_cerebros" else "") for col in COLUMNAS_RESUMEN}
    e = medidas.reshape(-1, N_MEDIDAS)
    por_mil = 1000.0 / p.examen_ticks
    costado = int(e[:, M_COSTADO].sum())
    giro = int(e[:, M_GIRO].sum())
    golpes_hacha = int(e[:, M_GOLPES_HACHA].sum())
    golpes_hacha_arbol = int(e[:, M_GOLPES_HACHA_ARBOL].sum())
    return {
        "examen_cerebros": n,
        "examen_manzanas": float(e[:, M_MANZANAS].mean() * por_mil),
        "examen_giro": giro / costado if costado else "",
        "examen_costado": costado,
        "examen_hacha": float((e[:, M_TICK_HACHA] >= 0).mean()),
        "examen_arboles": float(e[:, M_ARBOLES].mean() * por_mil),
        "examen_precision": golpes_hacha_arbol / golpes_hacha if golpes_hacha else "",
        "examen_golpes_hacha": golpes_hacha,
        "examen_balance": float(e[:, M_BALANCE].mean() * por_mil),
    }


def filas_examen(medidas, semilla, aprendiz, herencia, tick):
    """Las filas de examen.csv: una por cerebro y mapa."""
    filas = []
    for k in range(medidas.shape[0]):
        for m in range(medidas.shape[1]):
            e = medidas[k, m]
            filas.append([
                semilla, aprendiz, int(herencia), tick, k, m, int(e[M_MANZANAS]), int(e[M_COSTADO]),
                int(e[M_GIRO]), int(e[M_TICK_HACHA]), int(e[M_GOLPES]), int(e[M_GOLPES_HACHA]),
                int(e[M_GOLPES_HACHA_ARBOL]), int(e[M_ARBOLES]), float(e[M_BALANCE]), float(e[M_ENERGIA]),
                int(e[M_TICKS_VIVO]),
            ])
    return filas


def examinar(mundo, aprendiz, mas_alta=False):
    """El examen del mundo de ahora. Devuelve (resumen, filas): el resumen para corrida.csv y las filas
    de examen.csv. No toca el azar de la corrida (`mundo.rng`, `mundo.azar`). En PPO, el cerebro compartido
    en los 64 lugares, haya los vivos que haya, sorteando (decisión 27); con `mas_alta`, con la salida más
    alta (examen_mas_alta.csv, sin criterio). Con el rebrote del spec, aunque la corrida tenga otro (`--rebrote`,
    decisión 30): si no, cambiaría el examen y su piso (LEC-041)."""
    p = mundo.p._replace(rebrote=ParametrosEco().rebrote)
    politica = POLITICA_RED
    if mundo.compartido is not None:
        pesos = np.tile(mundo.compartido, (p.examen_cerebros, 1))
        politica = POLITICA_RED if mas_alta else POLITICA_SORTEO
    else:
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([mundo.semilla, mundo.tick])))
        vivos = np.flatnonzero(mundo.vivo)
        if vivos.shape[0] > p.examen_cerebros:
            elegidos = rng.choice(vivos, size=p.examen_cerebros, replace=False)
        else:
            elegidos = vivos
        pesos = mundo.pesos[elegidos]
    medidas = examinar_cerebros(p, pesos, politica)
    return resumir(medidas, p), filas_examen(medidas, mundo.semilla, aprendiz, mundo.herencia, mundo.tick)
