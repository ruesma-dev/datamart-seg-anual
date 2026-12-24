<!-- progress/impl_F-054.md -->
# F-054 · Informe del implementer (`estandar`)

## Hecho

El glosario de negocio de Control de Costes entra en el datamart. `config/diccionario/glosario.yaml`
lleva 42 términos: los 41 del PDF de 10/12/2026, con sus textos literales de `docs/referencia/09`, y
`analitica_contabilidad`, que no lleva número y está `pendiente_negocio`. Se publica en
`_meta.glosario`, la quinta tabla del contrato, en la misma transacción que el resto del
diccionario. `check-diccionario` compara la tabla con el árbol y pasa `EXPLAIN` de solo lectura a las
consultas de ejemplo. La convención `glosario` manda buscar la jerga allí, y el diccionario pasa a la
v94. Se corrigen los textos de D4 que contradecían al glosario.

Contraste: 14 `difiere`, 13 `coincide`, 11 `con_nota` y 4 `sin_dato`. Hay 15 discrepancias: 8 que
resuelve F-165, 3 que resuelve F-177 (términos 4, 26 y 34) y 4 que vuelven a `NEGOCIO` (términos 3,
8, 12 y 13). Hay 24 consultas de ejemplo.

## Por tarea (commits en `feature/F-054-conocimiento-de-negocio`)

| T | Commit | Qué |
|---|---|---|
| T1 | 63824da | Tests R1-R13 (fase RED) |
| T2 | 176559e | `etl_sigrid/domain/glosario.py`: `Termino`, `Ubicacion`, `Discrepancia`, `validar_glosario` (R3-R9) |
| T3 | 391d999 | El cargador lee `glosario.yaml` aparte y lo mete en `hash_fuente` |
| T4 | 4b58ecf | DDL de `_meta.glosario` (17 columnas, `CHECK` de `definicion` y `contraste`) y su ficha en `_meta.yaml` |
| T5 | 9a9d620 | `filas_glosario`, `comparar_glosario`, `sustituir_parametros` y la publicación (DELETE+INSERT) |
| T6 | c8abf0e | `check-diccionario`: comparación de filas y `EXPLAIN` en solo lectura, con 30 s de tiempo máximo |
| T7 | f5e0c56 | Tests de contexto y contenido, y el parser de `09` (`tests/glosario_fuente.py`) |
| T8-T9 | 20d2560, 8cddce0 | `glosario.yaml` completo (los 42 de una vez) y la cabecera de D7 |
| T10 | 4060b25 | Textos de D4 en `compras`, `mart`, `stg`, `cierre` y `00_global` |
| T11 | e378b1a | Convención `glosario` (189 caracteres), v94 y el tope del contexto: 41.500 -> 41.760 |
| T12 | edea733 | `docs/ARCHITECTURE.md` y `CLAUDE.md`; azure-apps **7bbcf75** (ver abajo) |

## Ficheros

- Producción: `etl_sigrid/domain/glosario.py` (nuevo), `etl_sigrid/domain/diccionario.py`,
  `etl_sigrid/infrastructure/diccionario/cargador_yaml.py`,
  `etl_sigrid/infrastructure/postgres/{diccionario_sql.py,postgres_client.py,sql/ddl/01_diccionario.sql}`,
  `main.py`.
- Diccionario: `glosario.yaml` (nuevo), `_meta`, `00_global`, `compras`, `mart`, `stg`, `cierre`.
- Documentos: `docs/ARCHITECTURE.md`, `CLAUDE.md`, `specs/F-006-mcp-azure/design_detalle.md` (376).
- Tests: `test_f054_{carga,validacion,publicacion,contexto,contenido}.py`, `glosario_fuente.py`
  (nuevos), `test_f006_{comandos,docs,publicacion}.py`, `test_f147_{presupuesto_contexto,contenido}.py`
  y `test_f149_mcp_sin_reglas_no_publicadas.py`.
