# tests/test_f013_textos.py
"""F-013 · R22–R25: el encaje de `python -m harness.consumo` en el arnés.

Los textos se comparan aplanados (una frase puede partirse en dos líneas). La
política, la guía y el diff contra `dev` son del taller: fuera de él, esos tests
se saltan.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
TALLER = RAIZ.parent
LEADER = RAIZ / ".claude" / "agents" / "leader.md"
SETTINGS = RAIZ / ".claude" / "settings.json"
POLITICA = TALLER / "politica_ficheros.json"
COMANDO_LINEA = "python -m harness.consumo --feature F-XXX --linea"

es_el_taller = pytest.mark.skipif(
    not POLITICA.is_file(),
    reason="la política, la guía y el diff contra dev son del taller, no del proyecto",
)


def _plano(texto: str) -> str:
    return " ".join(texto.split())


# --- R22: la línea Consumo de la PARADA 2 y la allowlist ----------------------------


def _plantilla_parada_2() -> str:
    texto = LEADER.read_text(encoding="utf-8")
    inicio = texto.index("# Resumen final · F-XXX (PARADA 2)")
    return texto[inicio:texto.index("```", inicio)]


def test_f013_r22_la_parada_2_lleva_la_linea_consumo() -> None:
    plantilla = _plano(_plantilla_parada_2())

    assert f"**Consumo:** la línea de `{COMANDO_LINEA}`" in plantilla
    assert "`progress/history.md`" in plantilla.split("**Consumo:**", 1)[1].split("**", 1)[0]


def test_f013_r22_la_linea_consumo_va_tras_lo_verificado() -> None:
    plantilla = _plantilla_parada_2()

    assert (plantilla.index("**Verificado (cifras reales):**")
            < plantilla.index("**Consumo:**")
            < plantilla.index("**Fuera de alcance:**"))


def test_f013_r22_la_allowlist_permite_medir_el_consumo() -> None:
    allow = json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]["allow"]

    assert "Bash(python -m harness.consumo*)" in allow


# --- R23: la política de ficheros del instalador ------------------------------------


@es_el_taller
def test_f013_r23_el_local_de_precios_es_estado_del_proyecto() -> None:
    politica = json.loads(POLITICA.read_text(encoding="utf-8"))

    assert "harness/consumo.local.json" in politica["estado_del_proyecto"]
    assert "harness/**" in politica["arnes_puro"]
    for categoria in ("excluidos", "adaptado", "estado_del_proyecto"):
        for ruta in ("harness/consumo.py", "harness/consumo.json"):
            assert ruta not in politica[categoria], (categoria, ruta)


# --- R24: lo que no cambia ------------------------------------------------------------

NO_CAMBIAN = (
    "instalar_arnes.ps1",
    "arnes-base/harness/init.sh",
    "arnes-base/CHECKPOINTS.md",
    "arnes-base/CLAUDE.md",
)


@es_el_taller
def test_f013_r24_ficheros_que_no_cambian_frente_a_dev() -> None:
    """Solo en la rama de F-013: después, otra feature puede cambiarlos con razón."""
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-013-"):
        pytest.skip(f"solo en la rama de F-013 (la actual es {rama or 'ninguna'})")
    proceso = subprocess.run(
        ["git", "-C", str(TALLER), "diff", "--name-only", "dev", "--", *NO_CAMBIAN],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        pytest.skip(f"sin rama dev que comparar: {proceso.stderr.strip()}")

    assert proceso.stdout.strip() == ""


# --- R25: la versión 1.14.0 y su entrada en la guía ------------------------------------

GUIA = TALLER / "GUIA_INSTALACION.md"
TITULO = "## Medir el consumo de tokens (1.14.0, "


def test_f013_r25_version_1_14_0() -> None:
    texto = (RAIZ / "harness" / "VERSION").read_text(encoding="utf-8")

    # F-041 publica la 1.15.0: la 1.14.0 deja de ser la vigente, no de existir.
    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 14, 0)


def _entrada() -> str:
    texto = GUIA.read_text(encoding="utf-8")
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    return _plano(texto[inicio:siguiente if siguiente != -1 else None]).replace("**", "")


@es_el_taller
def test_f013_r25_una_entrada_con_la_fecha_de_version() -> None:
    texto = GUIA.read_text(encoding="utf-8")

    # Fecha de publicación de la 1.14.0; desde F-041 `VERSION` lleva la de la 1.15.0.
    assert texto.count(TITULO) == 1
    assert f"{TITULO}2026-12-06)" in texto


@es_el_taller
def test_f013_r25_la_entrada_dice_lo_que_hay_que_saber() -> None:
    entrada = _entrada()

    for frase in (
        "### Medir el consumo",
        "estimación a precio de lista",
        "cota inferior",
        "cleanupPeriodDays",
        "borra los transcripts",
        "harness/consumo.local.json",
        "fecha_precios",
        "(F-013)",
    ):
        assert frase in entrada, frase


@es_el_taller
def test_f013_r25_que_hacer_al_actualizar() -> None:
    seccion = _entrada().split("### Qué hacer al actualizar", 1)[1].split("###", 1)[0]

    assert "`Bash(python -m harness.consumo*)`" in seccion
    assert "único fichero `adaptado` que cambia" in seccion
    assert "--carpeta" in seccion
