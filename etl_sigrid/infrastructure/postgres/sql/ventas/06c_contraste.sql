-- etl_sigrid/infrastructure/postgres/sql/ventas/06c_contraste.sql
-- ============================================================================
-- F-160 · EL CONTRASTE PRODUCIDO / CERTIFICADO / FACTURADO DE TODAS LAS OBRAS
-- y lo certificado fuera de coeficiente. Es el lado de ingresos que F-040 dejo
-- a medias (su `v_contraste_certificado_obra` cubre solo las obras de la caja y
-- NO se toca aqui, D6).
--
-- EL CRITERIO (Juan Romero, Control de Costes, 2026-12-10;
-- `docs/referencia/06_correos_coeficientes_iva_caja.md` §3):
--   * PRODUCIDO = la venta REAL (ambito 7) a origen, «Importe Origen», ya en
--     PEC: SIN ningun coeficiente. Suma de `importe_mes` de `mart`.
--   * CERTIFICADO = «ImpOri + coe»: el ambito 5 (CERTIFICACION) en su fase de
--     corte (la mayor >= 1 con total de obra distinto de 0, D3) por el
--     coeficiente del CONTRATO de cada partida (`raw.obrparpar.ctride` PROPIO,
--     sin herencia del capitulo, D11; `raw.obrctr.coestr`, la pestaña
--     «Coeficientes»), redondeado POR PARTIDA.
--   * Los DOCUMENTOS (certificaciones que cuentan: a cuenta + recargos de clase
--     0) van AL LADO, como medida de fiabilidad del ambito 5 (R11): SIN
--     retenciones ni IVA, es decir, base + RETESP (D2, confirmada por Control de
--     Costes el 2026-12-10); el RETESP, aparte.
--   * FACTURADO = `base` + RETESP de `ventas.facturas` de la obra y el contrato,
--     tambien sin retenciones (D15: el cierre de Control de Costes, base / 0,95).
-- El coeficiente es el de `ventas.fn_coeficiente_certificacion` (GG + BI
-- sumados, otros y baja en cascada, D14): NO es `coeficiente_contrato` de F-150
-- (eso lo corrige F-175, no aqui).
--
-- LEE `stg` y `mart` de la MISMA noche por POSICION en `run-all`, sin
-- declararlos en `depends_on` (patron de `06b`): un fallo de esas capas no deja
-- sin construir `ventas`; se leen sus tablas de la noche anterior y, si no
-- existen, la guarda de entrada para el sub-paso con su nombre ANTES de borrar
-- nada (R20). Son TABLAS: la consulta tarda minutos y una vista la repetiria en
-- cada pregunta del MCP.
--
-- PASOS (una transaccion; temporales `_con_*` con ON COMMIT DROP):
--   1. guarda de entrada (R20);
--   2. `_con_prod`: venta REAL por (obra, partida) y su ultimo mes (R2);
--   3. `_con_corte` y `_con_cert`: la fase de corte por obra y el ambito 5 de
--      cada partida en ella (R3);
--   4. `_con_ctr`: el coeficiente de cada contrato, UNA vez por contrato (R5);
--   5. `ventas.contraste_partida` (R1-R7);
--   6. `_con_doc` y `_con_fac`: documentos y facturado por (obra, contrato);
--   7. `_con_filas` y `_con_mayoritario`; `ventas.contraste_contrato` (R8-R16);
--   8. `ventas.contraste_obra` (R17); 9. las dos vistas de cobertura (R18).
--
-- Importes NUMERIC(18, 2) y coeficientes NUMERIC(12, 6); el redondeo es el
-- cast (no hay ROUND). Sin columnas personales (la guarda de F-040 recorre
-- todo `ventas`, R22).
--
-- Lee de: mart.fact_seguimiento_mensual, stg.presupuesto, stg.fases,
--         raw.obrparpar, raw.obrctr, raw.con, ventas.certificaciones,
--         ventas.facturas (y tesoreria.fn_coeficientes, por la funcion).
-- Escribe en: ventas.contraste_partida, ventas.contraste_contrato,
--             ventas.contraste_obra, ventas.v_cobertura_contraste,
--             ventas.v_cobertura_coeficientes.
-- ============================================================================

-- R20 · la guarda de entrada: sin sus fuentes, falla con su nombre antes de
-- tirar nada de la noche anterior
DO $$
DECLARE
    v_falta TEXT;
