<!-- progress/review_F-054.md -->
Revisión incremental desde ee0f8f7 (pasada 2): `ee0f8f7..88562f7`

# F-054 · Review · Glosario de negocio para la IA (`_meta.glosario`)

**Veredicto (pasada 2): APPROVED**, condicionado a que la puerta completa del líder sobre `88562f7`
(`tmp/puerta-f054`) salga en verde. Si sale en rojo, este APPROVED no vale. Pasada 1 (completa,
`95cbe1a..3c7f750`): CHANGES_REQUESTED por cuatro cambios, resumidos al final.

## Pasada 2: los seis puntos, comprobados sobre el delta

| Punto | Comprobación |
|---|---|
| 1 · Dobles con `sql_text` | `0a97e3f` renombra el parámetro en los dos dobles (y su uso en `_PgGlosario`). `test_f025_contrato_cliente.py` pasa. Mi batería con `SIGRID_API_*` ficticias (`test_f025`, `test_f054_*`, `test_f149`, `test_f147_*` y `test_f006_{formato,publicacion,docs}`) da **566 passed, 0 failed** (662 s) |
| 2 · r18 | `57576e2`: `>= 94`, y conserva la búsqueda de `# version 94 (F-054, ` |
| 3 · r16 | `84f2776`: busca las entradas de F-054 en toda la historia y exige `[41_760]`. Tampoco depende ya de `PRESUPUESTO_MAX` |
| 4 · `current.md` | `369ec0e`: T13 (4 pasos) y T14 con sus órdenes. Comprobé en `mcp-bbdd` que `estado_servidor` llama a `recargar_diccionario()` (`interface_adapters/mcp/servidor.py:354`): «fuerza la recarga» es cierto. El informe dice lo mismo |
| 5 · Sin acentos | `85c4579`: la ficha de `nombres` en `_meta.yaml` dice «SIN ACENTOS», con ejemplo, y hay un test nuevo que vigila que ningún nombre lleve tilde y que la ficha lo diga |
| 6 · Docstring | `08dc8bd`: describe el import diferido (`TYPE_CHECKING` y `_error`); ningún cambio de código |

**Fuera de esos puntos no se ha colado nada.** El delta son 8 ficheros: los 5 de tests, la ficha de
`_meta.yaml`, la docstring y `progress/`. No hay ningún cambio de código de producción, y ninguna firma
ni alcance de lo aprobado cambia. Repetí, sobre `88562f7`, dos comprobaciones:
- la medida del contexto: 8.403 + 22.134 + 10.298 = 40.835, sin cambios (la ficha de una columna no
  paga contexto);
- la literalidad de `09`: 41 de 41.

El árbol del worktree queda limpio.

**Nivel de rigor:** `estandar`, declarado en `features.json` (D1). Exige fase RED, cobertura de las
líneas cambiadas y campaña de mutación informativa (después de esta pasada; N/A por nivel aquí).

## Verificación hecha por el reviewer (worktree, sin `.env`, `SIGRID_API_*` ficticias)

- `pytest` de `test_f054_*`, `test_f149_*`, `test_f147_{presupuesto_contexto,contenido}`,
  `test_f025_contrato_cliente`, `test_f006_{formato,publicacion,docs}` y `test_estados`:
  **647 passed, 1 failed** (630 s). El fallo es el `test_f025` del cambio 1.
- **Literalidad (script propio, no el parser de los tests):** reconstruí el cuerpo de cada una de las
  41 secciones de `09` con los rótulos y los campos del YAML (`significado`, `sinonimos_texto`,
  `cuando`, `trampas` como viñetas) y lo comparé con el cuerpo de `09`, normalizando solo los espacios.
  Resultado: 41 de 41 idénticas, y los 41 títulos también. No falta ni sobra texto: lo que sobra en `09`
  (encabezado, índice) queda fuera de las secciones.
- **Tope del contexto (R16):** medí con `_medir` el diccionario de `95cbe1a` y el de `HEAD`. Reglas
  8.393 -> 8.403 (+10), enrutado 22.083 -> 22.134 (+51) y bloques 10.099 -> 10.298 (+199). En total,
  40.575 -> 40.835, **+260 exactos**, que es lo que sube el tope (41.500 -> 41.760). La única fila de
  `diccionario_contexto` que cambia es `convenciones.glosario` (R15).
