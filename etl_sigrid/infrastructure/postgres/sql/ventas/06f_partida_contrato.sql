-- etl_sigrid/infrastructure/postgres/sql/ventas/06f_partida_contrato.sql
-- ============================================================================
-- F-099 · LAS «LINEAS» DEL CONTRATO DE OBRA: el contrato de cada partida y
-- capitulo y la venta por contrato (R11-R14). Sub-paso del modulo `ventas`
-- de F-040, tras `06e_contratos.sql`.
--
-- `ventas.partida_contrato`: una fila por fila de `stg.partidas` (partidas y
-- capitulos de todas las obras; 401.481 el 2026-12-17, todas con su fila en
-- `raw.obrparpar`). `stg` NO gana columnas (D3): se une por `partida_id`.
--   * `contrato_id`: el contrato PROPIO (`obrparpar.ctride`, 0 es NULL), SIN
--     herencia del capitulo (D11 de F-160). Es el que usan F-160 y la caja.
--   * `contrato_capitulo_id`: el del capitulo ANTECESOR mas cercano que lo
--     tenga, INFORMATIVO (R13). Se sube por `stg.partidas.capitulo_padre_id`
--     con un `WITH RECURSIVE` que lleva la lista de visitados y el tope
--     `PROFUNDIDAD_MAXIMA` (50) del dominio: si la cadena da vueltas o pasa del
--     tope sin encontrarlo, NULL, y la fila se publica igual. El recorrido para
--     en el primer antecesor con contrato.
--   * `expediente_id` / `expediente_centinela` (R12): `expide` positivo es el
--     expediente; negativo (-3, -4: 5.258 filas, F-109) es un centinela sin
--     significado documentado y va aparte, nunca como expediente.
--   * `coeficiente_certificacion`: el del contrato PROPIO, con
--     `ventas.fn_coeficiente_certificacion` (F-160), calculado una vez por
--     contrato; sin copiar sus codigos.
--
-- `ventas.v_venta_contrato` (R14): la venta de `stg.presupuesto` por (obra,
-- contrato, ambito, fase) en columnas que NO se suman entre si
-- (`R-VENTA-COEFICIENTES`): `importe` (sin coeficientes), `importe_oficial`
-- (la de Sigrid, con los suyos), `importe_con_coeficiente_contrato` (la sin
-- coeficientes por el coeficiente del contrato, redondeada POR PARTIDA antes
-- de sumar: criterio F-160) y `diferencia_oficial` (oficial menos esa). Sin
-- contrato, o con un coeficiente que no se entiende, las dos ultimas son NULL;
-- las partidas sin contrato van en su fila, con `contrato_id` NULL. Es VISTA:
-- se filtra por obra al consultarla.
--
-- Lee `stg` de la MISMA noche por POSICION en `run-all` (como `06c`, F-160):
-- si falta, la guarda de entrada para el sub-paso con su nombre ANTES de tirar
-- nada.
--
-- Lee de: stg.partidas, stg.presupuesto, raw.obrparpar, raw.obrctr, raw.con
--         (y tesoreria.fn_coeficientes, por la funcion).
-- Escribe en: ventas.partida_contrato, ventas.v_venta_contrato.
-- ============================================================================

-- La guarda de entrada: sin sus fuentes, falla con su nombre antes de tirar
-- nada de la noche anterior
DO $$
DECLARE
    v_falta TEXT;
BEGIN
    SELECT string_agg(f, ', ' ORDER BY f) INTO v_falta
      FROM unnest(ARRAY['stg.partidas', 'stg.presupuesto', 'raw.obrparpar', 'raw.obrctr']) AS u(f)
     WHERE to_regclass(f) IS NULL;
    IF to_regprocedure('tesoreria.fn_coeficientes(text)') IS NULL THEN
        v_falta := concat_ws(', ', v_falta, 'tesoreria.fn_coeficientes');
    END IF;
    IF v_falta IS NOT NULL THEN
        RAISE EXCEPTION 'F-099: faltan % (ventas.partida_contrato no se construye y lo de la noche anterior se queda)', v_falta;
    END IF;
