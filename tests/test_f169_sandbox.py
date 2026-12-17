# tests/test_f169_sandbox.py
"""
F-169 · La atribución del AGR y la conciliación, EJECUTADAS contra un PostgreSQL
desechable (R3-R12, R14-R27, R31).

Solo con `F169_SANDBOX_DSN` (un Postgres local de usar y tirar); sin él, `skip`.
El fixture crea una BASE NUEVA y la borra al terminar: nunca se tira un esquema
(el veto de `tests/test_f067_reset.py`). Monta el `raw` de la sandbox de F-040,
con los TIPOS DE LA INGESTA (ids y fechas `integer`, importes `double
precision`), y le añade lo que leen `retenciones` y la conciliación; ejecuta los
SQL de `retenciones` que intervienen y todos los de `ventas` salvo `06c` (su
sandbox es la de F-160). `tesoreria.efectos` es una tabla con la precedencia de
estados de F-037; `tesoreria.fn_serie` se copia tal cual de su `00_setup.sql`.

Dos partes: el caso a mano de design §6 (cifras en los comentarios de `DATOS`) y
datos ALEATORIOS donde el SQL tiene que dar lo mismo que el oráculo
`etl_sigrid/domain/ventas_conciliacion.py` (R23).
"""

from __future__ import annotations

import os
import random
import re
import uuid
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pytest

from tests.test_f040_sandbox import RAW_DDL, fn_serie_de_tesoreria

DSN = os.environ.get("F169_SANDBOX_DSN")
RAIZ = Path(__file__).resolve().parents[1]
SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
D = Decimal
CERO = D("0.00")

RETENCIONES = ("00_setup.sql", "01_movimientos.sql", "02_views.sql", "08_saldo_cliente.sql")
#: F-099: `06e`-`06g` tienen la suya (`tests/test_f099_sandbox.py`).
FUERA_DE_ESTA_SANDBOX = ("06c_contraste.sql", "06e_contratos.sql", "06f_partida_contrato.sql",
                         "06g_documento_adjuntos.sql")

DDL_F169 = """
ALTER TABLE raw.con ADD COLUMN fec integer;
ALTER TABLE raw.cob ADD COLUMN retide integer, ADD COLUMN entide integer, ADD COLUMN cenide integer,
                    ADD COLUMN cueide integer, ADD COLUMN fecven integer, ADD COLUMN fecrea integer;
ALTER TABLE raw.dvfrec ADD COLUMN cueide integer;
ALTER TABLE maestro.centros_coste ADD COLUMN nombre_obra varchar(128);
CREATE TABLE raw.rec (ide integer, cla integer, valpor double precision,
                      valcan double precision, tipdev integer, diavto integer);
CREATE TABLE raw.prv (ide integer, cif varchar(24), cueretide integer);
CREATE TABLE raw.pag (ide integer, retide integer, conide integer, entide integer,
                      cenide integer, cueide integer, tot double precision,
                      fecven integer, fecrea integer);
CREATE TABLE raw.apu (ide integer, asiide integer, fec integer, cueide integer,
                      res varchar(255), deb double precision, hab double precision,
                      cenide integer);
CREATE TABLE raw.rac (ide integer, conide integer, asiide integer);
"""

#: Los efectos de la cartera, con la precedencia de estados de F-037.
EFECTOS_TESORERIA = """
TRUNCATE tesoreria.efectos;
INSERT INTO tesoreria.efectos (efecto_id, sentido, documento_id, importe, estado_tesoreria, fecha_real)
SELECT b.ide, 'COBRO', NULLIF(b.conide, 0), COALESCE(b.tot, 0)::NUMERIC(18, 2),
       CASE WHEN COALESCE(c.fecbaj, 0) <> 0 OR c.est IN (14, 15) THEN 'BAJA'
            WHEN COALESCE(b.fecrea, 0) <> 0 OR c.est = 10 THEN 'REALIZADO'
            ELSE 'PREVISTO' END, NULL
FROM raw.cob b JOIN raw.con c ON c.ide = b.ide;
"""

