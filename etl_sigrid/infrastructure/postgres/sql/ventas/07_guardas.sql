-- etl_sigrid/infrastructure/postgres/sql/ventas/07_guardas.sql
-- ============================================================================
-- F-040 · VENTAS (8/8): LA GUARDA (R24, R25).
--
-- Un solo bloque DO que tumba el paso (RAISE EXCEPTION, con la cifra) si lo
-- construido no es lo que dice `raw` o si algo personal ha quedado en el
-- esquema general. El paso termina FAILED y la noche sigue: nadie depende de
-- `build_ventas` y `R-FRESCURA` avisa de que `ventas` viene de una noche
-- anterior.
--
-- R25 · CUADRE CON `raw`:
--   * recuentos: `ventas.facturas` y `ventas_restringida.factura_cabecera`
--     = `raw.dvf`; `ventas.factura_lineas` = `raw.dvfpro`;
--     `ventas.certificaciones` = `raw.cer`;
--     `ventas_restringida.clientes_contacto` = `raw.cli`. Un JOIN que
--     duplique o pierda filas se ve aqui.
--   * Σ `base` de `ventas.facturas` = Σ `raw.dvf.totbas`, al centimo.
--   * las cuatro columnas de los recargos suman Σ `cuo` de los recargos de
--     las facturas (y de las certificaciones) que existen: el reparto de
--     `ventas.fn_clase_recargo` no pierde ni duplica nada, sea cual sea
--     `CLASES_GARANTIA` (D4).
-- R24 · NADA PERSONAL EN `ventas`:
--   * ningun `cif` ni `codigo_cliente` de `ventas.clientes` ni `cif_cliente`
--     de `ventas.facturas` de una persona fisica o con forma de NIF de persona
--     (el patron de `PATRON_NIF_PERSONA`; el codigo, desde R1-H1 del review);
--   * ninguna `descripcion` de linea de una factura de persona fisica;
--   * ninguna columna del esquema `ventas` cuyo nombre empiece por un prefijo
--     de `PREFIJOS_PROHIBIDOS_EN_VENTAS` (los de `ventas_restringida`).
--
-- Lee de: ventas.*, ventas_restringida.*, raw.dvf, raw.dvfpro, raw.cer,
--         raw.cli, raw.dvfrec, raw.cerrec, information_schema.columns.
-- Escribe en: nada.
-- ============================================================================

DO $$
DECLARE
    v_publicadas BIGINT;
    v_origen     BIGINT;
    v_publicado  NUMERIC;
    v_esperado   NUMERIC;
    v_columnas   TEXT;
