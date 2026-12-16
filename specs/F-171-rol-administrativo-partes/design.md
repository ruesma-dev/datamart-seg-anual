<!-- specs/F-171-rol-administrativo-partes/design.md -->
# F-171 · Diseño · El perfil ADMINISTRATIVO por permisos de columna

**Rigor: `critico`** (el de `harness/features.json`). Disparadores de `CHECKPOINTS.md` §«Niveles de
rigor»: **3, seguridad** (autorización sobre `personal`, el único esquema con datos personales: NIF,
DNI y coste por trabajador); **4, contrato público** (el login y lo que lee los consume la F-037 de
`mcp-bbdd`); **2, escritura en lo compartido** (los roles de PostgreSQL son del SERVIDOR
`psql-albaranes-rs9k2`, no de la base: `02_roles.sql` los crea allí).

## 1. Encaje y límite

Ni esquema, ni tabla, ni vista nuevos (orden del humano): un grupo `NOLOGIN`, un login y permisos.
Todo cabe en el paso `apply_grants` y en `infra/sql/02_roles.sql`, como F-141 y F-156. No se
extrae nada a otro servicio. Elegir el login según quién pregunta es de `mcp-bbdd` (F-037, §8).

**Por qué permisos de columna y no una vista**: lo pide el humano y además basta. Lo que NO puede
hacer una concesión de columna es filtrar FILAS: todas las líneas de parte son visibles, también las
de ausencia (§2, D4). Filtrar filas exigiría vista o RLS, es decir, estructura (descartado, §9).

## 2. Mediciones (Azure, solo lectura, 2026-11-26; solo recuentos, sin nombres ni NIF)

- **Columnas reales** (`pg_attribute`): `partes` 16, `partes_lineas` 19, `recursos` 22,
  `v_pbi_horas_obra_mes` 10 (vista; lee `partes_lineas`, `recursos` y `raw.con`). Las de R2 existen.
- **La dedicación es `cantidad` en `MES`.** Líneas de personas: 28.264 en MES (476 personas), 246.472
  en HORA (447), 9.935 en DIA (508), 3 en UD. De 14.697 pares (persona, mes) con líneas MES, **13.392
  (91,1 %) suman exactamente 1,00**, 1.079 menos y 226 más; 4.736 se reparten entre varias obras y
  4.210 de ellos suman 1,00. Valores más frecuentes: 1,00 (11.820), 0,05, 0,10, 0,50, 0,20, 0,25. Es
  la fracción del mes dedicada a la obra: lo escriben Administración y la app `dedicacion`
  («porcentaje de dedicación mensual de cada trabajador a cada obra», `azure-apps/dedicacion.md`,
  líneas `M*`). En HORA, horas: mediana 9,00 h por persona y día. → D3.
- **`tipo_hora` delata salud y nómina.** Las ocho horas de unidad DIA son ausencias: Vacaciones
  3.590, Fin de incidencia 5.069, Falta justificada 618, **Enfermedad/Acc. no laboral 419,
  Accidente/Enf. profesional 131, Maternidad/Paternidad 34**, Falta injustificada 73, Huelga 1
  (8.275 con cantidad 0). Y 124.324 líneas son `HORA EXTRA *`. → D4.
- **Códigos que parecen documentos**: 477 personas llevan 7-8 cifras seguidas en `codigo_recurso`
  (271 con forma de NIF: 8 cifras y letra); `clave_recurso` lo repite. `nombre_recurso`: 0 personas
  con cifras así, informado en las 1.363 y en todos los recursos con líneas (855 personas).
  `nombre_pila` solo en 793 (viene de la ficha de empleado). → D2.
- **Textos libres**: `texto_linea` en 13.818 líneas (828 casan «baja», 40 «medic», 20 «enferm», 18
  «hospital», 7 «nomin»; 4 con forma de DNI); `partes.descripcion` en 6.996 (104 «hospital», 60
  «enferm»). → D5.
- **Inferencia del coste**: de 29.409 grupos (obra, partida, mes) con coste de personas, **24.076
  tienen una sola persona** (70,4 % del importe); por (obra, mes), 1.701 de 6.928. El restringido ya
  ve coste por partida y mes en `mart`/`stg`: con `partida_id` y el nombre, el coste de esa persona
  saldría por diferencia. → D6.