BEGIN
    SELECT string_agg(f, ', ' ORDER BY f) INTO v_falta
      FROM unnest(ARRAY['mart.fact_seguimiento_mensual', 'stg.presupuesto', 'stg.fases', 'raw.obrparpar', 'raw.obrctr']) AS u(f)
     WHERE to_regclass(f) IS NULL;
    IF to_regprocedure('tesoreria.fn_coeficientes(text)') IS NULL THEN
        v_falta := concat_ws(', ', v_falta, 'tesoreria.fn_coeficientes');
    END IF;
    IF v_falta IS NOT NULL THEN
        RAISE EXCEPTION 'F-160 R20: faltan % (el contraste no se construye y lo de la noche anterior se queda)', v_falta;
    END IF;
END $$;

DROP VIEW IF EXISTS ventas.v_cobertura_coeficientes CASCADE;
DROP VIEW IF EXISTS ventas.v_cobertura_contraste CASCADE;
DROP TABLE IF EXISTS ventas.contraste_obra CASCADE;
DROP TABLE IF EXISTS ventas.contraste_contrato CASCADE;
DROP TABLE IF EXISTS ventas.contraste_partida CASCADE;

-- R2 · la venta REAL por partida (una pasada por mart) y su ultimo mes
CREATE TEMP TABLE _con_prod ON COMMIT DROP AS
SELECT
    f.obra_id                       AS obra_id,
    f.partida_id                    AS partida_id,
    SUM(f.importe_mes)              AS producido_origen,
    MAX(f.anio_mes)                 AS mes_max
FROM mart.fact_seguimiento_mensual f
WHERE f.concepto = 'VENTA' AND f.tipo_dato = 'REAL'
GROUP BY f.obra_id, f.partida_id;
ANALYZE _con_prod;

-- R3 · la fase de corte de cada obra: la MAYOR >= 1 del ambito 5 cuyo total en
-- la obra no es 0; el mes, de stg.fases tal cual
CREATE TEMP TABLE _con_corte ON COMMIT DROP AS
WITH totales AS (
    SELECT p.obra_id, p.fase_num
    FROM stg.presupuesto p
    WHERE p.ambito_id = 5 AND p.fase_num >= 1
    GROUP BY p.obra_id, p.fase_num
    HAVING SUM(COALESCE(p.importe, 0)) <> 0
), corte AS (
    SELECT t.obra_id, MAX(t.fase_num) AS fase_corte_certificacion
    FROM totales t
    GROUP BY t.obra_id
)
SELECT
    c.obra_id                       AS obra_id,
    c.fase_corte_certificacion      AS fase_corte_certificacion,
    (SELECT make_date(fa.anio, fa.mes, 1) FROM stg.fases fa
      WHERE fa.obra_id = c.obra_id AND fa.numero_fase = c.fase_corte_certificacion
      ORDER BY fa.fase_id LIMIT 1)  AS mes_corte_certificacion
FROM corte c;
ANALYZE _con_corte;

-- R3 · el ambito 5 de cada partida EN la fase de corte de su obra (las que no
-- tienen importe no entran por aqui: su certificado es 0)
CREATE TEMP TABLE _con_cert ON COMMIT DROP AS
SELECT
    p.obra_id                       AS obra_id,
    p.partida_id                    AS partida_id,
    SUM(COALESCE(p.importe, 0))     AS certificado_ambito_origen
FROM _con_corte c
JOIN stg.presupuesto p ON p.obra_id = c.obra_id AND p.ambito_id = 5 AND p.fase_num = c.fase_corte_certificacion
GROUP BY p.obra_id, p.partida_id
HAVING SUM(COALESCE(p.importe, 0)) <> 0;
ANALYZE _con_cert;

-- R5 · el coeficiente de cada contrato de venta, UNA vez por contrato
CREATE TEMP TABLE _con_ctr ON COMMIT DROP AS
SELECT
    o.ide                                                       AS contrato_id,
    o.cod                                                       AS codigo_contrato,
    o.res                                                       AS contrato_nombre,
    NULLIF(o.coestr, '')                                        AS coeficientes_texto,
    ventas.fn_coeficiente_certificacion(o.coestr)::NUMERIC(12, 6) AS coeficiente_certificacion
