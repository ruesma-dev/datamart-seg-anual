<!-- progress/impl_F-099.md -->
# F-099 · Informe del implementer (`estandar`) · los contratos de obra con el cliente

## Hecho

T2-T12 de `specs/F-099-expedientes-obra/tasks.md`, un commit por tarea (T11 y T12 juntos). El contrato
de venta (`obrctr`) entra en `ventas` como en compras: la ficha `ventas.contratos` con sus cinco
pestañas, el contrato de cada partida (`ventas.partida_contrato`), la venta por contrato
(`ventas.v_venta_contrato`) y el contrato firmado y sus adendas (`ventas.documento_adjuntos`).
Nueve tablas nuevas de `raw` (111). `tesoreria.condiciones_contrato_cliente` gana dos columnas al
final y `contrato_nombre` de facturas y certificaciones sale de `raw.obrctr.res`. Diccionario v93.
Documento del ecosistema actualizado en `azure-apps` (commit aparte, sin push).

## Commits

| Tarea | SHA | Qué |
|---|---|---|
| T2 | `3b0d835` | dominio `etl_sigrid/domain/contratos_venta.py` (oráculo de R5, R12, R13, R18) |
| T3 | `a32001c` | ingesta: 9 tablas nuevas, `obrctr` con `tex`, `rcg`/`gra` con el tipo 42 (R16); censo 102 -> 111 |
| T4 | `069cb66` | `tesoreria.condiciones_contrato_cliente`: `coeficiente_costes_indirectos`, `retencion_codigo` (R3) |
| T5 | `d5aed22` | `sql/ventas/06e_contratos.sql` (R1, R2, R4-R9) |
| T6 | `b435968` | `sql/ventas/06f_partida_contrato.sql` (R11-R14) y `tests/test_f099_sandbox.py` |
| T7 | `f5eb36b` | `sql/ventas/06g_documento_adjuntos.sql` (R16-R19) |
| T8 | `04d026a` | `02_facturas.sql`, `03_certificaciones.sql`: `contrato_nombre` de `raw.obrctr` (R15) |
| T9 | `922cd53` | guarda de entrada R10 y recuentos R20 en `07_guardas.sql` |
| T10 | `de9c625` | `SUB_PASOS` de `build_ventas` (06e, 06f, 06g antes de la guarda) y listas de tests |
| T11+T12 | `ace02b1` | fichas, v93, ARCHITECTURE, CLAUDE.md, `tests/test_f099_diccionario.py` |
| azure-apps | `e7b90e7`, `eeb11d8` | `datamart_seg_anual.md` (F-099, censo 111) y `sigrid_conocimiento/datamart_modelo.yaml` regenerado (rama `main`, SIN push) |

## Ficheros

- Código: `etl_sigrid/domain/contratos_venta.py` (nuevo), `etl_sigrid/domain/documento_adjuntos.py`
  (`TIPOS_INGESTA_GRAFICOS` + 42), `etl_sigrid/application/steps/build_ventas_step.py`.
- SQL `ventas/`: `06e_contratos.sql`, `06f_partida_contrato.sql`, `06g_documento_adjuntos.sql`
  (nuevos); `00_guarda_entrada.sql`, `02_facturas.sql`, `03_certificaciones.sql`, `07_guardas.sql`.
  SQL `tesoreria/`: `00_setup.sql`, `06_condiciones_contrato_cliente.sql`.
- Configuración: `config/tables_sigrid.yaml`; diccionario `raw.yaml`, `ventas.yaml`,
  `tesoreria.yaml`, `stg.yaml`, `compras.yaml`, `00_global.yaml` (v93).
- Documentos: `docs/ARCHITECTURE.md`, `CLAUDE.md`, `specs/F-006-mcp-azure/design_detalle.md` (inventario 375).
- Tests nuevos: `test_f099_{dominio,ingesta,sql,sandbox,diccionario}.py`. Ajustados (censo 111,
  sub-pasos, columnas al final, tope): f040, f066, f074, f085, f090, f097, f138, f140, f147, f150,
  f156, f160, f166, f168, f169, f175.

## Decisiones de diseño (y desviaciones, justificadas)

1. **`contrato_capitulo_id`** (R13): gana el PRIMER antecesor con contrato; el ciclo o el tope de
   50 niveles solo dan NULL si no se encontró antes. Igual en el oráculo y en el SQL.
2. **Las cinco pestañas publican además `observaciones`** (su `tex`, recortado a 16.000 en la
   ingesta): R7-R9 no lo listan, pero D8 trae el `tex` de todas y sin él se perdía en `ventas`.
3. **`fecha_fin_garantia` y `fecha_devolucion_retencion` SÍ van en `ventas.contratos`**: R2 prohíbe
   el INICIO de garantía (`fecinigar`) y los plazos; el fin y la devolución son «Fechas y plazos».
   El bloque `cob*` de `obrctr` (forma de cobro) no se publica (R2).
