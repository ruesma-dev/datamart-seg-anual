-- etl_sigrid/infrastructure/postgres/sql/compras/03_views.sql
-- ============================================================================
-- Vistas de negocio del módulo compras (Tanda C2).
--
--   compras.v_pbi_contrato_consumo       → ¿el contrato se agota?
--   compras.v_pbi_proveedor_obra         → proveedores por obra / año
--   compras.v_pbi_albaranes_sin_facturar → operativa de pendientes
--   compras.v_pbi_partida_coste          → coste incurrido por partida
--   compras.v_previsiones_vivas          → previsiones de coste sin anular (F-177)
--
-- Todos los importes SIN IVA. Los ABONOS restan (signo natural).
--
-- LA EMPRESA Y LA CLAVE DE LA OBRA (F-102). Las cuatro vistas acaban en
-- `empresa_id` y `clave_obra` ('<empresa>-<codigo>'), tomadas de
-- `maestro.v_obra_fichas` por `obra_id` con LEFT JOIN: NULL si la fila no tiene
-- obra, y sin cambiar el grano (la vista tiene una fila por `obra_id`). Cada
-- `obra_id` es la ficha de la empresa del documento, y aqui se queda asi: las
-- obras son POR EMPRESA y no se consolidan, asi que NO se publica la ficha de
-- Ruesma, que sumaria las facturas de la UTE en la obra de Ruesma. Agregar por
-- `codigo_obra` mezcla empresas; se agrega por `clave_obra`. La vista de fichas
-- lee solo `raw` y no se dropea nunca, asi que `build_compras` no gana
-- dependencia de `build_maestros` (patron de F-094).
--
-- LAS PREVISIONES Y LAS REIMPUTACIONES NO SON PENDIENTE DE FACTURAR (F-177).
-- Criterio literal de Control de Costes (glosario, terminos 4, 26 y 34): una
-- PREVISION (`clase_albaran`, la referencia contiene PREV) es coste del cierre
-- que aun no tiene documento real y se anula en el cierre siguiente; una
-- REIMPUTACION (contiene IMPU) mueve coste entre obras o partidas. La vista sin
-- facturar y el pendiente del consumo de contrato solo cuentan las NORMAL (el
-- 2026-12-25: 27,8 de 300,9 M EUR). Lo albaranado, lo consumido y el coste
-- incurrido (`v_pbi_partida_coste`, `v_pbi_proveedor_obra`) siguen contando las
-- tres clases. Lo que queda de las previsiones, por obra y proveedor, en
-- `v_previsiones_vivas`.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- CONSUMO DE CONTRATO
--   contratado        = suma de líneas del contrato
--   albaranado        = líneas de albaranes serie AC del contrato
--   certificado_prof  = líneas de proformas (PROF) del contrato
--   consumido         = albaranado + certificado + facturado directo
--   facturado         = facturas cuyo origen (línea de albarán o contrato)
--                       pertenece al contrato
--   pendiente_facturar= importe albaranado aún no facturado (via canfac)
--   disponible        = contratado − consumido
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW compras.v_pbi_contrato_consumo AS
WITH lineas_alb AS (
    SELECT
        COALESCE(a.contrato_id, l.contrato_id_linea) AS contrato_id,
        a.tipo_documento,
        SUM(l.importe)                      AS importe,
        -- F-177 (R10): solo las NORMAL son pendiente de facturar.
        SUM(l.importe_pendiente_facturar) FILTER (WHERE a.clase_albaran = 'NORMAL')
                                            AS pendiente_facturar
    FROM compras.albaran_lineas l
    JOIN compras.albaranes a ON a.albaran_id = l.albaran_id
    WHERE COALESCE(a.contrato_id, l.contrato_id_linea) IS NOT NULL
    GROUP BY 1, 2
),
alb_pivot AS (
    SELECT
        contrato_id,
        SUM(importe) FILTER (WHERE tipo_documento = 'ALBARAN')  AS albaranado,
        SUM(importe) FILTER (WHERE tipo_documento = 'PROFORMA') AS certificado_proforma,
        SUM(importe) FILTER (WHERE tipo_documento NOT IN ('ALBARAN', 'PROFORMA')) AS otros_docs,
        SUM(pendiente_facturar)                                 AS pendiente_facturar
    FROM lineas_alb
    GROUP BY contrato_id
),
fact_por_ctr AS (
    -- Facturado imputable al contrato: via albarán origen o directo (44)
    SELECT
        COALESCE(fl.contrato_id_directo, alb.contrato_id,
                 alb_l.contrato_id_linea)  AS contrato_id,
        SUM(fl.importe)                    AS facturado,
        SUM(fl.importe) FILTER (WHERE fl.contrato_id_directo IS NOT NULL)
                                           AS facturado_directo
    FROM compras.factura_lineas fl
    LEFT JOIN compras.albaran_lineas alb_l ON alb_l.linea_id = fl.albaran_linea_id
    LEFT JOIN compras.albaranes alb        ON alb.albaran_id = alb_l.albaran_id
    WHERE COALESCE(fl.contrato_id_directo, alb.contrato_id,
                   alb_l.contrato_id_linea) IS NOT NULL
    GROUP BY 1
),
contratado AS (
    SELECT contrato_id, SUM(importe) AS contratado
    FROM compras.contrato_lineas
    GROUP BY contrato_id
)
SELECT
    c.contrato_id,
    c.codigo_contrato,
    c.serie,
    c.fecha,
    c.obra_id,
    c.codigo_obra,
    c.nombre_obra,
    c.proveedor_id,
    c.proveedor_nombre,
    c.proveedor_cif,
    COALESCE(ct.contratado, 0)                       AS importe_contratado,
    COALESCE(ap.albaranado, 0)                       AS importe_albaranado,
    COALESCE(ap.certificado_proforma, 0)             AS importe_certificado_proforma,
    COALESCE(fc.facturado, 0)                        AS importe_facturado,
    COALESCE(fc.facturado_directo, 0)                AS importe_facturado_directo,
    COALESCE(ap.pendiente_facturar, 0)               AS importe_albaranado_sin_facturar,
    -- Consumo total del contrato: lo servido (AC + PROF + otros docs tip14)
    -- más lo facturado directamente contra contrato (sin pasar por albarán).
    COALESCE(ap.albaranado, 0) + COALESCE(ap.certificado_proforma, 0)
      + COALESCE(ap.otros_docs, 0) + COALESCE(fc.facturado_directo, 0)
                                                     AS importe_consumido,
    COALESCE(ct.contratado, 0)
      - (COALESCE(ap.albaranado, 0) + COALESCE(ap.certificado_proforma, 0)
         + COALESCE(ap.otros_docs, 0) + COALESCE(fc.facturado_directo, 0))
                                                     AS importe_disponible,
    CASE WHEN COALESCE(ct.contratado, 0) <> 0 THEN
        ROUND((COALESCE(ap.albaranado, 0) + COALESCE(ap.certificado_proforma, 0)
               + COALESCE(ap.otros_docs, 0) + COALESCE(fc.facturado_directo, 0))
              / ct.contratado * 100, 2)
    END                                              AS pct_consumido,
    fo.empresa_id                                    AS empresa_id,
    fo.clave_obra                                    AS clave_obra
