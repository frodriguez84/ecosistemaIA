"""El cerebro: 63 entradas → 32 tanh → 7 salidas lineales ("El cerebro", en el spec).

Los pesos de un agente son un vector plano de 2.279 números, en este orden: la primera capa (63 × 32,
por filas), sus 32 sesgos, la segunda capa (32 × 7, por filas) y sus 7 sesgos. Las salidas son tres
grupos: avanzar (no, sí), girar (izquierda, nada, derecha) y golpear (no, sí); cada decisión es la
salida más alta de su grupo (con empate, la primera).
"""
import math

import numpy as np
from numba import njit


def cerebro_al_azar(rng, p):
    """Pesos normales de media 0 y desvío 1/√(entradas de la capa); los sesgos, en 0.

    Es la misma escala para los cerebros al azar, los inmigrantes, la línea base y el comienzo de PPO.
    """
    e, o, s = p.entradas, p.oculta, p.salidas
    pesos = np.zeros(p.n_parametros)
    pesos[:e * o] = rng.standard_normal(e * o) / math.sqrt(e)
    inicio_w2 = e * o + o
    pesos[inicio_w2:inicio_w2 + o * s] = rng.standard_normal(o * s) / math.sqrt(o)
    return pesos


def mutar(rng, pesos, p):
    """El hijo: a cada peso y a cada sesgo se le suma un ruido normal de desvío p.mutacion."""
    return pesos + p.mutacion * rng.standard_normal(pesos.shape[0])


@njit(cache=True)
def decidir(pesos, entradas, oculta, p):
    """Las tres decisiones de un agente: (avanzar 0/1, girar −1/0/1, golpear 0/1).

    `oculta` es un arreglo de trabajo de p.oculta. Las entradas en 0 se saltean: son la mayoría (un
    rayo ve un solo tipo) y sumar 0 no cambia el resultado.
    """
    e = p.rayos * p.tipos + p.entradas_propias
    o = p.oculta
    inicio_b1 = e * o
    inicio_w2 = inicio_b1 + o
    inicio_b2 = inicio_w2 + o * p.salidas
    for j in range(o):
        oculta[j] = pesos[inicio_b1 + j]
    for i in range(e):
        xi = entradas[i]
        if xi != 0.0:
            base = i * o
            for j in range(o):
                oculta[j] += xi * pesos[base + j]
    for j in range(o):
        oculta[j] = math.tanh(oculta[j])
    # Las 7 salidas, sin guardarlas: solo hace falta la más alta de cada grupo
    y0 = pesos[inicio_b2 + 0]
    y1 = pesos[inicio_b2 + 1]
    y2 = pesos[inicio_b2 + 2]
    y3 = pesos[inicio_b2 + 3]
    y4 = pesos[inicio_b2 + 4]
    y5 = pesos[inicio_b2 + 5]
    y6 = pesos[inicio_b2 + 6]
    for j in range(o):
        h = oculta[j]
        base = inicio_w2 + j * 7
        y0 += h * pesos[base + 0]
        y1 += h * pesos[base + 1]
        y2 += h * pesos[base + 2]
        y3 += h * pesos[base + 3]
        y4 += h * pesos[base + 4]
        y5 += h * pesos[base + 5]
        y6 += h * pesos[base + 6]
    avanzar = 1 if y1 > y0 else 0
    if y2 >= y3 and y2 >= y4:
        girar = -1
    elif y3 >= y4:
        girar = 0
    else:
        girar = 1
    golpear = 1 if y6 > y5 else 0
    return avanzar, girar, golpear


@njit(cache=True)
def _elegir(y, a, b, u):
    """Sortea en el grupo de salidas de a a b − 1 con softmax: la primera cuya probabilidad acumulada pasa a u."""
    m = y[a]
    for k in range(a + 1, b):
        m = max(m, y[k])
    total = 0.0
    for k in range(a, b):
        total += math.exp(y[k] - m)
    acumulada = 0.0
    for k in range(a, b - 1):
        acumulada += math.exp(y[k] - m) / total
        if u < acumulada:
            return k - a
    return b - 1 - a


@njit(cache=True)
def sortear(pesos, entradas, oculta, salidas, p, u):
    """Las tres decisiones sorteadas con softmax en cada grupo, como decide PPO (decisión 27), con los uniformes
    u[0], u[1] y u[2]. `oculta` y `salidas` son arreglos de trabajo de p.oculta y p.salidas."""
    e = p.rayos * p.tipos + p.entradas_propias
    o = p.oculta
    s = p.salidas
    inicio_b1 = e * o
    inicio_w2 = inicio_b1 + o
    inicio_b2 = inicio_w2 + o * s
    for j in range(o):
        oculta[j] = pesos[inicio_b1 + j]
    for i in range(e):
        xi = entradas[i]
        if xi != 0.0:
            base = i * o
            for j in range(o):
                oculta[j] += xi * pesos[base + j]
    for k in range(s):
        salidas[k] = pesos[inicio_b2 + k]
    for j in range(o):
        h = math.tanh(oculta[j])
        base = inicio_w2 + j * s
        for k in range(s):
            salidas[k] += h * pesos[base + k]
    return _elegir(salidas, 0, 2, u[0]), _elegir(salidas, 2, 5, u[1]) - 1, _elegir(salidas, 5, 7, u[2])