- azure-apps: `datamart_seg_anual.md`, una fila nueva para `_meta.glosario` en la tabla del contrato.
  Hice `git pull --rebase` antes («Already up to date»). El commit aparte es **7bbcf75** y **no se ha
  subido**: primero `git -C C:/Users/pgris/PycharmProjects/azure-apps pull` y después `push`.

## Decisiones de diseño

- Los campos literales (`termino`, `significado`, `sinonimos_texto`, `cuando` y `trampas`) los genera
  un script a partir del parser de `09`, así que no se copian a mano. R21 los compara término a
  término: si llega un PDF nuevo y no se copian sus textos, la puerta se pone en rojo.
- Comprobé contra Azure (MCP, solo lectura y solo agregados, obra 2409308) las **24** consultas de
  ejemplo, envueltas en `SELECT count(*) FROM (...)`: las 24 se ejecutan. Las columnas y los valores
  de cada `donde` los valida R6 contra las fichas: 0 errores.
- Cifras medidas de nuevo en Azure el 2026-12-23: CP de oct-2026, 1,911 M€ frente a 0,031 de
  `total_incurrido_mes` (la spec decía 1,556); mes abierto dic-2026, −49,0 M€ en CD (la spec citaba
  nov, ya cerrado). `INTERNO` 1.295 y COMINST 620 de 20.999: los textos citan los del 16-12.
- Convención: «buscala en `_meta.glosario` (columna `nombres`) antes de consultar. Si su `contraste`
  no es `coincide`, lee la discrepancia y dila».
- R16: el tope sube exactamente lo medido (+260); se conserva el margen de +925 del humano.
- R25: «albaranes pendientes de facturar» es uno de los `nombres` de `prevision` y de
  `reimputacion`, que se citan entre sí (R7). Así la tercera pregunta encuentra los términos 26 y 34.

## Verificaciones (resultado real, en el worktree, sin `.env`)

- `pytest tests/test_f054_*.py tests/test_f149_mcp_sin_reglas_no_publicadas.py tests/test_f147_*.py
  tests/test_f006_cobertura.py`: **288 passed, 1 failed**. El fallo era `test_f147_r15`, por las dos
  preguntas reescritas, y quedó arreglado: 2 passed.
- `pytest tests/test_f054_contenido.py tests/test_f006_fichas.py tests/test_f006_reglas.py`: 1686
  passed y 389 skipped. Hubo 4 fallos: r26 y el inventario, arreglados en T12 (17 passed), y
  `test_f006_r9_la_regla_de_frescura_cita_el_pipeline_real`, **que solo falla por falta de `.env`**
  (con `SIGRID_API_*` ficticias: 1 passed).
- `pytest tests/test_f006_publicacion.py tests/test_f006_docs.py tests/test_f054_publicacion.py
  tests/test_f054_carga.py tests/test_f054_validacion.py`: 195 passed y 2 failed, los dos contadores
  del contrato (cinco tablas, filas escritas). Los corregí y pasan.
- `test_f006_comandos.py`: 21 failed sin `.env`; con `SIGRID_API_*` ficticias, **21 passed** (217 s).
- `test_estados`, `test_f005_grants`, `test_f006_catalogo`, `test_f054_validacion` y
  `test_f054_contenido`: 322 passed (38 s).
- `test_f006_{cobertura,contexto,copias}.py` (`SIGRID_API_*` ficticias): 98 passed y 1 failed en 917 s.
  El fallo era `test_f006_los_recuentos_de_current_son_los_de_hoy`: `current.md` no decía 376. Quedó
  arreglado: 1 passed.
- No terminé la batería ancha (los 58 ficheros que leen el diccionario): iba a ~16 h sin xdist y la
  paré al 4 %, con un rojo que es el de los recuentos de `current.md`, ya resuelto.
- **No pasé `bash harness/init.sh` completo**: es la T15 del líder, en la copia con `.env`.

**Tests que en el worktree solo fallan por falta de `.env`** (`SigridApiSettings`: `base_url` y
`function_key`): los de CLI de `test_f006_comandos.py` y `test_f006_r9_la_regla_de_frescura...`.
Los de R13 en `test_f054_publicacion.py` usan `_cli_runner` con ajustes ficticios y pasan sin `.env`.

