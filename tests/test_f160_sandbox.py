# tests/test_f160_sandbox.py
"""
F-160 · El contraste (`sql/ventas/06c_contraste.sql`, sus funciones y sus
guardas), EJECUTADO contra un PostgreSQL desechable (R1-R18, R20-R22).

Solo con `F160_SANDBOX_DSN` (un Postgres local de usar y tirar); sin él,
`skip`. El fixture crea una BASE NUEVA y la borra al terminar: nunca se tira un
esquema (el veto de `tests/test_f067_reset.py`). Monta el `raw` de la sandbox
de F-040 (con sus tipos de la ingesta) y le añade lo que lee el contraste:
`raw.obrctr` con `coestr`, `raw.obrparpar` con `ctride`, `stg.presupuesto`,
`stg.fases`, `mart.fact_seguimiento_mensual` y `tesoreria.fn_coeficientes`,
copiada TAL CUAL de `sql/tesoreria/00_setup.sql`. Ejecuta los ficheros de
`build_ventas` en su orden (sin `06b`, que lee `retenciones`: su sandbox es la
de F-104).

El caso, a mano (cifras en `progress/impl_F-160.md`):

* Obra 500, corte en la fase 2 (la 3 suma 0): contrato 700 (13 + 6 = 1,19)
  con P1, P5 y P6; contrato 701 «ORDEN DE CAMBIO» sin `coestr` con P2 (fuera,
  sin coeficiente); contrato 702 con un código desconocido con P3
  (NO_RECONOCIDO); P4 sin contrato. Documentos del 700 y uno sin contrato.
* Obra 501: Q1 del contrato 703 (solo `RET5`: coeficiente 1), venta sin ámbito
  5 y tres certificaciones sin contrato: SOLO_DOCUMENTOS.
* Obra 502: solo ámbito 5 (SOLO_CERTIFICADO). Obra 503: solo venta.
"""

from __future__ import annotations

import os
import re
import uuid
from decimal import Decimal

import pytest

from etl_sigrid.domain import ventas_contraste as vc
from tests.test_f040_sandbox import DATOS, PARA_EL_AGRUPADO, RAW_DDL, fn_serie_de_tesoreria

DSN = os.environ.get("F160_SANDBOX_DSN")
D = Decimal

DDL_F160 = """
CREATE SCHEMA stg; CREATE SCHEMA mart;
-- F-099: `cod`, `res` y `raw.obrparpar` ya vienen del `RAW_DDL` de F-040
ALTER TABLE raw.obrctr ADD COLUMN IF NOT EXISTS cod varchar(24),
                       ADD COLUMN IF NOT EXISTS res varchar(128),
                       ADD COLUMN IF NOT EXISTS coestr text;
CREATE TABLE IF NOT EXISTS raw.obrparpar (ide integer, obride integer, tip integer,
                                          cod varchar(24), ctride integer);
CREATE TABLE stg.presupuesto (presupuesto_id bigint PRIMARY KEY, obra_id bigint NOT NULL,
                              partida_id bigint NOT NULL, ambito_id integer NOT NULL,
                              fase_num integer NOT NULL, importe numeric(18,2));
CREATE TABLE stg.fases (fase_id bigint PRIMARY KEY, obra_id bigint NOT NULL,
                        numero_fase integer NOT NULL, anio integer, mes integer);
CREATE TABLE mart.fact_seguimiento_mensual (fact_id bigserial PRIMARY KEY,
                                            obra_id bigint NOT NULL, partida_id bigint NOT NULL,
                                            anio_mes date NOT NULL, tipo_dato varchar(16) NOT NULL,
                                            concepto varchar(16) NOT NULL,
                                            importe_mes numeric(18,2) NOT NULL);
"""