- **Consultas de ejemplo:** las 24 citan objetos con ficha (R8), y las columnas con alias que usan
  existen en esas fichas (comprobación propia, offline). La ejecución en Azure es la del implementer y
  la repite R13 en T13.
- **azure-apps `7bbcf75`:** toca solo `datamart_seg_anual.md` (+1 línea: la fila de `_meta.glosario`).
  Sin push: `main` va 1 por delante de `origin`.
- **Secretos y datos personales:** barrido del diff sin hallazgos. «Juan Romero» sale solo en la
  cabecera y en `dueno` de `glosario.yaml`, que no se publican (`filas_glosario` no los lleva). R9
  vigila los correos y los teléfonos de lo publicado.

## Puntos que pidió juzgar el líder

- **Atadura (R5), real.** `_validar_caducidad` falla si la feature de `resuelve` no existe o está
  `done`. Lo aplica `test_f054_r5_el_glosario_real_no_apunta_a_features_cerradas_ni_inexistentes`,
  que lee `harness/features.json` de verdad. Hoy F-165 y F-177 están en `todo`, y ninguna discrepancia
  apunta a F-054. La nocturna no la aplica (`features=None`, el contenedor no lleva `harness/`), y la
  docstring lo dice.
- **Atómica.** El `DELETE` y el `executemany` del glosario van en el mismo `with connection()` que las
  otras cuatro tablas, y `test_f054_r11_el_glosario_va_en_la_misma_transaccion...` comprueba que hay una
  sola transacción, con el borrado antes de la inserción.
- **`check-diccionario` no escribe.** `explain_solo_lectura` emite `SET LOCAL statement_timeout = '30s'`
  y `SET LOCAL transaction_read_only = on` (las `sentencias_previas` de `check-unicidad`), luego
  `EXPLAIN` sin `ANALYZE` y siempre `ROLLBACK`. `fetch_glosario_publicado` solo hace `SELECT`. El
  autobootstrap de `connection()` ya existía antes y no es de esta feature.

## Checkpoints

- C1: pendiente de la puerta del líder sobre `88562f7` (condición del APPROVED). El rojo de la
  pasada 1 ya está corregido, y los demás ficheros del arnés existen.
- C2 `[x]`: una sola feature activa, la rama correcta y `current.md` de la sesión. Observación: F-054
  sigue `in_progress` en `features.json`; pasarla a `in_review` es cosa del líder.
- C3 `[x]`: el dominio (`glosario.py`) solo importa la biblioteca estándar y `diccionario.py` importa
  `glosario.py` (dominio -> dominio). Primera línea con la ruta en los 9 ficheros nuevos, sin `print`,
  sin TODO y sin secretos. La semántica de Sigrid está respetada (D4: «incurrido» frente a documental,
  «Imp+Coe»).
- C3 bis N/A: no entra ningún documento de fuera (`09` entró en `9fa8d6d`, el commit de spec). C3 ter `[x]`: las atribuciones llevan fecha y origen (D7, D8 y las mediciones del 2026-12-16 y del
  2026-12-23). Lo que no está resuelto va `NEGOCIO` o `pendiente_negocio`.
- C3 quater `[x]`: solo el documento propio, en un commit aparte con su SHA en el informe, sin push, y
  coincide con la «Frontera» de la spec.
- C4 `[x]` (pasada 2):
  - R1-R13, R15-R18, R20-R24 y R26 tienen tests trazables (tabla abajo).
  - R14, R19 y R25 son MANUAL, y los tests unitarios no tocan ni la red ni la base.
  - Los dobles cuadran con el cliente real (`test_f025`).
  - Las MANUAL están en `current.md` con sus órdenes.
  - Los tests de versión y de tope usan «≥» o localizan su entrada.
  - El test adaptado de F-147 (`REESCRITAS`) queda acotado a dos pares cerrados.
