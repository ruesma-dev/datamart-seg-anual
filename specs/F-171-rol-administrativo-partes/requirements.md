<!-- specs/F-171-rol-administrativo-partes/requirements.md -->
# F-171 · El perfil ADMINISTRATIVO: el restringido más los partes, por permisos de columna

Encargo: decisión del humano del 2026-11-26 («no hay que cambiar la estructura para que haya un rol
nuevo que solo vea partes a mayores del restringido»), a raíz del correo de Juan Romero del
2026-11-25. Mediciones (Azure, solo lectura, 2026-11-26, solo recuentos): `design.md` §2.
Decisiones D1-D10: `design.md` §10, DECIDIDAS por el humano el 2026-11-26 (D2 b, D4 b, D6 b; el
resto, a). R2, R3 y R15 ya van ajustados a lo decidido.

Vocabulario: **restringido** = el perfil de F-141 (grupo `sigrid_dm_perfil_restringido_ro`);
**administrativo** = el grupo `NOLOGIN` `sigrid_dm_perfil_administrativo_ro` (lleva los permisos) y
su login miembro `mcp_sigrid_dm_administrativo`; **lo del restringido** = sus esquemas
(`PG_PERFIL_RESTRINGIDO_SCHEMAS`) menos sus exclusiones; **la lista de columnas** =
`COLUMNAS_ADMINISTRATIVO` (R2); **ajenos** = los esquemas del catálogo que no son lo del restringido
(hoy `contabilidad`, `tesoreria`, `personal`, `raw`, `ventas` y las cinco `*_restringida`).

## Configuración y lista de columnas
R1. El sistema debe ofrecer `PG_PERFIL_ADMINISTRATIVO_GROUP` (defecto
`sigrid_dm_perfil_administrativo_ro`) y `PG_PERFIL_ADMINISTRATIVO_LOGIN` (defecto
`mcp_sigrid_dm_administrativo`), documentadas en `.env.example`, SIN variable de esquemas: los suyos
son siempre los de `PG_PERFIL_RESTRINGIDO_SCHEMAS` y sus exclusiones las del restringido. Grupo
vacío = no se mira el perfil. El job no necesita variables nuevas. (capa: unit)

R2. El sistema debe declarar UNA sola lista de columnas, en código y no en el entorno, con
EXACTAMENTE estas columnas de `personal` (ni más, ni menos, ni otro esquema):
- `partes`: `parte_id`, `codigo_parte`, `fecha`, `anio`, `mes`, `obra_cabecera_id`,
  `centro_coste_cabecera_id`, `estado_id`, `estado`, `activo`, `fecha_baja`, `fecha_modificacion`,
  `num_lineas`, `lineas_en_otra_obra`, `_built_at`;
- `partes_lineas`: `linea_id`, `parte_id`, `codigo_parte`, `recurso_id`, `obra_id`,
  `en_seguimiento`, `partida_id`, `fecha`, `anio`, `mes`, `tipo_hora_id`, `tipo_hora`, `unidad`,
  `cantidad`, `_built_at` (`partida_id` por D6 b; `tipo_hora_id` y `tipo_hora` por D4 b);
- `recursos`: `recurso_id`, `nombre_recurso`, `clase`, `empresa_id`, `es_externo`, `_built_at`;
- `v_pbi_horas_obra_mes`: `obra_id`, `codigo_obra`, `nombre_obra`, `anio`, `mes`,
  `tipo_recurso`, `es_externo`, `recursos`, `horas`. (capa: unit)

R3. Un test debe fallar si la lista de R2 contiene una columna cuyo nombre casa con el patrón
prohibido (`nif`, `dni`, `empleado`, `nombre_pila`, `apellido`, `precio`, `importe`,
`cuenta`, `texto`, `descripcion`, `codigo_recurso`, `clave_recurso`) o si
falta una de las de R2. (capa: unit)

## Guardas de `apply_grants` (antes de abrir conexión)
R4. SI el grupo o el login administrativos coinciden con `PG_READONLY_ROLE`, `PG_RESTRICTED_ROLE`,
`PG_TOTAL_ROLE`, `PG_SET_ROLE`, el grupo o el login del restringido o del postventa, o entre sí,
ENTONCES el paso debe terminar en FAILED sin abrir conexión, nombrando la variable. (capa: unit)

R5. SI la lista de columnas trae una columna prohibida (R3) o un objeto que no es de `personal`,
ENTONCES FAILED sin abrir conexión, nombrando las columnas (guarda en tiempo de ejecución además
del test de R3). (capa: unit)

## El bloque nocturno
R6. CUANDO el grupo existe, el paso debe, DETRÁS del bloque del postventa y en este orden: (1)
concederle lo del restringido con las mismas sentencias que al restringido (privilegio por defecto
en REVOKE); (2) revocarle las vistas que filtran y los objetos vigilados, como al restringido; (3)
vetarle todos los ajenos del catálogo, `personal` incluido; (4) concederle `USAGE` en `personal` y
`GRANT SELECT (<columnas>)` por cada objeto de la lista, solo con las columnas que existen. El veto
va antes que las columnas: un `REVOKE` de tabla se lleva sus permisos de columna. (capa: unit)

R7. SI un objeto o una columna de la lista no existe hoy, ENTONCES no se concede, el paso avisa
(`apply_grants_administrativo_columnas_ausentes`, con la lista) y sigue: leer de menos no expone.
(capa: unit)

