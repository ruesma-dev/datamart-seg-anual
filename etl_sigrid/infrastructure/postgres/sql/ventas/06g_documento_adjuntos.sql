-- etl_sigrid/infrastructure/postgres/sql/ventas/06g_documento_adjuntos.sql
-- ============================================================================
-- F-099 · `ventas.documento_adjuntos`: EL CONTRATO FIRMADO Y SUS ADENDAS, el
-- indice de los ficheros adjuntos de contrato de cada obra (R16-R19, D6).
--
-- DONDE ESTAN: en Sigrid el contrato con el cliente (`obrctr`) no tiene
-- adjuntos propios; el contrato firmado y las adendas cuelgan de la OBRA (`con`
-- tipo 42) en su pestana «Graficos asociados», con la clase de grafico `DG`
-- («DOCUMENTOS GENERALES», `gra.gratipide` -> `auxgra`) y una descripcion que
-- empieza por «CONTRATO» o contiene «ADENDA» (§6 de `progress/spec_F-099.md`).
-- La ingesta de `rcg` y `gra` trae los de la obra desde F-099 (R16:
-- `TIPOS_INGESTA_GRAFICOS` une el 42).
--
-- LA FORMA ES LA DE `compras/14_documento_adjuntos.sql` (R17): las MISMAS
-- columnas, tipos y orden, para que `abrir_adjunto` de `mcp-bbdd` (su F-040)
-- abra un adjunto de ventas igual que uno de compras. `empresa_repositorio` es
-- `g.emp` TAL CUAL, ENTERA (contrato F-145). La extension y la clase de fichero
-- son las de compras (un test compara las expresiones). `familia` es `OBRA` y
-- `comparativo_id`, NULL. Al final, seis columnas propias: la clase de grafico,
-- el tipo (CONTRATO o ADENDA), si es el contrato firmado, la obra y el contrato.
--
-- EL TIPO (R18), con los literales de `etl_sigrid/domain/contratos_venta.py`
-- sobre la descripcion en mayusculas y sin espacios a los lados: ADENDA si la
-- contiene; si no, CONTRATO si empieza por esa palabra; lo demas NO entra.
-- `contrato_firmado` es que empiece por «CONTRATO FIRMADO».
--
-- EL CONTRATO (R19): el adjunto es de la obra (`documento_id` = `obra_id`); va
-- tambien a su contrato SOLO si la obra tiene uno unico en `raw.obrctr`. Con
-- varios, `contrato_id` es NULL: Sigrid no dice a cual de ellos pertenece.
--
-- EL BINARIO NO ESTA AQUI NI SE LEE: lo sirve `sigrid-api` con la pareja
-- (`empresa_repositorio`, `cod_repositorio`). DATO PERSONAL: `subido_por` es el
-- login de quien lo subio, como en compras (D3 de F-090).
--
-- Lee de: raw.rcg, raw.con (la obra), raw.gra, raw.auxgra, raw.obrctr.
-- Escribe en: ventas.documento_adjuntos.
-- ============================================================================

-- La guarda de huerfanos (patron F-090 R15): `gra` se ingiere detras de `rcg`;
-- si una ingesta se queda a medias, el JOIN tiraria enlaces en silencio. Por
-- encima del 1 % de los enlaces de obra, el sub-paso falla con la cifra.
DO $$
DECLARE
    v_huerf BIGINT;
    v_total BIGINT;
BEGIN
    SELECT count(*) FILTER (WHERE g.ide IS NULL), count(*)
      INTO v_huerf, v_total
    FROM      raw.rcg r
    JOIN      raw.con c ON c.ide = r.con AND c.tip = 42
    LEFT JOIN raw.gra g ON g.ide = r.gra;
    IF v_total > 0 AND v_huerf > v_total * 0.01 THEN
        RAISE EXCEPTION 'F-099 R17: % de % enlaces de raw.rcg de obra no tienen su grafico en raw.gra (mas del uno por ciento). La ingesta de gra o de rcg ha quedado a medias: reingerir las dos (rcg primero) antes de reconstruir ventas.documento_adjuntos.', v_huerf, v_total;
    END IF;
END $$;