DATOS_F160 = """
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj) VALUES
  (502, 3, '0502', 'OBRA 502', 1, 0, 0), (503, 3, '0503', 'OBRA 503', 1, 0, 0);
UPDATE raw.obrctr SET cod = 'CONT_PPAL', res = 'CONTRATO PRINCIPAL',
       coestr = E'COEF_RECGG|Gastos Generales|13||Total Ejecución Material\\r\\nCOEF_RECBI|Beneficio Industrial|6||Total Ejecución Material'
 WHERE ide = 700;
INSERT INTO raw.obrctr (ide, obride, cliide, cod, res, coestr) VALUES
  (701, 500, 1, 'OC1', 'ORDEN DE CAMBIO 1', NULL),
  (702, 500, 1, 'RARO', 'CONTRATO RARO', 'COEF_NUEVO|Algo|3||'),
  (703, 501, 2, 'RET', 'SOLO RETENCION', 'RET5|Retención 5%|5||');
INSERT INTO raw.obrparpar (ide, obride, tip, cod, ctride) VALUES
  (9000, 500, 0, '01', 700),
  (9001, 500, 1, '01.01', 700), (9002, 500, 1, '01.02', 701), (9003, 500, 1, '01.03', 702),
  (9004, 500, 1, '01.04', 0), (9005, 500, 1, '01.05', 700), (9006, 500, 1, '01.06', 700),
  (9101, 501, 1, 'Q1', 703), (9201, 502, 1, 'R1', 0), (9301, 503, 1, 'S1', 0);
-- Ambito 5 (la 3 suma 0 en la obra 500: el corte es la 2) y otros ambitos que no cuentan
INSERT INTO stg.presupuesto (presupuesto_id, obra_id, partida_id, ambito_id, fase_num, importe) VALUES
  (1, 500, 9001, 5, 0, 99999), (2, 500, 9001, 5, 1, 300), (3, 500, 9001, 5, 2, 2800),
  (4, 500, 9001, 5, 3, 0), (5, 500, 9002, 5, 2, 150), (6, 500, 9003, 5, 2, 40),
  (7, 500, 9004, 5, 2, 10.05), (8, 500, 9005, 5, 1, 70), (9, 500, 9006, 5, 2, 10.05),
  (10, 500, 9001, 7, 2, 5555), (11, 500, 9001, 13, 2, 7777),
  (12, 502, 9201, 5, 1, 500), (13, 501, 9101, 7, 1, 30);
INSERT INTO stg.fases (fase_id, obra_id, numero_fase, anio, mes) VALUES
  (1, 500, 1, 2026, 1), (2, 500, 2, 2026, 2), (3, 500, 3, 2026, 3);
INSERT INTO mart.fact_seguimiento_mensual (obra_id, partida_id, anio_mes, tipo_dato, concepto, importe_mes) VALUES
  (500, 9001, '2026-01-01', 'REAL', 'VENTA', 600), (500, 9001, '2026-02-01', 'REAL', 'VENTA', 400),
  (500, 9002, '2026-02-01', 'REAL', 'VENTA', 200), (500, 9003, '2026-01-01', 'REAL', 'VENTA', 50),
  (500, 9005, '2026-03-01', 'REAL', 'VENTA', 100),
  (500, 9001, '2026-04-01', 'PLANIFICADO', 'VENTA', 12345),
  (500, 9001, '2026-02-01', 'REAL', 'COSTE', 999),
  (501, 9101, '2026-02-01', 'REAL', 'VENTA', 30),
  (503, 9301, '2026-01-01', 'REAL', 'VENTA', 70);
-- O1 de la review: en Sigrid el RETESP va en POSITIVO (0702: +235.500,98; en las
-- certificaciones, +14,18 M EUR), y la base es lo de antes MENOS el RETESP. La
-- sandbox de F-040 lo trae en negativo; aqui se alinea con Azure.
UPDATE raw.cerrec SET cuo = -cuo WHERE reccla = 1;
UPDATE raw.dvfrec SET cuo = -cuo WHERE reccla = 1;
"""

FICHEROS = (
    "00_guarda_entrada.sql",  # F-169: la guarda R31, la primera
    "00_setup.sql", "01_clientes.sql", "02_facturas.sql", "03_certificaciones.sql",
    "04_enlace.sql", "04b_cobro_agrupado.sql", "05_vistas.sql", "06_restringida.sql",
    "06c_contraste.sql", "07_guardas.sql",
)
#: `06b` y `06d` (F-169) leen `retenciones`: sus sandboxes son las de F-104 y F-169.
#: `06e`-`06g` (F-099), la de F-099.
FUERA_DE_ESTA_SANDBOX = ("06b_retencion_cliente.sql", "06d_conciliacion_retencion.sql",
                         "06e_contratos.sql", "06f_partida_contrato.sql",
                         "06g_documento_adjuntos.sql")


def _dir_sql():
    from etl_sigrid.application.steps.build_ventas_step import DIR_SQL_VENTAS

    return DIR_SQL_VENTAS


def _fn_coeficientes_de_tesoreria() -> str:
    """`tesoreria.fn_coeficientes` tal cual está en su `00_setup.sql` (no se copia a mano)."""
    texto = (_dir_sql().parent / "tesoreria" / "00_setup.sql").read_text(encoding="utf-8")
    m = re.search(r"CREATE OR REPLACE FUNCTION tesoreria\.fn_coeficientes\(f TEXT\).*?\$\$;",
                  texto, re.S)
    assert m, "no está tesoreria.fn_coeficientes"
    return m.group(0)


