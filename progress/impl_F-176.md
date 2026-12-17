<!-- progress/impl_F-176.md -->
# F-176 · Informe del implementer · el historial de procesos de los efectos

Rama `feature/F-176-historial-efectos` (worktree `.claude/worktrees/f176`), desde `3826fd5`. Rigor
`critico`. Spec aprobada el 2026-12-16 (D1-D7 en (a)). Hechas T2-T9 y T13; T10 y T11 son MANUAL
(preparadas abajo); T12 (mutación) y T14 (la puerta con `.env`) son del líder.

## Qué cambió

Dos tablas nuevas en `build_tesoreria`, a partir de `raw.rac` y sin ingesta nueva:
`tesoreria_restringida.efecto_procesos` (la COMPLETA, con la marca `restringido` LEÍDA del efecto) y
`tesoreria.efecto_procesos` (la GENERAL, por JOIN a `tesoreria.efectos`, con una guarda `DO` de tres
cuentas). Mismo formato que `compras.documento_procesos` con los nombres de la cartera. El reparto,
escrito una vez como oráculo puro en `domain/efecto_procesos.py`.

## Ficheros

| Fichero | Qué | Tarea |
|---|---|---|
| `etl_sigrid/domain/efecto_procesos.py` (nuevo) | `TIPOS_EFECTO` (importados de `domain/tesoreria.py`), `ESQUEMA_GENERAL`, `ESQUEMA_RESTRINGIDO`, `esquemas_del_paso` | T2 |
| `sql/tesoreria/00_setup.sql` | Las dos tablas (`IF NOT EXISTS`, 22 + 1 columnas en el orden de R9), 3 índices cada una; cabecera «Cinco tablas» | T3 |
| `sql/tesoreria/03b_efecto_procesos_completo.sql` (nuevo) | `TRUNCATE` + `INSERT` de la completa (design §5) | T4 |
| `sql/tesoreria/03c_efecto_procesos_general.sql` (nuevo) | `TRUNCATE` + `INSERT` de la general por JOIN y la guarda `DO` (design §6) | T5 |
| `application/steps/build_tesoreria_step.py` | `SUB_PASOS` + `efecto_procesos_completo` y `efecto_procesos_general` tras `03`; docstring | T6 |
| `config/diccionario/tesoreria.yaml` | Ficha `efecto_procesos` (R19); puntero en `efectos`; cabecera | T7, T8 |
| `config/diccionario/tesoreria_restringida.yaml` | Ficha `efecto_procesos` (R20); puntero en `efectos`; cabecera | T8 |
| `config/diccionario/compras.yaml` | `documento_procesos`: de la factura a los pasos de su efecto (R21) | T8 |
| `config/diccionario/00_global.yaml` | `version` 91 → 92 con su comentario | T8 |
| `specs/F-006-mcp-azure/design_detalle.md` | Enmienda: inventario 355 → 357 (lo exige `test_f006_r24`) | T7 |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` | El historial y su guarda; el mapa de `tesoreria/` | T9 |
| `../azure-apps/datamart_seg_anual.md` | Sección «El historial de procesos de los efectos (F-176)»: commit `72ec797` en `azure-apps`, solo ese documento, sin push | T9 |
| `tests/test_f176_dominio.py`, `test_f176_sql.py`, `test_f176_diccionario.py` (nuevos) | 17 + 62 + 71 tests (ver abajo) | T2-T9 |
| `tests/test_f037_paso.py`, `test_f141_perfil_restringido.py`, `test_f147_presupuesto_contexto.py` | Tests ajenos, sin aflojar (ver «Tests ajenos») | T6-T8 |

## Decisiones de diseño y desviaciones (todas menores, ninguna cambia la spec)

1. **Tipos explícitos** (la spec no los fijaba): `paso_id`/`efecto_id`/ids `INTEGER` (los de `raw.rac`),
   `sentido VARCHAR(5)` y `codigo_efecto VARCHAR(24)` como en `tesoreria.efectos`, y **los textos de `raw`
   en `TEXT`** (proceso, códigos y nombres de estado, login, nombre): un `VARCHAR` más corto que el de
   Sigrid tumbaría el `INSERT`. `dias_desde_anterior NUMERIC`, `momento TIMESTAMP`.
2. **El tipo del efecto se toma de `raw.con`** (`JOIN raw.con c`), como dice el design §5: la cartera no
   guarda el `tip` del propio efecto. Sin filtro `c.tip IN (25, 24)`: la pertenencia es el JOIN a la
   cartera (T1h: 0 efectos con otro tipo). `TIPOS_EFECTO` queda en el dominio como oráculo documentado.
3. **La guarda lanza un único `RAISE`** con las cinco cifras (`v_personal`, `v_huerfanos`, `v_general`,
   `v_restringidos`, `v_completo`) y el prefijo `efecto_procesos_general:`.
4. **`rows_processed` del test de F-037 a 7 × 12**, no «9 × 10» como dice el design §3: son 11 tablas
   contadas + la carga de hipótesis. Es aritmética del propio cambio, no una decisión.
5. **Presupuesto de F-147 subido a 39.917** (+264 de enrutado: dos fichas recomendadas con dos preguntas;
   la segunda de la restringida se acortó 20 caracteres). Es el procedimiento de `CONVENTIONS.md`.
6. **Inventario de F-006 a 357** en `design_detalle.md` (enmienda F-176), como hizo F-166.
7. Commits limpios por tarea con una excepción declarada: **entre T4 y T7 `test_f037_paso.py` y los
   `run-all` de F-024/F-047/F-148 estuvieron rojos** (fichero SQL sin sub-paso, y luego tablas sin
   ficha); en T6 y T8 quedan verdes. Es el orden de `tasks.md`.

## Tests ajenos tocados (sin aflojar)

- `tests/test_f037_paso.py`: la lista exacta de `SUB_PASOS`, las tablas contadas, `rows_processed` y el
  log de filas ganan los dos sub-pasos. Siguen fijando el orden COMPLETO: es más estricto, no menos.
- `tests/test_f141_perfil_restringido.py`: `NO_DISPONIBLES` gana `efecto_procesos` en `tesoreria.yaml`
  (la ficha nueva lleva el aviso; sin esto, `test_f141_r28_ninguna_otra_ficha_lleva_el_aviso` falla).
- `tests/test_f147_presupuesto_contexto.py`: `PRESUPUESTO_MAX` 39.653 → 39.917 con su entrada de motivo.

## Fase RED (trazas reales; comando `python -m pytest <fichero> -q -p no:cacheprovider`)

Intérprete: `.venv` del repositorio principal (el worktree no tiene `.venv` ni `.env`).

**T2 · R5, el oráculo** (`tests/test_f176_dominio.py`, antes de crear el módulo):
```
E   ImportError: cannot import name 'efecto_procesos' from 'etl_sigrid.domain' (...\etl_sigrid\domain\__init__.py)
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 1.49s
```
**T3 · R9, R16, R18, las tablas** (`tests/test_f176_sql.py`, antes de tocar `00_setup.sql`):
```
FAILED tests/test_f176_sql.py::test_f176_r9_columnas_en_su_orden[completa] - ...
FAILED tests/test_f176_sql.py::test_f176_r9_la_clave_es_el_paso[tesoreria.efecto_procesos]
FAILED tests/test_f176_sql.py::test_f176_r16_los_indices[efecto_id, orden-tesoreria.efecto_procesos]
FAILED tests/test_f176_sql.py::test_f176_r18_las_tablas_estan_en_sus_dos_esquemas_y_en_ninguno_mas
15 failed, 4 passed in 4.43s
```
**T4 · R1, R3, R4, R11-R15, la completa** (antes de escribir `03b`):
```
FAILED tests/test_f176_sql.py::test_f176_r1_r4_solo_pasos_de_un_efecto_de_la_cartera
FAILED tests/test_f176_sql.py::test_f176_r1_la_marca_se_lee_de_la_cartera - A...
FAILED tests/test_f176_sql.py::test_f176_r3_ninguno_de_los_dos_escribe_el_criterio_de_personal[03b_efecto_procesos_completo.sql]
FAILED tests/test_f176_sql.py::test_f176_r11_los_estados_se_traducen_por_la_pareja
FAILED tests/test_f176_sql.py::test_f176_r13_la_hora_es_literalmente_la_de_f085
FAILED tests/test_f176_sql.py::test_f176_r14_el_login_y_el_nombre_como_f085
25 failed, 19 passed in 8.29s
```
**T5 · R2, R6, R7, la general y la guarda** (antes de escribir `03c`):
```
FAILED tests/test_f176_sql.py::test_f176_r2_la_pertenencia_se_hereda_de_la_cartera_general
FAILED tests/test_f176_sql.py::test_f176_r6_a_ningun_paso_de_un_efecto_marcado
FAILED tests/test_f176_sql.py::test_f176_r6_b_ningun_paso_fuera_de_la_cartera_general
FAILED tests/test_f176_sql.py::test_f176_r6_c_general_mas_restringidos_es_la_completa
FAILED tests/test_f176_sql.py::test_f176_r7_cualquiera_de_las_tres_lanza_con_las_cifras
FAILED tests/test_f176_sql.py::test_f176_r3_ninguno_de_los_dos_escribe_el_criterio_de_personal[03c_efecto_procesos_general.sql]
15 failed, 42 passed in 10.22s
```
**T6 · R8, R17, el orden** (`test_f037_paso.py test_f140_paso.py test_f176_sql.py`, antes de `SUB_PASOS`):
```
FAILED tests/test_f037_paso.py::test_f037_r17_los_sub_pasos_en_orden_con_su_tabla
FAILED tests/test_f037_paso.py::test_f037_r17_encadena_los_sql_y_cuenta_sus_tablas
FAILED tests/test_f176_sql.py::test_f176_r8_detras_de_la_cartera_y_delante_de_f140
FAILED tests/test_f176_sql.py::test_f176_r17_los_dos_sub_pasos_con_su_tabla
8 failed, 99 passed, 350 warnings in 17.50s
```
**T7 · R19, la ficha general** (`tests/test_f176_diccionario.py`, antes de la ficha):
```
FAILED tests/test_f176_diccionario.py::test_f176_r19_la_general_con_todas_sus_columnas_en_orden
FAILED tests/test_f176_diccionario.py::test_f176_r19_empieza_por_el_aviso_del_perfil_restringido
FAILED tests/test_f176_diccionario.py::test_f176_r16_check_unicidad_comprueba_la_clave_de_la_general
42 failed, 2 passed in 16.06s
```
**T8 · R20, R21** (antes de la ficha restringida, los punteros y la versión): `23 failed, 45 passed in 11.40s`
(`test_f176_r20_*`, `test_f176_r21_las_fichas_vecinas_apuntan_al_historial[...]`, `test_f176_r21_la_version_sube`).

**T9 · R22, documentos**: los textos de `ARCHITECTURE.md` y `CLAUDE.md` se escribieron ANTES que su test
(lo declaro); la traza RED se tomó ejecutando el test sobre una copia del commit base `3826fd5`:
```
E           AssertionError: ARCHITECTURE.md no dice «F-176» (R22)
FAILED tests/test_f176_diccionario.py::test_f176_r22_arquitectura_explica_el_historial_y_su_guarda
FAILED tests/test_f176_diccionario.py::test_f176_r22_el_mapa_de_claude_lo_cita
2 failed, 1 skipped, 68 deselected in 1.67s
```

## Qué se verificó (resultado real)

Todo con el intérprete del `.venv` principal, en el worktree, sin red ni BBDD.

| Qué | Resultado real |
|---|---|
| Los tres ficheros de F-176 (`test_f176_dominio/sql/diccionario.py`) | **149 passed, 1 skipped in 15.32s** (el skip: `test_f176_r22_azure_apps`, que no encuentra `azure-apps` junto al worktree; comprobado a mano contra `C:/Users/pgris/PycharmProjects/azure-apps/datamart_seg_anual.md`: los cinco términos están) |
| T3 `test_f176_sql.py test_f037_sql.py` | 115 passed |
| T4 `test_f176_sql.py test_f085_sql.py` | 78 passed |
| T6 `test_f037_paso.py test_f140_paso.py test_f176_sql.py test_f150_albaranes.py test_f150_saldo.py` | 204 passed |
| T8, y todo lo que lee el diccionario o la nocturna (19 ficheros: F-006 fichas/cobertura/formato/publicación/frescura, F-085 y F-037 diccionario, F-141, F-147, F-149, F-047 nocturna, F-148 ×2, F-024, F-037 y F-140 paso y los de F-176) | **2249 passed, 374 skipped, 2 failed in 1336.77s**. Fallos: `test_f141_r28_ninguna_otra_ficha_lleva_el_aviso` (mi puntero en `compras.documento_procesos` copiaba la frase del aviso; reescrito y re-ejecutado: F-141 + F-176 + F-085 diccionario, **274 passed, 4 skipped**) y `test_f024_r19_la_ayuda_ensena_el_umbral_y_el_paso_por_defecto`, **ajeno y de entorno**: falla igual en el commit base `3826fd5` (medido en una copia: `1 failed, 172 passed`), por la falta de `.env` en el worktree |
| T9 `test_f176_diccionario.py test_f037_diccionario.py` | 92 passed, 2 skipped (los dos de `azure-apps`, por la ruta; comprobados a mano) |
| Cobertura de las líneas cambiadas (medida dirigida: `coverage run` de F-176 + F-037/F-140 paso y `python -m harness.cobertura --base main --cov <json>`) | `PUERTA COBERTURA: 100.0% de 14 líneas cambiadas cubiertas (14/14, umbral 90% (del nivel critico), nivel critico; diff desde bf8eb0ad94, merge-base con main)` |

**`bash harness/init.sh` NO se ha ejecutado**: el worktree no tiene `.env` y la sección 5 lo exige (ver
la memoria «La puerta completa, fuera del worktree»); es T14, del líder. Tampoco la suite entera: el
bloque de 19 ficheros de arriba es lo que toca el cambio (todo lo que lee `build_tesoreria`, los
`SUB_PASOS`, el diccionario y la nocturna simulada).

**El SQL no se ha ejecutado contra ningún Postgres** (los tests leen su texto, como F-037 y F-085; el
`.env` de la sandbox no existe aquí). Su ejecución real es T10.

## Verificaciones MANUAL preparadas (T10, T11: humano, contra el Postgres LOCAL/dev del `.env`)

**T10 (R23, R25)**: `python main.py build-tesoreria` → SUCCESS, con la guarda de `03c` pasada. Después:
```sql
BEGIN READ ONLY;
SELECT orden, proceso, estado_origen_codigo, estado_destino_codigo, fecha, hora,
       asiento_id IS NOT NULL AS con_asiento, es_ultimo
