"""El diagnóstico de dónde se traba la evolución (decisión 23 del spec docs/specs/active/ECOSISTEMA_SOLO.md). Las
preguntas, escritas antes de medir, y lo medido, en docs/qa/AnalisisQA.md#eco-diagnostico.

Lee las fotos de la tanda de la fase 2 (results/eco_s<S>_evolucion/foto_<tick>.npz) y escribe en results/eco_diag/,
nunca en las carpetas de la tanda. No cambia src/eco/: usa sus funciones tal cual.

a. De qué viven en la corrida. Desde la foto, `Mundo.desde_foto(foto, S)` anda 20.000 ticks con las reglas de su
   corrida y la semilla S de la corrida como azar (como el visor), con las cuentas de cada agente: las manzanas que come
   según de dónde vienen (aparecida sola, de un árbol al que le pegó, de uno al que no, de uno con golpes de antes de la
   foto, o de las que ya estaban en la foto), los golpes, con el hacha y sin ella, los que dan en un árbol y los cortes.
   Con ~220 agentes por tick en orden al azar, del estado antes y después de `Mundo.paso` no se sabe quién comió qué
   manzana: los pasos 3 a 5 del tick están copiados acá (`_actuar_y_mundo_medido`, de `mundo._actuar_y_mundo`), con
   las mismas llamadas a `actuar_agente` y `rebrotar`, en el mismo orden y con el mismo azar, mirando cada turno. El
   origen de cada manzana se sigue por su lugar en el mapa. Control: al final, el mundo es el de `Mundo.paso`, arreglo
   por arreglo.
b. El mapa o estar solos. Los 64 cerebros del examen de la foto, con el código del examen, en tres mundos: A, los 4
   mapas del examen; B, los árboles en pie, las hachas y las manzanas de la foto (los cortados no rebrotan); C, lo de
   B con las manzanas hasta 70. De referencia, el recolector, el talador y 64 cerebros al azar. Control: A da las filas
   de examen.csv del tick de la foto.
c. La semilla 2 entre el examen del 2.500.000 y el del 3.000.000: sus filas de examen.csv (a y b, con las dos fotos).

Con --aprendiz ppo (decisión 26, la lectura de PPO), solo b, con las fotos del 3.000.000 de la tanda de PPO
(results/eco_s<S>_ppo/): el cerebro compartido en los 64 lugares, sorteando como en su examen ("cerebros", decisión
27) y con la salida más alta ("cerebros_mas_alta"); el control de A, contra examen.csv y examen_mas_alta.csv. La a no
va con PPO: su tick medido decide con la salida más alta, y el `Mundo.paso` de una foto de PPO sortea. Con --tanda
(con {s} en lugar de la semilla, como en analizar_eco.py), las fotos de PPO salen de otras carpetas (por ejemplo, las
de la tanda con el techo en 150, results/eco_s{s}_ppo_techo150).

Uso:
    python mediciones/diagnostico_eco.py [--salida results/eco_diag] [--ticks 20000] [--fotos 1:3000000,2:2500000]
    python mediciones/diagnostico_eco.py --aprendiz ppo [--salida results/eco_diag_ppo] [--fotos 1:3000000,...]
        [--tanda results/eco_s{s}_ppo_techo150]
Deja a_agentes.csv (una fila por agente y foto), a_resumen.csv, b_episodios.csv, b_resumen.csv, c_resumen.csv y
log.txt (con PPO, solo b_episodios.csv, b_resumen.csv y log.txt), e imprime el SHA-256 de cada CSV.
"""
import argparse
import csv
import hashlib
import os
import sys
import time

import numpy as np
from numba import njit

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from src.eco import examen as ex  # noqa: E402
from src.eco.cerebro import cerebro_al_azar  # noqa: E402
from src.eco.corrida import _redondear, leer_foto  # noqa: E402
from src.eco.mundo import (C_CORTADOS, C_GOLPES, C_GOLPES_ARBOL, C_HAMBRE, C_NACIMIENTOS, C_VEJEZ, DOS_PI,  # noqa: E402
                           E_CURSOR, E_MANZANAS, E_VIVOS, N_CUENTAS, NUNCA, Mundo, _decidir_todos, _lugar_agente,
                           actuar_agente, poner_manzana, rebrotar)
from src.eco.parametros import ParametrosEco  # noqa: E402
from src.eco.programados import POLITICA_RED, POLITICA_SORTEO, RECOLECTOR, TALADOR  # noqa: E402
from src.eco.vision import desvios_rayos  # noqa: E402

P = ParametrosEco()
FOTOS = [(1, 3_000_000), (2, 2_500_000), (2, 3_000_000), (3, 3_000_000), (4, 3_000_000), (5, 3_000_000)]
FOTOS_PPO = [(s, 3_000_000) for s in range(1, 6)]
TICKS_A = 20_000

# --- a. De qué viven en la corrida ---------------------------------------------------------------

ORIGEN_SOLA = -1   # apareció sola, después de la foto
ORIGEN_FOTO = -2   # ya estaba en la foto: la foto no guarda de dónde vino
# Un origen de 0 en adelante es el número del corte del árbol que la soltó

# Las cuentas de cada agente
A_TICKS = 0             # los ticks que vivió (los turnos que jugó)
A_TICKS_HACHA = 1       # de esos, los que empezó con el hacha
A_SOLA = 2              # manzanas que aparecieron solas
A_PROPIA = 3            # que soltó un árbol al que él le pegó
A_AJENA = 4             # que soltó un árbol al que no le pegó
A_DUDOSA = 5            # de un árbol con golpes de antes de la foto, al que no le pegó después
A_FOTO = 6              # de las que ya estaban en la foto
A_CON_HACHA = 7         # de todas sus manzanas, las que comió en un turno que empezó con el hacha
A_GOLPES = 8
A_GOLPES_HACHA = 9
A_GOLPES_HACHA_ARBOL = 10
A_CORTES = 11
N_A = 12
COLUMNAS_CUENTA = ["ticks", "ticks_hacha", "manzanas_sola", "manzanas_propia", "manzanas_ajena", "manzanas_dudosa",
                   "manzanas_foto", "manzanas_con_hacha", "golpes", "golpes_hacha", "golpes_hacha_arbol", "cortes"]
