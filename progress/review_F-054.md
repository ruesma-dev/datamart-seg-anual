<!-- progress/review_F-054.md -->
Revisión completa (pasada 1, principal): `95cbe1a..3c7f750`

# F-054 · Review · Glosario de negocio para la IA (`_meta.glosario`)

**Veredicto: CHANGES_REQUESTED.** El trabajo de fondo está bien. Los textos de Negocio son literales,
R5 ata las discrepancias de verdad, la publicación es atómica, `check-diccionario` no escribe y el tope
sube lo medido. Pero la suite tiene un rojo propio que no necesita `.env`
(`test_f025_ningun_doble_acepta_llamadas_que_el_cliente_real_rechazaria`), y dos tests de F-054 se
pondrán en rojo con la siguiente feature que suba la versión o el tope (F-165 y F-177 ya lo harán).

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

- C1 `[ ]`: la puerta completa la está pasando el líder en `tmp/puerta-f054`. No la he visto, y además
  hay un rojo reproducido (cambio 1). Los demás ficheros del arnés existen.
- C2 `[x]`: una sola feature activa, la rama correcta y `current.md` de la sesión. Observación: F-054
  sigue `in_progress` en `features.json`; pasarla a `in_review` es cosa del líder.
- C3 `[x]`: el dominio (`glosario.py`) solo importa la biblioteca estándar y `diccionario.py` importa
  `glosario.py` (dominio -> dominio). Primera línea con la ruta en los 9 ficheros nuevos, sin `print`,
  sin TODO y sin secretos. La semántica de Sigrid está respetada (D4: «incurrido» frente a documental,
  «Imp+Coe»).
- C3 bis N/A: no entra ningún documento de fuera (`09` entró en `9fa8d6d`, el commit de spec).
- C3 ter `[x]`: las atribuciones llevan fecha y origen (D7, D8 y las mediciones del 2026-12-16 y del
  2026-12-23). Lo que no está resuelto va `NEGOCIO` o `pendiente_negocio`.
- C3 quater `[x]`: solo el documento propio, en un commit aparte con su SHA en el informe, sin push, y
  coincide con la «Frontera» de la spec.
- C4 `[ ]`:
  - `[x]` R1-R13, R15-R18, R20-R24 y R26 tienen tests trazables (tabla abajo).
  - `[x]` R14, R19 y R25 son MANUAL.
  - `[x]` Los tests unitarios no tocan ni la red ni la base.
  - `[ ]` **Dobles:** los dos dobles nuevos de `explain_solo_lectura` no cuadran con el cliente real
    (cambio 1).
  - `[ ]` **Las MANUAL no están en `current.md` con su orden exacta:** están solo en el informe
    (cambio 4).
  - `[ ]` **Tests de versión:** `== 94` y «entrada en cabeza» no siguen la regla «≥ versión» (cambios
    2 y 3).
  - `[x]` El test adaptado de F-147 (`REESCRITAS`) queda acotado a dos pares cerrados, y C4 lo admite.
- C4 bis:
  - `[x]` Fase RED con la salida real (T1, T5/T6 y T7, R21 incluida).
  - Cobertura pendiente: la da la línea `PUERTA COBERTURA` de la puerta del líder.
  - Mutación N/A por nivel: es informativa y va después de esta pasada.
  - `[x]` «Evidencias» trae la fila «Capa e2e» N/A (no hay requisitos e2e).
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

## Cambios requeridos

1. **`tests/test_f006_comandos.py:92` y `tests/test_f054_publicacion.py:507`:** el doble declara
   `explain_solo_lectura(self, sql, timeout_s=30)` y el cliente real
   `explain_solo_lectura(self, sql_text, timeout_s=30)`. Hay que renombrar `sql` a `sql_text`. Hoy falla
   `tests/test_f025_contrato_cliente.py::test_f025_ningun_doble_acepta_llamadas_que_el_cliente_real_rechazaria`
   («el posicional 0 se llama 'sql' y en el cliente real 'sql_text'»), y es un rojo sin `.env`: la
   puerta del líder lo verá igual.
2. **`tests/test_f054_contexto.py:113`:** `_global()["version"] == 94` se rompe con la v95 de la
   siguiente feature. Hay que usar `>= 94`, como el resto del repositorio (`test_f037`, `test_f040`,
   `test_f127`...), y conservar la búsqueda de la entrada `# version 94 (F-054, `.
3. **`tests/test_f054_contexto.py:66-74`:** «la entrada de F-054 en cabeza» y su cifra igual a
   `PRESUPUESTO_MAX` se rompen en cuanto otra feature añada su entrada a la historia del tope. Hay que
   buscar la entrada de F-054 donde esté (como `test_f172_diccionario.py:229`) y fijar su cifra, 41.760.
4. **`progress/current.md`:** C4 pide ahí las verificaciones MANUAL con su orden exacta. Hay que copiar,
   o resumir con sus comandos, la T13 (`python main.py check-diccionario` con código 0 y
   `has_table_privilege` con los cinco grupos) y la T14 (las tres preguntas de R25). De paso, el paso 2
   de la T13 del informe («reiniciar `mcp-bbdd`, que guarda el diccionario en caché hasta reiniciarse»)
   choca con lo observado el 2026-12-23 (`current.md`: «sin reinicio: `mcp-bbdd` recarga solo»). Mejor
   escribir: «comprobar con `estado_servidor()` que da la v94; si no, reiniciar».

## Observaciones (no bloquean)

- **Búsqueda con acentos.** Los 214 `nombres` van sin acentos («prevision», «planificacion»). Ni el
  servidor MCP normaliza (no hay `unaccent` en `mcp-bbdd`), así que `nombres ILIKE '%previsión%'` no
  encuentra nada. Sale barato decir «sin acentos» en la ficha de la columna `nombres` de `_meta.yaml`,
  que no paga contexto. Las tres preguntas de R25 no tropiezan con esto.
- **`glosario.py`:** la docstring dice que no importa `diccionario.py` en ejecución, pero `_error` lo
  importa de forma diferida para crear `ErrorValidacion`. Funciona, pero hay que corregir la frase.
- **`explain_solo_lectura`:** abre una conexión por consulta (24). Para una orden manual vale.

## Propuesta de automejora (para el humano, no aplicada)

- `implementer.md`: antes de entregar, que el implementer pase siempre `tests/test_f025_contrato_cliente.py`
  si su diff toca un doble de `PostgresClient`. Es barato (30 s), no necesita `.env` y caza justo esto.
