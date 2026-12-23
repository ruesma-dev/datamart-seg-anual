# tests/test_f080_prueba_de_verdad.py
"""F-080 · R21 y R22: la prueba de verdad de la exclusión de tests del arnés.

Un repositorio git de juguete con manifiesto y su suite REAL —pytest y git de
verdad— y la MISMA campaña con y sin exclusión (`--con-tests-del-arnes`), mismo
alcance y misma semilla, en serie y con dos workers: el veredicto de cada
mutante tiene que coincidir. Los casos, uno por función de `pkg/mod.py`:

1. `propia`: la mata un test propio, que no está en el manifiesto.
2. `homonimo`: SOLO la mata `test_f902_homonimo.py`, un test propio con el
   nombre de uno del arnés (está en el manifiesto con otro contenido, el caso
   de F-077). Lo hace por subproceso: la guarda de `import` no lo vería, así
   que lo que lo mantiene dentro es el contenido.
3. `solo_manifiesto`: SOLO la mata `test_f903_importa.py`, que está en el
   manifiesto con su contenido exacto pero importa `pkg` (R7 d).
4. `nadie`: no la mata nadie, superviviente en todas.

Y los dos tests del arnés que SÍ se excluyen (`test_f900_arnes.py` y
`test_f901_subproceso.py`, que lanza un subproceso) apuntan en disco cada vez
que se importan: con exclusión, cero recogidas en toda la campaña (R22); con un
mutante en `harness/` del juguete, la exclusión se apaga y se recogen.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from harness.alcance import Alcance
from harness.manifiesto import (
    MOTIVO_APAGADA,
    MOTIVO_TOCA_EL_ARNES,
    NO_EXCLUIDO_CONTENIDO,
    NO_EXCLUIDO_IMPORTA,
    RUTA_MANIFIESTO,
    Exclusion,
    calcular_exclusion,
    hash_normalizado,
)
from harness.mutacion import (
    BASE_ROTA,
    INDETERMINADO,
    MUERTO,
    SUPERVIVIENTE,
    TIMEOUT,
    EjecutorPytest,
    InformeMutacion,
    clave_de_orden,
    ejecutar_campania,
)
from harness.mutacion_paralela import ejecutar_campania_paralela
from harness.tiempos import escalar_timeout

#: Suelo por mutante; el efectivo se deriva de la línea base de juguete.
TIMEOUT_S = escalar_timeout(240)
SEMILLA = 80
VARIABLE_CONTADOR = "F080_CONTADOR_RECOGIDAS"

MOD = """\
def propia(x):
    return x + 1  # alcance


def homonimo(x):
    return x * 2  # alcance


def solo_manifiesto(x):
    return x - 3  # alcance


def nadie(x):
    return x // 4  # alcance
"""

UTIL = """\
def doble(x):
    return x * 2  # alcance
"""

CONTADOR = """\
import os
from pathlib import Path

_DIRECTORIO = os.environ.get("{variable}")
if _DIRECTORIO:
    with open(Path(_DIRECTORIO) / "{nombre}.txt", "a", encoding="utf-8") as _f:
        _f.write("recogido\\n")
