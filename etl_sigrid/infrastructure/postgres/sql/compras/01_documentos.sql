-- etl_sigrid/infrastructure/postgres/sql/compras/01_documentos.sql
-- ============================================================================
-- Documentos de compra tipados: contratos, albaranes (AC/PROF/NTC) y
-- facturas (FR/AB), con cabecera + líneas y trazabilidad resuelta.
--
-- Convenciones Sigrid aplicadas:
--   · cod / res / fec del documento viven en con (mismo ide), NO en la
--     extensión (dca/dcf/ctr).
--   · Proveedor: entide (FK a con) en la extensión; nombre via con.res.
--   · Obra y partida vienen EN LA LÍNEA (dcapro.obride/paride,
--     dcfpro.obride/paride). En contrato la obra está en cabecera
--     (ctr.obride) y la partida en línea (ctrpro.paride).
--   · Trazabilidad por línea: linoriide + docoritip
--       44 = la línea origen es de contrato (ctrpro)
--       14 = la línea origen es de albarán (dcapro)
--   · Importes tot = línea SIN IVA. ivacuo aparte.
--
-- F-083 (2026-09-16) · LO ÚNICO QUE ESTA FEATURE TOCA AQUÍ, y a propósito lo
-- mínimo, porque este fichero es de F-067 y F-067 lo reescribirá entero: el
-- bloque FACTURAS gana CINCO columnas al final —`estado_id`, `estado_codigo`,
-- `estado`, `fecha_factura` y `fecha_alta`—. Ni una de las diez de siempre se
-- toca, se renombra ni cambia de sitio: `compras.facturas` ya está en
-- producción y la consumen Power BI y el MCP.
--
--   · EL ESTADO DE LA FACTURA NO ES EL ESTADO DEL EFECTO. Lo que
--     `compras.vencimientos` publica como `estado_pago` es el estado del
--     EFECTO de pago (`con.est` con `tip = 25`); esto de aquí es el estado del
--     DOCUMENTO en el circuito de aprobación (CON contabilizada, APJO aprobada
--     por jefe de obra, APRADM aprobada Administración, APR aprobado pago,
--     RECH rechazada). Confundirlos es lo que originó esta feature: un listado
--     de «facturas sin aprobar» hecho con `estado_pago` mide otra cosa.
--   · Y NO ESTÁ EN `dcf`: está en `con.est`, la superclase. Es la lección que
--     F-080 aprendió tres veces por las malas.
--   · La traducción va por la PAREJA (tipo de documento, estado): la misma
--     cifra significa otra cosa en una obra (42) o en un contrato (44). Misma
--     guarda que `maestro.obras` (F-073).
--   · LAS DOS FECHAS, separadas por decisión del humano el 2026-09-16: la de
--     la propia factura (`dcf.fecdoc`, la que el proveedor pone en su
--     documento) y la de alta en Sigrid (`con.fec`). Se separan en el 77,8 %
--     de las facturas. `fecha` se queda intacta y es la de ALTA.
--
-- F-084 (2026-09-16) · EL MISMO TRABAJO PARA EL CONTRATO. El bloque CONTRATOS
-- gana TRES columnas al final —`estado_id`, `estado_codigo` y `estado`—, leídas
-- igualmente de `con.est` y traducidas con `tip = 44`. Ni una de las doce de
-- siempre se toca.
--
--   · LA TRADUCCIÓN YA NO ESTÁ COPIADA. F-083 escribió su lateral a mano aquí;
--     F-084 lo factorizó en `compras.fn_estado_documento(p_tip, p_est)`
--     (`00_setup.sql`) y los DOS bloques la llaman con su tipo. Es el criterio
--     6 de la feature, y lo que se gana no son líneas: el tipo de documento
--     pasa a ser argumento obligatorio, así que la unión «solo por estado_id»
--     ya no se puede escribir.
--   · POR QUÉ HACÍA FALTA, y es el hallazgo caro de F-084. Compras pidió
--     perseguir «los contratos que llevan más de tres semanas enviados y sin
--     firmar». La vía natural parecía el circuito de firma, `raw.confir`, y
--     NO SIRVE: de sus 70.346 firmas hay **CERO de contrato** (son de
--     comparativos, facturas y obras). No es un fallo de la ingesta: en el
--     origen tampoco están. Luego esa pregunta SOLO se puede responder por el
--     ESTADO, y con los 818 contratos en «Enviado» se responde desde hoy.
--   · LO QUE SIGUE SIN PODERSE RESPONDER: cuánto lleva un contrato en su
--     estado. El datamart no guarda cuándo cambió, y `con.tiemod` es la última
--     modificación del DOCUMENTO, no la fecha del cambio de estado. La foto
--     diaria que lo daría de verdad es F-067; por eso F-084 no publica ninguna
--     columna de antigüedad, y la ficha lo dice en vez de insinuar un proxy.
--
-- F-067 (2026-10-06) · LAS CONDICIONES DEL CONTRATO. El bloque CONTRATOS gana
-- CINCO columnas al final —`forma_pago_id`, `forma_pago`,
-- `retencion_garantia_porcentaje`, `retencion_garantia_concepto` y
-- `fecha_ultima_modificacion`— y ni una de las quince de siempre se mueve.
--
--   · LA ANTIGÜEDAD DEL ESTADO YA SE SABE, pero NO aquí: la da la foto diaria
--     (`11_historial_estados.sql`, `compras.v_estado_documentos`) desde el día
--     del despliegue. `fecha_ultima_modificacion` es `con.tiemod`, la última
--     modificación del DOCUMENTO, y NO la fecha del cambio de estado (D2 del
--     humano): medido, la firma no la mueve en el 85 % de los comparativos.
--   · LA PENALIZACIÓN NO ES UN CAMPO de Sigrid (`ctr` no la tiene): solo
--     aparece en el texto del contrato, `compras.documento_texto`, en 9.
--
-- F-067 (con F-125, D3) · EL CÓDIGO 2 Y LA NECESIDAD DE COMPRA. Las TRES
-- tablas de líneas (contrato, albarán, factura) ganan al final
-- `codigo_alternativo` (`cod2`), `necesidad_id` (`dncide`) y
-- `necesidad_linea_id` (`dncproide`). El «código alternativo» de Sigrid es el
-- CÓDIGO 2: lo pone el jefe de obra para agrupar o filtrar sus compras en el
-- documento de planificación de compras (DPC, `raw.dnc`) y viaja de la línea
-- de necesidad al albarán (igual en el 99,9 % de las 295.210 enlazadas). El
-- enlace a la necesidad es DIRECTO por `dncide`/`dncproide`, no por
-- `docoritip`/`linoriide`: 378.010 de 1.162.871 líneas de albarán (32,5 %).
--
-- F-128 (2026-10-18) · LA CABECERA ENTERA DE LA FACTURA Y DEL ALBARÁN. Hasta
-- aquí `facturas` y `albaranes` solo daban quién, cuándo y su estado: el
-- importe había que sumarlo de las líneas, que van SIN IVA y sin retenciones.
-- Ahora, AL FINAL y sin mover ni una columna de las de siempre, publican los
-- importes de la cabecera, su obra y centro de cabecera, el contrato de la
-- factura y lo que el proveedor puso en el documento. Medido el 2026-10-17
-- sobre las 167.458 facturas y los 314.042 albaranes de `raw`, 0 excepciones:
--
--   · `totdoc = totbas + totiva`: el TOTAL del documento, CON IVA y ANTES de
--     retenciones (`total_factura` / `total_documento`).
--   · `tot = totpag` en el 100 %: se publica solo `totpag` (`total_a_pagar`).
--   · `totdoc − totpag` es la RETENCIÓN, y es exactamente Σ cuota de los
--     recargos de clase 3 (fiscal), 4 y 5 (garantía) en el 100 % de las
--     facturas: 25,31 M € = 24,04 M garantía + 1,27 M fiscal.
--   · D2-B (humano, 2026-10-17): garantía = clases 4 y 5. El `RETESP` (44
--     facturas, 871.193 €) es de clase 1, DESCUENTO: está en
--     `importe_descuentos` y NO en `importe_retenciones`.
--   · La retención del albarán y la de su factura son LA MISMA vista dos
--     veces: no se suman.
--
-- Los recargos de cada documento (`dcfrec`, `dcarec`) son tablas propias y se
-- construyen ANTES que albaranes y facturas, que los agregan POR DOCUMENTO
-- antes de unirse (guarda de grano). La CUENTA BANCARIA del proveedor que
-- lleva el documento (`ban*`, D4-B) NO va a `compras`: la última sección de
-- este fichero la deja en `compras_restringida.documento_cuenta_bancaria`,
-- solo para el perfil total, y ningún otro bloque la publica ni la lee.
-- Fuera, por decisión del humano: `empide` y `hor` (F-134), el desajuste
-- cabecera-línea (F-093) y los catálogos no ingeridos (`cocide` → F-143).
--
-- F-153 (2026-11-02) · EL ESTADO DEL ALBARÁN. El bloque ALBARANES gana TRES
-- columnas al final —`estado_id`, `estado_codigo` y `estado`—, de `con.est` y
-- traducidas por la pareja con `compras.fn_estado_documento(14, ...)`, como las
-- facturas. Sin `WHERE` ni `JOIN` interno nuevo: un `est` fuera de catálogo (10,
-- todos a 0) se publica igual, con los literales a NULL. El estado NO es
-- `facturado_sigrid` (`dca.estfac`), que difiere en 185 documentos.
--
-- F-172 (2026-11-28) · LA CUENTA CONTABLE Y LA ANALÍTICA DE CADA LÍNEA. Las
-- TRES tablas de líneas ganan AL FINAL, detrás de `necesidad_linea_id`, seis
-- columnas: `cuenta_linea_id`, `codigo_cuenta_linea`, `nombre_cuenta_linea`
-- (`*.cueide`, la cuenta del plan) y `cuenta_analitica_linea_id`,
-- `codigo_cuenta_analitica_linea`, `nombre_cuenta_analitica_linea`
-- (`*.caaide`, la analítica). Ni una columna de siempre se mueve.
--
--   · LA DE LA LÍNEA NO ES LA DE CABECERA: `albaranes.cuenta_contable`
--     (`dca.cueide`) es la del PROVEEDOR; coinciden en 301 de 1.189.718 líneas.
--   · LA FACTURA DE UN ALBARÁN lleva la cuenta PUENTE del proveedor (un 4xx):
--     su gasto está en la línea del albarán, por `albaran_linea_id`.
--   · DOS MÁSCARAS, con los literales del dominio
--     (`etl_sigrid/domain/restriccion_personal.py`, un test los compara): el
--     nombre de una cuenta restringida de personal (CR, F-135) y el de una
--     analítica de contrapartida (CP, F-127: lleva el nombre del trabajador)
--     salen como «(cuenta restringida)»; el id y el código, siempre. El perfil
--     total lee el nombre abierto donde ya lo leía (la ficha dice dónde).
--   · LAS CP SE CALCULAN UNA VEZ, en la tabla temporal `_f172_cuentas_cp`,
--     con el `SELECT` de la CTE `cp` de `contabilidad/08_mayor_analitico.sql`
--     copiado tal cual (un test compara los dos textos). Su clave primaria es
--     la guarda de grano del `LEFT JOIN`. El fichero corre en UNA transacción:
--     `ON COMMIT DROP` la borra al terminar.
--
-- F-177 (2026-12-25) · LA CLASE DEL ALBARÁN. `albaranes` y `albaran_lineas`
-- ganan AL FINAL `clase_albaran`: NORMAL, PREVISION (la referencia del
-- proveedor contiene PREV: coste del cierre sin documento real, y su anulación)
-- o REIMPUTACION (contiene IMPU: mueve coste entre obras o partidas). La
-- decide `stg.fn_clase_albaran(a.entref)`, el único punto de la regla (R4); la
-- línea toma la de su albarán. Solo NORMAL es pendiente de facturar (lo filtran
-- `03_views.sql` y `tesoreria`); `importe_pendiente_facturar` se calcula igual
-- para las tres clases y el coste incurrido no cambia. Ni un documento ni una
-- línea de más o de menos: la función nunca da NULL y el `LEFT JOIN` de las
-- líneas va por la clave primaria de `albaranes`.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- F-172 · LAS CUENTAS ANALÍTICAS DE CONTRAPARTIDA (CP), una vez por build
-- ---------------------------------------------------------------------------
CREATE TEMP TABLE _f172_cuentas_cp ON COMMIT DROP AS
WITH cp_recurso AS (
    -- C3: la CP actual de cada recurso
    SELECT DISTINCT r.caaconide AS cuenta_analitica_id
    FROM raw.res r
    WHERE r.caaconide <> 0
),
centros_cp AS (
    -- D7-b: los centros de coste de esas CP
    SELECT DISTINCT caa.cenide AS centro_coste_id
    FROM raw.caa caa
    JOIN cp_recurso c ON c.cuenta_analitica_id = caa.ide
    WHERE caa.cenide <> 0
),
centro_cp AS (
    -- D9: el centro de coste `CP` de cada empresa
    SELECT n.ide AS centro_coste_id
    FROM raw.cen n
    JOIN raw.con ccp ON ccp.ide = n.ide
    WHERE ccp.cod = 'CP'
),
cp AS (
    -- C3 con D7-b y D9 (F-127). UNION (no ALL): una fila por cuenta
    SELECT c.cuenta_analitica_id
    FROM cp_recurso c
    UNION
    SELECT a.cueide
    FROM raw.apa a
    JOIN raw.con asi ON asi.ide = a.conide
    JOIN raw.caa caa ON caa.ide = a.cueide
    JOIN centros_cp cc ON cc.centro_coste_id = caa.cenide
    WHERE asi.tip = 32 AND COALESCE(a.hab, 0) <> 0
    UNION
    SELECT caa.ide
    FROM raw.caa caa
    JOIN centro_cp k ON k.centro_coste_id = caa.cenide
)
SELECT cuenta_analitica_id FROM cp;