- **Lo que sigue fuera**: `postventa.documento_adjuntos` tiene 7.980 filas REPARACION (partes
  firmados, F-164), que se abren contra `postventa_restringida`; `compras_restringida` guarda 24
  alarmas PARTE_TRABAJO y 3 RECURSO, que `compras.documento_alarmas` no lleva (0). Ninguna vista de
  lo del restringido lee `personal` hoy (clausura de `pg_rewrite`: 0 pares).
- **Esquemas del catálogo**: 20. Roles del datamart: 9; los dos nuevos no existen.

## 3. Ficheros

**Crear**
- `tests/test_f171_perfil_administrativo.py`: R1-R14 con dobles del cliente, sin BBDD.
- `tests/test_f171_roles_sql.py`: R15-R16 (texto de `02_roles.sql` y de `sql/personal/`).
- `tests/test_f171_sandbox.py`: R17, patrón de `tests/test_f164_sandbox.py` (`F171_SANDBOX_DSN`).
- `tests/test_f171_diccionario.py`: R18-R20 (localizador de `azure-apps` como en F-164).

**Modificar**
- `config/settings.py`: `DEFAULT_PERFIL_ADMINISTRATIVO_GROUP/LOGIN` con su comentario (decisión
  del humano, por qué columnas, por qué sin lista de esquemas) y los dos `Field`. `.env.example`.
- `etl_sigrid/infrastructure/postgres/grants.py`: §4.
- `etl_sigrid/infrastructure/postgres/postgres_client.py`: §5 y los métodos de §4.
- `etl_sigrid/application/steps/apply_grants_step.py`: §4, docstring con el párrafo de F-171.
- `infra/sql/02_roles.sql`: §6. `config/diccionario/personal.yaml`, `00_global.yaml`: §7.
- `docs/ARCHITECTURE.md` («El datamart en Azure»: el recuento de roles, hoy desfasado en «Siete», pasa a once; viñeta nueva «El perfil
  administrativo en `apply_grants`, desde F-171»), `docs/runbook_postgres_azure.md` (§16 nueva),
  `CLAUDE.md` (una frase en el párrafo de `personal`).
- `../azure-apps/datamart_seg_anual.md`: fila del perfil y sección con §8 (commit aparte, sin push).

**NO se tocan**
- Todo `sql/personal/*.sql` (ni columnas ni objetos: es «sin estructura»), `build_personal`.
- `build_veto_statements`, `build_perfil_restringido_statements`, `build_readonly_grant_statements`:
  se reutilizan tal cual. Las listas del restringido y del postventa y sus guardas.
- `mcp-bbdd` entero (F-037 es de allí) y `objetos_pendientes.yaml` (no hay objetos nuevos).

## 4. Clases y funciones

**`grants.py`** (infraestructura, funciones puras como las de F-141):
- `ESQUEMA_COLUMNAS_ADMINISTRATIVO = "personal"`.
- `COLUMNAS_ADMINISTRATIVO: tuple[tuple[str, tuple[str, ...]], ...]`: los cuatro objetos de R2, en
  ese orden. Tupla y no `dict`: va dentro de un `dataclass(frozen=True)`.
- `PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO`: la expresión de R3, sin distinguir mayúsculas.
- `columnas_administrativo_en_conflicto(columnas) -> list[str]`: `esquema.objeto.columna` que casan
  con el patrón o cuyo objeto no es de `personal`, en orden y sin repetir (R5).
- `build_columnas_administrativo_statements(grupo, columnas) -> list[str]`: `GRANT USAGE ON SCHEMA
  personal` y un `GRANT SELECT (c1, …) ON personal.obj` por objeto, con `sql.Identifier` para cada
  columna; objeto sin columnas, sin sentencia. Pura: las ausencias las filtra el cliente.

**`postgres_client.py`**:
- `columnas_existentes(esquema, objetos) -> dict[str, list[str]]` (solo catálogo).
- `apply_columnas_administrativo(grupo, columnas) -> tuple[list[str], list[str]]`: filtra por
  `columnas_existentes`, ejecuta y devuelve (sentencias, ausentes `personal.obj.col` u objeto).
- `columnas_legibles(rol, esquema) -> list[str]`: R8 (b), con `SQL_COLUMNAS_LEGIBLES` (§5).