FROM raw.obrctr o;
ALTER TABLE _con_ctr ADD PRIMARY KEY (contrato_id);
ANALYZE _con_ctr;


-- ===========================================================================
-- ventas.contraste_partida (R1-R7)
-- ===========================================================================

CREATE TABLE ventas.contraste_partida AS
WITH u AS (
    SELECT
        COALESCE(p.obra_id, a.obra_id)          AS obra_id,
        COALESCE(p.partida_id, a.partida_id)    AS partida_id,
        p.producido_origen                      AS producido_origen,
        a.certificado_ambito_origen             AS certificado_ambito_origen
    FROM _con_prod p FULL JOIN _con_cert a ON a.obra_id = p.obra_id AND a.partida_id = p.partida_id
), cierre AS (
    SELECT pr.obra_id, MAX(pr.mes_max) AS mes_ultimo_cierre
    FROM _con_prod pr
    GROUP BY pr.obra_id
), j AS (
    -- D11: el contrato es el `ctride` PROPIO de la partida (0 es sin contrato)
    SELECT
        u.obra_id                               AS obra_id,
        u.partida_id                            AS partida_id,
        op.cod                                  AS codigo_partida,
        NULLIF(op.ctride, 0)                    AS contrato_id,
        k.codigo_contrato                       AS codigo_contrato,
        k.coeficiente_certificacion             AS coeficiente_contrato,
        ci.mes_ultimo_cierre                    AS mes_ultimo_cierre,
        u.producido_origen                      AS producido_origen,
        u.certificado_ambito_origen             AS certificado_ambito_origen,
        c.fase_corte_certificacion              AS fase_corte_certificacion,
        c.mes_corte_certificacion               AS mes_corte_certificacion
    FROM u
    LEFT JOIN raw.obrparpar op ON op.ide = u.partida_id
    LEFT JOIN _con_ctr k ON k.contrato_id = NULLIF(op.ctride, 0)
    LEFT JOIN cierre ci ON ci.obra_id = u.obra_id
    LEFT JOIN _con_corte c ON c.obra_id = u.obra_id
), x AS (
    -- R3: sin fase de corte en la obra, sin certificado de ambito (NULL); con
    -- ella, 0 si la partida no tiene importe. R6: sin contrato, coeficiente 1.
    SELECT
        j.obra_id                               AS obra_id,
        j.partida_id                            AS partida_id,
        j.codigo_partida                        AS codigo_partida,
        j.contrato_id                           AS contrato_id,
        j.codigo_contrato                       AS codigo_contrato,
        j.mes_ultimo_cierre                     AS mes_ultimo_cierre,
        COALESCE(j.producido_origen, 0)::NUMERIC(18, 2) AS producido_origen,
        j.fase_corte_certificacion              AS fase_corte_certificacion,
        j.mes_corte_certificacion               AS mes_corte_certificacion,
        (CASE WHEN j.fase_corte_certificacion IS NOT NULL THEN COALESCE(j.certificado_ambito_origen, 0) END)::NUMERIC(18, 2) AS certificado_ambito_origen,
        (CASE WHEN j.contrato_id IS NULL THEN 1 ELSE j.coeficiente_contrato END)::NUMERIC(12, 6) AS coeficiente
    FROM j
)
SELECT
    x.obra_id                                   AS obra_id,
    ob.cod                                      AS codigo_obra,
    x.partida_id                                AS partida_id,
    x.codigo_partida                            AS codigo_partida,
    x.contrato_id                               AS contrato_id,
    x.codigo_contrato                           AS codigo_contrato,
    x.mes_ultimo_cierre                         AS mes_ultimo_cierre,
    x.producido_origen                          AS producido_origen,
    x.fase_corte_certificacion                  AS fase_corte_certificacion,
    x.mes_corte_certificacion                   AS mes_corte_certificacion,
    x.certificado_ambito_origen                 AS certificado_ambito_origen,
    x.coeficiente                               AS coeficiente_certificacion,
    (CASE WHEN x.contrato_id IS NULL THEN 'SIN_CONTRATO' WHEN x.coeficiente IS NULL THEN 'NO_RECONOCIDO' WHEN x.coeficiente <> 1 THEN 'CON_COEFICIENTES' ELSE 'SIN_COEFICIENTES' END)::VARCHAR(20) AS estado_coeficiente,
    (x.certificado_ambito_origen * x.coeficiente)::NUMERIC(18, 2) AS certificado_origen,
    (x.producido_origen - (x.certificado_ambito_origen * x.coeficiente)::NUMERIC(18, 2))::NUMERIC(18, 2) AS pendiente_certificar
