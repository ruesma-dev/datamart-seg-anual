<!-- progress/mutacion_F-171.md -->
# F-171 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-171 --base main --workers 1 --con-seleccion` el 2026-11-27 09:09.

## Alcance

Origen del diff: **rama** (`dc4f4a4032196dbcd99ccbbe81912e3a06bacdd7` .. `feature/F-171-rol-administrativo-partes`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `config/settings.py` | 30 | 0 — sin mutantes |
| `etl_sigrid/application/steps/apply_grants_step.py` | 150 | 37 |
| `etl_sigrid/infrastructure/postgres/grants.py` | 119 | 9 |
| `etl_sigrid/infrastructure/postgres/postgres_client.py` | 109 | 7 |
| **Total** | **408** | **53** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 53 |
| Mutantes evaluados | 42 |
| Muertos | 42 |
| Supervivientes | 0 (0 podados sin ejecutar, 0 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 8235.6 s |
| SHA de HEAD medido | `006fc0fe805e8f055dc5dd2d5135ecd4d932d789` |
| Línea base (s) — `.` | 2461.8 |
| Media por mutante evaluado (s) | 196.1 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 53 generados → 42 candidatos, uno por línea |
| Muestreo | no: campaña completa (42 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `006fc0fe805e8f055dc5dd2d5135ecd4d932d789` |
| Medición del mapa (s) | `.`: 5288.0 |
| Tests en la suite | `.`: 16769 |
| Tamaño medio del subconjunto | 42.4 tests (42 mutantes) |
| Revalidados con la suite entera | 0 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | n/d |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `config/settings.py` — 30 líneas en alcance, 0 mutantes

#### Declaración (implementer)

> Solo declaraciones: dos constantes de cadena (`DEFAULT_PERFIL_ADMINISTRATIVO_GROUP` y `_LOGIN`), dos `Field` con esas constantes por defecto y sus `description`, y comentarios. No hay operador, comparación ni rama que mutar. Lo cubre `tests/test_f171_perfil_administrativo.py::test_f171_r1_defectos_del_perfil_administrativo` (de la fase RED de T1: `ImportError` de `DEFAULT_PERFIL_ADMINISTRATIVO_GROUP` y `AttributeError` de `perfil_administrativo_group`), que fija el valor de las dos constantes y el defecto de los dos campos.

## Análisis del implementer (pasada de campaña, 2026-11-27)

- **Orden lanzada**: `python -m harness.mutacion --feature F-171 --workers 1 --timeout 2400
  --con-seleccion --incremental`. Sin estado previo legible, hizo la campaña completa.
- **En serie, no en paralelo.** La paralela (`--workers 3`) se negó a arrancar: el árbol principal
  tiene `progress/mutacion_F-164.json` sin versionar, que no se toca. Lo que la tool ofrece para
  ese caso es `--workers 1`. En serie no hay falsos muertos de contención: cada mutante se juzgó a
  solas y cada muerto lo mató su propio subconjunto, verde antes de mutar. Por eso **no hace falta
  la reverificación en serie** de los muertos (punto 3 del líder): esta campaña ya lo es.
- **Dos intentos anteriores, sin validez:**
  1. Base ROJA al empezar: `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`, por carga de la
     máquina, con unas diez suites de otros proyectos a la vez. A solas pasa (1 passed, 37 s).
  2. Base VERDE al empezar y ROJA al terminar, por el mismo test. La tool la marcó NO VÁLIDA:
     41 muertos y 1 timeout, `apply_grants_step.py:350`.
- **Ese timeout era un hueco real**, no un mutante equivalente. Era el operador de comparación de
  `variable = "PG_PERFIL_RESTRINGIDO" if r is ROTULOS_ADMINISTRATIVO else r.variable`: su
  subconjunto no lo mató, y la suite entera agotó los 2400 s (la línea base va por 2354 s).
  - **Reproducido a mano**: con el mutante aplicado, las suites de F-171, F-156, F-141 y F-146 dan
    351 passed. Ningún test leía qué variable nombra el mensaje sin `_meta`.
  - **Cerrado con tests** (`006fc0f`): `test_f171_r4_sin_meta_para_en_seco` exige
    `PG_PERFIL_RESTRINGIDO_SCHEMAS no incluye _meta` (el administrativo no tiene variable propia,
    D9). El test nuevo `test_f171_r4_sin_meta_los_otros_perfiles_nombran_su_propia_variable` exige
    `PG_PERFIL_POSTVENTA_SCHEMAS` al postventa.
  - **RED con el mutante**: los dos caen, con
    `'PG_PERFIL_ADMINISTRATIVO_SCHEMAS no incluye _meta ...'` y
    `PG_PERFIL_RESTRINGIDO_SCHEMAS ... perfil postventa (F-156)`. Sin el mutante, 2 passed.
- **Resultado válido** (HEAD `006fc0f`):
  - 53 mutantes generados, 42 candidatos (uno por línea, campaña completa: ≤ 100);
  - **42 muertos, 0 supervivientes, 0 timeouts y 0 sin veredicto**, en 8235,6 s;
  - base verde al empezar y al terminar (2461,8 s).
- `config/settings.py` no tiene mutantes: queda declarado arriba.