END $$;

DROP VIEW IF EXISTS ventas.v_venta_contrato CASCADE;
DROP TABLE IF EXISTS ventas.partida_contrato CASCADE;

-- Las partidas y capitulos, con su fila de obrparpar (contrato propio y
-- expediente)
CREATE TEMP TABLE _pc_base ON COMMIT DROP AS
SELECT
    p.partida_id                                            AS partida_id,
    p.obra_id                                               AS obra_id,
    p.codigo_partida                                        AS codigo_partida,
    p.capitulo_padre_id                                     AS capitulo_padre_id,
    op.tip                                                  AS tip,
    NULLIF(op.ctride, 0)                                    AS contrato_id,
    CASE WHEN op.expide > 0 THEN op.expide END              AS expediente_id,
    CASE WHEN op.expide < 0 THEN op.expide END              AS expediente_centinela
FROM stg.partidas p LEFT JOIN raw.obrparpar op ON op.ide = p.partida_id;
ALTER TABLE _pc_base ADD PRIMARY KEY (partida_id);
ANALYZE _pc_base;

-- R13 · el contrato del capitulo antecesor mas cercano: se arranca en el padre
-- (nivel 1) con la propia partida como visitada; se sube mientras el capitulo
-- no tenga contrato, sin volver a un visitado y sin pasar del tope
CREATE TEMP TABLE _pc_capitulo ON COMMIT DROP AS
WITH RECURSIVE sube AS (
    SELECT
        b.partida_id                                        AS partida_id,
        b.capitulo_padre_id                                 AS actual,
        1                                                   AS nivel,
        ARRAY[b.partida_id]                                 AS visitados
    FROM _pc_base b
    WHERE b.capitulo_padre_id IS NOT NULL
    UNION ALL
    SELECT
        s.partida_id,
        c.capitulo_padre_id,
        s.nivel + 1,
        s.visitados || s.actual
    FROM sube s
    JOIN _pc_base c ON c.partida_id = s.actual
    WHERE c.contrato_id IS NULL
      AND c.capitulo_padre_id IS NOT NULL
      AND NOT (c.capitulo_padre_id = ANY (s.visitados || s.actual))
      AND s.nivel < 50
)
SELECT DISTINCT ON (s.partida_id)
    s.partida_id                                            AS partida_id,
    c.contrato_id                                           AS contrato_capitulo_id
FROM sube s
JOIN _pc_base c ON c.partida_id = s.actual
WHERE c.contrato_id IS NOT NULL
  AND s.nivel <= 50
  AND NOT (s.actual = ANY (s.visitados))
ORDER BY s.partida_id, s.nivel;
ANALYZE _pc_capitulo;

-- El coeficiente de certificacion de cada contrato, UNA vez por contrato
CREATE TEMP TABLE _pc_ctr ON COMMIT DROP AS
SELECT
    o.ide                                                   AS contrato_id,
    NULLIF(BTRIM(o.cod), '')                                AS codigo_contrato,
    ventas.fn_coeficiente_certificacion(o.coestr)::NUMERIC(12, 6) AS coeficiente_certificacion
FROM raw.obrctr o;
ALTER TABLE _pc_ctr ADD PRIMARY KEY (contrato_id);
ANALYZE _pc_ctr;


-- ===========================================================================
-- ventas.partida_contrato (R11-R13)
-- ===========================================================================

