"""El mundo: el estado en arreglos y el tick ("El mundo", "Las acciones y la energía", "La población" y
"El orden del tick", en el spec ECOSISTEMA_SOLO).

Un tick, en orden:
1. Ver: se llena la grilla y cada vivo tira sus rayos (`_ver`).
2. Decidir: la red de cada vivo da sus tres decisiones (`_decidir_todos`).
3. Actuar, en un orden al azar: girar, avanzar, golpear (y talar), agarrar el hacha y comer; después
   paga vivir y envejece 1.
4. Morir: con energía 0 o menos, o con la edad máxima.
5. El mundo: vuelven los árboles, aparecen las manzanas (3 a 5, en `_actuar_y_mundo`) y, cada 50.000
   ticks, se mudan las hachas.
6. Nacer: los hijos y, si hacen falta, los inmigrantes (`_nacer`).

El azar sale de un solo `numpy.random.Generator(PCG64(semilla))`. Los uniformes se sortean con numpy en
bloques y los kernels los consumen en orden con un cursor (`estado[E_CURSOR]`): numba recibe los
números ya sorteados. Las normales de los cerebros salen del mismo generador, con `standard_normal`.
Las manzanas vivas ocupan las posiciones 0 a n−1 de sus arreglos; la que se come o se borra se
reemplaza por la última. `man_suelta` dice si la soltó un árbol: el examen repone solo las otras.

El turno de un agente (`actuar_agente`) y el rebrote de los árboles (`rebrotar`) son funciones aparte
porque el examen juega con las mismas reglas.
"""
import math

import numpy as np
from numba import njit

from src.eco.cerebro import cerebro_al_azar, decidir, mutar, sortear
from src.eco.parametros import ParametrosEco
from src.eco.vision import desvios_rayos, llenar_grilla, rayos_agente

# El estado que los kernels cambian y no tiene arreglo propio
E_MANZANAS = 0   # cuántas manzanas hay
E_CURSOR = 1     # por dónde va el azar ya sorteado
E_VIVOS = 2      # cuántos vivos hay
N_ESTADO = 3

# Las cuentas desde la última fila de corrida.csv
C_NACIMIENTOS = 0
C_INMIGRANTES = 1
C_HAMBRE = 2
C_VEJEZ = 3
C_CORTADOS = 4
C_GOLPES = 5
C_GOLPES_ARBOL = 6
N_CUENTAS = 7

NUNCA = -(10 ** 9)       # el último golpe de quien todavía no golpeó: puede golpear enseguida
BLOQUE_AZAR = 1 << 20    # uniformes por bloque; cuántos no cambia la corrida, solo cuándo se sortean
DOS_PI = 2.0 * math.pi


# --- Las distancias ----------------------------------------------------------------------------

@njit(cache=True)
def _lejos_arboles(x, y, arbol_x, arbol_y, arbol_en_pie, dist):
    """True si (x, y) está a `dist` o más del centro de todo árbol en pie."""
    d2 = dist * dist
    for t in range(arbol_x.shape[0]):
        if arbol_en_pie[t]:
            dx = x - arbol_x[t]
            dy = y - arbol_y[t]
            if dx * dx + dy * dy < d2:
                return False
    return True


@njit(cache=True)
def _lejos_vivos(x, y, ag_x, ag_y, vivo, dist):
    """True si (x, y) está a más de `dist` de todo vivo."""
    d2 = dist * dist
    for a in range(ag_x.shape[0]):
        if vivo[a]:
            dx = x - ag_x[a]
            dy = y - ag_y[a]
            if dx * dx + dy * dy <= d2:
                return False
    return True


@njit(cache=True)
def _lejos_puntos(x, y, xs, ys, dist):
    """True si (x, y) está a más de `dist` de todos los puntos (las hachas)."""
    d2 = dist * dist
    for k in range(xs.shape[0]):
        dx = x - xs[k]
        dy = y - ys[k]
        if dx * dx + dy * dy <= d2:
            return False
    return True


@njit(cache=True)
def _libre(x, y, p, arbol_x, arbol_y, arbol_en_pie):
    """El centro de un agente puede estar en (x, y): adentro del mapa y sin pisar un tronco (tocarlo sí)."""
    r = p.radio_agente
    if x < r or y < r or x > p.ancho - r or y > p.alto - r:
        return False
    return _lejos_arboles(x, y, arbol_x, arbol_y, arbol_en_pie, p.radio_arbol + r)


@njit(cache=True)
def _lugar_agente(x, y, p, arbol_x, arbol_y, arbol_en_pie):
    """"Un lugar para un agente": a 21 px o más del centro de todo árbol y a 6 px o más del borde."""
    b = p.lugar_borde
    if x < b or y < b or x > p.ancho - b or y > p.alto - b:
        return False
    return _lejos_arboles(x, y, arbol_x, arbol_y, arbol_en_pie, p.lugar_arbol)


