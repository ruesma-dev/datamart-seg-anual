# tests/test_f099_sandbox.py
"""
F-099 · Los contratos de obra con el cliente (`sql/ventas/06e`-`06f`),
EJECUTADOS contra un PostgreSQL desechable (R1-R14).

Solo con `F099_SANDBOX_DSN` (un Postgres local de usar y tirar); sin él,
`skip`. El fixture crea una BASE NUEVA y la borra al terminar: nunca se tira un
esquema (el veto de `tests/test_f067_reset.py`). Monta el `raw` de la sandbox de
F-040 (con los tipos de la ingesta) y le añade lo que leen los contratos:
`raw.obrctr` completo, sus pestañas y catálogos, `raw.obrparpar`,
`stg.partidas`, `stg.presupuesto` y `tesoreria.fn_coeficientes`, copiada TAL
CUAL de `sql/tesoreria/00_setup.sql`.

El caso, a mano:

* Obra 510 (`con` 42): contrato 800 PRINCIPAL (GG 13 + BI 6 = 1,19), con sus
  pestañas; contrato 801 ORDEN DE CAMBIO sin `coestr` (1), de un cliente persona
  física. Árbol: C1 (800) > C1.1 (sin contrato) > P1 (801, expediente 910) y P2
  (sin contrato, centinela -3); P3 y P4 (800) cuelgan de C1.
* Obra 511: su único contrato 802, con un código de coeficiente que no se
  entiende (NULL).
* Obra 512: un ciclo de capítulos. Obra 513: una cadena de 52 niveles con el
  contrato arriba del todo.
"""

from __future__ import annotations

import os
import re
import uuid
from decimal import ROUND_HALF_UP, Decimal

import pytest

from etl_sigrid.domain import contratos_venta as cv
from etl_sigrid.domain import ventas_contraste as vco
from tests.test_f040_sandbox import DATOS, PARA_EL_AGRUPADO, RAW_DDL, fn_serie_de_tesoreria

DSN = os.environ.get("F099_SANDBOX_DSN")
D = Decimal

COESTR_800 = ("COEF_RECGG|Gastos Generales|13||Total Ejecución Material\r\n"
              "COEF_RECBI|Beneficio Industrial|6||Total Ejecución Material")
COESTR_802 = "COEF_NUEVO|Algo|3||"

#: Las columnas de `raw.obrctr` que la sandbox de F-040 no trae.
_COLUMNAS_OBRCTR = {
    "pos": "integer", "tex": "text", "tipide": "integer", "sitide": "integer", "cla": "integer",
    "entper": "varchar(48)", "dpttex": "varchar(48)", "entref": "varchar(48)",
    "impmat": "double precision", "ivaide": "integer", "retide": "integer", "ivadif": "integer",
    "impadj": "double precision", "impiva": "double precision", "imptot": "double precision",
    "impadjsie": "double precision", "impivasie": "double precision",
    "imptotsie": "double precision", "intmor": "double precision",
    "intmorres": "varchar(48)", "forrev": "varchar(24)", "pagide": "integer",
    "pagdia": "varchar(24)", "anutiene": "integer", "conpre": "integer", "conant": "integer",
    "conpen": "integer", "conrev": "integer", "concca": "integer", "contas": "integer",
    "conccaint": "double precision", "contasint": "double precision",
    "coeind": "double precision", "coegar": "double precision", "coestr": "text",
    "plaini": "double precision", "plapre": "double precision", "plagar": "double precision",
    "plaret": "double precision",
    **{f: "integer" for f in (
        "fecprelic", "fecrealic", "fecpreadj", "fecreaadj", "fecprefir", "fecreafir",
        "fecprefct", "fecreafct", "fecpreact", "fecreaact", "fecpreini", "fecreaini",
        "fecprefin", "fecreafin", "fecprosol", "fecprorec", "fecproliq", "fecproapr",
        "fecdefsol", "fecdefrec", "fecdefliq", "fecdefapr", "fecinipla", "fecinigar",
        "fecfingar", "fecdevret", "fecaprtec", "fecapreco", "fecultsit", "fecrevpre")},
    "texfinpro": "text", "texgarpro": "text", "texgaremp": "text", "texseg": "text",
    "texobs": "text", "impini": "double precision", "plaentmp": "double precision",
    "codforrevpre": "varchar(24)",
}