FROM compras.contratos c
LEFT JOIN contratado   ct ON ct.contrato_id = c.contrato_id
LEFT JOIN alb_pivot    ap ON ap.contrato_id = c.contrato_id
LEFT JOIN fact_por_ctr fc ON fc.contrato_id = c.contrato_id
LEFT JOIN maestro.v_obra_fichas fo ON fo.obra_id = c.obra_id;

COMMENT ON VIEW compras.v_pbi_contrato_consumo IS
'Consumo por contrato de compra (Tanda C2). pct_consumido cerca de 100 = '
'contrato agotándose. importe_albaranado_sin_facturar sale de dcapro.canfac '
'(pendiente = tot × (1 − canfac/can)) y, desde F-177, solo de los albaranes '
'NORMAL (sin previsiones ni reimputaciones); lo albaranado y lo consumido '
'cuentan las tres clases. Importes sin IVA.';

-- ---------------------------------------------------------------------------
-- PROVEEDORES POR OBRA / AÑO
-- ---------------------------------------------------------------------------
-- La empresa y la clave (F-102) se cuelgan con un LEFT JOIN a
-- `maestro.v_obra_fichas` por `obra_id` ANTES de agregar, y se agrupan con el
-- resto. No cambia el grano: la vista de fichas tiene UNA fila por `obra_id`,
-- asi que ni multiplica lineas ni parte grupos (las dos columnas dependen solo
-- de `obra_id`). Medido en solo lectura el 2026-09-23: 45.185 filas antes y
-- despues. Se une antes y no sobre el agregado porque el `GROUP BY` tiene que
-- quedar en el nivel 0, que es donde la puerta de F-006 comprueba que la clave
-- de negocio cabe en el (`test_f006_r2_la_clave_de_negocio_cabe_en_el_group_by`).
CREATE OR REPLACE VIEW compras.v_pbi_proveedor_obra AS
SELECT
    l.obra_id,
    l.codigo_obra,
    l.proveedor_id,
    l.proveedor_nombre,
    l.proveedor_cif,
    l.anio,
    SUM(l.importe) FILTER (WHERE l.tipo_doc IN ('FACTURA', 'ABONO'))
                                            AS facturado,
    SUM(l.importe) FILTER (WHERE l.tipo_doc = 'ALBARAN')
                                            AS albaranado,
    SUM(l.importe) FILTER (WHERE l.tipo_doc = 'PROFORMA')
                                            AS certificado_proforma,
    SUM(l.importe) FILTER (WHERE l.tipo_doc = 'CONTRATO')
                                            AS contratado,
    COUNT(DISTINCT l.documento_id) FILTER (WHERE l.tipo_doc IN ('FACTURA', 'ABONO'))
                                            AS num_facturas,
    COUNT(DISTINCT l.documento_id) FILTER (WHERE l.tipo_doc IN ('ALBARAN', 'PROFORMA'))
                                            AS num_albaranes,
    COUNT(DISTINCT l.contrato_id)           AS num_contratos,
    fo.empresa_id                           AS empresa_id,
    fo.clave_obra                           AS clave_obra
