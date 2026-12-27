<!-- progress/mutacion_F-177.md -->
# F-177 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-177 --base main --workers 1 --con-seleccion` el 2026-12-26 13:25.

## Lectura de esta campaña (añadido por el implementer el 2026-12-27)

**La campaña no dio ningún veredicto.** Los 7 mutantes evaluados acabaron en
timeout: se lanzó con `--timeout 2400` y la suite sin mutar tarda 3.004,5 s, así
que ningún mutante pudo terminar. Fue un error de lanzamiento, no una propiedad
del código. Por eso **la frase de «Supervivientes» de más abajo («Ninguno: cada
mutación aplicada la cazó al menos un test») no vale**: la escribe la herramienta
cuando no hay supervivientes, y aquí no los hay porque no se juzgó ninguno. Las
cifras de la herramienta (Alcance, Totales, Timeouts) se dejan tal cual.

### Juicio directo, uno a uno

En lugar de la campaña, cada mutante se juzgó a mano: el mutante se aplica a una
copia desechable del árbol de `cd957c68`, se corre `tests/test_f177_dominio.py`
y se restaura el fichero. Lo hizo el líder el 2026-12-26 y lo repitió el
implementer el 2026-12-27 en una copia suya. Salió lo mismo las dos veces. La
base salió verde antes y después: 72 passed.

| Fichero:línea | Mutación | Veredicto | Resultado | Tests que caen (funciones) |
|---|---|---|---|---|
| `etl_sigrid/domain/clase_albaran.py:48` | `(referencia or "")` → `(referencia and "")` | muerto | 44 failed, 28 passed | `test_f177_r1_la_clase_de_cada_referencia`, `test_f177_r1_la_marca_en_cualquier_posicion`, `test_f177_r1_los_falsos_positivos_conocidos_son_prevision`, `test_f177_r2_las_dos_marcas_dan_reimputacion`, `test_f177_r2_los_espacios_alrededor_no_cambian_la_clase`, `test_f177_r2_sin_referencia_es_normal` |
| `etl_sigrid/domain/clase_albaran.py:49` | `MARCA_REIMPUTACION in r` → `not in r` | muerto | 59 failed, 13 passed | las mismas 6 funciones que la línea 48 |
| `etl_sigrid/domain/clase_albaran.py:51` | `MARCA_PREVISION in r` → `not in r` | muerto | 45 failed, 27 passed | las mismas 6 funciones que la línea 48 |
| `etl_sigrid/domain/proyeccion_caja.py:468` | `if clase not in posiciones` → `if clase in posiciones` | muerto | 10 failed, 62 passed | `test_f177_r14_conserva_la_posicion_de_cada_linea`, `_el_caso_del_proveedor_a_de_r20`, `_la_reimputacion_siempre_da_cero`, `_no_modifica_la_entrada`, `_none_y_cero_dan_cero`, `_propiedad_cada_clase_es_su_neto_fifo`, `_propiedad_la_normal_no_depende_de_las_demas`, `_una_clase_desconocida_falla`, `_una_sola_clase_normal_es_neto_fifo`, `_una_sola_clase_prevision_es_neto_fifo` |
| `etl_sigrid/domain/proyeccion_caja.py:471` | `[_CERO] * len(lineas)` → `[_CERO] // len(lineas)` | muerto | 10 failed, 62 passed | las 10 de la línea 468, cambiando `_una_clase_desconocida_falla` por `test_f177_r14_lista_vacia` |
| `etl_sigrid/domain/proyeccion_caja.py:473` | `clase == _CLASE_REIMPUTACION` → `!=` | muerto | 6 failed, 66 passed | `test_f177_r14_conserva_la_posicion_de_cada_linea`, `_el_caso_del_proveedor_a_de_r20`, `_la_reimputacion_siempre_da_cero`, `_none_y_cero_dan_cero`, `_propiedad_cada_clase_es_su_neto_fifo`, `_una_sola_clase_normal_es_neto_fifo` |
| `etl_sigrid/domain/proyeccion_caja.py:475` | `zip(..., strict=True)` → `strict=False` | **sobrevive, equivalente** | 72 passed | ninguno: `neto_fifo` devuelve siempre un resto por cada línea de entrada, así que las dos secuencias del `zip` miden lo mismo y `strict` nunca llega a comprobar nada |

