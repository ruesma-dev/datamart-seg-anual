<!-- progress/mutacion_F-172.md -->
# F-172 · Campaña de mutación MANUAL (C4 bis, rigor `critico`)

La campaña automática (`python -m harness.mutacion --feature F-172 --workers 1 --timeout 2400`)
da ALCANCE VACÍO porque solo muta Python, y todo el código de producción de F-172 es SQL. Esta es la
tabla MANUAL que pide C4 bis en ese caso, como en F-107 y F-127.

## Cómo se midió

| Dato | Valor |
|---|---|
| SHA medido | `3f2cb2d` (el que aprobó el reviewer; el SQL no cambia después) |
| Copia | `git archive 3f2cb2d` a un directorio NUEVO del scratchpad del implementer (`f172_mutantes/copia_3f2cb2d`), sin `.env`, sin git y sin `azure-apps` al lado |
| Comando por mutante | `python -m pytest tests/test_f172_sql.py tests/test_f172_diccionario.py -q -p no:cacheprovider --tb=no`, desde la copia y sin `-x` |
| Base | **164 passed, 3 skipped, 0 failed** antes de los mutantes; 164 passed, 3 skipped, 0 failed al terminar (los 3 skip son R18 x2 y R22: sin git ni `azure-apps`) |
| Restauración | cada fichero se reescribe con sus bytes originales tras su mutante; al final, `cmp` contra `git show 3f2cb2d:` de los dos SQL: idénticos |
| Mutantes | **86**: 62 en `compras/01_documentos.sql` y 24 en `compras/02_fact_linea.sql` |
| Resultado | **86/86 muertos, 0 supervivientes, 0 equivalentes** |

Alcance: una mutación por cada línea lógica de SQL cambiada por F-172 (los comentarios no cuentan).
- **La temporal de las CP**: cada línea de las cuatro CTE, el `ON COMMIT DROP`, el `SELECT` final y
  la clave primaria (la línea 183 lleva dos mutantes, uno por condición).
- **Las seis columnas y los tres `LEFT JOIN`**, en las tres tablas de líneas: 11 líneas por tabla,
  con una mutación distinta en cada tabla (33 mutantes).
- **Las tres ramas de `fact_compras_linea`**: la coma de `codigo_contrato`, que se borra, y las
  siete columnas nuevas.

Incluye los 18 del reviewer (su id → el de esta tabla): M01→M37, M02→M41, M03→M48, M04→M61,
M05→M28, M06→M13, M07→M01, M08→M29, M09→M59, M10→M45, M11→M43, M12→M53, M13→M36, M14→M85,
M15→M78, M16→M66, M18→M54; su M17 (espacio en el texto de la máscara CP, 01:294) tiene aquí su
análogo en la máscara CR (M39, 01:290).

## Tabla

«Fallos» = tests de F-172 en rojo con el mutante puesto. `01` = `01_documentos.sql`, `02` =
`02_fact_linea.sql`; el texto es el fragmento exacto de la línea que se sustituye.