FROM compras.fact_compras_linea l
LEFT JOIN maestro.v_obra_fichas fo ON fo.obra_id = l.obra_id
WHERE l.proveedor_id IS NOT NULL
GROUP BY l.obra_id, l.codigo_obra, l.proveedor_id, l.proveedor_nombre,
         l.proveedor_cif, l.anio, fo.empresa_id, fo.clave_obra;

COMMENT ON VIEW compras.v_pbi_proveedor_obra IS
'Agregado proveedor × obra × año (Tanda C2). "Proveedores con más facturación '
'de la obra X en el año Y": filtrar y ordenar por facturado DESC. '
'Los abonos restan del facturado. Importes sin IVA.';

-- ---------------------------------------------------------------------------
-- ALBARANES SIN FACTURAR (operativa)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW compras.v_pbi_albaranes_sin_facturar AS
SELECT
    a.albaran_id,
    a.codigo_albaran,
    a.serie,
    a.tipo_documento,
    a.fecha,
    a.proveedor_id,
    a.proveedor_nombre,
    a.proveedor_cif,
    a.contrato_id,
    ctr.codigo_contrato,
    l.obra_id,
    obr_con.cod                             AS codigo_obra,
    l.partida_id,
    l.linea_id,
    l.descripcion,
    l.cantidad,
    l.cantidad_facturada,
    l.importe,
    l.importe_pendiente_facturar,
    (CURRENT_DATE - a.fecha)                AS dias_desde_albaran,
    fo.empresa_id                           AS empresa_id,
    fo.clave_obra                           AS clave_obra
FROM compras.albaran_lineas l
JOIN compras.albaranes a  ON a.albaran_id = l.albaran_id
LEFT JOIN raw.con obr_con ON obr_con.ide = l.obra_id
LEFT JOIN compras.contratos ctr
       ON ctr.contrato_id = COALESCE(a.contrato_id, l.contrato_id_linea)
LEFT JOIN maestro.v_obra_fichas fo ON fo.obra_id = l.obra_id
WHERE l.importe_pendiente_facturar > 0
  AND a.tipo_documento IN ('ALBARAN', 'PROFORMA')
  AND a.clase_albaran = 'NORMAL';  -- F-177 (R9): ni previsiones ni reimputaciones

COMMENT ON VIEW compras.v_pbi_albaranes_sin_facturar IS
'Líneas de albarán/proforma con importe pendiente de facturar > 0 (Tanda C2). '
'Basado en dcapro.canfac. dias_desde_albaran para priorizar antigüedad. Desde '
'F-177 solo albaranes NORMAL: las previsiones (PREV) y las reimputaciones (IMPU) '
'no son pendiente de facturar (clase_albaran; las previsiones vivas, en '
'compras.v_previsiones_vivas).';