DATOS = """
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj, fec) VALUES
  (9001, 17, '4308000001', 'CLIENTE 100, Retenciones', 1, 0, 0, 0),
  (9002, 17, '4308000002', 'CLIENTE 101, Retenciones', 1, 0, 0, 0),
  (9003, 17, '4338000003', 'SIN CLIENTE, Retenciones', 1, 0, 0, 0),
  (9010, 17, '4300000010', 'CLIENTE 100, Clientes', 1, 0, 0, 0),
  (100, 4, 'C100', 'CLIENTE 100 SA', 1, 0, 0, 0), (101, 4, 'C101', 'CLIENTE 101 SA', 1, 0, 0, 0),
  (500, 3, '0500', 'OBRA 500', 1, 0, 0, 0), (501, 3, '0501', 'OBRA 501', 1, 0, 0, 0),
  (7, 0, 'RET5', 'Retencion 5%', 1, 0, 0, 0),
  (3000, 15, 'FC1', 'factura de compra', 1, 0, 0, 0);
INSERT INTO raw.cli (ide, cif, raz, perfis, cueretide) VALUES
  (100, 'A00000000', 'CLIENTE 100 SA', 0, 9001), (101, 'B00000000', 'CLIENTE 101 SA', 0, 9002);
INSERT INTO raw.obr (ide, cenide, entide) VALUES (500, 900, 100), (501, 901, 101);
INSERT INTO maestro.centros_coste (centro_coste_id, obra_id, codigo_obra) VALUES
  (900, 500, '0500'), (901, 501, '0501');
INSERT INTO raw.rec (ide, cla, valpor, valcan, tipdev, diavto) VALUES (7, 4, 5, 0, 0, 0);
-- Las facturas: 1001-1011, obra por su centro
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj, fec)
SELECT f, 11, 'FV' || f, 'f', 1, 2, 0, 20250301 FROM generate_series(1001, 1011) f;
INSERT INTO raw.dvf (ide, cla, entide, cenide, ctride, fecdoc, totbas, obride)
SELECT f, 1, CASE WHEN f IN (1006, 1008) THEN 101 ELSE 100 END,
       CASE WHEN f IN (1003, 1005, 1006, 1008, 1010) THEN 901 ELSE 900 END, 0, 20250301, 1000.1, 0
FROM generate_series(1001, 1011) f;
-- Los recargos a la cuenta de retencion; el de la 1008 es RETESP (clase 1)
INSERT INTO raw.dvfrec (ide, docide, recide, cueide, cuo, reccla) VALUES
  (1, 1001, 7, 9001, 50, 5), (2, 1002, 7, 9001, 30, 5), (3, 1003, 7, 9001, 20, 5),
  (4, 1004, 7, 9001, 45, 5), (5, 1005, 7, 9001, 80, 5), (7, 1007, 7, 9001, 8, 5),
  (8, 1008, 7, 9002, 300, 1), (9, 1009, 7, 9003, 70, 5), (10, 1010, 7, 9001, 25, 5);
-- EFECTOS (ide, serie, est, fecbaj)
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj, fec) VALUES
  (1, 24, 'FV1001_02', 'e', 1, 1, 20250401, 0), (2, 24, 'FV1002_02', 'e', 1, 1, 20250401, 0),
  (3, 24, 'FV1003_02', 'e', 1, 1, 20250401, 0),
  (10, 24, 'AGR25/0010', 'agr', 1, 15, 20250501, 0),   -- agrupa 1, 2 y 3; dividido en 20 y 21
  (20, 24, 'DIV25/0020', 'div', 1, 10, 0, 0), (21, 24, 'DIV25/0021', 'div', 1, 1, 0, 0),
  (4, 24, 'FV1004_02', 'e', 1, 1, 0, 0),
  (5, 24, 'FV1005_02', 'e', 1, 15, 20250501, 0),       -- dividido en 22 y 23, con documento
  (22, 24, 'DIV25/0022', 'div', 1, 1, 0, 0), (23, 24, 'DIV25/0023', 'div', 1, 10, 0, 0),
  (30, 24, 'AGR25/0030', 'RETENCIONES', 1, 1, 0, 0),   -- manual vivo
  (31, 24, 'AGR25/0031', 'RETENCIONES', 1, 1, 0, 0),   -- manual; casa con la final 1006
  (6, 24, 'FV1007_02', 'e', 1, 1, 20250601, 0),        -- anulado
  (7001, 24, 'FV1009_02', 'e', 1, 15, 20250601, 0),    -- division PARCIAL: 70 -> solo 24 (50)
  (24, 24, 'DIV25/0024', 'div', 1, 1, 0, 0),
  (8, 24, 'FV1010_02', 'e', 1, 1, 0, 0),
  (40, 24, 'FV1001_01', 'e', 1, 1, 20250401, 0), (41, 24, 'FV1002_01', 'e', 1, 1, 20250401, 0),
  (50, 24, 'AGR25/0050', 'agr', 1, 10, 0, 0),          -- cobro normal de 1001 y 1002
  (42, 24, 'MAN1', 'e', 1, 1, 20250401, 0), (43, 24, 'MAN2', 'e', 1, 1, 20250401, 0),
  (51, 24, 'AGR25/0051', 'agr', 1, 1, 0, 0),           -- sin documento y con otro documento
  (44, 24, 'FV1011_01', 'e', 1, 1, 20250401, 0), (52, 24, 'AGR25/0052', 'agr', 1, 10, 0, 0),
  (60, 25, 'AGR25/0060', 'pago', 1, 1, 0, 0);          -- un AGR de PAGO: no entra
INSERT INTO raw.cob (ide, retide, conide, entide, cenide, cueide, tot, fecven, fecrea) VALUES
  (1, 7, 1001, 100, 900, 9001, 50, 20260101, 0), (2, 7, 1002, 100, 900, 9001, 30, 20260101, 0),
  (3, 7, 1003, 100, 901, 9001, 20, 20260101, 0),
  (10, 0, 0, 100, 900, 9001, 100, 20260101, 0),
  (20, 0, 0, 100, 900, 9001, 60, 20260101, 0), (21, 0, 0, 100, 900, 9001, 40, 20260101, 0),
  (4, 7, 1004, 100, 900, 9001, 45, 20260101, 20260115),
  (5, 7, 1005, 100, 901, 9001, 80, 20260101, 0),
  (22, 0, 1005, 100, 901, 9001, 50, 20260101, 0), (23, 0, 1005, 100, 901, 9001, 30, 20260101, 0),
  (30, 0, 0, 100, 0, 9001, 15, 20260101, 0), (31, 0, 0, 101, 901, 9002, 200, 20260101, 0),
  (6, 7, 1007, 100, 900, 9001, 8, 20260101, 0),
  (7001, 7, 1009, 100, 900, 9003, 70, 20260101, 0), (24, 0, 0, 100, 0, 9003, 50, 20260101, 0),
  (8, 7, 1010, 100, 901, 9001, 25, 20260101, 20260115),
  (40, 0, 1001, 100, 900, 9010, 1000, 20260101, 0), (41, 0, 1002, 100, 900, 9010, 3000, 20260101, 0),
  (50, 0, 0, 100, 900, 9010, 4000, 20260101, 0),
  (42, 0, 0, 100, 900, 9010, 500, 20260101, 0), (43, 0, 3000, 100, 900, 9010, 500, 20260101, 0),
  (51, 0, 0, 100, 900, 9010, 1000, 20260101, 0),
  (44, 0, 1011, 100, 900, 9010, 10, 20260101, 0), (52, 0, 0, 100, 900, 9010, 10, 20260101, 0);
INSERT INTO raw.pag (ide, retide, conide, entide, cenide, cueide, tot, fecven, fecrea) VALUES
  (60, 0, 0, 300, 0, 0, 77, 20260101, 0);
INSERT INTO raw.cypcyp (ide, oriide, deside, tip, fec) VALUES
  (1, 1, 10, 0, 20250401), (2, 2, 10, 0, 20250401), (3, 3, 10, 0, 20250401),
  (4, 10, 20, 1, 20250501), (5, 10, 21, 1, 20250501),
  (6, 5, 22, 1, 20250501), (7, 5, 23, 1, 20250501), (8, 7001, 24, 1, 20250601),
  (9, 40, 50, 0, 20250401), (10, 41, 50, 0, 20250401),
  (11, 42, 51, 0, 20250401), (12, 43, 51, 0, 20250401), (13, 44, 52, 0, 20250401),
  (14, 61, 60, 0, 20250401), (15, 61, 62, 0, 20250401);  -- de pagos: ni se miran
-- APUNTES. Cuenta 9001: 500 de apertura sin cierre + facturas + cobros + manual
INSERT INTO raw.apu (ide, asiide, fec, cueide, res, deb, hab, cenide) VALUES
  (1, 8100, 20160101, 9001, 'Asiento de apertura', 500, 0, 0),
  (2, 8101, 20181231, 9001, 'Asiento de cierre', 0, 500, 0),
  (3, 8102, 20190101, 9001, 'Asiento de apertura', 500, 0, 0),
  (11, 8001, 20250301, 9001, 'FV1001', 50, 0, 0), (12, 8002, 20250301, 9001, 'FV1002', 30, 0, 0),
  (13, 8003, 20250301, 9001, 'FV1003', 20, 0, 0), (14, 8004, 20250301, 9001, 'FV1004', 45, 0, 0),
  (15, 8005, 20250301, 9001, 'FV1005', 80, 0, 0), (17, 8007, 20250301, 9001, 'FV1007', 8, 0, 0),
  (18, 8008, 20250301, 9002, 'FV1008', 300, 0, 0), (16, 8006, 20250301, 9002, 'FV1006', 0, 200, 0),
  (19, 8009, 20250301, 9003, 'FV1009', 70, 0, 0), (20, 8010, 20250301, 9001, 'FV1010', 25, 0, 0),
  (21, 8020, 20260115, 9001, 'Cobro remesa', 0, 105, 0),  -- efectos 20 (60) y 4 (45)
  (22, 8021, 20260115, 9001, 'Cobro', 0, 30, 0),          -- efecto 23
  (23, 8022, 20260115, 9001, 'Cobro', 0, 24, 0),          -- efecto 8 (25): descuadra 1
  (24, 8023, 20260115, 9002, 'Cobro', 0, 6, 901),         -- el efecto 4 es de OTRA cuenta
  (25, 8030, 20260115, 9001, 'Compensacion a mano', 0, 12, 900),
  (26, 8031, 20260115, 9001, 'Con una factura de compra', 3, 0, 0);
INSERT INTO raw.rac (ide, conide, asiide) VALUES
  (1, 1001, 8001), (2, 1002, 8002), (3, 1003, 8003), (4, 1004, 8004), (5, 1005, 8005),
  (6, 1006, 8006), (7, 1007, 8007), (8, 1008, 8008), (9, 1009, 8009), (10, 1010, 8010),
  (20, 20, 8020), (21, 4, 8020), (22, 4, 8020), (23, 23, 8021), (24, 8, 8022), (25, 4, 8023),
  (31, 3000, 8031), (40, 1001, 0), (41, 0, 8030);
-- Certificaciones: 4001 -> 1001, 4002 -> 1011, 4003 -> 1004, 4004 -> 1009
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj, fec)
SELECT k, 54, '0500.X.' || k, 'c', 1, 3, 0, 0 FROM generate_series(4001, 4004) k;
INSERT INTO raw.cer (ide, cla, entide, cenide, obride, ctride, fas, fecdoc, estfac, docoriide, totbas)
SELECT k, 1, 100, 900, 500, 0, k - 4000, 20250228, 1, 0, 1000 FROM generate_series(4001, 4004) k;
INSERT INTO raw.cerpro (ide, docide, pos, tot, imporiori, imporiant)
SELECT k - 1000, k, 1, 1000, 1000, 0 FROM generate_series(4001, 4004) k;
INSERT INTO raw.cerprodes (ide, docproide, can, docdestip, docdeside) VALUES
  (1, 3001, 1, 11, 1001), (2, 3002, 1, 11, 1011), (3, 3003, 1, 11, 1004), (4, 3004, 1, 11, 1009);
"""

