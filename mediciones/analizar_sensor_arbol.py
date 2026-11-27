"""El sensor al árbol (docs/qa/AnalisisQA.md#sensor-arbol; spec docs/specs/active/HACHA_Y_ARBOLES.md, "El sensor al
árbol"), a partir de los CSV de medir_puerta.py con hacha y sensor-arbol: NS, la referencia (NU) con el sensor, contra
NSB0, su línea base (NUB0 con el sensor: el sensor cambia la red, así que cambia también lo que hacen sin evolución).

El criterio, fijado antes de lanzar (gens 146-150; por semilla, NS contra NSB0 de la misma semilla):
- talar, la decisión 5: arboles_cortados por generación, al menos 1 y más que NSB0, en 4 de 5. La condicional (fijada otra
  vez por Fer el 2026-11-27, LEC-032) acompaña si, en 4 de 5 semillas, NS en la ventana tiene al menos 10 agentes con el
  hacha a golpe de un árbol, una condicional de al menos +0,10 y mayor que la de NSB0 en las generaciones 31-150 juntas
  (sin evolución, después del currículo, cada generación es la misma población al azar). La de la decisión 5 (de los que
  agarran el hacha, la parte que corta) se lee al lado;
- la cadena, la decisión 4: los pasos 2 a 6, al menos 1 agente por generación que da el paso y más que NSB0, en 4 de 5,
  cada uno.
Sin criterio: el hacha por ventana (con cuántos se quedan más de 240 ticks a golpe de un árbol, lo que trababa en NU); NS
contra NU y NSB0 contra NUB0 (árboles, cadena, manzanas, edad); las líneas SENSOR_ARBOL; el tiempo.

Uso: python mediciones/analizar_sensor_arbol.py TANDA REFERENCIA [conteo] [semillas=S,S...]
TANDA tiene los CSV y los logs de NS (log_s{S}_evolucion.txt) y de NSB0 (log_s{S}_sin_evolucion.txt); REFERENCIA, los de
NU y NUB0 (results/medicion_hacha_20261126). Con conteo, solo los casos y los controles: lo que se anota antes de leer. Con
TANDA igual a REFERENCIA, la prueba del script: NS es NU y NSB0 es NUB0, sin el sensor (sus controles se saltan), y tiene
que dar lo publicado en #hacha-referencia y la condicional nueva aplicada a NU de #sensor-arbol, con 0 errores.
semillas= corre con menos semillas (para probarlo con corridas cortas).
"""
import os
import re
import statistics as st
import sys

import analizar_brujula_camino as bc
import analizar_hacha as ah
import analizar_largas as al

POBLACION = 60
CURRICULO = 30      # curriculo=30: desde la 31 nacen sin nada
MIN_CASOS = 10      # la condicional: agentes con el hacha a golpe de un árbol en la ventana, por semilla, en NS
MIN_COND = 0.10     # la condicional: el tamaño mínimo
QUEDARSE = 240      # ticks a golpe de un árbol: 3 golpes con 120 de espera entre uno y otro
C = ("NS", "NSB0", "NU", "NUB0")
TANDA = ("NS", "NSB0")
NOM = dict(NS="Con el sensor (NS)", NSB0="Su línea base (NSB0)", NU="Referencia sin el umbral (NU)",
           NUB0="Línea base de NU (NUB0)")