-- ---------------------------------------------------------------------------
-- COSTE INCURRIDO POR PARTIDA (albaranado + facturado)
-- ---------------------------------------------------------------------------
-- Tambien aqui la empresa y la clave (F-102) se unen ANTES de agregar y se
-- agrupan con el resto, por lo mismo y sin cambiar el grano: 118.415 filas
-- antes y despues (solo lectura, 2026-09-23).
CREATE OR REPLACE VIEW compras.v_pbi_partida_coste AS
SELECT
    f.obra_id,
    f.codigo_obra,
    f.partida_id,
    par.cod                                 AS codigo_partida,
    par.res                                 AS descripcion_partida,
    SUM(f.importe) FILTER (WHERE f.tipo_doc = 'ALBARAN')
                                            AS albaranado,
    SUM(f.importe) FILTER (WHERE f.tipo_doc = 'PROFORMA')
                                            AS certificado_proforma,
    SUM(f.importe) FILTER (WHERE f.tipo_doc IN ('FACTURA', 'ABONO'))
                                            AS facturado,
    SUM(f.importe) FILTER (WHERE f.tipo_doc = 'CONTRATO')
                                            AS contratado,
    COUNT(*) FILTER (WHERE f.tipo_doc IN ('ALBARAN', 'PROFORMA'))
                                            AS num_lineas_albaran,
    COUNT(*) FILTER (WHERE f.tipo_doc IN ('FACTURA', 'ABONO'))
                                            AS num_lineas_factura,
    fo.empresa_id                           AS empresa_id,
    fo.clave_obra                           AS clave_obra
FROM compras.fact_compras_linea f
LEFT JOIN raw.obrparpar par ON par.ide = f.partida_id
LEFT JOIN maestro.v_obra_fichas fo ON fo.obra_id = f.obra_id
WHERE f.partida_id IS NOT NULL
GROUP BY f.obra_id, f.codigo_obra, f.partida_id, par.cod, par.res,
         fo.empresa_id, fo.clave_obra;

COMMENT ON VIEW compras.v_pbi_partida_coste IS
'Coste incurrido por partida (Tanda C2): albaranado (AC), certificado (PROF) '
'y facturado (FR−AB), sin IVA. Comparable con el coste real del seguimiento.';

-- ---------------------------------------------------------------------------
-- PREVISIONES VIVAS (F-177, R11)
-- ---------------------------------------------------------------------------
-- Lo que queda de las previsiones de coste (`clase_albaran = 'PREVISION'`) por
-- (obra, proveedor): lo previsto (pendiente > 0), lo anulado (pendiente < 0, en
-- positivo) y la diferencia CON SIGNO. Una previsión viva NEGATIVA es que se ha
-- anulado de más (o a otro proveedor): una anomalía que se publica para verla.
-- Solo albaranes y proformas, sin las líneas de `R-ALBARAN-ABSURDO`. La empresa
-- y la clave (F-102) se unen ANTES de agregar, como en las demás.
CREATE OR REPLACE VIEW compras.v_previsiones_vivas AS
SELECT
    l.obra_id,
    obr_con.cod                             AS codigo_obra,
    a.proveedor_id,
    a.proveedor_nombre,
    SUM(GREATEST(l.importe_pendiente_facturar, 0))  AS importe_previsto,
    SUM(GREATEST(-l.importe_pendiente_facturar, 0)) AS importe_anulado,
    SUM(l.importe_pendiente_facturar)       AS importe_prevision_viva,
    COUNT(DISTINCT a.albaran_id)            AS num_albaranes,
    MIN(a.fecha)                            AS fecha_primera_prevision,
    MAX(a.fecha)                            AS fecha_ultima_prevision,
    (CURRENT_DATE - MAX(a.fecha))           AS dias_desde_ultima_prevision,
    fo.empresa_id                           AS empresa_id,
    fo.clave_obra                           AS clave_obra
FROM compras.albaran_lineas l
JOIN compras.albaranes a  ON a.albaran_id = l.albaran_id
LEFT JOIN raw.con obr_con ON obr_con.ide = l.obra_id
LEFT JOIN maestro.v_obra_fichas fo ON fo.obra_id = l.obra_id
WHERE a.clase_albaran = 'PREVISION'
  AND a.tipo_documento IN ('ALBARAN', 'PROFORMA')
  AND abs(l.importe) < 1e8
  AND abs(l.importe_pendiente_facturar) < 1e8
GROUP BY l.obra_id, obr_con.cod, a.proveedor_id, a.proveedor_nombre,
         fo.empresa_id, fo.clave_obra
HAVING round(SUM(l.importe_pendiente_facturar), 2) <> 0;

COMMENT ON VIEW compras.v_previsiones_vivas IS
'F-177. Las previsiones de coste vivas por (obra, proveedor): albaranes y '
'proformas con clase_albaran PREVISION (la referencia contiene PREV), sin las '
'lineas de R-ALBARAN-ABSURDO. importe_previsto = suma del pendiente > 0; '
'importe_anulado = suma de |pendiente < 0|; importe_prevision_viva = la '
'diferencia, CON SIGNO (negativa = anulado de mas). Solo pares con previsión '
'viva distinta de 0. Es coste YA contado en el cierre sin documento real: no es '
'pendiente de facturar. Sin IVA.';
