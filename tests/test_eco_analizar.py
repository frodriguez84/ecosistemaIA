"""La lectura de una tanda del núcleo nuevo, `mediciones/analizar_eco.py` ("Los criterios", spec ECOSISTEMA_SOLO).

Con examen.csv armados a mano: cada test fija lo que da cada episodio y mira las condiciones y la rama.
"""
import csv
import importlib.util
import statistics
from pathlib import Path

from src.eco.examen import COLUMNAS_EXAMEN

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("analizar_eco", RAIZ / "mediciones" / "analizar_eco.py")
ae = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ae)

TICKS = [2_700_000, 2_800_000, 2_900_000, 3_000_000]


def escribir(carpeta, episodios_por_tick=4, ticks=TICKS, por_tick=None, **valores):
    """examen.csv con los mismos valores en cada episodio (manzanas, costado, giro_hacia, ...); con `por_tick`, una
    función del tick que cambia algunos."""
    carpeta.mkdir(parents=True, exist_ok=True)
    base = {c: 0 for c in COLUMNAS_EXAMEN}
    base.update(aprendiz="evolucion", tick_hacha=-1, balance=0.0, energia_final=100.0, ticks_vivo=2000)
    with open(carpeta / "examen.csv", "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS_EXAMEN)
        for tick in ticks:
            for k in range(episodios_por_tick):
                fila = dict(base, tick=tick, cerebro=k, **valores)
                if por_tick:
                    fila.update(por_tick(tick))
                escritor.writerow([fila[c] for c in COLUMNAS_EXAMEN])
    return str(carpeta)


def test_lee_los_3_ultimos_examenes_y_suma_las_proporciones(tmp_path):
    carpeta = escribir(tmp_path / "c", manzanas=20, costado=100, giro_hacia=60, arboles=4, golpes_hacha=10,
                       golpes_hacha_arbol=7)
    m = ae.medidas(ae.leer_examen(carpeta))
    assert m["ticks"] == TICKS[1:] and m["episodios"] == 12
    assert m["manzanas"] == 10.0 and m["arboles"] == 2.0      # por 1.000 ticks: sobre 2
    assert m["giro"] == 0.6 and m["costado"] == 1200
    assert m["precision"] == 0.7 and m["golpes_hacha"] == 120


def test_sin_casos_las_proporciones_quedan_vacias(tmp_path):
    m = ae.medidas(ae.leer_examen(escribir(tmp_path / "c")))
    assert m["giro"] is None and m["precision"] is None


def _medidas(**v):
    base = dict(manzanas=0.0, giro=None, costado=0, arboles=0.0, precision=None, golpes_hacha=0)
    base.update(v)
    return base


def test_las_condiciones_de_una_semilla():
    tanda = _medidas(manzanas=6.0, giro=0.5, costado=500, arboles=1.0, precision=0.5, golpes_hacha=30)
    base = _medidas(manzanas=3.0, giro=0.49, costado=500, arboles=0.99)
    assert ae.criterios(tanda, base) == (True, True, True, True)
    # Comer 1: el doble y 6,0; comer 2: 0,50, más que la base y 500 ticks a un costado en las dos corridas
    assert ae.criterios(dict(tanda, manzanas=5.99), dict(base, manzanas=1.0))[0] is False
    assert ae.criterios(tanda, dict(base, manzanas=3.01))[0] is False
    assert ae.criterios(tanda, dict(base, costado=499))[1] is False
    assert ae.criterios(tanda, dict(base, giro=0.5))[1] is False
    assert ae.criterios(dict(tanda, giro=0.49), dict(base, giro=0.1))[1] is False
    # Talar 1: más que la base y 1,0; talar 2: 0,50 con 30 golpes con el hacha (sin mirar la base)
    assert ae.criterios(dict(tanda, arboles=0.99), dict(base, arboles=0.0))[2] is False
    assert ae.criterios(tanda, dict(base, arboles=1.0))[2] is False
    assert ae.criterios(dict(tanda, golpes_hacha=29), base)[3] is False
    assert ae.criterios(dict(tanda, precision=None), base)[3] is False


def test_las_ramas_cuentan_cada_condicion_por_separado():
    # Comer: la 1 en 4 semillas y la 2 en otras 4 (no las mismas): aprendido. Talar: solo la 1
    por_semilla = [(True, False, True, False), (True, True, True, False), (True, True, True, True),
                   (True, True, True, False), (False, True, False, False)]
    comer, talar, cuenta = ae.ramas(por_semilla)
    assert cuenta == [4, 4, 4, 1]
    assert comer == "Comer aprendido."
    assert talar.startswith("No aprendido: tala golpeando en todos lados")
    comer, talar, _ = ae.ramas([(False, True, False, True)] * 5)
    assert comer.startswith("No aprendido: gira hacia la comida") and talar.startswith("No aprendido: golpea bien")
    assert ae.ramas([(False,) * 4] * 5)[:2] == ("No aprendido.", "No aprendido.")


def test_lee_una_tanda_entera_e_imprime_la_tabla(tmp_path):
    for s in range(1, 6):
        escribir(tmp_path / f"s{s}_con", manzanas=14 if s < 5 else 2, costado=300, giro_hacia=180, arboles=1)
        escribir(tmp_path / f"s{s}_sin", manzanas=4, costado=300, giro_hacia=60)
    lineas = []
    comer, talar, cuenta = ae.leer(range(1, 6), str(tmp_path / "s{s}_con"), str(tmp_path / "s{s}_sin"),
                                   eco=lineas.append)
    assert cuenta == [4, 5, 0, 0]
    assert comer == "Comer aprendido." and talar == "No aprendido."
    assert any(l.startswith("Comer: condición 1 en 4 de 5") for l in lineas)
    assert not any("aviso" in l for l in lineas)  # los 3 últimos exámenes de 3.000.000 de ticks, 5 semillas


def test_las_ventanas_de_3_examenes_que_no_se_pisan_desde_el_300000(tmp_path):
    """`--ventanas` (LEC-042): 9 ventanas del 300.000 al 2.900.000; los exámenes del 0 al 200.000 y el del 3.000.000
    quedan afuera (comen 20 por 1.000 ticks: si entraran, cambiarían las cuentas y el desvío)."""
    ticks = list(range(0, 3_000_001, 100_000))

    def manzanas(s):
        # La semilla s llega al 6,0 en la ventana w si w + s es par; afuera de las ventanas, 40 por episodio
        return lambda t: {"manzanas": 40 if t < 300_000 or t == 3_000_000 else
                          (14 if ((t - 300_000) // 300_000 + s) % 2 == 0 else 0)}

    for s in range(1, 6):
        escribir(tmp_path / f"s{s}_con", ticks=ticks, por_tick=manzanas(s), costado=300,
                 giro_hacia=180 if s < 5 else 120)
        escribir(tmp_path / f"s{s}_sin", ticks=ticks, costado=300, giro_hacia=30)
    assert ae.ventanas(ae.leer_examen(str(tmp_path / "s1_con")))[0] == [300_000, 400_000, 500_000]
    lineas = []
    por_ventana, variacion = ae.leer_ventanas(range(1, 6), str(tmp_path / "s{s}_con"), str(tmp_path / "s{s}_sin"),
                                              eco=lineas.append)
    assert [v for v, _k in por_ventana] == [[t, t + 100_000, t + 200_000] for t in range(300_000, 2_700_001, 300_000)]
    # Comer 1: S2 y S4 en las ventanas pares, S1, S3 y S5 en las impares; comer 2 (giro 0,6), S1 a S4; talar, nadie
    assert [k for _v, k in por_ventana] == [[2, 4, 0, 0], [3, 4, 0, 0]] * 4 + [[2, 4, 0, 0]]
    desvio, minimo, maximo = variacion[1]["manzanas"]
    assert desvio == statistics.stdev([0.0, 7.0] * 4 + [0.0]) and (minimo, maximo) == (0.0, 7.0)
    assert variacion[1]["giro"] == (0.0, 0.6, 0.6) and variacion[5]["giro"][1] == 0.4
    assert not any("aviso" in l for l in lineas)
