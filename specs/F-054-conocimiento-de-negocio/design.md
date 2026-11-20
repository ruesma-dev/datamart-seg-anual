<!-- specs/F-054-conocimiento-de-negocio/design.md -->
# F-054 · Diseño · Glosario de negocio para la IA (`_meta.glosario`)

**Rigor: `estandar`** (propuesto, D1; hoy `documental` en `features.json`). `documental` es «ni código
ni SQL», y esta feature añade una tabla al DDL de `_meta`, cargador, validación, publicación y una
puerta. No se propone `critico`: el disparador 4 (contrato que consume `mcp-bbdd`) se cumple solo de
forma aditiva —una tabla nueva, nada de lo publicado cambia de forma—, y el 5 (una puerta) en una
puerta NUEVA, no en una existente. Es el mismo caso que F-147 y F-149, que fueron `estandar`.

Cifras: spec-author, Azure, solo lectura, MCP `bbdd-ruesma-azure` (login total), 2026-11-20,
diccionario v79 publicado (el árbol va por la v80). Detalle y consultas: `progress/spec_F-054.md`.

## 1. Encaje, límite y frontera

Es la capa de SIGNIFICADO sobre lo que ya publica el diccionario de F-006: no hay ingesta, ni build,
ni cifra nueva. Vive donde decidió la ficha (mecanismo del 2026-10-20, no se reabre): un YAML propio
en `config/diccionario/`, publicado como tabla en `_meta` por el MISMO paso `publicar_diccionario`, y
una línea en `convenciones`. `mcp-bbdd` no cambia: la tabla la lee con `consultar` y `buscar_valor`.

**Frontera: ¿cruza la frontera del proyecto? Sí, en lo publicado.** Aparece la tabla
`_meta.glosario`, que lee `mcp-bbdd` (lista blanca por esquema: `_meta` ya está), y una entrada nueva
en `_meta.diccionario_contexto`. `mcp-bbdd` cachea el contexto hasta reiniciar: tras la primera
publicación hay que reiniciarlo para que sirva la línea nueva. Documento del ecosistema:
`azure-apps/datamart_seg_anual.md` (`pull --rebase` antes, solo ese documento, commit aparte, sin
push). Permisos: ninguno nuevo; `apply-grants` ya concede `SELECT ON ALL TABLES IN SCHEMA _meta` a
los cuatro perfiles (medido hoy sobre `_meta.diccionario_contexto`: los cuatro leen).

## 2. Ficheros

**Crear**
- `config/diccionario/glosario.yaml`: el contenido (§3.1, §7).
- `etl_sigrid/domain/glosario.py` (domain): `Termino`, `Ubicacion`, `Discrepancia` (dataclasses
  congeladas), vocabularios `CONTRASTES`, `DEFINICIONES`, y `validar_glosario(terminos, fichas,
  esquemas_mcp, reglas_publicables) -> list[ErrorValidacion]` (R3-R9). No importa `diccionario.py`
  en ejecución (las fichas llegan como mapa `nombre -> Ficha`; tipo bajo `TYPE_CHECKING`).
- Tests: `tests/test_f054_carga.py` (R1-R2), `test_f054_validacion.py` (R3-R9),
  `test_f054_publicacion.py` (R10-R13), `test_f054_contexto.py` (R15-R18),
  `test_f054_contenido.py` (R20-R24, R26).

**Modificar**
- `etl_sigrid/domain/diccionario.py`: `Diccionario.glosario: tuple[Termino, ...] = ()` (al final,
  con defecto: ningún constructor existente cambia); `validar` llama a `validar_glosario`.
- `etl_sigrid/infrastructure/diccionario/cargador_yaml.py`: `FICHERO_GLOSARIO = "glosario.yaml"`;
  entra en el bucle del hash como todos y se saca de `documentos` antes de cargar fichas (R1);
  `CLAVES_GLOSARIO`, `CLAVES_TERMINO`, `CLAVES_DISCREPANCIA`, `CLAVES_DONDE` y `_cargar_glosario`.
- `etl_sigrid/infrastructure/postgres/diccionario_sql.py`: `SQL_BORRAR_GLOSARIO`,
  `SQL_INSERT_GLOSARIO`, `SQL_LEER_GLOSARIO`, `filas_glosario(dicc)` y
  `sustituir_parametros(sql) -> str` (`:nombre` -> `NULL`, para el `EXPLAIN`).
- `etl_sigrid/infrastructure/postgres/postgres_client.py`: `publicar_diccionario` borra e inserta el
  glosario en su transacción (R11); `fetch_glosario_publicado()` y `explain_solo_lectura(sql)`.
