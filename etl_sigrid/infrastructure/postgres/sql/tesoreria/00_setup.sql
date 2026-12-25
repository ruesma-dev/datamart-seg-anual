-- etl_sigrid/infrastructure/postgres/sql/tesoreria/00_setup.sql
-- ============================================================================
-- F-037 · SCHEMA tesoreria (1/4): los dos esquemas, sus funciones y sus tablas
--
-- LA CARTERA DE COBROS Y PAGOS (fase 1): una fila por EFECTO de `raw.pag`
-- (sentido PAGO) y de `raw.cob` (sentido COBRO), tal cual. Es un HECHO de
-- Sigrid, no un calculo. La fase 2 (F-140: devengo pendiente, plazos y
-- condiciones de contrato, catalogo de hipotesis) va al final de este fichero;
-- la conversion devengo -> caja sigue FUERA: la hace la IA, declarandola.
--
-- Modulo independiente, como `contabilidad`: lee SOLO de `raw.*` y de la vista
-- `maestro.centros_coste` (el puente centro de coste -> obra, SQL puro sobre
-- `raw`). Por eso `build_tesoreria` declara solo `ingest_raw`. Nadie depende de
-- el en `depends_on`: `compras.vencimientos` es una VISTA de `tesoreria.efectos`
-- y solo necesita que la tabla EXISTA (D9).
--
-- DOS ESQUEMAS, patron de F-135. Los pagos de PERSONAL (nominas, embargos,
-- cuotas: decision del humano del 2026-10-13, «los pagos de nominas deben
-- quedar restringidos») viven FISICAMENTE en `tesoreria_restringida`, que el
-- rol estandar nunca recibe; la general, `tesoreria`, no los tiene. El criterio,
-- en `etl_sigrid/domain/tesoreria.py`.
--
-- Cinco tablas, en este orden (cada fichero la suya):
--   01_efectos_completo.sql          tesoreria_restringida.efectos       todos, con la marca
--   02_efectos_general.sql           tesoreria.efectos                    sin los de personal
--   03_efectos_restringidos_mes.sql  tesoreria.efectos_restringidos_mes  cuantos faltan, sin importes
--   03b_efecto_procesos_completo.sql tesoreria_restringida.efecto_procesos  los pasos de todos (F-176)
--   03c_efecto_procesos_general.sql  tesoreria.efecto_procesos            los pasos de la general (F-176)
--
-- NINGUNA TABLA SE DROPEA (R14): `CREATE TABLE IF NOT EXISTS` aqui y
-- `TRUNCATE` + `INSERT` en cada build, el patron de `personal`. Un `DROP ...
-- CASCADE` de `tesoreria.efectos` se llevaria por delante la vista
-- `compras.vencimientos` y todo lo que cuelga de ella, y los GRANT. Una columna
-- nueva va con `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` (precedente F-101).
--
-- F-175: lo unico que se tira son las columnas que F-175 retira (la venta con
-- coeficientes, `DROP COLUMN IF EXISTS`, idempotente) y, antes, la vista de
-- F-040 que leia una de ellas (`ventas.v_contraste_certificado_obra`).
--
-- Sin `GRANT` ni `ALTER DEFAULT PRIVILEGES`: los permisos son de `apply_grants`,
-- que cada noche concede `tesoreria`, veta `tesoreria_restringida` al rol
-- estandar y la concede al autorizado (F-135, F-136).
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS tesoreria;
-- Lo crea el dueno de los objetos (`sigrid_dm_etl`, por PG_SET_ROLE) y nace sin
-- ninguna concesion al rol estandar: `apply_grants` le revoca USAGE cada noche.
CREATE SCHEMA IF NOT EXISTS tesoreria_restringida;

-- La fecha de Sigrid es un entero AAAAMMDD: 0, NULL o invalida -> NULL. COPIA
-- de `compras.fn_sigrid_date` (un test compara los cuerpos): un modulo no
-- depende de otro que se construye DESPUES (compras lee de este).
CREATE OR REPLACE FUNCTION tesoreria.fn_fecha(d BIGINT)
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

COMMENT ON FUNCTION tesoreria.fn_fecha(BIGINT) IS
'Convierte una fecha entera de Sigrid (AAAAMMDD) a DATE. NULL para 0, NULL o invalida. Copia deliberada de compras.fn_sigrid_date: tesoreria no depende de ningun otro esquema construido.';

-- Serie documental = prefijo alfabetico del codigo ('FR26/06051_01' -> 'FR').
-- COPIA de `compras.fn_serie` (R6; un test compara los cuerpos).
CREATE OR REPLACE FUNCTION tesoreria.fn_serie(cod TEXT)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT UPPER(COALESCE(substring(cod FROM '^[A-Za-z]+'), ''));
$$;

COMMENT ON FUNCTION tesoreria.fn_serie(TEXT) IS
'Serie documental: el prefijo alfabetico del codigo, en mayusculas. Copia deliberada de compras.fn_serie.';


-- ---------------------------------------------------------------------------
-- tesoreria_restringida.efectos — LA CARTERA COMPLETA (R5-R9)
--
-- Una fila por efecto de `raw.pag` y `raw.cob` (256.952 + 21.914 el
-- 2026-10-13), con `restringido` y `motivo_restriccion`. La leen el grupo
-- autorizado y el login total; el estandar, nunca. Las columnas que hereda
-- `compras.vencimientos` llevan los TIPOS de la tabla de F-080 (la vista los
-- publica tal cual: un test fija la lista).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria_restringida.efectos (
    efecto_id               INTEGER       PRIMARY KEY,
    sentido                 VARCHAR(5)    NOT NULL,
    empresa_id              INTEGER,
    codigo_efecto           VARCHAR(24),
    descripcion_efecto      VARCHAR(128),
    serie_efecto            TEXT,
    documento_id            INTEGER,
    codigo_documento        VARCHAR(24),
    tipo_documento          INTEGER,
    es_factura_compra       BOOLEAN       NOT NULL,
    tercero_id              INTEGER,
    tercero_nombre          VARCHAR(128),
    tercero_cif             VARCHAR(24),
    fecha_emision           DATE,
    fecha_vencimiento       DATE,
    fecha_real              DATE,
    importe                 NUMERIC(18,2) NOT NULL,
    importe_flujo           NUMERIC(18,2) NOT NULL,
    estado_tesoreria        VARCHAR(10)   NOT NULL,
    estado_codigo           INTEGER,
    estado_sigrid           VARCHAR(48),
    efecto_anulado          BOOLEAN,
    fecha_anulacion         DATE,
    medio_pago_id           INTEGER,
    medio_pago              VARCHAR(48),
    naturaleza_pago_id      INTEGER,
    naturaleza_pago         VARCHAR(48),
    cuenta_contable_id      INTEGER,
    cuenta_contable         VARCHAR(24),
    cuenta_contable_nombre  VARCHAR(128),
    banco_id                INTEGER,
    banco                   VARCHAR(48),
    sucursal_id             INTEGER,
    sucursal                VARCHAR(48),
    retencion_id            INTEGER,
    centro_coste_id         INTEGER,
    obra_id                 INTEGER,
    codigo_obra             VARCHAR(24),
    nombre_obra             VARCHAR(128),
    remesa_id               INTEGER,
    codigo_remesa           VARCHAR(24),
    fecha_remesa            DATE,
    importe_remesa          NUMERIC,
    previsto_antiguo        BOOLEAN       NOT NULL,
    restringido             BOOLEAN       NOT NULL,
    motivo_restriccion      VARCHAR(24)
);

