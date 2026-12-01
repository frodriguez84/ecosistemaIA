"""La corrida: el loop, los CSV, las fotos, el log y el banco ("El código", en el spec ECOSISTEMA_SOLO).

Una corrida deja en su carpeta:
- corrida.csv: una fila en el tick 0, cada 100.000 ticks y en el último tick (si no es múltiplo);
- examen.csv: una fila por episodio de examen (con PPO, sorteando) y, con PPO, examen_mas_alta.csv: el mismo
  examen con la salida más alta, sin criterio (decisión 27);
- foto_ultima.npz en cada fila (pisando la anterior) y foto_<tick>.npz cada 500.000 ticks, con el 0;
- log.txt: lo que se imprime, con los pasos por segundo (no van al CSV: no se repiten byte a byte).

También están acá los chequeos de la calibración que tienen su comando: el banco (f) y los programados en
el examen (a a d, `calibrar`).
"""
import csv
import io
import os
import time

import numpy as np

from src.eco import examen as examen_mod
from src.eco.cerebro import cerebro_al_azar
from src.eco.mundo import (C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, C_HAMBRE, C_INMIGRANTES, C_NACIMIENTOS,
                           C_VEJEZ, Mundo)
from src.eco.parametros import ParametrosEco
from src.eco.programados import GOLPEA_SIEMPRE, NOMBRES, POLITICA_RED, RECOLECTOR, TALADOR

COLUMNAS_CORRIDA = [
    "semilla", "aprendiz", "herencia", "tick", "vivos", "nacimientos", "inmigrantes", "muertes_hambre",
    "muertes_vejez", "energia_prom", "edad_prom", "manzanas_mapa", "arboles_en_pie", "arboles_cortados",
    "con_hacha", "golpes", "golpes_en_arbol",
] + examen_mod.COLUMNAS_RESUMEN

# Si el visor está leyendo la foto, reemplazarla se reintenta: hasta 20 veces, cada 0,1 s (del código, no del spec)
REEMPLAZO_INTENTOS = 20
REEMPLAZO_ESPERA = 0.1


def ruta_por_defecto(semilla, aprendiz, herencia, techo=None, rebrote=None):
    """results/eco_s<S>_<aprendiz>[_sin_herencia][_techo<N>][_rebrote<N>]/: corta, por las rutas de Windows (LEC-026).
    Con otro techo o rebrote que los del spec (`--techo`, decisión 29; `--rebrote`, decisión 30), los lleva en el
    nombre: no pisa las corridas con los de siempre."""
    nombre = f"eco_s{semilla}_{aprendiz}{'' if herencia else '_sin_herencia'}"
    if techo is not None and techo != ParametrosEco().techo:
        nombre += f"_techo{techo}"
    if rebrote is not None and rebrote != ParametrosEco().rebrote:
        nombre += f"_rebrote{rebrote}"
    return os.path.join("results", nombre)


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
    """El estado del mundo y los cerebros de los vivos: en `pesos`, una fila por vivo o, en PPO, una sola, el cerebro
    compartido. Se escribe en un temporal y se renombra, para que el visor nunca lea una foto a medias."""
    vivos = np.flatnonzero(mundo.vivo)
    n_man = mundo.n_manzanas
    pesos = mundo.pesos[vivos] if mundo.compartido is None else mundo.compartido[np.newaxis, :]
    datos = {
        "tick": mundo.tick, "semilla": mundo.semilla, "aprendiz": aprendiz, "herencia": mundo.herencia,
        "vivos": vivos, "x": mundo.x[vivos], "y": mundo.y[vivos], "rumbo": mundo.rumbo[vivos],
        "energia": mundo.energia[vivos], "edad": mundo.edad[vivos], "hacha": mundo.hacha[vivos],
        "choco": mundo.choco[vivos], "ultimo_golpe": mundo.ultimo_golpe[vivos], "pesos": pesos,
        "arbol_x": mundo.arbol_x, "arbol_y": mundo.arbol_y, "arbol_en_pie": mundo.arbol_en_pie,
        "arbol_golpes": mundo.arbol_golpes, "arbol_cortado": mundo.arbol_cortado,
        "manzana_x": mundo.man_x[:n_man], "manzana_y": mundo.man_y[:n_man],
        "hacha_x": mundo.hacha_x, "hacha_y": mundo.hacha_y,
    }
    temporal = ruta + ".tmp"
    with open(temporal, "wb") as archivo:
        np.savez(archivo, **datos)
    # En Windows, una foto que alguien tiene abierta no se puede reemplazar: el visor la lee entera en un
    # instante (leer_foto), y la corrida espera ese instante en lugar de caerse
    for intento in range(REEMPLAZO_INTENTOS):
        try:
            os.replace(temporal, ruta)
            return
        except PermissionError:
            if intento == REEMPLAZO_INTENTOS - 1:
                raise
            time.sleep(REEMPLAZO_ESPERA)


