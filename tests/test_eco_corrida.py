"""La corrida del núcleo nuevo: los CSV, las fotos, la reproducibilidad y el comando ("El código" y el chequeo g,
spec ECOSISTEMA_SOLO; QA ECO-05)."""
import csv
import os

import numpy as np
import pytest

import ecosistema
from src.eco.corrida import COLUMNAS_CORRIDA, banco, correr, ruta_por_defecto
from src.eco.examen import COLUMNAS_EXAMEN
from src.eco.parametros import ParametrosEco

# Una corrida corta con filas cada 500 ticks y fotos numeradas cada 1.000, y un examen chico (4 cerebros, 100 ticks)
P_CORTA = ParametrosEco()._replace(examen_cada=500, foto_cada=1000, examen_cerebros=4, examen_ticks=100)


def _correr(carpeta, semilla=1, ticks=2000, **kw):
    return correr(semilla, ticks=ticks, salida=str(carpeta), p=P_CORTA, eco=lambda _texto: None, **kw)


def _filas(ruta):
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.reader(archivo))


def test_las_columnas_son_las_del_spec():
    assert COLUMNAS_CORRIDA == [
        "semilla", "aprendiz", "herencia", "tick", "vivos", "nacimientos", "inmigrantes", "muertes_hambre",
        "muertes_vejez", "energia_prom", "edad_prom", "manzanas_mapa", "arboles_en_pie", "arboles_cortados",
        "con_hacha", "golpes", "golpes_en_arbol", "examen_cerebros", "examen_manzanas", "examen_giro",
        "examen_costado", "examen_hacha", "examen_arboles", "examen_precision", "examen_golpes_hacha",
        "examen_balance",
    ]
    assert COLUMNAS_EXAMEN == [
        "semilla", "aprendiz", "herencia", "tick", "cerebro", "mapa", "manzanas", "costado", "giro_hacia",
        "tick_hacha", "golpes", "golpes_hacha", "golpes_hacha_arbol", "arboles", "balance", "energia_final",
        "ticks_vivo",
    ]


def test_la_misma_semilla_da_los_mismos_csv_byte_a_byte(tmp_path):
    """ECO-05 y el chequeo g, con el examen."""
    a = _correr(tmp_path / "a", ticks=4000)
    b = _correr(tmp_path / "b", ticks=4000)
    for nombre in ("corrida.csv", "examen.csv"):
        with open(os.path.join(a, nombre), "rb") as fa, open(os.path.join(b, nombre), "rb") as fb:
            assert fa.read() == fb.read()
    assert len(_filas(os.path.join(a, "examen.csv"))) == 1 + 9 * 4 * 4  # 9 exámenes de 4 cerebros × 4 mapas
    # La corrida pasó por muertes e inmigrantes: lo repetido no es trivial
    filas = _filas(os.path.join(a, "corrida.csv"))
    columnas = filas[0]
    total = {c: sum(int(f[columnas.index(c)]) for f in filas[1:]) for c in ("inmigrantes", "muertes_hambre")}
    assert total["inmigrantes"] > 0 and total["muertes_hambre"] > 0


def test_otra_semilla_da_otra_corrida(tmp_path):
    a = _filas(os.path.join(_correr(tmp_path / "a", semilla=1, ticks=500), "corrida.csv"))
    b = _filas(os.path.join(_correr(tmp_path / "b", semilla=2, ticks=500), "corrida.csv"))
    assert a[2][4:] != b[2][4:]


def test_sin_examen_las_columnas_de_la_corrida_son_iguales(tmp_path):
    con = _filas(os.path.join(_correr(tmp_path / "con"), "corrida.csv"))
    sin = _filas(os.path.join(_correr(tmp_path / "sin", examen=False), "corrida.csv"))
    n = COLUMNAS_CORRIDA.index("examen_cerebros")
    assert [f[:n] for f in con] == [f[:n] for f in sin]