ALTER TABLE _f172_cuentas_cp ADD PRIMARY KEY (cuenta_analitica_id);

-- ---------------------------------------------------------------------------
-- CONTRATOS
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS compras.contratos CASCADE;
CREATE TABLE compras.contratos AS
SELECT
    c.ide                                   AS contrato_id,
    con.cod                                 AS codigo_contrato,
    compras.fn_serie(con.cod)               AS serie,
    con.res                                 AS descripcion,
    compras.fn_sigrid_date(con.fec)         AS fecha,
    NULLIF(c.obride, 0)                     AS obra_id,
    obr_con.cod                             AS codigo_obra,
    obr_con.res                             AS nombre_obra,
    NULLIF(c.entide, 0)                     AS proveedor_id,
    prv_con.res                             AS proveedor_nombre,
    NULLIF(TRIM(c.entcif), '')              AS proveedor_cif,
    NULLIF(c.comide, 0)                     AS comparativo_id,
    -- A PARTIR DE AQUÍ, TODO LO QUE AÑADE F-084, Y VA AL FINAL A PROPÓSITO:
    -- `compras.contratos` ya está en producción y la consumen Power BI y el
    -- MCP. Intercalar `estado` junto a `descripcion` —que es donde se lee
    -- mejor— reordena las columnas de una tabla viva. Misma disciplina que
    -- F-073 en `maestro.obras` y F-083 en `compras.facturas`.
    con.est                                 AS estado_id,        -- código interno del tipo 44
    est.codigo_estado                       AS estado_codigo,    -- mnemónico: EPF, FIR, TER…
    est.nombre_estado                       AS estado,           -- estado_id ya traducido (tipo 44)
    -- F-067: las CONDICIONES del contrato y su última modificación, también
    -- AL FINAL y por el mismo motivo. Ver la cabecera del fichero.
    NULLIF(c.pagide, 0)                     AS forma_pago_id,    -- ctr.pagide -> auxpag
    pag.res                                 AS forma_pago,       -- nombre de la forma de pago
    ret.porcentaje                          AS retencion_garantia_porcentaje,  -- 5 = 5 %
    ret.concepto                            AS retencion_garantia_concepto,
    compras.fn_sigrid_tiempo(con.tiemod)    AS fecha_ultima_modificacion  -- NO es el cambio de estado
