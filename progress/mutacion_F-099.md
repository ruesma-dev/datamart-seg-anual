<!-- <scratchpad>/mutacion_f099.log (campaña oficial abortada) + <scratchpad>/f099mut/res.json (reproducción a mano) -->
# F-099 · Campaña de mutación (T14)

Rigor `estandar`: la campaña es **informativa**, no bloquea el cierre.

## 1. Campaña oficial: abortada sin informe (código 3)

```
python -m harness.mutacion --feature F-099 --base main --rama tmp/puerta-F-099 --workers 1 --con-seleccion --timeout 14400
```

Lanzada el 2026-12-18 sobre `c7cf953` en el checkout principal. Midió el mapa
línea -> tests (18.316 tests, 9.345 s bajo coverage) y la LÍNEA BASE salió roja
SIN mutar nada en dos tests de reloj:

- `tests/test_f059_ejecucion.py::test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`
- `tests/test_f059_ejecucion.py::test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar`

El harness abortó sin escribir informe, como debe. Repetido solo y sin carga,
`tests/test_f059_ejecucion.py` da **98 passed** (88 s): es la fragilidad de
tiempos ya anotada (F-176 con `test_f019_plugin`), no F-099. El árbol principal
quedó limpio (`git status` sin cambios en los ficheros mutables).

## 2. Reproducción a mano (precedente F-176)

Para no pagar otras ~3 h con la misma base frágil, el líder reprodujo la campaña
con las MISMAS funciones del harness (`alcance_de_feature`, `generar_mutantes`,
`seleccionar`) y la misma regla y semilla del nivel, en el worktree de F-099
(`2b19c26`, cuyo código de producción es idéntico al de `c7cf953`: el commit
posterior solo toca un test y `progress/`).

- Alcance: 3 ficheros, 170 líneas de producción (`4a193fc..HEAD`).
- 35 mutantes generados → **16 candidatos** (uno por línea) ≤ tope 20 del nivel
  → se evalúan los 16, semilla `20260820`.
- Juez: los tests que importan el módulo mutado (`test_f099_diccionario`,
  `_dominio`, `_ingesta`, `_sandbox`, `_sql`), `pytest -x`. Base sin mutar:
  **141 passed, 19 skipped** (los de sandbox, que necesitan `.env`).

| # | Línea | Operador | Mutación | Veredicto | Lo mata |
|---|---|---|---|---|---|
| 1 | 32 | entero | `(-3, -4)` → `(-3, -5)` | muerto | `test_f099_constantes_del_diseno` |
| 2 | 41 | entero | `PROFUNDIDAD_MAXIMA = 51` | muerto | `test_f099_constantes_del_diseno` |
| 3 | 44 | entero | `TIPO_OBRA = 43` | muerto | `test_f099_constantes_del_diseno` |
| 4 | 67 | comparacion | `if cla is not None:` | **superviviente (equivalente)** | — |
| 5 | 78 | logico | `or` → `and` | muerto | `test_f099_r12_expediente_publicado` |
| 6 | 80 | entero | `expide > 1` | muerto | `test_f099_r12_expediente_publicado` |
| 7 | 101 | entero | `nivel = 2` | muerto | `test_f099_r13_a_50_niveles_aun_lo_encuentra` |
| 8 | 102 | veracidad | `while actual:` | **superviviente (equivalente)** | — |
| 9 | 103 | comparacion | `>` → `>=` | muerto | `test_f099_r13_a_50_niveles_aun_lo_encuentra` |
| 10 | 106 | veracidad | `if contrato:` | **superviviente (equivalente)** | — |
| 11 | 110 | entero | `nivel += 2` | muerto | `test_f099_r13_a_50_niveles_aun_lo_encuentra` |
| 12 | 116 | comparacion | `if res is not None:` | muerto | `test_f099_r18_tipo_y_firmado` |
| 13 | 124 | comparacion | `if texto is not None:` | muerto | `test_f099_r18_tipo_y_firmado` |
| 14 | 126 | comparacion | `not in` | muerto | `test_f099_r18_tipo_y_firmado` |
| 15 | 128 | negacion | `not texto.startswith(...)` | muerto | `test_f099_r18_tipo_y_firmado` |
| 16 | 136 | logico | `and` → `or` | muerto | `test_f099_r18_tipo_y_firmado` |

Todos en `etl_sigrid/domain/contratos_venta.py`. **13 muertos, 3 supervivientes,
los tres equivalentes.**

## Supervivientes

- **#4 `clase_contrato_literal`, `if cla is not None: return None`.** Equivalente
  HOY: `CLASES_CONTRATO` está vacío a propósito (R5, hasta que el humano confirme
  las clases), así que la función devuelve None con y sin mutación. Cuando se
  rellene el mapa, el que lo rellene añade el test de una clase confirmada; el de
  R5 ya obliga a tocar el test al rellenarlo.
- **#8 `while actual:`** y **#10 `if contrato:`.** Solo cambian el resultado si un
  id de partida o de contrato vale 0. Son identidades de Sigrid, positivas; el 0
  no existe como `ide`. Equivalentes en el dominio.

## Ficheros sin mutantes

- `etl_sigrid/application/steps/build_ventas_step.py`: solo DATO (tres `_SubStep`
  en la lista ordenada, comentarios, docstring). Lo cubren el orden y los
  recuentos de `test_f099_sql.py` / `test_f040_pipeline.py`.
- `etl_sigrid/domain/documento_adjuntos.py`: un import, docstrings y la unión
  `| {TIPO_OBRA}` del filtro de ingesta, que fija `test_f099_ingesta.py` (el
  `where` exacto de `rcg` y `gra`).

## Nota del líder

La campaña oficial no dio número por la base frágil de los tests de reloj
(`test_f059`), no por F-099. La reproducción a mano usa la misma selección de
mutantes que la oficial pero un juez más estrecho (los tests de F-099, no la
suite entera): un muerto aquí también lo es con la suite entera; un superviviente
podría morir con ella, y los tres que quedan están razonados como equivalentes.
En rigor `estandar` es informativa. Mejora del arnés pendiente: aislar o
endurecer los tests de reloj (`test_f019_plugin`, `test_f059_r7`/`r9`,
`test_cache_suites_init_sh` r24) para que no invaliden la línea base bajo carga.
