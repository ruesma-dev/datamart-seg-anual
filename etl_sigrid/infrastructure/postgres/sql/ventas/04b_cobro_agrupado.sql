-- etl_sigrid/infrastructure/postgres/sql/ventas/04b_cobro_agrupado.sql
-- ============================================================================
-- F-169 · LO COBRADO POR AGR Y DIV, ATRIBUIDO A SUS FACTURAS (R3-R8, D2, D4).
--
-- Sigrid SI guarda el vinculo de un efecto agrupado o dividido con los que
-- sustituye: `dbo.cypcyp` (`oriide` -> `deside`, los dos efectos de `con`;
-- `tip` 0 agrupacion -> `AGR`, cualquier otro division -> `DIV`). La frase de
-- `tesoreria/01_efectos_completo.sql` que dice lo contrario es vieja; ese
-- fichero no se toca (frontera de F-040). `cypcyp` mezcla cobros y pagos: aqui
-- solo entran los enlaces cuyo DESTINO es un efecto de cobro (`con.tip` 24).
--
-- `ventas.cobro_agrupado_factura`: una fila por (efecto de COBRO de serie AGR
-- o DIV SIN documento propio, factura de venta de origen), con la `fraccion`
-- del efecto que corresponde a esa factura. Las RAICES son los efectos de
-- `raw.cob` con `conide` = 0 y serie AGR o DIV (`tesoreria.fn_serie` sobre
-- `con.cod`), de TODOS los estados: la conciliacion de `06d` tambien necesita
-- los anulados. Los que tienen documento propio NO entran (R7): ya cuentan por
-- su `documento_id` en `v_factura_cobro` y no se cuentan dos veces.
--
-- EL REPARTO (R4-R6, D4 = a). Se recorre `cypcyp` hacia atras (WITH RECURSIVE,
-- con el camino en un `int[]`) hasta las hojas (los efectos sin padre). En una
-- agrupacion cada original pesa su importe (`cob.tot`) sobre la suma de los
-- originales de ese destino (si suman 0, partes iguales); en una division el
-- hijo hereda la composicion de su UNICO padre (peso 1); en cadena, los pesos
-- se multiplican. Hoja con factura de venta (`con.tip` 11): su factura; hoja
-- sin documento: ORIGINAL_SIN_DOCUMENTO; con otro documento: OTRO_DOCUMENTO;
-- raiz sin padres: SIN_ORIGEN (fila unica, ella misma de hoja, fraccion 1).
-- Las hojas que dan la misma factura (o el mismo motivo) se suman en una fila,
-- con la hoja menor (`hoja_id`) y la profundidad mayor. El oraculo es
-- `etl_sigrid/domain/ventas_conciliacion.py` (`reparto_agrupado`).
--
-- LAS GUARDAS. R31: sin `raw.cypcyp` o sin `retenciones.apuntes_contables_cliente`
-- (los dos los necesita `build_ventas` desde F-169) el sub-paso falla con los
-- dos nombres. R8: la cadena se calcula en una tabla TEMPORAL y, si un original
-- esta en dos agrupaciones, una division tiene dos padres, hay un ciclo o una
-- cadena pasa de 20 saltos (medido: 10 como mucho), el sub-paso falla con el
-- efecto y la cifra. Las dos, ANTES de tirar la tabla de la noche anterior.
--
-- Pesos y fracciones en NUMERIC(38, 18): los importes de `raw` son `double
-- precision` y se castean a NUMERIC(18, 2) antes de dividir. Sin columnas
-- personales: ni `cypcyp.usu` (no se ingiere) ni nada del cliente.
--
-- Lee de: raw.cypcyp, raw.cob, raw.con, ventas.facturas (02_facturas.sql),
--         tesoreria.fn_serie (la serie del efecto, funcion de build_tesoreria).
-- Escribe en: ventas.cobro_agrupado_factura.
-- ============================================================================

-- R31 · lo que `build_ventas` necesita desde F-169, ANTES de tirar nada
DO $$
DECLARE
    v_falta TEXT;