def _ejecutar(c, fichero: str) -> None:
    c.execute((_dir_sql() / fichero).read_text(encoding="utf-8"))


def _reconstruir(c) -> None:
    """Todo `build_ventas` (sin `06b`) otra vez, guardas incluidas."""
    for fichero in FICHEROS:
        _ejecutar(c, fichero)


@pytest.fixture(scope="module")
def conexion():
    if not DSN:
        pytest.skip("sin F160_SANDBOX_DSN: la sandbox SQL de F-160 no se ejecuta")
    import psycopg
    from psycopg.conninfo import make_conninfo

    from etl_sigrid.application.steps.build_ventas_step import SUB_PASOS

    base = f"f160_sandbox_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{base}"')
    try:
        with psycopg.connect(make_conninfo(DSN, dbname=base), autocommit=True) as c:
            c.execute(RAW_DDL)
            c.execute(DATOS)
            c.execute(DDL_F160)
            c.execute(DATOS_F160)
            c.execute(_fn_coeficientes_de_tesoreria())
            c.execute(PARA_EL_AGRUPADO)  # F-169: lo que lee `04b`
            c.execute(fn_serie_de_tesoreria())
            pasos = [s for s in SUB_PASOS if s.sql_file not in FUERA_DE_ESTA_SANDBOX]
            assert tuple(s.sql_file for s in pasos) == FICHEROS
            for sub in pasos:
                _ejecutar(c, sub.sql_file)
            yield c
    finally:
        with psycopg.connect(DSN, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{base}" WITH (FORCE)')


def _filas(c, sql: str, *params) -> list[tuple]:
    return c.execute(sql, params or None).fetchall()


def _uno(c, sql: str, *params):
    return c.execute(sql, params or None).fetchone()


# ===========================================================================
# 1 · las funciones = el oráculo
# ===========================================================================

COESTRS = [
    None, "", "   ", "\r\n\r\n",
    "COEF_RECGG|Gastos Generales|3.5||x\r\nCOEF_RECBI|Beneficio Industrial|3.5||x",
    "COEF_RECGG|Gastos Generales+Beneficio Industrial|23.79||Total Ejecución Material",
    "COEF_RECBI|BI|7||",
    "COEF_RECBI|BI|23||\r\nCOEF_RECCC|CC|1.5||\r\nCOEF_RECSYS|SyS|3.5||",
    "COEF_RECGG|GG|13||\r\nCOEF_RECBI|BI|6||\r\nCOEF_DESADJ|Baja|-12.77||",
    "COEF_RECGG|GG|13||\nCOEF_RECBI|BI|6||\nCOEF_RECCC|CC|1.5||\nCOEF_RECSYS|SyS|3.5||\n"
    "COEF_DESADJ|Baja|-10||",
    "  COEF_RECGG|GG| 13 ||  \r\n\r\n  ",
    "RET5|x|5||", "RET10|x|10||", "RET5T|x|5||", "RETESP|x|5||", "RETN|x|5||\r\nRETNT|y|5||",
    "RET5|x|5||\r\nCOEF_RECGG|GG|13||\r\nRETESP|x|abc||",
    "COEF_NUEVO|x|3||", "COEF_RECGG|GG|13||\r\nCOEF_RAROS|x|1||", "COEF_RECGG|GG|abc||",
    "COEF_RECGG|GG|13,5||", "COEF_RECGG",
]


@pytest.mark.parametrize("coestr", COESTRS)
def test_f160_sandbox_r5_coeficiente_igual_al_oraculo(conexion, coestr) -> None:
    (coef,) = _uno(conexion, "SELECT ventas.fn_coeficiente_certificacion(%s::TEXT)", coestr)
    assert coef == vc.coeficiente_certificacion(coestr)


CUADRES = [(D("5735687.76"), D("5735688.05")), (D(100), D(1099)), (D(100000), D(101000)),
           (D(100000), D(102100)), (D(1000), D(2000)), (D("1000.01"), D(2000)),
           (D(5), D(0)), (D(5000), None), (None, D(5000)), (D(0), D(5000)), (D(0), D(0)),
           (None, None), (D(-500), D(-490)), (D(200000), D(100000))]


@pytest.mark.parametrize(("ambito", "documentos"), CUADRES)
def test_f160_sandbox_r11_cuadre_igual_al_oraculo(conexion, ambito, documentos) -> None:
    (cuadre,) = _uno(conexion, "SELECT ventas.fn_cuadre_documentos(%s::NUMERIC, %s::NUMERIC)",
                     ambito, documentos)
    assert cuadre == vc.cuadre_documentos(ambito, documentos)


CLASES = [(False, D(1), D("1.19")), (True, None, D("1.19")), (True, D("1.19"), D("1.19")),
          (True, D("1.0703"), D("1.07")), (True, D("1.0705"), D("1.07")),
          (True, D(1), D("1.19")), (True, D("1.19"), D(1)), (True, D(1), D(1)),
          (True, D("1.07"), D("1.2379")), (True, D("1.07"), None), (None, D(1), D(1))]


@pytest.mark.parametrize(("tiene", "coef", "mayoritario"), CLASES)
def test_f160_sandbox_r14_clase_igual_al_oraculo(conexion, tiene, coef, mayoritario) -> None:
    (clase,) = _uno(conexion,
                    "SELECT ventas.fn_clase_coeficiente(%s::BOOLEAN, %s::NUMERIC, %s::NUMERIC)",
                    tiene, coef, mayoritario)
    assert clase == vc.clase_coeficiente(bool(tiene), coef, mayoritario)


NOMBRES = ["REVISION DE PRECIOS 2024", "Revisión precios", "REV. PRECIOS",
           "PRECIOS CONTRADICTORIOS", "contradictorio nº 3", "ORDEN DE CAMBIO 3", "ORDENES CAMBIO",
           "MODIFICADO Nº1", "AMPLIACION GARAJE", "MEJORAS FACHADA", "UD SIN COEFICIENTES",
           "CONTRADICTORIOS ORDEN DE CAMBIO", "CONT_PPAL", "", None, "REVISIÓN DE PRECIOS"]


@pytest.mark.parametrize("nombre", NOMBRES)
def test_f160_sandbox_r15_pista_igual_al_oraculo(conexion, nombre) -> None:
    (pista,) = _uno(conexion, "SELECT ventas.fn_pista_contrato(%s::TEXT)", nombre)
    assert pista == vc.pista_contrato(nombre)


# ===========================================================================
# 2 · el caso construido a mano
# ===========================================================================


def test_f160_sandbox_r1_r7_contraste_partida(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT partida_id, obra_id, contrato_id, producido_origen, fase_corte_certificacion,
               mes_corte_certificacion::TEXT, certificado_ambito_origen,
               coeficiente_certificacion, estado_coeficiente, certificado_origen,
               pendiente_certificar, mes_ultimo_cierre::TEXT, codigo_obra, codigo_partida,
               codigo_contrato
        FROM ventas.contraste_partida""")}
    # R1: el capítulo 9000 (sin venta ni ámbito) no entra; P5 entra por la venta
    assert set(filas) == {9001, 9002, 9003, 9004, 9005, 9006, 9101, 9201, 9301}
    esperado = {
        9001: (500, 700, D(1000), 2, "2026-02-01", D(2800), D("1.19"), "CON_COEFICIENTES",
               D("3332.00"), D("-2332.00")),
        9002: (500, 701, D(200), 2, "2026-02-01", D(150), D(1), "SIN_COEFICIENTES",
               D("150.00"), D("50.00")),
        9003: (500, 702, D(50), 2, "2026-02-01", D(40), None, "NO_RECONOCIDO", None, None),
        9004: (500, None, D(0), 2, "2026-02-01", D("10.05"), D(1), "SIN_CONTRATO",
               D("10.05"), D("-10.05")),
        9005: (500, 700, D(100), 2, "2026-02-01", D(0), D("1.19"), "CON_COEFICIENTES",
               D("0.00"), D("100.00")),
        9006: (500, 700, D(0), 2, "2026-02-01", D("10.05"), D("1.19"), "CON_COEFICIENTES",
               D("11.96"), D("-11.96")),
        # R3: sin fase de corte, sin certificado de ámbito; R4/D12: solo RET5 = 1
        9101: (501, 703, D(30), None, None, None, D(1), "SIN_COEFICIENTES", None, None),
        9201: (502, None, D(0), 1, None, D(500), D(1), "SIN_CONTRATO", D("500.00"),
               D("-500.00")),
        9301: (503, None, D(70), None, None, None, D(1), "SIN_CONTRATO", None, None),
    }
    for partida, valores in esperado.items():
        assert filas[partida][:10] == valores, partida
    assert filas[9001][10:] == ("2026-03-01", "0500", "01.01", "CONT_PPAL")
    assert filas[9201][10] is None, "sin venta real no hay último cierre"


def test_f160_sandbox_r6_igual_al_oraculo_por_partida(conexion) -> None:
    for ambito, coef, cert, estado, contrato in _filas(conexion, """
            SELECT certificado_ambito_origen, coeficiente_certificacion, certificado_origen,
                   estado_coeficiente, contrato_id
            FROM ventas.contraste_partida WHERE certificado_ambito_origen IS NOT NULL"""):
        assert cert == vc.certificado_origen(ambito, coef)
        assert estado == vc.estado_coeficiente(contrato is not None, coef)


def test_f160_sandbox_r8_r16_contraste_contrato(conexion) -> None:
    filas = {(f[0], f[1]): f[2:] for f in _filas(conexion, """
        SELECT obra_id, contrato_id, producido_origen, certificado_ambito_origen,
               certificado_origen, certificado_no_reconocido, pendiente_certificar,
               certificado_documentos_a_cuenta, certificado_documentos_coeficientes,
               certificado_documentos_origen, retencion_retesp_origen,
               ultimo_mes_certificado::TEXT, cuadre_documentos, facturado_origen,
               certificado_sin_facturar, modalidad, clase_coeficiente, pista_nombre,
               num_partidas, num_certificaciones, coeficiente_certificacion
        FROM ventas.contraste_contrato""")}
    assert set(filas) == {(500, 700), (500, 701), (500, 702), (500, None), (501, 703),
                          (501, None), (502, None), (503, None)}
    assert filas[(500, 700)] == (
        D(1100), D("2810.05"), D("3343.96"), D(0), D("-2243.96"), D("140.10"), D("10.00"),
        D("150.10"), D("2.50"), "2026-02-01", "AMBITO_POR_ENCIMA", D("105.11"), D("44.99"),
        "PEM", "DENTRO", None, 3, 2, D("1.19"))
    assert filas[(500, 701)][:14] == (
        D(200), D(150), D("150.00"), D(0), D("50.00"), D(0), D(0), D(0), D(0), None,
        "SOLO_AMBITO", D(0), D(0), "PEC")
    assert filas[(500, 701)][14:17] == ("FUERA_SIN_COEF", "ORDEN_CAMBIO", 1)
    assert filas[(500, 702)][:5] == (D(50), D(40), None, D(40), None)
    assert filas[(500, 702)][10] is None and filas[(500, 702)][13:15] == (
        "NO_RECONOCIDO", "NO_RECONOCIDO")
    assert filas[(500, None)][:5] == (D(0), D("10.05"), D("10.05"), D(0), D("-10.05"))
    assert filas[(500, None)][7] == D("20.00") and filas[(500, None)][10] == "CUADRA"
    assert filas[(500, None)][13:15] == ("SIN_CONTRATO", "SIN_CONTRATO")
    assert filas[(500, None)][18] == D(1)
    # Obra 501: la fila del contrato y la de los documentos sin contrato
    assert filas[(501, 703)][:3] == (D(30), None, None)
    assert filas[(501, 703)][13:15] == ("PEC", "DENTRO")
    assert filas[(501, None)][:3] == (D(0), None, None)
    assert filas[(501, None)][7] == D("43.00") and filas[(501, None)][10] == "SOLO_DOCUMENTOS"
    assert filas[(501, None)][11:13] == (D("70.33"), D("-27.33"))
    assert filas[(501, None)][17] == 3


def test_f160_sandbox_r17_contraste_obra(conexion) -> None:
    filas = {f[0]: f[1:] for f in _filas(conexion, """
        SELECT obra_id, num_contratos, coeficiente_mayoritario, modalidad, cobertura,
               producido_origen, certificado_ambito_origen, certificado_origen,
               certificado_no_reconocido, pendiente_certificar, certificado_documentos_origen,
               facturado_origen, certificado_sin_facturar, certificado_fuera_coeficiente,
               certificado_sin_contrato, cuadre_documentos, mes_ultimo_cierre::TEXT,
               fase_corte_certificacion, mes_corte_certificacion::TEXT, codigo_obra
        FROM ventas.contraste_obra""")}
    assert set(filas) == {500, 501, 502, 503}
    assert filas[500] == (3, D("1.19"), "MIXTA", "AMBOS", D(1350), D("3010.10"), D("3504.01"),
                          D(40), D("-2204.01"), D("170.10"), D("105.11"), D("64.99"),
                          D("150.00"), D("10.05"), "AMBITO_POR_ENCIMA", "2026-03-01", 2,
                          "2026-02-01", "0500")
    assert filas[501][:5] == (1, D(1), "PEC", "AMBOS", D(30))
    assert filas[501][14] == "SOLO_DOCUMENTOS"
    assert filas[502][:4] == (0, None, "SIN_CONTRATO", "SOLO_CERTIFICADO")
    assert filas[502][14] == "SOLO_AMBITO" and filas[502][17] is None, "sin la fase en stg.fases"
    assert filas[503][3] == "SOLO_PRODUCCION" and filas[503][14] is None


def test_f160_sandbox_r14_mayoritario_igual_al_oraculo(conexion) -> None:
    for obra, mayoritario in _filas(conexion,
                                    "SELECT obra_id, coeficiente_mayoritario FROM ventas.contraste_obra"):
        pares = _filas(conexion, """
            SELECT coeficiente_certificacion, COALESCE(certificado_ambito_origen, 0)
            FROM ventas.contraste_contrato WHERE obra_id = %s AND contrato_id IS NOT NULL""", obra)
        assert mayoritario == vc.coeficiente_mayoritario(pares), obra


def test_f160_sandbox_r18_vistas_de_cobertura(conexion) -> None:
    cob = {(f[0], f[1]): f[2:] for f in _filas(conexion, """
        SELECT cobertura, cuadre_documentos, obras, producido_origen, certificado_origen,
               facturado_origen FROM ventas.v_cobertura_contraste""")}
    assert cob == {
        ("AMBOS", "AMBITO_POR_ENCIMA"): (1, D(1350), D("3504.01"), D("105.11")),
        ("AMBOS", "SOLO_DOCUMENTOS"): (1, D(30), None, D("70.33")),
        ("SOLO_CERTIFICADO", "SOLO_AMBITO"): (1, D(0), D("500.00"), D(0)),
        ("SOLO_PRODUCCION", None): (1, D(70), None, D(0)),
    }
    coef = {(f[0], f[1]): f[2:] for f in _filas(conexion, """
        SELECT estado_coeficiente, clase_coeficiente, partidas, obras, contratos,
               certificado_ambito_origen, certificado_origen
        FROM ventas.v_cobertura_coeficientes""")}
    assert coef[("CON_COEFICIENTES", "DENTRO")] == (3, 1, 1, D("2810.05"), D("3343.96"))
    assert coef[("SIN_COEFICIENTES", "FUERA_SIN_COEF")][:3] == (1, 1, 1)
    assert coef[("NO_RECONOCIDO", "NO_RECONOCIDO")][3:] == (D(40), None)
    assert coef[("SIN_CONTRATO", "SIN_CONTRATO")] == (3, 3, 0, D("510.05"), D("510.05"))
    assert coef[("SIN_COEFICIENTES", "DENTRO")][:3] == (1, 1, 1)


# ===========================================================================
# 3 · las guardas
# ===========================================================================


def test_f160_sandbox_r21_r22_la_guarda_pasa_con_lo_construido(conexion) -> None:
    _ejecutar(conexion, "07_guardas.sql")


@pytest.mark.parametrize(("estropeo", "trozo"), [
    ("UPDATE ventas.contraste_obra SET producido_origen = producido_origen + 1 WHERE obra_id = 500",
     "contraste_obra"),
    ("UPDATE ventas.contraste_partida SET producido_origen = producido_origen + 1 "
     "WHERE partida_id = 9002", "venta REAL"),
    ("UPDATE ventas.contraste_contrato SET certificado_documentos_origen = 0 "
     "WHERE obra_id = 501 AND contrato_id IS NULL", "certificaciones"),
    ("UPDATE ventas.contraste_partida SET certificado_origen = 1 WHERE partida_id = 9006",
     "coeficiente"),
    # H1 de la review: la quinta (contrato y obra a la vez, para que la 3 no salte antes)
    ("UPDATE ventas.contraste_contrato SET facturado_origen = facturado_origen + 1 "
     "WHERE obra_id = 501 AND contrato_id IS NULL; UPDATE ventas.contraste_obra "
     "SET facturado_origen = facturado_origen + 1 WHERE obra_id = 501", "facturas"),
])
def test_f160_sandbox_r21_la_guarda_revienta_con_su_cifra(conexion, estropeo, trozo) -> None:
    import psycopg

    conexion.execute("BEGIN")
    try:
        conexion.execute(estropeo)
        with pytest.raises(psycopg.errors.RaiseException) as error:
            conexion.execute((_dir_sql() / "07_guardas.sql").read_text(encoding="utf-8"))
        assert "F-160 R21: " in str(error.value) and trozo in str(error.value)
    finally:
        conexion.execute("ROLLBACK")


def test_f160_sandbox_r22_una_columna_personal_tumba_la_guarda(conexion) -> None:
    import psycopg

    conexion.execute("BEGIN")
    try:
        conexion.execute("ALTER TABLE ventas.contraste_obra ADD COLUMN telefono_cliente text")
        with pytest.raises(psycopg.errors.RaiseException, match="F-040 R24"):
            conexion.execute((_dir_sql() / "07_guardas.sql").read_text(encoding="utf-8"))
    finally:
        conexion.execute("ROLLBACK")


def test_f160_sandbox_r20_sin_una_fuente_falla_antes_de_borrar(conexion) -> None:
    import psycopg

    antes = _uno(conexion, "SELECT count(*) FROM ventas.contraste_partida")[0]
    conexion.execute("ALTER TABLE stg.fases RENAME TO fases_fuera")
    try:
        with pytest.raises(psycopg.errors.RaiseException, match=r"F-160 R20: faltan stg\.fases"):
            _ejecutar(conexion, "06c_contraste.sql")
    finally:
        conexion.execute("ALTER TABLE stg.fases_fuera RENAME TO fases")
    assert _uno(conexion, "SELECT count(*) FROM ventas.contraste_partida")[0] == antes


def test_f160_sandbox_idempotente(conexion) -> None:
    antes = _filas(conexion, "SELECT * FROM ventas.contraste_obra ORDER BY obra_id")
    _ejecutar(conexion, "06c_contraste.sql")
    _ejecutar(conexion, "07_guardas.sql")
    assert _filas(conexion, "SELECT * FROM ventas.contraste_obra ORDER BY obra_id") == antes


# ===========================================================================
# D2 confirmada (Control de Costes, 2026-12-10): los documentos son base + RETESP
# ===========================================================================


def test_f160_sandbox_d2_documentos_son_base_mas_retesp_caso_0702(conexion) -> None:
    """Caso de control de Elena Díaz (obra 0702, factura 26/03/0039): neto
    250.148,23 + GG+BI (20 % + 6 %) 63.470,36 = 313.618,59; RETESP 5 %
    15.680,93 restada -> base 297.937,66. La certificación va SIN retenciones:
    lo que el contraste cuenta como documentos es 313.618,59 = base / 0,95, y el
    RETESP queda aparte. Se ejecutan 03 y 06c dentro de una transacción que se
    deshace: el resto de la sandbox no cambia."""
    clave = "WHERE obra_id = 500 AND contrato_id = 700"
    sql_contrato = ("SELECT certificado_documentos_origen, retencion_retesp_origen, "
                    f"num_certificaciones FROM ventas.contraste_contrato {clave}")
    sql_factura = ("SELECT facturado_origen, certificado_sin_facturar "
                   f"FROM ventas.contraste_contrato {clave}")
    docs0, retesp0, num0 = _uno(conexion, sql_contrato)
    fac0, sin0 = _uno(conexion, sql_factura)
    conexion.execute("BEGIN")
    try:
        conexion.execute("""
            INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj) VALUES
              (4010, 54, '0500.CONT_PPAL.10', 'c10', 1, 3, 0);
            INSERT INTO raw.cer (ide, cla, entide, cenide, obride, ctride, fas, fecdoc,
                                 estfac, docoriide, totbas, totiva, totdoc) VALUES
              (4010, 1, 1, 900, 500, 700, 10, 20260326, 1, 0, 297937.66, 0, 297937.66);
            INSERT INTO raw.cerpro (ide, docide, pos, tot, imporiori, imporiant) VALUES
              (3010, 4010, 1, 250148.23, 250148.23, 0);
            INSERT INTO raw.cerrec (ide, docide, recide, cuo, reccla) VALUES
              (7010, 4010, 8010, 63470.36, 0), (7011, 4010, 8011, 15680.93, 1);
            -- D15 (H2): la factura de esa certificacion, con su RETESP
            INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj) VALUES
              (1012, 11, 'FV12', 'f12', 1, 2, 0);
            INSERT INTO raw.dvf (ide, cla, entide, cenide, ctride, fecdoc, totbas, totiva,
                                 totdoc, obride, tot, totpag) VALUES
              (1012, 1, 1, 900, 700, 20260326, 297937.66, 0, 297937.66, 0, 297937.66, 0);
            INSERT INTO raw.dvfrec (ide, docide, recide, bas, valpor, cuo, reccla) VALUES
              (6012, 1012, 8011, 313618.59, 5, 15680.93, 1);
        """)
        _reconstruir(conexion)
        base, a_cuenta, coef, retesp, cuenta = _uno(
            conexion,
            "SELECT base, importe_a_cuenta, importe_coeficientes, retencion_retesp, cuenta "
            "FROM ventas.certificaciones WHERE certificacion_id = 4010")
        assert (base, a_cuenta, coef, retesp, cuenta) == (
            D("297937.66"), D("250148.23"), D("63470.36"), D("15680.93"), True)
        docs, retesp_ctr, num = _uno(conexion, sql_contrato)
        assert num == num0 + 1
        assert docs - docs0 == D("313618.59") == a_cuenta + coef
        assert docs - docs0 == (base / D("0.95")).quantize(D("0.01"))
        assert docs - docs0 == base + retesp
        assert retesp_ctr - retesp0 == D("15680.93")
        # D15: lo facturado tambien sin retenciones; el RETESP no es «sin facturar»
        fac, sin = _uno(conexion, sql_factura)
        assert fac - fac0 == D("313618.59") == docs - docs0
        assert sin - sin0 == 0
    finally:
        conexion.execute("ROLLBACK")
    assert _uno(conexion, sql_contrato) == (docs0, retesp0, num0)


# ===========================================================================
# H1 de la review (pasada 2): ninguna factura de una obra del universo se pierde
# ===========================================================================


def test_f160_sandbox_h1_las_facturas_sin_fila_no_se_pierden(conexion) -> None:
    """Obra 504, del universo por su venta REAL (partida T1 del contrato 704):
    la factura 1010 va SIN contrato y la obra no tiene fila NULL; la 1011 es del
    contrato 705, sin partidas ni certificaciones. Las dos tienen que estar, con
    su base + RETESP (D15). La 1013, de la obra 505 (solo facturas), NO entra
    (D9). Todo dentro de una transaccion que se deshace."""
    conexion.execute("BEGIN")
    try:
        conexion.execute("""
            INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj) VALUES
              (504, 3, '0504', 'OBRA 504', 1, 0, 0), (505, 3, '0505', 'OBRA 505', 1, 0, 0),
              (1010, 11, 'FV10', 'f10', 1, 2, 0), (1011, 11, 'FV11', 'f11', 1, 2, 0),
              (1013, 11, 'FV13', 'f13', 1, 2, 0);
            INSERT INTO raw.obr (ide, cenide, entide) VALUES (504, 904, 1), (505, 905, 1);
            INSERT INTO maestro.centros_coste VALUES (904, 504, '0504'), (905, 505, '0505');
            INSERT INTO raw.obrctr (ide, obride, cliide, cod, res, coestr) VALUES
              (704, 504, 1, 'C704', 'CONTRATO 704', NULL),
              (705, 504, 1, 'C705', 'CONTRATO 705', NULL);
            INSERT INTO raw.obrparpar (ide, obride, tip, cod, ctride) VALUES
              (9401, 504, 1, 'T1', 704);
            INSERT INTO mart.fact_seguimiento_mensual
                   (obra_id, partida_id, anio_mes, tipo_dato, concepto, importe_mes) VALUES
              (504, 9401, '2026-01-01', 'REAL', 'VENTA', 80);
            INSERT INTO raw.dvf (ide, cla, entide, cenide, ctride, fecdoc, totbas, totiva,
                                 totdoc, obride, tot, totpag) VALUES
              (1010, 1, 1, 904, 0, 20260115, 25, 0, 25, 0, 25, 0),
              (1011, 1, 1, 904, 705, 20260120, 35, 0, 35, 0, 35, 0),
              (1013, 1, 1, 905, 0, 20260120, 99, 0, 99, 0, 99, 0);
            INSERT INTO raw.dvfrec (ide, docide, recide, bas, valpor, cuo, reccla) VALUES
              (6010, 1011, 8011, 36.75, 5, 1.75, 1);
        """)
        _reconstruir(conexion)
        filas = {f[0]: f[1:] for f in _filas(conexion, """
            SELECT contrato_id, facturado_origen, certificado_sin_facturar, num_partidas,
                   num_certificaciones, modalidad
            FROM ventas.contraste_contrato WHERE obra_id = 504""")}
        assert filas == {
            704: (D(0), D(0), 1, 0, "PEC"),
            None: (D(25), D(-25), 0, 0, "SIN_CONTRATO"),
            705: (D("36.75"), D("-36.75"), 0, 0, "PEC"),
        }
        assert _uno(conexion, "SELECT facturado_origen, num_contratos FROM ventas.contraste_obra "
                              "WHERE obra_id = 504") == (D("61.75"), 2)
        assert _uno(conexion, "SELECT count(*) FROM ventas.contraste_obra WHERE obra_id = 505")[0] == 0
    finally:
        conexion.execute("ROLLBACK")
    assert _uno(conexion, "SELECT count(*) FROM ventas.contraste_obra WHERE obra_id = 504")[0] == 0