COLUMNAS_AGENTES = ["semilla", "tick_foto", "agente", "de_la_foto", "murio"] + COLUMNAS_CUENTA

# Lo que el kernel cuenta como error: tiene que dar 0
ERR_PAREJA = 0   # una manzana nueva sin un corte en ese turno, o una que falta sin que nadie coma
ERR_SUELTA = 1   # una manzana comida cuyo origen no coincide con su man_suelta
ERR_ARBOL = 2    # un golpe en un árbol sin un árbol que cambió, o más golpeadores que golpes para talar
N_ERR = 3


@njit(cache=True)
def _emparejar(n0, n1, pre_x, pre_y, pre_origen, man_x, man_y, origen, pre_ok, post_ok, nuevo):
    """Empareja las manzanas de después (0..n1) con las de antes (0..n0) por su lugar: la que estaba conserva su
    origen, y la que no estaba recibe `nuevo`. Devuelve (cuántas faltan, el origen de una que falta, cuántas nuevas)."""
    for j in range(n0):
        pre_ok[j] = False
    for i in range(n1):
        post_ok[i] = False
    # Las que siguen en su lugar del arreglo
    for i in range(min(n0, n1)):
        if man_x[i] == pre_x[i] and man_y[i] == pre_y[i]:
            origen[i] = pre_origen[i]
            pre_ok[i] = True
            post_ok[i] = True
    # Las que se movieron (la última pasa al lugar de la que se va) y las nuevas
    nuevas = 0
    for i in range(n1):
        if post_ok[i]:
            continue
        par = -1
        for j in range(n0):
            if not pre_ok[j] and man_x[i] == pre_x[j] and man_y[i] == pre_y[j]:
                par = j
                break
        if par >= 0:
            origen[i] = pre_origen[par]
            pre_ok[par] = True
        else:
            origen[i] = nuevo
            nuevas += 1
    faltan = 0
    origen_falta = 0
    for j in range(n0):
        if not pre_ok[j]:
            faltan += 1
            origen_falta = pre_origen[j]
    return faltan, origen_falta, nuevas