def test_las_filas_van_en_el_tick_0_cada_tanto_y_en_el_ultimo(tmp_path):
    filas = _filas(os.path.join(_correr(tmp_path / "c", ticks=1200), "corrida.csv"))
    assert [f[3] for f in filas[1:]] == ["0", "500", "1000", "1200"]
    primera = dict(zip(filas[0], filas[1]))
    assert primera["vivos"] == "100" and primera["manzanas_mapa"] == "150" and primera["arboles_en_pie"] == "40"
    assert primera["aprendiz"] == "evolucion" and primera["herencia"] == "1"
    assert primera["examen_cerebros"] == "4" and primera["examen_manzanas"] != ""


def test_sin_examen_sus_columnas_quedan_vacias(tmp_path):
    filas = _filas(os.path.join(_correr(tmp_path / "c", ticks=500, examen=False), "corrida.csv"))
    n = COLUMNAS_CORRIDA.index("examen_cerebros")
    assert all(v == "" for f in filas[1:] for v in f[n:])
    assert len(_filas(os.path.join(tmp_path / "c", "examen.csv"))) == 1


def test_las_cuentas_son_desde_la_fila_anterior_y_cierran_con_los_vivos(tmp_path):
    filas = _filas(os.path.join(_correr(tmp_path / "c"), "corrida.csv"))
    col = {c: i for i, c in enumerate(filas[0])}
    for anterior, fila in zip(filas[1:], filas[2:]):
        entran = int(fila[col["nacimientos"]]) + int(fila[col["inmigrantes"]])
        salen = int(fila[col["muertes_hambre"]]) + int(fila[col["muertes_vejez"]])
        assert int(anterior[col["vivos"]]) + entran - salen == int(fila[col["vivos"]])


def test_las_fotos_tienen_el_mundo_y_los_cerebros_de_los_vivos(tmp_path):
    carpeta = _correr(tmp_path / "c", ticks=1500)
    nombres = sorted(n for n in os.listdir(carpeta) if n.endswith(".npz"))
    assert nombres == ["foto_0.npz", "foto_1000.npz", "foto_ultima.npz"]
    assert not [n for n in os.listdir(carpeta) if n.endswith(".tmp")]
    with np.load(os.path.join(carpeta, "foto_ultima.npz")) as foto:
        assert int(foto["tick"]) == 1500
        n = len(foto["vivos"])
        assert foto["pesos"].shape == (n, P_CORTA.n_parametros)
        assert foto["x"].shape == (n,) and foto["arbol_golpes"].shape == (40,)
        assert len(foto["manzana_x"]) == len(foto["manzana_y"])
        assert str(foto["aprendiz"]) == "evolucion"
    filas = _filas(os.path.join(carpeta, "corrida.csv"))
    assert int(filas[-1][4]) == n


def test_la_linea_base_lleva_su_columna_y_su_carpeta(tmp_path):
    filas = _filas(os.path.join(_correr(tmp_path / "c", ticks=10, herencia=False), "corrida.csv"))
    assert filas[1][2] == "0"
    assert ruta_por_defecto(3, "evolucion", False) == os.path.join("results", "eco_s3_evolucion_sin_herencia")
    assert ruta_por_defecto(3, "evolucion", True) == os.path.join("results", "eco_s3_evolucion")


def test_el_comando_corre_con_sus_flags(tmp_path):
    carpeta = tmp_path / "cli"
    assert ecosistema.main(["--semilla", "7", "--ticks", "30", "--salida", str(carpeta), "--sin-examen"]) == 0
    filas = _filas(carpeta / "corrida.csv")
    assert [f[3] for f in filas[1:]] == ["0", "30"]
    assert filas[1][0] == "7"
    assert (carpeta / "log.txt").read_text(encoding="utf-8").startswith("Ecosistema: semilla 7")


