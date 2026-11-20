<!-- specs/F-054-conocimiento-de-negocio/requirements.md -->
# F-054 · Requisitos · Glosario de negocio para la IA (`_meta.glosario`)

Origen: ficha de F-054 (mecanismo decidido con `mcp-bbdd` el 2026-10-20). Contenido: Control de
Costes (Juan Romero), `docs/referencia/07_glosario_incurrido.md` (término 13 y «almacén») y
`docs/referencia/08_glosario_control_costes.md` (1 a 12). Mediciones (Azure, solo lectura,
2026-11-20): `progress/spec_F-054.md`. Diseño, contraste término a término y decisiones D1-D8:
`design.md`. Los requisitos se escriben con las **recomendadas**; si el humano elige otra, el líder
ajusta los R afectados antes del OK.

**Términos.**
- *Término*: una entrada de `config/diccionario/glosario.yaml` bajo `terminos`, con id `snake_case`.
- *Contraste*: lo que publica HOY el datamart frente a la definición. `coincide`, `difiere` (alguna
  afirmación no la sigue el dato) o `sin_dato` (el datamart no publica el concepto).
- *Discrepancia*: una afirmación que el dato no sigue: `negocio` (lo que dice la fuente), `datamart`
  (lo que hace hoy el dato, con su objeto) y, opcional, `resuelve` (la feature que lo arregla).
- *Definición*: `negocio` (validada por Control de Costes) o `pendiente_negocio`.
- *Perfiles del MCP*: los cuatro logins de hoy, `mcp_sigrid_dm_ro`, `_restringido`, `_postventa` y
  `_total` (la ficha dice «tres»: F-156 añadió el de postventa).

## Carga y validación (offline, en cada `init.sh`)

R1. El sistema debe leer `glosario.yaml` aparte de los ficheros de esquema (no como `esquema:
glosario`) e incluirlo en `hash_fuente` como cualquier otro YAML del directorio. (capa: unit)

R2. SI `glosario.yaml` no parsea o trae una clave fuera de las admitidas (raíz, término,
discrepancia o `donde`), ENTONCES el cargador debe levantar `DiccionarioIlegible` con el fichero y
el término, y `publicar_diccionario` debe terminar FAILED sin abrir conexión. (capa: unit)

R3. SI a un término le falta `termino`, `significado`, `fuente`, `definicion` o `contraste`, o
`definicion`/`contraste` traen un valor fuera de su vocabulario, ENTONCES `validar` debe devolver un
error con el id del término. (capa: unit)

R4. SI `contraste` no es `coincide` y el término no tiene ninguna discrepancia con `negocio` y
`datamart` no vacíos, ENTONCES `validar` debe fallar; y SI es `coincide` y tiene alguna, también.
(capa: unit)

R5. SI una discrepancia trae `resuelve`, ENTONCES debe ser un id `F-NNN` de
`harness/features.json` que no esté `done`; si la feature ya está `done`, el test debe fallar
nombrando el término y pidiendo revisar el contraste. (capa: unit)

R6. Cada entrada de `donde` debe nombrar un objeto con ficha en el diccionario cargado, de un
esquema que lea algún perfil del MCP (nunca `raw`); sus `columnas` deben ser columnas de esa ficha,
y cada valor de `valores` debe estar en los `valores` que declare la ficha para esa columna. Salvo
`contraste: sin_dato`, todo término lleva al menos una entrada. SI no, `validar` debe fallar
nombrando término, objeto y columna o valor. (capa: unit)

R7. SI un nombre (el término o un sinónimo, en minúsculas y sin acentos) apunta a dos términos, o
un `relacionados` nombra un id que no existe, ENTONCES `validar` debe fallar. (capa: unit)

R8. SI la `consulta_ejemplo` de un término cita tras `FROM` o `JOIN` un `esquema.objeto` sin ficha,
ENTONCES `validar` debe fallar. Los parámetros se escriben `:nombre`. (capa: unit)

R9. Ningún texto publicado del glosario debe citar un código de regla que no se publique
(barrido de F-149 ampliado a `filas_glosario`) ni contener un correo electrónico o un teléfono.
(capa: unit)

## Publicación

