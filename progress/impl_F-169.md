# F-169 · Informe del implementer (`critico`)

Rama `feature/F-169-cobros-agr-retencion-cliente`, commits `f9d4e5e` (T1) a `70d0f2a` (T11), uno
por tarea, más `6d0547d` (lo que destapó la suite completa, de T10) y el de cierre. T12 (mutación) en la pasada de campaña, tras el APPROVED; T13 y T14 MANUAL (preparadas en
`progress/current.md`, sin ejecutar ni correo); T15, la puerta con `.env`, del líder.

## Qué cambió

- **Ingesta (T2)**: `cypcyp` entra en `config/tables_sigrid.yaml` (101 tablas), entera, sin `usu` ni
  `hor`. Los nueve tests que contaban 100 tablas pasan a 101.
- **Oráculo (T3)**: `etl_sigrid/domain/ventas_conciliacion.py`: reparto de la cadena AGR/DIV con sus
  guardas (`ErrorCadena`), categorías de factura, cobro y efecto sin origen, prorrateo con redondeo
  acumulado y `conciliar_cuenta` (partidas + residuo).
- **Retenciones (T4)**: `retenciones/08_saldo_cliente.sql` publica `retenciones.apuntes_contables_cliente`
  (clase de F-104 + `origen_apunte` por `raw.rac`, guarda R11) y `saldo_contable_cliente` se agrega de
  ella (misma cifra: la sandbox de F-104 da los mismos saldos).
- **Lo agrupado (T5)**: `ventas/04b_cobro_agrupado.sql` → `ventas.cobro_agrupado_factura` (WITH
  RECURSIVE sobre `cypcyp`, pesos en NUMERIC(38,18), guardas R31 y R8 antes de tirar nada) y su
  sub-paso `cobro_agrupado` tras `enlace`.
- **Cobro (T6)**: `v_factura_cobro` gana cinco columnas al final; `v_seguimiento_certificacion` lee
  los totales.
- **06b (T7)**: solo `retencion_factura`, con `agrupado_viva` y `agrupado_liquidada` al final.
- **06d (T8)**: `ventas/06d_conciliacion_retencion.sql`: guarda R31, `retencion_conciliacion`
  (FACTURA, EFECTO, COBRO, ASIENTO, RESIDUO; cinco índices únicos parciales), guarda R15 después de
  construir, `retencion_cuenta` (+10 columnas, `diferencia_sin_explicar` = residuo),
  `v_retencion_cliente` (+10) y `v_retencion_obra`. Sub-paso `conciliacion_retencion` entre
  `contraste` y `guardas`.
- **Diccionario (T10)**: v89, fichas de `raw.cypcyp`, `retenciones.apuntes_contables_cliente`,
  `ventas.cobro_agrupado_factura`, `retencion_conciliacion`, `v_retencion_obra` y las columnas nuevas;
  fuera toda frase «el AGR no se atribuye»; `R-VENTAS-TRES-CIFRAS` y `R-SIGRID-CON` (101 tablas)
  actualizadas. **353 objetos, 3116 columnas, 177 de consumo** (en `current.md`).
- **Lo que destapó la suite (`6d0547d`)**: `slots=True` en el oráculo, «No se traen 2» en la ficha de
  `raw.cypcyp`, enmienda de recuento (353) en `specs/F-006-mcp-azure/design_detalle.md` y
  `GRUPO_J_F169` en `tests/test_f079_stg_consultable.py`.
- **Documentos (T11)**: `docs/ARCHITECTURE.md` (101 tablas, frontera de `ventas`, `cypcyp`, la frase
  vieja de `tesoreria/01_efectos_completo.sql`, que no se toca) y el mapa de `CLAUDE.md`.

### Ecosistema (`azure-apps`)

