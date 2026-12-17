<!-- specs/F-099-expedientes-obra/tasks.md -->
# F-099 · Tareas

Rama `feature/F-099-expedientes-obra`. Un commit por tarea (`F-099 Tn: ...`), `git add` de ficheros concretos. Rigor **estándar** (D2, humano 2026-12-17): fase RED de los requisitos centrales con su traza en `progress/impl_F-099.md`, cobertura del nivel, mutación informativa y las verificaciones MANUAL con su comando y su resultado real. Todo va a `ventas`; nada nuevo a `ventas_restringida`. Ningún agente escribe en ninguna base. D1-D9 decididas (design §13): no hay pedido de venta (`dvp` vacía en Sigrid).

## Fase 0 · Mediciones (hechas por el líder el 2026-12-17, solo lectura, resultados en `progress/spec_F-099.md` §6)

- [x] T1a: [AZURE] A qué apuntan las líneas de certificación y de factura (`docoritip` de `raw.cerpro` y `raw.dvfpro`): ninguna a un pedido  |  Verificación: MANUAL (hecha, §6)
- [x] T1b: [SIGRID] El pedido de venta: `dvp` y `dvppro` con 0 filas (18:22 UTC). Condición de PARADA cumplida: el humano decidió D1 (no hay pedido)  |  Verificación: MANUAL (hecha, §6)
- [x] T1c, T1d, T1e, T1f: NO APLICAN (medían el pedido, que no existe)  |  Verificación: —
- [x] T1g, T1h: NO APLICAN (procesos y memo del pedido; `obrctr` no es un `con`)  |  Verificación: —
- [x] T1i: [SIGRID] Enlaces `rcg` de obras por clase de gráfico (`auxgra`) y, dentro de DG, los «CONTRATO…» y las adendas: decide D6  |  Verificación: MANUAL (hecha, §6)
- [x] T1j: [AZURE] `contrato_nombre` sale vacío en todas las facturas y certificaciones con contrato: decide D9  |  Verificación: MANUAL (hecha, §6)
- [x] T1k: [AZURE/SIGRID] Tablas hijas de `obrctr`, su volumen, la clase (`cla`) y los contratos por obra  |  Verificación: MANUAL (hecha, §6)
- [x] T1l: [AZURE] `obrparpar.ctride`/`expide` por `tip`, huérfanos, otra obra y `stg.partidas`  |  Verificación: MANUAL (hecha, §6)
- [x] T1m: [SIGRID] Datos personales y tamaño de los textos de `obrctr`: decide D8  |  Verificación: MANUAL (hecha, §6)
- [x] T1n, T1o: NO MEDIDOS: las columnas de `obrctr` las da `describir_tabla` de Sigrid; la obra 0713 se comprueba en T13  |  Verificación: —

## Fase A · El contrato de obra y su adjunto

