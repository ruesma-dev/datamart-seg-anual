# tests/test_f069_textos.py
"""F-069 · A7: `VERSION` 1.11.0 y la entrada de la guía con F-069 y F-080 (D6).

La guía es del taller, así que en un proyecto instalado esos tests se saltan; el
de `VERSION` no: el payload la lleva a todas partes.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
GUIA = RAIZ.parent / "GUIA_INSTALACION.md"

es_el_taller = pytest.mark.skipif(
    not (RAIZ.parent / "politica_ficheros.json").is_file(),
    reason="la guía es del taller, no del proyecto",
)

TITULO = "## La campaña deja fuera los tests del arnés y la base roja deja traza (1.11.0, "


def _entrada() -> str:
    texto = GUIA.read_text(encoding="utf-8")
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    bruto = texto[inicio:siguiente if siguiente != -1 else None]
    return re.sub(r"\s+", " ", bruto).replace("**", "")


def test_f069_r7_version_1_11_0() -> None:
    texto = (RAIZ / "harness" / "VERSION").read_text(encoding="utf-8")

    # F-081 publica la 1.12.0: la 1.11.0 deja de ser la vigente, no de existir.
    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 11, 0)
    assert re.search(r"^ARNES_FECHA=\d{4}-\d{2}-\d{2}$", texto, re.MULTILINE)


@es_el_taller
def test_f069_r7_una_sola_entrada_publicada_con_f080_y_f069() -> None:
    texto = GUIA.read_text(encoding="utf-8")
    assert texto.count(TITULO) == 1
    # Fecha de publicación de la 1.11.0; desde F-081 `VERSION` lleva la de la 1.12.0.
    assert f"{TITULO}2026-11-30)" in texto, "la fecha de la entrada es la de su VERSION"
    assert "próxima versión, sin publicar" not in texto, "ya no queda nada sin publicar"
    entrada = _entrada()
    assert "(F-080)" in entrada and "(F-069)" in entrada
    assert "no se sube en esta entrada" not in entrada


@es_el_taller
def test_f069_r7_la_entrada_dice_lo_que_hace_f069() -> None:
    entrada = _entrada()

    for frase in (
        "-rA --tb=long",
        "único reintento",
        "Tests frágiles en la línea base",
        "<informe>_base_roja.md",
        "progress/mutacion_F-XXX_base_roja.md",
        "CAMPAÑA NO VÁLIDA",
        "salida 3",
        "sin nodeid",
        "Con la base verde no se reejecuta nada",
        "reejecutar_caidos",
        "repaso en serie",
    ):
        assert frase in entrada, frase
    assert "arnes-base/tests/test_f069_*.py" in entrada


# --- Pasada 2: confirmación con la base entera (adenda a D2) ------------------


def test_f069_r3b_la_traza_explica_la_confirmacion_con_la_base_entera() -> None:
    from harness.mutacion import DESCRIPCION_TRAZA

    assert "la base entera se reejecuta una vez" in DESCRIPCION_TRAZA
    assert "orden o estado compartido" in DESCRIPCION_TRAZA
    # O7 / O11: con la confirmación roja la causa es posible, no segura.
    assert "no se confirma que sean frágiles" in DESCRIPCION_TRAZA
    assert "el fallo depende de la suite" not in DESCRIPCION_TRAZA


@es_el_taller
def test_f069_r3b_la_entrada_explica_la_confirmacion_con_la_base_entera() -> None:
    entrada = _entrada()

    frases = (
        "reejecuta una vez la base entera",
        "no se confirma que sean frágiles",
        "puede depender del orden o del estado compartido",
    )
    for frase in frases:
        assert frase in entrada, frase
    # O10: la guía no afirma como segura la causa que O7 quitó del motor.
    assert "no es fragilidad" not in entrada
    assert "el fallo depende del orden" not in entrada


# --- Pasada 2: la traza lleva la salida capturada de los tests ---------------


def test_f069_r2b_la_traza_avisa_de_que_lleva_la_salida_capturada() -> None:
    """`-rA` imprime lo que los tests capturaron (`print`, `logging`), y la traza va a git."""
    from harness.mutacion import DESCRIPCION_TRAZA

    assert "salida capturada" in DESCRIPCION_TRAZA
    assert "revísala antes de commitearla" in DESCRIPCION_TRAZA


@es_el_taller
def test_f069_r2b_la_entrada_avisa_de_la_salida_capturada() -> None:
    entrada = _entrada()

    assert "salida capturada" in entrada
    assert "revísala antes de commitearla" in entrada


@es_el_taller
def test_f069_o2_la_guia_nombra_el_riesgo_real_de_una_subclase() -> None:
    entrada = _entrada()

    assert "sobrescribe `correr`" in entrada
    assert "no tiene el método `reejecutar_caidos`" not in entrada, (
        "una subclase de `EjecutorPytest` lo hereda: el riesgo es otro (O2)"
    )