DDL_F099 = "\n".join(
    [f"ALTER TABLE raw.obrctr ADD COLUMN IF NOT EXISTS {c} {t};" for c, t in _COLUMNAS_OBRCTR.items()]
) + """
CREATE SCHEMA stg;
CREATE TABLE stg.partidas (partida_id bigint PRIMARY KEY, obra_id bigint NOT NULL,
                           codigo_partida varchar(24), capitulo_padre_id bigint);
CREATE TABLE stg.presupuesto (presupuesto_id bigint PRIMARY KEY, obra_id bigint NOT NULL,
                              partida_id bigint NOT NULL, ambito_id integer NOT NULL,
                              fase_num integer NOT NULL, importe numeric(18,2),
                              importe_oficial numeric(18,2));
"""


def _cadena() -> tuple[list[str], list[str]]:
    """Obra 513: 52 nodos 100..151; el de arriba (151) tiene el contrato 800."""
    parpar, partidas = [], []
    for i in range(100, 152):
        padre = "NULL" if i == 151 else str(i + 1)
        parpar.append(f"({i}, 513, {0 if i > 100 else 1}, 'N{i}', {800 if i == 151 else 0}, 0)")
        partidas.append(f"({i}, 513, 'N{i}', {padre})")
    return parpar, partidas


_PARPAR_513, _PARTIDAS_513 = _cadena()