CREATE INDEX IF NOT EXISTS idx_tesr_efe_sentido   ON tesoreria_restringida.efectos (sentido);
CREATE INDEX IF NOT EXISTS idx_tesr_efe_estado    ON tesoreria_restringida.efectos (estado_tesoreria);
CREATE INDEX IF NOT EXISTS idx_tesr_efe_vto       ON tesoreria_restringida.efectos (fecha_vencimiento);
CREATE INDEX IF NOT EXISTS idx_tesr_efe_tercero   ON tesoreria_restringida.efectos (tercero_id);
CREATE INDEX IF NOT EXISTS idx_tesr_efe_obra      ON tesoreria_restringida.efectos (obra_id);
CREATE INDEX IF NOT EXISTS idx_tesr_efe_documento ON tesoreria_restringida.efectos (documento_id);
CREATE INDEX IF NOT EXISTS idx_tesr_efe_remesa    ON tesoreria_restringida.efectos (remesa_id);

-- F-140 (D10-A): por que via se asigno la obra (CENTRO, CONTRATO,
-- FACTURA_CABECERA, FACTURA_LINEAS). Con ALTER, como F-101: queda AL FINAL en
-- la base de hoy y en una nueva, y `compras.vencimientos` no la ve.
ALTER TABLE tesoreria_restringida.efectos ADD COLUMN IF NOT EXISTS obra_via VARCHAR(16);