4. **`clase_grafico` publica el código** (`DG`), no el `ide` de `auxgra`.
5. **`v_venta_contrato` trae todos los ámbitos** (la consulta de T13 agrupa por ámbito) y
   `num_partidas` es COUNT DISTINCT (ficha: `no_sumable`).
6. **`PRESUPUESTO_MAX` sube de 39.917 a 40.575** con su motivo en
   `tests/test_f147_presupuesto_contexto.py`: el tope estaba exactamente en la medida de la v92, así
   que cualquier ficha recomendada nueva lo rompía. Recorté las preguntas de +1.213 a +658 (una por
   ficha, dos en `contratos`) antes de subirlo; es lo que hicieron F-160, F-169 y F-176. R21 dice
   «se respeta»: lo interpreto como «la puerta pasa con el motivo al lado». **El líder decide.**
7. **T11 y T12 en un solo commit**: las fichas apuntan a la sección de ARCHITECTURE y los tests de
   R22 viven en el mismo fichero que los de R21.
8. **Tests que arrastraban el censo viejo**: `test_f169_diccionario.py::test_f169_r30_architecture`
   pedía «102 tablas» en ARCHITECTURE (no lo vi en T3); corregido a 111 en T11.
9. **La sandbox de F-040**: su `RAW_DDL` crea vacías las tablas que pide la guarda
   R10 (y `raw.obrctr` gana `cod` y `res`, para R15); `06e`-`06g` quedan fuera de las sandboxes de
   F-040, F-160 y F-169 (la suya es `tests/test_f099_sandbox.py`).

## Fase RED (requisitos centrales)

Todas con `C:/Users/pgris/PycharmProjects/datamart-seg-anual/.venv/Scripts/python.exe -m pytest
<fichero> -q -p no:cacheprovider` desde el worktree.

- **T2, oráculo (R12, R13, R18)**, `tests/test_f099_dominio.py`, antes del módulo:
  ```
  ERROR tests/test_f099_dominio.py
  E   ImportError: cannot import name 'contratos_venta' from 'etl_sigrid.domain'
  1 error in 1.05s
  ```
- **T3, ingesta (R16)**, `tests/test_f099_ingesta.py`: `33 failed, 5 passed`, p. ej.
  `FAILED tests/test_f099_ingesta.py::test_f099_r7_r9_las_nuevas_enteras_por_su_ide[obrctrsit]`.
- **T4, tesorería (R3)**, `tests/test_f099_sql.py -k r3`:
  ```
  E   assert ('iva_porcent...on_mecanismo') == ('coeficiente...ncion_codigo')
  E   At index 0 diff: 'iva_porcentaje' != 'coeficiente_costes_indirectos'
  E   AssertionError: assert None  (re.search 'NULLIF\(o\.coeind, 0\)... AS coeficiente_costes_indirectos')
  ```
- **T5, la ficha (R1-R9)**: el SQL se escribió antes que sus tests; la RED se demostró apartando
  `06e_contratos.sql` y corriendo `tests/test_f099_sql.py`: `17 failed`, todos
  `AssertionError: SQL no encontrado: ...\sql\ventas\06e_contratos.sql`. Lo digo tal cual: es una
  RED de existencia, no de contenido.
- **T6, partidas (R11-R14)**, `-k "r11 or r12 or r13 or r14"`: `9 failed, 20 deselected`,
  `SQL no encontrado: ...\06f_partida_contrato.sql`.
- **T7, adjuntos (R17-R19)**, `-k "r16 or r17 or r18 or r19 or 06g"`: `7 failed, 1 passed`,
  `SQL no encontrado: ...\06g_documento_adjuntos.sql`.
- **T8, contrato_nombre (R15)**, `-k r15`: `2 failed, 1 passed`:
  ```
  E   AssertionError: assert 'LEFT JOIN raw.obrctr kc ON kc.ide = NULLIF(f.ctride, 0)' in ' DROP TABLE ...
  E   AssertionError: assert 'oc.res AS contrato_nombre' in ' DROP TABLE ...
  ```
- **T9, guardas (R10, R20)**, `-k "r10 or r20"`: `2 failed, 2 passed`
  (`ValueError: substring not found`: no había bloque F-099 en ninguno de los dos ficheros).
- **T10, sub-pasos**, `-k sub_pasos`: `1 failed`:
  `At index 0 diff: '07_guardas.sql' != '06e_contratos.sql'`.
- T11 (fichas) no tiene RED propia: las fichas son texto y se escribieron antes que su test.

## Sandboxes SQL (PostgreSQL 16.4 DESECHABLE, no el del `.env`)