def test_el_techo_es_un_flag_que_lleva_su_carpeta(tmp_path, monkeypatch):
    """`--techo N` (decisión 29): cambia solo el techo, y la carpeta por defecto lo lleva en el nombre, así no pisa las
    corridas con el del spec. Las reglas del techo, en test_eco_mundo.py."""
    assert ruta_por_defecto(3, "ppo", True, 150) == os.path.join("results", "eco_s3_ppo_techo150")
    assert ruta_por_defecto(3, "evolucion", False, 150) == os.path.join(
        "results", "eco_s3_evolucion_sin_herencia_techo150")
    assert ruta_por_defecto(3, "ppo", True, ParametrosEco().techo) == ruta_por_defecto(3, "ppo", True)
    # Una corrida de verdad, con los arreglos de 150
    carpeta = tmp_path / "techo"
    assert ecosistema.main(["--semilla", "7", "--ticks", "30", "--salida", str(carpeta), "--sin-examen",
                            "--techo", "150"]) == 0
    assert "sin examen, techo 150 ->" in (carpeta / "log.txt").read_text(encoding="utf-8")
    # Lo que recibe la corrida, con el flag y sin él
    recibido = {}
    monkeypatch.setattr(ecosistema, "correr", lambda semilla, **kw: recibido.update(kw))
    assert ecosistema.main(["--semilla", "2", "--aprendiz", "ppo", "--techo", "150"]) == 0
    assert recibido["p"] == ParametrosEco()._replace(techo=150)
    assert recibido["salida"] == os.path.join("results", "eco_s2_ppo_techo150")
    assert ecosistema.main(["--semilla", "2", "--aprendiz", "ppo"]) == 0
    assert recibido["p"] == ParametrosEco()
    assert recibido["salida"] == os.path.join("results", "eco_s2_ppo")
    for malos in (["--techo", "99"], ["--techo", "150", "--banco"], ["--techo", "150", "--calibrar"]):
        with pytest.raises(SystemExit):
            ecosistema._argumentos(malos)


def test_el_rebrote_es_un_flag_que_suma_su_carpeta_despues_del_techo(tmp_path, monkeypatch):
    """`--rebrote N` (decisión 30): cambia solo el rebrote de la corrida, y la carpeta por defecto lo suma después del
    techo. Que el examen siga con el del spec, en test_eco_examen.py."""
    assert ruta_por_defecto(3, "ppo", True, 150, 100) == os.path.join("results", "eco_s3_ppo_techo150_rebrote100")
    assert ruta_por_defecto(3, "evolucion", False, 150, 100) == os.path.join(
        "results", "eco_s3_evolucion_sin_herencia_techo150_rebrote100")
    assert ruta_por_defecto(3, "ppo", True, None, 100) == os.path.join("results", "eco_s3_ppo_rebrote100")
    assert ruta_por_defecto(3, "ppo", True, 150, ParametrosEco().rebrote) == ruta_por_defecto(3, "ppo", True, 150)
    # Una corrida de verdad
    carpeta = tmp_path / "rebrote"
    assert ecosistema.main(["--semilla", "7", "--ticks", "30", "--salida", str(carpeta), "--sin-examen",
                            "--techo", "150", "--rebrote", "100"]) == 0
    assert "sin examen, techo 150, rebrote 100 (el examen, 300) ->" in (carpeta / "log.txt").read_text(
        encoding="utf-8")
    # Lo que recibe la corrida, con los dos flags y con uno
    recibido = {}
    monkeypatch.setattr(ecosistema, "correr", lambda semilla, **kw: recibido.update(kw))
    assert ecosistema.main(["--semilla", "2", "--aprendiz", "ppo", "--techo", "150", "--rebrote", "100"]) == 0
    assert recibido["p"] == ParametrosEco()._replace(techo=150, rebrote=100)
    assert recibido["salida"] == os.path.join("results", "eco_s2_ppo_techo150_rebrote100")
    assert ecosistema.main(["--semilla", "2", "--sin-herencia", "--rebrote", "100"]) == 0
    assert recibido["p"] == ParametrosEco()._replace(rebrote=100)
    assert recibido["salida"] == os.path.join("results", "eco_s2_evolucion_sin_herencia_rebrote100")
    for malos in (["--rebrote", "0"], ["--rebrote", "100", "--banco"], ["--rebrote", "100", "--calibrar"]):
        with pytest.raises(SystemExit):
            ecosistema._argumentos(malos)


def test_el_banco_mide_pasos_por_segundo():
    """Que corra; el número de verdad (5.000 ticks) se mide con `ecosistema.py --banco`."""
    assert banco(ParametrosEco()._replace(banco_ticks=20), eco=lambda _texto: None) > 0