# --- Las manzanas ------------------------------------------------------------------------------

@njit(cache=True)
def _quitar_manzana(m, man_x, man_y, man_suelta, n_man):
    """Saca la manzana m: la reemplaza la última. Devuelve cuántas quedan."""
    n_man -= 1
    man_x[m] = man_x[n_man]
    man_y[m] = man_y[n_man]
    man_suelta[m] = man_suelta[n_man]
    return n_man


@njit(cache=True)
def _manzana_cercana(x, y, radio, man_x, man_y, n_man):
    """La manzana más cercana a menos de `radio` de (x, y), o −1. Con empate, la de menor posición."""
    mejor = -1
    mejor_d2 = radio * radio
    for m in range(n_man):
        dx = man_x[m] - x
        if dx >= radio or dx <= -radio:
            continue
        dy = man_y[m] - y
        d2 = dx * dx + dy * dy
        if d2 < mejor_d2:
            mejor_d2 = d2
            mejor = m
    return mejor


@njit(cache=True)
def poner_manzana(p, arbol_x, arbol_y, arbol_en_pie, ag_x, ag_y, vivo, man_x, man_y, man_suelta, n_man, azar,
                  cursor):
    """Una manzana al azar: a 21 px o más del centro de todo árbol, a 5 px o más del borde y a más de
    35 px de todo vivo. Si en 20 intentos no hay, la primera de esos intentos que cumple sin la
    condición de los vivos; si ninguna la cumple, no aparece. Devuelve (n_man, cursor)."""
    if n_man >= man_x.shape[0]:
        return n_man, cursor
    b = p.manzana_borde
    sin_vivos_x = -1.0
    sin_vivos_y = -1.0
    for _ in range(p.manzana_intentos):
        cx = b + (p.ancho - 2.0 * b) * azar[cursor]
        cy = b + (p.alto - 2.0 * b) * azar[cursor + 1]
        cursor += 2
        if not _lejos_arboles(cx, cy, arbol_x, arbol_y, arbol_en_pie, p.manzana_arbol):
            continue
        if _lejos_vivos(cx, cy, ag_x, ag_y, vivo, p.manzana_lejos):
            man_x[n_man] = cx
            man_y[n_man] = cy
            man_suelta[n_man] = False
            return n_man + 1, cursor
        if sin_vivos_x < 0.0:
            sin_vivos_x = cx
            sin_vivos_y = cy
    if sin_vivos_x >= 0.0:
        man_x[n_man] = sin_vivos_x
        man_y[n_man] = sin_vivos_y
        man_suelta[n_man] = False
        n_man += 1
    return n_man, cursor


@njit(cache=True)
def _soltar_manzanas(t, p, arbol_x, arbol_y, arbol_en_pie, man_x, man_y, man_suelta, n_man, azar, cursor):
    """Las 6 manzanas del árbol t, recién cortado: a 20-35 px de su centro, en ángulos al azar, a 21 px
    o más del centro de otros árboles y a 5 px o más del borde. Hasta 10 intentos cada una; si no hay
    lugar, esa no aparece. No miran el tope. Devuelve (n_man, cursor)."""
    b = p.manzana_borde
    for _ in range(p.manzanas_arbol):
        for _intento in range(p.suelta_intentos):
            ang = DOS_PI * azar[cursor]
            d = p.suelta_min + (p.suelta_max - p.suelta_min) * azar[cursor + 1]
            cursor += 2
            cx = arbol_x[t] + d * math.cos(ang)
            cy = arbol_y[t] + d * math.sin(ang)
            if cx < b or cy < b or cx > p.ancho - b or cy > p.alto - b:
                continue
            if not _lejos_arboles(cx, cy, arbol_x, arbol_y, arbol_en_pie, p.manzana_arbol):
                continue
            if n_man < man_x.shape[0]:
                man_x[n_man] = cx
                man_y[n_man] = cy
                man_suelta[n_man] = True
                n_man += 1
            break
    return n_man, cursor


# --- El tick -----------------------------------------------------------------------------------

@njit(cache=True)
def _ver(p, co, so, grilla, vivo, x, y, rumbo, energia, hacha, choco, arbol_x, arbol_y, arbol_en_pie,
         hacha_x, hacha_y, man_x, man_y, estado, entradas):
    """Paso 1: la grilla y las 63 entradas de cada vivo. Devuelve cuántos vivos vieron."""
    llenar_grilla(grilla, p, arbol_x, arbol_y, arbol_en_pie, hacha_x, hacha_y, man_x, man_y,
                  estado[E_MANZANAS], x, y, vivo)
    nv = p.rayos * p.tipos
    n = 0
    for a in range(vivo.shape[0]):
        if vivo[a]:
            fila = entradas[a]
            fila[:] = 0.0
            rayos_agente(grilla, p, co, so, x[a], y[a], rumbo[a], a, fila)
            fila[nv] = energia[a] / p.energia_max
            fila[nv + 1] = 1.0 if hacha[a] else 0.0
            fila[nv + 2] = 1.0 if choco[a] else 0.0
            n += 1
    return n


