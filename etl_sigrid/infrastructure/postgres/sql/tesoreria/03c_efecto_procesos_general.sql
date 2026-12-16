-- etl_sigrid/infrastructure/postgres/sql/tesoreria/03c_efecto_procesos_general.sql
-- ============================================================================
-- F-176 · tesoreria.efecto_procesos: EL HISTORIAL GENERAL DE LOS EFECTOS
-- (R2, R6, R7)
--
-- Las filas de `tesoreria_restringida.efecto_procesos` (`03b`) cuyo efecto
-- esta en la cartera GENERAL, `tesoreria.efectos`, con sus mismas columnas en
-- el mismo orden salvo `restringido`. Es la que leen el MCP (perfil estandar)
-- y Power BI: sin los pasos de nomina, embargo ni cuota. El reparto es el de
-- `etl_sigrid/domain/efecto_procesos.py::esquemas_del_paso`.
--
-- LA PERTENENCIA SE HEREDA DE `tesoreria.efectos` (JOIN, D5), no de la marca
-- ni de un criterio propio: la general de pasos es, por construccion, la de
-- efectos, y esa ya paso en `02` la guarda que RECALCULA el criterio de
-- personal desde `raw`. El criterio se escribe una sola vez (R3).
--
-- LA GUARDA (R6, R7). Al final, en la misma transaccion, tres cuentas:
--   (a) pasos de la general cuyo efecto esta MARCADO restringido en la
--       cartera completa (lee la marca);
--   (b) pasos de la general cuyo efecto no esta en `tesoreria.efectos` (lee la
--       tabla: si alguien quitara o cambiara el JOIN, lo caza);
--   (c) general + pasos restringidos = completa.
-- Si (a) o (b) no es 0 o (c) no cuadra, RAISE: el fichero entero se deshace y
-- queda la tabla de la noche anterior, que ya estaba filtrada; `build_tesoreria`
-- sale FAILED con el nombre del sub-paso.
--
-- RIESGO ACEPTADO (el de F-037): si este fichero falla, queda la general de
-- pasos de ayer, validada contra la cartera de ayer. Es la misma ventana que
-- tiene `tesoreria.efectos` cuando `02` falla, y el paso sale FAILED.
--
-- Lee de: tesoreria_restringida.efecto_procesos, tesoreria.efectos y, en la
--         guarda, tesoreria_restringida.efectos. Escribe en:
--         tesoreria.efecto_procesos. `TRUNCATE` + `INSERT`, sin `DROP` (R16).
-- ============================================================================

TRUNCATE tesoreria.efecto_procesos;

INSERT INTO tesoreria.efecto_procesos (
    paso_id, efecto_id, sentido, codigo_efecto, proceso_id, proceso,
    estado_origen_id, estado_origen_codigo, estado_origen,
    estado_destino_id, estado_destino_codigo, estado_destino,
    usuario, nombre_usuario, fecha, hora, momento, asiento_id,
    orden, es_ultimo, encaja_con_anterior, dias_desde_anterior
)
SELECT
    p.paso_id,
    p.efecto_id,
    p.sentido,
    p.codigo_efecto,
    p.proceso_id,
    p.proceso,
    p.estado_origen_id,
    p.estado_origen_codigo,
    p.estado_origen,
    p.estado_destino_id,
    p.estado_destino_codigo,
    p.estado_destino,
    p.usuario,
    p.nombre_usuario,
    p.fecha,
    p.hora,
    p.momento,
    p.asiento_id,
    p.orden,
    p.es_ultimo,
    p.encaja_con_anterior,
    p.dias_desde_anterior
FROM tesoreria_restringida.efecto_procesos p
JOIN tesoreria.efectos g ON g.efecto_id = p.efecto_id;   -- la general YA guardada en 02

COMMENT ON TABLE tesoreria.efecto_procesos IS
'F-176. Historial GENERAL de procesos de los efectos de pago y de cobro: una fila por paso de raw.rac de un efecto de tesoreria.efectos, con el proceso, el estado de origen y de destino, el login y el nombre de quien lo lanzo, la fecha y la hora (local de Madrid) y el asiento. SIN los pasos de nomina, embargo ni cuota, que solo estan en tesoreria_restringida.efecto_procesos (no se suman ni se unen). El estado actual es el destino del paso con es_ultimo. Historia NETA: Deshacer proceso borra el paso.';

-- R6, R7: ningun paso de personal en la general, y general + restringidos = completa
DO $$
DECLARE
    v_personal      BIGINT;
    v_huerfanos     BIGINT;
    v_general       BIGINT;
    v_completo      BIGINT;
    v_restringidos  BIGINT;
BEGIN
    -- (a) la MARCA del efecto en la cartera completa
    SELECT count(*) INTO v_personal
    FROM tesoreria.efecto_procesos g
    JOIN tesoreria_restringida.efectos r ON r.efecto_id = g.efecto_id
    WHERE r.restringido;

    -- (b) la TABLA general de efectos
    SELECT count(*) INTO v_huerfanos
    FROM tesoreria.efecto_procesos g
    WHERE NOT EXISTS (SELECT 1 FROM tesoreria.efectos e WHERE e.efecto_id = g.efecto_id);

    -- (c) el cuadre
    SELECT count(*) INTO v_general FROM tesoreria.efecto_procesos;
    SELECT count(*), count(*) FILTER (WHERE restringido)
    INTO v_completo, v_restringidos
    FROM tesoreria_restringida.efecto_procesos;

    IF v_personal <> 0 OR v_huerfanos <> 0
       OR v_general + v_restringidos <> v_completo THEN
        RAISE EXCEPTION 'efecto_procesos_general: % pasos de efectos de personal, % pasos sin efecto en la cartera general, % visibles + % restringidos frente a % de la completa; no se publica', v_personal, v_huerfanos, v_general, v_restringidos, v_completo;
    END IF;
END $$;
