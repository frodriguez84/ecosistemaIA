"""La lectura de una tanda del núcleo nuevo ("Los criterios", spec docs/specs/active/ECOSISTEMA_SOLO.md; decisiones 15 y 16).

Por semilla, la corrida de la tanda contra la línea base de la misma semilla (el ecosistema sin herencia). De cada una
lee examen.csv y junta los episodios de sus 3 últimos exámenes: en una corrida de 3.000.000 de ticks, los de 2.800.000,
2.900.000 y 3.000.000 (hasta 3 × 64 cerebros × 4 mapas = 768 episodios). Con eso, en 4 de 5 semillas:

Comer aprendido (decisión 15):
1. `examen_manzanas` (manzanas por 1.000 ticks, promedio de los episodios) al menos el doble que la línea base y al
   menos 6,0;
2. la medida independiente: `examen_giro` (los ticks que gira hacia la manzana sobre los ticks con una manzana a un
   costado, sumados) al menos 0,50 y mayor que la línea base; la semilla cuenta si cada una de las dos corridas tiene al
   menos 500 ticks con una manzana a un costado (si no, no cumple).
Talar aprendido (decisión 16):
1. `examen_arboles` (árboles por 1.000 ticks) mayor que la línea base y al menos 1,0;
2. la condicional: `examen_precision` (los golpes con el hacha que dieron en un árbol sobre los golpes con el hacha,
   sumados) al menos 0,50, con al menos 30 golpes con el hacha en la corrida de la tanda (si no, no cumple). Contra un
   número fijo, no contra la línea base.
Las dos condiciones de cada criterio se cuentan por separado, y la rama sale de la tabla del spec. Los números viven en
src/eco/parametros.py (`criterio_*`).

Uso:
    python mediciones/analizar_eco.py [--aprendiz evolucion|ppo] [--semillas 1,2,3,4,5] [--raiz results] [--examen X]
                                      [--ventanas]
La tanda es RAIZ/eco_s<S>_<aprendiz>; la línea base, RAIZ/eco_s<S>_evolucion_sin_herencia (la de la fase 2 sirve
también para PPO). Con --tanda y --base (con {s} en lugar de la semilla) se leen otras carpetas. Con corridas más cortas
que las de la tanda, usa los exámenes que haya (los 3 últimos) y lo avisa: sirve para probar el script, no es la lectura.

Con --ventanas, además y sin criterio (LEC-042): las ventanas de 3 exámenes seguidos que no se pisan, desde el 300.000
(en una corrida de 3.000.000 de ticks, 9: del 300.000 al 2.900.000), con la cuenta del criterio contra la misma ventana
de la línea base. Por semilla, cuánto varía entre ventanas (el desvío, muestral) y en cuántas cumple cada condición; por
ventana, cuántas semillas cumplen cada una.
"""
import argparse
import csv
import os
import statistics
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from src.eco.parametros import ParametrosEco  # noqa: E402

P = ParametrosEco()
VENTANAS_DESDE = 300_000  # las de AnalisisQA #eco-pilotos y #eco-ppo-vuelta1 (sesiones 8 y 9)

RAMAS_COMER = {
    (True, True): "Comer aprendido.",
    (True, False): "No aprendido: come más sin ir a buscar la comida (lo que pasó en v1).",
    (False, True): "No aprendido: gira hacia la comida, pero no come lo pedido.",
    (False, False): "No aprendido.",
}
RAMAS_TALAR = {
    (True, True): "Talar aprendido.",
    (True, False): "No aprendido: tala golpeando en todos lados (lo de v1, LEC-034).",
    (False, True): "No aprendido: golpea bien, pero tala poco.",
    (False, False): "No aprendido.",
}