"""

TESTS = {
    "tests/test_propio.py": (
        "from pkg import mod\n\n\ndef test_propia():\n    assert mod.propia(1) == 2\n"
    ),
    "tests/test_f900_arnes.py": CONTADOR.format(variable=VARIABLE_CONTADOR, nombre="f900")
    + "\n\ndef test_suma():\n    assert sum([1, 2]) == 3\n",
    "tests/test_f901_subproceso.py": CONTADOR.format(variable=VARIABLE_CONTADOR, nombre="f901")
    + (
        "import subprocess\nimport sys\n\n\ndef test_subproceso():\n"
        "    salida = subprocess.run([sys.executable, '-c', 'print(7)'], check=True,\n"
        "                            capture_output=True, text=True).stdout\n"
        "    assert salida.strip() == '7'\n"
    ),
    "tests/test_f902_homonimo.py": (
        "import subprocess\nimport sys\nfrom pathlib import Path\n\n"
        "RAIZ = Path(__file__).resolve().parents[1]\n\n\ndef test_homonimo_propio():\n"
        "    subprocess.run([sys.executable, '-c',\n"
        "                    'from pkg import mod; assert mod.homonimo(3) == 6'],\n"
        "                   cwd=RAIZ, check=True)\n"
    ),
    "tests/test_f903_importa.py": (
        "from pkg import mod\n\n\ndef test_solo_el_manifiesto():\n"
        "    assert mod.solo_manifiesto(5) == 2\n"
    ),
}

#: Lo que el instalador puso: el homónimo con OTRO contenido (el del arnés).
CONTENIDO_DEL_ARNES = {"tests/test_f902_homonimo.py": "def test_del_arnes():\n    pass\n"}

LINEAS = {n for n, linea in enumerate(MOD.splitlines(), start=1) if "# alcance" in linea}
LINEA_NADIE = next(n for n, linea in enumerate(MOD.splitlines(), 1) if "x // 4" in linea)


def _git(raiz: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(raiz), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def _repositorio(destino: Path) -> Path:
    for ruta, texto in {"pkg/__init__.py": "", "pkg/mod.py": MOD, "harness/__init__.py": "",
                        "harness/util.py": UTIL, **TESTS}.items():
        (destino / ruta).parent.mkdir(parents=True, exist_ok=True)
        (destino / ruta).write_text(texto, encoding="utf-8", newline="")
    ficheros = {
        ruta: {"categoria": "arnes_puro", "sha256": hash_normalizado(
            CONTENIDO_DEL_ARNES.get(ruta, TESTS[ruta]).encode("utf-8"))}
        for ruta in TESTS if ruta != "tests/test_propio.py"
    }
    (destino / RUTA_MANIFIESTO).write_text(json.dumps(
        {"version_manifiesto": 1, "version_arnes": "1.11.0", "ficheros": ficheros}
    ), encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "dev", str(destino)], check=True,
                   capture_output=True)
    _git(destino, "config", "user.email", "arnes@ruesma.es")
    _git(destino, "config", "user.name", "Arnes")
    _git(destino, "add", "-A")
    _git(destino, "commit", "-q", "-m", "inicial")
    return destino


def _alcance(con_harness: bool = False) -> Alcance:
    lineas: dict[str, set[int]] = {"pkg/mod.py": set(LINEAS)}
    if con_harness:
        lineas["harness/util.py"] = {2}
    return Alcance(feature="F-080", origen="rama", ref_diff=("dev", "x"), lineas=lineas)


def _veredictos(informe: InformeMutacion) -> dict[tuple, str]:
    otros: dict[tuple, str] = {}
    for veredicto, lista in ((SUPERVIVIENTE, informe.supervivientes),
                             (TIMEOUT, informe.timeouts),
                             (INDETERMINADO, informe.indeterminados),
                             (BASE_ROTA, informe.base_rota)):
        otros.update({clave_de_orden(m): veredicto for m in lista})
    return {
        clave_de_orden(m): otros.get(clave_de_orden(m), MUERTO)
        for m in informe.mutantes_evaluados
    }


@contextmanager
def _contando(directorio: Path) -> Iterator[Path]:
    """Las suites que se lancen dentro apuntan sus recogidas en `directorio`."""
    directorio.mkdir(parents=True)
    previo = os.environ.get(VARIABLE_CONTADOR)
    os.environ[VARIABLE_CONTADOR] = str(directorio)
    try:
        yield directorio
    finally:
        if previo is None:
            os.environ.pop(VARIABLE_CONTADOR, None)
        else:
            os.environ[VARIABLE_CONTADOR] = previo


def _recogidas(directorio: Path) -> int:
    return sum(len(f.read_text(encoding="utf-8").splitlines()) for f in directorio.glob("*.txt"))


def _serie(raiz: Path, exclusion: Exclusion, alcance: Alcance,
           seleccion: bool = False) -> InformeMutacion:
    return ejecutar_campania(
        alcance,
        EjecutorPytest(raiz=str(raiz), ruta="tests", excluidos=exclusion.excluidos),
        timeout_s=TIMEOUT_S, raiz=str(raiz), semilla=SEMILLA, seleccion=seleccion,
    )


def _paralela(raiz: Path, exclusion: Exclusion) -> InformeMutacion:
    return ejecutar_campania_paralela(
        _alcance(), [], timeout_s=TIMEOUT_S, raiz=str(raiz), workers=2, semilla=SEMILLA,
        excluidos=exclusion.excluidos,
    )


@pytest.fixture(scope="module")
def campanias(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    base = tmp_path_factory.mktemp("f080_verdad")
    raiz = _repositorio(base / "repo")
    mutados = _alcance().ficheros()
    con = calcular_exclusion(raiz, mutados, apagada=False)
    sin = calcular_exclusion(raiz, mutados, apagada=True)
    resultado: dict[str, object] = {"raiz": raiz, "exclusion_con": con, "exclusion_sin": sin}
    for nombre, funcion in (
        ("serie_sin", lambda: _serie(raiz, sin, _alcance())),
        ("serie_con", lambda: _serie(raiz, con, _alcance())),
        ("paralela_sin", lambda: _paralela(raiz, sin)),
        ("paralela_con", lambda: _paralela(raiz, con)),
    ):
        with _contando(base / f"contador_{nombre}") as directorio:
            resultado[nombre] = funcion()
            resultado[f"recogidas_{nombre}"] = _recogidas(directorio)
    con_harness = calcular_exclusion(raiz, _alcance(True).ficheros(), apagada=False)
    resultado["exclusion_harness"] = con_harness
    with _contando(base / "contador_harness") as directorio:
        resultado["serie_harness"] = _serie(raiz, con_harness, _alcance(True))
        resultado["recogidas_serie_harness"] = _recogidas(directorio)
    return resultado


def test_f080_r21_el_juguete_tiene_los_casos(campanias) -> None:
    con: Exclusion = campanias["exclusion_con"]  # type: ignore[assignment]

    assert con.excluidos == ("tests/test_f900_arnes.py", "tests/test_f901_subproceso.py")
    assert con.no_excluidos == {
        "tests/test_f902_homonimo.py": NO_EXCLUIDO_CONTENIDO,
        "tests/test_f903_importa.py": NO_EXCLUIDO_IMPORTA.format(modulo="pkg"),
    }
    assert campanias["exclusion_sin"].motivo == MOTIVO_APAGADA  # type: ignore[union-attr]
    sin: InformeMutacion = campanias["serie_sin"]  # type: ignore[assignment]
    assert sin.evaluados >= 4
    assert not sin.indeterminados and not sin.base_rota and not sin.timeouts
    vistos = _veredictos(sin)
    assert {v for k, v in vistos.items() if k[1] == LINEA_NADIE} == {SUPERVIVIENTE}
    assert {v for k, v in vistos.items() if k[1] != LINEA_NADIE} == {MUERTO}, (
        "propia, homonimo y solo_manifiesto los mata alguien"
    )


def test_f080_r21_con_y_sin_exclusion_mismo_veredicto_en_serie(campanias) -> None:
    sin, con = campanias["serie_sin"], campanias["serie_con"]

    assert [clave_de_orden(m) for m in con.mutantes_evaluados] == [  # type: ignore[union-attr]
        clave_de_orden(m) for m in sin.mutantes_evaluados  # type: ignore[union-attr]
    ], "mismo alcance y misma semilla, mismos mutantes"
    assert _veredictos(con) == _veredictos(sin)  # type: ignore[arg-type]


def test_f080_r21_con_y_sin_exclusion_mismo_veredicto_con_dos_workers(campanias) -> None:
    referencia = _veredictos(campanias["serie_sin"])  # type: ignore[arg-type]

    for nombre in ("paralela_sin", "paralela_con"):
        paralela: InformeMutacion = campanias[nombre]  # type: ignore[assignment]
        assert paralela.workers == 2
        assert _veredictos(paralela) == referencia, nombre


def test_f080_r22_los_excluidos_no_se_recogen_nunca(campanias) -> None:
    assert campanias["recogidas_serie_con"] == 0
    assert campanias["recogidas_paralela_con"] == 0


def test_f080_r22_sin_exclusion_si_se_recogen(campanias) -> None:
    """El contador muerde: sin exclusión, cada suite entera los recoge."""
    assert campanias["recogidas_serie_sin"] > 0
    assert campanias["recogidas_paralela_sin"] > 0


def test_f080_r22_con_un_mutante_en_harness_se_recogen(campanias) -> None:
    exclusion: Exclusion = campanias["exclusion_harness"]  # type: ignore[assignment]

    assert exclusion.excluidos == ()
    assert exclusion.motivo == MOTIVO_TOCA_EL_ARNES.format(fichero="harness/util.py")
    assert campanias["recogidas_serie_harness"] > 0


def test_f080_r21_el_arbol_queda_como_estaba(campanias) -> None:
    raiz: Path = campanias["raiz"]  # type: ignore[assignment]

    assert (raiz / "pkg" / "mod.py").read_text(encoding="utf-8") == MOD
    assert _git(raiz, "status", "--porcelain") == ""
