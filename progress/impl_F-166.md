# F-166 · Informe del implementer (`critico`)

Rama `feature/F-166-ficha-obra-completa`, worktree `agent-acc5ffbc6f54c7ab8`, desde `165e81d` (main con
F-169 y F-111). Spec aprobada el 2026-12-14 (D1-D7 = a). Fecha: 2026-12-14. T1-T12 hechas; T13-T14
MANUAL (humano) preparadas en `progress/current.md`; T15 (puerta con `.env`) y T16 (campaña) son del líder.

## Qué cambió

- **Ingesta**: `auxdel` (3 delegaciones) entra entera y SIN `empdelcod`, `empsdecod`, `empadmcod`,
  `empteccod`, `emails`, `dir`, `ccopro`, `cconum`, `ccodig` (nombres comprobados en el esquema de
  Sigrid, solo lectura: 18 columnas, las nueve existen; las excluidas inexistentes se ignorarían en
  silencio). Censo 101 → **102**.
- **Dominio** (`ficha_obra.py`): `CARGOS_CAMPO_EXTENDIDO` ('25' DELEGADO, '20' JEFE_GRUPO, '5'
  JEFE_ADMINISTRACION, '10' ADMINISTRATIVO_OBRA), `CARGOS_FICHA` (`ageide`, `empide`), ambos
  `MappingProxyType`, y `cargo_de_campo_extendido`.
- **`maestro.obras`**: las 23 columnas de R7 al final, con el lateral de `raw.auxdel`, tres
  `LEFT JOIN raw.con` por clave primaria (potencial, almacén, almacén de alquiler) y cuatro laterales
  `p25/p20/p5/p10` sobre `raw.conext` que solo dan `persona_id`. Sin `raw.emp` ni `raw.con` por persona.
- **`cierre.v_pbi_cierre_cabecera`**: `delegacion_id`, `codigo_delegacion`, `nombre_delegacion` tras
  `es_por_defecto`, con el mismo lateral (alias `de`).
- **`personal.obra_personas`** (`sql/personal/07_obra_personas.sql`, vista): seis cargos, los de +DATOS
  con `JOIN raw.obr` (R18), y de la persona solo `pe.res`. Sub-paso `obra_personas` tras
  `usuarios_sigrid`, sin contar filas (es vista, como `views`). `grants.py` intacto.
- **Diccionario v91**: ficha `raw.auxdel`, 23 columnas + aviso + relación + pregunta (3.ª) en
  `maestro.obras`, 3 columnas en la cabecera, ficha `personal.obra_personas`, `R-SIGRID-CON` a 102
  tablas y, en su punto 3, `auxdel` (`auxdel.cod`, `auxdel.res`), que el barrido del SQL deriva
  (`test_f006_r9_la_regla_declara_exactamente_los_campos_derivados`). Recuentos: **355 objetos, 3148 columnas, 178 de consumo** (en `current.md`).
- **Docs**: `ARCHITECTURE.md` (102 tablas, punto F-166 tras el de F-102, frase en `personal`, orden de
  despliegue `python main.py ingest --table auxdel --full`), mapa de `CLAUDE.md`, enmienda de inventario
  355 en `specs/F-006-mcp-azure/design_detalle.md`.
- **`azure-apps`**: `pull --rebase` sin conflicto («Already up to date»), sección F-166 y el consumo a
  102 tablas en `datamart_seg_anual.md`. Commit **`73e11b2`** (solo ese fichero). Y commit **`15219de`**:
  `sigrid_conocimiento/datamart_modelo.yaml` regenerado con `python main.py generar-conocimiento-sigrid
  --destino <azure-apps>/sigrid_conocimiento` (lo exige `test_f173_azure_apps_no_diverge_de_lo_generado`;
  solo cambia `R-SIGRID-CON`, fichero generado de ESTE proyecto). **Sin push** (`main` queda `ahead 2`).

## Ficheros

