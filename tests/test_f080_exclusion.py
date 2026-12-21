# tests/test_f080_exclusion.py
"""F-080 · La campaña deja fuera los tests del arnés, y solo donde debe.

R10-R18 (motor) y R19-R20 (informe). Las órdenes de pytest se capturan con un
doble de `subprocess.run`: nada de esto lanza una suite de verdad. Sin
exclusiones, cada orden tiene que ser exactamente la de antes de F-080.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from harness import manifiesto as manifiesto_mod
from harness import mapa_tests, mutacion
from harness.alcance import Alcance
from harness.manifiesto import (
    MOTIVO_NO_CABE,
    MOTIVO_SIN_MANIFIESTO,
    RUTA_MANIFIESTO,
    calcular_exclusion,
    hash_normalizado,
)
from harness.mutacion import (
    ARGUMENTOS_LINEA_BASE,
    EjecutorPytest,
    InformeMutacion,
    _resolver_indeterminado,
    clave_de_mapa,
    ejecutor_para,
)
from harness.mutacion_paralela import fabrica_de_ejecutores
from harness.servicios import Servicio, cargar_servicios

PAYLOAD = Path(__file__).resolve().parents[1]
TALLER = PAYLOAD.parent

es_el_taller = pytest.mark.skipif(
    not (TALLER / "politica_ficheros.json").is_file()
    or not (TALLER / "harness" / "servicios.json").is_file(),
    reason="el servicios.json del taller solo existe en el taller",
)

EXCLUIDOS = ("tests/test_f001_a.py", "tests/test_f002_b.py")
IGNORES = ["--ignore=tests/test_f001_a.py", "--ignore=tests/test_f002_b.py"]
ARGUMENTOS = ["-x", "-q", "--tb=no", "-p", "no:cacheprovider"]
#: F-081 (R8): el juicio de un mutante añade `-rf`; la validación sin mutar, no.
JUICIO = [*ARGUMENTOS, "-rf"]


@pytest.fixture
def ordenes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[list[str]]:
    """Órdenes que lanzaría `EjecutorPytest.correr`, sin lanzar nada."""
    capturadas: list[list[str]] = []

    def _run(orden: list[str], **_kw: object) -> subprocess.CompletedProcess:
        capturadas.append(list(orden))
        return subprocess.CompletedProcess(orden, 0, b"", b"")

    monkeypatch.setattr(mutacion.subprocess, "run", _run)
    monkeypatch.setattr(mutacion, "prefijo_pycache", lambda _raiz: str(tmp_path / "pyc"))
    return capturadas


def _ejecutor(excluidos: tuple[str, ...] = ()) -> EjecutorPytest:
    return EjecutorPytest(raiz=".", ejecutable="py", ruta="tests", excluidos=excluidos)


# --- R10 · línea base, juicio, revalidación e indeterminados ---------------------


def test_f080_r10_la_linea_base_no_recoge_los_tests_del_arnes(ordenes) -> None:
    _ejecutor(EXCLUIDOS).linea_base(10)

    assert ordenes == [["py", "-m", "pytest", *ARGUMENTOS_LINEA_BASE, *IGNORES, "tests"]]


def test_f080_r10_juzgar_con_la_suite_entera_tampoco(ordenes) -> None:
    ejecutor = _ejecutor(EXCLUIDOS)
    ejecutor.juzgar(10)
    ejecutor.ejecutar(10)

    esperada = ["py", "-m", "pytest", *JUICIO, *IGNORES, "tests"]
    assert ordenes == [esperada, esperada], "la revalidación es `juzgar` con la suite entera"


def test_f080_r10_resolver_un_indeterminado_tampoco(ordenes) -> None:
    _resolver_indeterminado(_ejecutor(EXCLUIDOS), 10)

    assert ordenes == [["py", "-m", "pytest", *ARGUMENTOS_LINEA_BASE, *IGNORES, "tests"]]


def test_f080_r10_sin_ruta_acotada_tambien_se_excluye(ordenes) -> None:
    EjecutorPytest(raiz=".", ejecutable="py", excluidos=EXCLUIDOS).juzgar(10)

    assert ordenes == [["py", "-m", "pytest", *JUICIO, *IGNORES]]


def test_f080_r10_el_mapa_no_recoge_los_tests_del_arnes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    capturadas: list[list[str]] = []

    def _run(orden: list[str], **_kw: object) -> subprocess.CompletedProcess:
        if "--version" in orden:
            return subprocess.CompletedProcess(orden, 0, "Coverage.py, version 7.16.0", "")
        capturadas.append(list(orden))
        return subprocess.CompletedProcess(orden, 1, b"", b"")

    monkeypatch.setattr(mapa_tests.subprocess, "run", _run)
    monkeypatch.setattr(mutacion, "prefijo_pycache", lambda _raiz: str(tmp_path / "pyc"))

    mapa_tests.medir(_ejecutor(EXCLUIDOS), ["pkg/mod.py"], 10)
    mapa_tests.medir(_ejecutor(), ["pkg/mod.py"], 10)

    con, sin = capturadas
    assert con[-5:] == [*IGNORES, "-p", "arnes_contextos", "tests"]
    assert sin[-4:] == [*ARGUMENTOS_LINEA_BASE[-1:], "-p", "arnes_contextos", "tests"]
    assert not [a for a in sin if a.startswith("--ignore")]


def test_f080_r10_un_doble_sin_exclusion_sigue_midiendo_el_mapa() -> None:
    """`medir` usa `getattr` con `()` por defecto: los dobles de antes valen."""
    assert mutacion.EjecutorPytest(raiz=".").argumentos_de_exclusion() == ()


# --- R14 · sin exclusiones, las órdenes de siempre --------------------------------


def test_f080_r14_sin_exclusiones_las_ordenes_son_las_de_antes(ordenes) -> None:
    ejecutor = EjecutorPytest(raiz=".", ejecutable="py", ruta="tests")
    ejecutor.linea_base(10)
    ejecutor.juzgar(10)
    ejecutor.juzgar_subconjunto(("tests/test_x.py::test_a",), 10)

    assert ordenes == [
        ["py", "-m", "pytest", *ARGUMENTOS_LINEA_BASE, "tests"],
        ["py", "-m", "pytest", *JUICIO, "tests"],
        ["py", "-m", "pytest", *JUICIO, "tests/test_x.py::test_a"],
    ]
    assert ejecutor.excluidos == ()


# --- R16 · subconjuntos y tope de la orden ---------------------------------------


def test_f080_r16_los_subconjuntos_no_llevan_exclusiones(ordenes) -> None:
    ejecutor = _ejecutor(EXCLUIDOS)
    ejecutor.juzgar_subconjunto(("tests/test_x.py::test_a",), 10)
    ejecutor.subconjunto_verde(("tests/test_x.py::test_a",), 10)

    juicio = ["py", "-m", "pytest", *JUICIO, "tests/test_x.py::test_a"]
    validacion = ["py", "-m", "pytest", *ARGUMENTOS, "tests/test_x.py::test_a"]
    assert ordenes == [juicio, validacion]


def test_f080_r16_si_no_caben_en_la_orden_no_se_excluye_nada(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    texto = "def test_x():\n    pass\n"
    entradas = {}
    for numero in range(5):
        ruta = f"tests/test_f{numero:03d}_largo.py"
        (tmp_path / "tests").mkdir(exist_ok=True)
        (tmp_path / ruta).write_text(texto, encoding="utf-8")
        entradas[ruta] = {"categoria": "arnes_puro",
                          "sha256": hash_normalizado(texto.encode("utf-8"))}
    (tmp_path / "harness").mkdir()
    (tmp_path / RUTA_MANIFIESTO).write_text(
        json.dumps({"version_manifiesto": 1, "version_arnes": "1.11.0", "ficheros": entradas}),
        encoding="utf-8",
    )
    assert len(calcular_exclusion(tmp_path, ["pkg/mod.py"], False).excluidos) == 5

    monkeypatch.setattr(
        manifiesto_mod, "cabe_en_orden", lambda ids: mapa_tests.cabe_en_orden(ids, tope=60)
    )
    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], False)

    assert exclusion.excluidos == ()
    assert exclusion.motivo == MOTIVO_NO_CABE.format(n=5)


def test_f080_r10_ignore_de_una_ruta_inexistente_es_inocuo_con_pytest_real(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """design.md §10: en un worktree puede faltar un test excluido, y su
    `--ignore` no debe romper la suite. Con pytest de verdad, no con un doble."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
    argumentos = ("-q", "-p", "no:cacheprovider")
    # O5 del review: la caché de bytecode, dentro de tmp_path y no en %TEMP%.
    monkeypatch.setattr(mutacion, "prefijo_pycache", lambda _raiz: str(tmp_path / "pyc"))

    def _correr(excluidos: tuple[str, ...]) -> mutacion.ResultadoSuite:
        ejecutor = EjecutorPytest(raiz=str(tmp_path), ejecutable=sys.executable,
                                  ruta="tests", excluidos=excluidos)
        return ejecutor.correr(120, argumentos=argumentos)

    inexistente = _correr(("tests/test_no_existe.py",))
    assert inexistente.codigo == 0, inexistente.salida
    assert "1 passed" in inexistente.salida
    # Y el `--ignore` de verdad se aplica cuando la ruta existe: sin tests, rc 5.
    assert _correr(("tests/test_a.py",)).codigo == 5


