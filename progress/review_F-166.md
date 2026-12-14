Revisión completa (pasada 1) · HEAD `2b9c421` · diff `165e81d..2b9c421` (worktree `agent-acc5ffbc6f54c7ab8`)

# F-166 · Review · la ficha de obra completa

**Veredicto: CHANGES_REQUESTED.** Las guardas de datos personales (R14, R19) están bien y el SQL es
correcto en todo lo que he podido razonar. Pero la suite está en ROJO por F-166 (cambio 1), y la guarda de
grano de R15 no distingue `LEFT JOIN` de `JOIN`: cuatro mutantes que vacían o recortan los objetos
sobreviven a todo el banco de tests (cambio 2).

**Rigor `critico`** (declarado; sin `harness/rigor.local.json`): fase RED, cobertura ≥ 90 % de lo cambiado,
mutación bloqueante (uno por línea, 60 % en [100, 300], cero supervivientes sin aceptación del humano) con
RM1-RM7, y e2e informativa. Es la pasada principal: mutación y RM1-RM6, «pendiente: pasada de evidencias».

## Cambios requeridos

1. **Suite roja por F-166.** Falla `tests/test_f102_obra_principal.py::test_f102_r24_retenciones_y_personal_no_leen_la_vista[personal]`:
   la guarda de F-102 veta la cadena `v_obra_fichas` en todo `sql/personal/*.sql`, comentarios incluidos, y
   `etl_sigrid/infrastructure/postgres/sql/personal/07_obra_personas.sql:37` dice «`clave_obra` como en
   `maestro.v_obra_fichas`». Arreglo: reescribir el comentario (p. ej. «como `maestro.obras.clave_obra`»)
   **sin tocar la guarda**. El informe da por verdes los ficheros ajustados, pero `test_f102` solo corrió en
   T5, antes de que T7 creara el fichero: tras el arreglo, re-ejecutarlos sobre el árbol final.
2. **R15 no detecta un `JOIN` interior.** `_uniones_a_con` y
   `test_f166_r15_las_uniones_no_laterales_van_por_clave_primaria` aceptan `(?:LEFT )?JOIN`. En una copia
   desechable de HEAD (el árbol de trabajo no se tocó), contra los 34 ficheros de test que nombran estos SQL
   (2.072 tests), SOBREVIVEN `LEFT JOIN raw.con po|al|aa` → `JOIN` en `maestro/01_obras.sql` y
   `LEFT JOIN raw.con pe` → `JOIN` en `personal/07_obra_personas.sql`. Efecto: con `aa` (0 de 928 fichas con
   `almmatide`) `maestro.obras` sale VACÍA; con `al` pierde 254 fichas; con `po` solo quedan 27; con `pe`,
   una persona que falte en `raw.con` se lleva su fila, cuando `personal.yaml` promete `nombre_persona` nulo.
   Pedido: en `tests/test_f166_sql.py`, fijar las uniones exactas
   `LEFT JOIN raw.con po ON po.ide = NULLIF(o.obrpotide, 0)` (ídem `al`, `aa`) en `_uniones(_obras())` y
   `LEFT JOIN raw.con pe ON pe.ide = c.persona_id` en `_uniones(_personas())`; comprobar que los cuatro
   mutantes mueren y sumarlos a la tabla MANUAL de T16.
3. **`progress/current.md`**: la sección dice «F-166 `in_progress`» (`features.json`: `in_review`) y el
   párrafo del GUID de `mutacion_F-111.md` quedó viejo con `2b9c421`. Actualizar los dos.

## Suite y puerta (C1)

- **Suite entera en el worktree, sin `-x`, en seis trozos: 17.814 tests**, con 14.906 passed, 2.795 skipped
  y 113 failed. Uno es el del cambio 1. Los otros 112 son `CliRunner` sobre `main.cli` (y
  `test_f006_reglas::r9_frescura`), que mueren en `get_settings()` por no haber `.env`; repetidos con
  `SIGRID_API_BASE_URL` y `SIGRID_API_FUNCTION_KEY` ficticias en el entorno: **112 passed**. Ninguno es de F-166.
- **`ARNES_SIN_CACHE=1 bash harness/init.sh`** (worktree): `exit 1` con tres KO, todos por falta de `.env`
  (`Falta .env`; pytest, que con `-x` para en `test_f006_comandos::t26` tras 612 passed; `PUERTA COBERTURA`
  83,3 % de 6 líneas, medida sobre la suite cortada). En `[OK]`: TAMAÑO (133/150, 218/250, 208/220),
  CARRIL, `CAPA E2E: N/A` y la rama. La puerta que vale es T15 del líder, con `.env`.