FROM raw.ctr c
JOIN raw.con con          ON con.ide = c.ide
LEFT JOIN raw.con obr_con ON obr_con.ide = NULLIF(c.obride, 0)
LEFT JOIN raw.con prv_con ON prv_con.ide = NULLIF(c.entide, 0)
-- F-067: de `raw.auxpag` y no de `compras.formas_pago`, que se construye en
-- `04_formas_pago.sql`, después de este fichero. LEFT: 9 de 19.081 contratos
-- no tienen forma de pago (medido el 2026-10-06).
LEFT JOIN raw.auxpag pag  ON pag.ide = NULLIF(c.pagide, 0)
-- La traducción del estado, con su tipo de documento y su guarda de grano,
-- vive UNA sola vez en `compras.fn_estado_documento` (`00_setup.sql`) y la
-- comparten este bloque y el de FACTURAS: es el criterio 6 de F-084.
-- `LEFT ... ON TRUE` porque un contrato cuyo estado no casara con el catálogo
-- se publica igual, con el literal a NULL. Hoy no le pasa a ninguno: 0
-- huérfanos de 18.978, medido el 2026-09-16.
LEFT JOIN LATERAL compras.fn_estado_documento(44, con.est) est ON TRUE
-- F-067 (R13): la RETENCIÓN DE GARANTÍA, de los recargos y retenciones del
-- contrato (`raw.ctrrec`) cuyo concepto tiene código `RET%`: 6.333 contratos
-- (558368 «Retención garantía 5 % (sobre base imponible)» en 6.172). Los demás
-- conceptos de `ctrrec` son IRPF o van sin código y NO son la retención. El
-- `LIMIT 1` con `ORDER BY` es la guarda de grano: hoy UN contrato tiene dos, y
-- gana la de menor `pos`. `valpor` viene en tanto por uno (0,05) y se publica
-- en tanto por cien (5). Va DETRÁS del lateral del estado, que `test_f084_sql`
-- lee como el primero; y sin `WHERE`, porque el FROM externo no puede tenerlo
-- (el universo de contratos no se filtra, F-084): la correlación va en el ON.
LEFT JOIN LATERAL (
    SELECT ROUND((r.valpor * 100)::NUMERIC, 4) AS porcentaje,
           x.res                               AS concepto
    FROM   raw.ctrrec r
    JOIN   raw.con x ON x.ide = r.recide
                    AND r.docide = c.ide
                    AND x.cod LIKE 'RET%'
    ORDER  BY r.pos, r.ide
    LIMIT  1
) ret ON TRUE;

ALTER TABLE compras.contratos ADD PRIMARY KEY (contrato_id);
CREATE INDEX idx_com_ctr_obra ON compras.contratos (obra_id);
CREATE INDEX idx_com_ctr_prv  ON compras.contratos (proveedor_id);
CREATE INDEX idx_com_ctr_est  ON compras.contratos (estado_id);

DROP TABLE IF EXISTS compras.contrato_lineas CASCADE;
CREATE TABLE compras.contrato_lineas AS
SELECT
    l.ide                                   AS linea_id,
    l.docide                                AS contrato_id,
    NULLIF(l.proide, 0)                     AS producto_id,
    l.res                                   AS descripcion,
    l.unimed                                AS unidad_medida,
    NULLIF(l.paride, 0)                     AS partida_id,
    NULLIF(l.cenide, 0)                     AS centro_coste_id,
    COALESCE(l.can, 0)::NUMERIC(20, 6)      AS cantidad,
    COALESCE(l.pre, 0)::NUMERIC(20, 6)      AS precio,
    COALESCE(l.tot, 0)::NUMERIC(18, 2)      AS importe,          -- sin IVA
    COALESCE(l.ivacuo, 0)::NUMERIC(18, 2)   AS cuota_iva,
    COALESCE(l.canser, 0)::NUMERIC(20, 6)   AS cantidad_servida,
    -- F-067 (D3): el CÓDIGO 2 y la NECESIDAD de compra, AL FINAL. Ver la
    -- cabecera del fichero. Vacío y 0 de Sigrid son NULL.
    NULLIF(btrim(l.cod2), '')               AS codigo_alternativo,  -- «código 2»
    NULLIF(l.dncide, 0)                     AS necesidad_id,        -- dnc: el DPC
    NULLIF(l.dncproide, 0)                  AS necesidad_linea_id,  -- dncpro
    -- F-172: la cuenta y la analítica de la LÍNEA, AL FINAL (no las de cabecera).
    NULLIF(l.cueide, 0)                     AS cuenta_linea_id,
    cue.cod                                 AS codigo_cuenta_linea,
    CASE WHEN cue.cod ~ '^(640|641|642|643|644|645|649|465|466|476|460|461|544|4753)'
         THEN '(cuenta restringida)' ELSE cue.res END AS nombre_cuenta_linea,
    NULLIF(l.caaide, 0)                     AS cuenta_analitica_linea_id,
    ana.cod                                 AS codigo_cuenta_analitica_linea,
    CASE WHEN cp.cuenta_analitica_id IS NOT NULL
         THEN '(cuenta restringida)' ELSE ana.res END AS nombre_cuenta_analitica_linea
