<!-- <scratchpad>/mutacion_F-166_oficial.md -->
# F-166 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-166 --workers 1 --con-seleccion` el 2026-12-15 17:34.

## Alcance

Origen del diff: **ficheros** (alcance declarado en la orden).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/domain/ficha_obra.py` | 126 | 15 |
| **Total** | **126** | **15** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 15 |
| Mutantes evaluados | 9 |
| Muertos | 9 |
| Supervivientes | 0 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 57702.6 s |
| SHA de HEAD medido | `248758525f8b990a85eb8163e10d5c1ddc5e6cf4` |
| Línea base (s) — `.` | 7375.5 |
| Media por mutante evaluado (s) | 6411.4 |
| Timeout efectivo por mutante (s) | 14400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 14400 |
| Workers | 1 |
| Un mutante por línea | sí — 15 generados → 9 candidatos, uno por línea |
| Muestreo | no: campaña completa (9 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | degradada — `.`: la suite bajo coverage no salió verde (código 1) |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 4336.5 (9 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.


## Nota del líder (2026-12-15)

Campaña oficial de T16 (nivel `critico`, bloqueante), con un worker, sobre `2487585` en el checkout
principal con `.env`, en la rama temporal `tmp/puerta-F-166`. Lanzada separada de la sesión
(`Start-Process`) tras morir la primera con un corte de sesión. Resultado: **9/9 muertos, 0
supervivientes**. Se cumple el criterio del nivel `critico` sin justificaciones.

- **Selección de tests degradada.** Es la primera campaña en que la suite bajo `coverage` sale en
  rojo (código 1). En F-111, F-169 y F-175 el mapa se midió bien. `harness/mapa_tests.py` descarta la
  salida de esa ejecución, así que no se sabe qué test cayó. No afecta al veredicto: sin mapa, cada
  mutante se juzgó con la suite entera, que es el criterio más estricto, y la línea base salió verde
  (7375,5 s). La puerta completa sobre `39ace6a` también salió verde: 15056 passed, 2762 skipped.
  Queda como observación: lo más probable es un test sensible al tiempo o al entorno bajo `coverage`
  y con la máquina cargada. Automejora propuesta: que `mapa_tests.py` guarde las últimas líneas de la
  salida cuando degrada.
- **El SQL no lo muta la herramienta**, que solo trabaja con Python. Los mutantes del SQL de F-166
  (`maestro/01_obras.sql`, `cierre/05_views_cabecera.sql`, `personal/07_obra_personas.sql`) se
  juzgaron a mano: **34/34 muertos** tras el ciclo 1 (M31-M34 los mataron los tests de `78ffba4`).
  Tabla en `progress/impl_F-166.md`, «Tabla MANUAL de mutantes del SQL».
- **Compilación del SQL contra Azure, en solo lectura** (permiso del humano, 2026-12-15),
  sustituyendo `raw.auxdel` por una tabla simulada porque aún no se ingiere. Las tres vistas compilan
  y sus columnas publicadas coinciden en nombre y tipo. `maestro.obras` da 928 filas (una por obra);
  `cierre.v_pbi_cierre_cabecera`, 637; `personal.obra_personas` tiene todas sus filas con nombre. La
  transacción terminó en rollback y no se escribió nada.