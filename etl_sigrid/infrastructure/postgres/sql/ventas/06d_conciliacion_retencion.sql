-- etl_sigrid/infrastructure/postgres/sql/ventas/06d_conciliacion_retencion.sql
-- ============================================================================
-- F-169 · LA RETENCION DE CLIENTE CONCILIADA PARTIDA A PARTIDA (R14-R26, D5,
-- D6, D8, D9). En `ventas` (F-040), como `06b` de F-104, porque lee
-- `ventas.facturas`, `ventas.retencion_factura` y lo atribuido de
-- 04b_cobro_agrupado.sql; va antes de la guarda de 07_guardas.sql.
--
-- `retenciones.v_cuadre_cliente` dice CUANTO descuadra cada cuenta de
-- retencion de cliente: `diferencia` = saldo contable (ALTA + BAJA +
-- SALDO_INICIAL, manda la contabilidad) - efectos VIVA de la cuenta. Aqui se
-- reparte esa diferencia en PARTIDAS (`ventas.retencion_conciliacion`), cada
-- una con `aporta` = `importe_contable` - `importe_efectos`:
--
--   FACTURA (cuenta x factura): los apuntes de la factura en la cuenta frente a
--     sus efectos ORIGINALES (documento = la factura, sin padre en `cypcyp`,
--     todos los estados). Categoria (R16, en este orden): CUADRA (< 0,01),
--     RETESP_SIN_EFECTO (la factura lleva RETESP), FACTURA_FINAL_RETENCION
--     (sin recargo a la cuenta y apuntes < 0), FACTURA_SIN_RECARGO (sin recargo
--     y > 0) u OTRA_RETENCION_SIN_EFECTO. «Recargo a la cuenta» es la
--     `retencion` de `ventas.retencion_factura` en ESA cuenta.
--   EFECTO LIQUIDADA (R17): su cobro (los apuntes COBRO de su asiento en la
--     cuenta; si el asiento cobra varios efectos de la cuenta, prorrateo por
--     importe con redondeo ACUMULADO al centimo) frente a -importe: CUADRA o
--     COBRO_DESCUADRADO.
--   COBRO (asiento x cuenta) cuyos efectos no son de la cuenta: COBRO_OTRA_CUENTA.
--   EFECTO de BAJA sin destino en `cypcyp` (anulado), con factura o derivado:
--     EFECTO_ANULADO (R18).
--   EFECTO sin documento ni padre, no anulado: EFECTO_SIN_ORIGEN, o
--     EFECTO_SIN_ORIGEN_FACTURADO si en la cuenta hay una factura final por el
--     mismo importe al centimo (R19, D8).
--   ASIENTO: un apunte SIN_DOCUMENTO u OTRO_DOCUMENTO (R20).
--   RESIDUO (uno por cuenta, si pasa de 0,01): lo que queda; SIN_EXPLICAR (R21).
--
-- Asi la suma de `aporta` de cada cuenta es su `diferencia` al centimo: lo
-- vigila la guarda R15, DESPUES de construir. Las partidas CUADRA se publican
-- (es el «efecto a efecto» completo). El oraculo de todo esto es
-- `etl_sigrid/domain/ventas_conciliacion.py` (`conciliar_cuenta`). Las
-- categorias son una LECTURA para Administracion, no la verdad contable.
--
-- LA OBRA (R22): la de la factura (`ventas.facturas`); la del efecto
-- (`retenciones.movimientos`) o, si es un AGR o DIV sin documento, la de cada
-- factura de origen de `cobro_agrupado_factura`, repartiendo la partida por
-- `fraccion` (con el mismo redondeo acumulado: las partes suman la partida);
-- la del centro del apunte; o NULL.
--
-- Y POR CUENTA, CLIENTE Y OBRA (R24-R26, D6 = a): `retencion_cuenta` (la de
-- F-104, que sale de `06b`) suma `aporta` por categoria, una columna cada una
-- al final, y su `diferencia_sin_explicar` pasa a ser la de SIN_EXPLICAR: la
-- formula de F-104 se retira. `v_retencion_cliente` suma lo mismo por cliente
-- y `v_retencion_obra` las partidas por obra (atribuye partidas, no reparte el
-- saldo: D9).
--
-- LA GUARDA R31: sin `raw.cypcyp` o sin `retenciones.apuntes_contables_cliente`
-- el sub-paso falla con los dos nombres, antes de tirar nada. `build_ventas`
-- corre DESPUES de `build_retenciones` en `run-all` por posicion (como `06b`).
--
-- Importes NUMERIC(18, 2) (`retenciones` ya los castea); los repartos se
-- redondean con el cast a NUMERIC(18, 2) (al centimo, la mitad hacia fuera,
-- como el oraculo), nunca sobre `double precision`. Sin
-- columnas personales: ni el texto del apunte ni el CIF.
--
-- Lee de: retenciones.v_cuadre_cliente, retenciones.apuntes_contables_cliente,
--         retenciones.movimientos, retenciones.cuentas_cliente, raw.cypcyp,
--         raw.rac, raw.con, ventas.facturas, ventas.retencion_factura,
--         ventas.cobro_agrupado_factura.
-- Escribe en: ventas.retencion_conciliacion, ventas.retencion_cuenta,
--             ventas.v_retencion_cliente, ventas.v_retencion_obra.
-- ============================================================================

