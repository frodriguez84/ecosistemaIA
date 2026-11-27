"""El hacha y los árboles: la referencia sin el umbral de comida (docs/qa/AnalisisQA.md#hacha-referencia; el bloque 1 de
docs/specs/active/HACHA_Y_ARBOLES.md), a partir de los CSV de medir_puerta.py con hacha: NU, la referencia final (NT) con
TREE_CUTTING_THRESHOLD en 9999, contra NUB0, su línea base (NCB0 con el mismo pesos=). Sin el umbral, los agentes sin
evolución también pueden talar: la línea base de NU es NUB0, no NCB0.

El criterio, fijado antes de lanzar (gens 146-150; por semilla, NU contra NUB0 de la misma semilla):
- talar, la decisión 5: arboles_cortados por generación, al menos 1 y más que NUB0, en 4 de 5. Dos medidas
  independientes, NU por arriba de NUB0 en 4 de 5 cada una: la de la decisión 5, de los agentes que agarran el hacha, la
  parte que corta al menos un árbol (ar_cortes ≥ 1); y la condicional (Fer, 2026-11-26), que no da 0 en la línea base: de
  los que tienen el hacha y pasan a golpe de un árbol, por agente, la parte de esos ticks en que golpea menos la parte de
  todos sus ticks con el hacha en que golpea, promediada en la semilla. Una semilla donde NUB0 no tiene casos en la
  ventana no se puede comparar (LEC-024): si quedan menos de 4 comparables, la medida se informa sin comparar;
- la cadena, la decisión 4: los pasos 2 a 6, al menos 1 agente por generación que da el paso y más que NUB0, en 4 de 5,
  cada uno.
Sin criterio: el hacha (la decisión 6: cuántos la agarran por generación y cuándo, los ticks a golpe de un árbol, los
golpes, los cortes y qué frena los golpes), por ventana; NU contra NT y NUB0 contra NCB0 (árboles, cadena, manzanas,
edad); las casitas.

Uso: python mediciones/analizar_hacha.py TANDA REFERENCIA BASE [conteo] [semillas=S,S...]
TANDA tiene los CSV y los logs de NU (log_s{S}_evolucion.txt) y de NUB0 (log_s{S}_sin_evolucion.txt); REFERENCIA, los de
NT, y BASE, los de NCB0 (los dos en results/corrida_final_20261124). Con conteo, solo cuántos agarran el hacha en la
ventana y los controles: lo que se anota antes de leer. Con TANDA igual a REFERENCIA, la prueba del script: NU es NT y
NUB0 es NCB0, sin las columnas ar_ (la parte del hacha se salta), y tiene que dar lo publicado (la cadena de la corrida
final y los árboles de NT) con 0 errores. semillas= corre con menos semillas (para probarlo con corridas cortas).
"""
import os
import re
import statistics as st
import sys

import analizar_acercarse_camino as acc
import analizar_brujula_camino as bc
import analizar_cadena as cad
import analizar_comida20_sin_tope as nf
import analizar_largas as al
import analizar_sin_tope as stp

POBLACION = 60
MINIMO = bc.MINIMO  # agentes por generación que dan el paso (el tamaño mínimo de la decisión 4)
ARBOLES_MIN = 1.0   # árboles cortados por generación (el tamaño mínimo de la decisión 5)
PASOS = cad.PASOS   # los pasos 2 a 6 del spec, con su columna, la etapa que los marca y su nombre
UMBRAL = "TREE_CUTTING_THRESHOLD:9999"
C = ("NU", "NUB0", "NT", "NCB0")
NOM = dict(NU="Sin el umbral (NU)", NUB0="Su línea base (NUB0)", NT="Referencia final (NT)",
           NCB0="Línea base de NT (NCB0)")
CON_UMBRAL = "-HIT_ENERGY_COST0_"
SIN_UMBRAL = "-HIT_ENERGY_COST0-TREE_CUTTING_THRESHOLD9999_"
NU_NOMBRE = stp.NT_NOMBRE.replace(CON_UMBRAL, SIN_UMBRAL)
NUB0_NOMBRE = bc.NCB0_NOMBRE.replace(CON_UMBRAL, SIN_UMBRAL)
VENTANAS = ((1, 30), (31, 60), (61, 90), (91, 120), (121, 145), (146, 150))
FITNESS = ("fitness_prom", "fitness_max", "fitness_min", "fitness_desvio")
BLOQUEOS = ("ar_bloq_agente", "ar_bloq_mapa", "ar_bloq_arbol")
# Lo publicado: la cadena de NT y NCB0 en las 146-150 (#sin-tope, la de la corrida final) y los árboles de NT (el spec,
# Problema): cortados en las 150 generaciones, por semilla, y por generación en las 146-150; NCB0 no corta ninguno
PUBLICADO = dict(criterio=nf.PUBLICADO["criterio"], arboles_NT=(30, 64, 96, 91, 80), arboles_NT_W=(0.6, 0.8, 1.0, 0.0, 0.6),
                 arboles_NCB0=(0, 0, 0, 0, 0))