**`apply_grants_step.py`**:
- `CLAVES_ADMINISTRATIVO` = las de `CLAVES_RESTRINGIDO` con sufijo `_administrativo`, más
  `columnas_administrativo` (las ausentes o «ok»). `ROTULOS_ADMINISTRATIVO = _Rotulos(
  "administrativo", "PG_PERFIL_ADMINISTRATIVO", "F-171", "5 septies", CLAVES_ADMINISTRATIVO)`.
- `_PerfilRestringido` gana el campo `columnas: tuple[...] = ()` (vacío en el restringido y el
  postventa: su `aplicar` no cambia, R13) y `administrativo_desde(pg_settings)`: esquemas y
  exclusiones del restringido, `columnas = COLUMNAS_ADMINISTRATIVO`.
- `guarda()`: con `ROTULOS_ADMINISTRATIVO`, R4 contra los seis roles anteriores y R5; luego
  `_guarda_comun()` (R6-R8 de F-141 valen igual: son los esquemas del restringido).
- `aplicar()`, solo si `columnas`: tras `apply_veto` (que veta `personal`, ajeno),
  `apply_columnas_administrativo`; las ausentes, aviso (R7). Verificación: `lecturas_indebidas(
  quien, [ajenos sin personal], revocar)` más `columnas_legibles(quien, "personal")` fuera de la
  lista, como `"<col> (SELECT)"` en el mismo `indebidas[quien]` (R8). `esquemas_sin_usage` con
  `personal` añadido y columnas de la lista no legibles → `acceso_administrativo` (R10).
- `run()`: tercer bloque DETRÁS del postventa (guarda antes de conectar, `aplicar` tras el
  postventa, `metadata` y `motivos` al final del mismo mensaje).

## 5. SQL de catálogo (constantes de `postgres_client.py`)

- `SQL_LECTURAS_TABLAS`: `has_table_privilege(%s, c.oid, 'SELECT')` →
  `has_any_column_privilege(%s, c.oid, 'SELECT')` (R12, D8). Cierto si hay permiso de tabla o de
  alguna columna: más estricto para todos y sin falsos positivos, porque a ningún rol se le da hoy
  un permiso de columna en un esquema que tenga vetado.
- `SQL_COLUMNAS_LEGIBLES`: `pg_attribute` ⋈ `pg_class` ⋈ `pg_namespace` con `nspname = %s`, `relkind
  IN ('r','v','m','p','f')`, `attnum > 0`, `NOT attisdropped` y `has_column_privilege(%s, c.oid,
  a.attnum, 'SELECT')`; devuelve `esquema.objeto.columna` ordenado. Resuelve herencia y PUBLIC.
- `SQL_COLUMNAS_EXISTENTES`: lo mismo sin el privilegio, filtrado a los objetos pedidos.

## 6. `infra/sql/02_roles.sql`

`\getenv administrativo_pwd ADMINISTRATIVO_PWD`; en la guarda 0, `falta_administrativo` (F-171,
runbook §16); en el 1, `CREATE ROLE mcp_sigrid_dm_administrativo LOGIN` y
`sigrid_dm_perfil_administrativo_ro NOLOGIN` si faltan, contraseña solo si viene, `ALTER ROLE ...
NOCREATEDB NOCREATEROLE`; en el 3, `GRANT CONNECT` al grupo. **5 septies a)** (dentro del `SET ROLE
sigrid_dm_etl` del 5 ter, detrás del 5 sexies a): copia del 5 quinquies a) con el grupo nuevo y,
DESPUÉS del bucle de ajenos, `GRANT USAGE ON SCHEMA personal` y un `GRANT SELECT (...)` por objeto
si `to_regclass` lo encuentra. **5 septies b)** (como administrador, detrás del 5 sexies b): el veto
de ajenos con ese concedente (no toca los permisos de columna, que concedió `sigrid_dm_etl`) y
`GRANT sigrid_dm_perfil_administrativo_ro TO mcp_sigrid_dm_administrativo WITH INHERIT TRUE, SET
FALSE`. **Punto 6**: 11 roles; pertenencia (una fila, `hereda = t`, `set_role = f`);
`has_column_privilege` `t` en una columna por objeto y `f` en las de R15; `has_table_privilege` `f`
en los cuatro objetos; `has_schema_privilege` `f` en `postventa_restringida`, `compras_restringida`,
`tesoreria`, `contabilidad`, `raw`, `ventas`; cero filas en `information_schema.table_privileges`
del login.