DROP TABLE IF EXISTS ventas.documento_adjuntos CASCADE;
CREATE TABLE ventas.documento_adjuntos AS
WITH base AS (
    SELECT
        r.ide                                   AS adjunto_id,
        r.con                                   AS documento_id,
        c.tip                                   AS tipo_documento_codigo,
        'OBRA'::TEXT                            AS familia,
        c.cod                                   AS codigo_documento,
        NULL::INTEGER                           AS comparativo_id,
        g.ide                                   AS grafico_id,
        g.cod                                   AS cod_repositorio,
        g.emp                                   AS empresa_repositorio,
        NULLIF(BTRIM(g.nom), '')                AS nombre_fichero,
        lower(substring(btrim(g.nom) from '\.([^.\s]+)$')) AS extension,
        NULLIF(BTRIM(g.res), '')                AS descripcion,
        ventas.fn_fecha(g.fec)                  AS fecha_alta,
        NULLIF(BTRIM(g.usu), '')                AS subido_por,
        r.pos                                   AS posicion,
        BTRIM(a.cod)                            AS clase_grafico,
        CASE WHEN strpos(upper(btrim(g.res)), 'ADENDA') > 0 THEN 'ADENDA'
             WHEN starts_with(upper(btrim(g.res)), 'CONTRATO') THEN 'CONTRATO'
        END                                     AS tipo_documento_venta,
        COALESCE(starts_with(upper(btrim(g.res)), 'CONTRATO FIRMADO'), FALSE)
                                                AS contrato_firmado,
        u.contrato_id                           AS contrato_id
    FROM      raw.rcg r
    JOIN      raw.con c ON c.ide = r.con AND c.tip = 42                 -- TIPO_OBRA
    JOIN      raw.gra g ON g.ide = r.gra
    JOIN      raw.auxgra a ON a.ide = g.gratipide AND btrim(a.cod) = 'DG' -- CLASE_GRAFICO_CONTRATO
    LEFT JOIN (                                                         -- R19: solo si es unico
        SELECT o.obride, min(o.ide) AS contrato_id
        FROM raw.obrctr o
        WHERE COALESCE(o.obride, 0) <> 0
        GROUP BY o.obride
        HAVING count(*) = 1
    ) u ON u.obride = r.con
)
SELECT
    b.adjunto_id                                AS adjunto_id,
    b.documento_id                              AS documento_id,
    b.tipo_documento_codigo                     AS tipo_documento_codigo,
    b.familia                                   AS familia,
    b.codigo_documento                          AS codigo_documento,
    b.comparativo_id                            AS comparativo_id,
    b.grafico_id                                AS grafico_id,
    b.cod_repositorio                           AS cod_repositorio,
    b.empresa_repositorio                       AS empresa_repositorio,
    b.nombre_fichero                            AS nombre_fichero,
    b.extension                                 AS extension,
    -- la clase de compras (`EXTENSIONES_POR_CLASE`), un test compara los CASE
    CASE
        WHEN b.extension IS NULL THEN 'SIN_EXTENSION'
        WHEN b.extension IN ('pdf') THEN 'PDF'
        WHEN b.extension IN ('xls', 'xlsx', 'xlsm', 'xlsb', 'csv') THEN 'EXCEL'
        WHEN b.extension IN ('doc', 'docx', 'rtf', 'odt') THEN 'WORD'
        WHEN b.extension IN ('msg', 'eml') THEN 'CORREO'
        WHEN b.extension IN ('jpg', 'jpeg', 'png', 'tif', 'tiff', 'gif', 'bmp') THEN 'IMAGEN'
        ELSE 'OTRO'
    END::TEXT                                   AS clase_fichero,
    b.descripcion                               AS descripcion,
    b.fecha_alta                                AS fecha_alta,
    b.subido_por                                AS subido_por,
    b.posicion                                  AS posicion,
    b.clase_grafico                             AS clase_grafico,
    b.tipo_documento_venta                      AS tipo_documento_venta,
    b.contrato_firmado                          AS contrato_firmado,
    b.documento_id                              AS obra_id,
    b.codigo_documento                          AS codigo_obra,
    b.contrato_id                               AS contrato_id
FROM base b
WHERE b.tipo_documento_venta IS NOT NULL;

ALTER TABLE ventas.documento_adjuntos ADD PRIMARY KEY (adjunto_id);
CREATE INDEX ix_ventas_documento_adjuntos_obra     ON ventas.documento_adjuntos (obra_id);
CREATE INDEX ix_ventas_documento_adjuntos_contrato ON ventas.documento_adjuntos (contrato_id);

COMMENT ON TABLE ventas.documento_adjuntos IS
'El contrato firmado y las adendas de cada obra (F-099): indice de los ficheros adjuntos de la obra en Sigrid de la clase de grafico DG cuya descripcion empieza por CONTRATO o contiene ADENDA. Mismas columnas que compras.documento_adjuntos (familia OBRA) y al final clase_grafico, tipo_documento_venta, contrato_firmado, obra_id, codigo_obra y contrato_id (este, solo si la obra tiene un unico contrato). Clave adjunto_id (rcg.ide). El fichero no esta en el datamart: lo sirve sigrid-api con (empresa_repositorio, cod_repositorio).';
