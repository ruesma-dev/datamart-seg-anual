-- etl_sigrid/infrastructure/postgres/sql/ventas/06b_retencion_cliente.sql
-- ============================================================================
-- F-104 · LA RETENCION DE CLIENTE, FACTURA A FACTURA (D10 = b, 2026-11-16).
-- En `ventas` (F-040) porque lee `ventas.facturas`; va antes de la guarda de
-- 07_guardas.sql, que asi ve tambien sus columnas.
--
-- `retenciones.v_cuadre_cliente` dice CUANTO descuadra cada cuenta de
-- retencion de cliente (manda la contabilidad); esto dice POR QUE, factura a
-- factura:
--   ventas.retencion_factura   una fila por factura con retencion o efectos
-- Desde F-169, la explicacion por CUENTA (`retencion_cuenta`) y por cliente
-- (`v_retencion_cliente`) sale de las partidas de la conciliacion y vive en
-- 06d_conciliacion_retencion.sql, que corre despues.
--
-- LA RETENCION DE LA FACTURA (D12 = a): la suma de sus recargos de
-- `raw.dvfrec` cuya cuenta (`cueide`) es de retencion de cliente
-- (`retenciones.cuentas_cliente`), SEA CUAL SEA SU CLASE: lo que ve la
-- contabilidad. Los tres grandes descuadres (ESPACIO 0686, LEVITT, MK MADRID
-- II) llevan la retencion como RETESP, no como garantia. La garantia y el
-- RETESP de `ventas.facturas` (clasificados por la funcion de clase de recargo
-- de 00_setup.sql, unico punto de la D4 de F-040) se copian como dos columnas
-- informativas: este fichero no clasifica recargos. Ningun recargo reparte
-- entre dos cuentas (medido el 2026-11-16): la cuenta de la factura es la de
-- su recargo y, sin recargo, la de su efecto.
--
-- LOS EFECTOS DE LA FACTURA: los de `retenciones.movimientos` CLIENTE con
-- `documento_id` = la factura, de los dos origenes de F-104, repartidos por su
-- `estado` (que aqui solo se lee). Lo BAJA va a `efectos_agrupada`: su dinero
-- cuenta en un AGR o un DIV sin documento. La D11 de F-104 (eso no se atribuye)
-- la REVIERTE F-169 (R27): `agrupado_viva` y `agrupado_liquidada`, al final,
-- son lo de esos AGR y DIV que llega a la factura por `raw.cypcyp`
-- (`ventas.cobro_agrupado_factura`, de 04b_cobro_agrupado.sql): importe x
-- fraccion, por estado.
--
-- `motivo`, en este orden: SIN_EFECTO, EFECTO_SIN_RETENCION, CUADRA
-- (|diferencia| < 0,01), DIFIERE y SIN_CUENTA_RETENCION (solo garantia o
-- RETESP que van a otra cuenta).
--
-- ES TABLA, NO VISTA (R34): `retenciones/01_movimientos.sql` tira cada noche
-- su tabla con CASCADE, y una vista de aqui encima desapareceria hasta el
-- siguiente `build_ventas`. `build_ventas` corre DESPUES de
-- `build_retenciones` en `run-all` (por posicion: el `depends_on` sigue siendo
-- `ingest_raw`). Si `retenciones` fallo esa noche, se lee la de la anterior.
--
-- Importes de `raw` en `double precision`: se castean a NUMERIC (sin redondear).
-- Sin columnas personales: ni el CIF ni prefijos de `ventas_restringida`.
--
-- Lee de: raw.dvfrec, ventas.facturas, ventas.cobro_agrupado_factura,
--         retenciones.cuentas_cliente, retenciones.movimientos,
--         retenciones.v_cuadre_cliente (guarda), information_schema.columns.
-- Escribe en: ventas.retencion_factura.
-- ============================================================================

-- R33 · la guarda: lo que `build_retenciones` tiene que haber dejado, ANTES de
-- tirar nada de lo de la noche anterior
DO $$
BEGIN
    IF to_regclass('retenciones.v_cuadre_cliente') IS NULL
       OR NOT EXISTS (SELECT 1 FROM information_schema.columns
                      WHERE table_schema = 'retenciones' AND table_name = 'movimientos'
                        AND column_name = 'origen_retencion') THEN
        RAISE EXCEPTION 'F-104 R33: faltan retenciones.v_cuadre_cliente o la columna origen_retencion de retenciones.movimientos (build_retenciones de F-104 no ha corrido)';
    END IF;
END $$;

DROP TABLE IF EXISTS ventas.retencion_factura CASCADE;