`git pull --rebase` antes de editar (al día). Un commit aparte, **`f866d7b`**, sin push, con dos
ficheros: `datamart_seg_anual.md` (101 tablas, sección nueva de F-169, notas en la de F-104 y en la
frontera) y **`sigrid_conocimiento/datamart_modelo.yaml`**, regenerado con `python main.py
generar-conocimiento-sigrid`: es el que genera ESTE repositorio desde `R-SIGRID-CON` (F-173) y
`test_f173_azure_apps_no_diverge_de_lo_generado` lo exige al cambiar «100» por «101». El líder pidió
«solo `datamart_seg_anual.md`»: lo dejo dicho por si prefiere otra cosa (es documento propio de este
proyecto). En la rama local de `azure-apps` hay 7 commits más de otras sesiones sin subir; no se tocan.

## Desviaciones y decisiones (justificadas)

1. **Claves de `cobro_agrupado_factura`**: design pide PK (`efecto_id`, `hoja_id`) y a la vez una fila
   por (efecto, factura). Se agrega por (efecto, factura | motivo) con la hoja MENOR y la profundidad
   MAYOR; PK (`efecto_id`, `hoja_id`) y único (`efecto_id`, `factura_id`). Cumple las dos lecturas.
2. **R31 por fichero**: «al empezar el paso» se implementa en cabeza de `04b` y de `06d` (cada una
   nombra los dos objetos y falla antes de su DROP). Cuando corre `04b`, los sub-pasos 01-04 ya han
   reconstruido: si el reviewer exige la guarda antes de `01`, haría falta un SQL propio delante.
3. **Seguimiento**: `emitido` y `num_efectos` de `v_seguimiento_certificacion` suman también lo
   agrupado; si no, una factura cobrada solo por AGR saldría FACTURADA_SIN_EFECTO (justo lo que D3 arregla).
4. **R11**: la guarda de «asiento con dos facturas» mira solo los asientos que tocan cuentas de
   retención de cliente (en el resto de la contabilidad sí hay asientos con varias facturas).
5. **`asiento_id` = `NULLIF(asiide, 0)`**.
6. **Sin `ROUND(`**: `test_f040_setup_sin_round_y_con_los_importes_casteados` veta `ROUND(` en
   `sql/ventas/`. Los repartos redondean con el cast a `NUMERIC(18, 2)`, que es al céntimo y con la
   mitad hacia fuera, como `ROUND_HALF_UP` del oráculo (las 40 semillas aleatorias lo confirman).
7. **`diferencia_sin_explicar` 0, no NULL**, cuando la cuenta no tiene residuo (antes NULL en CUADRA):
   es una suma de partidas. La sandbox de F-104 cambia sus esperados (raw.rac vacía allí: todos los
   apuntes son ASIENTO, y lo explica el docstring del test).
8. **Tope del contexto 39.360 → 39.547** (`test_f147`), con su motivo en la historia del tope: +187
   de enrutado por las tres fichas recomendadas nuevas. Mismo patrón que F-104, F-127, F-160.
9. `R-VENTAS-TRES-CIFRAS` se acorta respecto al primer borrador (el `resumen` no cambia).

## Tests que solo comparan texto (dicho, como pidió el líder)

`tests/test_f169_sql.py`, `test_f104_ventas_retencion.py`, `test_f040_sql.py`, `test_f169_ingesta.py`
y `test_f169_diccionario.py` comparan TEXTO (orden de sentencias, alias, literales, fichas). La
CONDUCTA de R3-R8, R15-R22 y R24-R27 la prueba `tests/test_f169_sandbox.py` ejecutando el SQL en un
PostgreSQL 16 desechable con los tipos reales de `raw` (ids y fechas `integer`, importes `double
precision`): el caso a mano de design §6 (cuentas 9001/9002/9003: diferencia 485 / -106 / 20; obras
500, 501 y NULL), las cuatro guardas R8 con su mensaje, R31 con cada objeto, R15 con la cuenta y las
dos cifras, y **40 semillas aleatorias SQL = oráculo** partida a partida.

## Fase RED (T1, antes de escribir código)

Comando (Postgres desechable en el scratchpad, puerto 55169):