R10. `sql/ddl/01_diccionario.sql` debe crear `_meta.glosario` con `CREATE TABLE IF NOT EXISTS`,
las columnas de `design.md` §3.2, `termino_id` como clave primaria y los `CHECK` de `contraste` y
`definicion`, sin `DROP` ni `TRUNCATE`. (capa: unit)

R11. CUANDO se publica el diccionario, el sistema debe reemplazar `_meta.glosario` con `DELETE` +
`INSERT` dentro de la MISMA transacción que las otras cuatro tablas, y contar sus filas en las
escritas. (capa: unit)

R12. `filas_glosario` debe dar una fila por término en orden estable (`orden`, id), con `nombres` =
término y sinónimos unidos por ` | `, y los JSONB (`donde`, `discrepancias`) serializados con
`sort_keys=True`: dos publicaciones del mismo YAML producen las mismas filas. (capa: unit)

R13. CUANDO se ejecuta `check-diccionario`, el sistema debe leer `_meta.glosario`, compararlo con
`filas_glosario` del árbol y escribir `KO` y salir con 1 si difieren; y debe ejecutar `EXPLAIN` (sin
`ANALYZE`, transacción `READ ONLY`) de cada `consulta_ejemplo` con sus `:parámetros` a `NULL`,
listando las que fallen y saliendo con 1. (capa: unit con cliente falso)

R14. `check-diccionario` contra Azure debe salir con 0 tras la primera publicación. Verificación:
MANUAL (humano). (capa: integración)

## Contexto del MCP

R15. `convenciones` de `00_global.yaml` debe ganar UNA clave, `glosario`, que mande buscar la jerga
en `_meta.glosario` antes de consultar y decir que un `contraste` distinto de `coincide` obliga a
avisar; ninguna otra entrada de `diccionario_contexto` cambia. (capa: unit)

R16. `PRESUPUESTO_MAX` de `tests/test_f147_presupuesto_contexto.py` debe subir exactamente lo medido
(la línea de R15 más el enrutado de la ficha de R17, D3), con su entrada en la historia del tope.
(capa: unit)

R17. `_meta.yaml` debe llevar la ficha de `_meta.glosario` con todas sus columnas descritas,
`consumo_recomendado: true` y UNA pregunta de ejemplo de 45 caracteres como mucho. (capa: unit)

R18. `version` de `00_global.yaml` debe subir en 1 (81 si nadie la sube antes) con su motivo en el
historial. (capa: unit)

R19. CUANDO `apply-grants` corre tras la publicación, los cuatro perfiles deben leer
`_meta.glosario` (`has_table_privilege(<login>, '_meta.glosario', 'SELECT')` cierto en los cuatro).
Verificación: MANUAL (humano). (capa: integración)

## Contenido (primer lote)

R20. El glosario debe publicar los 16 términos de `design.md` §7, y ninguno de los 18 pendientes
14 a 31 de Control de Costes (D4). (capa: unit)

R21. El `significado` de cada término con `definicion: negocio` debe ser literal el párrafo «Qué es»
de su fuente en `docs/referencia/` (el test lo compara normalizando espacios). (capa: unit)

R22. El `contraste` y los `resuelve` de cada término deben ser los de la tabla de `design.md` §7
(un test los fija por id). (capa: unit)

R23. Ninguna ficha de `compras` ni la pregunta P14 deben llamar «incurrido» al coste documental, y
la ficha de `total_incurrido` en `mart` y `stg` debe decir que no incluye los proporcionales
calculados (D2). (capa: unit)

R24. `glosario.yaml` debe declarar `dueno` (Control de Costes) y su cabecera el procedimiento para
añadir un término (D7). Que el dueño lo conoce: MANUAL (humano). (capa: unit)

R25. CUANDO se pregunta por el MCP, sin explicar nada en el prompt, «¿cómo iba la valorada de junio
de la obra X?» y «¿cuál es el incurrido de la obra X?», la respuesta debe usar el término del
glosario y el objeto de su `donde`. Verificación: MANUAL (humano). (capa: integración)

R26. `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben nombrar `_meta.glosario` y su fichero
(capa: unit); `azure-apps/datamart_seg_anual.md` también, en un commit aparte allí (verificación:
`git -C ../azure-apps log -1`).
