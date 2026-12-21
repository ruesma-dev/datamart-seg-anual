# tests/test_f086_textos.py
"""F-086 · R1, R2, R16, R17, R19, R21 y R22: agentes, `leader.md`, política, guía.

Los modelos de serie son del taller: en un proyecto con `modelos.local.json`
pueden ser otros, así que esos tests llevan `es_el_taller`. Los textos se
comparan aplanados: una frase puede partirse en dos líneas.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from harness import modelos

RAIZ = Path(__file__).resolve().parents[1]
AGENTES = RAIZ / ".claude" / "agents"
LEADER = AGENTES / "leader.md"
TALLER = RAIZ.parent
ES_EL_TALLER = (TALLER / "politica_ficheros.json").is_file()
POLITICA = TALLER / "politica_ficheros.json"
GUIA = TALLER / "GUIA_INSTALACION.md"

es_el_taller = pytest.mark.skipif(
    not ES_EL_TALLER, reason="los modelos de serie, la política y la guía son del taller")

FABLE = "claude-fable-5-2"
OPUS = "claude-opus-5-5"
ALIAS_R2 = ("inherit", "opus", "sonnet", "haiku", "fable", "best", "opusplan", "default")


def _crudo(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _plano(texto: str) -> str:
    return " ".join(texto.split())


def _frontmatter(ruta: Path) -> dict[str, str]:
    bloque = _crudo(ruta).split("---", 2)[1]
    campos = {}
    for linea in bloque.strip().splitlines():
        clave, _, valor = linea.partition(":")
        campos[clave.strip()] = valor.strip()
    return campos


def _seccion(texto: str, titulo: str) -> str:
    inicio = texto.index(titulo)
    fin = texto.find("\n## ", inicio + len(titulo))
    return texto[inicio:] if fin == -1 else texto[inicio:fin]


# --- R1–R2: los frontmatter de serie ---------------------------------------------------


@es_el_taller
def test_f086_r1_spec_author_con_fable_y_esfuerzo_high() -> None:
    campos = _frontmatter(AGENTES / "spec-author.md")

    assert campos["model"] == FABLE
    assert campos["effort"] == "high"


@es_el_taller
@pytest.mark.parametrize("agente", ["leader", "implementer", "reviewer", "qa-e2e"])
def test_f086_r2_el_resto_sigue_con_opus(agente: str) -> None:
    assert _frontmatter(AGENTES / f"{agente}.md")["model"] == OPUS


def test_f086_r2_ningun_agente_declara_un_alias() -> None:
    for ruta in AGENTES.glob("*.md"):
        assert _frontmatter(ruta)["model"].lower() not in ALIAS_R2, ruta.name


@es_el_taller
def test_f086_r2_los_de_serie_son_los_del_frontmatter() -> None:
    for rol, modelo in modelos.MODELOS_DE_SERIE.items():
        assert _frontmatter(AGENTES / f"{rol}.md")["model"] == modelo, rol


@es_el_taller
def test_f086_r1_r2_comprobar_sale_0_en_el_payload(capsys: pytest.CaptureFixture) -> None:
    assert not (RAIZ / modelos.RUTA_LOCAL).exists()
    assert modelos.main(["--comprobar", "--raiz", str(RAIZ)]) == 0


# --- R16–R17: política e instalador ------------------------------------------------------


@es_el_taller
def test_f086_r16_el_local_es_estado_del_proyecto() -> None:
    politica = json.loads(_crudo(POLITICA))

    assert "harness/modelos.local.json" in politica["estado_del_proyecto"]
    assert "harness/**" in politica["arnes_puro"]
    for categoria in ("adaptado", "arnes_puro", "excluidos"):
        assert "harness/modelos.local.json" not in politica[categoria]
        assert "harness/modelos.py" not in politica[categoria]


@es_el_taller
def test_f086_r17_el_payload_no_trae_el_fichero_local() -> None:
    assert not (RAIZ / "harness" / "modelos.local.json").exists()
    versionados = subprocess.run(
        ["git", "-C", str(TALLER), "ls-files", "arnes-base/harness/modelos.local.json"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    assert versionados == ""


# --- R19: «Modelo y esfuerzo» de leader.md ----------------------------------------------


def _modelo_y_esfuerzo() -> str:
    return _plano(_seccion(_crudo(LEADER), "## Modelo y esfuerzo"))


def test_f086_r19_el_modelo_de_serie_de_cada_rol() -> None:
    seccion = _modelo_y_esfuerzo()

    assert f"**spec-author** corre con `{FABLE}`" in seccion
    assert f"el resto de roles con `{OPUS}`" in seccion
    assert "**ID completo**" in seccion and "nunca `inherit` ni un alias" in seccion
    assert "Todos los roles corren con el **mismo modelo**" not in seccion


def test_f086_r19_como_cambiarlo_sin_editar_los_agentes() -> None:
    seccion = _modelo_y_esfuerzo()

    assert "**Cambiar el modelo de un rol.**" in seccion
    assert "`harness/modelos.local.json`" in seccion
    assert "`python -m harness.modelos --aplicar`" in seccion
    assert "sin editar los agentes" in seccion


def test_f086_r19_el_motivo_de_fable_y_su_coste() -> None:
    seccion = _modelo_y_esfuerzo()

    assert "**el doble por token**" in seccion
    assert "una vez por feature" in seccion


def test_f086_r19_modelo_no_disponible_el_lider_para() -> None:
    seccion = _modelo_y_esfuerzo()

    assert "**Modelo no disponible.**" in seccion
    assert "**para** y díselo al humano con esa salida" in seccion


# --- R21: versión y guía ----------------------------------------------------------------

TITULO = "## El spec-author corre con Fable y cada proyecto elige el modelo de cada rol (1.18.0, "


def test_f086_r21_version_1_18_0() -> None:
    texto = _crudo(RAIZ / "harness" / "VERSION")

    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 18, 0)
    assert re.search(r"^ARNES_FECHA=\d{4}-\d{2}-\d{2}$", texto, re.MULTILINE)


def _entrada() -> str:
    texto = _crudo(GUIA)
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    return _plano(texto[inicio:siguiente if siguiente != -1 else None]).replace("**", "")


@es_el_taller
def test_f086_r21_una_entrada_con_su_fecha() -> None:
    texto = _crudo(GUIA)

    assert texto.count(TITULO) == 1
    assert f"{TITULO}2026-12-12)" in texto


@es_el_taller
def test_f086_r21_la_entrada_dice_que_cambia_y_como_cambiar_el_modelo() -> None:
    entrada = _entrada()

    assert "### Qué cambia" in entrada and FABLE in entrada
    assert "### Cambiar el modelo de un rol" in entrada
    assert "harness/modelos.local.json" in entrada
    assert "python -m harness.modelos --aplicar" in entrada


@es_el_taller
def test_f086_r21_que_hacer_al_actualizar() -> None:
    seccion = _entrada().split("### Qué hacer al actualizar", 1)[1]

    assert "`harness/init.sh` (`adaptado`)" in seccion and "Acéptalas" in seccion
    assert "Tras cada `actualizar`, si tienes `harness/modelos.local.json`" in seccion
    assert "python -m harness.modelos --aplicar" in seccion
    assert '{"modelos": {"spec-author": "claude-opus-5-5"}}' in seccion


# --- R22: lo que no cambia ----------------------------------------------------------------

NO_CAMBIAN = (
    "arnes-base/.claude/settings.json",
    "instalar_arnes.ps1",
    ".claude",
    "harness",
    "CLAUDE.md",
    "CHECKPOINTS.md",
)


@es_el_taller
def test_f086_r22_ficheros_que_no_cambian_frente_a_dev() -> None:
    """Solo en la rama de F-086: después, otra feature puede cambiarlos con razón."""
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-086-"):
        pytest.skip(f"solo en la rama de F-086 (la actual es {rama or 'ninguna'})")
    proceso = subprocess.run(
        # Merge-base (`dev...HEAD`): si `dev` avanza con otra feature, no es culpa de F-086.
        ["git", "-C", str(TALLER), "diff", "--name-only", "dev...HEAD", "--",
         *(f":(top){ruta}" for ruta in NO_CAMBIAN),
         # El estado de las features lo escribe el líder en cada rama: no es portero.
         ":(top,exclude)harness/features.json"],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        pytest.skip(f"sin rama dev que comparar: {proceso.stderr.strip()}")

    assert proceso.stdout.strip() == ""