DATOS_F099 = f"""
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj) VALUES
  (510, 42, '0510', 'OBRA 510', 1, 0, 0), (511, 42, '0511', 'OBRA 511', 7, 0, 0);
INSERT INTO raw.auxobrcon (ide, cod, res) VALUES (1, 'OBR', 'Obra');
INSERT INTO raw.auxobrcts (ide, cod, res) VALUES (2, 'ADJ', 'Adjudicado'), (3, 'EJE', 'En ejecucion');
INSERT INTO raw.auxobrexp (ide, cod, res) VALUES (1, 'MOD', 'Modificado');
INSERT INTO raw.auxobrctp (ide, cod, res) VALUES (1, 'PLA', 'Ampliacion de plazo');
INSERT INTO raw.obrctr (ide, obride, cliide, cod, res, pos, tex, tipide, sitide, cla, entper,
                        impmat, impadj, impiva, imptot, impini, ivadif, conpre, fecreafir,
                        fecprefir, fecinigar, fecultsit, coestr, coeind, retide, pagide,
                        plaini, texseg) VALUES
  (800, 510, 1, ' PPAL ', 'PRINCIPAL 510', 1, '  Comentario del contrato  ', 1, 3, 0,
   'Persona de contacto', 900.004, 1000.555, 210.1, 1210.655, 950, 1, 1, 20250115, 0,
   20260101, 20250601, '{COESTR_800}', 1.05, 8005, 3, 18, 'Poliza'),
  (801, 510, 2, 'OC1', 'ORDEN DE CAMBIO', 2, '', 1, 2, 1, NULL,
   0, 50, 10.5, 60.5, 0, 0, 0, 0, 0, 0, 0, NULL, 0, 0, 0, 0, NULL),
  (802, 511, 1, 'UNICO', 'UNICO 511', 1, NULL, 0, 0, 2, NULL,
   0, 40, 0, 40, 0, 0, 0, 0, 0, 0, 0, '{COESTR_802}', 0, 0, 0, 0, NULL);
INSERT INTO raw.obrctrsit (ide, ctride, fec, sitide, tex, esmaster, master, impadj, impiva,
                           imptot, impadjsie, impivasie, imptotsie) VALUES
  (900, 800, 20250115, 2, 'Adjudicacion', 1, 3, 1000.555, 210.1, 1210.655, 0, 0, 0),
  (901, 800, 20250601, 3, NULL, 0, 0, 1000.555, 210.1, 1210.655, 1, 2, 3),
  (902, 9999, 20250101, 2, NULL, 0, 0, 0, 0, 0, 0, 0, 0);
INSERT INTO raw.obrctrexp (ide, ctride, pos, cod, res, tipide, sitide, tot, totsie, entref,
                           fecreaenv, fecden, fecctr, impini) VALUES
  (910, 800, 1, 'EXP1', 'Expediente 1', 1, 2, 500.005, 0, 'REF-1', 20250201, 0, 20250301, 400);
INSERT INTO raw.obrctrexpsit (ide, expide, fec, sitide, imptot, tex, esmaster, master, tot, totsie) VALUES
  (920, 910, 20250201, 2, 500.005, NULL, 0, 0, 500.005, 0),
  (921, 0, 20250202, 3, 0, NULL, 0, 0, 0, 0);
INSERT INTO raw.obrctranu (ide, ctride, pos, ano, parpre, totadj, totamp, totcer, tex) VALUES
  (930, 800, 1, 2025, 'PP-25', 100, 10, 50.555, NULL);
INSERT INTO raw.obrctrpro (ide, ctride, pos, fec, dur, ctpide, cteide, tex) VALUES
  (940, 800, 1, 20250901, 3.5, 1, 2, 'Prorroga');
-- El arbol (stg.partidas) y su fila de obrparpar (contrato PROPIO y expediente)
INSERT INTO raw.obrparpar (ide, obride, tip, cod, ctride, expide) VALUES
  (10, 510, 0, 'C1', 800, 0), (11, 510, 0, 'C1.1', 0, 0),
  (12, 510, 1, 'P1', 801, 910), (13, 510, 1, 'P2', 0, -3),
  (14, 510, 1, 'P3', 800, -4), (15, 510, 1, 'P4', 800, 0),
  (20, 511, 1, 'Q1', 802, 0),
  (30, 512, 0, 'X1', 0, 0), (31, 512, 0, 'X2', 0, 0), (32, 512, 0, 'X3', 0, 0),
  (33, 512, 1, 'X4', 0, 0),
  {", ".join(_PARPAR_513)};
INSERT INTO stg.partidas (partida_id, obra_id, codigo_partida, capitulo_padre_id) VALUES
  (10, 510, 'C1', NULL), (11, 510, 'C1.1', 10), (12, 510, 'P1', 11), (13, 510, 'P2', 11),
  (14, 510, 'P3', 10), (15, 510, 'P4', 10), (20, 511, 'Q1', NULL),
  (30, 512, 'X1', 31), (31, 512, 'X2', 32), (32, 512, 'X3', 31), (33, 512, 'X4', 31),
  -- una partida de stg sin fila en obrparpar: se publica igual, sin contrato
  (16, 510, 'P5', 10),
  {", ".join(_PARTIDAS_513)};
-- La venta: P3 y P4 en el ambito 9 con 0,03 cada una (por partida 0,04 + 0,04 = 0,08;
-- sumado y luego por 1,19, 0,07: se redondea POR PARTIDA)
INSERT INTO stg.presupuesto (presupuesto_id, obra_id, partida_id, ambito_id, fase_num, importe,
                             importe_oficial) VALUES
  (1, 510, 12, 5, 2, 100.00, 100.00),
  (2, 510, 14, 5, 2, 10.01, 11.91),
  (3, 510, 13, 5, 2, 50.00, 50.00),
  (4, 510, 14, 7, 1, 3.33, 3.33),
  (5, 511, 20, 5, 1, 40.00, 41.20),
  (6, 510, 14, 9, 1, 0.03, 0.04),
  (7, 510, 15, 9, 1, 0.03, 0.04);
-- dos certificaciones y una factura del 800, para los recuentos
INSERT INTO raw.cer (ide, cla, entide, cenide, obride, ctride, fas, fecdoc, estfac, docoriide,
                     totbas, totiva, totdoc) VALUES
  (4800, 1, 1, 0, 510, 800, 1, 20250630, 0, 0, 0, 0, 0),
  (4801, 1, 1, 0, 510, 800, 2, 20250731, 0, 4800, 0, 0, 0);
INSERT INTO raw.con (ide, tip, cod, res, emp, est, fecbaj) VALUES
  (4800, 54, '0510.PPAL.01', 'c', 1, 3, 0), (4801, 54, '0510.PPAL.02', 'c', 1, 3, 0),
  (1800, 11, 'FV800', 'f', 1, 2, 0);
INSERT INTO raw.dvf (ide, cla, entide, cenide, ctride, fecdoc, totbas, totiva, totdoc, obride,
                     tot, totpag) VALUES
  (1800, 1, 1, 0, 800, 20250731, 10, 2.1, 12.1, 510, 12.1, 12.1);
-- Los adjuntos (06g): 50 el contrato firmado de la 511 (un unico contrato); 51
-- una adenda de la 510 (dos contratos: sin contrato); 52 empieza por CONTRATO
-- pero no es DG; 53 es DG y no es contrato; 50 tambien cuelga de una factura.
INSERT INTO raw.auxgra (ide, cod, res) VALUES (1, 'DG ', 'DOCUMENTOS GENERALES'), (2, 'PV001', 'Fotos');
INSERT INTO raw.gra (ide, cod, emp, res, usu, fec, nom, gratipide) VALUES
  (50, 'G50-login', 1, ' Contrato firmado obra ', 'login1', 20250115, 'contrato.PDF', 1),
  (51, 'G51-login', 7, 'Adenda 1 al contrato', 'login2', 0, 'adenda', 1),
  (52, 'G52-login', 1, 'CONTRATO de alquiler', 'login1', 20250115, 'a.pdf', 2),
  (53, 'G53-login', 1, 'Acta de replanteo', 'login1', 20250115, 'b.pdf', 1);
INSERT INTO raw.rcg (ide, con, gra, pos) VALUES
  (60, 511, 50, 1), (61, 510, 51, 2), (62, 510, 52, 3), (63, 510, 53, 4), (64, 1800, 50, 1);
"""