def leer_examen(carpeta, nombre="examen.csv"):
    """Las filas de examen.csv (u otro archivo con sus columnas) de una corrida, con sus números."""
    with open(os.path.join(carpeta, nombre), newline="", encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    for f in filas:
        for c in f:
            if c not in ("aprendiz",):
                f[c] = float(f[c]) if c in ("balance", "energia_final") else int(f[c])
    return filas


def medidas(filas, n_examenes=P.criterio_examenes, examen_ticks=P.examen_ticks, ticks=None):
    """Lo que piden los criterios, sobre los episodios de los n últimos exámenes de una corrida (o de los `ticks`)."""
    ticks = sorted({f["tick"] for f in filas})[-n_examenes:] if ticks is None else ticks
    usadas = [f for f in filas if f["tick"] in ticks]
    por_mil = 1000.0 / examen_ticks
    n = len(usadas)
    costado = sum(f["costado"] for f in usadas)
    golpes_hacha = sum(f["golpes_hacha"] for f in usadas)
    return {
        "ticks": ticks,
        "episodios": n,
        "manzanas": sum(f["manzanas"] for f in usadas) / n * por_mil if n else 0.0,
        "giro": sum(f["giro_hacia"] for f in usadas) / costado if costado else None,
        "costado": costado,
        "arboles": sum(f["arboles"] for f in usadas) / n * por_mil if n else 0.0,
        "precision": sum(f["golpes_hacha_arbol"] for f in usadas) / golpes_hacha if golpes_hacha else None,
        "golpes_hacha": golpes_hacha,
    }


def criterios(tanda, base, p=P):
    """Las cuatro condiciones de una semilla: (comer 1, comer 2, talar 1, talar 2)."""
    comer1 = tanda["manzanas"] >= p.criterio_manzanas_veces * base["manzanas"] and \
        tanda["manzanas"] >= p.criterio_manzanas_min
    comer2 = (tanda["costado"] >= p.criterio_costado_min and base["costado"] >= p.criterio_costado_min
              and tanda["giro"] is not None and base["giro"] is not None
              and tanda["giro"] >= p.criterio_giro and tanda["giro"] > base["giro"])
    talar1 = tanda["arboles"] > base["arboles"] and tanda["arboles"] >= p.criterio_arboles_min
    talar2 = (tanda["golpes_hacha"] >= p.criterio_golpes_hacha_min and tanda["precision"] is not None
              and tanda["precision"] >= p.criterio_precision)
    return comer1, comer2, talar1, talar2


def ramas(por_semilla, p=P):
    """De las condiciones de cada semilla, las dos ramas: (comer, talar), con cuántas semillas cumple cada una."""
    cuenta = [sum(c[i] for c in por_semilla) for i in range(4)]
    pasa = [k >= p.criterio_semillas for k in cuenta]
    return RAMAS_COMER[(pasa[0], pasa[1])], RAMAS_TALAR[(pasa[2], pasa[3])], cuenta


def _f(v, cifras=2):
    return "—" if v is None else f"{v:.{cifras}f}"


def leer(semillas, tanda, base, p=P, eco=print, examen="examen.csv"):
    """Lee la tanda (su `examen`; la línea base, siempre examen.csv), imprime la tabla y las ramas. Devuelve (rama de
    comer, rama de talar, cuentas)."""
    por_semilla = []
    eco(f"{'S':>2} | {'manzanas':>15} | {'giro (costado)':>31} | {'árboles':>11} | {'precisión (golpes)':>19} "
        f"| comer 1 2 | talar 1 2")
    for s in semillas:
        mt = medidas(leer_examen(tanda.format(s=s), examen))
        mb = medidas(leer_examen(base.format(s=s)))
        c = criterios(mt, mb, p)
        por_semilla.append(c)
        si = lambda x: "sí" if x else "no"  # noqa: E731
        eco(f"{s:>2} | {_f(mt['manzanas']):>6} vs {_f(mb['manzanas']):>6} | "
            f"{_f(mt['giro'], 3):>5} ({mt['costado']:>7}) vs {_f(mb['giro'], 3):>5} ({mb['costado']:>7}) | "
            f"{_f(mt['arboles']):>4} vs {_f(mb['arboles']):>4} | {_f(mt['precision'], 3):>5} ({mt['golpes_hacha']:>7}) "
            f"     |   {si(c[0]):>2} {si(c[1]):>2} |   {si(c[2]):>2} {si(c[3]):>2}")
        if mt["ticks"][-1] != p.ticks or mb["ticks"][-1] != p.ticks:
            eco(f"   aviso: exámenes de los ticks {mt['ticks']} (tanda) y {mb['ticks']} (línea base), no los 3 últimos "
                f"de {p.ticks:,} ticks: sirve para probar el script, no es la lectura del criterio")
    comer, talar, cuenta = ramas(por_semilla, p)
    n = len(semillas)
    eco(f"Comer: condición 1 en {cuenta[0]} de {n}, condición 2 en {cuenta[1]} de {n} -> {comer}")
    eco(f"Talar: condición 1 en {cuenta[2]} de {n}, condición 2 en {cuenta[3]} de {n} -> {talar}")
    if n != 5:
        eco(f"   aviso: {n} semillas, no 5: el criterio pide {p.criterio_semillas} de 5")
    return comer, talar, cuenta


def ventanas(filas, n_examenes=P.criterio_examenes, desde=VENTANAS_DESDE):
    """Los ticks de las ventanas de n exámenes seguidos que no se pisan, desde el tick `desde`: las que entran enteras."""
    ticks = sorted(t for t in {f["tick"] for f in filas} if t >= desde)
    return [ticks[i:i + n_examenes] for i in range(0, len(ticks) - n_examenes + 1, n_examenes)]


def _variacion(valores):
    """(desvío muestral, mínimo, máximo) de los valores que hay (una proporción sin casos queda afuera)."""
    v = [x for x in valores if x is not None]
    return (statistics.stdev(v) if len(v) > 1 else None, min(v, default=None), max(v, default=None))


def leer_ventanas(semillas, tanda, base, p=P, eco=print, examen="examen.csv"):
    """Sin criterio (LEC-042): la cuenta del criterio en cada ventana (`ventanas`), contra la misma ventana de la línea
    base. Imprime, por semilla, el desvío entre ventanas y en cuántas cumple cada condición, y por ventana, cuántas
    semillas cumplen cada una. Devuelve (por ventana: [(ticks, [comer 1, comer 2, talar 1, talar 2])], por semilla:
    {s: {"manzanas"|"giro"|"arboles": (desvío, mínimo, máximo)}})."""
    cuentas = {}
    variacion = {}
    lineas = []
    for s in semillas:
        filas_t = leer_examen(tanda.format(s=s), examen)
        filas_b = leer_examen(base.format(s=s))
        vs = ventanas(filas_t, p.criterio_examenes)
        faltan = sorted({t for v in vs for t in v} - {f["tick"] for f in filas_b})
        if faltan:
            eco(f"   aviso: a la línea base de S{s} le faltan los exámenes {faltan}")
        mts = []
        por_condicion = [0, 0, 0, 0]
        for v in vs:
            mt = medidas(filas_t, ticks=v)
            c = criterios(mt, medidas(filas_b, ticks=v), p)
            mts.append(mt)
            fila = cuentas.setdefault(tuple(v), [0, 0, 0, 0])
            for i in range(4):
                fila[i] += c[i]
                por_condicion[i] += c[i]
        variacion[s] = {m: _variacion([mt[m] for mt in mts]) for m in ("manzanas", "giro", "arboles")}
        lineas.append((s, len(vs), por_condicion))

    def _v(t, cifras):
        return f"{_f(t[0], cifras)} ({_f(t[1], cifras)} a {_f(t[2], cifras)})"

    eco(f"Ventanas de {p.criterio_examenes} exámenes que no se pisan, desde el {VENTANAS_DESDE:,} (sin criterio, "
        f"LEC-042): la cuenta del criterio contra la misma ventana de la línea base")
    eco(f"{'S':>2} | {'manzanas: desvío (de … a …)':>27} | {'giro: desvío (de … a …)':>27} | "
        f"{'árboles: desvío (de … a …)':>26} | ventanas que cumplen: comer 1 2 · talar 1 2")
    for s, n_v, k in lineas:
        t = variacion[s]
        eco(f"{s:>2} | {_v(t['manzanas'], 2):>27} | {_v(t['giro'], 3):>27} | {_v(t['arboles'], 2):>26} | "
            f"de {n_v}: {k[0]} {k[1]} · {k[2]} {k[3]}")
    eco(f"Por ventana, cuántas semillas cumplen cada condición (de {len(semillas)}):")
    eco(f"{'ventana':>23} | comer 1 2 | talar 1 2")
    por_ventana = sorted(cuentas.items())
    for v, k in por_ventana:
        eco(f"{v[0]:>10,} a {v[-1]:>10,} |   {k[0]:>2} {k[1]:>2} |   {k[2]:>2} {k[3]:>2}")
    return [(list(v), k) for v, k in por_ventana], variacion


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="La lectura de una tanda del núcleo nuevo (criterios 15 y 16)")
    parser.add_argument("--aprendiz", choices=["evolucion", "ppo"], default="evolucion")
    parser.add_argument("--semillas", default="1,2,3,4,5", help="Separadas por comas (por defecto, 1 a 5)")
    parser.add_argument("--raiz", default="results", help="La carpeta de las corridas (por defecto, results)")
    parser.add_argument("--tanda", help="Las carpetas de la tanda, con {s} en lugar de la semilla")
    parser.add_argument("--base", help="Las carpetas de la línea base, con {s} en lugar de la semilla")
    parser.add_argument("--examen", default="examen.csv",
                        help="El examen de la tanda (por defecto examen.csv; con PPO, examen_mas_alta.csv es el de la "
                             "salida más alta, sin criterio: decisión 27)")
    parser.add_argument("--ventanas", action="store_true",
                        help="Además, sin criterio: las ventanas de 3 exámenes que no se pisan, desde el 300.000 "
                             "(LEC-042)")
    args = parser.parse_args(argv)
    semillas = [int(s) for s in args.semillas.split(",")]
    tanda = args.tanda or os.path.join(args.raiz, f"eco_s{{s}}_{args.aprendiz}")
    base = args.base or os.path.join(args.raiz, "eco_s{s}_evolucion_sin_herencia")
    print(f"Tanda: {tanda} ({args.examen}); línea base: {base}; semillas {semillas}")
    leer(semillas, tanda, base, examen=args.examen)
    if args.ventanas:
        leer_ventanas(semillas, tanda, base, examen=args.examen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
