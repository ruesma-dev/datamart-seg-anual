Revisión de evidencias desde 422ee1e · HEAD `ec6aa83` · delta: `4335670` (review), `5bd5073` (tests T12), `ec6aa83` (evidencias)

# F-169 · Review · los cobros AGR en sus facturas y la retención de cliente conciliada

**Veredicto: APPROVED.** Las evidencias de mutación se sostienen y C1 queda cerrado (abajo). Queda una cosa
para `human_review`, que no es del reviewer: la aceptación **escrita** del humano de los tres equivalentes
(`:114`, `:294` y S3 del SQL), como exige C4 bis en `critico`.
**Historial**: pasada 1 (`ca0e2c2`, sobre `aaf009b`), CHANGES_REQUESTED con cuatro cambios y nueve
desviaciones aceptadas. Pasada 2 (`4335670`, incremental desde `aaf009b`), APPROVED condicionado a C1, con
los cuatro cambios comprobados ejecutándolos: S2 y la guarda R31 mutadas a mano, y la batería en PG16 con
3020 passed y 0 failed. El detalle de las dos pasadas está en git (`git show 4335670:progress/review_F-169.md`).

**Rigor `critico`** (declarado): fase RED, cobertura ≥ 90 %, mutación bloqueante con RM1-RM7 y cero
supervivientes salvo justificación aceptada por el humano; e2e informativa. Sin `harness/rigor.local.json`.

## Evidencias de mutación (esta pasada)

- **Delta**: `5bd5073` solo añade tests a `tests/test_f169_dominio.py` (+44); `4335670` y `ec6aa83` solo
  tocan `progress/` y `tasks.md`. No hay código de producción, así que la pasada 2 no se invalida.
- **Copia fiel (punto 1) `[x]`**: las tablas de `progress/mutacion_F-169.md` (alcance, totales de la
  incremental y de la completa, y «No muertos») coinciden fila a fila con los dos informes originales de la
  herramienta: SHA, línea base, workers 1, modo incremental, mapa y selección. El JSON de estado lo confirma:
  63 evaluados, 61 `muerto` y 2 `superviviente` (`:114` y `:294`); `:155`, `:264`, `:267` y `:282` salen
  `muerto`. La línea «Generado por» del original no lleva `--incremental` ni `--timeout`. Es cosa de la
  herramienta y la fila «Modo» lo dice.
- **Recálculo independiente `[x]`**: `parsear_diff` + `filtrar_produccion` (`4228a50..5bd5073`) +
  `generar_mutantes` dan los mismos 5 ficheros, con 4 / 35 / 2 / 335 / 2 líneas, **141 mutantes** (todos en
  `ventas_conciliacion.py`) y **63 por línea**. Coincide. Hay 63 candidatos y el tope de `critico` es 100,
  así que no hay muestreo.
- **RM1 `[x]`**: la incremental mide `5bd5073233aa…`, y de ahí a HEAD solo cambian ficheros fuera del
  alcance. Reutiliza de `4335670`, que es padre directo de `5bd5073` (antepasado). La muestra de control
  salió muerta (6 de 6: 10 muertos de 12 evaluados = 4 de T12 + 6 de control).
- **RM2 `[x]`**: incremental: 12 × 780,2 = 9.362 s (declara 9.362,6). La media juzgada con la suite entera
  es 1.060,0 s y la línea base 1.231,2 s: es la misma magnitud. Completa: 63 × 317,9 = 20.028 s (declara
  20.025,8), con una media en suite entera de 1.128,9 s y una base de 1.949,5 s. Con la selección activa, la
  media por evaluado baja legítimamente. Ninguna anomalía. Campaña **no reejecutada**: 2 h 36 min la incremental y 5 h 34 min la completa según el
  informe (pasa de 60 s).
- **RM3 `[x]`**: ningún equivalente sale muerto. Los dos `strict=` sobreviven, y S3 (SQL, pasada 1) es
  manual y sobrevivió.
- **Equivalentes (punto 2) `[x]`**, leído el código de `5bd5073`:
  - `:114` (`_hojas`): si algún padre no es AGR, con más de un padre lanza `ErrorCadena` y con uno da
    `pesos = [1]`. Si todos son AGR, las dos ramas dan `len(padres)` pesos. `padres` no está vacío ahí
    (`continue` antes). Las longitudes siempre coinciden.
  - `:294` (`_cobros`): `prorrateo` hace un `append` por peso, y los pesos salen de `liquidados` en la misma
    expresión. Las longitudes siempre coinciden.
  - Ningún test puede matarlos: `strict` solo actúa con longitudes distintas, y no hay entrada que las
    produzca. El `strict=True` se queda como contrato.
