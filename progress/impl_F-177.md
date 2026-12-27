<!-- progress/impl_F-177.md -->
# F-177 · Informe del implementer (`critico`)

Rama `feature/F-177-prev-imput-no-pendiente`, worktree `.claude/worktrees/f177`, desde `0410c85`.
Hechas T1-T15 y T20, un commit por tarea (`F-177 Tn: ...`). T19 (mutación) y T21 (puerta completa con
`.env`) se cerraron en la tercera pasada con las evidencias del líder (ver «Evidencias»). Quedan T16-T18
(MANUAL tras la nocturna, en `progress/current.md`).

## Qué cambió

- **La regla, en un solo sitio**: `stg.fn_clase_albaran(text)` (`sql/stg/13_clase_albaran.sql`, último
  sub-paso de `build_stg`), con su espejo en `etl_sigrid/domain/clase_albaran.py`. REIMPUTACION si la
  referencia contiene IMPU; si no, PREVISION si contiene PREV; si no, NORMAL (también NULL o vacía).
- **`compras`**: `clase_albaran` AL FINAL de `albaranes` (función), `albaran_lineas` (la de su albarán,
  `COALESCE` a NORMAL) y `fact_compras_linea` (NULL en CONTRATO y FACTURA). `v_pbi_albaranes_sin_facturar`
  y el pendiente de `v_pbi_contrato_consumo` solo cuentan NORMAL (`FILTER`). La vista nueva
  `compras.v_previsiones_vivas` (obra, proveedor; previsto, anulado, viva con signo).
- **`tesoreria`**: `09_albaranes_pendientes.sql` pone la clase a cada línea, deja fuera REIMPUTACION y
  parte las dos ventanas del FIFO por clase. `albaranes_pendientes_neto` solo lleva NORMAL. Las PREVISION
  van a la tabla nueva `previsiones_vivas_neto` (`00_setup.sql`, índice único `NULLS NOT DISTINCT`). Las
  guardas comprueban la función a la entrada y las dos tablas a la salida. El dominio gana
  `neto_fifo_por_clase`.
- **Hipótesis**: nace H31 (`COMO_ALBARAN`/`EXCLUIR`, CARTERA, ingrediente `previsiones_vivas_neto`) y el
  catálogo pasa a 31. H20 y H27 llevan las cifras del 2026-12-25. Cambian el paso 7 de la receta y los
  recuentos de `hipotesis_caja` y `hipotesis_caja_obra`.
- **Diccionario v95**: las fichas de compras, la vista nueva, la ficha de `previsiones_vivas_neto`,
  `albaranes_pendientes_neto` al día, el orden de magnitud (27,8 M€), P5, P12 y `R-CAJA-HIPOTESIS` (gana
  el objeto y H31). Sin regla nueva. Glosario: los términos 4, 26 y 34 pasan a `con_nota`, sin
  discrepancia; sus textos literales no cambian (lo comprueba un test).
- **CLI** (`inspect-albaranes-sin-facturar`): la ayuda y la cabecera lo dicen. **Documentos**:
  `docs/ARCHITECTURE.md` (tramos de compras y tesorería), el mapa de `CLAUDE.md` y el `COMMENT` de
  `08_hipotesis_caja_obra.sql` (31).
- **azure-apps**: `datamart_seg_anual.md` en commit aparte **`fb707bb`** (`pull --rebase` limpio: «up to
  date»; solo ese fichero; **sin push**). `generar-conocimiento-sigrid --comprobar`: «OK: 3 ficheros al
  dia», sin cambios.

## Ficheros

Nuevos: `etl_sigrid/domain/clase_albaran.py`, `sql/stg/13_clase_albaran.sql`, `tests/test_f177_dominio.py`,
`tests/test_f177_sql.py`, `tests/test_f177_diccionario.py` y `tests/test_f177_sandbox.py`.

Modificados: `domain/proyeccion_caja.py`, `build_stg_step.py`, `build_tesoreria_step.py`,
`sql/compras/01_documentos.sql`, `02_fact_linea.sql` y `03_views.sql`, `sql/tesoreria/00_setup.sql`, `08_*`
y `09_*`, `config/hipotesis_caja.yaml`, `config/diccionario/{00_global,compras,tesoreria,stg,glosario}.yaml`,
`main.py`, `docs/ARCHITECTURE.md`, `CLAUDE.md` y `specs/F-006-mcp-azure/design_detalle.md`. Papeleo:
`tasks.md` y `progress/current.md`.

