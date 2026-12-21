# tests/test_f081_evidencia.py
"""F-081 · R19, R20 (D6 a): evidencia de los no muertos y fichero alterado.

Justo antes y justo después de cada juicio con un mutante aplicado, la campaña
mira el hash del fichero en disco: si no es el del texto mutado, ese juicio no
habla del mutante y sale INDETERMINADO con código `fichero alterado`, nunca
superviviente ni muerto (hipótesis del encargo de falsos supervivientes). Cada
no muerto deja en el estado su evidencia para poder cruzarla después.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from harness import mutacion
from harness.alcance import Alcance
from harness.mutacion import (
    INDETERMINADO,
    MUERTO,
    PYTEST_OK,
    SUPERVIVIENTE,
    InformeMutacion,
    ResultadoSuite,
    _leer,
    aplicar_mutante,
    clave_de_orden,
    ejecutar_campania,
    escribir_estado,
)
from harness.mutacion_paralela import ejecutar_campania_paralela

FICHERO = "pkg/mod.py"
FUENTE = "a = x + y\nb = x - y\nc = x * y\n"
COLA = "".join(f"linea {n}\n" for n in range(1, 101)) + "3 passed in 0.1s\n"


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


class _Juez:
    """Línea 1 muere; la 2 vive; con la 3, alguien reescribe el fichero."""

    def __init__(self, raiz: str) -> None:
        self.raiz = raiz
        self.ultimo_juicio: ResultadoSuite | None = None
        self.bases = 0

    def identidad(self) -> tuple[str, ...]:
        return (str(Path(self.raiz).resolve()), "juez")

    def _mutada(self) -> int | None:
        actual = _leer(Path(self.raiz) / FICHERO).split("\n")
        return next((n for n, (a, b) in enumerate(zip(FUENTE.split("\n"), actual), 1)
                     if a != b), None)

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        self.bases += 1
        return ResultadoSuite(codigo=PYTEST_OK)

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        linea = self._mutada()
        if linea == 1:
            self.ultimo_juicio = ResultadoSuite(1, "FAILED t::uno\n")
            return (MUERTO, "1")
        if linea == 3:
            # Otro proceso (o un `git checkout`) deja el original en disco.
            (Path(self.raiz) / FICHERO).write_text(FUENTE, encoding="utf-8", newline="")
        self.ultimo_juicio = ResultadoSuite(0, COLA)
        return (SUPERVIVIENTE, "0")


def _alcance() -> Alcance:
    return Alcance(feature="F-981", origen="rama", ref_diff=("dev", "x"),
                   lineas={FICHERO: {1, 2, 3}})


@pytest.fixture
def raiz(tmp_path: Path) -> Path:
    (tmp_path / "pkg").mkdir()
    (tmp_path / FICHERO).write_text(FUENTE, encoding="utf-8", newline="")
    return tmp_path


def _por_linea(informe: InformeMutacion) -> dict[int, tuple]:
    return {m.linea: clave_de_orden(m) for m in informe.mutantes_evaluados}


def test_f081_r19_un_fichero_alterado_durante_el_juicio_es_indeterminado(raiz: Path) -> None:
    juez = _Juez(str(raiz))

    informe = ejecutar_campania(_alcance(), juez, raiz=str(raiz), comprobar_arbol=False)

    claves = _por_linea(informe)
    assert [m.linea for m in informe.indeterminados] == [3]
    assert [m.linea for m in informe.supervivientes] == [2]
    assert informe.codigos[claves[3]] == mutacion.CODIGO_FICHERO_ALTERADO == "fichero alterado"
    assert juez.bases == 2, "apertura y cierre: el alterado no pide otra línea base"
    evidencia = informe.evidencias[claves[3]]
    mutante = next(m for m in informe.mutantes_evaluados if m.linea == 3)
    assert evidencia["hash_mutado"] == _sha(aplicar_mutante(FUENTE, mutante))
    assert evidencia["hash_antes"] == evidencia["hash_mutado"]
    assert evidencia["hash_despues"] == _sha(FUENTE)
    assert _leer(raiz / FICHERO) == FUENTE


def test_f081_r20_cada_no_muerto_deja_su_evidencia(raiz: Path) -> None:
    informe = ejecutar_campania(_alcance(), _Juez(str(raiz)), raiz=str(raiz),
                                comprobar_arbol=False)

    claves = _por_linea(informe)
    assert claves[1] not in informe.evidencias, "los muertos no llevan evidencia"
    evidencia = informe.evidencias[claves[2]]
    assert set(evidencia) == {"codigo", "segundos", "ejecutor", "worker", "hash_mutado",
                              "hash_antes", "hash_despues", "cola"}
    assert evidencia["codigo"] == "0"
    assert evidencia["worker"] == "serie"
    assert evidencia["ejecutor"] == Path(str(raiz)).as_posix()
    assert evidencia["hash_antes"] == evidencia["hash_despues"] == evidencia["hash_mutado"]
    assert evidencia["cola"] == COLA.splitlines()[-40:]
    assert isinstance(evidencia["segundos"], float)


def test_f081_r20_el_estado_lleva_la_evidencia_de_los_no_muertos(
    raiz: Path, tmp_path: Path
) -> None:
    informe = ejecutar_campania(_alcance(), _Juez(str(raiz)), raiz=str(raiz),
                                comprobar_arbol=False)
    informe.sha_head = "abc"
    ruta = tmp_path / "estado.json"

    assert escribir_estado(informe, ruta)

    estado = json.loads(ruta.read_text(encoding="utf-8"))
    por_linea = {e["linea"]: e for e in estado["evaluados"]}
    assert "evidencia" not in por_linea[1]
    assert por_linea[2]["evidencia"]["cola"][-1] == "3 passed in 0.1s"
    assert por_linea[3]["veredicto"] == INDETERMINADO
    assert por_linea[3]["evidencia"]["codigo"] == "fichero alterado"


def test_f081_r20_un_no_muerto_sin_juicio_tambien_lleva_evidencia(
    raiz: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mutacion, "compila", lambda fuente, fichero: "a = x + y" in fuente)

    informe = ejecutar_campania(_alcance(), _Juez(str(raiz)), raiz=str(raiz),
                                comprobar_arbol=False)

    evidencia = informe.evidencias[_por_linea(informe)[1]]
    assert evidencia["codigo"] == "no compila"
    assert evidencia["hash_antes"] is None and evidencia["cola"] == []


def _git(raiz: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(raiz), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def test_f081_r19_en_paralelo_tambien(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "pkg").mkdir(parents=True)
    (repo / FICHERO).write_text(FUENTE, encoding="utf-8", newline="")
    subprocess.run(["git", "init", "-q", "-b", "dev", str(repo)], check=True,
                   capture_output=True)
    _git(repo, "config", "user.email", "arnes@ruesma.es")
    _git(repo, "config", "user.name", "Arnes")
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "inicial")

    informe = ejecutar_campania_paralela(
        _alcance(), [], timeout_s=5, raiz=str(repo), workers=2,
        fabrica=lambda fichero, raiz_worker: _Juez(raiz_worker),
    )

    claves = _por_linea(informe)
    assert [m.linea for m in informe.indeterminados] == [3]
    assert [m.linea for m in informe.supervivientes] == [2]
    assert informe.codigos[claves[3]] == "fichero alterado"
    assert informe.evidencias[claves[2]]["worker"] in ("wk_0", "wk_1")
    assert set(informe.evidencias) == {claves[2], claves[3]}