BEGIN
    -- R25 · recuentos frente a raw -----------------------------------------
    v_publicadas := (SELECT count(*) FROM ventas.facturas);
    v_origen     := (SELECT count(*) FROM raw.dvf);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-040 R25: ventas.facturas tiene % filas y raw.dvf %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.factura_lineas);
    v_origen     := (SELECT count(*) FROM raw.dvfpro);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-040 R25: ventas.factura_lineas tiene % filas y raw.dvfpro %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.certificaciones);
    v_origen     := (SELECT count(*) FROM raw.cer);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-040 R25: ventas.certificaciones tiene % filas y raw.cer %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas_restringida.clientes_contacto);
    v_origen     := (SELECT count(*) FROM raw.cli);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-040 R25: ventas_restringida.clientes_contacto tiene % filas y raw.cli %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas_restringida.factura_cabecera);
    v_origen     := (SELECT count(*) FROM raw.dvf);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-040 R25: ventas_restringida.factura_cabecera tiene % filas y raw.dvf %', v_publicadas, v_origen;
    END IF;

    -- R25 · la base, al centimo ---------------------------------------------
    v_publicado := (SELECT COALESCE(SUM(base), 0) FROM ventas.facturas);
    v_esperado  := (SELECT COALESCE(SUM(COALESCE(totbas, 0)::NUMERIC(18, 2)), 0) FROM raw.dvf);
    IF v_publicado <> v_esperado THEN
        RAISE EXCEPTION 'F-040 R25: la base de ventas.facturas suma % y la de raw.dvf %', v_publicado, v_esperado;
    END IF;

    -- R25 · el reparto de los recargos en cuatro columnas ---------------------
    v_publicado := (SELECT COALESCE(SUM(importe_coeficientes + retencion_garantia + retencion_retesp + retencion_otras), 0) FROM ventas.facturas);
    v_esperado  := (SELECT COALESCE(SUM(r.cuo::NUMERIC(18, 2)), 0) FROM raw.dvfrec r JOIN raw.dvf f ON f.ide = r.docide);
    IF v_publicado <> v_esperado THEN
        RAISE EXCEPTION 'F-040 R25: los recargos de ventas.facturas suman % y los de raw.dvfrec %', v_publicado, v_esperado;
    END IF;

    v_publicado := (SELECT COALESCE(SUM(importe_coeficientes + retencion_garantia + retencion_retesp + retencion_otras), 0) FROM ventas.certificaciones);
    v_esperado  := (SELECT COALESCE(SUM(r.cuo::NUMERIC(18, 2)), 0) FROM raw.cerrec r JOIN raw.cer k ON k.ide = r.docide);
    IF v_publicado <> v_esperado THEN
        RAISE EXCEPTION 'F-040 R25: los recargos de ventas.certificaciones suman % y los de raw.cerrec %', v_publicado, v_esperado;
    END IF;

    -- R24 · ningun CIF de persona fisica en ventas ----------------------------
    v_publicadas := (SELECT count(*) FROM ventas.clientes WHERE cif IS NOT NULL AND (es_persona_fisica OR COALESCE(ventas.fn_cif_normalizado(cif) ~ '^[0-9KLMXYZ][0-9]{7}[A-Z]$', FALSE)));
    IF v_publicadas <> 0 THEN
        RAISE EXCEPTION 'F-040 R24: ventas.clientes publica el CIF de % personas fisicas', v_publicadas;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.clientes WHERE codigo_cliente IS NOT NULL AND (es_persona_fisica OR COALESCE(ventas.fn_cif_normalizado(codigo_cliente) ~ '^[0-9KLMXYZ][0-9]{7}[A-Z]$', FALSE)));
    IF v_publicadas <> 0 THEN
        RAISE EXCEPTION 'F-040 R24: ventas.clientes publica el codigo de % clientes persona fisica o con forma de NIF', v_publicadas;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.facturas WHERE cif_cliente IS NOT NULL AND (es_persona_fisica OR COALESCE(ventas.fn_cif_normalizado(cif_cliente) ~ '^[0-9KLMXYZ][0-9]{7}[A-Z]$', FALSE)));
    IF v_publicadas <> 0 THEN
        RAISE EXCEPTION 'F-040 R24: ventas.facturas publica el CIF de una persona fisica en % facturas', v_publicadas;
    END IF;

    -- R24 · ninguna descripcion de linea de persona fisica --------------------
    v_publicadas := (SELECT count(*) FROM ventas.factura_lineas l JOIN ventas.facturas f ON f.factura_id = l.factura_id WHERE f.es_persona_fisica AND l.descripcion IS NOT NULL);
    IF v_publicadas <> 0 THEN
        RAISE EXCEPTION 'F-040 R24: ventas.factura_lineas publica la descripcion de % lineas de personas fisicas', v_publicadas;
    END IF;

    -- R24 · ninguna columna personal en el esquema ventas ---------------------
    SELECT count(*), string_agg(table_name || '.' || column_name, ', ' ORDER BY table_name, column_name)
      INTO v_publicadas, v_columnas
      FROM information_schema.columns
     WHERE table_schema = 'ventas'
       AND (column_name LIKE 'direccion%' OR column_name LIKE 'telefono%' OR column_name LIKE 'correo%' OR column_name LIKE 'cif_cabecera%' OR column_name LIKE 'nombre_cabecera%');
    IF v_publicadas <> 0 THEN
        RAISE EXCEPTION 'F-040 R24: el esquema ventas tiene % columnas personales: %', v_publicadas, v_columnas;
    END IF;
END $$;