- `sql/ddl/01_diccionario.sql`: `CREATE TABLE IF NOT EXISTS _meta.glosario` y sus `COMMENT` (§3.2).
- `main.py` (`check-diccionario`): las dos comprobaciones de R13, detrás de las de hoy.
- `config/diccionario/00_global.yaml`: `convenciones.glosario` (§6), `version` +1, P14 (D2).
- `config/diccionario/_meta.yaml`: ficha de `glosario` (R17).
- `config/diccionario/compras.yaml`, `mart.yaml`, `stg.yaml`: los textos de D2 (R23).
- `tests/test_f147_presupuesto_contexto.py` (R16) y `tests/test_f149_mcp_sin_reglas_no_publicadas.py`
  (el barrido incluye `filas_glosario`, R9).
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa, línea de `config/diccionario/`) y
  `../azure-apps/datamart_seg_anual.md` (R26).

**No se tocan**: `apply_grants_step.py` y `grants.py` (el `ON ALL TABLES IN SCHEMA _meta` ya cubre la
tabla), `_meta.v_diccionario` y `_meta.diccionario_publicacion` (su versión ES la del glosario: misma
transacción, mismo `hash_fuente`), las reglas de `00_global.yaml`, cualquier SQL de negocio
(`mart/`, `compras/`, `tesoreria/`…) y `mcp-bbdd`. Las discrepancias que encuentra §7 se publican, no
se arreglan aquí (salvo los textos de D2).

## 3. Formato

### 3.1 `glosario.yaml`

Raíz: `version` (entero), `dueno` (texto), `terminos` (mapa id -> término). Por término:

| Clave | Oblig. | Qué es |
|---|---|---|
| `termino` | sí | El nombre canónico («Incurrido / coste incurrido») |
| `sinonimos` | no | Lista. Con `termino`, forman `nombres` (R7: un nombre, un término) |
| `significado` | sí | El «Qué es» de la fuente, literal (R21) |
| `cuando` | no | El «Cuándo y cómo» de la fuente, literal |
| `trampas` | no | Lista; las de la fuente, literales |
| `definicion` | sí | `negocio` / `pendiente_negocio` |
| `fuente` | sí | Autor, fecha y fichero de `docs/referencia/` |
| `contraste` | sí | `coincide` / `difiere` / `sin_dato` |
| `discrepancias` | si no coincide | Lista de `{negocio, datamart, resuelve?}` (R4, R5) |
| `donde` | salvo `sin_dato` | Lista de `{objeto, columnas?, valores?: {columna: [..]}}` (R6) |
| `consulta_ejemplo` | no | SQL con `:parametros` (R8, R13) |
| `relacionados` | no | Ids de otros términos (R7) |
| `orden` | no | Orden de presentación; por defecto, el del YAML |

Las palabras de Negocio NO se reescriben: lo que el dato no sigue se dice en `discrepancias`, al
lado. Es lo que impide que la IA se crea una cifra que el dato no da (la convención de §6 lo ordena).

### 3.2 `_meta.glosario` (capa `_meta`, `sql/ddl/01_diccionario.sql`)

`termino_id TEXT PK`, `termino TEXT NOT NULL`, `nombres TEXT NOT NULL` (para `buscar_valor` y
`ILIKE`), `significado TEXT NOT NULL`, `cuando TEXT`, `trampas TEXT[] NOT NULL DEFAULT '{}'`,
`definicion TEXT NOT NULL CHECK (definicion IN ('negocio','pendiente_negocio'))`, `fuente TEXT NOT
NULL`, `contraste TEXT NOT NULL CHECK (contraste IN ('coincide','difiere','sin_dato'))`,
`discrepancias JSONB NOT NULL DEFAULT '[]'`, `donde JSONB NOT NULL DEFAULT '[]'`, `consulta_ejemplo
TEXT`, `relacionados TEXT[] NOT NULL DEFAULT '{}'`, `orden INTEGER NOT NULL`. Los `CHECK` van en el
`CREATE` (la tabla nace vacía; no hace falta el `NOT VALID` de F-147). Crece añadiendo columnas AL
FINAL, como el resto del contrato de `_meta` (lo dice su `COMMENT`).

## 4. Validación (R3-R9)

`validar_glosario` corre dentro de `validar`, así que la puerta de `init.sh` (pytest sobre el
diccionario real) y `publicar_diccionario` (FAILED antes de abrir conexión) la aplican sin cambiar.
La cadena que garantiza «apunta a lo que existe» (acceptance 2):

1. **offline, en cada `init.sh`**: término -> ficha, columna y `valores` declarados (R6);
2. **offline, ya existente**: ficha -> SQL del repositorio (`test_f006_cobertura`);
3. **contra la base, `check-diccionario`**: ficha -> catálogo (F-006), filas publicadas = YAML y
   `EXPLAIN` de cada consulta de ejemplo (R13). Es manual, como hoy `check-diccionario`.