def leer_foto(ruta):
    """Una foto, entera en memoria: el archivo se cierra enseguida, para no trabar a la corrida que la
    reemplaza. Devuelve {campo: arreglo}, con los campos de guardar_foto."""
    with open(ruta, "rb") as archivo:
        contenido = archivo.read()
    with np.load(io.BytesIO(contenido)) as foto:
        return {campo: foto[campo] for campo in foto.files}


def correr(semilla, ticks=None, herencia=True, salida=None, examen=True, p=ParametrosEco(),
           aprendiz="evolucion", eco=print):
    """Una corrida entera, con la evolución o con PPO (`aprendiz`). Devuelve la carpeta de salida."""
    if aprendiz not in ("evolucion", "ppo"):
        raise ValueError(f"aprendiz desconocido: {aprendiz}")
    if aprendiz == "ppo" and not herencia:
        raise ValueError("sin herencia va solo con la evolución: la línea base de PPO es la de la evolución")
    ticks = p.ticks if ticks is None else ticks
    salida = salida or ruta_por_defecto(semilla, aprendiz, herencia, p.techo, p.rebrote)
    os.makedirs(salida, exist_ok=True)
    with open(os.path.join(salida, "corrida.csv"), "w", newline="", encoding="utf-8") as f_corrida, \
            open(os.path.join(salida, "examen.csv"), "w", newline="", encoding="utf-8") as f_examen, \
            open(os.path.join(salida, "log.txt"), "w", encoding="utf-8") as f_log:

        def anotar(texto):
            eco(texto)
            f_log.write(texto + "\n")
            f_log.flush()

        otros = "" if p.techo == ParametrosEco().techo else f", techo {p.techo}"
        if p.rebrote != ParametrosEco().rebrote:
            otros += f", rebrote {p.rebrote} (el examen, {ParametrosEco().rebrote})"
        anotar(f"Ecosistema: semilla {semilla}, aprendiz {aprendiz}, {'con' if herencia else 'sin'} herencia, "
               f"{ticks} ticks, {'con' if examen else 'sin'} examen{otros} -> {salida}")
        e_corrida = csv.writer(f_corrida)
        e_corrida.writerow(COLUMNAS_CORRIDA)
        e_examen = csv.writer(f_examen)
        e_examen.writerow(examen_mod.COLUMNAS_EXAMEN)
        inicio = time.perf_counter()
        mundo = Mundo(p, semilla, herencia, compartido=aprendiz == "ppo")
        alumno = None
        if aprendiz == "ppo":
            from src.eco.ppo import PPO  # torch, solo si aprende PPO
            alumno = PPO(mundo, semilla)
        anotar(f"  el mundo, armado en {time.perf_counter() - inicio:.1f} s (con la compilación de numba)")
        ultimo = {"t": time.perf_counter(), "pasos": 0}
        # PPO, en el examen, sortea (decisión 27); con la salida más alta, en examen_mas_alta.csv, sin criterio
        ruta_alta = os.path.join(salida, "examen_mas_alta.csv") if alumno and examen else None
        if ruta_alta:
            with open(ruta_alta, "w", newline="", encoding="utf-8") as f_alta:
                csv.writer(f_alta).writerow(examen_mod.COLUMNAS_EXAMEN)

        def registrar():
            resumen, filas = examen_mod.examinar(mundo, aprendiz) if examen else (None, [])
            for fila in filas:
                e_examen.writerow(_redondear(fila))
            f_examen.flush()
            if ruta_alta:
                _resumen_alta, filas_alta = examen_mod.examinar(mundo, aprendiz, mas_alta=True)
                with open(ruta_alta, "a", newline="", encoding="utf-8") as f_alta:
                    csv.writer(f_alta).writerows(_redondear(fila) for fila in filas_alta)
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
                   f"{ahora - inicio:.0f} s" + (f"; {alumno.resumen()}" if alumno else ""))

        registrar()
        decisiones = alumno.decidir if alumno else None
        while mundo.tick < ticks:
            mundo.paso(decisiones)
            if alumno:
                alumno.anotar(mundo)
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


COLUMNAS_CALIBRACION = ["programado", "juego"] + examen_mod.COLUMNAS_RESUMEN


