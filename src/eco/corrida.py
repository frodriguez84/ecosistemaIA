"""La corrida: el loop, los CSV, las fotos, el log y el banco ("El código", en el spec ECOSISTEMA_SOLO).

Una corrida deja en su carpeta:
- corrida.csv: una fila en el tick 0, cada 100.000 ticks y en el último tick (si no es múltiplo);
- examen.csv: una fila por episodio de examen;
- foto_ultima.npz en cada fila (pisando la anterior) y foto_<tick>.npz cada 500.000 ticks, con el 0;
- log.txt: lo que se imprime, con los pasos por segundo (no van al CSV: no se repiten byte a byte).
"""
import csv
import os
import time

import numpy as np

from src.eco import examen as examen_mod
from src.eco.mundo import (C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, C_HAMBRE, C_INMIGRANTES, C_NACIMIENTOS,
                           C_VEJEZ, Mundo)
from src.eco.parametros import ParametrosEco

COLUMNAS_CORRIDA = [
    "semilla", "aprendiz", "herencia", "tick", "vivos", "nacimientos", "inmigrantes", "muertes_hambre",
    "muertes_vejez", "energia_prom", "edad_prom", "manzanas_mapa", "arboles_en_pie", "arboles_cortados",
    "con_hacha", "golpes", "golpes_en_arbol",
] + examen_mod.COLUMNAS_RESUMEN


def ruta_por_defecto(semilla, aprendiz, herencia):
    """results/eco_s<S>_<aprendiz>[_sin_herencia]/: corta, por las rutas de Windows (LEC-026)."""
    return os.path.join("results", f"eco_s{semilla}_{aprendiz}{'' if herencia else '_sin_herencia'}")


def _redondear(fila):
    """Los decimales, con 4 cifras, como en v1: dos corridas con la misma semilla, el mismo archivo."""
    return [round(float(v), 4) if isinstance(v, (float, np.floating)) else v for v in fila]


def fila_corrida(mundo, aprendiz, resumen):
    """La fila del tick de ahora. Vacía las cuentas: son desde la fila anterior."""
    vivos = mundo.vivo
    n = int(vivos.sum())
    c = mundo.cuentas
    fila = [
        mundo.semilla, aprendiz, int(mundo.herencia), mundo.tick, n,
        int(c[C_NACIMIENTOS]), int(c[C_INMIGRANTES]), int(c[C_HAMBRE]), int(c[C_VEJEZ]),
        float(mundo.energia[vivos].mean()) if n else 0.0,
        float(mundo.edad[vivos].mean()) if n else 0.0,
        mundo.n_manzanas,
        int(mundo.arbol_en_pie.sum()),
        int(c[C_CORTADOS]),
        int((mundo.hacha & vivos).sum()),
        int(c[C_GOLPES]),
        int(c[C_GOLPES_ARBOL]),
    ]
    if resumen is None:
        fila += [""] * len(examen_mod.COLUMNAS_RESUMEN)
    else:
        fila += [resumen[col] for col in examen_mod.COLUMNAS_RESUMEN]
    c[:] = 0
    return _redondear(fila)


def guardar_foto(mundo, ruta, aprendiz):
    """El estado del mundo y los cerebros de los vivos. Se escribe en un temporal y se renombra, para
    que el visor nunca lea una foto a medias."""
    vivos = np.flatnonzero(mundo.vivo)
    n_man = mundo.n_manzanas
    datos = {
        "tick": mundo.tick, "semilla": mundo.semilla, "aprendiz": aprendiz, "herencia": mundo.herencia,
        "vivos": vivos, "x": mundo.x[vivos], "y": mundo.y[vivos], "rumbo": mundo.rumbo[vivos],
        "energia": mundo.energia[vivos], "edad": mundo.edad[vivos], "hacha": mundo.hacha[vivos],
        "choco": mundo.choco[vivos], "ultimo_golpe": mundo.ultimo_golpe[vivos], "pesos": mundo.pesos[vivos],
        "arbol_x": mundo.arbol_x, "arbol_y": mundo.arbol_y, "arbol_en_pie": mundo.arbol_en_pie,
        "arbol_golpes": mundo.arbol_golpes, "arbol_cortado": mundo.arbol_cortado,
        "manzana_x": mundo.man_x[:n_man], "manzana_y": mundo.man_y[:n_man],
        "hacha_x": mundo.hacha_x, "hacha_y": mundo.hacha_y,
    }
    temporal = ruta + ".tmp"
    with open(temporal, "wb") as archivo:
        np.savez(archivo, **datos)
    os.replace(temporal, ruta)


