# tests/test_f054_contexto.py
"""
F-054 · El glosario en el contexto del MCP (R15-R18).

El glosario NO entra en el contexto que `contexto_bbdd()` sirve entero (~95.000
caracteres): se lee bajo demanda. Lo que sí entra es UNA convención que manda
buscar la jerga en `_meta.glosario` antes de consultar, y la ficha recomendada de
la tabla, con una pregunta corta que la enrute. El tope de F-147 sube lo medido.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from etl_sigrid.infrastructure.postgres.diccionario_sql import COLUMNAS_GLOSARIO

RAIZ = Path(__file__).resolve().parents[1]
GLOBAL = RAIZ / "config" / "diccionario" / "00_global.yaml"
META = RAIZ / "config" / "diccionario" / "_meta.yaml"
PRESUPUESTO = RAIZ / "tests" / "test_f147_presupuesto_contexto.py"

#: Las convenciones de antes de F-054: no cambia ninguna.
CONVENCIONES_PREVIAS = ("moneda", "importes_iva", "fechas", "timestamps", "identidad_sigrid")


def _global() -> dict:
    return yaml.safe_load(GLOBAL.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# R15 · Una convención, y solo una
# ---------------------------------------------------------------------------


def test_f054_r15_convenciones_gana_solo_la_clave_glosario() -> None:
    assert tuple(_global()["convenciones"]) == (*CONVENCIONES_PREVIAS, "glosario")


def test_f054_r15_la_convencion_manda_buscar_en_el_glosario_y_avisar() -> None:
    texto = " ".join(_global()["convenciones"]["glosario"].split())

    assert "_meta.glosario" in texto
    assert "nombres" in texto
    assert "contraste" in texto and "coincide" in texto
    assert "antes de consultar" in texto
    assert len(texto) <= 220, len(texto)


def test_f054_r15_la_convencion_se_publica_en_el_contexto() -> None:
    from etl_sigrid.infrastructure.postgres.diccionario_sql import filas_contexto
    from tests.test_f006_publicacion import _diccionario_real

    filas = filas_contexto(_diccionario_real()[0])

    assert any(f[0] == "convenciones" and f[1] == "glosario" for f in filas)


# ---------------------------------------------------------------------------
# R16 · El tope sube con su historia
# ---------------------------------------------------------------------------


#: El tope que dejo F-054: la v93 medida (40.575) + 925 de holgura del humano + 260 medidos.
TOPE_F054 = 41_760


def test_f054_r16_la_historia_del_tope_tiene_la_entrada_de_f054() -> None:
    """La entrada se busca donde este: las features siguientes escriben encima."""
    texto = PRESUPUESTO.read_text(encoding="utf-8")
    entradas = re.findall(r"^#: \* ([\d.]+) · \S+, (F-\d{3})", texto, re.MULTILINE)

    assert entradas, "no encuentro la historia del tope"
    de_f054 = [int(cifra.replace(".", "")) for cifra, feature in entradas if feature == "F-054"]
    assert de_f054 == [TOPE_F054]


# ---------------------------------------------------------------------------
# R17 · La ficha de `_meta.glosario`
# ---------------------------------------------------------------------------


def _ficha() -> dict:
    return yaml.safe_load(META.read_text(encoding="utf-8"))["objetos"]["glosario"]


def test_f054_r17_la_ficha_describe_todas_las_columnas_de_la_tabla() -> None:
    columnas = _ficha()["columnas"]

    assert tuple(columnas) == COLUMNAS_GLOSARIO
    assert all(
        (c if isinstance(c, str) else c.get("significado", "")).strip() for c in columnas.values()
    )


def test_f054_r17_la_ficha_es_de_consumo_recomendado() -> None:
    assert _ficha()["consumo_recomendado"] is True


def test_f054_r17_una_sola_pregunta_corta() -> None:
    preguntas = _ficha()["ejemplos_preguntas"]

    assert len(preguntas) == 1
    assert len(preguntas[0]) <= 45


# ---------------------------------------------------------------------------
# R18 · La versión sube en 1, con su motivo
# ---------------------------------------------------------------------------


def test_f054_r18_la_version_es_la_94_con_su_motivo() -> None:
    # `>=`: la version solo sube, y la feature siguiente no tiene por que tocar este test.
    assert _global()["version"] >= 94
    assert re.search(r"^# version 94 \(F-054, ", GLOBAL.read_text(encoding="utf-8"), re.MULTILINE)
