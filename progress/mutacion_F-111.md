<!-- C:/Users/pgris/AppData/Local/Temp/claude/8c090c429e3d52a1/4d25158c-2f67-4374-862c-39b2583c467e/scratchpad/mutacion_F-111_oficial.md -->
# F-111 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-111 --workers 1 --con-seleccion` el 2026-12-14 05:49.

## Alcance

Origen del diff: **ficheros** (alcance declarado en la orden).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/domain/nombres_arbol.py` | 193 | 39 |
| **Total** | **193** | **39** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 39 |
| Mutantes evaluados | 20 |
| Muertos | 19 |
| Supervivientes | 0 (0 podados sin ejecutar, 0 medidos) |
| Timeouts | 1 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: campaña en serie, el reloj ya midió a cada mutante a solas |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 12837.0 s |
| SHA de HEAD medido | `4bd05e3897377dfb0610d554a1955660365247e1` |
| Línea base (s) — `.` | 2123.8 |
| Media por mutante evaluado (s) | 641.9 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 39 generados → 20 candidatos, uno por línea |
| Muestreo | no: campaña completa (20 candidatos ≤ tope 20 del nivel `estandar`) |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `4bd05e3897377dfb0610d554a1955660365247e1` |
| Medición del mapa (s) | `.`: 5623.8 |
| Tests en la suite | `.`: 17663 |
| Tamaño medio del subconjunto | 11.0 tests (18 mutantes) |
| Revalidados con la suite entera | 1 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 1624.5 (3 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `etl_sigrid/domain/nombres_arbol.py:82` | veracidad | timeout | timeout |

## Timeouts

Campaña sin repaso en serie: con un solo evaluador el reloj ya midió a cada mutante a solas, así que estos timeouts son suyos.

- `etl_sigrid/domain/nombres_arbol.py:82` [veracidad] while actual.padre_id is not None: -> while actual.padre_id:


## Nota del líder (2026-12-14)

Campaña oficial de T10, informativa (nivel `estandar`), sobre `4bd05e3` en el checkout principal con `.env`.
El timeout de `:82` (`while actual.padre_id is not None:` -> `while actual.padre_id:`) no es un cuelgue: el
subconjunto de 11 tests no lo mató y la revalidación con la suite entera (línea base 2123,8 s) pasó del tope
fijado de 2400 s. El mutante solo cambia algo si un `padre_id` vale `0`, y los identificadores de partida de
Sigrid empiezan en 1: equivalente en la práctica. No se exige matarlo (mutación informativa).
