"""El examen de cerebros congelados ("El examen", en el spec ECOSISTEMA_SOLO).

Stub de la sesión 1 de la fase 0: no examina, y las columnas del examen de corrida.csv quedan vacías.
La sesión 2 lo completa: 64 cerebros, 4 mapas fijos, 2.000 ticks, con su propio azar.
"""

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


def examinar(mundo):
    """Devuelve (resumen, filas): el resumen para corrida.csv (o None) y las filas de examen.csv.

    Stub: todavía no examina. No toca el azar de la corrida, como el examen de verdad.
    """
    return None, []
