<!-- specs/F-054-conocimiento-de-negocio/requirements.md -->
# F-054 · Requisitos · Glosario de negocio para la IA (`_meta.glosario`)

Rehecha el 2026-12-16 sobre el glosario CERRADO de Control de Costes: 41 conceptos, PDF de Juan
Romero del 2026-12-10, en `docs/referencia/09_glosario_terminos_ruesma.md`, que MANDA sobre `07` y
`08`. Sustituye a la spec del 2026-11-20 (nunca aprobada). Mecanismo: el de la ficha (2026-10-20).
Contraste término a término: `design.md` §7; cifras: `progress/spec_F-054.md`. Los requisitos van
con las opciones **recomendadas** de D1-D10 (`design.md` §9); si el humano elige otra, el líder
reescribe los R que la citan antes del OK.

**Términos.**
- *Término*: entrada de `config/diccionario/glosario.yaml` bajo `terminos`, id `snake_case`, con su
  `numero` del PDF (1-41) o `numero: null` si no es de Control de Costes.
- *Contraste*: qué hace HOY el datamart frente a la definición. `coincide`, `con_nota` (lo sigue,
  pero hay algo que la IA debe saber para no equivocarse: un cálculo sin objeto propio, una
  cobertura parcial), `difiere` (alguna afirmación que el dato no sigue) o `sin_dato`.
- *Discrepancia*: `{negocio, datamart, resuelve}`; `resuelve` es un id `F-NNN` o `NEGOCIO`
  (pendiente de la respuesta de Control de Costes).
- *Perfiles del MCP*: los cinco de hoy, estándar, restringido, postventa, administrativo (F-171) y
  total (la ficha decía «tres»).

## Carga y validación (offline, en cada `init.sh`)

R1. El sistema debe leer `glosario.yaml` aparte de los ficheros de esquema (no como `esquema:
glosario`) e incluirlo en `hash_fuente` como cualquier otro YAML del directorio. (capa: unit)

R2. SI `glosario.yaml` no parsea o trae una clave fuera de las admitidas (raíz, término,
discrepancia, nota o `donde`), ENTONCES el cargador debe levantar `DiccionarioIlegible` con el
fichero y el término, y `publicar_diccionario` debe terminar FAILED sin abrir conexión. (capa: unit)

R3. SI a un término le falta `termino`, `significado`, `fuente`, `definicion` o `contraste`, o
`definicion`/`contraste` traen un valor fuera de su vocabulario, ENTONCES `validar` debe devolver un
error con el id del término. (capa: unit)

R4. `validar` debe exigir: `difiere` con al menos una discrepancia (`negocio` y `datamart` no
vacíos); `con_nota` con al menos una `nota` y ninguna discrepancia; `coincide` sin ninguna de las
dos; `sin_dato` sin `donde`. SI no, error con el id. (capa: unit)

R5. SI una discrepancia trae `resuelve: F-NNN`, ENTONCES esa feature debe existir en
`harness/features.json` y no estar `done`; cuando pase a `done`, el test debe fallar nombrando el
término y pidiendo revisar el contraste. `resuelve: NEGOCIO` no caduca. (capa: unit)

R6. Cada entrada de `donde` debe nombrar un objeto con ficha en el diccionario cargado, de un
esquema que lea algún perfil del MCP (nunca `raw`); sus `columnas` deben ser columnas de esa ficha y
cada valor de `valores`, uno de los `valores` que declare la ficha para esa columna. Salvo
`sin_dato`, todo término lleva al menos una entrada. SI no, `validar` debe fallar nombrando
término, objeto y columna o valor. (capa: unit)

R7. SI un nombre (el término o un sinónimo de `nombres`, en minúsculas y sin acentos) apunta a dos
términos que no se citan mutuamente en `relacionados`, o un `relacionados` nombra un id que no
existe, ENTONCES `validar` debe fallar (los nombres compartidos del PDF, `design.md` §3.1, van
declarados así). (capa: unit)

R8. SI la `consulta_ejemplo` de un término cita tras `FROM` o `JOIN` un `esquema.objeto` sin ficha,
ENTONCES `validar` debe fallar. Los parámetros se escriben `:nombre`. (capa: unit)

R9. Ningún texto publicado del glosario debe citar un código de regla que no se publique (barrido de
F-149 ampliado a `filas_glosario`) ni contener un correo electrónico o un teléfono. (capa: unit)

## Publicación

R10. `etl_sigrid/infrastructure/postgres/sql/ddl/01_diccionario.sql` debe crear `_meta.glosario` con `CREATE TABLE IF NOT EXISTS`, las
columnas de `design.md` §3.2, `termino_id` como clave primaria y los `CHECK` de `contraste` y
`definicion`, sin `DROP` ni `TRUNCATE`. (capa: unit)