CREATE TABLE ventas.partida_contrato AS
SELECT
    b.partida_id                                            AS partida_id,
    b.obra_id                                               AS obra_id,
    ob.cod                                                  AS codigo_obra,
    b.codigo_partida                                        AS codigo_partida,
    (b.tip = 0)                                             AS es_capitulo,
    b.contrato_id                                           AS contrato_id,
    k.codigo_contrato                                       AS codigo_contrato,
    cc.contrato_capitulo_id                                 AS contrato_capitulo_id,
    kc.codigo_contrato                                      AS codigo_contrato_capitulo,
    b.expediente_id                                         AS expediente_id,
    b.expediente_centinela                                  AS expediente_centinela,
    k.coeficiente_certificacion                             AS coeficiente_certificacion
FROM _pc_base b
LEFT JOIN raw.con ob ON ob.ide = b.obra_id
LEFT JOIN _pc_ctr k ON k.contrato_id = b.contrato_id
LEFT JOIN _pc_capitulo cc ON cc.partida_id = b.partida_id
LEFT JOIN _pc_ctr kc ON kc.contrato_id = cc.contrato_capitulo_id;

ALTER TABLE ventas.partida_contrato ADD PRIMARY KEY (partida_id);
CREATE INDEX IF NOT EXISTS idx_ven_parctr_obra     ON ventas.partida_contrato (obra_id);
CREATE INDEX IF NOT EXISTS idx_ven_parctr_contrato ON ventas.partida_contrato (contrato_id);

COMMENT ON TABLE ventas.partida_contrato IS
'F-099. Una fila por partida o capitulo de stg.partidas (todas las obras): el contrato de obra PROPIO (obrparpar.ctride, 0 es NULL, sin herencia: el que usan F-160 y la caja), el del capitulo antecesor mas cercano que lo tenga (contrato_capitulo_id, informativo; NULL si la cadena da vueltas o pasa de 50 niveles), el expediente (expediente_id; los negativos -3 y -4 van a expediente_centinela, sin significado documentado) y el coeficiente de certificacion del contrato propio (ventas.fn_coeficiente_certificacion, F-160). Clave: partida_id.';


-- ===========================================================================
-- ventas.v_venta_contrato (R14)
-- ===========================================================================

CREATE VIEW ventas.v_venta_contrato AS
SELECT
    p.obra_id                                               AS obra_id,
    ob.cod                                                  AS codigo_obra,
    pc.contrato_id                                          AS contrato_id,
    k.cod                                                   AS codigo_contrato,
    p.ambito_id                                             AS ambito_id,
    p.fase_num                                              AS fase_num,
    count(DISTINCT p.partida_id)                            AS num_partidas,
    SUM(p.importe)::NUMERIC(18, 2)                          AS importe,
    SUM(p.importe_oficial)::NUMERIC(18, 2)                  AS importe_oficial,
    SUM((p.importe * pc.coeficiente_certificacion)::NUMERIC(18, 2))::NUMERIC(18, 2) AS importe_con_coeficiente_contrato,
    (SUM(p.importe_oficial) - SUM((p.importe * pc.coeficiente_certificacion)::NUMERIC(18, 2)))::NUMERIC(18, 2) AS diferencia_oficial
FROM stg.presupuesto p LEFT JOIN ventas.partida_contrato pc ON pc.partida_id = p.partida_id
LEFT JOIN raw.con ob ON ob.ide = p.obra_id
LEFT JOIN raw.obrctr k ON k.ide = pc.contrato_id
GROUP BY p.obra_id, ob.cod, pc.contrato_id, k.cod, p.ambito_id, p.fase_num;

COMMENT ON VIEW ventas.v_venta_contrato IS
'F-099. La venta de stg.presupuesto por (obra, contrato de obra, ambito, fase): importe (sin coeficientes), importe_oficial (la de Sigrid, con los suyos), importe_con_coeficiente_contrato (importe por el coeficiente del contrato, redondeado por partida) y diferencia_oficial (oficial menos esa). Son columnas separadas que no se suman entre si (R-VENTA-COEFICIENTES). Las partidas sin contrato van en la fila de contrato_id NULL, con las dos ultimas NULL. Filtrar siempre por obra.';
