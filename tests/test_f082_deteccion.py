# tests/test_f082_deteccion.py
"""F-082 · R2–R4 y R8: qué ficheros son interfaz y de quién es cada uno.

Repositorio git de juguete en `tmp_path`: nunca el git ni el `servicios.json`
del anfitrión (estos tests viajan a los proyectos; lección de F-074 y F-076).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from harness import e2e
from harness.servicios import NOMBRE_RAIZ

E2E_MINIMO = {"url_base": "http://localhost:8000", "rutas_ui": ["**"]}


def _git(raiz: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(raiz), "-c", "user.name=Arnes",
         "-c", "user.email=arnes@ejemplo.invalid", "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True,
    )


def _repo(tmp_path: Path, versionados: list[str], sueltos: tuple[str, ...] = ()) -> Path:
    raiz = tmp_path / "repo"
    for relativa in [*versionados, *sueltos]:
        fichero = raiz / relativa
        fichero.parent.mkdir(parents=True, exist_ok=True)
        fichero.write_text("<p>\n", encoding="utf-8")
    _git(raiz, "init", "-q", "-b", "dev")
    _git(raiz, "add", "--", *versionados)
    _git(raiz, "commit", "-q", "-m", "inicio")
    return raiz


def _declarar(raiz: Path, datos: dict) -> None:
    fichero = raiz / "harness" / "servicios.json"
    fichero.parent.mkdir(parents=True, exist_ok=True)
    fichero.write_text(json.dumps(datos), encoding="utf-8")


# --- R2: extensiones y exclusiones -------------------------------------------

DE_UI = [
    "web/index.html", "web/viejo.htm", "web/base.jinja", "web/b.jinja2", "web/c.j2",
    "front/App.vue", "front/Boton.svelte", "front/Lista.jsx", "front/Tabla.tsx",
    "MAYUS.HTML", "con espacio/ñandú.html",
]
NO_UI = [
    "app.py", "README.md", "front/main.ts", "front/estilo.css", "datos.json",
    "tests/fixture.html", "svc/tests/plantilla.html", "harness/x.html", "specs/a.html",
    "progress/b.html", "docs/c.html", ".claude/d.html", "htmlcov/index.html",
    "node_modules/pkg/e.html",
]


def test_f082_r2_extensiones_de_ui_y_exclusiones_por_segmento(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, DE_UI + NO_UI)

    assert e2e.ficheros_ui_versionados(str(raiz)) == sorted(DE_UI)


def test_f082_r2_las_constantes_de_la_spec() -> None:
    assert set(e2e.EXTENSIONES_UI) == {
        ".html", ".htm", ".jinja", ".jinja2", ".j2", ".vue", ".svelte", ".jsx", ".tsx"}
    assert set(e2e.DIRECTORIOS_SIN_UI) == {
        "harness", "specs", "progress", "docs", "tests", ".claude", "htmlcov",
        "node_modules"}


def test_f082_r2_un_fichero_sin_versionar_no_cuenta(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, ["web/index.html"], sueltos=("web/nueva.html", "salidas/x.html"))

    assert e2e.ficheros_ui_versionados(str(raiz)) == ["web/index.html"]


def test_f082_r2_un_segmento_parecido_no_excluye(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, ["mis_tests/a.html", "testsuite/b.html", "web/docs.html"])

    assert e2e.ficheros_ui_versionados(str(raiz)) == [
        "mis_tests/a.html", "testsuite/b.html", "web/docs.html"]


# --- R3: sin git, lista vacía ------------------------------------------------


def test_f082_r3_fuera_de_un_repositorio_lista_vacia(tmp_path: Path) -> None:
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text("<p>\n", encoding="utf-8")

    assert e2e.ficheros_ui_versionados(str(tmp_path)) == []


@pytest.mark.parametrize("error", [OSError("sin git"), FileNotFoundError("git"),
                                   UnicodeDecodeError("utf-8", b"", 0, 1, "x")],
                         ids=["oserror", "sin ejecutable", "unicode"])
def test_f082_r3_un_git_que_lanza_da_lista_vacia(tmp_path: Path, error: Exception) -> None:
    def git(_args: list[str]) -> str:
        raise error

    assert e2e.ficheros_ui_versionados(str(tmp_path), git=git) == []


# --- R4: agrupación por dueño ------------------------------------------------


def _monorepo(tmp_path: Path, raiz_declara: dict | None = None) -> Path:
    raiz = _repo(tmp_path, [
        "front/b.html", "front/a.html", "front/app.py", "api/correo.html",
        "admin/c.vue", "plantillas/z.html", "plantillas/r.html", "front/tests/t.html",
    ])
    _declarar(raiz, {**(raiz_declara or {}), "servicios": [
        {"nombre": "front", "ruta": "front", "lenguaje": "otro"},
        {"nombre": "api", "ruta": "api", "lenguaje": "python",
         "e2e_no_aplica": "plantillas de correo"},
        {"nombre": "admin", "ruta": "admin", "lenguaje": "python", "e2e": E2E_MINIMO},
    ]})
    return raiz


def test_f082_r4_dueños_sin_declarar_con_cuenta_y_primero(tmp_path: Path) -> None:
    raiz = _monorepo(tmp_path)

    assert e2e.ui_sin_declarar(str(raiz)) == [
        ("front", 2, "front/a.html"),
        (e2e.DUENO_RAIZ, 2, "plantillas/r.html"),
    ]


@pytest.mark.parametrize("declara", [{"e2e": E2E_MINIMO}, {"e2e_no_aplica": "informes"}],
                         ids=["e2e", "no aplica"])
def test_f082_r4_la_raiz_declarada_no_sale(tmp_path: Path, declara: dict) -> None:
    raiz = _monorepo(tmp_path, declara)

    assert e2e.ui_sin_declarar(str(raiz)) == [("front", 2, "front/a.html")]


def test_f082_r4_sin_declaracion_todo_es_de_la_raiz(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, ["web/plantillas/b.html", "web/plantillas/a.html"])

    assert e2e.ui_sin_declarar(str(raiz)) == [(e2e.DUENO_RAIZ, 2, "web/plantillas/a.html")]


def test_f082_r4_sin_ui_lista_vacia(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, ["app.py", "tests/fixture.html"])

    assert e2e.ui_sin_declarar(str(raiz)) == []


def test_f082_r4_el_dueño_raiz_no_es_el_nombre_reservado() -> None:
    assert e2e.DUENO_RAIZ == "raíz"
    assert e2e.DUENO_RAIZ != NOMBRE_RAIZ


# --- R8: el servicio implícito de la raíz ------------------------------------


def test_f082_r8_servicios_con_e2e_incluye_la_raiz(tmp_path: Path) -> None:
    raiz = _monorepo(tmp_path, {"e2e": {"url_base": "http://localhost:9000",
                                        "rutas_ui": ["plantillas/**"]}})

    con_e2e = e2e.servicios_con_e2e(str(raiz))

    assert [s.nombre for s in con_e2e] == ["admin", NOMBRE_RAIZ]
    implicito = con_e2e[-1]
    assert (implicito.ruta, implicito.lenguaje, implicito.venv) == (".", "python", None)
    assert implicito.e2e.url_base == "http://localhost:9000"
    assert implicito.e2e.rutas_ui == ("plantillas/**",)


def test_f082_r8_sin_e2e_en_la_raiz_solo_los_declarados(tmp_path: Path) -> None:
    raiz = _monorepo(tmp_path, {"e2e_no_aplica": "informes"})

    assert [s.nombre for s in e2e.servicios_con_e2e(str(raiz))] == ["admin"]


def test_f082_r8_mono_proyecto_con_lista_vacia(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, ["web/index.html"])
    _declarar(raiz, {"servicios": [], "e2e": E2E_MINIMO})

    assert [s.nombre for s in e2e.servicios_con_e2e(str(raiz))] == [NOMBRE_RAIZ]
    assert e2e.ui_sin_declarar(str(raiz)) == []
