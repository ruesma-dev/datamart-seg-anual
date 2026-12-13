-- etl_sigrid/infrastructure/postgres/sql/retenciones/08_saldo_cliente.sql
-- ============================================================================
-- F-104 · LA RETENCION DE CLIENTE DESDE LA CONTABILIDAD
--
-- Construye:
--   retenciones.apuntes_contables_cliente  F-169: un apunte por fila de las
--                                       cuentas de retencion de cliente, con
--                                       su clase y su documento
--   retenciones.saldo_contable_cliente  una fila por cuenta de retencion de
--                                       cliente con apuntes (agregada de la
--                                       anterior)
--   retenciones.v_cuadre_cliente        contabilidad frente a efectos, por cuenta
--
-- Lee de raw.apu, raw.rac, raw.con, maestro.centros_coste y, de este mismo
-- paso, retenciones.cuentas_cliente (01_movimientos.sql) y
-- retenciones.movimientos. Nunca contabilidad.mayor ni ventas:
-- `build_retenciones` corre antes que `build_contabilidad` y `build_ventas`.
--
-- MANDA LA CONTABILIDAD (D4 de F-104, como F-095 en proveedor). Los efectos de
-- `movimientos` son el detalle y el vencimiento; el saldo vivo de cliente es el
-- de sus cuentas de retencion (16.002.697,94 EUR en 169 cuentas el
-- 2026-11-16, igual al centimo que `contabilidad.mayor.importe_saldo` de esas
-- cuentas). La explicacion partida a partida de cada descuadre esta en
-- `ventas.retencion_conciliacion` (F-169), que lee los apuntes de aqui.
--
-- LOS APUNTES (F-169, R11-R13, D7 = a)
-- ---------------------------------------------------------------------------
-- `importe = deb - hab`: la cuenta 43x8 es de ACTIVO (lo que el cliente nos
-- debe crece por el debe), al reves que la 4x08 de proveedor de
-- 03_apuntes_contables.sql. La clase del apunte es la de 03, con sus reglas y
-- su orden, REPLICADA (`apuntes_contables` solo tiene cuentas de proveedor) y
-- escrita UNA sola vez en este fichero:
--   CIERRE, SALDO_INICIAL (apertura sin cierre de la cuenta el ejercicio
--   anterior), APERTURA, ALTA (importe > 0), BAJA (importe <= 0).
-- El documento del apunte es el de su ASIENTO en `raw.rac` (asiento ->
-- documento): `origen_apunte` FACTURA si el asiento tiene una factura de venta
-- (`con.tip` 11, con su `factura_id`), si no COBRO si tiene algun efecto de
-- cobro (`con.tip` 24), si no OTRO_DOCUMENTO si tiene otro documento, y
-- SIN_DOCUMENTO si `raw.rac` no le da ninguno. Medido el 2026-12-10: ningun
-- asiento tiene dos facturas de venta; si alguna noche lo tiene, la guarda R11
-- tumba el paso ANTES de tirar nada (el apunte no sabria de cual es). La obra,
-- por el centro del apunte (`maestro.centros_coste`). Sin el concepto ni el
-- texto del apunte (R13): solo sirven para la clase.
--
-- EL SALDO (R11 de F-104, R12 de F-169)
-- ---------------------------------------------------------------------------
--   saldo = ALTA + BAJA + SALDO_INICIAL; CIERRE y APERTURA no suman nunca.
--   saldo_anterior_2016 = la apertura de 2016 (saldo a 31-12-2015).
-- Se agrega de `apuntes_contables_cliente`: el mismo saldo por cuenta que
-- antes de F-169. Sin obra: atribuir el saldo contable a obra queda fuera (D5
-- de F-104); la conciliacion de F-169 atribuye PARTIDAS, no el saldo.
--
-- EL CUADRE (R12, R13 de F-104)
-- ---------------------------------------------------------------------------
-- Por cuenta: el saldo contable frente a los efectos de `movimientos` CLIENTE
-- en estado VIVA (el criterio de F-104 se LEE, no se recalcula). FULL JOIN para
-- no perder ninguna cola; universo, cuentas con saldo o viva >= 1 EUR. La
-- categoria, con el CASE y el orden de `v_cuadre_proveedor`:
--   CUADRA, SIN_EFECTOS_VIVOS, SIN_SALDO_CONTABLE, CONTABILIDAD_MAYOR,
--   EFECTOS_MAYOR.
-- ============================================================================

