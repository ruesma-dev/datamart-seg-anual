<!-- progress/impl_F-172.md -->
# F-172 · Informe del implementer (rigor `critico`)

Rama `feature/F-172-cuenta-contable-lineas`, desde `88a0abf` (main con F-171). Spec:
`specs/F-172-cuenta-contable-lineas/` (D1-D7 decididas). Tareas T1-T8, T11 y T12 hechas (T12, tabla
MANUAL de mutación); T9 y T10 son MANUAL del humano (comandos en `progress/current.md`).

## Qué cambió

- `etl_sigrid/infrastructure/postgres/sql/compras/01_documentos.sql`: nota F-172 en la cabecera;
  antes de CONTRATOS, `CREATE TEMP TABLE _f172_cuentas_cp ON COMMIT DROP` con las cuatro CTE de
  `contabilidad/08_mayor_analitico.sql` copiadas tal cual y `ADD PRIMARY KEY (cuenta_analitica_id)`
  (R5); en `contrato_lineas`, `albaran_lineas` y `factura_lineas`, las seis columnas detrás de
  `necesidad_linea_id`, con los dos `CASE` de máscara (regex y texto de
  `domain/restriccion_personal.py`) y tres `LEFT JOIN` (`raw.con cue`, `raw.con ana`, la temporal)
  por `NULLIF(l.<campo>, 0)`, y el `WHERE EXISTS` de siempre (R1-R8).
- `.../compras/02_fact_linea.sql`: las seis (`l.`) y `albaran_linea_id` al final de las tres
  ramas; `NULL::INTEGER` en CONTRATO y ALBARAN, `l.albaran_linea_id` en FACTURA; ningún `JOIN`
  nuevo (R9-R11).
- `config/diccionario/compras.yaml`: fichas de las columnas nuevas en las cuatro tablas, aviso de
  la cuenta PUENTE y su unión en `factura_lineas` y `fact_compras_linea`, `albaranes.cuenta_contable`
  como CABECERA, la pregunta de Antonio en 3.ª posición (R13-R17). `00_global.yaml`: v85 con su
  historia, sin regla nueva (R18). Recuento: 339 objetos, 2973 columnas, 170 de consumo.
- `docs/ARCHITECTURE.md` (un punto tras el de F-128) y el mapa de `CLAUDE.md` (R21).
- `azure-apps/datamart_seg_anual.md`: fila en la tabla de lo que se expone y sección F-172;
  commit **`b4ed309`** en `azure-apps` (solo ese fichero, sin push; `fetch` previo: 0 por delante,
  0 por detrás, y `pull --rebase` «Already up to date», así que no se reescribió nada) (R22).
- Tests: `tests/test_f172_sql.py` (93) y `tests/test_f172_diccionario.py` (72), nuevos;
  `tests/test_f067_sql.py` R17/R18 pasan a prefijo + universo (design §2);
  `tests/test_f073_sql.py`, hash de `01_documentos.sql` recalculado; `tests/test_f171_diccionario.py`,
  la versión deja de estar fijada en 84 (desviación 6).
- `progress/current.md` (T8), `harness/features.json` (`in_review`), `BACKLOG.md` (regenerado).

## Desviaciones respecto a la spec (justificadas)

1. **Alias `ana` y no `caa`** para la analítica de la línea (design §4 escribe `caa`). La temporal
   de R5 usa `raw.caa caa` en un `JOIN` interno, y el guardián de F-006
   (`test_f006_r2_un_nulo_declarado_tiene_que_ser_posible`) concluía que `caa.cod` venía en crudo
   de `raw` sin `LEFT JOIN` y que su `nulo_significa` era imposible. Renombrar el alias de la
   línea no cambia el SQL ni el resultado y deja intacta la copia literal de la CTE (R5).
2. **`tests/test_f073_sql.py`** no está en la lista de design §2: su R23 fija el hash de
   `01_documentos.sql` y cada feature que lo toca lo recalcula con nota (F-128, F-153). Hecho igual.
3. **La unión al gasto desde `fact_compras_linea`** se documenta como «la fila de la rama de
   albarán (`tipo_doc` 'ALBARAN', PROFORMA o NOTA) con `linea_id = albaran_linea_id`»: R15 dice
   `tipo_doc = 'ALBARAN'`, pero el origen `docoritip = 14` es cualquier línea de `dcapro`, y la rama
   de albarán publica su `tipo_doc` por serie (ALBARAN, PROFORMA, NOTA u OTRO). Con solo 'ALBARAN'
   la unión perdería las facturas de proformas y notas. El test exige 'ALBARAN' y `linea_id`.