-- ============================================================================
-- F-160 · R21: LAS CINCO IGUALDADES DEL CONTRASTE (06c_contraste.sql), cada
-- una con el recuento de lo que falla y a 0,01 por obra o por partida:
--   1. Σ producido_origen de `ventas.contraste_partida` = la venta REAL de
--      `mart.fact_seguimiento_mensual`, obra a obra;
--   2. Σ certificado_documentos_origen de `ventas.contraste_contrato` = Σ (a
--      cuenta + coeficientes) de las certificaciones que cuentan, obra a obra;
--   3. la suma por obra de `ventas.contraste_contrato` = `ventas.contraste_obra`;
--   4. una partida CON_COEFICIENTES tiene certificado_origen = su ambito x
--      coeficiente, redondeado al centimo;
--   5. Σ facturado_origen de `ventas.contraste_obra` = Σ (base + RETESP) de las
--      facturas de esa obra (H1 de la review, pasada 2: que no se pierda
--      ninguna factura de una obra del universo).
-- R22: la guarda de columnas personales de F-040 (arriba) ya recorre todo
-- `ventas`, tambien las cinco del contraste, sin cambiar su lista.
-- Solo se evalua con `ventas.contraste_obra` construida: en el paso siempre lo
-- esta (06c corre antes y, si falla, el paso para alli); la sandbox de F-040,
-- que no monta `stg` ni `mart`, no la construye.
-- ============================================================================

DO $$
DECLARE
    v_fallan BIGINT;
BEGIN
    IF to_regclass('ventas.contraste_obra') IS NULL THEN RETURN; END IF;

    -- 1 · el producido es la venta REAL de mart --------------------------------
    SELECT count(*) INTO v_fallan
      FROM (SELECT p.obra_id, SUM(p.producido_origen) AS producido
              FROM ventas.contraste_partida p GROUP BY p.obra_id) a
      FULL JOIN (SELECT f.obra_id, SUM(f.importe_mes) AS venta
              FROM mart.fact_seguimiento_mensual f WHERE f.concepto = 'VENTA' AND f.tipo_dato = 'REAL'
             GROUP BY f.obra_id) b ON b.obra_id = a.obra_id
     WHERE abs(COALESCE(a.producido, 0) - COALESCE(b.venta, 0)) > 0.01;
    IF v_fallan <> 0 THEN
        RAISE EXCEPTION 'F-160 R21: % obras con el producido de ventas.contraste_partida distinto de la venta REAL de mart', v_fallan;
    END IF;

    -- 2 · los documentos son los de las certificaciones que cuentan ------------
    SELECT count(*) INTO v_fallan
      FROM (SELECT c.obra_id, SUM(c.certificado_documentos_origen) AS docs
              FROM ventas.contraste_contrato c GROUP BY c.obra_id) a
      FULL JOIN (SELECT k.obra_id, SUM(k.importe_a_cuenta + k.importe_coeficientes) AS docs
              FROM ventas.certificaciones k WHERE k.cuenta AND k.obra_id IS NOT NULL
             GROUP BY k.obra_id) b ON b.obra_id = a.obra_id
     WHERE abs(COALESCE(a.docs, 0) - COALESCE(b.docs, 0)) > 0.01;
    IF v_fallan <> 0 THEN
        RAISE EXCEPTION 'F-160 R21: % obras con los documentos de ventas.contraste_contrato distintos de las certificaciones que cuentan', v_fallan;
    END IF;

    -- 3 · la obra es la suma de sus contratos -----------------------------------
    SELECT count(*) INTO v_fallan
      FROM ventas.contraste_obra o
      LEFT JOIN (SELECT c.obra_id,
                        SUM(c.producido_origen) AS producido,
                        SUM(c.certificado_ambito_origen) AS ambito,
                        SUM(c.certificado_origen) AS certificado,
                        SUM(c.certificado_documentos_origen) AS docs,
                        SUM(c.facturado_origen) AS facturado
                   FROM ventas.contraste_contrato c GROUP BY c.obra_id) s ON s.obra_id = o.obra_id
     WHERE abs(COALESCE(o.producido_origen, 0) - COALESCE(s.producido, 0)) > 0.01
        OR abs(COALESCE(o.certificado_ambito_origen, 0) - COALESCE(s.ambito, 0)) > 0.01
        OR abs(COALESCE(o.certificado_origen, 0) - COALESCE(s.certificado, 0)) > 0.01
        OR abs(COALESCE(o.certificado_documentos_origen, 0) - COALESCE(s.docs, 0)) > 0.01
        OR abs(COALESCE(o.facturado_origen, 0) - COALESCE(s.facturado, 0)) > 0.01;
    IF v_fallan <> 0 THEN
        RAISE EXCEPTION 'F-160 R21: % obras de ventas.contraste_obra no son la suma de ventas.contraste_contrato', v_fallan;
    END IF;

    -- 4 · «ImpOri + coe», partida a partida -------------------------------------
    SELECT count(*) INTO v_fallan
      FROM ventas.contraste_partida p
     WHERE p.estado_coeficiente = 'CON_COEFICIENTES' AND p.certificado_origen IS DISTINCT FROM (p.certificado_ambito_origen * p.coeficiente_certificacion)::NUMERIC(18, 2);
    IF v_fallan <> 0 THEN
        RAISE EXCEPTION 'F-160 R21: % partidas con coeficiente cuyo certificado_origen no es su ambito por el coeficiente', v_fallan;
    END IF;

    -- 5 · lo facturado son todas las facturas de la obra (base + RETESP) --------
    SELECT count(*) INTO v_fallan
      FROM ventas.contraste_obra o
      LEFT JOIN (SELECT fa.obra_id, SUM(fa.base + fa.retencion_retesp) AS facturado FROM ventas.facturas fa WHERE fa.obra_id IS NOT NULL
             GROUP BY fa.obra_id) b ON b.obra_id = o.obra_id
     WHERE abs(COALESCE(o.facturado_origen, 0) - COALESCE(b.facturado, 0)) > 0.01;
    IF v_fallan <> 0 THEN
        RAISE EXCEPTION 'F-160 R21: % obras de ventas.contraste_obra con lo facturado distinto de sus facturas', v_fallan;
    END IF;