def gens_de(filas, gens):
    gens = set(gens)
    return [f for f in filas if f["gen"] in gens]


def por_gen(co, gens, col):
    """El promedio por generación de una columna de corrida_*.csv en gens (las que hay)."""
    v = [float(f[col]) for f in gens_de(co, gens)]
    return st.mean(v) if v else float("nan")


def con_hacha(ag, gens):
    return [f for f in gens_de(ag, gens) if f["ar_t_hacha"] != ""]


def parte_que_corta(ag, gens):
    """De los que agarran el hacha en gens: cuántos son y cuántos cortan al menos un árbol."""
    h = con_hacha(ag, gens)
    return len(h), sum(int(f["ar_cortes"]) >= 1 for f in h)


def condicional(ag, gens):
    """De los que tienen el hacha y pasan a golpe de un árbol en gens, por agente: la parte de esos ticks en que golpea menos
    la parte de todos sus ticks con el hacha en que golpea. Da el promedio de los agentes (None si no hay) y cuántos son."""
    d = [int(f["ar_ticks_golpe_25"]) / int(f["ar_ticks_25"]) - int(f["ar_ticks_golpe"]) / int(f["ar_ticks"])
         for f in gens_de(ag, gens) if int(f["ar_ticks_25"]) > 0]
    return (st.mean(d) if d else None), len(d)


def comparar(nu, nub0, semillas, nombre):
    """Una medida independiente por semilla, NU contra NUB0: (valor o None, casos). Imprime y devuelve si acompaña (None si
    hay menos de 4 semillas comparables: se informa sin comparar)."""
    comparables = [s for s in semillas if nub0[s][1] > 0 and nu[s][1] > 0]
    arriba = [s for s in comparables if nu[s][0] > nub0[s][0]]
    if len(comparables) < 4:
        print(f"    -> {nombre}: NUB0 tiene casos en {len(comparables)} semillas ({comparables}): menos de 4, se informa sin "
              f"comparar (LEC-024)")
        return None
    print(f"    -> {nombre}: NU arriba de NUB0 en {len(arriba)} de {len(semillas)} (semillas {arriba}; comparables "
          f"{comparables}; pide 4): {'ACOMPAÑA' if len(arriba) >= 4 else 'NO ACOMPAÑA'}")
    return len(arriba) >= 4


def fr(n, d):
    return f"{n / d:.0%}" if d else "-"


def leer_log(carpeta, s, tipo):
    with open(os.path.join(carpeta, f"log_s{s}_{tipo}.txt"), encoding="utf-8", errors="replace") as f:
        return f.read()