TABLAS_RAW = ("con", "cli", "obr", "rec", "dvf", "dvfrec", "cob", "pag", "cypcyp", "apu", "rac",
              "cer", "cerpro", "cerprodes", "dvfpro", "cerrec")

#: Los enlaces de COBRO de `cypcyp`: los que llegan a un efecto de `con.tip` 24.
ENLACES_COBRO = """SELECT y.oriide, y.deside, y.tip FROM raw.cypcyp y
                   JOIN raw.con d ON d.ide = y.deside AND d.tip = 24"""


def _dir_ventas() -> Path:
    from etl_sigrid.application.steps.build_ventas_step import DIR_SQL_VENTAS

    return DIR_SQL_VENTAS


def _ejecutar(c, ruta: Path) -> None:
    c.execute(ruta.read_text(encoding="utf-8"))


def _construir(c) -> None:
    """`retenciones` (lo que interviene) y después `ventas`, en el orden de sus pasos."""
    from etl_sigrid.application.steps.build_ventas_step import SUB_PASOS

    c.execute(EFECTOS_TESORERIA)
    for fichero in RETENCIONES:
        _ejecutar(c, SQL / "retenciones" / fichero)
    for sub in SUB_PASOS:
        if sub.sql_file not in FUERA_DE_ESTA_SANDBOX:
            _ejecutar(c, _dir_ventas() / sub.sql_file)


