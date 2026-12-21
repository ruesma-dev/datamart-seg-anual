# tests/test_f081_estado.py
"""F-081 · R8–R10 y R23: el test asesino y el estado v2.

El juicio de un mutante lleva `-rf` para que pytest nombre lo que cae; de ese
resumen salen los asesinos de cada muerto, que el estado v2 guarda junto a su
huella, sus segundos y cómo se juzgó. El motor sigue leyendo los estados v1
por el camino de F-058, con el sorteo de entonces. Ejecutores dobles y
`subprocess.run` interceptado: aquí no se corre ninguna suite.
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
    EjecutorPytest,
    InformeMutacion,
    Mutante,
    ResultadoSuite,
    _leer,
    clave_de_orden,
    ejecutar_campania,
    escribir_estado,
    generar_mutantes,
    plan_incremental,
    seleccionar,
)
from harness.rigor import ReglaMuestreo

PAYLOAD = Path(__file__).resolve().parents[1]
FICHERO = "app/mod.py"
FUENTE = "a = x + y\nb = x - y\nc = x * y\n"
SEMILLA = 20261030
REGLA = ReglaMuestreo(por_linea=True, fraccion=0.6, suelo=5, techo=300, origen="nivel")


# --- R8: -rf en el juicio ----------------------------------------------------------


@pytest.mark.parametrize(
    ("argumentos", "esperados"),
    [
        (None, ("-x", "-q", "--tb=no", "-p", "no:cacheprovider", "-rf")),
        (["-x", "-ra"], ("-x", "-ra")),
        (["-x", "-r", "fE"], ("-x", "-r", "fE")),
        (["-x", "--rootdir=."], ("-x", "--rootdir=.", "-rf")),
    ],
)
def test_f081_r8_el_juicio_lleva_rf_solo_si_no_trae_un_r(
    argumentos: list[str] | None, esperados: tuple[str, ...]
) -> None:
    assert EjecutorPytest(argumentos=argumentos).argumentos_de_juicio() == esperados


class _Ordenes(list):
    """Órdenes capturadas, con las salidas que devolverá cada `subprocess.run`."""

    def __init__(self) -> None:
        super().__init__()
        self.salidas: list[tuple[int, bytes]] = []


@pytest.fixture
def ordenes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> _Ordenes:
    capturadas = _Ordenes()
    salidas = capturadas.salidas

    def _run(orden: list[str], **_kw: object) -> subprocess.CompletedProcess:
        capturadas.append(list(orden))
        codigo, salida = salidas.pop(0) if salidas else (0, b"")
        return subprocess.CompletedProcess(orden, codigo, salida, b"")

    monkeypatch.setattr(mutacion.subprocess, "run", _run)
    monkeypatch.setattr(mutacion, "prefijo_pycache", lambda _raiz: str(tmp_path / "pyc"))
    return capturadas


IDS = ("tests/test_a.py::test_1", "tests/test_b.py::test_2[x y]")
JUICIO = ["-x", "-q", "--tb=no", "-p", "no:cacheprovider", "-rf"]


def test_f081_r8_suite_y_subconjunto_se_lanzan_con_rf(ordenes) -> None:
    ejecutor = EjecutorPytest(raiz=".", ejecutable="py", ruta="tests")

    ejecutor.juzgar(10)
    ejecutor.juzgar_subconjunto(IDS, 10)

    assert ordenes == [["py", "-m", "pytest", *JUICIO, "tests"],
                       ["py", "-m", "pytest", *JUICIO, *IDS]]


def test_f081_r8_la_linea_base_y_la_validacion_no_cambian(ordenes) -> None:
    ejecutor = EjecutorPytest(raiz=".", ejecutable="py", ruta="tests")

    ejecutor.linea_base(10)
    ejecutor.subconjunto_verde(IDS, 10)

    assert ordenes == [["py", "-m", "pytest", *mutacion.ARGUMENTOS_LINEA_BASE, "tests"],
                       ["py", "-m", "pytest", "-x", "-q", "--tb=no", "-p",
                        "no:cacheprovider", *IDS]]


def test_f081_r8_el_juicio_deja_su_resultado_a_mano(ordenes) -> None:
    ordenes.salidas.append((1, (b"FAILED tests/t.py::test_k[x y] - assert 0\n"
                                b"ERROR tests/t.py::test_e\n1 failed, 1 error\n")))
    ejecutor = EjecutorPytest(raiz=".", ejecutable="py", ruta="tests")

    assert ejecutor.juzgar(10) == (MUERTO, "1")
    assert ejecutor.ultimo_juicio is not None
    assert ejecutor.ultimo_juicio.fallidos() == ["tests/t.py::test_k[x y]", "tests/t.py::test_e"]


# --- R8, R9: asesinos, segundos y `como` en la campaña --------------------------


def _mutada(raiz: Path) -> int | None:
    actual = _leer(raiz / FICHERO).split("\n")
    return next((n for n, (a, b) in enumerate(zip(FUENTE.split("\n"), actual), 1) if a != b),
                None)


class _Doble:
    """Línea 1: cae nombrando dos tests; línea 2: cae sin nombrar; línea 3: vive."""

    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz
        self.ultimo_juicio: ResultadoSuite | None = None

    def identidad(self) -> tuple[str, str]:
        return (str(self.raiz), "doble")

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return ResultadoSuite(codigo=PYTEST_OK)

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        linea = _mutada(self.raiz)
        if linea == 1:
            self.ultimo_juicio = ResultadoSuite(
                1, "FAILED tests/t.py::test_k[x y] - boom\nERROR tests/t.py::test_e\n")
            return (MUERTO, "1")
        if linea == 2:
            self.ultimo_juicio = ResultadoSuite(1, "1 failed in 0.1s\n")
            return (MUERTO, "1")
        self.ultimo_juicio = ResultadoSuite(0, "3 passed\n")
        return (SUPERVIVIENTE, "0")


class _SoloEjecutar:
    """Doble de antes de F-023: ni `juzgar` ni salida."""

    raiz = "."

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return ResultadoSuite(codigo=PYTEST_OK)

    def ejecutar(self, timeout_s: int) -> str:
        return MUERTO


def _alcance() -> Alcance:
    return Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                   lineas={FICHERO: {1, 2, 3}})


@pytest.fixture
def raiz(tmp_path: Path) -> Path:
    (tmp_path / "app").mkdir()
    (tmp_path / FICHERO).write_text(FUENTE, encoding="utf-8", newline="")
    return tmp_path


def test_f081_r8_el_muerto_guarda_los_nodeids_que_caen(raiz: Path) -> None:
    informe = ejecutar_campania(_alcance(), _Doble(raiz), raiz=str(raiz), comprobar_arbol=False)

    por_linea = {m.linea: clave_de_orden(m) for m in informe.mutantes_evaluados}
    assert informe.asesinos[por_linea[1]] == ("tests/t.py::test_k[x y]", "tests/t.py::test_e")
    assert informe.asesinos[por_linea[2]] == ()
    assert por_linea[3] not in informe.asesinos
    assert set(informe.segundos_de) == {clave_de_orden(m) for m in informe.mutantes_evaluados}
    assert all(s >= 0 for s in informe.segundos_de.values())
    assert set(informe.como.values()) == {"suite"}


def test_f081_r8_un_ejecutor_sin_salida_da_muertos_sin_asesinos(raiz: Path) -> None:
    informe = ejecutar_campania(_alcance(), _SoloEjecutar(), raiz=str(raiz),
                                comprobar_arbol=False)

    assert informe.muertos == len(informe.mutantes_evaluados)
    assert set(informe.asesinos.values()) == {()}


def test_f081_r9_el_que_no_compila_lo_dice_en_como(raiz: Path, monkeypatch) -> None:
    monkeypatch.setattr(mutacion, "compila", lambda fuente, fichero: "a = x + y" in fuente)
    informe = ejecutar_campania(_alcance(), _Doble(raiz), raiz=str(raiz), comprobar_arbol=False)

    como = {m.linea: informe.como[clave_de_orden(m)] for m in informe.mutantes_evaluados}
    assert como[1] == "no_compila"
    assert como[2] == como[3] == "suite"


# --- R9: el estado v2 ----------------------------------------------------------


def test_f081_r9_el_estado_v2_guarda_huella_segundos_como_y_asesinos(
    raiz: Path, tmp_path: Path
) -> None:
    informe = ejecutar_campania(_alcance(), _Doble(raiz), raiz=str(raiz), comprobar_arbol=False)
    informe.sha_head = "abc"
    ruta = tmp_path / "progress" / "mutacion_F-981.json"

    assert escribir_estado(informe, ruta) is True

    estado = json.loads(ruta.read_text(encoding="utf-8"))
    # Sin regla no hubo sorteo, y el estado no lo afirma (O3 de la review, pasada 2).
    assert estado["version"] == 2 and estado["sorteo"] is None
    assert estado["criterio"] == "codigo_1"
    huellas = {m.huella for m in informe.mutantes_evaluados}
    for entrada in estado["evaluados"]:
        assert entrada["huella"] in huellas
        assert isinstance(entrada["segundos"], float)
        assert entrada["como"] == "suite"
        if entrada["veredicto"] == MUERTO:
            esperados = (["tests/t.py::test_k[x y]", "tests/t.py::test_e"]
                         if entrada["linea"] == 1 else [])
            assert entrada["asesinos"] == esperados
        else:
            assert "asesinos" not in entrada


def test_f081_r9_el_estado_declara_el_sorteo_de_la_campania(tmp_path: Path) -> None:
    alcance = _alcance()
    informe = InformeMutacion(feature="F-981", alcance=alcance, sorteo="rng", sha_head="abc")

    escribir_estado(informe, tmp_path / "e.json")

    assert json.loads((tmp_path / "e.json").read_text(encoding="utf-8"))["sorteo"] == "rng"


# --- R10: lectura de v1 y v2 -----------------------------------------------------


def _generados() -> list[Mutante]:
    cuerpo = [f"v{i} = ({i} + 2 - 3) * 4 if {i} == 2 or {i} < 5 else 0" for i in range(1, 31)]
    return generar_mutantes("\n".join(cuerpo) + "\n", set(range(1, 31)), FICHERO)


def _estado(version: int = 2, sorteo: str | None = "huella", **cambios) -> dict:
    elegidos, candidatos, _ = seleccionar(_generados(), REGLA, SEMILLA,
                                          sorteo=sorteo or "rng")
    evaluados = []
    for indice, m in enumerate(elegidos):
        entrada = {"fichero": m.fichero, "linea": m.linea, "col": m.col,
                   "operador": m.operador, "original": m.original, "mutado": m.mutado,
                   "veredicto": SUPERVIVIENTE if indice < 2 else MUERTO}
        if version == 2:
            entrada.update(huella=m.huella, segundos=10.0 + indice, como="suite")
            if indice >= 2:
                entrada["asesinos"] = [f"tests/t.py::test_{indice}"]
        evaluados.append(entrada)
    estado = {"version": version, "criterio": "codigo_1", "fiable": True, "feature": "F-981",
              "sha": "abc", "nivel": "critico", "regla": REGLA.como_dict(),
              "semilla": SEMILLA, "generados": len(_generados()), "candidatos": candidatos,
              "evaluados": evaluados}
    if sorteo is not None and version == 2:
        estado["sorteo"] = sorteo
    estado.update(cambios)
    return estado


@pytest.mark.parametrize(("version", "sorteo", "esperado"),
                         [(1, None, "rng"), (2, "rng", "rng"), (2, None, "rng"),
                          (2, "huella", "huella")])
def test_f081_r10_el_plan_reconstruye_la_muestra_con_el_sorteo_del_estado(
    version: int, sorteo: str | None, esperado: str
) -> None:
    estado = _estado(version, sorteo)
    if version == 2 and sorteo is None:
        estado.pop("sorteo", None)

    plan = plan_incremental(estado, REGLA, SEMILLA, "critico", _generados())

    assert not isinstance(plan, str), plan
    assert plan.sorteo == esperado
    elegidos = seleccionar(_generados(), REGLA, SEMILLA, sorteo=esperado)[0]
    assert plan.reevaluar == elegidos[:2]


def test_f081_r10_sin_regla_el_plan_acepta_un_estado_sin_sorteo() -> None:
    evaluados = [{"fichero": m.fichero, "linea": m.linea, "col": m.col,
                  "operador": m.operador, "original": m.original, "mutado": m.mutado,
                  "veredicto": MUERTO, "huella": m.huella, "segundos": 1.0, "como": "suite",
                  "asesinos": []} for m in _generados()]
    estado = _estado(sorteo=None, regla=None, evaluados=evaluados)
    estado["sorteo"] = None

    plan = plan_incremental(estado, None, SEMILLA, "critico", _generados())

    assert not isinstance(plan, str), plan
    assert plan.sorteo is None
    assert len(plan.reevaluar) + len(plan.control) + len(plan.reutilizados) == len(evaluados)


def test_f081_r10_con_regla_un_estado_sin_sorteo_obliga_a_la_completa() -> None:
    estado = _estado()
    estado["sorteo"] = None

    plan = plan_incremental(estado, REGLA, SEMILLA, "critico", _generados())

    assert isinstance(plan, str) and "sorteo" in plan


def test_f081_r10_un_sorteo_desconocido_obliga_a_la_completa() -> None:
    estado = _estado()
    estado["sorteo"] = "otro"

    plan = plan_incremental(estado, REGLA, SEMILLA, "critico", _generados())

    assert isinstance(plan, str) and "sorteo" in plan


def test_f081_r10_otra_version_obliga_a_la_completa() -> None:
    plan = plan_incremental(_estado(version=3), REGLA, SEMILLA, "critico", _generados())

    assert isinstance(plan, str) and "versión" in plan and "3" in plan


def test_f081_r10_el_reutilizado_conserva_asesinos_y_segundos(tmp_path: Path) -> None:
    plan = plan_incremental(_estado(), REGLA, SEMILLA, "critico", _generados(),
                            control=(0.1, 1))
    assert not isinstance(plan, str), plan
    informe = InformeMutacion(feature="F-981", alcance=_alcance(), sha_head="def",
                              mutantes_evaluados=plan.reevaluar + plan.control,
                              supervivientes=list(plan.reevaluar),
                              muertos=len(plan.control))
    informe = mutacion.componer_incremental(informe, plan)
    ruta = tmp_path / "e.json"

    escribir_estado(informe, ruta)

    estado = json.loads(ruta.read_text(encoding="utf-8"))
    previos = {e["huella"]: e for e in _estado()["evaluados"]}
    reutilizados = [e for e in estado["evaluados"] if e["como"] == "reutilizado"]
    assert len(reutilizados) == len(plan.reutilizados) > 0
    for entrada in reutilizados:
        assert entrada["asesinos"] == previos[entrada["huella"]]["asesinos"]
        assert entrada["segundos"] == previos[entrada["huella"]]["segundos"]
    assert estado["sorteo"] == "huella"


def test_f081_r10_un_reutilizado_de_un_estado_v1_no_tiene_asesinos(tmp_path: Path) -> None:
    plan = plan_incremental(_estado(version=1, sorteo=None), REGLA, SEMILLA, "critico",
                            _generados(), control=(0.1, 1))
    informe = InformeMutacion(feature="F-981", alcance=_alcance(), sha_head="def",
                              mutantes_evaluados=plan.reevaluar + plan.control,
                              supervivientes=list(plan.reevaluar),
                              muertos=len(plan.control))
    informe = mutacion.componer_incremental(informe, plan)

    escribir_estado(informe, tmp_path / "e.json")

    estado = json.loads((tmp_path / "e.json").read_text(encoding="utf-8"))
    reutilizados = [e for e in estado["evaluados"] if e["como"] == "reutilizado"]
    assert reutilizados and all(e["asesinos"] == [] for e in reutilizados)
    assert all(e["segundos"] is None for e in reutilizados)
    assert estado["sorteo"] == "rng"


# --- R23: la configuración no cambia ---------------------------------------------


def test_f081_r23_rigor_json_no_declara_nada_del_sorteo() -> None:
    texto = (PAYLOAD / "harness" / "rigor.json").read_text(encoding="utf-8")

    assert '"sorteo"' not in texto and '"huella"' not in texto
