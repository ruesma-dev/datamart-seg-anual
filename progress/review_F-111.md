# Review F-111 · nombres de partida por el ancestro real

Revisión completa (pasada 1) · rama `feature/F-111-nombres-partida-por-ancestro`, HEAD `9a92885`, base `main` (`8d7a312`). 2026-12-13.

## Veredicto: CHANGES_REQUESTED

El trabajo técnico es bueno: el SQL hace lo que dice la spec, el dominio coincide con el SQL (lo he
ejecutado), los importes están intactos y las cinco desviaciones se sostienen. Se devuelve solo por dos
cosas de cierre, que no tocan código: `tasks.md` sin marcar (C5) y la consulta del detalle en T11, que
no comprueba lo que anuncia.

**Nivel de rigor**: `estandar`, declarado en `features.json` y en `design.md`. Exige fase RED y cobertura
de lo cambiado; la mutación es informativa y la campaña oficial la lanza el líder. La capa e2e es N/A:
no hay `harness/servicios.json`.

## Qué he verificado yo

- **Tests**: `test_f111` + `test_f109` dan **71 passed**. Suites vecinas: ver el pie. `init.sh` no lo
  lancé en el worktree (sin `.env`), por instrucción del líder.
- **Rojos de la suite**: los 112 son de entorno. Las listas `fallos_f111.txt` y `fallos_main.txt` del
  implementer solo difieren en `test_f047_r8_..._versionado`, que falla en la copia de `main` porque no
  es repo git.
- **SQL = modelo**, en mi propio PostgreSQL 16.4 desechable (scratchpad, puerto 55434, con **ICU es-ES**
  por defecto para que `COLLATE "C"` cuente). Fixtures del test más un lote mío: fusión con minúsculas
  y «Á», un intermedio `CI` bajo una raíz no CI y una **huérfana CI**. Resultados:
  - niveles: 56/56 filas y **0 distintas de `escalones`**; la huérfana sale con el código solo (el
    `LEFT JOIN` aguanta);
  - dimensión CI: **idéntica a `catalogo_ci`** («Zorro / Árbol», «Beta / beta»);
  - detalle: los **mismos nombres que la dimensión** (R7) y **suma 250,00 = 25 partidas CI × 10**,
    huérfana incluida.
- **El `::TEXT` hace falta**: sin él, PostgreSQL rechaza la vista (`in an aggregate with DISTINCT, ORDER
  BY expressions must appear in argument list`).
- **R8**: recalculé las 8 huellas de `HUELLAS_IMPORTE` sobre `git show main:...` y coinciden. En el
  `SELECT` final solo cambian el join y `subcategoria_nombre`.
- **Grano**: `partida_id` es PK y cada nodo tiene un solo padre, así que los recursivos dan una fila por
  partida. `nombre_grupo` y `nombre_subcategoria` agrupan por la clave de su join: ningún join duplica.
- **Cobertura** de `nombres_arbol.py` (`coverage --branch`): **81/81 sentencias y 26/26 ramas**.
- **Mutación manual**, en una copia: M16 sobrevive (50 passed); M18 y M09 mueren (1 failed cada uno).
- **`current.md`**: recalculé 353 objetos, 3116 columnas, 177 de consumo y la versión 90. Cuadran.
- `git status` limpio y el PG desechable parado.

## Juicio de lo que pidió el líder

1. **SQL (R1-R8, R13): correcto.** En niveles, `nombres[k]` es el ancestro de profundidad k-1 y el código
   sale del segmento k de la ruta. El tope `saltos < 40` es `TOPE_DE_PROFUNDIDAD`, con el mismo borde en
   el dominio (40 saltos pasan, 41 se denuncian). En CI, `string_agg(DISTINCT … COLLATE "C", ' / ' …)`
   (D2) con agrupación por código (D1); `es_infraestructura` sale del nuevo `nombre_grupo` y las 7
   expresiones INFRA no cambian.
