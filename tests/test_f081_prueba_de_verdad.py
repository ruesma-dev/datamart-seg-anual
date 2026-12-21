# tests/test_f081_prueba_de_verdad.py
"""F-081 · R16, R21, R22: la prueba de verdad del incremental con producción.

Un repositorio git de juguete con su suite REAL —pytest y git de verdad— y el
CLI de punta a punta. Campaña 1; después, un commit con los cinco cambios de
R21:

1. dos líneas nuevas por encima: se desplaza todo;
2. `cambia` cambia de línea mutada (y su test con ella): sin pista;
3. `test_resta` deja de comprobar nada: su muerto ya no lo está;
4. `test_doble` se renombra: su pista apunta a un test que no existe;
5. `test_mitad`, nuevo: mata al superviviente de la campaña 1.

La campaña 2 con `--incremental` y la misma sin estado tienen que dar el mismo
veredicto por mutante, en serie y con 2 workers, con algún MUERTO por su
asesino; el muerto de `resta` sale SUPERVIVIENTE y el superviviente de `mitad`,
MUERTO: nada se hereda.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from harness import mutacion
from harness.mutacion import MUERTO, SUPERVIVIENTE, lineas_comparables
from harness.tiempos import escalar_timeout

FEATURE = "F-981"
SEMILLA = 20261030

MOD_1 = """\
def suma(x, y):
    return x + y


def resta(x, y):
    return x - y


def doble(x):
    return x * 2


def mitad(x):
    return x // 2


def cambia(x):
    return x + 10
"""

TESTS_1 = """\
from pkg import mod


def test_suma():
    assert mod.suma(2, 3) == 5


def test_resta():
    assert mod.resta(5, 3) == 2


def test_doble():
    assert mod.doble(3) == 6


def test_cambia():
    assert mod.cambia(1) == 11
"""

MOD_2 = "# Juguete de F-081.\n# Dos líneas nuevas por encima.\n" + MOD_1.replace(
    "return x + 10", "return x + 20"
)

TESTS_2 = """\
from pkg import mod


def test_suma():
    assert mod.suma(2, 3) == 5


def test_resta():
    assert mod.resta(5, 3) is not None


def test_doble_renombrado():
    assert mod.doble(3) == 6


def test_cambia():
    assert mod.cambia(1) == 21


def test_mitad():
    assert mod.mitad(9) == 4
