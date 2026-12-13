# Review F-111 · nombres de partida por el ancestro real

Revisión incremental desde 3a747fa (pasada 2) · HEAD `4a67867`, rama `feature/F-111-nombres-partida-por-ancestro`, base `main`. 2026-12-14.

## Veredicto: CHANGES_REQUESTED

El ciclo 1 cierra el cambio 1 (`tasks.md`) y las consultas (a) y (b) del cambio 2. Falla el **esperado
de (c)**: tal como está escrito, el humano verá un «fallo» que no lo es en cuatro obras, y la frase que
lo justifica es falsa en seis. Es un arreglo de texto en `current.md`; el código no se toca.

**Pasada 1 (resumen, `3a747fa`, sobre `9a92885`)**: CHANGES_REQUESTED solo por cierre (`tasks.md` sin
marcar y el paso 3 de T11 insuficiente). El trabajo técnico se dio por bueno: SQL = modelo en mi PG
desechable (niveles 56/56, dimensión = `catalogo_ci`, detalle = dimensión, suma 250,00), huellas de R8
recalculadas sobre `main`, cobertura 81/81 sentencias y 26/26 ramas, las cinco desviaciones aceptadas y
M16 equivalente. Ese juicio sigue en pie: **`git diff 9a92885 4a67867` no toca `etl_sigrid/`, `config/`,
`tests/`, `docs/` ni `harness/`** (comprobado).

**Nivel de rigor**: `estandar`, declarado. Fase RED y cobertura de lo cambiado; mutación informativa
(campaña oficial a cargo del líder); capa e2e N/A (sin `harness/servicios.json`).

## Qué he verificado en esta pasada

- **Delta**: solo `tasks.md`, `current.md` (paso 3 de T11) e `impl_F-111.md` («Ciclo 1» y la frase de T7).
- **Cambio 1, cerrado**: T1-T10 en `[x]`, T10 con su nota (cobertura y mutación manual hechas, campaña
  del líder); T11 y T12 en `[ ]` con su nota. Es lo que pedí.
- **(a), correcta.** Las nueve columnas existen en el `SELECT` final de
  `cierre/04_views_detalle.sql` (líneas 474-546) y en el de `main` (el diff no toca ningún `AS` de
  importe). Las sumas cubren también los cuatro `*_origen_periodif*`: cada parcial es su origen menos
  `ejecutado_anterior`, y ese queda fijado por `sum(ejecutado_origen) - sum(ejecutado_mes)`.
  `BEGIN READ ONLY`, `SET LOCAL statement_timeout` y `ROLLBACK`: solo lectura.
- **(b), correcta.** La dimensión sale de `SELECT DISTINCT obra_id, grupo_cod, subcategoria_cod` sobre el
  mismo `partidas_ci` que el detalle: la terna es única (el `JOIN … USING` no duplica) y toda terna del
  detalle está en la dimensión, así que `unidas = filas` de (a) es el esperado correcto. El renombrado
  `dim_grupo_nombre`/`dim_subcategoria_nombre` es inocuo en `psql` (nombres no ambiguos) y la expresión
  `CASE … '(sin detalle)'` es idéntica en las dos vistas.
- **(c), esperado incorrecto.** Lo he medido contra `sigrid_dm` con el MCP `bbdd-sigrid`, solo `SELECT`
  (el cuerpo nuevo de la dimensión como `WITH`, 1,4 s; la dimensión vigente, 3,1 s):
  - **Hay « / » literales en Sigrid.** La dimensión **vigente**, la de hoy, ya trae « / » en 0500, 0502,
    0548, 0676-B y 0727: son `descripcion_corta` que lo llevan escrito, no fusiones (0 nodos distintos).
    Cuatro de ellas (0502, 0548, 0676-B y 0727) tienen hechos de coste real CI bajo esa terna, así que
    **salen en (c) después** y el paso las declara «una obra fuera de la lista es un fallo».
  - **Las seis del respaldo también funden.** 0584, 0644, 0676, 0692, 0693 y 0694 salen con « / » por
    fusión (dos raíces de nombre distinto bajo `CI`/(sin detalle)), no «sin « / »» como dice el paso y el
    «Ciclo 1» de `impl_F-111.md`. El esperado «subconjunto con al menos 0444 y 0517» no falla por ellas,
    pero la explicación es falsa y despista a quien lea un 8 donde esperaba un 2.
  - Las obras con « / » del cuerpo nuevo son 14 `obra_id`: las 9 de la lista (0517 tiene dos) más las 5
    literales. Mi propio esperado de la pasada 1 («la lista del paso») tenía el mismo hueco: no conté con
    los literales. Lo corrijo aquí.
- **`python -m harness.tamano --feature F-111`**: dentro de los topes (requirements 140/150, design
  250/250, impl 192/220; este review, 120/140).
- **`tests/test_f006_contexto.py`**: 21 passed (sin rojos, así que no hay nada que comparar con `main`).
  `test_f111` + `test_f109`: 71 passed.
- `init.sh` con `.env`: no lanzado, por instrucción del líder (lo pasa sobre `9a92885`). `git status` limpio.

## Checkpoints

- **C1**: `init.sh` con `.env` **pendiente del líder (T12)**; este review no vale sin ese verde.
  [x] Ficheros base presentes.
- **C2**: [x] una sola activa. [x] Prioridad. [x] Rama de la feature. [x] `history.md` sin `done` nuevo.
  [x] `current.md` con su sección (las secciones `done` viejas: O3).
