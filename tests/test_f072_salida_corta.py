# tests/test_f072_salida_corta.py
"""F-072 · R11–R19 y R24: la salida corta de `harness/init.sh` (`ARNES_SALIDA=corta`).

Dos clases de ejecución, como en `test_f040_init_sh.py`:

- **El portero entero**, copia del `init.sh` del payload sobre un árbol mínimo en
  `tmp_path` con Python real, una suite en la raíz y un servicio con la suya. Las
  ejecuciones (larga, corta, valor inválido, árbol en rojo) corren a la vez, cada
  una en su árbol, y se reutilizan en todo el módulo.
- **Secciones extraídas** con un intérprete falso, para los casos que el árbol
  mínimo no puede provocar: un validador que falla (R17) y una suite de 60 líneas
  en verde y en rojo (R18).

Fuera del taller, un `init.sh` conservado sin la salida corta salta estos tests con
la instrucción de aceptar el diff (R24, D11): degradar a la salida larga es seguro.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from harness.tiempos import escalar_timeout

RAIZ = Path(__file__).resolve().parents[1]
INIT_SH = RAIZ / "harness" / "init.sh"
TALLER = RAIZ.parent
ES_EL_TALLER = (TALLER / "politica_ficheros.json").is_file()


def _texto() -> str:
    return INIT_SH.read_text(encoding="utf-8")


def _bash() -> str | None:
    ruta = shutil.which("bash")
    if ruta is None:
        return None
    if os.name == "nt" and "system32" in ruta.lower():
        return None  # el bash de WSL no ve las rutas de Windows igual
    return ruta


BASH = _bash()
necesita_bash = pytest.mark.skipif(BASH is None, reason="sin bash utilizable")

# --- R24: un init.sh conservado sin la salida corta se salta, sin rojo ----------

_INSTRUCCION = (
    "harness/init.sh no trae la salida corta de F-072 (ARNES_SALIDA=corta): se "
    "ignora la variable y sale la salida larga, que es seguro. Para tener el ahorro, "
    "al actualizar el arnés acepta los bloques de ARNES_SALIDA del diff de "
    "harness/init.sh"
)


def motivo_sin_salida_corta(texto: str, es_el_taller: bool) -> str | None:
    """La instrucción si un proyecto conservó un `init.sh` sin salida corta; si no, None.

    En el taller nunca se salta: allí el payload es el producto y su falta es un rojo.
    """
    if es_el_taller:
        return None
    partes = ("ARNES_SALIDA", "_suite_corta()", "SALIDA CORTA: ")
    return None if all(parte in texto for parte in partes) else _INSTRUCCION


_MOTIVO = motivo_sin_salida_corta(_texto(), ES_EL_TALLER)
con_salida_corta = pytest.mark.skipif(_MOTIVO is not None, reason=_MOTIVO or "")


def test_f072_r24_un_init_sh_conservado_se_salta_con_la_instruccion() -> None:
    viejo = "#!/usr/bin/env bash\nok() { :; }\n"

    motivo = motivo_sin_salida_corta(viejo, es_el_taller=False)

    assert motivo is not None
    assert "acepta" in motivo and "harness/init.sh" in motivo and "salida larga" in motivo


def test_f072_r24_en_el_taller_nunca_se_salta() -> None:
    assert motivo_sin_salida_corta("#!/usr/bin/env bash\n", es_el_taller=True) is None


def test_f072_r24_con_la_salida_corta_no_se_salta() -> None:
    texto = 'case "${ARNES_SALIDA:-}" in\n_suite_corta() {\necho "SALIDA CORTA: 1"\n'

    assert motivo_sin_salida_corta(texto, es_el_taller=False) is None


# --- El portero entero sobre un árbol mínimo ---------------------------------------

#: Las líneas que R11 deja fuera de la salida corta (tras quitar los colores).
OCULTAS = (
    "[OK] Python: ",
    "[OK] Existe ",
    "[OK] features.json válido",
    "[OK] BACKLOG.md al día",
    "[OK] harness/rigor.json y niveles declarados: válidos",
    "[OK] compileall: sin errores de sintaxis",
    "[OK] harness/servicios.json válido",
    "    niveles: ",          # detalle de `rigor --validar`
    "    1 servicio(s): ",    # detalle de `servicios --validar`
)

NUEVA = "COMPROBACIÓN NUEVA sin clasificar"
SEPARADOR = "-" * 40
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_DURACION = re.compile(r" in \d+(?:\.\d+)?s\b")  # «1 passed in 0.06s» cambia en cada ejecución
_PATRON_CORTA = re.compile(
    r"^SALIDA CORTA: (\d+) comprobaciones \[OK\] ocultas "
    r"\(la completa: bash harness/init\.sh\)$")


def _es_oculta(linea: str) -> bool:
    return linea.startswith(OCULTAS)


def _init_sh_de_prueba(texto: str) -> str:
    """El `init.sh` dado, forzado a Python y con una comprobación nueva sin clasificar."""
    texto = re.sub(r"^PROYECTO_PYTHON=\w+", "PROYECTO_PYTHON=1", texto, count=1, flags=re.MULTILINE)
    texto = re.sub(r"^REQUIERE_ENV=\d", "REQUIERE_ENV=1", texto, count=1, flags=re.MULTILINE)
    marca = "# --- 10. Rama actual"
    assert marca in texto
    return texto.replace(marca, f'ok "{NUEVA}"\n\n{marca}', 1)


def _arbol(base: Path, init_sh: str, rojo: bool = False) -> Path:
    """Un proyecto mínimo: ficheros del arnés, una suite en la raíz y un servicio."""
    shutil.copytree(RAIZ / "harness", base / "harness",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (base / "harness" / "init.sh").write_text(init_sh, encoding="utf-8", newline="\n")
    for ruta in ("CLAUDE.md", "CHECKPOINTS.md", "specs/SPECS.md", "progress/current.md",
                 "progress/history.md", "docs/ARCHITECTURE.md", "docs/CONVENTIONS.md", ".env"):
        (base / ruta).parent.mkdir(parents=True, exist_ok=True)
        (base / ruta).write_text("x\n", encoding="utf-8")
    estado = "blocked" if rojo else "todo"
    (base / "harness" / "features.json").write_text(json.dumps(
        {"features": [{"id": "F-001", "title": "x", "status": estado, "sdd": False}]}),
        encoding="utf-8")
    (base / "harness" / "servicios.json").write_text(
        '{"servicios": [{"nombre": "srv", "ruta": "srv", "lenguaje": "python"}]}\n',
        encoding="utf-8")
    for carpeta in ("tests", "srv/tests"):
        (base / carpeta).mkdir(parents=True)
        (base / carpeta / f"test_{carpeta.replace('/', '_')}.py").write_text(
            "def test_x():\n    assert True\n", encoding="utf-8")
    if rojo:
        (base / "CHECKPOINTS.md").unlink()
    subprocess.run([sys.executable, "harness/backlog.py"], cwd=base,
                   capture_output=True, check=True)
    return base


def _entorno(salida: str | None) -> dict[str, str]:
    entorno = {clave: valor for clave, valor in os.environ.items()
               if not clave.startswith(("ARNES_", "PYTEST_", "COV_CORE_"))}
    entorno["PATH"] = os.path.dirname(sys.executable) + os.pathsep + entorno.get("PATH", "")
    if salida is not None:
        entorno["ARNES_SALIDA"] = salida
    return entorno


def _ejecutar(arbol: Path, salida: str | None) -> tuple[int, list[str]]:
    proceso = subprocess.run(
        [BASH, "harness/init.sh"], cwd=arbol, capture_output=True,
        env=_entorno(salida), timeout=escalar_timeout(300), check=False,
    )
    crudo = (proceso.stdout + proceso.stderr).decode("utf-8", errors="replace")
    lineas = [_DURACION.sub(" in Ts", _ANSI.sub("", linea).rstrip("\r"))
              for linea in crudo.split("\n")]
    while lineas and not lineas[-1]:
        lineas.pop()
    return proceso.returncode, lineas


def _init_sh_de_dev() -> str | None:
    proceso = subprocess.run(
        ["git", "-C", str(TALLER), "show", "dev:arnes-base/harness/init.sh"],
        capture_output=True, check=False,
    )
    return proceso.stdout.decode("utf-8") if proceso.returncode == 0 else None


#: Cada ejecución: (árbol en rojo, ARNES_SALIDA, init.sh de dev en vez del payload).
EJECUCIONES = {
    "larga": (False, "larga", False),
    "corta": (False, "corta", False),
    "invalida": (False, "rara", False),
    "rojo_larga": (True, None, False),
    "rojo_corta": (True, "corta", False),
    "dev": (False, None, True),
}


@pytest.fixture(scope="module")
def salidas(tmp_path_factory: pytest.TempPathFactory) -> dict:
    if BASH is None:
        pytest.skip("sin bash utilizable")
    if _MOTIVO is not None:
        pytest.skip(_MOTIVO)
    de_dev = _init_sh_de_dev() if ES_EL_TALLER else None
    tareas = {}
    for nombre, (rojo, salida, usa_dev) in EJECUCIONES.items():
        if usa_dev and de_dev is None:
            continue
        texto = _init_sh_de_prueba(de_dev if usa_dev else _texto())
        tareas[nombre] = (_arbol(tmp_path_factory.mktemp(nombre), texto, rojo), salida)
    with ThreadPoolExecutor(max_workers=len(tareas)) as grupo:
        futuros = {nombre: grupo.submit(_ejecutar, arbol, salida)
                   for nombre, (arbol, salida) in tareas.items()}
        resultados = {nombre: futuro.result() for nombre, futuro in futuros.items()}
    resultados["arboles"] = {nombre: arbol for nombre, (arbol, _) in tareas.items()}
    return resultados


@necesita_bash
@con_salida_corta
def test_f072_r11_la_corta_no_imprime_los_ok_de_la_lista(salidas: dict) -> None:
    _, larga = salidas["larga"]
    _, corta = salidas["corta"]

    for prefijo in OCULTAS:
        assert any(linea.startswith(prefijo) for linea in larga), prefijo
        assert not any(linea.startswith(prefijo) for linea in corta), prefijo


@necesita_bash
@con_salida_corta
@pytest.mark.parametrize("par", [("larga", "corta"), ("rojo_larga", "rojo_corta")])
def test_f072_r12_la_corta_conserva_lo_que_importa(salidas: dict, par: tuple) -> None:
    _, larga = salidas[par[0]]
    _, corta = salidas[par[1]]
    importa = [
        linea for linea in larga
        if linea.startswith(("[KO]", "[AVISO]", "[OK] Arnés v", "[OK] PUERTA",
                             "[OK] CAPA E2E", "[OK] pytest", "[OK] servicio "))
        or " features, " in linea or linea == SEPARADOR or linea == larga[-1]
    ]

    assert len(importa) >= 10
    for linea in importa:
        assert linea in corta, linea


@necesita_bash
@con_salida_corta
def test_f072_r12_r13_un_ok_sin_clasificar_se_imprime(salidas: dict) -> None:
    _, corta = salidas["corta"]

    assert f"[OK] {NUEVA}" in corta


@necesita_bash
@con_salida_corta
@pytest.mark.parametrize("par", [("larga", "corta"), ("rojo_larga", "rojo_corta")])
def test_f072_r14_mismo_codigo_y_mismos_fallos(salidas: dict, par: tuple) -> None:
    codigo_larga, larga = salidas[par[0]]
    codigo_corta, corta = salidas[par[1]]

    assert codigo_larga == codigo_corta
    assert larga[-1] == corta[-1]
    assert sum(linea.startswith("[KO]") for linea in larga) == \
        sum(linea.startswith("[KO]") for linea in corta)


@necesita_bash
@con_salida_corta
def test_f072_r14_el_arbol_rojo_tiene_un_ko_y_un_aviso(salidas: dict) -> None:
    codigo, corta = salidas["rojo_corta"]

    assert codigo == 1
    assert "[KO] Falta CHECKPOINTS.md" in corta
    assert "[AVISO] Hay features en estado blocked: revisa progress/current.md" in corta
    assert corta[-1] == "1 comprobaciones fallidas. NO empieces a trabajar."


@necesita_bash
@con_salida_corta
@pytest.mark.parametrize("par", [("larga", "corta"), ("rojo_larga", "rojo_corta")])
def test_f072_r15_la_linea_cuenta_las_ocultas_antes_del_separador(
        salidas: dict, par: tuple) -> None:
    _, larga = salidas[par[0]]
    _, corta = salidas[par[1]]
    separador = corta.index(SEPARADOR)
    linea = _PATRON_CORTA.match(corta[separador - 1])

    assert linea, corta[separador - 1]
    assert int(linea.group(1)) == sum(_es_oculta(x) for x in larga)
    assert not any(x.startswith("SALIDA CORTA:") for x in larga)


@necesita_bash
@con_salida_corta
def test_f072_r16_un_valor_desconocido_avisa_y_sale_la_larga(salidas: dict) -> None:
    codigo_larga, larga = salidas["larga"]
    codigo, invalida = salidas["invalida"]
    avisos = [x for x in invalida if x.startswith("[AVISO]") and "ARNES_SALIDA" in x]

    assert len(avisos) == 1 and "rara" in avisos[0]
    assert codigo == codigo_larga
    assert [x for x in invalida if x not in avisos] == larga


@necesita_bash
@con_salida_corta
def test_f072_r18_la_corta_resume_las_suites_reales(salidas: dict) -> None:
    _, corta = salidas["corta"]
    arbol = salidas["arboles"]["corta"]
    resumenes = [x for x in corta if re.match(r"^    1 passed", x)]

    assert len(resumenes) == 2, corta  # la raíz y el servicio, una línea cada uno
    assert not any(x.startswith("tests") or "[100%]" in x for x in corta)
    for nombre in ("raiz", "srv"):
        log = arbol / ".arnes_cache" / f"pytest_{nombre}.log"
        assert "1 passed" in log.read_text(encoding="utf-8", errors="replace")


@necesita_bash
@con_salida_corta
def test_f072_r19_la_larga_es_la_de_la_version_anterior(salidas: dict) -> None:
    """La larga, igual línea a línea que la del `init.sh` de `dev` sobre el mismo árbol.

    Solo en la rama de F-072: después, otra feature puede cambiar la salida larga.
    """
    if "dev" not in salidas:
        pytest.skip("sin rama dev que comparar (fuera del taller o sin git)")
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-072-"):
        pytest.skip(f"solo en la rama de F-072 (la actual es {rama or 'ninguna'})")

    codigo, larga = salidas["larga"]
    codigo_dev, de_dev = salidas["dev"]
    diferencias = "\n".join(difflib.unified_diff(de_dev, larga, "dev", "payload", lineterm=""))

    assert codigo == codigo_dev
    assert larga == de_dev, diferencias


SECCIONES_INTACTAS = (
    "tests/test_f040_init_sh.py",
    "tests/test_f063_init_sh.py",
    "tests/test_init_sh_estados.py",
    "tests/test_cache_suites_init_sh.py",
    "tests/test_f059_estado.py",
)


def test_f072_r19_los_tests_de_seccion_no_se_tocan() -> None:
    """Solo en la rama de F-072: los tests que extraen secciones pasan sin tocarse."""
    if not ES_EL_TALLER:
        pytest.skip("el diff contra dev es del taller")
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-072-"):
        pytest.skip(f"solo en la rama de F-072 (la actual es {rama or 'ninguna'})")
    proceso = subprocess.run(
        ["git", "-C", str(TALLER), "diff", "--name-only", "dev", "--",
         *(f"arnes-base/{ruta}" for ruta in SECCIONES_INTACTAS)],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        pytest.skip(f"sin rama dev que comparar: {proceso.stderr.strip()}")

    assert proceso.stdout.strip() == ""


# --- Secciones extraídas con un intérprete falso (R17 y R18) -----------------------

_PRELUDIO = (
    "set -u\nFALLOS=0\nOCULTOS=0\nRAMA_BASE=dev\nSALTAR_SUITES=0\nSIN_CACHE=0\nVERDE=\nNC=\n"
    'warn() { printf "[AVISO] %s\\n" "$1"; }\n'
    'ko()   { printf "[KO] %s\\n" "$1"; FALLOS=$((FALLOS + 1)); }\n'
)

#: Intérprete falso: a `import coverage` y `--shell` contesta 0 en silencio; a lo
#: demás, el texto de SALIDA_FALSA (con CRLF, como Python en Windows) y CODIGO_FALSO.
_FALSO = (
    "#!/bin/bash\n"
    'case "$*" in\n'
    '    *"import coverage"*|*--shell*) exit 0 ;;\n'
    "esac\n"
    "printf '%b' \"$SALIDA_FALSA\"\n"
    'exit "$CODIGO_FALSO"\n'
)


def _funcion(texto: str, nombre: str) -> str:
    """La definición de una función de `init.sh`, de su cabecera a su `}` de columna 0."""
    encontrada = re.search(rf"^{re.escape(nombre)}\(\) \{{.*?^\}}\n", texto, re.DOTALL | re.MULTILINE)
    assert encontrada, f"init.sh no define {nombre}()"
    return encontrada.group(0)


def _seccion(inicio: str, fin: str) -> str:
    texto = _texto()
    desde = texto.index(inicio)
    return texto[desde:texto.index(fin, desde)]


def _con_falso(tmp_path: Path, seccion: str, salida: str, codigo: int,
               corta: bool = True) -> str:
    texto = _texto()
    (tmp_path / "pyfalso").write_text(_FALSO, encoding="utf-8", newline="\n")
    funciones = "".join(_funcion(texto, nombre) for nombre in (
        "ok", "_ocultar_detalle", "_imprimir_detalle", "_suite_corta"))
    guion = (_PRELUDIO + f"SALIDA_CORTA={1 if corta else 0}\n" + funciones
             + 'ES_PYTHON=1\nPY="bash ./pyfalso"\n'
             + seccion + 'echo "FALLOS=$FALLOS OCULTOS=$OCULTOS"\n')
    fichero = tmp_path / "seccion.sh"
    fichero.write_text(guion, encoding="utf-8", newline="\n")
    proceso = subprocess.run(
        [BASH, fichero.name], cwd=tmp_path, capture_output=True,
        env={**os.environ, "SALIDA_FALSA": salida, "CODIGO_FALSO": str(codigo)},
        timeout=escalar_timeout(120), check=False,
    )
    return (proceso.stdout + proceso.stderr).decode("utf-8", errors="replace")


@necesita_bash
@con_salida_corta
@pytest.mark.parametrize("codigo", [0, 1])
def test_f072_r11_r17_el_detalle_de_rigor_solo_si_falla(tmp_path: Path, codigo: int) -> None:
    seccion = _seccion("# --- 3b.", "# --- 4.")

    salida = _con_falso(tmp_path, seccion, "detalle del validador\\r\\n", codigo)

    if codigo == 0:
        assert "detalle del validador" not in salida
        assert "FALLOS=0 OCULTOS=2" in salida
    else:
        assert "detalle del validador" in salida
        assert salida.index("detalle del validador") < salida.index("[KO] harness/rigor.json")
        assert "FALLOS=1 OCULTOS=0" in salida


@necesita_bash
@con_salida_corta
@pytest.mark.parametrize("codigo", [0, 1])
def test_f072_r11_r17_el_detalle_de_servicios_solo_si_falla(
        tmp_path: Path, codigo: int) -> None:
    (tmp_path / "harness").mkdir()
    (tmp_path / "harness" / "servicios.json").write_text("{}", encoding="utf-8")
    seccion = _seccion("# --- 7 bis.", "# --- 7b.")

    salida = _con_falso(tmp_path, seccion, "    1 servicio(s): x (python)\\r\\n", codigo)

    if codigo == 0:
        assert "servicio(s)" not in salida
        assert "FALLOS=0 OCULTOS=2" in salida
    else:
        assert "    1 servicio(s): x (python)" in salida
        assert "[KO] harness/servicios.json" in salida
        assert "FALLOS=1 OCULTOS=0" in salida


_SESENTA = "".join(f"linea {n}\\r\\n" for n in range(1, 60)) + "== 7 passed in 0.5s ==\\r\\n"


@necesita_bash
@con_salida_corta
def test_f072_r18_suite_en_verde_una_linea_y_el_log(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    seccion = _seccion("# --- 7. Tests", "# --- 7 bis.")

    salida = _con_falso(tmp_path, seccion, _SESENTA, 0)

    assert "    == 7 passed in 0.5s ==\n" in salida
    assert "linea 59" not in salida
    assert "[OK] pytest en verde (con medición de cobertura)" in salida
    assert "FALLOS=0" in salida
    log = (tmp_path / ".arnes_cache" / "pytest_raiz.log").read_bytes()
    assert b"linea 1\r\n" in log and b"== 7 passed in 0.5s ==" in log


@necesita_bash
@con_salida_corta
def test_f072_r18_suite_en_rojo_las_40_ultimas_y_la_ruta(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    seccion = _seccion("# --- 7. Tests", "# --- 7 bis.")

    salida = _con_falso(tmp_path, seccion, _SESENTA, 1)

    assert "linea 21" in salida and "linea 20\r" not in salida and "linea 20\n" not in salida
    assert ".arnes_cache/pytest_raiz.log" in salida
    assert "[KO] pytest en rojo" in salida
    assert "FALLOS=1" in salida


@necesita_bash
@con_salida_corta
def test_f072_r18_en_larga_la_suite_imprime_como_siempre(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    seccion = _seccion("# --- 7. Tests", "# --- 7 bis.")

    salida = _con_falso(tmp_path, seccion, _SESENTA, 0, corta=False)

    assert "linea 1\r\n" in salida and "linea 59" in salida
    assert not (tmp_path / ".arnes_cache").exists()


#: Intérprete falso de un servicio con la caché servida y `ejecutar_siempre`.
_FALSO_SERVICIO = (
    "#!/bin/bash\n"
    'case "$*" in\n'
    '    *--validar*) exit 0 ;;\n'
    '    *--shell*) printf "srv|srv|python|%s|\n" "$PWD/pyservicio"; exit 0 ;;\n'
    '    *harness.cache_suites*) printf "SERVIR|2026-12-07\nSIEMPRE|tests/test_x.py\n"; exit 0 ;;\n'
    "esac\n"
    "printf '%b' \"$SALIDA_FALSA\"\n"
    'exit "$CODIGO_FALSO"\n'
)


@necesita_bash
@con_salida_corta
@pytest.mark.parametrize("codigo", [0, 1])
def test_f072_r18_ejecutar_siempre_con_la_cache_servida(tmp_path: Path, codigo: int) -> None:
    (tmp_path / "harness").mkdir()
    (tmp_path / "harness" / "servicios.json").write_text("{}", encoding="utf-8")
    (tmp_path / "srv" / "tests").mkdir(parents=True)
    falso = tmp_path / "pyservicio"
    falso.write_text(_FALSO_SERVICIO, encoding="utf-8", newline="\n")
    falso.chmod(0o755)
    texto = _texto()
    funciones = "".join(_funcion(texto, nombre) for nombre in (
        "ok", "_ocultar_detalle", "_imprimir_detalle", "_suite_corta"))
    guion = (_PRELUDIO + "SALIDA_CORTA=1\n" + funciones + 'PY="bash ./pyservicio"\n'
             + _seccion("# --- 7 bis.", "# --- 7b.") + 'echo "FALLOS=$FALLOS"\n')
    (tmp_path / "seccion.sh").write_text(guion, encoding="utf-8", newline="\n")
    proceso = subprocess.run(
        [BASH, "seccion.sh"], cwd=tmp_path, capture_output=True,
        env={**os.environ, "SALIDA_FALSA": _SESENTA, "CODIGO_FALSO": str(codigo)},
        timeout=escalar_timeout(120), check=False,
    )
    salida = (proceso.stdout + proceso.stderr).decode("utf-8", errors="replace")

    assert (tmp_path / ".arnes_cache" / "pytest_srv_siempre.log").is_file(), salida
    if codigo == 0:
        assert "    == 7 passed in 0.5s ==\n" in salida and "linea 59" not in salida
        assert "ejecutar_siempre: 1 rutas en verde" in salida and "FALLOS=0" in salida
    else:
        assert "linea 21" in salida and ".arnes_cache/pytest_srv_siempre.log" in salida
        assert "ejecutar_siempre en rojo" in salida and "FALLOS=1" in salida
