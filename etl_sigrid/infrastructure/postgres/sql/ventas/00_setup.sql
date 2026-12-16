-- etl_sigrid/infrastructure/postgres/sql/ventas/00_setup.sql
-- ============================================================================
-- F-040 · VENTAS (1/8): los dos esquemas y las funciones locales.
--
-- `ventas` es el esquema GENERAL (lo leen el estandar y el total, D5): los
-- clientes con su NOMBRE publico (D2) pero sin el CIF de la persona fisica,
-- las facturas de venta, las certificaciones, su enlace y el seguimiento hasta
-- el cobro. Ni direcciones, ni telefonos, ni correos, ni el CIF ni el nombre
-- de la cabecera de la factura.
-- `ventas_restringida` (D2 y D6 del humano, 2026-11-07) guarda lo personal del
-- cliente: solo la lee el perfil total (`R-PERFILES`, patron de
-- `compras_restringida`, F-138). La crea tambien `infra/sql/02_roles.sql`.
--
-- Las funciones son LOCALES a `ventas`, como `tesoreria.fn_fecha`: el modulo
-- solo lee `raw` (y `maestro.centros_coste`, SQL puro sobre `raw`) y no depende
-- del orden de construccion de otros. Sus literales son los de
-- `etl_sigrid/domain/ventas.py`; `tests/test_f040_sql.py` lo vigila.
--
-- F-160 anade las cuatro del contraste (al final); una de ellas,
-- `ventas.fn_coeficiente_certificacion`, llama AL EJECUTARSE a
-- `tesoreria.fn_coeficientes` (F-150), sin copiar sus codigos.
--
-- Lee de: nada al construirse (solo declara).
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS ventas;
CREATE SCHEMA IF NOT EXISTS ventas_restringida;

-- Fecha de Sigrid (entero AAAAMMDD) a DATE; 0, NULL o imposible = NULL. Es
-- copia LITERAL de `tesoreria.fn_fecha` (un test compara los cuerpos).
CREATE OR REPLACE FUNCTION ventas.fn_fecha(d BIGINT)
RETURNS DATE
LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN
    IF d IS NULL OR d = 0 THEN
        RETURN NULL;
    END IF;
    RETURN to_date(d::TEXT, 'YYYYMMDD');
EXCEPTION WHEN OTHERS THEN
    RETURN NULL;
END $$;

-- R5 · El CIF normalizado (`normalizar_cif`): mayusculas, sin espacios,
-- puntos ni guiones; vacio = NULL. R2-a (enmienda del humano, 2026-11-10): un
-- prefijo de pais de dos letras se quita SOLO si lo que queda es un NIF de
-- persona (`PATRON_NIF_CON_PREFIJO_PAIS`); una sociedad con prefijo, igual.
CREATE OR REPLACE FUNCTION ventas.fn_cif_normalizado(c TEXT)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN n ~ '^[A-Z]{2}[0-9KLMXYZ][0-9]{7}[A-Z]$' THEN substr(n, 3) ELSE n END
    FROM (SELECT NULLIF(upper(regexp_replace(c, '[\s.-]', '', 'g')), '') AS n) s;
$$;

-- R6 · Persona fisica (`es_persona_fisica`): `perfis` <> 0 o un CIF
-- normalizado con forma de NIF de persona (DNI, NIE o K/L/M).
CREATE OR REPLACE FUNCTION ventas.fn_es_persona_fisica(c TEXT, perfis INT)
RETURNS BOOLEAN
LANGUAGE sql IMMUTABLE AS $$
    SELECT COALESCE(perfis, 0) <> 0
        OR COALESCE(c ~ '^[0-9KLMXYZ][0-9]{7}[A-Z]$', FALSE);
$$;

-- R8 · CIF valido (`cif_valido`): la letra de control en DNI y NIE (X/Y/Z ->
-- 0/1/2); K/L/M y CIF de sociedad solo por forma. Vacio no es valido.
CREATE OR REPLACE FUNCTION ventas.fn_cif_valido(c TEXT)
RETURNS BOOLEAN
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE
        WHEN c IS NULL THEN FALSE
        WHEN c ~ '^[0-9]{8}[A-Z]$'
        THEN substr('TRWAGMYFPDXBNJZSQVHLCKE', (substr(c, 1, 8)::BIGINT % 23)::INT + 1, 1)
             = substr(c, 9, 1)
        WHEN c ~ '^[XYZ][0-9]{7}[A-Z]$'
        THEN substr('TRWAGMYFPDXBNJZSQVHLCKE',
                    ((translate(substr(c, 1, 1), 'XYZ', '012') || substr(c, 2, 7))::BIGINT
                     % 23)::INT + 1, 1)
             = substr(c, 9, 1)
        WHEN c ~ '^[KLM][0-9]{7}[A-Z]$' THEN TRUE
        WHEN c ~ '^[ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]$' THEN TRUE
        ELSE FALSE
    END;
$$;

-- R11-R12 · La columna de un recargo (`clase_recargo`), en este orden:
-- coeficientes, garantia, `RETESP` y otras. **El `IN` de la garantia es el
-- UNICO punto de la decision D4** (provisional, a la espera de Juan Romero):
-- es el literal de `CLASES_GARANTIA` del dominio y un test obliga a igualarlo.
CREATE OR REPLACE FUNCTION ventas.fn_clase_recargo(reccla INT)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE
        WHEN reccla = 0 THEN 'COEFICIENTES'
        WHEN reccla IN (4, 5) THEN 'GARANTIA'
        WHEN reccla = 1 THEN 'RETESP'
        ELSE 'OTRAS'
    END;
