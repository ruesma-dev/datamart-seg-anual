# tests/test_f082_textos.py
"""F-082 · R18, R19, R21 y R22: lo que dicen los documentos del arnés.

Los textos se comparan aplanados (una frase puede partirse en dos líneas). La
guía y el diff contra `dev` son del taller: fuera de él, esos tests se saltan.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
AGENTES = RAIZ / ".claude" / "agents"
TALLER = RAIZ.parent
GUIA = TALLER / "GUIA_INSTALACION.md"

es_el_taller = pytest.mark.skipif(
    not (TALLER / "politica_ficheros.json").is_file(),
    reason="la guía y el diff contra dev son del taller, no del proyecto",
)


def _plano(ruta: Path) -> str:
    return " ".join(ruta.read_text(encoding="utf-8").split())


# --- R18: specs, spec-author, leader y qa-e2e ----------------------------------


def test_f082_r18_specs_admite_la_raiz() -> None:
    seccion = _plano(RAIZ / "specs" / "SPECS.md").split("**Capa del test.**", 1)[1]
    seccion = seccion.split("Ejemplo:", 1)[0]

    assert "solo vale si el servicio declara el bloque `e2e`" in seccion
    assert "o si lo declara **la raíz**" in seccion


def test_f082_r18_el_spec_author_pregunta_si_se_declara() -> None:
    texto = _plano(AGENTES / "spec-author.md")

    assert "`UI SIN DECLARAR`" in texto and "«Decisiones» pregunta" in texto
    assert "`e2e_no_aplica`" in texto


@pytest.mark.parametrize("agente", ["leader.md", "qa-e2e.md"])
def test_f082_r18_aplica_si_no_empieza_por_na(agente: str) -> None:
    texto = _plano(AGENTES / agente)

    assert "no empieza por `CAPA E2E: N/A`" in texto
    assert "no es N/A" not in texto
    assert "objeto raíz" in texto


# --- R19 y R22: la versión 1.13.0 y su entrada en la guía --------------------


def test_f082_r22_version_1_13_0() -> None:
    texto = (RAIZ / "harness" / "VERSION").read_text(encoding="utf-8")

    # F-013 publica la 1.14.0: la 1.13.0 deja de ser la vigente, no de existir.
    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 13, 0)
    assert re.search(r"^ARNES_FECHA=\d{4}-\d{2}-\d{2}$", texto, re.MULTILINE)


TITULO = "## La capa e2e avisa de la interfaz sin declarar (1.13.0, "


def _entrada_1_13_0() -> str:
    texto = GUIA.read_text(encoding="utf-8")
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    return " ".join(texto[inicio:siguiente if siguiente != -1 else None].split())


@es_el_taller
def test_f082_r22_una_entrada_con_la_fecha_de_version() -> None:
    texto = GUIA.read_text(encoding="utf-8")

    # Fecha de publicación de la 1.13.0; desde F-013 `VERSION` lleva la de la 1.14.0.
    assert texto.count(TITULO) == 1
    assert f"{TITULO}2026-12-05)" in texto


@es_el_taller
def test_f082_r19_la_guia_explica_como_declarar() -> None:
    entrada = _entrada_1_13_0()
    seccion = entrada.split("Declarar la capa e2e", 1)[1]

    assert "UI SIN DECLARAR" in seccion
    assert '"servicios": []' in seccion and "mono-proyecto" in seccion
    assert "`e2e_no_aplica`" in seccion and "objeto raíz" in seccion
    assert "Playwright lo instala el proyecto" in seccion


@es_el_taller
def test_f082_r19_que_hacer_al_actualizar() -> None:
    seccion = _entrada_1_13_0().split("Qué hacer al actualizar", 1)[1]

    assert "cada dueño" in seccion
    assert "ningún fichero `adaptado` cambia" in seccion


# --- R21: lo que no cambia ------------------------------------------------------

NO_CAMBIAN = (
    "politica_ficheros.json",
    "instalar_arnes.ps1",
    "arnes-base/harness/init.sh",
    "arnes-base/CHECKPOINTS.md",
    "arnes-base/CLAUDE.md",
)


@es_el_taller
def test_f082_r21_ficheros_que_no_cambian_frente_a_dev() -> None:
    """Solo en la rama de F-082: después, otra feature puede cambiarlos con razón."""
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-082-"):
        pytest.skip(f"solo en la rama de F-082 (la actual es {rama or 'ninguna'})")
    proceso = subprocess.run(
        ["git", "-C", str(TALLER), "diff", "--name-only", "dev", "--", *NO_CAMBIAN],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        pytest.skip(f"sin rama dev que comparar: {proceso.stderr.strip()}")

    assert proceso.stdout.strip() == ""


# --- Pasada 2 de la review (O1-O3): lo que la guía dice frente al código --------


@es_el_taller
def test_f082_r14_la_guia_dice_que_cambian_los_dos_na_sin_declaracion() -> None:
    """O1: sin declaración, el código y el prefijo son los de la 1.12.0, no el texto."""
    entrada = _entrada_1_13_0()
    que_cambia = entrada.split("### Qué cambia", 1)[1].split("### Declarar", 1)[0]
    al_actualizar = entrada.split("Qué hacer al actualizar", 1)[1]

    assert "la línea es la de la 1.12.0" not in entrada
    for seccion in (que_cambia, al_actualizar):
        assert "sin `harness/servicios.json`" in seccion
        assert "ningún servicio declara el bloque e2e" in seccion
        assert "nombran las dos vías" in seccion


@es_el_taller
def test_f082_r2_las_exclusiones_valen_a_cualquier_profundidad() -> None:
    """O2: `e2e.py` excluye esos directorios en cualquier punto de la ruta."""
    que_cambia = _entrada_1_13_0().split("### Qué cambia", 1)[1]

    assert "a cualquier profundidad" in que_cambia.split("### Declarar", 1)[0]


def test_f082_r2_el_ejemplo_dice_a_cualquier_profundidad() -> None:
    texto = (RAIZ / "harness" / "servicios.ejemplo.json").read_text(encoding="utf-8")
    tramo = texto.split("node_modules", 1)[1][:40]

    assert "a cualquier profundidad" in tramo


@es_el_taller
def test_f082_el_caso_no_dice_que_fuera_de_una_feature_no_se_viera_nada() -> None:
    """O3: fuera de una feature salía `N/A (sin feature en curso…)`."""
    assert "ni siquiera se veía eso" not in _entrada_1_13_0()