def horas(log):
    """El tiempo de la corrida, del último 'Tiempo real acumulado' del log."""
    t = re.findall(r"Tiempo real acumulado: (\d+)m (\d+)s", log)
    return (int(t[-1][0]) * 60 + int(t[-1][1])) / 3600 if t else float("nan")


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # con la salida redirigida, Windows usa cp1252 (DIAG-25)
    tanda, ref, base = sys.argv[1:4]
    resto = sys.argv[4:]
    conteo = "conteo" in resto
    semillas = next((tuple(int(x) for x in a[len("semillas="):].split(",")) for a in resto if a.startswith("semillas=")),
                    bc.SEMILLAS)
    prueba = os.path.samefile(tanda, ref)  # NU es NT y NUB0 es NCB0: la prueba del script
    D, LOGS = {}, {}
    for s in semillas:
        nt = bc.cargar(ref, stp.NT_NOMBRE.format(s=s))
        ncb0 = bc.cargar(base, bc.NCB0_NOMBRE.format(s=s))
        D[s] = dict(NU=nt if prueba else bc.cargar(tanda, NU_NOMBRE.format(s=s)), NT=nt,
                    NUB0=ncb0 if prueba else bc.cargar(tanda, NUB0_NOMBRE.format(s=s)), NCB0=ncb0)
        for c, carpeta, tipo in (("NU", tanda, "evolucion"), ("NUB0", base if prueba else tanda, "sin_evolucion")):
            LOGS[s, c] = leer_log(carpeta, s, tipo)
    G = max(f["gen"] for f in D[semillas[0]]["NU"]["co"])
    W = range(max(1, G - 4), G + 1)
    medido = "ar_t_hacha" in D[semillas[0]]["NU"]["ag"][0]  # sin el argumento hacha (la prueba), no hay columnas ar_
    print(f"El hacha y los árboles, NU contra NUB0: semillas {list(semillas)}, {G} generaciones; ventana {W[0]}-{W[-1]}"
          f"{' (PRUEBA: NU es NT y NUB0 es NCB0)' if prueba else ''}{' (CONTEO: antes de leer)' if conteo else ''}; "
          f"pesos de NU: {D[semillas[0]]['NU']['ag'][0]['pesos']}")

    def co(s, c):
        return D[s][c]["co"]

    def ag(s, c):
        return D[s][c]["ag"]

    def prom(f):
        return st.mean(f(s) for s in semillas)

    errores = 0
    dio = {}
    TANDA = ("NU", "NUB0")

    # ---------- Cuántos agarran el hacha en la ventana (el conteo de antes de leer) ----------
    if medido:
        print(f"\n### Con el hacha, gens {W[0]}-{W[-1]}: agentes que la agarran (por semilla, sumados en la ventana)")
        for c in TANDA:
            print(f"  {NOM[c]}: " + " · ".join(f"s{s} {len(con_hacha(ag(s, c), W))}" for s in semillas)
                  + f" | por generación, promedio {prom(lambda s: len(con_hacha(ag(s, c), W))) / len(W):.2f}")

    # ---------- Controles ----------
    print("\n### Controles")
    for s in semillas:
        partes = []
        if prueba:
            for c, sha in (("NT", nf.SHA_NT[s]), ("NCB0", acc.SHA["NCB0"][s][:2])):
                r = D[s][c]["rutas"]
                ok = (al.sha(r["corrida"]), al.sha(r["agentes"])) == sha
                errores += not ok
                partes.append(f"{c}, SHA-256 publicado {ok}")
        for c in TANDA:
            d, log = D[s][c], LOGS[s, c]
            filas = len(d["ag"]) == POBLACION * G and len(d["co"]) == G and len(d["ge"]) == G
            medicion = re.findall(r"^MEDICION inconsistencias=(\d+) filas=(\d+)$", log, re.M)
            nacen = sum(int(f["etapa_inicial"]) != 0 for f in gens_de(d["co"] + d["ag"], W) if f["gen"] > 30)
            mal = (not filas) + (medicion != [("0", str(POBLACION * G))]) + nacen
            texto = f"{c}: filas {filas}, MEDICION {medicion}, nacen con algo en la ventana {nacen}"
            if not prueba:
                pesos = all(f["pesos"].endswith("," + UMBRAL) for f in d["ag"])
                en_log = "'TREE_CUTTING_THRESHOLD': 9999.0}" in log
                mal += (not pesos) + (not en_log)
                texto += f", {UMBRAL} en pesos {pesos} y en el log {en_log}"
            if medido:
                # Por generación, los cortes de cada uno suman arboles_cortados; por agente, cortar pide golpes y el hacha
                cortes = sum(sum(int(f["ar_cortes"]) for f in d["ag"] if f["gen"] == r["gen"]) != int(r["arboles_cortados"])
                             for r in d["co"])
                agente = sum((int(f["ar_cortes"]) > int(f["ar_golpes"])) + (int(f["ar_golpes"]) > 0 and f["ar_t_hacha"] == "")
                             + (int(f["ar_ticks"]) > 0 and f["ar_t_hacha"] == "")
                             + (not int(f["ar_ticks_golpe_25"]) <= int(f["ar_ticks_25"]) <= int(f["ar_ticks"]))
                             + (not int(f["ar_ticks_golpe_25"]) <= int(f["ar_ticks_golpe"]) <= int(f["ar_ticks"]))
                             for f in d["ag"])
                arboles = sum(int(g["ar_arboles"]) <= 0 for g in d["ge"])
                mal += cortes + agente + arboles
                texto += f", cortes contra arboles_cortados {cortes}, por agente {agente}, mapas sin árboles {arboles}"
            errores += mal
            partes.append(texto + f", {horas(log):.2f} h")
        # La gen 1: NUB0 es NU salvo evolucion y el fitness (NUB0 va sin acercarse-camino ni fitness-sin-tope)
        a, b = co(s, "NUB0")[0], co(s, "NU")[0]
        fuera = {"evolucion", "gen", "sb"} | set(FITNESS)
        dif = [k for k in a if k not in fuera and a[k] != b[k]]
        errores += bool(dif) or a["evolucion"] == b["evolucion"]
        partes.append(f"gen 1 de NUB0 = la de NU salvo evolucion y el fitness: {'sí' if not dif else dif}")
        print(f"  s{s}: " + " | ".join(partes))
    if conteo:
        print(f"\n  errores: {errores}")
        return

    # ---------- Talar (decisión 5) ----------
    print(f"\n### Talar, gens {W[0]}-{W[-1]}: árboles cortados por generación")
    v = {c: {s: por_gen(co(s, c), W, "arboles_cortados") for s in semillas} for c in C}
    for c in C:
        print(f"  {NOM[c]}: " + " · ".join(f"s{s} {v[c][s]:.1f}" for s in semillas) + f" | promedio {st.mean(v[c].values()):.2f}")
    pasan = [s for s in semillas if v["NU"][s] >= ARBOLES_MIN and v["NU"][s] > v["NUB0"][s]]
    print(f"  -> NU ≥ {ARBOLES_MIN:g} por generación y más que NUB0 en {len(pasan)} de {len(semillas)} (semillas {pasan}; "
          f"pide 4): {'PASA' if len(pasan) >= 4 else 'NO PASA'}")
    dio["arboles_W"] = (tuple(round(v["NU"][s], 1) for s in semillas), tuple(round(v["NUB0"][s], 1) for s in semillas))
    if medido:
        print("  La medida de la decisión 5: de los que agarran el hacha, la parte que corta al menos un árbol")
        p = {c: {s: parte_que_corta(ag(s, c), W) for s in semillas} for c in TANDA}
        for c in TANDA:
            print(f"    {NOM[c]}: " + " · ".join(f"s{s} {fr(n, h)} ({n} de {h})" for s in semillas for h, n in [p[c][s]]))
        cero = all(p["NUB0"][s][1] == 0 for s in semillas)
        comparar({s: (n / h if h else None, h) for s, (h, n) in p["NU"].items()},
                 {s: (n / h if h else None, h) for s, (h, n) in p["NUB0"].items()}, semillas, "la de la decisión 5"
                 + (" (en NUB0 no corta nadie: no agrega)" if cero else ""))
        print("  La condicional: con el hacha, cuánto más golpean a golpe de un árbol que en todos sus ticks (por agente, "
              "promedio; entre paréntesis, los agentes)")
        q = {c: {s: condicional(ag(s, c), W) for s in semillas} for c in TANDA}
        for c in TANDA:
            print(f"    {NOM[c]}: " + " · ".join(f"s{s} {'-' if v is None else f'{v:+.3f}'} ({n})" for s in semillas
                                                 for v, n in [q[c][s]]))
        comparar(q["NU"], q["NUB0"], semillas, "la condicional")

    # ---------- La cadena (decisión 4) ----------
    print(f"\n### La cadena, gens {W[0]}-{W[-1]}: agentes por generación que dan cada paso")
    for col, _, nombre in PASOS:
        x = {c: {s: por_gen(co(s, c), W, col) for s in semillas} for c in C}
        print(f"  {nombre}:")
        for c in C:
            print(f"    {NOM[c]}: " + " · ".join(f"s{s} {x[c][s]:.1f}" for s in semillas)
                  + f" | promedio {st.mean(x[c].values()):.2f}")
        ok = [s for s in semillas if x["NU"][s] >= MINIMO and x["NU"][s] > x["NUB0"][s]]
        print(f"    -> NU ≥ {MINIMO:g} y más que NUB0 en {len(ok)} de {len(semillas)} (semillas {ok}; pide 4): "
              f"{'PASA' if len(ok) >= 4 else 'NO PASA'}")
        dio[col] = (tuple(round(x["NU"][s], 1) for s in semillas), tuple(round(x["NUB0"][s], 1) for s in semillas))

    # ---------- El hacha (decisión 6, sin criterio) ----------
    if medido:
        print("\n### El hacha, por ventana (sin criterio), todas las semillas: con hacha por generación · tick mediano en que "
              "la agarran · de ellos, ticks a golpe de un árbol (mediana) · golpeando ahí · golpes, cortes por generación · "
              "golpes frenados por la espera del agente / el mapa / el árbol · casitas · la condicional (agentes)")
        for c in TANDA:
            print(f"  {NOM[c]}:")
            for a, b in VENTANAS:
                gens = range(a, min(b, G) + 1)
                if a > G:
                    continue
                F = [f for s in semillas for f in gens_de(ag(s, c), gens)]
                H = [f for f in F if f["ar_t_hacha"] != ""]
                n = len(gens) * len(semillas)
                suma = {k: sum(int(f[k]) for f in F) for k in ("ar_golpes", "ar_cortes", "ar_casitas") + BLOQUEOS}
                cond = condicional(F, gens)
                print(f"    {a}-{min(b, G)}: {len(H) / n:.2f} · {al.mediana([int(f['ar_t_hacha']) for f in H]) if H else '-'} · "
                      f"{al.mediana([int(f['ar_ticks_25']) for f in H]) if H else '-'} · "
                      f"{fr(sum(int(f['ar_ticks_golpe_25']) for f in H), sum(int(f['ar_ticks_25']) for f in H))} · "
                      f"{suma['ar_golpes'] / n:.2f}, {suma['ar_cortes'] / n:.2f} · "
                      + " / ".join(str(suma[k]) for k in BLOQUEOS) + f" · {suma['ar_casitas']} · "
                      + ("-" if cond[0] is None else f"{cond[0]:+.3f}") + f" ({cond[1]})")
        print("  por semilla, en la ventana (con hacha · cortan · golpes · cortes): " + " | ".join(
            f"{c} " + " ".join(f"s{s} {len(con_hacha(ag(s, c), W))}/{parte_que_corta(ag(s, c), W)[1]}/"
                               f"{sum(int(f['ar_golpes']) for f in gens_de(ag(s, c), W))}/"
                               f"{sum(int(f['ar_cortes']) for f in gens_de(ag(s, c), W))}" for s in semillas)
            for c in TANDA))

    # ---------- Sin criterio: por ventana, NU contra NT y NUB0 contra NCB0 ----------
    print("\n### Sin criterio, por ventana, promedio de las semillas: árboles por generación · puerta de madera · cofre · "
          "manzanas por agente · edad · ticks")
    for c in C:
        print(f"  {NOM[c]}: " + " | ".join(
            f"{a}-{min(b, G)} " + " · ".join(f"{prom(lambda s: por_gen(co(s, c), range(a, min(b, G) + 1), k)):.{d}f}"
                                     for k, d in (("arboles_cortados", 2), ("agentes_puerta_madera", 1),
                                                  ("agentes_cofre", 1), ("manzanas_prom", 2), ("edad_prom", 0),
                                                  ("ticks", 0)))
            for a, b in VENTANAS if a <= G))
    dio["arboles_total"] = {c: tuple(sum(int(f["arboles_cortados"]) for f in gens_de(co(s, c), range(1, G + 1)))
                                     for s in semillas) for c in C}
    print(f"  árboles cortados en las gens 1-{G}, por semilla: " + " | ".join(
        f"{c} " + " · ".join(str(n) for n in dio["arboles_total"][c]) for c in C))

    # ---------- Los SHA-256 ----------
    if not prueba:
        print("\n### SHA-256 (corrida · agentes · geometría)")
        for c in TANDA:
            for s in semillas:
                r = D[s][c]["rutas"]
                print(f"  {c} s{s}: " + " · ".join(al.sha(r[t]) for t in ("corrida", "agentes", "geometria")))

    # ---------- La prueba: lo publicado ----------
    if prueba:
        chequeos = [(f"{col}, NT · NCB0, {W[0]}-{W[-1]}", dio[col], v) for col, v in PUBLICADO["criterio"].items()]
        chequeos += [(f"árboles de NT, {W[0]}-{W[-1]}, por generación", dio["arboles_W"][0], PUBLICADO["arboles_NT_W"]),
                     ("árboles de NT, en toda la corrida", dio["arboles_total"]["NU"], PUBLICADO["arboles_NT"]),
                     ("árboles de NCB0, en toda la corrida", dio["arboles_total"]["NUB0"], PUBLICADO["arboles_NCB0"])]
        print("\n### Lo publicado")
        for nombre, valor, p in chequeos:
            errores += tuple(valor) != tuple(p)
            print(f"  {nombre}: {valor} (publicado {p}) {tuple(valor) == tuple(p)}")
    print(f"\n  errores: {errores}")


if __name__ == "__main__":
    main()