2. **Desviaciones: las acepto todas.**
   - `::TEXT`: necesario (reproducido) y neutro, porque VARCHAR→TEXT conserva el valor.
   - Ancla en `capitulo_raiz_id`: es lo que pide R5, y alinea `ids[k]` con el segmento k de la ruta
     (que se cuenta desde la raíz real). Con la de la spec, el grupo de un intermedio `CI` (F-113) se
     quedaría sin nombre. T7: 0 de 64.525 partidas CI sin alcanzar.
   - r13/r14 en T8: R18 exige el mismo commit que las fichas, y `63d2d33` lo cumple.
   - 5 verdes en RED: son guardas (huellas de importe, INFRA y meses, trinquete sintético); los 41 tests
     de comportamiento fallaban.
   - T7 por `bbdd-sigrid`: solo SELECT y la misma base; su límite de 30 s es lo que deja el detalle a T11.
3. **Tests**: el dominio se fija con fixtures reales (0626, 0404, 0444, homónimas, ramas de 8 y 41, ciclo,
   huérfana) y contra la regla vieja (r11). El SQL, por su texto, con el patrón de F-052. La equivalencia
   la he ejecutado, pero no queda versionada (O1).
4. **Diccionario**: v90 con su historia. La regla gana el detalle en su ámbito con el texto fijado por
   huella. Las fichas `nivel_1..6`, `partida_label` y las de las dos vistas CI cumplen R14-R15; el `grano`
   del detalle declara la fusión. `ARCHITECTURE.md`, al día.
5. **T11**: pasos 1, 2 y 4 bien; el paso 3 no basta (cambio 2).
6. **M16 es equivalente**: dentro de `if sub_cod == SIN_DETALLE`, `sub_nombre = None` cae a `sub_cod`,
   que vale justo `SIN_DETALLE`. La salida es idéntica siempre (reproducido). La justificación se sostiene.

## Checkpoints

- **C1**: `init.sh` con `.env` está **pendiente de T12 (líder)**; este review no vale como aprobación
  sin ese verde. [x] Ficheros base presentes.
- **C2**: [x] una sola activa (F-111 `in_review`). [x] Prioridad respetada. [x] La rama de la feature.
  [x] `history.md`: sin `done` nuevo. [x] `current.md` con su sección (las secciones `done` viejas: O3).
- **C3**: [x] Hexagonal: el dominio solo importa `domain.arbol_partidas`. [x] Ruta en la primera línea.
  [x] Sin `print`, secretos ni dependencias nuevas. [x] Semántica Sigrid: no toca ámbitos, fases ni
  importes.
- **C3 bis**: N/A, no toca `docs/referencia/`.
- **C3 ter**: [x] Decisiones con fecha (2026-09-26 y 2026-11-26); D1 «pendiente de Negocio» en las fichas.
- **C3 quater**: N/A, la spec §11 dice que no cruza la frontera y ningún objeto ni columna cambia.
- **C4**: [x] R1-R18 con test trazable y en verde; R19-R21 son MANUAL. [x] Sin red ni BBDD.
  [ ] MANUAL con comando exacto válido: el paso 3 de T11 no lo es (cambio 2). [x] Sin dobles nuevos.
- **C4 bis**: [x] `rigor` declarado. [x] Fase RED con la traza real (41 failed / 5 passed).
  [x] Cobertura al 100 % del módulo nuevo, medida por mí; la `PUERTA COBERTURA` la confirma T12.
  [x] «Evidencias» completas. N/A por nivel (`estandar`, mutación informativa): totales, RM1-RM7 y
  supervivientes. N/A capa e2e (`CAPA E2E: N/A`).
- **C4 ter**: N/A, no hay `harness/rutas_sensibles.json`.
- **C5**: [ ] **`tasks.md` con las 12 tareas en `[ ]`** (cambio 1). [x] Un commit `F-111 Tn:` por tarea
  de código (T7 va en `9a92885`). [x] Sin temporales. [x] `features.json` en `in_review`.

## Cobertura de requisitos (tests `test_f111_*`)