FROM raw.ctrpro l
LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0)
LEFT JOIN raw.con ana ON ana.ide = NULLIF(l.caaide, 0)
LEFT JOIN _f172_cuentas_cp cp ON cp.cuenta_analitica_id = NULLIF(l.caaide, 0)
WHERE EXISTS (SELECT 1 FROM raw.ctr c WHERE c.ide = l.docide);

ALTER TABLE compras.contrato_lineas ADD PRIMARY KEY (linea_id);
CREATE INDEX idx_com_ctrlin_ctr ON compras.contrato_lineas (contrato_id);
CREATE INDEX idx_com_ctrlin_par ON compras.contrato_lineas (partida_id);

-- ---------------------------------------------------------------------------
-- RECARGOS Y RETENCIONES DE CADA DOCUMENTO (F-128)
--
-- Una fila por recargo de la cabecera (`dcfrec`, `dcarec`) cuyo documento
-- existe, mismo patrón que las líneas. 0 huérfanos y 0 `(docide, pos)`
-- repetidos (medido el 2026-10-17); 10 facturas repiten concepto en dos
-- posiciones, por eso la clave es `recargo_id` y no el concepto. La clase sale
-- de `compras.fn_clase_recargo` y la marca de garantía de
-- `compras.fn_es_retencion_garantia` (D2-B: clases 4 y 5; `RETESP` no).
-- `valpor` viene en tanto por uno y se publica en tanto por cien, como el
-- porcentaje de garantía del contrato (F-067). LEFT al concepto: 3 recargos no
-- tienen concepto. Van ANTES que albaranes y facturas porque ellos los
-- agregan; ninguno depende de estos con `CASCADE`.
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS compras.factura_recargos CASCADE;
CREATE TABLE compras.factura_recargos AS
SELECT
    r.ide                                   AS recargo_id,
    r.docide                                AS factura_id,
    r.pos                                   AS posicion,
    NULLIF(r.recide, 0)                     AS concepto_id,
    cpt.cod                                 AS codigo_concepto,
    cpt.res                                 AS concepto,
    compras.fn_clase_recargo(r.reccla)      AS clase_recargo,
    compras.fn_es_retencion_garantia(r.reccla) AS es_retencion_garantia,
    COALESCE(r.bas, 0)::NUMERIC(18, 2)      AS base,
    ROUND((r.valpor * 100)::NUMERIC, 4)     AS porcentaje,       -- 5 = 5 %
    COALESCE(r.cuo, 0)::NUMERIC(18, 2)      AS cuota,
    COALESCE(r.ivacuo, 0)::NUMERIC(18, 2)   AS cuota_iva,
    COALESCE(r.valfij <> 0, FALSE)          AS valor_fijo,       -- importe fijo, no %
    NULLIF(r.cueide, 0)                     AS cuenta_id,
    cue.cod                                 AS cuenta_contable
FROM raw.dcfrec r
LEFT JOIN raw.con cpt ON cpt.ide = r.recide
LEFT JOIN raw.con cue ON cue.ide = NULLIF(r.cueide, 0)
WHERE EXISTS (SELECT 1 FROM raw.dcf f WHERE f.ide = r.docide);

ALTER TABLE compras.factura_recargos ADD PRIMARY KEY (recargo_id);
CREATE INDEX idx_com_facrec_fac ON compras.factura_recargos (factura_id);
CREATE INDEX idx_com_facrec_gar ON compras.factura_recargos (es_retencion_garantia);

DROP TABLE IF EXISTS compras.albaran_recargos CASCADE;
CREATE TABLE compras.albaran_recargos AS
SELECT
    r.ide                                   AS recargo_id,
    r.docide                                AS albaran_id,
    r.pos                                   AS posicion,
    NULLIF(r.recide, 0)                     AS concepto_id,
    cpt.cod                                 AS codigo_concepto,
    cpt.res                                 AS concepto,
    compras.fn_clase_recargo(r.reccla)      AS clase_recargo,
    compras.fn_es_retencion_garantia(r.reccla) AS es_retencion_garantia,
    COALESCE(r.bas, 0)::NUMERIC(18, 2)      AS base,
    ROUND((r.valpor * 100)::NUMERIC, 4)     AS porcentaje,       -- 5 = 5 %
    COALESCE(r.cuo, 0)::NUMERIC(18, 2)      AS cuota,
    COALESCE(r.ivacuo, 0)::NUMERIC(18, 2)   AS cuota_iva,
    COALESCE(r.valfij <> 0, FALSE)          AS valor_fijo,       -- importe fijo, no %
    NULLIF(r.cueide, 0)                     AS cuenta_id,
    cue.cod                                 AS cuenta_contable
FROM raw.dcarec r
LEFT JOIN raw.con cpt ON cpt.ide = r.recide
LEFT JOIN raw.con cue ON cue.ide = NULLIF(r.cueide, 0)
WHERE EXISTS (SELECT 1 FROM raw.dca a WHERE a.ide = r.docide);

ALTER TABLE compras.albaran_recargos ADD PRIMARY KEY (recargo_id);
CREATE INDEX idx_com_albrec_alb ON compras.albaran_recargos (albaran_id);
CREATE INDEX idx_com_albrec_gar ON compras.albaran_recargos (es_retencion_garantia);

