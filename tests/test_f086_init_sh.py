# tests/test_f086_init_sh.py
"""F-086 · R14–R15: la sección «Modelos por rol» de `harness/init.sh`.

Se ejecuta la sección real con bash y Python real sobre un proyecto desechable
(`tmp_path`), patrón de `test_f063_init_sh.py`: el paquete `harness` se importa
del payload por `PYTHONPATH` y el `harness/` desechable solo trae los datos.
Las funciones `ok`, `_ocultar_detalle` e `_imprimir_detalle` son las de
`init.sh`, así que la salida corta (R15) se prueba con su lista real.

`init.sh` es `adaptado`: un proyecto que conserve el suyo no tiene la sección y
estos tests se saltan con la instrucción, sin rojo (la suite no vigila el
desajuste; lo hace esta sección, D2).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from harness.tiempos import escalar_timeout

RAIZ = Path(__file__).resolve().parents[1]
INIT_SH = RAIZ / "harness" / "init.sh"
CABECERA = "# --- 4 bis. Modelos por rol"
SIGUIENTE = "# --- 5."

OK = "[OK] modelos por rol: frontmatter válido para la configuración"
AVISO = "[AVISO] MODELOS POR ROL: "


def _bash() -> str | None:
    ruta = shutil.which("bash")
    if ruta is None:
        return None
    if os.name == "nt" and "system32" in ruta.lower():
        return None  # el bash de WSL no ve las rutas de Windows igual
    return ruta


BASH = _bash()
_TEXTO = INIT_SH.read_text(encoding="utf-8")

#: `ARNES_F086_FORZAR=1` ejecuta los tests aunque la sección falte: es como se
#: obtuvo la traza de la fase RED antes de escribirla.
_SIN_SECCION = CABECERA not in _TEXTO and not os.environ.get("ARNES_F086_FORZAR")
pytestmark = [
    pytest.mark.skipif(BASH is None, reason="sin bash utilizable"),
    pytest.mark.skipif(_SIN_SECCION, reason=(
        "harness/init.sh adaptado sin la sección «Modelos por rol» (F-086): para el "
        "aviso de modelos desajustados, acepta esa sección del diff de harness/init.sh"
    )),
]


def _seccion() -> str:
    if CABECERA not in _TEXTO:
        return ""
    inicio = _TEXTO.index(CABECERA)
    return _TEXTO[inicio:_TEXTO.index(SIGUIENTE, inicio)]


def _funcion(nombre: str) -> str:
    encontrada = re.search(rf"^{re.escape(nombre)}\(\) \{{.*?^\}}\n", _TEXTO,
                           re.DOTALL | re.MULTILINE)
    assert encontrada, f"init.sh no define {nombre}()"
    return encontrada.group(0)


def _proyecto(tmp_path: Path, spec_author: str = "claude-fable-5-2", local: object = None,
              agentes: bool = True, modulo: bool = True) -> Path:
    (tmp_path / "harness").mkdir(parents=True)
    shutil.copy(RAIZ / "harness" / "consumo.json", tmp_path / "harness" / "consumo.json")
    if modulo:
        shutil.copy(RAIZ / "harness" / "modelos.py", tmp_path / "harness" / "modelos.py")
    if agentes:
        carpeta = tmp_path / ".claude" / "agents"
        carpeta.mkdir(parents=True)
        for rol in ("leader", "spec-author", "implementer", "reviewer", "qa-e2e"):
            modelo = spec_author if rol == "spec-author" else "claude-opus-5-5"
            (carpeta / f"{rol}.md").write_text(
                f"---\nname: {rol}\nmodel: {modelo}\neffort: high\n---\nCuerpo.\n",
                encoding="utf-8", newline="\n")
    if local is not None:
        (tmp_path / "harness" / "modelos.local.json").write_text(
            json.dumps(local), encoding="utf-8")
    return tmp_path


def _ejecutar(cwd: Path, corta: bool = False, python: bool = True) -> str:
    preludio = (
        "set -u\nFALLOS=0\nOCULTOS=0\n"
        f"SALIDA_CORTA={1 if corta else 0}\nVERDE=\nNC=\n"
        'warn() { printf "[AVISO] %s\\n" "$1"; }\n'
        'ko()   { printf "[KO] %s\\n" "$1"; FALLOS=$((FALLOS + 1)); }\n'
    )
    funciones = "".join(_funcion(n) for n in ("ok", "_ocultar_detalle", "_imprimir_detalle"))
    py = f'PY="{Path(sys.executable).as_posix()}"\n' if python else 'PY=""\n'
    guion = preludio + funciones + py + _seccion() + 'echo "FALLOS=$FALLOS OCULTOS=$OCULTOS"\n'
    fichero = cwd / "seccion.sh"
    fichero.write_text(guion, encoding="utf-8", newline="\n")
    proceso = subprocess.run(
        [BASH, fichero.name], cwd=cwd, capture_output=True, timeout=escalar_timeout(120),
        check=False, env={**os.environ, "PYTHONPATH": str(RAIZ)},
    )
    fichero.unlink()
    return (proceso.stdout + proceso.stderr).decode("utf-8", errors="replace").replace("\r", "")


# --- R14: las cuatro salidas de `--comprobar` ------------------------------------------


def test_f086_r14_la_seccion_va_tras_la_3b() -> None:
    assert _TEXTO.index("# --- 3b.") < _TEXTO.index(CABECERA) < _TEXTO.index(SIGUIENTE)


def test_f086_r14_coinciden_ok(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path))

    assert OK in salida, salida
    assert "[AVISO]" not in salida
    assert "FALLOS=0 OCULTOS=0" in salida


def test_f086_r14_desajuste_aviso_con_detalle_y_orden_sin_fallo(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path, spec_author="claude-opus-5-5"))

    assert OK not in salida
    assert f"{AVISO}spec-author: frontmatter claude-opus-5-5, configuración claude-fable-5-2" \
        in salida, salida
    assert f"{AVISO}motivo probable" in salida and "restaura los de serie" in salida
    assert f"{AVISO}arreglo: python -m harness.modelos --aplicar" in salida
    assert "[KO]" not in salida and "FALLOS=0" in salida


def test_f086_r14_configuracion_invalida_aviso_sin_fallo(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path, local={"modelos": {"spec-author": "fable"}}))

    assert f"{AVISO}configuración inválida: harness/modelos.local.json" in salida, salida
    assert "alias" in salida and "claude-fable-5-2" in salida
    assert "[KO]" not in salida and "FALLOS=0" in salida


def test_f086_r14_sin_agentes_na(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path, agentes=False))

    assert f"{AVISO}N/A (no hay .claude/agents/)" in salida, salida
    assert "FALLOS=0" in salida


def test_f086_r14_sin_modulo_na(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path, modulo=False))

    assert f"{AVISO}N/A (sin harness/modelos.py)" in salida, salida
    assert "FALLOS=0" in salida


def test_f086_r14_sin_python_na(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path), python=False)

    assert f"{AVISO}N/A (sin Python)" in salida, salida
    assert "FALLOS=0" in salida


# --- R15: salida corta -------------------------------------------------------------------


def test_f086_r15_en_corta_el_ok_se_oculta(tmp_path: Path) -> None:
    salida = _ejecutar(_proyecto(tmp_path), corta=True)

    assert "[OK]" not in salida, salida
    assert "FALLOS=0 OCULTOS=1" in salida


def test_f086_r15_en_corta_el_aviso_sale_igual(tmp_path: Path) -> None:
    larga = _ejecutar(_proyecto(tmp_path / "a", spec_author="claude-opus-5-5"))
    corta = _ejecutar(_proyecto(tmp_path / "b", spec_author="claude-opus-5-5"), corta=True)

    avisos = [linea for linea in larga.splitlines() if linea.startswith("[AVISO]")]
    assert len(avisos) == 3
    assert [linea for linea in corta.splitlines() if linea.startswith("[AVISO]")] == avisos
