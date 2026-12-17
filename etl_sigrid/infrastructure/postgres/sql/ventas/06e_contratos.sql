-- etl_sigrid/infrastructure/postgres/sql/ventas/06e_contratos.sql
-- ============================================================================
-- F-099 · LOS CONTRATOS DE OBRA CON EL CLIENTE: la ficha y sus pestañas
-- (R1-R9).
--
-- EL CONTRATO ES `obrctr` (la pestaña «Contratos» de la obra en Sigrid: 982
-- el 2026-12-17) y NO es un `con`: es una fila hija de la obra. Por eso no
-- tiene estado de documento (`con.est`), procesos (`rac`) ni memo (`con.tex`):
-- su estado es la SITUACION (`sitide` y la historia de `obrctrsit`) y su
-- texto, el comentario (`obrctr.tex`) y los cinco de adjudicacion (R6, D5). Este
-- fichero no lee `raw.rac` ni `raw.conest`, y de `raw.con` solo la obra. El
-- pedido de venta (`dvp`) tiene 0 filas en Sigrid: Ruesma no lo usa (D1).
--
-- LO PACTADO NO SE REPITE (R2): la forma de cobro, la retencion, los plazos de
-- retencion y garantia, el inicio de garantia, los coeficientes y el IVA viven
-- en `tesoreria.condiciones_contrato_cliente`, con la misma clave
-- (`contrato_cliente_id` = `contrato_id`). Un test prohibe esas columnas de
-- `raw.obrctr` en este fichero.
--
-- EL CLIENTE sale de `ventas.clientes` (R4), nunca de `raw.cli`: hereda su
-- regla de persona fisica (el codigo, NULL si lo es; F-040 R24). La persona de
-- contacto, el departamento y la referencia del cliente van tal cual: D2 del
-- humano (2026-12-17), sin confidencialidad (3, 1 y 1 contratos medidos).
--
-- TIPOS (R5): fechas con `ventas.fn_fecha` (0 es NULL); importes a
-- NUMERIC(18, 2) sin ROUND; las marcas enteras de Sigrid, a BOOLEAN. La clase
-- (`cla`: 0, 1 o 2) va en codigo y su literal es NULL mientras
-- `CLASES_CONTRATO` del dominio este vacio (el humano no lo ha confirmado).
--
-- GRANO: una fila por fila de su tabla de `raw`, sin filtro. La guarda de
-- `07_guardas.sql` (R20) exige el mismo recuento. Los recuentos de la ficha se
-- agregan ANTES de unir (no duplican filas).
--
-- Lee de: raw.obrctr, raw.obrctrsit, raw.obrctrexp, raw.obrctrexpsit,
--         raw.obrctranu, raw.obrctrpro, raw.auxobrcon, raw.auxobrcts,
--         raw.auxobrexp, raw.auxobrctp, raw.con (la obra), raw.obrparpar,
--         raw.cer, raw.dvf y ventas.clientes.
-- Escribe en: ventas.contratos, ventas.contrato_situaciones,
--             ventas.contrato_expedientes, ventas.expediente_situaciones,
--             ventas.contrato_anualidades, ventas.contrato_prorrogas.
-- ============================================================================

DROP TABLE IF EXISTS ventas.expediente_situaciones CASCADE;
DROP TABLE IF EXISTS ventas.contrato_expedientes CASCADE;
DROP TABLE IF EXISTS ventas.contrato_situaciones CASCADE;
DROP TABLE IF EXISTS ventas.contrato_anualidades CASCADE;
DROP TABLE IF EXISTS ventas.contrato_prorrogas CASCADE;
DROP TABLE IF EXISTS ventas.contratos CASCADE;

-- ===========================================================================
-- ventas.contratos (R1-R6)
-- ===========================================================================

