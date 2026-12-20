# tests/test_f081_incremental.py
"""F-081 · R11–R15: `--incremental` con cambios de producción.

Con producción cambiada y un estado v2 que cumple R12, la campaña juzga TODOS
los elegidos de HEAD; a los que traen pista (un muerto del estado con su misma
huella y asesinos) les corre primero sus asesinos: si caen con el mutante, es
un MUERTO medido hoy; si no, se juzga como siempre. Ningún veredicto anterior
cuenta sin una ejecución. Repositorio git de juguete y ejecutores dobles que
cuentan lo que se corre: aquí no se lanza ninguna suite real.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from harness import mutacion
from harness.alcance import Alcance
from harness.mutacion import (
    MUERTO,
    PYTEST_OK,
    SUPERVIVIENTE,
    ResultadoSuite,
    _leer,
    clave_de_orden,
    decidir_incremental,
    ejecutar_campania,
    generar_mutantes,
    seleccionar,
)
from harness.rigor import ReglaMuestreo

FICHERO = "app/mod.py"
FUENTE = "a = x + y\nb = x - y\nc = x * y\nd = f(x) and g(y)\ne = x + 1 - y\n"
LINEAS = {1, 2, 3, 4, 5}
SEMILLA = 20261030
REGLA = ReglaMuestreo(por_linea=True, fraccion=None, suelo=None, techo=None, origen="nivel")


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


def _commit(raiz: Path, mensaje: str = "cambio") -> str:
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", mensaje)
    return _git(raiz, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    raiz = tmp_path / "repo"
    raiz.mkdir()
    _git(raiz, "init", "-q", "-b", "dev")
    _escribir(raiz, FICHERO, FUENTE)
    _escribir(raiz, "tests/test_mod.py", "def test_a():\n    assert True\n")
    _escribir(raiz, ".gitignore", "ignorado.py\n")
    _commit(raiz, "base")
    return raiz


def _alcance(lineas: set[int] = LINEAS) -> Alcance:
    return Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                   lineas={FICHERO: set(lineas)})


# --- R11: el árbol sucio manda a la completa -------------------------------------


def test_f081_r11_un_arbol_limpio_no_lista_nada(repo: Path) -> None:
    assert mutacion.arbol_sucio(str(repo)) == []


def test_f081_r11_lista_versionados_y_no_versionados_que_no_son_papeleo(repo: Path) -> None:
    _escribir(repo, FICHERO, FUENTE + "f = 1\n")
    _escribir(repo, "app/nuevo.py", "x = 1\n")
    _escribir(repo, "ignorado.py", "x = 1\n")
    _escribir(repo, "progress/notas.md", "x\n")
    _escribir(repo, "BACKLOG.md", "x\n")
    _escribir(repo, "harness/features.json", "[]\n")

    sucios = mutacion.arbol_sucio(str(repo))

    assert sucios[0] == FICHERO
    assert sorted(sucios) == [FICHERO, "app/nuevo.py"]


def test_f081_r11_solo_papeleo_no_ensucia(repo: Path) -> None:
    _escribir(repo, "progress/notas.md", "x\n")
    _escribir(repo, "specs/F-1/design.md", "x\n")

    assert mutacion.arbol_sucio(str(repo)) == []


def test_f081_r11_con_el_arbol_sucio_la_completa_aunque_el_delta_sea_vigente(
    repo: Path,
) -> None:
    estado = _estado(repo)
    _escribir(repo, "app/nuevo.py", "x = 1\n")
    _escribir(repo, "app/otro.py", "x = 1\n")

    decision = decidir_incremental(estado, str(repo), _alcance(), REGLA, SEMILLA, "critico")

    assert decision == (mutacion.DELTA_CODIGO, None,
                        "árbol de trabajo sucio: 2 ficheros (app/nuevo.py)")


# --- R12: cuándo es «incremental con cambios de producción» ---------------------


def _estado(repo: Path, **cambios) -> dict:
    """Estado v2 de una campaña sobre HEAD: muere todo menos la línea 2."""
    mutantes = mutacion.mutantes_del_alcance(_alcance(), str(repo))
    elegidos, candidatos, _ = seleccionar(mutantes, REGLA, SEMILLA)
    evaluados = []
    for m in elegidos:
        entrada = {"fichero": m.fichero, "linea": m.linea, "col": m.col,
                   "operador": m.operador, "original": m.original, "mutado": m.mutado,
                   "veredicto": SUPERVIVIENTE if m.linea == 2 else MUERTO,
                   "huella": m.huella, "segundos": 100.0 + m.linea, "como": "suite"}
        if m.linea != 2:
            entrada["asesinos"] = [] if m.linea == 5 else [f"tests/test_mod.py::test_{m.linea}"]
        evaluados.append(entrada)
    estado = {"version": 2, "criterio": "codigo_1", "sorteo": "huella", "fiable": True,
              "feature": "F-981", "sha": _git(repo, "rev-parse", "HEAD"),
              "nivel": "critico", "regla": REGLA.como_dict(), "semilla": SEMILLA,
              "generados": len(mutantes), "candidatos": candidatos, "evaluados": evaluados}
    estado.update(cambios)
    return estado


def _cambiar_produccion(repo: Path) -> None:
    _escribir(repo, FICHERO, "# cabecera nueva\nimport os\n" + FUENTE)
    _commit(repo, "producción")


def test_f081_r12_produccion_cambiada_y_estado_v2_da_el_modo_general(repo: Path) -> None:
    estado = _estado(repo)
    desde = estado["sha"]
    huellas = {e["linea"]: e["huella"] for e in estado["evaluados"]}
    _cambiar_produccion(repo)

    decision, plan, motivo = decidir_incremental(
        estado, str(repo), _alcance({3, 4, 5, 6, 7}), REGLA, SEMILLA, "critico"
    )

    assert decision == mutacion.DELTA_GENERAL and motivo == ""
    assert isinstance(plan, mutacion.PlanGeneral)
    assert plan.desde == desde
    assert plan.pistas == {huellas[n]: (f"tests/test_mod.py::test_{n}",) for n in (1, 3, 4)}
    assert plan.segundos_previos == {huellas[n]: 100.0 + n for n in (1, 3, 4, 5)}


@pytest.mark.parametrize(
    ("cambios", "motivo"),
    [
        ({"version": 1}, "estado de versión 1: sin huellas ni asesinos"),
        ({"fiable": False}, "fiable"),
        ({"sorteo": "rng"}, "sorteo"),
        ({"nivel": "estandar"}, "nivel"),
        ({"regla": {**REGLA.como_dict(), "techo": 3}}, "regla"),
        ({"semilla": 1}, "semilla"),
        ({"sha": "0" * 40}, "antepasado"),
    ],
)
def test_f081_r12_si_falta_una_condicion_la_completa_con_su_motivo(
    repo: Path, cambios: dict, motivo: str
) -> None:
    estado = _estado(repo, **cambios)
    _cambiar_produccion(repo)

    decision, plan, dicho = decidir_incremental(
        estado, str(repo), _alcance({3, 4, 5, 6, 7}), REGLA, SEMILLA, "critico"
    )

    assert decision == mutacion.DELTA_CODIGO and plan is None
    assert motivo in dicho


def test_f081_r12_sin_regla_el_estado_sin_sorteo_da_el_modo_general(repo: Path) -> None:
    # Sin regla no hay sorteo que reproducir: el estado dice `sorteo: null` (O3).
    estado = _estado(repo, regla=None, sorteo=None)
    _cambiar_produccion(repo)

    decision, plan, dicho = decidir_incremental(
        estado, str(repo), _alcance({3, 4, 5, 6, 7}), None, SEMILLA, "critico"
    )

    assert decision == mutacion.DELTA_GENERAL and dicho == ""
    assert isinstance(plan, mutacion.PlanGeneral)


@pytest.mark.parametrize("sorteo", [None, "rng"])
def test_f081_r12_con_regla_hace_falta_el_sorteo_huella(repo: Path, sorteo) -> None:
    estado = _estado(repo, sorteo=sorteo)
    _cambiar_produccion(repo)

    decision, plan, dicho = decidir_incremental(
        estado, str(repo), _alcance({3, 4, 5, 6, 7}), REGLA, SEMILLA, "critico"
    )

    assert decision == mutacion.DELTA_CODIGO and plan is None
    assert "sorteo" in dicho


def test_f081_r12_sin_semilla_no_hay_modo_general(repo: Path) -> None:
    estado = _estado(repo, semilla=None)
    _cambiar_produccion(repo)

    decision, _plan, dicho = decidir_incremental(
        estado, str(repo), _alcance({3, 4, 5, 6, 7}), REGLA, None, "critico"
    )

    assert decision == mutacion.DELTA_CODIGO and "semilla" in dicho


# --- R13–R15: pistas en la campaña -------------------------------------------------


class _Juez:
    """Ejecutor doble que lee qué línea está mutada y cuenta cada ejecución.

    `matan`: línea -> tests que la matan solos; `suite_mata`: líneas que mata la
    suite entera; `rojos`: conjuntos que salen rojos sin mutar nada.
    """

    def __init__(self, raiz: Path, matan: dict[int, set[str]], suite_mata: set[int],
                 rojos: set[tuple[str, ...]] = frozenset()) -> None:
        self.raiz = raiz
        self.matan = matan
        self.suite_mata = suite_mata
        self.rojos = set(rojos)
        self.validaciones: list[tuple[str, ...]] = []
        self.subconjuntos: list[tuple[int, tuple[str, ...]]] = []
        self.suites: list[int] = []
        self.ultimo_juicio: ResultadoSuite | None = None

    def identidad(self) -> tuple[str, str]:
        return (str(self.raiz), "juez")

    def _mutada(self) -> int | None:
        actual = _leer(self.raiz / FICHERO).split("\n")
        return next((n for n, (a, b) in enumerate(zip(FUENTE.split("\n"), actual), 1)
                     if a != b), None)

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return ResultadoSuite(codigo=PYTEST_OK)

    def subconjunto_verde(self, ids: tuple[str, ...], timeout_s: int) -> bool:
        assert self._mutada() is None, "la validación corre SIN mutar"
        self.validaciones.append(ids)
        return ids not in self.rojos

    def juzgar_subconjunto(self, ids: tuple[str, ...], timeout_s: int) -> tuple[str, str]:
        linea = self._mutada()
        assert linea is not None, "el asesino se corre con el mutante aplicado"
        self.subconjuntos.append((linea, ids))
        caidos = [i for i in ids if i in self.matan.get(linea, set())]
        if caidos:
            self.ultimo_juicio = ResultadoSuite(1, "".join(f"FAILED {c}\n" for c in caidos))
            return (MUERTO, "1")
        self.ultimo_juicio = ResultadoSuite(0, "1 passed\n")
        return (SUPERVIVIENTE, "0")

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        linea = self._mutada()
        assert linea is not None, "la suite se corre con el mutante aplicado"
        self.suites.append(linea)
        if linea in self.suite_mata:
            self.ultimo_juicio = ResultadoSuite(1, f"FAILED tests/test_mod.py::test_{linea}\n")
            return (MUERTO, "1")
        self.ultimo_juicio = ResultadoSuite(0, "5 passed\n")
        return (SUPERVIVIENTE, "0")


@pytest.fixture
def raiz(tmp_path: Path) -> Path:
    _escribir(tmp_path, FICHERO, FUENTE)
    return tmp_path


def _huellas() -> dict[int, str]:
    return {m.linea: m.huella for m in generar_mutantes(FUENTE, LINEAS, FICHERO)}


def _campania(raiz: Path, juez: object, pistas: dict | None):
    # Con la regla (uno por línea): la línea 5 da tres mutantes y se queda uno.
    return ejecutar_campania(_alcance(), juez, raiz=str(raiz), comprobar_arbol=False,
                             regla=REGLA, semilla=SEMILLA, pistas=pistas)


def _veredictos(informe) -> dict[int, str]:
    vivos = {clave_de_orden(m) for m in informe.supervivientes}
    return {m.linea: SUPERVIVIENTE if clave_de_orden(m) in vivos else MUERTO
            for m in informe.mutantes_evaluados}


def test_f081_r14_el_asesino_que_mata_da_muerto_sin_la_suite(raiz: Path) -> None:
    h = _huellas()
    juez = _Juez(raiz, matan={1: {"t::uno"}}, suite_mata={1, 3})

    informe = _campania(raiz, juez, {h[1]: ("t::uno",)})

    assert _veredictos(informe)[1] == MUERTO
    assert 1 not in juez.suites, "muerto por su asesino: sin suite entera"
    assert juez.subconjuntos == [(1, ("t::uno",))]
    m1 = next(m for m in informe.mutantes_evaluados if m.linea == 1)
    assert informe.como[clave_de_orden(m1)] == "asesino"
    assert informe.asesinos[clave_de_orden(m1)] == ("t::uno",)
    assert (informe.con_pista, informe.muertos_por_asesino) == (1, 1)


def test_f081_r13_cada_conjunto_se_valida_sin_mutar_una_vez(raiz: Path) -> None:
    h = _huellas()
    juez = _Juez(raiz, matan={1: {"t::uno"}, 3: {"t::uno"}}, suite_mata={1, 3})

    _campania(raiz, juez, {h[1]: ("t::uno",), h[3]: ("t::uno",), h[4]: ("t::dos",)})

    assert juez.validaciones == [("t::uno",), ("t::dos",)]


def test_f081_r13_un_asesino_rojo_sin_mutar_pierde_la_pista(raiz: Path) -> None:
    h = _huellas()
    juez = _Juez(raiz, matan={1: {"t::uno"}}, suite_mata={1}, rojos={("t::uno",)})

    informe = _campania(raiz, juez, {h[1]: ("t::uno",)})

    assert juez.subconjuntos == [], "descartado: ni se corre con el mutante"
    assert juez.suites.count(1) == 1
    assert _veredictos(informe)[1] == MUERTO
    assert (informe.con_pista, informe.asesinos_descartados) == (1, 1)
    assert informe.muertos_por_asesino == 0


def test_f081_r14_el_asesino_que_no_mata_lleva_al_juicio_de_siempre(raiz: Path) -> None:
    h = _huellas()
    juez = _Juez(raiz, matan={}, suite_mata={2})

    informe = _campania(raiz, juez, {h[2]: ("t::viejo",)})

    assert juez.subconjuntos == [(2, ("t::viejo",))]
    assert juez.suites.count(2) == 1, "con el mutante aún aplicado, la suite entera"
    assert _veredictos(informe)[2] == MUERTO
    m2 = next(m for m in informe.mutantes_evaluados if m.linea == 2)
    assert informe.como[clave_de_orden(m2)] == "suite"
    assert informe.asesino_no_mato == 1


def test_f081_r15_una_pista_ajena_nunca_da_un_muerto_que_la_suite_no_daria(
    raiz: Path,
) -> None:
    h = _huellas()
    juez = _Juez(raiz, matan={}, suite_mata=set())

    informe = _campania(raiz, juez, {h[3]: ("t::de_otro",), h[4]: ("t::de_otro",)})

    assert _veredictos(informe)[3] == _veredictos(informe)[4] == SUPERVIVIENTE
    assert juez.suites.count(3) == juez.suites.count(4) == 1


def test_f081_r15_lo_no_muerto_y_lo_sin_pista_se_mide_siempre(raiz: Path) -> None:
    h = _huellas()
    juez = _Juez(raiz, matan={1: {"t::uno"}}, suite_mata={1, 4})

    informe = _campania(raiz, juez, {h[1]: ("t::uno",)})

    assert sorted(juez.suites) == [2, 3, 4, 5]
    assert informe.evaluados == 5
    assert informe.con_pista == 1


def test_f081_r15_sin_pistas_la_campania_es_la_de_siempre(raiz: Path) -> None:
    juez = _Juez(raiz, matan={1: {"t::uno"}}, suite_mata={1})

    informe = _campania(raiz, juez, None)

    assert juez.validaciones == [] and juez.subconjuntos == []
    assert sorted(juez.suites) == [1, 2, 3, 4, 5]
    assert informe.con_pista == 0


class _SinSubconjuntos:
    """Doble que solo sabe juzgar con la suite entera: no puede verificar pistas."""

    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz
        self.juzgados = 0

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return ResultadoSuite(codigo=PYTEST_OK)

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        self.juzgados += 1
        return (MUERTO, "1")


def test_f081_r15_un_ejecutor_sin_subconjuntos_ignora_la_pista(raiz: Path) -> None:
    h = _huellas()
    juez = _SinSubconjuntos(raiz)

    informe = _campania(raiz, juez, {h[1]: ("t::uno",)})

    assert juez.juzgados == 5
    assert informe.con_pista == 0


# --- R15: una pista a un test que la suite de hoy no recoge (pytest de verdad) -------
#
# pytest corre un nodeid explícito aunque su fichero esté en `--ignore` o fuera de
# la ruta acotada: la pista saltaría las exclusiones de F-080 y daría un MUERTO
# que la suite de hoy no daría. Pasada 2 de F-081 (O1 de la review).

MOD = "pkg/mod.py"
FUENTE_MOD = "def f(x):\n    return x + 1\n"
MATA = "from pkg.mod import f\n\n\ndef test_k():\n    assert f(1) == 2\n"
NO_MATA = "def test_n():\n    assert True\n"
EXCLUIDO = "tests/test_excl.py"


def _juguete_pytest(raiz: Path) -> None:
    _escribir(raiz, "pytest.ini", "[pytest]\n")
    _escribir(raiz, MOD, FUENTE_MOD)
    _escribir(raiz, "tests/test_normal.py", NO_MATA)
    _escribir(raiz, EXCLUIDO, MATA)


def _alcance_mod() -> Alcance:
    return Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""), lineas={MOD: {2}})


def _pistas_al_excluido() -> dict[str, tuple[str, ...]]:
    return {m.huella: (f"{EXCLUIDO}::test_k",) for m in generar_mutantes(FUENTE_MOD, {2}, MOD)}


def test_f081_r15_una_pista_a_un_test_excluido_no_da_un_muerto(tmp_path: Path) -> None:
    # Sin pistas, la suite de hoy (que ignora `test_excl.py`) deja vivos los dos.
    _juguete_pytest(tmp_path)
    ejecutor = mutacion.EjecutorPytest(str(tmp_path), ruta="tests", excluidos=(EXCLUIDO,))

    informe = ejecutar_campania(_alcance_mod(), ejecutor, raiz=str(tmp_path),
                                comprobar_arbol=False, pistas=_pistas_al_excluido())

    assert len(informe.supervivientes) == 2, "la pista no puede dar un MUERTO"
    assert informe.muertos_por_asesino == 0
    assert (informe.con_pista, informe.asesinos_descartados) == (2, 2)
    assert set(informe.como.values()) == {"suite"}
    assert _leer(tmp_path / MOD) == FUENTE_MOD


class _JuezAcotado(_Juez):
    """El doble de siempre, con la ruta y los excluidos de un `EjecutorPytest`."""

    def __init__(self, raiz: Path, ruta: str | None, excluidos: tuple[str, ...],
                 **kwargs) -> None:
        super().__init__(raiz, **kwargs)
        self.ruta = ruta
        self.excluidos = excluidos


@pytest.mark.parametrize(("ruta", "excluidos", "asesino"), [
    ("tests", (), "otros/test_fuera.py::test_k"),
    ("<absoluta>/tests", (), "otros/test_fuera.py::test_k[a::b]"),
    (None, ("tests/lentos",), "tests/lentos/test_l.py::test_k"),
    (None, ("tests/test_excl.py",), "tests\\test_excl.py::test_k"),
])
def test_f081_r15_una_pista_fuera_de_la_ruta_o_excluida_se_descarta(
    raiz: Path, ruta: str | None, excluidos: tuple[str, ...], asesino: str
) -> None:
    h = _huellas()
    if ruta == "<absoluta>/tests":
        ruta = str(raiz / "tests")
    juez = _JuezAcotado(raiz, ruta, excluidos, matan={1: {asesino}}, suite_mata=set())

    informe = _campania(raiz, juez, {h[1]: ("tests/test_mod.py::test_uno", asesino)})

    assert juez.validaciones == [] and juez.subconjuntos == [], "ni se valida ni se corre"
    assert _veredictos(informe)[1] == SUPERVIVIENTE
    assert (informe.con_pista, informe.asesinos_descartados) == (1, 1)


def test_f081_r15_una_pista_excluida_se_descarta_tambien_en_paralelo(repo: Path) -> None:
    from harness.mutacion_paralela import ejecutar_campania_paralela

    _git(repo, "config", "core.autocrlf", "false")  # los worktrees, con LF como FUENTE
    h = _huellas()
    excluido = f"{EXCLUIDO}::test_k"
    pistas = {h[n]: (excluido,) for n in (1, 3)} | {h[4]: ("tests/test_mod.py::test_4",)}

    informe = ejecutar_campania_paralela(
        _alcance(), [], timeout_s=5, raiz=str(repo), workers=2, excluidos=(EXCLUIDO,),
        regla=REGLA, semilla=SEMILLA, pistas=pistas,
        fabrica=lambda fichero, raiz_worker: _JuezAcotado(
            Path(raiz_worker), "tests", (EXCLUIDO,), suite_mata=set(),
            matan={1: {excluido}, 3: {excluido}, 4: {"tests/test_mod.py::test_4"}}),
    )

    assert _veredictos(informe) == {1: SUPERVIVIENTE, 2: SUPERVIVIENTE, 3: SUPERVIVIENTE,
                                    4: MUERTO, 5: SUPERVIVIENTE}
    assert (informe.con_pista, informe.asesinos_descartados,
            informe.muertos_por_asesino) == (3, 2, 1)


@pytest.mark.parametrize(("ruta", "excluidos"), [
    ("tests", ("tests/test_otro.py", "tests/lentos")),
    (None, ()),
    (".", ("tests/test_mod_lento.py",)),
])
def test_f081_r15_una_pista_dentro_de_la_suite_de_hoy_sigue_valiendo(
    raiz: Path, ruta: str | None, excluidos: tuple[str, ...]
) -> None:
    h = _huellas()
    asesino = "tests/test_mod.py::test_uno"
    juez = _JuezAcotado(raiz, ruta, excluidos, matan={1: {asesino}}, suite_mata=set())

    informe = _campania(raiz, juez, {h[1]: (asesino,)})

    assert _veredictos(informe)[1] == MUERTO
    assert (informe.con_pista, informe.muertos_por_asesino) == (1, 1)
    assert informe.asesinos_descartados == 0


# --- R17/R19: fichero alterado durante el juicio del asesino ---------------------------


class _JuezQueAltera(_Juez):
    """Con la línea 2 mutada, alguien deja el original en disco durante el asesino."""

    def juzgar_subconjunto(self, ids: tuple[str, ...], timeout_s: int) -> tuple[str, str]:
        if self._mutada() == 2:
            self.subconjuntos.append((2, ids))
            _escribir(self.raiz, FICHERO, FUENTE)
            self.ultimo_juicio = ResultadoSuite(0, "1 passed\n")
            return (SUPERVIVIENTE, "0")
        return super().juzgar_subconjunto(ids, timeout_s)


def test_f081_r19_un_fichero_alterado_con_el_asesino_cuadra_la_fila_modo(raiz: Path) -> None:
    h = _huellas()
    juez = _JuezQueAltera(raiz, matan={1: {"t::uno"}}, suite_mata={1})

    informe = _campania(raiz, juez, {h[1]: ("t::uno",), h[2]: ("t::dos",)})

    m2 = next(m for m in informe.mutantes_evaluados if m.linea == 2)
    clave = clave_de_orden(m2)
    assert [m.linea for m in informe.indeterminados] == [2]
    assert informe.codigos[clave] == "fichero alterado"
    assert 2 not in juez.suites, "el alterado no llega a la suite entera"
    assert informe.como[clave] == "asesino", "se juzgó con su asesino, no con la suite"
    assert (informe.con_pista, informe.muertos_por_asesino, informe.asesino_no_mato,
            informe.asesinos_descartados) == (2, 1, 1, 0)
    assert informe.con_pista == (informe.muertos_por_asesino + informe.asesino_no_mato
                                 + informe.asesinos_descartados)
    assert "2 con pista: 1 muertos por su asesino, 1 que el asesino no mató, 0 asesinos " \
        "descartados; 3 sin pista" in mutacion.fila_modo_general(informe)
    assert "de los 1 |" in mutacion.fila_ahorro_verificacion(informe), \
        "el alterado no es un muerto verificado"
    assert _leer(raiz / FICHERO) == FUENTE


# --- De punta a punta por el CLI, con dobles -----------------------------------------

RIGOR = {
    "nivel_por_defecto": "critico",
    "cobertura": {"umbral_lineas_cambiadas": 80},
    "mutacion": {"timeout_por_mutante_s": 5},
    "niveles": {"critico": {"fase_red": True, "cobertura": True, "mutacion": True,
                            "un_mutante_por_linea": True, "semilla": SEMILLA}},
}


class _JuezCli(_Juez):
    """Lee la fuente que haya en HEAD: tras el cambio, las líneas se desplazan."""

    def _mutada(self) -> int | None:
        actual = _leer(self.raiz / FICHERO).split("\n")
        limpio = self.limpio.split("\n")
        return next((n for n, (a, b) in enumerate(zip(limpio, actual), 1) if a != b), None)


def test_f081_r12_el_cli_anuncia_y_usa_el_modo_general(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _escribir(repo, "harness/rigor.json", json.dumps(RIGOR))
    _commit(repo, "rigor")
    monkeypatch.chdir(repo)
    monkeypatch.setattr(mutacion, "cargar_features", lambda *a, **k: [{"id": "F-981"}])
    juez = _JuezCli(repo, matan={}, suite_mata={1, 3, 4, 5})
    juez.limpio = FUENTE

    def lanzar(*extra: str) -> int:
        return mutacion.main(["--feature", "F-981", "--raiz", str(repo), "--workers", "1",
                              "--ficheros", FICHERO, *extra], ejecutor=juez)

    assert lanzar() == 1
    estado = json.loads((repo / "progress" / "mutacion_F-981.json").read_text(encoding="utf-8"))
    assert estado["version"] == 2
    desde = _git(repo, "rev-parse", "HEAD")
    assert estado["sha"] == desde
    _commit(repo, "informe")
    nueva = "import os\n" + FUENTE
    _escribir(repo, FICHERO, nueva)
    _commit(repo, "producción")
    juez.limpio = nueva
    # Tras desplazar una línea, el asesino de la línea n vive en n + 1.
    juez.matan = {n + 1: {f"tests/test_mod.py::test_{n}"} for n in (1, 3, 4, 5)}
    juez.suite_mata = set()
    juez.suites.clear()
    capsys.readouterr()

    assert lanzar("--incremental") == 1

    salida = capsys.readouterr().out
    assert f"Campaña incremental con cambios de producción desde {desde}" in salida
    assert juez.suites == [3], "solo el superviviente anterior paga la suite entera"
    texto = (repo / "progress" / "mutacion_F-981.md").read_text(encoding="utf-8")
    assert (f"| Modo | incremental con cambios de producción desde `{desde}` — 4 con "
            "pista: 4 muertos por su asesino, 0 que el asesino no mató, 0 asesinos "
            "descartados; 1 sin pista |") in texto
