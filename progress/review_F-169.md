Revisión incremental desde aaf009b (pasada 2) · HEAD `422ee1e` · delta: `f19a67e`, `b4fc03a`, `c34137e`, `35f78bf`, `422ee1e`

# F-169 · Review · los cobros AGR en sus facturas y la retención de cliente conciliada

**Veredicto: APPROVED, condicionado a C1**: la puerta del líder (`ARNES_SIN_CACHE=1 bash harness/init.sh`,
con `.env`) en verde sobre `422ee1e`; si sale roja, no vale. Los cuatro cambios, comprobados ejecutándolos.
**Pasada 1** (`ca0e2c2`, sobre `aaf009b`): CHANGES_REQUESTED por cuatro cambios; nueve desviaciones aceptadas.

**Rigor `critico`** (declarado): fase RED, cobertura ≥ 90 %, mutación bloqueante con RM1-RM7 y cero
supervivientes salvo justificación aceptada; e2e informativa. Sin `harness/rigor.local.json`.

## Pasada 2 · los cuatro cambios

- **Cambio 1 `[x]`** (`f19a67e`). La ficha de `fraccion` dice ahora «suman 1 siempre, contando la fila sin
  factura», y que lo que una división parcial no pasó a ningún DIV no está (acaba en el RESIDUO). Es lo que
  asevera la sandbox `r5`. Aserción nueva: `test_f169_r5_la_fraccion_suma_uno_siempre`.
- **Cambio 2 `[x]`** (`b4fc03a`). T13 (4), en `current.md` y en `tasks.md`, da los cuatro esperados en
  orden, **t, t, f, t**, cada uno comentado en su línea del SQL.
- **Cambio 4 `[x]`** (`c34137e`). `AGR_A_TERCIOS`: AGR 73 LIQUIDADO de 100 sobre 1001, 1002 y un original
  sin documento, a tercios. Asevera 33,33 / **33,34** / 33,33 por fila y lo cruza con `reparto_agrupado` y
  `prorrateo` del oráculo, en su orden.
  - **S2 reproducida por mí** en una copia `git archive` de `422ee1e` (`06d:232`, `NULLS LAST` → `NULLS
    FIRST`): **1 failed, 70 passed**. Cae solo `test_f169_sandbox_r22_el_centimo_va_a_la_fila_del_oraculo`.
    El implementer dijo 1 failed y 67 passed porque midió antes de los tres tests de C3.
- **Cambio 3 `[x]`** (`35f78bf`, opción (b) del humano, 2026-12-11).
  - **Qué hace**: `00_guarda_entrada.sql` es el primer sub-paso (`guarda_entrada`, sin `target_table`, así
    que no cuenta filas). Es un único `DO` con `to_regclass` y `RAISE` que nombra lo que falta.
  - **No construye nada** (ni DROP, CREATE, TRUNCATE, INSERT ni ALTER): leído y aseverado por
    `test_f169_r31_la_guarda_va_en_el_primer_sub_paso`. Con un esquema inexistente, `to_regclass` da NULL
    sin error en PG16 (comprobado); con los dos objetos, `concat_ws` da `''` y no salta.
  - **Las vistas de 05 sobreviven**: la sandbox nueva aparta el objeto con RENAME y corre el paso entero en
    autocommit, sub-paso a sub-paso. Cae en `guarda_entrada` (`ejecutados == ["guarda_entrada"]`), y
    `v_factura_cobro` y `v_seguimiento_certificacion` siguen existiendo y con filas, para los dos objetos.
    El contraste prueba que sin la guarda de entrada, 01-04 sí las tiran.
  - **Mi mutante de la guarda** (`<> ''` → `IS NULL`, nunca salta) cae en los dos casos del test nuevo.
    **R31 se cumple tal como está escrita**; design §2, `ARCHITECTURE.md` y el docstring lo anotan con fecha.
- **Listas de ficheros `[x]`**.
  - `test_f040_pipeline`, `test_f040_sandbox` y `test_f160_sandbox` ponen la guarda en cabeza.
  - `test_f040_sql` separa `FICHEROS_SIN_GUARDA` para los cortes por posición (`GENERALES` = `[1:7]`,
    `[1:]` y `[1:8]` siguen siendo los mismos ficheros que en la pasada 1). `FICHEROS` completo sigue
    cubriendo la cabecera con ruta y lectura, y `sorted(glob)` pone `00_guarda_entrada` antes de `00_setup`.
  - `test_f104_ventas_retencion` y `test_f160_pipeline` miran `SUB_PASOS` por nombre y siguen valiendo.