## Datos personales (R14, R19), sobre el SQL real

- **`maestro/01_obras.sql`** `[x]`: une `raw.con` exactamente como `c`, `cli`, `po`, `al` y `aa`, todas por
  `ide`; `ageide` y `valn` solo dentro de su `NULLIF` como `*_id`; `empide` no aparece; no lee `raw.emp`;
  los laterales de `conext` solo dan `persona_id`.
- **`cierre/05_views_cabecera.sql`** `[x]`: solo `delide` y el lateral de `raw.auxdel`; ni `conext`, ni
  `ageide`, ni `raw.emp`.
- **`personal/07_obra_personas.sql`** `[x]`: de la persona solo `pe.res` (y `pe.ide` en el `ON`); el otro
  `raw.con` es la obra (`co`); sin `raw.emp`, `dni`, `nif` ni `cif`; los únicos `cod` son el de la obra y
  el del campo; `JOIN raw.obr` (R18).
- **`auxdel`** `[x]`: de sus 18 columnas en Sigrid (`azure-apps/sigrid_tablas.md`), las nueve excluidas
  existen y quedan `ide, cod, res, pos, fecbaj, tiemod, numemp, zonide, linava`: nada personal.
- **Repositorio** `[x]`: barrido del diff, la spec y `progress/spec_F-166.md`. Sin números de afiliación
  (solo patrones `99/…` enmascarados), sin DNI ni NIE, sin nombres de personas de obra.
- **Las guardas resisten un mutante barato**: en la copia desechable mueren por un test de F-166
  `pe.cod AS nombre_persona`, `co` unido por `c.persona_id` (el número de afiliación dentro de
  `clave_obra`), sin `JOIN raw.obr` y el lateral de la cabecera interior.

## Corrección del SQL (razonada: ningún test lo ejecuta)

- **Tipos** (`progress/spec_F-166.md` y `ColumnSpec.postgres_type`): `raw.obr` es entera salvo `inccom`
  (double → `::NUMERIC`) e `incapl` (`SMALLINT`), así que los seis `COALESCE(x, 0) <> 0` compilan;
  `conext.cod` es `VARCHAR(16)` (vale `BTRIM`) y `valn` es entero (el `UNION ALL` no promociona tipos).
- **Grano**: `con.ide` y `auxdel.ide` son clave primaria (la ingesta crea la `PRIMARY KEY`); los siete
  laterales llevan `ORDER BY … LIMIT 1`; el `FROM raw.obr` va sin `WHERE`; en `personal`, `JOIN raw.obr` es
  por clave. Hoy hay 0 `conext` repetidos; si apareciera uno, `maestro` publicaría el primero y `personal`
  los dos, como declaran el diseño y la ficha.
- **Dependientes** `[x]`: `maestro.obras` conserva las 28 en orden y añade 23 al final (lo admite
  `CREATE OR REPLACE`), y ninguna vista del repositorio la lee. La cabecera es `DROP … CASCADE` + `CREATE`;
  sus lectores (`03_views.sql`, `04_views_detalle.sql`) corren después (05 → 03 → 04) y leen por nombre.
- **R8, R11-R13** `[x]`: lateral `LEFT` sobre `auxdel`, potencial con SU `con.emp`, cargos por obra.

## Desviaciones 1-8: todas aceptadas

1. `strip(" ")` igual que `BTRIM`: lo exige R6, y hay test con `"\t10"`. 2. `conext` fuera del código:
`test_f162_r6` mira el texto tras la docstring del módulo. 3. `clave_negocio [obra_id, cargo, persona_id]`:
es design §5.3. 4. Tope de `contexto_bbdd` +106, con su historia, como F-169 y F-160. 5. Tests ajenos:
revisados uno a uno, no se aflojan (101 → 102 con comentario; f057, f085 y f101 exigen el sub-paso y que no
cuente filas; f102 y f162, la lista entera en orden; f118, el `SELECT` exterior; f141, la vista no
disponible para el restringido); falta uno, el cambio 1. 6. Sin comentarios con `,` o `;`: límite del
troceador de f102. 7. Dos ficheros en `azure-apps`: `datamart_modelo.yaml` lo genera ESTE proyecto
(cabecera e historial) y lo exige `test_f173`. 8. GUID de `mutacion_F-111.md`: lo arregló `2b9c421`.

## `azure-apps` (C3 quater) `[x]`