def correr(semilla, ticks=None, herencia=True, salida=None, examen=True, p=ParametrosEco(),
           aprendiz="evolucion", eco=print):
    """Una corrida entera. Devuelve la carpeta de salida."""
    ticks = p.ticks if ticks is None else ticks
    salida = salida or ruta_por_defecto(semilla, aprendiz, herencia)
    os.makedirs(salida, exist_ok=True)
    with open(os.path.join(salida, "corrida.csv"), "w", newline="", encoding="utf-8") as f_corrida, \
            open(os.path.join(salida, "examen.csv"), "w", newline="", encoding="utf-8") as f_examen, \
            open(os.path.join(salida, "log.txt"), "w", encoding="utf-8") as f_log:

        def anotar(texto):
            eco(texto)
            f_log.write(texto + "\n")
            f_log.flush()

        anotar(f"Ecosistema: semilla {semilla}, aprendiz {aprendiz}, {'con' if herencia else 'sin'} herencia, "
               f"{ticks} ticks, {'con' if examen else 'sin'} examen -> {salida}")
        e_corrida = csv.writer(f_corrida)
        e_corrida.writerow(COLUMNAS_CORRIDA)
        e_examen = csv.writer(f_examen)
        e_examen.writerow(examen_mod.COLUMNAS_EXAMEN)
        inicio = time.perf_counter()
        mundo = Mundo(p, semilla, herencia)
        anotar(f"  el mundo, armado en {time.perf_counter() - inicio:.1f} s (con la compilación de numba)")
        ultimo = {"t": time.perf_counter(), "pasos": 0}

        def registrar():
            resumen, filas = examen_mod.examinar(mundo) if examen else (None, [])
            for fila in filas:
                e_examen.writerow(_redondear(fila))
            f_examen.flush()
            fila = fila_corrida(mundo, aprendiz, resumen)
            e_corrida.writerow(fila)
            f_corrida.flush()
            guardar_foto(mundo, os.path.join(salida, "foto_ultima.npz"), aprendiz)
            if mundo.tick % p.foto_cada == 0:
                guardar_foto(mundo, os.path.join(salida, f"foto_{mundo.tick}.npz"), aprendiz)
            ahora = time.perf_counter()
            pasos = mundo.pasos_agente - ultimo["pasos"]
            velocidad = pasos / (ahora - ultimo["t"]) if pasos else 0.0
            ultimo["t"], ultimo["pasos"] = ahora, mundo.pasos_agente
            anotar(f"  tick {mundo.tick}: {fila[4]} vivos, energía {fila[9]}, {fila[11]} manzanas, "
                   f"{fila[5]} nacimientos, {fila[13]} árboles cortados; {velocidad:,.0f} pasos de agente/s; "
                   f"{ahora - inicio:.0f} s")

        registrar()
        while mundo.tick < ticks:
            mundo.paso()
            if mundo.tick % p.examen_cada == 0 or mundo.tick == ticks:
                registrar()
        anotar(f"Fin: {ticks} ticks en {time.perf_counter() - inicio:.0f} s")
    return salida


def banco(p=ParametrosEco(), semilla=1, eco=print):
    """El chequeo f: el mundo de la semilla 1 con 256 cerebros al azar, sin muertes ni nacimientos, 5.000
    ticks, sin contar la compilación (la hace un mundo igual, antes). Devuelve los pasos de agente por
    segundo."""
    calentar = Mundo(p, semilla, banco=True, poblacion=p.banco_agentes)
    for _ in range(3):
        calentar.paso()
    mundo = Mundo(p, semilla, banco=True, poblacion=p.banco_agentes)
    inicio = time.perf_counter()
    for _ in range(p.banco_ticks):
        mundo.paso()
    segundos = time.perf_counter() - inicio
    velocidad = p.banco_agentes * p.banco_ticks / segundos
    cumple = "cumple" if velocidad >= p.banco_objetivo else "NO cumple"
    eco(f"Banco: {p.banco_agentes} agentes × {p.banco_ticks} ticks en {segundos:.2f} s -> "
        f"{velocidad:,.0f} pasos de agente por segundo ({cumple} el objetivo de {p.banco_objetivo:,.0f})")
    return velocidad