-- R11 (F-169) · la guarda: un asiento de las cuentas de cliente con dos
-- facturas de venta en `raw.rac`, ANTES de tirar nada de la noche anterior
DO $$
DECLARE
    v_num     INT;
    v_asiento INT;
BEGIN
    SELECT count(*), MIN(x.asiento_id) INTO v_num, v_asiento
    FROM (SELECT r.asiide AS asiento_id, COUNT(DISTINCT r.conide) AS num_facturas
          FROM raw.rac r
          JOIN raw.con d ON d.ide = r.conide AND d.tip = 11
          WHERE COALESCE(r.asiide, 0) <> 0
            AND r.asiide IN (SELECT a.asiide FROM raw.apu a
                             JOIN retenciones.cuentas_cliente cc ON cc.cuenta_id = a.cueide)
          GROUP BY r.asiide) x
    WHERE x.num_facturas > 1;
    IF v_num > 0 THEN
        RAISE EXCEPTION 'F-169 R11: % asientos de cuentas de retencion de cliente con mas de una factura de venta en raw.rac (el primero, asiento %)', v_num, v_asiento;
    END IF;
END $$;

DROP TABLE IF EXISTS retenciones.apuntes_contables_cliente CASCADE;
CREATE TABLE retenciones.apuntes_contables_cliente AS
WITH apuntes AS (
    SELECT
        a.ide                                                       AS apunte_id,
        NULLIF(a.asiide, 0)                                         AS asiento_id,
        retenciones.fn_sigrid_date(a.fec)                           AS fecha,
        EXTRACT(YEAR FROM retenciones.fn_sigrid_date(a.fec))::INT   AS ejercicio,
        a.cueide                                                    AS cuenta_id,
        a.res                                                       AS concepto,
        (COALESCE(a.deb, 0) - COALESCE(a.hab, 0))::NUMERIC(18, 2)   AS importe,
        NULLIF(a.cenide, 0)                                         AS centro_coste_id
    FROM raw.apu a
    JOIN retenciones.cuentas_cliente cc ON cc.cuenta_id = a.cueide
),
-- Las cuentas con cierre en cada ejercicio, DISTINCT para no multiplicar
cierres_cuenta AS (
    SELECT DISTINCT ap.cuenta_id, ap.ejercicio
    FROM apuntes ap
    WHERE ap.concepto LIKE 'Asiento de cierre%'
),
-- El documento de cada asiento por `raw.rac`: su factura de venta y si cobra
documentos AS (
    SELECT
        r.asiide                                    AS asiento_id,
        MIN(r.conide) FILTER (WHERE d.tip = 11)     AS factura_id,
        COALESCE(bool_or(d.tip = 24), FALSE)        AS con_cobro
    FROM raw.rac r
    LEFT JOIN raw.con d ON d.ide = r.conide
    WHERE COALESCE(r.asiide, 0) <> 0 AND COALESCE(r.conide, 0) <> 0
      AND r.asiide IN (SELECT ap.asiento_id FROM apuntes ap)
    GROUP BY r.asiide
)
SELECT
    ap.apunte_id                AS apunte_id,
    ap.asiento_id               AS asiento_id,
    ap.fecha                    AS fecha,
    ap.ejercicio                AS ejercicio,
    ap.cuenta_id                AS cuenta_id,
    CASE WHEN ap.concepto LIKE 'Asiento de cierre%' THEN 'CIERRE'
         WHEN ap.concepto LIKE 'Asiento de apertura%' AND cc.cuenta_id IS NULL THEN 'SALDO_INICIAL'
         WHEN ap.concepto LIKE 'Asiento de apertura%' THEN 'APERTURA'
         WHEN ap.importe > 0 THEN 'ALTA'
         ELSE 'BAJA' END AS clase,
    ap.importe                  AS importe,
    (CASE WHEN da.factura_id IS NOT NULL THEN 'FACTURA'
          WHEN da.con_cobro THEN 'COBRO'
          WHEN da.asiento_id IS NOT NULL THEN 'OTRO_DOCUMENTO'
          ELSE 'SIN_DOCUMENTO' END)::VARCHAR(16) AS origen_apunte,
    da.factura_id               AS factura_id,
    ap.centro_coste_id          AS centro_coste_id,
    cco.obra_id                 AS obra_id
