-- etl_sigrid/infrastructure/postgres/sql/maestro/01_obras.sql
--
-- Maestro de OBRAS para consulta externa: UNA FILA POR FICHA DE OBRA.
--
-- Una obra es una entidad `con` (obr.ide = con.ide). Por tanto:
--   - código, nombre, estado, fechas de alta/baja y EMPRESA  → raw.con
--   - cliente (entide), dirección y resto de propiedades de obra → raw.obr
--
-- LA OBRA ES DE UNA EMPRESA (F-102, modelo del humano del 2026-09-23). En
-- Sigrid el mismo código de obra existe una vez por empresa —Ruesma (1), Porsan
-- (28), cada UTE— y es la misma obra vista desde cada una, SIN CONSOLIDAR.
-- Medido en solo lectura el 2026-09-23: 922 fichas para 846 códigos, 58 de ellos
-- repetidos; dentro de una empresa el código es único. Por eso el código solo no
-- identifica una obra: se cruza SIEMPRE con `empresa_id`, o por `clave_obra`
-- ('1-0581', '27-0581'), que es única (922 para 922). `obra_id` sigue siendo la
-- clave técnica. Las seis columnas de F-102 salen de `maestro.v_obra_fichas`
-- (`00_setup.sql`), que decide cuál es la ficha de Ruesma de cada código
-- (`es_ficha_principal`) y la publica como referencia (`obra_principal_id`):
-- NO sirve para agregar hechos de otras empresas.
--
-- LA FICHA POR DEFECTO (F-162, 2026-11-11): desde F-162 `stg.obras` lleva una
-- fila por ficha de todas las empresas y marca en `es_por_defecto` la que se lee
-- cuando la pregunta no dice empresa (la de Ruesma si existe; si no, deciden las
-- líneas de presupuesto, `tiemod` e `ide`: `etl_sigrid/domain/ficha_obra.py`).
-- Aquí se publica la MISMA marca como última columna: la de `stg.obras` para las
-- fichas del seguimiento y, fuera de él (códigos administrativos y de cinco o
-- más dígitos, que `stg.obras` excluye), `es_ficha_principal` (D1). Hoy las dos
-- coinciden en las 925 fichas: solo difieren si un código con varias fichas no
-- tiene la de Ruesma. No se calcula aquí ni en `maestro.v_obra_fichas`: contar
-- líneas de `raw.obrparpre` en una vista que `compras` lee en cada consulta
-- costaría 48 s cada vez.
--
-- LA CABECERA DE ANTES ERA FALSA (corregida por F-073): daba por hecho que en
-- Sigrid una obra carece de emplazamiento propio. Lo tiene, y vive en
-- `obr.dir1`, `obr.dir2`,
-- `obr.dircpo` y `obr.dir`, y además tienen municipio y provincia en
-- `obr.munide` / `obr.proide`.
--
-- LA COBERTURA SE MIDE SOBRE LA FICHA DE RUESMA (F-102): contar sobre las 922
-- fichas mezclaba las copias de otras empresas, y las 103 de la empresa 28 no
-- traen ni dirección ni cliente. Medido el 2026-09-23 sobre las 846 fichas
-- principales, `dir1` está en 310 (36,6 %), y escasea en las obras ANTIGUAS:
-- < 0400, 77 de 252; 0400-0599, 93 de 200; 0600-0671, 61 de 74; 0672 en
-- adelante, 49 de 59. De cuatro dígitos desde la 0672: 57 principales, todas de
-- la empresa 1, 48 con `dir1`. `raw.condir` no aporta direcciones de obra: 0 de
-- 922 fichas tienen fila, también en Sigrid.
--
-- TRES CAMPOS DE `raw.obr` QUE SUENAN A DIRECCIÓN Y NO LO SON (medido en F-071,
-- confirmado en F-073): el director de obra, su persona de contacto y la
-- dirección del cliente. No se publican aquí, y la suite lo veta por nombre en
-- `tests/test_f073_sql.py` para que nadie los reintroduzca.
--
-- LAS DOS MARCAS leen de `stg`, NO de la capa de hechos: el DDL de esa capa
-- dropea sus tablas con CASCADE cada noche y se llevaría esta vista por delante
-- (es el incidente de F-047). `stg.presupuesto` y `stg.plan_mensual` se crean
-- con `CREATE TABLE IF NOT EXISTS` y no se dropean nunca. Contrapartida
-- declarada: `tiene_seguimiento` es SUPERCONJUNTO del hecho publicado —368
-- obras con plan frente a 349 con hecho, 19 de diferencia y ninguna al revés—.
--
-- EL ESTADO se traduce contra `raw.conest` filtrando el TIPO DE DOCUMENTO DE
-- OBRA (42): la misma cifra significa otra cosa en un contrato o en una
-- factura. El lateral con `ORDER BY` y `LIMIT 1` es la guarda de grano: hoy
-- `(tip, est)` es único (193 de 193) y la vista no puede depender de eso.
--
-- GRANO: una fila por FICHA de obra (`obra_id`). 921 el 2026-09-10, 922 el
-- 2026-09-23, 928 el 2026-12-10. Los LEFT JOIN no multiplican:
-- `maestro.v_obra_fichas` tiene una fila por `obra_id`, los de `raw.con` van por
-- su clave primaria (`ide`) y todos los laterales llevan `ORDER BY` + `LIMIT 1`. No se
-- filtra ninguna ficha: la de otra empresa también es una obra.
--
-- EL NOMBRE DE LA EMPRESA se lee de `raw.auxemp` (38 filas) por `numemp`, que
-- es el número que guarda `con.emp`. Hoy `numemp` es único en Sigrid; el
-- lateral no depende de eso.
--
-- LA FICHA COMPLETA (F-166, pedida por Negocio el 2026-11-19 con la 0723): al
-- final, 23 columnas más de `raw.obr`, que ya se ingiere entera. Medido el
-- 2026-12-10 sobre las 928 fichas:
--   - la DELEGACIÓN (`delide` → `raw.auxdel`, 3 filas) está en 35 fichas, todas
--     de la empresa 1 y ninguna anterior a la 0672: no hay de dónde inferirla
--     (ni el centro de coste ni el técnico la tienen); se rellena en Sigrid o no
--     existe. Área (`zonide`) y división (`divide`) NO se publican: sus
--     catálogos están vacíos en Sigrid (D3);
--   - las marcas de la ficha (`tipute`, `tippub`, `tipdop`, `incapl`,
--     `tarventip`, `tarcomtip`) van a BOOLEAN no nulo. `es_ute` es la marca de
--     la ficha, no dice que la empresa sea una UTE. El K (`inccom`), sus marcas y
--     las de tarifa están a 0 en las 928, y el almacén de alquiler también (D4);
--   - la obra potencial (`obrpotide`, 27) con la clave de SU empresa;
--   - el almacén y el de alquiler (`almide`, `almmatide`) con su `con`;
--   - las PERSONAS de la obra, SOLO SU `ide`: el agente comercial (`ageide`) y
--     los cuatro cargos de +DATOS (`raw.conext` del tipo 42: '25' delegado, '20'
--     jefe de grupo, '5' jefe de administración, '10' administrativo de obra;
--     `etl_sigrid/domain/ficha_obra.py`). Aquí `x.conide = o.ide` ya es la obra
--     (los mismos '5' y '10' existen en recursos, tipo 33). El nombre está en
--     `personal.obra_personas`, que el perfil restringido no lee; el CÓDIGO de la
--     persona es su número de afiliación a la Seguridad Social y no se publica en
--     ningún esquema. Por eso aquí NO se une `raw.con` por `ageide`, `empide` ni
--     `valn`, ni se lee `raw.emp` (R14, lo fija `tests/test_f166_sql.py`).
-- La versión de planificación del informe (`conext` 15) ya es
-- `stg.version_master_vigente` (D7): no se repite aquí.
--
-- Consumo típico:
--   SELECT clave_obra, nombre_obra, nombre_empresa FROM maestro.obras ORDER BY clave_obra;
--   SELECT * FROM maestro.obras WHERE codigo_obra = '0404' AND empresa_id = 1;
--   SELECT * FROM maestro.obras WHERE clave_obra = '27-0581';
--   SELECT municipio, COUNT(*) FROM maestro.obras WHERE es_ficha_principal GROUP BY municipio;
--   SELECT * FROM maestro.obras WHERE codigo_obra = '0721' AND es_por_defecto;
--   SELECT codigo_delegacion, COUNT(*) FROM maestro.obras GROUP BY codigo_delegacion;