-- ---------------------------------------------------------------------------
-- ALBARANES (series AC = albarán, PROF = proforma/cert. subcontrata, NTC…)
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS compras.albaranes CASCADE;
CREATE TABLE compras.albaranes AS
SELECT
    a.ide                                   AS albaran_id,
    con.cod                                 AS codigo_albaran,
    compras.fn_serie(con.cod)               AS serie,
    compras.fn_tipo_documento(14, compras.fn_serie(con.cod)) AS tipo_documento,
    con.res                                 AS descripcion,
    compras.fn_sigrid_date(con.fec)         AS fecha,
    NULLIF(a.ctride, 0)                     AS contrato_id,
    NULLIF(a.comide, 0)                     AS comparativo_id,
    NULLIF(a.entide, 0)                     AS proveedor_id,
    prv_con.res                             AS proveedor_nombre,
    NULLIF(TRIM(a.entcif), '')              AS proveedor_cif,
    NULLIF(TRIM(a.entref), '')              AS referencia_proveedor,
    -- A PARTIR DE AQUÍ, TODO LO QUE AÑADE F-128, Y VA AL FINAL A PROPÓSITO:
    -- `compras.albaranes` está en producción (Power BI, MCP). Ver la cabecera
    -- del fichero. Proformas y notas incluidas: el grano no cambia.
    -- Los importes de la cabecera. `total_documento` = base + IVA, ANTES de
    -- retenciones; `importe_retenciones` = lo que se retiene (fiscal +
    -- garantía). La retención del albarán y la de su factura NO se suman.
    COALESCE(a.impbru, 0)::NUMERIC(18, 2)   AS importe_bruto,
    COALESCE(a.impnet, 0)::NUMERIC(18, 2)   AS importe_neto,
    COALESCE(a.impdes, 0)::NUMERIC(18, 2)   AS importe_descuentos,
    COALESCE(a.imprec, 0)::NUMERIC(18, 2)   AS importe_recargos,
    COALESCE(a.totbas, 0)::NUMERIC(18, 2)   AS base_imponible,   -- SIN IVA
    COALESCE(a.totiva, 0)::NUMERIC(18, 2)   AS cuota_iva,
    COALESCE(a.totdoc, 0)::NUMERIC(18, 2)   AS total_documento,  -- CON IVA, antes de retenciones
    (COALESCE(a.totdoc, 0) - COALESCE(a.totpag, 0))::NUMERIC(18, 2) AS importe_retenciones,
    COALESCE(rec.garantia, 0)::NUMERIC(18, 2) AS importe_retencion_garantia,  -- clases 4 y 5
    COALESCE(rec.fiscal, 0)::NUMERIC(18, 2) AS importe_retencion_fiscal,      -- clase 3
    COALESCE(a.totpag, 0)::NUMERIC(18, 2)   AS total_a_pagar,    -- `tot` = `totpag` (100 %)
    compras.fn_sigrid_date(a.fecdoc)        AS fecha_documento,  -- la del documento del proveedor
    NULLIF(a.pagide, 0)                     AS forma_pago_id,
    pag.res                                 AS forma_pago,
    NULLIF(a.efeide, 0)                     AS medio_pago_id,
    efp.res                                 AS medio_pago,
    cue.cod                                 AS cuenta_contable,
    -- Obra y centro de CABECERA (D1-A): para auditar el documento. Para
    -- imputar coste manda la obra de la LÍNEA (`albaran_lineas.obra_id`).
    NULLIF(a.obride, 0)                     AS obra_cabecera_id,
    obr.cod                                 AS codigo_obra_cabecera,
    obr.res                                 AS nombre_obra_cabecera,
    NULLIF(a.cenide, 0)                     AS centro_coste_cabecera_id,
    cen.cod                                 AS codigo_centro_coste_cabecera,
    cen.res                                 AS nombre_centro_coste_cabecera,
    NULLIF(a.caaide, 0)                     AS cuenta_analitica_cabecera_id,
    -- Lo que el proveedor puso en el DOCUMENTO, que puede no ser su ficha de hoy.
    NULLIF(btrim(a.entcod), '')             AS proveedor_codigo,
    NULLIF(btrim(a.entres), '')             AS proveedor_nombre_documento,
    NULLIF(btrim(a.entciftip), '')          AS proveedor_tipo_identificacion,
    NULLIF(btrim(a.entcifpai), '')          AS proveedor_pais_identificacion,
    COALESCE(a.ivadif <> 0, FALSE)          AS iva_diferido,
    compras.fn_sigrid_date(a.fecent)        AS fecha_entrega_prevista,
    compras.fn_sigrid_date(a.feclim)        AS fecha_limite,
    COALESCE(a.estfac = 1, FALSE)           AS facturado_sigrid,
    compras.fn_sigrid_date(a.fecfac)        AS fecha_facturacion,
    NULLIF(a.idefac, 0)                     AS factura_cabecera_id,  -- la buena es por línea
    -- F-153: AL FINAL, como F-128. `con.est` y su traducción, por la pareja.
    con.est                                 AS estado_id,        -- código interno del tipo 14
    est.codigo_estado                       AS estado_codigo,    -- PDT, COM, CON, FAC
    est.nombre_estado                       AS estado,           -- ya traducido (tipo 14)
    -- F-177: AL FINAL. NORMAL, PREVISION o REIMPUTACION, por la referencia.
    stg.fn_clase_albaran(a.entref)          AS clase_albaran
FROM raw.dca a
JOIN raw.con con          ON con.ide = a.ide
LEFT JOIN raw.con prv_con ON prv_con.ide = NULLIF(a.entide, 0)
-- F-153: el estado, por la pareja (tipo, estado), como en FACTURAS.
LEFT JOIN LATERAL compras.fn_estado_documento(14, con.est) est ON TRUE
-- F-128: todos LEFT y ningún `WHERE` externo: los 314.042 documentos siguen.
-- La forma y el medio de pago, de `raw` y no de `compras.formas_pago`, que se
-- construye después (`04_formas_pago.sql`), como en CONTRATOS.
LEFT JOIN raw.auxpag pag  ON pag.ide = NULLIF(a.pagide, 0)
LEFT JOIN raw.auxefp efp  ON efp.ide = NULLIF(a.efeide, 0)
LEFT JOIN raw.con cue     ON cue.ide = NULLIF(a.cueide, 0)
LEFT JOIN raw.con obr     ON obr.ide = NULLIF(a.obride, 0)
LEFT JOIN raw.con cen     ON cen.ide = NULLIF(a.cenide, 0)
-- Las retenciones, AGREGADAS POR ALBARÁN antes de unirse: es la guarda de
-- grano (un albarán con dos recargos no puede salir dos veces).
LEFT JOIN (
    SELECT albaran_id,
           SUM(cuota) FILTER (WHERE es_retencion_garantia) AS garantia,
           SUM(cuota) FILTER (WHERE clase_recargo = 'RETENCION_FISCAL') AS fiscal
    FROM   compras.albaran_recargos
    GROUP  BY albaran_id
) rec ON rec.albaran_id = a.ide;

ALTER TABLE compras.albaranes ADD PRIMARY KEY (albaran_id);
CREATE INDEX idx_com_alb_ctr ON compras.albaranes (contrato_id);
CREATE INDEX idx_com_alb_prv ON compras.albaranes (proveedor_id);
CREATE INDEX idx_com_alb_tip ON compras.albaranes (tipo_documento);
CREATE INDEX idx_com_alb_est ON compras.albaranes (estado_id);