## Pendiente: verificaciones MANUAL del humano

**T13** (publicación en Azure; R14 y R19):
1. Desplegar la imagen del job con esta rama ya en `main`. Publicar con la nocturna o con
   `python main.py publicar-diccionario` **desde la imagen del job, nunca desde el puesto** (si se
   publica desde el puesto, la nocturna lo pisa).
2. `mcp-bbdd` recarga solo el diccionario a las 4, 5 y 6 UTC; `estado_servidor()` fuerza la recarga y dice la versión cargada: debe dar la v94.
3. `python main.py check-diccionario` debe salir con código 0. Busca en la salida «OK   el glosario
   publicado ES el del arbol (42 terminos)» y «OK   las 24 consultas de ejemplo del glosario tienen
   plan».
4. Por el MCP: `SELECT has_table_privilege('<login>', '_meta.glosario', 'SELECT')` con los cinco
   logins de los perfiles. Los grupos de `config/settings.py` son `sigrid_dm_autorizado_ro`,
   `sigrid_dm_perfil_restringido_ro`, `sigrid_dm_perfil_postventa_ro` y
   `sigrid_dm_perfil_administrativo_ro`, más el estándar `mcp_sigrid_dm_ro`.

**T14** (R25 y D7): en una conversación nueva con el MCP, sin explicar nada, hacer tres preguntas:
- «¿cómo iba la valorada de junio de la obra X?»
- «¿cuál es el incurrido de la obra X?»
- «¿cuánto tiene la obra X en albaranes pendientes de facturar?»

Cada respuesta tiene que citar el término y su objeto, y la tercera avisar de las previsiones (PREV).
Además, Juan tiene que confirmar que conoce el procedimiento de la cabecera de `glosario.yaml`.

## Desviaciones

| Requisito | Qué se hizo distinto | Por qué | Test que la fija | Aprobación |
|---|---|---|---|---|
| R22 / design §7 (8, 13, 17) | 8 y 13 quedan en `difiere` con `resuelve: NEGOCIO`, y 17 en `con_nota` | «Resuelve esta feature (D4)» caducaría por R5 al cerrar F-054. 8 y 13 son preguntas abiertas a Juan, y en 17, con los textos de D4, ya no queda nada distinto | `test_f054_r22_contraste_y_resuelve_fijados_por_id`, `..._los_que_vuelven_a_negocio` | OK (humano, 2026-12-24) |
| T4/T11 | La ficha de `_meta.glosario` entra en T4, no en T11 | Sin ella, la cobertura de `test_f006_r17_cli...` se ponía en rojo con el DDL | N/A: no cambia ningún resultado | OK (humano, 2026-12-24) |
| T8/T9 | Los 42 términos en un solo commit (T8-T9) | Se generan de una vez desde `09` con el mismo script | N/A: no cambia ningún resultado | OK (humano, 2026-12-24) |
| R21 | El título solo tiene que **empezar** por uno de sus `nombres` (no figurar entero) | Títulos como «Planificación Inicial (Planificación Valorada Inicial)» no son algo por lo que buscar | `test_f054_r21_el_titulo_empieza_por_uno_de_sus_nombres` | OK (humano, 2026-12-24) |
| R23 | La guarda de «lo que se factura» mira cada frase que habla de coeficientes, más las columnas `importe_oficial` y `*_con_coeficientes`, y deja fuera el glosario | Los literales de Negocio («PEC ... es lo que se factura») son R21, y `facturado_origen` de tesorería sí es lo facturado | `test_f054_r23_la_guarda_de_lo_facturado_caza_el_texto_de_antes`, `..._ninguna_columna_con_coeficientes...` | OK (humano, 2026-12-24) |
| Fuera de design | `tests/test_f006_{comandos,docs,publicacion}.py`: el doble del cliente gana 2 métodos, el contrato pasa de 5 a 6 objetos y el conteo de filas escritas incluye el glosario | Contadores del contrato de `_meta` | Los mismos tests | OK (humano, 2026-12-24) |
| Fuera de design | `tests/test_f147_contenido.py`: `REESCRITAS` admite las 2 preguntas de compras reescritas por D4 | F-147 R15 da por borrada una pregunta reescrita, y R23 prohíbe «incurrido» | `test_f147_r15_ninguna_pregunta_se_borra` | OK (humano, 2026-12-24) |
| F-118 R47 (test viejo) | `test_f118_r47_..._importe_oficial_es_lo_que_se_factura` se renombra a `..._es_el_imp_coe_y_no_lo_facturado` y exige «Imp+Coe» y `ventas.facturas` (y que no diga «lo que se factura») en lugar de «SE FACTURA». Sigue exigiendo que no diga «columna de VENTA» y que cite `R-VENTA-COEFICIENTES` | D4, aprobada por el humano, corrige ese texto. Era el único test viejo que fijaba una cadena quitada en T10 | `test_f118_r47_diccionario_importe_oficial_es_el_imp_coe_y_no_lo_facturado` | OK (humano, 2026-12-24) |
| Fuera de design | `specs/F-006-mcp-azure/design_detalle.md`: enmienda con el inventario a 376 | Lo exige `test_f006_r24` | `test_f006_r24_el_diseno_declara_el_recuento_real_de_objetos` | OK (humano, 2026-12-24) |
| R23 (cifras) | Los textos de `total_incurrido(_mes)` citan oct-2026 CP 1,911 y dic-2026 CD −49,0 M€, no 1,556 y nov −5,8 | Lo medido el 2026-12-23: noviembre ya está cerrado | N/A: son cifras de un texto | OK (humano, 2026-12-24) |