CREATE OR REPLACE VIEW maestro.obras AS
SELECT
    c.ide                          AS obra_id,
    c.cod                          AS codigo_obra,
    c.res                          AS nombre_obra,
    c.est                          AS estado_id,            -- código interno (p.ej. 15 = EN CURSO)
    maestro.fn_fecha(c.fec)        AS fecha_alta,
    maestro.fn_fecha(c.fecbaj)     AS fecha_baja,
    (c.fecbaj IS NULL OR c.fecbaj = 0) AS es_activa,
    o.entide                       AS cliente_id,
    cli.cod                        AS codigo_cliente,
    cli.res                        AS nombre_cliente,
    -- A PARTIR DE AQUI, TODO LO QUE ANADE F-073, Y VA AL FINAL POR OBLIGACION:
    -- `CREATE OR REPLACE VIEW` de PostgreSQL solo admite columnas NUEVAS AL
    -- FINAL. Intercalar `estado` entre `estado_id` y `fecha_alta`, que es donde
    -- se lee mejor, hace fallar el replace con «cannot change name of view
    -- column» y se lleva por delante el build entero esa noche.
    es.nombre_estado               AS estado,               -- estado_id ya traducido (tipo 42)
    NULLIF(TRIM(o.dir1), '')       AS dir1,
    NULLIF(TRIM(o.dir2), '')       AS dir2,
    NULLIF(TRIM(o.dircpo), '')     AS codigo_postal,
    NULLIF(TRIM(o.dir), '')        AS direccion_completa,
    NULLIF(o.munide, 0)            AS municipio_id,
    mu.res                         AS municipio,
    NULLIF(o.proide, 0)            AS provincia_id,
    pr.res                         AS provincia,
    EXISTS (SELECT 1 FROM stg.presupuesto sp WHERE sp.obra_id = c.ide) AS tiene_presupuesto,
    EXISTS (SELECT 1 FROM stg.plan_mensual pm WHERE pm.obra_id = c.ide) AS tiene_seguimiento,
    -- A PARTIR DE AQUI, F-102, y tambien AL FINAL por la misma razon. Las
    -- marcas se LEEN de `maestro.v_obra_fichas`, no se recalculan: una sola
    -- definicion de cual es la ficha de Ruesma.
    vf.empresa_id                  AS empresa_id,
    em.nombre_empresa              AS nombre_empresa,
    vf.clave_obra                  AS clave_obra,
    vf.num_fichas_codigo           AS num_fichas_codigo,
    vf.es_ficha_principal          AS es_ficha_principal,
    vf.obra_principal_id           AS obra_principal_id,
    -- F-162, AL FINAL por la misma razon: la ficha por defecto de su codigo.
    -- La de `stg.obras` en el seguimiento; fuera de el, la de Ruesma (D1).
    COALESCE(so.es_por_defecto, vf.es_ficha_principal) AS es_por_defecto,
    -- F-166, AL FINAL por la misma razon: la ficha completa. Las personas, solo
    -- su `ide` (R14): el nombre vive en `personal.obra_personas`.
    NULLIF(o.delide, 0)            AS delegacion_id,
    de.cod                         AS codigo_delegacion,
    de.res                         AS nombre_delegacion,
    COALESCE(o.tipute, 0) <> 0     AS es_ute,
    COALESCE(o.tippub, 0) <> 0     AS es_obra_publica,
    COALESCE(o.tipdop, 0) <> 0     AS debe_presentar_documentacion,
    NULLIF(o.ageide, 0)            AS agente_comercial_id,
    o.inccom::NUMERIC              AS incremento_precio_compra,   -- en raw es double precision
    COALESCE(o.incapl, 0) <> 0     AS aplica_incremento_compra_venta,
    NULLIF(o.obrpotide, 0)         AS obra_potencial_id,
    po.emp::text || '-' || po.cod  AS clave_obra_potencial,       -- la empresa de la POTENCIAL
    COALESCE(o.tarventip, 0) <> 0  AS usa_fecha_tarifa_ventas,
    COALESCE(o.tarcomtip, 0) <> 0  AS usa_fecha_tarifa_compras,
    NULLIF(o.almide, 0)            AS almacen_id,
    al.cod                         AS codigo_almacen,
    al.res                         AS nombre_almacen,
    NULLIF(o.almmatide, 0)         AS almacen_alquiler_id,
    aa.cod                         AS codigo_almacen_alquiler,
    aa.res                         AS nombre_almacen_alquiler,
    p25.persona_id                 AS delegado_id,
    p20.persona_id                 AS jefe_grupo_id,
    p5.persona_id                  AS jefe_administracion_id,
    p10.persona_id                 AS administrativo_obra_id