BEGIN
    v_falta := concat_ws(' y ',
        CASE WHEN to_regclass('raw.cypcyp') IS NULL THEN 'raw.cypcyp' END,
        CASE WHEN to_regclass('retenciones.apuntes_contables_cliente') IS NULL
             THEN 'retenciones.apuntes_contables_cliente' END);
    IF v_falta <> '' THEN
        RAISE EXCEPTION 'F-169 R31: falta %; build_ventas necesita raw.cypcyp (ingest_raw) y retenciones.apuntes_contables_cliente (build_retenciones)', v_falta;
    END IF;
END $$;

-- La cadena de cada raiz, en una tabla temporal que se borra al terminar
CREATE TEMP TABLE _f169_cadena ON COMMIT DROP AS
WITH RECURSIVE enlaces AS (
    -- Solo los enlaces de COBRO: su destino es un efecto de `con.tip` 24
    SELECT y.oriide AS origen_id, y.deside AS destino_id, y.tip AS tip
    FROM raw.cypcyp y
    JOIN raw.con d ON d.ide = y.deside AND d.tip = 24
),
pesos AS (
    SELECT
        e.origen_id AS origen_id,
        e.destino_id AS destino_id,
        (CASE WHEN bool_or(e.tip <> 0) OVER w THEN 1
              WHEN SUM(COALESCE(b.tot, 0)::NUMERIC(18, 2)) OVER w = 0 THEN 1.0 / COUNT(*) OVER w
              ELSE COALESCE(b.tot, 0)::NUMERIC(18, 2) / SUM(COALESCE(b.tot, 0)::NUMERIC(18, 2)) OVER w
         END)::NUMERIC(38, 18) AS peso
    FROM enlaces e
    LEFT JOIN raw.cob b ON b.ide = e.origen_id
    WINDOW w AS (PARTITION BY e.destino_id)
),
raices AS (
    SELECT b.ide AS efecto_id, tesoreria.fn_serie(x.cod) AS serie_efecto
    FROM raw.cob b
    JOIN raw.con x ON x.ide = b.ide
    WHERE COALESCE(b.conide, 0) = 0 AND tesoreria.fn_serie(x.cod) IN ('AGR', 'DIV')
),
cadena AS (
    SELECT r.efecto_id, r.serie_efecto, r.efecto_id AS nodo_id, 1::NUMERIC(38, 18) AS fraccion,
           0 AS profundidad, ARRAY[r.efecto_id] AS camino, FALSE AS ciclo
    FROM raices r
    UNION ALL
    SELECT c.efecto_id, c.serie_efecto, p.origen_id, (c.fraccion * p.peso)::NUMERIC(38, 18),
           c.profundidad + 1, c.camino || p.origen_id, p.origen_id = ANY(c.camino)
    FROM cadena c
    JOIN pesos p ON p.destino_id = c.nodo_id
    -- Un ciclo o una cadena de mas de 20 saltos no se siguen: los caza la guarda R8
    WHERE NOT c.ciclo AND c.profundidad <= 20
)
SELECT
    c.efecto_id, c.serie_efecto, c.nodo_id, c.fraccion, c.profundidad, c.ciclo,
    NOT EXISTS (SELECT 1 FROM enlaces e WHERE e.destino_id = c.nodo_id) AS es_hoja
FROM cadena c;

-- R8 · la cadena rota tumba el sub-paso con el efecto y la cifra
DO $$
DECLARE
    v_num    INT;
    v_efecto INT;
BEGIN
    SELECT count(*), MIN(x.oriide) INTO v_num, v_efecto
    FROM (SELECT y.oriide FROM raw.cypcyp y
          JOIN raw.con d ON d.ide = y.deside AND d.tip = 24
          WHERE y.tip = 0
          GROUP BY y.oriide HAVING COUNT(DISTINCT y.deside) > 1) x;
    IF v_num > 0 THEN
        RAISE EXCEPTION 'F-169 R8: % originales en mas de una agrupacion de cobro en raw.cypcyp (el primero, efecto %)', v_num, v_efecto;
    END IF;

    SELECT count(*), MIN(x.deside) INTO v_num, v_efecto
    FROM (SELECT y.deside FROM raw.cypcyp y
          JOIN raw.con d ON d.ide = y.deside AND d.tip = 24
          GROUP BY y.deside HAVING bool_or(y.tip <> 0) AND COUNT(*) > 1) x;
    IF v_num > 0 THEN
        RAISE EXCEPTION 'F-169 R8: % divisiones con mas de un padre en raw.cypcyp (la primera, efecto %)', v_num, v_efecto;
    END IF;

    SELECT count(DISTINCT c.efecto_id), MIN(c.efecto_id) INTO v_num, v_efecto
    FROM _f169_cadena c WHERE c.ciclo;
    IF v_num > 0 THEN
        RAISE EXCEPTION 'F-169 R8: % efectos con un ciclo en raw.cypcyp (el primero, efecto %)', v_num, v_efecto;
    END IF;

    SELECT count(DISTINCT c.efecto_id), MIN(c.efecto_id) INTO v_num, v_efecto
    FROM _f169_cadena c WHERE c.profundidad > 20;
    IF v_num > 0 THEN
        RAISE EXCEPTION 'F-169 R8: % efectos con una cadena de mas de 20 saltos en raw.cypcyp (el primero, efecto %)', v_num, v_efecto;
    END IF;