- **RM5 `[x]`**, con matiz. El informe trae la demostración razonada, no ejecutable. Hice la ejecutable para
  la muestra elegida, `:114`: un diferencial original/mutante de `_hojas` sobre **50.000 grafos aleatorios**
  (padres de 1 a 4, tips AGR y no AGR, importes 0 y negativos, ciclos), con **0 diferencias**: 28.002
  terminan bien y 21.998 en `ErrorCadena` idéntico. Para `:294`, `len(prorrateo(t, p)) == len(p)` se
  cumple en 20.000 casos, incluido `p` vacío. Ver la observación O5.
- **Ficheros sin mutantes (punto 3) `[x]`**. Prueba de control con `generar_mutantes` sobre el fichero
  **entero**, sin exclusión de alcance: `build_retenciones_step.py` 18, `build_ventas_step.py` 18,
  `domain/ventas.py` 60 y `main.py` 1.348. El generador funciona, y el 0 viene de que las líneas cambiadas
  no tienen nada mutable. Lo leí en el diff: docstrings de módulo y de función, comentarios `#`/`#:`, el
  texto de ayuda de `build-retenciones` y tres `_SubStep(...)` de solo literales en `SUB_PASOS`, cuyo orden
  fijan `test_f040_r26`, `test_f169_r3_r14` y `r31_la_guarda_va_en_el_primer_sub_paso`. Las cuatro
  declaraciones son válidas, ninguna está en `PENDIENTE`.
- **Muertes de T12 (punto 4) `[x]`**: las reproduje en una copia `git archive 5bd5073` en el scratchpad (el
  árbol no se tocó), con el mutante de la propia herramienta (`generar_mutantes` + `aplicar_mutante`, el
  mismo operador y el mismo texto) y `pytest tests/test_f169_dominio.py`:
  - `:155` `x[0][0] or 0` → `and 0`: **1 failed, 54 passed**, solo cae
    `r4_r22_el_orden_es_por_factura_y_el_centimo_va_a_la_primera`;
  - `:264` `a.factura_id is not None` → `a.factura_id`: **1 failed**, solo `r16_una_factura_0_es_una_factura`;
  - `:282` `a.asiento_id is not None` → `a.asiento_id`: **1 failed**, solo `r17_un_asiento_0_es_un_asiento`;
  - `:114` y `:294` mutados: 55 passed (sobreviven, como dice la campaña); sin mutar, 55 passed.
- **RM6 `[x]`**: no se quitó ninguna guarda. Al revés, los tests fijan el contrato `None` = ausente y
  cualquier entero, 0 incluido, = presente, igual que el SQL (`IS NOT NULL` en `06d` y `08`). El origen del
  dato (`NULLIF(asiide, 0)`, desviación 5 de la pasada 1) es coherente con eso.
- **RM7 `[x]`**: sin cambios desde la pasada 2. Las guardas van antes de todo `DROP` y las sandboxes prueban
  que lo anterior sobrevive.
- **impl y tasks (punto 5) `[x]`**: la fila «Mutantes generados / supervivientes» de `impl_F-169.md` dice
  141, 63, 57/63 y 6, 10/12 y 2 equivalentes, como la campaña. El «dominio 55» cuadra con mis 55 passed. T12
  `[x]` en `tasks.md` está bien: cero supervivientes sin justificación escrita, a falta de la aceptación
  del humano. T13-T15 siguen `[ ]` (MANUAL y la puerta).

## Checkpoints

- **C1** `[x]`, con datos del líder. `bash harness/init.sh` en el checkout con `.env`, sobre `422ee1e`, el
  2026-12-12: exit 0, **14.851 passed, 2.759 skipped, 0 failed** (2 h 09 min). PUERTA COBERTURA 100 %
  (177/177, umbral 90 %), TAMAÑO dentro y CARRIL N/A. Después de `422ee1e` solo cambian tests y `progress/`:
  la base de la incremental corrió la **suite entera en verde sobre `5bd5073`** (1.231,2 s), y yo saqué 55
  passed en `test_f169_dominio.py` sobre `5bd5073` (idéntico en HEAD). No pasé `init.sh` aquí porque el
  worktree no tiene `.env` (la puerta completa es del líder, fuera del worktree).
- **C2** `[x]`: una sola feature activa (F-169, `in_review`), en su rama `feature/F-169-cobros-agr-retencion-cliente`.
- **C3** `[x]`: el oráculo es puro y el SQL está en su capa. La ruta va en la primera línea. Ni `print`, ni
  TODO, ni secretos. Los tests nuevos de `5bd5073` siguen la convención.
- **C3 bis** N/A: no entra ningún documento de fuera. **C3 ter** `[x]`: las decisiones del humano llevan
  fecha. **C3 quater** `[x]`: `azure-apps` `f866d7b` es un commit aparte, sin push.
