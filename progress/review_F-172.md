<!-- progress/review_F-172.md -->
Revisión completa (pasada 1, principal) · `git diff main..a568c0d` (base `5e60177`, 21 commits)

## Veredicto: APPROVED (pasada principal)

El SQL hace lo que dicen la spec y las decisiones D1-D7. Lo he comprobado por tres vías:
- **El texto**, leído entero.
- **18 mutantes a mano** sobre una copia: los 18 mueren solo con los tests de F-172.
- **El `SELECT` exacto** de las tres tablas de líneas, ejecutado en Azure en solo lectura y sacando solo recuentos: el grano es el mismo y todas las CR y CP salen enmascaradas.

**C1 va por la vía escrita** (exit 1 solo por un test ajeno de reloj; ver Puerta). **La mutación NO está cerrada.** El sustituto del implementer no es la tabla MANUAL que pide C4 bis (punto 1). Queda para la pasada de evidencias, y mi tabla sirve de punto de partida. T12 en `[x]` es prematura.

**Nivel de rigor:** `critico`, declarado (disparador 3, datos personales). Exige fase RED, cobertura del 90 %, mutación con cero supervivientes y las MANUAL con su comando.
- N/A: `rigor.local.json` (no existe) y la capa e2e (no hay `servicios.json`).
- Habrá pasada de evidencias: sus puntos quedan «pendiente».

## Puerta (C1)

