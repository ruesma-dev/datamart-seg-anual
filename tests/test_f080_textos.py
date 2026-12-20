# tests/test_f080_textos.py
"""F-080 · R24: la guía explica el manifiesto y la exclusión de tests del arnés.

La entrada se publicó con F-069 como la 1.11.0 (decisión D6 de F-069): F-080 es
su apartado 1. La guía es del taller, así que en un proyecto instalado estos
tests se saltan.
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

TITULO = "## La campaña deja fuera los tests del arnés y la base roja deja traza"


def _plano(texto: str) -> str:
    """El texto con los saltos de línea y los espacios repetidos colapsados."""
    return re.sub(r"\s+", " ", texto).replace("**", "")


def _entrada() -> str:
    texto = GUIA.read_text(encoding="utf-8")
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    return _plano(texto[inicio:siguiente if siguiente != -1 else None])


@es_el_taller
def test_f080_r24_la_guia_tiene_la_entrada_de_la_proxima_version() -> None:
    texto = GUIA.read_text(encoding="utf-8")
    linea = next(linea for linea in texto.splitlines() if linea.startswith(TITULO))

    assert "(1.11.0, " in linea, "F-069 (D6) la publica como la 1.11.0"
    assert "### 1. La campaña de un proyecto deja fuera los tests del propio arnés" in texto
    assert texto.index(TITULO) > texto.index("## `test_f063_r2` deja de dar rojo"), (
        "va después de la 1.10.3"
    )


@es_el_taller
def test_f080_r24_explica_que_es_el_manifiesto_y_que_se_versiona() -> None:
    entrada = _entrada()

    assert "harness/ARNES_MANIFIESTO.json" in entrada
    assert "hash" in entrada and "categoría" in entrada
    assert "se versiona en el proyecto" in entrada
    assert "No lo edites a mano" in entrada


@es_el_taller
def test_f080_r24_dice_cuando_llega_y_como_apagarla() -> None:
    entrada = _entrada()

    assert "primer `actualizar` que lo escribe" in entrada
    assert "--con-tests-del-arnes" in entrada
    assert "Tests del arnés excluidos" in entrada


@es_el_taller
def test_f080_r24_avisa_de_los_tests_de_versiones_antiguas() -> None:
    entrada = _entrada()

    assert "versiones anteriores" in entrada
    assert "no se excluyen" in entrada