CREATE TABLE ventas.retencion_factura AS
WITH retencion AS (
    -- D12 = a: los recargos que van a una cuenta de retencion de cliente
    SELECT
        r.docide                        AS factura_id,
        SUM(r.cuo::NUMERIC(18, 2))      AS retencion,
        MIN(r.cueide)                   AS cuenta_id
    FROM raw.dvfrec r
    WHERE r.cueide IN (SELECT cuenta_id FROM retenciones.cuentas_cliente)
    GROUP BY r.docide
), efectos AS (
    SELECT
        m.documento_id                  AS factura_id,
        SUM(m.importe)                  AS efectos,
        COUNT(*)                        AS num_efectos,
        COALESCE(SUM(m.importe) FILTER (WHERE m.estado = 'VIVA'), 0) AS efectos_viva,
        COALESCE(SUM(m.importe) FILTER (WHERE m.estado = 'LIQUIDADA'), 0) AS efectos_liquidada,
        COALESCE(SUM(m.importe) FILTER (WHERE m.estado = 'BAJA'), 0) AS efectos_agrupada,
        MIN(m.cuenta_id)                AS cuenta_id
    FROM retenciones.movimientos m
    WHERE m.sentido = 'CLIENTE' AND m.documento_id IS NOT NULL
    GROUP BY m.documento_id
), agrupado AS (
    -- F-169 (R27): lo de sus AGR y DIV sin documento que llega a la factura
    SELECT
        a.factura_id                    AS factura_id,
        COALESCE(SUM(m.importe * a.fraccion) FILTER (WHERE m.estado = 'VIVA'), 0) AS agrupado_viva,
        COALESCE(SUM(m.importe * a.fraccion) FILTER (WHERE m.estado = 'LIQUIDADA'), 0) AS agrupado_liquidada
    FROM ventas.cobro_agrupado_factura a
    JOIN retenciones.movimientos m ON m.sentido = 'CLIENTE' AND m.movimiento_id = a.efecto_id
    WHERE a.factura_id IS NOT NULL
    GROUP BY a.factura_id
), x AS (
    SELECT
        f.factura_id                                    AS factura_id,
        f.codigo_factura                                AS codigo_factura,
        f.fecha_factura                                 AS fecha_factura,
        f.cliente_id                                    AS cliente_id,
        f.nombre_cliente                                AS nombre_cliente,
        f.obra_id                                       AS obra_id,
        f.codigo_obra                                   AS codigo_obra,
        COALESCE(rt.cuenta_id, ef.cuenta_id)            AS cuenta_id,
        COALESCE(rt.retencion, 0)::NUMERIC(18, 2)       AS retencion,
        f.retencion_garantia                            AS retencion_garantia,
        f.retencion_retesp                              AS retencion_retesp,
        COALESCE(ef.efectos, 0)::NUMERIC(18, 2)         AS efectos,
        COALESCE(ef.num_efectos, 0)                     AS num_efectos,
        COALESCE(ef.efectos_viva, 0)::NUMERIC(18, 2)    AS efectos_viva,
        COALESCE(ef.efectos_liquidada, 0)::NUMERIC(18, 2) AS efectos_liquidada,
        COALESCE(ef.efectos_agrupada, 0)::NUMERIC(18, 2) AS efectos_agrupada,
        COALESCE(ag.agrupado_viva, 0)::NUMERIC(18, 2)   AS agrupado_viva,
        COALESCE(ag.agrupado_liquidada, 0)::NUMERIC(18, 2) AS agrupado_liquidada
    FROM ventas.facturas f
    LEFT JOIN retencion rt ON rt.factura_id = f.factura_id
    LEFT JOIN efectos ef ON ef.factura_id = f.factura_id
    LEFT JOIN agrupado ag ON ag.factura_id = f.factura_id
)
SELECT
    x.factura_id                AS factura_id,
    x.codigo_factura            AS codigo_factura,
    x.fecha_factura             AS fecha_factura,
    x.cliente_id                AS cliente_id,
    x.nombre_cliente            AS nombre_cliente,
    x.obra_id                   AS obra_id,
    x.codigo_obra               AS codigo_obra,
    x.cuenta_id                 AS cuenta_id,
    x.retencion                 AS retencion,
    x.retencion_garantia        AS retencion_garantia,
    x.retencion_retesp          AS retencion_retesp,
    x.efectos                   AS efectos,
    x.num_efectos               AS num_efectos,
    x.efectos_viva              AS efectos_viva,
    x.efectos_liquidada         AS efectos_liquidada,
    x.efectos_agrupada          AS efectos_agrupada,
    (x.retencion - x.efectos)::NUMERIC(18, 2) AS diferencia,
    (CASE WHEN x.num_efectos = 0 AND x.retencion <> 0 THEN 'SIN_EFECTO'
          WHEN x.num_efectos > 0 AND x.retencion = 0 THEN 'EFECTO_SIN_RETENCION'
          WHEN x.num_efectos > 0 AND abs(x.retencion - x.efectos) < 0.01 THEN 'CUADRA'
          WHEN x.num_efectos > 0 THEN 'DIFIERE'
          ELSE 'SIN_CUENTA_RETENCION' END)::VARCHAR(24) AS motivo,
    x.agrupado_viva             AS agrupado_viva,
    x.agrupado_liquidada        AS agrupado_liquidada
FROM x
WHERE x.retencion <> 0 OR x.retencion_garantia <> 0 OR x.retencion_retesp <> 0
   OR x.num_efectos > 0;

ALTER TABLE ventas.retencion_factura ADD PRIMARY KEY (factura_id);
CREATE INDEX IF NOT EXISTS idx_ven_retfac_cuenta  ON ventas.retencion_factura (cuenta_id);
CREATE INDEX IF NOT EXISTS idx_ven_retfac_cliente ON ventas.retencion_factura (cliente_id);

COMMENT ON TABLE ventas.retencion_factura IS
'F-104. Una fila por factura de venta con retencion, garantia o RETESP, o con efectos de retencion de cliente. retencion = recargos de raw.dvfrec a una cuenta de retencion de cliente, sea cual sea su clase (D12 = a; NO es la garantia de ventas.facturas, que va aparte con el RETESP, informativas). efectos: los de retenciones.movimientos CLIENTE de la factura, por estado (BAJA = efectos_agrupada: su dinero cuenta en un AGR o DIV). motivo: SIN_EFECTO, EFECTO_SIN_RETENCION, CUADRA, DIFIERE, SIN_CUENTA_RETENCION. F-169 (revierte la D11 de F-104): agrupado_viva y agrupado_liquidada = lo de esos AGR y DIV que llega a la factura por raw.cypcyp (ventas.cobro_agrupado_factura, importe x fraccion). Clave: factura_id.';
