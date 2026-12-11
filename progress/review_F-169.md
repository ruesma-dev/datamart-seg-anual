Revisión completa (pasada 1) · diff `main...HEAD` desde `4228a50` · HEAD `aaf009b`

# F-169 · Review principal · los cobros AGR en sus facturas y la retención de cliente conciliada

**Veredicto: CHANGES_REQUESTED.** Código, SQL y tests bien hechos, comprobados ejecutándolos. Fallan cuatro
cosas baratas: dos textos falsos (una ficha publicada y un esperado de T13), R31 incoherente entre
requirements y design, y un hueco de test en el reparto al céntimo que destapó una mutación mía.
**C1 pendiente** de la puerta del líder sobre el commit que cierre los cambios (el worktree no tiene `.env`).

**Rigor `critico`** (declarado): fase RED, cobertura ≥ 90 %, mutación bloqueante con RM1-RM7 y cero
supervivientes salvo justificación aceptada; e2e informativa. Sin `harness/rigor.local.json`.

## Lo que he comprobado (con resultado real)

- **Leído**: spec (R1-R34, D1-D10), tasks, `impl_F-169.md` y el diff entero (14 commits). **Cobertura
  recalculada** (`harness.cobertura --base main`): **100,0 %, 177/177**. Sandbox (PG16 desechable): **67 passed**.
- **Mutaciones a mano (RM4)**, en una copia `git archive` del scratchpad, nunca en el árbol. **Oráculo: 5 de
  5 muertas** (2, 1, 1, 1 y 3 fallos): `contable < 0`→`<= 0`, `> MAX_SALTOS`→`>=`, `or`→`and` en el
  anulado, `abs(resto) >=`→`>`, hoja `min`→`max`. **SQL: 6 de 8 muertas**, cada una en su aserción: S1
  anulado sin derivado, S4 originales con padre, S5 signo de las finales, S6 BAJA en lo agrupado de `05`, S7
  motivo sin documento, S8 guarda R15 floja. Las dos que viven: cambio 4 y O1.
- **Punto 4 `[x]`**: sin diff en `sql/tesoreria/`; en `sql/retenciones/` solo `08_saldo_cliente.sql`;
  `v_contraste_certificado_obra` solo en `DROP ... IF EXISTS` y en aserciones de «no está».
- **Punto 5 `[x]`**: el cargador del diccionario da **v89, 353 fichas, 3116 columnas, 177 de consumo, 25
  reglas, 0 pendientes** (`main`: v88). Cuadra con `current.md` y con la enmienda (353) de F-006.
- **Punto 2 `[x]`**: `azure-apps` `f866d7b`, sin push: `datamart_seg_anual.md` y `datamart_modelo.yaml`, que
  solo cambia «100 tablas» → «101 tablas»; se declara `dueno: datamart-seg-anual` y GENERADO desde aquí
  (`test_f173` exige que no diverja): documento propio. Ni secretos ni datos personales.
- **Punto 3 `[x]`**: toda la conducta tiene sandbox que ejecuta el SQL; el oráculo lo guardan valores a mano
  (mis 5 mutaciones mueren) y las 40 semillas comparan SQL = oráculo por partida, con todas las categorías.

## Las nueve desviaciones del implementer

1. **Claves de `cobro_agrupado_factura`: aceptada.** Agregar por (efecto, factura | motivo) con la hoja menor
   deja válidas la PK (`efecto_id`, `hoja_id`) y la única (`efecto_id`, `factura_id`); las guardas R8 hacen
   disjuntas las hojas de un efecto. Lo prueban `test_f169_r4_una_factura_por_dos_hojas...` y sandbox `r3_r7`.
2. **R31 en cabeza de `04b` y `06d`: aceptada como implementación; la spec queda incoherente.** Design §2
   (aprobado) las pone ahí, cada fichero es una transacción y la sandbox `r31` prueba que el `04b` y el `06d`
   anteriores sobreviven. Pero R31 dice «falla **antes de tirar nada**», y al correr `04b` los sub-pasos 01-04
   ya reconstruyeron y su `DROP ... CASCADE` se llevó las vistas de `05`: una noche sin `raw.cypcyp` deja
   `ventas` sin `v_factura_cobro` ni `v_seguimiento_certificacion` hasta la siguiente buena. Cambio 3.
3. **`emitido`/`num_efectos` con lo agrupado: aceptada**: sin eso, lo cobrado solo por AGR saldría
   FACTURADA_SIN_EFECTO, lo que D3 corrige; el CASE no cambia (`test_f169_r10`).
4. **R11 solo en cuentas de retención de cliente: aceptada**: es la población de la tabla (fuera hay asientos
   legítimos con varias facturas). 5. **`NULLIF(asiide, 0)`: aceptada**, patrón del repositorio.
6. **Cast a `NUMERIC(18, 2)` sin `ROUND(`: aceptada**: mitad hacia fuera, como `ROUND_HALF_UP`; `test_f040`
   veta `ROUND(` en `sql/ventas/`.