END $$;

DROP TABLE IF EXISTS ventas.cobro_agrupado_factura CASCADE;

CREATE TABLE ventas.cobro_agrupado_factura AS
WITH hojas AS (
    SELECT
        c.efecto_id                                 AS efecto_id,
        c.serie_efecto                              AS serie_efecto,
        c.nodo_id                                   AS hoja_id,
        c.fraccion                                  AS fraccion,
        c.profundidad                               AS profundidad,
        CASE WHEN c.profundidad > 0 AND d.tip = 11 THEN d.ide END AS factura_id,
        CASE WHEN c.profundidad = 0 THEN 'SIN_ORIGEN'
             WHEN NULLIF(b.conide, 0) IS NULL THEN 'ORIGINAL_SIN_DOCUMENTO'
             WHEN d.tip = 11 THEN NULL
             ELSE 'OTRO_DOCUMENTO' END              AS motivo_sin_factura
    FROM _f169_cadena c
    LEFT JOIN raw.cob b ON b.ide = c.nodo_id
    LEFT JOIN raw.con d ON d.ide = NULLIF(b.conide, 0)
    WHERE c.es_hoja
), agregado AS (
    -- Una factura (o un motivo) a la que llegan dos hojas suma sus fracciones
    SELECT
        h.efecto_id, MIN(h.serie_efecto) AS serie_efecto, h.factura_id, h.motivo_sin_factura,
        MIN(h.hoja_id) AS hoja_id, SUM(h.fraccion) AS fraccion, MAX(h.profundidad) AS profundidad
    FROM hojas h
    GROUP BY h.efecto_id, h.factura_id, h.motivo_sin_factura
)
SELECT
    a.efecto_id                                 AS efecto_id,
    a.serie_efecto::VARCHAR(3)                  AS serie_efecto,
    a.hoja_id                                   AS hoja_id,
    a.factura_id                                AS factura_id,
    f.obra_id                                   AS obra_id,
    a.fraccion::NUMERIC(38, 18)                 AS fraccion,
    a.profundidad                               AS profundidad,
    a.motivo_sin_factura::VARCHAR(24)           AS motivo_sin_factura
FROM agregado a
LEFT JOIN ventas.facturas f ON f.factura_id = a.factura_id;

ALTER TABLE ventas.cobro_agrupado_factura ADD PRIMARY KEY (efecto_id, hoja_id);
CREATE UNIQUE INDEX idx_ven_cobagr_efecto_factura ON ventas.cobro_agrupado_factura (efecto_id, factura_id);
CREATE INDEX idx_ven_cobagr_factura ON ventas.cobro_agrupado_factura (factura_id);

COMMENT ON TABLE ventas.cobro_agrupado_factura IS
'F-169. Una fila por (efecto de COBRO de serie AGR o DIV sin documento propio, factura de venta de origen): fraccion = la parte del efecto que corresponde a esa factura, recorriendo raw.cypcyp hacia atras hasta los originales (agrupacion: por importe de los originales; division: la composicion del padre; en cadena, multiplicado). Si la cadena no llega a una factura, factura_id NULL y motivo_sin_factura SIN_ORIGEN, ORIGINAL_SIN_DOCUMENTO u OTRO_DOCUMENTO. Todos los estados: el importe y el estado son los de tesoreria.efectos (BAJA no suma). Los efectos con documento propio no estan (ya cuentan por su documento). Clave: (efecto_id, hoja_id); una fila por (efecto_id, factura_id).';
