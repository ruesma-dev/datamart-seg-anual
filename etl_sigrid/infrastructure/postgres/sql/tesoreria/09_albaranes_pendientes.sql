-- etl_sigrid/infrastructure/postgres/sql/tesoreria/09_albaranes_pendientes.sql
-- ============================================================================
-- F-150 · SCHEMA tesoreria (9/9): LOS ALBARANES PENDIENTES DE FACTURAR, NETOS
-- POR PROVEEDOR (N11, R33-R35)
--
-- QUE ES: lo que de verdad queda por facturar de los albaranes de cada obra de
-- la receta (el paso 7, H20 y H27). `compras.v_pbi_albaranes_sin_facturar` suma
-- solo las lineas con pendiente > 0 (56,9 M EUR en las 21 obras el 29-10), pero
-- 48,2 de esos millones ya estan SOBREFACTURADOS al mismo proveedor en otras
-- lineas (pendiente < 0): lo real es el NETO por (obra, proveedor), con suelo 0
-- (8,76 M EUR). No es caja: es el ingrediente que la receta fecha con H20 y
-- descarta con H27.
--
-- LOS PASOS, en una transaccion (este fichero entero):
--   1. `_alb_obra`: el universo, las obras de `tesoreria.devengo_corte_obra` en
--      COSTE (su empresa, su clave y su ultimo cierre).
--   2. `_alb_linea`: cada linea de albaran (`raw.dcapro`) de esas obras con
--      serie AC o PROF (`SERIES_ALBARAN_PENDIENTE` del dominio), su proveedor,
--      su contrato (el de cabecera y, si no, el de la linea), su fecha y su
--      pendiente de facturar con la formula de `compras/01_documentos.sql`
--      COPIADA letra a letra (un test compara el texto). Fuera las lineas sin
--      pendiente y las de `R-ALBARAN-ABSURDO` (|importe| o |pendiente| >= 1e8,
--      `UMBRAL_IMPORTE_ABSURDO`). Lee `raw` y no `compras`: `compras` se
--      construye DESPUES de `tesoreria` y daria el pendiente de la vispera.
--   3. `_alb_fifo`: FIFO (`neto_fifo` del dominio). Por (obra, proveedor), lo
--      sobrefacturado (Σ |negativos|) compensa las positivas empezando por la
--      mas antigua (orden fecha, linea). Sin proveedor no compensa nada.
--   4. `TRUNCATE` + `INSERT` agrupando por (obra, proveedor, contrato, mes):
--      bruto, sobrefacturado, compensado y neto; la antiguedad en meses hasta el
--      mes del build (sin fecha, NULL) y `tras_cierre` (mes posterior al ultimo
--      cierre, o la obra sin cierre: ya es devengo pendiente).
--   5. Guarda (R35): por (obra, proveedor), Σ neto = max(0, Σ bruto - Σ
--      sobrefacturado) (sin proveedor, Σ bruto), y ninguna linea con lo
--      compensado fuera de [0, bruto]. Si no, falla con el recuento: la
--      transaccion se deshace y quedan las filas de ayer.
--
-- F-177 (2026-12-25) · LAS PREVISIONES Y LAS REIMPUTACIONES NO SON PENDIENTE DE
-- FACTURAR (R15-R19; D3, D4 y D5 del humano). Cada linea lleva su CLASE
-- (`stg.fn_clase_albaran(a.entref)`, el unico punto de la regla):
--   · REIMPUTACION (la referencia contiene IMPU): mueve coste entre obras o
--     partidas. Ni es pendiente ni es caja: no entra en `_alb_linea`.
--   · PREVISION (contiene PREV): coste YA contado en el cierre, sin factura y
--     sin pagar (en la 0696, 303 de 372 partidas cuadran al euro con ella
--     dentro). Va a SU tabla, `tesoreria.previsiones_vivas_neto`, el
--     ingrediente de H31: si se quitara sin sustituto, 5,16 M EUR de pagos de
--     21 obras desaparecerian de la caja (2026-12-25).
--   · NORMAL: lo de siempre, en `tesoreria.albaranes_pendientes_neto`.
-- El FIFO parte por (obra, proveedor, CLASE): cada clase compensa solo con la
-- suya (`neto_fifo_por_clase` del dominio), asi que las anulaciones de una
-- prevision no pagan albaranes reales (D4-a: 5,063 M EUR de albaranes frente a
-- 4,817 con el FIFO conjunto). Las dos tablas se vacian y se llenan en esta
-- misma transaccion, y la guarda del paso 5 mira las dos.
--
-- Lee de: raw.dcapro, raw.dca, raw.con, tesoreria.devengo_corte_obra y la
-- funcion stg.fn_clase_albaran.
-- Escribe en: tesoreria.albaranes_pendientes_neto, tesoreria.previsiones_vivas_neto.
-- ============================================================================