FROM tesoreria.efecto_procesos WHERE efecto_id = 2869178 ORDER BY orden;
SELECT pg_size_pretty(pg_total_relation_size('tesoreria.efecto_procesos')),
       pg_size_pretty(pg_total_relation_size('tesoreria_restringida.efecto_procesos'));
ROLLBACK;
```
Esperado (T1g, `progress/spec_F-176.md` §6): **2 filas**. 1 · «Aprobar factura» PDT → APR, 2026-11-27
13:05:36, sin asiento, `es_ultimo` falso. 2 · «Emisión de carta de pago» APR → EMI, 2026-12-11 13:20:46,
sin asiento, `es_ultimo` verdadero (último = EMI). Anotar del log la duración de los sub-pasos
`efecto_procesos_completo` y `efecto_procesos_general` (estimado 1-3 min frente a los 9 min 16 s de
`build_tesoreria` y las 5 h 17 min 15 s de la nocturna del 2026-12-16) y los dos tamaños (≈ 100-150 MB).

**T11 (R24)**, ±0,5 puntos contra T1:
```sql
BEGIN READ ONLY;
SELECT sentido, restringido, count(*), count(DISTINCT efecto_id), count(asiento_id),
       count(*) FILTER (WHERE proceso_id IS NULL), count(nombre_usuario),
       avg((encaja_con_anterior)::int)