- **Batería sobre `422ee1e`** (PG16 desechable, sin `.env`): `test_f169_*`, `test_f040_*`, `test_f104_*` y
  `test_f160_*` con sus cuatro sandboxes: **3020 passed, 9 skipped, 0 failed** (6 min; los 9 skips son de
  frontera de otras ramas y del taller).
- **Lo ya aprobado no se invalida**: el delta no toca firmas públicas, ni el oráculo, ni `04b`, `05` o `06d`,
  ni `sql/retenciones`. Solo añade un sub-paso, que mueve los índices de `SUB_PASOS` (cubierto arriba).

## Pasada 1 · lo que sigue valiendo (detalle en `ca0e2c2`)

- **Comprobado entonces**:
  - cobertura recalculada (`harness.cobertura --base main`): **177/177**;
  - sandbox: 67 passed;
  - batería dirigida: 9176 passed, y los 24 fallos (CLI sin `.env`) fallan igual en `main`;
  - diccionario v89: 353 fichas, 3116 columnas, 177 de consumo;
  - sin diff en `sql/tesoreria/`, y en `sql/retenciones/` solo `08`;
  - `v_contraste_certificado_obra` no vuelve;
  - `azure-apps` `f866d7b`: dos documentos propios, sin push, sin secretos ni datos personales.
- **Mutaciones a mano (RM4)**: en el oráculo, 5 de 5 muertas. En el SQL, 6 de 8; S2 ya muere (cambio 4) y
  S3 es equivalente (O1).
- **Las nueve desviaciones, aceptadas**:
  - (1) las claves de `cobro_agrupado_factura`, válidas por las guardas R8;
  - (2) R31 en `04b` y `06d`, hoy además en `00_guarda_entrada`;
  - (3) `emitido` y `num_efectos` con lo agrupado (D3);
  - (4) R11 solo en las cuentas de retención de cliente;
  - (5) `NULLIF(asiide, 0)`;
  - (6) el cast a `NUMERIC(18, 2)`, que redondea igual que `ROUND_HALF_UP`;
  - (7) `diferencia_sin_explicar` 0 y no NULL, porque con D6 es el residuo; los esperados de F-104 salen
    de su `raw.rac` vacía;
  - (8) el tope de `test_f147`, de 39.360 a 39.547, con su motivo;
  - (9) `R-VENTAS-TRES-CIFRAS` acortada.

## Checkpoints

- **C1** `[ ]` hasta que el líder confirme la puerta sobre `422ee1e`; con ella en verde, `[x]`.
- **C2** `[x]`:
  - una sola feature activa, F-169 `in_review`;
  - la rama es `feature/F-169-cobros-agr-retencion-cliente`;
  - `current.md` abre con F-169.
- **C3** `[x]`:
  - el oráculo es puro, y el SQL está en su capa y en `SUB_PASOS`;
  - la ruta va en la primera línea (también en `00_guarda_entrada.sql`, con `F-040` y `Lee de`, como pide
    `test_f040`);
  - ni `print`, ni TODO, ni secretos.
- **C3 bis** N/A: no entra ningún documento de fuera.
- **C3 ter** `[x]`: D1-D10 y la decisión (b) van atribuidas al humano con fecha; R34 sigue pendiente MANUAL.
- **C3 quater** `[x]`: `f866d7b` es un commit aparte, sin push. El ciclo 1 no cambia la frontera, porque
  `00_guarda_entrada` no publica nada.
- **C4** `[x]`:
  - cada requisito tiene su test (tabla); R22 ya está fijado al céntimo;
  - los tests de dominio no usan red ni BBDD, y las sandboxes hacen `skip` sin DSN;
  - T13 y T14 son MANUAL en `current.md`, con el SQL y los esperados bien;
  - no hay dobles nuevos.
- **C4 bis**:
  - **RED** `[x]`;
  - **Cobertura** `[x]`: la del delta (`SUB_PASOS`, que se ejecuta al importar) la confirma la puerta en C1;
  - **Mutación, RM1-RM3, RM5 y RM6**: pendiente, pasada de evidencias (T12);
  - **RM7**: las guardas van antes de todo `DROP`, y R31 antes del primer sub-paso; las sandboxes prueban
    que lo anterior sobrevive;
  - **Evidencias** `[x]`;
  - **Capa e2e** N/A: ningún requisito `(capa: e2e)` y la feature no tiene interfaz.
