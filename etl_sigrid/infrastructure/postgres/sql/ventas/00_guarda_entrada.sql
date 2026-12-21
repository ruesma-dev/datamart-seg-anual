-- etl_sigrid/infrastructure/postgres/sql/ventas/00_guarda_entrada.sql
-- ============================================================================
-- F-169 · LA GUARDA R31, AL EMPEZAR EL PASO (decision (b) del humano,
-- 2026-12-11). Primer sub-paso de `build_ventas` (F-040), delante de
-- `00_setup.sql`: si falta lo que `build_ventas` lee desde F-169 -`raw.cypcyp`,
-- que ingiere `ingest_raw`, o `retenciones.apuntes_contables_cliente`, que
-- construye `build_retenciones`-, el paso falla AQUI, con los dos nombres, antes
-- de que ningun sub-paso tire nada. Sin esto, `01`-`04` ya habrian reconstruido
-- sus tablas con CASCADE y las vistas de `05_vistas.sql` (`v_factura_cobro`,
-- `v_seguimiento_certificacion`) caerian hasta la noche siguiente.
--
-- Las guardas iguales de cabeza de `04b_cobro_agrupado.sql` y
-- `06d_conciliacion_retencion.sql` se quedan: defensa en profundidad, por si
-- alguien ejecuta un sub-paso suelto.
--
-- F-099 (R10) anade su propia lista, en un segundo bloque: las tablas de
-- `raw` que leen los contratos de obra (`06e`-`06g`) y el nombre del contrato
-- de facturas y certificaciones (`02`, `03`). Nueve de ellas entran en la
-- ingesta con F-099: la primera noche sin ellas, el paso falla aqui con sus
-- nombres y no a medias. `stg.partidas` y `stg.presupuesto` las vigila la
-- guarda de cabeza de `06f_partida_contrato.sql`.
--
-- Lee de: el catalogo (`to_regclass`): raw.cypcyp,
--         retenciones.apuntes_contables_cliente y las tablas de R10.
-- Escribe en: nada.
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

-- F-099 R10 · las tablas de `raw` de los contratos de obra, ANTES de tirar nada
DO $$
DECLARE
    v_falta TEXT;
BEGIN
    v_falta := concat_ws(', ',
        CASE WHEN to_regclass('raw.obrctr') IS NULL THEN 'raw.obrctr' END,
        CASE WHEN to_regclass('raw.obrctrsit') IS NULL THEN 'raw.obrctrsit' END,
        CASE WHEN to_regclass('raw.obrctrexp') IS NULL THEN 'raw.obrctrexp' END,
        CASE WHEN to_regclass('raw.obrctrexpsit') IS NULL THEN 'raw.obrctrexpsit' END,
        CASE WHEN to_regclass('raw.obrctranu') IS NULL THEN 'raw.obrctranu' END,
        CASE WHEN to_regclass('raw.obrctrpro') IS NULL THEN 'raw.obrctrpro' END,
        CASE WHEN to_regclass('raw.auxobrcon') IS NULL THEN 'raw.auxobrcon' END,
        CASE WHEN to_regclass('raw.auxobrcts') IS NULL THEN 'raw.auxobrcts' END,
        CASE WHEN to_regclass('raw.auxobrexp') IS NULL THEN 'raw.auxobrexp' END,
        CASE WHEN to_regclass('raw.auxobrctp') IS NULL THEN 'raw.auxobrctp' END,
        CASE WHEN to_regclass('raw.obrparpar') IS NULL THEN 'raw.obrparpar' END,
        CASE WHEN to_regclass('raw.rcg') IS NULL THEN 'raw.rcg' END,
        CASE WHEN to_regclass('raw.gra') IS NULL THEN 'raw.gra' END,
        CASE WHEN to_regclass('raw.auxgra') IS NULL THEN 'raw.auxgra' END);
    IF v_falta <> '' THEN
        RAISE EXCEPTION 'F-099 R10: falta %; build_ventas las lee desde F-099 y las trae ingest_raw (config/tables_sigrid.yaml)', v_falta;
    END IF;
END $$;