@njit(cache=True)
def _decidir_todos(p, vivo, pesos, entradas, oculta, dec_avanzar, dec_girar, dec_golpear):
    """Paso 2: cada vivo decide con su red."""
    for a in range(vivo.shape[0]):
        if vivo[a]:
            av, gi, go = decidir(pesos[a], entradas[a], oculta, p)
            dec_avanzar[a] = av
            dec_girar[a] = gi
            dec_golpear[a] = go


@njit(cache=True)
def _decidir_todos_sorteando(p, vivo, pesos, entradas, oculta, salidas, u, dec_avanzar, dec_girar, dec_golpear):
    """Paso 2 en el mundo de una foto de PPO, sin el aprendiz: cada vivo sortea con softmax, con los uniformes u[a]."""
    for a in range(vivo.shape[0]):
        if vivo[a]:
            av, gi, go = sortear(pesos[a], entradas[a], oculta, salidas, p, u[a])
            dec_avanzar[a] = av
            dec_girar[a] = gi
            dec_golpear[a] = go


@njit(cache=True)
def _arbol_a_alcance(x, y, p, arbol_x, arbol_y, arbol_en_pie):
    """El árbol en pie más cercano con el centro a 26 px o menos de (x, y), o −1."""
    mejor = -1
    mejor_d2 = p.alcance_talar * p.alcance_talar
    for t in range(arbol_x.shape[0]):
        if arbol_en_pie[t]:
            dx = arbol_x[t] - x
            dy = arbol_y[t] - y
            d2 = dx * dx + dy * dy
            if d2 <= mejor_d2:
                if mejor < 0 or d2 < mejor_d2:
                    mejor = t
                    mejor_d2 = d2
    return mejor


@njit(cache=True)
def actuar_agente(a, tick, p, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe, avanzar, girar, golpear,
                  arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado, man_x, man_y, man_suelta, n_man,
                  hacha_x, hacha_y, azar, cursor, cuentas):
    """El turno del agente a (paso 3): girar, avanzar, golpear (y talar), agarrar el hacha y comer;
    después paga vivir y envejece 1. Lo usan el mundo y el examen, que juega con las mismas reglas.

    Devuelve (n_man, cursor, comida, gasto): `comida` es 0 si no comió, 1 si comió una manzana que
    apareció sola y 2 si comió una que soltó un árbol; `gasto`, la energía que pagó en el turno.
    """
    gasto = 0.0
    # Girar
    if girar != 0:
        rumbo[a] = (rumbo[a] + girar * p.giro) % DOS_PI
        energia[a] -= p.costo_girar
        gasto += p.costo_girar
    # Avanzar: si choca, desliza (solo en x y, si no, solo en y); si no se mueve nada, chocó
    choco[a] = False
    if avanzar == 1:
        energia[a] -= p.costo_avanzar
        gasto += p.costo_avanzar
        x0 = x[a]
        y0 = y[a]
        nx = x0 + p.velocidad * math.cos(rumbo[a])
        ny = y0 + p.velocidad * math.sin(rumbo[a])
        if _libre(nx, ny, p, arbol_x, arbol_y, arbol_en_pie):
            x[a] = nx
            y[a] = ny
        elif _libre(nx, y0, p, arbol_x, arbol_y, arbol_en_pie):
            x[a] = nx
        elif _libre(x0, ny, p, arbol_x, arbol_y, arbol_en_pie):
            y[a] = ny
        # De frente contra una pared, deslizar mueve ~1e-16 px y el float no cambia: no se movió
        choco[a] = x[a] == x0 and y[a] == y0
    # Golpear (uno cada 10 ticks como máximo) y talar
    if golpear == 1 and tick - ultimo_golpe[a] >= p.golpe_espera:
        ultimo_golpe[a] = tick
        energia[a] -= p.costo_golpe
        gasto += p.costo_golpe
        cuentas[C_GOLPES] += 1
        if hacha[a]:
            t = _arbol_a_alcance(x[a], y[a], p, arbol_x, arbol_y, arbol_en_pie)
            if t >= 0:
                cuentas[C_GOLPES_ARBOL] += 1
                arbol_golpes[t] += 1
                if arbol_golpes[t] >= p.golpes_talar:
                    arbol_en_pie[t] = False
                    arbol_golpes[t] = 0
                    arbol_cortado[t] = tick
                    cuentas[C_CORTADOS] += 1
                    n_man, cursor = _soltar_manzanas(t, p, arbol_x, arbol_y, arbol_en_pie,
                                                     man_x, man_y, man_suelta, n_man, azar, cursor)
    # Agarrar el hacha: por contacto, y queda en el mapa
    if not hacha[a]:
        r2_agarrar = p.radio_agarrar * p.radio_agarrar
        for h in range(hacha_x.shape[0]):
            dx = hacha_x[h] - x[a]
            dy = hacha_y[h] - y[a]
            if dx * dx + dy * dy < r2_agarrar:
                hacha[a] = True
                break
    # Comer: la más cercana a menos de 20 px, una por tick; lo que pasa de 200 se pierde
    comida = 0
    m = _manzana_cercana(x[a], y[a], p.radio_comer, man_x, man_y, n_man)
    if m >= 0:
        comida = 2 if man_suelta[m] else 1
        energia[a] = min(energia[a] + p.energia_manzana, p.energia_max)
        n_man = _quitar_manzana(m, man_x, man_y, man_suelta, n_man)
    # Vivir
    energia[a] -= p.costo_vivir
    gasto += p.costo_vivir
    edad[a] += 1
    return n_man, cursor, comida, gasto


