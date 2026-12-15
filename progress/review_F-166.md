Revisión incremental desde `2b9c421` (pasada 2) · HEAD `39ace6a` · delta `f21d3dc..39ace6a` (worktree `agent-acc5ffbc6f54c7ab8`)

# F-166 · Review · la ficha de obra completa

**Veredicto: APPROVED.** Los tres cambios de la pasada 1 están hechos y comprobados ejecutándolos (abajo).
El delta no toca lógica de producción: solo un comentario SQL, dos tests nuevos y `progress/`. Lo aprobado
en la pasada 1 sigue en pie. Quedan para la pasada de evidencias la puerta con `.env` (T15) y la campaña (T16).

**Historial.** Pasada 1 (`f21d3dc`, sobre `2b9c421`): CHANGES_REQUESTED con tres cambios y las ocho
desviaciones aceptadas. Detalle en git: `git show f21d3dc:progress/review_F-166.md`.

**Rigor `critico`** (declarado; sin `harness/rigor.local.json`): fase RED, cobertura ≥ 90 % de lo cambiado,
mutación bloqueante (uno por línea, 60 % en [100, 300], cero supervivientes sin aceptación del humano) con
RM1-RM7, y e2e informativa. Mutación y RM1-RM6: «pendiente: pasada de evidencias».

## Pasada 2: los tres cambios

1. **`2ce0285` `[x]`**: el comentario de `personal/07_obra_personas.sql:37` dice ahora «como
   `maestro.obras.clave_obra`». La guarda está intacta: `tests/test_f102_obra_principal.py` no cambia en el
   ciclo, y desde `165e81d` solo lleva la cola de F-166 revisada en la pasada 1. Ningún `sql/personal/` ni
   `sql/retenciones/` nombra `v_obra_fichas`. `test_f102_r24_retenciones_y_personal_no_leen_la_vista`:
   2 passed.
2. **`78ffba4` `[x]`**: `test_f166_r15_las_uniones_nuevas_a_con_son_left_exactas` (×3: `po`, `al`, `aa`) y
   `test_f166_r17_la_persona_se_une_con_left_exacto` fijan la unión entera, con su `LEFT`, en
   `_uniones(...)`; no relajan nada (la guarda vieja de R15 sigue). **Repetido en una copia desechable NUEVA
   de `39ace6a`** (árbol de trabajo intacto) contra `tests/test_f166_sql.py`: base 54 passed; los cuatro
   `LEFT JOIN raw.con po|al|aa|pe` → `JOIN` **MUEREN**, cada uno por su test nuevo (`r15_…_left_exactas[po|al|aa]`
   y `r17_la_persona_se_une_con_left_exacto`: 1 failed, 53 passed). La RED de esos tests (los cuatro
   sobrevivían antes) consta con salida real en el «Ciclo 1» de `impl_F-166.md`.
3. **`d8463a9` `[x]`**: `current.md` dice F-166 `in_review`, da por arreglado el GUID (`2b9c421`) y añade
   el párrafo del ciclo.

**¿Rompe algo el ciclo?** Ejecuté en el worktree 71 ficheros dirigidos: los 34 que nombran estos SQL, los
que leen `progress/` y `test_f003_infra`. Resultado: **3.609 passed**, 131 skipped y 12 failed. Los 12 son
CLI sin `.env` (`test_f078_sql` ×11 y `test_f066_recuentos::r15`), ya presentes en la pasada 1: con
`SIGRID_API_*` ficticias, ese fichero y ese test dan 128 passed. En la pasada 1, la suite entera (17.814
tests, sin `-x`) dio un solo fallo de F-166, el del cambio 1. Los otros 112 eran CLI sin `.env` y pasan
igual. `python -m harness.tamano --feature F-166`: dentro de los topes (impl 220/220).

## Lo que sostiene la aprobación (pasada 1, sin cambios en el delta)

- **Datos personales (R14, R19)** `[x]`, sobre el SQL real:
  - `maestro.obras` une `raw.con` solo como obra, cliente, potencial y los dos almacenes, por `ide`;
    `ageide` y `valn` solo como `*_id`; sin `empide` ni `raw.emp`.
  - La cabecera solo añade `delide` y `raw.auxdel`.
  - `personal.obra_personas` lee de la persona solo `pe.res`, sin `raw.emp`, `dni`, `nif` ni `cif`, y con
    `JOIN raw.obr` (R18).
  - `auxdel` entra sin las nueve columnas de personas, contacto y cotización: las nueve existen en Sigrid.
  - Sin números de afiliación, DNI ni nombres de personas de obra en el diff, la spec ni `progress/`.
  - Cuatro mutantes de fuga (`pe.cod` como nombre, `co` por `persona_id`, sin `JOIN raw.obr`, lateral de
    la cabecera interior) mueren por un test de F-166.
- **SQL** `[x]`:
  - Tipos: `raw.obr` es entera salvo `inccom` (`::NUMERIC`) e `incapl` (`SMALLINT`); `conext.cod` es
    `VARCHAR`; `valn` es entero.
  - Grano: clave primaria en `con` y `auxdel`, laterales con `LIMIT 1`, `FROM raw.obr` sin `WHERE`, y
    desde el ciclo 1 los `LEFT` fijados por test.
  - Dependientes: `maestro.obras` gana columnas solo al final y ninguna vista la lee. La cabecera se recrea
    antes que sus dos lectores (05 → 03 → 04), que leen por nombre.