-- R31 · lo que `build_ventas` necesita desde F-169, ANTES de tirar nada
DO $$
DECLARE
    v_falta TEXT;
BEGIN
    v_falta := concat_ws(' y ',
        CASE WHEN to_regclass('raw.cypcyp') IS NULL THEN 'raw.cypcyp' END,
        CASE WHEN to_regclass('retenciones.apuntes_contables_cliente') IS NULL
             THEN 'retenciones.apuntes_contables_cliente' END);
    IF v_falta <> '' THEN
        RAISE EXCEPTION 'F-169 R31: falta %; build_ventas necesita raw.cypcyp (ingest_raw) y retenciones.apuntes_contables_cliente (build_retenciones)', v_falta;
    END IF;
END $$;

DROP VIEW IF EXISTS ventas.v_retencion_obra CASCADE;
DROP VIEW IF EXISTS ventas.v_retencion_cliente CASCADE;
DROP TABLE IF EXISTS ventas.retencion_cuenta CASCADE;
DROP TABLE IF EXISTS ventas.retencion_conciliacion CASCADE;

CREATE TABLE ventas.retencion_conciliacion AS
WITH cuentas AS (
    SELECT q.cuenta_id, q.saldo_contable, q.viva_efectos
    FROM retenciones.v_cuadre_cliente q
),
enlaces AS (
    -- Los enlaces de COBRO de `cypcyp`: su destino es un efecto de `con.tip` 24
    SELECT y.oriide AS origen_id, y.deside AS destino_id
    FROM raw.cypcyp y
    JOIN raw.con d ON d.ide = y.deside AND d.tip = 24
),
apuntes AS (
    SELECT k.apunte_id, k.asiento_id, k.cuenta_id, k.importe, k.origen_apunte, k.factura_id,
           k.obra_id
    FROM retenciones.apuntes_contables_cliente k
    JOIN cuentas c ON c.cuenta_id = k.cuenta_id
    WHERE k.clase IN ('ALTA', 'BAJA', 'SALDO_INICIAL')
),
efectos AS (
    SELECT
        m.movimiento_id                                     AS efecto_id,
        m.cuenta_id                                         AS cuenta_id,
        m.importe                                           AS importe,
        m.estado                                            AS estado,
        m.obra_id                                           AS obra_id,
        m.documento_id                                      AS documento_id,
        CASE WHEN m.tipo_documento = 11 THEN m.documento_id END AS factura_id,
        EXISTS (SELECT 1 FROM enlaces e WHERE e.destino_id = m.movimiento_id) AS con_padre,
        EXISTS (SELECT 1 FROM enlaces e WHERE e.origen_id = m.movimiento_id) AS con_destino
    FROM retenciones.movimientos m
    JOIN cuentas c ON c.cuenta_id = m.cuenta_id
    WHERE m.sentido = 'CLIENTE'
),
-- FACTURA (R16): apuntes de la factura frente a sus efectos originales
facturas AS (
    SELECT u.cuenta_id, u.factura_id, SUM(u.contable) AS importe_contable,
           SUM(u.originales) AS importe_efectos
    FROM (
        SELECT a.cuenta_id, a.factura_id, a.importe AS contable, 0 AS originales
        FROM apuntes a WHERE a.origen_apunte = 'FACTURA'
        UNION ALL
        SELECT e.cuenta_id, e.factura_id, 0, e.importe
        FROM efectos e WHERE e.factura_id IS NOT NULL AND NOT e.con_padre
    ) u
    GROUP BY u.cuenta_id, u.factura_id
),
partidas_factura AS (
    SELECT
        f.cuenta_id, f.factura_id, f.importe_contable, f.importe_efectos,
        CASE WHEN abs(f.importe_contable - f.importe_efectos) < 0.01 THEN 'CUADRA'
             WHEN COALESCE(vf.retencion_retesp, 0) <> 0 THEN 'RETESP_SIN_EFECTO'
             WHEN COALESCE(rf.retencion, 0) = 0 AND f.importe_contable < 0 THEN 'FACTURA_FINAL_RETENCION'
             WHEN COALESCE(rf.retencion, 0) = 0 AND f.importe_contable > 0 THEN 'FACTURA_SIN_RECARGO'
             ELSE 'OTRA_RETENCION_SIN_EFECTO' END AS categoria,
        vf.obra_id
    FROM facturas f
    LEFT JOIN ventas.facturas vf ON vf.factura_id = f.factura_id
    LEFT JOIN ventas.retencion_factura rf ON rf.factura_id = f.factura_id
                                         AND rf.cuenta_id = f.cuenta_id
),
finales AS (
    SELECT pf.cuenta_id, -pf.importe_contable AS importe
    FROM partidas_factura pf WHERE pf.categoria = 'FACTURA_FINAL_RETENCION'
),
-- COBRO (R17): los apuntes de cobro de cada asiento en cada cuenta
cobro_asiento AS (
    SELECT a.cuenta_id, a.asiento_id, SUM(a.importe) AS importe, MIN(a.apunte_id) AS apunte_id,
           CASE WHEN COUNT(DISTINCT a.obra_id) = 1 AND COUNT(a.obra_id) = COUNT(*)
                THEN MIN(a.obra_id) END AS obra_id
    FROM apuntes a
    WHERE a.origen_apunte = 'COBRO' AND a.asiento_id IS NOT NULL
    GROUP BY a.cuenta_id, a.asiento_id
),
efecto_asiento AS (
    SELECT DISTINCT r.conide AS efecto_id, r.asiide AS asiento_id
    FROM raw.rac r
    WHERE COALESCE(r.asiide, 0) <> 0 AND r.conide IN (SELECT e.efecto_id FROM efectos e)
),
cobro_efectos AS (
    SELECT ca.cuenta_id, ca.asiento_id, ca.importe AS total, e.efecto_id, e.importe, e.estado
    FROM cobro_asiento ca
    JOIN efecto_asiento ea ON ea.asiento_id = ca.asiento_id
    JOIN efectos e ON e.efecto_id = ea.efecto_id AND e.cuenta_id = ca.cuenta_id
),
prorrateo AS (
    -- Redondeo ACUMULADO: cada parte es el acumulado redondeado menos el anterior
    SELECT
        ce.efecto_id, ce.cuenta_id, ce.asiento_id,
        (CASE WHEN SUM(ce.importe) OVER w = 0
              THEN ce.total * ROW_NUMBER() OVER wo / COUNT(*) OVER w
              ELSE ce.total * SUM(ce.importe) OVER wo / SUM(ce.importe) OVER w END)::NUMERIC(18, 2) AS acumulado
    FROM cobro_efectos ce
    WHERE ce.estado = 'LIQUIDADA'
    WINDOW w AS (PARTITION BY ce.cuenta_id, ce.asiento_id),
           wo AS (PARTITION BY ce.cuenta_id, ce.asiento_id ORDER BY ce.efecto_id)
),
cobrado AS (
    SELECT p.efecto_id, SUM(p.acumulado - p.anterior) AS importe
    FROM (SELECT pr.efecto_id, pr.acumulado,
                 LAG(pr.acumulado, 1, 0::NUMERIC) OVER (PARTITION BY pr.cuenta_id, pr.asiento_id
                                                        ORDER BY pr.efecto_id) AS anterior
          FROM prorrateo pr) p
    GROUP BY p.efecto_id
),
-- EFECTO (R17-R19), una partida por efecto antes de repartirla por factura
partidas_efecto AS (
    SELECT e.efecto_id, COALESCE(co.importe, 0) AS importe_contable, -e.importe AS importe_efectos,
           CASE WHEN abs(e.importe + COALESCE(co.importe, 0)) < 0.01 THEN 'CUADRA'
                ELSE 'COBRO_DESCUADRADO' END AS categoria
    FROM efectos e
    LEFT JOIN cobrado co ON co.efecto_id = e.efecto_id
    WHERE e.estado = 'LIQUIDADA'
    UNION ALL
    SELECT e.efecto_id, 0, -e.importe, 'EFECTO_ANULADO'
    FROM efectos e
    WHERE e.estado = 'BAJA' AND NOT e.con_destino AND (e.factura_id IS NOT NULL OR e.con_padre)
    UNION ALL
    SELECT e.efecto_id, 0, e.importe,
           CASE WHEN EXISTS (SELECT 1 FROM finales fi
                             WHERE fi.cuenta_id = e.cuenta_id AND fi.importe = e.importe)
                THEN 'EFECTO_SIN_ORIGEN_FACTURADO' ELSE 'EFECTO_SIN_ORIGEN' END
    FROM efectos e
    WHERE e.documento_id IS NULL AND NOT e.con_padre AND NOT (e.estado = 'BAJA' AND NOT e.con_destino)
),
-- R22: la factura (y la obra) de cada efecto: la suya, o las de su cadena (04b)
reparto AS (
    SELECT e.efecto_id, e.factura_id, 1::NUMERIC AS fraccion, e.obra_id
    FROM efectos e
    WHERE e.documento_id IS NOT NULL
       OR NOT EXISTS (SELECT 1 FROM ventas.cobro_agrupado_factura a WHERE a.efecto_id = e.efecto_id)
    UNION ALL
    SELECT a.efecto_id, a.factura_id, SUM(a.fraccion), COALESCE(MIN(a.obra_id), MIN(e.obra_id))
    FROM ventas.cobro_agrupado_factura a
    JOIN efectos e ON e.efecto_id = a.efecto_id
    WHERE e.documento_id IS NULL
    GROUP BY a.efecto_id, a.factura_id
),
reparto_acumulado AS (
    SELECT r.efecto_id, r.factura_id, r.obra_id,
           SUM(r.fraccion) OVER wo - r.fraccion AS desde,
           CASE WHEN ROW_NUMBER() OVER wo = COUNT(*) OVER (PARTITION BY r.efecto_id) THEN 1
                ELSE SUM(r.fraccion) OVER wo END AS hasta
    FROM reparto r
    WINDOW wo AS (PARTITION BY r.efecto_id ORDER BY r.factura_id NULLS LAST)
),
todas AS (
    SELECT 1 AS orden, 'FACTURA' AS tipo_partida, pf.cuenta_id, pf.factura_id,
           NULL::INT AS efecto_id, NULL::INT AS apunte_id, pf.obra_id,
           pf.importe_contable, pf.importe_efectos, pf.categoria
    FROM partidas_factura pf
    UNION ALL
    SELECT 2, 'EFECTO', e.cuenta_id, ra.factura_id, pe.efecto_id, NULL, ra.obra_id,
           (pe.importe_contable * ra.hasta)::NUMERIC(18, 2) - (pe.importe_contable * ra.desde)::NUMERIC(18, 2),
           (pe.importe_efectos * ra.hasta)::NUMERIC(18, 2) - (pe.importe_efectos * ra.desde)::NUMERIC(18, 2),
           pe.categoria
    FROM partidas_efecto pe
    JOIN efectos e ON e.efecto_id = pe.efecto_id
    JOIN reparto_acumulado ra ON ra.efecto_id = pe.efecto_id
    UNION ALL
    SELECT 3, 'COBRO', ca.cuenta_id, NULL, NULL, ca.apunte_id, ca.obra_id, ca.importe, 0,
           'COBRO_OTRA_CUENTA'
    FROM cobro_asiento ca
    WHERE NOT EXISTS (SELECT 1 FROM cobro_efectos ce
                      WHERE ce.cuenta_id = ca.cuenta_id AND ce.asiento_id = ca.asiento_id)
    UNION ALL
    SELECT 4, 'ASIENTO', a.cuenta_id, NULL, NULL, a.apunte_id, a.obra_id, a.importe, 0,
           'ASIENTO_SIN_DOCUMENTO'
    FROM apuntes a
    WHERE a.origen_apunte IN ('SIN_DOCUMENTO', 'OTRO_DOCUMENTO')
),
-- RESIDUO (R21): lo que queda de cada lado, si pasa de un centimo
con_residuo AS (
    SELECT * FROM todas
    UNION ALL
    SELECT 5, 'RESIDUO', r.cuenta_id, NULL, NULL, NULL, NULL, r.contable, r.efectos, 'SIN_EXPLICAR'
    FROM (SELECT c.cuenta_id,
                 c.saldo_contable - COALESCE(SUM(t.importe_contable), 0) AS contable,
                 c.viva_efectos - COALESCE(SUM(t.importe_efectos), 0) AS efectos
          FROM cuentas c
          LEFT JOIN todas t ON t.cuenta_id = c.cuenta_id
          GROUP BY c.cuenta_id, c.saldo_contable, c.viva_efectos) r
    WHERE abs(r.contable - r.efectos) >= 0.01
)
SELECT
    ROW_NUMBER() OVER (ORDER BY p.cuenta_id, p.orden, p.factura_id, p.efecto_id, p.apunte_id,
                       p.categoria) AS partida_id,
    p.cuenta_id                                             AS cuenta_id,
    p.tipo_partida::VARCHAR(8)                              AS tipo_partida,
    p.factura_id                                            AS factura_id,
    p.efecto_id                                             AS efecto_id,
    p.apunte_id                                             AS apunte_id,
    cc.cliente_id                                           AS cliente_id,
    p.obra_id                                               AS obra_id,
    p.importe_contable::NUMERIC(18, 2)                      AS importe_contable,
    p.importe_efectos::NUMERIC(18, 2)                       AS importe_efectos,
    (p.importe_contable - p.importe_efectos)::NUMERIC(18, 2) AS aporta,
    p.categoria::VARCHAR(32)                                AS categoria