@njit(cache=True)
def _actuar_y_mundo_medido(tick, p, vivo, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe, dec_avanzar,
                           dec_girar, dec_golpear, arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado, man_x,
                           man_y, man_suelta, hacha_x, hacha_y, orden, azar, estado, cuentas, uid, cuenta, origen,
                           pre_x, pre_y, pre_origen, pre_ok, post_ok, pre_golpes, pre_en_pie, golpeadores,
                           n_golpeadores, golpes_de_antes, ev_golpeadores, ev_n, ev_de_antes, n_ev, errores):
    """Los pasos 3 a 5 de `mundo._actuar_y_mundo` (sin el banco): las mismas llamadas, en el mismo orden y con el mismo
    azar, mirando cada turno. Devuelve cuántos vivos pueden tener un hijo."""
    cursor = estado[E_CURSOR]
    n_man = estado[E_MANZANAS]
    n_vivos = estado[E_VIVOS]

    # 3. Actuar, en un orden al azar (Fisher-Yates, como el mundo)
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
        u = uid[a]
        # Antes del turno
        n0 = n_man
        for i in range(n0):
            pre_x[i] = man_x[i]
            pre_y[i] = man_y[i]
            pre_origen[i] = origen[i]
        for t in range(arbol_x.shape[0]):
            pre_golpes[t] = arbol_golpes[t]
            pre_en_pie[t] = arbol_en_pie[t]
        golpes0 = cuentas[C_GOLPES]
        en_arbol0 = cuentas[C_GOLPES_ARBOL]
        cortados0 = cuentas[C_CORTADOS]
        tenia = hacha[a]

        n_man, cursor, comida, _gasto = actuar_agente(
            a, tick, p, x, y, rumbo, energia, edad, hacha, choco, ultimo_golpe, dec_avanzar[a], dec_girar[a],
            dec_golpear[a], arbol_x, arbol_y, arbol_en_pie, arbol_golpes, arbol_cortado, man_x, man_y,
            man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas)

        # Los golpes: el árbol golpeado es el que cambió su contador o dejó de estar en pie
        cuenta[u, A_TICKS] += 1
        if tenia:
            cuenta[u, A_TICKS_HACHA] += 1
        golpes = cuentas[C_GOLPES] - golpes0
        cuenta[u, A_GOLPES] += golpes
        if tenia:
            cuenta[u, A_GOLPES_HACHA] += golpes
        evento = -1
        if cuentas[C_GOLPES_ARBOL] != en_arbol0:
            cuenta[u, A_GOLPES_HACHA_ARBOL] += 1
            arbol = -1
            for t in range(arbol_x.shape[0]):
                if arbol_golpes[t] != pre_golpes[t] or arbol_en_pie[t] != pre_en_pie[t]:
                    arbol = t
                    break
            if arbol < 0:
                errores[ERR_ARBOL] += 1
            else:
                ya = False
                for i in range(n_golpeadores[arbol]):
                    if golpeadores[arbol, i] == u:
                        ya = True
                if not ya:
                    if n_golpeadores[arbol] >= golpeadores.shape[1]:
                        errores[ERR_ARBOL] += 1
                    else:
                        golpeadores[arbol, n_golpeadores[arbol]] = u
                        n_golpeadores[arbol] += 1
                if cuentas[C_CORTADOS] != cortados0:
                    cuenta[u, A_CORTES] += 1
                    evento = n_ev[0]
                    n_ev[0] += 1
                    ev_n[evento] = n_golpeadores[arbol]
                    for i in range(n_golpeadores[arbol]):
                        ev_golpeadores[evento, i] = golpeadores[arbol, i]
                    ev_de_antes[evento] = golpes_de_antes[arbol]
                    n_golpeadores[arbol] = 0
                    golpes_de_antes[arbol] = False

        # Las manzanas: si comió o si su golpe soltó manzanas, se emparejan las de después con las de antes
        if comida > 0 or evento >= 0:
            faltan, origen_falta, nuevas = _emparejar(n0, n_man, pre_x, pre_y, pre_origen, man_x, man_y, origen,
                                                      pre_ok, post_ok, evento)
            if (nuevas > 0 and evento < 0) or faltan > 1 or (comida == 0 and faltan > 0):
                errores[ERR_PAREJA] += 1
            if comida > 0:
                if faltan == 1:
                    o = origen_falta
                else:
                    o = evento  # comió una de las que acababa de soltar su golpe
                    if evento < 0:
                        errores[ERR_PAREJA] += 1
                if (comida == 2) != (o >= 0):
                    errores[ERR_SUELTA] += 1
                if tenia:
                    cuenta[u, A_CON_HACHA] += 1
                if o == ORIGEN_SOLA:
                    cuenta[u, A_SOLA] += 1
                elif o == ORIGEN_FOTO:
                    cuenta[u, A_FOTO] += 1
                else:
                    propia = False
                    for i in range(ev_n[o]):
                        if ev_golpeadores[o, i] == u:
                            propia = True
                    if propia:
                        cuenta[u, A_PROPIA] += 1
                    elif ev_de_antes[o]:
                        cuenta[u, A_DUDOSA] += 1
                    else:
                        cuenta[u, A_AJENA] += 1

    # 4. Morir, con su causa
    n_elegibles = 0
    for a in range(vivo.shape[0]):
        if vivo[a]:
            if energia[a] <= 0.0:
                vivo[a] = False
                n_vivos -= 1
                cuentas[C_HAMBRE] += 1
            elif edad[a] >= p.edad_max:
                vivo[a] = False
                n_vivos -= 1
                cuentas[C_VEJEZ] += 1
            elif energia[a] >= p.umbral_hijo:
                n_elegibles += 1

    # 5. El mundo: vuelven los árboles (las manzanas que quedan adentro del tronco nuevo se borran)...
    n0 = n_man
    for i in range(n0):
        pre_x[i] = man_x[i]
        pre_y[i] = man_y[i]
        pre_origen[i] = origen[i]
    n_man, cursor, vueltos = rebrotar(tick, p, arbol_x, arbol_y, arbol_en_pie, arbol_cortado, x, y, vivo,
                                      hacha_x, hacha_y, man_x, man_y, man_suelta, n_man, azar, cursor)
    if vueltos > 0:
        _faltan, _o, nuevas = _emparejar(n0, n_man, pre_x, pre_y, pre_origen, man_x, man_y, origen, pre_ok, post_ok,
                                         ORIGEN_SOLA)
        if nuevas > 0:
            errores[ERR_PAREJA] += 1
    # ... y aparecen las manzanas
    if n_man < p.manzanas_tope:
        cuantas = 2 if azar[cursor] < p.manzana_segunda else 1
        cursor += 1
        for _ in range(cuantas):
            antes = n_man
            n_man, cursor = poner_manzana(p, arbol_x, arbol_y, arbol_en_pie, x, y, vivo, man_x, man_y,
                                          man_suelta, n_man, azar, cursor)
            if n_man > antes:
                origen[antes] = ORIGEN_SOLA

    estado[E_CURSOR] = cursor
    estado[E_MANZANAS] = n_man
    estado[E_VIVOS] = n_vivos
    return n_elegibles


class Medidor:
    """Los arreglos de las cuentas de a, que llena el kernel. Cada agente tiene un número propio (`uid`): los de la
    foto, el de su lugar en los arreglos (menor que el techo); los que nacen, uno nuevo desde el techo."""

    def __init__(self, mundo, ticks):
        p = mundo.p
        self.uid = np.arange(p.techo, dtype=np.int64)
        self.siguiente = p.techo
        self.cuenta = np.zeros((p.techo + ticks, N_A), dtype=np.int64)
        self.origen = np.full(p.manzanas_capacidad, ORIGEN_SOLA, dtype=np.int64)
        self.origen[:mundo.n_manzanas] = ORIGEN_FOTO
        self.pre_x = np.zeros(p.manzanas_capacidad)
        self.pre_y = np.zeros(p.manzanas_capacidad)
        self.pre_origen = np.zeros(p.manzanas_capacidad, dtype=np.int64)
        self.pre_ok = np.zeros(p.manzanas_capacidad, dtype=np.bool_)
        self.post_ok = np.zeros(p.manzanas_capacidad, dtype=np.bool_)
        self.pre_golpes = np.zeros(p.arboles, dtype=np.int64)
        self.pre_en_pie = np.zeros(p.arboles, dtype=np.bool_)
        self.golpeadores = np.zeros((p.arboles, p.golpes_talar), dtype=np.int64)
        self.n_golpeadores = np.zeros(p.arboles, dtype=np.int64)
        # Un árbol en pie con golpes en la foto: no se sabe de quién eran
        self.golpes_de_antes = mundo.arbol_en_pie & (mundo.arbol_golpes > 0)
        self.ev_golpeadores = np.zeros((ticks + 1000, p.golpes_talar), dtype=np.int64)
        self.ev_n = np.zeros(ticks + 1000, dtype=np.int64)
        self.ev_de_antes = np.zeros(ticks + 1000, dtype=np.bool_)
        self.n_ev = np.zeros(1, dtype=np.int64)
        self.errores = np.zeros(N_ERR, dtype=np.int64)

    def lugar(self, p):
        """Que entren los que pueden nacer en un tick (hasta el techo) y los cortes de un tick (hasta 40)."""
        if self.cuenta.shape[0] - self.siguiente < p.techo:
            self.cuenta = np.concatenate([self.cuenta, np.zeros_like(self.cuenta)])
        if self.ev_n.shape[0] - self.n_ev[0] < p.arboles:
            self.ev_golpeadores = np.concatenate([self.ev_golpeadores, np.zeros_like(self.ev_golpeadores)])
            self.ev_n = np.concatenate([self.ev_n, np.zeros_like(self.ev_n)])
            self.ev_de_antes = np.concatenate([self.ev_de_antes, np.zeros_like(self.ev_de_antes)])

    def nuevos(self, mundo):
        """Los que nacieron en este tick (los únicos vivos con edad 0 después de actuar) reciben su número."""
        for a in np.flatnonzero(mundo.vivo & (mundo.edad == 0)):
            self.uid[a] = self.siguiente
            self.siguiente += 1