R11. CUANDO se publica el diccionario, el sistema debe reemplazar `_meta.glosario` con `DELETE` +
`INSERT` dentro de la MISMA transacción que las otras tablas de `_meta`, y contar sus filas en las
escritas. (capa: unit)

R12. `filas_glosario` debe dar una fila por término en orden estable (`orden`, id), con `nombres`
unidos por ` | ` y los JSONB (`donde`, `discrepancias`, `notas`) con `sort_keys=True`: dos
publicaciones del mismo YAML producen las mismas filas. (capa: unit)

R13. CUANDO se ejecuta `check-diccionario`, el sistema debe comparar `_meta.glosario` con
`filas_glosario` del árbol y escribir `KO` y salir con 1 si difieren; y debe ejecutar `EXPLAIN`
(sin `ANALYZE`, transacción `READ ONLY`, 30 s) de cada `consulta_ejemplo` con sus `:parámetros` a
`NULL`, listando las que fallen y saliendo con 1. (capa: unit con cliente falso)

R14. `check-diccionario` contra Azure debe salir con 0 tras la primera publicación. Verificación:
MANUAL (humano). (capa: integración)

## Contexto del MCP (F-147)

R15. `convenciones` de `00_global.yaml` debe ganar UNA clave, `glosario`, que mande buscar la jerga
en `_meta.glosario` antes de consultar y avisar cuando el `contraste` no sea `coincide`; ninguna
otra entrada de `diccionario_contexto` cambia salvo las de D4. (capa: unit)

R16. `PRESUPUESTO_MAX` de `tests/test_f147_presupuesto_contexto.py` (hoy 39.653) debe subir
exactamente lo medido (la línea de R15, el enrutado de la ficha de R17 y los textos de D4), con su
entrada en la historia del tope. (capa: unit)

R17. `_meta.yaml` debe llevar la ficha de `_meta.glosario` con todas sus columnas descritas,
`consumo_recomendado: true` y UNA pregunta de ejemplo de 45 caracteres como mucho. (capa: unit)

R18. `version` de `00_global.yaml` debe subir en 1 (92 si nadie la sube antes) con su motivo en el
historial. (capa: unit)

R19. CUANDO `apply-grants` corre tras la publicación, los cinco perfiles deben leer
`_meta.glosario` (`has_table_privilege` cierto con sus cinco logins). Verificación: MANUAL
(humano). (capa: integración)

## Contenido

R20. El glosario debe publicar los 41 conceptos de `09_glosario_terminos_ruesma.md` (D3), uno por
`numero`, más `analitica_contabilidad` con `definicion: pendiente_negocio` (D8). (capa: unit)

R21. Para cada término con `numero`, `termino`, `significado` («Qué es»), `sinonimos_texto`,
`cuando` y `trampas` deben ser LITERALES de su sección de `09` (el test parsea `09` y compara
normalizando espacios). Un `09` nuevo que cambie un texto rompe este test. (capa: unit)

R22. El `contraste` y los `resuelve` de cada término deben ser los de la tabla de `design.md` §7
(un test los fija por id), y los términos que `difieren` con `resuelve: NEGOCIO` deben ser
exactamente los de la lista para Control de Costes de §8. (capa: unit)

R23. Los textos de D4 deben dejar de contradecir al glosario: ninguna ficha de `compras` ni la P14
llaman «incurrido» al coste documental; la ficha de `total_incurrido(_mes)` en `mart` y `stg` dice
que no incluye los proporcionales calculados y que el mes abierto no es cifra; `n_ofertas_reales`
dice que cuenta ofertas, no ofertantes; y ningún texto publicado llama a `importe_oficial` /
`*_con_coeficientes` «lo que se factura». (capa: unit)

R24. `glosario.yaml` debe declarar `dueno` (Control de Costes) y su cabecera el procedimiento de
mantenimiento de D7. Que el dueño lo conoce: MANUAL (humano). (capa: unit)

R25. CUANDO se pregunta por el MCP, en una conversación nueva y sin explicar nada, «¿cómo iba la
valorada de junio de la obra X?», «¿cuál es el incurrido de la obra X?» y «¿cuánto tiene la obra X
en albaranes pendientes de facturar?», la respuesta debe usar el término del glosario y su objeto,
y en la tercera avisar de las previsiones (término 26, `difiere`). Verificación: MANUAL (humano).
(capa: integración)

R26. `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben nombrar `_meta.glosario` y su fichero
(capa: unit); `azure-apps/datamart_seg_anual.md` también, en un commit aparte allí (verificación:
`git -C ../azure-apps log -1`).
