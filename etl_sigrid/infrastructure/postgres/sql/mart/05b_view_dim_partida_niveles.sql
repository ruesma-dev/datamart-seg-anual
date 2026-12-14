-- etl_sigrid/infrastructure/postgres/sql/mart/05b_view_dim_partida_niveles.sql
--
-- Dimensión partida CON COLUMNAS POR NIVEL para el visual "Árbol Presupuesto".
-- Superset de mart.v_pbi_dim_partida: añade nivel_1..nivel_6 como "código · nombre"
-- a partir de ruta_capitulos (cadena "CD > 01 > 01.02 > ..."). Lee stg.partidas.
--
-- F-111: el CÓDIGO de cada escalón es el segmento k de la ruta y el NOMBRE es el
-- del ANCESTRO REAL de profundidad k-1, alcanzado por capitulo_padre_id (la propia
-- partida en su último escalón). Hasta F-111 el nombre se resolvía por (obra,
-- código) con un MAX de la descripción, y el código no es único ni dentro de la
-- obra (F-109): 10.560 filas enseñaban el nombre de OTRA partida (2026-09-26; la
-- 0626 `CD` salía «INSTALACIONES» y es «COSTES DIRECTOS»).
-- El recursivo baja de las raíces acumulando los nombres de la ruta, con el tope
-- de 40 saltos de stg/04_partidas.sql (TOPE_DE_PROFUNDIDAD,
-- etl_sigrid/domain/arbol_partidas.py). La regla equivalente, en Python puro y
-- probada con fixtures: etl_sigrid/domain/nombres_arbol.py (escalones).
-- LEFT JOIN y no JOIN: una partida que no bajara de una raíz no desaparece de la
-- dimensión (dejaría hechos sin partida); sale con el código y sin nombre.
--
-- Profundidad variable: una rama que no llega a nivel_5/6 deja esas columnas NULL;
-- el visual las absorbe (no pinta filas vacías).
--
-- Misma clave que DimPartida (partida_id) → puedes repuntar tu consulta
-- DimPartida a esta vista (Item="v_pbi_dim_partida_niveles") sin tocar relaciones.

DROP VIEW IF EXISTS mart.v_pbi_dim_partida_niveles CASCADE;

CREATE VIEW mart.v_pbi_dim_partida_niveles AS
WITH RECURSIVE nombres_ruta AS (
    -- nombres[k] = descripción del ancestro de profundidad k-1 (la raíz es el 1)
    SELECT partida_id, ARRAY[descripcion_corta]::TEXT[] AS nombres, 0 AS saltos
    FROM   stg.partidas
    WHERE  capitulo_padre_id IS NULL
    UNION ALL
    SELECT h.partida_id, r.nombres || h.descripcion_corta::TEXT, r.saltos + 1
    FROM   nombres_ruta r
    JOIN   stg.partidas h ON h.capitulo_padre_id = r.partida_id
    WHERE  r.saltos < 40                       -- = TOPE_DE_PROFUNDIDAD (F-052)
),
base AS (
    SELECT
        partida_id, obra_id, codigo_partida, descripcion_corta, unidad_medida,
        categoria, capitulo_raiz_cod, ruta_capitulos, nivel, activa,
        string_to_array(ruta_capitulos, ' > ') AS arr
    FROM stg.partidas
),
cods AS (
    SELECT b.*,
        (b.arr)[1] AS c1, (b.arr)[2] AS c2, (b.arr)[3] AS c3,
        (b.arr)[4] AS c4, (b.arr)[5] AS c5, (b.arr)[6] AS c6,
        r.nombres
    FROM      base b
    LEFT JOIN nombres_ruta r USING (partida_id)
)
SELECT
    e.partida_id,
    e.obra_id,
    e.codigo_partida,
    e.descripcion_corta            AS descripcion_partida,
    e.unidad_medida,
    e.categoria,
    e.capitulo_raiz_cod,
    e.ruta_capitulos,
    e.nivel,
    e.activa,
    COALESCE(e.codigo_partida, '')
        || CASE WHEN e.descripcion_corta IS NOT NULL
                THEN ' · ' || e.descripcion_corta ELSE '' END   AS partida_label,
    CASE WHEN e.nivel >= 2 OR e.codigo_partida LIKE '%.%'
         THEN TRUE ELSE FALSE END                               AS es_hoja,
    -- Una columna "código · nombre" por nivel (NULL si la rama no llega); el
    -- nombre es el del ancestro de ese escalón, no el de otra partida homónima
    CASE WHEN e.c1 IS NOT NULL THEN e.c1 || COALESCE(' · ' || e.nombres[1], '') END AS nivel_1,
    CASE WHEN e.c2 IS NOT NULL THEN e.c2 || COALESCE(' · ' || e.nombres[2], '') END AS nivel_2,
    CASE WHEN e.c3 IS NOT NULL THEN e.c3 || COALESCE(' · ' || e.nombres[3], '') END AS nivel_3,
    CASE WHEN e.c4 IS NOT NULL THEN e.c4 || COALESCE(' · ' || e.nombres[4], '') END AS nivel_4,
    CASE WHEN e.c5 IS NOT NULL THEN e.c5 || COALESCE(' · ' || e.nombres[5], '') END AS nivel_5,
    CASE WHEN e.c6 IS NOT NULL THEN e.c6 || COALESCE(' · ' || e.nombres[6], '') END AS nivel_6
FROM cods e;

COMMENT ON VIEW mart.v_pbi_dim_partida_niveles IS
'DimPartida + nivel_1..nivel_6 ("código · nombre") para el visual Árbol Presupuesto. El código de cada escalón sale de ruta_capitulos y el nombre del ancestro real por capitulo_padre_id (F-111), no del código, que no es único en la obra. Clave: partida_id. Profundidad variable (niveles sobrantes NULL).';