Un objeto renombrado rompe 1 o 2 en el mismo `init.sh` que rompe su ficha. Un valor sin `valores`
declarados en la ficha no se comprueba offline: solo lo cubre el `EXPLAIN` si va en la consulta.

**Que no envejezca** (R5): una discrepancia con `resuelve: F-165` falla en el `init.sh` en que F-165
pase a `done`. Quien cierre F-165 tiene que revisar el término; es a propósito (D5).

## 5. Publicación y comprobación

`publicar_diccionario`: tras el `DELETE` de las cuatro tablas, `DELETE FROM _meta.glosario`, y tras
sus `INSERT`, `executemany(SQL_INSERT_GLOSARIO, filas_glosario(dicc))`. Mismo bloque `with`, misma
transacción: el MCP ve el glosario de ayer entero o el de hoy entero. El DDL idempotente ya corre
antes en cada publicación (`PublicarDiccionarioStep.run`), así que la primera noche crea la tabla
y `apply-grants`, que va detrás en `run-all`, le da permisos. `check-declarados` la encuentra porque
la crea el paso anterior.

`check-diccionario`: (a) `SELECT ... FROM _meta.glosario ORDER BY orden, termino_id` frente a
`filas_glosario`, campo a campo; (b) por término con consulta, `BEGIN READ ONLY; EXPLAIN <sql con
NULL>; ROLLBACK`, con `statement_timeout` de 30 s. Nada escribe.

## 6. Contexto del MCP (F-147)

Línea propuesta (la redacción final, del implementer, ≤ 220 caracteres):
`glosario: Jerga de Ruesma (incurrido, ABC, valorada, liquidatoria...): buscala en _meta.glosario
(columna nombres) antes de consultar. Si su contraste no es coincide, el dato no sigue esa definicion:
dilo.` Más la ficha recomendada con una pregunta corta («Que significa en Ruesma el termino X», 33).
El contexto crece ~250 caracteres; el contenido del glosario (~35.000: las fuentes miden 29.813
bytes, más contraste y `donde`) NO entra: se lee bajo
demanda. Medido hoy: `contexto_bbdd()` sirve 79.080 caracteres (v79); la fórmula de F-147, 37.914.

## 7. Contraste término a término (lo que publica HOY el datamart)

| # | Id | Contraste | Qué difiere o falta (cifras: §spec) | Resuelve |
|---|---|---|---|---|
| 1 | `abc` | difiere | Rige desde su `version_fec_efectiva` ≤ fin del mes, no desde el mes siguiente; antes del ABC rige hoy la Planif Inicial | F-165 |
| 2 | `planificacion_inicial` | difiere | Hoy ES vigente: 55 obras, 349 obra-meses, 29,9 M€ de coste planificado | F-165 |
| 3 | `master_version_vigente` | difiere | Planif Inicial vigente; sin referencia inicial (master 0 para CD, v1 para CI y CP): 18 obras con ABC sin planificado antes de él | F-165 |
| 4 | `cierre_mensual` | difiere | Conceptos, `R-IMPORTE-MES` y `R-VENTA-COEFICIENTES` coinciden. Los albaranes PREV/IMPUT cuentan como pendientes de facturar (46.016 PREV y 3.219 IMPU en `compras.albaranes`); almacén y amortizables de la hoja no se publican | D6 |
| 5 | `fase_0` | coincide | `stg.presupuesto` (`fase_num = 0`), `stg.plan_mensual_fase0`; no guarda historia | — |
| 6 | `objetivo` | difiere | `familia_ficticia = 'OBJETIVO'` no separa el ObjetivoRev (9 de 14.093 ofertas llevan «REV») | — (Juan) |
| 7 | `oficina_tecnica` | difiere | Familia `OFICINA_TECNICA` y master 0 = Estudios coinciden; la referencia v1 de los indirectos, no | F-165 |
| 8 | `comparativo` | difiere | `comparativos.n_ofertas_reales` cuenta ofertas, no ofertantes: 2.354 de 20.404 comparativos repiten proveedor; no se distinguen instalaciones ni directos | D2 (texto) |
| 9 | `liquidatoria` | coincide | `compras.documento_liquidatoria` (F-138): alarma de texto, carta, anomalía posterior | — |
| 10 | `costes_proporcionales` | difiere | `categoria = 'CP'` y concepto `GENERALES` coinciden; la referencia v1, no | F-165 |
| 11 | `costes_indirectos` | difiere | `categoria = 'CI'` y `INDIRECTOS` coinciden; referencia v1, no; amortizables sin dato | F-165 |
| 12 | `retencion_garantia` | difiere | Saldo contable manda (F-095/F-104), albarán y factura no se suman y dos sentidos: coinciden. Vencimiento: el datamart cuenta desde el inicio de garantía del contrato o la última cuatrimestral + 1 mes, no desde la RPO (decisión del humano, F-095 y F-110) | — (Juan) |
| 13 | `incurrido` | coincide | `mart.fact_seguimiento_mensual`, `escenario = 'Coste Real'`, `total_incurrido(_mes)`. Con D2 aplicado; sin él, difiere (ver D2) | — |
| 14 | `almacen` | sin_dato | El seguimiento solo tiene partidas; lo sin partida no se publica como cifra | — |
| 15 | `valorada_cuatrimestral` | difiere | `tipo_master = 'Cuatrimestral'` (424 versiones, 121 obras) coincide; su vigencia, como el 1 | F-165 |
| 16 | `analitica_contabilidad` | coincide | Analítica: `mart`, `cierre`; contabilidad: `contabilidad` (PGC). Distintas cifras no son descuadre | — |