@pytest.fixture(scope="module")
def conexion():
    if not DSN:
        pytest.skip("sin F169_SANDBOX_DSN: la sandbox SQL de F-169 no se ejecuta")
    import psycopg
    from psycopg.conninfo import make_conninfo

    base = f"f169_sandbox_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{base}"')
    try:
        with psycopg.connect(make_conninfo(DSN, dbname=base), autocommit=True) as c:
            c.execute(RAW_DDL)
            c.execute(DDL_F169)
            c.execute(fn_serie_de_tesoreria())
            c.execute(DATOS)
            _construir(c)
            yield c
    finally:
        with psycopg.connect(DSN, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{base}" WITH (FORCE)')


def _filas(c, sql: str) -> list[tuple]:
    return c.execute(sql).fetchall()


def _uno(c, sql: str):
    return c.execute(sql).fetchone()


# ===========================================================================
# R3-R8 · el reparto
# ===========================================================================


def test_f169_sandbox_r3_r7_cobro_agrupado_factura(conexion) -> None:
    filas = {(f[0], f[1]): f[2:] for f in _filas(conexion, """
        SELECT efecto_id, hoja_id, serie_efecto, factura_id, obra_id, fraccion::FLOAT, profundidad,
               motivo_sin_factura FROM ventas.cobro_agrupado_factura""")}
    assert filas == {
        (10, 1): ("AGR", 1001, 500, 0.5, 1, None), (10, 2): ("AGR", 1002, 500, 0.3, 1, None),
        (10, 3): ("AGR", 1003, 501, 0.2, 1, None),
        (20, 1): ("DIV", 1001, 500, 0.5, 2, None), (20, 2): ("DIV", 1002, 500, 0.3, 2, None),
        (20, 3): ("DIV", 1003, 501, 0.2, 2, None),
        (21, 1): ("DIV", 1001, 500, 0.5, 2, None), (21, 2): ("DIV", 1002, 500, 0.3, 2, None),
        (21, 3): ("DIV", 1003, 501, 0.2, 2, None),
        (24, 7001): ("DIV", 1009, 500, 1.0, 1, None),
        (30, 30): ("AGR", None, None, 1.0, 0, "SIN_ORIGEN"),
        (31, 31): ("AGR", None, None, 1.0, 0, "SIN_ORIGEN"),
        (50, 40): ("AGR", 1001, 500, 0.25, 1, None), (50, 41): ("AGR", 1002, 500, 0.75, 1, None),
        (51, 42): ("AGR", None, None, 0.5, 1, "ORIGINAL_SIN_DOCUMENTO"),
        (51, 43): ("AGR", None, None, 0.5, 1, "OTRO_DOCUMENTO"),
        (52, 44): ("AGR", 1011, 500, 1.0, 1, None),
    }, "ni 22 y 23 (documento propio, R7) ni el AGR de pago (60)"


def _oraculo_reparto(c) -> dict:
    from etl_sigrid.domain import ventas_conciliacion as vc

    enlaces: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for origen, destino, tip in _filas(c, ENLACES_COBRO):
        enlaces[destino].append((origen, tip))
    importes = dict(_filas(c, "SELECT ide, COALESCE(tot, 0)::NUMERIC(18, 2) FROM raw.cob"))
    documento = {f[0]: (f[1], f[2]) for f in _filas(c, """
        SELECT b.ide, NULLIF(b.conide, 0), d.tip FROM raw.cob b
        LEFT JOIN raw.con d ON d.ide = NULLIF(b.conide, 0)""")}
    raices = [f[0] for f in _filas(c, """
        SELECT b.ide FROM raw.cob b JOIN raw.con x ON x.ide = b.ide
        WHERE COALESCE(b.conide, 0) = 0 AND tesoreria.fn_serie(x.cod) IN ('AGR', 'DIV')""")]
    return {(r, f.factura_id, f.motivo_sin_factura): (f.fraccion, f.hoja_id, f.profundidad)
            for r in raices for f in vc.reparto_agrupado(r, enlaces, importes, documento)}


def _comparar_reparto(c) -> int:
    esperado = _oraculo_reparto(c)
    sql = {(f[0], f[1], f[2]): f[3:] for f in _filas(c, """
        SELECT efecto_id, factura_id, motivo_sin_factura, fraccion, hoja_id, profundidad
        FROM ventas.cobro_agrupado_factura""")}
    assert sql.keys() == esperado.keys()
    for clave, (fraccion, hoja, profundidad) in esperado.items():
        assert abs(sql[clave][0] - fraccion) < D("1e-9"), clave
        assert sql[clave][1:] == (hoja, profundidad), clave
    return len(sql)


def test_f169_sandbox_r4_r6_r23_el_reparto_es_el_del_oraculo(conexion) -> None:
    assert _comparar_reparto(conexion) == 17


def test_f169_sandbox_r5_las_fracciones_suman_uno(conexion) -> None:
    assert _filas(conexion, """SELECT efecto_id FROM ventas.cobro_agrupado_factura
                               GROUP BY efecto_id HAVING abs(SUM(fraccion) - 1) > 1e-9""") == []


def _falla(c, sentencias: str, ruta: Path) -> str:
    import psycopg

    with pytest.raises(psycopg.Error) as error, c.transaction():
        c.execute(sentencias)
        _ejecutar(c, ruta)
    return str(error.value)


def _encadenar(n: int) -> str:
    """Una cadena de `n` DIV por encima del AGR 52 (la raíz es 100000 + n)."""
    return f"""
        INSERT INTO raw.con (ide, tip, cod, est, fecbaj)
        SELECT 100000 + i, 24, 'DIV' || i, 1, 0 FROM generate_series(1, {n}) i;
        INSERT INTO raw.cob (ide, conide, tot) SELECT 100000 + i, 0, 10 FROM generate_series(1, {n}) i;
        INSERT INTO raw.cypcyp (ide, oriide, deside, tip)
        SELECT 100 + i, CASE WHEN i = 1 THEN 52 ELSE 100000 + i - 1 END, 100000 + i, 1
        FROM generate_series(1, {n}) i;"""


@pytest.mark.parametrize(("sentencias", "trozos"), [
    ("INSERT INTO raw.cypcyp VALUES (90, 1, 50, 0, 0)",
     ("R8: 1 originales en mas de una agrupacion", "efecto 1)")),
    ("INSERT INTO raw.cypcyp VALUES (90, 7001, 20, 1, 0)",
     ("R8: 1 divisiones con mas de un padre", "efecto 20)")),
    ("INSERT INTO raw.cypcyp VALUES (90, 21, 1, 1, 0)",
     ("R8: 3 efectos con un ciclo", "efecto 10)")),
    (_encadenar(20), ("R8: 1 efectos con una cadena de mas de 20 saltos", "efecto 100020)")),
])
def test_f169_sandbox_r8_guarda_con_el_efecto_y_la_cifra(conexion, sentencias, trozos) -> None:
    mensaje = _falla(conexion, sentencias, _dir_ventas() / "04b_cobro_agrupado.sql")
    for trozo in trozos:
        assert trozo in mensaje, mensaje
    # Y lo de la noche anterior sigue ahi, con las vistas que lo leen.
    assert _uno(conexion, "SELECT count(*) FROM ventas.cobro_agrupado_factura") == (17,)
    assert _uno(conexion, "SELECT count(*) FROM ventas.v_factura_cobro") == (11,)


def test_f169_sandbox_r8_veinte_saltos_valen(conexion) -> None:
    """19 saltos por encima del AGR 52, que esta a 1 de su original: 20."""
    with conexion.transaction(force_rollback=True):
        conexion.execute(_encadenar(19))
        _ejecutar(conexion, _dir_ventas() / "04b_cobro_agrupado.sql")
        assert _uno(conexion, """SELECT factura_id, profundidad FROM ventas.cobro_agrupado_factura
                                 WHERE efecto_id = 100019""") == (1011, 20)


@pytest.mark.parametrize("objeto", ["raw.cypcyp", "retenciones.apuntes_contables_cliente"])
def test_f169_sandbox_r31_sin_un_objeto_falla_antes_de_tirar(conexion, objeto) -> None:
    for fichero in ("04b_cobro_agrupado.sql", "06d_conciliacion_retencion.sql"):
        mensaje = _falla(conexion, f"DROP TABLE {objeto} CASCADE", _dir_ventas() / fichero)
        assert "F-169 R31" in mensaje and f"falta {objeto}" in mensaje, mensaje
        assert "raw.cypcyp" in mensaje and "retenciones.apuntes_contables_cliente" in mensaje
    assert _uno(conexion, "SELECT count(*) FROM ventas.cobro_agrupado_factura") == (17,)
    assert _uno(conexion, "SELECT count(*) > 0 FROM ventas.retencion_conciliacion") == (True,)


VISTAS_DE_05 = ("ventas.v_factura_cobro", "ventas.v_seguimiento_certificacion")


@pytest.mark.parametrize(("objeto", "aparte"), [("raw.cypcyp", "cypcyp_aparte"),
                                               ("retenciones.apuntes_contables_cliente", "acc_aparte")])
def test_f169_sandbox_r31_el_paso_falla_en_su_primer_sub_paso_y_las_vistas_sobreviven(
    conexion, objeto: str, aparte: str,
) -> None:
    """R31, decision (b) del humano (2026-12-11): sin el objeto, `build_ventas` cae en
    `guarda_entrada` y las vistas de `05` de la noche anterior siguen ahi.

    Como el paso real: cada sub-paso es su propia sentencia en autocommit y el paso
    se para en el primero que falla. El objeto se aparta con un RENAME y se devuelve.
    """
    import psycopg

    from etl_sigrid.application.steps.build_ventas_step import SUB_PASOS

    esquema = objeto.split(".")[0]
    conexion.execute(f"ALTER TABLE {objeto} RENAME TO {aparte}")
    ejecutados: list[str] = []
    try:
        with pytest.raises(psycopg.errors.RaiseException) as error:
            for sub in SUB_PASOS:
                ejecutados.append(sub.name)
                _ejecutar(conexion, _dir_ventas() / sub.sql_file)
        assert ejecutados == ["guarda_entrada"]
        assert "F-169 R31" in str(error.value) and f"falta {objeto}" in str(error.value)
        for vista in VISTAS_DE_05:
            assert _uno(conexion, f"SELECT to_regclass('{vista}') IS NOT NULL") == (True,), vista
            assert _uno(conexion, f"SELECT count(*) > 0 FROM {vista}") == (True,), vista
    finally:
        conexion.execute(f"ALTER TABLE {esquema}.{aparte} RENAME TO {objeto.split('.')[1]}")


def test_f169_sandbox_r31_sin_la_guarda_de_entrada_las_vistas_caerian(conexion) -> None:
    """El porque de la decision (b): sin `00_guarda_entrada`, `01`-`04` ya han tirado
    sus tablas con CASCADE (y con ellas las vistas de `05`) antes de que `04b` avise."""
    from etl_sigrid.application.steps.build_ventas_step import SUB_PASOS

    with conexion.transaction(force_rollback=True):
        conexion.execute("DROP TABLE raw.cypcyp")
        for sub in SUB_PASOS[1:]:
            if sub.sql_file == "04b_cobro_agrupado.sql":
                break
            _ejecutar(conexion, _dir_ventas() / sub.sql_file)
        for vista in VISTAS_DE_05:
            assert _uno(conexion, f"SELECT to_regclass('{vista}')") == (None,), vista


# ===========================================================================
# R9, R10 · el cobro y el seguimiento
# ===========================================================================


def test_f169_sandbox_r9_v_factura_cobro(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT factura_id, emitido, cobrado, pendiente, num_efectos, cobrado_agrupado,
               pendiente_agrupado, num_efectos_agrupados, cobrado_total, pendiente_total
        FROM ventas.v_factura_cobro""")}
    # AGR 50: 1.000 y 3.000; DIV 20 (60 REALIZADO): 30/18/12; DIV 21 (40 PREVISTO): 20/12/8
    assert filas[1001] == (CERO, CERO, CERO, 0, D(1030), D(20), 3, D(1030), D(20))
    assert filas[1002] == (CERO, CERO, CERO, 0, D(3018), D(12), 3, D(3018), D(12))
    assert filas[1003] == (CERO, CERO, CERO, 0, D(12), D(8), 2, D(12), D(8))
    assert filas[1004] == (D(45), D(45), CERO, 1, CERO, CERO, 0, D(45), CERO)
    # Los DIV con documento propio (22 y 23) cuentan UNA vez, en lo propio (R7)
    assert filas[1005] == (D(80), D(30), D(50), 2, CERO, CERO, 0, D(30), D(50))
    assert filas[1009] == (CERO, CERO, CERO, 0, CERO, D(50), 1, CERO, D(50))
    assert filas[1011] == (CERO, CERO, CERO, 0, D(10), CERO, 1, D(10), CERO)


def test_f169_sandbox_r9_una_baja_no_suma(conexion) -> None:
    with conexion.transaction(force_rollback=True):
        conexion.execute("UPDATE tesoreria.efectos SET estado_tesoreria = 'BAJA' WHERE efecto_id = 50")
        assert _uno(conexion, """SELECT cobrado_agrupado, pendiente_agrupado, num_efectos_agrupados
                                 FROM ventas.v_factura_cobro WHERE factura_id = 1001""") == (
            D(30), D(20), 2)


def test_f169_sandbox_r10_el_seguimiento_con_los_totales(conexion) -> None:
    from etl_sigrid.domain import ventas as v

    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT s.certificacion_id, s.emitido, s.cobrado, s.pendiente, s.estado_seguimiento
        FROM ventas.v_seguimiento_certificacion s""")}
    assert filas == {
        4001: (D(1050), D(1030), D(20), "COBRADA_PARCIAL"),
        4002: (D(10), D(10), CERO, "COBRADA"),   # antes, FACTURADA_SIN_EFECTO
        4003: (D(45), D(45), CERO, "COBRADA"),
        4004: (D(50), CERO, D(50), "PENDIENTE_COBRO"),
    }
    for emitido, cobrado, _pendiente, estado in filas.values():
        assert estado == v.estado_seguimiento(3, 1, 1, emitido, cobrado)


