# tests/test_f082_estado.py
"""F-082 · R10–R15: la línea `CAPA E2E` avisa de la UI sin declarar y admite la raíz.

Repositorio git de juguete en `tmp_path`, con su rama de feature: nunca el git,
el `features.json` ni el `servicios.json` del anfitrión (estos tests viajan a
los proyectos). La ejecución de `--feature` usa un comando de juguete que
escribe un junit verde: sin red ni navegador.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from harness import e2e
from harness.servicios import BloqueE2E, Servicio

RAMA = "feature/F-900-x"
PY = Path(sys.executable).as_posix()

RIGOR = {
    "nivel_por_defecto": "estandar",
    "cobertura": {"umbral_lineas_cambiadas": 80},
    "niveles": {
        "estandar": {"fase_red": True, "cobertura": True, "mutacion": False,
                     "informativas": ["e2e"]},
        "exigente": {"fase_red": True, "cobertura": True, "mutacion": True, "e2e": True},
        "express": {"fase_red": False, "cobertura": False, "mutacion": False},
    },
}
WEB_E2E = {"url_base": "http://localhost:8000", "rutas_ui": ["web/**"]}
SUFIJO_FIN = (': declara "e2e" o "e2e_no_aplica": "<motivo>" en harness/servicios.json '
              '(GUIA_INSTALACION.md, «Declarar la capa e2e»)')

#: Comando de juguete: escribe un junit verde donde dice `ARNES_E2E_SALIDA`.
VERDE = """\
import os
from pathlib import Path
salida = Path(os.environ["ARNES_E2E_SALIDA"])
(salida / "junit.xml").write_text(
    '<testsuites><testsuite name="t" tests="1">'
    '<testcase classname="tests_e2e.test_a" name="test_f900_r1_portada"/>'
    '</testsuite></testsuites>', encoding="utf-8")
