<!-- progress/mutacion_F-054.md -->
# F-054 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-054 --base main --workers 1 --con-seleccion` el 2026-12-24 19:56.

## Alcance

Origen del diff: **rama** (`b705774014911bbdbc23f0eb1b2a3a684a1446f6` .. `tmp/puerta-f054`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/domain/diccionario.py` | 22 | 1 |
| `etl_sigrid/domain/glosario.py` | 472 | 95 |
| `etl_sigrid/infrastructure/diccionario/cargador_yaml.py` | 198 | 29 |
| `etl_sigrid/infrastructure/postgres/diccionario_sql.py` | 135 | 23 |
| `etl_sigrid/infrastructure/postgres/postgres_client.py` | 54 | 8 |
| `main.py` | 66 | 17 |
| **Total** | **947** | **173** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 173 |
| Mutantes evaluados | 20 |
| Muertos | 17 |
| Supervivientes | 0 (0 podados sin ejecutar, 0 medidos) |
| Timeouts | 3 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: campaña en serie, el reloj ya midió a cada mutante a solas |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 26099.4 s |
| SHA de HEAD medido | `b0c53503617ca5e8694d7bca69e7cb26c71da221` |
| Línea base (s) — `.` | 3149.7 |
| Media por mutante evaluado (s) | 1305.0 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 173 generados → 99 candidatos, uno por línea |
| Muestreo | sí — 20 de 99 candidatos, semilla `20260820`, nivel `estandar`; tope: tope fijo del nivel `estandar` |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `b0c53503617ca5e8694d7bca69e7cb26c71da221` |
| Medición del mapa (s) | `.`: 10266.1 |
| Tests en la suite | `.`: 16407 |
| Tamaño medio del subconjunto | 48.5 tests (17 mutantes) |
| Revalidados con la suite entera | 1 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 2257.2 (4 mutantes) |
| Tests del arnés excluidos | 104 ficheros (manifiesto v1.18.0) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.
- La **línea base** se midió **sin los tests del arnés** que lista «Tests del arnés», con `--ignore`, igual que el mapa y cada juicio con la suite entera: su tiempo es el medido así, y el **timeout** por mutante se deriva de esa línea base. Esos tests no ejecutan código del proyecto y no pueden matar sus mutantes; `--con-tests-del-arnes` los vuelve a correr.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.

0 supervivientes en 20 → tasa real < 3/20 (15.0 %) al 95 % (regla del tres).

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `etl_sigrid/infrastructure/diccionario/cargador_yaml.py:361` | veracidad | timeout | timeout |
| `main.py:1101` | entero | timeout | timeout |
| `main.py:1120` | veracidad | timeout | timeout |

## Timeouts

Campaña sin repaso en serie: con un solo evaluador el reloj ya midió a cada mutante a solas, así que estos timeouts son suyos.

- `etl_sigrid/infrastructure/diccionario/cargador_yaml.py:361` [veracidad] return None if valor is None or not str(valor).strip() else _texto(valor) -> return None if not valor or not str(valor).strip() else _texto(valor)
- `main.py:1101` [entero] TIMEOUT_EXPLAIN_GLOSARIO_S = 30 -> TIMEOUT_EXPLAIN_GLOSARIO_S = 31
- `main.py:1120` [veracidad] if publicadas is None: -> if not publicadas:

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