# ===========================================================================
# R11, R12 · los apuntes y su documento
# ===========================================================================


def test_f169_sandbox_r11_apuntes_con_clase_y_documento(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT apunte_id, cuenta_id, clase, importe, origen_apunte, factura_id, obra_id, asiento_id
        FROM retenciones.apuntes_contables_cliente""")}
    assert len(filas) == 19
    assert filas[1] == (9001, "SALDO_INICIAL", D(500), "SIN_DOCUMENTO", None, None, 8100)
    assert filas[2][1] == "CIERRE" and filas[3][1] == "APERTURA"
    assert filas[11] == (9001, "ALTA", D(50), "FACTURA", 1001, None, 8001)
    assert filas[16] == (9002, "BAJA", D(-200), "FACTURA", 1006, None, 8006)
    assert filas[21] == (9001, "BAJA", D(-105), "COBRO", None, None, 8020)
    assert filas[24] == (9002, "BAJA", D(-6), "COBRO", None, 501, 8023)
    assert filas[25] == (9001, "BAJA", D(-12), "SIN_DOCUMENTO", None, 500, 8030)
    assert filas[26] == (9001, "ALTA", D(3), "OTRO_DOCUMENTO", None, None, 8031)


def test_f169_sandbox_r11_dos_facturas_en_un_asiento_fallan(conexion) -> None:
    mensaje = _falla(conexion, "INSERT INTO raw.rac VALUES (90, 1002, 8001)",
                     SQL / "retenciones" / "08_saldo_cliente.sql")
    assert "F-169 R11: 1 asientos" in mensaje and "asiento 8001" in mensaje


def test_f169_sandbox_r12_el_saldo_por_cuenta(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT cuenta_id, altas, bajas, saldo_inicial, saldo, saldo_anterior_2016, num_apuntes
        FROM retenciones.saldo_contable_cliente""")}
    assert filas == {
        9001: (D(261), D(-171), D(500), D(590), D(500), 13),
        9002: (D(300), D(-206), CERO, D(94), CERO, 3),
        9003: (D(70), CERO, CERO, D(70), CERO, 1),
    }


# ===========================================================================
# R14-R22 · la conciliación, partida a partida
# ===========================================================================


def _partidas(c, cuenta: int) -> dict:
    filas = _filas(c, f"""
        SELECT tipo_partida, factura_id, efecto_id, apunte_id, categoria,
               importe_contable, importe_efectos, aporta, obra_id, cliente_id
        FROM ventas.retencion_conciliacion WHERE cuenta_id = {cuenta}""")
    salida = {f[:5]: f[5:] for f in filas}
    assert len(salida) == len(filas)
    return salida


def test_f169_sandbox_r16_r22_cuenta_9001(conexion) -> None:
    def cuadra(x: int, obra: int) -> tuple:
        return (D(x), D(x), CERO, obra, 100)

    assert _partidas(conexion, 9001) == {
        ("FACTURA", 1001, None, None, "CUADRA"): cuadra(50, 500),
        ("FACTURA", 1002, None, None, "CUADRA"): cuadra(30, 500),
        ("FACTURA", 1003, None, None, "CUADRA"): cuadra(20, 501),
        ("FACTURA", 1004, None, None, "CUADRA"): cuadra(45, 500),
        ("FACTURA", 1005, None, None, "CUADRA"): cuadra(80, 501),
        ("FACTURA", 1007, None, None, "CUADRA"): cuadra(8, 500),
        ("FACTURA", 1010, None, None, "CUADRA"): cuadra(25, 501),
        # La remesa de 105 cobra el 4 (45) y el DIV 20 (60), y este va a sus tres facturas (R22)
        ("EFECTO", 1004, 4, None, "CUADRA"): (D(-45), D(-45), CERO, 500, 100),
        ("EFECTO", 1001, 20, None, "CUADRA"): (D(-30), D(-30), CERO, 500, 100),
        ("EFECTO", 1002, 20, None, "CUADRA"): (D(-18), D(-18), CERO, 500, 100),
        ("EFECTO", 1003, 20, None, "CUADRA"): (D(-12), D(-12), CERO, 501, 100),
        ("EFECTO", 1005, 23, None, "CUADRA"): (D(-30), D(-30), CERO, 501, 100),
        ("EFECTO", 1010, 8, None, "COBRO_DESCUADRADO"): (D(-24), D(-25), D(1), 501, 100),
        ("EFECTO", 1007, 6, None, "EFECTO_ANULADO"): (CERO, D(-8), D(8), 500, 100),
        ("EFECTO", None, 30, None, "EFECTO_SIN_ORIGEN"): (CERO, D(15), D(-15), None, 100),
        ("ASIENTO", None, None, 1, "ASIENTO_SIN_DOCUMENTO"): (D(500), CERO, D(500), None, 100),
        ("ASIENTO", None, None, 25, "ASIENTO_SIN_DOCUMENTO"): (D(-12), CERO, D(-12), 500, 100),
        ("ASIENTO", None, None, 26, "ASIENTO_SIN_DOCUMENTO"): (D(3), CERO, D(3), None, 100),
    }  # 590 - (40 + 50 + 15) = 485 = 1 + 8 - 15 + 500 - 12 + 3: sin residuo