DROP TABLE IF EXISTS compras.albaran_lineas CASCADE;
CREATE TABLE compras.albaran_lineas AS
SELECT
    l.ide                                   AS linea_id,
    l.docide                                AS albaran_id,
    NULLIF(l.obride, 0)                     AS obra_id,
    NULLIF(l.paride, 0)                     AS partida_id,
    NULLIF(l.proide, 0)                     AS producto_id,
    l.res                                   AS descripcion,
    l.unimed                                AS unidad_medida,
    NULLIF(l.cenide, 0)                     AS centro_coste_id,
    COALESCE(l.can, 0)::NUMERIC(20, 6)      AS cantidad,
    COALESCE(l.pre, 0)::NUMERIC(20, 6)      AS precio,
    COALESCE(l.tot, 0)::NUMERIC(18, 2)      AS importe,          -- sin IVA
    COALESCE(l.ivacuo, 0)::NUMERIC(18, 2)   AS cuota_iva,
    COALESCE(l.canfac, 0)::NUMERIC(20, 6)   AS cantidad_facturada,
    -- Trazabilidad a contrato (docoritip=44)
    CASE WHEN l.docoritip = 44 THEN NULLIF(l.linoriide, 0) END AS contrato_linea_id,
    CASE WHEN l.docoritip = 44 THEN NULLIF(l.docoriide, 0) END AS contrato_id_linea,
    -- Ratio facturado y pendiente de facturar (sin IVA).
    -- can=0: línea replicada no recibida (patrón Sigrid) o ajuste; si además
    -- tot=0, el pendiente es 0. Si canfac cubre can, pendiente 0 o negativo
    -- (sobrefacturación: se conserva el signo como información).
    CASE
        WHEN COALESCE(l.can, 0) = 0 THEN
            CASE WHEN COALESCE(l.canfac, 0) <> 0 THEN 0::NUMERIC(18,2)
                 ELSE COALESCE(l.tot, 0)::NUMERIC(18,2) END
        ELSE
            ROUND((COALESCE(l.tot, 0)
                   * (1 - COALESCE(l.canfac, 0) / l.can))::NUMERIC, 2)
    END                                     AS importe_pendiente_facturar,
    -- F-067 (D3): el CÓDIGO 2 y la NECESIDAD de compra, AL FINAL. Ver la
    -- cabecera del fichero. Vacío y 0 de Sigrid son NULL.
    NULLIF(btrim(l.cod2), '')               AS codigo_alternativo,  -- «código 2»
    NULLIF(l.dncide, 0)                     AS necesidad_id,        -- dnc: el DPC
    NULLIF(l.dncproide, 0)                  AS necesidad_linea_id,  -- dncpro
    -- F-172: la cuenta y la analítica de la LÍNEA, AL FINAL (no las de cabecera).
    NULLIF(l.cueide, 0)                     AS cuenta_linea_id,
    cue.cod                                 AS codigo_cuenta_linea,
    CASE WHEN cue.cod ~ '^(640|641|642|643|644|645|649|465|466|476|460|461|544|4753)'
         THEN '(cuenta restringida)' ELSE cue.res END AS nombre_cuenta_linea,
    NULLIF(l.caaide, 0)                     AS cuenta_analitica_linea_id,
    ana.cod                                 AS codigo_cuenta_analitica_linea,
    CASE WHEN cp.cuenta_analitica_id IS NOT NULL
         THEN '(cuenta restringida)' ELSE ana.res END AS nombre_cuenta_analitica_linea,
    -- F-177: AL FINAL, la clase de su albarán. El `WHERE EXISTS` mira `raw.dca`
    -- y `compras.albaranes` une `raw.con` con JOIN: una línea puede quedarse sin
    -- su albarán en esa tabla. Quien evita el NULL es el COALESCE (NORMAL).
    COALESCE(alb.clase_albaran, 'NORMAL')   AS clase_albaran
FROM raw.dcapro l
LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0)
LEFT JOIN raw.con ana ON ana.ide = NULLIF(l.caaide, 0)
LEFT JOIN _f172_cuentas_cp cp ON cp.cuenta_analitica_id = NULLIF(l.caaide, 0)
-- F-177: por la clave primaria de `compras.albaranes` (creada arriba): no
-- multiplica líneas.
LEFT JOIN compras.albaranes alb ON alb.albaran_id = l.docide
WHERE EXISTS (SELECT 1 FROM raw.dca a WHERE a.ide = l.docide);

ALTER TABLE compras.albaran_lineas ADD PRIMARY KEY (linea_id);
CREATE INDEX idx_com_alblin_alb ON compras.albaran_lineas (albaran_id);
CREATE INDEX idx_com_alblin_obr ON compras.albaran_lineas (obra_id);
CREATE INDEX idx_com_alblin_par ON compras.albaran_lineas (partida_id);
CREATE INDEX idx_com_alblin_ctl ON compras.albaran_lineas (contrato_linea_id);
-- F-067: el albarán se cruza con su línea de necesidad (`descompuestos`, PLANIF_JO).
CREATE INDEX idx_com_alblin_ncl ON compras.albaran_lineas (necesidad_linea_id);