## Fase RED

### T1 · R1-R13 (carga, validación, publicación), antes de escribir código

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f054_carga.py tests/test_f054_validacion.py tests/test_f054_publicacion.py -q`

```
_________________ ERROR collecting tests/test_f054_carga.py __________________
E   ImportError: cannot import name 'FICHERO_GLOSARIO' from 'etl_sigrid.infrastructure.diccionario.cargador_yaml'
_______________ ERROR collecting tests/test_f054_validacion.py ________________
E   ModuleNotFoundError: No module named 'etl_sigrid.domain.glosario'
_______________ ERROR collecting tests/test_f054_publicacion.py _______________
E   ModuleNotFoundError: No module named 'etl_sigrid.domain.glosario'
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!
3 errors in 3.37s
```

### T5/T6 · R13 (`check-diccionario`), con T5 hecho y T6 sin hacer

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f054_publicacion.py -k r13_cli -q`

```
E       AssertionError: assert 'OK   el glosario publicado ES el del arbol' in 'Diccionario contra el catalogo real de Postgres\n  fichas: 376   objetos en la base: 376\n\nOK   biyeccion exacta: ...\n\nOK   lo publicado ES lo del arbol (version 94, hash 4d7f473fafc3)\n'
E       assert 0 == 1
E        +  where 0 = <Result okay>.exit_code
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_glosario_al_dia_y_consultas_que_explican
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_glosario_distinto_sale_con_uno
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_sin_tabla_publicada_sale_con_uno
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_una_consulta_que_no_explica_se_lista_y_sale_con_uno
4 failed, 37 deselected in 71.26s (0:01:11)
```