## Desviaciones

| Requisito | Qué se hizo distinto | Por qué | Test que la fija | Aprobación |
|---|---|---|---|---|
| §9 (propiedades) | Propiedades con semilla fija (`SEMILLA=177`, 400 casos), no con `hypothesis` | `hypothesis` no está en el proyecto y la regla prohíbe añadir dependencias (patrón de F-118) | N/A: mismo resultado observable | humano, 2026-12-26 («Ok») |
| R3 / §4 | Ficha nueva `fn_clase_albaran` en `config/diccionario/stg.yaml`, fichero que §4 no lista | la puerta del diccionario exige ficha a todo lo publicado, también a las funciones (`test_f024_cli` daba «publicados y SIN ficha») | `test_f006_cobertura` (inventario) | humano, 2026-12-26 («Ok») |
| §4 | Enmienda en `specs/F-006-mcp-azure/design_detalle.md`: el inventario pasa a **379 objetos** | lo exige `test_f006_r24_el_diseno_declara_el_recuento_real_de_objetos` | ese mismo test | humano, 2026-12-26 («Ok») |
| R14 | `neto_fifo_por_clase` lanza `ValueError` ante una clase desconocida | decisión de implementación: una clase nueva sin tratar no debe pasar en silencio | `test_f177_r14_una_clase_desconocida_falla` | humano, 2026-12-26 («Ok») |
| R22 | El paso 7 nombra H02 (`H02 \`OTRO\``, letra de R22) aunque H02 es del paso PLAZO; se amplía `test_f150_r2` para CARTERA con H02, igual que SALDO con H30 | `test_f150_r2` exige que cada paso nombre solo sus hipótesis, y R22 pide citar H02 | `test_f150_r2_cada_paso_nombra_sus_hipotesis_y_solo_las_suyas` | humano, 2026-12-26 («Ok») |

Ninguna cambia un resultado de negocio: o las pide la puerta, o salen de un test de otra feature.
**Aceptadas las cinco por el humano el 2026-12-26 («Ok»)**, tras el resumen del líder.

## Tests de otras features adaptados (cuál y por qué R)

| Test | Cambio | R |
|---|---|---|
| `test_f157_step` r12, `test_f161_sql` r6 y `test_f168_sql` | el orden de sub-pasos de `build_stg` gana `clase_albaran` al final | R3 |
| `test_f128_sql` r10, `test_f153_sql` r1 y `test_f172_sql` (r1_r8, r2_r7, r9_r10) | columna final `clase_albaran` y `LEFT JOIN` a `compras.albaranes` en `albaran_lineas` | R6-R8 |
| `test_f172_diccionario` r13 | `clase_albaran` detrás de las seis de F-172 en las fichas | R7, R8 |
| `test_f150_albaranes` r34 | las ventanas parten también por `x.clase` | R15 |
| `test_f150_receta` (r42, r47, r60, `PASO_DE_CADA_CODIGO`), `test_f140_hipotesis` (r1 y sentido de H31), `test_f140_paso` y `test_f140_sql` | de 30 a 31 hipótesis | R21 |
| `test_f150_diccionario` r2 | CARTERA puede citar H02 (ver «Desviaciones») | R22 |
| `test_f054_contenido` r22 | los términos 4, 26 y 34 pasan a `con_nota`, sin `resuelve` | R25 |
| `test_f073_sql` r23 | `HASH_01_DOCUMENTOS` recalculado, con su nota (igual que F-153 y F-172); otra vez en el ciclo 1, solo por el comentario | R6, R7 |
| `test_f150_diccionario` r32 (ciclo 1) | ARCHITECTURE dice «H01-H30 desde F-150 y H31 desde F-177» | R26 |
| `test_f153_diccionario` r11 y r14 | `clase_albaran` detrás de los tres estados; la ficha pasa de 49 a 50 columnas | R6 |
| `test_f141_perfil_restringido` r28 | `previsiones_vivas_neto` lleva el aviso del restringido (`tesoreria` está vetado entero, `grants.py`) | R23 |
| `test_f175_diccionario` r14 | 31 hipótesis | R21 |
| `test_f079_stg_consultable` r3 | `stg.fn_clase_albaran` en el inventario de funciones auxiliares | R3 |

