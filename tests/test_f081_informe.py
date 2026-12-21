# tests/test_f081_informe.py
"""F-081 · R16–R18: el modo nuevo en paralelo y en el informe.

En paralelo cada worker recibe las pistas y la campaña da el mismo veredicto
por mutante y las mismas `lineas_comparables` que en serie. El informe del
modo dice cuántos tenían pista y qué pasó con ellos, y cuánto ahorró la
verificación; fuera del modo, sale como en la 1.11.0. Repositorio git de
juguete y ejecutores dobles.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import ClassVar

import pytest

from harness import mutacion, mutacion_paralela
from harness.alcance import Alcance
from harness.mutacion import (
    MUERTO,
    PYTEST_OK,
    SUPERVIVIENTE,
    InformeMutacion,
    Mutante,
    ResultadoSuite,
    _leer,
    clave_de_orden,
    ejecutar_campania,
    escribir_informe,
    generar_mutantes,
    lineas_comparables,
)
from harness.mutacion_paralela import (
    ejecutar_campania_paralela,
    fusionar,
    reemplazar_timeouts,
)
from harness.rigor import ReglaMuestreo

FICHERO = "pkg/mod.py"
FUENTE = "a = x + y\nb = x - y\nc = x * y\nd = f(x) and g(y)\ne = x + 1 - y\n"
LINEAS = {1, 2, 3, 4, 5}
#: Uno por línea (la 5 da tres mutantes) y semilla fija: serie y paralelo
#: eligen el mismo.
REGLA = ReglaMuestreo(por_linea=True, fraccion=None, suelo=None, techo=None, origen="nivel")
SEMILLA = 20261030


def _huellas() -> dict[int, str]:
    elegidos = mutacion.seleccionar(generar_mutantes(FUENTE, LINEAS, FICHERO), REGLA, SEMILLA)[0]
    return {m.linea: m.huella for m in elegidos}


def _git(raiz: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(raiz), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    raiz = tmp_path / "repo"
    (raiz / "pkg").mkdir(parents=True)
    (raiz / FICHERO).write_text(FUENTE, encoding="utf-8", newline="")
    subprocess.run(["git", "init", "-q", "-b", "dev", str(raiz)], check=True,
                   capture_output=True)
    _git(raiz, "config", "user.email", "arnes@ruesma.es")
    _git(raiz, "config", "user.name", "Arnes")
    # Los worktrees salen con LF: el juez compara líneas con FUENTE.
    _git(raiz, "config", "core.autocrlf", "false")
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", "inicial")
    return raiz


def _alcance() -> Alcance:
    return Alcance(feature="F-981", origen="rama", ref_diff=("dev", "x"),
                   lineas={FICHERO: set(LINEAS)})


class _Juez:
    """Mata por asesino las líneas de `matan`; la suite mata `suite_mata`."""

    matan: ClassVar[dict[int, set[str]]] = {1: {"tests/t.py::uno"}, 3: {"tests/t.py::tres"}}
    suite_mata: ClassVar[set[int]] = {1, 3, 4}
    rojos: ClassVar[set[tuple[str, ...]]] = {("tests/t.py::cinco",)}

    def __init__(self, raiz: str, vistos: list | None = None) -> None:
        self.raiz = raiz
        self.ejecutable = "py"
        self.ruta = "tests"
        self.vistos = vistos if vistos is not None else []
        self.ultimo_juicio: ResultadoSuite | None = None

    def identidad(self) -> tuple[str, ...]:
        return (str(Path(self.raiz).resolve()), "juez")

    def _mutada(self) -> int | None:
        actual = _leer(Path(self.raiz) / FICHERO).split("\n")
        return next((n for n, (a, b) in enumerate(zip(FUENTE.split("\n"), actual), 1)
                     if a != b), None)

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return ResultadoSuite(codigo=PYTEST_OK)

    def subconjunto_verde(self, ids: tuple[str, ...], timeout_s: int) -> bool:
        return ids not in self.rojos

    def juzgar_subconjunto(self, ids: tuple[str, ...], timeout_s: int) -> tuple[str, str]:
        linea = self._mutada()
        self.vistos.append((Path(self.raiz).name, linea))
        if set(ids) & self.matan.get(linea, set()):
            self.ultimo_juicio = ResultadoSuite(1, f"FAILED {ids[0]}\n")
            return (MUERTO, "1")
        return (SUPERVIVIENTE, "0")

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        linea = self._mutada()
        if linea in self.suite_mata:
            self.ultimo_juicio = ResultadoSuite(1, f"FAILED t::suite_{linea}\n")
            return (MUERTO, "1")
        self.ultimo_juicio = ResultadoSuite(0, "9 passed\n")
        return (SUPERVIVIENTE, "0")


def _pistas() -> dict[str, tuple[str, ...]]:
    h = _huellas()
    # 1 y 3 mueren por su asesino; 4 trae un asesino que no mata; 5 uno rojo.
    # Bajo `tests`: la ruta que declara el doble (R15, pasada 2: lo de fuera se descarta).
    return {h[1]: ("tests/t.py::uno",), h[3]: ("tests/t.py::tres",),
            h[4]: ("tests/t.py::cuatro",), h[5]: ("tests/t.py::cinco",)}


def _veredictos(informe: InformeMutacion) -> dict[int, str]:
    vivos = {clave_de_orden(m) for m in informe.supervivientes}
    return {m.linea: SUPERVIVIENTE if clave_de_orden(m) in vivos else MUERTO
            for m in informe.mutantes_evaluados}


def _serie(repo: Path) -> InformeMutacion:
    return ejecutar_campania(_alcance(), _Juez(str(repo)), raiz=str(repo),
                             comprobar_arbol=False, regla=REGLA, semilla=SEMILLA,
                             timeout_s=5, pistas=_pistas())


def _paralela(repo: Path, vistos: list) -> InformeMutacion:
    return ejecutar_campania_paralela(
        _alcance(), [], timeout_s=5, raiz=str(repo), workers=2, regla=REGLA,
        semilla=SEMILLA, pistas=_pistas(),
        fabrica=lambda fichero, raiz_worker: _Juez(raiz_worker, vistos),
    )


def _con_modo(informe: InformeMutacion) -> InformeMutacion:
    informe.general_desde = "abc123"
    h = _huellas()
    informe.segundos_previos = {h[n]: 100.0 for n in LINEAS}
    return informe


# --- R16: en paralelo --------------------------------------------------------------


def test_f081_r16_las_pistas_llegan_a_cada_worker(repo: Path, monkeypatch) -> None:
    llamadas: list[dict] = []
    real = mutacion_paralela.ejecutar_campania

    def _espia(*args, **kwargs):
        llamadas.append(dict(kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(mutacion_paralela, "ejecutar_campania", _espia)
    vistos: list = []

    informe = _paralela(repo, vistos)

    assert len(llamadas) == 2
    assert all(llamada["pistas"] == _pistas() for llamada in llamadas)
    assert {raiz for raiz, _ in vistos} == {"wk_0", "wk_1"}
    assert informe.muertos_por_asesino == 2


def test_f081_r16_serie_y_paralelo_mismo_veredicto_y_mismas_lineas(
    repo: Path, tmp_path: Path
) -> None:
    serie = _con_modo(_serie(repo))
    paralela = _con_modo(_paralela(repo, []))

    assert _veredictos(paralela) == _veredictos(serie) == {
        1: MUERTO, 2: SUPERVIVIENTE, 3: MUERTO, 4: MUERTO, 5: SUPERVIVIENTE}
    for campo in ("con_pista", "muertos_por_asesino", "asesino_no_mato",
                  "asesinos_descartados"):
        assert getattr(paralela, campo) == getattr(serie, campo), campo
    assert paralela.asesinos == serie.asesinos
    assert paralela.como == serie.como
    escribir_informe(serie, tmp_path / "serie.md")
    escribir_informe(paralela, tmp_path / "paralela.md")
    assert lineas_comparables((tmp_path / "serie.md").read_text(encoding="utf-8")) == \
        lineas_comparables((tmp_path / "paralela.md").read_text(encoding="utf-8"))
    assert _leer(repo / FICHERO) == FUENTE


def _m(linea: int) -> Mutante:
    return Mutante(fichero=FICHERO, linea=linea, col=0, operador="aritmetico",
                   original="x", mutado="y", huella=f"h{linea}")


def test_f081_r16_fusionar_suma_y_une_los_campos_nuevos() -> None:
    uno = InformeMutacion(feature="F-981", alcance=_alcance(), mutantes_evaluados=[_m(1)],
                          con_pista=1, muertos_por_asesino=1,
                          asesinos={clave_de_orden(_m(1)): ("t::a",)},
                          segundos_de={clave_de_orden(_m(1)): 1.5},
                          como={clave_de_orden(_m(1)): "asesino"},
                          evidencias={})
    dos = InformeMutacion(feature="F-981", alcance=_alcance(), mutantes_evaluados=[_m(2)],
                          supervivientes=[_m(2)], con_pista=2, asesino_no_mato=1,
                          asesinos_descartados=1,
                          segundos_de={clave_de_orden(_m(2)): 9.0},
                          como={clave_de_orden(_m(2)): "suite"},
                          evidencias={clave_de_orden(_m(2)): {"codigo": "0"}})

    informe = fusionar(_alcance(), [uno, dos], generados=2, segundos=10.0)

    assert (informe.con_pista, informe.muertos_por_asesino, informe.asesino_no_mato,
            informe.asesinos_descartados) == (3, 1, 1, 1)
    assert informe.asesinos == {clave_de_orden(_m(1)): ("t::a",)}
    assert informe.segundos_de == {clave_de_orden(_m(1)): 1.5, clave_de_orden(_m(2)): 9.0}
    assert informe.como == {clave_de_orden(_m(1)): "asesino", clave_de_orden(_m(2)): "suite"}
    assert informe.evidencias == {clave_de_orden(_m(2)): {"codigo": "0"}}


def test_f081_r16_el_repaso_pisa_lo_del_timeout_y_no_suma_pistas() -> None:
    clave = clave_de_orden(_m(2))
    informe = InformeMutacion(feature="F-981", alcance=_alcance(), mutantes_evaluados=[_m(2)],
                              timeouts=[_m(2)], con_pista=1, asesino_no_mato=1,
                              codigos={clave: "timeout"}, segundos_de={clave: 50.0},
                              como={clave: "suite"}, evidencias={clave: {"codigo": "timeout"}})
    reintento = InformeMutacion(feature="F-981", alcance=_alcance(),
                                mutantes_evaluados=[_m(2)], muertos=1,
                                asesinos={clave: ("t::x",)}, segundos_de={clave: 7.0},
                                como={clave: "suite"})

    corregido = reemplazar_timeouts(informe, reintento)

    assert corregido.asesinos == {clave: ("t::x",)}
    assert corregido.segundos_de == {clave: 7.0}
    assert corregido.evidencias == {}
    assert (corregido.con_pista, corregido.asesino_no_mato) == (1, 1)


# --- R17, R18: el informe ----------------------------------------------------------


def test_f081_r17_la_fila_modo_del_modo_nuevo(repo: Path, tmp_path: Path) -> None:
    informe = _con_modo(_serie(repo))

    escribir_informe(informe, tmp_path / "i.md")

    texto = (tmp_path / "i.md").read_text(encoding="utf-8")
    assert ("| Modo | incremental con cambios de producción desde `abc123` — 4 con pista: "
            "2 muertos por su asesino, 1 que el asesino no mató, 1 asesinos descartados; "
            "1 sin pista |") in texto


def test_f081_r18_tiempo_ahorrado_por_la_verificacion(repo: Path, tmp_path: Path) -> None:
    informe = _con_modo(_serie(repo))
    por_asesino = [m for m in informe.mutantes_evaluados
                   if informe.como[clave_de_orden(m)] == "asesino"]
    for m in por_asesino:
        informe.segundos_de[clave_de_orden(m)] = 2.5

    escribir_informe(informe, tmp_path / "i.md")

    texto = (tmp_path / "i.md").read_text(encoding="utf-8")
    assert ("| Tiempo ahorrado por la verificación (s) — derivado: segundos previos − "
            "segundos de la verificación, de los 2 | 195.0 |") in texto


def test_f081_r18_sin_segundos_previos_de_alguno_es_nd(repo: Path, tmp_path: Path) -> None:
    informe = _con_modo(_serie(repo))
    uno = next(m for m in informe.mutantes_evaluados
               if informe.como[clave_de_orden(m)] == "asesino")
    del informe.segundos_previos[uno.huella]

    escribir_informe(informe, tmp_path / "i.md")

    texto = (tmp_path / "i.md").read_text(encoding="utf-8")
    assert ("| Tiempo ahorrado por la verificación (s) — derivado: segundos previos − "
            "segundos de la verificación, de los 2 | n/d |") in texto


def test_f081_r18_la_vineta_de_como_se_juzgo(repo: Path, tmp_path: Path) -> None:
    informe = _con_modo(_serie(repo))

    escribir_informe(informe, tmp_path / "i.md")

    texto = (tmp_path / "i.md").read_text(encoding="utf-8")
    assert "## Cómo se juzgó" in texto
    assert mutacion.COMO_SE_JUZGO_CON_PISTAS in texto


def test_f081_r18_el_ahorro_es_reloj_y_no_entra_en_la_comparacion() -> None:
    fila = ("| Tiempo ahorrado por la verificación (s) — derivado: segundos previos − "
            "segundos de la verificación, de los 2 | 195.0 |")

    assert lineas_comparables(fila) == []


def test_f081_r18_fuera_del_modo_el_informe_no_cambia(repo: Path, tmp_path: Path) -> None:
    con = _serie(repo)
    sin = ejecutar_campania(_alcance(), _Juez(str(repo)), raiz=str(repo),
                            comprobar_arbol=False, regla=REGLA, semilla=SEMILLA)

    escribir_informe(con, tmp_path / "con.md")
    escribir_informe(sin, tmp_path / "sin.md")

    texto = (tmp_path / "sin.md").read_text(encoding="utf-8")
    assert "| Modo |" not in texto
    assert "Tiempo ahorrado por la verificación" not in texto
    assert mutacion.COMO_SE_JUZGO_CON_PISTAS not in texto
    assert "## Cómo se juzgó" not in texto
    # Con pistas pero sin el modo declarado (lo declara `_main`), tampoco cambia.
    assert "| Modo |" not in (tmp_path / "con.md").read_text(encoding="utf-8")