```
F169_SANDBOX_DSN="host=127.0.0.1 port=55169 user=sandbox dbname=postgres" \
  .venv/Scripts/python.exe -m pytest tests/test_f169_ingesta.py tests/test_f169_dominio.py \
  tests/test_f169_sql.py tests/test_f169_diccionario.py tests/test_f169_sandbox.py -q -p no:cacheprovider -rfE
```

Salida (extracto real; 4.401 líneas):

```
FAILED tests/test_f169_dominio.py::test_f169_r8_un_ciclo_falla_con_el_efecto
FAILED tests/test_f169_dominio.py::test_f169_r16_categoria_factura[-100-0-0-0-FACTURA_FINAL_RETENCION]
FAILED tests/test_f169_sql.py::test_f169_r15_guarda_de_la_suma_despues_de_construir
FAILED tests/test_f169_sql.py::test_f169_r27_agrupado_al_final_de_retencion_factura
FAILED tests/test_f169_sandbox.py::test_f169_sandbox_r3_r7_cobro_agrupado_factura
FAILED tests/test_f169_sandbox.py::test_f169_sandbox_r4_r6_r23_el_reparto_es_el_del_oraculo
FAILED tests/test_f169_sandbox.py::test_f169_sandbox_r15_suma_la_diferencia_de_cada_cuenta
FAILED tests/test_f169_sandbox.py::test_f169_sandbox_r16_r22_cuenta_9001
FAILED tests/test_f169_sandbox.py::test_f169_sandbox_r24_retencion_cuenta
FAILED tests/test_f169_sandbox.py::test_f169_sandbox_r26_v_retencion_obra
E       ImportError: cannot import name 'ventas_conciliacion' from 'etl_sigrid.domain'      (x94)
E       AssertionError: no existe etl_sigrid\infrastructure\postgres\sql\ventas\06d_conciliacion_retencion.sql  (x9)
E       AssertionError: no existe etl_sigrid\infrastructure\postgres\sql\ventas\04b_cobro_agrupado.sql  (x7)
E       AssertionError: falta «CREATE TABLE retenciones.apuntes_contables_cliente AS» en retenciones/08_saldo_cliente.sql
E       AssertionError: falta `cypcyp` en config/tables_sigrid.yaml
E           psycopg.errors.UndefinedTable: relation "ventas.cobro_agrupado_factura" does not exist
E           psycopg.errors.UndefinedTable: relation "ventas.retencion_conciliacion" does not exist
E           psycopg.errors.UndefinedColumn: column "cobrado_agrupado" does not exist
163 failed, 3 passed in 62.87s (0:01:02)
```

Por fichero: dominio 52, sandbox 66, sql 27, diccionario 14, ingesta 4. Los 3 que pasaban en RED
son guardas de regresión (no reintroducir la vista que retiró F-175, la frontera y «el saldo de
cliente es el de hoy»).

Verde, mismo comando tras T8: **190 passed** (con `test_f104_sandbox.py` y `test_f040_sql.py`); tras
T11, `test_f169_*` enteros en verde (67 de sandbox, 52 de dominio).

## Verificaciones por tarea (resultado real)

| Tarea | Verificación | Resultado |
|---|---|---|
| T3 | `pytest tests/test_f169_dominio.py` | 52 passed |
| T5-T6 | sandboxes F-040 + F-160 + F-104 con DSN | 2164 passed |
| T7 | `pytest tests/test_f169_sql.py -k r27 tests/test_f104_ventas_retencion.py` | 4 passed (r27); el resto de F-104 en verde tras T8 |
| T8 | `pytest tests/test_f169_sql.py tests/test_f104_ventas_retencion.py tests/test_f040_pipeline.py` | verde (con T10 para las fichas) |
| T9 | `pytest tests/test_f169_sandbox.py tests/test_f040_sandbox.py tests/test_f104_sandbox.py tests/test_f160_sandbox.py` con DSN | **2231 passed in 78.81s** |
| T10 | `test_f169_diccionario`, `f147`, `f149`, `f006_contexto`, `f104_*`, `f040_diccionario`, `f066`, `f074`, `f085/f090/f138_diccionario` | 596 passed, 3 skipped; 49 passed (contexto) |
| T11 | `pytest tests/test_f169_diccionario.py -k r30` (incluye azure-apps) | verde |