FROM con_residuo p
LEFT JOIN retenciones.cuentas_cliente cc ON cc.cuenta_id = p.cuenta_id;

ALTER TABLE ventas.retencion_conciliacion ADD PRIMARY KEY (partida_id);
CREATE UNIQUE INDEX idx_ven_retcon_factura ON ventas.retencion_conciliacion (cuenta_id, factura_id) WHERE tipo_partida = 'FACTURA';
CREATE UNIQUE INDEX idx_ven_retcon_efecto ON ventas.retencion_conciliacion (efecto_id, COALESCE(factura_id, 0), categoria) WHERE tipo_partida = 'EFECTO';
CREATE UNIQUE INDEX idx_ven_retcon_cobro ON ventas.retencion_conciliacion (cuenta_id, apunte_id) WHERE tipo_partida = 'COBRO';
CREATE UNIQUE INDEX idx_ven_retcon_asiento ON ventas.retencion_conciliacion (apunte_id) WHERE tipo_partida = 'ASIENTO';
CREATE UNIQUE INDEX idx_ven_retcon_residuo ON ventas.retencion_conciliacion (cuenta_id) WHERE tipo_partida = 'RESIDUO';
CREATE INDEX idx_ven_retcon_cuenta ON ventas.retencion_conciliacion (cuenta_id);
CREATE INDEX idx_ven_retcon_obra ON ventas.retencion_conciliacion (obra_id);