def paso_medido(mundo, med):
    """Un tick de `Mundo.paso` (sin `decisiones`), con los pasos 3 a 5 medidos."""
    p = mundo.p
    med.lugar(p)
    mundo.tick += 1
    mundo.pasos_agente += mundo.ver()
    _decidir_todos(p, mundo.vivo, mundo.pesos, mundo.entradas, mundo.oculta, mundo.dec_avanzar, mundo.dec_girar,
                   mundo.dec_golpear)
    mundo._asegurar_azar(mundo._margen_tick)
    elegibles = _actuar_y_mundo_medido(
        mundo.tick, p, mundo.vivo, mundo.x, mundo.y, mundo.rumbo, mundo.energia, mundo.edad, mundo.hacha, mundo.choco,
        mundo.ultimo_golpe, mundo.dec_avanzar, mundo.dec_girar, mundo.dec_golpear, mundo.arbol_x, mundo.arbol_y,
        mundo.arbol_en_pie, mundo.arbol_golpes, mundo.arbol_cortado, mundo.man_x, mundo.man_y, mundo.man_suelta,
        mundo.hacha_x, mundo.hacha_y, mundo.orden, mundo.azar, mundo.estado, mundo.cuentas, med.uid, med.cuenta,
        med.origen, med.pre_x, med.pre_y, med.pre_origen, med.pre_ok, med.post_ok, med.pre_golpes, med.pre_en_pie,
        med.golpeadores, med.n_golpeadores, med.golpes_de_antes, med.ev_golpeadores, med.ev_n, med.ev_de_antes,
        med.n_ev, med.errores)
    if mundo.tick % p.hacha_mudanza == 0:
        mundo._poner_hachas()
    if not mundo.banco and (elegibles > 0 or mundo.estado[E_VIVOS] < p.poblacion_min):
        mundo._nacer()
        med.nuevos(mundo)


CAMPOS_MUNDO = ["vivo", "x", "y", "rumbo", "energia", "edad", "hacha", "choco", "ultimo_golpe", "pesos", "arbol_x",
                "arbol_y", "arbol_en_pie", "arbol_golpes", "arbol_cortado", "hacha_x", "hacha_y", "estado", "cuentas",
                "azar"]


def diferencias(m1, m2):
    """En qué no son iguales dos mundos: cada arreglo entero, las manzanas que hay, el tick y el generador."""
    malos = [c for c in CAMPOS_MUNDO if not np.array_equal(getattr(m1, c), getattr(m2, c))]
    n1, n2 = m1.n_manzanas, m2.n_manzanas
    if n1 != n2 or not all(np.array_equal(getattr(m1, c)[:n1], getattr(m2, c)[:n2])
                           for c in ("man_x", "man_y", "man_suelta")):
        malos.append("manzanas")
    if m1.tick != m2.tick:
        malos.append("tick")
    if m1.rng.bit_generator.state != m2.rng.bit_generator.state:
        malos.append("rng")
    return malos


def _parte(a, b):
    return a / b if b else ""