# --- R12 y R13 · los servicios no excluyen; el taller tampoco ----------------------


def test_f080_r12_solo_el_ejecutor_de_la_raiz_excluye(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    servicios = [Servicio(nombre="api", ruta="services/api", lenguaje="python")]

    raiz = ejecutor_para("pkg/mod.py", servicios, str(tmp_path), excluidos=EXCLUIDOS)
    servicio = ejecutor_para("services/api/app.py", servicios, str(tmp_path),
                             excluidos=EXCLUIDOS)

    assert raiz.excluidos == EXCLUIDOS
    assert servicio.excluidos == ()
    assert ejecutor_para("pkg/mod.py", servicios, str(tmp_path)).excluidos == ()


def test_f080_r12_la_fabrica_paralela_tambien(tmp_path: Path) -> None:
    servicios = [Servicio(nombre="api", ruta="services/api", lenguaje="python")]
    fabrica = fabrica_de_ejecutores(servicios, str(tmp_path), excluidos=EXCLUIDOS)

    assert fabrica("pkg/mod.py", str(tmp_path)).excluidos == EXCLUIDOS
    assert fabrica("services/api/app.py", str(tmp_path)).excluidos == ()
    assert fabrica_de_ejecutores(servicios, str(tmp_path))("pkg/mod.py", str(tmp_path)).excluidos == ()


@es_el_taller
def test_f080_r13_en_el_taller_ninguna_campana_excluye() -> None:
    servicios = cargar_servicios(raiz=str(TALLER))
    mutado = "arnes-base/harness/mutacion.py"

    exclusion = calcular_exclusion(TALLER, [mutado, "arnes-base/harness/manifiesto.py"], False)
    ejecutor = ejecutor_para(mutado, servicios, str(TALLER), excluidos=("tests/test_x.py",))

    assert exclusion.excluidos == ()
    assert exclusion.motivo is not None
    assert ejecutor.excluidos == (), "el ejecutor del servicio `arnes-base` no excluye nunca"
    assert Path(ejecutor.raiz).name == "arnes-base"


@es_el_taller
def test_f080_r13_el_informe_del_taller_dice_ninguno_y_por_que(tmp_path: Path) -> None:
    """T10 (O1 del review): la campaña de F-080 la juzga el motor del portero,
    anterior a F-080, y su informe no tiene la fila. Lo que diría el motor del
    payload sobre el taller, con el alcance real de la feature: «ninguno —» y el
    motivo de R14 mientras el portero no tenga manifiesto (R11 si lo tuviera)."""
    alcance = [f"arnes-base/harness/{nombre}.py"
               for nombre in ("manifiesto", "mapa_tests", "mutacion", "mutacion_paralela")]

    exclusion = calcular_exclusion(TALLER, alcance, False)
    texto = _texto(_informe_con(exclusion), tmp_path)

    motivo = (MOTIVO_SIN_MANIFIESTO if not (TALLER / RUTA_MANIFIESTO).is_file()
              else manifiesto_mod.MOTIVO_TOCA_EL_ARNES.format(fichero=alcance[0]))
    assert exclusion.excluidos == ()
    assert exclusion.motivo == motivo
    assert f"| Tests del arnés excluidos | ninguno — {motivo} |" in texto
    assert mutacion.anuncio_de_exclusion(exclusion) == (
        f"Tests del arnés: se corren todos; ninguno — {motivo}."
    )


# --- R17 · identidad y clave del mapa ----------------------------------------------


def test_f080_r17_sin_exclusiones_identidad_y_clave_de_siempre() -> None:
    ejecutor = EjecutorPytest(raiz=".", ejecutable="py", ruta="tests")

    assert ejecutor.identidad() == (str(Path.cwd()), "py", "tests")
    assert clave_de_mapa(ejecutor, ".") == (".", "py", "tests")


def test_f080_r17_con_exclusiones_otra_identidad_y_otro_mapa() -> None:
    sin = EjecutorPytest(raiz=".", ejecutable="py", ruta="tests")
    con = _ejecutor(EXCLUIDOS)
    otra = _ejecutor(EXCLUIDOS[:1])

    assert len({sin.identidad(), con.identidad(), otra.identidad()}) == 3
    assert len({clave_de_mapa(sin, "."), clave_de_mapa(con, "."), clave_de_mapa(otra, ".")}) == 3
    assert con.identidad() == _ejecutor(EXCLUIDOS).identidad()


# --- R15, R14 y R17 · el CLI calcula la exclusión una vez y la pasa ------------------


TEST_DEL_ARNES = "from harness import alcance\n\n\ndef test_x():\n    assert alcance\n"


def _anfitrion(tmp_path: Path, con_manifiesto: bool = True) -> Path:
    raiz = tmp_path / "anfitrion"
    (raiz / "harness").mkdir(parents=True)
    (raiz / "harness" / "init.sh").write_text("RAMA_BASE=dev\n", encoding="utf-8")
    (raiz / "tests").mkdir()
    (raiz / "tests" / "test_f001_a.py").write_text(TEST_DEL_ARNES, encoding="utf-8")
    (raiz / "tests" / "test_propio.py").write_text("def test_y():\n    pass\n", encoding="utf-8")
    if con_manifiesto:
        (raiz / RUTA_MANIFIESTO).write_text(json.dumps({
            "version_manifiesto": 1, "version_arnes": "1.11.0",
            "ficheros": {"tests/test_f001_a.py": {
                "categoria": "arnes_puro",
                "sha256": hash_normalizado(TEST_DEL_ARNES.encode("utf-8"))}},
        }), encoding="utf-8")
    return raiz


@pytest.fixture
def cli(monkeypatch: pytest.MonkeyPatch) -> list[tuple[tuple, dict]]:
    llamadas: list[tuple[tuple, dict]] = []
    alcance = Alcance(feature="F-080", origen="rama", ref_diff=("dev", "x"),
                      lineas={"pkg/mod.py": {1}})

    def _campania(alc: Alcance, *args: object, **kwargs: object) -> InformeMutacion:
        llamadas.append((args, dict(kwargs)))
        return InformeMutacion(feature=alc.feature, alcance=alc, generados=1)

    monkeypatch.setattr("harness.mutacion.alcance_de_feature", lambda *_a, **_k: alcance)
    monkeypatch.setattr("harness.mutacion.rama_base_configurada", lambda *_a, **_k: "dev")
    monkeypatch.setattr("harness.mutacion.ejecutar_campania", _campania)
    monkeypatch.setattr("harness.mutacion_paralela.ejecutar_campania_paralela", _campania)
    return llamadas


def _excluidos_pasados(llamada: tuple[tuple, dict], workers: str) -> tuple[str, ...]:
    args, kwargs = llamada
    if workers == "1":
        return args[0].excluidos  # type: ignore[attr-defined]
    return kwargs["excluidos"]  # type: ignore[return-value]


@pytest.mark.parametrize("workers", ["1", "2"])
def test_f080_r10_el_cli_calcula_y_pasa_la_exclusion(
    cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, workers: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(_anfitrion(tmp_path))

    mutacion.main(["--feature", "F-080", "--workers", workers,
                   "--salida", str(tmp_path / "a.md")])

    assert [_excluidos_pasados(llamada, workers) for llamada in cli] == [
        ("tests/test_f001_a.py",)
    ]
    assert "1 ficheros (manifiesto v1.11.0)" in capsys.readouterr().out


@pytest.mark.parametrize("workers", ["1", "2"])
def test_f080_r15_con_tests_del_arnes_no_excluye(
    cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, workers: str,
) -> None:
    monkeypatch.chdir(_anfitrion(tmp_path))

    mutacion.main(["--feature", "F-080", "--workers", workers, "--con-tests-del-arnes",
                   "--salida", str(tmp_path / "a.md")])

    assert [_excluidos_pasados(llamada, workers) for llamada in cli] == [()]


@pytest.mark.parametrize("workers", ["1", "2"])
def test_f080_r14_sin_manifiesto_lo_dice_y_no_aborta(
    cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, workers: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(_anfitrion(tmp_path, con_manifiesto=False))

    codigo = mutacion.main(["--feature", "F-080", "--workers", workers,
                            "--salida", str(tmp_path / "a.md")])

    assert codigo == 0
    assert [_excluidos_pasados(llamada, workers) for llamada in cli] == [()]
    assert MOTIVO_SIN_MANIFIESTO in capsys.readouterr().out


def test_f080_r12_el_cli_en_serie_con_servicios_excluye_solo_en_la_raiz(
    cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Con `servicios.json` y un worker, el ejecutor sale de `factoria` fichero a
    fichero: la raíz tiene que excluir y el servicio no (cambio 3 del review)."""
    raiz = _anfitrion(tmp_path)
    (raiz / "services" / "api" / "tests").mkdir(parents=True)
    (raiz / "harness" / "servicios.json").write_text(json.dumps({"servicios": [
        {"nombre": "api", "ruta": "services/api", "lenguaje": "python"},
    ]}), encoding="utf-8")
    monkeypatch.chdir(raiz)

    mutacion.main(["--feature", "F-080", "--workers", "1",
                   "--salida", str(tmp_path / "a.md")])

    [(_args, kwargs)] = cli
    ejecutor_de = kwargs["ejecutor_de"]
    assert ejecutor_de is not None, "con servicios, la serie elige ejecutor por fichero"
    assert ejecutor_de("pkg/mod.py").excluidos == ("tests/test_f001_a.py",)  # type: ignore[operator]
    assert ejecutor_de("services/api/app.py").excluidos == ()  # type: ignore[operator]


def test_f080_r15_la_opcion_existe_y_no_esta_por_defecto() -> None:
    assert mutacion._analizar_argumentos(["--feature", "F-080"]).con_tests_del_arnes is False
    assert mutacion._analizar_argumentos(
        ["--feature", "F-080", "--con-tests-del-arnes"]
    ).con_tests_del_arnes is True


# --- R18 · la exclusión es solo de la campaña -----------------------------------------


@pytest.mark.parametrize(
    "fichero", ["harness/init.sh", "harness/cobertura.py", "harness/cache_suites.py"]
)
def test_f080_r18_init_cobertura_y_cache_corren_tests_entero(fichero: str) -> None:
    texto = (PAYLOAD / fichero).read_text(encoding="utf-8")

    for marca in ("manifiesto", "ARNES_MANIFIESTO", "--ignore", "tests_del_arnes", "excluidos"):
        assert marca not in texto, f"{fichero} nombra `{marca}`"


# --- R19 y R20 · el informe (T5) -------------------------------------------------------


def _informe_con(exclusion: object, **campos: object) -> InformeMutacion:
    alcance = Alcance(feature="F-080", origen="rama", ref_diff=("dev", "x"),
                      lineas={"pkg/mod.py": {1}})
    informe = InformeMutacion(feature="F-080", alcance=alcance, generados=1, workers=1)
    informe.tests_del_arnes = exclusion  # type: ignore[assignment]
    for clave, valor in campos.items():
        setattr(informe, clave, valor)
    return informe


def _texto(informe: InformeMutacion, tmp_path: Path, nombre: str = "i.md") -> str:
    ruta = tmp_path / nombre
    mutacion.escribir_informe(informe, ruta)
    return ruta.read_text(encoding="utf-8")


EXCLUSION = manifiesto_mod.Exclusion(
    excluidos=EXCLUIDOS,
    no_excluidos={"tests/test_f003_c.py": manifiesto_mod.NO_EXCLUIDO_CONTENIDO,
                  "tests/test_f004_d.py": "importa `pkg` del alcance"},
    version_arnes="1.11.0",
)


def test_f080_r19_informe_fila_con_excluidos(tmp_path: Path) -> None:
    texto = _texto(_informe_con(EXCLUSION), tmp_path)
    totales = texto.split("## Totales", 1)[1].split("\n## ", 1)[0]

    assert "| Tests del arnés excluidos | 2 ficheros (manifiesto v1.11.0) |" in totales


@pytest.mark.parametrize(
    "motivo",
    [manifiesto_mod.MOTIVO_SIN_MANIFIESTO, manifiesto_mod.MOTIVO_APAGADA,
     manifiesto_mod.MOTIVO_TOCA_EL_ARNES.format(fichero="harness/mutacion.py"),
     manifiesto_mod.MOTIVO_NO_CABE.format(n=900), manifiesto_mod.MOTIVO_NINGUNO,
     manifiesto_mod.MOTIVO_VERSION.format(version="2"),
     manifiesto_mod.MOTIVO_ILEGIBLE.format(error="x")],
)
def test_f080_r19_informe_fila_sin_excluidos_dice_el_motivo(tmp_path: Path, motivo: str) -> None:
    exclusion = manifiesto_mod.Exclusion(excluidos=(), motivo=motivo)
    texto = _texto(_informe_con(exclusion), tmp_path)

    assert f"| Tests del arnés excluidos | ninguno — {motivo} |" in texto


def test_f080_r19_informe_seccion_sin_excluidos_pero_con_no_excluidos(tmp_path: Path) -> None:
    """Superviviente de T10 (`lineas +=` -> `-=`): hay manifiesto, pero ningún
    test cumple las cuatro condiciones; la sección lo dice y lista por qué."""
    exclusion = manifiesto_mod.Exclusion(
        excluidos=(), motivo=manifiesto_mod.MOTIVO_NINGUNO, version_arnes="1.11.0",
        no_excluidos={"tests/test_f004_d.py": "importa `pkg` del alcance"},
    )
    texto = _texto(_informe_con(exclusion), tmp_path)

    assert f"No se excluye ninguno: {manifiesto_mod.MOTIVO_NINGUNO}." in texto
    assert "- `tests/test_f004_d.py` — importa `pkg` del alcance" in texto


def test_f080_r15_el_anuncio_distingue_si_se_excluye_o_no() -> None:
    """Superviviente de T10 (`if exclusion.excluidos` negado): lo que la campaña
    dice por pantalla antes de medir, con y sin exclusiones."""
    assert mutacion.anuncio_de_exclusion(EXCLUSION) == (
        "Tests del arnés: 2 ficheros (manifiesto v1.11.0) fuera de la línea base, "
        "el mapa y la suite entera (--con-tests-del-arnes los vuelve a correr)."
    )
    sin = manifiesto_mod.Exclusion(excluidos=(), motivo=MOTIVO_SIN_MANIFIESTO)
    assert mutacion.anuncio_de_exclusion(sin) == (
        f"Tests del arnés: se corren todos; ninguno — {MOTIVO_SIN_MANIFIESTO}."
    )


def test_f080_r19_informe_seccion_con_excluidos_y_no_excluidos(tmp_path: Path) -> None:
    texto = _texto(_informe_con(EXCLUSION), tmp_path)
    seccion = texto.split("## Tests del arnés", 1)[1].split("\n## ", 1)[0]

    assert "- `tests/test_f001_a.py`" in seccion and "- `tests/test_f002_b.py`" in seccion
    assert "- `tests/test_f003_c.py` — contenido distinto del manifiesto" in seccion
    assert "- `tests/test_f004_d.py` — importa `pkg` del alcance" in seccion
    assert "--con-tests-del-arnes" in seccion


def test_f080_r19_informe_sin_dato_sale_como_antes(tmp_path: Path) -> None:
    texto = _texto(_informe_con(None), tmp_path)

    assert "Tests del arnés" not in texto


def test_f080_r19_informe_comando_de_con_la_opcion() -> None:
    apagada = manifiesto_mod.Exclusion(excluidos=(), motivo=manifiesto_mod.MOTIVO_APAGADA)

    assert mutacion.comando_de(_informe_con(apagada)).endswith(" --con-tests-del-arnes")
    assert "--con-tests-del-arnes" not in mutacion.comando_de(_informe_con(EXCLUSION))
    assert "--con-tests-del-arnes" not in mutacion.comando_de(_informe_con(None))


def test_f080_r19_informe_igual_en_serie_y_en_paralelo(tmp_path: Path) -> None:
    serie = _informe_con(EXCLUSION, workers=1, segundos=10.0,
                         segundos_linea_base={".": 3.0}, timeout_efectivo=120)
    paralela = _informe_con(EXCLUSION, workers=2, segundos=6.0,
                            segundos_linea_base={".": 5.0}, timeout_efectivo=150)

    a = mutacion.lineas_comparables(_texto(serie, tmp_path, "a.md"))
    b = mutacion.lineas_comparables(_texto(paralela, tmp_path, "b.md"))

    assert a == b
    assert "| Tests del arnés excluidos | 2 ficheros (manifiesto v1.11.0) |" in a


@pytest.mark.parametrize("seleccion", [None, "desactivada", "activa"])
def test_f080_r20_informe_como_se_juzgo_dice_lo_del_timeout(
    tmp_path: Path, seleccion: str | None
) -> None:
    texto = _texto(_informe_con(EXCLUSION, seleccion=seleccion), tmp_path)
    seccion = texto.split("## Cómo se juzgó", 1)[1].split("\n## ", 1)[0]

    assert texto.count("## Cómo se juzgó") == 1
    assert "sin los tests del arnés" in seccion
    assert "timeout" in seccion and "línea base" in seccion


def test_f080_r20_informe_sin_exclusion_no_lo_dice(tmp_path: Path) -> None:
    exclusion = manifiesto_mod.Exclusion(excluidos=(), motivo=MOTIVO_SIN_MANIFIESTO)
    texto = _texto(_informe_con(exclusion, seleccion="desactivada"), tmp_path)

    assert "sin los tests del arnés" not in texto


@pytest.mark.parametrize("workers", ["1", "2"])
def test_f080_r19_informe_del_cli_lleva_la_fila_y_el_comando(
    cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, workers: str,
) -> None:
    monkeypatch.chdir(_anfitrion(tmp_path))

    mutacion.main(["--feature", "F-080", "--workers", workers,
                   "--salida", str(tmp_path / "a.md")])
    mutacion.main(["--feature", "F-080", "--workers", workers, "--con-tests-del-arnes",
                   "--salida", str(tmp_path / "b.md")])

    con = (tmp_path / "a.md").read_text(encoding="utf-8")
    sin = (tmp_path / "b.md").read_text(encoding="utf-8")
    assert "| Tests del arnés excluidos | 1 ficheros (manifiesto v1.11.0) |" in con
    assert "| Tests del arnés excluidos | ninguno — apagada con `--con-tests-del-arnes` |" in sin
    assert sin.splitlines()[3].split("`")[1].endswith(" --con-tests-del-arnes")
    assert not con.splitlines()[3].split("`")[1].endswith(" --con-tests-del-arnes")