CREATE TABLE ventas.contratos AS
WITH partidas AS (
    -- partidas (tip 1) y capitulos (tip 0) con el contrato PROPIO
    SELECT
        pp.ctride                                           AS contrato_id,
        count(*) FILTER (WHERE pp.tip = 1)                  AS num_partidas,
        count(*) FILTER (WHERE pp.tip = 0)                  AS num_capitulos
    FROM raw.obrparpar pp
    WHERE COALESCE(pp.ctride, 0) <> 0
    GROUP BY pp.ctride
)
, expedientes AS (
    SELECT e.ctride AS contrato_id, count(*) AS num_expedientes
    FROM raw.obrctrexp e
    WHERE COALESCE(e.ctride, 0) <> 0
    GROUP BY e.ctride
)
, certificaciones AS (
    SELECT k.ctride AS contrato_id, count(*) AS num_certificaciones
    FROM raw.cer k
    WHERE COALESCE(k.ctride, 0) <> 0
    GROUP BY k.ctride
)
, facturas AS (
    SELECT f.ctride AS contrato_id, count(*) AS num_facturas
    FROM raw.dvf f
    WHERE COALESCE(f.ctride, 0) <> 0
    GROUP BY f.ctride
)
SELECT
    -- identidad
    o.ide                                                   AS contrato_id,
    NULLIF(BTRIM(o.cod), '')                                AS codigo_contrato,
    NULLIF(BTRIM(o.res), '')                                AS descripcion,
    NULLIF(o.obride, 0)                                     AS obra_id,
    ob.cod                                                  AS codigo_obra,
    ob.emp                                                  AS empresa_id,
    o.pos                                                   AS posicion,
    -- tipo, clase y situacion
    NULLIF(o.tipide, 0)                                     AS tipo_contrato_id,
    NULLIF(BTRIM(tc.cod), '')                               AS tipo_contrato_codigo,
    NULLIF(BTRIM(tc.res), '')                               AS tipo_contrato,
    o.cla                                                   AS clase,
    NULL::TEXT                                              AS clase_nombre,
    NULLIF(o.sitide, 0)                                     AS situacion_id,
    NULLIF(BTRIM(st.cod), '')                               AS situacion_codigo,
    NULLIF(BTRIM(st.res), '')                               AS situacion,
    ventas.fn_fecha(o.fecultsit)                            AS fecha_ultimo_cambio_situacion,
    -- cliente (R4: de ventas.clientes)
    vc.cliente_id                                           AS cliente_id,
    vc.codigo_cliente                                       AS codigo_cliente,
    vc.nombre                                               AS nombre_cliente,
    NULLIF(BTRIM(o.entper), '')                             AS persona_contacto,
    NULLIF(BTRIM(o.dpttex), '')                             AS departamento_cliente,
    NULLIF(BTRIM(o.entref), '')                             AS referencia_cliente,
    -- importes
    COALESCE(o.impmat, 0)::NUMERIC(18, 2)                   AS importe_ejecucion_material,
    COALESCE(o.impadj, 0)::NUMERIC(18, 2)                   AS importe_adjudicado,
    COALESCE(o.impiva, 0)::NUMERIC(18, 2)                   AS importe_iva,
    COALESCE(o.imptot, 0)::NUMERIC(18, 2)                   AS importe_total,
    COALESCE(o.impini, 0)::NUMERIC(18, 2)                   AS importe_inicial,
    COALESCE(o.impadjsie, 0)::NUMERIC(18, 2)                AS importe_adjudicado_sie,
    COALESCE(o.impivasie, 0)::NUMERIC(18, 2)                AS importe_iva_sie,
    COALESCE(o.imptotsie, 0)::NUMERIC(18, 2)                AS importe_total_sie,
    -- adjudicacion
    (COALESCE(o.ivadif, 0) <> 0)                            AS iva_diferido,
    o.intmor::NUMERIC(12, 4)                                AS interes_mora,
    NULLIF(BTRIM(o.intmorres), '')                          AS interes_mora_descripcion,
    NULLIF(BTRIM(o.forrev), '')                             AS formula_revision,
    ventas.fn_fecha(o.fecrevpre)                            AS revision_precios_fecha_inicial,
    NULLIF(BTRIM(o.codforrevpre), '')                       AS revision_precios_formula,
    NULLIF(BTRIM(o.pagdia), '')                             AS dias_pago,
    o.plaentmp::NUMERIC(10, 2)                              AS plazo_entrega_medio_pago,
    (COALESCE(o.anutiene, 0) <> 0)                          AS tiene_anualidades,
    -- las seis condiciones y sus dos porcentajes
    (COALESCE(o.conpre, 0) <> 0)                            AS condicion_premio,
    (COALESCE(o.conant, 0) <> 0)                            AS condicion_anticipo,
    (COALESCE(o.conpen, 0) <> 0)                            AS condicion_penalizacion,
    (COALESCE(o.conrev, 0) <> 0)                            AS condicion_revision,
    (COALESCE(o.concca, 0) <> 0)                            AS condicion_control_calidad,
    (COALESCE(o.contas, 0) <> 0)                            AS condicion_tasas,
    o.conccaint::NUMERIC(12, 4)                             AS porcentaje_control_calidad,
    o.contasint::NUMERIC(12, 4)                             AS porcentaje_tasas,
    -- plazos
    o.plaini::NUMERIC(10, 2)                                AS plazo_inicial,
    o.plapre::NUMERIC(10, 2)                                AS plazo_ampliaciones,
    -- «Fechas y plazos» (el inicio de garantia, en tesoreria: R2)
    ventas.fn_fecha(o.fecprelic)                            AS fecha_prevista_licitacion,
    ventas.fn_fecha(o.fecrealic)                            AS fecha_real_licitacion,
    ventas.fn_fecha(o.fecpreadj)                            AS fecha_prevista_adjudicacion,
    ventas.fn_fecha(o.fecreaadj)                            AS fecha_real_adjudicacion,
    ventas.fn_fecha(o.fecprefir)                            AS fecha_prevista_firma,
    ventas.fn_fecha(o.fecreafir)                            AS fecha_real_firma,
    ventas.fn_fecha(o.fecprefct)                            AS fecha_prevista_fin_contrato,
    ventas.fn_fecha(o.fecreafct)                            AS fecha_real_fin_contrato,
    ventas.fn_fecha(o.fecpreact)                            AS fecha_prevista_acta_replanteo,
    ventas.fn_fecha(o.fecreaact)                            AS fecha_real_acta_replanteo,
    ventas.fn_fecha(o.fecpreini)                            AS fecha_prevista_inicio_obra,
    ventas.fn_fecha(o.fecreaini)                            AS fecha_real_inicio_obra,
    ventas.fn_fecha(o.fecprefin)                            AS fecha_prevista_fin_obra,
    ventas.fn_fecha(o.fecreafin)                            AS fecha_real_fin_obra,
    ventas.fn_fecha(o.fecprosol)                            AS fecha_provisional_solicitud,
    ventas.fn_fecha(o.fecprorec)                            AS fecha_provisional_recepcion,
    ventas.fn_fecha(o.fecproliq)                            AS fecha_provisional_liquidacion,
    ventas.fn_fecha(o.fecproapr)                            AS fecha_provisional_aprobacion,
    ventas.fn_fecha(o.fecdefsol)                            AS fecha_definitiva_solicitud,
    ventas.fn_fecha(o.fecdefrec)                            AS fecha_definitiva_recepcion,
    ventas.fn_fecha(o.fecdefliq)                            AS fecha_definitiva_liquidacion,
    ventas.fn_fecha(o.fecdefapr)                            AS fecha_definitiva_aprobacion,
    ventas.fn_fecha(o.fecinipla)                            AS fecha_inicio_plazos,
    ventas.fn_fecha(o.fecfingar)                            AS fecha_fin_garantia,
    ventas.fn_fecha(o.fecdevret)                            AS fecha_devolucion_retencion,
    ventas.fn_fecha(o.fecaprtec)                            AS fecha_aprobacion_tecnica,
    ventas.fn_fecha(o.fecapreco)                            AS fecha_aprobacion_economica,
    -- los cinco textos de adjudicacion y el comentario (D8)
    NULLIF(BTRIM(o.texfinpro), '')                          AS texto_financiacion_promotor,
    NULLIF(BTRIM(o.texgarpro), '')                          AS texto_garantias_promotor,
    NULLIF(BTRIM(o.texgaremp), '')                          AS texto_garantia_empresa,
    NULLIF(BTRIM(o.texseg), '')                             AS texto_seguros,
    NULLIF(BTRIM(o.texobs), '')                             AS texto_observaciones,
    NULLIF(BTRIM(o.tex), '')                                AS comentario,
    -- recuentos
    COALESCE(pa.num_partidas, 0)                            AS num_partidas,
    COALESCE(pa.num_capitulos, 0)                           AS num_capitulos,
    COALESCE(ex.num_expedientes, 0)                         AS num_expedientes,
    COALESCE(ce.num_certificaciones, 0)                     AS num_certificaciones,
    COALESCE(fa.num_facturas, 0)                            AS num_facturas