NS_NOMBRE = ah.NU_NOMBRE.replace("_sin_tope_", "_sin_tope_arbol_")
NSB0_NOMBRE = ah.NUB0_NOMBRE.replace("_brujula_camino_", "_brujula_camino_arbol_")
# Lo publicado en #hacha-referencia (gens 146-150, NU · NUB0) y en #sensor-arbol (la condicional nueva aplicada a NU)
PUBLICADO = dict(
    arboles_W=((0.6, 0.4, 0.8, 0.2, 0.8), (0.0,) * 5),
    cadena=dict(agentes_llave_roja=((57.8, 55.2, 50.0, 55.4, 56.4), (1.0, 1.2, 1.2, 2.0, 1.4)),
                agentes_puerta_madera=((52.8, 51.6, 23.0, 52.6, 53.2), (0.0,) * 5),
                agentes_llave_dorada=((52.6, 49.0, 19.4, 52.4, 52.4), (0.0,) * 5),
                agentes_puerta_hierro=((22.6, 19.0, 2.6, 29.4, 24.6), (0.0,) * 5),
                agentes_cofre=((13.0, 13.4, 0.4, 22.2, 23.6), (0.0,) * 5)),
    con_hacha_W=((51, 13, 42, 50, 67), (5, 1, 6, 5, 3)),
    arboles_total=((52, 137, 26, 113, 148), (7, 5, 16, 7, 6)),
    cond_W=((0.035, 40), (0.139, 13), (-0.091, 36), (0.030, 20), (-0.012, 60)),
    cond_base=((-0.023, 49), (0.072, 49), (-0.022, 72), (-0.027, 56), (-0.006, 50)),
    cond_acompanan=[2], quedan_W=(2, 223))


def quedan(ag, gens):
    """De los que agarran el hacha en gens: cuántos pasan más de QUEDARSE ticks a golpe de un árbol, y cuántos son."""
    h = ah.con_hacha(ag, gens)
    return sum(int(f["ar_ticks_25"]) > QUEDARSE for f in h), len(h)


