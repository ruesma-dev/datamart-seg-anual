# tests/test_f081_textos.py
"""F-081 · R24, R25: lo que dicen el implementer, C4 bis y la guía de la 1.12.0.

`implementer.md` y `CHECKPOINTS.md` viajan con el payload; la guía y el encargo
son del taller, así que esos tests se saltan en un proyecto instalado.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
TALLER = RAIZ.parent
GUIA = TALLER / "GUIA_INSTALACION.md"
ENCARGO = TALLER / "ENCARGO_pendiente_falsos_supervivientes_con_cache_previa.md"

es_el_taller = pytest.mark.skipif(
    not (TALLER / "politica_ficheros.json").is_file(),
    reason="la guía y los encargos son del taller, no del proyecto",
)

TITULO = "## La campaña repetida verifica cada muerto con su test asesino (1.12.0, "


def _plano(ruta: Path) -> str:
    return re.sub(r"\s+", " ", ruta.read_text(encoding="utf-8")).replace("**", "")


# --- R24 ---------------------------------------------------------------------------


def test_f081_r24_el_implementer_dice_que_hace_el_incremental_con_produccion() -> None:
    texto = _plano(RAIZ / ".claude" / "agents" / "implementer.md")

    assert "Si cambió la producción" in texto
    for frase in ("test asesino", "lo no muerto se mide siempre",
                  "ningún veredicto se hereda sin ejecución"):
        assert frase in texto, frase


def test_f081_r24_c4_bis_dice_que_comprueba_el_reviewer() -> None:
    texto = _plano(RAIZ / "CHECKPOINTS.md")
    inicio = texto.index("## C4 bis")
    c4bis = texto[inicio:texto.index("## C4 ter", inicio)]

    assert "incremental con cambios de producción" in c4bis
    for frase in ("antepasado", "fila «Modo»", "ningún veredicto sin ejecución"):
        assert frase in c4bis, frase


# --- R25 ---------------------------------------------------------------------------


def test_f081_r25_version_1_12_0() -> None:
    texto = (RAIZ / "harness" / "VERSION").read_text(encoding="utf-8")

    # F-082 publica la 1.13.0: la 1.12.0 deja de ser la vigente, no de existir.
    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 12, 0)
    assert re.search(r"^ARNES_FECHA=\d{4}-\d{2}-\d{2}$", texto, re.MULTILINE)


def _entrada() -> str:
    texto = GUIA.read_text(encoding="utf-8")
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    bruto = texto[inicio:siguiente if siguiente != -1 else None]
    return re.sub(r"\s+", " ", bruto).replace("**", "")


@es_el_taller
def test_f081_r25_una_entrada_con_la_fecha_de_version() -> None:
    texto = GUIA.read_text(encoding="utf-8")

    # Fecha de publicación de la 1.12.0; desde F-082 `VERSION` lleva la de la 1.13.0.
    assert texto.count(TITULO) == 1
    assert f"{TITULO}2026-12-04)" in texto


@es_el_taller
def test_f081_r25_la_entrada_cuenta_lo_que_cambia_y_por_que() -> None:
    entrada = _entrada()

    for frase in (
        "(F-081)",
        "sorteo por huella",          # cambio único de muestra
        "una sola vez",
        "versión 2",                  # estado v2
        "incremental con cambios de producción",
        "test asesino",
        "(B) no se implementa",       # por qué no
        "0,5 %",                      # cifra de T0 en el taller
        "fichero alterado",           # evidencia de D6
        "las últimas 40 líneas",
        "datos sensibles",
        "arnes-base/tests/test_f081_*.py",
    ):
        assert frase in entrada, frase


@es_el_taller
def test_f081_r25_el_encargo_dice_que_absorbe_f081() -> None:
    texto = _plano(ENCARGO)

    assert "F-081" in texto and "fichero alterado" in texto
    assert "queda pendiente" in texto


# --- O8 (review de F-081): sorteo `null` y descarte en D -----------------------------


@es_el_taller
def test_f081_o8_la_guia_cuenta_el_estado_sin_regla_y_el_descarte_de_pistas() -> None:
    entrada = _entrada()

    # Sin regla de muestreo el estado escribe `sorteo: null` y el modo nuevo lo admite.
    assert "sin regla de muestreo" in entrada
    assert "`sorteo: null`" in entrada
    # Una pista cuyo asesino no recoge la suite de hoy se descarta sin ejecutarse (D).
    for frase in ("excluido por F-080", "fuera de la ruta acotada",
                  "se descarta sin ejecutarse", "cuenta en D",
                  "se juzga como uno sin pista"):
        assert frase in entrada, frase


def test_f081_o8_implementer_y_c4_bis_no_prometen_asesino_a_las_pistas_descartadas() -> None:
    implementer = _plano(RAIZ / ".claude" / "agents" / "implementer.md")
    texto = _plano(RAIZ / "CHECKPOINTS.md")
    inicio = texto.index("## C4 bis")
    c4bis = texto[inicio:texto.index("## C4 ter", inicio)]

    assert "la pista se descarta y el mutante se juzga como siempre" in implementer
    # C4 bis decía «cada muerto con pista cayó con su test asesino»: los N y los
    # D tienen pista y se juzgan con la suite.
    assert "cada muerto con pista cayó con su test asesino" not in c4bis
    assert "los V cayeron con su test asesino en esta misma campaña" in c4bis