FROM x
LEFT JOIN raw.con ob ON ob.ide = x.obra_id;

ALTER TABLE ventas.contraste_partida ADD PRIMARY KEY (obra_id, partida_id);
CREATE INDEX IF NOT EXISTS idx_ven_conpar_contrato ON ventas.contraste_partida (contrato_id);

COMMENT ON TABLE ventas.contraste_partida IS
'F-160. Una fila por (obra, partida) con venta REAL en mart o con importe en el ambito 5 en la fase de corte de su obra. producido_origen = Importe Origen del ambito 7 al ultimo cierre, SIN coeficientes (Juan Romero, 06_correos_coeficientes_iva_caja §3). certificado_origen = ImpOri + coe: el ambito 5 en la fase de corte (la mayor >= 1 con total de obra distinto de 0) por el coeficiente del contrato PROPIO de la partida (ctride, sin herencia del capitulo), redondeado por partida. estado_coeficiente: CON_COEFICIENTES, SIN_COEFICIENTES, SIN_CONTRATO (coeficiente 1) o NO_RECONOCIDO (certificado NULL). pendiente_certificar = producido - certificado, con signo. Clave: (obra_id, partida_id).';


-- ===========================================================================
-- Documentos y facturado por (obra, contrato) (R10, R12)
-- ===========================================================================

-- R10 · solo las certificaciones que cuentan; la base no interviene (D2)
CREATE TEMP TABLE _con_doc ON COMMIT DROP AS
SELECT
    k.obra_id                                   AS obra_id,
    k.contrato_id                               AS contrato_id,
    count(*)                                    AS num_certificaciones,
    SUM(k.importe_a_cuenta)                     AS certificado_documentos_a_cuenta,
    SUM(k.importe_coeficientes)                 AS certificado_documentos_coeficientes,
    SUM(k.retencion_retesp)                     AS retencion_retesp_origen,
    MAX(k.mes)                                  AS ultimo_mes_certificado
FROM ventas.certificaciones k WHERE k.cuenta AND k.obra_id IS NOT NULL
GROUP BY k.obra_id, k.contrato_id;

-- R12 · base + RETESP de todas las facturas (sin retenciones, D15), anuladas y
-- rectificativas incluidas (el criterio de F-040); sin contrato, a la fila de
-- contrato NULL
CREATE TEMP TABLE _con_fac ON COMMIT DROP AS
SELECT
    fa.obra_id                                  AS obra_id,
    fa.contrato_id                              AS contrato_id,
    SUM(fa.base + fa.retencion_retesp)          AS facturado_origen
FROM ventas.facturas fa WHERE fa.obra_id IS NOT NULL
GROUP BY fa.obra_id, fa.contrato_id;