def sensor_en_log(log):
    """La línea SENSOR_ARBOL de medir_puerta.py: (percepciones con el hacha, con el árbol a la vista), o None."""
    m = re.findall(r"SENSOR_ARBOL percepciones con el hacha: (\d+), con el árbol a la vista: (\d+)", log)
    return tuple(map(int, m[-1])) if m else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # con la salida redirigida, Windows usa cp1252 (DIAG-25)
    tanda, ref = sys.argv[1:3]
    resto = sys.argv[3:]
    conteo = "conteo" in resto
    semillas = next((tuple(int(x) for x in a[len("semillas="):].split(",")) for a in resto if a.startswith("semillas=")),
                    bc.SEMILLAS)
    prueba = os.path.samefile(tanda, ref)  # NS es NU y NSB0 es NUB0: la prueba del script
    D, LOGS = {}, {}
    for s in semillas:
        nu, nub0 = bc.cargar(ref, ah.NU_NOMBRE.format(s=s)), bc.cargar(ref, ah.NUB0_NOMBRE.format(s=s))
        D[s] = dict(NU=nu, NUB0=nub0, NS=nu if prueba else bc.cargar(tanda, NS_NOMBRE.format(s=s)),
                    NSB0=nub0 if prueba else bc.cargar(tanda, NSB0_NOMBRE.format(s=s)))
        for c, tipo in (("NS", "evolucion"), ("NSB0", "sin_evolucion")):
            LOGS[s, c] = ah.leer_log(tanda, s, tipo)
    G = max(f["gen"] for f in D[semillas[0]]["NS"]["co"])
    W = range(max(1, G - 4), G + 1)
    BASE = range(CURRICULO + 1, G + 1)
    print(f"El sensor al árbol, NS contra NSB0: semillas {list(semillas)}, {G} generaciones; ventana {W[0]}-{W[-1]}; "
          f"la base de la condicional, NSB0 en las {BASE[0] if BASE else '-'}-{G}"
          f"{' (PRUEBA: NS es NU y NSB0 es NUB0)' if prueba else ''}{' (CONTEO: antes de leer)' if conteo else ''}; "
          f"pesos de NS: {D[semillas[0]]['NS']['ag'][0]['pesos']}")

    def co(s, c):
        return D[s][c]["co"]

    def ag(s, c):
        return D[s][c]["ag"]

    errores = 0
    dio = {}

    # ---------- Los casos (el conteo de antes de leer) ----------
    print(f"\n### Casos, por semilla: con el hacha en {W[0]}-{W[-1]} | la condicional: NS a golpe de un árbol en la ventana "
          f"(pide {MIN_CASOS}) y NSB0 en {BASE[0] if BASE else '-'}-{G}")
    dio["con_hacha_W"] = tuple(tuple(len(ah.con_hacha(ag(s, c), W)) for s in semillas) for c in TANDA)
    q_W = {s: ah.condicional(ag(s, "NS"), W) for s in semillas}
    q_base = {s: ah.condicional(ag(s, "NSB0"), BASE) for s in semillas}
    for c, n in zip(TANDA, dio["con_hacha_W"]):
        print(f"  con el hacha, {NOM[c]}: " + " · ".join(f"s{s} {k}" for s, k in zip(semillas, n)))
    print("  a golpe de un árbol: NS " + " · ".join(f"s{s} {q_W[s][1]}" for s in semillas)
          + " | NSB0 " + " · ".join(f"s{s} {q_base[s][1]}" for s in semillas))

    # ---------- Controles ----------
    print("\n### Controles")
    for s in semillas:
        partes = []
        for c in TANDA:
            d, log = D[s][c], LOGS[s, c]
            filas = len(d["ag"]) == POBLACION * G and len(d["co"]) == G and len(d["ge"]) == G
            medicion = re.findall(r"^MEDICION inconsistencias=(\d+) filas=(\d+)$", log, re.M)
            nacen = sum(int(f["etapa_inicial"]) != 0 for f in d["co"] + d["ag"] if f["gen"] > CURRICULO)
            pesos = all(f["pesos"].endswith("," + ah.UMBRAL) for f in d["ag"])
            cortes = sum(sum(int(f["ar_cortes"]) for f in d["ag"] if f["gen"] == r["gen"]) != int(r["arboles_cortados"])
                         for r in d["co"])
            mal = (not filas) + (medicion != [("0", str(POBLACION * G))]) + nacen + (not pesos) + cortes
            texto = (f"{c}: filas {filas}, MEDICION {medicion}, nacen con algo desde la {CURRICULO + 1}: {nacen}, umbral en "
                     f"pesos {pesos}, cortes contra arboles_cortados {cortes}")
            if not prueba:
                columna = all(f.get("sensor_arbol") == "1" for f in d["ag"] + d["ge"])
                red = "Neuronal: 13→" in log
                vistas = sensor_en_log(log)
                mal += (not columna) + (not red) + (vistas is None or not 0 < vistas[1] <= vistas[0])
                texto += f", sensor_arbol=1 {columna}, red de 13 {red}, SENSOR_ARBOL {vistas}"
            errores += mal
            partes.append(texto + f", {ah.horas(log):.2f} h")
        # La gen 1: NSB0 es NS salvo evolucion y el fitness (NSB0 va sin acercarse-camino ni fitness-sin-tope)
        a, b = co(s, "NSB0")[0], co(s, "NS")[0]
        dif = [k for k in a if k not in {"evolucion", "gen", "sb"} | set(ah.FITNESS) and a[k] != b[k]]
        errores += bool(dif) or a["evolucion"] == b["evolucion"]
        partes.append(f"gen 1 de NSB0 = la de NS salvo evolucion y el fitness: {'sí' if not dif else dif}")
        print(f"  s{s}: " + " | ".join(partes))
    if conteo:
        print(f"\n  errores: {errores}")
        return

    # ---------- Talar (decisión 5) ----------
    print(f"\n### Talar, gens {W[0]}-{W[-1]}: árboles cortados por generación")
    v = {c: {s: ah.por_gen(co(s, c), W, "arboles_cortados") for s in semillas} for c in C}
    for c in C:
        print(f"  {NOM[c]}: " + " · ".join(f"s{s} {v[c][s]:.1f}" for s in semillas) + f" | promedio {st.mean(v[c].values()):.2f}")
    pasan = [s for s in semillas if v["NS"][s] >= ah.ARBOLES_MIN and v["NS"][s] > v["NSB0"][s]]
    print(f"  -> NS ≥ {ah.ARBOLES_MIN:g} por generación y más que NSB0 en {len(pasan)} de {len(semillas)} (semillas {pasan};"
          f" pide 4): {'PASA' if len(pasan) >= 4 else 'NO PASA'}")
    dio["arboles_W"] = tuple(tuple(round(v[c][s], 1) for s in semillas) for c in TANDA)
    print("  La de la decisión 5 (se lee al lado): de los que agarran el hacha, la parte que corta al menos un árbol")
    p = {c: {s: ah.parte_que_corta(ag(s, c), W) for s in semillas} for c in TANDA}
    for c in TANDA:
        print(f"    {NOM[c]}: " + " · ".join(f"s{s} {ah.fr(n, h)} ({n} de {h})" for s in semillas for h, n in [p[c][s]]))
    print(f"  La condicional: NS en la ventana (agentes) contra NSB0 en las {BASE[0] if BASE else '-'}-{G} (agentes); acompaña "
          f"con {MIN_CASOS} agentes o más, {MIN_COND:+.2f} o más y más que NSB0")
    ok = [s for s in semillas if q_W[s][1] >= MIN_CASOS and q_W[s][0] >= MIN_COND and q_base[s][0] is not None
          and q_W[s][0] > q_base[s][0]]
    print("    " + " · ".join(f"s{s} {'-' if q_W[s][0] is None else f'{q_W[s][0]:+.3f}'} ({q_W[s][1]}) contra "
                              f"{'-' if q_base[s][0] is None else f'{q_base[s][0]:+.3f}'} ({q_base[s][1]})" for s in semillas))
    print(f"    -> acompaña en {len(ok)} de {len(semillas)} (semillas {ok}; pide 4): "
          f"{'ACOMPAÑA' if len(ok) >= 4 else 'NO ACOMPAÑA'}")
    dio["cond_W"] = tuple((round(q_W[s][0], 3), q_W[s][1]) for s in semillas)
    dio["cond_base"] = tuple((round(q_base[s][0], 3), q_base[s][1]) for s in semillas)
    dio["cond_acompanan"] = ok

    # ---------- La cadena (decisión 4) ----------
    print(f"\n### La cadena, gens {W[0]}-{W[-1]}: agentes por generación que dan cada paso")
    dio["cadena"] = {}
    for col, _, nombre in ah.PASOS:
        x = {c: {s: ah.por_gen(co(s, c), W, col) for s in semillas} for c in C}
        print(f"  {nombre}:")
        for c in C:
            print(f"    {NOM[c]}: " + " · ".join(f"s{s} {x[c][s]:.1f}" for s in semillas)
                  + f" | promedio {st.mean(x[c].values()):.2f}")
        bien = [s for s in semillas if x["NS"][s] >= ah.MINIMO and x["NS"][s] > x["NSB0"][s]]
        print(f"    -> NS ≥ {ah.MINIMO:g} y más que NSB0 en {len(bien)} de {len(semillas)} (semillas {bien}; pide 4): "
              f"{'PASA' if len(bien) >= 4 else 'NO PASA'}")
        dio["cadena"][col] = tuple(tuple(round(x[c][s], 1) for s in semillas) for c in TANDA)

    # ---------- El hacha (decisión 6, sin criterio) ----------
    print(f"\n### El hacha, por ventana (sin criterio), todas las semillas: con hacha por generación · tick mediano en que la "
          f"agarran · de ellos, ticks a golpe de un árbol (mediana) · más de {QUEDARSE} ticks a golpe · golpeando ahí · "
          f"golpes, cortes por generación · golpes frenados por la espera del agente / el mapa / el árbol · casitas · la "
          f"condicional (agentes)")
    for c in C:
        print(f"  {NOM[c]}:")
        for a, b in ah.VENTANAS:
            if a > G:
                continue
            gens = range(a, min(b, G) + 1)
            F = [f for s in semillas for f in ah.gens_de(ag(s, c), gens)]
            H = [f for f in F if f["ar_t_hacha"] != ""]
            n = len(gens) * len(semillas)
            suma = {k: sum(int(f[k]) for f in F) for k in ("ar_golpes", "ar_cortes", "ar_casitas") + ah.BLOQUEOS}
            cond = ah.condicional(F, gens)
            print(f"    {a}-{min(b, G)}: {len(H) / n:.2f} · {al.mediana([int(f['ar_t_hacha']) for f in H]) if H else '-'} · "
                  f"{al.mediana([int(f['ar_ticks_25']) for f in H]) if H else '-'} · "
                  f"{sum(int(f['ar_ticks_25']) > QUEDARSE for f in H)} de {len(H)} · "
                  f"{ah.fr(sum(int(f['ar_ticks_golpe_25']) for f in H), sum(int(f['ar_ticks_25']) for f in H))} · "
                  f"{suma['ar_golpes'] / n:.2f}, {suma['ar_cortes'] / n:.2f} · "
                  + " / ".join(str(suma[k]) for k in ah.BLOQUEOS) + f" · {suma['ar_casitas']} · "
                  + ("-" if cond[0] is None else f"{cond[0]:+.3f}") + f" ({cond[1]})")
    dio["quedan_W"] = tuple(sum(x) for x in zip(*(quedan(ag(s, "NS"), W) for s in semillas)))

    # ---------- Sin criterio: por ventana, NS contra NU y NSB0 contra NUB0 ----------
    print("\n### Sin criterio, por ventana, promedio de las semillas: árboles por generación · puerta de madera · cofre · "
          "manzanas por agente · edad · ticks")
    for c in C:
        print(f"  {NOM[c]}: " + " | ".join(
            f"{a}-{min(b, G)} " + " · ".join(
                f"{st.mean(ah.por_gen(co(s, c), range(a, min(b, G) + 1), k) for s in semillas):.{d}f}"
                for k, d in (("arboles_cortados", 2), ("agentes_puerta_madera", 1), ("agentes_cofre", 1),
                             ("manzanas_prom", 2), ("edad_prom", 0), ("ticks", 0)))
            for a, b in ah.VENTANAS if a <= G))
    dio["arboles_total"] = tuple(tuple(sum(int(f["arboles_cortados"]) for f in co(s, c)) for s in semillas)
                                 for c in TANDA)
    print(f"  árboles cortados en las gens 1-{G}, por semilla: " + " | ".join(
        f"{c} " + " · ".join(str(sum(int(f['arboles_cortados']) for f in co(s, c))) for s in semillas) for c in C))
    if not prueba:
        print("  SENSOR_ARBOL (percepciones con el hacha, con el árbol a la vista): " + " | ".join(
            f"{c} " + " · ".join(f"s{s} {sensor_en_log(LOGS[s, c])}" for s in semillas) for c in TANDA))

    # ---------- Los SHA-256 ----------
    if not prueba:
        print("\n### SHA-256 (corrida · agentes · geometría)")
        for c in TANDA:
            for s in semillas:
                r = D[s][c]["rutas"]
                print(f"  {c} s{s}: " + " · ".join(al.sha(r[t]) for t in ("corrida", "agentes", "geometria")))

    # ---------- La prueba: lo publicado ----------
    if prueba:
        chequeos = [("árboles por generación, NU · NUB0", dio["arboles_W"], PUBLICADO["arboles_W"]),
                    ("con el hacha en la ventana, NU · NUB0", dio["con_hacha_W"], PUBLICADO["con_hacha_W"]),
                    ("árboles en toda la corrida, NU · NUB0", dio["arboles_total"], PUBLICADO["arboles_total"]),
                    ("la condicional de NU en la ventana", dio["cond_W"], PUBLICADO["cond_W"]),
                    ("la condicional de NUB0 en la base", dio["cond_base"], PUBLICADO["cond_base"]),
                    ("la condicional acompaña en", dio["cond_acompanan"], PUBLICADO["cond_acompanan"]),
                    (f"más de {QUEDARSE} ticks a golpe, de los que tienen el hacha (NU)", dio["quedan_W"],
                     PUBLICADO["quedan_W"])]
        chequeos += [(f"{col}, NU · NUB0", dio["cadena"][col], p) for col, p in PUBLICADO["cadena"].items()]
        print("\n### Lo publicado")
        for nombre, valor, p in chequeos:
            igual = tuple(valor) == tuple(p)
            errores += not igual
            print(f"  {nombre}: {valor} (publicado {p}) {igual}")
    print(f"\n  errores: {errores}")


if __name__ == "__main__":
    main()
