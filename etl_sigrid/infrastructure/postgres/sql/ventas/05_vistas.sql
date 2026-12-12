-- etl_sigrid/infrastructure/postgres/sql/ventas/05_vistas.sql
-- ============================================================================
-- F-040 · VENTAS (6/8): las vistas del seguimiento hasta el cobro (R17,
-- R18).
--
-- Son VISTAS, no tablas, porque leen `tesoreria` en tiempo de consulta: no
-- hace falta que `build_tesoreria` se haya construido antes, solo que su
-- tabla exista (`tesoreria.efectos` no se dropea nunca: TRUNCATE + INSERT, R14
-- de F-037). Mismo patron que
-- `compras.vencimientos` y `postventa.v_coste_obra`.
--
-- v_factura_cobro (R17): por factura, lo emitido, cobrado (REALIZADO) y
--   pendiente (PREVISTO) de sus efectos de COBRO con `documento_id` = factura.
--   BAJA no suma nunca (`R-TESORERIA-ESTADO`). F-169 (R9, D3 = a): AL FINAL,
--   lo cobrado y pendiente por un AGR o un DIV SIN documento propio que llega
--   a la factura por `cypcyp` (`ventas.cobro_agrupado_factura`, de
--   04b_cobro_agrupado.sql): importe de `tesoreria.efectos` x `fraccion`, por
--   estado, y los totales. `cobrado` y `pendiente` NO cambian; los totales son
--   la suma de las columnas ya redondeadas al centimo.
-- v_seguimiento_certificacion (R18): por certificacion, sus facturas (N:M),
--   lo facturado y lo cobrado de ESAS facturas, `factura_compartida` (alguna
--   de sus facturas es de mas de una certificacion: no sumar lo cobrado entre
--   certificaciones) y el estado, con la PRECEDENCIA de
--   `etl_sigrid/domain/ventas.py::estado_seguimiento`. F-169 (R10, D3): con lo
--   agrupado: `cobrado` y `pendiente` son los TOTALES de `v_factura_cobro`,
--   `emitido` su suma y `num_efectos` cuenta tambien los agrupados (si no, una
--   factura cobrada entera por AGR seguiria FACTURADA_SIN_EFECTO). El CASE no
--   cambia.
-- v_contraste_certificado_obra (R19 de F-040) YA NO SE CREA (F-175, D6): leia
--   la venta real «con coeficientes» de la caja, que F-175 retira (la venta ya
--   va en PEC). El contraste de todas las obras es `ventas.contraste_obra`
--   (F-160). Se queda su borrado (con `IF EXISTS`) para que no sobreviva en una base
--   que aun la tenga (`tesoreria/00_setup.sql` tambien la tira, antes).
--
-- Lee de: ventas.facturas, ventas.certificaciones, ventas.certificacion_factura,
--         ventas.cobro_agrupado_factura (F-169) y tesoreria.efectos.
-- Escribe en: las dos vistas.
-- ============================================================================

DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra CASCADE;
DROP VIEW IF EXISTS ventas.v_seguimiento_certificacion CASCADE;
DROP VIEW IF EXISTS ventas.v_factura_cobro CASCADE;

CREATE VIEW ventas.v_factura_cobro AS
WITH cobros AS (
    SELECT
        e.documento_id                                      AS factura_id,
        SUM(e.importe)                                      AS emitido,
        SUM(e.importe) FILTER (WHERE e.estado_tesoreria = 'REALIZADO') AS cobrado,
        SUM(e.importe) FILTER (WHERE e.estado_tesoreria = 'PREVISTO') AS pendiente,
        count(*)                                            AS num_efectos,
        max(e.fecha_real) FILTER (WHERE e.estado_tesoreria = 'REALIZADO') AS ultima_fecha_cobro
    FROM tesoreria.efectos e
    WHERE e.sentido = 'COBRO' AND e.estado_tesoreria <> 'BAJA'
    GROUP BY e.documento_id
)
, agrupado AS (
    -- F-169 (R9): lo de un AGR o DIV sin documento que llega a la factura
    SELECT
        a.factura_id                                        AS factura_id,
        SUM(e.importe * a.fraccion) FILTER (WHERE e.estado_tesoreria = 'REALIZADO') AS cobrado,
        SUM(e.importe * a.fraccion) FILTER (WHERE e.estado_tesoreria = 'PREVISTO') AS pendiente,
        count(*)                                            AS num_efectos
    FROM ventas.cobro_agrupado_factura a
    JOIN tesoreria.efectos e ON e.efecto_id = a.efecto_id
    WHERE a.factura_id IS NOT NULL AND e.sentido = 'COBRO' AND e.estado_tesoreria <> 'BAJA'
    GROUP BY a.factura_id
)
SELECT
    f.factura_id                                            AS factura_id,
    COALESCE(c.emitido, 0)::NUMERIC(18, 2)                  AS emitido,
    COALESCE(c.cobrado, 0)::NUMERIC(18, 2)                  AS cobrado,
    COALESCE(c.pendiente, 0)::NUMERIC(18, 2)                AS pendiente,
    COALESCE(c.num_efectos, 0)                              AS num_efectos,
    c.ultima_fecha_cobro                                    AS ultima_fecha_cobro,
    COALESCE(g.cobrado, 0)::NUMERIC(18, 2)                  AS cobrado_agrupado,
    COALESCE(g.pendiente, 0)::NUMERIC(18, 2)                AS pendiente_agrupado,
    COALESCE(g.num_efectos, 0)                              AS num_efectos_agrupados,
    (COALESCE(c.cobrado, 0)::NUMERIC(18, 2) + COALESCE(g.cobrado, 0)::NUMERIC(18, 2)) AS cobrado_total,
    (COALESCE(c.pendiente, 0)::NUMERIC(18, 2) + COALESCE(g.pendiente, 0)::NUMERIC(18, 2)) AS pendiente_total