Antes de reescribir cada frase del diccionario la busqué en `tests/`. La única que fijaba un test ajeno
fue «incurrido» en las fichas de compras (`test_f054_r23`): la quité (commit `7f935c0`).

## Fase RED (trazas reales)

**T1, dominio** · `python -m pytest tests/test_f177_dominio.py -q`:
```
E   ImportError: cannot import name 'clase_albaran' from 'etl_sigrid.domain' (...\etl_sigrid\domain\__init__.py)
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 1.65s
```
Con el módulo ya creado y antes de `neto_fifo_por_clase`:
```
E   ImportError: cannot import name 'neto_fifo_por_clase' from 'etl_sigrid.domain.proyeccion_caja' (...)
1 error in 1.75s
```
En verde (T2): `72 passed in 1.17s`.

**T3, SQL** · `python -m pytest tests/test_f177_sql.py -q` → `31 failed, 62 passed in 7.60s`. Fallaban, entre
otros, `r3_la_funcion_es_immutable_y_devuelve_texto`, `r3_los_literales_y_la_precedencia_son_los_del_dominio`,
`r9_la_vista_sin_facturar_solo_lleva_normales`, `r10_el_consumo_solo_filtra_el_pendiente`,
`r11_la_vista_de_previsiones_vivas_y_sus_columnas`, `r15_las_dos_ventanas_parten_por_clase`,
`r16_los_albaranes_solo_con_lineas_normales` y `r19_la_guarda_de_entrada_exige_la_funcion`. Los 62 que ya
pasaban son guardas que solo pueden caer después de un cambio: negativos de R4, conservación de R6 y R7,
sellos de R3 y R12.

**T9, CLI, hipótesis, receta, fichas y glosario** · `python -m pytest tests/test_f177_diccionario.py -q` →
`36 failed, 4 passed in 23.08s`. Dos muestras:
```
E  AssertionError: assert 'no incluye previsiones (PREV) ni reimputaciones (IMPU)' in 'Usage: inspect-albaranes-sin-facturar [OPTIONS] Líneas de albarán/proforma con importe pendiente de facturar. ...'
E  AssertionError: assert ['H01', 'H02'...', 'H06', ...] == ['H01', 'H02'...', 'H06', ...]
E    Right contains one more item: 'H31'
```
Los 4 que ya pasaban: el literal del glosario sin cambios (3) y «ninguna regla dura nueva» (1).

**Sandbox (R5, R17, R19, R20)** · `tests/test_f177_sandbox.py` contra un PostgreSQL 16 desechable local
(`F177_SANDBOX_DSN`, puerto 55177, en el scratchpad): **60 passed**. Sin la variable se saltan los 60.

## Mutantes del SQL a mano (R3, R15, R16), contra el sandbox

Uno a uno, en una copia del fichero, con `test_f177_sandbox.py` (60 casos). `09` es
`sql/tesoreria/09_albaranes_pendientes.sql` y `13` es `sql/stg/13_clase_albaran.sql` (líneas de HEAD).

| Mutante | Fichero:línea | Original → mutado | Resultado |
|---|---|---|---|
| M1 | `09`:141 y 142 | `PARTITION BY x.obra_id, x.proveedor_id, x.clase` → `PARTITION BY x.obra_id, x.proveedor_id` (en las dos ventanas) | 60 errores, por la guarda R18: muerto |
| M2 | `09`:141 | lo mismo, solo en la ventana `a_compensar` | 60 errores: muerto |
| M3 | `09`:174 | `WHERE f.clase = 'NORMAL'` → `WHERE f.clase = 'PREVISION'` | 3 fallos: muerto |
| M4 | `09`:119 | `AND x.clase <> 'REIMPUTACION';` → `AND x.clase <> 'NORMALX';` | 60 pasan: **equivalente en las tablas**, porque ningún INSERT deja pasar REIMPUTACION (filtran NORMAL o PREVISION). Lo caza el test estático `test_f177_r15_cada_linea_lleva_su_clase_y_fuera_las_reimputaciones`. **Equivalente, aceptado por el humano el 2026-12-27** («Ok» a pregunta expresa; `critico`) |
| M5 | `13`:31-32 | las dos ramas `WHEN` cambiadas de orden (`'%PREV%'` → `PREVISION` antes que `'%IMPU%'` → `REIMPUTACION`) | 4 fallos: muerto |
| R1 (reviewer) | `09`:142 | `x.clase` fuera solo de la ventana `acumulado` | 60 errores: muerto |
| R2 (reviewer) | `13`:31 | `LIKE '%IMPU%'` → `LIKE 'IMPU%'` | 5 fallos: muerto |

