<!-- progress/mutacion_F-175.md -->
# F-175 · Campaña de mutación (T16, rigor `critico`)

## Estado: campaña OFICIAL 7/7 muertos, 0 supervivientes; medida aparte, 47/47

**Oficial** (la lanzó el líder el 2026-12-11 en el checkout con `.env`, sobre `dc10b8b`, exit 0):
`.venv/Scripts/python.exe -m harness.mutacion --feature F-175 --base main --rama feature/F-175-mutacion-lider
--workers 1 --con-seleccion --timeout 2400 --salida <scratchpad>` (la rama era temporal, en el mismo commit).

### Alcance (tal cual lo escribió la herramienta)

Origen del diff: **rama** (`3a1ff65020776c515ff2df7786ab08acdf4ba21d` .. `feature/F-175-mutacion-lider`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/domain/proyeccion_caja.py` | 58 | 12 |
| **Total** | **58** | **12** |

### Totales (tal cual)

| Métrica | Valor |
|---|---|
| Mutantes generados | 12 |
| Mutantes evaluados | 7 |
| Muertos | 7 |
| Supervivientes | 0 (0 podados sin ejecutar, 0 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 9693.9 s |
| SHA de HEAD medido | `dc10b8b9cf160ed7f1f0e1f7ebf8ec9b8ed421d7` |
| Línea base (s) — `.` | 2503.6 |
| Media por mutante evaluado (s) | 1384.8 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 12 generados → 7 candidatos, uno por línea |
| Muestreo | no: campaña completa (7 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `dc10b8b9cf160ed7f1f0e1f7ebf8ec9b8ed421d7` |
| Medición del mapa (s) | `.`: 3665.5 |
| Tests en la suite | `.`: 17381 |
| Tamaño medio del subconjunto | 19.0 tests (5 mutantes) |
| Revalidados con la suite entera | 0 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 1749.0 (2 mutantes) |

Dos intentos previos salieron con código 3 sin evaluar nada, por el entorno: en el worktree no hay `.env`
y en el checkout principal se usó primero el Python del sistema, sin `coverage`. No cuentan.

Los otros 5 mutantes de dominio comparten línea con uno evaluado; los 12 están en la medida aparte.

## Medida aparte del implementer (12 de dominio y 35 de SQL)

| Parte | Mutantes | Muertos | Supervivientes |
|---|---:|---:|---:|
| Dominio: los que genera el propio harness, TODOS, sin muestreo | 12 | 12 | 0 |
| SQL de R7, R8, R11 y R12: tabla manual | 35 | 35 | 0 |

- **SHA medido**: `57276da`, en una copia de `git archive` en el scratchpad; las pasadas no tocan el árbol.
- **Juez del dominio**: `test_f175_dominio`, `test_f175_sql`, `test_f175_diccionario` y `test_f150_hueco`
  (base: 140 passed, 1 skipped). Una muerte con este subconjunto vale para la suite entera, que lo
  contiene. Alcance: 58 líneas, el mismo que anuncia el harness.
- **Juez del SQL**: `test_f175_sql` y `test_f150_sql` (base: 155 passed). Son tests de TEXTO: comparan
  fragmentos exactos, no ejecutan el SQL.
- **Contraste ejecutando el SQL** (columna «Postgres»): `00` + `06` + `07` mutado en un PostgreSQL 16
  local de usar y tirar. CAMBIA: otras cifras; ERROR: salta una guarda; igual: esos datos no lo
  distinguen. Es solo informativo y no forma parte de la suite.
- **Restauración**: los dos ficheros, idénticos a los de `57276da` (`cmp`), y las bases otra vez en verde.

## Primera pasada del SQL: 7 supervivientes, cerrados con tests

Sobre `4de55db`, 25 de 32 muertos. Sobrevivían M11, M16, M17, M25, M28, M31 y M32: huecos REALES de los
tests, ningún equivalente (M25 y M28 daban otras cifras en el Postgres sin que fallara ningún test).
Cerrados en `57276da` con dos tests nuevos y dos aserciones reforzadas; el SQL de producción no cambia.
M33-M35 se añadieron en la segunda pasada.

## Dominio (`etl_sigrid/domain/proyeccion_caja.py`)

| Id | Línea | Original → mutado | Test que lo mata | Salida real |
|---|---:|---|---|---|
| D01 | 371 | `CLASES_EFECTO: tuple[int, ...] = (4, 5)` → `CLASES_EFECTO: tuple[int, ...] = (5, 5)` | `test_f175_r9_los_literales` | 4 failed, 136 passed, 1 skipped; `test_f175_dominio.py:137: AssertionError: assert None == 'EFECTO'` |
| D02 | 371 | `CLASES_EFECTO: tuple[int, ...] = (4, 5)` → `CLASES_EFECTO: tuple[int, ...] = (4, 6)` | `test_f175_r9_los_literales` | 5 failed, 135 passed, 1 skipped; `test_f175_dominio.py:137: AssertionError: assert None == 'EFECTO'` |
| D03 | 373 | `CLASE_DESCUENTO = 1` → `CLASE_DESCUENTO = 2` | `test_f175_r9_los_literales` | 5 failed, 135 passed, 1 skipped; `test_f175_dominio.py:137: AssertionError: assert None == 'DESCUENTO'` |
| D04 | 382 | `if clase in CLASES_EFECTO:` → `if clase not in CLASES_EFECTO:` | `test_f175_r9_mecanismo_por_clase[4-EFECTO]` | 13 failed, 127 passed, 1 skipped; `test_f175_dominio.py:137: AssertionError: assert None == 'EFECTO'` |
| D05 | 384 | `if clase == CLASE_DESCUENTO:` → `if clase != CLASE_DESCUENTO:` | `test_f175_r9_mecanismo_por_clase[1-DESCUENTO]` | 11 failed, 129 passed, 1 skipped; `test_f175_dominio.py:137: AssertionError: assert None == 'DESCUENTO'` |
| D06 | 408 | `comparable = (facturado or _CERO) + (retencion_descuento or _CERO)` → `comparable = (facturado and _CERO) + (retencion_descuento or _CERO)` | `test_f175_r6_hueco_con_lo_facturado_comparable[real0-facturado0-descuento0-esperado0]` | 21 failed, 119 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('297...cimal('0.00')) == (Decimal('0.0` |
| D07 | 408 | `comparable = (facturado or _CERO) + (retencion_descuento or _CERO)` → `comparable = (facturado or _CERO) - (retencion_descuento or _CERO)` | `test_f175_r6_hueco_con_lo_facturado_comparable[real0-facturado0-descuento0-esperado0]` | 9 failed, 131 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('313...cimal('0.00')) == (Decimal('0.0` |
| D08 | 408 | `comparable = (facturado or _CERO) + (retencion_descuento or _CERO)` → `comparable = (facturado or _CERO) + (retencion_descuento and _CERO)` | `test_f175_r6_hueco_con_lo_facturado_comparable[real0-facturado0-descuento0-esperado0]` | 22 failed, 118 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('156...cimal('0.00')) == (Decimal('0.0` |
| D09 | 409 | `diferencia = (real or _CERO) - comparable` → `diferencia = (real and _CERO) - comparable` | `test_f175_r6_hueco_con_lo_facturado_comparable[real0-facturado0-descuento0-esperado0]` | 22 failed, 118 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('0.0...('313618.59')) == (Decimal('0.0` |
| D10 | 409 | `diferencia = (real or _CERO) - comparable` → `diferencia = (real or _CERO) + comparable` | `test_f175_r6_hueco_con_lo_facturado_comparable[real0-facturado0-descuento0-esperado0]` | 18 failed, 122 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('627...cimal('0.00')) == (Decimal('0.0` |
| D11 | 410 | `return _redondear(max(_CERO, diferencia)), _redondear(max(_CERO, -diferencia))` → `return _redondear(min(_CERO, diferencia)), _redondear(max(_CERO, -diferencia))` | `test_f175_r6_hueco_con_lo_facturado_comparable[real1-facturado1-None-esperado1]` | 18 failed, 122 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('0.0...cimal('0.00')) == (Decimal('156` |
| D12 | 410 | `return _redondear(max(_CERO, diferencia)), _redondear(max(_CERO, -diferencia))` → `return _redondear(max(_CERO, diferencia)), _redondear(min(_CERO, -diferencia))` | `test_f175_r6_hueco_con_lo_facturado_comparable[real1-facturado1-None-esperado1]` | 18 failed, 122 passed, 1 skipped; `test_f175_dominio.py:73: AssertionError: assert (Decimal('156...('-15680.93')) == (Decimal('156` |

## SQL (`etl_sigrid/infrastructure/postgres/sql/tesoreria/07_devengo_pendiente.sql`)

«⏎» es un salto de línea del fragmento. Cada fragmento original aparece UNA sola vez en el fichero.

| Id | R | Línea | Original → mutado | Test que lo mata | Salida real | Postgres |
|---|---|---:|---|---|---|---|
| M01 | R11 | 671 | `ROUND(COALESCE(x.retencion_descuento_bruto, 0) / 100, 2)` → `ROUND(COALESCE(x.retencion_descuento_bruto, 0) / 10, 2)` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:343: assert "CASE WHEN x.concepto = 'VENTA' THEN ROUND(COALESCE(x.retencion_descuento_bruto,` | ERROR |
| M02 | R11 | 671 | `x.concepto = 'VENTA' THEN ROUND(COALESCE(x.retencion_descuento_bruto` → `x.concepto = 'COSTE' THEN ROUND(COALESCE(x.retencion_descuento_bruto` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:343: assert "CASE WHEN x.concepto = 'VENTA' THEN ROUND(COALESCE(x.retencion_descuento_bruto,` | CAMBIA |
| M03 | R11 | 671 | `retencion_descuento_bruto, 0) / 100, 2)` → `retencion_descuento_bruto, 0) / 100, 0)` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:343: assert "CASE WHEN x.concepto = 'VENTA' THEN ROUND(COALESCE(x.retencion_descuento_bruto,` | igual |
| M04 | R11 | 687 | `AND r.retencion_mecanismo = 'DESCUENTO') AS retencion_descuento_bruto` → `AND r.retencion_mecanismo = 'EFECTO') AS retencion_descuento_bruto` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:340: assert "SUM(r.pendiente * r.retencion_porcentaje) FILTER (WHERE r.fuente_retencion = 'CO` | CAMBIA |
| M05 | R11 | 687 | `FILTER (WHERE r.fuente_retencion = 'CONTRATO' AND r.retencion_mecanismo = 'DESCUENTO')` → `FILTER (WHERE r.retencion_mecanismo = 'DESCUENTO')` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:340: assert "SUM(r.pendiente * r.retencion_porcentaje) FILTER (WHERE r.fuente_retencion = 'CO` | igual |
| M06 | R11 | 687 | `SUM(r.pendiente * r.retencion_porcentaje) FILTER (WHERE r.fuente_retencion = 'CONTRATO' AND` → `SUM(r.plan_restante * r.retencion_porcentaje) FILTER (WHERE r.fuente_retencion = 'CONTRATO' AND` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:340: assert "SUM(r.pendiente * r.retencion_porcentaje) FILTER (WHERE r.fuente_retencion = 'CO` | CAMBIA |
| M07 | R11 | 690 | `d.fuente_retencion, d.retencion_mecanismo ⏎` → `d.fuente_retencion, NULL::TEXT AS retencion_mecanismo ⏎` | `test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo` | 1 failed, 154 passed; `test_f175_sql.py:345: assert 'd.retencion_mecanismo FROM _dev_reparto rp' in " DO $$ BEGIN IF to_regclass('mar` | CAMBIA |
| M08 | R12 | 757 | `importe_retencion_descuento < 0 OR` → `importe_retencion_descuento < -1000000 OR` | `test_f175_r12_la_guarda_de_la_obra_mes_tras_su_insert` | 1 failed, 154 passed; `test_f175_sql.py:443: ValueError: substring not found` | igual |
| M09 | R12 | 757 | `importe_retencion_descuento > importe_retencion_contrato)` → `importe_retencion_descuento > importe_retencion_contrato + 1000000)` | `test_f175_r12_la_guarda_de_la_obra_mes_tras_su_insert` | 1 failed, 154 passed; `test_f175_sql.py:450: assert "WHERE concepto = 'VENTA' AND (importe_retencion_descuento < 0 OR importe_retenci` | igual |
| M10 | R12 | 757 | `WHERE concepto = 'VENTA' AND (importe_retencion_descuento` → `WHERE concepto = 'COSTE' AND (importe_retencion_descuento` | `test_f175_r12_la_guarda_de_la_obra_mes_tras_su_insert` | 1 failed, 154 passed; `test_f175_sql.py:450: assert "WHERE concepto = 'VENTA' AND (importe_retencion_descuento < 0 OR importe_retenci` | igual |
| M11 | R12 | 760 | `IF FOUND THEN ⏎         RAISE EXCEPTION 'devengo_pendiente: la retencion DESCUENTO de la obra` → `IF FALSE THEN ⏎         RAISE EXCEPTION 'devengo_pendiente: la retencion DESCUENTO de la obra` | `test_f175_r12_la_guarda_de_la_obra_mes_tras_su_insert` | 1 failed, 154 passed; `test_f175_sql.py:454: AssertionError: assert 'LIMIT 1; IF FOUND THEN RAISE EXCEPTION' in 'DO $$ DECLARE fallo` | igual |
| M12 | R7 | 966 | `SUM(rc.cuo::NUMERIC(18, 2)) AS retencion_descuento_facturada` → `SUM(ABS(rc.cuo)::NUMERIC(18, 2)) AS retencion_descuento_facturada` | `test_f175_r7_el_descuento_facturado_con_el_mismo_universo_que_lo_facturado` | 1 failed, 154 passed; `test_f175_sql.py:374: assert 'SUM(rc.cuo::NUMERIC(18, 2)) AS retencion_descuento_facturada' in " SELECT ob.ide` | CAMBIA |
| M13 | R7 | 967 | `FROM raw.dvfrec rc JOIN raw.dvf fv ON fv.ide = rc.docide` → `FROM raw.dvfrec rc JOIN raw.dvf fv ON fv.ide = rc.ide` | `test_f175_r7_el_descuento_facturado_con_el_mismo_universo_que_lo_facturado` | 1 failed, 154 passed; `test_f175_sql.py:373: assert 'FROM raw.dvfrec rc JOIN raw.dvf fv ON fv.ide = rc.docide' in " SELECT ob.ide AS` | CAMBIA |
| M14 | R7 | 970 | `= 'DESCUENTO' ⏎     GROUP BY ob.ide` → `= 'EFECTO' ⏎     GROUP BY ob.ide` | `test_f175_r7_el_descuento_facturado_con_el_mismo_universo_que_lo_facturado` | 1 failed, 154 passed; `test_f175_sql.py:375: assert "AND tesoreria.fn_mecanismo_retencion(rc.reccla::INT) = 'DESCUENTO'" in " SELECT` | CAMBIA |
| M15 | R7 | 970 | `AND tesoreria.fn_mecanismo_retencion(rc.reccla::INT) = 'DESCUENTO'` → `AND rc.reccla IS NOT NULL` | `test_f175_r9_la_funcion_va_antes_que_las_tablas_que_la_usan` y otro | 2 failed, 153 passed; `test_f175_sql.py:222: assert 'tesoreria.fn_mecanismo_retencion(' in "-- etl_sigrid/infrastructure/postgres/sql` | CAMBIA |
| M16 | R7 | 978 | `ROUND(COALESCE(df.retencion_descuento_facturada, 0), 2)` → `ROUND(COALESCE(df.retencion_descuento_facturada, 0), 0)` | `test_f175_r7_la_obra_sin_descuento_facturado_no_se_pierde_y_va_al_centimo` | 1 failed, 154 passed; `test_f175_sql.py:415: AssertionError: assert 'ROUND(COALESCE(df.retencion_descuento_facturada, 0), 2) AS reten` | igual |
| M17 | R7 | 987 | `LEFT JOIN descuento_facturado df ON df.obra_id = v.obra_id` → `JOIN descuento_facturado df ON df.obra_id = v.obra_id` | `test_f175_r7_la_obra_sin_descuento_facturado_no_se_pierde_y_va_al_centimo` | 1 failed, 154 passed; `test_f175_sql.py:417: AssertionError: assert 'LEFT JOIN descuento_facturado df ON df.obra_id = v.obra_id' in '` | igual |
| M18 | R7 | 994 | `GREATEST(0, h.venta_real_origen - (h.facturado_origen + h.retencion_descuento_facturada))` → `GREATEST(0, h.venta_real_origen - (h.facturado_origen - h.retencion_descuento_facturada))` | `test_f175_r7_el_neto_es_hueco_facturacion_del_dominio` y otro | 2 failed, 153 passed; `test_f175_sql.py:382: AssertionError: assert 'GREATEST(0, h.venta_real_origen - (h.facturado_origen + h.retenc` | CAMBIA |
| M19 | R7 | 994 | `(h.facturado_origen + h.retencion_descuento_facturada)) AS venta_pendiente_facturar` → `(h.facturado_origen + 0)) AS venta_pendiente_facturar` | `test_f175_r7_el_neto_es_hueco_facturacion_del_dominio` y otro | 2 failed, 153 passed; `test_f175_sql.py:382: AssertionError: assert 'GREATEST(0, h.venta_real_origen - (h.facturado_origen + h.retenc` | CAMBIA |
| M20 | R7 | 995 | `GREATEST(0, (h.facturado_origen + h.retencion_descuento_facturada) - h.venta_real_origen)` → `GREATEST(0, h.facturado_origen - h.venta_real_origen)` | `test_f175_r7_el_neto_es_hueco_facturacion_del_dominio` y otro | 2 failed, 153 passed; `test_f175_sql.py:384: AssertionError: assert 'GREATEST(0, (h.facturado_origen + h.retencion_descuento_facturad` | igual |
| M21 | R7 | 994 | `GREATEST(0, h.venta_real_origen -` → `GREATEST(-1000000, h.venta_real_origen -` | `test_f175_r7_el_neto_es_hueco_facturacion_del_dominio` y otro | 2 failed, 153 passed; `test_f175_sql.py:382: AssertionError: assert 'GREATEST(0, h.venta_real_origen - (h.facturado_origen + h.retenc` | igual |
| M22 | R7 | 1113 | `hu.retencion_descuento_facturada                AS retencion_descuento_facturada` → `hu.facturado_origen AS retencion_descuento_facturada` | `test_f175_r7_el_corte_publica_lo_nuevo_solo_en_venta` | 1 failed, 154 passed; `test_f175_sql.py:431: assert 'hu.retencion_descuento_facturada AS retencion_descuento_facturada' in "SELECT v.` | CAMBIA |
| M23 | R8 | 952 | `AND retencion_mecanismo = 'DESCUENTO') AS retencion_descuento_ponderado` → `AND retencion_mecanismo = 'EFECTO') AS retencion_descuento_ponderado` | `test_f175_r8_iva_y_retencion_del_hueco_por_el_peso_en_la_venta_sin_coeficiente` | 1 failed, 154 passed; `test_f175_sql.py:406: assert "SUM(real_origen * retencion_porcentaje) FILTER (WHERE fuente_retencion = 'CONTRA` | CAMBIA |
| M24 | R8 | 952 | `SUM(real_origen * retencion_porcentaje) FILTER (WHERE fuente_retencion = 'CONTRATO' AND retencion_mecanismo` → `SUM(real_origen) FILTER (WHERE fuente_retencion = 'CONTRATO' AND retencion_mecanismo` | `test_f175_r8_iva_y_retencion_del_hueco_por_el_peso_en_la_venta_sin_coeficiente` | 1 failed, 154 passed; `test_f175_sql.py:406: assert "SUM(real_origen * retencion_porcentaje) FILTER (WHERE fuente_retencion = 'CONTRA` | CAMBIA |
| M25 | R8 | 940 | `c.fuente_retencion, c.retencion_mecanismo ⏎     FROM _dev_real` → `c.fuente_retencion, 'DESCUENTO'::TEXT AS retencion_mecanismo ⏎     FROM _dev_real` | `test_f175_r8_el_mecanismo_y_el_peso_descuento_llegan_al_hueco` | 1 failed, 154 passed; `test_f175_sql.py:424: AssertionError: assert 'c.fuente_retencion, c.retencion_mecanismo FROM _dev_real r' in '` | CAMBIA |
| M26 | R8 | 1006 | `h.retencion_descuento_ponderado / 100 / NULLIF(h.real_bruto, 0), 2), 0)` → `h.retencion_descuento_ponderado / 10 / NULLIF(h.real_bruto, 0), 2), 0)` | `test_f175_r8_iva_y_retencion_del_hueco_por_el_peso_en_la_venta_sin_coeficiente` | 1 failed, 154 passed; `test_f175_sql.py:408: AssertionError: assert 'COALESCE(ROUND(h.venta_pendiente_facturar * h.retencion_descuent` | ERROR |
| M27 | R8 | 1006 | `ROUND(h.venta_pendiente_facturar * h.retencion_descuento_ponderado` → `ROUND(h.venta_real_origen * h.retencion_descuento_ponderado` | `test_f175_r8_iva_y_retencion_del_hueco_por_el_peso_en_la_venta_sin_coeficiente` | 1 failed, 154 passed; `test_f175_sql.py:408: AssertionError: assert 'COALESCE(ROUND(h.venta_pendiente_facturar * h.retencion_descuent` | ERROR |
| M28 | R8 | 982 | `COALESCE(ro.retencion_descuento_ponderado, 0) AS retencion_descuento_ponderado` → `COALESCE(ro.retencion_ponderado, 0) AS retencion_descuento_ponderado` | `test_f175_r8_el_mecanismo_y_el_peso_descuento_llegan_al_hueco` | 1 failed, 154 passed; `test_f175_sql.py:425: AssertionError: assert 'COALESCE(ro.retencion_descuento_ponderado, 0) AS retencion_descu` | CAMBIA |
| M29 | R8 | 1114 | `hu.retencion_pendiente_facturar_descuento       AS retencion_pendiente_facturar_descuento` → `hu.retencion_pendiente_facturar_contrato AS retencion_pendiente_facturar_descuento` | `test_f175_r7_el_corte_publica_lo_nuevo_solo_en_venta` | 1 failed, 154 passed; `test_f175_sql.py:432: assert 'hu.retencion_pendiente_facturar_descuento AS retencion_pendiente_facturar_descue` | CAMBIA |
| M30 | R12 | 1019 | `WHERE retencion_pendiente_facturar_descuento < 0 OR` → `WHERE retencion_pendiente_facturar_descuento < -1000000 OR` | `test_f175_r12_la_guarda_del_hueco_antes_de_vaciar_el_corte` | 1 failed, 154 passed; `test_f175_sql.py:443: ValueError: substring not found` | igual |
| M31 | R12 | 1019 | `OR retencion_pendiente_facturar_descuento > retencion_pendiente_facturar_contrato ⏎` → `OR retencion_pendiente_facturar_descuento > retencion_pendiente_facturar_contrato + 1000000 ⏎` | `test_f175_r12_la_guarda_del_hueco_antes_de_vaciar_el_corte` | 1 failed, 154 passed; `test_f175_sql.py:464: assert 'FROM _dev_hueco WHERE retencion_pendiente_facturar_descuento < 0 OR retencion_pe` | igual |
| M32 | R12 | 1022 | `IF FOUND THEN ⏎         RAISE EXCEPTION 'devengo_pendiente: la retencion DESCUENTO del hueco` → `IF FALSE THEN ⏎         RAISE EXCEPTION 'devengo_pendiente: la retencion DESCUENTO del hueco` | `test_f175_r12_la_guarda_del_hueco_antes_de_vaciar_el_corte` | 1 failed, 154 passed; `test_f175_sql.py:468: assert ('LIMIT 1; IF FOUND THEN RAISE EXCEPTION' in "DO $$ DECLARE fallo RECORD; BEGIN S` | igual |
| M33 | R7 | 968 | `JOIN raw.obr ob ON ob.cenide = fv.cenide ⏎     WHERE ob.ide IN (SELECT obra_id FROM _dev_version WHERE concepto = 'VENTA') ⏎       AND` → `JOIN raw.obr ob ON ob.ide = fv.cenide ⏎     WHERE ob.ide IN (SELECT obra_id FROM _dev_version WHERE concepto = 'VENTA') ⏎       AND` | `test_f175_r7_el_descuento_facturado_con_el_mismo_universo_que_lo_facturado` | 1 failed, 154 passed; `test_f175_sql.py:371: assert ('JOIN raw.obr ob ON ob.cenide = fv.cenide' in " SELECT ob.ide AS obra_id, SUM(fv` | CAMBIA |
| M34 | R7 | 969 | `WHERE concepto = 'VENTA') ⏎       AND tesoreria.fn_mecanismo` → `WHERE concepto = 'COSTE') ⏎       AND tesoreria.fn_mecanismo` | `test_f175_r7_el_descuento_facturado_con_el_mismo_universo_que_lo_facturado` | 1 failed, 154 passed; `test_f175_sql.py:372: assert ("WHERE ob.ide IN (SELECT obra_id FROM _dev_version WHERE concepto = 'VENTA')" in` | igual |
| M35 | R7 | 1161 | `LEFT JOIN _dev_hueco hu ON hu.obra_id = v.obra_id AND v.concepto = 'VENTA'` → `LEFT JOIN _dev_hueco hu ON hu.obra_id = v.obra_id` | `test_f175_r7_el_corte_publica_lo_nuevo_solo_en_venta` y otro | 2 failed, 153 passed; `test_f175_sql.py:434: assert "LEFT JOIN _dev_hueco hu ON hu.obra_id = v.obra_id AND v.concepto = 'VENTA'" in "` | CAMBIA |

M08 y M30 mueren con `ValueError: substring not found`: el test localiza la guarda por la condición
que el mutante cambia, y al no encontrarla falla.