-- Guarda de entrada: sin sus fuentes, falla antes de vaciar nada. F-177 (R19):
-- tambien sin la funcion de la clase (la crea `build_stg`).
DO $$
BEGIN
    IF to_regclass('raw.dca') IS NULL
       OR to_regclass('raw.dcapro') IS NULL
       OR to_regclass('raw.con') IS NULL
       OR to_regclass('tesoreria.devengo_corte_obra') IS NULL
       OR to_regprocedure('stg.fn_clase_albaran(text)') IS NULL THEN
        RAISE EXCEPTION 'albaranes_pendientes: falta una fuente (raw.dca, raw.dcapro, raw.con, tesoreria.devengo_corte_obra o stg.fn_clase_albaran)';
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 1 · el universo: las obras de la receta
-- ---------------------------------------------------------------------------
CREATE TEMP TABLE _alb_obra ON COMMIT DROP AS
SELECT k.obra_id, k.empresa_id, k.clave_obra, k.mes_ultimo_cierre
FROM tesoreria.devengo_corte_obra k WHERE k.concepto = 'COSTE';
ANALYZE _alb_obra;

-- ---------------------------------------------------------------------------
-- 2 · las lineas con pendiente de facturar
-- ---------------------------------------------------------------------------
CREATE TEMP TABLE _alb_linea ON COMMIT DROP AS
SELECT x.linea_id, x.obra_id, x.proveedor_id, x.contrato_id, x.fecha, x.pendiente,
       x.clase
FROM (
  SELECT x0.linea_id, x0.obra_id, x0.proveedor_id, x0.contrato_id, x0.fecha,
         x0.tot, x0.importe_pendiente_facturar AS pendiente, x0.clase
  FROM (
    SELECT
        l.ide                                   AS linea_id,
        o.obra_id                               AS obra_id,
        NULLIF(a.entide, 0)                     AS proveedor_id,
        COALESCE(NULLIF(a.ctride, 0), CASE WHEN l.docoritip = 44 THEN NULLIF(l.docoriide, 0) END) AS contrato_id,
        tesoreria.fn_fecha(c.fec)               AS fecha,
        -- F-177 (R15): la clase del albaran, del unico punto de la regla.
        stg.fn_clase_albaran(a.entref)          AS clase,
        COALESCE(l.tot, 0)                      AS tot,
        -- COPIA de `importe_pendiente_facturar` de `compras/01_documentos.sql`.
        CASE
            WHEN COALESCE(l.can, 0) = 0 THEN
                CASE WHEN COALESCE(l.canfac, 0) <> 0 THEN 0::NUMERIC(18,2)
                     ELSE COALESCE(l.tot, 0)::NUMERIC(18,2) END
            ELSE
                ROUND((COALESCE(l.tot, 0)
                       * (1 - COALESCE(l.canfac, 0) / l.can))::NUMERIC, 2)
        END                                     AS importe_pendiente_facturar
    FROM raw.dcapro l
    JOIN raw.dca a ON a.ide = l.docide
    JOIN raw.con c ON c.ide = a.ide
    JOIN _alb_obra o ON o.obra_id = NULLIF(l.obride, 0)
    WHERE tesoreria.fn_serie(c.cod) IN ('AC', 'PROF')
  ) x0
) x
WHERE x.pendiente <> 0
  AND abs(x.tot) < 1e8
  AND abs(x.pendiente) < 1e8
  -- F-177 (R15, D5): una reimputacion no es pendiente ni caja.
  AND x.clase <> 'REIMPUTACION';
ANALYZE _alb_linea;

-- ---------------------------------------------------------------------------
-- 3 · FIFO: lo sobrefacturado compensa primero lo mas antiguo, DENTRO de cada
--     clase (F-177, R15, D4-a): las dos ventanas parten tambien por `clase`.
-- ---------------------------------------------------------------------------
CREATE TEMP TABLE _alb_fifo ON COMMIT DROP AS
SELECT
    y.linea_id,
    y.obra_id,
    y.proveedor_id,
    y.contrato_id,
    y.fecha,
    y.clase,
    y.pendiente,
    GREATEST(y.pendiente, 0) AS bruto,
    GREATEST(-y.pendiente, 0) AS sobrefacturado,
    CASE WHEN y.pendiente > 0 THEN LEAST(y.pendiente, GREATEST(0, y.a_compensar - (y.acumulado - y.pendiente))) ELSE 0 END AS compensado
