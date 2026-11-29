"""Los agentes programados de la calibración ("La calibración (fase 0)", en el spec ECOSISTEMA_SOLO).

Deciden con lo mismo que ve la red: las 63 entradas (los 12 rayos por 5 tipos, la energía, si tiene el
hacha y si chocó en el tick anterior). Juegan el examen como un cerebro más (`examen.examinar_cerebros`
con su política). El azar no está acá: son cerebros al azar puros, con la política de la red.

- recolector: el seguidor del prototipo, con las decisiones discretas. Si el rayo que ve la manzana más
  cercana es uno de los 2 del centro, no gira; si está a un costado, gira hacia ese lado. Siempre avanza.
  Si chocó, gira a la derecha hasta que vuelve a moverse. No golpea.
- talador: con el hacha, si un rayo ve un árbol a 12 px o menos, golpea; si ve un árbol más lejos, va
  hacia el más cercano, con la misma regla de giro; si no, recolecta. Sin el hacha, si ve un hacha, va
  hacia la más cercana; si no, recolecta.
- golpea siempre: el talador, que además decide golpear en todos los ticks.

Lo que el spec no fija, decidido en la sesión 2: mientras golpea, el talador sigue yendo hacia el árbol
(avanza y gira hacia él), así no se queda golpeando un árbol que ve a 12 px pero tiene el centro a más
de 26 (la celda de 4 px corre el toque); pegado al tronco está a 20. Fuera de eso, si chocó, gira a la
derecha antes de ir hacia el árbol o el hacha, como el recolector.
"""
from numba import njit

from src.eco.vision import T_ARBOL, T_HACHA, T_MANZANA, lado_rayo, rayo_mas_cercano

POLITICA_RED = 0
RECOLECTOR = 1
TALADOR = 2
GOLPEA_SIEMPRE = 3
POLITICA_SORTEO = 4  # la red, sorteando con softmax: PPO en el examen (decisión 27); no es un programado

# Para calibracion.csv y el log
NOMBRES = {POLITICA_RED: "azar", RECOLECTOR: "recolector", TALADOR: "talador", GOLPEA_SIEMPRE: "golpea_siempre"}


@njit(cache=True)
def decidir_programado(politica, entradas, p):
    """Las tres decisiones de un programado: (avanzar 0/1, girar −1/0/1, golpear 0/1)."""
    nv = p.rayos * p.tipos
    tiene_hacha = entradas[nv + 1] > 0.5
    choco = entradas[nv + 2] > 0.5
    siempre = 1 if politica == GOLPEA_SIEMPRE else 0
    if politica == TALADOR or politica == GOLPEA_SIEMPRE:
        if tiene_hacha:
            r, v = rayo_mas_cercano(entradas, T_ARBOL, p)
            # 1 − d/150 con d de 12 px o menos (con un margen por el redondeo)
            if r >= 0 and v >= 1.0 - p.talador_alcance / p.alcance - 1e-9:
                return 1, lado_rayo(r, p), 1
            if r >= 0 and not choco:
                return 1, lado_rayo(r, p), siempre
        else:
            r, v = rayo_mas_cercano(entradas, T_HACHA, p)
            if r >= 0 and not choco:
                return 1, lado_rayo(r, p), siempre
    # Recolectar
    if choco:
        return 1, 1, siempre
    r, v = rayo_mas_cercano(entradas, T_MANZANA, p)
    return 1, lado_rayo(r, p), siempre
