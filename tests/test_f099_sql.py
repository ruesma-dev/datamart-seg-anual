# tests/test_f099_sql.py
"""
F-099 · El SQL de los contratos de obra con el cliente, sobre su TEXTO (sin red
ni base, R23).

- R3: las dos columnas nuevas de `tesoreria.condiciones_contrato_cliente`, al
  final y sin mover ninguna.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
DIR_VENTAS = DIR_SQL / "ventas"
RUTA_TES_SETUP = DIR_SQL / "tesoreria" / "00_setup.sql"
RUTA_TES_CLIENTE = DIR_SQL / "tesoreria" / "06_condiciones_contrato_cliente.sql"

#: Lo que F-099 añade a `tesoreria.condiciones_contrato_cliente`, en su orden (R3).
NUEVAS_TESORERIA = ("coeficiente_costes_indirectos", "retencion_codigo")


@cache
def _sql(ruta: Path) -> str:
    assert ruta.exists(), f"SQL no encontrado: {ruta}"
    return ruta.read_text(encoding="utf-8")


def _sin_comentarios(texto: str) -> str:
    lineas = []
    for linea in texto.splitlines():
        if linea.lstrip().startswith("--"):
            continue
        lineas.append(re.sub(r"\s--\s.*$", "", linea))
    return "\n".join(lineas)


def _ejecutable(ruta: Path) -> str:
    """El SQL sin comentarios ni `COMMENT ON`, en una línea."""
    plano = re.sub(r"\s+", " ", _sin_comentarios(_sql(ruta)))
    return re.sub(r"COMMENT ON .*?';", "", plano)


# ===========================================================================
# R3 · tesoreria.condiciones_contrato_cliente
# ===========================================================================

def test_f099_r3_las_dos_columnas_con_alter_al_final_de_la_tabla() -> None:
    alters = re.findall(
        r"ALTER TABLE tesoreria\.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS (\w+) (\w+(?:\(\d+(?:,\s*\d+)?\))?);",
        _ejecutable(RUTA_TES_SETUP))
    nombres = [a[0] for a in alters]
    assert tuple(nombres[-2:]) == NUEVAS_TESORERIA, nombres
    tipos = dict(alters)
    assert tipos["coeficiente_costes_indirectos"].startswith("NUMERIC")
    assert tipos["retencion_codigo"].startswith("VARCHAR")


def test_f099_r3_el_insert_las_escribe_al_final() -> None:
    m = re.search(r"INSERT INTO tesoreria\.condiciones_contrato_cliente \((.*?)\) (SELECT .*?);",
                  _ejecutable(RUTA_TES_CLIENTE))
    assert m, "falta el INSERT"
    columnas = [c.strip() for c in m.group(1).split(",")]
    assert tuple(columnas[-3:]) == ("retencion_mecanismo", *NUEVAS_TESORERIA), columnas
    select = m.group(2)
    # el SELECT las calcula en el mismo orden, detrás del mecanismo
    i_mec = select.index("AS retencion_mecanismo")
    i_coe = select.index("AS coeficiente_costes_indirectos")
    i_ret = select.index("AS retencion_codigo")
    assert i_mec < i_coe < i_ret


def test_f099_r3_coeind_cero_es_null_y_el_codigo_es_el_del_recargo() -> None:
    select = _ejecutable(RUTA_TES_CLIENTE)
    assert re.search(r"NULLIF\(o\.coeind, 0\)(::NUMERIC\(\d+, \d+\))? AS coeficiente_costes_indirectos", select)
    # el recargo `retide` ya se une como `x` (raw.con): su código
    assert "LEFT JOIN raw.con x ON x.ide = NULLIF(o.retide, 0)" in select
    assert re.search(r"NULLIF\(BTRIM\(x\.cod\), ''\) AS retencion_codigo", select)