@njit(cache=True)
def rebrotar(tick, p, arbol_x, arbol_y, arbol_en_pie, arbol_cortado, x, y, vivo, hacha_x, hacha_y,
             man_x, man_y, man_suelta, n_man, azar, cursor):
    """Paso 5, los árboles: vuelven los que cumplieron su rebrote, al azar con las reglas del comienzo y
    a más de 35 px de todo vivo y de toda hacha (hasta 100 intentos; si no, en el tick siguiente).
    Lo usan el mundo y el examen. Devuelve (n_man, cursor, cuántos volvieron)."""
    vueltos = 0
    for t in range(arbol_x.shape[0]):
        if arbol_en_pie[t] or arbol_cortado[t] < 0 or tick - arbol_cortado[t] < p.rebrote:
            continue
        b = p.arbol_borde
        for _ in range(p.rebrote_intentos):
            cx = b + (p.ancho - 2.0 * b) * azar[cursor]
            cy = b + (p.alto - 2.0 * b) * azar[cursor + 1]
            cursor += 2
            if (_lejos_arboles(cx, cy, arbol_x, arbol_y, arbol_en_pie, p.arbol_separacion)
                    and _lejos_vivos(cx, cy, x, y, vivo, p.rebrote_lejos)
                    and _lejos_puntos(cx, cy, hacha_x, hacha_y, p.rebrote_lejos)):
                arbol_x[t] = cx
                arbol_y[t] = cy
                arbol_en_pie[t] = True
                arbol_cortado[t] = -1
                vueltos += 1
                # Las manzanas que quedan adentro del tronco nuevo se borran (de atrás para adelante:
                # la que reemplaza a una borrada ya se miró)
                r2 = p.radio_arbol * p.radio_arbol
                for mm in range(n_man - 1, -1, -1):
                    dx = man_x[mm] - cx
                    dy = man_y[mm] - cy
                    if dx * dx + dy * dy < r2:
                        n_man = _quitar_manzana(mm, man_x, man_y, man_suelta, n_man)
                break
    return n_man, cursor, vueltos


@njit(cache=True)
def _actuar_y_mundo(tick, p, banco, vivo, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe,
                    dec_avanzar, dec_girar, dec_golpear, arbol_x, arbol_y, arbol_en_pie, arbol_golpes,
                    arbol_cortado, man_x, man_y, man_suelta, hacha_x, hacha_y, orden, azar, estado, cuentas,
                    comido, gastado):
    """Pasos 3 a 5 (sin la mudanza de las hachas). Devuelve cuántos vivos pueden tener un hijo.

    Con `banco`, nadie muere (el chequeo f mide la velocidad con la población fija). De cada uno que actuó
    deja en `comido` la energía de la manzana que comió (sin el tope de 200, como el balance del examen) y
    en `gastado` la que pagó en su turno: es la recompensa de PPO.
    """
    cursor = estado[E_CURSOR]
    n_man = estado[E_MANZANAS]
    n_vivos = estado[E_VIVOS]

    # 3. Actuar, en un orden al azar (una permutación nueva en cada tick, Fisher-Yates)
    n = 0
    for a in range(vivo.shape[0]):
        if vivo[a]:
            orden[n] = a
            n += 1
    for k in range(n - 1, 0, -1):
        j = int(azar[cursor] * (k + 1))
        cursor += 1
        tmp = orden[k]
        orden[k] = orden[j]
        orden[j] = tmp

    for k in range(n):
        a = orden[k]
        n_man, cursor, comida, gasto = actuar_agente(
            a, tick, p, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe, dec_avanzar[a], dec_girar[a],
            dec_golpear[a], arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado, man_x, man_y,
            man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas)
        comido[a] = p.energia_manzana if comida > 0 else 0.0
        gastado[a] = gasto

    # 4. Morir, con su causa
    n_elegibles = 0
    for a in range(vivo.shape[0]):
        if vivo[a]:
            if not banco and energia[a] <= 0.0:
                vivo[a] = False
                n_vivos -= 1
                cuentas[C_HAMBRE] += 1
            elif not banco and edad[a] >= p.edad_max:
                vivo[a] = False
                n_vivos -= 1
                cuentas[C_VEJEZ] += 1
            elif energia[a] >= p.umbral_hijo:
                n_elegibles += 1

    # 5. El mundo: vuelven los árboles que cumplieron su rebrote...
    n_man, cursor, _vueltos = rebrotar(tick, p, arbol_x, arbol_y, arbol_en_pie, arbol_cortado, x, y, vivo,
                                       hacha_x, hacha_y, man_x, man_y, man_suelta, n_man, azar, cursor)
    # ... y aparecen las manzanas: si hay menos de 300, una, más otra con probabilidad 0,5
    if n_man < p.manzanas_tope:
        cuantas = 2 if azar[cursor] < p.manzana_segunda else 1
        cursor += 1
        for _ in range(cuantas):
            n_man, cursor = poner_manzana(p, arbol_x, arbol_y, arbol_en_pie, x, y, vivo, man_x, man_y,
                                          man_suelta, n_man, azar, cursor)

    estado[E_CURSOR] = cursor
    estado[E_MANZANAS] = n_man
    estado[E_VIVOS] = n_vivos
    return n_elegibles