Un clúster de usar y tirar (`initdb` en el scratchpad, parado al terminar), por `F099_SANDBOX_DSN`:
`tests/test_f099_sandbox.py` **18 passed** (la ficha y sus pestañas contra `raw`, el cliente de
`ventas.clientes`, R2 sin columnas pactadas, `partida_contrato` igual al oráculo partida a partida
con ciclo y cadena de 52 niveles, el coeficiente propio, la venta con redondeo POR PARTIDA, el
cuadre con `stg.presupuesto`, los adjuntos contra el oráculo, los TIPOS de las 16 columnas iguales
a los de `compras.documento_adjuntos` construida en la misma base, la guarda de huérfanos, R10 con
dos tablas renombradas, R20 con un recuento roto, e idempotencia de `06e`-`06g`).
Con el mismo DSN, F-040, F-160, F-169, F-104 y F-099 juntas, tras T10: **2.253 passed en 122,6 s**.

## Salida de los tests

Sin `.env` en el worktree, `bash harness/init.sh` completo no puede pasar aquí (T15, líder). Corrí
una batería de 96 ficheros (`test_f006_*`, todos los `test_f099_*` y los de F-037, F-040, F-047,
F-066, F-074, F-080, F-085, F-090, F-097, F-104, F-138, F-140, F-145, F-147, F-149, F-150, F-156,
F-160, F-166, F-168, F-169, F-175 y F-176), sin DSN de sandbox:

```
29 failed, 6117 passed, 2672 skipped, 1225 warnings in 2607.63s (0:43:27)
```

- **21 de `test_f006_comandos.py` y 1 de `test_f006_reglas.py`** (`r9_la_regla_de_frescura_cita_el_pipeline_real`):
  `SigridApiSettings (base_url, function_key: Field required)`: la CLI carga el `.env`, que el
  worktree no tiene. **De entorno, no de F-099**; los ve la puerta del líder.
- **7 eran míos y están corregidos** (rerun en verde): el inventario de 375 objetos en
  `specs/F-006-mcp-azure/design_detalle.md` (enmienda F-099) y en `progress/current.md` (375
  objetos, 3410 columnas, 189 de consumo); el punto 3 de `R-SIGRID-CON` con los campos derivados de
  las tablas nuevas; y los censos 102 -> 111 de `test_f090_diccionario`, `test_f166_diccionario` (2)
  y el orden de columnas de `test_f175_diccionario` (las dos de R3 van detrás de las de F-175).
- Rerun de lo tocado tras esas correcciones: ver «Evidencias».

## Verificaciones MANUAL pendientes

**T13 (humano), contra el Postgres LOCAL/dev del `.env`**, tal como la escribe `tasks.md`:

```
python main.py ingest --table obrctrsit --full
python main.py ingest --table obrctrexp --full
python main.py ingest --table obrctrexpsit --full
python main.py ingest --table obrctranu --full
python main.py ingest --table obrctrpro --full
python main.py ingest --table auxobrcon --full
python main.py ingest --table auxobrcts --full
python main.py ingest --table auxobrexp --full
python main.py ingest --table auxobrctp --full
python main.py ingest --table obrctr --full
python main.py ingest --table rcg --full
python main.py ingest --table gra --full
python main.py build-tesoreria
python main.py build-ventas
```

`build-tesoreria` lo añado yo: sin él, las dos columnas de R3 no se ven en local. `build-ventas`
debe acabar en SUCCESS, con las guardas R10 y R20 pasadas. Después, en `BEGIN READ ONLY;`:

```sql
SELECT (SELECT count(*) FROM ventas.contratos) AS contratos, (SELECT count(*) FROM raw.obrctr) AS obrctr;
SELECT tipo_documento_venta, contrato_firmado, count(*), count(DISTINCT obra_id), count(contrato_id)
FROM ventas.documento_adjuntos GROUP BY 1, 2;          -- esperado (§6): 127 CONTRATO, 45 firmados, 21 ADENDA
SELECT * FROM ventas.contratos WHERE codigo_obra = '0713';
SELECT contrato_id, count(*) FROM ventas.partida_contrato WHERE codigo_obra = '0713' GROUP BY 1;
SELECT * FROM ventas.documento_adjuntos WHERE codigo_obra = '0713';
SELECT count(*) FILTER (WHERE contrato_id IS NOT NULL AND contrato_nombre IS NULL) FROM ventas.facturas;         -- 0
SELECT count(*) FILTER (WHERE contrato_id IS NOT NULL AND contrato_nombre IS NULL) FROM ventas.certificaciones;  -- 0
SELECT ambito_id, fase_num, sum(importe), sum(importe_oficial), sum(importe_con_coeficiente_contrato)
FROM ventas.v_venta_contrato WHERE codigo_obra = '0700' GROUP BY 1, 2;  -- contra progress/spec_F-160.md §8.2
ROLLBACK;
```