- **C3**: [x] Hexagonal. [x] Ruta en la primera línea. [x] Sin `print`, secretos ni dependencias nuevas.
  [x] Semántica Sigrid: no toca ámbitos, fases ni importes.
- **C3 bis**: N/A, no toca `docs/referencia/`.
- **C3 ter**: [x] Decisiones con fecha; D1 «pendiente de Negocio» en las fichas.
- **C3 quater**: N/A, ningún objeto ni columna publicada cambia (spec §11).
- **C4**: [x] R1-R18 con test trazable y en verde; R19-R21 MANUAL. [x] Sin red ni BBDD. [ ] **MANUAL con
  comando exacto válido**: (a) y (b) sí; el esperado de (c) dará un falso fallo (cambio 1). [x] Sin dobles.
- **C4 bis**: [x] `rigor` declarado. [x] Fase RED con traza real (41 failed / 5 passed). [x] Cobertura
  100 % del módulo nuevo (medida por mí); la `PUERTA COBERTURA` la confirma T12. [x] «Evidencias»
  completas. N/A por nivel (`estandar`, mutación informativa): totales, RM1-RM7 y supervivientes.
  N/A capa e2e (`CAPA E2E: N/A`).
- **C4 ter**: N/A, no hay `harness/rutas_sensibles.json`.
- **C5**: [x] `tasks.md` T1-T10 `[x]`, T11-T12 `[ ]` con su nota. [x] Un commit `F-111 Tn:` por tarea de
  código. [x] Sin temporales. [x] `features.json` en `in_review`.

## Cobertura de requisitos (tests `test_f111_*`)

| R | Tests |
|---|---|
| R1 | `r1_…0626`, `r1_…0404`, `r1_hermanas_homonimas…`, `r1_niveles_recorre_capitulo_padre_id_con_tope` |
| R2-R4 | `r2_formato_…`, `r2_el_codigo_es_el_segmento…`, `r2_niveles_mismo_formato…`, `r2_una_ruta_mas_larga…`; `r3_*` (2); `r4_guardas…` |
| R5-R6 | `r5_*` (8); `r6_*` (3) |
| R7-R8 | `r7_*` (2); `r8_la_dimension_conserva…`, `r8_el_detalle_no_toca_ni_un_importe`, `r8_el_detalle_conserva…` |
| R9-R13 | `r9_*`, `r10_*`, `test_f109_r15_*`; `r11_*` (2); `r12_*` (4); `r13_*` (3) |
| R14-R18 | `r14_*` (2), `r15_*` (5), `r16_*`, `r17_*` (2), `r18_*` |
| R19-R21 | MANUAL: T7 (hecha, salvo el detalle) y T11 (paso 3: (a)-(c)) |

## Cambios requeridos

1. **`progress/current.md`, paso 3 de T11, consulta (c)** (líneas 57-59, y su frase gemela del
   «Ciclo 1» de `impl_F-111.md`, líneas 191-192). La consulta vale; cambian cuándo se lanza y qué se espera:
   - Lanzarla **antes y después** (hoy dice solo «Después»).
   - Esperado: **las obras que aparecen después y no antes** son solo de la lista (0444, 0517, 0584,
     0644, 0676, 0692, 0693, 0694) e incluyen al menos 0444 y 0517; una obra nueva fuera de la lista es un
     fallo. **Las que ya salían antes** siguen igual: son nombres de Sigrid con « / » escrito (medido el
     2026-12-14 en la dimensión vigente: 0500, 0502, 0548, 0676-B y 0727; con hecho de coste, las cuatro
     últimas), no fusiones.
   - Quitar «las demás de la lista cambian por el respaldo `CI`/(sin detalle), sin « / »»: las seis
     también funden en esa terna y salen con « / » (medido: 1 terna fundida en cada una).

## Observaciones (no bloquean)

- **O1**: el contraste SQL↔modelo vive en scratchpads. El patrón versionado existe (`test_fXXX_sandbox.py`
  de F-040, F-157, F-169: PG desechable por DSN, `skip` sin él). Ficharlo o añadirlo, a criterio del líder.
- **O2**: el `acceptance` 3 («Decidido con Negocio…») sigue abierto: D1 (a) la decidió el humano y Negocio
  está pendiente. El `acceptance` 4 es T11.
- **O3**: `current.md` arrastra secciones `done` (de F-169 hacia atrás); purgarlo al cerrar.
- **O4 (riesgo declarado)**: con D2, un grupo que funde un capítulo «INFRA…» con otro pasa entero a INFRA.
  Hoy 0 casos (T7) y la ficha lo dice.
- **O5**: M16 deja redundante la rama `if sub_cod == SIN_DETALLE` de `catalogo_ci`. Opcional simplificarla.
- **O6 (nueva)**: los « / » literales de Sigrid hacen que el separador de D2 no sea inequívoco: «A / B»
  puede ser una fusión o un nombre. No es defecto de F-111 (la ficha dice que se unen por « / » si
  funden), pero quien filtre por `LIKE '% / %'` para hallar fusiones se equivoca. Si Negocio lo pide,
  una columna `nombres_fundidos` (cuenta de nodos distintos) lo resolvería; candidato a feature aparte.

## Propuesta de automejora (para el humano)

`reviewer.md`, sección de MANUAL: cuando el esperado de una consulta manual dependa del contenido de un
texto de Sigrid (un `LIKE`, un separador), el reviewer comprueba con una lectura barata que ese patrón no
aparece ya en el dato de hoy, antes de darlo por esperado. Aquí lo dejé pasar yo en la pasada 1.