`ARNES_SIN_CACHE=1 bash harness/init.sh` sobre `a568c0d`, con la máquina cargada (campañas de mutación y suites de otros cuatro proyectos a la vez): **exit 1 por UN test ajeno**, `1 failed, 6856 passed, 2455 skipped in 6305.58s (1:45:05)` con `-x`. Cae `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`FileNotFoundError` de `nieto.pid`: con `timeout_s=3` el hijo no llega a escribir el pid del nieto); solo, pasa en 5,84 s.

El resto de la suite, desde su fichero y deseleccionándolo: `7492 passed, 141 skipped, 1 deselected in 1420.84s`. Juntos, sin los 10 tests de `test_f059_ejecucion.py` que corrieron dos veces y con el r9 suelto: **14339 passed, 2596 skipped, 0 failed**, idénticos a la puerta exit 0 del implementer sobre `7ccdbd2`. El resto de la puerta: `PUERTA COBERTURA: N/A (F-172 no cambia líneas Python de producción frente a main)`, `TAMAÑO` [OK] (impl 164/220), `CARRIL` N/A, `CAPA E2E: N/A`, rama [OK]. Árbol limpio después (`git status`: solo los dos `mutacion_*.json` previos).

**C1 va por la vía escrita de F-171**, como indicó el líder. Queda a la vista del humano, que puede pedir una puerta en una máquina en calma antes del `done`; la de la pasada de evidencias debería salir exit 0.

## Los cuatro puntos del líder

**1 · Mutación con alcance vacío.**
- **Alcance recalculado:** `alcance_de_feature("F-172", base="main", rama="a568c0d")` da 0 ficheros y 0 líneas.
- **Prueba de control:** ignorando la exclusión, `generar_mutantes` da 289 mutantes en los `.py` del diff (todos son tests) y 0 en `01_documentos.sql`, que tiene 106 líneas cambiadas. El cero es por diseño (solo muta Python), no por un generador roto.
- **El sustituto, por sí solo, no cumple C4 bis.** Los «positivos fabricados» y las comparaciones del `CASE` son tests sobre el texto, no mutantes. Cuando la campaña automática da 0, C4 bis pide una tabla MANUAL con una fila por mutante: `fichero:línea`, texto exacto original → mutado y nº de fallos. Así lo hicieron F-107 y F-127, también crítica y de SQL.
- **Mi tabla (RM4):** sobre una copia `git archive` de `a568c0d` en mi scratchpad, con solo `test_f172_sql.py` y `test_f172_diccionario.py` y sin `-x` (para que el hash de F-073 no mate nada por su cuenta). Salen **18/18 muertos** (tabla al final). No hay hueco en los tests: no pido cambio de código ni de tests.
- **Lo que falta, para la pasada de evidencias:**
  - la tabla, en el papeleo del implementer: `impl_F-172.md` o un `progress/mutacion_F-172.md` a mano;
  - dos filas reproducidas por el reviewer de evidencias.

  No hay ningún «equivalente» que tenga que aceptar el humano.

**2 · Las seis desviaciones: las acepto todas.**

| Desviación | Juicio |
|---|---|
| (1) Alias `ana` | No cambia el resultado y deja intacta la copia de la CTE |
| (2) Hash de F-073 | Recalculado con su nota, como en F-083, F-084, F-067, F-128 y F-153. `01_documentos.sql` no está en ningún `FICHEROS_DEL_SELLO` |
| (3) `tipo_doc` | Tiene razón: ver debajo de la tabla |
| (4) `es_contrapartida_recurso` | Bien en `current.md`; en `tasks.md` T9 sigue mal (O2) |
| (5) Barrido de R20 acotado | Vale: ver debajo de la tabla |
| (6) `test_f171` | No se debilita: sigue exigiendo la entrada de F-171 entre la 83 y la 85. El `== 84` rompía cualquier subida (la lección de F-128). El R18 de F-172 lo evita: `== main + 1` antes del merge y `>= main` después |

- **(3) `tipo_doc`.** En Azure, el albarán de origen de las líneas de factura es ALBARAN en 855.881, PROFORMA en 18.035, NOTA en 7 y OTRO en 1. Con solo 'ALBARAN' se perderían 18.043. Queda fuera 1 línea OTRO, que además es ambigua porque OTRO sale en las dos ramas. R15 se aprobó con 'ALBARAN' (O1).
- **(5) Barrido de R20.** Lo que traen los ficheros compartidos son dos cuentas genéricas de nómina de F-150 (una 465 y una 476), no de una persona. He barrido además **todas** las líneas añadidas (1.867) buscando códigos CR de 10 dígitos, `CP.` seguido de código, NIF/NIE, correos, IP, GUID y palabras de clave: 0 en todo. Los 30 «correos» eran `@pytest.mark`, y no aparece ningún nombre de cuenta.

**3 · Máscaras frente a D1 y D2.**
- **En el SQL** hay dos `CASE` por tabla, con los literales del dominio. La CP es la CTE `cp` de `08`/`10`, comparada por test. `cue.res` y `ana.res` solo salen por el `ELSE`, y `fact_compras_linea` copia los nombres ya enmascarados.
- **En Azure** ejecuté el `SELECT` exacto de `01`, en solo lectura, con la temporal como CTE y sacando solo recuentos. En las tres tablas coinciden las filas, las distintas, las de `raw` con cabecera y las de `compras` de anoche:

| Tabla | Filas | En CR / enmascaradas | CP enmascaradas | Sin cuenta | Id sin resolver |
|---|---:|---:|---:|---:|---:|
| `contrato_lineas` | 249.957 | 0 / 0 | 5 | 6.250 | 0 |
| `albaran_lineas` | 1.190.135 | 139 / 139 | 3.159 | 10.454 | 0 |
| `factura_lineas` | 1.118.794 | 1.678 / 1.678 | 36.180 | 317 | 0 |

- **Ningún otro camino de `compras` publica ese nombre abierto.**
  - Las cabeceras dan solo el código (`cuenta_contable`) y el id de la analítica, y no hay ninguna CR en cabecera (0 en `albaranes` y 0 en `v_facturas_pago`).
  - `vencimientos.cuenta_contable_nombre` no se enmascara, pero tiene 0 filas CR (O3).
  - De las 891 CP, ningún código lleva un DNI o NIE ni contiene el nombre.
- **El total lo lee abierto sin objetos nuevos.** R12 fija `cuenta_id`/`nombre_cuenta` y `cuenta_analitica_id`/`descripcion_cuenta`; la spec midió una cobertura del 100 %. Lo único abierto para todos es `maestro.cuentas_analiticas`: es D7, aceptada, y la cierra F-167 (prioridad 2).

**4 · Contrato.**
- **Columnas:** solo al final. Lo fijan R1/R8 (alias exactos), R9/R10 (21 + 7 por rama) y F-067 R17 (prefijo).
- **Filas:** las mismas (tabla del punto 3). `raw.con` es único por `ide` (índice único, 0 repetidos) y la temporal tiene PK. Si una línea saliera dos veces, `ADD PRIMARY KEY (linea_id)` haría fallar el build dentro de la transacción.
- **Lectores:** no hay `SELECT *` ni `x.*` en `03_views.sql` (`v_pbi_*`), `06`, `08`, `15`, `16` ni `postventa/08_coste_obra.sql`. Ningún Python lee estas tablas.
- **La temporal:** `execute_sql_file` corre el fichero en UNA transacción, sin `COMMIT` dentro, igual que `_f168_fuentes`, que ya va en la nocturna. `check-declarados` no la inventaría: 339 objetos, ninguno `_f172`.

## Checkpoints

| Bloque | Estado |
|---|---|
| **C1** | [x] por la vía escrita (sección Puerta): exit 1 solo por `test_f059_r9` con carga; el resto, verde y con los totales del implementer · [x] los siete ficheros |
| **C2** | [x] una activa, prioridad 1, en su rama, `in_review` · [x] `current.md`, con ~6.300 líneas de sesiones cerradas, como en F-171 (O4) · [x] `history.md` |
| **C3** | [x] hexagonal: SQL en `compras/`, sin fichero nuevo · [x] ruta en la primera línea; sin `print`, TODO, secretos ni dependencias nuevas · [x] semántica: `R-CODIGO-POR-EMPRESA` (agrupar por el id), cabecera frente a línea y la cuenta puente, documentadas. Ámbito/fase, `importe_*` y `obrfasamb` no aplican |
| **C3 bis** | N/A: no toca `docs/referencia/`. El barrido está hecho de todas formas (2, desviación 5) |
| **C3 ter** | [x] fecha y origen (correo del 2026-11-27, literales de design §9) · [x] interpretación separada · [x] D1-D7 decididas, aunque `requirements.md` aún dice «D7 queda abierta» (O1) |
| **C3 quater** | [x] `b4ed309`: solo `datamart_seg_anual.md` (+29), en commit aparte y con su SHA en el informe · [x] sin push (no está en `origin/main`) · [x] coincide con la «Frontera» (O5) |
| **C4** | [x] 24 requisitos con test; R23 y R24 son MANUAL · [x] sin red ni base · [x] T9 y T10, con su comando, en `current.md` · [x] ningún doble nuevo |
| **C4 bis** | [x] rigor declarado · [x] fase RED con trazas reales (T1: 33 failed; T4: 70 failed) · [x] cobertura `N/A` con su motivo impreso (ningún Python de producción) · [x] «Evidencias»: los cuatro números, 1 worker y la fila e2e · **pendiente, pasada de evidencias:** la tabla MANUAL y su reproducción (punto 1), y RM1/RM2 si la campaña los da · N/A: la regla de 60 s, el coste por mutante, NO VÁLIDA, PODADO y los supervivientes (no hay informe automático y mis 18 mueren); RM5 (no hay equivalentes); RM6 (no se quitó ninguna guarda); RM7 (R5 es un orden dentro del fichero, no una puerta delante de un colaborador); capa e2e y capa local |
| **C4 ter** | N/A: no hay `rutas_sensibles.json` |
| **C5** | [x] T1-T8 y T11 con su `F-172 Tn:`; T9 y T10, MANUAL y abiertas; T12 la reabre el punto 1 (y su commit no lleva `T12:`) · [x] sin temporales nuevos (los dos `mutacion_*.json` son previos y no los toco) · [x] `features.json` |

**Cobertura requisito → test.** La tabla «Trazabilidad» de `progress/impl_F-172.md` es correcta; la he comprobado contra los dos ficheros de test:
- **`test_f172_sql.py`:** R1-R12, R19 y R20, más F-067 R17/R18 para R1/R2.
- **`test_f172_diccionario.py`:** R13-R18, R21 y R22 (R22 con `skip` si falta `azure-apps`).
- **MANUAL:** R23 y R24, en T9 y T10. Sus filas y sus máscaras las he adelantado en solo lectura (punto 3).

## Mutantes a mano: 18/18 muertos

Copia de `a568c0d`, ejecutando solo los tests de F-172 y sin `-x`. Los blancos de alineación son los del fichero; en lo mutado, «…» repite el resto del original. «Fallos» es el número de tests de F-172 en rojo. La base es 163 passed y 3 skip, porque la copia no tiene git ni `azure-apps`.

| Id | Fichero:línea | Original → mutado | Fallos |
|---|---|---|---:|
| M01 | 01:506 albarán | `\|544\|4753)'` → `\|544)'` | 2 |
| M02 | 01:654 factura | `THEN '(cuenta restringida)' ELSE cue.res END` → `THEN cue.res ELSE cue.res END` | 2 |
| M03 | 01:293 contrato | `CASE WHEN cp.cuenta_analitica_id IS NOT NULL` → `… IS NULL` | 1 |
| M04 | 01:515 albarán | `cp.cuenta_analitica_id = NULLIF(l.caaide, 0)` → `… = NULLIF(l.cueide, 0)` | 1 |
| M05 | 01:189 | `SELECT cuenta_analitica_id FROM cp;` → `… FROM cp_recurso;` | 1 |
| M06 | 01:171 | `WHERE ccp.cod = 'CP'` → `WHERE ccp.cod = 'CPX'` | 2 |
| M07 | 01:152 | `ON COMMIT DROP AS` → `ON COMMIT PRESERVE ROWS AS` | 11 |
| M08 | 01:191 | `ALTER TABLE _f172_cuentas_cp ADD PRIMARY KEY (cuenta_analitica_id);` → (nada) | 1 |
| M09 | 01:661 factura | `LEFT JOIN raw.con ana` → `JOIN raw.con ana` | 1 |
| M10 | 01:292 contrato | `ana.cod AS codigo_cuenta_analitica_linea` → `cue.cod AS …` | 1 |
| M11 | 01:508 albarán | `NULLIF(l.caaide, 0) AS cuenta_analitica_linea_id` → `l.caaide AS …` | 1 |
| M12 | 01:658 factura | `ELSE ana.res END AS nombre_cuenta_analitica_linea` → `ELSE ana.cod END …` | 2 |
| M13 | 01:289 contrato | `CASE WHEN cue.cod ~` → `CASE WHEN ana.cod ~` | 1 |
| M14 | 02:130 FACTURA | `l.nombre_cuenta_analitica_linea,` → `alb_l.nombre_cuenta_analitica_linea,` | 2 |
| M15 | 02:90 ALBARAN | `NULL::INTEGER AS albaran_linea_id` → `l.linea_id AS albaran_linea_id` | 1 |
| M16 | 02:50 CONTRATO | `l.nombre_cuenta_linea AS nombre_cuenta_linea` → `l.codigo_cuenta_linea AS …` | 1 |
| M17 | 01:294 contrato | `THEN '(cuenta restringida)' ELSE ana.res` → `THEN '(cuenta restringida) ' ELSE ana.res` | 2 |
| M18 | 01:296 contrato | `cue.ide = NULLIF(l.cueide, 0)` → `… AND cue.tip = 17` | 1 |

## Observaciones (no bloquean)

- **O1 · Para el humano:**
  - R15, desde `fact_compras_linea`, queda más ancha que lo aprobado (desviación 3): hay que anotarlo en R15.
  - La línea 7 de `requirements.md` aún dice «D7 queda abierta».
- **O2 · `tasks.md` T9:**
  - pone `m.es_contrapartida`; la columna es `es_contrapartida_recurso`;
  - su punto 3 solo ve las CP con movimiento: deja fuera 42 de 891, aunque hoy ninguna de ellas sale en una factura.
- **O3 · `compras.vencimientos.cuenta_contable_nombre` (F-037) no tiene máscara.** Hoy no tiene ninguna fila CR. Es para F-167 o para otra feature.
- **O4 · `current.md`:** lo purga el líder.
- **O5 · El `push` de `azure-apps`** sube también tres commits de otros proyectos (`sigrid_api.md`, `dedicacion.md` y proformas). Antes, `pull`.

## Automejora (propuesta, no aplicada)

**`CHECKPOINTS.md`, C4 bis:**
- En `critico`, un alcance vacío de SQL o YAML NO cierra la mutación: hace falta la tabla MANUAL, y los «positivos fabricados» no la sustituyen.
- RM3 vale para tests de comportamiento. Con tests sobre el TEXTO, un mutante equivalente en comportamiento muere legítimamente.

**De F-095, sigue pendiente:** un `mutar_sql.py` común en `harness/`, que valdría también para `arnes-base`.