En los tests con parámetros, los «failed» cuentan casos. La última columna da
las funciones distintas. El prefijo `_…` abrevia `test_f177_r14…`.

### Cómo repetirlo (sin el script temporal)

1. Una copia desechable fuera del worktree:
   `git archive cd957c68 | tar -x -C <carpeta-temporal>`.
2. En la copia, la base:
   `<python-del-venv> -B -m pytest tests/test_f177_dominio.py -q -p no:cacheprovider -rf --tb=no`
   (72 passed). El intérprete va con la ruta completa del `.venv` del proyecto: el
   2026-12-27, un `python` a secas lanzado desde un script salió con código 1 y
   sin resumen, incluso sin mutar nada.
3. Por cada fila de la tabla, se sustituye en esa línea el texto de «Mutación».
   Debe aparecer una sola vez en la línea. Después se repite el comando del paso
   2, se anotan las líneas `FAILED` y se restaura el fichero original.
4. Al final, la base otra vez: 72 passed. Después se borra la copia.

Son segundos por mutante. No hace falta la suite entera: los tests que matan a
estos mutantes están todos en `tests/test_f177_dominio.py`, y ese fichero no
necesita `.env`, red ni base de datos.

### Aceptaciones del humano (2026-12-27)

El humano contestó «Ok» a una pregunta expresa que incluía las tres cosas:

- (a) la comprobación a mano sustituye a la campaña, como en F-176;
- (b) el mutante de `proyeccion_caja.py:475` (`strict=False`) es equivalente;
- (c) el mutante M4 del SQL (`tesoreria/09_albaranes_pendientes.sql:119`, el
  filtro `x.clase <> 'REIMPUTACION'`) es equivalente en el contenido de las
  tablas, sabiendo que solo lo detecta un test que lee el texto del SQL. Está en
  «Mutantes del SQL a mano» de `progress/impl_F-177.md`.

## Alcance