FROM (
    SELECT
        x.*,
        CASE WHEN x.proveedor_id IS NULL THEN 0 ELSE SUM(GREATEST(-x.pendiente, 0)) OVER (PARTITION BY x.obra_id, x.proveedor_id, x.clase) END AS a_compensar,
        SUM(GREATEST(x.pendiente, 0)) OVER (PARTITION BY x.obra_id, x.proveedor_id, x.clase ORDER BY x.fecha NULLS FIRST, x.linea_id) AS acumulado
    FROM _alb_linea x
) y;
ANALYZE _alb_fifo;

-- ---------------------------------------------------------------------------
-- 4 · las dos tablas: por (obra, proveedor, contrato, mes del albaran). La de
--     albaranes, solo con las lineas NORMAL (R16); la de previsiones, con las
--     PREVISION (R17), las mismas cuentas con sus nombres.
-- ---------------------------------------------------------------------------
TRUNCATE tesoreria.albaranes_pendientes_neto;

INSERT INTO tesoreria.albaranes_pendientes_neto (
    obra_id, empresa_id, clave_obra, proveedor_id, contrato_id, mes_albaran,
    importe_pendiente_bruto, importe_sobrefacturado, importe_compensado,
    importe_pendiente_neto, meses_antiguedad, tras_cierre
)
SELECT
    f.obra_id                                       AS obra_id,
    o.empresa_id                                    AS empresa_id,
    o.clave_obra                                    AS clave_obra,
    f.proveedor_id                                  AS proveedor_id,
    f.contrato_id                                   AS contrato_id,
    date_trunc('month', f.fecha)::DATE AS mes_albaran,
    SUM(f.bruto)                                    AS importe_pendiente_bruto,
    SUM(f.sobrefacturado)                           AS importe_sobrefacturado,
    SUM(f.compensado)                               AS importe_compensado,
    SUM(f.bruto - f.compensado) AS importe_pendiente_neto,
    (date_part('year', age(date_trunc('month', CURRENT_DATE), date_trunc('month', f.fecha))) * 12 + date_part('month', age(date_trunc('month', CURRENT_DATE), date_trunc('month', f.fecha))))::INTEGER AS meses_antiguedad,
    COALESCE(o.mes_ultimo_cierre IS NULL OR date_trunc('month', f.fecha)::DATE > o.mes_ultimo_cierre, FALSE) AS tras_cierre
FROM _alb_fifo f
JOIN _alb_obra o ON o.obra_id = f.obra_id
WHERE f.clase = 'NORMAL'
GROUP BY f.obra_id, o.empresa_id, o.clave_obra, f.proveedor_id, f.contrato_id,
         date_trunc('month', f.fecha), o.mes_ultimo_cierre
HAVING SUM(f.bruto) > 0 OR SUM(f.sobrefacturado) > 0;

TRUNCATE tesoreria.previsiones_vivas_neto;

INSERT INTO tesoreria.previsiones_vivas_neto (
    obra_id, empresa_id, clave_obra, proveedor_id, contrato_id, mes_prevision,
    importe_previsto, importe_anulado, importe_compensado,
    importe_prevision_neta, meses_antiguedad, tras_cierre
)
SELECT
    f.obra_id                                       AS obra_id,
    o.empresa_id                                    AS empresa_id,
    o.clave_obra                                    AS clave_obra,
    f.proveedor_id                                  AS proveedor_id,
    f.contrato_id                                   AS contrato_id,
    date_trunc('month', f.fecha)::DATE AS mes_prevision,
    SUM(f.bruto)                                    AS importe_previsto,
    SUM(f.sobrefacturado)                           AS importe_anulado,
    SUM(f.compensado)                               AS importe_compensado,
    SUM(f.bruto - f.compensado) AS importe_prevision_neta,
    (date_part('year', age(date_trunc('month', CURRENT_DATE), date_trunc('month', f.fecha))) * 12 + date_part('month', age(date_trunc('month', CURRENT_DATE), date_trunc('month', f.fecha))))::INTEGER AS meses_antiguedad,
    COALESCE(o.mes_ultimo_cierre IS NULL OR date_trunc('month', f.fecha)::DATE > o.mes_ultimo_cierre, FALSE) AS tras_cierre
FROM _alb_fifo f
JOIN _alb_obra o ON o.obra_id = f.obra_id
WHERE f.clase = 'PREVISION'
GROUP BY f.obra_id, o.empresa_id, o.clave_obra, f.proveedor_id, f.contrato_id,
         date_trunc('month', f.fecha), o.mes_ultimo_cierre