FROM raw.obrctr o
LEFT JOIN raw.con ob ON ob.ide = NULLIF(o.obride, 0)
LEFT JOIN raw.auxobrcon tc ON tc.ide = NULLIF(o.tipide, 0)
LEFT JOIN raw.auxobrcts st ON st.ide = NULLIF(o.sitide, 0)
LEFT JOIN ventas.clientes vc ON vc.cliente_id = NULLIF(o.cliide, 0)
LEFT JOIN partidas pa ON pa.contrato_id = o.ide
LEFT JOIN expedientes ex ON ex.contrato_id = o.ide
LEFT JOIN certificaciones ce ON ce.contrato_id = o.ide
LEFT JOIN facturas fa ON fa.contrato_id = o.ide;

ALTER TABLE ventas.contratos ADD PRIMARY KEY (contrato_id);
CREATE INDEX IF NOT EXISTS idx_ven_ctr_obra    ON ventas.contratos (obra_id);
CREATE INDEX IF NOT EXISTS idx_ven_ctr_cliente ON ventas.contratos (cliente_id);

COMMENT ON TABLE ventas.contratos IS
'F-099. Una fila por contrato de obra con el cliente (raw.obrctr, la pestaña Contratos de la obra; no es un con): identidad, tipo, clase (en codigo), situacion y su ultimo cambio, el cliente (de ventas.clientes), contacto, departamento y referencia del cliente, importes (ejecucion material, adjudicado, IVA, total, inicial y los tres SIE), adjudicacion, las seis condiciones, plazos, las fechas de Fechas y plazos, los cinco textos de adjudicacion, el comentario y los recuentos de partidas, capitulos, expedientes, certificaciones y facturas. Sin estado de documento, procesos ni memo: tiene situacion y comentario. Lo pactado (cobro, retencion, plazos de retencion y garantia, coeficientes, IVA) en tesoreria.condiciones_contrato_cliente (contrato_cliente_id = contrato_id). Clave: contrato_id.';

