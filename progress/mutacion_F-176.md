<!-- <scratchpad>/mutacion_F-176_oficial.md -->
# F-176 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-176 --base main --workers 1 --con-seleccion` el 2026-12-17 10:01.

> ## ⚠ CAMPAÑA NO VÁLIDA
>
> La línea base estaba VERDE al empezar y ROJA al terminar en . (tests/test_f019_plugin.py::test_f019_r1_mide_el_mapa_con_el_sha_de_head, tests/test_f019_plugin.py::test_f019_r2_nodeids_de_pytest_relativos_al_lanzamiento, tests/test_f019_plugin.py::test_f019_r2_lo_que_corre_fuera_de_un_test_es_contexto_vacio, tests/test_f019_plugin.py::test_f019_r3_una_linea_solo_de_subproceso_queda_con_contexto_vacio, tests/test_f019_plugin.py::test_f019_r3_una_linea_nunca_ejecutada_no_esta, tests/test_f019_plugin.py::test_f019_r4_una_copia_en_un_temporal_cuenta_sin_test). La base se rompió durante la campaña, así que los mutantes contados como «muertos» pueden no estarlo: estos números NO valen para cerrar una feature. Arregla la suite y repite la campaña.
>
> **No cierres la feature con estos números.** Arregla la línea base y repite la campaña.

## Alcance

Origen del diff: **rama** (`bf8eb0ad94e146568879d90b4abd8f015892fa1d` .. `tmp/puerta-F-176`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/application/steps/build_tesoreria_step.py` | 28 | 0 — sin mutantes |
| `etl_sigrid/domain/efecto_procesos.py` | 76 | 4 |
| `main.py` | 5 | 0 — sin mutantes |
| **Total** | **109** | **4** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 4 |
| Mutantes evaluados | 3 |
| Muertos | 3 |
| Supervivientes | 0 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 25849.0 s |
| SHA de HEAD medido | `9c9ff643c3fdae668b966ea0c40a05fc7b1cbaef` |
| Línea base (s) — `.` | 4136.4 |
| Media por mutante evaluado (s) | 8616.3 |
| Timeout efectivo por mutante (s) | 14400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 14400 |
| Workers | 1 |
| Un mutante por línea | sí — 4 generados → 3 candidatos, uno por línea |
| Muestreo | no: campaña completa (3 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | degradada — `.`: la suite bajo coverage no salió verde (código 1) |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 3423.5 (3 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `etl_sigrid/application/steps/build_tesoreria_step.py` — 28 líneas en alcance, 0 mutantes

#### Declaración (líder, 2026-12-17)

> Docstring, comentarios y dos `_SubStep(...)` de literales: sin operador que mutar. Control del reviewer: 31 mutantes sobre el fichero entero (el generador funciona). Lo cubren `test_f037_paso` (lista exacta de `SUB_PASOS`) y el test de R8 de `test_f176_sql`.

### `main.py` — 5 líneas en alcance, 0 mutantes

#### Declaración (líder, 2026-12-17)

> Texto de la ayuda de `build-tesoreria` (cadenas de `click`): sin operador que mutar. Control del reviewer: 1348 mutantes sobre el fichero entero.


## Nota del líder (2026-12-17)

Campaña oficial de T12 (nivel `critico`), con un worker, sobre `9c9ff64` (rama temporal
`tmp/puerta-F-176` en el checkout principal con `.env`), lanzada separada de la sesión. El alcance
lo calcula el diff de la rama, no `--ficheros`: los mutantes caen en líneas de F-176. De las 109
líneas de producción, el generador saca **3 mutantes** (todos en `domain/efecto_procesos.py`); el
resto son SQL, literales de `SUB_PASOS`, docstrings y la ayuda de `main.py`. Resultado: **3/3 muertos,
0 supervivientes, 0 timeouts**, pero la herramienta marca la campaña **NO VÁLIDA** (código 3).

- **Por qué no es válida.** La línea base salió verde al empezar (4136,4 s) y roja al terminar en seis
  tests de `tests/test_f019_plugin.py` (el plugin del mapa de cobertura del propio arnés). Esos tests
  lanzan un `pytest` hijo con un tope de 240 s. Repetidos solos a las 10:05 con la máquina en reposo:
  **17 passed y 1 failed**, y el que falla es otro (`test_f019_r2_el_plugin_sin_coverage_no_hace_nada`,
  `TimeoutExpired` a los 240 s). Es un fallo de tiempo del arnés, no de F-176: ni F-176 toca
  `harness/` ni esos tests leen nada de la feature. Es también la causa probable de que el mapa
  degradara (código 1), como en F-166: sin mapa, cada mutante se juzgó con la suite entera.
- **Los tres muertos, reproducidos a mano sobre una base verde** (`tests/test_f176_dominio.py`: 17
  passed sin mutar), en el checkout principal y restaurando el fichero después (sin diff):

  | Mutante | Resultado |
  |---|---|
  | l. 68 `if restringido is None:` → `if not restringido:` | 3 failed, 14 passed |
  | l. 70 `if not isinstance(restringido, bool):` → `if isinstance(restringido, bool):` | 11 failed, 6 passed |
  | l. 74 `if restringido:` → `if not restringido:` | 3 failed, 14 passed |

- **El SQL** (`03b`, `03c`, `00_setup.sql`) no lo muta la herramienta: el reviewer hizo 33 mutantes a
  mano en una copia desechable (fuga y guarda, reglas de F-085, paso, setup y dominio), **33/33
  muertos**, más 4 de orden (RM7), todos muertos (`progress/review_F-176.md`).
- **Puerta completa** sobre `9c9ff64`: 15228 passed, 2763 skipped, cobertura 14/14 (100 %), exit 0.
  El primer intento cayó en `test_f059_r9` (reloj, ya conocido) y se repitió entero.
- **Decisión del humano pendiente**: aceptar esta evidencia (3/3 reproducidos en verde + 33/33 del SQL)
  o repetir la campaña (unas 7 h, con el riesgo de que los tests de tiempo de F-019 vuelvan a caer).
  Propuesta de automejora: que los tests de `test_f019_plugin.py` y `test_f059_r9` no dependan del
  reloj de una máquina cargada.

**Aceptación del humano (2026-12-17):** OK a la PARADA 2, que acepta esta evidencia (3/3 reproducidos en verde + 33/33 del SQL) sin repetir la campaña.