COMMENT ON TABLE ventas.retencion_conciliacion IS
'F-169. Una fila por partida de una cuenta de retencion de cliente de retenciones.v_cuadre_cliente: su diferencia (saldo contable - efectos vivos) repartida en partidas FACTURA (cuenta x factura), EFECTO (liquidado, anulado o sin origen; un AGR o DIV sin documento, una por factura de origen), COBRO (de un efecto de otra cuenta), ASIENTO (apunte sin documento) y RESIDUO. aporta = importe_contable - importe_efectos y la suma de aporta de una cuenta es su diferencia al centimo. categoria: CUADRA, RETESP_SIN_EFECTO, FACTURA_FINAL_RETENCION, FACTURA_SIN_RECARGO, OTRA_RETENCION_SIN_EFECTO, COBRO_DESCUADRADO, COBRO_OTRA_CUENTA, EFECTO_ANULADO, EFECTO_SIN_ORIGEN, EFECTO_SIN_ORIGEN_FACTURADO, ASIENTO_SIN_DOCUMENTO o SIN_EXPLICAR; son una lectura para Administracion, no la verdad contable. Clave: partida_id.';

-- R15 · la suma de las partidas de cada cuenta es su diferencia, al centimo
DO $$
DECLARE
    v_num        INT;
    v_cuenta     BIGINT;
    v_suma       NUMERIC;
    v_diferencia NUMERIC;