## 7. Diccionario

- `personal.yaml`, fichas de R18: tras el aviso del restringido, un párrafo «**El perfil
  administrativo (F-171) lee SOLO estas columnas**: …; nómbralas: `SELECT *` o cualquier otra
  columna dan «permission denied», y eso no se rodea». En `partes_lineas.cantidad`, la dedicación
  (§2, sin cifras que envejezcan en el significado: las cifras, a la descripción de la ficha).
- `00_global.yaml`: `R-PERFILES` (`regla`: cinco perfiles y el orden de R19; `resumen` ≤ 250 con
  «administrativo: solo las columnas que nombra la ficha en `personal`»); `ambito` sin cambios
  (`personal` ya está); `version` +1 con su comentario (la siguiente libre al implementar: hoy v83,
  y otra spec en paralelo puede tomar la v84). Presupuesto de F-147: si se pasa, se acorta.

## 8. Contrato con la F-037 de `mcp-bbdd` (va a `azure-apps`, A1-A8)

- **A1. Login y secreto.** `mcp_sigrid_dm_administrativo`, mismo host, base, puerto y `sslmode`
  que el restringido; contraseña SOLO en `kv-mcp-bbdd-dev/pg-password-administrativo`, por
  referencia al vault. Grupo `sigrid_dm_perfil_administrativo_ro` (el MCP no lo nombra).
- **A2. Qué lee.** Lo del restringido y, de `personal`, solo las columnas de R2. Todo lo demás,
  `permission denied`, incluido `SELECT *` de esos cuatro objetos. Sin `SET ROLE`.
- **A3. Catálogo con su login (cambio de código allí).** `has_table_privilege` es falso con permisos
  de columna: el filtro de legibles tiene que usar `has_any_column_privilege(c.oid, 'SELECT')`, y
  `describir_tabla`/`buscar_valor` listar o buscar solo columnas con `has_column_privilege(attrelid,
  attnum, 'SELECT')`. Para los otros perfiles el resultado no cambia (no tienen permisos de columna).
- **A4. Lista blanca.** Sin esquemas nuevos: `personal` ya es del estándar. F-037 lo confirma.
- **A5. Adjuntos.** No lee `postventa_restringida`: los partes firmados (REPARACION) le dan
  `PERMISO_DENEGADO`, como al restringido; tampoco `compras_restringida`.
- **A6. Nunca hacia arriba.** Pool caído o sin configurar: jamás se sirve con el estándar ni el
  total. Orden parcial: TOTAL ⊃ ESTANDAR ⊃ ADMINISTRATIVO ⊃ RESTRINGIDO; ADMINISTRATIVO y POSTVENTA
  no son comparables (un oid en dos listas sigue haciendo fallar el arranque).
- **A7. Pool.** Máximo 2 conexiones (servidor compartido).
- **A8. Orden.** F-171 desplegada, provisionada y verificada (R21) ANTES de desplegar F-037.

## 9. Riesgos y alternativas descartadas

- **Vista curada o RLS en `personal`**: filtrarían filas (ausencias) y columnas a la vez, pero son
  estructura y el humano la descartó. Si D4 no basta, es otra feature.
- **`PG_PERFIL_ADMINISTRATIVO_SCHEMAS`** (como el postventa): una variable más que solo puede valer
  lo mismo que la del restringido; su guarda sería código sin decisión detrás. Descartada (D9).
- **La lista de columnas en el entorno**: un `.env` viejo o con una errata abriría el NIF. Va en
  código, con test (R3) y guarda en ejecución (R5).
- **El orden importa**: el veto de `personal` (`REVOKE ... ON ALL TABLES`) se lleva los permisos
  de columna; por eso las columnas van DETRÁS (R6) y R17 lo prueba contra PostgreSQL real. Entre las
  dos sentencias el grupo lee de menos unos segundos: no expone nada.
- **Una columna nueva** en un objeto de la lista NO le llega (el permiso de columna es nominal), y
  una tabla nueva de `personal` tampoco (veto con privilegio por defecto en REVOKE). Seguro por
  defecto; el coste es tocar R2 para ampliar.