-- ===========================================================================
-- ventas.contrato_situaciones (R7)
-- ===========================================================================

CREATE TABLE ventas.contrato_situaciones AS
SELECT
    s.ide                                                   AS contrato_situacion_id,
    NULLIF(s.ctride, 0)                                     AS contrato_id,
    NULLIF(BTRIM(o.cod), '')                                AS codigo_contrato,
    NULLIF(o.obride, 0)                                     AS obra_id,
    ventas.fn_fecha(s.fec)                                  AS fecha,
    NULLIF(s.sitide, 0)                                     AS situacion_id,
    NULLIF(BTRIM(st.cod), '')                               AS situacion_codigo,
    NULLIF(BTRIM(st.res), '')                               AS situacion,
    (COALESCE(s.esmaster, 0) <> 0)                          AS es_master,
    NULLIF(s.master, 0)                                     AS numero_master,
    COALESCE(s.impadj, 0)::NUMERIC(18, 2)                   AS importe_adjudicado,
    COALESCE(s.impiva, 0)::NUMERIC(18, 2)                   AS importe_iva,
    COALESCE(s.imptot, 0)::NUMERIC(18, 2)                   AS importe_total,
    COALESCE(s.impadjsie, 0)::NUMERIC(18, 2)                AS importe_adjudicado_sie,
    COALESCE(s.impivasie, 0)::NUMERIC(18, 2)                AS importe_iva_sie,
    COALESCE(s.imptotsie, 0)::NUMERIC(18, 2)                AS importe_total_sie,
    NULLIF(BTRIM(s.tex), '')                                AS observaciones
FROM raw.obrctrsit s
LEFT JOIN raw.obrctr o ON o.ide = NULLIF(s.ctride, 0)
LEFT JOIN raw.auxobrcts st ON st.ide = NULLIF(s.sitide, 0);

ALTER TABLE ventas.contrato_situaciones ADD PRIMARY KEY (contrato_situacion_id);
CREATE INDEX IF NOT EXISTS idx_ven_ctrsit_contrato ON ventas.contrato_situaciones (contrato_id);

COMMENT ON TABLE ventas.contrato_situaciones IS
'F-099. Una fila por cambio de situacion de un contrato de obra (raw.obrctrsit): fecha, situacion, si es de master y su numero, y los seis importes de ese momento (adjudicado, IVA, total y los tres SIE). No guarda los coeficientes de cada momento: Sigrid no los historifica. Clave: contrato_situacion_id.';

-- ===========================================================================
-- ventas.contrato_expedientes y ventas.expediente_situaciones (R8)
-- ===========================================================================