- **C4** `[x]`: cada requisito tiene su test (tabla). T13 y T14 son MANUAL, con el comando y los esperados.
- **C4 bis** `[x]`: RED y Evidencias `[x]` (pasada 1), cobertura 100 % (C1), mutación con RM1-RM7 `[x]`
  (arriba). Capa e2e N/A: ningún requisito `(capa: e2e)` y no hay interfaz. **C4 ter** N/A: no existe
  `harness/rutas_sensibles.json`.
- **C5** `[x]`: T0-T12 tienen sus commits (`F-169 Tn` / `R1-Cn`). T13 y T14 son MANUAL y T15 es la puerta.
  El árbol está limpio.

## Cobertura requisito → test (`test_f169_*` salvo que se diga)

| Req. | Tests |
|---|---|
| R1, R2 | ingesta `r1_*` (×3), `r2_el_comentario...`; censo 101 en los nueve tests que contaban 100 |
| R3, R7 | sandbox `r3_r7_cobro_agrupado_factura`; sql `r3_*`, `r7_solo_raices_sin_documento_propio` |
| R4-R6 | dominio `r4_*` (×8, + `r4_r22_el_orden_es_por_factura...` de T12), `r5`, `r6_*` (×3); sandbox `r4_r6_r23`, `r5_...` |
| R8 | dominio `r8_*` (×3); sandbox `r8_guarda_con_el_efecto_y_la_cifra`, `r8_veinte_saltos_valen` |
| R9, R10 | sandbox `r9_*` (×2), `r10`; sql `r9_*` (×2), `r10_el_seguimiento_usa_los_totales...` |
| R11-R13 | sandbox `r11_*` (×2), `r12`; sql `r11_*` (×4), `r12`, `r13_r32_ni_concepto_ni_usuario` |
| R14, R15 | dominio `r14`, `r15`; sandbox `r15_*` (×2); sql `r14_*` (×2), `r15_guarda...` |
| R16-R21 | dominio `r16`, `r16_una_factura_0...`, `r17_*` (×5, + `r17_un_asiento_0...`), `r19`, `r21_*` (×2), `r16_r21_...`; sandbox `r16_r22`, `r16_r21` |
| R22 | sandbox `r16_r22_cuenta_9001`, `r22_el_centimo_va_a_la_fila_del_oraculo`; sql `r22`; dominio `r4_r22_...` |
| R23 | dominio `r23_capa...`; sandbox `r23_*` (×3: caso a mano, 40 semillas, todas las categorías) |
| R24-R28 | sandbox `r24`-`r27`; sql `r24`-`r26`, `r27_*` (×2), `r28_sin_diff...`; `test_f104_*` y `test_f040_*` ajustados |
| R29, R30, R32 | diccionario `r29_*` (×7), `r30_*` (×3), `r32`; sql `r32`; ingesta `r1_r32` |
| R31 | sandbox `r31_sin_un_objeto...` (×2), `r31_el_paso_falla_en_su_primer_sub_paso...` (×2), `r31_sin_la_guarda_de_entrada...`; sql `r31_*` (×3) |
| R33, R34 | MANUAL: T13 y T14 en `current.md` |

## Para `human_review`

- **Aceptación escrita de tres equivalentes**, en `critico`: `ventas_conciliacion.py:114` y `:294`
  (`strict=True` → `False`) y S3 (`04b_cobro_agrupado.sql:74`, `tip <> 0` → `tip > 1`, pasada 1, O1). Hay
  que anotarla en `progress/` antes de `done`.

## Observaciones (no bloquean)

- **O2 · Sigue en pie**: la «división con dos padres» no se midió. Si existe en Sigrid, la R8 de `04b` tumba
  el paso con 01-04 ya reconstruidos y `05` caída. Antes del despliegue conviene lanzar la consulta de la
  guarda, en solo lectura, contra `raw.cypcyp` de Azure.
- **O3**: `v_factura_cobro` redondea lo agrupado por factura (céntimos, inocuo). **O4**: `current.md`
  arrastra 6.409 líneas de otras sesiones.
- **O5 · RM5**: el informe da los dos equivalentes por razonamiento, y la demostración ejecutable la hice
  yo (diferencial). Para otra vez, el implementer debería adjuntarla.
- **Automejora (propuesta, no aplicada)**:
  - (a) Para `reviewer.md` y C4: con SQL y oráculo en Python, hacer en la copia al menos una mutación de
    orden o desempate (`ORDER BY`, `NULLS FIRST/LAST`, `MIN`/`MAX`). Así se cazó S2.
  - (b) Para C4 bis/RM5: aceptar como «demostración ejecutable» de un equivalente un **diferencial
    original/mutante** sobre entradas aleatorias de la función mutada, y pedir que el implementer adjunte el
    script. Es barato (segundos) y vale para los `strict=` de `zip`, que aparecerán en cada oráculo.