@njit(cache=True)
def _primer_libre(vivo):
    for a in range(vivo.shape[0]):
        if not vivo[a]:
            return a
    return -1


@njit(cache=True)
def _nacer(p, vivo, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe, arbol_x, arbol_y,
           arbol_en_pie, azar, estado, candidatos, padres, hijos, inmigrantes):
    """Paso 6: los hijos y los inmigrantes, sin los cerebros (los pone Mundo._nacer).

    Devuelve (hijos, inmigrantes): cuántos de cada uno, en `padres`/`hijos` e `inmigrantes`.
    """
    cursor = estado[E_CURSOR]
    n_vivos = estado[E_VIVOS]
    # Los que pueden, en un orden al azar, mientras haya menos de 400 vivos
    m = 0
    for a in range(vivo.shape[0]):
        if vivo[a] and energia[a] >= p.umbral_hijo:
            candidatos[m] = a
            m += 1
    for k in range(m - 1, 0, -1):
        j = int(azar[cursor] * (k + 1))
        cursor += 1
        tmp = candidatos[k]
        candidatos[k] = candidatos[j]
        candidatos[j] = tmp
    nh = 0
    for k in range(m):
        if n_vivos >= p.techo:
            break
        a = candidatos[k]
        for _ in range(p.hijo_intentos):
            d = p.hijo_min + (p.hijo_max - p.hijo_min) * azar[cursor]
            ang = DOS_PI * azar[cursor + 1]
            cursor += 2
            cx = x[a] + d * math.cos(ang)
            cy = y[a] + d * math.sin(ang)
            if _lugar_agente(cx, cy, p, arbol_x, arbol_y, arbol_en_pie):
                h = _primer_libre(vivo)
                energia[a] -= p.costo_hijo
                vivo[h] = True
                x[h] = cx
                y[h] = cy
                rumbo[h] = DOS_PI * azar[cursor]
                cursor += 1
                energia[h] = p.energia_nacer
                edad[h] = 0
                hacha[h] = False
                choco[h] = False
                ultimo_golpe[h] = NUNCA
                padres[nh] = a
                hijos[nh] = h
                nh += 1
                n_vivos += 1
                break
    # Los inmigrantes, hasta llegar a 20
    ni = 0
    b = p.lugar_borde
    while n_vivos < p.poblacion_min:
        px = -1.0
        py = -1.0
        sin_vivos_x = -1.0
        sin_vivos_y = -1.0
        for _ in range(p.inmigrante_intentos):
            cx = b + (p.ancho - 2.0 * b) * azar[cursor]
            cy = b + (p.alto - 2.0 * b) * azar[cursor + 1]
            cursor += 2
            if not _lugar_agente(cx, cy, p, arbol_x, arbol_y, arbol_en_pie):
                continue
            if _lejos_vivos(cx, cy, x, y, vivo, p.lejos_agentes):
                px = cx
                py = cy
                break
            if sin_vivos_x < 0.0:
                sin_vivos_x = cx
                sin_vivos_y = cy
        if px < 0.0:
            px = sin_vivos_x
            py = sin_vivos_y
        if px < 0.0:
            break  # ningún lugar en 100 intentos: prueba en el tick siguiente
        h = _primer_libre(vivo)
        vivo[h] = True
        x[h] = px
        y[h] = py
        rumbo[h] = DOS_PI * azar[cursor]
        cursor += 1
        energia[h] = p.energia_nacer
        edad[h] = 0
        hacha[h] = False
        choco[h] = False
        ultimo_golpe[h] = NUNCA
        inmigrantes[ni] = h
        ni += 1
        n_vivos += 1
    estado[E_CURSOR] = cursor
    estado[E_VIVOS] = n_vivos
    return nh, ni


