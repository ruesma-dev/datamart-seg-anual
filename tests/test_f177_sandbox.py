# tests/test_f177_sandbox.py
"""
F-177 · La clase del albarán y las dos tablas de tesorería, EJECUTADAS contra un
PostgreSQL desechable (R5, R19, R20).

Solo con `F177_SANDBOX_DSN` (un Postgres local de usar y tirar); sin él, `skip`.
El fixture crea una BASE NUEVA y la borra al terminar: nunca se tira un esquema
(el veto de `tests/test_f067_reset.py`). Monta lo mínimo que leen
`stg/13_clase_albaran.sql` y `tesoreria/09_albaranes_pendientes.sql`, con los
tipos de la ingesta (`double precision` en los importes de `raw`, memoria
«Importes de raw en double precision»): `raw.dca`, `raw.dcapro`, `raw.con`,
`tesoreria.devengo_corte_obra`, las funciones `tesoreria.fn_fecha` y
`tesoreria.fn_serie` y las dos tablas de destino, copiadas TAL CUAL de
`sql/tesoreria/00_setup.sql`.

MANUAL (lo pasa el líder en su copia con `.env`):
`F177_SANDBOX_DSN=<dsn de una base desechable> python -m pytest tests/test_f177_sandbox.py -q`

El caso de R20, a mano, en la obra 1000 (cierre de noviembre de 2026):

* Proveedor A (501): un albarán NORMAL de +100 (el más antiguo) y otro de -10;
  una PREVISION de +30 y dos anulaciones de -20 y -30; una REIMPUTACION de +20 y
  otra de -20. Por clase: albaranes 90, previsión 0, reimputación fuera. Con el
  FIFO conjunto de hoy, el albarán de +100 quedaría en 20.
* Proveedor B (502): una PREVISION de +50 con su anulación de -50 y otra viva de
  +30: previsión 30.
"""

from __future__ import annotations

import os
import re
import uuid
from decimal import Decimal

import pytest

from etl_sigrid.domain.clase_albaran import clase_albaran
from tests.test_f177_dominio import REFERENCIAS

DSN = os.environ.get("F177_SANDBOX_DSN")
D = Decimal

RAIZ_SQL = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    + "/etl_sigrid/infrastructure/postgres/sql"
)

DDL = """
CREATE SCHEMA raw;
CREATE SCHEMA stg;
CREATE SCHEMA tesoreria;
CREATE TABLE raw.con (ide integer PRIMARY KEY, cod varchar(48), res varchar(255), fec integer);
CREATE TABLE raw.dca (ide integer PRIMARY KEY, entide integer, ctride integer,
                      entref varchar(48));
CREATE TABLE raw.dcapro (ide integer PRIMARY KEY, docide integer, obride integer,
                         paride integer, can double precision, canfac double precision,
                         tot double precision, docoritip integer, docoriide integer);
CREATE TABLE tesoreria.devengo_corte_obra (obra_id integer, empresa_id integer,
                                           clave_obra varchar(40), concepto varchar(10),
                                           mes_ultimo_cierre date);
"""

#: (documento, proveedor, referencia, fecha, [(línea, importe)]). Obra 1000.
DOCUMENTOS = [
    (1, 501, "ALB 1", 20260105, [(11, 100.0)]),
    (2, 501, "ALB 2", 20260310, [(21, -10.0)]),
    (3, 501, "PREV 0126", 20260131, [(31, 30.0)]),
    (4, 501, "ANULACPREV 0126", 20260228, [(41, -20.0), (42, -30.0)]),
    (5, 501, "IMPUT 0226", 20260115, [(51, 20.0)]),
    (6, 501, "IMPUT 0226", 20260215, [(61, -20.0)]),
    (7, 502, "XXPREV", 20260120, [(71, 50.0)]),
    (8, 502, "ANUL PREV", 20260220, [(81, -50.0)]),
    (9, 502, "PREVMAQ", 20260320, [(91, 30.0)]),
]


def _datos() -> str:
    filas = []
    for doc, prov, ref, fec, lineas in DOCUMENTOS:
        filas.append(f"INSERT INTO raw.con VALUES ({doc}, 'AC26/{doc:04d}', 'Albaran', {fec});")
        filas.append(f"INSERT INTO raw.dca VALUES ({doc}, {prov}, 0, '{ref}');")
        for linea, tot in lineas:
            # can = 0 y canfac = 0: el pendiente de facturar es el `tot` entero.
            filas.append(f"INSERT INTO raw.dcapro VALUES ({linea}, {doc}, 1000, 0, 0, 0, "
                         f"{tot}, 0, 0);")
    filas.append("INSERT INTO tesoreria.devengo_corte_obra VALUES "
                 "(1000, 1, '1-0999', 'COSTE', DATE '2026-11-01');")
    return "\n".join(filas)


