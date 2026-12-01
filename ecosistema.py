"""El núcleo nuevo: un ecosistema que aprende solo (spec docs/specs/active/ECOSISTEMA_SOLO.md).

    python ecosistema.py --semilla 1                  # una corrida de 3.000.000 de ticks, con evolución
    python ecosistema.py --semilla 1 --sin-herencia   # la línea base: cada hijo nace con un cerebro al azar
    python ecosistema.py --semilla 1 --aprendiz ppo   # con PPO: un cerebro compartido (la línea base es la de arriba)
    python ecosistema.py --semilla 1 --aprendiz ppo --techo 150   # con otro techo (decisión 29): ..._techo150/
    python ecosistema.py --semilla 1 --aprendiz ppo --techo 150 --rebrote 100   # y otro rebrote (decisión 30)
    python ecosistema.py --banco                      # el chequeo f: la velocidad
    python ecosistema.py --calibrar                   # los chequeos a a d: los programados en el examen
    python ecosistema.py --visor results/eco_s1_evolucion   # el visor: abre la foto de la corrida y la sigue

v1 (`main.py`) no se toca. Los parámetros viven en src/eco/parametros.py.
"""
import argparse
import os
import random
import sys

from src.eco.corrida import banco, calibrar, correr, ruta_por_defecto
from src.eco.parametros import ParametrosEco


def _argumentos(argv=None):
    p = ParametrosEco()
    parser = argparse.ArgumentParser(description="Un ecosistema que aprende solo (el núcleo nuevo)")
    parser.add_argument("--semilla", type=int, metavar="S",
                        help="Semilla de la corrida. Sin ella se sortea una y se imprime")
    parser.add_argument("--ticks", type=int, default=p.ticks, metavar="N",
                        help=f"Cuántos ticks dura la corrida (por defecto, {p.ticks:,})")
    parser.add_argument("--aprendiz", choices=["evolucion", "ppo"], default="evolucion",
                        help="Quién aprende: la evolución o PPO (un cerebro compartido por todos)")
    parser.add_argument("--sin-herencia", action="store_true",
                        help="La línea base: cada hijo nace con un cerebro al azar (solo con la evolución)")
    parser.add_argument("--salida", metavar="CARPETA",
                        help="Dónde dejar la corrida. Por defecto, results/eco_s<S>_<aprendiz>[_sin_herencia]"
                             "[_techo<N>][_rebrote<N>]/")
    parser.add_argument("--sin-examen", action="store_true",
                        help="Sin el examen: sus columnas de corrida.csv quedan vacías")
    parser.add_argument("--techo", type=int, metavar="N",
                        help=f"Cuántos vivos como máximo (por defecto, {p.techo}; decisión 29). Con otro, la carpeta "
                             f"por defecto termina en _techo<N>. El examen no cambia. Va con una corrida o con --visor")
    parser.add_argument("--rebrote", type=int, metavar="N",
                        help=f"A cuántos ticks vuelve un árbol talado (por defecto, {p.rebrote}; decisión 30). Con "
                             f"otro, la carpeta por defecto suma _rebrote<N>. El examen sigue con {p.rebrote}. Va con "
                             f"una corrida o con --visor")
    parser.add_argument("--banco", action="store_true",
                        help="Mide la velocidad (el chequeo f) y termina")
    parser.add_argument("--calibrar", action="store_true",
                        help="Juega los programados en el examen (los chequeos a a d), deja calibracion.csv "
                             "(en --salida o en results/eco_calibracion/) y termina")
    parser.add_argument("--visor", metavar="RUTA",
                        help="Abre el visor con una foto (.npz) o con la carpeta de una corrida (su "
                             "foto_ultima.npz, que sigue cada 10 s). Con --semilla, el azar del visor")
    args = parser.parse_args(argv)
    if args.semilla is not None and not 0 <= args.semilla < 2 ** 32:
        parser.error("--semilla tiene que estar entre 0 y 4294967295")
    if args.ticks < 0:
        parser.error("--ticks no puede ser negativo")
    if args.sin_herencia and args.aprendiz != "evolucion":
        parser.error("--sin-herencia va solo con --aprendiz evolucion: la línea base de PPO es la de la evolución")
    if args.techo is not None:
        if args.banco or args.calibrar:
            parser.error("--techo va con una corrida o con --visor: el banco y la calibración son los del spec")
        if args.techo < p.poblacion_inicio:
            parser.error(f"--techo tiene que ser {p.poblacion_inicio} o más: la corrida arranca con "
                         f"{p.poblacion_inicio} agentes")
    if args.rebrote is not None:
        if args.banco or args.calibrar:
            parser.error("--rebrote va con una corrida o con --visor: el banco y la calibración son los del spec")
        if args.rebrote < 1:
            parser.error("--rebrote tiene que ser 1 o más")
    return args


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")  # la salida redirigida en Windows usa cp1252 (DIAG-25)
    sys.stderr.reconfigure(encoding="utf-8")
    args = _argumentos(argv)
    p = ParametrosEco()._replace(**{campo: valor for campo, valor in (("techo", args.techo), ("rebrote", args.rebrote))
                                    if valor is not None})
    if args.banco:
        banco()
        return 0
    if args.calibrar:
        calibrar(salida=args.salida)
        return 0
    if args.visor:
        if not os.path.exists(args.visor):
            print(f"❌ No existe {args.visor}")
            return 1
        from src.eco.visor import abrir  # pygame, solo si se abre el visor
        abrir(args.visor, p=p, semilla=args.semilla)
        return 0
    # Sin --semilla se sortea una y se imprime: cualquier corrida se puede repetir
    semilla = args.semilla if args.semilla is not None else random.SystemRandom().randrange(1_000_000)
    herencia = not args.sin_herencia
    salida = args.salida or ruta_por_defecto(semilla, args.aprendiz, herencia, p.techo, p.rebrote)
    print(f"🎲 Semilla: {semilla}")
    correr(semilla, ticks=args.ticks, herencia=herencia, salida=salida, examen=not args.sin_examen, p=p,
           aprendiz=args.aprendiz)
    return 0


if __name__ == "__main__":
    sys.exit(main())