- **Inferencia del coste ACEPTADA** (D6 b, humano 2026-11-26): con `partida_id` y el nombre, el
  coste de una persona sale por diferencia en 24.076 grupos (obra, partida, mes) de una sola persona,
  combinado con el coste por partida que el restringido ya ve. Se declara en la ficha y en `R-PERFILES`.
- **Tipo de hora VISIBLE** (D4 b, humano 2026-11-26): el administrativo ve el motivo de las
  ausencias (enfermedad, accidente, maternidad o paternidad) y las horas extra. Se declara en la ficha
  de `partes_lineas.tipo_hora` y en `R-PERFILES`.
- **Funciones de `personal`** con `USAGE`: hoy dos, puras (`fn_fecha`, `fn_fecha_serie`); R16 impide
  una `SECURITY DEFINER`.
- **Cinco perfiles en un bloque**: va por la misma clase; el campo `columnas` vacío mantiene a los
  otros dos idénticos (R13).

## Frontera

**¿Cruza la frontera del proyecto? Sí.** (1) Dos roles nuevos en el SERVIDOR compartido
`psql-albaranes-rs9k2` (los roles son del clúster; el prefijo `sigrid_dm`/`mcp_sigrid_dm` evita
choques con `albaranes`, `partes`, `dedicacion`, `postventa` y `facturas`) y hasta 2 conexiones más;
(2) un secreto nuevo en `kv-mcp-bbdd-dev` (lo crea el humano); (3) el contrato de §8 con `mcp-bbdd`.
Lo publicado no cambia de forma ni de contenido. Documento: `azure-apps/datamart_seg_anual.md`
(`git pull --rebase` antes, solo nuestro documento, commit aparte, sin push; conflicto = `blocked`).
`azure-apps/mcp_bbdd.md` es de `mcp-bbdd`: no se toca.

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 ¿Va el nombre de quien fue? | (a) sí, `nombre_recurso` («quién ha ido»); (b) no, solo `recurso_id` | (a) | a |
| D2 Columnas de `recursos` | (a) solo `recurso_id` y `nombre_recurso` (el criterio literal); (b) + `clase`, `empresa_id`, `es_externo` (separar personas de vehículos y empresas; ningún dato personal); nunca `codigo_recurso`/`clave_recurso` (477 con cifras de documento) ni nombre de la ficha de empleado | (b) | b |
| D3 ¿Va la dedicación? | (a) `unidad` + `cantidad` (MES = fracción del mes, 91 % de persona-mes suma 1; HORA = horas); (b) sin `cantidad`: solo quién, qué obra y qué día | (a) | a |
| D4 `tipo_hora` / `tipo_hora_id` | (a) fuera: revela enfermedad (419), accidente (131), maternidad (34) y horas extra (124.324); queda visible que hay una línea DIA, sin motivo; (b) dentro | (a) | b: dentro (humano, 2026-11-26) |
| D5 Textos libres | (a) `texto_linea` y `partes.descripcion` fuera; (b) `descripcion` dentro, `texto_linea` fuera; (c) los dos dentro | (a) | a |
| D6 Inferencia del coste | (a) `partida_id` fuera y residuo obra-mes declarado; (b) `partida_id` dentro (24.076 partida-mes de una sola persona); (c) no hacerlo sin estructura | (a) | b: `partida_id` dentro (humano, 2026-11-26) |
| D7 `v_pbi_horas_obra_mes` | (a) dentro, sin `importe`; (b) fuera entera | (a) | a |
| D8 Detectar permisos de columna para TODOS los perfiles (`has_any_column_privilege`, R12) | (a) en esta feature; (b) feature aparte | (a) | a |
| D9 Nombres y lista de esquemas | (a) `sigrid_dm_perfil_administrativo_ro`, `mcp_sigrid_dm_administrativo`, `pg-password-administrativo`, `ADMINISTRATIVO_PWD`, sin `_SCHEMAS`; (b) otros nombres o con `_SCHEMAS` | (a) | a |
| D10 Cuenta de cargo `cuenta_analitica_id` | (a) fuera (es contabilidad y su descripción delata el tipo de hora); (b) dentro | (a) | a |