4. **T9 de `tasks.md`** escribe `m.es_contrapartida`; la columna publicada de
   `contabilidad_restringida.mayor_analitico` es `es_contrapartida_recurso`. El comando de
   `current.md` usa la buena.
5. **Barrido de R20**: `00_global.yaml`, `docs/ARCHITECTURE.md` y `CLAUDE.md` traen de antes un
   código de 10 dígitos de un 465 (el genérico, en una historia de F-150 y en ARCHITECTURE); en esos
   tres ficheros compartidos se barren solo los párrafos que nombran F-172. Los ficheros propios de
   F-172 (specs, `compras.yaml`, los dos SQL, los tests, `progress/*F-172*`) se barren enteros.

6. **`tests/test_f171_diccionario.py`** (F-171, ya cerrada): su R19 fijaba `version == 84` y
   ponía en rojo cualquier subida. Se cambia a `>= 84` con la entrada de F-171 aún en su sitio;
   la misma lección que el test de versión de F-128 («≥ main + 1 antes del merge»).


## Fase RED (trazas reales)

**T1** · `python -m pytest tests/test_f172_sql.py -q -p no:cacheprovider` sobre el SQL de `main`
(commit `352e8d2`, antes de T2):

```
FAILED tests/test_f172_sql.py::test_f172_r1_r8_las_seis_al_final_y_las_de_siempre_no_se_mueven[compras.albaran_lineas]
FAILED tests/test_f172_sql.py::test_f172_r3_el_nombre_de_una_cr_va_enmascarado[compras.contrato_lineas]
FAILED tests/test_f172_sql.py::test_f172_r4_el_nombre_de_una_cp_va_enmascarado[compras.factura_lineas]
FAILED tests/test_f172_sql.py::test_f172_r2_r7_desde_el_from_tres_left_join_y_el_exists_de_siempre[compras.albaran_lineas]
E   AssertionError: falta `CREATE TEMP TABLE _f172_cuentas_cp ON COMMIT DROP AS` (R5)
FAILED tests/test_f172_sql.py::test_f172_r5_cada_cte_es_la_de_f127[08-cp]
E   AssertionError: ['a.tipo_documento::VARCHAR(10) AS tipo_doc', 'a.serie', 'l.linea_id', ...]
      Right contains 7 more items, first extra item: 'cuenta_linea_id'
FAILED tests/test_f172_sql.py::test_f172_r9_r10_las_21_de_siempre_y_las_siete_al_final[FACTURA]
33 failed, 59 passed in 1.67s
```

(Los 59 verdes de entonces son los positivos fabricados, los de R12, R19 y R20, que defienden
lo que ya existía.) Tras T2: `3 failed, 89 passed` (solo R9-R10, de T3); tras T3, `93 passed`.

**T4** · `python -m pytest tests/test_f172_diccionario.py -q -p no:cacheprovider --tb=line`
(commit `6b96ef2`, antes de T5):

```
E   AssertionError: compras.factura_lineas sin ficha de `codigo_cuenta_linea`
E   AssertionError: compras.fact_compras_linea sin ficha de `nombre_cuenta_analitica_linea`
FAILED tests/test_f172_diccionario.py::test_f172_r17_la_cuenta_de_cabecera_manda_a_la_de_la_linea
FAILED tests/test_f172_diccionario.py::test_f172_la_pregunta_de_antonio_en_tercera_posicion
FAILED tests/test_f172_diccionario.py::test_f172_r18_version_la_siguiente_a_la_de_main
FAILED tests/test_f172_diccionario.py::test_f172_r21_architecture_explica_cabecera_puente_mascaras_y_nombre_abierto
FAILED tests/test_f172_diccionario.py::test_f172_r22_azure_apps_describe_las_columnas_nuevas
70 failed, 2 passed in 3.42s
```

Tras T5: `5 failed` (R18 hasta subir la versión; R21 y R22, de T6 y T7); tras T7, `72 passed`.

## Trazabilidad requisito -> test