-- R8 · una fila por (obra, contrato) de las partidas, de los documentos o de
-- las facturas de una obra que YA esta por las otras dos (D9: una obra que solo
-- tiene facturas no entra; H1 de la review: sin esto se perdian las facturas
-- sin contrato de una obra sin fila NULL y las de un contrato sin partidas ni
-- documentos, 19,47 M EUR en Azure); el
-- contrato NULL es una clave mas (por eso UNION y IS NOT DISTINCT FROM: un
-- FULL JOIN no admite esa condicion)
CREATE TEMP TABLE _con_filas ON COMMIT DROP AS
WITH partidas AS (
    SELECT
        p.obra_id                               AS obra_id,
        p.contrato_id                           AS contrato_id,
        count(*)                                AS num_partidas,
        SUM(p.producido_origen)                 AS producido_origen,
        SUM(p.certificado_ambito_origen)        AS certificado_ambito_origen,
        SUM(p.certificado_origen)               AS certificado_origen,
        COALESCE(SUM(p.certificado_ambito_origen) FILTER (WHERE p.estado_coeficiente = 'NO_RECONOCIDO'), 0) AS certificado_no_reconocido,
        SUM(p.pendiente_certificar)             AS pendiente_certificar,
        MAX(p.mes_ultimo_cierre)                AS mes_ultimo_cierre,
        MAX(p.fase_corte_certificacion)         AS fase_corte_certificacion,
        MAX(p.mes_corte_certificacion)          AS mes_corte_certificacion
    FROM ventas.contraste_partida p
    GROUP BY p.obra_id, p.contrato_id
), claves AS (
    SELECT obra_id, contrato_id FROM partidas
    UNION
    SELECT obra_id, contrato_id FROM _con_doc
    UNION
    SELECT fa.obra_id, fa.contrato_id FROM _con_fac fa WHERE fa.obra_id IN (SELECT obra_id FROM partidas UNION SELECT obra_id FROM _con_doc)
), obra AS (
    -- lo de la obra, para las filas que solo vienen de los documentos
    SELECT
        p.obra_id                               AS obra_id,
        MAX(p.mes_ultimo_cierre)                AS mes_ultimo_cierre,
        MAX(p.fase_corte_certificacion)         AS fase_corte_certificacion,
        MAX(p.mes_corte_certificacion)          AS mes_corte_certificacion
    FROM ventas.contraste_partida p
    GROUP BY p.obra_id
)
SELECT
    cl.obra_id                                  AS obra_id,
    cl.contrato_id                              AS contrato_id,
    k.codigo_contrato                           AS codigo_contrato,
    k.contrato_nombre                           AS contrato_nombre,
    k.coeficientes_texto                        AS coeficientes_texto,
    (CASE WHEN cl.contrato_id IS NULL THEN 1 ELSE k.coeficiente_certificacion END)::NUMERIC(12, 6) AS coeficiente_certificacion,
    COALESCE(pa.num_partidas, 0)                AS num_partidas,
    COALESCE(d.num_certificaciones, 0)          AS num_certificaciones,
    ob.mes_ultimo_cierre                        AS mes_ultimo_cierre,
    ob.fase_corte_certificacion                 AS fase_corte_certificacion,
    ob.mes_corte_certificacion                  AS mes_corte_certificacion,
    COALESCE(pa.producido_origen, 0)::NUMERIC(18, 2) AS producido_origen,
    pa.certificado_ambito_origen::NUMERIC(18, 2) AS certificado_ambito_origen,
    pa.certificado_origen::NUMERIC(18, 2)       AS certificado_origen,
    COALESCE(pa.certificado_no_reconocido, 0)::NUMERIC(18, 2) AS certificado_no_reconocido,
    pa.pendiente_certificar::NUMERIC(18, 2)     AS pendiente_certificar,
    COALESCE(d.certificado_documentos_a_cuenta, 0)::NUMERIC(18, 2) AS certificado_documentos_a_cuenta,
    COALESCE(d.certificado_documentos_coeficientes, 0)::NUMERIC(18, 2) AS certificado_documentos_coeficientes,
    (COALESCE(d.certificado_documentos_a_cuenta, 0) + COALESCE(d.certificado_documentos_coeficientes, 0))::NUMERIC(18, 2) AS certificado_documentos_origen,
    COALESCE(d.retencion_retesp_origen, 0)::NUMERIC(18, 2) AS retencion_retesp_origen,
    d.ultimo_mes_certificado                    AS ultimo_mes_certificado,
    COALESCE(fa.facturado_origen, 0)::NUMERIC(18, 2) AS facturado_origen
FROM claves cl
LEFT JOIN partidas pa ON pa.obra_id = cl.obra_id AND pa.contrato_id IS NOT DISTINCT FROM cl.contrato_id
LEFT JOIN _con_doc d ON d.obra_id = cl.obra_id AND d.contrato_id IS NOT DISTINCT FROM cl.contrato_id
LEFT JOIN _con_fac fa ON fa.obra_id = cl.obra_id AND fa.contrato_id IS NOT DISTINCT FROM cl.contrato_id
LEFT JOIN _con_ctr k ON k.contrato_id = cl.contrato_id
LEFT JOIN obra ob ON ob.obra_id = cl.obra_id;
ANALYZE _con_filas;