- C4 bis:
  - `[x]` Fase RED con la salida real (T1, T5/T6 y T7, R21 incluida).
  - Cobertura pendiente (`PUERTA COBERTURA` de la puerta del líder); mutación N/A por nivel
    (informativa, después de esta pasada); `[x]` «Evidencias», con «Capa e2e» N/A.
- C4 ter N/A: no existe `harness/rutas_sensibles.json`.
- C5 `[ ]`: T13-T15 siguen abiertas, como se esperaba (T13 y T14 son MANUAL; T15, del líder). Hay un
  commit por tarea (T8 y T9 juntas, declarado). El árbol del worktree está limpio.

## Desviaciones (fila a fila)

| Fila | Juicio |
|---|---|
| R22 (8, 13 -> `NEGOCIO`; 17 -> `con_nota`) | **Aceptable y coherente**. La tabla del §7 decía «resuelve: esta feature (D4)», que no es un `resuelve` válido: con R5, que el humano aprobó en D6, la puerta se pondría en rojo al cerrar F-054. 8 y 13 están en las «Preguntas» del §8 (directo/COMINST, incurrido sin los proporcionales), y en 17, con D4 aplicado, el dato y los textos ya coinciden. **Pero cambia lo que se publica y la lista para Juan** (pasa de 2 a 4 términos `NEGOCIO`): que el líder lo ponga en el resumen al humano. En `estandar` no bloquea |
| R21 («empieza por») | Aceptable, sin OK. R21 no obliga a que el título esté en `nombres`; es un test añadido, no rebaja nada |
| T4/T11, T8/T9 | Aceptable: es orden de trabajo y no cambia ningún resultado |
| R23 (alcance de la guarda) | Aceptable. Los literales de Negocio los protege R21, y `facturado_origen` sí es lo facturado |
| Tests de F-006/F-147 y la enmienda de F-006 | Aceptables: son contadores del contrato y la pregunta reescrita, acotada |
| Cifras de oct/dic-2026 | Aceptable: van fechadas (2026-12-23) |

Toda fila trae el test que la fija o un N/A con motivo. Cruce del diff con el §4: no hay ningún fichero
sin prever ni sin fila.

## Cobertura requisito -> test

| R | Test(s) |
|---|---|
| R1-R2 | `test_f054_r1_*` (6) y `test_f054_r2_*` (9), con `..._publicar_con_glosario_ilegible_falla_sin_conexion` |
| R3-R9 | `test_f054_r3_*` a `test_f054_r9_*` (`test_f054_validacion.py`), `test_f149_caza_una_fuera_mcp_citada_en_el_glosario` |
| R10-R13 | `test_f054_r10_*` (DDL), `r11_*` (transacción y escritas), `r12_*` (orden y JSON estable) y `r13_*` (comparar, parámetros, EXPLAIN y CLI) |
| R15-R18 | `test_f054_r15_*`, `r16_*`, `r17_*` y `r18_*` (`test_f054_contexto.py`) |
| R20-R24, R26 | `test_f054_r20_*` a `r24_*` y `r26_*` (`test_f054_contenido.py`), con R21 ×41 y R22 por id |
| R14, R19, R25 | MANUAL (T13, T14) |

## Pasada 1: lo pedido (los cuatro cambios y las dos observaciones; todo resuelto en la pasada 2)

1. Los dobles de `explain_solo_lectura` (`test_f006_comandos.py:92` y `test_f054_publicacion.py:507`)
   usaban `sql` y el cliente real usa `sql_text`: `test_f025_ningun_doble_acepta_llamadas...` en rojo.
2. `test_f054_r18`: `version == 94` tenía que ser `>= 94`.
3. `test_f054_r16`: «entrada de F-054 en cabeza» tenía que buscarse donde esté y fijar 41.760.
4. `current.md` no listaba T13 ni T14 con sus órdenes, y «reiniciar `mcp-bbdd`» chocaba con lo
   observado el 2026-12-23.
- Observaciones: los `nombres` van sin acentos y nada lo decía; la docstring de `glosario.py` negaba el
  import diferido de `diccionario.py`.
- **Automejora (propuesta, no aplicada):** que `implementer.md` mande pasar
  `tests/test_f025_contrato_cliente.py` (30 s, sin `.env`) si el diff toca un doble de `PostgresClient`.