CREATE TABLE ventas.contrato_expedientes AS
SELECT
    e.ide                                                   AS expediente_id,
    NULLIF(e.ctride, 0)                                     AS contrato_id,
    NULLIF(BTRIM(o.cod), '')                                AS codigo_contrato,
    NULLIF(o.obride, 0)                                     AS obra_id,
    e.pos                                                   AS posicion,
    NULLIF(BTRIM(e.cod), '')                                AS codigo_expediente,
    NULLIF(BTRIM(e.res), '')                                AS descripcion,
    NULLIF(e.tipide, 0)                                     AS tipo_expediente_id,
    NULLIF(BTRIM(te.cod), '')                               AS tipo_expediente_codigo,
    NULLIF(BTRIM(te.res), '')                               AS tipo_expediente,
    NULLIF(e.sitide, 0)                                     AS situacion_id,
    NULLIF(BTRIM(st.cod), '')                               AS situacion_codigo,
    NULLIF(BTRIM(st.res), '')                               AS situacion,
    ventas.fn_fecha(e.fecultsit)                            AS fecha_ultimo_cambio_situacion,
    COALESCE(e.tot, 0)::NUMERIC(18, 2)                      AS importe_total,
    COALESCE(e.totsie, 0)::NUMERIC(18, 2)                   AS importe_total_sie,
    COALESCE(e.impini, 0)::NUMERIC(18, 2)                   AS importe_inicial,
    NULLIF(BTRIM(e.entref), '')                             AS referencia_cliente,
    ventas.fn_fecha(e.fecpreenv)                            AS fecha_prevista_envio,
    ventas.fn_fecha(e.fecreaenv)                            AS fecha_real_envio,
    ventas.fn_fecha(e.fecpreapt)                            AS fecha_prevista_aprobacion_tecnica,
    ventas.fn_fecha(e.fecreaapt)                            AS fecha_real_aprobacion_tecnica,
    ventas.fn_fecha(e.fecpreape)                            AS fecha_prevista_aprobacion_economica,
    ventas.fn_fecha(e.fecreaape)                            AS fecha_real_aprobacion_economica,
    ventas.fn_fecha(e.fecaprtec)                            AS fecha_aprobacion_tecnica,
    ventas.fn_fecha(e.fecapreco)                            AS fecha_aprobacion_economica,
    ventas.fn_fecha(e.fecden)                               AS fecha_denegacion,
    ventas.fn_fecha(e.fecctr)                               AS fecha_firma_contrato,
    NULLIF(BTRIM(e.codctr), '')                             AS codigo_contrato_convertido,
    NULLIF(BTRIM(e.tex), '')                                AS observaciones
FROM raw.obrctrexp e
LEFT JOIN raw.obrctr o ON o.ide = NULLIF(e.ctride, 0)
LEFT JOIN raw.auxobrexp te ON te.ide = NULLIF(e.tipide, 0)
LEFT JOIN raw.auxobrcts st ON st.ide = NULLIF(e.sitide, 0);

ALTER TABLE ventas.contrato_expedientes ADD PRIMARY KEY (expediente_id);
CREATE INDEX IF NOT EXISTS idx_ven_ctrexp_contrato ON ventas.contrato_expedientes (contrato_id);

COMMENT ON TABLE ventas.contrato_expedientes IS
'F-099. Una fila por expediente de un contrato de obra (raw.obrctrexp): codigo, descripcion, tipo, situacion y su ultimo cambio, importe total, total SIE e inicial, la referencia del cliente y sus fechas (envio, aprobaciones tecnica y economica, denegacion, firma). El expediente NO lleva coeficientes: son del contrato. Clave: expediente_id.';

CREATE TABLE ventas.expediente_situaciones AS
SELECT
    x.ide                                                   AS expediente_situacion_id,
    NULLIF(x.expide, 0)                                     AS expediente_id,
    NULLIF(e.ctride, 0)                                     AS contrato_id,
    ventas.fn_fecha(x.fec)                                  AS fecha,
    NULLIF(x.sitide, 0)                                     AS situacion_id,
    NULLIF(BTRIM(st.cod), '')                               AS situacion_codigo,
    NULLIF(BTRIM(st.res), '')                               AS situacion,
    (COALESCE(x.esmaster, 0) <> 0)                          AS es_master,
    NULLIF(x.master, 0)                                     AS numero_master,
    COALESCE(x.imptot, 0)::NUMERIC(18, 2)                   AS importe_cambio,
    COALESCE(x.tot, 0)::NUMERIC(18, 2)                      AS importe_total,
    COALESCE(x.totsie, 0)::NUMERIC(18, 2)                   AS importe_total_sie,
    NULLIF(BTRIM(x.tex), '')                                AS observaciones