BEGIN
    SELECT count(*) OVER (), x.cuenta_id, x.suma, x.diferencia
      INTO v_num, v_cuenta, v_suma, v_diferencia
    FROM (SELECT q.cuenta_id, q.diferencia, COALESCE(SUM(c.aporta), 0) AS suma
          FROM retenciones.v_cuadre_cliente q
          LEFT JOIN ventas.retencion_conciliacion c ON c.cuenta_id = q.cuenta_id
          GROUP BY q.cuenta_id, q.diferencia) x
    WHERE abs(x.suma - x.diferencia) >= 0.01
    ORDER BY x.cuenta_id
    LIMIT 1;
    IF v_num > 0 THEN
        RAISE EXCEPTION 'F-169 R15: % cuentas en las que la suma de aporta no es la diferencia de retenciones.v_cuadre_cliente (la %: % frente a %)', v_num, v_cuenta, v_suma, v_diferencia;
    END IF;
END $$;


CREATE TABLE ventas.retencion_cuenta AS
WITH por_factura AS (
    SELECT
        rf.cuenta_id                                    AS cuenta_id,
        SUM(rf.retencion)                               AS retencion_facturas,
        COALESCE(SUM(rf.retencion) FILTER (WHERE rf.motivo = 'SIN_EFECTO'), 0) AS retencion_sin_efecto,
        COUNT(*) FILTER (WHERE rf.motivo = 'SIN_EFECTO') AS num_facturas_sin_efecto
    FROM ventas.retencion_factura rf
    WHERE rf.cuenta_id IS NOT NULL
    GROUP BY rf.cuenta_id
), sin_factura AS (
    -- Lo vivo de la cuenta que no apunta a ninguna factura: AGR, DIV, manuales
    SELECT m.cuenta_id AS cuenta_id, SUM(m.importe) AS viva_sin_factura
    FROM retenciones.movimientos m
    WHERE m.sentido = 'CLIENTE' AND m.estado = 'VIVA' AND m.documento_id IS NULL
      AND m.cuenta_id IS NOT NULL
    GROUP BY m.cuenta_id
), categorias AS (
    -- F-169 (R24): la diferencia, por categoria de sus partidas
    SELECT
        c.cuenta_id                                     AS cuenta_id,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'RETESP_SIN_EFECTO') AS retesp_sin_efecto,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'FACTURA_FINAL_RETENCION') AS factura_final_retencion,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'FACTURA_SIN_RECARGO') AS factura_sin_recargo,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'OTRA_RETENCION_SIN_EFECTO') AS otra_retencion_sin_efecto,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'COBRO_DESCUADRADO') AS cobro_descuadrado,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'COBRO_OTRA_CUENTA') AS cobro_otra_cuenta,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'EFECTO_ANULADO') AS efecto_anulado,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'EFECTO_SIN_ORIGEN') AS efecto_sin_origen,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'EFECTO_SIN_ORIGEN_FACTURADO') AS efecto_sin_origen_facturado,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'ASIENTO_SIN_DOCUMENTO') AS asiento_sin_documento,
        SUM(c.aporta) FILTER (WHERE c.categoria = 'SIN_EXPLICAR') AS diferencia_sin_explicar
    FROM ventas.retencion_conciliacion c
    GROUP BY c.cuenta_id
), x AS (
    SELECT
        COALESCE(q.cuenta_id, pf.cuenta_id)                 AS cuenta_id,
        COALESCE(q.saldo_contable, 0)::NUMERIC(18, 2)       AS saldo_contable,
        COALESCE(q.viva_efectos, 0)::NUMERIC(18, 2)         AS viva_efectos,
        COALESCE(q.diferencia, 0)::NUMERIC(18, 2)           AS diferencia,
        q.categoria                                         AS categoria,
        COALESCE(pf.retencion_facturas, 0)::NUMERIC(18, 2)  AS retencion_facturas,
        COALESCE(pf.retencion_sin_efecto, 0)::NUMERIC(18, 2) AS retencion_sin_efecto,
        COALESCE(pf.num_facturas_sin_efecto, 0)             AS num_facturas_sin_efecto
    FROM retenciones.v_cuadre_cliente q
    FULL JOIN por_factura pf ON pf.cuenta_id = q.cuenta_id
), y AS (
    SELECT x.*, COALESCE(sf.viva_sin_factura, 0)::NUMERIC(18, 2) AS viva_sin_factura
    FROM x
    LEFT JOIN sin_factura sf ON sf.cuenta_id = x.cuenta_id
)
SELECT
    x.cuenta_id                 AS cuenta_id,
    cue.cod                     AS codigo_cuenta,
    cue.res                     AS nombre_cuenta,
    cc.cliente_id               AS cliente_id,
    cc.criterio_seleccion       AS criterio_seleccion,
    x.saldo_contable            AS saldo_contable,
    x.viva_efectos              AS viva_efectos,
    x.diferencia                AS diferencia,
    x.categoria                 AS categoria,
    x.retencion_facturas        AS retencion_facturas,
    x.retencion_sin_efecto      AS retencion_sin_efecto,
    x.num_facturas_sin_efecto   AS num_facturas_sin_efecto,
    x.viva_sin_factura          AS viva_sin_factura,
    COALESCE(k.diferencia_sin_explicar, 0)::NUMERIC(18, 2) AS diferencia_sin_explicar,
    COALESCE(k.retesp_sin_efecto, 0)::NUMERIC(18, 2) AS retesp_sin_efecto,
    COALESCE(k.factura_final_retencion, 0)::NUMERIC(18, 2) AS factura_final_retencion,
    COALESCE(k.factura_sin_recargo, 0)::NUMERIC(18, 2) AS factura_sin_recargo,
    COALESCE(k.otra_retencion_sin_efecto, 0)::NUMERIC(18, 2) AS otra_retencion_sin_efecto,
    COALESCE(k.cobro_descuadrado, 0)::NUMERIC(18, 2) AS cobro_descuadrado,
    COALESCE(k.cobro_otra_cuenta, 0)::NUMERIC(18, 2) AS cobro_otra_cuenta,
    COALESCE(k.efecto_anulado, 0)::NUMERIC(18, 2) AS efecto_anulado,
    COALESCE(k.efecto_sin_origen, 0)::NUMERIC(18, 2) AS efecto_sin_origen,
    COALESCE(k.efecto_sin_origen_facturado, 0)::NUMERIC(18, 2) AS efecto_sin_origen_facturado,
    COALESCE(k.asiento_sin_documento, 0)::NUMERIC(18, 2) AS asiento_sin_documento