-- ---------------------------------------------------------------------------
-- FACTURAS (series FR/FRGG = factura, AB/ABGG = abono)
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS compras.facturas CASCADE;
CREATE TABLE compras.facturas AS
SELECT
    f.ide                                   AS factura_id,
    con.cod                                 AS codigo_factura,
    compras.fn_serie(con.cod)               AS serie,
    compras.fn_tipo_documento(15, compras.fn_serie(con.cod)) AS tipo_documento,
    con.res                                 AS descripcion,
    compras.fn_sigrid_date(con.fec)         AS fecha,
    NULLIF(f.entide, 0)                     AS proveedor_id,
    prv_con.res                             AS proveedor_nombre,
    NULLIF(TRIM(f.entcif), '')              AS proveedor_cif,
    NULLIF(TRIM(f.entref), '')              AS referencia_proveedor,
    -- A PARTIR DE AQUÍ, TODO LO QUE AÑADE F-083, Y VA AL FINAL A PROPÓSITO.
    -- Esto es una tabla y PostgreSQL no obligaría, pero el consumidor sí:
    -- intercalar `estado` entre `tipo_documento` y `descripcion` —que es donde
    -- se lee mejor— reordena las columnas de una tabla que ya está en
    -- producción. Misma disciplina que F-073 en `maestro.obras`.
    con.est                                 AS estado_id,        -- código interno del tipo 15
    est.codigo_estado                       AS estado_codigo,    -- mnemónico: APR, CON, APJO…
    est.nombre_estado                       AS estado,           -- estado_id ya traducido (tipo 15)
    compras.fn_sigrid_date(f.fecdoc)        AS fecha_factura,    -- la del documento del proveedor
    compras.fn_sigrid_date(con.fec)         AS fecha_alta,       -- la de alta en Sigrid (= `fecha`)
    -- F-128: LA CABECERA ENTERA, también AL FINAL. Ver la cabecera del fichero.
    -- `total_factura` = base + IVA, CON IVA y ANTES de retenciones;
    -- `importe_retenciones` = `total_factura − total_a_pagar` = garantía +
    -- fiscal en el 100 % (D2-B; el `RETESP` está en `importe_descuentos`).
    COALESCE(f.impbru, 0)::NUMERIC(18, 2)   AS importe_bruto,
    COALESCE(f.impnet, 0)::NUMERIC(18, 2)   AS importe_neto,
    COALESCE(f.impdes, 0)::NUMERIC(18, 2)   AS importe_descuentos,
    COALESCE(f.imprec, 0)::NUMERIC(18, 2)   AS importe_recargos,
    COALESCE(f.totbas, 0)::NUMERIC(18, 2)   AS base_imponible,   -- SIN IVA
    COALESCE(f.totiva, 0)::NUMERIC(18, 2)   AS cuota_iva,
    COALESCE(f.totdoc, 0)::NUMERIC(18, 2)   AS total_factura,    -- CON IVA, antes de retenciones
    (COALESCE(f.totdoc, 0) - COALESCE(f.totpag, 0))::NUMERIC(18, 2) AS importe_retenciones,
    COALESCE(rec.garantia, 0)::NUMERIC(18, 2) AS importe_retencion_garantia,  -- clases 4 y 5
    COALESCE(rec.fiscal, 0)::NUMERIC(18, 2) AS importe_retencion_fiscal,      -- clase 3
    COALESCE(f.totpag, 0)::NUMERIC(18, 2)   AS total_a_pagar,    -- `tot` = `totpag` (100 %)
    -- El contrato de CABECERA: 86.664 facturas; la línea directa a contrato
    -- solo cubre 6.991.
    NULLIF(f.ctride, 0)                     AS contrato_id,
    -- Obra y centro de CABECERA (D1-A): para auditar la factura. Para imputar
    -- coste manda la obra de la LÍNEA (`factura_lineas.obra_id`).
    NULLIF(f.obride, 0)                     AS obra_cabecera_id,
    obr.cod                                 AS codigo_obra_cabecera,
    obr.res                                 AS nombre_obra_cabecera,
    NULLIF(f.cenide, 0)                     AS centro_coste_cabecera_id,
    cen.cod                                 AS codigo_centro_coste_cabecera,
    cen.res                                 AS nombre_centro_coste_cabecera,
    NULLIF(f.caaide, 0)                     AS cuenta_analitica_cabecera_id,
    -- Lo que el proveedor puso en el DOCUMENTO, que puede no ser su ficha de hoy.
    NULLIF(btrim(f.entcod), '')             AS proveedor_codigo,
    NULLIF(btrim(f.entres), '')             AS proveedor_nombre_documento,
    NULLIF(btrim(f.entciftip), '')          AS proveedor_tipo_identificacion,
    NULLIF(btrim(f.entcifpai), '')          AS proveedor_pais_identificacion,
    COALESCE(f.ivadif <> 0, FALSE)          AS iva_diferido,
    COALESCE(f.tipisp <> 0, FALSE)          AS inversion_sujeto_pasivo,
    compras.fn_sigrid_date(f.fecent)        AS fecha_entrega_prevista,
    compras.fn_sigrid_date(f.feclim)        AS fecha_limite
FROM raw.dcf f
JOIN raw.con con          ON con.ide = f.ide
LEFT JOIN raw.con prv_con ON prv_con.ide = NULLIF(f.entide, 0)
-- LEFT y no JOIN: una factura cuyo estado no casara con el catálogo se
-- publica igual, con el literal a NULL. Hoy no hay ninguna (0 huérfanas de
-- 165.866, medido el 2026-09-16), y por eso mismo un JOIN parecería inocente.
-- El `LIMIT 1` con `ORDER BY` es la guarda de grano: `(tip, est)` es único hoy
-- —21 de 21 en el tipo 15, ni un par repetido en las 193 filas del catálogo— y
-- esta tabla no puede depender de un dato de origen que nadie controla.
--
-- F-084 (2026-09-16): este lateral estaba escrito a mano aquí desde F-083, y
-- CONTRATOS necesitaba el mismo con otro tipo. En vez de copiarlo, la
-- traducción se factorizó en `compras.fn_estado_documento` (`00_setup.sql`),
-- que conserva el LEFT, el `ORDER BY` y el `LIMIT 1` intactos y además
-- convierte el tipo de documento en argumento obligatorio. La proyección de
-- arriba no cambia ni una letra: la función devuelve `codigo_estado` y
-- `nombre_estado`, los mismos nombres que tenía el lateral.
LEFT JOIN LATERAL compras.fn_estado_documento(15, con.est) est ON TRUE
-- F-128: los joins nuevos van DETRÁS del lateral del estado (lo lee
-- `test_f083_sql` como el primero), todos LEFT y sin `WHERE` externo:
-- count(compras.facturas) = count(raw.dcf).
LEFT JOIN raw.con obr     ON obr.ide = NULLIF(f.obride, 0)
LEFT JOIN raw.con cen     ON cen.ide = NULLIF(f.cenide, 0)
-- Las retenciones, AGREGADAS POR FACTURA antes de unirse (guarda de grano).
LEFT JOIN (
    SELECT factura_id,
           SUM(cuota) FILTER (WHERE es_retencion_garantia) AS garantia,
           SUM(cuota) FILTER (WHERE clase_recargo = 'RETENCION_FISCAL') AS fiscal
    FROM   compras.factura_recargos
    GROUP  BY factura_id
) rec ON rec.factura_id = f.ide;

ALTER TABLE compras.facturas ADD PRIMARY KEY (factura_id);
CREATE INDEX idx_com_fac_est ON compras.facturas (estado_id);
CREATE INDEX idx_com_fac_prv ON compras.facturas (proveedor_id);
CREATE INDEX idx_com_fac_tip ON compras.facturas (tipo_documento);