FROM      raw.obr o
JOIN      raw.con c   ON c.ide   = o.ide                 -- la obra ES un `con`
LEFT JOIN raw.con cli ON cli.ide = o.entide              -- el cliente también es un `con`
LEFT JOIN raw.auxmun mu ON mu.ide = NULLIF(o.munide, 0)  -- 0 es «no consta», no un catálogo
LEFT JOIN raw.auxpro pr ON pr.ide = NULLIF(o.proide, 0)
LEFT JOIN LATERAL (
    SELECT ce.res AS nombre_estado
    FROM   raw.conest ce
    WHERE  ce.tip = 42 AND ce.est = c.est
    ORDER  BY ce.ide
    LIMIT  1
) es ON TRUE
LEFT JOIN maestro.v_obra_fichas vf ON vf.obra_id = c.ide
LEFT JOIN stg.obras so ON so.obra_id = c.ide             -- una fila por ficha (F-162): no multiplica
LEFT JOIN LATERAL (
    SELECT ae.res AS nombre_empresa
    FROM   raw.auxemp ae
    WHERE  ae.numemp = c.emp
    ORDER  BY ae.ide
    LIMIT  1
) em ON TRUE
-- F-166. La delegacion por su catalogo; sin fila en `raw.auxdel`, el id se
-- publica y el codigo y el nombre van a NULL.
LEFT JOIN LATERAL (
    SELECT d.cod, d.res
    FROM   raw.auxdel d
    WHERE  d.ide = NULLIF(o.delide, 0)
    ORDER  BY d.ide
    LIMIT  1
) de ON TRUE
-- La obra potencial y los dos almacenes son `con`: por su clave primaria, no
-- multiplican. NINGUN `raw.con` mas: unirlo por `ageide`, `empide` o `valn`
-- publicaria el nombre o el codigo (numero de afiliacion) de una persona (R14).
LEFT JOIN raw.con po ON po.ide = NULLIF(o.obrpotide, 0)
LEFT JOIN raw.con al ON al.ide = NULLIF(o.almide, 0)
LEFT JOIN raw.con aa ON aa.ide = NULLIF(o.almmatide, 0)
-- Los cuatro cargos de +DATOS (`defext` tipo 42), uno por lateral y solo el id.
LEFT JOIN LATERAL (
    SELECT NULLIF(x.valn, 0) AS persona_id
    FROM   raw.conext x
    WHERE  x.conide = o.ide AND BTRIM(x.cod) = '25'
    ORDER  BY x.ide
    LIMIT  1
) p25 ON TRUE
LEFT JOIN LATERAL (
    SELECT NULLIF(x.valn, 0) AS persona_id
    FROM   raw.conext x
    WHERE  x.conide = o.ide AND BTRIM(x.cod) = '20'
    ORDER  BY x.ide
    LIMIT  1
) p20 ON TRUE
LEFT JOIN LATERAL (
    SELECT NULLIF(x.valn, 0) AS persona_id
    FROM   raw.conext x
    WHERE  x.conide = o.ide AND BTRIM(x.cod) = '5'
    ORDER  BY x.ide
    LIMIT  1
) p5 ON TRUE
LEFT JOIN LATERAL (
    SELECT NULLIF(x.valn, 0) AS persona_id
    FROM   raw.conext x
    WHERE  x.conide = o.ide AND BTRIM(x.cod) = '10'
    ORDER  BY x.ide
    LIMIT  1
) p10 ON TRUE;