| Fichero | Cambio |
|---|---|
| `etl_sigrid/domain/ficha_obra.py` | mapas y función (T2) |
| `config/tables_sigrid.yaml` | `auxdel` tras `auxemp` (T4) |
| `sql/maestro/01_obras.sql` | 23 columnas, laterales, cabecera y `COMMENT` (T5) |
| `sql/cierre/05_views_cabecera.sql` | 3 columnas, lateral, cabecera y `COMMENT` (T6) |
| `sql/personal/07_obra_personas.sql` | nuevo (T7) |
| `application/steps/build_personal_step.py` | sub-paso y docstring (T7) |
| `config/diccionario/{raw,maestro,cierre,personal,00_global}.yaml` | T9 |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` | T10 |
| `tests/test_f166_{dominio,sql,diccionario}.py` | nuevos: 32, 54 y 51 tests (`sql`: 50 + 4 del ciclo 1) |
| Tests ajustados (pines que F-166 mueve, cada uno con su comentario) | `f040_ingesta`, `f066_ingesta_raw`, `f074_ingesta_censo`, `f085_sql`, `f090_ingesta_sql`, `f097_ingesta_descompuestos`, `f138_ingesta_sql`, `f140_paso`, `f156_ingesta_sql`, `f169_ingesta` (102 tablas); `f085_diccionario`, `f090_diccionario`, `f138_diccionario`, `f169_diccionario` (102 en textos); `f102_obra_principal`, `f162_fichas_por_empresa` (columnas al final); `f118_coeficientes` (SELECT exterior); `f057_personal`, `f085_sql`, `f101_cabecera_parte` (sub-paso nuevo); `f141_perfil_restringido` (aviso en la ficha nueva); `f147_presupuesto_contexto` (tope con motivo) |
| `progress/current.md`, `specs/F-006-mcp-azure/design_detalle.md` | recuentos, MANUAL, inventario |

Commits: `5a85a00` T1 · `476de3a` T2 · `fe9d990` T3 · `cdf32b9` T4 · `1e38cb9` T5 · `5247161` T6 ·
`4574772` T7 · `868fd27` T8 · `4f2aa1e` + `b58a68c` T9 · `fbf9de3` T10 · `5795440` T11 · `e969244` T12 · cierre.

## Desviaciones y decisiones (justificadas)

1. **`cargo_de_campo_extendido` limpia solo ESPACIOS** (`strip(" ")`), no todo blanco: `BTRIM(x)` de
   Postgres sin segundo argumento solo quita espacios, y R6 pide que dominio y SQL digan lo mismo. Un
   test fija que `"\t10"` da `None`. R5 dice «espacios alrededor»: se cumple.
2. **La docstring del dominio no nombra `conext`**: `test_f162_r6_conext_no_interviene` veta esa palabra
   en el código de `ficha_obra.py` (el criterio de la ficha por defecto no la usa). Se habla de «+DATOS /
   campo extendido»; el SQL sí la nombra.
3. **`clave_negocio` de `personal.obra_personas` = `[obra_id, cargo, persona_id]`**: el diseño admite dos
   personas en el mismo cargo si Sigrid un día las guarda; con `[obra_id, cargo]` la ficha mentiría.
4. **Tope de `contexto_bbdd` 39.547 → 39.653** (+106, la ficha recomendada nueva con dos preguntas), con
   su entrada en la historia del test, como F-169 y F-160.
5. **Tests ajenos que F-166 mueve** (tabla de arriba): sus pines eran «lo último» de un objeto (última
   columna, último sub-paso, último `SELECT` del fichero, 101 tablas). Se amplían sin aflojarlos: siguen
   exigiendo la lista entera y en orden, y la cola de F-166 se importa de `tests/test_f166_sql.py`.
6. **Sin comentarios en línea con `,` o `;`** en las columnas nuevas de `01_obras.sql`: el troceador de
   `test_f102_obra_principal.py` no quita comentarios de final de línea y se rompía con ellos.
7. **`azure-apps`: dos ficheros, no uno.** El brief decía «solo `datamart_seg_anual.md`»; F-173 (en `main`
   desde antes de esta rama) obliga además a regenerar `datamart_modelo.yaml`, que es de este proyecto y
   lo escribe su generador. Commit aparte (`15219de`), mismo protocolo (`pull --rebase` limpio, sin push).
8. **Pendiente fuera de mi alcance (bloquea la puerta, ajeno a F-166)**: `tests/test_f003_infra.py::r4`
   falla en `main` y aquí por un GUID (la ruta del scratchpad de la sesión) en la línea 1 de
   `progress/mutacion_F-111.md`. Con `-x`, `init.sh` se para ahí (test 378). No lo toco (fichero de
   F-111); el arreglo es cambiar esa ruta por `<scratchpad>/mutacion_F-111_oficial.md`. Anotado en
   `current.md`.

## Fase RED (trazas reales)

`python -m pytest tests/test_f166_dominio.py -q -p no:cacheprovider` antes de T2 → **29 failed in 1.61s**:
```
E       AttributeError: module 'etl_sigrid.domain.ficha_obra' has no attribute 'CARGOS_CAMPO_EXTENDIDO'
E       AttributeError: module 'etl_sigrid.domain.ficha_obra' has no attribute 'CARGOS_FICHA'
E       AttributeError: module 'etl_sigrid.domain.ficha_obra' has no attribute 'cargo_de_campo_extendido'
```
Tras T2: 32 passed (con `test_f162_*`: 138 passed).

`python -m pytest tests/test_f166_sql.py -q -p no:cacheprovider` sobre el árbol de `main` (T3) →
**42 failed, 8 passed in 28.68s**. Las 8 verdes son guardas que ya se cumplían (no `raw.emp` en
`maestro`, sin columnas de nombre de persona, uniones por clave primaria, sin `WHERE`, la cabecera no lee
personas, permisos intactos, y dos que pasan en vacío sin laterales de cargo). Extractos:
```
>       assert len(nombres) == len(set(nombres)) == 102
E       AssertionError: assert 101 == 102
>       assert set(_laterales_de_cargo()) == set(fo.CARGOS_CAMPO_EXTENDIDO)
E       AssertionError: assert set() == {'10', '20', '25', '5'}
E       AssertionError: assert ['obra_id', '...ha_baja', ...] == ['obra_id', '...ha_baja', ...]
E         Right contains 23 more items, first extra item: 'delegacion_id'
E         Right contains 3 more items:
E         {'aa': 'NULLIF(o.almmatide, 0)',
E          'al': 'NULLIF(o.almide, 0)',
E       AssertionError: falta `auxdel` en config/tables_sigrid.yaml (R1)
E       AssertionError: falta personal/07_obra_personas.sql (R17)
```
Tras T4-T7: 50 passed.

`python -m pytest tests/test_f166_diccionario.py -q -p no:cacheprovider` antes de T9 (T8) →
**50 failed, 1 passed in 2.96s** (la verde: «maestro no anuncia nombres de persona», guarda):
```
E       AssertionError: falta la ficha de personal.obra_personas
E       KeyError: 'incremento_precio_compra'
E       assert 90 == 91
```
Tras T9-T11: 51 passed.

## Tabla MANUAL de mutantes del SQL (para T16 y el reviewer)

`harness.mutacion` no muta SQL. Script en el scratchpad: aplica cada mutante al fichero, corre
`tests/test_f166_sql.py` y restaura (árbol limpio después, comprobado con `git status`).
**34 mutantes, 34 muertos, 0 supervivientes** (M31-M34, del ciclo 1).

| # | Fichero | Mutante | Lo mata |
|---|---|---|---|
| M01-M04 | 01_obras | `'25'`→`'26'`, `'20'`→`'21'`, `'5'`→`'15'` (la versión), `'10'`→`'1'` | r6 (×2) y r13 del código |
| M05 | 01_obras | `p20.persona_id AS delegado_id` | r6 columna de su cargo, r14 |
| M06 / M07 | 01_obras | `al` por `ageide` / `aa` por `empide` (nombre y código de persona por la puerta del almacén) | r12, r14 uniones exactas, r14 solo id |
| M08 | 01_obras | `c.emp` en `clave_obra_potencial` | r11 |
| M09 / M16 / M17 | 01_obras | sin `NULLIF` en `delide` / `ageide` / `valn` | r8+r16 / r6+r13+r14 / r13+r14 |
| M10 / M11 | 01_obras | `o.tipute <> 0` sin `COALESCE` / `= 0` | r9 |
| M12 | 01_obras | `NULLIF(o.inccom, 0)` | r10 |
| M13 / M15 | 01_obras | lateral de delegación sin `LIMIT 1` / `JOIN LATERAL` interior | r8, r15, r16 |
| M14 | 01_obras | lateral '10' sin `x.conide = o.ide` | r13 |
| M18-M20 | 05_cabecera | lateral por `cenide`, `de.cod AS nombre_delegacion`, sin `NULLIF` | r16 |
| M21 / M22 | 07_personas | sin `JOIN raw.obr` / `LEFT JOIN raw.obr` (R18) | r18 |
| M23 / M24 / M30 | 07_personas | CASE `'15'`, IN sin `'10'`, `ELSE 'OTRO'` | r6 |
| M25 / M26 | 07_personas | `pe.cod AS nombre_persona` / `pe.cod` en `clave_obra` (número de afiliación) | r17, r19 (×2) |
| M27 | 07_personas | sin `COALESCE(x.valn, 0) <> 0` | r17 |
| M28 | 07_personas | `ageide` como `TECNICO_RESPONSABLE` | r6 |
| M29 | 07_personas | `LEFT JOIN raw.emp` | r19 |
| M31-M33 / M34 | 01_obras / 07_personas | `LEFT JOIN raw.con po\|al\|aa` / `pe` → `JOIN` | r15 uniones `LEFT` exactas / r17 `LEFT` de la persona |

Límite declarado: son tests de TEXTO. No ejecutan el SQL (no hay sandbox para F-166: el diseño no la
pide y el worktree no tiene `.env`); que el SQL compile y dé las cifras lo cubren T13-T14 tras la nocturna.

## Evidencias

| Evidencia | Resultado |
|---|---|
| Tests de F-166 | `test_f166_dominio` 32, `test_f166_sql` 54, `test_f166_diccionario` 51: **137** (en el ciclo 1, abajo) |
| Suites tocadas o afectadas | ver «Salida de los tests» abajo |
| Cobertura de `ficha_obra.py` | **100 %** (27 sentencias, 4 ramas; `coverage run --branch` con `test_f166_dominio` + `test_f162`) |
| Cobertura de líneas cambiadas (`PUERTA COBERTURA`) | la mide el líder en T15 (la del worktree sale en el `init.sh` de abajo) |
| Mutación Python (`harness.mutacion`) | NO lanzada (T16, del líder, tras el reviewer) |
| Mutación SQL MANUAL | **34/34 muertos** (tabla de arriba) |
| Capa e2e | N/A (`CAPA E2E: N/A`, sin `harness/servicios.json`) |

### Salida de los tests

Sin `.env` la suite entera (17.814 tests, sin xdist, CPU compartida) no cabe: se pasó por tramos.
- **`pytest tests` hasta el 25 %** (4.467): 23 F = el GUID de F-111 + 22 de CLI/`get_settings()` (sin `.env`).
- **F-006 restantes** (1.711): los mismos 21 + `fuente_que_gobierna::r9`, real (`R-SIGRID-CON` sin
  `auxdel`) → `b58a68c`; y F-173 (`datamart_modelo.yaml`) → `15219de`. Después: **400 passed**.
- **144 ficheros más que nombran algo de F-166**, en tres trozos: **5.497 passed, 207 skipped, 57 failed**;
  los 57, `CliRunner` sobre `main.cli` muerto en `get_settings()` (`SigridApiSettings`), ninguno de F-166.
- Ficheros ajustados: aquí los di por verdes y `test_f102` r24[personal] estaba ROJO (lo cazó el
  reviewer). Corregido y repasados TODOS sobre el árbol final en el «Ciclo 1».

### `bash harness/init.sh` (worktree, sin `.env`)

`exit 1`, con tres KO y ninguno de F-166:
```
[KO] Falta .env — copiar de .env.example
FAILED tests/test_f003_infra.py::test_f003_r4_sin_secretos_ni_identificadores_en_infra_y_spec
1 failed, 377 passed, 1 skipped in 294.55s (0:04:54)
[KO] PUERTA COBERTURA: 83.3% de 6 líneas cambiadas cubiertas (5/6, umbral 90% (del nivel critico), nivel critico; diff desde 6cbf57f120, merge-base con main)
[OK] PUERTA TAMAÑO: F-166 dentro de los topes (requirements 133/150, design 218/250, impl 194/220)
[OK] PUERTA CARRIL: N/A (F-166 es de nivel critico: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: declara el proyecto como servicio para usar la capa e2e)
```
Cobertura medida sobre la suite cortada por `-x` en el test 378 (GUID de F-111, ya arreglado): los tests
de F-166 no corren. Directa sobre `ficha_obra.py`: **100 %**. La que vale es la de T15.

## Ciclo 1 (review CHANGES_REQUESTED, `f21d3dc`)

1. **`2ce0285`**: el comentario de `personal/07_obra_personas.sql:37` decía «como en `maestro.v_obra_fichas`»
   y `test_f102_r24_retenciones_y_personal_no_leen_la_vista[personal]` veta ese nombre en `personal/`.
   Ahora «como `maestro.obras.clave_obra`»; la guarda, intacta. `test_f102` + `test_f166_sql`: 162 passed.
2. **`78ffba4`**: RED primero. Con los tests de antes, los cuatro mutantes `LEFT JOIN`→`JOIN` (`po`, `al`,
   `aa` en `01_obras`; `pe` en `07`) **sobrevivían**: `M31 SUPERVIVIENTE | 50 passed in 6.89s` (y M32-M34
   igual). Nuevos `test_f166_r15_las_uniones_nuevas_a_con_son_left_exactas` (×3) y
   `test_f166_r17_la_persona_se_une_con_left_exacto`, que fijan la unión entera. Con ellos, los cuatro mueren:
   ```
   M31 MUERTO | 1 failed, 53 passed in 8.69s
       E   AssertionError: LEFT JOIN raw.con po ON po.ide = NULLIF(o.obrpotide, 0)
   M34 MUERTO | 1 failed, 53 passed in 8.23s
       E   assert 'LEFT JOIN raw.con pe ON pe.ide = c.persona_id' in ('JOIN raw.con co ON co.ide = c.obra_id', 'JOIN raw.con pe ON pe.ide = c.persona_id')
   ```
3. **`d8463a9`**: `current.md` con F-166 en `in_review` y el GUID de `mutacion_F-111.md` como arreglado (`2b9c421`).

Sobre el árbol final (`d8463a9`), los 21 ficheros ajenos que ajusté + los tres de F-166 +
`f006_fuente_que_gobierna` + `f173`: **`1754 passed, 8 skipped, 339 warnings in 369.99s`**, `exit 0`.

## Pendiente

- **T15** (líder): la puerta en una copia con `.env`. Antes, el GUID de `progress/mutacion_F-111.md`
  (punto 8 de desviaciones), o `-x` parará en el test 378.
- **T16** (líder, tras el reviewer): `python -m harness.mutacion --feature F-166` sobre `ficha_obra.py`
  y la tabla SQL de arriba en `progress/mutacion_F-166.md`.
- **T13 y T14** (humano, tras la nocturna con la imagen nueva): comandos y esperado en `current.md`.
  Después `check-diccionario`, `publicar-diccionario` (autoriza el humano) y reinicio de `mcp-bbdd`.
- **Push** (humano): la rama y `azure-apps` (`73e11b2` y `15219de`; `pull` antes del `push`).
- **Negocio**: la delegación está en 35 de 928 fichas y solo se completa en Sigrid.
- **Procesos**: ninguno mío vivo (ciclo 1 incluido). Quedan el `tail -f` de `scratchpad/f111/mutacion.log` (13-12)
  y `mantener_despierto.ps1` de la sesión: no los lancé yo y no los toco.
- Fuera de alcance (D3, D5, D6, D7): área y división, el nombre del técnico en la cabecera, la alarma
  de fechas incoherentes y la versión de planificación.