- [x] T2: `etl_sigrid/domain/contratos_venta.py` con las constantes y las cuatro funciones de design §4; `tests/test_f099_dominio.py` (R5, R12, R13, R18) en RED primero  |  Verificación: `pytest tests/test_f099_dominio.py`
- [x] T3: `config/tables_sigrid.yaml`, filas de design §3 con su cifra de §6 (`obrctr`: `tex` dentro, `obs` fuera); `TIPO_OBRA` en `TIPOS_INGESTA_GRAFICOS` de `domain/documento_adjuntos.py` (R16); `tests/test_f099_ingesta.py` y los tests del filtro de gráficos (F-090, F-156)  |  Verificación: `pytest tests/test_f099_ingesta.py tests/test_f090_ingesta_sql.py`
- [x] T4: `tesoreria/00_setup.sql` y `06_condiciones_contrato_cliente.sql`: las dos columnas AL FINAL (R3)  |  Verificación: `pytest tests/test_f099_sql.py -k r3`
- [x] T5: `sql/ventas/06e_contratos.sql`: la ficha y sus cinco tablas hijas (R1, R2, R4-R9)  |  Verificación: `pytest tests/test_f099_sql.py -k "r1 or r2 or r4 or r5 or r6 or r7 or r8 or r9"`
- [x] T6: `sql/ventas/06f_partida_contrato.sql`: `ventas.partida_contrato` y `ventas.v_venta_contrato` (R11-R14); `tests/test_f099_sandbox.py` parte de partidas contra el oráculo de T2  |  Verificación: `pytest tests/test_f099_sql.py -k "r11 or r12 or r13 or r14"` y, con `F099_SANDBOX_DSN`, `pytest tests/test_f099_sandbox.py`
- [x] T7: `sql/ventas/06g_documento_adjuntos.sql` (R17-R19); sandbox de adjuntos  |  Verificación: `pytest tests/test_f099_sql.py -k "r17 or r18 or r19"`
- [x] T8: `contrato_nombre` de `02_facturas.sql` y `03_certificaciones.sql` desde `raw.obrctr.res` (R15)  |  Verificación: `pytest tests/test_f099_sql.py -k r15 tests/test_f040_sql.py`
- [ ] T9: `00_guarda_entrada.sql` (R10) y los recuentos de `07_guardas.sql` (R20; `PREFIJOS_PROHIBIDOS_EN_VENTAS` no cambia)  |  Verificación: `pytest tests/test_f099_sql.py -k "r10 or r20"`
- [ ] T10: `build_ventas_step.py` (`SUB_PASOS`), `RAW_DDL` de `tests/test_f040_sandbox.py` y las listas de sub-pasos de los tests de F-040/F-160/F-169  |  Verificación: `pytest tests/test_f040_pipeline.py tests/test_f160_pipeline.py tests/test_f169_sql.py tests/test_f099_sql.py`
- [ ] T11: Fichas (`ventas.yaml`, `raw.yaml`, `tesoreria.yaml`, `stg.yaml`, `compras.yaml`), `version` +1 (R21); `tests/test_f099_diccionario.py`  |  Verificación: `pytest tests/test_f099_diccionario.py tests/test_f147_presupuesto_contexto.py tests/test_f149_mcp_sin_reglas_no_publicadas.py`
- [ ] T12: `docs/ARCHITECTURE.md`, `CLAUDE.md` y `../azure-apps/datamart_seg_anual.md` (R22; `azure-apps` con `git pull --rebase` antes y commit aparte, sin push)  |  Verificación: `pytest tests/test_f099_diccionario.py -k r22`
- [ ] T13: MANUAL (humano), Postgres LOCAL/dev del `.env`: `python main.py ingest --table <t> --full` para cada tabla nueva de design §3 (`obrctrsit`, `obrctrexp`, `obrctrexpsit`, `obrctranu`, `obrctrpro`, `auxobrcon`, `auxobrcts`, `auxobrexp`, `auxobrctp`), y para `obrctr`, `rcg` y `gra` (en ese orden: `rcg` antes que `gra`); luego `python main.py build-ventas` → SUCCESS con la guarda pasada. En `BEGIN READ ONLY`: `SELECT count(*) FROM ventas.contratos` (= `raw.obrctr`); `SELECT tipo_documento_venta, contrato_firmado, count(*), count(DISTINCT obra_id), count(contrato_id) FROM ventas.documento_adjuntos GROUP BY 1, 2` (esperado, §6: 127 CONTRATO, 45 firmados, 21 ADENDA); la obra 0713 en `ventas.contratos`, `ventas.partida_contrato` y `ventas.documento_adjuntos`; `count(*) FILTER (WHERE contrato_nombre IS NULL)` de facturas y certificaciones con contrato (esperado 0); y, para la 0700, `SELECT ambito_id, fase_num, sum(importe), sum(importe_oficial), sum(importe_con_coeficiente_contrato) FROM ventas.v_venta_contrato WHERE codigo_obra = '0700' GROUP BY 1, 2` contra `progress/spec_F-160.md` §8.2. Anotar la duración de los sub-pasos nuevos  |  Verificación: MANUAL (humano)

## Cierre

- [ ] T14: Campaña de mutación INFORMATIVA (nivel estándar) del líder: `python -m harness.mutacion --feature F-099`  |  Verificación: informe de mutación en `progress/`
- [ ] T15: Ejecutar `bash harness/init.sh` en verde (el líder, en una copia con `.env`: los worktrees no lo tienen)  |  Verificación: `bash harness/init.sh`