7. **`diferencia_sin_explicar` 0 y no NULL: aceptada**: con D6 es el RESIDUO. Los esperados nuevos de F-104
   (9001: 310 → −65; 9005: NULL → −40) salen de su `raw.rac` vacía (todo apunte es ASIENTO_SIN_DOCUMENTO).
8. **`test_f147` 39.360 → 39.547: aceptada**: +187 de enrutado de tres fichas recomendadas, motivo en la
   historia del tope (patrón de F-104, F-127 y F-160). 9. **`R-VENTAS-TRES-CIFRAS` acortada: aceptada.**

## Checkpoints

- **C1** `[ ]` **pendiente de la puerta del líder** (`ARNES_SIN_CACHE=1 bash harness/init.sh` en el checkout
  con `.env`) sobre el commit que cierre los cambios. No apruebo sin verla. Los ficheros base existen.
- **C2** `[x]` una sola activa (F-169 `in_review`), rama `feature/F-169-cobros-agr-retencion-cliente`,
  `current.md` abre con F-169 (el histórico acumulado debajo es anterior: O4).
- **C3** `[x]` oráculo puro (`r23_capa_domain_sin_dependencias`); SQL en su capa y en `SUB_PASOS`; ruta en la
  primera línea; ni `print`, ni TODO, ni secretos; solo enlaces de cobro (`con.tip` 24), `tip` 0 agrupa.
- **C3 bis** N/A: no entra ningún documento de fuera. **C3 ter** `[x]` D1-D10 atribuidas al humano con fecha
  (2026-12-10); el aviso de R34 consta como pendiente MANUAL (T14).
- **C3 quater** `[x]` `f866d7b`, commit aparte, SHA en `impl_F-169.md`, sin push; los dos ficheros son del
  propio proyecto y coinciden con la frontera nueva (`raw.cypcyp`, objetos de `ventas` y `retenciones`).
- **C4** `[ ]` por el cambio 4 (R22 al céntimo). El resto `[x]`: cada requisito con test (tabla); los de
  dominio sin red ni BBDD y las sandboxes en `skip` sin DSN; T13 y T14 MANUAL en `current.md` con su SQL
  (T13 con un esperado mal: cambio 2); F-169 no añade ningún `Fake`/`Stub` (barrido con grep) y la
  comprobación automática de dobles corre en la puerta.
- **C4 bis**: **RED** `[x]` salida real en el informe (imports, ficheros y relaciones inexistentes, antes del
  código). **Cobertura** `[x]` 177/177 recalculada; la confirma la puerta en C1. **Mutación, RM1-RM3, RM5,
  RM6**: pendiente, pasada de evidencias (T12). **RM7**: el orden no es central, pero las guardas R31, R8 y
  R11 van antes de su `DROP` (sql `r8_r31_*`, sandboxes `r8`/`r31`: lo anterior sobrevive). **Evidencias**
  `[x]` con la mutación pendiente. **Capa e2e** N/A: ningún requisito `(capa: e2e)` y sin interfaz.
- **C4 ter** N/A: no existe `harness/rutas_sensibles.json`. **C5** `[x]` T0-T11 con un commit `F-169 Tn:`
  cada una; T12 campaña, T13-T14 MANUAL, T15 puerta; árbol limpio y `features.json` en `in_review`.

## Cobertura requisito → test (`test_f169_*` salvo que se diga)

| Req. | Tests |
|---|---|
| R1, R2 | ingesta `r1_*` (×3), `r2_el_comentario...`; censo 101 en los nueve tests que contaban 100 |
| R3, R7 | sandbox `r3_r7_cobro_agrupado_factura`; sql `r3_*`, `r7_solo_raices_sin_documento_propio` |
| R4-R6 | dominio `r4_*` (×8), `r5`, `r6_*` (×3); sandbox `r4_r6_r23`, `r5_las_fracciones_suman_uno` |
| R8 | dominio `r8_*` (×3); sandbox `r8_guarda_con_el_efecto_y_la_cifra`, `r8_veinte_saltos_valen` |
| R9, R10 | sandbox `r9_*` (×2), `r10`; sql `r9_*` (×2), `r10_el_seguimiento_usa_los_totales...` |
| R11-R13 | sandbox `r11_*` (×2), `r12`; sql `r11_*` (×4), `r12`, `r13_r32_ni_concepto_ni_usuario` |
| R14, R15 | dominio `r14`, `r15`; sandbox `r15_*` (×2); sql `r14_*` (×2), `r15_guarda...` |
| R16-R21 | dominio `r16`, `r17_*` (×5), `r19`, `r21_*` (×2), `r16_r21_la_cuenta_partida_a_partida` (R18, R20); sandbox `r16_r22`, `r16_r21` |
| R22 | sandbox `r16_r22_cuenta_9001` (obras 500, 501, NULL); sql `r22` — **hueco al céntimo: cambio 4** |
| R23 | dominio `r23_capa...`; sandbox `r23_*` (×3: caso a mano, 40 semillas, todas las categorías) |
| R24-R27 | sandbox `r24`-`r27`; sql `r24`-`r26`, `r27_*` (×2); `test_f104_*` y `test_f040_*` ajustados |
| R28 | sql `r28_sin_diff_en_tesoreria_ni_en_retenciones_salvo_08` (y mi `git diff --stat`) |
| R29-R32 | diccionario `r29_*` (×7), `r30_*` (×3), `r32`; sandbox `r31_*`; sql `r31_*`, `r8_r31_*`, `r32`; ingesta `r1_r32` |
| R33, R34 | MANUAL: T13 y T14 en `current.md` |