`73e11b2` toca solo `datamart_seg_anual.md` (sección F-166, 102 tablas; sin datos personales) y `15219de`
solo el generado. Commits aparte, con su SHA en el informe, **sin push** (`main` va `ahead 3`; el tercero,
`1f07166`, es de F-083, de otro proyecto). El documento coincide con la «Frontera» (§8).

## Observaciones (no bloquean; para el líder y el humano)

- **O1 · Identificación cruzada.** El restringido lee `cierre.v_pbi_cierre_cabecera` (`tecnico_ide` y
  `tecnico_responsable`, D5) y ahora los `*_id` de `maestro.obras`: cualquier delegado, jefe o
  administrativo que sea técnico de alguna ficha queda nombrado con un `JOIN` por id. Viene de D2 (a) +
  D5 (a), que aprobó el humano, pero la ficha («el restringido no lee el nombre») no cuenta toda la verdad.
  Medirlo tras la nocturna (`SELECT count(DISTINCT persona_id) FROM personal.obra_personas WHERE cargo <>
  'TECNICO_RESPONSABLE' AND persona_id IN (SELECT tecnico_ide FROM cierre.v_pbi_cierre_cabecera)`) y que
  el humano decida si basta o si va al alta de D5.
- **O2 · Nadie compila el SQL antes de la nocturna.** En T15, con `.env`, compilar los tres cuerpos en solo
  lectura (`BEGIN READ ONLY; EXPLAIN <SELECT de la vista>; ROLLBACK;`): caza un tipo inesperado.

## Checkpoints

- **C1** `[ ]` suite roja por el cambio 1 (ficheros del arnés `[x]`). **C2** `[x]` una feature activa, rama `feature/F-166-…`, prioridad respetada; `[ ]` `current.md`
  (cambio 3); `history.md` N/A, porque la feature no está `done`.
- **C3** `[x]` hexagonal (dominio puro, SQL en infraestructura, sub-paso en aplicación), ruta en la primera
  línea, sin `print`, TODO ni secretos, semántica de Sigrid respetada.
- **C3 bis** N/A: no entra ningún documento de fuera. **C3 ter** N/A: no registra conversaciones.
  **C3 quater** `[x]`. **C4 ter** N/A: no hay `harness/rutas_sensibles.json`.
- **C4** `[x]` R1-R26 con su `test_f166_rN_*` verde (133 tests); R27-R29 MANUAL en `current.md` con su SQL
  exacto (T13, T14); sin red ni BBDD; sin dobles nuevos.
- **C4 bis** `[x]` rigor declarado; `[x]` fase RED con salida real de los tres ficheros de tests; cobertura:
  pendiente de T15 (`ficha_obra.py` al 100 %, medido por el implementer); mutación y RM1-RM6: pendiente,
  pasada de evidencias; RM7 N/A: ningún requisito protege un orden de llamadas; `[x]` «Evidencias»; e2e N/A
  (sin `harness/servicios.json`).
- **C5** `[x]` T1-T12 hechas con su commit `F-166 Tn`; T13-T16 abiertas, como toca en `in_review`; worktree
  limpio; `features.json` en `in_review`.

## Cobertura requisito → test (`tests/test_f166_*`)

| Req. | Tests |
|---|---|
| R1-R2 / R3 / R4-R5 | `sql::r1_*` (3), `r2` / `diccionario::r3_*` (2) / `dominio::r4_*` (5), `r5_*` (6) |
| R6-R13 | `sql::r6` (6), `r7`, `r8` (2), `r9` (×6), `r10`, `r11`, `r12` (×2), `r13` (×4 + agente) |
| R14-R20 | `sql::r14` (5), `r15` (3; no ven `LEFT` frente a `JOIN`), `r16` (3), `r17` (4), `r18`, `r19` (4), `r20` (2) |
| R21-R26 / R27-R29 | `diccionario::r21` (9), `r22`, `r23` (4), `r24` (2), `r25` (2), `r26` / MANUAL T13, T14 |

## Automejora (propuesta, no aplicada)

- **`implementer.md`**: sin `.env`, pasar la suite entera sin `-x` y adjuntar la lista de FAILED con su
  causa (con `SIGRID_API_BASE_URL` y `SIGRID_API_FUNCTION_KEY` ficticias, los 112 de CLI pasan); y re-ejecutar
  los ajenos ajustados tras la última tarea que toque SQL.
- **`CHECKPOINTS.md` C4**: en los tests de texto de SQL, una unión que protege el grano se fija con su
  `LEFT` exacto; un `(?:LEFT )?JOIN` deja vivo el mutante que vacía la vista.
