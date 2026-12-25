-- etl_sigrid/infrastructure/postgres/sql/stg/13_clase_albaran.sql
--
-- F-177 · LA CLASE DEL ALBARÁN, en un solo punto para todo el datamart:
-- `compras/01_documentos.sql` (la columna `clase_albaran` de `compras.albaranes`)
-- y `tesoreria/09_albaranes_pendientes.sql` (la clase de cada línea del FIFO)
-- llaman a esta función y a ninguna otra, y ningún otro SQL compara la
-- referencia del proveedor con un literal (R4).
--
-- Lee: nada (función pura sobre la referencia que se le pasa, `raw.dca.entref`).
--
-- LA REGLA (criterio literal de Control de Costes, glosario del 2026-12-10,
-- términos 4, 26 y 34; D1 del humano, 2026-12-25): REIMPUTACION si la
-- referencia, en mayúsculas, CONTIENE `IMPU`; si no, PREVISION si contiene
-- `PREV` (también `XXPREV` y las anulaciones `ANULACPREV`, `AB_PREV`); si no
-- (y también sin referencia), NORMAL. Solo NORMAL es pendiente de facturar; el
-- coste incurrido no cambia.
--
-- LOS LITERALES NO SE INVENTAN AQUÍ. Las dos marcas y los tres nombres de clase
-- viven en `etl_sigrid/domain/clase_albaran.py`, el espejo en Python donde se
-- prueban; `tests/test_f177_sql.py` comprueba que este fichero usa esos mismos
-- y en el mismo orden. Si Negocio afina la marca, se cambia allí y aquí a la vez.
--
-- SOLO UNA FUNCIÓN, y fuera de los dos sellos (`build_stg_step.FICHEROS_DEL_SELLO`
-- y el de `descompuestos`): cambiarla no obliga a reconstruir ninguna obra de
-- `stg` ni a retrocear los descompuestos. `build_stg` la crea en su último
-- sub-paso, antes de que corran `tesoreria` y `compras`.
-- ============================================================================

CREATE OR REPLACE FUNCTION stg.fn_clase_albaran(referencia TEXT)
RETURNS TEXT LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
SELECT CASE WHEN upper(COALESCE(referencia, '')) LIKE '%IMPU%' THEN 'REIMPUTACION'
            WHEN upper(COALESCE(referencia, '')) LIKE '%PREV%' THEN 'PREVISION'
            ELSE 'NORMAL' END;
$$;

COMMENT ON FUNCTION stg.fn_clase_albaran(TEXT) IS
'F-177. La clase de un albaran por su referencia de proveedor (raw.dca.entref): REIMPUTACION si contiene IMPU; si no, PREVISION si contiene PREV; si no, NORMAL (tambien sin referencia). Sin distinguir mayusculas y en cualquier posicion. Solo NORMAL es pendiente de facturar.';