-- R14 · el coeficiente MAYORITARIO de cada obra: el que mas ambito 5 acumula
-- entre sus contratos reconocidos (empate: el menor)
CREATE TEMP TABLE _con_mayoritario ON COMMIT DROP AS
SELECT DISTINCT ON (g.obra_id) g.obra_id AS obra_id, g.coeficiente AS coeficiente_mayoritario
FROM (
    SELECT f.obra_id, f.coeficiente_certificacion AS coeficiente,
           SUM(COALESCE(f.certificado_ambito_origen, 0)) AS peso
    FROM _con_filas f
    WHERE f.contrato_id IS NOT NULL AND f.coeficiente_certificacion IS NOT NULL
    GROUP BY f.obra_id, f.coeficiente_certificacion
) g
ORDER BY g.obra_id, g.peso DESC, g.coeficiente;


-- ===========================================================================
-- ventas.contraste_contrato (R8-R16)
-- ===========================================================================

CREATE TABLE ventas.contraste_contrato AS
SELECT
    f.obra_id                                   AS obra_id,
    ob.cod                                      AS codigo_obra,
    f.contrato_id                               AS contrato_id,
    f.codigo_contrato                           AS codigo_contrato,
    f.contrato_nombre                           AS contrato_nombre,
    f.coeficientes_texto                        AS coeficientes_texto,
    f.coeficiente_certificacion                 AS coeficiente_certificacion,
    (CASE WHEN f.contrato_id IS NULL THEN 'SIN_CONTRATO' WHEN f.coeficiente_certificacion IS NULL THEN 'NO_RECONOCIDO' WHEN f.coeficiente_certificacion <> 1 THEN 'PEM' ELSE 'PEC' END)::VARCHAR(16) AS modalidad,
    ventas.fn_clase_coeficiente(f.contrato_id IS NOT NULL, f.coeficiente_certificacion, m.coeficiente_mayoritario)::VARCHAR(24) AS clase_coeficiente,
    ventas.fn_pista_contrato(f.contrato_nombre)::VARCHAR(24) AS pista_nombre,
    f.num_partidas                              AS num_partidas,
    f.num_certificaciones                       AS num_certificaciones,
    f.mes_ultimo_cierre                         AS mes_ultimo_cierre,
    f.fase_corte_certificacion                  AS fase_corte_certificacion,
    f.mes_corte_certificacion                   AS mes_corte_certificacion,
    f.producido_origen                          AS producido_origen,
    f.certificado_ambito_origen                 AS certificado_ambito_origen,
    f.certificado_origen                        AS certificado_origen,
    f.certificado_no_reconocido                 AS certificado_no_reconocido,
    f.pendiente_certificar                      AS pendiente_certificar,
    f.certificado_documentos_a_cuenta           AS certificado_documentos_a_cuenta,
    f.certificado_documentos_coeficientes       AS certificado_documentos_coeficientes,
    f.certificado_documentos_origen             AS certificado_documentos_origen,
    f.retencion_retesp_origen                   AS retencion_retesp_origen,
    f.ultimo_mes_certificado                    AS ultimo_mes_certificado,
    ventas.fn_cuadre_documentos(f.certificado_origen, f.certificado_documentos_origen)::VARCHAR(20) AS cuadre_documentos,
    f.facturado_origen                          AS facturado_origen,
    (f.certificado_documentos_origen - f.facturado_origen)::NUMERIC(18, 2) AS certificado_sin_facturar
FROM _con_filas f
LEFT JOIN _con_mayoritario m ON m.obra_id = f.obra_id
LEFT JOIN raw.con ob ON ob.ide = f.obra_id;

CREATE UNIQUE INDEX ux_ven_contraste_contrato ON ventas.contraste_contrato (obra_id, contrato_id) NULLS NOT DISTINCT;

COMMENT ON TABLE ventas.contraste_contrato IS
'F-160. Una fila por (obra, contrato de venta) de ventas.contraste_partida, de las certificaciones que cuentan o, en una obra que ya esta por ellas, de sus facturas; contrato_id NULL es la fila de lo que no tiene contrato. De las partidas: producido (Importe Origen), ambito 5, certificado_origen (ImpOri + coe, suma de los no NULL), lo NO_RECONOCIDO y el pendiente. De los documentos (solo los que cuentan): a cuenta, coeficientes (recargos de clase 0), su suma (sin retenciones: base + RETESP, D2), el RETESP aparte y el ultimo mes. cuadre_documentos (fiabilidad del ambito 5), facturado_origen (base + RETESP de las facturas, sin retenciones, D15) y certificado_sin_facturar, con signo. modalidad PEM si el contrato tiene coeficientes; clase_coeficiente frente al mayoritario de la obra (D4); pista_nombre, solo informativa. Clave unica: (obra_id, contrato_id) NULLS NOT DISTINCT.';


