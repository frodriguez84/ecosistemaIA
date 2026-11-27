"""Un golpe por árbol (docs/qa/AnalisisQA.md#un-golpe; spec docs/specs/active/HACHA_Y_ARBOLES.md, Sesión 3), a partir de
los CSV de medir_puerta.py con hacha y llegadas: NG, la referencia (NU) con TREE_HITS_TO_CUT:1 al final del pesos=, contra
NGB0, su línea base (NUB0 con lo mismo: un golpe también le cambia el mundo a la línea base).

El criterio, fijado antes de lanzar (gens 146-150; por semilla, NG contra NGB0 de la misma semilla):
- talar, la decisión 5: arboles_cortados por generación, al menos 1 y más que NGB0, en 4 de 5. La condicional al llegar
  (elegida por Fer el 2026-11-27: con un golpe, la de la Sesión 2 se mueve sin aprendizaje) acompaña si, en 4 de 5
  semillas, NG en la ventana tiene al menos 10 agentes con el hacha que llegan a golpe de un árbol y una condicional de al
  menos +0,10, y NGB0 en las generaciones 31-150 juntas tiene al menos 10 (si no, la semilla no compara: LEC-032) y una
  condicional menor. La de la decisión 5 (de los que agarran el hacha, la parte que corta) se lee al lado;
- la cadena, la decisión 4: los pasos 2 a 6, al menos 1 agente por generación que da el paso y más que NGB0, en 4 de 5,
  cada uno.
Sin criterio: el embudo del hacha y los frenos, por ventana (elegidos por Fer el 2026-11-27, en lugar de "más de 240 ticks
a golpe", que con un golpe no diagnostica); los golpes a las puertas frenados por la espera del agente; la condicional de
la Sesión 2, con su sesgo; NG contra NU y NGB0 contra NUB0 (árboles, cadena, manzanas, edad); el tiempo.

Uso: python mediciones/analizar_un_golpe.py TANDA REFERENCIA [conteo] [semillas=S,S...]
TANDA tiene los CSV y los logs de NG (log_s{S}_evolucion.txt) y de NGB0 (log_s{S}_sin_evolucion.txt); REFERENCIA, los de
NU y NUB0 (results/medicion_hacha_20261126). Con conteo, solo los casos y los controles: lo que se anota antes de leer. Con
TANDA igual a REFERENCIA, la prueba del script: NG es NU y NGB0 es NUB0, con 3 golpes y sin llegadas (sus controles y la
condicional al llegar se saltan), y tiene que dar lo publicado en #hacha-referencia y #sensor-arbol, con 0 errores.
semillas= corre con menos semillas (para probarlo con corridas cortas).
"""
import os
import re
import statistics as st
import sys

import analizar_brujula_camino as bc
import analizar_hacha as ah
import analizar_largas as al
import analizar_sensor_arbol as sa

POBLACION = 60
CURRICULO = 30      # curriculo=30: desde la 31 nacen sin nada
MIN_CASOS = 10      # la condicional al llegar: agentes con el hacha que llegan a golpe de un árbol, por semilla
MIN_COND = 0.10     # la condicional al llegar: el tamaño mínimo
UN_GOLPE = "TREE_HITS_TO_CUT:1"
C = ("NG", "NGB0", "NU", "NUB0")
TANDA = ("NG", "NGB0")
NOM = dict(NG="Un golpe (NG)", NGB0="Su línea base (NGB0)", NU="Referencia sin el umbral (NU)",
           NUB0="Línea base de NU (NUB0)")
NG_NOMBRE = ah.NU_NOMBRE.replace("-TREE_CUTTING_THRESHOLD9999_", "-TREE_CUTTING_THRESHOLD9999-TREE_HITS_TO_CUT1_")
NGB0_NOMBRE = ah.NUB0_NOMBRE.replace("-TREE_CUTTING_THRESHOLD9999_", "-TREE_CUTTING_THRESHOLD9999-TREE_HITS_TO_CUT1_")
PUBLICADO = sa.PUBLICADO  # lo de NU y NUB0 en las 146-150 (#hacha-referencia) y la condicional de la Sesión 2 (#sensor-arbol)


def al_llegar(ag, gens):
    """De los que tienen el hacha y llegan a golpe de un árbol en gens, por agente: la parte de sus llegadas en que golpea
    menos la parte de todos sus ticks con el hacha en que golpea. Da el promedio de los agentes (None si no hay) y cuántos
    son."""
    d = [int(f["ar_llegadas_golpe"]) / int(f["ar_llegadas"]) - int(f["ar_ticks_golpe"]) / int(f["ar_ticks"])
         for f in ah.gens_de(ag, gens) if int(f["ar_llegadas"]) > 0]
    return (st.mean(d) if d else None), len(d)