"""


def _git(raiz: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(raiz), "-c", "user.name=Arnes",
         "-c", "user.email=arnes@ejemplo.invalid", "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True,
    )


def _escribir(raiz: Path, relativa: str, texto: str) -> None:
    fichero = raiz / relativa
    fichero.parent.mkdir(parents=True, exist_ok=True)
    fichero.write_text(texto, encoding="utf-8", newline="\n")


def _proyecto(tmp_path: Path, declaracion: dict | None = None, ui: tuple[str, ...] = (
        "web/plantillas/b.html", "web/plantillas/a.html"),
        rigor: str = "estandar", status: str = "in_progress",
        rama: str | None = RAMA) -> Path:
    raiz = tmp_path / "proyecto"
    features = {"features": [{"id": "F-900", "title": "t", "status": status, "sdd": True,
                              "rigor": rigor, "branch": RAMA}]}
    _escribir(raiz, "harness/features.json", json.dumps(features))
    _escribir(raiz, "harness/rigor.json", json.dumps(RIGOR))
    if declaracion is not None:
        _escribir(raiz, "harness/servicios.json", json.dumps(declaracion))
    _escribir(raiz, "app.py", "x = 1\n")
    for relativa in ui:
        _escribir(raiz, relativa, "<p>\n")
    _git(raiz, "init", "-q", "-b", "dev")
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", "inicio")
    if rama:
        _git(raiz, "checkout", "-q", "-b", rama)
    return raiz


def _cambiar(raiz: Path, *relativas: str) -> None:
    for relativa in relativas:
        _escribir(raiz, relativa, "cambio\n")
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", "F-900: cambio")


def _estado(raiz: Path, capsys) -> tuple[int, str]:
    codigo = e2e.main(["--estado", "--base", "dev", "--raiz", str(raiz)])
    salida = capsys.readouterr()
    return codigo, salida.out + salida.err


# --- R10: el sufijo y el código 3 --------------------------------------------


def test_f082_r10_sufijo_exacto_y_aviso(tmp_path: Path, capsys) -> None:
    raiz = _proyecto(tmp_path)
    _cambiar(raiz, "app.py")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 3
    assert salida.endswith(
        " · UI SIN DECLARAR: raíz (2 ficheros, p. ej. web/plantillas/a.html)"
        + SUFIJO_FIN + "\n"), salida
    assert salida.startswith("CAPA E2E: N/A (sin harness/servicios.json"), salida
    assert salida.count("\n") == 1


def test_f082_r10_varios_dueños_separados_por_punto_y_coma(tmp_path: Path, capsys) -> None:
    declaracion = {"servicios": [
        {"nombre": "front", "ruta": "front", "lenguaje": "otro"},
        {"nombre": "admin", "ruta": "admin", "lenguaje": "otro"}]}
    raiz = _proyecto(tmp_path, declaracion,
                     ui=("front/x.vue", "admin/a.html", "admin/b.html", "informe.html"))
    _cambiar(raiz, "app.py")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 3
    assert ("UI SIN DECLARAR: front (1 fichero, p. ej. front/x.vue); "
            "admin (2 ficheros, p. ej. admin/a.html); "
            "raíz (1 fichero, p. ej. informe.html)" + SUFIJO_FIN) in salida, salida


def test_f082_r10_el_ko_gana(tmp_path: Path, capsys) -> None:
    declaracion = {"servicios": [
        {"nombre": "web", "ruta": "web", "lenguaje": "python",
         "e2e": {"url_base": "http://localhost:8000", "rutas_ui": ["ui/**"]}}]}
    raiz = _proyecto(tmp_path, declaracion, ui=("plantillas/a.html",), rigor="exigente")
    _cambiar(raiz, "web/ui/pagina.html")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 1
    assert salida.startswith("CAPA E2E: KO (no existe progress/e2e_F-900.md"), salida
    assert "UI SIN DECLARAR: raíz (1 fichero, p. ej. plantillas/a.html)" in salida


def test_f082_r10_la_declaracion_rota_no_lleva_sufijo(tmp_path: Path, capsys) -> None:
    raiz = _proyecto(tmp_path, {"servicios": [], "e2e": WEB_E2E, "e2e_no_aplica": "x"})
    _cambiar(raiz, "app.py")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 1
    assert salida.startswith("CAPA E2E: KO (") and "UI SIN DECLARAR" not in salida, salida


# --- R11: el prefijo es el de la 1.12.0 --------------------------------------


def test_f082_r11_la_linea_es_la_de_hoy_mas_el_sufijo(tmp_path: Path, capsys) -> None:
    callada = _proyecto(tmp_path / "a", {"servicios": [], "e2e_no_aplica": "informes"})
    sin_declarar = _proyecto(tmp_path / "b", {"servicios": []})
    for raiz in (callada, sin_declarar):
        _cambiar(raiz, "app.py")

    codigo_hoy, linea_hoy = _estado(callada, capsys)
    codigo, linea = _estado(sin_declarar, capsys)

    assert codigo_hoy == 0 and codigo == 3
    assert linea_hoy.startswith("CAPA E2E: N/A ("), linea_hoy
    assert linea == linea_hoy.rstrip("\n") + (
        " · UI SIN DECLARAR: raíz (2 ficheros, p. ej. web/plantillas/a.html)"
        + SUFIJO_FIN + "\n")


# --- R12: también sin feature en curso ---------------------------------------


@pytest.mark.parametrize(("status", "rama"), [("todo", None), ("done", RAMA)],
                         ids=["rama dev", "feature cerrada"])
def test_f082_r12_aviso_sin_feature_en_curso(tmp_path: Path, capsys, status, rama) -> None:
    raiz = _proyecto(tmp_path, status=status, rama=rama)

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 3
    assert salida.startswith("CAPA E2E: N/A (sin feature en curso"), salida
    assert "UI SIN DECLARAR: raíz (2 ficheros" in salida


# --- R13: sin UI o con todo declarado, la línea de la 1.12.0 ----------------


def test_f082_r13_sin_ui_la_linea_de_siempre(tmp_path: Path, capsys) -> None:
    raiz = _proyecto(tmp_path, {"servicios": []}, ui=("tests/fixture.html",))
    _cambiar(raiz, "app.py")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 0
    assert salida.startswith("CAPA E2E: N/A (ningún servicio declara el bloque e2e")
    assert "UI SIN DECLARAR" not in salida and salida.count("\n") == 1


def test_f082_r13_todo_declarado_la_linea_de_siempre(tmp_path: Path, capsys) -> None:
    declaracion = {"e2e_no_aplica": "informes", "servicios": [
        {"nombre": "front", "ruta": "front", "lenguaje": "python", "e2e": WEB_E2E},
        {"nombre": "correo", "ruta": "correo", "lenguaje": "otro",
         "e2e_no_aplica": "plantillas de correo"}]}
    raiz = _proyecto(tmp_path, declaracion,
                     ui=("front/a.html", "correo/b.html", "informe.html"))
    _cambiar(raiz, "app.py")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 0
    assert salida == ("CAPA E2E: N/A (F-900 ni toca rutas_ui ni su spec marca "
                      "requisitos (capa: e2e))\n")


# --- R14: los N/A nombran las dos vías ---------------------------------------


@pytest.mark.parametrize("declaracion", [None, {"servicios": []}],
                         ids=["sin fichero", "sin bloque"])
def test_f082_r14_los_na_nombran_servicio_y_raiz(tmp_path: Path, capsys, declaracion) -> None:
    raiz = _proyecto(tmp_path, declaracion, ui=())
    _cambiar(raiz, "app.py")

    codigo, salida = _estado(raiz, capsys)
    codigo_ejecucion = e2e.main(["--feature", "F-900", "--raiz", str(raiz)])
    ejecucion = capsys.readouterr().out

    assert (codigo, codigo_ejecucion) == (0, 0)
    for texto in (salida, ejecucion):
        assert texto.startswith("CAPA E2E: N/A (")
        assert "servicio" in texto and "objeto raíz" in texto, texto
        assert "declara el proyecto como servicio" not in texto


def test_f082_r14_la_incoherencia_nombra_las_dos_vias(tmp_path: Path, capsys) -> None:
    raiz = _proyecto(tmp_path, {"servicios": []}, ui=())
    _escribir(raiz, "specs/F-900-x/requirements.md",
              "# R\n\n- **R1.** La portada carga. (capa: e2e)\n")

    codigo = e2e.main(["--feature", "F-900", "--raiz", str(raiz)])

    assert codigo == 4
    error = capsys.readouterr().err
    assert "R1" in error and "objeto raíz" in error, error


# --- R15: la raíz con `e2e` es un servicio más --------------------------------


def _raiz_con_e2e(tmp_path: Path) -> Path:
    script = tmp_path / "verde.py"
    script.write_text(VERDE, encoding="utf-8")
    bloque = {**WEB_E2E, "comando": f'"{PY}" "{script.as_posix()}"'}
    return _proyecto(tmp_path, {"servicios": [], "e2e": bloque}, ui=("web/index.html",))


def test_f082_r15_estado_y_ejecucion_con_la_raiz(tmp_path: Path, capsys) -> None:
    raiz = _raiz_con_e2e(tmp_path)
    _cambiar(raiz, "web/index.html")

    codigo, salida = _estado(raiz, capsys)
    assert codigo == 3
    assert salida.startswith("CAPA E2E: AVISO (informativa, no bloquea): no existe "
                             "progress/e2e_F-900.md; toca UI: web/index.html"), salida

    assert e2e.main(["--feature", "F-900", "--raiz", str(raiz)]) == 0
    assert "CAPA E2E [raiz]: VERDE" in capsys.readouterr().out
    resumen = (raiz / "progress" / "e2e_F-900.md").read_text(encoding="utf-8")
    assert "| Resultado global | VERDE |" in resumen
    assert "| raiz | pytest-playwright |" in resumen

    codigo, salida = _estado(raiz, capsys)
    assert codigo == 0
    assert salida.startswith("CAPA E2E: OK (progress/e2e_F-900.md: resultado global VERDE")


def test_f082_r15_feature_con_servicio_raiz(tmp_path: Path, capsys) -> None:
    raiz = _raiz_con_e2e(tmp_path)

    codigo = e2e.main(["--feature", "F-900", "--servicio", "raiz", "--raiz", str(raiz)])

    assert codigo == 0
    assert "CAPA E2E [raiz]: VERDE" in capsys.readouterr().out


def test_f082_r15_plantilla_para_la_raiz(tmp_path: Path, capsys) -> None:
    raiz = _raiz_con_e2e(tmp_path)

    codigo = e2e.main(["--plantilla", "--servicio", "raiz", "--raiz", str(raiz)])

    assert codigo == 0
    assert (raiz / "tests_e2e" / "conftest.py").is_file()
    assert "copiado: tests_e2e/conftest.py" in capsys.readouterr().out


def test_f082_r15_las_rutas_ui_de_la_raiz_no_capturan_las_de_un_servicio() -> None:
    raiz = Servicio(nombre="raiz", ruta=".", lenguaje="python",
                    e2e=BloqueE2E(url_base="http://localhost:8000", rutas_ui=("**",)))
    admin = Servicio(nombre="admin", ruta="admin", lenguaje="otro")
    ficheros = ["admin/x.html", "web/y.html", "z.html"]

    assert e2e.ficheros_de_ui(ficheros, [raiz], [admin, raiz]) == ["web/y.html", "z.html"]
    assert e2e.ficheros_de_ui(ficheros, [raiz]) == ["admin/x.html", "web/y.html", "z.html"]


def test_f082_r15_estado_en_monorepo_con_raiz(tmp_path: Path, capsys) -> None:
    declaracion = {"e2e": {"url_base": "http://localhost:8000", "rutas_ui": ["**"]},
                   "servicios": [{"nombre": "api", "ruta": "api", "lenguaje": "otro",
                                  "e2e_no_aplica": "solo JSON"}]}
    raiz = _proyecto(tmp_path, declaracion, ui=())
    _cambiar(raiz, "api/rutas.py")

    codigo, salida = _estado(raiz, capsys)

    assert codigo == 0
    assert salida.startswith("CAPA E2E: N/A (F-900 ni toca rutas_ui"), salida