def diagnostico_a(foto, semilla, ticks, anotar):
    """La pregunta a, con sus controles. Devuelve (filas de a_agentes.csv, fila de a_resumen.csv)."""
    tick_foto = int(foto["tick"])
    mundo = Mundo.desde_foto(foto, semilla, P)
    ref = Mundo.desde_foto(foto, semilla, P)
    vivos_inicio = mundo.n_vivos
    med = Medidor(mundo, ticks)
    inicio = time.perf_counter()
    for _ in range(ticks):
        paso_medido(mundo, med)
        ref.paso()
    segundos = time.perf_counter() - inicio

    # Control: el mismo mundo que Mundo.paso
    malos = diferencias(mundo, ref)
    if malos:
        raise AssertionError(f"a, S{semilla} {tick_foto}: el mundo medido no es el de Mundo.paso en {malos}")
    anotar(f"  a: {ticks} ticks en {segundos:.0f} s. Control: el mundo medido es el de Mundo.paso en "
           f"{len(CAMPOS_MUNDO) + 3} comparaciones (los arreglos, las manzanas, el tick y el generador)")
    # Control: lo que el kernel cuenta como error
    if med.errores.any():
        raise AssertionError(f"a, S{semilla} {tick_foto}: errores del seguimiento {med.errores.tolist()}")
    # Control: la suma por agente da las cuentas del Mundo
    c = med.cuenta[:med.siguiente]
    total = c.sum(axis=0)
    pares = [("golpes", total[A_GOLPES], mundo.cuentas[C_GOLPES]),
             ("golpes en un árbol", total[A_GOLPES_HACHA_ARBOL], mundo.cuentas[C_GOLPES_ARBOL]),
             ("cortes", total[A_CORTES], mundo.cuentas[C_CORTADOS]),
             ("cortes seguidos", med.n_ev[0], mundo.cuentas[C_CORTADOS])]
    for nombre, por_agente, del_mundo in pares:
        if por_agente != del_mundo:
            raise AssertionError(f"a, S{semilla} {tick_foto}: {nombre}, {por_agente} por agente y {del_mundo} del Mundo")
    # Control: las manzanas que quedan, con origen en un árbol si y solo si man_suelta (las de la foto, sin man_suelta)
    n_man = mundo.n_manzanas
    o = med.origen[:n_man]
    suelta = mundo.man_suelta[:n_man]
    mal_origen = int(((o >= 0) != suelta).sum())
    if mal_origen:
        raise AssertionError(f"a, S{semilla} {tick_foto}: {mal_origen} manzanas con un origen que no es su man_suelta")
    anotar(f"  a: control de las cuentas: " + ", ".join(f"{n} {int(v)}" for n, _, v in pares[:3])
           + f", por agente y del Mundo; las {n_man} manzanas del final, con su origen de acuerdo con man_suelta; "
           f"0 errores del seguimiento")

    # Las filas por agente
    vivos_fin = set(med.uid[np.flatnonzero(mundo.vivo)].tolist())
    filas = []
    for u in range(med.siguiente):
        if c[u, A_TICKS] == 0:
            continue
        filas.append([semilla, tick_foto, u, int(u < P.techo), int(u not in vivos_fin)] + c[u].tolist())

    # El resumen
    ticks_ag = int(total[A_TICKS])
    manzanas = int(total[[A_SOLA, A_PROPIA, A_AJENA, A_DUDOSA, A_FOTO]].sum())
    por_mil = 1000.0 / ticks_ag
    ev_n = med.ev_n[:med.n_ev[0]]
    de_antes = med.ev_de_antes[:med.n_ev[0]]
    sin_antes = ev_n[~de_antes]
    ticks_hacha = int(total[A_TICKS_HACHA])
    con_hacha = int(total[A_CON_HACHA])
    vidas = [f for f in filas if not f[3] and f[4]]  # nacieron y murieron en la ventana
    i_cuenta = len(COLUMNAS_AGENTES) - N_A
    resumen = {
        "semilla": semilla, "tick": tick_foto, "ticks": ticks, "vivos_inicio": vivos_inicio,
        "vivos_fin": mundo.n_vivos, "agentes": len(filas), "ticks_agente": ticks_ag,
        "nacimientos": int(mundo.cuentas[C_NACIMIENTOS]), "muertes_hambre": int(mundo.cuentas[C_HAMBRE]),
        "muertes_vejez": int(mundo.cuentas[C_VEJEZ]),
        "manzanas": manzanas, "manzanas_por_mil": manzanas * por_mil,
        "parte_sola": _parte(total[A_SOLA], manzanas), "parte_propia": _parte(total[A_PROPIA], manzanas),
        "parte_ajena": _parte(total[A_AJENA], manzanas), "parte_dudosa": _parte(total[A_DUDOSA], manzanas),
        "parte_foto": _parte(total[A_FOTO], manzanas),
        "golpes_por_mil": total[A_GOLPES] * por_mil,
        "parte_golpes_con_hacha": _parte(total[A_GOLPES_HACHA], total[A_GOLPES]),
        "precision": _parte(total[A_GOLPES_HACHA_ARBOL], total[A_GOLPES_HACHA]),
        "cortes": int(total[A_CORTES]), "cortes_por_mil": total[A_CORTES] * por_mil,
        "cortes_de_antes": int(de_antes.sum()),
        "cortes_1_golpeador": int((sin_antes == 1).sum()), "cortes_2_golpeadores": int((sin_antes == 2).sum()),
        "cortes_3_golpeadores": int((sin_antes == 3).sum()),
        "parte_ticks_con_hacha": _parte(ticks_hacha, ticks_ag),
        "manzanas_por_mil_con_hacha": _parte(1000.0 * con_hacha, ticks_hacha),
        "manzanas_por_mil_sin_hacha": _parte(1000.0 * (manzanas - con_hacha), ticks_ag - ticks_hacha),
        "vidas_completas": len(vidas),
        "parte_vidas_con_hacha": _parte(sum(1 for f in vidas if f[i_cuenta + A_TICKS_HACHA] > 0), len(vidas)),
        "parte_vidas_que_pegan": _parte(sum(1 for f in vidas if f[i_cuenta + A_GOLPES_HACHA_ARBOL] > 0), len(vidas)),
        "parte_vidas_que_cortan": _parte(sum(1 for f in vidas if f[i_cuenta + A_CORTES] > 0), len(vidas)),
    }
    return filas, resumen


def control_negativo(foto, semilla, anotar, ticks=1000):
    """Que la comparación de mundos pueda fallar (LEC-029): la misma foto con otra semilla da otro mundo."""
    m1 = Mundo.desde_foto(foto, semilla, P)
    m2 = Mundo.desde_foto(foto, semilla + 1000, P)
    for _ in range(ticks):
        m1.paso()
        m2.paso()
    malos = diferencias(m1, m2)
    if not malos:
        raise AssertionError("la comparación de mundos no ve la diferencia entre dos semillas")
    anotar(f"Control de la comparación: la foto S{semilla} {int(foto['tick'])} con la semilla {semilla} y con la "
           f"{semilla + 1000}, {ticks} ticks: distintos en {len(malos)} comparaciones ({', '.join(malos)})")


# --- b. El mapa o estar solos --------------------------------------------------------------------

MUNDOS = ["A", "B", "C"]
COLUMNAS_EPISODIO = ["manzanas", "costado", "giro_hacia", "tick_hacha", "golpes", "golpes_hacha",
                     "golpes_hacha_arbol", "arboles", "balance", "energia_final", "ticks_vivo"]
COLUMNAS_B_EPISODIOS = ["semilla", "tick", "mundo", "quien", "cerebro", "lugar"] + COLUMNAS_EPISODIO
SEMILLA_C = 70  # el generador de las manzanas que faltan en C: SeedSequence([SEMILLA_C, semilla, tick])