#: Review 1, cambio 4: un AGR LIQUIDADO (73, 100,00 sin cobro: COBRO_DESCUADRADO) que agrupa
#: tres originales de 1 EUR (fraccion 1/3 cada uno): de la 1001, de la 1002 y uno sin
#: documento. 100 no se divide entre tres: el centimo de mas va a la SEGUNDA fila del
#: orden del oraculo (factura ascendente y la fila sin factura al final).
AGR_A_TERCIOS = """
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj, fec) VALUES
  (70, 24, 'FV1001_09', 'e', 1, 1, 20250701, 0), (71, 24, 'FV1002_09', 'e', 1, 1, 20250701, 0),
  (72, 24, 'MAN9', 'e', 1, 1, 20250701, 0), (73, 24, 'AGR25/0073', 'agr', 1, 10, 0, 0);
INSERT INTO raw.cob (ide, retide, conide, entide, cenide, cueide, tot, fecven, fecrea) VALUES
  (70, 0, 1001, 100, 900, 9001, 1, 20260101, 0), (71, 0, 1002, 100, 900, 9001, 1, 20260101, 0),
  (72, 0, 0, 100, 900, 9001, 1, 20260101, 0), (73, 0, 0, 100, 900, 9001, 100, 20260101, 0);
INSERT INTO raw.cypcyp (ide, oriide, deside, tip, fec) VALUES
  (70, 70, 73, 0, 20250701), (71, 71, 73, 0, 20250701), (72, 72, 73, 0, 20250701);
"""


def test_f169_sandbox_r22_el_centimo_va_a_la_fila_del_oraculo(conexion) -> None:
    """R22 al centimo: cada fila del AGR 73 aporta lo que dice el oraculo, en su orden.

    Con `NULLS FIRST` en el reparto de `06d` (la mutacion S2 del reviewer) el centimo
    se iria a la 1001 y las sumas por efecto seguirian cuadrando: solo esto lo ve.
    """
    from etl_sigrid.domain.ventas_conciliacion import prorrateo, reparto_agrupado

    with conexion.transaction(force_rollback=True):
        conexion.execute(AGR_A_TERCIOS)
        _construir(conexion)
        filas = _filas(conexion, """
            SELECT factura_id, categoria, importe_contable, importe_efectos, aporta
            FROM ventas.retencion_conciliacion
            WHERE tipo_partida = 'EFECTO' AND efecto_id = 73""")
        assert sorted(filas, key=lambda f: (f[0] is None, f[0] or 0)) == [
            (1001, "COBRO_DESCUADRADO", CERO, D("-33.33"), D("33.33")),
            (1002, "COBRO_DESCUADRADO", CERO, D("-33.34"), D("33.34")),
            (None, "COBRO_DESCUADRADO", CERO, D("-33.33"), D("33.33")),
        ]
        # Lo mismo que el oraculo, con su orden de filas y su prorrateo
        enlaces = {73: [(70, 0), (71, 0), (72, 0)]}
        importes = {70: D(1), 71: D(1), 72: D(1), 73: D(100)}
        documento = {70: (1001, 11), 71: (1002, 11), 72: (None, None)}
        reparto = reparto_agrupado(73, enlaces, importes, documento)
        assert [r.factura_id for r in reparto] == [1001, 1002, None]
        partes = prorrateo(D("-100.00"), [r.fraccion for r in reparto])
        aportes = {f[0]: f[4] for f in filas}
        assert [aportes[r.factura_id] for r in reparto] == [-p for p in partes]
        assert _descuadres(conexion) == [], "la suma de aporta sigue siendo la diferencia"


def test_f169_sandbox_r16_r21_cuentas_9002_y_9003(conexion) -> None:
    assert _partidas(conexion, 9002) == {
        ("FACTURA", 1008, None, None, "RETESP_SIN_EFECTO"): (D(300), CERO, D(300), 501, 101),
        ("FACTURA", 1006, None, None, "FACTURA_FINAL_RETENCION"): (D(-200), CERO, D(-200), 501, 101),
        ("EFECTO", None, 31, None, "EFECTO_SIN_ORIGEN_FACTURADO"): (CERO, D(200), D(-200), 501, 101),
        ("COBRO", None, None, 24, "COBRO_OTRA_CUENTA"): (D(-6), CERO, D(-6), 501, 101),
    }  # 94 - 200 = -106
    assert _partidas(conexion, 9003) == {
        ("FACTURA", 1009, None, None, "CUADRA"): (D(70), D(70), CERO, 500, None),
        # La division parcial: 70 que pasaron a un solo DIV de 50
        ("RESIDUO", None, None, None, "SIN_EXPLICAR"): (CERO, D(-20), D(20), None, None),
    }


def _descuadres(c) -> list[tuple]:
    return _filas(c, """
        SELECT q.cuenta_id, q.diferencia, SUM(c.aporta) FROM retenciones.v_cuadre_cliente q
        LEFT JOIN ventas.retencion_conciliacion c ON c.cuenta_id = q.cuenta_id
        GROUP BY 1, 2 HAVING q.diferencia <> COALESCE(SUM(c.aporta), 0)""")


def test_f169_sandbox_r15_suma_la_diferencia_de_cada_cuenta(conexion) -> None:
    assert _descuadres(conexion) == []
    assert _uno(conexion, """SELECT bool_and(aporta = importe_contable - importe_efectos)
                             FROM ventas.retencion_conciliacion""") == (True,)


def _guarda_r15() -> str:
    texto = (_dir_ventas() / "06d_conciliacion_retencion.sql").read_text(encoding="utf-8")
    bloques = re.findall(r"DO \$\$.*?END \$\$;", texto, re.S)
    [guarda] = [b for b in bloques if "F-169 R15" in b]
    return guarda


@pytest.mark.parametrize(("estropeo", "trozos"), [
    ("UPDATE ventas.retencion_conciliacion SET aporta = aporta + 0.01 WHERE apunte_id = 1",
     ("R15: 1 cuentas", "la 9001", "485.01", "485.00")),
    ("DELETE FROM ventas.retencion_conciliacion WHERE cuenta_id = 9003",
     ("R15: 1 cuentas", "la 9003", "20.00")),
])
def test_f169_sandbox_r15_la_guarda_tumba_con_la_cuenta_y_las_cifras(conexion, estropeo, trozos) -> None:
    import psycopg

    conexion.execute(_guarda_r15())
    with pytest.raises(psycopg.errors.RaiseException) as error, conexion.transaction():
        conexion.execute(estropeo)
        conexion.execute(_guarda_r15())
    for trozo in trozos:
        assert trozo in str(error.value), str(error.value)


# ===========================================================================
# R24-R27 · por cuenta, cliente, obra y factura
# ===========================================================================