-- ===========================================================================
-- ventas.contraste_obra (R17)
-- ===========================================================================

CREATE TABLE ventas.contraste_obra AS
WITH o AS (
    SELECT
        c.obra_id                                   AS obra_id,
        MAX(c.codigo_obra)                          AS codigo_obra,
        count(c.contrato_id)                        AS num_contratos,
        CASE WHEN bool_or(c.modalidad = 'PEM') AND bool_or(c.modalidad = 'PEC') THEN 'MIXTA' WHEN bool_or(c.modalidad = 'PEM') THEN 'PEM' WHEN bool_or(c.modalidad = 'PEC') THEN 'PEC' ELSE 'SIN_CONTRATO' END AS modalidad,
        MAX(c.mes_ultimo_cierre) IS NOT NULL        AS tiene_produccion,
        (MAX(c.fase_corte_certificacion) IS NOT NULL OR SUM(c.num_certificaciones) > 0) AS tiene_certificado,
        MAX(c.mes_ultimo_cierre)                    AS mes_ultimo_cierre,
        MAX(c.fase_corte_certificacion)             AS fase_corte_certificacion,
        MAX(c.mes_corte_certificacion)              AS mes_corte_certificacion,
        SUM(c.producido_origen)                     AS producido_origen,
        SUM(c.certificado_ambito_origen)            AS certificado_ambito_origen,
        SUM(c.certificado_origen)                   AS certificado_origen,
        SUM(c.certificado_no_reconocido)            AS certificado_no_reconocido,
        SUM(c.pendiente_certificar)                 AS pendiente_certificar,
        SUM(c.certificado_documentos_a_cuenta)      AS certificado_documentos_a_cuenta,
        SUM(c.certificado_documentos_coeficientes)  AS certificado_documentos_coeficientes,
        SUM(c.certificado_documentos_origen)        AS certificado_documentos_origen,
        SUM(c.retencion_retesp_origen)              AS retencion_retesp_origen,
        MAX(c.ultimo_mes_certificado)               AS ultimo_mes_certificado,
        SUM(c.facturado_origen)                     AS facturado_origen,
        SUM(c.certificado_sin_facturar)             AS certificado_sin_facturar,
        COALESCE(SUM(c.certificado_origen) FILTER (WHERE c.clase_coeficiente IN ('FUERA_SIN_COEF', 'FUERA_CON_COEF', 'FUERA_COEF_DISTINTO')), 0) AS certificado_fuera_coeficiente,
        COALESCE(SUM(c.certificado_origen) FILTER (WHERE c.contrato_id IS NULL), 0) AS certificado_sin_contrato
    FROM ventas.contraste_contrato c
    GROUP BY c.obra_id
)
SELECT
    o.obra_id                                   AS obra_id,
    o.codigo_obra                               AS codigo_obra,
    o.num_contratos                             AS num_contratos,
    m.coeficiente_mayoritario                   AS coeficiente_mayoritario,
    o.modalidad::VARCHAR(16)                    AS modalidad,
    (CASE WHEN o.tiene_produccion AND o.tiene_certificado THEN 'AMBOS' WHEN o.tiene_produccion THEN 'SOLO_PRODUCCION' WHEN o.tiene_certificado THEN 'SOLO_CERTIFICADO' END)::VARCHAR(20) AS cobertura,
    o.mes_ultimo_cierre                         AS mes_ultimo_cierre,
    o.fase_corte_certificacion                  AS fase_corte_certificacion,
    o.mes_corte_certificacion                   AS mes_corte_certificacion,
    o.producido_origen::NUMERIC(18, 2)          AS producido_origen,
    o.certificado_ambito_origen::NUMERIC(18, 2) AS certificado_ambito_origen,
    o.certificado_origen::NUMERIC(18, 2)        AS certificado_origen,
    o.certificado_no_reconocido::NUMERIC(18, 2) AS certificado_no_reconocido,
    o.pendiente_certificar::NUMERIC(18, 2)      AS pendiente_certificar,
    o.certificado_documentos_a_cuenta::NUMERIC(18, 2) AS certificado_documentos_a_cuenta,
    o.certificado_documentos_coeficientes::NUMERIC(18, 2) AS certificado_documentos_coeficientes,
    o.certificado_documentos_origen::NUMERIC(18, 2) AS certificado_documentos_origen,
    o.retencion_retesp_origen::NUMERIC(18, 2)   AS retencion_retesp_origen,
    o.ultimo_mes_certificado                    AS ultimo_mes_certificado,
    ventas.fn_cuadre_documentos(o.certificado_origen, o.certificado_documentos_origen)::VARCHAR(20) AS cuadre_documentos,
    o.facturado_origen::NUMERIC(18, 2)          AS facturado_origen,
    o.certificado_sin_facturar::NUMERIC(18, 2)  AS certificado_sin_facturar,
    o.certificado_fuera_coeficiente::NUMERIC(18, 2) AS certificado_fuera_coeficiente,
    o.certificado_sin_contrato::NUMERIC(18, 2)  AS certificado_sin_contrato