- **Desviaciones 1-8** aceptadas en la pasada 1:
  - `strip(" ")`, `conext` fuera del código y `clave_negocio` con `persona_id`;
  - el tope de `contexto_bbdd` +106 y los tests ajenos, que no se aflojan;
  - los comentarios sin `,`, los dos ficheros de `azure-apps` y el GUID de F-111.
- **`azure-apps`** `[x]`: `73e11b2` (solo `datamart_seg_anual.md`) y `15219de` (solo el generado de este
  proyecto), en commits aparte, sin datos personales y sin push.

## Observaciones (no bloquean; para el líder y el humano)

- **O1 · Identificación cruzada.** El perfil restringido lee `cierre.v_pbi_cierre_cabecera`, con
  `tecnico_ide` y `tecnico_responsable` (D5), y ahora también los `*_id` de `maestro.obras`.
  - Un delegado, jefe o administrativo que sea técnico de alguna ficha queda nombrado con un `JOIN` por id.
  - Viene de D2 (a) + D5 (a), que aprobó el humano. Aun así, la ficha («el restringido no lee el nombre»)
    no cuenta toda la verdad.
  - Medirlo tras la nocturna: `SELECT count(DISTINCT persona_id) FROM personal.obra_personas WHERE cargo
    <> 'TECNICO_RESPONSABLE' AND persona_id IN (SELECT tecnico_ide FROM cierre.v_pbi_cierre_cabecera)`.
    Que el humano decida si basta o si va al alta de D5.
- **O2 · Nadie compila el SQL antes de la nocturna.** En T15, con `.env`, propongo compilar los tres
  cuerpos en solo lectura (`BEGIN READ ONLY; EXPLAIN <SELECT de la vista>; ROLLBACK;`).
- **O3**: el «Pendiente» de `impl_F-166.md` aún pide arreglar antes de T15 el GUID de F-111, que ya está
  arreglado. Es papeleo y no bloquea.
- **Para T16**: la tabla MANUAL de mutantes SQL lleva ya los M31-M34 (`LEFT`→`JOIN`). Que entren en
  `progress/mutacion_F-166.md`.

## Checkpoints

- **C1** `[x]` en lo que se puede ver sin `.env`:
  - en la pasada 1, la suite entera tenía un solo fallo de F-166 (ya arreglado), y los 112 de CLI pasan con
    `SIGRID_API_*` ficticias;
  - ficheros del arnés presentes.

  `init.sh` completo, con `.env`, es T15 del líder (en curso sobre `39ace6a`): si sale rojo, esto se reabre.
- **C2** `[x]` Una feature activa, rama `feature/F-166-…`, `current.md` al día y prioridad respetada.
  `history.md`: N/A, porque la feature no está `done`.
- **C3** `[x]` Hexagonal, ruta en la primera línea, sin `print`, TODO ni secretos, semántica de Sigrid.
- **C3 bis** N/A: no entra ningún documento de fuera.
- **C3 ter** N/A: la feature no registra conversaciones.
- **C3 quater** `[x]`.
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`.
- **C4** `[x]`
  - R1-R26 con su `test_f166_rN_*` en verde (137 tests tras el ciclo).
  - R27-R29, MANUAL en `current.md` con su SQL exacto (T13, T14).
  - Sin red ni BBDD, sin dobles nuevos.
- **C4 bis**
  - `[x]` Rigor declarado y fase RED con salida real (también la del ciclo 1).
  - Cobertura: pendiente de T15 (`ficha_obra.py` al 100 %).
  - Mutación y RM1-RM6: **pendiente: pasada de evidencias**. RM7 N/A: ningún requisito protege un orden de
    llamadas a colaboradores.
  - `[x]` «Evidencias».
  - e2e: N/A (sin `harness/servicios.json`).
- **C5** `[x]`
  - T1-T12 con su commit `F-166 Tn`, y el ciclo en cuatro commits.
  - T13-T16 abiertas, como toca en `in_review`.
  - Worktree limpio; `features.json` en `in_review`.

## Cobertura requisito → test (`tests/test_f166_*`)

| Req. | Tests |
|---|---|
| R1-R2 / R3 / R4-R5 | `sql::r1_*` (3), `r2` / `diccionario::r3_*` (2) / `dominio::r4_*` (5), `r5_*` (6) |
| R6-R13 | `sql::r6` (6), `r7`, `r8` (2), `r9` (×6), `r10`, `r11`, `r12` (×2), `r13` (×4 + agente) |
| R14-R20 | `sql::r14` (5), `r15` (3 + 3 `LEFT` exactas), `r16` (3), `r17` (4 + `LEFT` de `pe`), `r18`, `r19` (4), `r20` (2) |
| R21-R26 / R27-R29 | `diccionario::r21` (9), `r22`, `r23` (4), `r24` (2), `r25` (2), `r26` / MANUAL T13, T14 |

## Automejora (propuesta de la pasada 1, no aplicada)

- **`implementer.md`**: sin `.env`, pasar la suite entera sin `-x`, con `SIGRID_API_BASE_URL` y
  `SIGRID_API_FUNCTION_KEY` ficticias, y re-ejecutar los tests ajenos ajustados tras la última tarea que toque SQL.
- **`CHECKPOINTS.md` C4**: en los tests de texto de SQL, una unión que protege el grano se fija con su
  `LEFT` exacto.

**Pasada 3 · evidencias: APROBADO** -> `progress/review_F-166_evidencias.md` (9/9 sobre código de F-162; Python de F-166 por RM4 3/3; SQL M01, M28, M31-M34 reproducidos).