FROM apuntes ap
LEFT JOIN cierres_cuenta cc ON cc.cuenta_id = ap.cuenta_id AND cc.ejercicio = ap.ejercicio - 1
LEFT JOIN documentos da ON da.asiento_id = ap.asiento_id
LEFT JOIN maestro.centros_coste cco ON cco.centro_coste_id = ap.centro_coste_id;

ALTER TABLE retenciones.apuntes_contables_cliente ADD PRIMARY KEY (apunte_id);
CREATE INDEX idx_ret_apu_cli_cuenta ON retenciones.apuntes_contables_cliente (cuenta_id);
CREATE INDEX idx_ret_apu_cli_asiento ON retenciones.apuntes_contables_cliente (asiento_id);

COMMENT ON TABLE retenciones.apuntes_contables_cliente IS
'F-169. Un apunte por fila de las cuentas de retencion de CLIENTE (retenciones.cuentas_cliente), '
'de raw.apu con importe = debe - haber (cuenta de activo): asiento, fecha, ejercicio, cuenta, '
'clase (CIERRE, SALDO_INICIAL, APERTURA, ALTA, BAJA; la de 03_apuntes_contables.sql, escrita '
'una vez), origen_apunte por el asiento en raw.rac (FACTURA con su factura_id, COBRO, '
'OTRO_DOCUMENTO o SIN_DOCUMENTO) y la obra por el centro del apunte. Sin concepto ni texto. '
'saldo_contable_cliente se agrega de aqui. Clave: apunte_id.';