HAVING SUM(f.bruto) > 0 OR SUM(f.sobrefacturado) > 0;

-- ---------------------------------------------------------------------------
-- 5 · guarda (R35; F-177, R18): en CADA tabla, el neto por proveedor es
--     max(0, bruto - sobrefacturado). Con el FIFO por clase se cumple en las
--     dos; con el conjunto, no.
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    n_pares_albaranes   INTEGER;
    n_pares_previsiones INTEGER;
    n_lineas            INTEGER;
BEGIN
    SELECT count(*) FILTER (WHERE p.tabla = 'albaranes'),
           count(*) FILTER (WHERE p.tabla = 'previsiones')
      INTO n_pares_albaranes, n_pares_previsiones
      FROM (
        SELECT 'albaranes' AS tabla, t.obra_id, t.proveedor_id,
               SUM(t.importe_pendiente_neto) AS neto,
               SUM(t.importe_pendiente_bruto) AS bruto,
               SUM(t.importe_sobrefacturado) AS sobrefacturado
          FROM tesoreria.albaranes_pendientes_neto t
         GROUP BY t.obra_id, t.proveedor_id
        UNION ALL
        SELECT 'previsiones' AS tabla, t.obra_id, t.proveedor_id,
               SUM(t.importe_prevision_neta) AS neto,
               SUM(t.importe_previsto) AS bruto,
               SUM(t.importe_anulado) AS sobrefacturado
          FROM tesoreria.previsiones_vivas_neto t
         GROUP BY t.obra_id, t.proveedor_id
      ) p
     WHERE p.neto <> CASE WHEN p.proveedor_id IS NULL THEN p.bruto ELSE GREATEST(0, p.bruto - p.sobrefacturado) END;
    SELECT count(*) INTO n_lineas
      FROM _alb_fifo f
     WHERE f.compensado < 0 OR f.compensado > f.bruto;
    IF n_pares_albaranes > 0 OR n_pares_previsiones > 0 OR n_lineas > 0 THEN
        RAISE EXCEPTION 'albaranes_pendientes: % pares (obra, proveedor) de albaranes y % de previsiones con el neto distinto de max(0, bruto - sobrefacturado) y % lineas con lo compensado fuera de [0, bruto]', n_pares_albaranes, n_pares_previsiones, n_lineas;
    END IF;
END $$;

COMMENT ON TABLE tesoreria.albaranes_pendientes_neto IS
'F-150. Los albaranes y proformas (series AC y PROF) pendientes de facturar de las obras de la receta (las de devengo_corte_obra), desde F-177 solo de clase NORMAL (las previsiones van a previsiones_vivas_neto y las reimputaciones, fuera), NETOS por proveedor: por (obra, proveedor), lo sobrefacturado (lineas con pendiente < 0) compensa primero las entregas mas antiguas (FIFO) y el residuo sobrefacturado no se publica como negativo (suelo 0). Pendiente con la formula de compras.albaran_lineas, sin las lineas de R-ALBARAN-ABSURDO. Por fila: bruto (lineas > 0), sobrefacturado, compensado y neto = bruto - compensado, sin IVA; meses_antiguedad hasta el mes del build (para H27) y tras_cierre (mes posterior al ultimo cierre: ya es devengo pendiente). Sin proveedor, la linea no compensa. No es caja. Clave: obra_id, proveedor_id, contrato_id, mes_albaran (NULLS NOT DISTINCT).';

COMMENT ON TABLE tesoreria.previsiones_vivas_neto IS
'F-177. Las previsiones de coste vivas (albaranes y proformas AC y PROF de clase PREVISION: la referencia contiene PREV) de las obras de la receta, NETAS por proveedor con el mismo FIFO que los albaranes pero solo entre previsiones: las anulaciones (lineas con pendiente < 0) compensan primero las previsiones mas antiguas y el residuo anulado de mas no se publica como negativo (suelo 0). Es coste YA contado en el cierre, sin factura y sin pagar: el ingrediente de H31 en el paso 7 de la receta, no un albaran pendiente. Por fila: importe_previsto (lineas > 0), importe_anulado, importe_compensado e importe_prevision_neta = previsto - compensado, sin IVA; meses_antiguedad hasta el mes del build (para H27) y tras_cierre (mes posterior al ultimo cierre). Sin proveedor, la linea no compensa. No es caja. Clave: obra_id, proveedor_id, contrato_id, mes_prevision (NULLS NOT DISTINCT).';
