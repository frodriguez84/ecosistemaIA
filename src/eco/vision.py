"""La visión: la grilla del mundo y los 12 rayos de cada agente ("La visión", en el spec).

La grilla tiene celdas de 4 px. Cada celda guarda un código: vacío, árbol, manzana, hacha o, para un
agente, AGENTE0 más su número. Se estampan en este orden, pisando lo anterior: los árboles, las hachas,
las manzanas y los agentes vivos, cada objeto en las celdas cuyo centro queda adentro de su radio.

Cada rayo mira la grilla cada 3 px, desde los 9 px del centro hasta los 150. Lo primero que toca es lo
que ve; una muestra afuera del mapa es pared, y un rayo no se ve a sí mismo. Por rayo y por tipo entra
a la red 1 − d/150 si lo primero que toca es de ese tipo, a d px; si no, 0.
"""
import math

import numpy as np
from numba import njit

# Los códigos de la grilla. Los de árbol, manzana y hacha son también su tipo en la entrada.
VACIO = 0
ARBOL = 1
MANZANA = 2
HACHA = 3
AGENTE0 = 10

# Los tipos de la entrada, en el orden del spec
T_PARED = 0
T_ARBOL = 1
T_MANZANA = 2
T_HACHA = 3
T_AGENTE = 4


@njit(cache=True)
def estampar(grilla, celda, x, y, radio, codigo):
    """Escribe el código en las celdas cuyo centro queda a `radio` o menos de (x, y)."""
    gh, gw = grilla.shape
    i0 = max(int(math.floor((y - radio) / celda)), 0)
    i1 = min(int(math.floor((y + radio) / celda)), gh - 1)
    j0 = max(int(math.floor((x - radio) / celda)), 0)
    j1 = min(int(math.floor((x + radio) / celda)), gw - 1)
    r2 = radio * radio
    for i in range(i0, i1 + 1):
        dy = (i + 0.5) * celda - y
        for j in range(j0, j1 + 1):
            dx = (j + 0.5) * celda - x
            if dx * dx + dy * dy <= r2:
                grilla[i, j] = codigo


@njit(cache=True)
def llenar_grilla(grilla, p, arbol_x, arbol_y, arbol_en_pie, hacha_x, hacha_y, man_x, man_y, n_man,
                  ag_x, ag_y, vivo):
    """La grilla entera, en el orden del spec: árboles, hachas, manzanas y agentes vivos."""
    grilla[:, :] = VACIO
    for t in range(arbol_x.shape[0]):
        if arbol_en_pie[t]:
            estampar(grilla, p.celda, arbol_x[t], arbol_y[t], p.radio_arbol, ARBOL)
    for h in range(hacha_x.shape[0]):
        estampar(grilla, p.celda, hacha_x[h], hacha_y[h], p.radio_hacha, HACHA)
    for m in range(n_man):
        estampar(grilla, p.celda, man_x[m], man_y[m], p.radio_manzana, MANZANA)
    for a in range(ag_x.shape[0]):
        if vivo[a]:
            estampar(grilla, p.celda, ag_x[a], ag_y[a], p.radio_agente, AGENTE0 + a)


@njit(cache=True)
def desvios_rayos(p):
    """El coseno y el seno del ángulo de cada rayo respecto del rumbo.

    Los rayos van en el centro de cada sector del campo: con 12 en 180°, de −82,5° a +82,5° del rumbo.
    Los negativos son los de la izquierda (en pantalla, con y para abajo).
    """
    co = np.empty(p.rayos)
    so = np.empty(p.rayos)
    for r in range(p.rayos):
        off = -p.campo / 2.0 + p.campo * (r + 0.5) / p.rayos
        co[r] = math.cos(off)
        so[r] = math.sin(off)
    return co, so


@njit(cache=True)
def rayos_agente(grilla, p, co, so, x, y, rumbo, propio, salida):
    """Los rayos de un agente en (x, y) con ese rumbo. Escribe en `salida` (rayos × tipos, en cero).

    `co` y `so` salen de desvios_rayos: cada dirección es el rumbo rotado por el ángulo del rayo, así
    no se calculan dos trigonométricas por rayo.
    """
    gh, gw = grilla.shape
    muestras = int((p.alcance - p.inicio_rayo) / p.paso_rayo + 1e-9) + 1
    cr = math.cos(rumbo)
    sr = math.sin(rumbo)
    propio_codigo = AGENTE0 + propio
    for r in range(p.rayos):
        c = cr * co[r] - sr * so[r]
        s = sr * co[r] + cr * so[r]
        for q in range(muestras):
            d = p.inicio_rayo + q * p.paso_rayo
            px = x + c * d
            py = y + s * d
            if px < 0.0 or py < 0.0 or px >= p.ancho or py >= p.alto:
                tipo = T_PARED
            else:
                v = grilla[min(int(py / p.celda), gh - 1), min(int(px / p.celda), gw - 1)]
                if v == VACIO or v == propio_codigo:
                    continue
                tipo = T_AGENTE if v >= AGENTE0 else v
            salida[r * p.tipos + tipo] = 1.0 - d / p.alcance
            break


@njit(cache=True)
def rayo_mas_cercano(entradas, tipo, p):
    """El rayo cuyo primer toque es de ese tipo y más cerca, y su entrada: (rayo, 1 − d/150), o (−1, 0).

    Con empate (la misma muestra en dos rayos), el más cercano al centro; si siguen empatados, el de la
    izquierda. Lo usan el examen ("una manzana a un costado") y los programados.
    """
    mejor = -1
    mejor_v = 0.0
    mejor_c = 0
    for r in range(p.rayos):
        v = entradas[r * p.tipos + tipo]
        if v > 0.0:
            c = abs(2 * r - (p.rayos - 1))  # la distancia al centro, en medios rayos
            if mejor < 0 or v > mejor_v or (v == mejor_v and c < mejor_c):
                mejor = r
                mejor_v = v
                mejor_c = c
    return mejor, mejor_v


@njit(cache=True)
def lado_rayo(r, p):
    """El lado del rayo r, como el giro que va hacia él: −1 a la izquierda, 1 a la derecha y 0 si es uno de
    los del centro (o si r es −1). Girar −1 baja el rumbo, hacia los rayos de ángulo negativo."""
    if r < 0:
        return 0
    n_lado = (p.rayos - p.rayos_centro) // 2
    if r < n_lado:
        return -1
    if r >= p.rayos - n_lado:
        return 1
    return 0