DROP TABLE IF EXISTS retenciones.saldo_contable_cliente CASCADE;
CREATE TABLE retenciones.saldo_contable_cliente AS
SELECT
    k.cuenta_id               AS cuenta_id,
    cu.cliente_id             AS cliente_id,
    cu.codigo_cuenta          AS codigo_cuenta,
    cu.nombre_cuenta          AS nombre_cuenta,
    cu.familia                AS familia,
    cu.criterio_seleccion     AS criterio_seleccion,
    COALESCE(SUM(k.importe) FILTER (WHERE k.clase = 'ALTA'), 0)::NUMERIC(18, 2) AS altas,
    COALESCE(SUM(k.importe) FILTER (WHERE k.clase = 'BAJA'), 0)::NUMERIC(18, 2) AS bajas,
    COALESCE(SUM(k.importe) FILTER (WHERE k.clase = 'SALDO_INICIAL'), 0)::NUMERIC(18, 2) AS saldo_inicial,
    COALESCE(SUM(k.importe) FILTER (WHERE k.clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL')), 0)::NUMERIC(18, 2) AS saldo,
    COALESCE(SUM(k.importe) FILTER (WHERE k.clase IN ('APERTURA', 'SALDO_INICIAL') AND k.ejercicio = 2016), 0)::NUMERIC(18, 2) AS saldo_anterior_2016,
    COUNT(*) FILTER (WHERE k.clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL')) AS num_apuntes,
    MIN(k.fecha) FILTER (WHERE k.clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL')) AS primer_movimiento,
    MAX(k.fecha) FILTER (WHERE k.clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL')) AS ultimo_movimiento
FROM retenciones.apuntes_contables_cliente k
JOIN retenciones.cuentas_cliente cu ON cu.cuenta_id = k.cuenta_id
-- La apertura de 2016 entra SOLO para `saldo_anterior_2016`
WHERE k.clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL') OR (k.clase = 'APERTURA' AND k.ejercicio = 2016)
GROUP BY k.cuenta_id, cu.cliente_id, cu.codigo_cuenta, cu.nombre_cuenta, cu.familia,
         cu.criterio_seleccion;

ALTER TABLE retenciones.saldo_contable_cliente ADD PRIMARY KEY (cuenta_id);
CREATE INDEX idx_ret_saldo_cli_cliente ON retenciones.saldo_contable_cliente (cliente_id);

COMMENT ON TABLE retenciones.saldo_contable_cliente IS
'F-104. Saldo contable de retencion de CLIENTE por cuenta (retenciones.cuentas_cliente), '
'de raw.apu con importe = debe - haber (cuenta de activo): la fuente que manda para la '
'retencion viva de cliente. saldo = altas + bajas + saldo_inicial; cierres y aperturas '
'no suman nunca (clase de 03_apuntes_contables.sql). Desde F-169, agregado de '
'retenciones.apuntes_contables_cliente (el mismo saldo). Sin obra (D5). '
'saldo_anterior_2016 = apertura de 2016.';


DROP VIEW IF EXISTS retenciones.v_cuadre_cliente CASCADE;
CREATE VIEW retenciones.v_cuadre_cliente AS
WITH efectos AS (
    SELECT
        m.cuenta_id,
        SUM(m.importe) AS viva_efectos,
        COUNT(*)       AS num_efectos_vivos
    FROM retenciones.movimientos m
    WHERE m.sentido = 'CLIENTE' AND m.estado = 'VIVA' AND m.cuenta_id IS NOT NULL
    GROUP BY m.cuenta_id
),
x AS (
    SELECT
        COALESCE(s.cuenta_id, e.cuenta_id)            AS cuenta_id,
        COALESCE(s.saldo, 0)::NUMERIC(18, 2)          AS saldo_contable,
        COALESCE(e.viva_efectos, 0)::NUMERIC(18, 2)   AS viva_efectos,
        COALESCE(e.num_efectos_vivos, 0)              AS num_efectos_vivos
    FROM retenciones.saldo_contable_cliente s
    FULL JOIN efectos e ON e.cuenta_id = s.cuenta_id
)
SELECT
    x.cuenta_id               AS cuenta_id,
    cue.cod                   AS codigo_cuenta,
    cue.res                   AS nombre_cuenta,
    cu.cliente_id             AS cliente_id,
    cu.criterio_seleccion     AS criterio_seleccion,
    x.saldo_contable          AS saldo_contable,
    x.viva_efectos            AS viva_efectos,
    x.num_efectos_vivos       AS num_efectos_vivos,
    (x.saldo_contable - x.viva_efectos)::NUMERIC(18, 2) AS diferencia,
    CASE WHEN ABS(x.saldo_contable - x.viva_efectos) < 1 THEN 'CUADRA'
         WHEN ABS(x.viva_efectos) < 1 THEN 'SIN_EFECTOS_VIVOS'
         WHEN ABS(x.saldo_contable) < 1 THEN 'SIN_SALDO_CONTABLE'
         WHEN x.saldo_contable > x.viva_efectos THEN 'CONTABILIDAD_MAYOR'
         ELSE 'EFECTOS_MAYOR' END AS categoria
FROM x
LEFT JOIN raw.con cue ON cue.ide = x.cuenta_id
LEFT JOIN retenciones.cuentas_cliente cu ON cu.cuenta_id = x.cuenta_id
WHERE ABS(x.saldo_contable) >= 1 OR ABS(x.viva_efectos) >= 1;

COMMENT ON VIEW retenciones.v_cuadre_cliente IS
'F-104. Cuadre por cuenta de retencion de CLIENTE entre el saldo contable '
'(retenciones.saldo_contable_cliente) y los efectos VIVA de retenciones.movimientos '
'(sentido CLIENTE, estado que aqui solo se lee). MANDA LA CONTABILIDAD; la explicacion '
'por factura de cada descuadre esta en ventas.retencion_cuenta. categoria: CUADRA, '
'SIN_EFECTOS_VIVOS, SIN_SALDO_CONTABLE, CONTABILIDAD_MAYOR, EFECTOS_MAYOR, en ese orden. '
'Solo cuentas con saldo o viva de al menos 1 EUR.';
