# tests/test_f069_pytest_real.py
"""F-069 · El reintento de una base roja, con `EjecutorPytest` y pytest de verdad.

Los dobles de `test_f069_base_roja.py` prueban la lógica; aquí se prueba lo que
un doble no puede: que el nodeid que pytest imprime en la línea base vuelve
INTACTO a pytest (corchetes y espacio incluidos), que el reintento lleva
`-rA --tb=long` y trae la traza larga, que corre en el mismo directorio y con el
mismo entorno que la base, y que un test frágil de verdad sale frágil. Una suite
de juguete en `tmp_path`: tres ejecuciones de pytest, unos segundos.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from harness import mutacion
from harness.alcance import Alcance
from harness.mutacion import (
    ARGUMENTOS_LINEA_BASE,
    MOMENTO_CIERRE,
    BaseRota,
    EjecutorPytest,
    ResultadoSuite,
    _leer,
    ejecutar_campania,
    escribir_traza,
    reintentar_base_roja,
    ruta_de_traza,
)

SUITE = '''\
import pathlib

import pytest

MARCA = pathlib.Path(__file__).with_name("ya_corrio.txt")


@pytest.mark.parametrize("x", ["a b", "ok"])
def test_p(x):
    assert x == "ok", "falla [1] - y"


def test_fragil():
    if not MARCA.exists():
        MARCA.write_text("1", encoding="utf-8")
        raise AssertionError("solo la primera vez")


def test_verde():
    pass
'''

PARAMETRIZADO = "tests/test_juguete.py::test_p[a b]"
FRAGIL = "tests/test_juguete.py::test_fragil"


@pytest.fixture
def suite(tmp_path: Path) -> Path:
    raiz = tmp_path / "suite"
    (raiz / "tests").mkdir(parents=True)
    (raiz / "tests" / "test_juguete.py").write_text(SUITE, encoding="utf-8")
    return raiz


# --- Lectura de la salida corta: los nodeids salen intactos -----------------


@pytest.mark.parametrize(
    ("linea", "esperado"),
    [
        ("FAILED t.py::test_a[x y] - AssertionError: falla [1] - y", "t.py::test_a[x y]"),
        ("FAILED t.py::test_a[x y]\r", "t.py::test_a[x y]"),
        ("FAILED t.py::test_a[x y]", "t.py::test_a[x y]"),
        ("ERROR t.py::test_b - fixture 'fx' not found", "t.py::test_b"),
        ("ERROR tests/test_x.py", "tests/test_x.py"),
        ("FAILED t.py::Clase::test_c[1-2] - assert 1 == 2", "t.py::Clase::test_c[1-2]"),
        ("FAILED t.py::test_d[\\xf1]", "t.py::test_d[\\xf1]"),
    ],
    ids=["espacio y mensaje con corchetes", "CRLF", "sin mensaje", "ERROR con mensaje",
         "ERROR de recogida", "clase y guion", "escapado"],
)
def test_f069_r6_los_nodeids_parametrizados_se_leen_enteros(linea: str, esperado: str) -> None:
    assert ResultadoSuite(codigo=1, salida=f"..F\n{linea}\n").fallidos() == [esperado]


# --- La orden del reintento -------------------------------------------------


def test_f069_r1_el_reintento_cambia_solo_el_informe_corto_por_el_largo() -> None:
    assert EjecutorPytest().argumentos_de_traza() == ("-p", "no:cacheprovider", "-rA", "--tb=long")
    propio = EjecutorPytest(argumentos=["-x", "-q", "--tb", "short", "-ra", "-k", "rapido",
                                        "--quiet", "--tb=line", "-p", "no:cacheprovider"])

    assert propio.argumentos_de_traza() == (
        "-k", "rapido", "-p", "no:cacheprovider", "-rA", "--tb=long"
    )
    assert "--tb=no" in ARGUMENTOS_LINEA_BASE, "la base sigue corta: solo cambia el reintento"


def test_f069_r1_mismo_directorio_mismo_entorno_y_mismo_reloj(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llamadas: list[dict] = []

    def _run(orden: list[str], **kwargs: object) -> subprocess.CompletedProcess:
        llamadas.append({"orden": orden, **kwargs})
        return subprocess.CompletedProcess(orden, 1, b"", b"")

    monkeypatch.setattr(mutacion.subprocess, "run", _run)
    ejecutor = EjecutorPytest(raiz=str(tmp_path), ruta="tests", excluidos=("tests/test_arnes.py",))

    ejecutor.linea_base(40)
    resultado = ejecutor.reejecutar_caidos((PARAMETRIZADO, FRAGIL), 40)

    base, reintento = llamadas
    assert reintento["cwd"] == base["cwd"] == str(tmp_path)
    assert reintento["env"] == base["env"], "el mismo entorno, prefijo de bytecode incluido"
    assert reintento["timeout"] == base["timeout"] == 40
    assert reintento["orden"][-2:] == [PARAMETRIZADO, FRAGIL], "un argumento por nodeid"
    assert "tests" not in reintento["orden"] and not any(
        a.startswith("--ignore") for a in reintento["orden"]
    ), "los nodeids ya acotan: ni la ruta ni las exclusiones"
    assert resultado.orden == tuple(reintento["orden"])


# --- Con pytest de verdad -----------------------------------------------------


def test_f069_r6_base_real_con_parametrizado_y_fragil(suite: Path, tmp_path: Path) -> None:
    ejecutor = EjecutorPytest(raiz=str(suite), ruta="tests")

    base = ejecutor.linea_base(120)
    assert base.codigo == 1
    assert base.fallidos() == [PARAMETRIZADO, FRAGIL]

    traza = reintentar_base_roja(MOMENTO_CIERRE, "suite", ejecutor, base, 120)

    assert traza.reintento is not None and not traza.fragil, "test_p[a b] vuelve a caer"
    assert PARAMETRIZADO in traza.reintento.orden, "el nodeid llegó entero a pytest"
    assert "--tb=long" in traza.reintento.orden and "-rA" in traza.reintento.orden
    salida = traza.reintento.salida
    assert f"PASSED {FRAGIL}" in salida, "-rA: el frágil pasa y se dice"
    assert f"FAILED {PARAMETRIZADO}" in salida
    assert 'assert x == "ok", "falla [1] - y"' in salida, "--tb=long: la línea del fallo"
    assert "AssertionError: falla [1] - y" in salida
    assert "test_verde" not in salida, "solo los caídos"

    destino = tmp_path / "mutacion_F-999.md"
    escribir_traza("F-999", [traza], ruta_de_traza(destino), destino)
    texto = ruta_de_traza(destino).read_text(encoding="utf-8")
    assert "AssertionError: falla [1] - y" in texto
    assert "'tests/test_juguete.py::test_p[a b]'" in texto, "orden copiable, con comillas"


def test_f069_r6_un_fragil_de_verdad_sale_fragil(suite: Path) -> None:
    (suite / "tests" / "test_juguete.py").write_text(
        SUITE.replace('["a b", "ok"]', '["ok"]'), encoding="utf-8"
    )
    ejecutor = EjecutorPytest(raiz=str(suite), ruta="tests")

    base = ejecutor.linea_base(120)
    traza = reintentar_base_roja(MOMENTO_CIERRE, "suite", ejecutor, base, 120)

    assert base.fallidos() == [FRAGIL]
    assert traza.fragil is True


# --- Adenda a D2 · Un fallo que depende del orden NO es frágil -----------------
#
# El juguete de la review de la pasada 1: `test_0_ensucia` deja una variable de
# entorno puesta, `test_1_victima` cae si existe, y `test_2_app` mata los
# mutantes de `doble`. Dentro de la suite la víctima cae SIEMPRE; suelta, pasa.
# Hasta la adenda, el reintento aislado la daba por frágil, la campaña seguía y
# `-x` mataba con ella a todos los mutantes: 0 supervivientes en una campaña
# válida, con `sin_test` (línea 7) sin ningún test. Ahora la base entera se
# reejecuta para confirmarlo, vuelve a caer y la campaña no vale.

APP_ORDEN = "# app.py\ndef doble(x):\n    return x * 2\n\n\ndef sin_test(x):\n    return x + 1\n"

TESTS_ORDEN = '''\
import os

from app import doble


def test_0_ensucia():
    os.environ["F069_ESTADO_SUCIO"] = "1"


def test_1_victima():
    assert "F069_ESTADO_SUCIO" not in os.environ, "estado sucio de otro test"


def test_2_app():
    assert doble(2) == 4
'''

VICTIMA = "tests/test_orden.py::test_1_victima"


@pytest.fixture
def juguete_de_orden(tmp_path: Path) -> Path:
    raiz = tmp_path / "orden"
    (raiz / "tests").mkdir(parents=True)
    (raiz / "app.py").write_text(APP_ORDEN, encoding="utf-8", newline="")
    (raiz / "tests" / "test_orden.py").write_text(TESTS_ORDEN, encoding="utf-8", newline="")
    subprocess.run(["git", "init", "-q", "-b", "dev", str(raiz)], check=True)
    for clave, valor in (("user.email", "arnes@ruesma.es"), ("user.name", "Arnes")):
        subprocess.run(["git", "-C", str(raiz), "config", clave, valor], check=True)
    subprocess.run(["git", "-C", str(raiz), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(raiz), "commit", "-q", "-m", "juguete"], check=True)
    return raiz


def _alcance_de_orden() -> Alcance:
    return Alcance(
        feature="F-999", origen="rama", ref_diff=("dev", "feature/F-999-orden"),
        lineas={"app.py": {3, 7}},
    )


def test_f069_r3b_un_fallo_que_depende_del_orden_no_es_fragil(juguete_de_orden: Path) -> None:
    ejecutor = EjecutorPytest(raiz=str(juguete_de_orden), ruta="tests")

    try:
        informe = ejecutar_campania(
            _alcance_de_orden(), ejecutor, raiz=str(juguete_de_orden), timeout_base_s=120
        )
    except BaseRota as error:
        traza = error.trazas[0]
    else:
        pytest.fail(
            f"campaña válida con un fallo dependiente del orden: fiable={informe.fiable}, "
            f"muertos={informe.muertos}, supervivientes={len(informe.supervivientes)}, "
            f"frágiles={[t.caidos for t in informe.fragiles]}"
        )

    assert traza.caidos == [VICTIMA]
    assert traza.reintento is not None and traza.reintento.verde, "suelta, la víctima pasa"
    assert traza.confirmacion is not None, "y la base entera se reejecuta para confirmarlo"
    assert traza.confirmacion.orden == traza.base.orden, "con la misma orden"
    assert traza.confirmacion.fallidos() == [VICTIMA], "y la víctima vuelve a caer"
    assert traza.fragil is False
    assert _leer(juguete_de_orden / "app.py") == APP_ORDEN, "sin tocar un fichero"


def test_f069_r2b_el_fallo_de_orden_sale_con_3_y_la_traza_trae_la_confirmacion(
    juguete_de_orden: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    destino = tmp_path / "progress" / "mutacion_F-999.md"
    monkeypatch.setattr(
        "harness.mutacion.alcance_de_feature", lambda *_a, **_k: _alcance_de_orden()
    )

    codigo = mutacion.main(
        [
            "--feature", "F-999", "--raiz", str(juguete_de_orden), "--workers", "1",
            "--sin-seleccion", "--timeout", "60", "--salida", str(destino),
        ],
        ejecutor=EjecutorPytest(raiz=str(juguete_de_orden), ruta="tests"),
    )

    assert codigo == 3, "la apertura no vale: salida 3, sin informe"
    assert not destino.exists()
    texto = ruta_de_traza(destino).read_text(encoding="utf-8")
    assert ruta_de_traza(destino).as_posix() in capsys.readouterr().err
    assert "Confirmación con la base entera" in texto
    assert f"PASSED {VICTIMA}" in texto, "el reintento suelto, con -rA"
    assert f"FAILED {VICTIMA}" in texto, "la confirmación, con la víctima otra vez caída"


def test_f069_o5_un_r_con_el_valor_separado_se_quita_entero() -> None:
    propio = EjecutorPytest(argumentos=["-r", "fE", "-k", "rapido", "--tb", "no"])

    assert propio.argumentos_de_traza() == ("-k", "rapido", "-rA", "--tb=long")