def chequeos_programados(resumenes, p=ParametrosEco()):
    """Los chequeos a a d, de los resúmenes del examen de cada programado: {nombre: [resumen por juego]}.
    Devuelve [(letra, qué pide, lo medido, cumple)]."""
    azar = resumenes["azar"]
    rec = resumenes["recolector"][0]
    tal = resumenes["talador"][0]
    gol = resumenes["golpea_siempre"][0]
    balances_azar = [r["examen_balance"] for r in azar]
    precision = gol["examen_precision"]
    return [
        ("a", "el azar: examen_balance < 0 en los juegos",
         "balance " + ", ".join(f"{b:.2f}" for b in balances_azar), all(b < 0 for b in balances_azar)),
        ("b", f"el recolector: examen_manzanas >= {p.chequeo_b_manzanas:g} y examen_balance > 0",
         f"manzanas {rec['examen_manzanas']:.2f}, balance {rec['examen_balance']:.2f}",
         rec["examen_manzanas"] >= p.chequeo_b_manzanas and rec["examen_balance"] > 0),
        ("c", f"el talador: examen_arboles >= {p.chequeo_c_arboles:g} y examen_balance >= "
              f"{p.chequeo_c_veces:g} × el del recolector",
         f"árboles {tal['examen_arboles']:.2f}, balance {tal['examen_balance']:.2f} "
         f"(el recolector × {p.chequeo_c_veces:g}: {p.chequeo_c_veces * rec['examen_balance']:.2f})",
         tal["examen_arboles"] >= p.chequeo_c_arboles
         and tal["examen_balance"] >= p.chequeo_c_veces * rec["examen_balance"]),
        ("d", f"golpea siempre: examen_precision < {p.criterio_precision:g} (la condicional del criterio 16) y "
              f"examen_balance < el del talador",
         f"precisión {precision if precision == '' else f'{precision:.3f}'}, balance {gol['examen_balance']:.2f}",
         precision != "" and precision < p.criterio_precision and gol["examen_balance"] < tal["examen_balance"]),
    ]


def calibrar(p=ParametrosEco(), salida=None, eco=print):
    """Los chequeos a a d: los programados en el examen (los 64 lugares × 4 mapas, 256 episodios cada uno).
    El azar son 64 cerebros al azar puros por juego, sorteados con Generator(PCG64(S)) para S de 1 a 5.
    Deja calibracion.csv (una fila por programado y juego) y log.txt. Devuelve los chequeos."""
    salida = salida or os.path.join("results", "eco_calibracion")
    os.makedirs(salida, exist_ok=True)
    n = p.examen_cerebros
    juegos = []
    for s in range(1, p.calibracion_juegos_azar + 1):
        rng = np.random.Generator(np.random.PCG64(s))
        pesos = np.array([cerebro_al_azar(rng, p) for _ in range(n)])
        juegos.append((POLITICA_RED, s, pesos))
    vacios = np.zeros((n, p.n_parametros))
    juegos += [(RECOLECTOR, 1, vacios), (TALADOR, 1, vacios), (GOLPEA_SIEMPRE, 1, vacios)]
    resumenes = {}
    with open(os.path.join(salida, "calibracion.csv"), "w", newline="", encoding="utf-8") as f_cal, \
            open(os.path.join(salida, "log.txt"), "w", encoding="utf-8") as f_log:

        def anotar(texto):
            eco(texto)
            f_log.write(texto + "\n")
            f_log.flush()

        anotar(f"Calibración: los programados en el examen ({n} lugares × {p.examen_mapas} mapas, "
               f"{p.examen_ticks} ticks) -> {salida}")
        escritor = csv.writer(f_cal)
        escritor.writerow(COLUMNAS_CALIBRACION)
        for politica, juego, pesos in juegos:
            inicio = time.perf_counter()
            resumen = examen_mod.resumir(examen_mod.examinar_cerebros(p, pesos, politica), p)
            nombre = NOMBRES[politica]
            resumenes.setdefault(nombre, []).append(resumen)
            escritor.writerow(_redondear([nombre, juego] + [resumen[c] for c in examen_mod.COLUMNAS_RESUMEN]))
            f_cal.flush()
            columnas = examen_mod.COLUMNAS_RESUMEN[1:]
            valores = _redondear([resumen[c] for c in columnas])
            anotar(f"  {nombre} {juego}: " + ", ".join(f"{c[len('examen_'):]} {v}" for c, v in zip(columnas, valores))
                   + f"; {time.perf_counter() - inicio:.1f} s")
        chequeos = chequeos_programados(resumenes, p)
        for letra, pide, medido, cumple in chequeos:
            anotar(f"Chequeo {letra} ({pide}): {medido} -> {'cumple' if cumple else 'NO cumple'}")
    return chequeos