## Verificaciones MANUAL pendientes

T16-T18, tras la primera nocturna con la imagen nueva. Están en `progress/current.md` con sus comandos
y el «antes». Antes de desplegar, el aviso a Control de Costes (D6). Tras publicar la v95,
`estado_servidor()` de `mcp-bbdd`. Para sigrid-api: su regla de `sigrid_conocimiento/compras.yaml`
excluye por prefijo y se queda corta. El documento es de otro dueño y no lo he tocado.

## Salida de los tests (resultado real)

- **Tests de F-177**, con la sandbox (`F177_SANDBOX_DSN` local): `265 passed in 16.05s` en la pasada 1 (hoy 269: «Evidencias»).
- **Zonas tocadas** (`-k` con F-177 y f006, f019, f024, f025, f037, f047, f052, f054, f067, f073, f080, f083,
  f084, f102, f108, f118, f128, f138, f140, f141, f147, f149, f150, f153, f157, f161, f168, f172 y f175):
  `88 failed, 8523 passed, 478 skipped in 1872.14s (0:31:12)`. De esos 88, cinco eran tests ajenos por
  adaptar (F-073, F-141, F-153 ×2 y F-175, arriba). Tras adaptarlos, los ficheros con fallos dan
  `83 failed, 573 passed`, y **los 83 fallan igual en la base `0410c85`**: los pasé en un worktree temporal
  (ya borrado) y `diff` da los dos conjuntos IDÉNTICOS. Todos son por el `.env` (abajo).
- **Otras suites que leen los ficheros tocados** (f079, f090, f099, f132, f156, f160, f169, f176, f040 y
  f085): `8 failed, 1556 passed, 2253 skipped in 489.28s`. Siete son de `test_f132_retirada` (`.env`). El
  otro es `test_f079_r3_el_inventario...`, ya adaptado y en verde.
- **Suite entera (T21, la pasó el líder)**: `ARNES_SIN_CACHE=1 bash harness/init.sh` en la copia principal con
  `.env`, sobre `cd957c68`, el 2026-12-26: exit 0, `16620 passed, 2920 skipped` en 12.649,48 s.

**Fallos por falta de `.env`, no arreglados** (en el worktree no hay `.env`): los que dan `Field required`
o `SigridApiSettings`, o los de CLI con la salida vacía y código 1. Están en `test_f006_comandos`,
`test_f006_reglas` r9, `test_f024_cli` r19, `test_f025_cli`, `test_f025_huella` r22,
`test_f047_guardian_puerta` r8, `test_f052_cobertura`, `test_f052_comparar_huellas`, `test_f067_reset`
f132_r26, `test_f108_claves_alternativas` r12-r15, `test_f118_check` y `test_f132_retirada`. Fallan
igual en la base: ver arriba.

**ruff** sobre los 23 `.py` cambiados: 77 avisos, **los mismos 77 que en la base `0410c85`** (comparado en un
worktree temporal). Los ficheros nuevos salen limpios.

## Ciclo 1 (review `CHANGES_REQUESTED`, 2026-12-26)

- **Cambio 1** (`6bbe7a49`, RED en `4a9edc13`). La ficha de `v_previsiones_vivas` dice ahora con qué
  consulta de la vista sale cada cifra: `sum(importe_prevision_viva)` da 12,62; las filas > 0, 13,50;
  las 139 negativas, -0,88. Lo mismo dicen la nota de `prevision` y azure-apps (commit aparte
  **`59fc8b5`**, `pull --rebase` limpio, sin push). El **7,04 desaparece** de los tres sitios: salía del FIFO
  línea a línea (spec §3) y la vista no lo reproduce. RED: `3 failed, 40 passed`, por ejemplo
  `AssertionError: sum(importe_prevision_viva)\` da 12,62 M EUR`. He repasado `tesoreria.yaml`,
  `00_global.yaml`, H31 y los `COMMENT`: sus cifras son sumas de su propia columna y no repiten el error.
  La MANUAL de T16 comprueba las tres cifras contra la vista.