R8. Tras las concesiones, el paso debe preguntar al catálogo, para el grupo y para el login, (a)
qué leen de los ajenos MENOS `personal` (USAGE y SELECT, con la consulta de R12) y (b) qué columnas
de `personal` pueden leer (`has_column_privilege`, que incluye el permiso de tabla); SI (a) no está
vacía o (b) trae una columna fuera de la lista, ENTONCES FAILED con la lista
(`personal.recursos.nif (SELECT)`), en el MISMO mensaje que el resto de perfiles. (capa: unit)

R9. SI el login es miembro de algo más que su grupo, o el grupo de algún rol, ENTONCES FAILED
(`pertenencias_administrativo`). (capa: unit)

R10. SI falta USAGE en un esquema suyo o en `personal`, o una columna de la lista existente no es
legible, ENTONCES aviso (`acceso_administrativo`) y SUCCESS. (capa: unit)

R11. SI el grupo no existe, ENTONCES aviso y SUCCESS con todas sus claves en «no aplica»; SI no
existe el login, se comprueba solo el grupo. (capa: unit)

R12. La consulta de lecturas indebidas de TODOS los perfiles debe usar
`has_any_column_privilege` en vez de `has_table_privilege`: un permiso de columna sobre un objeto
vetado cuenta como lectura indebida para el estándar, el total, el restringido, el postventa y el
administrativo (D8). (capa: unit)

R13. Las sentencias y las claves de `metadata` del estándar, el autorizado, el total, el
restringido y el postventa no deben cambiar: los tests de F-135, F-136, F-141, F-146 y F-156 pasan
sin tocarlos (salvo el texto de la consulta de R12). (capa: unit)

R14. El perfil administrativo no debe leer `postventa_restringida` (los partes firmados de F-164
se abren por la familia REPARACION contra ese esquema) ni `compras_restringida` (las alarmas de
partes y recursos): los dos están entre sus ajenos y R8 lo comprueba. (capa: unit)

## Provisión (`infra/sql/02_roles.sql`, la corre el humano)
R15. El fichero debe: parar antes de crear nada si falta el login y `ADMINISTRATIVO_PWD`; crear
grupo y login si faltan, contraseña solo si viene; `CONNECT` al grupo; un punto 5 septies a) como
`sigrid_dm_etl` (R6 entero) y b) como administrador (veto de ajenos con ese concedente y la
pertenencia `WITH INHERIT TRUE, SET FALSE`, después de los vetos); y comprobaciones en el punto 6
(pertenencia, `t` en las columnas de la lista, `f` en `nif`, `dni`, `empleado_id`, `precio`,
`importe`, `codigo_recurso`, `f` en `has_table_privilege` de los cuatro objetos y en
`postventa_restringida`/`compras_restringida`). Un test compara sus listas con R2 y con
`DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS`. (capa: unit)

R16. Ningún SQL de `etl_sigrid/infrastructure/postgres/sql/personal/` debe declarar una función
`SECURITY DEFINER`: con `USAGE` en `personal`, el administrativo podría ejecutarla. (capa: unit)

## Comportamiento real de PostgreSQL (sandbox)
R17. DONDE haya `F171_SANDBOX_DSN` (base nueva y desechable; sin ella, `skip`), aplicadas las
sentencias de R6 a unas tablas con las columnas reales: el login debe leer las columnas de la lista;
`SELECT *`, `nif` e `importe` deben dar `permission denied`; reaplicar el bloque dos veces debe dejar
lo mismo; y un `GRANT SELECT (importe)` hecho por otro concedente debe aparecer en la verificación
de R8. (capa: integración)

## Diccionario y documentación
R18. Las fichas de `personal.partes`, `partes_lineas`, `recursos` y `v_pbi_horas_obra_mes` deben
decir, tras el aviso del restringido, que el perfil administrativo lee SOLO sus columnas de R2 (con
la lista) y que `SELECT *` o cualquier otra columna da «permission denied», que no se rodea. La de
`cantidad` debe decir que en `MES` es la FRACCIÓN DEL MES dedicada a la obra (el porcentaje de
dedicación) y en `HORA`, horas. (capa: unit)

R19. `R-PERFILES` debe nombrar el quinto perfil y su orden (ESTANDAR ⊃ ADMINISTRATIVO ⊃
RESTRINGIDO; ADMINISTRATIVO y POSTVENTA no comparables), con `resumen` de 40-250 caracteres; la
`version` de `00_global.yaml` sube en uno; el presupuesto de F-147 se respeta. (capa: unit)

R20. `docs/ARCHITECTURE.md` (roles y bloque de `apply_grants`), `docs/runbook_postgres_azure.md`
(§16, alta y vuelta atrás) y `azure-apps/datamart_seg_anual.md` (contrato A1-A8 de `design.md` §8,
commit propio, sin push) deben describir el perfil. (capa: unit)

## Verificación de punta a punta (MANUAL, humano)
R21. CUANDO F-171 esté desplegada y provisionada, con el login administrativo: debe ver quién fue a
qué obra, qué días y con qué dedicación, y recibir «permission denied» en NIF, DNI, `importe`,
`precio`, `SELECT *` de los cuatro objetos, `postventa_restringida` y `compras_restringida`; la
huella de `has_*_privilege` del estándar, el total, el restringido y el postventa debe ser la misma
antes y después; y la nocturna siguiente, `ok` (MANUAL: `tasks.md` T12). (capa: integración)
