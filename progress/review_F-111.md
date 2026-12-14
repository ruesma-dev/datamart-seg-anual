# Review F-111 · nombres de partida por el ancestro real

Revisión incremental desde a048eb0 (pasada 3) · HEAD `ed91730`, rama `feature/F-111-nombres-partida-por-ancestro`, base `main`. 2026-12-14.

## Veredicto: APPROVED

Condicionado, como en todas las pasadas, al verde de `init.sh` con `.env` que el líder pasa sobre
`9a92885` (T12): el código no ha cambiado desde ese commit (`git diff --stat 9a92885 ed91730` solo toca
`progress/` y `tasks.md`).

**Pasada 1 (`3a747fa`, sobre `9a92885`)**: CHANGES_REQUESTED solo por cierre (`tasks.md` sin marcar y el
paso 3 de T11 insuficiente). El trabajo técnico se dio por bueno: SQL = modelo en mi PG desechable
(niveles 56/56, dimensión = `catalogo_ci`, detalle = dimensión, suma 250,00), huellas de R8 recalculadas
sobre `main`, cobertura 81/81 sentencias y 26/26 ramas, las cinco desviaciones aceptadas y M16
equivalente.
**Pasada 2 (`a048eb0`, sobre `4a67867`)**: CHANGES_REQUESTED por un solo cambio: el esperado de la
consulta (c) del paso 3 de T11 (los « / » literales de Sigrid daban un falso fallo y la frase de las
seis obras del respaldo era falsa). `tasks.md` y las consultas (a) y (b), cerradas y correctas.

**Nivel de rigor**: `estandar`, declarado. Fase RED y cobertura de lo cambiado; mutación informativa
(campaña oficial a cargo del líder); capa e2e N/A (sin `harness/servicios.json`).

## Qué he verificado en esta pasada

- **Delta `a048eb0..ed91730`**: solo `progress/current.md` (paso 3 de T11, consulta (c)) y
  `progress/impl_F-111.md` (frase del «Ciclo 1» y sección «Ciclo 2»). Sin código, SQL, tests, specs,
  diccionario ni `features.json`.
- **Cambio requerido 1, cerrado tal como lo pedí**:
  - (c) se lanza **antes y después** del despliegue.
  - Esperado: las obras que aparecen después y no antes, solo de la lista (0444, 0517, 0584, 0644, 0676,
    0692, 0693, 0694) y al menos 0444 y 0517; una nueva fuera de la lista es un fallo.
  - Las que ya salían antes (0500, 0502, 0548, 0676-B, 0727; con hecho de coste, las cuatro últimas)
    constan como « / » escritos en Sigrid que siguen igual. Coincide con lo que medí en la pasada 2.
  - La frase falsa («las demás … sin « / »») ha desaparecido de `current.md` y de `impl_F-111.md`
    (grep sin coincidencias); en su lugar, las seis del respaldo funden en `CI`/(sin detalle) y salen con
    « / », que es lo medido.
  - La consulta SQL de (c) no cambia (solo lectura, `ROLLBACK`); (a) y (b) intactas. Agrupa por
    `codigo_obra`, así que 0676 (lista) y 0676-B (literal) salen en filas distintas: sin ambigüedad.
- **Sin errores nuevos en el paso 3**: la sección «Ciclo 2» de `impl_F-111.md` repite el mismo esperado
  y declara O1-O6 no aplicadas (correcto: no bloqueaban).
- **`python -m harness.tamano --feature F-111`**: dentro de los topes (requirements 140/150, design
  250/250, impl 200/220; este review, dentro de 140).
- **`tests/test_f006_contexto.py`**: 21 passed, sin rojos (nada que comparar con `main`).
- `init.sh` con `.env`: no lanzado, por instrucción del líder. `git status` limpio antes del commit.

## Checkpoints

- **C1**: `init.sh` con `.env` **pendiente del líder (T12)**; este APPROVED no vale sin ese verde.
  [x] Ficheros base presentes.
- **C2**: [x] una sola activa. [x] Prioridad. [x] Rama de la feature. [x] `history.md` sin `done` nuevo.
  [x] `current.md` con su sección (las secciones `done` viejas: O3).
- **C3**: [x] Hexagonal. [x] Ruta en la primera línea. [x] Sin `print`, secretos ni dependencias nuevas.
  [x] Semántica Sigrid: no toca ámbitos, fases ni importes.