## Cambios requeridos

1. **`config/diccionario/ventas.yaml:1283-1284`** (`cobro_agrupado_factura.fraccion`): «las de un efecto suman
   1 salvo en las divisiones parciales» **es falso**. Suman 1 siempre, también las filas sin factura y el DIV
   de una división parcial, que hereda fracción 1: lo asevera la sandbox (`r5`, efecto 24 de la división
   parcial 7001). Lo que falta en una división parcial es la parte del original que no pasó a ningún DIV, y
   eso acaba en el RESIDUO. Es texto que lee el MCP: p. ej. «suman 1 siempre; en una división parcial, lo
   que no pasó a ningún DIV no está aquí». Y la aserción en `test_f169_diccionario.py`.
2. **`progress/current.md:45-49`** (T13, paso 4) **y `tasks.md` T13 (4)**: el esperado de
   `mcp_sigrid_dm_restringido` sobre `retenciones.apuntes_contables_cliente` es **`t`**, no `f`. El perfil
   restringido lee todo `retenciones` (`config/settings.py:238`, exclusiones vacías en `:241`; `grants.py`
   le da `SELECT ON ALL TABLES IN SCHEMA`). Escribir los cuatro esperados en orden: **t, t, f, t**. Con «t y
   f», el humano leería una fuga que no existe o «arreglaría» un permiso correcto.
3. **R31 coherente con lo implementado (decisión del humano; la lleva el líder).** O bien **(a)** enmendar R31
   en `requirements.md`, con el OK anotado en `progress/`: «falla antes de tirar **sus** objetos (`04b` y
   `06d`); 01-04 ya han reconstruido y sus `CASCADE` se llevan las vistas de `05` hasta la noche siguiente»;
   o bien **(b)** mover la guarda delante de `01` (un SQL propio al principio de `SUB_PASOS`, con su test).
   Hoy design §2 y R31 se contradicen, y en `critico` la spec es el contrato.
4. **R22 al céntimo.** Mi mutación S2 (`06d_conciliacion_retencion.sql:232`, `NULLS LAST` → `NULLS FIRST`)
   pasa **67/67**: las 40 semillas comparan las partidas EFECTO sumadas por efecto y el caso a mano no
   redondea, así que nada fija qué fila se lleva el céntimo, que se mueve de factura y de obra en
   `v_retencion_obra`. Añadir a la sandbox un AGR LIQUIDADO repartido a tercios (dos facturas y una fila
   sin factura) con un importe no divisible, y aseverar el `aporta` de cada fila con el orden de
   `reparto_agrupado` del oráculo (factura ascendente, sin factura al final: `ventas_conciliacion.py:154-155`).

## Batería dirigida (PG16 desechable, `*_SANDBOX_DSN`, sin `.env`)

20 familias de test que toca la feature y todas las sandboxes: **9176 passed, 385 skipped, 24 failed** (28 min).
Los 24 (`test_f006_comandos`, `test_f006_reglas::r9`, `test_f066`) son la CLI sin `.env` (`SigridApiSettings`
sin `base_url`) y **fallan igual en una copia de `main`** sin `.env`: no son de F-169. Lo confirma C1.

## Observaciones (no bloquean)

- **O1 · equivalente para T12 (RM3/RM5)**: S3 (`04b_cobro_agrupado.sql:74`, `tip <> 0` → `tip > 1`) vive y
  es equivalente: la guarda R8 (línea 123) deja a cada división un solo padre, y entonces `tot/sum` = 1 (con
  `tot` 0, `1/count` = 1). La rama `bool_or` es redundante tras la guarda.
- **O2 · «división con dos padres» no se midió en la spec** (solo ciclos, profundidad y originales en dos
  AGR). Si existe en Sigrid, `04b` tumba `build_ventas` la primera noche con `05` ya caída (desviación 2):
  antes del despliegue, lanzar la consulta de la guarda, en solo lectura, sobre `raw.cypcyp` de Azure.
- **O3**: `v_factura_cobro` redondea lo agrupado por factura; la suma por efecto puede diferir en céntimos.
  Inocuo. **O4 · C2**: `current.md` arrastra 6.409 líneas de sesiones anteriores; no es de F-169.

**Automejora (propuesta, no aplicada)** para `reviewer.md`/C4: con SQL y oráculo en Python, al menos una
mutación de **orden o desempate** (`ORDER BY`, `NULLS FIRST/LAST`, `MIN`/`MAX`) en la copia: las
comparaciones SQL = oráculo suelen agregar por la columna que desempata y no lo ven (hoy, S2).
