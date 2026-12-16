-- etl_sigrid/infrastructure/postgres/sql/personal/07_obra_personas.sql
-- ============================================================================
-- F-166 · `personal.obra_personas`: QUIÉN ES QUIÉN EN CADA OBRA, con su nombre.
--
-- Una fila por FICHA de obra (`raw.obr`) y CARGO con persona: sin filas para el
-- cargo vacío. Seis cargos, los de `etl_sigrid/domain/ficha_obra.py`:
--   - cuatro de +DATOS (`raw.conext`, campos extendidos del tipo 42, obra,
--     definidos en `defext` de Sigrid): '25' DELEGADO, '20' JEFE_GRUPO,
--     '5' JEFE_ADMINISTRACION y '10' ADMINISTRATIVO_OBRA (`valn` es el `con.ide`
--     del empleado);
--   - dos de la propia ficha: `obr.ageide` AGENTE_COMERCIAL (`con` tipo 7) y
--     `obr.empide` TECNICO_RESPONSABLE (`con` tipo 43).
-- Medido el 2026-12-10: 42 delegados, 43 jefes de grupo, 44 jefes de
-- administración, 461 administrativos, 486 agentes y 497 técnicos.
--
-- SOLO OBRAS (R18): los códigos '5' y '10' existen también en los recursos
-- (tipo 33: «Recurso Asociado», «Franquicia Horas»). Por eso los campos
-- extendidos se leen con `JOIN raw.obr`: un `conext` cuyo `conide` no es una
-- obra no es un cargo.
--
-- DATOS PERSONALES: el NOMBRE de la persona (`con.res`), autorizado como el
-- resto del esquema `personal` (2026-09-18) y por la decisión D2 de F-166
-- (2026-12-14). Lo leen el perfil estándar, el total y Power BI; no el
-- restringido, el de postventa ni el administrativo (permisos por esquema y
-- `COLUMNAS_ADMINISTRATIVO`, sin cambios). En `maestro.obras` va solo el `ide`.
--
-- LO QUE NUNCA SE LEE (R19): el CÓDIGO de la persona (`con.cod`), que en 109 de
-- 119 personas es su número de afiliación a la Seguridad Social, `raw.emp` ni
-- ningún documento. De la persona se lee `res` y nada más; los únicos `cod` de
-- este fichero son el de la obra y el del campo extendido.
--
-- GRANO: hoy `conext` es único por (`conide`, `cod`) en las obras (0 repetidos).
-- Si un día no lo es, saldrán dos filas del mismo cargo: es lo que el dato dice
-- (dos personas), no se recorta. `persona_id` es `con.ide`, único en todo
-- Sigrid, sea empleado o agente; `cargo` dice cuál es.
--
-- `clave_obra` como `maestro.obras.clave_obra`: empresa-código de la ficha.
-- Lee solo `raw` (obr, conext, con), así que su sitio en `build_personal` es
-- indiferente: va al final para no mover los demás.
--
-- Consumo típico:
--   SELECT cargo, nombre_persona FROM personal.obra_personas WHERE clave_obra = '1-0723';
--   SELECT nombre_persona, COUNT(*) FROM personal.obra_personas
--   WHERE cargo = 'DELEGADO' GROUP BY nombre_persona;
-- ============================================================================

CREATE OR REPLACE VIEW personal.obra_personas AS
WITH cargos AS (
    SELECT x.conide AS obra_id,
           CASE BTRIM(x.cod)
               WHEN '25' THEN 'DELEGADO'
               WHEN '20' THEN 'JEFE_GRUPO'
               WHEN '5'  THEN 'JEFE_ADMINISTRACION'
               WHEN '10' THEN 'ADMINISTRATIVO_OBRA'
           END AS cargo,
           x.valn AS persona_id
    FROM   raw.conext x
    JOIN   raw.obr o ON o.ide = x.conide                -- solo obras (R18)
    WHERE  BTRIM(x.cod) IN ('25', '20', '5', '10')
      AND  COALESCE(x.valn, 0) <> 0
    UNION ALL
    SELECT o.ide, 'AGENTE_COMERCIAL', o.ageide
    FROM   raw.obr o
    WHERE  COALESCE(o.ageide, 0) <> 0
    UNION ALL
    SELECT o.ide, 'TECNICO_RESPONSABLE', o.empide
    FROM   raw.obr o
    WHERE  COALESCE(o.empide, 0) <> 0
)
SELECT
    c.obra_id,
    co.emp                           AS empresa_id,
    co.emp::text || '-' || co.cod    AS clave_obra,
    c.cargo,
    c.persona_id,
    pe.res                           AS nombre_persona   -- SOLO el nombre (R19)
FROM      cargos c
JOIN      raw.con co ON co.ide = c.obra_id              -- la obra
LEFT JOIN raw.con pe ON pe.ide = c.persona_id;          -- la persona: solo `res`

COMMENT ON VIEW personal.obra_personas IS
'Quien es quien en cada obra (F-166): una fila por ficha de obra y cargo con persona, sin filas para el cargo vacio. Seis cargos: DELEGADO, JEFE_GRUPO, JEFE_ADMINISTRACION y ADMINISTRATIVO_OBRA (campos extendidos +DATOS de la obra) y AGENTE_COMERCIAL y TECNICO_RESPONSABLE (de la ficha). DATOS PERSONALES: el nombre de la persona (nombre_persona); nunca su codigo, que es su numero de afiliacion a la Seguridad Social. persona_id es el ide del concepto de la persona y casa con los *_id de maestro.obras. Medido el 2026-12-10: 42 delegados, 43 jefes de grupo, 44 jefes de administracion, 461 administrativos, 486 agentes comerciales y 497 tecnicos.';