FROM ventas.facturas f
LEFT JOIN cobros c ON c.factura_id = f.factura_id
LEFT JOIN agrupado g ON g.factura_id = f.factura_id;

COMMENT ON VIEW ventas.v_factura_cobro IS
'F-040. Una fila por factura de venta: lo emitido, cobrado (REALIZADO) y pendiente (PREVISTO) de sus efectos de COBRO de tesoreria.efectos (documento_id = factura), el numero de efectos y el ultimo cobro. BAJA no suma (R-TESORERIA-ESTADO). F-169: al final, lo cobrado y pendiente por un AGR o DIV sin documento propio que llega a la factura por raw.cypcyp (ventas.cobro_agrupado_factura, importe x fraccion), su numero de efectos y los totales (cobrado_total, pendiente_total). cobrado y pendiente no cambian.';

CREATE VIEW ventas.v_seguimiento_certificacion AS
WITH facturas_compartidas AS (
    SELECT cf.factura_id, count(*) AS num_certificaciones
    FROM ventas.certificacion_factura cf
    GROUP BY cf.factura_id
)
, por_certificacion AS (
    SELECT
        cf.certificacion_id,
        count(*)                                            AS num_facturas,
        SUM(f.base)                                         AS facturado,
        -- F-169 (R10, D3): con lo agrupado, por los totales de v_factura_cobro
        SUM(c.emitido + c.cobrado_agrupado + c.pendiente_agrupado) AS emitido,
        SUM(c.cobrado_total)                                AS cobrado,
        SUM(c.pendiente_total)                              AS pendiente,
        SUM(c.num_efectos + c.num_efectos_agrupados)        AS num_efectos,
        bool_or(fc.num_certificaciones > 1)                 AS factura_compartida
    FROM ventas.certificacion_factura cf
    JOIN ventas.facturas f ON f.factura_id = cf.factura_id
    JOIN ventas.v_factura_cobro c ON c.factura_id = cf.factura_id
    JOIN facturas_compartidas fc ON fc.factura_id = cf.factura_id
    GROUP BY cf.certificacion_id
)
SELECT
    k.certificacion_id                                      AS certificacion_id,
    COALESCE(p.num_facturas, 0)                             AS num_facturas,
    COALESCE(p.facturado, 0)::NUMERIC(18, 2)                AS facturado,
    COALESCE(p.emitido, 0)::NUMERIC(18, 2)                  AS emitido,
    COALESCE(p.cobrado, 0)::NUMERIC(18, 2)                  AS cobrado,
    COALESCE(p.pendiente, 0)::NUMERIC(18, 2)                AS pendiente,
    COALESCE(p.factura_compartida, FALSE)                   AS factura_compartida,
    CASE WHEN NOT k.cuenta THEN 'BORRADOR'
         WHEN COALESCE(p.num_facturas, 0) = 0 THEN 'SIN_FACTURA'
         WHEN COALESCE(p.num_efectos, 0) = 0 THEN 'FACTURADA_SIN_EFECTO'
         WHEN COALESCE(p.cobrado, 0) <= 0 THEN 'PENDIENTE_COBRO'
         WHEN COALESCE(p.cobrado, 0) < COALESCE(p.emitido, 0) - 0.01 THEN 'COBRADA_PARCIAL'
         ELSE 'COBRADA' END AS estado_seguimiento
FROM ventas.certificaciones k
LEFT JOIN por_certificacion p ON p.certificacion_id = k.certificacion_id;

COMMENT ON VIEW ventas.v_seguimiento_certificacion IS
'F-040. Una fila por certificacion: cuantas facturas tiene (cerprodes, N:M), lo facturado (base) y lo emitido, cobrado y pendiente de esas facturas (v_factura_cobro), factura_compartida (alguna factura es de mas de una certificacion: no sumar lo cobrado entre certificaciones) y estado_seguimiento: BORRADOR, SIN_FACTURA, FACTURADA_SIN_EFECTO, PENDIENTE_COBRO, COBRADA_PARCIAL o COBRADA (a menos de 0,01 de lo emitido). F-169: emitido, cobrado, pendiente y el numero de efectos incluyen lo cobrado por AGR y DIV atribuido a las facturas (los totales de v_factura_cobro).';