| Req. | Tests (`tests/test_f172_sql.py` salvo indicación) |
|---|---|
| R1, R6, R8 | `r1_r8_las_seis_al_final...`, `r8_cuantas_columnas_de_siempre`, `r1_r6_ids_codigos_y_ceros_a_nulo`, `r6_ninguna_union_por_el_campo_crudo`; `test_f067_sql.py` R17 |
| R2, R7 | `r2_r7_desde_el_from_tres_left_join...`, `r7_la_clave_primaria_y_los_indices_siguen`; `test_f067_sql.py` R18 |
| R3, R4 | `r3_los_literales_del_dominio...`, `r3_el_nombre_de_una_cr...`, `r4_el_nombre_de_una_cp...`, `r3_r4_solo_dos_case...`, positivos fabricados (`r3_una_regex_distinta_no_pasa` x4, `r3_r4_otro_texto_no_pasa` x4), `r3_la_regex_casa_cada_prefijo` x14 |
| R5 | `r5_la_temporal_va_antes...`, `r5_..._clave_primaria...`, `r5_..._selecciona_la_cte_cp`, `r5_cada_cte_es_la_de_f127` (08 y 10, x4 CTE), `r5_..._no_tiene_mas_cte...` |
| R9-R11 | `r9_r10_las_21_de_siempre_y_las_siete_al_final` x3, `r10_ninguna_rama_gana_un_join...` x3, `r11_la_factura_lleva_la_cuenta_de_su_linea...`, `r9_el_null_de_albaran_linea_id...` |
| R12 | `r12_el_plan_completo_publica...`, `r12_el_maestro_de_analiticas...`, `r12_ningun_objeto_esquema_ni_grant_nuevo` x2 |
| R19 | `r19_compras_la_lee_el_restringido`, `r19_ninguna_tabla_excluida...` x4 |
| R20 | `r20_el_barrido_mira_algo`, `r20_ningun_codigo_completo...` (por fichero), `r20_los_patrones_cazan...` x6 |
| R13-R18 | `test_f172_diccionario.py`: `r13_*`, `r14_*`, `r15_*`, `r16_*`, `r17_*`, la pregunta en 3.ª, `r18_*` |
| R21, R22 | `test_f172_diccionario.py`: `r21_*`, `r22_azure_apps...` (skip si no está `azure-apps`) |
| R23, R24 | MANUAL (T9, T10): comandos en `progress/current.md` |

## Salida de `bash harness/init.sh`

Último pase, completo, en el árbol principal con `.env`, sobre `7ccdbd2` (HEAD con el arreglo del
test de F-171; ver abajo): **exit 0**, «ENTORNO LISTO».

```
14339 passed, 2596 skipped, 2963 warnings in 5163.88s (1:26:03)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: N/A (F-172 no cambia líneas Python de producción frente a main)
[OK] PUERTA TAMAÑO: F-172 dentro de los topes (requirements 129/150, design 212/250, impl 126/220)
[OK] PUERTA CARRIL: N/A (F-172 es de nivel critico: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: declara el proyecto como servicio para usar la capa e2e)
```

El pase anterior (sobre `dbeb023`) cayó en **un** test: `tests/test_f171_diccionario.py::
test_f171_r19_la_version_sube_en_uno_con_su_historia` (`13600 passed, 1 failed`, 1 h 34 min), que
fijaba `version == 84`. La v85 la exige R18, así que el test pasa a «no bajar de 84 y la entrada de
F-171 entre la 83 y la 85» (commit propio, desviación 6). No cayó
`test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` en ningún pase. El primer pase, al arrancar
(precondición), solo cayó en `test_f006_los_recuentos_de_current_son_los_de_hoy` porque mientras
corría edité las fichas (2973 columnas) y `current.md` aún decía 2948: lo arregló T8.

## Verificaciones MANUAL pendientes (humano)

- **T9** (R23) y **T10** (R24), con la imagen nueva: comandos exactos en `progress/current.md`.
- Publicar el diccionario v85 y reiniciar `mcp-bbdd` (escritura en Azure: la autoriza el humano).
- **Push** de la rama y del commit `b4ed309` de `azure-apps` (`pull` antes, como dice `CLAUDE.md`).

## T9 · resultado real (2026-11-29, líder, solo lectura por el MCP con perfil total)

Nocturna `caj-datamart-seg-dev-29931840` con `r20261128-2300`: SUCCESS; `build_compras` 1.924 s; diccionario v85 publicado y servido por el MCP.