`ruff` sobre los Python tocados: sin avisos nuevos (los 76 que da son de `main.py` y cinco de tests de
F-040/F-104, todos idénticos en `main`).

## Salida de la suite completa

Comando (sin `.env`, con los cuatro DSN de sandbox, bajo `coverage`):
`coverage run -m pytest tests -q --tb=line -p no:cacheprovider -W ignore`, y después
`coverage json` y `python -m harness.cobertura --base main --config harness/rigor.json`.

```
119 failed, 16927 passed, 557 skipped in 7223.36s (2:00:23)
PUERTA COBERTURA: 100.0% de 177 líneas cambiadas cubiertas (177/177, umbral 90% (del nivel critico), nivel critico; diff desde 4228a5067f, merge-base con main)
```

De los 119, **8 eran míos** y están corregidos en `6d0547d` (re-ejecutados: `test_f006_dataclasses_inmutables`,
`test_f006_fichas`, `test_f006_raw_ingesta`, `test_f079_stg_consultable`, `test_f169_dominio`,
`test_f169_diccionario`, `test_f066_ingesta_raw` → **2364 passed, 370 skipped**): las cuatro
dataclasses del oráculo sin `slots=True`; la ficha de `raw.cypcyp` sin «No se traen 2»; el recuento
de `specs/F-006-mcp-azure/design_detalle.md` (enmienda F-169: **353 objetos**); y
`retenciones.apuntes_contables_cliente` sin inventariar en `GRUPO_J_F169` de `test_f079`. Los
**111 restantes** son los de no tener `.env` (`SigridApiSettings` sin `base_url`/`function_key`: CLI,
huellas, `check-*`, `f006_comandos`, `f006_reglas` r9, `f078`, `f108`, `f118`, `f132`...), en los mismos
ficheros que en `main` limpio (el líder citó 113). La puerta con `.env` (T15) es del líder.

## CHANGES_REQUESTED, ciclo 1 (`progress/review_F-169.md`, `ca0e2c2`)

Un commit por cambio; los cuatro aplicados (el 3, con la opción (b) que eligió el humano el 2026-12-11).

- **C1** (`f19a67e`): la ficha `cobro_agrupado_factura.fraccion` dice que las fracciones suman 1
  SIEMPRE (con la fila sin factura) y que lo que una división parcial no pasó a ningún DIV no está
  allí (acaba en el RESIDUO de `retencion_conciliacion`). Aserción nueva en
  `test_f169_diccionario.py` (15 passed).
- **C2** (`b4fc03a`): T13 paso 4 en `progress/current.md` y en `tasks.md`, los cuatro esperados en
  orden: **t, t, f, t**.
- **C4** (`c34137e`): `AGR_A_TERCIOS` en la sandbox: AGR 73 LIQUIDADO de 100,00 sin cobro
  (`COBRO_DESCUADRADO`) sobre tres originales de 1 € (1001, 1002 y uno sin documento). Asevera
  `aporta` 33,33 / **33,34** / 33,33 y lo cruza con `reparto_agrupado` + `prorrateo` del oráculo,
  fila a fila y en su orden (factura ascendente, sin factura al final); la guarda R15 sigue sin
  descuadres. **Mutación S2 comprobada en una copia** (`git archive` al scratchpad, `06d:232`
  `NULLS LAST` -> `NULLS FIRST`): `1 failed, 67 passed`; cae solo el test nuevo, con el céntimo en
  la 1001. Sin mutar, `1 passed`.