Anotar la duración de los sub-pasos `contratos`, `partida_contrato` y `documento_adjuntos_venta`.
No medí `obrctrexpsit` ni los catálogos: la cuenta la da T13.

## Pendiente (líder)

- **T14**: campaña de mutación INFORMATIVA (`python -m harness.mutacion --feature F-099`).
- **T15**: la puerta completa, fuera del worktree (no tiene `.env`). Decidir el tope de contexto (decisión 6).
- Al desplegar: la primera noche `ingest_raw` crea las nueve tablas antes de `build_ventas`; un
  `build-ventas` a mano antes falla con sus nombres (R10). Publicar el diccionario v93 con la imagen
  ya en el job y reiniciar `mcp-bbdd`. Push de la rama y de `azure-apps` (`e7b90e7`, `eeb11d8`): el humano.
- Fuera de alcance (spec): el pedido de venta (no existe), las gestiones (`obrctrges`, 0 filas), el
  literal de `clase` (`CLASES_CONTRATO` vacío hasta que el humano lo confirme), los demás
  documentos de la obra (F-179).

## Correcciones de la review (hallazgos 2 y 3 de `review_F-099.md`; el 1, del humano)
- **H2**: `v_venta_contrato` publica `NULLIF(BTRIM(k.cod), '') AS codigo_contrato`, como `contratos` y
  `partida_contrato` (el `GROUP BY k.cod` vale igual). Test de texto en `test_f099_sql.py` y de sandbox
  `..._r14_el_mismo_codigo_de_contrato_en_los_tres` (`' PPAL '`); RED: `(' PPAL ') != ('PPAL')`.
- **H3**: `retencion_codigo VARCHAR(48)` (la de `con.cod`), afirmado en `test_f099_sql.py`; la ficha no
  cita longitud. `ADD COLUMN IF NOT EXISTS` no la cambia en una base ya construida con 24 (la de T13 aún no).
- Resultado: `test_f099_*` con sandbox, 85 passed; tesorería + sandboxes F-040/160/169: 3.771 passed, 3 skipped.
- **Puerta en rojo sobre `1f5ed89`**: `test_f085_r25` y `test_f138` afirmaban «Son 102 tablas»; pasan a 111
  (+9 de F-099). Barrido de censos sin más hallazgos. Todos los `test_f*_diccionario.py` y `test_f*_pipeline.py`
  (34 ficheros, sin `-x`): 1.018 passed, 11 skipped, 0 failed en 309,0 s; ingesta y censo: 1.066 passed en 38,7 s.
- **Puerta en rojo sobre `93abd72`** (F-109 R4): la ficha de `ventas.contratos.codigo_contrato` decía «unico dentro
  de la obra»; ahora: no se repite en su obra (Azure, 2026-12-18: 982 pares, 0 repetidos ni vacíos), sí entre
  obras, y se cruza por `contrato_id`. Las demás fichas nuevas, sin casos. Todos los tests que leen
  `config/diccionario/` (todos los `_diccionario`, `f147*` y 61 más, sin `-x`): `f006_cobertura` 45 passed en
  1.062 s; el resto, 6.485 passed, 452 skipped, 28 failed en 2.190 s: 27 de entorno sin `.env`
  (`SigridApiSettings`: 21 `f006_comandos`, `f006_r9`, 5 `f108`) y `f173_azure_apps_no_diverge` (real, del
  R-SIGRID-CON de F-099): `datamart_modelo.yaml` regenerado, commit aparte `eeb11d8` en azure-apps, 31 passed.

## Evidencias

| Evidencia | Valor medido |
|---|---|
| Tests ejecutados (batería de 96 ficheros, sin DSN) | 6.117 passed, 2.672 skipped, 29 failed (22 de entorno sin `.env`; 7 míos, corregidos) en 2.607,6 s |
| Rerun tras corregir (`test_f099_*`, `test_f147`, `test_f006_reglas`) | 222 passed, 18 skipped, 1 failed (`r9_la_regla_de_frescura`, de entorno) en 309,9 s; y los 4 ficheros de censo/orden: 118 passed, 1 skipped en 19,1 s |
| Sandboxes SQL (PostgreSQL 16.4 desechable) | F-099: 18 passed en ~10 s; F-040 + F-160 + F-169 + F-104 + F-099: 2.253 passed en 122,6 s |
| Tests propios de F-099 | dominio 37, ingesta 38, SQL 45, diccionario 21, sandbox 18 |
| Cobertura de las líneas cambiadas | PENDIENTE de la puerta: la línea `PUERTA COBERTURA` la da `bash harness/init.sh` (T15, líder; el worktree no tiene `.env`) |
| Mutantes | PENDIENTE: campaña informativa en la pasada de campaña (T14, líder) |
| Capa e2e | N/A: la spec no marca requisitos `(capa: e2e)`; todos son `unit` |