FROM y x
LEFT JOIN raw.con cue ON cue.ide = x.cuenta_id
LEFT JOIN retenciones.cuentas_cliente cc ON cc.cuenta_id = x.cuenta_id
LEFT JOIN categorias k ON k.cuenta_id = x.cuenta_id;

ALTER TABLE ventas.retencion_cuenta ADD PRIMARY KEY (cuenta_id);
CREATE INDEX IF NOT EXISTS idx_ven_retcue_cliente ON ventas.retencion_cuenta (cliente_id);

COMMENT ON TABLE ventas.retencion_cuenta IS
'F-104. Una fila por cuenta de retencion de cliente de retenciones.v_cuadre_cliente o de ventas.retencion_factura: el cuadre (saldo contable, que manda, frente a efectos vivos; 0 y categoria NULL si la cuenta no esta en el cuadre), la retencion de sus facturas, la de las que no tienen efecto y los efectos vivos sin factura (AGR, DIV, manuales). F-169 (D6): la diferencia explicada por categoria de ventas.retencion_conciliacion, una columna cada una al final, y diferencia_sin_explicar = el residuo SIN_EXPLICAR (la formula de F-104 se retira); la diferencia es la suma de las once. Es la lista para Administracion (D8). Clave: cuenta_id.';


CREATE VIEW ventas.v_retencion_cliente AS
WITH fact AS (
    SELECT
        rf.cliente_id                                   AS cliente_id,
        MAX(rf.nombre_cliente)                          AS nombre_cliente,
        COUNT(*)                                        AS num_facturas,
        SUM(rf.retencion)                               AS retencion,
        SUM(rf.efectos)                                 AS efectos,
        COALESCE(SUM(rf.retencion) FILTER (WHERE rf.motivo = 'SIN_EFECTO'), 0) AS retencion_sin_efecto,
        COALESCE(SUM(rf.diferencia) FILTER (WHERE rf.motivo IN ('DIFIERE', 'EFECTO_SIN_RETENCION')), 0) AS diferencia_facturas
    FROM ventas.retencion_factura rf
    WHERE rf.cliente_id IS NOT NULL
    GROUP BY rf.cliente_id
), cta AS (
    SELECT
        rc.cliente_id                                   AS cliente_id,
        SUM(rc.saldo_contable)                          AS saldo_contable,
        SUM(rc.viva_efectos)                            AS viva_efectos,
        SUM(rc.diferencia)                              AS diferencia,
        SUM(rc.viva_sin_factura)                        AS viva_sin_factura,
        SUM(rc.diferencia_sin_explicar)                 AS diferencia_sin_explicar,
        SUM(rc.retesp_sin_efecto)                       AS retesp_sin_efecto,
        SUM(rc.factura_final_retencion)                 AS factura_final_retencion,
        SUM(rc.factura_sin_recargo)                     AS factura_sin_recargo,
        SUM(rc.otra_retencion_sin_efecto)               AS otra_retencion_sin_efecto,
        SUM(rc.cobro_descuadrado)                       AS cobro_descuadrado,
        SUM(rc.cobro_otra_cuenta)                       AS cobro_otra_cuenta,
        SUM(rc.efecto_anulado)                          AS efecto_anulado,
        SUM(rc.efecto_sin_origen)                       AS efecto_sin_origen,
        SUM(rc.efecto_sin_origen_facturado)             AS efecto_sin_origen_facturado,
        SUM(rc.asiento_sin_documento)                   AS asiento_sin_documento
    FROM ventas.retencion_cuenta rc
    WHERE rc.cliente_id IS NOT NULL
    GROUP BY rc.cliente_id
)
SELECT
    COALESCE(f.cliente_id, c.cliente_id)                AS cliente_id,
    f.nombre_cliente                                    AS nombre_cliente,
    COALESCE(f.num_facturas, 0)                         AS num_facturas,
    COALESCE(f.retencion, 0)::NUMERIC(18, 2)            AS retencion,
    COALESCE(f.efectos, 0)::NUMERIC(18, 2)              AS efectos,
    COALESCE(f.retencion_sin_efecto, 0)::NUMERIC(18, 2) AS retencion_sin_efecto,
    COALESCE(f.diferencia_facturas, 0)::NUMERIC(18, 2)  AS diferencia_facturas,
    COALESCE(c.saldo_contable, 0)::NUMERIC(18, 2)       AS saldo_contable,
    COALESCE(c.viva_efectos, 0)::NUMERIC(18, 2)         AS viva_efectos,
    COALESCE(c.diferencia, 0)::NUMERIC(18, 2)           AS diferencia,
    COALESCE(c.viva_sin_factura, 0)::NUMERIC(18, 2)     AS viva_sin_factura,
    COALESCE(c.diferencia_sin_explicar, 0)::NUMERIC(18, 2) AS diferencia_sin_explicar,
    COALESCE(c.retesp_sin_efecto, 0)::NUMERIC(18, 2)    AS retesp_sin_efecto,
    COALESCE(c.factura_final_retencion, 0)::NUMERIC(18, 2) AS factura_final_retencion,
    COALESCE(c.factura_sin_recargo, 0)::NUMERIC(18, 2)  AS factura_sin_recargo,
    COALESCE(c.otra_retencion_sin_efecto, 0)::NUMERIC(18, 2) AS otra_retencion_sin_efecto,
    COALESCE(c.cobro_descuadrado, 0)::NUMERIC(18, 2)    AS cobro_descuadrado,
    COALESCE(c.cobro_otra_cuenta, 0)::NUMERIC(18, 2)    AS cobro_otra_cuenta,
    COALESCE(c.efecto_anulado, 0)::NUMERIC(18, 2)       AS efecto_anulado,
    COALESCE(c.efecto_sin_origen, 0)::NUMERIC(18, 2)    AS efecto_sin_origen,
    COALESCE(c.efecto_sin_origen_facturado, 0)::NUMERIC(18, 2) AS efecto_sin_origen_facturado,
    COALESCE(c.asiento_sin_documento, 0)::NUMERIC(18, 2) AS asiento_sin_documento