CATEGORIAS_SQL = """retesp_sin_efecto, factura_final_retencion, factura_sin_recargo,
    otra_retencion_sin_efecto, cobro_descuadrado, cobro_otra_cuenta, efecto_anulado,
    efecto_sin_origen, efecto_sin_origen_facturado, asiento_sin_documento, diferencia_sin_explicar"""


def _once(**valores) -> tuple:
    nombres = [n.strip() for n in CATEGORIAS_SQL.split(",")]
    assert set(valores) <= set(nombres)
    return tuple(D(valores.get(n, 0)) for n in nombres)


C9001 = _once(cobro_descuadrado=1, efecto_anulado=8, efecto_sin_origen=-15, asiento_sin_documento=491)
C9002 = _once(retesp_sin_efecto=300, factura_final_retencion=-200, cobro_otra_cuenta=-6,
              efecto_sin_origen_facturado=-200)
C9003 = _once(diferencia_sin_explicar=20)


def test_f169_sandbox_r24_retencion_cuenta(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(
        conexion, f"SELECT cuenta_id, diferencia, {CATEGORIAS_SQL} FROM ventas.retencion_cuenta")}
    assert filas == {9001: (D(485), *C9001), 9002: (D(-106), *C9002), 9003: (D(20), *C9003)}
    for diferencia, *categorias in filas.values():
        assert diferencia == sum(categorias), "la diferencia entera, en once columnas"


def test_f169_sandbox_r25_v_retencion_cliente(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(
        conexion, f"SELECT cliente_id, diferencia, {CATEGORIAS_SQL} FROM ventas.v_retencion_cliente")}
    assert filas == {100: (D(485), *C9001), 101: (D(-106), *C9002)}, "la 9003 no tiene cliente"


def test_f169_sandbox_r26_v_retencion_obra(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, f"""
        SELECT obra_id, importe_contable, importe_efectos, {CATEGORIAS_SQL}
        FROM ventas.v_retencion_obra""")}
    assert filas == {
        500: (D(98), D(102), *_once(efecto_anulado=8, asiento_sin_documento=-12)),
        501: (D(153), D(258), *_once(
            retesp_sin_efecto=300, factura_final_retencion=-200, cobro_otra_cuenta=-6,
            efecto_sin_origen_facturado=-200, cobro_descuadrado=1)),
        None: (D(503), D(-5), *_once(efecto_sin_origen=-15, asiento_sin_documento=503,
                                     diferencia_sin_explicar=20)),
    }
    # Entera: el saldo contable (754) y lo vivo (355) de las tres cuentas
    assert sum(f[0] for f in filas.values()) == _uno(
        conexion, "SELECT SUM(saldo_contable) FROM retenciones.v_cuadre_cliente")[0] == D(754)
    assert sum(f[1] for f in filas.values()) == _uno(
        conexion, "SELECT SUM(viva_efectos) FROM retenciones.v_cuadre_cliente")[0] == D(355)