Origen del diff: **rama** (`8c172123f9c28b0061ab6cfa59a3a69aba9a1963` .. `tmp/puerta-f177`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/application/steps/build_stg_step.py` | 11 | 0 — sin mutantes |
| `etl_sigrid/application/steps/build_tesoreria_step.py` | 4 | 0 — sin mutantes |
| `etl_sigrid/domain/clase_albaran.py` | 53 | 3 |
| `etl_sigrid/domain/proyeccion_caja.py` | 30 | 5 |
| `main.py` | 5 | 0 — sin mutantes |
| **Total** | **103** | **8** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 8 |
| Mutantes evaluados | 7 |
| Muertos | 0 |
| Supervivientes | 0 (todos medidos: sin mapa no se poda) |
| Timeouts | 7 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: campaña en serie, el reloj ya midió a cada mutante a solas |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 31823.2 s |
| SHA de HEAD medido | `cd957c686bf08c82fd4bfcda3155f0618c2dc0ab` |
| Línea base (s) — `.` | 3004.5 |
| Media por mutante evaluado (s) | 4546.2 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 8 generados → 7 candidatos, uno por línea |
| Muestreo | no: campaña completa (7 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | degradada — `.`: la medición del mapa expiró a los 12000 s |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 2401.5 (7 mutantes) |
| Tests del arnés excluidos | 104 ficheros (manifiesto v1.18.0) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.
- La **línea base** se midió **sin los tests del arnés** que lista «Tests del arnés», con `--ignore`, igual que el mapa y cada juicio con la suite entera: su tiempo es el medido así, y el **timeout** por mutante se deriva de esa línea base. Esos tests no ejecutan código del proyecto y no pueden matar sus mutantes; `--con-tests-del-arnes` los vuelve a correr.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `etl_sigrid/domain/clase_albaran.py:48` | logico | timeout | timeout |
| `etl_sigrid/domain/clase_albaran.py:49` | comparacion | timeout | timeout |
| `etl_sigrid/domain/clase_albaran.py:51` | comparacion | timeout | timeout |
| `etl_sigrid/domain/proyeccion_caja.py:468` | comparacion | timeout | timeout |
| `etl_sigrid/domain/proyeccion_caja.py:471` | aritmetico | timeout | timeout |
| `etl_sigrid/domain/proyeccion_caja.py:473` | comparacion | timeout | timeout |
| `etl_sigrid/domain/proyeccion_caja.py:475` | booleano | timeout | timeout |

## Timeouts

Campaña sin repaso en serie: con un solo evaluador el reloj ya midió a cada mutante a solas, así que estos timeouts son suyos.

- `etl_sigrid/domain/clase_albaran.py:48` [logico] r = (referencia or "").upper() -> r = (referencia and "").upper()
- `etl_sigrid/domain/clase_albaran.py:49` [comparacion] if MARCA_REIMPUTACION in r: -> if MARCA_REIMPUTACION not in r:
- `etl_sigrid/domain/clase_albaran.py:51` [comparacion] if MARCA_PREVISION in r: -> if MARCA_PREVISION not in r:
- `etl_sigrid/domain/proyeccion_caja.py:468` [comparacion] if clase not in posiciones: -> if clase in posiciones:
- `etl_sigrid/domain/proyeccion_caja.py:471` [aritmetico] restos = [_CERO] * len(lineas) -> restos = [_CERO] // len(lineas)
- `etl_sigrid/domain/proyeccion_caja.py:473` [comparacion] if clase == _CLASE_REIMPUTACION: -> if clase != _CLASE_REIMPUTACION:
- `etl_sigrid/domain/proyeccion_caja.py:475` [booleano] for i, resto in zip(suyas, neto_fifo([lineas[i][1] for i in suyas]), strict=True): -> for i, resto in zip(suyas, neto_fifo([lineas[i][1] for i in suyas]), strict=False):

## Tests del arnés

Excluidos de esta campaña (104): están en el manifiesto de la v1.18.0, su contenido es el de esa versión y no importan nada del alcance. `--con-tests-del-arnes` los vuelve a correr.

- `tests/test_alcance_excluidos.py`
- `tests/test_alcance_por_servicio.py`
- `tests/test_backlog_md.py`
- `tests/test_base_de_la_puerta.py`
- `tests/test_cache_suites.py`
- `tests/test_cache_suites_init_sh.py`
- `tests/test_documentos_del_arnes.py`
- `tests/test_estados.py`
- `tests/test_f004_settings.py`
- `tests/test_f013_campania.py`
- `tests/test_f013_informe.py`
- `tests/test_f013_lectura.py`
- `tests/test_f013_precios.py`
- `tests/test_f013_textos.py`
- `tests/test_f019_informe.py`
- `tests/test_f019_mapa.py`
- `tests/test_f019_paralelo.py`
- `tests/test_f019_plugin.py`
- `tests/test_f019_plugin_en_proceso.py`
- `tests/test_f019_por_defecto.py`
- `tests/test_f019_prueba_de_verdad.py`
- `tests/test_f019_seleccion.py`
- `tests/test_f019_supervivientes.py`
- `tests/test_f019_tiempos.py`
- `tests/test_f023_bytecode.py`
- `tests/test_f023_estado.py`
- `tests/test_f023_no_versionados.py`
- `tests/test_f023_textos.py`
- `tests/test_f023_veredicto.py`
- `tests/test_f026_compila_el_payload.py`
- `tests/test_f026_informe.py`
- `tests/test_f026_operadores.py`
- `tests/test_f026_textos.py`
- `tests/test_f028_cache_de_suites.py`
- `tests/test_f028_reviewer_sin_cache.py`
- `tests/test_f040_carril.py`
- `tests/test_f040_cobertura.py`
- `tests/test_f040_init_sh.py`
- `tests/test_f040_niveles.py`
- `tests/test_f040_textos.py`
- `tests/test_f041_textos.py`
- `tests/test_f058_cobertura.py`
- `tests/test_f058_incremental.py`
- `tests/test_f058_informe.py`
- `tests/test_f058_regla.py`
- `tests/test_f058_textos.py`
- `tests/test_f059_ejecucion.py`
- `tests/test_f059_estado.py`
- `tests/test_f059_plantillas.py`
- `tests/test_f059_rigor.py`
- `tests/test_f059_servicios_e2e.py`
- `tests/test_f059_textos.py`
- `tests/test_f063_capa_local.py`
- `tests/test_f063_init_sh.py`
- `tests/test_f063_textos.py`
- `tests/test_f069_base_roja.py`
- `tests/test_f069_paralela.py`
- `tests/test_f069_pytest_real.py`
- `tests/test_f069_textos.py`
- `tests/test_f070_compatibilidad.py`
- `tests/test_f070_modelo_y_esfuerzo.py`
- `tests/test_f070_textos.py`
- `tests/test_f072_salida_corta.py`
- `tests/test_f072_textos.py`
- `tests/test_f080_exclusion.py`
- `tests/test_f080_manifiesto.py`
- `tests/test_f080_prueba_de_verdad.py`
- `tests/test_f080_textos.py`
- `tests/test_f081_campania.py`
- `tests/test_f081_estado.py`
- `tests/test_f081_evidencia.py`
- `tests/test_f081_incremental.py`
- `tests/test_f081_informe.py`
- `tests/test_f081_prueba_de_verdad.py`
- `tests/test_f081_sorteo.py`
- `tests/test_f081_textos.py`
- `tests/test_f082_declaracion.py`
- `tests/test_f082_deteccion.py`
- `tests/test_f082_estado.py`
- `tests/test_f082_textos.py`
- `tests/test_f083_textos.py`
- `tests/test_f086_init_sh.py`
- `tests/test_f086_modelos.py`
- `tests/test_f086_textos.py`
- `tests/test_init_sh_estados.py`
- `tests/test_mutacion_alcance_por_ficheros.py`
- `tests/test_mutacion_dimensionado.py`
- `tests/test_mutacion_ejecutor_raiz.py`
- `tests/test_mutacion_env_al_worktree.py`
- `tests/test_mutacion_filas_de_reloj.py`
- `tests/test_mutacion_honestidad.py`
- `tests/test_mutacion_huecos.py`
- `tests/test_mutacion_informe.py`
- `tests/test_mutacion_informe_base.py`
- `tests/test_mutacion_informe_repaso.py`
- `tests/test_mutacion_informe_trazabilidad.py`
- `tests/test_mutacion_linea_base.py`
- `tests/test_mutacion_muestreo_por_nivel.py`
- `tests/test_mutacion_operadores.py`
- `tests/test_mutacion_prueba_de_verdad.py`
- `tests/test_mutacion_repaso_timeouts.py`
- `tests/test_mutacion_sin_bytecode.py`
- `tests/test_servicios_dependencias.py`
- `tests/test_tamano.py`

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `etl_sigrid/application/steps/build_stg_step.py` — 11 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: de las 11 líneas, 6 son
> docstring (la lista de sub-pasos, que añade el 11 y el 12 de F-168, que
> faltaban, y el 13 de F-177) y 4 son comentario. La única línea con código es
> `_SubStep("clase_albaran", "13_clase_albaran.sql")`, el último elemento de
> una lista literal, y el generador no saca mutantes de ella. Lo que hay que
> fijar es que exista, su nombre, su fichero y su posición. Lo fijan
> `test_f177_r3_el_sub_paso_va_detras_de_partida_texto_y_es_el_ultimo` y
> `test_f177_r3_fuera_de_los_dos_sellos` (`tests/test_f177_sql.py`),
> `test_f168_los_sub_pasos_de_stg_van_detras_de_master_versiones`
> (`tests/test_f168_sql.py`), y los órdenes de sub-pasos de
> `tests/test_f157_step.py` (`test_f157_r12_va_despues_de_plan_mensual_y_es_el_ultimo`)
> y `tests/test_f161_sql.py`.

### `etl_sigrid/application/steps/build_tesoreria_step.py` — 4 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: las 4 líneas son
> docstring del módulo (la nota de F-177 en la entrada de
> `09_albaranes_pendientes.sql`) y no son código: no hay nada que mutar. El
> cambio de comportamiento está en el SQL, que la herramienta no muta. Lo
> juzgaron a mano M1-M5 y R1/R2 («Mutantes del SQL a mano» de
> `progress/impl_F-177.md`), con `tests/test_f177_sql.py` y
> `tests/test_f177_sandbox.py`.

### `main.py` — 5 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: 4 líneas son docstring
> del comando `inspect-albaranes-sin-facturar` (la ayuda de `--help`), y la
> quinta es la cadena literal de la cabecera de su salida. Ninguna tiene
> operadores que el generador mute. Las dos fija R13:
> `test_f177_r13_la_ayuda_lo_dice` y `test_f177_r13_la_cabecera_de_la_salida_lo_dice`
> (`tests/test_f177_diccionario.py`).