DROP TABLE IF EXISTS compras.factura_lineas CASCADE;
CREATE TABLE compras.factura_lineas AS
SELECT
    l.ide                                   AS linea_id,
    l.docide                                AS factura_id,
    NULLIF(l.obride, 0)                     AS obra_id,
    NULLIF(l.paride, 0)                     AS partida_id,
    NULLIF(l.proide, 0)                     AS producto_id,
    l.res                                   AS descripcion,
    l.unimed                                AS unidad_medida,
    NULLIF(l.cenide, 0)                     AS centro_coste_id,
    COALESCE(l.can, 0)::NUMERIC(20, 6)      AS cantidad,
    COALESCE(l.pre, 0)::NUMERIC(20, 6)      AS precio,
    COALESCE(l.tot, 0)::NUMERIC(18, 2)      AS importe,          -- sin IVA
    COALESCE(l.ivacuo, 0)::NUMERIC(18, 2)   AS cuota_iva,
    -- Trazabilidad: a albarán (14) o directa a contrato (44)
    CASE WHEN l.docoritip = 14 THEN NULLIF(l.linoriide, 0) END AS albaran_linea_id,
    CASE WHEN l.docoritip = 14 THEN NULLIF(l.docoriide, 0) END AS albaran_id,
    CASE WHEN l.docoritip = 44 THEN NULLIF(l.linoriide, 0) END AS contrato_linea_id,
    CASE WHEN l.docoritip = 44 THEN NULLIF(l.docoriide, 0) END AS contrato_id_directo,
    -- F-067 (D3): el CÓDIGO 2 y la NECESIDAD de compra, AL FINAL. Ver la
    -- cabecera del fichero. Vacío y 0 de Sigrid son NULL.
    NULLIF(btrim(l.cod2), '')               AS codigo_alternativo,  -- «código 2»
    NULLIF(l.dncide, 0)                     AS necesidad_id,        -- dnc: el DPC
    NULLIF(l.dncproide, 0)                  AS necesidad_linea_id,  -- dncpro
    -- F-172: la cuenta y la analítica de la LÍNEA, AL FINAL (no las de cabecera).
    NULLIF(l.cueide, 0)                     AS cuenta_linea_id,
    cue.cod                                 AS codigo_cuenta_linea,
    CASE WHEN cue.cod ~ '^(640|641|642|643|644|645|649|465|466|476|460|461|544|4753)'
         THEN '(cuenta restringida)' ELSE cue.res END AS nombre_cuenta_linea,
    NULLIF(l.caaide, 0)                     AS cuenta_analitica_linea_id,
    ana.cod                                 AS codigo_cuenta_analitica_linea,
    CASE WHEN cp.cuenta_analitica_id IS NOT NULL
         THEN '(cuenta restringida)' ELSE ana.res END AS nombre_cuenta_analitica_linea
FROM raw.dcfpro l
LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0)
LEFT JOIN raw.con ana ON ana.ide = NULLIF(l.caaide, 0)
LEFT JOIN _f172_cuentas_cp cp ON cp.cuenta_analitica_id = NULLIF(l.caaide, 0)
WHERE EXISTS (SELECT 1 FROM raw.dcf f WHERE f.ide = l.docide);

ALTER TABLE compras.factura_lineas ADD PRIMARY KEY (linea_id);
CREATE INDEX idx_com_faclin_fac ON compras.factura_lineas (factura_id);
CREATE INDEX idx_com_faclin_obr ON compras.factura_lineas (obra_id);
CREATE INDEX idx_com_faclin_par ON compras.factura_lineas (partida_id);
CREATE INDEX idx_com_faclin_alb ON compras.factura_lineas (albaran_linea_id);
CREATE INDEX idx_com_faclin_ctl ON compras.factura_lineas (contrato_linea_id);

-- >>> F-128 CUENTA BANCARIA (inicio)
-- ---------------------------------------------------------------------------
-- LA CUENTA BANCARIA DEL PROVEEDOR EN CADA DOCUMENTO (F-128, D4-B)
--
-- ACCESO RESTRINGIDO: `compras_restringida` solo la lee el perfil total del
-- MCP. Decisión del humano del 2026-10-17 (D4-B): la cuenta que lleva cada
-- factura o albarán es dato del proveedor (y personal si es autónomo), así que
-- NO va a `compras`. `apply_grants` concede y veta POR ESQUEMA: esta tabla
-- queda vetada al rol estándar y fuera del perfil restringido (F-141) sin
-- tocar `grants.py`, `settings.py` ni `02_roles.sql`.
--
-- Universo: `ban` (la cuenta completa, texto) informado. Es el superconjunto
-- medido el 2026-10-17: ningún documento tiene `bancue`, `bandig` ni `banban`
-- sin `ban`. ~17.706 facturas y ~17.756 albaranes (proformas y notas
-- incluidas); 0 `ide` comunes entre `dcf` y `dca`, así que `documento_id` vale
-- de clave. `cuenta_bancaria` va tal cual (IBAN o CCC, sin normalizar ni
-- convertir): es la cuenta que llevaba el DOCUMENTO, no la ficha actual del
-- proveedor. Fuera: `bantipide` (su catálogo `auxcueban` no se ingiere y no
-- predice el formato) y `dca.banide` (cuenta PROPIA, interna).
--
-- Va AL FINAL del fichero y nadie la lee: ningún otro bloque ni objeto fuera
-- de `compras_restringida` puede publicar `ban`, `bancue` o `bandig` ni leer
-- esta tabla (lo barre `tests/test_f128_restringida.py`).
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS compras_restringida.documento_cuenta_bancaria CASCADE;
CREATE TABLE compras_restringida.documento_cuenta_bancaria AS
WITH doc AS (
    SELECT f.ide, 'FACTURA'::TEXT AS tipo, f.fecdoc, f.entide, f.banban, f.bansuc,
           f.bandig, f.bancue, f.ban
    FROM raw.dcf f WHERE NULLIF(btrim(f.ban), '') IS NOT NULL
    UNION ALL
    SELECT a.ide, 'ALBARAN'::TEXT AS tipo, a.fecdoc, a.entide, a.banban, a.bansuc,
           a.bandig, a.bancue, a.ban
    FROM raw.dca a WHERE NULLIF(btrim(a.ban), '') IS NOT NULL
)
SELECT
    d.ide                                   AS documento_id,
    d.tipo                                  AS tipo_documento,     -- FACTURA / ALBARAN
    dcon.cod                                AS codigo_documento,
    compras.fn_sigrid_date(d.fecdoc)        AS fecha_documento,
    NULLIF(d.entide, 0)                     AS proveedor_id,
    prv.res                                 AS proveedor_nombre,
    NULLIF(d.banban, 0)                     AS banco_id,
    bb.res                                  AS banco,
    NULLIF(d.bansuc, 0)                     AS sucursal_id,
    bs.res                                  AS sucursal,
    NULLIF(btrim(d.bandig), '')             AS digitos_control,
    NULLIF(btrim(d.bancue), '')             AS numero_cuenta,
    btrim(d.ban)                            AS cuenta_bancaria     -- la del DOCUMENTO
FROM doc d
LEFT JOIN raw.con dcon   ON dcon.ide = d.ide
LEFT JOIN raw.con prv    ON prv.ide = NULLIF(d.entide, 0)
LEFT JOIN raw.auxban bb  ON bb.ide = NULLIF(d.banban, 0)
LEFT JOIN raw.auxban bs  ON bs.ide = NULLIF(d.bansuc, 0);

ALTER TABLE compras_restringida.documento_cuenta_bancaria ADD PRIMARY KEY (documento_id);
CREATE INDEX ix_comr_doc_cuenta_prv ON compras_restringida.documento_cuenta_bancaria (proveedor_id);

COMMENT ON TABLE compras_restringida.documento_cuenta_bancaria IS
'ACCESO RESTRINGIDO: solo el perfil total del MCP. La cuenta bancaria del proveedor '
'que lleva cada factura (raw.dcf) o albaran (raw.dca, con proformas y notas) con la '
'cuenta informada: una fila por documento. Es la cuenta del DOCUMENTO, no la ficha '
'actual del proveedor. Decision del humano del 2026-10-17 (D4-B, F-128).';
-- <<< F-128 CUENTA BANCARIA (fin)