def test_f169_sandbox_r27_retencion_factura(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT factura_id, efectos_agrupada, agrupado_viva, agrupado_liquidada
        FROM ventas.retencion_factura WHERE efectos_agrupada <> 0""")}
    assert filas == {
        1001: (D(50), D(20), D(30)), 1002: (D(30), D(12), D(18)), 1003: (D(20), D(8), D(12)),
        1005: (D(80), CERO, CERO),  # sus DIV llevan la factura: ya estan en viva y liquidada
        1007: (D(8), CERO, CERO), 1009: (D(70), D(50), CERO),
    }, "el AGR 50 (9010) no es de retencion"


# ===========================================================================
# R23 · datos aleatorios: el SQL = el oráculo
# ===========================================================================


def _datos_aleatorios(semilla: int) -> str:
    """Un `raw` de retención cualquiera: estados, cadenas, remesas y apuntes al azar."""
    az = random.Random(semilla)
    cuentas = [9001, 9002, 9003]

    def imp() -> float:
        return az.choice([az.randint(-500, 3000), az.randint(1, 30000)]) / 100

    con = [(9001, 17, "4308000001", 0, 0), (9002, 17, "4308000002", 0, 0),
           (9003, 17, "4338000003", 0, 0), (3000, 15, "FC1", 0, 0)]
    cob, cyp, apu, rac, dvf, rec = [], [], [], [], [], []
    for f in range(1001, 1041):
        con.append((f, 11, f"FV{f}", 2, 0))
        dvf.append((f, 100, az.choice([900, 901, 0])))
        for _ in range(az.choice([0, 1, 1, 2])):
            rec.append((len(rec) + 1, f, 7, az.choice([*cuentas, 9010]), imp(), az.choice([0, 1, 4, 5])))

    def efecto(ide: int, serie: str, doc: int, cuenta: int, importe: float, baja: bool) -> None:
        est, fecbaj, fecrea = az.choice([(1, 0, 0), (1, 0, 20250101), (10, 0, 0)])
        if baja:
            est, fecbaj = az.choice([(1, 20250101), (15, 0), (14, 20250101)])
        con.append((ide, 24, f"{serie}/{ide}", est, fecbaj))
        cob.append((ide, az.choice([0, 7]), doc, 100, az.choice([900, 901, 0]), cuenta, importe, fecrea))

    libres = []  # los que aun pueden agruparse o dividirse
    for ide in range(1, 61):
        doc = az.choice([az.randint(1001, 1040)] * 8 + [0, 3000])
        cuenta = az.choice([*cuentas, 9001, 9010])
        importe = imp()
        efecto(ide, "FV", doc, cuenta, importe, False)
        libres.append((ide, doc, cuenta, importe))
    siguiente = 200
    for _ in range(40):
        az.shuffle(libres)
        if az.random() < 0.5:
            padres = [libres.pop() for _ in range(min(len(libres), az.randint(1, 4)))]
            total = round(sum(p[3] for p in padres), 2) + az.choice([0, 0, 0, 1.5])
            hijos = [("AGR", 0, total)]
        else:
            padres = [libres.pop()]
            parte = round(padres[0][3] * az.random(), 2)
            doc = az.choice([0, padres[0][1]])
            hijos = [("DIV", doc, parte), ("DIV", doc, round(padres[0][3] - parte, 2))][: az.choice([1, 2, 2])]
        for serie, doc, importe in hijos:
            efecto(siguiente, serie, doc, az.choice([padres[0][2]] * 9 + [9002]), importe, False)
            for p in padres:
                cyp.append((len(cyp) + 1, p[0], siguiente, 0 if serie == "AGR" else az.choice([1, 1, 2])))
            libres.append((siguiente, doc, padres[0][2], importe))
            siguiente += 1
    con_destino = {y[1] for y in cyp}
    for i, fila in enumerate(con):  # lo agrupado o dividido, y algun anulado, en BAJA
        if fila[1] == 24 and (fila[0] in con_destino or az.random() < 0.1):
            con[i] = (*fila[:3], *az.choice([(1, 20250101), (15, 0)]))
    for ide in range(400, 408):  # AGR manuales, alguno por el importe de una final
        efecto(ide, "AGR", 0, az.choice(cuentas), az.choice([100, 250, imp()]), az.random() < 0.2)

    def apunte(asiento: int, cuenta: int, importe: float, texto: str = "x") -> None:
        apu.append((len(apu) + 1, asiento, az.choice([20160101, 20250301]), cuenta, texto,
                    max(importe, 0), max(-importe, 0), az.choice([0, 900, 901, 999])))

    asiento = 8000
    for f in range(1001, 1041):
        asiento += 1
        rac.append((len(rac) + 1, f, asiento))
        for _ in range(az.choice([0, 1, 1, 2])):
            apunte(asiento, az.choice([*cuentas, 9010]), az.choice([imp(), -100, -250]))
    for _ in range(40):  # cobros de uno a tres efectos, a veces descuadrados o de otra cuenta
        asiento += 1
        elegidos = az.sample(cob, az.randint(1, 3))
        for e in elegidos:
            rac.append((len(rac) + 1, e[0], asiento))
        for cuenta in {az.choice([e[5]] * 5 + [9001]) for e in elegidos}:
            apunte(asiento, cuenta, -round(sum(e[6] for e in elegidos if e[5] == cuenta), 2)
                   + az.choice([0, 0, 0, 0.5]))
    for texto in ("Asiento de apertura", "Asiento de cierre", "a mano", "a mano", "con otro"):
        asiento += 1
        if texto == "con otro":
            rac.append((len(rac) + 1, 3000, asiento))
        for cuenta in cuentas:
            apunte(asiento, cuenta, imp(), texto)

    def valores(filas: list[tuple]) -> str:
        return ", ".join("(" + ", ".join(repr(v) if isinstance(v, str) else str(v) for v in f) + ")"
                         for f in filas)

    limpiar = " ".join(f"TRUNCATE raw.{t};" for t in TABLAS_RAW)
    return f"""{limpiar}
        INSERT INTO raw.cli (ide, cif, raz, perfis, cueretide) VALUES
          (100, 'A00000000', 'C SA', 0, 9001), (101, 'B00000000', 'D SA', 0, 9002);
        INSERT INTO raw.con (ide, tip, cod, est, fecbaj) VALUES {valores(con)};
        INSERT INTO raw.dvf (ide, entide, cenide) VALUES {valores(dvf)};
        INSERT INTO raw.dvfrec (ide, docide, recide, cueide, cuo, reccla) VALUES {valores(rec)};
        INSERT INTO raw.cob (ide, retide, conide, entide, cenide, cueide, tot, fecrea) VALUES {valores(cob)};
        INSERT INTO raw.cypcyp (ide, oriide, deside, tip) VALUES {valores(cyp)};
        INSERT INTO raw.apu (ide, asiide, fec, cueide, res, deb, hab, cenide) VALUES {valores(apu)};
        INSERT INTO raw.rac (ide, conide, asiide) VALUES {valores(rac)};"""


def _oraculo_partidas(c, cuenta: int) -> dict:
    """La cuenta, por `conciliar_cuenta`, con lo que `retenciones` publica y `raw` enlaza."""
    from etl_sigrid.domain import ventas_conciliacion as vc

    apuntes = [vc.Apunte(*f) for f in _filas(c, f"""
        SELECT apunte_id, asiento_id, importe, origen_apunte, factura_id
        FROM retenciones.apuntes_contables_cliente
        WHERE cuenta_id = {cuenta} AND clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL')""")]
    enlaces = _filas(c, ENLACES_COBRO)
    con_padre = {e[1] for e in enlaces}
    con_destino = {e[0] for e in enlaces}
    asientos: dict[int, set[int]] = defaultdict(set)
    for efecto, asiento in _filas(c, "SELECT conide, asiide FROM raw.rac WHERE asiide <> 0"):
        asientos[efecto].add(asiento)
    efectos = [vc.Efecto(
        efecto_id=ide, importe=importe, estado=estado, factura_id=doc if tipo == 11 else None,
        con_documento=doc is not None, con_padre=ide in con_padre, con_destino=ide in con_destino,
        asientos=frozenset(asientos[ide]),
    ) for ide, importe, estado, doc, tipo in _filas(c, f"""
        SELECT movimiento_id, importe, estado, documento_id, tipo_documento
        FROM retenciones.movimientos WHERE sentido = 'CLIENTE' AND cuenta_id = {cuenta}""")]
    recargos = {f[0]: f[1:] for f in _filas(c, f"""
        SELECT f.factura_id, f.retencion_retesp,
               COALESCE((SELECT r.retencion FROM ventas.retencion_factura r
                         WHERE r.factura_id = f.factura_id AND r.cuenta_id = {cuenta}), 0)
        FROM ventas.facturas f""")}
    salida: dict = {}
    for p in vc.conciliar_cuenta(apuntes, efectos, recargos):
        clave = (p.tipo_partida, p.factura_id if p.tipo_partida == "FACTURA" else None,
                 p.efecto_id, p.apunte_id, p.categoria)
        assert clave not in salida, clave
        salida[clave] = (p.importe_contable, p.importe_efectos, p.aporta)
    return salida


def _comparar_partidas(c) -> tuple[int, set[str]]:
    total, categorias = 0, set()
    for (cuenta,) in _filas(c, "SELECT cuenta_id FROM retenciones.v_cuadre_cliente"):
        sql = {f[:5]: f[5:] for f in _filas(c, f"""
            SELECT tipo_partida, CASE WHEN tipo_partida = 'FACTURA' THEN factura_id END, efecto_id,
                   apunte_id, categoria, SUM(importe_contable), SUM(importe_efectos), SUM(aporta)
            FROM ventas.retencion_conciliacion WHERE cuenta_id = {cuenta} GROUP BY 1, 2, 3, 4, 5""")}
        assert sql == _oraculo_partidas(c, cuenta), cuenta
        total += len(sql)
        categorias |= {k[4] for k in sql}
    return total, categorias


def test_f169_sandbox_r23_las_partidas_son_las_del_oraculo(conexion) -> None:
    total, _ = _comparar_partidas(conexion)
    assert total == 22


CATEGORIAS_EN_ALEATORIO: set[str] = set()


@pytest.mark.parametrize("semilla", range(40))
def test_f169_sandbox_r23_aleatorio_igual_al_oraculo(conexion, semilla) -> None:
    with conexion.transaction(force_rollback=True):
        conexion.execute(_datos_aleatorios(semilla))
        _construir(conexion)  # las guardas R8, R15 y las de F-040 corren dentro
        assert _comparar_reparto(conexion) > 10
        assert _descuadres(conexion) == []
        total, categorias = _comparar_partidas(conexion)
        # Nada de lo agrupado se pierde: lo atribuido a facturas y a motivos es el efecto entero
        assert _filas(conexion, """
            SELECT e.efecto_id FROM tesoreria.efectos e
            JOIN ventas.cobro_agrupado_factura a USING (efecto_id)
            GROUP BY e.efecto_id, e.importe
            HAVING abs(SUM(e.importe * a.fraccion) - e.importe) > 1e-6""") == []
    assert total > 60
    CATEGORIAS_EN_ALEATORIO.update(categorias)


def test_f169_sandbox_r23_el_aleatorio_pasa_por_todas_las_categorias(conexion) -> None:
    from etl_sigrid.domain import ventas_conciliacion as vc

    if not CATEGORIAS_EN_ALEATORIO:
        pytest.skip("los aleatorios no han corrido en esta sesión")
    assert set(vc.CATEGORIAS) == CATEGORIAS_EN_ALEATORIO