def _leer(relativa: str) -> str:
    with open(f"{RAIZ_SQL}/{relativa}", encoding="utf-8") as f:
        return f.read()


def _del_setup() -> str:
    """Las dos funciones y las dos tablas de destino, tal cual en `00_setup.sql`."""
    texto = _leer("tesoreria/00_setup.sql")
    trozos = []
    for patron in (r"CREATE OR REPLACE FUNCTION tesoreria\.fn_fecha\(d BIGINT\).*?END \$\$;",
                   r"CREATE OR REPLACE FUNCTION tesoreria\.fn_serie\(cod TEXT\).*?\$\$;",
                   r"CREATE TABLE IF NOT EXISTS tesoreria\.albaranes_pendientes_neto \(.*?\);",
                   r"CREATE UNIQUE INDEX IF NOT EXISTS uq_tes_albaranes_pendientes_neto .*?;",
                   r"CREATE TABLE IF NOT EXISTS tesoreria\.previsiones_vivas_neto \(.*?\);",
                   r"CREATE UNIQUE INDEX IF NOT EXISTS uq_tes_previsiones_vivas_neto .*?;"):
        m = re.search(patron, texto, re.S)
        assert m, f"no está en tesoreria/00_setup.sql: {patron}"
        trozos.append(m.group(0))
    return "\n".join(trozos)


def _ejecutar_09(c) -> None:
    """Como en la noche: el fichero entero en UNA transacción."""
    c.execute("BEGIN")
    try:
        c.execute(_leer("tesoreria/09_albaranes_pendientes.sql"))
    except Exception:
        c.execute("ROLLBACK")
        raise
    c.execute("COMMIT")