FROM tesoreria_restringida.efecto_procesos GROUP BY 1, 2;
SELECT count(*) FILTER (WHERE p.estado_destino_id = e.estado_codigo), count(*)
FROM tesoreria_restringida.efecto_procesos p
JOIN tesoreria_restringida.efectos e USING (efecto_id) WHERE p.es_ultimo;
SELECT (SELECT count(*) FROM tesoreria.efecto_procesos) AS general,
       (SELECT count(*) FROM tesoreria_restringida.efecto_procesos) AS completa;
ROLLBACK;
```
Esperado (T1a-T1f): PAGO no restringido 511.312 pasos de 209.522 efectos; PAGO restringido 52.086 de
28.659; COBRO 18.543 de 17.249 (con asiento 13.548; fuera de catálogo 6.843). Pagos: con asiento 222.157
y fuera de catálogo 141.941 entre las dos filas de PAGO. Nombre: 560.294 de 581.941 (96,3 %). Último =
estado actual: 237.931 + 17.223 de 255.430 (99,9 %). General 529.855, completa 581.941.

## Pendiente (fuera de mi alcance)

- **T12** (líder): `python -m harness.mutacion --feature F-176` sobre `domain/efecto_procesos.py`.
- **T14** (líder): `bash harness/init.sh` con `.env` (en el worktree falta).
- **T10, T11** (humano), arriba. Y, tras el merge, publicar el diccionario v92 con la imagen del job y
  reiniciar `mcp-bbdd` para que vea las fichas nuevas (no cambia su lista blanca).
- `azure-apps`: commit aparte, **sin push**. El humano hace `git pull` y `git push` en `azure-apps`.

## Evidencias

| Evidencia | Valor real |
|---|---|
| Tests de la feature | 150 (17 dominio + 62 SQL + 71 diccionario): **149 passed, 1 skipped in 15.32s** |
| Tests ajenos afectados (bloque de 19 ficheros) | 2249 passed, 374 skipped; 1 fallo de entorno preexistente (`test_f024_r19`, rojo también en la base) |
| Cobertura de las líneas cambiadas | **100,0 % (14/14)**, umbral 90 % del nivel `critico` (medida dirigida, no la de `init.sh`) |
| Mutantes generados / supervivientes | 4 generados, 3 candidatos, **3 muertos, 0 supervivientes**, 1 worker; campaña **NO VÁLIDA** por base ajena (`test_f019_plugin.py`, reloj); RM4 4/4 en verde (`progress/mutacion_F-176.md`) |
| Tiempo de la suite | los tres ficheros de F-176, 15,32 s; el bloque de 19 ficheros, 1.336,77 s (22 min 17 s) |
| Capa e2e | N/A: ETL sin interfaz; ningún requisito `(capa: e2e)` |
| `bash harness/init.sh` | Líder, con `.env`, sobre `9c9ff64`: **15228 passed**, 2763 skipped, cobertura 14/14, EXIT=0 |

## Pasada 2 (2026-12-16, tras `review_F-176.md` CHANGES_REQUESTED)

- **H1** `test_f176_diccionario.py`: `contiene(descripcion, "perfil restringido")`, sin comparación cruda.
- **H2 + H5** `current.md`, entrada de F-176: «Diccionario v92 (SIN PUBLICAR): 357 objetos, 3193 columnas
  y 180 de consumo», y T10 y T11 copiadas con sus consultas exactas y lo esperado, como F-166.
- **H3 (test ajeno)** `test_f166_diccionario.py::test_f166_r24_version_91_con_su_historia`: `== 91` → `>= 91`,
  como F-169, F-171 y F-175. Es el trinquete de la versión: no afloja nada.
- **H4** fila de `azure-apps` en «Ficheros»: commit `72ec797`, solo ese documento, sin push.
- **O3** `main.py`, ayuda de `build-tesoreria`: «las tablas» y las líneas de `03b`/`03c` y `04`-`10`. Ningún test la lee.
- Tests (`f006_copias`, `f006_contexto`, `f166_diccionario`, `f176_*`, `f141`, `f147`, y `f024_cli`, `f037_paso`,
  `f140_paso` por `main.py`): **541 passed, 3 skipped, 1 failed in 100.59s**. El fallo es `test_f024_r19`,
  el de entorno de la pasada 1 (rojo también en la base: ayuda vacía sin `.env`, `'30' in ''`).
- Aviso al líder: la cabecera de F-176 en `current.md` (texto del líder) nombra a una persona; no la toco.
