# tests/test_f169_ingesta.py
"""
F-169 · La ingesta de `cypcyp`, las agrupaciones y divisiones de efectos (R1, R2, R32).

Sobre `config/tables_sigrid.yaml`, sin red ni base. `cypcyp` es el vínculo que
Sigrid guarda entre un efecto y el AGR (o los DIV) que lo sustituyen: sin ella,
lo cobrado por un agrupado no llega a ninguna factura. Entra completa cada noche
y SIN el usuario ni la hora (`usu`, `hor`): no hacen falta y son de una persona.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "config" / "tables_sigrid.yaml"


@cache
def _texto() -> str:
    return RUTA.read_text(encoding="utf-8")


def _tablas() -> dict[str, dict]:
    return {t["source_table"]: t for t in yaml.safe_load(_texto())["tables"]}


def _cypcyp() -> dict:
    assert "cypcyp" in _tablas(), "falta `cypcyp` en config/tables_sigrid.yaml"
    return _tablas()["cypcyp"]


def _comentario() -> str:
    """Los `#` que preceden a la entrada de `cypcyp` y los de dentro de ella."""
    texto = _texto()
    marca = "  - source_table: cypcyp\n"
    assert marca in texto, "falta `cypcyp` en config/tables_sigrid.yaml"
    fin = texto.index(marca)
    previas: list[str] = []
    for linea in reversed(texto[:fin].splitlines()):
        if not linea.strip().startswith("#"):
            break
        previas.insert(0, linea)
    cuerpo = texto[fin:].split("\n  - source_table:", 2)[0]
    plano = "\n".join([*previas, *[x for x in cuerpo.splitlines() if "#" in x]])
    return re.sub(r"\s*\n\s*#\s*", " ", plano)


def test_f169_r1_cypcyp_entera_cada_noche_por_su_ide() -> None:
    entrada = _cypcyp()
    assert entrada["target_table"] == "cypcyp"
    assert entrada["id_column"] == "ide"
    assert entrada["incremental_column"] is None, "no tiene tiemod: completa cada noche"
    assert entrada["where"] is None, "cobros y pagos: D1 (a)"


def test_f169_r1_r32_sin_usuario_ni_hora() -> None:
    entrada = _cypcyp()
    assert entrada["exclude_columns"] == ["usu", "hor"]
    assert "include_columns" not in entrada, "lista blanca y negra no se declaran las dos (F-150)"


def test_f169_r2_el_comentario_dice_el_tip_y_que_mezcla_cobros_y_pagos() -> None:
    comentario = _comentario()
    for cosa in ("F-169", "oriide", "deside", "AGR", "DIV", "cobros y pagos"):
        assert cosa in comentario, cosa
    assert re.search(r"`?tip`? 0\b[^.;]*agrupaci", comentario), "0 = agrupación"
    assert re.search(r"\b1\b[^.;]*divisi", comentario), "1 = división"


def test_f169_r1_el_censo_sube_a_101_sin_repetir() -> None:
    nombres = [t["source_table"] for t in yaml.safe_load(_texto())["tables"]]
    assert len(nombres) == len(set(nombres)) == 111  # +1 de F-166 (`auxdel`), +9 de F-099