"""

RIGOR = {
    "nivel_por_defecto": "critico",
    "cobertura": {"umbral_lineas_cambiadas": 80},
    "mutacion": {"timeout_por_mutante_s": escalar_timeout(120)},
    "niveles": {"critico": {"fase_red": True, "cobertura": True, "mutacion": True,
                            "un_mutante_por_linea": True, "semilla": SEMILLA}},
}


def _git(raiz: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(raiz), "-c", "user.name=Arnes", "-c", "user.email=a@b.invalid",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


def _escribir(raiz: Path, ruta: str, texto: str) -> None:
    destino = raiz / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8", newline="")


def _commit(raiz: Path, mensaje: str) -> None:
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", mensaje)


def _lanzar(raiz: Path, monkeypatch: pytest.MonkeyPatch, *extra: str) -> int:
    monkeypatch.chdir(raiz)
    return mutacion.main(["--feature", FEATURE, "--raiz", str(raiz), "--ficheros",
                          "pkg/mod.py", *extra])


def _clon(origen: Path, destino: Path) -> Path:
    subprocess.run(["git", "clone", "-q", str(origen), str(destino)], check=True,
                   capture_output=True)
    return destino


def _estado(raiz: Path, nombre: str = f"mutacion_{FEATURE}") -> dict:
    return json.loads((raiz / "progress" / f"{nombre}.json").read_text(encoding="utf-8"))


def _veredictos(estado: dict) -> dict[tuple, str]:
    return {(e["linea"], e["operador"], e["mutado"]): e["veredicto"]
            for e in estado["evaluados"]}


def _de(estado: dict, texto: str) -> dict:
    return next(e for e in estado["evaluados"] if texto in e["original"])


@pytest.fixture(scope="module")
def campanias(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    base = tmp_path_factory.mktemp("f081_verdad")
    origen = base / "origen"
    origen.mkdir()
    _git(origen, "init", "-q", "-b", "dev")
    _escribir(origen, "pkg/__init__.py", "")
    _escribir(origen, "pkg/mod.py", MOD_1)
    _escribir(origen, "tests/test_mod.py", TESTS_1)
    _escribir(origen, "harness/rigor.json", json.dumps(RIGOR))
    _escribir(origen, ".gitignore", ".arnes_cache/\n__pycache__/\n")
    _commit(origen, "inicial")
    rutas: dict[str, Path] = {"origen": origen}
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(mutacion, "cargar_features", lambda *a, **k: [{"id": FEATURE}])
        assert _lanzar(origen, parche, "--workers", "1") == 1, "mitad sobrevive"
        rutas["sha_1"] = _git(origen, "rev-parse", "HEAD")  # type: ignore[assignment]
        _commit(origen, "campaña 1")
        _escribir(origen, "pkg/mod.py", MOD_2)
        _escribir(origen, "tests/test_mod.py", TESTS_2)
        _commit(origen, "los cinco cambios de R21")
        for nombre, extra in (
            ("inc_serie", ("--incremental", "--workers", "1")),
            ("inc_paralela", ("--incremental", "--workers", "2")),
            ("sin_serie", ("--workers", "1")),
            ("sin_paralela", ("--workers", "2")),
        ):
            clon = _clon(origen, base / nombre)
            if nombre.startswith("sin"):
                (clon / "progress" / f"mutacion_{FEATURE}.json").unlink()
                _commit(clon, "sin estado")
            rutas[nombre] = clon
            rutas[f"codigo_{nombre}"] = _lanzar(clon, parche, *extra)  # type: ignore[assignment]
    return rutas


def test_f081_r21_la_campania_1_deja_un_estado_v2_con_asesinos(campanias) -> None:
    estado = _estado(campanias["origen"])

    assert estado["version"] == 2 and estado["sorteo"] == "huella"
    assert estado["sha"] == campanias["sha_1"]
    assert _de(estado, "x + y")["asesinos"] == ["tests/test_mod.py::test_suma"]
    assert _de(estado, "x - y")["veredicto"] == MUERTO
    assert _de(estado, "x // 2")["veredicto"] == SUPERVIVIENTE


@pytest.mark.parametrize("modo", ["serie", "paralela"])
def test_f081_r21_incremental_y_sin_estado_dan_el_mismo_veredicto(campanias, modo) -> None:
    incremental = _estado(campanias[f"inc_{modo}"])
    sin_estado = _estado(campanias[f"sin_{modo}"])

    assert _veredictos(incremental) == _veredictos(sin_estado)
    assert campanias[f"codigo_inc_{modo}"] == campanias[f"codigo_sin_{modo}"]
    por_asesino = [e for e in incremental["evaluados"] if e["como"] == "asesino"]
    assert por_asesino, "ningún MUERTO por su asesino"
    assert {e["como"] for e in sin_estado["evaluados"]} == {"suite"}


@pytest.mark.parametrize("modo", ["serie", "paralela"])
def test_f081_r21_cada_cambio_hace_lo_que_debe(campanias, modo) -> None:
    estado = _estado(campanias[f"inc_{modo}"])

    assert _de(estado, "x + y")["como"] == "asesino"
    assert _de(estado, "x * 2")["veredicto"] == MUERTO
    assert _de(estado, "x * 2")["como"] == "suite", "asesino renombrado: descartado"
    assert _de(estado, "x + 20")["veredicto"] == MUERTO
    assert _de(estado, "x + 20")["como"] == "suite", "línea cambiada: sin pista"
    texto = (campanias[f"inc_{modo}"] / "progress" / f"mutacion_{FEATURE}.md").read_text(
        encoding="utf-8"
    )
    assert "| Modo | incremental con cambios de producción desde " in texto
    assert "1 asesinos descartados" in texto
    assert "1 que el asesino no mató" in texto


@pytest.mark.parametrize("modo", ["serie", "paralela"])
def test_f081_r22_nada_se_hereda(campanias, modo) -> None:
    antes = _estado(campanias["origen"])
    despues = _estado(campanias[f"inc_{modo}"])

    assert _de(antes, "x - y")["veredicto"] == MUERTO
    assert _de(despues, "x - y")["veredicto"] == SUPERVIVIENTE
    assert _de(antes, "x // 2")["veredicto"] == SUPERVIVIENTE
    assert _de(despues, "x // 2")["veredicto"] == MUERTO


def test_f081_r16_serie_y_paralela_mismas_lineas_comparables(campanias) -> None:
    def lineas(nombre: str) -> list[str]:
        ruta = campanias[nombre] / "progress" / f"mutacion_{FEATURE}.md"
        return lineas_comparables(ruta.read_text(encoding="utf-8"))

    assert lineas("inc_serie") == lineas("inc_paralela")


def test_f081_r21_los_arboles_quedan_como_estaban(campanias) -> None:
    for nombre in ("inc_serie", "inc_paralela", "sin_serie", "sin_paralela"):
        raiz = campanias[nombre]
        assert (raiz / "pkg" / "mod.py").read_text(encoding="utf-8") == MOD_2
        # `_git` recorta la salida: la ruta es el último campo de cada línea.
        assert not [linea for linea in _git(raiz, "status", "--porcelain").splitlines()
                    if not linea.split(maxsplit=1)[-1].startswith("progress/")]