- **C3 bis**: N/A, no toca `docs/referencia/`.
- **C3 ter**: [x] Decisiones con fecha; D1 «pendiente de Negocio» en las fichas.
- **C3 quater**: N/A, ningún objeto ni columna publicada cambia (spec §11).
- **C4**: [x] R1-R18 con test trazable y en verde; R19-R21 MANUAL. [x] Sin red ni BBDD. [x] MANUAL con
  comando exacto y esperado válido: (a), (b) y (c). [x] Sin dobles.
- **C4 bis**: [x] `rigor` declarado. [x] Fase RED con traza real (41 failed / 5 passed). [x] Cobertura
  100 % del módulo nuevo (medida por mí); la `PUERTA COBERTURA` la confirma T12. [x] «Evidencias»
  completas. N/A por nivel (`estandar`, mutación informativa): totales, RM1-RM7 y supervivientes.
  N/A capa e2e (`CAPA E2E: N/A`).
- **C4 ter**: N/A, no hay `harness/rutas_sensibles.json`.
- **C5**: [x] `tasks.md` T1-T10 `[x]`, T11-T12 `[ ]` con su nota (MANUAL y puerta del líder).
  [x] Un commit `F-111 Tn:` por tarea de código. [x] Sin temporales. [x] `features.json` en `in_review`.

## Cobertura de requisitos (tests `test_f111_*`)

| R | Tests |
|---|---|
| R1 | `r1_…0626`, `r1_…0404`, `r1_hermanas_homonimas…`, `r1_niveles_recorre_capitulo_padre_id_con_tope` |
| R2-R4 | `r2_formato_…`, `r2_el_codigo_es_el_segmento…`, `r2_niveles_mismo_formato…`, `r2_una_ruta_mas_larga…`; `r3_*` (2); `r4_guardas…` |
| R5-R6 | `r5_*` (8); `r6_*` (3) |
| R7-R8 | `r7_*` (2); `r8_la_dimension_conserva…`, `r8_el_detalle_no_toca_ni_un_importe`, `r8_el_detalle_conserva…` |
| R9-R13 | `r9_*`, `r10_*`, `test_f109_r15_*`; `r11_*` (2); `r12_*` (4); `r13_*` (3) |
| R14-R18 | `r14_*` (2), `r15_*` (5), `r16_*`, `r17_*` (2), `r18_*` |
| R19-R21 | MANUAL: T7 (hecha, salvo el detalle) y T11 (paso 3: (a)-(c), tras el despliegue) |

## Cambios requeridos

Ninguno.

## Pendiente para cerrar (no es cambio requerido)

- T12: puerta completa con `.env` del líder (sobre `9a92885`, código idéntico a HEAD).
- T11 (MANUAL, humano o líder, tras el despliegue): Power BI en 0626, 0404 y 0444 (R20), paso 3 (a)-(c)
  antes y después (R19), `publicar-diccionario` y reinicio de `mcp-bbdd` (R21).

## Observaciones (no bloquean)

- **O1**: el contraste SQL↔modelo vive en scratchpads. El patrón versionado existe (`test_fXXX_sandbox.py`
  de F-040, F-157, F-169: PG desechable por DSN, `skip` sin él). Ficharlo o añadirlo, a criterio del líder.
- **O2**: el `acceptance` 3 («Decidido con Negocio…») sigue abierto: D1 (a) la decidió el humano y Negocio
  está pendiente. El `acceptance` 4 es T11.
- **O3**: `current.md` arrastra secciones `done` (de F-169 hacia atrás); purgarlo al cerrar.
- **O4 (riesgo declarado)**: con D2, un grupo que funde un capítulo «INFRA…» con otro pasa entero a INFRA.
  Hoy 0 casos (T7) y la ficha lo dice.
- **O5**: M16 deja redundante la rama `if sub_cod == SIN_DETALLE` de `catalogo_ci`. Opcional simplificarla.
- **O6**: los « / » literales de Sigrid hacen que el separador de D2 no sea inequívoco: «A / B» puede ser
  una fusión o un nombre. No es defecto de F-111 (la ficha dice que se unen por « / » si funden), pero
  quien filtre por `LIKE '% / %'` para hallar fusiones se equivoca. Si Negocio lo pide, una columna
  `nombres_fundidos` (cuenta de nodos distintos) lo resolvería; candidato a feature aparte.

## Propuesta de automejora (para el humano)

`reviewer.md`, sección de MANUAL: cuando el esperado de una consulta manual dependa del contenido de un
texto de Sigrid (un `LIKE`, un separador), el reviewer comprueba con una lectura barata que ese patrón no
aparece ya en el dato de hoy, antes de darlo por esperado. Aquí lo dejé pasar yo en la pasada 1 y costó
un ciclo.