Del 1 al 13, `definicion: negocio` (Control de Costes, 2026-11-11/16/17). El 14, `negocio` con la
definición de `07` (Juan aún lo tiene en su lista de pendientes: pregunta 7). El 15 y el 16 son del
responsable del datamart (2026-10-20 y 2026-09-03): `pendiente_negocio` hasta que Juan los valide.

**Dos hallazgos que van más allá del glosario** (para el humano, no se arreglan aquí): (a) las
previsiones PREV entran como pendiente de facturar en `compras.v_pbi_albaranes_sin_facturar` y en
`tesoreria.albaranes_pendientes_neto`, y con ello en la caja de F-150 (D6); (b) en Coste Real,
`importe_mes` y `total_incurrido_mes` difieren en septiembre de 2026 en 1,29 M€, casi todo CP
(1,36 M€ frente a 0,02): los proporcionales calculados son importe, no incurrido (D2, pregunta 1).

## 8. Riesgos y alternativas descartadas

- **Fichas de tipo «concepto» en `v_diccionario`** o **bloque de `diccionario_contexto`**: descartadas
  el 2026-10-20 (el contexto ya pasa de 79.000 caracteres y un bloque se serviría entero).
- **Reescribir las definiciones para que casen con el dato**: no; son de Negocio. Se publica la
  discrepancia al lado (§3.1).
- **Validar la prosa automáticamente**: imposible. Se valida lo que se puede (objetos, columnas,
  valores, consultas) y se ata cada discrepancia a su feature (R5).
- **Riesgo: el glosario y F-165 cambian lo mismo** (`00_global.yaml` `version`, fichas de
  `tipo_master`). El que entre segundo rebasa; si F-165 entra antes, los términos 1, 2, 3, 7, 10, 11
  y 15 pasan a `coincide` en el mismo trabajo (R5 lo obliga).
- **Riesgo: Juan cambia una definición** y el YAML queda viejo. Mitigación: R21 compara el
  `significado` con `docs/referencia/`, que es donde entra cualquier versión nueva.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Rigor | (a) `estandar`; (b) `critico` (disparadores 4 y 5, aditivos); (c) `documental` (no cabe: hay código) | (a) | |
| D2 Textos del diccionario que contradicen el glosario | (a) corregirlos aquí: «coste documental» en `compras` y P14, `total_incurrido` sin CP en `mart`/`stg`, `n_ofertas_reales` «cuenta ofertas»; (b) solo publicar la discrepancia | (a) | |
| D3 Crecimiento del contexto (acceptance 3) | (a) la línea + el enrutado de la ficha (~250); (b) ficha `consumo_recomendado: false`, solo la línea | (a) | |
| D4 Los 18 pendientes (14-31) | (a) no se publican hasta tener definición; (b) se publican con nombre y «sin definir» | (a) | |
| D5 Discrepancia atada a su feature (R5) | (a) el test falla cuando la feature pasa a `done`; (b) sin atadura | (a) | |
| D6 PREV/IMPUT como pendiente de facturar | (a) dar de alta una feature (compras + tesorería + caja de F-150) tras confirmar con Juan la marca; (b) solo el glosario | (a) | |
| D7 Dueño y alta de un término | (a) Control de Costes; llega por correo, se transcribe a `docs/referencia/`, se contrasta y entra como cambio del YAML con su test (sin spec, `sdd=false`) y Juan revisa la fila publicada; (b) que lo edite Negocio en el repositorio | (a) | |
| D8 Términos 15 y 16 (del responsable del datamart) | (a) publicarlos `pendiente_negocio` y pedir a Juan que los valide; (b) esperar a Juan | (a) | |
