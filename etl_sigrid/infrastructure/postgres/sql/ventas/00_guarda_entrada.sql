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
-- Lee de: el catalogo (`to_regclass`): raw.cypcyp,
--         retenciones.apuntes_contables_cliente.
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
