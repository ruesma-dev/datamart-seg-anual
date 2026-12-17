-- etl_sigrid/infrastructure/postgres/sql/tesoreria/03b_efecto_procesos_completo.sql
-- ============================================================================
-- F-176 · tesoreria_restringida.efecto_procesos: EL HISTORIAL COMPLETO DE LOS
-- EFECTOS DE PAGO Y DE COBRO (R1, R4, R9-R15)
--
-- QUIEN HIZO QUE PASO DE CADA EFECTO, DESDE QUE ESTADO, A CUAL Y CUANDO. La
-- fuente es `raw.rac`, el registro de PROCESOS de Sigrid (la ventana
-- «Procesos» del documento), el mismo de `compras.documento_procesos` (F-085):
-- el efecto ES un documento de `raw.con` (tipo 25 pago, 24 cobro) y
-- `rac.conide` = `efecto_id`. Una fila por paso de `raw.rac` cuyo documento es
-- un efecto de `tesoreria_restringida.efectos` (JOIN, no LEFT JOIN: un paso sin
-- efecto en la cartera NO entra, falla cerrado, D6; el 2026-12-16, 0).
--
-- ES LA COMPLETA (D4): los pasos de TODOS los efectos, tambien los de nomina,
-- embargo y cuota, con la marca `restringido` LEIDA del efecto (R1). El
-- criterio de personal NO se escribe aqui (R3): vive en `domain/tesoreria.py`,
-- en `01` y en la guarda de `02`. El reparto entre los dos esquemas es el de
-- `etl_sigrid/domain/efecto_procesos.py::esquemas_del_paso`; la general la
-- construye `03c` desde esta tabla, con su guarda.
--
-- LOS LITERALES SON LOS DE F-085, copiados de `compras/12_documento_procesos.sql`
-- (no factorizados: `compras` se construye DESPUES de `tesoreria`): la hora
-- HHMMSS valida (`hora_sigrid`), el login casado en `UPPER(BTRIM(...))` por los
-- dos lados (`normalizar_login`) y el orden de la cadena (`encadenar`), todos
-- de `etl_sigrid/domain/documento_procesos.py`. `tests/test_f176_sql.py`
-- compara este texto con el de `12`: si uno cambia y el otro no, falla.
--
-- EL ESTADO se traduce con `raw.conest` por la PAREJA (tipo del efecto,
-- estado), como `01`, y nunca solo por el estado: el 2 es «Aprobado» en un pago
-- y no existe en un cobro (R11). La pareja es unica (T1h, 2026-12-16): el LEFT
-- JOIN no multiplica, y si un dia lo hiciera la clave `paso_id` tumbaria el
-- INSERT en vez de publicar pasos repetidos.
--
-- DATOS PERSONALES: el login (`usuario`) y el NOMBRE de quien lanzo el paso
-- (`nombre_usuario`, `usu.res`), el criterio D4 de F-085 (D2). El DNI y el
-- empleado NO: van solo en `personal.usuarios_sigrid`.
--
-- Lee: raw.rac, raw.con, raw.conest, raw.usu y tesoreria_restringida.efectos
--      (de `01`). Escribe en: tesoreria_restringida.efecto_procesos.
-- `TRUNCATE` + `INSERT`, sin `DROP` (R16, el patron de la cartera).
-- ============================================================================

TRUNCATE tesoreria_restringida.efecto_procesos;