# --- El mundo, del lado de Python --------------------------------------------------------------

class Mundo:
    """El ecosistema de una corrida: los arreglos, el azar y el tick.

    `herencia=False` es la línea base: cada hijo nace con un cerebro al azar. `banco=True` es el mundo
    del chequeo f: nadie muere ni nace. `poblacion` cambia cuántos agentes arrancan (el banco, 256).
    `compartido=True` es el mundo de PPO: un solo cerebro al azar (`self.compartido`, sorteado antes que
    los agentes) para los del comienzo, los hijos y los inmigrantes, sin herencia ni mutación.
    """

    def __init__(self, p=ParametrosEco(), semilla=1, herencia=True, banco=False, poblacion=None, compartido=False):
        if p.salidas != 7:
            raise ValueError("la red tiene 7 salidas: avanzar (2), girar (3) y golpear (2)")
        self.p = p
        self.semilla = semilla
        self.herencia = herencia
        self.banco = banco
        self.rng = np.random.Generator(np.random.PCG64(semilla))
        self.azar = np.empty(0)
        self.estado = np.zeros(N_ESTADO, dtype=np.int64)
        self.cuentas = np.zeros(N_CUENTAS, dtype=np.int64)
        self.tick = 0
        self.pasos_agente = 0  # vivos × ticks, para los pasos por segundo del log

        n = p.techo
        self.vivo = np.zeros(n, dtype=np.bool_)
        self.x = np.zeros(n)
        self.y = np.zeros(n)
        self.rumbo = np.zeros(n)
        self.energia = np.zeros(n)
        self.edad = np.zeros(n, dtype=np.int64)
        self.hacha = np.zeros(n, dtype=np.bool_)
        self.choco = np.zeros(n, dtype=np.bool_)
        self.ultimo_golpe = np.full(n, NUNCA, dtype=np.int64)
        self.pesos = np.zeros((n, p.n_parametros))
        self.entradas = np.zeros((n, p.entradas))
        self.oculta = np.zeros(p.oculta)
        self.dec_avanzar = np.zeros(n, dtype=np.int64)
        self.dec_girar = np.zeros(n, dtype=np.int64)
        self.dec_golpear = np.zeros(n, dtype=np.int64)
        self.comido = np.zeros(n)   # de los que actuaron en el último tick (la recompensa de PPO)
        self.gastado = np.zeros(n)
        self.orden = np.zeros(n, dtype=np.int64)
        self._candidatos = np.zeros(n, dtype=np.int64)
        self._padres = np.zeros(n, dtype=np.int64)
        self._hijos = np.zeros(n, dtype=np.int64)
        self._inmigrantes = np.zeros(max(p.poblacion_min, 1), dtype=np.int64)

        self.arbol_x = np.zeros(p.arboles)
        self.arbol_y = np.zeros(p.arboles)
        self.arbol_en_pie = np.zeros(p.arboles, dtype=np.bool_)
        self.arbol_golpes = np.zeros(p.arboles, dtype=np.int64)
        self.arbol_cortado = np.full(p.arboles, -1, dtype=np.int64)  # −1: en pie (o no existe)
        self.man_x = np.zeros(p.manzanas_capacidad)
        self.man_y = np.zeros(p.manzanas_capacidad)
        self.man_suelta = np.zeros(p.manzanas_capacidad, dtype=np.bool_)
        self.hacha_x = np.zeros(p.hachas)
        self.hacha_y = np.zeros(p.hachas)
        self.grilla = np.zeros((int(round(p.alto / p.celda)), int(round(p.ancho / p.celda))), dtype=np.int16)
        self.co, self.so = desvios_rayos(p)

        # Cuántos uniformes puede usar un kernel como máximo, para sortearlos antes
        self._margen_tick = (p.techo + p.arboles * p.manzanas_arbol * p.suelta_intentos * 2
                             + p.arboles * p.rebrote_intentos * 2 + 1 + 2 * p.manzana_intentos * 2)
        self._margen_nacer = (p.techo + p.techo * (2 * p.hijo_intentos + 1)
                              + p.poblacion_min * (2 * p.inmigrante_intentos + 1))

        self._poner_arboles()
        self._poner_hachas()
        for _ in range(p.manzanas_inicio):
            self._asegurar_azar(2 * p.manzana_intentos)
            n_man, cursor = poner_manzana(p, self.arbol_x, self.arbol_y, self.arbol_en_pie, self.x, self.y,
                                          self.vivo, self.man_x, self.man_y, self.man_suelta,
                                          self.estado[E_MANZANAS], self.azar, self.estado[E_CURSOR])
            self.estado[E_MANZANAS] = n_man
            self.estado[E_CURSOR] = cursor
        self.compartido = cerebro_al_azar(self.rng, p) if compartido else None
        self._poner_agentes(p.poblacion_inicio if poblacion is None else poblacion)

    # --- El azar ---

    def _asegurar_azar(self, k):
        """Que queden por lo menos k uniformes ya sorteados."""
        c = self.estado[E_CURSOR]
        if self.azar.shape[0] - c < k:
            self.azar = np.concatenate([self.azar[c:], self.rng.random(max(BLOQUE_AZAR, k))])
            self.estado[E_CURSOR] = 0

    def _u(self, k):
        """Los próximos k uniformes."""
        self._asegurar_azar(k)
        c = int(self.estado[E_CURSOR])
        self.estado[E_CURSOR] = c + k
        return self.azar[c:c + k]

    # --- El comienzo ---

    def _poner_arboles(self):
        """Los árboles, al azar: a 30 px o más del borde y a 50 px o más del centro de otro árbol."""
        p = self.p
        b = p.arbol_borde
        for t in range(p.arboles):
            while True:
                u = self._u(2)
                cx = b + (p.ancho - 2 * b) * u[0]
                cy = b + (p.alto - 2 * b) * u[1]
                if _lejos_arboles(cx, cy, self.arbol_x, self.arbol_y, self.arbol_en_pie, p.arbol_separacion):
                    break
            self.arbol_x[t] = cx
            self.arbol_y[t] = cy
            self.arbol_en_pie[t] = True

    def _poner_hachas(self):
        """Las hachas, al azar: a 20 px o más del borde y a 24 px o más del centro de todo árbol. Es
        también la mudanza de cada 50.000 ticks."""
        p = self.p
        b = p.hacha_borde
        for h in range(p.hachas):
            while True:
                u = self._u(2)
                cx = b + (p.ancho - 2 * b) * u[0]
                cy = b + (p.alto - 2 * b) * u[1]
                if _lejos_arboles(cx, cy, self.arbol_x, self.arbol_y, self.arbol_en_pie, p.hacha_arbol):
                    break
            self.hacha_x[h] = cx
            self.hacha_y[h] = cy

    def _poner_agentes(self, cuantos):
        """Los del comienzo: cerebro al azar, energía 50 y rumbo al azar, cada uno en un lugar para un
        agente a más de 35 px de los demás."""
        p = self.p
        b = p.lugar_borde
        nuevos = []
        for _ in range(cuantos):
            while True:
                u = self._u(2)
                cx = b + (p.ancho - 2 * b) * u[0]
                cy = b + (p.alto - 2 * b) * u[1]
                if (_lugar_agente(cx, cy, p, self.arbol_x, self.arbol_y, self.arbol_en_pie)
                        and _lejos_vivos(cx, cy, self.x, self.y, self.vivo, p.lejos_agentes)):
                    break
            nuevos.append(self.agregar_agente(cx, cy, DOS_PI * self._u(1)[0]))
        for a in nuevos:
            self.pesos[a] = self.compartido if self.compartido is not None else cerebro_al_azar(self.rng, p)

    @classmethod
    def desde_foto(cls, foto, semilla, p=ParametrosEco()):
        """El mundo de una foto (`corrida.leer_foto`), que sigue con las reglas de su corrida (con herencia o
        sin ella) y con su propio azar, de `semilla`: la foto no guarda el generador. Lo usa el visor.

        Cada agente vuelve a su número; el tick es el de la foto (los rebrotes y los golpes lo cuentan).
        `man_suelta` queda en False: la foto no lo guarda, y el mundo no lo lee (solo el examen).
        La foto de PPO trae una sola fila de pesos, el cerebro compartido: la tienen todos los vivos y la copian
        los que nazcan, y sortean como en la corrida (`paso`, decisión 27).
        """
        ppo = str(foto["aprendiz"]) == "ppo"
        mundo = cls(p, semilla, herencia=bool(foto["herencia"]), poblacion=0, compartido=ppo)
        vivos = foto["vivos"]
        mundo.vivo[vivos] = True
        for campo in ("x", "y", "rumbo", "energia", "edad", "hacha", "choco", "ultimo_golpe"):
            getattr(mundo, campo)[vivos] = foto[campo]
        if ppo:
            mundo.cambiar_compartido(foto["pesos"][0])
        else:
            mundo.pesos[vivos] = foto["pesos"]
        for campo in ("arbol_x", "arbol_y", "arbol_en_pie", "arbol_golpes", "arbol_cortado", "hacha_x", "hacha_y"):
            getattr(mundo, campo)[:] = foto[campo]
        n_man = foto["manzana_x"].shape[0]
        mundo.man_x[:n_man] = foto["manzana_x"]
        mundo.man_y[:n_man] = foto["manzana_y"]
        mundo.man_suelta[:] = False
        mundo.estado[E_MANZANAS] = n_man
        mundo.estado[E_VIVOS] = vivos.shape[0]
        mundo.tick = int(foto["tick"])
        return mundo

    def agregar_agente(self, x, y, rumbo, energia=None, pesos=None):
        """Un agente en el primer lugar libre de los arreglos; devuelve su número. Lo usan el comienzo
        y los tests (con `pesos`, si no quedan en cero)."""
        a = int(_primer_libre(self.vivo))
        if a < 0:
            raise ValueError("no hay lugar: ya hay tantos vivos como el techo")
        self.vivo[a] = True
        self.x[a] = x
        self.y[a] = y
        self.rumbo[a] = rumbo
        self.energia[a] = self.p.energia_nacer if energia is None else energia
        self.edad[a] = 0
        self.hacha[a] = False
        self.choco[a] = False
        self.ultimo_golpe[a] = NUNCA
        self.pesos[a] = 0.0 if pesos is None else pesos
        self.estado[E_VIVOS] += 1
        return a

    def cambiar_compartido(self, pesos):
        """PPO: el cerebro compartido nuevo, en todos los vivos; los que nazcan lo copian."""
        self.compartido[:] = pesos
        self.pesos[self.vivo] = pesos

    # --- El tick ---

    @property
    def n_manzanas(self):
        return int(self.estado[E_MANZANAS])

    @property
    def n_vivos(self):
        return int(self.estado[E_VIVOS])

    def ver(self):
        """Paso 1. Devuelve cuántos vivos vieron."""
        return _ver(self.p, self.co, self.so, self.grilla, self.vivo, self.x, self.y, self.rumbo, self.energia,
                    self.hacha, self.choco, self.arbol_x, self.arbol_y, self.arbol_en_pie, self.hacha_x,
                    self.hacha_y, self.man_x, self.man_y, self.estado, self.entradas)

    def paso(self, decisiones=None):
        """Un tick entero. `decisiones` reemplaza a las redes: (avanzar, girar, golpear), arreglos del largo
        del techo (los tests de las reglas), o una función que recibe el mundo ya visto (con `entradas`
        llenas) y los devuelve (PPO). Sin `decisiones`, el mundo de PPO (el de una foto) sortea como PPO, con
        el azar del mundo (decisión 27)."""
        p = self.p
        self.tick += 1
        self.pasos_agente += self.ver()
        if decisiones is None and self.compartido is not None:
            u = self._u(3 * p.techo).reshape(p.techo, 3)
            _decidir_todos_sorteando(p, self.vivo, self.pesos, self.entradas, self.oculta, np.zeros(p.salidas), u,
                                     self.dec_avanzar, self.dec_girar, self.dec_golpear)
        elif decisiones is None:
            _decidir_todos(p, self.vivo, self.pesos, self.entradas, self.oculta, self.dec_avanzar,
                           self.dec_girar, self.dec_golpear)
        else:
            if callable(decisiones):
                decisiones = decisiones(self)
            self.dec_avanzar[:], self.dec_girar[:], self.dec_golpear[:] = decisiones
        self._asegurar_azar(self._margen_tick)
        elegibles = _actuar_y_mundo(self.tick, p, self.banco, self.vivo, self.x, self.y, self.rumbo, self.energia,
                                    self.edad, self.hacha, self.choco, self.ultimo_golpe, self.dec_avanzar,
                                    self.dec_girar, self.dec_golpear, self.arbol_x, self.arbol_y,
                                    self.arbol_en_pie, self.arbol_golpes, self.arbol_cortado, self.man_x,
                                    self.man_y, self.man_suelta, self.hacha_x, self.hacha_y, self.orden, self.azar,
                                    self.estado, self.cuentas, self.comido, self.gastado)
        if self.tick % p.hacha_mudanza == 0:
            self._poner_hachas()
        if not self.banco and (elegibles > 0 or self.estado[E_VIVOS] < p.poblacion_min):
            self._nacer()

    def _nacer(self):
        """Paso 6: los lugares y los estados en numba; los cerebros acá, con las normales del generador."""
        p = self.p
        self._asegurar_azar(self._margen_nacer)
        nh, ni = _nacer(p, self.vivo, self.x, self.y, self.rumbo, self.energia, self.edad, self.hacha,
                        self.choco, self.ultimo_golpe, self.arbol_x, self.arbol_y, self.arbol_en_pie, self.azar,
                        self.estado, self._candidatos, self._padres, self._hijos, self._inmigrantes)
        for k in range(nh):
            hijo = self._hijos[k]
            if self.compartido is not None:
                self.pesos[hijo] = self.compartido
            elif self.herencia:
                self.pesos[hijo] = mutar(self.rng, self.pesos[self._padres[k]], p)
            else:
                self.pesos[hijo] = cerebro_al_azar(self.rng, p)
        for k in range(ni):
            inmigrante = self._inmigrantes[k]
            self.pesos[inmigrante] = self.compartido if self.compartido is not None else cerebro_al_azar(self.rng, p)
        self.cuentas[C_NACIMIENTOS] += nh
        self.cuentas[C_INMIGRANTES] += ni