| Tabla | Filas | Con cuenta de línea | Con analítica de línea | Cuenta enmascarada | Analítica enmascarada | CR sin máscara | CP sin máscara |
|---|---|---|---|---|---|---|---|
| `contrato_lineas` | 249.957 | 243.707 | 243.920 | 0 | 5 | 0 | 0 |
| `albaran_lineas` | 1.190.135 | 1.179.681 | 1.185.970 | 139 | 3.159 | 0 | 0 |
| `factura_lineas` | 1.118.794 | 1.118.477 | 1.111.852 | 1.678 | 36.180 | 0 | 0 |

- CP contrastadas con las 849 de `contabilidad_restringida.mayor_analitico` con `es_contrapartida_recurso` (el MCP no lee `raw`): la CTE de F-127 con las 891 la lanza el humano.
- `fact_compras_linea`: 2.558.886 = suma de las tres ramas; 2.541.865 con cuenta de línea; 873.924 con `albaran_linea_id`.
- R24 (mitad total): `contabilidad_restringida.plan_cuentas` da el nombre real de una cuenta enmascarada (`true`).
- Filtro de Antonio con perfil total: 30.000 albaranes / 133.018 líneas / 133.012 del grupo 6. T10 (mismo filtro con el login restringido) sigue MANUAL del humano.

## T10 · 2026-12-09, líder, solo lectura (conexión del ETL, sin login de perfil)
- Tablas `r` sin RLS ni vistas con current_user: lo que ve un perfil depende solo de sus permisos.
- `mcp_sigrid_dm_restringido` (login, puede entrar): USAGE en `compras`; SELECT en albaran_id, codigo/nombre/id de cuenta y analítica de línea de `compras.albaran_lineas` y en albaran_id, estado_codigo, fecha_documento de `compras.albaranes`; SIN USAGE en `contabilidad_restringida` ni SELECT en `plan_cuentas`.
- Consulta 1: 30.011 albaranes / 133.038 líneas / 133.032 del grupo 6 (spec: ≈ 30.000 / 133.018 / 133.012; +20 líneas por albaranes nuevos desde el 2026-11-28).
- `mcp_sigrid_dm_total`: USAGE en `contabilidad_restringida`, SELECT en `plan_cuentas.nombre_cuenta` y en `cuenta_linea_id` y `nombre_cuenta_linea` de `compras.factura_lineas`.
- Consulta 2: 1.681 líneas de factura con «(cuenta restringida)»; las 1.681 con nombre real en `contabilidad_restringida.plan_cuentas` (true).
- check-diccionario/publicar-diccionario/reinicio de mcp-bbdd: los hace cada nocturna desde la v85 (29-11).
- No hecho: ejecutar con los logins (contraseña, la tiene el humano).

## Fuera del alcance

- La máscara de `maestro.cuentas_analiticas` (fuga anterior de las CP para todos los perfiles):
  F-167, prioridad 2 (D7).
- Ninguna sandbox: el comportamiento son uniones por clave y dos `CASE`; lo real lo dan T9 y T10.

## Evidencias

| Evidencia | Valor real |
|---|---|
| Tests ejecutados | Suite entera: **14339 passed, 2596 skipped, 0 failed**. De F-172: 165 (93 en `test_f172_sql.py`, 72 en `test_f172_diccionario.py`), todos verdes; más los de F-067, F-073 y F-171 que se tocaron |
| Cobertura de líneas cambiadas | **N/A**: `PUERTA COBERTURA: N/A (F-172 no cambia líneas Python de producción frente a main)`. Todo el código de producción es SQL (`01_documentos.sql`, `02_fact_linea.sql`) y YAML |
| Mutantes / supervivientes | **86 generados, 86 muertos, 0 supervivientes, 0 equivalentes** (tabla MANUAL, `progress/mutacion_F-172.md`): uno por línea lógica de SQL cambiada en `01_documentos.sql` (62) y `02_fact_linea.sql` (24), sobre una copia `git archive 3f2cb2d` con los tests de F-172 (base 164 passed, 3 skipped). Incluye los 18 del reviewer. La campaña automática (`python -m harness.mutacion --feature F-172 --workers 1 --timeout 2400`) da ALCANCE VACÍO porque solo muta Python |
| Tiempo de la suite | 5163,88 s (1 h 26 min) |
| Capa e2e | N/A (`CAPA E2E: N/A`, sin `harness/servicios.json`) |

**T12**: cerrada con la tabla MANUAL (pasada de campaña, tras el APPROVED del reviewer principal en
`3f2cb2d`). Los tests de texto que matan esos mutantes (los `CASE` exactos de R3/R4, los ocho
positivos fabricados y la comparación de R5 con `08` y `10`) son los mismos de la fase RED.