FROM fact f
FULL JOIN cta c ON c.cliente_id = f.cliente_id;

COMMENT ON VIEW ventas.v_retencion_cliente IS
'F-104. Una fila por cliente con facturas en ventas.retencion_factura o cuenta en ventas.retencion_cuenta: lo de sus facturas (retencion, efectos, la retencion sin efecto y la diferencia de las que DIFIEREN o no tienen retencion) y la suma de sus cuentas (saldo contable, efectos vivos, diferencia, vivo sin factura, lo sin explicar y, desde F-169, la diferencia por categoria de la conciliacion). Lee solo esas dos tablas. Una cuenta sin cliente (PREFIJO_43X8) solo esta en ventas.retencion_cuenta.';


CREATE VIEW ventas.v_retencion_obra AS
SELECT
    c.obra_id                                               AS obra_id,
    SUM(c.importe_contable)::NUMERIC(18, 2)                 AS importe_contable,
    SUM(c.importe_efectos)::NUMERIC(18, 2)                  AS importe_efectos,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'RETESP_SIN_EFECTO'), 0)::NUMERIC(18, 2) AS retesp_sin_efecto,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'FACTURA_FINAL_RETENCION'), 0)::NUMERIC(18, 2) AS factura_final_retencion,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'FACTURA_SIN_RECARGO'), 0)::NUMERIC(18, 2) AS factura_sin_recargo,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'OTRA_RETENCION_SIN_EFECTO'), 0)::NUMERIC(18, 2) AS otra_retencion_sin_efecto,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'COBRO_DESCUADRADO'), 0)::NUMERIC(18, 2) AS cobro_descuadrado,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'COBRO_OTRA_CUENTA'), 0)::NUMERIC(18, 2) AS cobro_otra_cuenta,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'EFECTO_ANULADO'), 0)::NUMERIC(18, 2) AS efecto_anulado,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'EFECTO_SIN_ORIGEN'), 0)::NUMERIC(18, 2) AS efecto_sin_origen,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'EFECTO_SIN_ORIGEN_FACTURADO'), 0)::NUMERIC(18, 2) AS efecto_sin_origen_facturado,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'ASIENTO_SIN_DOCUMENTO'), 0)::NUMERIC(18, 2) AS asiento_sin_documento,
    COALESCE(SUM(c.aporta) FILTER (WHERE c.categoria = 'SIN_EXPLICAR'), 0)::NUMERIC(18, 2) AS diferencia_sin_explicar
FROM ventas.retencion_conciliacion c
GROUP BY c.obra_id;

COMMENT ON VIEW ventas.v_retencion_obra IS
'F-169 (D9). Una fila por obra de las partidas de ventas.retencion_conciliacion (NULL = partidas sin obra): lo contable, lo de los efectos y lo que aporta cada categoria a la diferencia. Atribuye PARTIDAS por su documento, no reparte el saldo contable; la suma de todas las filas es la de todas las cuentas.';