#: Los ficheros de `build_ventas` que corre esta sandbox, en su orden.
FICHEROS = (
    "00_guarda_entrada.sql", "00_setup.sql", "01_clientes.sql", "02_facturas.sql",
    "03_certificaciones.sql", "04_enlace.sql", "04b_cobro_agrupado.sql", "05_vistas.sql",
    "06_restringida.sql", "06e_contratos.sql", "06f_partida_contrato.sql",
    "06g_documento_adjuntos.sql", "07_guardas.sql",
)


def _dir_sql():
    from etl_sigrid.application.steps.build_ventas_step import DIR_SQL_VENTAS

    return DIR_SQL_VENTAS


def _fn_de_setup(esquema: str, patron: str) -> str:
    """Una función tal cual está en el `00_setup.sql` de su esquema (no se copia a mano)."""
    texto = (_dir_sql().parent / esquema / "00_setup.sql").read_text(encoding="utf-8")
    m = re.search(patron + r".*?\$\$;", texto, re.S)
    assert m, f"no está {patron} en {esquema}/00_setup.sql"
    return m.group(0)


def _ejecutar(c, fichero: str) -> None:
    c.execute((_dir_sql() / fichero).read_text(encoding="utf-8"))


def _ejecutar_de(c, esquema: str, fichero: str) -> None:
    c.execute((_dir_sql().parent / esquema / fichero).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def conexion():
    if not DSN:
        pytest.skip("sin F099_SANDBOX_DSN: la sandbox SQL de F-099 no se ejecuta")
    import psycopg
    from psycopg.conninfo import make_conninfo

    base = f"f099_sandbox_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{base}"')
    try:
        with psycopg.connect(make_conninfo(DSN, dbname=base), autocommit=True) as c:
            c.execute(RAW_DDL)
            c.execute(DATOS)
            c.execute(DDL_F099)
            c.execute(DATOS_F099)
            c.execute(_fn_de_setup("tesoreria", r"CREATE OR REPLACE FUNCTION tesoreria\.fn_coeficientes\(f TEXT\)"))
            c.execute(PARA_EL_AGRUPADO)
            c.execute(fn_serie_de_tesoreria())
            for fichero in FICHEROS:
                _ejecutar(c, fichero)
            yield c
    finally:
        with psycopg.connect(DSN, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{base}" WITH (FORCE)')


def _filas(c, sql: str, *params) -> list[tuple]:
    return c.execute(sql, params or None).fetchall()


def _uno(c, sql: str, *params):
    return c.execute(sql, params or None).fetchone()


def _red(x: Decimal) -> Decimal:
    """El cast a NUMERIC(18, 2) de Postgres: medio, lejos del cero."""
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


# ===========================================================================
# R1-R9 · la ficha y sus pestañas
# ===========================================================================

def test_f099_sandbox_r1_una_fila_por_obrctr(conexion) -> None:
    assert _uno(conexion, "SELECT count(*) FROM ventas.contratos") == \
        _uno(conexion, "SELECT count(*) FROM raw.obrctr")


def test_f099_sandbox_r1_r5_la_ficha_del_800(conexion) -> None:
    fila = _uno(conexion, """
        SELECT codigo_contrato, descripcion, obra_id, codigo_obra, empresa_id, tipo_contrato,
               clase, clase_nombre, situacion_codigo, situacion,
               fecha_ultimo_cambio_situacion::TEXT, persona_contacto,
               importe_ejecucion_material, importe_adjudicado, importe_total, importe_inicial,
               iva_diferido, condicion_premio, condicion_anticipo, fecha_real_firma::TEXT,
               fecha_prevista_firma, plazo_inicial, texto_seguros, comentario,
               num_partidas, num_capitulos, num_expedientes, num_certificaciones, num_facturas
        FROM ventas.contratos WHERE contrato_id = 800""")
    assert fila == (
        "PPAL", "PRINCIPAL 510", 510, "0510", 1, "Obra", 0, None, "EJE", "En ejecucion",
        "2025-06-01", "Persona de contacto", D("900.00"), D("1000.56"), D("1210.66"),
        D("950.00"), True, True, False, "2025-01-15", None, D("18.00"), "Poliza",
        "Comentario del contrato", 2, 2, 1, 2, 1)


def test_f099_sandbox_r4_el_cliente_de_ventas_clientes(conexion) -> None:
    filas = dict((r[0], r[1:]) for r in _filas(conexion, """
        SELECT contrato_id, cliente_id, codigo_cliente, nombre_cliente FROM ventas.contratos"""))
    assert filas[800] == (1, "C1", "ACME SA")
    # el 2 es persona con DNI: su código NO se publica (F-040 R24), el nombre sí
    assert filas[801] == (2, None, "JUAN PEREZ")


def test_f099_sandbox_r2_lo_pactado_no_esta(conexion) -> None:
    columnas = {r[0] for r in _filas(conexion, """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = 'ventas' AND table_name = 'contratos'""")}
    for prohibida in ("forma_cobro_id", "retencion_porcentaje", "plazo_retencion_meses",
                      "plazo_garantia_meses", "fecha_inicio_garantia", "coeficientes_texto",
                      "iva_id", "iva_porcentaje"):
        assert prohibida not in columnas


def test_f099_sandbox_r7_r9_las_pestanas(conexion) -> None:
    for tabla, origen in (("contrato_situaciones", "obrctrsit"),
                          ("contrato_expedientes", "obrctrexp"),
                          ("expediente_situaciones", "obrctrexpsit"),
                          ("contrato_anualidades", "obrctranu"),
                          ("contrato_prorrogas", "obrctrpro")):
        assert _uno(conexion, f"SELECT count(*) FROM ventas.{tabla}") == \
            _uno(conexion, f"SELECT count(*) FROM raw.{origen}"), tabla
    sit = {r[0]: r[1:] for r in _filas(conexion, """
        SELECT contrato_situacion_id, contrato_id, codigo_contrato, fecha::TEXT, situacion,
               es_master, numero_master, importe_adjudicado, importe_total_sie
        FROM ventas.contrato_situaciones""")}
    assert sit[900] == (800, "PPAL", "2025-01-15", "Adjudicado", True, 3, D("1000.56"), D("0.00"))
    assert sit[901][4:] == (False, None, D("1000.56"), D("3.00"))
    assert sit[902][:2] == (9999, None), "una situación huérfana se publica igual"
    exp = _uno(conexion, """
        SELECT contrato_id, codigo_expediente, tipo_expediente, situacion, importe_total,
               referencia_cliente, fecha_real_envio::TEXT, fecha_denegacion, fecha_firma_contrato::TEXT
        FROM ventas.contrato_expedientes WHERE expediente_id = 910""")
    assert exp == (800, "EXP1", "Modificado", "Adjudicado", D("500.01"), "REF-1", "2025-02-01",
                   None, "2025-03-01")
    expsit = dict(_filas(conexion, "SELECT expediente_situacion_id, contrato_id FROM ventas.expediente_situaciones"))
    assert expsit == {920: 800, 921: None}
    assert _uno(conexion, """SELECT anio, importe_certificado FROM ventas.contrato_anualidades""") == \
        (2025, D("50.56"))
    assert _uno(conexion, """SELECT fecha_acta::TEXT, duracion_meses, tipo_prorroga, estado_prorroga_id
                             FROM ventas.contrato_prorrogas""") == ("2025-09-01", D("3.50"), "Ampliacion de plazo", 2)


# ===========================================================================
# R11-R14 · las partidas y la venta por contrato, contra el oráculo
# ===========================================================================

def _arbol(c) -> tuple[dict, dict, dict]:
    padres = dict(_filas(c, "SELECT partida_id, capitulo_padre_id FROM stg.partidas"))
    propios = {p: (k or None) for p, k in _filas(c, """
        SELECT p.partida_id, op.ctride FROM stg.partidas p
        LEFT JOIN raw.obrparpar op ON op.ide = p.partida_id""")}
    expide = dict(_filas(c, """
        SELECT p.partida_id, op.expide FROM stg.partidas p
        LEFT JOIN raw.obrparpar op ON op.ide = p.partida_id"""))
    return padres, propios, expide


def test_f099_sandbox_r11_una_fila_por_stg_partidas(conexion) -> None:
    assert _uno(conexion, "SELECT count(*) FROM ventas.partida_contrato") == \
        _uno(conexion, "SELECT count(*) FROM stg.partidas")


def test_f099_sandbox_r11_r13_igual_al_oraculo_partida_a_partida(conexion) -> None:
    padres, propios, expide = _arbol(conexion)
    filas = {r[0]: r[1:] for r in _filas(conexion, """
        SELECT partida_id, contrato_id, contrato_capitulo_id, expediente_id, expediente_centinela
        FROM ventas.partida_contrato""")}
    assert set(filas) == set(padres)
    for partida, (contrato, capitulo, exp_id, centinela) in filas.items():
        assert contrato == propios[partida], partida
        assert capitulo == cv.contrato_capitulo(partida, padres, propios), partida
        assert (exp_id, centinela) == cv.expediente_publicado(expide[partida]), partida


def test_f099_sandbox_r12_r13_los_casos_a_mano(conexion) -> None:
    filas = {r[0]: r[1:] for r in _filas(conexion, """
        SELECT partida_id, contrato_id, codigo_contrato, contrato_capitulo_id,
               codigo_contrato_capitulo, expediente_id, expediente_centinela, es_capitulo,
               codigo_obra
        FROM ventas.partida_contrato""")}
    assert filas[12] == (801, "OC1", 800, "PPAL", 910, None, False, "0510")
    assert filas[13] == (None, None, 800, "PPAL", None, -3, False, "0510")
    assert filas[14][:3] == (800, "PPAL", 800) and filas[14][5] == -4
    assert filas[10][:4] == (800, "PPAL", None, None) and filas[10][6] is True
    assert filas[16][:3] == (None, None, 800), "sin fila en obrparpar: se publica igual"
    for ciclo in (30, 31, 32, 33):
        assert filas[ciclo][2] is None, "el ciclo da NULL"
    assert filas[100][2] is None, "pasado el tope de 50 niveles: NULL"
    assert filas[101][2] == 800, "a 50 niveles aún lo encuentra"


def test_f099_sandbox_r11_el_coeficiente_del_contrato_propio(conexion) -> None:
    coef = dict(_filas(conexion, "SELECT partida_id, coeficiente_certificacion FROM ventas.partida_contrato"))
    assert coef[14] == vco.coeficiente_certificacion(COESTR_800) == D("1.19")
    assert coef[12] == vco.coeficiente_certificacion(None) == D("1")
    assert coef[20] is None and vco.coeficiente_certificacion(COESTR_802) is None
    assert coef[13] is None, "sin contrato propio, sin coeficiente"


def test_f099_sandbox_r14_la_venta_por_contrato(conexion) -> None:
    filas = {(r[0], r[1], r[2], r[3]): r[4:] for r in _filas(conexion, """
        SELECT codigo_obra, contrato_id, ambito_id, fase_num, num_partidas, importe,
               importe_oficial, importe_con_coeficiente_contrato, diferencia_oficial
        FROM ventas.v_venta_contrato""")}
    assert filas[("0510", 801, 5, 2)] == (1, D("100.00"), D("100.00"), D("100.00"), D("0.00"))
    assert filas[("0510", 800, 5, 2)] == (1, D("10.01"), D("11.91"), _red(D("10.01") * D("1.19")),
                                          D("11.91") - _red(D("10.01") * D("1.19")))
    assert filas[("0510", None, 5, 2)] == (1, D("50.00"), D("50.00"), None, None), \
        "sin contrato: su fila, sin coeficiente"
    assert filas[("0511", 802, 5, 1)] == (1, D("40.00"), D("41.20"), None, None), \
        "coeficiente que no se entiende: NULL (falla cerrado)"
    por_partida = _red(D("0.03") * D("1.19")) * 2
    assert filas[("0510", 800, 9, 1)][3] == por_partida == D("0.08"), "redondeo POR PARTIDA"
    assert _red(D("0.06") * D("1.19")) == D("0.07"), "sumado antes, saldría otro"


def test_f099_sandbox_r14_el_mismo_codigo_de_contrato_en_los_tres(conexion) -> None:
    # Hallazgo 2 de la review: el fixture ' PPAL ' sale igual, sin blancos, en los tres objetos.
    codigos = _filas(conexion, """
        SELECT DISTINCT 'contratos', codigo_contrato FROM ventas.contratos WHERE contrato_id = 800
        UNION ALL SELECT DISTINCT 'partida_contrato', codigo_contrato
        FROM ventas.partida_contrato WHERE contrato_id = 800
        UNION ALL SELECT DISTINCT 'v_venta_contrato', codigo_contrato
        FROM ventas.v_venta_contrato WHERE contrato_id = 800
        ORDER BY 1""")
    assert codigos == [("contratos", "PPAL"), ("partida_contrato", "PPAL"),
                       ("v_venta_contrato", "PPAL")]


def test_f099_sandbox_r14_cuadra_con_stg_presupuesto(conexion) -> None:
    assert _uno(conexion, "SELECT sum(importe), sum(importe_oficial) FROM ventas.v_venta_contrato") == \
        _uno(conexion, "SELECT sum(importe), sum(importe_oficial) FROM stg.presupuesto")


# ===========================================================================
# R17-R19 · el contrato firmado y sus adendas
# ===========================================================================

def test_f099_sandbox_r17_r18_igual_al_oraculo(conexion) -> None:
    candidatos = _filas(conexion, """
        SELECT r.ide, g.res FROM raw.rcg r
        JOIN raw.con c ON c.ide = r.con AND c.tip = 42
        JOIN raw.gra g ON g.ide = r.gra
        JOIN raw.auxgra a ON a.ide = g.gratipide AND btrim(a.cod) = %s""", cv.CLASE_GRAFICO_CONTRATO)
    esperado = {i: (cv.tipo_documento_venta(res), cv.contrato_firmado(res))
                for i, res in candidatos if cv.tipo_documento_venta(res) is not None}
    filas = {r[0]: r[1:] for r in _filas(conexion, """
        SELECT adjunto_id, tipo_documento_venta, contrato_firmado FROM ventas.documento_adjuntos""")}
    assert filas == esperado == {60: ("CONTRATO", True), 61: ("ADENDA", False)}


def test_f099_sandbox_r17_r19_las_filas(conexion) -> None:
    filas = {r[0]: r[1:] for r in _filas(conexion, """
        SELECT adjunto_id, documento_id, tipo_documento_codigo, familia, codigo_documento,
               comparativo_id, grafico_id, cod_repositorio, empresa_repositorio, nombre_fichero,
               extension, clase_fichero, descripcion, fecha_alta::TEXT, subido_por, posicion,
               clase_grafico, obra_id, codigo_obra, contrato_id
        FROM ventas.documento_adjuntos""")}
    assert filas[60] == (511, 42, "OBRA", "0511", None, 50, "G50-login", 1, "contrato.PDF", "pdf",
                         "PDF", "Contrato firmado obra", "2025-01-15", "login1", 1, "DG", 511,
                         "0511", 802)
    assert filas[61][12] is None and filas[61][9:11] == (None, "SIN_EXTENSION")
    assert filas[61][7] == 7, "empresa_repositorio entera, tal cual"
    assert filas[61][-1] is None, "obra con dos contratos: sin contrato"


def test_f099_sandbox_r17_los_tipos_son_los_de_compras(conexion) -> None:
    """Los tipos de las 16 columnas de compras, del mismo `raw` (compras se construye aquí)."""
    conexion.execute("CREATE SCHEMA IF NOT EXISTS compras")
    conexion.execute(_fn_de_setup("compras", r"CREATE OR REPLACE FUNCTION compras\.fn_sigrid_date"))
    conexion.execute("CREATE TABLE IF NOT EXISTS raw.comprv (ide integer, docide integer, comide integer)")
    _ejecutar_de(conexion, "compras", "14_documento_adjuntos.sql")
    tipos = """
        SELECT column_name, data_type FROM information_schema.columns
        WHERE table_schema = %s AND table_name = 'documento_adjuntos' ORDER BY ordinal_position"""
    compras = _filas(conexion, tipos, "compras")
    ventas = _filas(conexion, tipos, "ventas")
    assert len(compras) == 16
    assert ventas[:16] == compras
    assert [c for c, _ in ventas[16:]] == ["clase_grafico", "tipo_documento_venta",
                                           "contrato_firmado", "obra_id", "codigo_obra",
                                           "contrato_id"]


def test_f099_sandbox_r17_la_guarda_de_huerfanos(conexion) -> None:
    import psycopg

    conexion.execute("BEGIN")
    try:
        conexion.execute("INSERT INTO raw.rcg (ide, con, gra, pos) VALUES (65, 510, 9999, 9)")
        with pytest.raises(psycopg.errors.RaiseException, match="F-099 R17"):
            _ejecutar(conexion, "06g_documento_adjuntos.sql")
    finally:
        conexion.execute("ROLLBACK")


# ===========================================================================
# R10 · la guarda de entrada; R20 · los recuentos
# ===========================================================================

def _falla(c, fichero: str, preparar: str, mensaje: str) -> None:
    """Prepara, ejecuta el fichero y espera su RAISE; todo en una transacción que se deshace."""
    import psycopg

    c.execute("BEGIN")
    try:
        c.execute(preparar)
        with pytest.raises(psycopg.errors.RaiseException, match=mensaje):
            _ejecutar(c, fichero)
    finally:
        c.execute("ROLLBACK")


def test_f099_sandbox_r10_falta_una_tabla_y_lo_dice(conexion) -> None:
    _falla(conexion, "00_guarda_entrada.sql",
           "ALTER TABLE raw.obrctrpro RENAME TO obrctrpro_x; ALTER TABLE raw.auxgra RENAME TO auxgra_x",
           r"F-099 R10: falta raw\.obrctrpro, raw\.auxgra")
    _ejecutar(conexion, "00_guarda_entrada.sql")  # con todo, pasa


def test_f099_sandbox_r20_un_recuento_que_no_cuadra(conexion) -> None:
    _falla(conexion, "07_guardas.sql", "DELETE FROM ventas.contrato_anualidades",
           "F-099 R20: ventas.contrato_anualidades tiene 0 filas y raw.obrctranu 1")
    _falla(conexion, "07_guardas.sql", "INSERT INTO stg.partidas VALUES (99999, 510, 'NUEVA', NULL)",
           "F-099 R20: ventas.partida_contrato tiene")


def test_f099_sandbox_06e_06g_idempotentes(conexion) -> None:
    antes = _uno(conexion, "SELECT count(*) FROM ventas.partida_contrato")
    for fichero in ("06e_contratos.sql", "06f_partida_contrato.sql", "06g_documento_adjuntos.sql"):
        _ejecutar(conexion, fichero)
    assert _uno(conexion, "SELECT count(*) FROM ventas.partida_contrato") == antes