COMMENT ON VIEW maestro.obras IS
'Maestro de obras (922 filas el 2026-09-23, una por FICHA): codigo, nombre, estado con su nombre traducido (tipo de documento 42), fechas de alta y baja, cliente, direccion con el mismo vocabulario que maestro.proveedores, municipio y provincia, las marcas tiene_presupuesto / tiene_seguimiento y, desde F-102, la empresa de la ficha (empresa_id, nombre_empresa) y su clave legible clave_obra = empresa-codigo. LA OBRA ES DE UNA EMPRESA: el mismo codigo es la misma obra vista desde cada empresa y no se consolida, asi que por codigo_obra se cruza siempre con empresa_id o por clave_obra. es_ficha_principal marca la ficha de Ruesma de cada codigo; obra_principal_id es referencia y no sirve para agregar hechos de otras empresas. Desde F-162, es_por_defecto marca la ficha por defecto de cada codigo (la de stg.obras en el seguimiento; fuera de el, la de Ruesma). Direccion: dir1 en 310 de las 846 fichas principales (2026-09-23), escasa en las obras antiguas; las 103 fichas de la empresa 28 no traen ni direccion ni cliente. tiene_seguimiento se mide en stg.plan_mensual y es superconjunto del hecho publicado. Desde F-166, al final, la ficha completa de raw.obr: delegacion (35 de 928 fichas el 2026-12-10; se completa en Sigrid), las marcas es_ute (de la ficha, no de la empresa), es_obra_publica y debe_presentar_documentacion, el K y las tarifas (a 0 hoy), la obra potencial con la clave de su empresa, el almacen y el de alquiler, y de las personas de la obra (agente comercial, delegado, jefe de grupo, jefe de administracion y administrativo de obra) SOLO el id: el nombre esta en personal.obra_personas y el codigo nunca se publica.';