END $$;

-- ============================================================================
-- F-099 · R20: LOS CONTRATOS DE OBRA CUADRAN EN FILAS CON SU `raw`. La ficha y
-- sus cinco pestanas son una fila por fila de su tabla, sin filtro (R1, R7-R9),
-- y `ventas.partida_contrato`, una por partida de `stg.partidas` (R11): un JOIN
-- que duplique o pierda filas se ve aqui. `ventas.documento_adjuntos` no entra
-- (es un filtro de `raw.rcg`); su guarda de huerfanos esta en `06g`.
-- R24 de F-040 (arriba) ya recorre todo `ventas` sin cambiar su lista: la
-- persona de contacto, el departamento y la referencia del cliente van en
-- `ventas.contratos` por decision del humano (D2), y no son prefijos vetados.
-- Solo se evalua con `ventas.contratos` construida: en el paso siempre lo esta
-- (06e corre antes); la sandbox de F-040 no la construye.
-- ============================================================================

DO $$
DECLARE
    v_publicadas BIGINT;
    v_origen     BIGINT;
BEGIN
    IF to_regclass('ventas.contratos') IS NULL THEN RETURN; END IF;

    v_publicadas := (SELECT count(*) FROM ventas.contratos);
    v_origen     := (SELECT count(*) FROM raw.obrctr);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.contratos tiene % filas y raw.obrctr %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.contrato_situaciones);
    v_origen     := (SELECT count(*) FROM raw.obrctrsit);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.contrato_situaciones tiene % filas y raw.obrctrsit %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.contrato_expedientes);
    v_origen     := (SELECT count(*) FROM raw.obrctrexp);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.contrato_expedientes tiene % filas y raw.obrctrexp %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.expediente_situaciones);
    v_origen     := (SELECT count(*) FROM raw.obrctrexpsit);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.expediente_situaciones tiene % filas y raw.obrctrexpsit %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.contrato_anualidades);
    v_origen     := (SELECT count(*) FROM raw.obrctranu);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.contrato_anualidades tiene % filas y raw.obrctranu %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.contrato_prorrogas);
    v_origen     := (SELECT count(*) FROM raw.obrctrpro);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.contrato_prorrogas tiene % filas y raw.obrctrpro %', v_publicadas, v_origen;
    END IF;

    v_publicadas := (SELECT count(*) FROM ventas.partida_contrato);
    v_origen     := (SELECT count(*) FROM stg.partidas);
    IF v_publicadas <> v_origen THEN
        RAISE EXCEPTION 'F-099 R20: ventas.partida_contrato tiene % filas y stg.partidas %', v_publicadas, v_origen;
    END IF;
END $$;