-- ---------------------------------------------------------------------------
-- tesoreria.efectos — LA CARTERA GENERAL (R10, R11)
--
-- Las filas de la completa que NO son de personal, con sus mismas columnas en
-- el mismo orden salvo `restringido` y `motivo_restriccion`. De ella cuelga la
-- vista `compras.vencimientos` (D1): por eso no se dropea nunca.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.efectos (
    efecto_id               INTEGER       PRIMARY KEY,
    sentido                 VARCHAR(5)    NOT NULL,
    empresa_id              INTEGER,
    codigo_efecto           VARCHAR(24),
    descripcion_efecto      VARCHAR(128),
    serie_efecto            TEXT,
    documento_id            INTEGER,
    codigo_documento        VARCHAR(24),
    tipo_documento          INTEGER,
    es_factura_compra       BOOLEAN       NOT NULL,
    tercero_id              INTEGER,
    tercero_nombre          VARCHAR(128),
    tercero_cif             VARCHAR(24),
    fecha_emision           DATE,
    fecha_vencimiento       DATE,
    fecha_real              DATE,
    importe                 NUMERIC(18,2) NOT NULL,
    importe_flujo           NUMERIC(18,2) NOT NULL,
    estado_tesoreria        VARCHAR(10)   NOT NULL,
    estado_codigo           INTEGER,
    estado_sigrid           VARCHAR(48),
    efecto_anulado          BOOLEAN,
    fecha_anulacion         DATE,
    medio_pago_id           INTEGER,
    medio_pago              VARCHAR(48),
    naturaleza_pago_id      INTEGER,
    naturaleza_pago         VARCHAR(48),
    cuenta_contable_id      INTEGER,
    cuenta_contable         VARCHAR(24),
    cuenta_contable_nombre  VARCHAR(128),
    banco_id                INTEGER,
    banco                   VARCHAR(48),
    sucursal_id             INTEGER,
    sucursal                VARCHAR(48),
    retencion_id            INTEGER,
    centro_coste_id         INTEGER,
    obra_id                 INTEGER,
    codigo_obra             VARCHAR(24),
    nombre_obra             VARCHAR(128),
    remesa_id               INTEGER,
    codigo_remesa           VARCHAR(24),
    fecha_remesa            DATE,
    importe_remesa          NUMERIC,
    previsto_antiguo        BOOLEAN       NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tes_efe_sentido   ON tesoreria.efectos (sentido);
CREATE INDEX IF NOT EXISTS idx_tes_efe_estado    ON tesoreria.efectos (estado_tesoreria);
CREATE INDEX IF NOT EXISTS idx_tes_efe_vto       ON tesoreria.efectos (fecha_vencimiento);
CREATE INDEX IF NOT EXISTS idx_tes_efe_tercero   ON tesoreria.efectos (tercero_id);
CREATE INDEX IF NOT EXISTS idx_tes_efe_obra      ON tesoreria.efectos (obra_id);
CREATE INDEX IF NOT EXISTS idx_tes_efe_documento ON tesoreria.efectos (documento_id);
CREATE INDEX IF NOT EXISTS idx_tes_efe_remesa    ON tesoreria.efectos (remesa_id);

-- F-140 (D10-A): la misma columna, al final, copiada de la completa por `02`.
ALTER TABLE tesoreria.efectos ADD COLUMN IF NOT EXISTS obra_via VARCHAR(16);


-- ---------------------------------------------------------------------------
-- tesoreria.efectos_restringidos_mes — CUANTOS faltan, SIN importes (R13, D6)
--
-- Empresa x sentido x anio x mes de vencimiento x estado. Un importe aqui seria
-- la nomina neta mensual, que es lo que se protege. Sin vencimiento (o sin
-- empresa), 0: la clave primaria no admite NULL.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.efectos_restringidos_mes (
    empresa_id        INTEGER     NOT NULL,
    sentido           VARCHAR(5)  NOT NULL,
    anio              INTEGER     NOT NULL,
    mes               INTEGER     NOT NULL,
    estado_tesoreria  VARCHAR(10) NOT NULL,
    num_efectos       BIGINT      NOT NULL,
    PRIMARY KEY (empresa_id, sentido, anio, mes, estado_tesoreria)
);


-- ---------------------------------------------------------------------------
-- F-176 · EL HISTORIAL DE PROCESOS DE LOS EFECTOS (R9, R16)
--
-- Una fila por paso de `raw.rac` de un efecto de la cartera: quien lanzo que
-- proceso, desde que estado, a cual y cuando. Mismo formato que
-- `compras.documento_procesos` (F-085) con los nombres de la cartera
-- (`efecto_id`, `sentido`, `codigo_efecto`). Partido como la cartera:
--   tesoreria_restringida.efecto_procesos  la COMPLETA, con `restringido` (03b)
--   tesoreria.efecto_procesos              la GENERAL, sin los pasos de nomina,
--                                          embargo ni cuota (03c, con su guarda)
-- Mismas columnas y tipos en el mismo orden; la completa lleva `restringido`
-- al final. Clave `paso_id` (`rac.ide`). Los textos de `raw` van en TEXT: un
-- VARCHAR mas corto que el de Sigrid tumbaria el INSERT.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria_restringida.efecto_procesos (
    paso_id                INTEGER       PRIMARY KEY,
    efecto_id              INTEGER       NOT NULL,
    sentido                VARCHAR(5)    NOT NULL,
    codigo_efecto          VARCHAR(24),
    proceso_id             INTEGER,
    proceso                TEXT,
    estado_origen_id       INTEGER,
    estado_origen_codigo   TEXT,
    estado_origen          TEXT,
    estado_destino_id      INTEGER,
    estado_destino_codigo  TEXT,
    estado_destino         TEXT,
    usuario                TEXT,
    nombre_usuario         TEXT,
    fecha                  DATE,
    hora                   TIME,
    momento                TIMESTAMP,
    asiento_id             INTEGER,
    orden                  INTEGER       NOT NULL,
    es_ultimo              BOOLEAN       NOT NULL,
    encaja_con_anterior    BOOLEAN,
    dias_desde_anterior    NUMERIC,
    restringido            BOOLEAN       NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tesr_epr_efecto  ON tesoreria_restringida.efecto_procesos (efecto_id, orden);
CREATE INDEX IF NOT EXISTS idx_tesr_epr_usuario ON tesoreria_restringida.efecto_procesos (usuario);
CREATE INDEX IF NOT EXISTS idx_tesr_epr_fecha   ON tesoreria_restringida.efecto_procesos (fecha);

CREATE TABLE IF NOT EXISTS tesoreria.efecto_procesos (
    paso_id                INTEGER       PRIMARY KEY,
    efecto_id              INTEGER       NOT NULL,
    sentido                VARCHAR(5)    NOT NULL,
    codigo_efecto          VARCHAR(24),
    proceso_id             INTEGER,
    proceso                TEXT,
    estado_origen_id       INTEGER,
    estado_origen_codigo   TEXT,
    estado_origen          TEXT,
    estado_destino_id      INTEGER,
    estado_destino_codigo  TEXT,
    estado_destino         TEXT,
    usuario                TEXT,
    nombre_usuario         TEXT,
    fecha                  DATE,
    hora                   TIME,
    momento                TIMESTAMP,
    asiento_id             INTEGER,
    orden                  INTEGER       NOT NULL,
    es_ultimo              BOOLEAN       NOT NULL,
    encaja_con_anterior    BOOLEAN,
    dias_desde_anterior    NUMERIC
);

CREATE INDEX IF NOT EXISTS idx_tes_epr_efecto  ON tesoreria.efecto_procesos (efecto_id, orden);
CREATE INDEX IF NOT EXISTS idx_tes_epr_usuario ON tesoreria.efecto_procesos (usuario);
CREATE INDEX IF NOT EXISTS idx_tes_epr_fecha   ON tesoreria.efecto_procesos (fecha);


-- ============================================================================
-- F-140 · LA FASE 2: LOS INGREDIENTES PARA PASAR EL DEVENGO A CAJA
--
-- EL DATAMART NO CONVIERTE DEVENGO EN CAJA (regla del humano). Publica los
-- ingredientes -las formas de pago y cobro con su formula leida, las
-- condiciones de los contratos, el devengo pendiente de cada obra descontado
-- lo ejecutado desde su version- y el CATALOGO de hipotesis de conversion con
-- sus valores por defecto y por obra. Ninguna tabla tiene una columna de caja
-- (un plazo, una retencion o un IVA aplicados a un devengo): lo prueba
-- `tests/test_f140_sql.py` con `PATRON_COLUMNA_DE_CAJA` del dominio.
--
-- Mismo patron que la cartera: `CREATE TABLE IF NOT EXISTS` aqui y `TRUNCATE`
-- + `INSERT` en cada build, sin `DROP` ni `GRANT` (el esquema ya lo concede y
-- lo veta entero `apply_grants`).
-- ============================================================================

-- ---------------------------------------------------------------------------
-- La formula de plazo (`auxpag.formul`, `auxcob.formul`): R7, R8
--
-- Tokens separados por blancos; `N` = dias de un vencimiento y `NR` = dias del
-- efecto de RETENCION. Lo que no casa con esa gramatica (un token ajeno, dos
-- `NR`, vacia o NULL) NO se interpreta: falla cerrado. Mismos literales que
-- `etl_sigrid/domain/proyeccion_caja.py` (`REGEX_TOKEN_DIAS`,
-- `REGEX_TOKEN_RETENCION`, `SEPARADOR_TOKENS`); un test los compara.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION tesoreria.fn_plazo_reconocido(f TEXT)
RETURNS BOOLEAN
LANGUAGE sql IMMUTABLE AS $$
    SELECT f IS NOT NULL
       AND btrim(f) <> ''
       AND NOT EXISTS (
           SELECT 1
           FROM unnest(regexp_split_to_array(btrim(f), '\s+')) AS u(t)
           WHERE t !~ '^[0-9]+$' AND t !~ '^[0-9]+R$'
       )
       AND (SELECT count(*)
            FROM unnest(regexp_split_to_array(btrim(f), '\s+')) AS u(t)
            WHERE t ~ '^[0-9]+R$') <= 1;
$$;

COMMENT ON FUNCTION tesoreria.fn_plazo_reconocido(TEXT) IS
'F-140. Cierto si la formula de plazo de Sigrid casa con su gramatica: tokens N (dias de un vencimiento) y como mucho un NR (dias de la retencion). Vacia, NULL, un token ajeno o dos NR: falso (falla cerrado).';

-- Los dias de cada vencimiento, EN EL ORDEN ESCRITO; sin reconocer, vacio.
CREATE OR REPLACE FUNCTION tesoreria.fn_plazo_dias(f TEXT)
RETURNS INT[]
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN tesoreria.fn_plazo_reconocido(f)
                THEN ARRAY(SELECT u.t::INT
                           FROM unnest(regexp_split_to_array(btrim(f), '\s+'))
                                WITH ORDINALITY AS u(t, n)
                           WHERE u.t ~ '^[0-9]+$' ORDER BY u.n)
                ELSE '{}'::INT[] END;
$$;

COMMENT ON FUNCTION tesoreria.fn_plazo_dias(TEXT) IS
'F-140. Los dias de cada vencimiento de una formula de plazo, en el orden escrito ("30 60 90" da {30,60,90}). Vacio si no tiene ninguno o si la formula no se reconoce.';

-- Los dias del efecto de retencion (`NR`); sin `NR` o sin reconocer, NULL.
CREATE OR REPLACE FUNCTION tesoreria.fn_plazo_dias_retencion(f TEXT)
RETURNS INT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN tesoreria.fn_plazo_reconocido(f)
                THEN (SELECT left(t, -1)::INT
                      FROM unnest(regexp_split_to_array(btrim(f), '\s+')) AS u(t)
                      WHERE t ~ '^[0-9]+R$') END;
$$;

COMMENT ON FUNCTION tesoreria.fn_plazo_dias_retencion(TEXT) IS
'F-140. Los dias del efecto de retencion de una formula de plazo ("120 450R" da 450). NULL si no tiene retencion o si la formula no se reconoce.';


-- ---------------------------------------------------------------------------
-- Los coeficientes del contrato con el cliente (`raw.obrctr.coestr`): F-150, R7, R8
--
-- Una LINEA por concepto (`\r\n`), cada una `CODIGO|etiqueta|valor||base`; se
-- lee POR CODIGO (campo 1) y el valor es el campo 3. GG y BI van a sus clases,
-- control de calidad y seguridad y salud a `otros`, la baja de adjudicacion a
-- `baja` y las retenciones `RET*` a `retencion`, que NO es coeficiente. Lo que
-- no se entiende (un codigo desconocido, un valor no numerico) da NULL entero:
-- falla cerrado y la partida cae al master. Vacio o NULL: NULL (sin dato).
-- Mismos literales que `etl_sigrid/domain/proyeccion_caja.py`
-- (`SEPARADOR_LINEAS`, `SEPARADOR_CAMPOS`, `REGEX_PORCENTAJE_COEF`,
-- `CLASE_POR_CODIGO`); `tests/test_f150_sql.py` los compara.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION tesoreria.fn_coeficientes(f TEXT)
RETURNS NUMERIC[]
LANGUAGE sql IMMUTABLE AS $$
    WITH lineas AS (
        SELECT split_part(l.t, '|', 1) AS codigo,
               btrim(split_part(l.t, '|', 3)) AS valor
        FROM unnest(regexp_split_to_array(f, '\r?\n')) AS u(t0)
        CROSS JOIN LATERAL (SELECT btrim(u.t0) AS t) AS l
        WHERE btrim(u.t0) <> ''
    ),
    clasificadas AS (
        SELECT CASE codigo
                   WHEN 'COEF_RECGG' THEN 'gg'
                   WHEN 'COEF_RECBI' THEN 'bi'
                   WHEN 'COEF_RECCC' THEN 'otros'
                   WHEN 'COEF_RECSYS' THEN 'otros'
                   WHEN 'COEF_DESADJ' THEN 'baja'
                   WHEN 'RETN' THEN 'retencion'
                   WHEN 'RETESP' THEN 'retencion'
                   WHEN 'RETNT' THEN 'retencion'
               END AS clase,
               CASE WHEN valor ~ '^-?[0-9]+(\.[0-9]+)?$' THEN valor::NUMERIC END AS v
        FROM lineas
    )
    SELECT CASE WHEN count(*) > 0 AND count(*) = count(clase) AND count(*) = count(v)
                THEN ARRAY[
                    sum(v) FILTER (WHERE clase = 'gg'),
                    sum(v) FILTER (WHERE clase = 'bi'),
                    sum(v) FILTER (WHERE clase = 'otros'),
                    sum(v) FILTER (WHERE clase = 'baja'),
                    sum(v) FILTER (WHERE clase = 'retencion')
                ] END
    FROM clasificadas;
$$;

COMMENT ON FUNCTION tesoreria.fn_coeficientes(TEXT) IS
'F-150. Los coeficientes de coestr de un contrato con el cliente, en puntos: {gg, bi, otros, baja, retencion}, cada uno la suma de sus lineas o NULL si no tiene. Una linea por concepto (CODIGO|etiqueta|valor||base), leida por codigo. NULL entero si un codigo es desconocido, un valor no es numero, o coestr esta vacio o es NULL: falla cerrado.';

-- Cierto si `coestr` se entiende entero (y tiene alguna linea).
CREATE OR REPLACE FUNCTION tesoreria.fn_coeficientes_reconocidos(f TEXT)
RETURNS BOOLEAN
LANGUAGE sql IMMUTABLE AS $$
    SELECT tesoreria.fn_coeficientes(f) IS NOT NULL;
$$;

COMMENT ON FUNCTION tesoreria.fn_coeficientes_reconocidos(TEXT) IS
'F-150. Cierto si el coestr de un contrato con el cliente se reconoce entero: todas sus lineas con un codigo conocido y un valor numerico. Vacio, NULL, un codigo desconocido o un valor no numerico: falso.';


-- ---------------------------------------------------------------------------
-- El catalogo de hipotesis (R1, R4) y los valores por obra del YAML (R3)
--
-- Los carga el sub-paso `hipotesis_carga` (Python) desde
-- `config/hipotesis_caja.yaml`, validado por el dominio, en UNA transaccion.
-- Los valores van en JSONB: una hipotesis es un DIAS, un PORCENTAJE, una
-- OPCION, un BOOLEANO, un MAPA_DIAS o un PERFIL_MESES (F-150).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.hipotesis_caja (
    codigo            VARCHAR(3)   PRIMARY KEY,
    sentido           VARCHAR(5)   NOT NULL,
    descripcion       TEXT         NOT NULL,
    unidad            VARCHAR(20)  NOT NULL,
    valor_defecto     JSONB NOT NULL,
    opciones          JSONB,
    fuente_defecto    TEXT         NOT NULL,
    ingrediente       TEXT,
    validado          BOOLEAN      NOT NULL,
    fecha_validacion  DATE,
    admite_obra       BOOLEAN      NOT NULL
);

-- F-150 (R27): `unidad` admite PERFIL_MESES (12 caracteres) en la tabla que ya
-- existe con VARCHAR(10). Ensanchar un VARCHAR no reescribe la tabla y repetirlo
-- con el mismo tipo no hace nada: idempotente.
ALTER TABLE tesoreria.hipotesis_caja ALTER COLUMN unidad TYPE VARCHAR(20);
-- F-150 (R1): el paso de la receta en que se aplica cada hipotesis. Admite NULL
-- solo para poder anadirla a la tabla con filas; la carga la llena SIEMPRE (el
-- dominio la exige).
ALTER TABLE tesoreria.hipotesis_caja ADD COLUMN IF NOT EXISTS paso_receta VARCHAR(12);

CREATE TABLE IF NOT EXISTS tesoreria.hipotesis_caja_manual (
    clave_obra  VARCHAR(40)  NOT NULL,
    codigo      VARCHAR(3)   NOT NULL,
    valor       JSONB NOT NULL,
    motivo      TEXT         NOT NULL,
    fecha       DATE         NOT NULL,
    PRIMARY KEY (clave_obra, codigo)
);

-- El valor RESUELTO por obra (R5): MANUAL > SIGRID > DEFECTO.
CREATE TABLE IF NOT EXISTS tesoreria.hipotesis_caja_obra (
    obra_id     INTEGER      NOT NULL,
    empresa_id  INTEGER,
    clave_obra  VARCHAR(40),
    codigo      VARCHAR(3)   NOT NULL,
    valor       JSONB NOT NULL,
    nivel       VARCHAR(7)   NOT NULL,
    fuente      VARCHAR(7)   NOT NULL,
    motivo      TEXT,
    PRIMARY KEY (obra_id, codigo)
);


-- ---------------------------------------------------------------------------
-- Las condiciones pactadas (R10, R11): una fila por contrato
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.condiciones_contrato_compra (
    contrato_id                     INTEGER       PRIMARY KEY,
    codigo_contrato                 VARCHAR(24),
    empresa_id                      INTEGER,
    obra_id                         INTEGER,
    codigo_obra                     VARCHAR(24),
    proveedor_id                    INTEGER,
    proveedor_nombre                VARCHAR(128),
    estado_id                       INTEGER,
    estado                          VARCHAR(48),
    importe_base                    NUMERIC(18,2),
    importe_iva                     NUMERIC(18,2),
    forma_pago_id                   INTEGER,
    forma_pago_codigo               VARCHAR(16),
    forma_pago                      VARCHAR(48),
    medio_pago                      VARCHAR(48),
    plazo_formula                   TEXT,
    dias_vencimientos               INT[],
    num_vencimientos                INTEGER,
    dias_retencion                  INTEGER,
    formula_reconocida              BOOLEAN       NOT NULL,
    proveedor_dias_fijos_pago       VARCHAR(24),
    proveedor_meses_sin_pago        VARCHAR(24),
    retencion_garantia_porcentaje   NUMERIC(10,4),
    retencion_garantia_concepto     VARCHAR(128),
    retencion_garantia_clase        INTEGER
);

CREATE INDEX IF NOT EXISTS idx_tes_ccc_obra      ON tesoreria.condiciones_contrato_compra (obra_id);
CREATE INDEX IF NOT EXISTS idx_tes_ccc_proveedor ON tesoreria.condiciones_contrato_compra (proveedor_id);

CREATE TABLE IF NOT EXISTS tesoreria.condiciones_contrato_cliente (
    contrato_cliente_id       INTEGER       PRIMARY KEY,
    codigo_contrato           VARCHAR(24),
    descripcion               VARCHAR(128),
    empresa_id                INTEGER,
    obra_id                   INTEGER,
    codigo_obra               VARCHAR(24),
    cliente_id                INTEGER,
    cliente_nombre            VARCHAR(128),
    forma_cobro_id            INTEGER,
    forma_cobro_codigo        VARCHAR(16),
    forma_cobro               VARCHAR(48),
    medio_cobro               VARCHAR(48),
    plazo_formula             TEXT,
    dias_vencimientos         INT[],
    num_vencimientos          INTEGER,
    dias_retencion            INTEGER,
    formula_reconocida        BOOLEAN       NOT NULL,
    retencion_porcentaje      NUMERIC(10,4),
    retencion_fuente          VARCHAR(16),
    retencion_concepto        VARCHAR(128),
    plazo_retencion_meses     NUMERIC(10,2),
    plazo_garantia_meses      NUMERIC(10,2),
    fecha_inicio_garantia     DATE
);

CREATE INDEX IF NOT EXISTS idx_tes_ccl_obra ON tesoreria.condiciones_contrato_cliente (obra_id);

-- F-175 (R16, D6): la vista de F-040 que lee la venta «con coeficientes» del
-- corte se tira ANTES de retirar esa columna (si no, el `DROP COLUMN` falla por
-- la dependencia). `tesoreria` corre antes que `ventas` y `ventas/05_vistas.sql`
-- ya no la crea: no reaparece. Sin el esquema `ventas`, el `IF EXISTS` lo salta.
DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra;

-- F-150 (R8, R18): los coeficientes de `coestr` y el IVA del contrato, al final
-- y con ALTER (la tabla ya existe con filas; precedente F-101). F-175 (D5, R5)
-- retira su factor, `coeficiente_contrato`: la unica composicion del
-- coeficiente del contrato es `ventas.fn_coeficiente_certificacion` (F-160).
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficientes_texto TEXT;
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficientes_reconocidos BOOLEAN;
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficiente_gg NUMERIC(9,4);
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficiente_bi NUMERIC(9,4);
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficiente_otros NUMERIC(9,4);
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficiente_baja NUMERIC(9,4);
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS retencion_coestr NUMERIC(9,4);
ALTER TABLE tesoreria.condiciones_contrato_cliente DROP COLUMN IF EXISTS coeficiente_contrato;
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS iva_id INTEGER;
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS iva_porcentaje NUMERIC(9,4);


-- ---------------------------------------------------------------------------
-- El devengo pendiente (R12-R15): por partida, por obra y mes, y su corte
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.devengo_pendiente_partida (
    obra_id               INTEGER       NOT NULL,
    empresa_id            INTEGER,
    clave_obra            VARCHAR(40),
    partida_id            INTEGER       NOT NULL,
    codigo_partida        VARCHAR(24),
    concepto              VARCHAR(5)    NOT NULL,
    categoria             VARCHAR(8),
    version_master        INTEGER       NOT NULL,
    tipo_master           VARCHAR(20),
    mes_version           DATE,
    mes_ultimo_cierre     DATE,
    plan_desde_version    NUMERIC(18,2) NOT NULL,
    plan_intervalo        NUMERIC(18,2) NOT NULL,
    ejecutado_intervalo   NUMERIC(18,2) NOT NULL,
    plan_restante         NUMERIC(18,2) NOT NULL,
    pendiente             NUMERIC(18,2) NOT NULL,
    sobre_ejecutado       NUMERIC(18,2) NOT NULL,
    PRIMARY KEY (obra_id, partida_id, concepto)
);

-- F-150 (R11, R19): el contrato de la partida y su IVA y retencion. Solo en
-- VENTA; en COSTE, NULL. F-175 (D1, R1) retira el coeficiente de venta: la venta
-- ya va en PEC («Importe Origen») y la caja no le aplica ninguno.
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS contrato_cliente_id INTEGER;
ALTER TABLE tesoreria.devengo_pendiente_partida DROP COLUMN IF EXISTS coeficiente_venta;
ALTER TABLE tesoreria.devengo_pendiente_partida DROP COLUMN IF EXISTS fuente_coeficiente;
ALTER TABLE tesoreria.devengo_pendiente_partida DROP COLUMN IF EXISTS coeficiente_master;
ALTER TABLE tesoreria.devengo_pendiente_partida DROP COLUMN IF EXISTS pendiente_con_coeficientes;
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS iva_porcentaje NUMERIC(9,4);
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS fuente_iva VARCHAR(8);
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS retencion_porcentaje NUMERIC(10,4);
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS fuente_retencion VARCHAR(8);
-- F-150 (N16, R45): la parte de PERSONAL propio de cada partida de COSTE (partes
-- hasta el cierre entre lo real a origen, tope 1) y lo pendiente que se paga el
-- ultimo dia del mes de su devengo. Solo COSTE; en VENTA, NULL.
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS cuota_personal NUMERIC(12,6);
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS pendiente_personal NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS fuente_personal VARCHAR(12);

CREATE TABLE IF NOT EXISTS tesoreria.devengo_pendiente_obra_mes (
    obra_id                      INTEGER       NOT NULL,
    empresa_id                   INTEGER,
    clave_obra                   VARCHAR(40),
    anio_mes                     DATE          NOT NULL,
    concepto                     VARCHAR(5)    NOT NULL,
    categoria                    VARCHAR(8)    NOT NULL,
    version_master               INTEGER       NOT NULL,
    mes_ultimo_cierre            DATE,
    importe_plan_restante        NUMERIC(18,2) NOT NULL,
    importe_pendiente            NUMERIC(18,2) NOT NULL,
    importe_retraso_sin_perfil   NUMERIC(18,2) NOT NULL,
    num_partidas                 INTEGER       NOT NULL,
    mes_pasado_sin_cierre        BOOLEAN       NOT NULL,
    PRIMARY KEY (obra_id, anio_mes, concepto, categoria)
);

-- F-150 (R20): el IVA y la retencion del contrato con las bases que no lo
-- tienen. Solo VENTA. F-175 (D1, R2) retira el pendiente con coeficientes y su
-- cociente.
ALTER TABLE tesoreria.devengo_pendiente_obra_mes DROP COLUMN IF EXISTS importe_pendiente_con_coeficientes;
ALTER TABLE tesoreria.devengo_pendiente_obra_mes DROP COLUMN IF EXISTS coeficiente_venta;
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS importe_iva_contrato NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS base_sin_iva_contrato NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS importe_retencion_contrato NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS base_sin_retencion_contrato NUMERIC(18,2);
-- F-150 (N16, R46): el personal del mes (por acumulado sobre el pendiente del mes, F-158). Solo COSTE.
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS importe_pendiente_personal NUMERIC(18,2);

CREATE TABLE IF NOT EXISTS tesoreria.devengo_corte_obra (
    obra_id                       INTEGER       NOT NULL,
    empresa_id                    INTEGER,
    clave_obra                    VARCHAR(40),
    concepto                      VARCHAR(5)    NOT NULL,
    version_master                INTEGER       NOT NULL,
    tipo_master                   VARCHAR(20),
    mes_version                   DATE,
    mes_ultimo_cierre             DATE,
    primer_mes_pendiente          DATE,
    num_versiones_pendientes      INTEGER       NOT NULL,
    num_partidas                  INTEGER       NOT NULL,
    plan_desde_version            NUMERIC(18,2) NOT NULL,
    plan_intervalo                NUMERIC(18,2) NOT NULL,
    ejecutado_intervalo           NUMERIC(18,2) NOT NULL,
    plan_restante                 NUMERIC(18,2) NOT NULL,
    pendiente                     NUMERIC(18,2) NOT NULL,
    sobre_ejecutado               NUMERIC(18,2) NOT NULL,
    adelantado                    NUMERIC(18,2) NOT NULL,
    retrasado                     NUMERIC(18,2) NOT NULL,
    ejecutado_sin_plan            NUMERIC(18,2) NOT NULL,
    retraso_sin_perfil            NUMERIC(18,2) NOT NULL,
    real_origen_corte             NUMERIC(18,2) NOT NULL,
    plan_total                    NUMERIC(18,2) NOT NULL,
    cartera_viva                  NUMERIC(18,2) NOT NULL,
    cartera_emitida_tras_cierre   NUMERIC(18,2) NOT NULL,
    PRIMARY KEY (obra_id, concepto)
);

-- F-150 (R23, N9): el hueco de facturacion de H26, NETO POR OBRA. Solo VENTA.
-- F-175 (D1, R7) retira la venta real con coeficientes y la de la media de obra:
-- la venta real es `real_origen_corte`, tal cual.
ALTER TABLE tesoreria.devengo_corte_obra DROP COLUMN IF EXISTS venta_real_origen_con_coeficientes;
ALTER TABLE tesoreria.devengo_corte_obra DROP COLUMN IF EXISTS venta_real_media_obra;
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS facturado_origen NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS venta_pendiente_facturar NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS facturado_por_delante NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS iva_pendiente_facturar_contrato NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS base_pendiente_facturar_sin_iva_contrato NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS retencion_pendiente_facturar_contrato NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS base_pendiente_facturar_sin_retencion_contrato NUMERIC(18,2);
-- F-150 (N12, R36): la parte de COSTE PROPORCIONAL (CP, estructura) de la cartera
-- de la obra, CON IVA: no es caja de la obra y el paso 7 de la receta la resta.
-- Solo COSTE.
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS cartera_viva_coste_proporcional NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS cartera_emitida_tras_cierre_coste_proporcional NUMERIC(18,2);
-- F-150 (N16, R46): el personal pendiente de la obra. Solo COSTE.
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS pendiente_personal NUMERIC(18,2);
-- F-150 (N17, R49): lo pendiente de coste de la obra que va por CONTRATO de compra
-- (la suma de las filas con contrato de `devengo_pendiente_contrato_mes`). Solo COSTE.
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS pendiente_enlazado_contrato NUMERIC(18,2);


-- ---------------------------------------------------------------------------
-- F-150 (N11, R34): los albaranes pendientes de facturar, NETOS por proveedor
--
-- Una fila por (obra, proveedor, contrato, mes del albaran) de las obras de la
-- receta; la llena `09_albaranes_pendientes.sql`. Sin proveedor, sin contrato o
-- sin fecha son claves validas: `NULLS NOT DISTINCT` (precedente
-- `retenciones.saldo_contable`), por eso un indice unico y no una clave primaria.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.albaranes_pendientes_neto (
    obra_id                  INTEGER       NOT NULL,
    empresa_id               INTEGER,
    clave_obra               VARCHAR(40),
    proveedor_id             INTEGER,
    contrato_id              INTEGER,
    mes_albaran              DATE,
    importe_pendiente_bruto  NUMERIC(18,2) NOT NULL,
    importe_sobrefacturado   NUMERIC(18,2) NOT NULL,
    importe_compensado       NUMERIC(18,2) NOT NULL,
    importe_pendiente_neto   NUMERIC(18,2) NOT NULL,
    meses_antiguedad         INTEGER,
    tras_cierre              BOOLEAN       NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_tes_albaranes_pendientes_neto ON tesoreria.albaranes_pendientes_neto (obra_id, proveedor_id, contrato_id, mes_albaran) NULLS NOT DISTINCT;


-- ---------------------------------------------------------------------------
-- F-177 (R17): las PREVISIONES vivas, NETAS por proveedor
--
-- Desde F-177 la tabla de arriba solo lleva albaranes NORMAL: las previsiones
-- de coste (la referencia contiene PREV) no son pendiente de facturar, pero son
-- coste ya contado en el cierre, sin factura y sin pagar, y van aqui (el
-- ingrediente de H31). Mismo grano, mismos tipos y misma clave que la de
-- albaranes, con sus nombres; la llena `09_albaranes_pendientes.sql` en la misma
-- transaccion.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.previsiones_vivas_neto (
    obra_id                  INTEGER       NOT NULL,
    empresa_id               INTEGER,
    clave_obra               VARCHAR(40),
    proveedor_id             INTEGER,
    contrato_id              INTEGER,
    mes_prevision            DATE,
    importe_previsto         NUMERIC(18,2) NOT NULL,
    importe_anulado          NUMERIC(18,2) NOT NULL,
    importe_compensado       NUMERIC(18,2) NOT NULL,
    importe_prevision_neta   NUMERIC(18,2) NOT NULL,
    meses_antiguedad         INTEGER,
    tras_cierre              BOOLEAN       NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_tes_previsiones_vivas_neto ON tesoreria.previsiones_vivas_neto (obra_id, proveedor_id, contrato_id, mes_prevision) NULLS NOT DISTINCT;


-- ---------------------------------------------------------------------------
-- F-150 (N14, R38): el SALDO DE PARTIDA de cada obra de la receta
--
-- Una fila por obra: lo cobrado y lo pagado REALIZADO hasta el build, CON IVA,
-- con los pagares agrupados (AGR) por separado y por sus ORIGINALES, la parte
-- de coste proporcional de lo pagado y el coste del personal de los partes. Lo
-- llena `10_saldo_partida.sql`; la cuenta del saldo la hace la receta (H28, H29).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.saldo_partida_obra (
    obra_id                                 INTEGER       NOT NULL,
    empresa_id                              INTEGER,
    clave_obra                              VARCHAR(40),
    fecha_corte                             DATE          NOT NULL,
    mes_ultimo_cierre                       DATE,
    cobrado_realizado                       NUMERIC(18,2) NOT NULL,
    pagado_realizado_sin_agr                NUMERIC(18,2) NOT NULL,
    pagado_agr_con_obra                     NUMERIC(18,2) NOT NULL,
    agrupados_vencidos                      NUMERIC(18,2) NOT NULL,
    agrupados_pendientes                    NUMERIC(18,2) NOT NULL,
    cartera_viva_agr_con_obra               NUMERIC(18,2) NOT NULL,
    pagado_coste_proporcional               NUMERIC(18,2) NOT NULL,
    agrupados_vencidos_coste_proporcional   NUMERIC(18,2) NOT NULL,
    personal_coste_partes                   NUMERIC(18,2) NOT NULL,
    iva_soportado_pagado                    NUMERIC(18,2) NOT NULL,
    iva_repercutido_cobrado                 NUMERIC(18,2) NOT NULL,
    iva_soportado_pagado_hasta_4t           NUMERIC(18,2) NOT NULL,
    iva_repercutido_cobrado_hasta_4t        NUMERIC(18,2) NOT NULL,
    iva_soportado_pagado_hasta_4m           NUMERIC(18,2) NOT NULL,
    iva_repercutido_cobrado_hasta_4m        NUMERIC(18,2) NOT NULL,
    PRIMARY KEY (obra_id)
);


-- ---------------------------------------------------------------------------
-- F-150 (N17, R49): el coste pendiente de la obra repartido por CONTRATO de compra
--
-- Una fila por (obra, mes, categoria, contrato) de las obras de la receta en
-- COSTE: el pendiente sin coste proporcional (CP) ni personal, repartido entre
-- los contratos de compra de cada partida por lo que les queda por servir. La
-- fila sin contrato (`contrato_id` NULL) es el resto, que va con H02. La llena
-- `07_devengo_pendiente.sql`. Sin contrato es clave valida: `NULLS NOT DISTINCT`.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.devengo_pendiente_contrato_mes (
    obra_id            INTEGER       NOT NULL,
    empresa_id         INTEGER,
    clave_obra         VARCHAR(40),
    anio_mes           DATE          NOT NULL,
    categoria          VARCHAR(8),
    contrato_id        INTEGER,
    importe_pendiente  NUMERIC(18,2) NOT NULL,
    num_partidas       INTEGER       NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_tes_devengo_pendiente_contrato_mes ON tesoreria.devengo_pendiente_contrato_mes (obra_id, anio_mes, categoria, contrato_id) NULLS NOT DISTINCT;


-- ---------------------------------------------------------------------------
-- F-150 (N18, R56): el REPARTO del pago del personal de cada empresa
--
-- Una fila por empresa del devengo de COSTE: la cuota de la nomina que se paga
-- el mes SIGUIENTE (IRPF + Seguridad Social) y la que se paga en el mes (el
-- neto), de los abonos NORMAL de 12 meses de sus cuentas de nomina. SOLO
-- cocientes, meses y recuentos: las sumas son de cuentas restringidas
-- (`R-PERFILES`) y no salen de la temporal de `07`, que la llena.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tesoreria.reparto_pago_personal (
    empresa_id           INTEGER       PRIMARY KEY,
    mes_desde            DATE,
    mes_hasta            DATE,
    meses_con_nomina     INTEGER       NOT NULL,
    personas_con_partes  INTEGER       NOT NULL,
    cuota_neto           NUMERIC(12,6) NOT NULL,
    cuota_irpf_ss        NUMERIC(12,6) NOT NULL,
    fuente               VARCHAR(24)   NOT NULL,
    motivo               VARCHAR(24),
    fecha_calculo        DATE          NOT NULL
);

-- F-150 (N18, R58): el personal del mes en sus dos tramos (neto en el mes, IRPF +
-- SS el mes siguiente). Solo COSTE.
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS importe_personal_neto NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS importe_personal_irpf_ss NUMERIC(18,2);
-- F-150 (N18, R58): la parte IRPF + SS del personal pendiente de la obra. Solo COSTE.
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS pendiente_personal_irpf_ss NUMERIC(18,2);
-- F-150 (N18, R59): la parte IRPF + SS de los partes del ultimo mes cerrado, que
-- se paga a fin del mes siguiente al cierre (aun no pagada a fecha_corte).
ALTER TABLE tesoreria.saldo_partida_obra ADD COLUMN IF NOT EXISTS personal_irpf_ss_pendiente NUMERIC(18,2);


-- ---------------------------------------------------------------------------
-- F-175 · la retencion por su MECANISMO (R9-R12, D3, D4; referencia 06 §3.1)
--
-- La clase del recargo de Sigrid (`raw.rec.cla`, `raw.dvfrec.reccla`) dice si
-- la retencion genera EFECTO propio (4 y 5, `RET5`: Sigrid lo pone a los
-- `dias_retencion` de la forma de cobro) o se DESCUENTA de la base (1,
-- `RETESP`: sin efecto, se cobra con una factura final por el total retenido).
-- Otra clase, o ninguna: NULL (va con H11, D4). Mismo `CASE` que
-- `mecanismo_retencion` del dominio (un test los compara).
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION tesoreria.fn_mecanismo_retencion(c INT)
RETURNS TEXT
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN c IN (4, 5) THEN 'EFECTO' WHEN c = 1 THEN 'DESCUENTO' END;
$$;

COMMENT ON FUNCTION tesoreria.fn_mecanismo_retencion(INT) IS
'F-175. El mecanismo de una retencion del cliente por la clase de su recargo de Sigrid: EFECTO para 4 y 5 (RET5, sobre base imponible: un efecto de cobro propio por factura) y DESCUENTO para 1 (RETESP, sin IVA: se resta de la base y se cobra con una factura final). Otra clase o NULL: NULL.';

-- El mecanismo del contrato con el cliente (06) y de la partida de venta (07).
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS retencion_mecanismo VARCHAR(10);
ALTER TABLE tesoreria.devengo_pendiente_partida ADD COLUMN IF NOT EXISTS retencion_mecanismo VARCHAR(10);
-- La parte DESCUENTO de la retencion del pendiente del mes. Solo VENTA.
ALTER TABLE tesoreria.devengo_pendiente_obra_mes ADD COLUMN IF NOT EXISTS importe_retencion_descuento NUMERIC(18,2);
-- La retencion DESCUENTO ya facturada (sin efecto) y la parte DESCUENTO de la
-- retencion del hueco. Solo VENTA.
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS retencion_descuento_facturada NUMERIC(18,2);
ALTER TABLE tesoreria.devengo_corte_obra ADD COLUMN IF NOT EXISTS retencion_pendiente_facturar_descuento NUMERIC(18,2);

-- F-099 (R3): del contrato con el cliente, el coeficiente de costes indirectos
-- (`obrctr.coeind`, el unico coeficiente de la ficha que no es OBSOLETO; 0 es
-- NULL) y el CODIGO del recargo de retencion (`retide`: `RET5`, `RETESP`...).
-- Al final y con ALTER, sin mover ninguna columna: `ventas.contratos` no repite
-- lo pactado, lo lee de aqui por la misma clave (R2).
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS coeficiente_costes_indirectos NUMERIC(12,6);
ALTER TABLE tesoreria.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS retencion_codigo VARCHAR(48);