### T7 · R15-R24, R26 (contexto y contenido), antes del YAML

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f054_contexto.py tests/test_f054_contenido.py tests/test_f149_mcp_sin_reglas_no_publicadas.py -q`

```
E       AssertionError: assert ('moneda', 'i...tidad_sigrid') == ('moneda', 'i...', 'glosario')
E         Right contains one more item: 'glosario'
FAILED tests/test_f054_contexto.py::test_f054_r15_convenciones_gana_solo_la_clave_glosario
FAILED tests/test_f054_contexto.py::test_f054_r18_la_version_es_la_94_con_su_motivo
FAILED tests/test_f054_contenido.py::test_f054_r20_un_termino_por_cada_numero_del_1_al_41
FAILED tests/test_f054_contenido.py::test_f054_r23_ninguna_ficha_de_compras_llama_incurrido_al_coste_documental
FAILED tests/test_f054_contenido.py::test_f054_r23_nada_publicado_llama_a_la_venta_con_coeficientes_lo_que_se_factura
FAILED tests/test_f054_contenido.py::test_f054_r26_los_documentos_nombran_el_glosario[CLAUDE.md]
...
146 failed, 20 passed in 39.58s
```
R21, un término (`-k "r21_los_textos_son_literales_de_09[13]"`): `E       KeyError: 13` · `1 failed in 8.86s`.
El parser de `09` ya da las 41 secciones con sus rótulos (`test_f054_la_fuente_da_41_secciones_con_sus_rotulos` pasa).

### En verde tras el código

T1 y T5/T6, y T7 con el YAML: en verde (205 passed con `-k "not r23 and not r24 and not r26"`, y esos tres tras T10-T12).

## Pasada 2 (CHANGES_REQUESTED de `progress/review_F-054.md`)

Commits: `0a97e3f`; `57576e2`; `84f2776`; `85c4579`; `08dc8bd`; `369ec0e` (y el de este informe).
1. Los dobles de `explain_solo_lectura` (`test_f006_comandos.py:92` y `test_f054_publicacion.py:507`)
   usan `sql_text`, igual que el cliente real. `test_f025_contrato_cliente.py`: 9 passed.
2. r18 pide `version >= 94`.
3. r16 busca la entrada de F-054 donde esté y fija `TOPE_F054 = 41_760`.
4. `current.md` lista T13 y T14 MANUAL con sus comandos. El paso 2 de T13 ya no dice que hay que
   reiniciar `mcp-bbdd`: se comprueba con `estado_servidor()`, que fuerza la recarga y tiene que dar
   la v94. Lo mismo en este informe.
5. La ficha de `nombres` dice SIN ACENTOS, y lo vigila
   `test_f054_r17_los_nombres_van_sin_acentos_como_dice_su_ficha` (0 nombres con tilde). 6. La
   docstring de `glosario.py` describe el import diferido (`TYPE_CHECKING` y `_error`).

Batería con `SIGRID_API_*` ficticias: `test_f025_contrato_cliente.py`, `test_f054_*.py`,
`test_f006_comandos.py` y `test_f147_{presupuesto_contexto,contenido}.py`: **391 passed, 0 failed**
(548,67 s).
## Pasada 3 (puerta del líder sobre `096c562`: `test_f118_r47` en rojo)

- `test_f118_r47` adaptado a D4 (commit `F-054 R3`): `tests/test_f118_sql.py`, **90 passed**.
- Busqué en `tests/` las cadenas que quitó T10 (`git show 4060b25`): «se factura», «coste incurrido»,
  «proveedores ofertaron», `total_incurrido`, `n_ofertas`, `importe_oficial`, `_con_coeficientes`, P14.
  Solo las fijaban `test_f118_r47` y `test_f147_r15` (este, resuelto en T11).
- Con `SIGRID_API_*` ficticias, los 75 ficheros que leen esos YAML o citan esas columnas (sin los ya
  pasados tras T10: `test_f006_*` pesados, `test_f054_*`, `test_f147_*`, `test_f149_*`):
  **4067 passed, 61 skipped, 0 failed** (1149,76 s).

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | Por baterías, arriba (≈2.300 en total, sin `.env`). La suite completa la pasa el líder (T15) |
| Cobertura de las líneas cambiadas | PENDIENTE del líder: la línea `PUERTA COBERTURA` sale de `bash harness/init.sh` (T15) |
| Mutación | No la lancé (protocolo): la campaña la lanza el líder tras el APPROVED |
| Tiempo de la suite | Por baterías: 38 s a 10 min; la completa, en T15 |
| Capa e2e | N/A: no hay requisitos `(capa: e2e)`. R25 es MANUAL |