def embudo(H):
    """De los que tienen el hacha: cuántos llegan a golpe de un árbol, golpean ahí, cortan y cortan 2 o más."""
    return (sum(int(f["ar_ticks_25"]) > 0 for f in H), sum(int(f["ar_ticks_golpe_25"]) > 0 for f in H),
            sum(int(f["ar_cortes"]) >= 1 for f in H), sum(int(f["ar_cortes"]) >= 2 for f in H))


def num(f, k):
    return int(f[k]) if f.get(k, "") != "" else 0


def txt(v):
    return "-" if v is None else f"{v:+.3f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # con la salida redirigida, Windows usa cp1252 (DIAG-25)
    tanda, ref = sys.argv[1:3]
    resto = sys.argv[3:]
    conteo = "conteo" in resto
    semillas = next((tuple(int(x) for x in a[len("semillas="):].split(",")) for a in resto if a.startswith("semillas=")),
                    bc.SEMILLAS)
    prueba = os.path.samefile(tanda, ref)  # NG es NU y NGB0 es NUB0: la prueba del script
    D, LOGS = {}, {}
    for s in semillas:
        nu, nub0 = bc.cargar(ref, ah.NU_NOMBRE.format(s=s)), bc.cargar(ref, ah.NUB0_NOMBRE.format(s=s))
        D[s] = dict(NU=nu, NUB0=nub0, NG=nu if prueba else bc.cargar(tanda, NG_NOMBRE.format(s=s)),
                    NGB0=nub0 if prueba else bc.cargar(tanda, NGB0_NOMBRE.format(s=s)))
        for c, tipo in (("NG", "evolucion"), ("NGB0", "sin_evolucion")):
            LOGS[s, c] = ah.leer_log(tanda, s, tipo)
    G = max(f["gen"] for f in D[semillas[0]]["NG"]["co"])
    W = range(max(1, G - 4), G + 1)
    BASE = range(CURRICULO + 1, G + 1)
    base_txt = f"{BASE[0]}-{G}" if BASE else "-"
    print(f"Un golpe por árbol, NG contra NGB0: semillas {list(semillas)}, {G} generaciones; ventana {W[0]}-{W[-1]}; "
          f"la base de la condicional al llegar, NGB0 en las {base_txt}"
          f"{' (PRUEBA: NG es NU y NGB0 es NUB0)' if prueba else ''}{' (CONTEO: antes de leer)' if conteo else ''}; "
          f"pesos de NG: {D[semillas[0]]['NG']['ag'][0]['pesos']}")

    def co(s, c):
        return D[s][c]["co"]

    def ag(s, c):
        return D[s][c]["ag"]

    errores = 0
    dio = {}

    # ---------- Los casos (el conteo de antes de leer) ----------
    dio["con_hacha_W"] = tuple(tuple(len(ah.con_hacha(ag(s, c), W)) for s in semillas) for c in TANDA)
    print(f"\n### Casos, por semilla: con el hacha en {W[0]}-{W[-1]}"
          + ("" if prueba else f" | la condicional al llegar: NG que llegan a golpe de un árbol en la ventana y NGB0 en "
             f"{base_txt} (pide {MIN_CASOS} en cada una)"))
    for c, n in zip(TANDA, dio["con_hacha_W"]):
        print(f"  con el hacha, {NOM[c]}: " + " · ".join(f"s{s} {k}" for s, k in zip(semillas, n)))
    if not prueba:
        q_W = {s: al_llegar(ag(s, "NG"), W) for s in semillas}
        q_base = {s: al_llegar(ag(s, "NGB0"), BASE) for s in semillas}
        print("  llegan a golpe de un árbol: NG " + " · ".join(f"s{s} {q_W[s][1]}" for s in semillas)
              + " | NGB0 " + " · ".join(f"s{s} {q_base[s][1]}" for s in semillas))

    # ---------- Controles ----------
    print("\n### Controles")
    for s in semillas:
        partes = []
        for c in TANDA:
            d, log = D[s][c], LOGS[s, c]
            filas = len(d["ag"]) == POBLACION * G and len(d["co"]) == G and len(d["ge"]) == G
            medicion = re.findall(r"^MEDICION inconsistencias=(\d+) filas=(\d+)$", log, re.M)
            nacen = sum(int(f["etapa_inicial"]) != 0 for f in d["co"] + d["ag"] if f["gen"] > CURRICULO)
            fin = "," + ah.UMBRAL + ("" if prueba else "," + UN_GOLPE)
            pesos = all(f["pesos"].endswith(fin) for f in d["ag"])
            cortes = sum(sum(int(f["ar_cortes"]) for f in d["ag"] if f["gen"] == r["gen"]) != int(r["arboles_cortados"])
                         for r in d["co"])
            mal = (not filas) + (medicion != [("0", str(POBLACION * G))]) + nacen + (not pesos) + cortes
            texto = (f"{c}: filas {filas}, MEDICION {medicion}, nacen con algo desde la {CURRICULO + 1}: {nacen}, "
                     f"pesos termina en {fin[1:]} {pesos}, cortes contra arboles_cortados {cortes}")
            if not prueba:
                # Con un golpe, cada golpe que le cuenta a un árbol lo corta; y las columnas de llegadas están
                golpe_corta = sum(int(f["ar_golpes"]) != int(f["ar_cortes"]) for f in d["ag"])
                columnas = all("ar_llegadas" in f and "ar_llegadas_golpe" in f for f in d["ag"])
                red = "Neuronal: 11→" in log
                mal += golpe_corta + (not columnas) + (not red)
                texto += f", golpes distintos de cortes {golpe_corta}, llegadas {columnas}, red de 11 {red}"
            errores += mal
            partes.append(texto + f", {ah.horas(log):.2f} h")
        # La gen 1: NGB0 es NG salvo evolucion y el fitness (NGB0 va sin acercarse-camino ni fitness-sin-tope)
        a, b = co(s, "NGB0")[0], co(s, "NG")[0]
        dif = [k for k in a if k not in {"evolucion", "gen", "sb"} | set(ah.FITNESS) and a[k] != b[k]]
        errores += bool(dif) or a["evolucion"] == b["evolucion"]
        partes.append(f"gen 1 de NGB0 = la de NG salvo evolucion y el fitness: {'sí' if not dif else dif}")
        print(f"  s{s}: " + " | ".join(partes))
    if conteo:
        print(f"\n  errores: {errores}")
        return

    # ---------- Talar (decisión 5) ----------
    print(f"\n### Talar, gens {W[0]}-{W[-1]}: árboles cortados por generación")
    v = {c: {s: ah.por_gen(co(s, c), W, "arboles_cortados") for s in semillas} for c in C}
    for c in C:
        print(f"  {NOM[c]}: " + " · ".join(f"s{s} {v[c][s]:.1f}" for s in semillas) + f" | promedio {st.mean(v[c].values()):.2f}")
    pasan = [s for s in semillas if v["NG"][s] >= ah.ARBOLES_MIN and v["NG"][s] > v["NGB0"][s]]
    print(f"  -> NG ≥ {ah.ARBOLES_MIN:g} por generación y más que NGB0 en {len(pasan)} de {len(semillas)} (semillas {pasan};"
          f" pide 4): {'PASA' if len(pasan) >= 4 else 'NO PASA'}")
    dio["arboles_W"] = tuple(tuple(round(v[c][s], 1) for s in semillas) for c in TANDA)
    print("  La de la decisión 5 (se lee al lado): de los que agarran el hacha, la parte que corta al menos un árbol")
    for c in TANDA:
        print(f"    {NOM[c]}: " + " · ".join(f"s{s} {ah.fr(n, h)} ({n} de {h})" for s in semillas
                                             for h, n in [ah.parte_que_corta(ag(s, c), W)]))
    if not prueba:
        print(f"  La condicional al llegar: NG en la ventana (agentes) contra NGB0 en las {base_txt} (agentes); acompaña "
              f"con {MIN_CASOS} agentes o más en cada una, {MIN_COND:+.2f} o más y más que NGB0")
        comparables = [s for s in semillas if q_W[s][1] >= MIN_CASOS and q_base[s][1] >= MIN_CASOS]
        ok = [s for s in comparables if q_W[s][0] >= MIN_COND and q_W[s][0] > q_base[s][0]]
        print("    " + " · ".join(f"s{s} {txt(q_W[s][0])} ({q_W[s][1]}) contra {txt(q_base[s][0])} ({q_base[s][1]})"
                                  for s in semillas))
        print(f"    -> comparables {comparables}; acompaña en {len(ok)} de {len(semillas)} (semillas {ok}; pide 4): "
              f"{'ACOMPAÑA' if len(ok) >= 4 else 'NO ACOMPAÑA'}")
    print(f"  La condicional de la Sesión 2 (sin criterio: con un golpe tiene sesgo), NG en la ventana contra NGB0 en las "
          f"{base_txt}")
    q2_W = {s: ah.condicional(ag(s, "NG"), W) for s in semillas}
    q2_base = {s: ah.condicional(ag(s, "NGB0"), BASE) for s in semillas}
    print("    " + " · ".join(f"s{s} {txt(q2_W[s][0])} ({q2_W[s][1]}) contra {txt(q2_base[s][0])} ({q2_base[s][1]})"
                              for s in semillas))
    dio["cond_W"] = tuple((None if q2_W[s][0] is None else round(q2_W[s][0], 3), q2_W[s][1]) for s in semillas)
    dio["cond_base"] = tuple((None if q2_base[s][0] is None else round(q2_base[s][0], 3), q2_base[s][1])
                             for s in semillas)

    # ---------- La cadena (decisión 4) ----------
    print(f"\n### La cadena, gens {W[0]}-{W[-1]}: agentes por generación que dan cada paso")
    dio["cadena"] = {}
    for col, _, nombre in ah.PASOS:
        x = {c: {s: ah.por_gen(co(s, c), W, col) for s in semillas} for c in C}
        print(f"  {nombre}:")
        for c in C:
            print(f"    {NOM[c]}: " + " · ".join(f"s{s} {x[c][s]:.1f}" for s in semillas)
                  + f" | promedio {st.mean(x[c].values()):.2f}")
        bien = [s for s in semillas if x["NG"][s] >= ah.MINIMO and x["NG"][s] > x["NGB0"][s]]
        print(f"    -> NG ≥ {ah.MINIMO:g} y más que NGB0 en {len(bien)} de {len(semillas)} (semillas {bien}; pide 4): "
              f"{'PASA' if len(bien) >= 4 else 'NO PASA'}")
        dio["cadena"][col] = tuple(tuple(round(x[c][s], 1) for s in semillas) for c in TANDA)

    # ---------- El hacha: el embudo y los frenos (sin criterio) ----------
    print("\n### El hacha, por ventana (sin criterio), todas las semillas: con hacha por generación · tick mediano en que la "
          "agarran · de ellos, llegan a golpe de un árbol / golpean ahí / cortan / cortan 2 o más · cortes por generación, "
          "de cuántos agentes · golpes frenados por la espera del agente / el mapa / el árbol · casitas · golpes a la "
          "puerta de madera frenados por un corte / a la de hierro por la espera del agente · la condicional al llegar "
          "(agentes)")
    for c in C:
        print(f"  {NOM[c]}:")
        for a, b in ah.VENTANAS:
            if a > G:
                continue
            gens = range(a, min(b, G) + 1)
            F = [f for s in semillas for f in ah.gens_de(ag(s, c), gens)]
            H = [f for f in F if f["ar_t_hacha"] != ""]
            n = len(gens) * len(semillas)
            suma = {k: sum(int(f[k]) for f in F) for k in ("ar_cortes", "ar_casitas") + ah.BLOQUEOS}
            puertas = sum(num(f, "bloq_agente_corte") for f in F), sum(num(f, "h_bloq_agente") for f in F)
            llegar = al_llegar(F, gens) if F and "ar_llegadas" in F[0] else (None, 0)
            print(f"    {a}-{min(b, G)}: {len(H) / n:.2f} · {al.mediana([int(f['ar_t_hacha']) for f in H]) if H else '-'} · "
                  + " / ".join(str(k) for k in embudo(H)) + f" de {len(H)} · "
                  f"{suma['ar_cortes'] / n:.2f}, de {sum(int(f['ar_cortes']) > 0 for f in F)} · "
                  + " / ".join(str(suma[k]) for k in ah.BLOQUEOS) + f" · {suma['ar_casitas']} · "
                  f"{puertas[0]} / {puertas[1]} · {txt(llegar[0])} ({llegar[1]})")
    dio["quedan_W"] = tuple(sum(x) for x in zip(*(sa.quedan(ag(s, "NG"), W) for s in semillas)))

    # ---------- Sin criterio: por ventana, NG contra NU y NGB0 contra NUB0 ----------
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
                    ("la condicional de la Sesión 2, NU en la ventana", dio["cond_W"], PUBLICADO["cond_W"]),
                    ("la condicional de la Sesión 2, NUB0 en la base", dio["cond_base"], PUBLICADO["cond_base"]),
                    (f"más de {sa.QUEDARSE} ticks a golpe, de los que tienen el hacha (NU)", dio["quedan_W"],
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