FROM o
LEFT JOIN _con_mayoritario m ON m.obra_id = o.obra_id;

ALTER TABLE ventas.contraste_obra ADD PRIMARY KEY (obra_id);

COMMENT ON TABLE ventas.contraste_obra IS
'F-160. Una fila por obra de ventas.contraste_contrato (venta REAL, ambito 5 al corte o certificaciones que cuentan): las sumas de sus contratos (producido = Importe Origen, certificado_origen = ImpOri + coe, documentos, facturado), num_contratos, el coeficiente mayoritario, modalidad (PEM, PEC, MIXTA o SIN_CONTRATO), cobertura (AMBOS, SOLO_PRODUCCION, SOLO_CERTIFICADO, por presencia), cuadre_documentos de la obra, lo certificado fuera de coeficiente (clases FUERA_*) y lo certificado sin contrato. Certificado, facturado y cobrado no se suman (R-VENTAS-TRES-CIFRAS). Clave: obra_id.';


-- ===========================================================================
-- Las dos vistas de cobertura (R18)
-- ===========================================================================

CREATE OR REPLACE VIEW ventas.v_cobertura_contraste AS
SELECT
    o.cobertura                                 AS cobertura,
    o.cuadre_documentos                         AS cuadre_documentos,
    count(*)                                    AS obras,
    SUM(o.producido_origen)                     AS producido_origen,
    SUM(o.certificado_ambito_origen)            AS certificado_ambito_origen,
    SUM(o.certificado_origen)                   AS certificado_origen,
    SUM(o.certificado_documentos_origen)        AS certificado_documentos_origen,
    SUM(o.facturado_origen)                     AS facturado_origen
FROM ventas.contraste_obra o
GROUP BY o.cobertura, o.cuadre_documentos;

COMMENT ON VIEW ventas.v_cobertura_contraste IS
'F-160. Una fila por (cobertura, cuadre_documentos) de ventas.contraste_obra: cuantas obras y la suma de producido (Importe Origen), ambito 5, certificado (ImpOri + coe), documentos y facturado. Es el resumen de cuanto del contraste es fiable.';

CREATE OR REPLACE VIEW ventas.v_cobertura_coeficientes AS
SELECT
    p.estado_coeficiente                        AS estado_coeficiente,
    c.clase_coeficiente                         AS clase_coeficiente,
    count(*)                                    AS partidas,
    count(DISTINCT p.obra_id)                   AS obras,
    count(DISTINCT p.contrato_id)               AS contratos,
    SUM(p.certificado_ambito_origen)            AS certificado_ambito_origen,
    SUM(p.certificado_origen)                   AS certificado_origen
FROM ventas.contraste_partida p
LEFT JOIN ventas.contraste_contrato c ON c.obra_id = p.obra_id AND c.contrato_id IS NOT DISTINCT FROM p.contrato_id
GROUP BY p.estado_coeficiente, c.clase_coeficiente;

COMMENT ON VIEW ventas.v_cobertura_coeficientes IS
'F-160. Una fila por (estado_coeficiente de la partida, clase_coeficiente de su contrato): partidas, obras, contratos y la suma del ambito 5 y de ImpOri + coe. Dice de donde sale el coeficiente de lo certificado y cuanto va fuera del mayoritario de su obra.';