INSERT INTO tesoreria_restringida.efecto_procesos (
    paso_id, efecto_id, sentido, codigo_efecto, proceso_id, proceso,
    estado_origen_id, estado_origen_codigo, estado_origen,
    estado_destino_id, estado_destino_codigo, estado_destino,
    usuario, nombre_usuario, fecha, hora, momento, asiento_id,
    orden, es_ultimo, encaja_con_anterior, dias_desde_anterior, restringido
)
WITH usuarios AS (
    -- Un nombre por login NORMALIZADO (R14, `normalizar_login`): agrupado, asi
    -- que el JOIN no multiplica aunque Sigrid repitiera un login. Igual que `12`.
    SELECT UPPER(BTRIM(u.cod)) AS login_norm,
           MIN(u.res)          AS nombre
    FROM   raw.usu u
    WHERE  BTRIM(u.cod) <> ''
    GROUP  BY UPPER(BTRIM(u.cod))
),
pasos AS (
    SELECT
        r.ide                                   AS paso_id,
        r.conide                                AS efecto_id,
        e.sentido                               AS sentido,          -- R10
        e.codigo_efecto                         AS codigo_efecto,    -- R10
        c.tip                                   AS tip_efecto,       -- R11
        e.restringido                           AS restringido,      -- R1, D4
        -- R12: 0 = proceso fuera del catalogo `conpro`; el nombre viene igual.
        NULLIF(r.conproide, 0)                  AS proceso_id,
        BTRIM(r.res)                            AS proceso,
        r.est1                                  AS estado_origen_id,
        r.est2                                  AS estado_destino_id,
        r.usu                                   AS usuario,
        NULLIF(BTRIM(us.nombre), '')            AS nombre_usuario,
        tesoreria.fn_fecha(r.fec)               AS fecha,
        -- R13, `hora_sigrid`: HHMMSS entre 1 y 235959 con minutos y segundos
        -- por debajo de 60; si no, NULL (0 = sin hora).
        CASE WHEN r.hor BETWEEN 1 AND 235959
                  AND (r.hor / 100) % 100 < 60
                  AND r.hor % 100 < 60
             THEN make_time((r.hor / 10000)::INT, ((r.hor / 100) % 100)::INT,
                            (r.hor % 100)::DOUBLE PRECISION)
        END                                     AS hora,
        -- R15 (D7): el asiento contable del paso, unible a `contabilidad.mayor`.
        NULLIF(r.asiide, 0)                     AS asiento_id
    FROM      raw.rac r
    JOIN      tesoreria_restringida.efectos e ON e.efecto_id = r.conide   -- R1, R4
    JOIN      raw.con c ON c.ide = r.conide                               -- el tipo
    LEFT JOIN usuarios us ON us.login_norm = UPPER(BTRIM(r.usu))          -- R14
),
ordenados AS (
    SELECT
        p.*,
        p.fecha + p.hora                        AS momento,
        ROW_NUMBER() OVER w                     AS orden,
        COUNT(*) OVER (PARTITION BY p.efecto_id) AS n_pasos,
        LAG(p.estado_destino_id) OVER w         AS destino_anterior,
        LAG(p.fecha + p.hora) OVER w            AS momento_anterior
    FROM pasos p
    -- R13, `encadenar`: el orden de la cadena y su desempate, por efecto.
    WINDOW w AS (PARTITION BY p.efecto_id
                 ORDER BY p.fecha NULLS LAST, p.hora NULLS LAST, p.paso_id)
)
SELECT
    o.paso_id,
    o.efecto_id,
    o.sentido,
    o.codigo_efecto,
    o.proceso_id,
    o.proceso,
    o.estado_origen_id,
    eo.cod::TEXT                                AS estado_origen_codigo,
    eo.res::TEXT                                AS estado_origen,
    o.estado_destino_id,
    ed.cod::TEXT                                AS estado_destino_codigo,
    ed.res::TEXT                                AS estado_destino,
    o.usuario,
    o.nombre_usuario,
    o.fecha,
    o.hora,
    o.momento,
    o.asiento_id,
    o.orden::INT                                AS orden,
    (o.orden = o.n_pasos)                       AS es_ultimo,
    -- NULL en el primero; falso = cambio de estado fuera de un proceso.
    CASE WHEN o.orden = 1 THEN NULL
         ELSE o.estado_origen_id IS NOT DISTINCT FROM o.destino_anterior
    END                                         AS encaja_con_anterior,
    -- Dias con dos decimales; NULL en el primero o si falta un momento.
    ROUND(EXTRACT(EPOCH FROM (o.momento - o.momento_anterior))::NUMERIC / 86400, 2)
                                                AS dias_desde_anterior,
    o.restringido
FROM ordenados o
-- R11: por la PAREJA (tipo del efecto, estado); fuera de catalogo, NULL.
LEFT JOIN raw.conest eo ON eo.tip = o.tip_efecto AND eo.est = o.estado_origen_id
LEFT JOIN raw.conest ed ON ed.tip = o.tip_efecto AND ed.est = o.estado_destino_id;

COMMENT ON TABLE tesoreria_restringida.efecto_procesos IS
'F-176. Historial COMPLETO de procesos de los efectos de pago y de cobro: una fila por paso de raw.rac de un efecto de tesoreria_restringida.efectos, con el proceso, el estado de origen y de destino (traducidos por la pareja tipo-estado), el login y el nombre de quien lo lanzo, la fecha y la hora (local de Madrid) y el asiento. Incluye los pasos de nomina, embargo y cuota: restringido es la marca del efecto. La general es tesoreria.efecto_procesos; no se suman ni se unen. Historia NETA: Deshacer proceso borra el paso.';