@pytest.fixture(scope="module")
def conexion():
    if not DSN:
        pytest.skip("sin F177_SANDBOX_DSN: la sandbox SQL de F-177 no se ejecuta")
    import psycopg
    from psycopg.conninfo import make_conninfo

    base = f"f177_sandbox_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{base}"')
    try:
        with psycopg.connect(make_conninfo(DSN, dbname=base), autocommit=True) as c:
            c.execute(DDL)
            c.execute(_datos())
            c.execute(_leer("stg/13_clase_albaran.sql"))
            c.execute(_del_setup())
            _ejecutar_09(c)
            yield c
    finally:
        with psycopg.connect(DSN, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{base}" WITH (FORCE)')


def _uno(c, sql: str, *params):
    return c.execute(sql, params or None).fetchone()


def _por_proveedor(c, tabla: str, columna: str) -> dict[int, Decimal]:
    filas = c.execute(f"SELECT proveedor_id, SUM({columna}) FROM tesoreria.{tabla} "
                      "GROUP BY proveedor_id").fetchall()
    return {p: v for p, v in filas}


# ===========================================================================
# R5 · la función de stg da lo mismo que el dominio
# ===========================================================================


@pytest.mark.parametrize("referencia", [r for r, _ in REFERENCIAS] + [None, "", " ", "\t"])
def test_f177_sandbox_r5_la_funcion_es_el_dominio(conexion, referencia) -> None:
    (sql,) = _uno(conexion, "SELECT stg.fn_clase_albaran(%s)", referencia)
    assert sql == clase_albaran(referencia)


def test_f177_sandbox_r5_es_immutable(conexion) -> None:
    (volatilidad,) = _uno(conexion, "SELECT provolatile FROM pg_proc "
                          "WHERE oid = 'stg.fn_clase_albaran(text)'::regprocedure")
    assert volatilidad == "i"


# ===========================================================================
# R20 · cada clase con la suya
# ===========================================================================


def test_f177_sandbox_r20_los_albaranes_dan_90_en_a(conexion) -> None:
    assert _por_proveedor(conexion, "albaranes_pendientes_neto", "importe_pendiente_neto") == {
        501: D("90.00"),
    }


def test_f177_sandbox_r20_las_previsiones_dan_30_en_b_y_0_en_a(conexion) -> None:
    assert _por_proveedor(conexion, "previsiones_vivas_neto", "importe_prevision_neta") == {
        501: D("0.00"), 502: D("30.00"),
    }


def test_f177_sandbox_r20_las_cuentas_de_cada_tabla(conexion) -> None:
    assert _uno(conexion, "SELECT SUM(importe_pendiente_bruto), SUM(importe_sobrefacturado), "
                "SUM(importe_compensado) FROM tesoreria.albaranes_pendientes_neto") == (
        D("100.00"), D("10.00"), D("10.00"))
    assert _uno(conexion, "SELECT SUM(importe_previsto), SUM(importe_anulado), "
                "SUM(importe_compensado) FROM tesoreria.previsiones_vivas_neto") == (
        D("110.00"), D("100.00"), D("80.00"))


def test_f177_sandbox_r20_ninguna_reimputacion_en_ninguna_tabla(conexion) -> None:
    """Las de enero y febrero de A son reimputaciones: ni su mes de enero (+20)
    está en albaranes como bruto de más, ni en previsiones."""
    (alb,) = _uno(conexion, "SELECT SUM(importe_pendiente_bruto) FROM "
                  "tesoreria.albaranes_pendientes_neto WHERE proveedor_id = 501")
    (prev,) = _uno(conexion, "SELECT SUM(importe_previsto) FROM tesoreria.previsiones_vivas_neto "
                   "WHERE proveedor_id = 501")
    assert alb == D("100.00") and prev == D("30.00")


def test_f177_sandbox_r20_con_el_fifo_conjunto_a_daria_20(conexion) -> None:
    """La réplica de la ventana de hoy (sin clase en la partición) sobre las
    mismas líneas: el albarán normal de +100 queda en 20."""
    (resto,) = _uno(conexion, """
        WITH x AS (
            SELECT l.ide AS linea_id, a.entide AS proveedor_id, tesoreria.fn_fecha(c.fec) AS fecha,
                   l.tot::NUMERIC(18,2) AS pendiente, stg.fn_clase_albaran(a.entref) AS clase
              FROM raw.dcapro l JOIN raw.dca a ON a.ide = l.docide JOIN raw.con c ON c.ide = a.ide
             WHERE a.entide = 501
        ), y AS (
            SELECT x.*, SUM(GREATEST(-x.pendiente, 0)) OVER (PARTITION BY x.proveedor_id) AS a_comp,
                   SUM(GREATEST(x.pendiente, 0)) OVER (PARTITION BY x.proveedor_id
                       ORDER BY x.fecha NULLS FIRST, x.linea_id) AS acum
              FROM x
        )
        SELECT SUM(y.pendiente - LEAST(y.pendiente, GREATEST(0, y.a_comp - (y.acum - y.pendiente))))
          FROM y WHERE y.clase = 'NORMAL' AND y.pendiente > 0""")
    assert resto == D("20.00")


def test_f177_sandbox_r17_meses_y_tras_cierre(conexion) -> None:
    filas = conexion.execute(
        "SELECT proveedor_id, mes_prevision, importe_prevision_neta, tras_cierre "
        "FROM tesoreria.previsiones_vivas_neto ORDER BY 1, 2").fetchall()
    assert [(p, m.isoformat(), v, t) for p, m, v, t in filas] == [
        (501, "2026-01-01", D("0.00"), False),
        (501, "2026-02-01", D("0.00"), False),
        (502, "2026-01-01", D("0.00"), False),
        (502, "2026-02-01", D("0.00"), False),
        (502, "2026-03-01", D("30.00"), False),
    ]


# ===========================================================================
# R19 · sin la función, falla antes de vaciar y quedan las filas de ayer
# ===========================================================================


def test_f177_sandbox_r19_sin_la_funcion_falla_y_conserva_las_filas(conexion) -> None:
    import psycopg

    antes = _uno(conexion, "SELECT (SELECT count(*) FROM tesoreria.albaranes_pendientes_neto), "
                 "(SELECT count(*) FROM tesoreria.previsiones_vivas_neto)")
    conexion.execute("BEGIN")
    try:
        conexion.execute("DROP FUNCTION stg.fn_clase_albaran(TEXT)")
        with pytest.raises(psycopg.errors.RaiseException, match=r"stg\.fn_clase_albaran"):
            conexion.execute(_leer("tesoreria/09_albaranes_pendientes.sql"))
    finally:
        conexion.execute("ROLLBACK")
    despues = _uno(conexion, "SELECT (SELECT count(*) FROM tesoreria.albaranes_pendientes_neto), "
                   "(SELECT count(*) FROM tesoreria.previsiones_vivas_neto)")
    assert antes == despues and antes[0] > 0 and antes[1] > 0