$$;

-- ---------------------------------------------------------------------------
-- F-160 · EL CONTRASTE: cuatro funciones, cada una UNICO punto de su regla y
-- copia letra a letra de `etl_sigrid/domain/ventas_contraste.py`
-- (`tests/test_f160_sql.py` compara los literales y `tests/test_f160_sandbox.py`
-- los resultados). Las usa `06c_contraste.sql`.
-- ---------------------------------------------------------------------------

-- R5 · «ImpOri + coe»: el coeficiente de certificacion de un contrato de venta
-- (`raw.obrctr.coestr`). Quita las lineas de RETENCION (codigo `RET*`, D12) y
-- lee las demas con `tesoreria.fn_coeficientes` (F-150, que no cambia: los
-- codigos viven en un solo sitio). Compone GG + BI SUMADOS y otros y baja en
-- CASCADA (D14), a 6 decimales: (1 + (gg + bi) / 100) x (1 + otros / 100) x
-- (1 + baja / 100). Sin lineas de coeficiente, 1; con una que no se entiende,
-- NULL (falla cerrado). Es plpgsql a proposito: no resuelve
-- `tesoreria.fn_coeficientes` al crearse, asi `ventas` no depende del orden de
-- construccion; la guarda de `06c_contraste.sql` comprueba que existe.
CREATE OR REPLACE FUNCTION ventas.fn_coeficiente_certificacion(f TEXT)
RETURNS NUMERIC
LANGUAGE plpgsql IMMUTABLE AS $$
DECLARE
    v_lineas TEXT;
    c        NUMERIC[];
BEGIN
    SELECT string_agg(btrim(u.t), E'\n' ORDER BY u.n) INTO v_lineas
      FROM unnest(regexp_split_to_array(COALESCE(f, ''), '\r?\n')) WITH ORDINALITY AS u(t, n)
     WHERE btrim(u.t) <> '' AND split_part(btrim(u.t), '|', 1) NOT LIKE 'RET%';
    IF v_lineas IS NULL THEN
        RETURN 1::NUMERIC(12, 6);
    END IF;
    c := tesoreria.fn_coeficientes(v_lineas);
    IF c IS NULL THEN
        RETURN NULL;
    END IF;
    RETURN ((1 + (COALESCE(c[1], 0) + COALESCE(c[2], 0)) / 100)
            * (1 + COALESCE(c[3], 0) / 100)
            * (1 + COALESCE(c[4], 0) / 100))::NUMERIC(12, 6);
END $$;

-- R11 · El cuadre de «ImpOri + coe» (a) con los documentos (d): CUADRA a menos
-- de 1.000 EUR o del 2 % de los documentos; si no, el ambito va por encima o
-- por debajo; SOLO_AMBITO o SOLO_DOCUMENTOS si falta uno; NULL si no hay nada.
CREATE OR REPLACE FUNCTION ventas.fn_cuadre_documentos(a NUMERIC, d NUMERIC)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE
        WHEN COALESCE(a, 0) = 0 AND COALESCE(d, 0) = 0 THEN NULL
        WHEN COALESCE(d, 0) = 0 THEN 'SOLO_AMBITO'
        WHEN COALESCE(a, 0) = 0 THEN 'SOLO_DOCUMENTOS'
        WHEN abs(a - d) < 1000 OR abs(a - d) < 0.02 * abs(d) THEN 'CUADRA'
        WHEN a > d THEN 'AMBITO_POR_ENCIMA'
        ELSE 'AMBITO_POR_DEBAJO'
    END;
$$;

-- R14 · La clase de un contrato frente al coeficiente MAYORITARIO de su obra
-- (m), en este orden. **Unico punto de la decision D4.** Sin mayoritario con
-- el que comparar, DENTRO (no hay «fuera» de nada).
CREATE OR REPLACE FUNCTION ventas.fn_clase_coeficiente(tiene_contrato BOOLEAN, c NUMERIC, m NUMERIC)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE
        WHEN NOT COALESCE(tiene_contrato, FALSE) THEN 'SIN_CONTRATO'
        WHEN c IS NULL THEN 'NO_RECONOCIDO'
        WHEN m IS NULL OR abs(c - m) < 0.0005 THEN 'DENTRO'
        WHEN c = 1 THEN 'FUERA_SIN_COEF'
        WHEN m = 1 THEN 'FUERA_CON_COEF'
        ELSE 'FUERA_COEF_DISTINTO'
    END;
$$;

-- R15 · La pista del NOMBRE del contrato, por este orden y sin distinguir
-- mayusculas; NULL si no casa ninguna. INFORMATIVA: ninguna suma, clase ni
-- guarda la usa. Patrones de `PISTAS_CONTRATO` del dominio.
CREATE OR REPLACE FUNCTION ventas.fn_pista_contrato(nombre TEXT)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE
        WHEN nombre ~* 'REVISI[OÓoó]N\s+(DE\s+)?PRECIOS|REV\.?\s*PRECIOS' THEN 'REVISION_PRECIOS'
        WHEN nombre ~* 'CONTRADICTORI' THEN 'CONTRADICTORIOS'
        WHEN nombre ~* 'ORDEN(ES)?\s+(DE\s+)?CAMBIO|MODIFICAD|AMPLIACI|MEJORA' THEN 'ORDEN_CAMBIO'
        WHEN nombre ~* 'SIN\s+COEF' THEN 'SIN_COEFICIENTES'
    END;
$$;