def salida_en(p, arbol_x, arbol_y, en_pie, m, k):
    """`examen.salida_examen` con los árboles en pie que se le dan: con todos en pie, es la misma."""
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([p.examen_semilla_mapa + m, k])))
    b = p.lugar_borde
    while True:
        u = rng.random(2)
        cx = b + (p.ancho - 2 * b) * u[0]
        cy = b + (p.alto - 2 * b) * u[1]
        if _lugar_agente(cx, cy, p, arbol_x, arbol_y, en_pie):
            break
    return rng, cx, cy, DOS_PI * rng.random()


def examinar_en(p, pesos, mapas, politica=POLITICA_RED):
    """`examen.examinar_cerebros` en los mapas que se le dan: cada uno, (arbol_x, arbol_y, en_pie, hacha_x, hacha_y,
    manzana_x, manzana_y), y el lugar m es su posición en la lista (la salida y el azar, de SeedSequence([9001 + m,
    k])). Los árboles que no están en pie no vuelven (arbol_cortado en −1); los que corta el agente, sí, con las
    reglas. Con los mapas del examen y todos en pie, es el examen. Devuelve las medidas: (cerebros, mapas, N_MEDIDAS)."""
    n = pesos.shape[0]
    medidas = np.zeros((n, len(mapas), ex.N_MEDIDAS))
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
    for m, (ax, ay, en_pie, hx, hy, mx, my) in enumerate(mapas):
        for k in range(n):
            rng, x0, y0, r0 = salida_en(p, ax, ay, en_pie, m, k)
            arbol_x[:], arbol_y[:] = ax, ay
            arbol_en_pie[:] = en_pie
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
            med[ex.M_TICK_HACHA] = -1
            med[ex.M_ENERGIA] = p.examen_energia
            azar = rng.random(ex.BLOQUE_AZAR)
            udec = ex.azar_sorteo(p, m, k, politica)  # PPO, sorteando: los mismos uniformes que en el examen
            cursor = 0
            t = 0
            while True:
                t, n_man, cursor, terminado = ex._jugar(
                    t, p, co, so, grilla, politica, pesos[k], entradas, oculta, x, y, rumbo, energia, edad, hacha,
                    choco, ultimo_golpe, vivo, sin_agentes, arbol_x, arbol_y, arbol_en_pie, arbol_golpes,
                    arbol_cortado, man_x, man_y, man_suelta, n_man, hacha_x, hacha_y, azar, cursor, cuentas, med,
                    udec)
                if terminado:
                    break
                azar = np.concatenate([azar[cursor:], rng.random(ex.BLOQUE_AZAR)])
                cursor = 0
    return medidas


def muestra_examen(foto, p=P):
    """Los pesos de los cerebros que examinó el examen de la foto: la misma muestra que `examen.examinar`. En una
    foto de PPO, `pesos` es una sola fila, el cerebro compartido, y va a los 64 lugares."""
    if str(foto["aprendiz"]) == "ppo":
        return np.tile(foto["pesos"][0], (p.examen_cerebros, 1))
    vivos = foto["vivos"]
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([int(foto["semilla"]), int(foto["tick"])])))
    if vivos.shape[0] > p.examen_cerebros:
        elegidos = rng.choice(vivos, size=p.examen_cerebros, replace=False)
    else:
        elegidos = vivos
    return foto["pesos"][np.searchsorted(vivos, elegidos)]


def mapas_mundo(mundo, foto, p=P):
    """Los 4 mapas (uno por lugar) de un mundo de b."""
    if mundo == "A":
        return [(ax, ay, np.ones(p.arboles, dtype=np.bool_), hx, hy, mx, my)
                for ax, ay, hx, hy, mx, my in ex.mapas_examen(p)]
    ax, ay, en_pie = foto["arbol_x"], foto["arbol_y"], foto["arbol_en_pie"].astype(np.bool_)
    mx, my = foto["manzana_x"], foto["manzana_y"]
    if mundo == "C":
        # Las que faltan hasta 70, al azar con las reglas del mundo (sin agentes)
        man_x, man_y = np.zeros(p.manzanas_capacidad), np.zeros(p.manzanas_capacidad)
        man_suelta = np.zeros(p.manzanas_capacidad, dtype=np.bool_)
        n = mx.shape[0]
        man_x[:n], man_y[:n] = mx, my
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
            [SEMILLA_C, int(foto["semilla"]), int(foto["tick"])])))
        nadie = np.zeros(1, dtype=np.bool_)
        lejos = np.zeros(1)
        for _ in range(1000):
            if n >= p.examen_manzanas:
                break
            n, _c = poner_manzana(p, ax, ay, en_pie, lejos, lejos, nadie, man_x, man_y, man_suelta, n,
                                  rng.random(2 * p.manzana_intentos), 0)
        if n != p.examen_manzanas:
            raise AssertionError(f"C: {n} manzanas, no {p.examen_manzanas}")
        mx, my = man_x[:n].copy(), man_y[:n].copy()
    return [(ax, ay, en_pie, foto["hacha_x"], foto["hacha_y"], mx, my)] * p.examen_mapas


def filas_dict(medidas):
    """Las medidas de cada episodio como diccionarios con las columnas de examen.csv."""
    filas = []
    for k in range(medidas.shape[0]):
        for m in range(medidas.shape[1]):
            e = medidas[k, m]
            filas.append({
                "cerebro": k, "mapa": m, "manzanas": int(e[ex.M_MANZANAS]), "costado": int(e[ex.M_COSTADO]),
                "giro_hacia": int(e[ex.M_GIRO]), "tick_hacha": int(e[ex.M_TICK_HACHA]), "golpes": int(e[ex.M_GOLPES]),
                "golpes_hacha": int(e[ex.M_GOLPES_HACHA]), "golpes_hacha_arbol": int(e[ex.M_GOLPES_HACHA_ARBOL]),
                "arboles": int(e[ex.M_ARBOLES]), "balance": float(e[ex.M_BALANCE]),
                "energia_final": float(e[ex.M_ENERGIA]), "ticks_vivo": int(e[ex.M_TICKS_VIVO]),
            })
    return filas