FROM raw.obrctrexpsit x
LEFT JOIN raw.obrctrexp e ON e.ide = NULLIF(x.expide, 0)
LEFT JOIN raw.auxobrcts st ON st.ide = NULLIF(x.sitide, 0);

ALTER TABLE ventas.expediente_situaciones ADD PRIMARY KEY (expediente_situacion_id);
CREATE INDEX IF NOT EXISTS idx_ven_expsit_expediente ON ventas.expediente_situaciones (expediente_id);

COMMENT ON TABLE ventas.expediente_situaciones IS
'F-099. Una fila por cambio de situacion de un expediente (raw.obrctrexpsit): fecha, situacion, si es de master y su numero, el importe del cambio y el total y total SIE del expediente en ese momento. Clave: expediente_situacion_id.';

-- ===========================================================================
-- ventas.contrato_anualidades y ventas.contrato_prorrogas (R9)
-- ===========================================================================

CREATE TABLE ventas.contrato_anualidades AS
SELECT
    a.ide                                                   AS anualidad_id,
    NULLIF(a.ctride, 0)                                     AS contrato_id,
    NULLIF(BTRIM(o.cod), '')                                AS codigo_contrato,
    NULLIF(o.obride, 0)                                     AS obra_id,
    a.pos                                                   AS posicion,
    NULLIF(a.ano, 0)                                        AS anio,
    NULLIF(BTRIM(a.parpre), '')                             AS partida_presupuestaria,
    COALESCE(a.totadj, 0)::NUMERIC(18, 2)                   AS importe_adjudicado,
    COALESCE(a.totamp, 0)::NUMERIC(18, 2)                   AS importe_ampliado,
    COALESCE(a.totcer, 0)::NUMERIC(18, 2)                   AS importe_certificado,
    NULLIF(BTRIM(a.tex), '')                                AS observaciones
FROM raw.obrctranu a
LEFT JOIN raw.obrctr o ON o.ide = NULLIF(a.ctride, 0);

ALTER TABLE ventas.contrato_anualidades ADD PRIMARY KEY (anualidad_id);
CREATE INDEX IF NOT EXISTS idx_ven_ctranu_contrato ON ventas.contrato_anualidades (contrato_id);

COMMENT ON TABLE ventas.contrato_anualidades IS
'F-099. Una fila por anualidad de un contrato de obra (raw.obrctranu): año, partida presupuestaria e importes adjudicado, ampliado y certificado. Clave: anualidad_id.';

CREATE TABLE ventas.contrato_prorrogas AS
SELECT
    p.ide                                                   AS prorroga_id,
    NULLIF(p.ctride, 0)                                     AS contrato_id,
    NULLIF(BTRIM(o.cod), '')                                AS codigo_contrato,
    NULLIF(o.obride, 0)                                     AS obra_id,
    p.pos                                                   AS posicion,
    ventas.fn_fecha(p.fec)                                  AS fecha_acta,
    p.dur::NUMERIC(10, 2)                                   AS duracion_meses,
    NULLIF(p.ctpide, 0)                                     AS tipo_prorroga_id,
    NULLIF(BTRIM(tp.cod), '')                               AS tipo_prorroga_codigo,
    NULLIF(BTRIM(tp.res), '')                               AS tipo_prorroga,
    NULLIF(p.cteide, 0)                                     AS estado_prorroga_id,
    NULLIF(BTRIM(p.tex), '')                                AS observaciones
FROM raw.obrctrpro p
LEFT JOIN raw.obrctr o ON o.ide = NULLIF(p.ctride, 0)
LEFT JOIN raw.auxobrctp tp ON tp.ide = NULLIF(p.ctpide, 0);

ALTER TABLE ventas.contrato_prorrogas ADD PRIMARY KEY (prorroga_id);
CREATE INDEX IF NOT EXISTS idx_ven_ctrpro_contrato ON ventas.contrato_prorrogas (contrato_id);

COMMENT ON TABLE ventas.contrato_prorrogas IS
'F-099. Una fila por prorroga de un contrato de obra (raw.obrctrpro): fecha del acta, duracion en meses, tipo (auxobrctp) y el codigo de su estado (auxobrcte no se ingiere). Las gestiones (obrctrges) tienen 0 filas en Sigrid: no se publican. Clave: prorroga_id.';