- **C4 ter** N/A: no existe `harness/rutas_sensibles.json`.
- **C5** `[x]`:
  - T0-T11 tienen su commit; el ciclo 1 va en un commit por cambio, `F-169 R1-Cn`;
  - T12 queda para la campaña, T13 y T14 son MANUAL y T15 es la puerta;
  - el árbol está limpio.

## Cobertura requisito → test (`test_f169_*` salvo que se diga)

| Req. | Tests |
|---|---|
| R1, R2 | ingesta `r1_*` (×3), `r2_el_comentario...`; censo 101 en los nueve tests que contaban 100 |
| R3, R7 | sandbox `r3_r7_cobro_agrupado_factura`; sql `r3_*`, `r7_solo_raices_sin_documento_propio` |
| R4-R6 | dominio `r4_*` (×8), `r5`, `r6_*` (×3); sandbox `r4_r6_r23`, `r5_...`; diccionario `r5_la_fraccion_suma_uno_siempre` |
| R8 | dominio `r8_*` (×3); sandbox `r8_guarda_con_el_efecto_y_la_cifra`, `r8_veinte_saltos_valen` |
| R9, R10 | sandbox `r9_*` (×2), `r10`; sql `r9_*` (×2), `r10_el_seguimiento_usa_los_totales...` |
| R11-R13 | sandbox `r11_*` (×2), `r12`; sql `r11_*` (×4), `r12`, `r13_r32_ni_concepto_ni_usuario` |
| R14, R15 | dominio `r14`, `r15`; sandbox `r15_*` (×2); sql `r14_*` (×2), `r15_guarda...` |
| R16-R21 | dominio `r16`, `r17_*` (×5), `r19`, `r21_*` (×2), `r16_r21_la_cuenta_partida_a_partida` (R18, R20); sandbox `r16_r22`, `r16_r21` |
| R22 | sandbox `r16_r22_cuenta_9001` y **`r22_el_centimo_va_a_la_fila_del_oraculo`**; sql `r22` |
| R23 | dominio `r23_capa...`; sandbox `r23_*` (×3: caso a mano, 40 semillas, todas las categorías) |
| R24-R28 | sandbox `r24`-`r27`; sql `r24`-`r26`, `r27_*` (×2), `r28_sin_diff...`; `test_f104_*` y `test_f040_*` ajustados |
| R29, R30, R32 | diccionario `r29_*` (×7), `r30_*` (×3), `r32`; sql `r32`; ingesta `r1_r32` |
| R31 | sandbox `r31_sin_un_objeto...` (×2), **`r31_el_paso_falla_en_su_primer_sub_paso...`** (×2), **`r31_sin_la_guarda_de_entrada...`**; sql `r31_*` (×3), `r8_r31_*` |
| R33, R34 | MANUAL: T13 y T14 en `current.md` |

## Observaciones (no bloquean)

- **O1 · Para T12 (RM3/RM5)**: S3 (`04b_cobro_agrupado.sql:74`, `tip <> 0` → `tip > 1`) es un mutante
  equivalente. La guarda R8 (línea 123) deja a cada división un solo padre, y entonces `tot/sum` = 1 (con
  `tot` 0, `1/count` = 1).
- **O2 · Sigue en pie**: la «división con dos padres» no se midió en la spec. La guarda de entrada mira que
  existan los objetos, no sus datos. Si ese caso existe en Sigrid, la R8 de `04b` tumba el paso con 01-04 ya
  reconstruidos y `05` caída. Antes del despliegue conviene lanzar la consulta de la guarda, en solo
  lectura, contra `raw.cypcyp` de Azure.
- **O3**: `v_factura_cobro` redondea lo agrupado por factura (céntimos, inocuo). **O4 · C2**: `current.md`
  arrastra 6.409 líneas de sesiones anteriores; no es de F-169.
- **Automejora (propuesta, no aplicada)**, para `reviewer.md` y C4: con SQL y oráculo en Python, hacer en la
  copia al menos una mutación de **orden o desempate** (`ORDER BY`, `NULLS FIRST/LAST`, `MIN`/`MAX`). La
  comparación SQL = oráculo suele agregar por la columna que desempata, y por eso no la ve. Así se cazó S2.