| R | Tests |
|---|---|
| R1 | `r1_…0626`, `r1_…0404`, `r1_hermanas_homonimas…`, `r1_niveles_recorre_capitulo_padre_id_con_tope` |
| R2-R4 | `r2_formato_…`, `r2_el_codigo_es_el_segmento…`, `r2_niveles_mismo_formato…`, `r2_una_ruta_mas_larga…`; `r3_*` (2); `r4_guardas…` |
| R5-R6 | `r5_*` (8: 0444, raíz de nivel 0, solo CI, respaldos, una clave por terna, nodos reales, segmento vacío, nombre vacío); `r6_*` (3) |
| R7-R8 | `r7_*` (2); `r8_la_dimension_conserva…`, `r8_el_detalle_no_toca_ni_un_importe`, `r8_el_detalle_conserva…` |
| R9-R13 | `r9_*`, `r10_*` [agrupa, une], `test_f109_r15_*`; `r11_*` (2); `r12_*` (4); `r13_*` (3) |
| R14-R18 | `r14_*` (2), `r15_*` (5), `r16_*`, `r17_*` (2), `r18_*` |
| R19-R21 | MANUAL: T7 (hecha, salvo el detalle) y T11 |

## Cambios requeridos

1. **`specs/F-111-nombres-partida-por-ancestro/tasks.md`**. Marcar `[x]` T1-T10, con una nota en T10:
   cobertura y mutación manual hechas, campaña oficial a cargo del líder. T11 (MANUAL del humano) y T12
   (líder) quedan en `[ ]`, con su nota. Hoy están las 12 en `[ ]`, y C5 e `implementer.md` piden marcar
   cada tarea al completarla.
2. **`progress/current.md`, paso 3 de T11** (y su frase gemela en `impl_F-111.md`). Hoy solo hay `count(*)`
   y `count(*) FILTER (WHERE es_infraestructura)` antes y después. Eso no puede comprobar lo que el paso
   anuncia (que solo cambian nombres, en 0444, 0517, 0584, 0644, 0676, 0692, 0693 y 0694) y no ve un
   importe que cambie. Hay que dar las consultas exactas, cada una en
   `BEGIN READ ONLY; SET LOCAL statement_timeout = '300s';`:
   - (a) **Antes y después**: `count(*)`, la cuenta INFRA y `sum()` de `ejecutado_origen`,
     `ejecutado_mes`, `importe_fase0`, `ejecutado_mes_periodif`, `ejecutado_mes_periodif_inc`,
     `ejecutado_mes_periodif_lineal` y `ejecutado_mes_periodif_lineal_inc`. Esperado: idénticos.
   - (b) **Después**: el detalle unido a `cierre.v_pbi_dim_subcategoria_ci` por `(obra_id, grupo_cod,
     subcategoria_cod)`, contando las filas cuyo `grupo_nombre` o `subcategoria_nombre` sea
     `IS DISTINCT FROM` el de la dimensión. Esperado: 0 (R7 en vivo).
   - (c) **Después**: las obras del detalle con `grupo_nombre` o `subcategoria_nombre` `LIKE '% / %'`.
     Esperado: la lista del paso.

## Observaciones (no bloquean)

- **O1**: el contraste SQL↔modelo, el del implementer y el mío, vive en scratchpads. El patrón versionado
  ya existe (`test_fXXX_sandbox.py` de F-040, F-157, F-169…: un PG desechable por DSN, y `skip` sin él).
  Propongo ficharlo o añadirlo aquí si el líder lo prefiere.
- **O2**: el `acceptance` 3 («Decidido con Negocio…») sigue abierto: D1 (a) lo decidió el humano y Negocio
  está pendiente. El `acceptance` 4 es T11.
- **O3**: `current.md` arrastra secciones `done` (de F-169 hacia atrás). No es de esta feature, pero C2
  pide solo la sesión activa: purgarlo al cerrar.
- **O4 (riesgo declarado)**: con D2, un grupo que funde un capítulo «INFRA…» con otro pasa entero a INFRA.
  Mi PG lo muestra: «INFRAESTRUCTURA / ZETA RAIZ / zeta raiz» → `TRUE`. Hoy son 0 casos (T7) y la ficha
  lo dice.
- **O5**: M16 deja redundante la rama `if sub_cod == SIN_DETALLE` de `catalogo_ci`. Opcional simplificarla.

## Suites vecinas (worktree, sin `.env`)

63 ficheros vecinos (f006, f019 t13, f052, f079, f113, f118_sql, `*diccionario*`, f047_guardian), sin los
de CLI que exigen `.env`: **4401 passed, 380 skipped, 1 failed** (27 min). El rojo,
`test_f006_r9_la_regla_de_frescura_cita_el_pipeline_real`, también falla en `main` sin `.env` (está en las dos listas).