def resumen_examen(filas, p=P):
    """El resumen de episodios del examen (de examen.csv o de b). Muerto: energía final de 0 o menos."""
    n = len(filas)
    por_mil = 1000.0 / p.examen_ticks
    suma = {c: sum(f[c] for f in filas) for c in COLUMNAS_EPISODIO}
    vivos = [f for f in filas if f["energia_final"] > 0]
    muertos = n - len(vivos)
    return {
        "episodios": n,
        "manzanas": suma["manzanas"] / n * por_mil,
        "giro": _parte(suma["giro_hacia"], suma["costado"]),
        "costado": suma["costado"],
        "arboles": suma["arboles"] / n * por_mil,
        "precision": _parte(suma["golpes_hacha_arbol"], suma["golpes_hacha"]),
        "golpes_hacha": suma["golpes_hacha"],
        "hacha": sum(1 for f in filas if f["tick_hacha"] >= 0) / n,
        "balance": suma["balance"] / n * por_mil,
        "muertos": muertos,
        "parte_muertos": muertos / n,
        "ticks_vivo": suma["ticks_vivo"] / n,
        "manzanas_por_mil_vividos": _parte(1000.0 * suma["manzanas"], suma["ticks_vivo"]),
        "golpes_por_mil_vividos": _parte(1000.0 * suma["golpes"], suma["ticks_vivo"]),
        "manzanas_sobrevivientes": _parte(sum(f["manzanas"] for f in vivos) * por_mil, len(vivos)),
    }


def leer_examen_tick(carpeta, tick, nombre="examen.csv"):
    """Las filas de examen.csv (o de examen_mas_alta.csv) de una corrida en un tick, con sus números."""
    with open(os.path.join(carpeta, nombre), newline="", encoding="utf-8") as archivo:
        filas = [f for f in csv.DictReader(archivo) if int(f["tick"]) == tick]
    for f in filas:
        for c in f:
            if c != "aprendiz":
                f[c] = float(f[c]) if c in ("balance", "energia_final") else int(f[c])
    return filas


def control_examen(filas_a, filas_csv, semilla, tick):
    """Que el mundo A dé las filas de examen.csv: los enteros iguales; el balance y la energía final, con la
    tolerancia del redondeo a 4 cifras (LEC-023)."""
    csv_por = {(f["cerebro"], f["mapa"]): f for f in filas_csv}
    if len(filas_a) != len(csv_por):
        raise AssertionError(f"b, S{semilla} {tick}: {len(filas_a)} episodios en A y {len(csv_por)} en examen.csv")
    for f in filas_a:
        g = csv_por[(f["cerebro"], f["mapa"])]
        for c in COLUMNAS_EPISODIO:
            iguales = abs(f[c] - g[c]) <= 5e-5 if c in ("balance", "energia_final") else f[c] == g[c]
            if not iguales:
                raise AssertionError(f"b, S{semilla} {tick}: cerebro {f['cerebro']}, mapa {f['mapa']}, {c}: "
                                     f"{f[c]} en A y {g[c]} en examen.csv")
    return len(filas_a)


def diagnostico_b(foto, semilla, carpeta, anotar, p=P):
    """La pregunta b, con sus controles. `carpeta` es la de la corrida de la foto: su examen es el control de A. Con
    una foto de PPO, el cerebro compartido sortea, como en su examen ("cerebros", decisión 27), y aparte decide con la
    salida más alta ("cerebros_mas_alta"), cada uno contra su CSV. Devuelve (filas de b_episodios.csv, filas de
    b_resumen.csv)."""
    tick = int(foto["tick"])
    cerebros = muestra_examen(foto, p)
    n = cerebros.shape[0]
    vacios = np.zeros((n, p.n_parametros))
    rng_azar = np.random.Generator(np.random.PCG64(1))
    azar = np.array([cerebro_al_azar(rng_azar, p) for _ in range(n)])
    # quién: (pesos, política, el CSV del examen de la corrida que A tiene que dar, o None)
    if str(foto["aprendiz"]) == "ppo":
        quienes = {"cerebros": (cerebros, POLITICA_SORTEO, "examen.csv"),
                   "cerebros_mas_alta": (cerebros, POLITICA_RED, "examen_mas_alta.csv")}
    else:
        quienes = {"cerebros": (cerebros, POLITICA_RED, "examen.csv")}
    quienes.update({"recolector": (vacios, RECOLECTOR, None), "talador": (vacios, TALADOR, None),
                    "azar": (azar, POLITICA_RED, None)})
    episodios = []
    resumenes = []
    inicio = time.perf_counter()
    for mundo in MUNDOS:
        mapas = mapas_mundo(mundo, foto, p)
        for quien, (pesos, politica, examen_csv) in quienes.items():
            medidas = examinar_en(p, pesos, mapas, politica)
            filas = filas_dict(medidas)
            if mundo == "A" and examen_csv:
                # Control: el código de B y C con los mapas del examen es el examen, y A es el examen de la foto
                if not np.array_equal(medidas, ex.examinar_cerebros(p, pesos, politica)):
                    raise AssertionError(f"b, S{semilla} {tick}: examinar_en con los mapas del examen no es el examen")
                filas_csv = leer_examen_tick(carpeta, tick, examen_csv)
                k = control_examen(filas, filas_csv, semilla, tick)
                anotar(f"  b: control ({quien}): con los mapas del examen, examinar_en da lo mismo que "
                       f"examinar_cerebros, y el mundo A da las {k} filas de {examen_csv} del tick {tick}")
            for f in filas:
                episodios.append([semilla, tick, mundo, quien, f["cerebro"], f["mapa"]]
                                 + [f[c] for c in COLUMNAS_EPISODIO])
            ax, ay, en_pie, hx, hy, mx, my = mapas[0]
            resumenes.append({"semilla": semilla, "tick": tick, "mundo": mundo, "quien": quien,
                              "arboles_mapa": int(en_pie.sum()), "manzanas_mapa": int(mx.shape[0]),
                              **resumen_examen(filas, p)})
    anotar(f"  b: {len(MUNDOS)} mundos × {len(quienes)} × {n * p.examen_mapas} episodios en "
           f"{time.perf_counter() - inicio:.0f} s")
    return episodios, resumenes