- **Observación 5** (`ca4034e4`). La `consulta_ejemplo` de `prevision` lleva el filtro de la vista
  (ALBARAN y PROFORMA, `< 1e8`) y conserva `clase_albaran`. Test nuevo, que en RED falló contra la consulta
  vieja.
- **Observación 2** (`89d18c3c`). ARCHITECTURE pone «H01-H30 desde F-150 y H31 desde F-177»
  (`test_f150_r32` adaptado).
- **Observación 6** (`4633bc01`). El comentario de `01_documentos.sql` dice que quien evita el NULL es el
  `COALESCE`. Hash de F-073 recalculado; las huellas de R9, R10 y R12 son de `03_views` y no cambian.
- **Observación 1** (`47435cdd`). `build_compras_step.py` no se toca. `current.md` avisa de que, la
  primera noche, `compras/01` necesita la función de `build_stg`.
- **Mutantes**: la tabla de arriba ya lleva fichero, línea y texto exacto. M4 quedó pendiente de la
  aceptación escrita del humano, que la dio el 2026-12-27 (ver «Evidencias»).
- **Tests** (`-k` con f177, f006, f054, f073, f128, f153, f172 y f150_diccionario, sin la variable de la
  sandbox): `22 failed, 4371 passed, 459 skipped in 1725.18s`. Los 22 son de `test_f006_comandos` y
  `test_f006_reglas` r9, y están todos en la lista de fallos por `.env` de la base (`comm` vacío). La
  sandbox no se repitió: en este ciclo el único SQL que cambia es un comentario de `compras/01`, que la
  sandbox no ejecuta. Antes, `test_f073`, `f102`, `f177_sql`, `f128`, `f153`, `f172`, `f067` y `f025`:
  `540 passed`.

## Fuera del alcance

El «último cierre» de la caja cae en el mes abierto (ya es F-180). Las previsiones viejas que nadie anuló
se pueden revisar con la vista nueva, por `dias_desde_ultima_prevision`. La regla de `sigrid_conocimiento`
es de sigrid-api.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests de F-177 | **269 passed in 32.71s** (2026-12-27, con la sandbox): 95 funciones, `dominio` 19, `sql` 35, `diccionario` 32 y `sandbox` 9 (contadas con `grep -c '^def test_'`) |
| Suites de las zonas tocadas | 8.523 passed. Los 83 fallos son del `.env` y salen idénticos en la base |
| Puerta completa (T21) | `ARNES_SIN_CACHE=1 bash harness/init.sh` (líder, copia con `.env`, `cd957c68`, 2026-12-26): exit 0, 16.620 passed, 2.920 skipped. `PUERTA TAMAÑO` OK, `CAPA E2E` N/A |
| Cobertura de las líneas cambiadas | `PUERTA COBERTURA`: **100,0 %** (28/28 líneas, umbral 90 %, `critico`, base `8c172123f9`) |
| Mutantes, campaña (T19) | `progress/mutacion_F-177.md`: 8 generados, 7 evaluados, **7 timeouts y 0 veredictos** (`--timeout 2400` frente a una base de 3.004,5 s, `--workers 1`). No vale como medida |
| Mutantes, juicio a mano | dominio: 7, **6 muertos y 1 equivalente** (`proyeccion_caja.py:475`, `strict=False`), repetido por el implementer el 2026-12-27 con el mismo resultado que el líder. SQL: 7 (2 del reviewer), 6 muertos y M4 equivalente. El humano aceptó el 2026-12-27 el juicio a mano, el 475 y M4 |
| Tiempo de la suite | F-177: 32,71 s; zonas tocadas: 1.872 s; suite entera: 12.649,48 s (3 h 30 min 49 s); campaña: 31.823,2 s, sin workers paralelos |
| Capa e2e | N/A: la spec no marca requisitos `(capa: e2e)` (24 unit y 4 de integración: las MANUAL y la sandbox) |