- **C3** (`35f78bf`, decisión (b)): `sql/ventas/00_guarda_entrada.sql`, PRIMER sub-paso
  (`guarda_entrada`, delante de `00_setup`), solo `to_regclass` + `RAISE` con el mensaje de R31; no
  construye nada. Las guardas de cabeza de `04b` y `06d` se quedan. Tests: de texto
  (`test_f169_r31_la_guarda_va_en_el_primer_sub_paso`: primer sub-paso, los dos objetos, ni DROP ni
  CREATE); sandbox, el paso entero en autocommit con el objeto apartado (RENAME) cae en
  `guarda_entrada` y `v_factura_cobro` y `v_seguimiento_certificacion` siguen ahí y con filas (los dos
  objetos); y el contraste: sin la guarda de entrada, `01`-`04` ya habrían tirado esas vistas. Listas de ficheros con la guarda en cabeza en `test_f040_pipeline`, `test_f040_sql`
  (`FICHEROS_SIN_GUARDA` para los cortes por posición), `test_f040_sandbox` y `test_f160_sandbox`;
  docstring del paso, design §2 (la decisión con fecha; R31 no cambia) y `docs/ARCHITECTURE.md`.

**Sandboxes otra vez** (Postgres 16 desechable, puerto 55169): F-169, F-040, F-104 y F-160 más los
tests de texto y de paso de ventas (`f040_*`, `f104_*`, `f160_*`, `f169_*`, `f175_sql`): **2691
passed, 2 skipped** (R14 de F-104, solo en su rama) en 108 s. Suite ampliada sobre todo lo que
recorre SQL o `SUB_PASOS` (58 ficheros más `f147`, `f173`, `f079`): **4092 passed, 386 skipped, 28
failed**, los 28 por falta de `.env` (`SigridApiSettings` sin `base_url`: `f006_reglas` r9, `f047` CLI,
`f078`, `f108`, `f132`, ya en la lista de abajo), en 951 s. La puerta con `.env` sigue siendo del líder.

## MANUAL pendientes

- **T13** (humano o líder, solo lectura, tras la nocturna con la imagen): las cuatro consultas con el
  SQL exacto en `progress/current.md` (suma de `aporta` = diferencia en 0 cuentas con error;
  categorías contra `spec_F-169.md` §4 con SIN_EXPLICAR ≤ 0,6 M; cobertura de lo agrupado ≥ 0,95;
  `has_table_privilege` t, t, f, t: el restringido lee todo `retenciones`). `publicar-diccionario` v89 solo con la imagen del job y reinicio de
  `mcp-bbdd`.
- **T14** (humano): aviso a Control de Costes con `spec_F-169.md` §7 y las cifras de T13. No enviado.
- **Push** (humano): la rama y `azure-apps` (`f866d7b`).

## Fuera del alcance

`sql/tesoreria/` (también su frase vieja sobre el AGR, solo anotada), las hipótesis de la caja, los
pagos de `cypcyp` (se ingieren, no se usan) y repartir el saldo contable por obra (D9: se atribuyen
partidas).

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | 17.603 (16.927 passed, 557 skipped, 119 failed → 111 tras `6d0547d`, todos por falta de `.env`) |
| Tests nuevos de F-169 | 5 ficheros: dominio 52, sandbox 71 (+4 del ciclo 1), sql, ingesta, diccionario (verdes) |
| Cobertura de las líneas cambiadas | **100,0 %** (177/177; umbral 90 % del nivel `critico`) |
| Mutantes generados / supervivientes | **PENDIENTE de la pasada de campaña** (T12, tras el APPROVED): `python -m harness.mutacion --feature F-169` sobre `etl_sigrid/domain/ventas_conciliacion.py` |
| Tiempo de la suite | 7.223 s (2 h 00 min) bajo `coverage` y con las sandboxes; las cuatro sandboxes solas, 78,8 s |
| Capa e2e | N/A: ETL sin interfaz, sin requisitos `(capa: e2e)` |

Postgres desechable: PostgreSQL 16 en el scratchpad (`pg169`, puerto 55169, `fsync=off`), parado y
borrado al terminar. Nada contra Azure ni Sigrid.