# --- c. La semilla 2 entre el 2.500.000 y el 3.000.000 -------------------------------------------

def diagnostico_c(raiz, anotar, semilla=2, ticks=(2_500_000, 3_000_000)):
    """Las filas de examen.csv de los dos exámenes, resumidas igual que b."""
    filas = []
    for tick in ticks:
        resumen = resumen_examen(leer_examen_tick(os.path.join(raiz, f"eco_s{semilla}_evolucion"), tick))
        filas.append({"semilla": semilla, "tick": tick, **resumen})
    anotar(f"c: los exámenes {ticks} de la semilla {semilla}, de su examen.csv")
    return filas


# --- La salida -----------------------------------------------------------------------------------

def escribir(ruta, columnas, filas):
    """Un CSV, con los decimales a 4 cifras como los de la corrida. Las filas son listas o diccionarios."""
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(columnas)
        for f in filas:
            escritor.writerow(_redondear([f[c] for c in columnas] if isinstance(f, dict) else f))


def sha256(ruta):
    with open(ruta, "rb") as archivo:
        return hashlib.sha256(archivo.read()).hexdigest()


def carpeta_corrida(semilla, aprendiz, raiz="results", tanda=None):
    """La carpeta de la corrida de una foto: RAIZ/eco_s<S>_<aprendiz>, o `tanda` con la semilla en lugar de {s}."""
    return tanda.format(s=semilla) if tanda else os.path.join(raiz, f"eco_s{semilla}_{aprendiz}")


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="El diagnóstico de la evolución (decisión 23) y, con --aprendiz ppo, "
                                                 "el examen de PPO en el mapa de su foto (decisión 26)")
    parser.add_argument("--aprendiz", choices=["evolucion", "ppo"], default="evolucion",
                        help="evolucion: a, b y c, sobre la tanda de la fase 2; ppo: solo b, sobre la tanda de PPO")
    parser.add_argument("--salida", help="Por defecto, results/eco_diag (con PPO, results/eco_diag_ppo)")
    parser.add_argument("--raiz", default="results", help="Dónde están las carpetas de la tanda")
    parser.add_argument("--tanda", help="Solo con PPO: las carpetas de la tanda, con {s} en lugar de la semilla (por "
                                        "defecto, RAIZ/eco_s{s}_ppo)")
    parser.add_argument("--ticks", type=int, default=TICKS_A, help="Los ticks de la pregunta a (por defecto 20.000)")
    parser.add_argument("--fotos", help="Semilla:tick separadas por comas (por defecto, las 6 del diagnóstico; con "
                                        "PPO, las 5 del 3.000.000)")
    args = parser.parse_args(argv)
    ppo = args.aprendiz == "ppo"
    if args.tanda and not ppo:
        parser.error("--tanda va solo con --aprendiz ppo: la pregunta c de la evolución lee la semilla 2 de --raiz")
    salida = args.salida or os.path.join("results", "eco_diag_ppo" if ppo else "eco_diag")
    fotos = (FOTOS_PPO if ppo else FOTOS) if not args.fotos else \
        [tuple(int(v) for v in f.split(":")) for f in args.fotos.split(",")]
    os.makedirs(salida, exist_ok=True)
    with open(os.path.join(salida, "log.txt"), "w", encoding="utf-8") as f_log:

        def anotar(texto):
            print(texto, flush=True)
            f_log.write(texto + "\n")
            f_log.flush()

        anotar(f"Diagnóstico ({args.aprendiz}): fotos {fotos}" + ("" if ppo else f", {args.ticks} ticks en a")
               + (f", de {args.tanda}" if args.tanda else "") + f" -> {salida}")
        agentes, resumen_a, episodios, resumen_b = [], [], [], []
        for i, (semilla, tick) in enumerate(fotos):
            carpeta = carpeta_corrida(semilla, args.aprendiz, args.raiz, args.tanda)
            foto = leer_foto(os.path.join(carpeta, f"foto_{tick}.npz"))
            if int(foto["semilla"]) != semilla or int(foto["tick"]) != tick or not bool(foto["herencia"]) \
                    or str(foto["aprendiz"]) != args.aprendiz:
                raise AssertionError(f"la foto S{semilla} {tick} no es de esa corrida de {args.aprendiz} con herencia")
            anotar(f"Foto S{semilla}, tick {tick}: {foto['vivos'].shape[0]} vivos, "
                   f"{int(foto['arbol_en_pie'].sum())} árboles en pie, {foto['manzana_x'].shape[0]} manzanas")
            if not ppo:
                if i == 0:
                    control_negativo(foto, semilla, anotar)
                filas, resumen = diagnostico_a(foto, semilla, args.ticks, anotar)
                agentes += filas
                resumen_a.append(resumen)
            filas, resumenes = diagnostico_b(foto, semilla, carpeta, anotar)
            episodios += filas
            resumen_b += resumenes

        salidas = [("b_episodios.csv", COLUMNAS_B_EPISODIOS, episodios),
                   ("b_resumen.csv", list(resumen_b[0]), resumen_b)]
        if not ppo:
            resumen_c = diagnostico_c(args.raiz, anotar)
            salidas = [("a_agentes.csv", COLUMNAS_AGENTES, agentes),
                       ("a_resumen.csv", list(resumen_a[0]), resumen_a)] + salidas + \
                      [("c_resumen.csv", list(resumen_c[0]), resumen_c)]
        for nombre, columnas, filas in salidas:
            ruta = os.path.join(salida, nombre)
            escribir(ruta, columnas, filas)
            anotar(f"{nombre}: {len(filas)} filas, SHA-256 {sha256(ruta)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