| Id | Fichero:línea | Bloque | Original → mutado | Fallos |
|---|---|---|---|---:|
| M01 | 01:152 | temporal CP | `ON COMMIT DROP AS` → `ON COMMIT PRESERVE ROWS AS` | 11 |
| M02 | 01:153 | temporal CP | `WITH cp_recurso AS (` → `WITH RECURSIVE cp_recurso AS (` | 2 |
| M03 | 01:155 | temporal CP | `SELECT DISTINCT r.caaconide` → `SELECT r.caaconide` | 2 |
| M04 | 01:156 | temporal CP | `FROM raw.res r` → `FROM raw.rec r` | 2 |
| M05 | 01:157 | temporal CP | `WHERE r.caaconide <> 0` → `WHERE r.caaconide <> 1` | 2 |
| M06 | 01:161 | temporal CP | `SELECT DISTINCT caa.cenide` → `SELECT DISTINCT caa.ide` | 2 |
| M07 | 01:162 | temporal CP | `FROM raw.caa caa` → `FROM raw.cen caa` | 2 |
| M08 | 01:163 | temporal CP | `c.cuenta_analitica_id = caa.ide` → `c.cuenta_analitica_id = caa.cenide` | 2 |
| M09 | 01:164 | temporal CP | `WHERE caa.cenide <> 0` → `WHERE caa.cenide >= 0` | 2 |
| M10 | 01:168 | temporal CP | `SELECT n.ide AS` → `SELECT ccp.ide AS` | 2 |
| M11 | 01:169 | temporal CP | `FROM raw.cen n` → `FROM raw.caa n` | 2 |
| M12 | 01:170 | temporal CP | `JOIN raw.con ccp` → `LEFT JOIN raw.con ccp` | 2 |
| M13 | 01:171 | temporal CP | `WHERE ccp.cod = 'CP'` → `WHERE ccp.cod = 'CPX'` | 2 |
| M14 | 01:175 | temporal CP | `SELECT c.cuenta_analitica_id` → `SELECT DISTINCT c.cuenta_analitica_id` | 2 |
| M15 | 01:176 | temporal CP | `FROM cp_recurso c` → `FROM centros_cp c` | 2 |
| M16 | 01:177 | temporal CP | `UNION` → `UNION ALL` | 2 |
| M17 | 01:178 | temporal CP | `SELECT a.cueide` → `SELECT a.cenide` | 2 |
| M18 | 01:179 | temporal CP | `FROM raw.apa a` → `FROM raw.apu a` | 2 |
| M19 | 01:180 | temporal CP | `asi.ide = a.conide` → `asi.ide = a.ide` | 2 |
| M20 | 01:181 | temporal CP | `JOIN raw.caa caa ON caa.ide = a.cueide` → `LEFT JOIN raw.caa caa ON caa.ide = a.cueide` | 2 |
| M21 | 01:182 | temporal CP | `JOIN centros_cp cc` → `JOIN centro_cp cc` | 2 |
| M22 | 01:183 | temporal CP | `WHERE asi.tip = 32` → `WHERE asi.tip = 20` | 2 |
| M23 | 01:183 | temporal CP | `COALESCE(a.hab, 0) <> 0` → `COALESCE(a.deb, 0) <> 0` | 2 |
| M24 | 01:184 | temporal CP | `UNION` → `UNION ALL` | 2 |
| M25 | 01:185 | temporal CP | `SELECT caa.ide` → `SELECT caa.cenide` | 2 |
| M26 | 01:186 | temporal CP | `FROM raw.caa caa` → `FROM raw.cen caa` | 2 |
| M27 | 01:187 | temporal CP | `JOIN centro_cp k` → `JOIN centros_cp k` | 2 |
| M28 | 01:189 | temporal CP | `FROM cp;` → `FROM cp_recurso;` | 1 |
| M29 | 01:191 | temporal CP | `ALTER TABLE _f172_cuentas_cp ADD PRIMARY KEY (cuenta_analitica_id);` → (se borra la línea) | 1 |
| M30 | 01:287 | contrato_lineas | `NULLIF(l.cueide, 0)` → `l.cueide` | 1 |
| M31 | 01:504 | albaran_lineas | `NULLIF(l.cueide, 0)` → `NULLIF(l.caaide, 0)` | 1 |
| M32 | 01:651 | factura_lineas | `NULLIF(l.cueide, 0)` → `NULLIF(l.cueide, 1)` | 1 |
| M33 | 01:288 | contrato_lineas | `cue.cod ` → `ana.cod ` | 1 |
| M34 | 01:505 | albaran_lineas | `cue.cod ` → `cue.res ` | 2 |
| M35 | 01:652 | factura_lineas | `AS codigo_cuenta_linea` → `AS cuenta_contable` | 2 |
| M36 | 01:289 | contrato_lineas | `CASE WHEN cue.cod ~` → `CASE WHEN ana.cod ~` | 1 |
| M37 | 01:506 | albaran_lineas | `\|544\|4753)'` → `\|544)'` | 2 |
| M38 | 01:653 | factura_lineas | `'^(640\|641\|642\|643\|644\|645\|649\|465\|466\|476\|460\|461\|544\|4753)'` → `'(640\|641\|642\|643\|644\|645\|649\|465\|466\|476\|460\|461\|544\|4753)'` | 1 |
| M39 | 01:290 | contrato_lineas | `THEN '(cuenta restringida)'` → `THEN '(cuenta restringida) '` | 2 |
| M40 | 01:507 | albaran_lineas | `ELSE cue.res END` → `ELSE ana.res END` | 2 |
| M41 | 01:654 | factura_lineas | `THEN '(cuenta restringida)' ELSE cue.res END` → `THEN cue.res ELSE cue.res END` | 2 |
| M42 | 01:291 | contrato_lineas | `NULLIF(l.caaide, 0)` → `NULLIF(l.cueide, 0)` | 1 |
| M43 | 01:508 | albaran_lineas | `NULLIF(l.caaide, 0)` → `l.caaide` | 1 |
| M44 | 01:655 | factura_lineas | `AS cuenta_analitica_linea_id` → `AS cuenta_analitica_id` | 2 |
| M45 | 01:292 | contrato_lineas | `ana.cod ` → `cue.cod ` | 1 |
| M46 | 01:509 | albaran_lineas | `ana.cod ` → `ana.res ` | 2 |
| M47 | 01:656 | factura_lineas | `ana.cod ` → `cp.cuenta_analitica_id ` | 1 |
| M48 | 01:293 | contrato_lineas | `IS NOT NULL` → `IS NULL` | 1 |
| M49 | 01:510 | albaran_lineas | `cp.cuenta_analitica_id IS NOT NULL` → `ana.ide IS NOT NULL` | 1 |
| M50 | 01:657 | factura_lineas | `CASE WHEN cp.cuenta_analitica_id IS NOT NULL` → `CASE WHEN FALSE` | 1 |
| M51 | 01:294 | contrato_lineas | `ELSE ana.res END` → `ELSE cue.res END` | 2 |
| M52 | 01:511 | albaran_lineas | `THEN '(cuenta restringida)'` → `THEN NULL` | 2 |
| M53 | 01:658 | factura_lineas | `ELSE ana.res END` → `ELSE ana.cod END` | 2 |
| M54 | 01:296 | contrato_lineas | `cue.ide = NULLIF(l.cueide, 0)` → `cue.ide = NULLIF(l.cueide, 0) AND cue.tip = 17` | 1 |
| M55 | 01:513 | albaran_lineas | `LEFT JOIN raw.con cue` → `JOIN raw.con cue` | 1 |
| M56 | 01:660 | factura_lineas | `cue.ide = NULLIF(l.cueide, 0)` → `cue.ide = l.cueide` | 2 |
| M57 | 01:297 | contrato_lineas | `ana.ide = NULLIF(l.caaide, 0)` → `ana.ide = NULLIF(l.cueide, 0)` | 1 |
| M58 | 01:514 | albaran_lineas | `ana.ide = NULLIF(l.caaide, 0)` → `ana.ide = l.caaide` | 2 |
| M59 | 01:661 | factura_lineas | `LEFT JOIN raw.con ana` → `JOIN raw.con ana` | 1 |
| M60 | 01:298 | contrato_lineas | `LEFT JOIN _f172_cuentas_cp cp` → `JOIN _f172_cuentas_cp cp` | 1 |
| M61 | 01:515 | albaran_lineas | `cp.cuenta_analitica_id = NULLIF(l.caaide, 0)` → `cp.cuenta_analitica_id = NULLIF(l.cueide, 0)` | 1 |
| M62 | 01:662 | factura_lineas | `cp.cuenta_analitica_id = NULLIF(l.caaide, 0)` → `cp.cuenta_analitica_id = l.caaide` | 2 |
| M63 | 02:46 | CONTRATO | `c.codigo_contrato               AS codigo_contrato,` → (se borra la línea) | 1 |
| M64 | 02:48 | CONTRATO | `l.cuenta_linea_id               AS` → `l.cuenta_analitica_linea_id      AS` | 1 |
| M65 | 02:49 | CONTRATO | `l.codigo_cuenta_linea           AS` → `c.codigo_contrato               AS` | 1 |
| M66 | 02:50 | CONTRATO | `l.nombre_cuenta_linea           AS` → `l.codigo_cuenta_linea           AS` | 1 |
| M67 | 02:51 | CONTRATO | `l.cuenta_analitica_linea_id     AS` → `l.cuenta_linea_id               AS` | 1 |
| M68 | 02:52 | CONTRATO | `l.codigo_cuenta_analitica_linea AS` → `l.nombre_cuenta_analitica_linea AS` | 1 |
| M69 | 02:53 | CONTRATO | `l.nombre_cuenta_analitica_linea AS` → `l.codigo_cuenta_analitica_linea AS` | 1 |
| M70 | 02:54 | CONTRATO | `NULL::INTEGER` → `NULL::BIGINT` | 1 |
| M71 | 02:82 | ALBARAN | `ctr.codigo_contrato,` → (se borra la línea) | 1 |
| M72 | 02:84 | ALBARAN | `l.cuenta_linea_id,` → `ctr.contrato_id AS cuenta_linea_id,` | 1 |
| M73 | 02:85 | ALBARAN | `l.codigo_cuenta_linea,` → `a.cuenta_contable AS codigo_cuenta_linea,` | 1 |
| M74 | 02:86 | ALBARAN | `l.nombre_cuenta_linea,` → `l.codigo_cuenta_linea AS nombre_cuenta_linea,` | 1 |
| M75 | 02:87 | ALBARAN | `l.cuenta_analitica_linea_id,` → `NULL::INTEGER AS cuenta_analitica_linea_id,` | 1 |
| M76 | 02:88 | ALBARAN | `l.codigo_cuenta_analitica_linea,` → `l.codigo_cuenta_linea AS codigo_cuenta_analitica_linea,` | 1 |
| M77 | 02:89 | ALBARAN | `l.nombre_cuenta_analitica_linea,` → `l.codigo_cuenta_analitica_linea AS nombre_cuenta_analitica_linea,` | 1 |
| M78 | 02:90 | ALBARAN | `NULL::INTEGER                   AS albaran_linea_id` → `l.linea_id AS albaran_linea_id` | 1 |
| M79 | 02:123 | FACTURA | `ctr.codigo_contrato,` → (se borra la línea) | 1 |
| M80 | 02:125 | FACTURA | `l.cuenta_linea_id,` → `alb_l.cuenta_linea_id,` | 2 |
| M81 | 02:126 | FACTURA | `l.codigo_cuenta_linea,` → `alb_l.codigo_cuenta_linea,` | 2 |
| M82 | 02:127 | FACTURA | `l.nombre_cuenta_linea,` → `alb_l.nombre_cuenta_linea,` | 2 |
| M83 | 02:128 | FACTURA | `l.cuenta_analitica_linea_id,` → `alb_l.cuenta_analitica_linea_id,` | 2 |
| M84 | 02:129 | FACTURA | `l.codigo_cuenta_analitica_linea,` → `alb_l.codigo_cuenta_analitica_linea,` | 2 |
| M85 | 02:130 | FACTURA | `l.nombre_cuenta_analitica_linea,` → `alb_l.nombre_cuenta_analitica_linea,` | 2 |
| M86 | 02:131 | FACTURA | `l.albaran_linea_id` → `alb_l.linea_id AS albaran_linea_id` | 1 |

## Supervivientes

Ninguno: no hay test nuevo ni equivalente que proponer al humano (RM3/RM5 no aplican).
Los menos cazados (1 fallo) mueren por un test exacto de texto (R2/R7, R1/R6, R9/R10 o R5). Según
la nota del reviewer sobre RM3, un mutante equivalente en comportamiento (por ejemplo M54,
`AND cue.tip = 17`, que hoy no filtra nada porque todas las cuentas son `tip` 17) muere aquí
legítimamente, porque el test fija el texto aprobado.
