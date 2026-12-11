<!-- progress/spec_F-175.md -->
# F-175 · Mediciones del spec-author (solo lectura) y decisiones para el humano

Spec-author, 2026-12-10. Todo en SOLO LECTURA contra el datamart de Azure con
`PostgresClient.filas_solo_lectura` (transacción `READ ONLY`) y `_bootstrap_done = True`, desde el
checkout principal y su `.env` sin tocar ningún fichero suyo. Los scripts (`q.py` y `m1.sql` a
`m8.sql`) viven en el scratchpad de la sesión, fuera del repositorio. Sigrid no hizo falta. Lote
leído: nocturna `20261210T000023Z-f66bc7` (diccionario v85). Solo cifras agregadas, sin datos
personales. La rama de F-160 se leyó con `git show`, sin tocarla.

Spec: `specs/F-175-caja-coeficiente-doble/` (requirements R1-R19, design con D1-D7, tasks T1-T16).

## 1. El coeficiente doble (punto 1 del encargo)

Reproduce las cifras de F-160: `devengo_pendiente_partida` VENTA de fuente CONTRATO, 42,02 → 50,34
M EUR (+8,32, 9 obras); MASTER_CERT 94,86 sin diferencia salvo UNA partida (+1.676,10 €);
MASTER_VENTA 1,18 y SIN 0,00 sin diferencia. Total exacto: +8.326.290,90 €. Corte: venta real
141,32 → 155,56 (+14,24).

Obra a obra (M EUR; «hueco D1» = sin coeficiente; «hueco D2» = además con el `RETESP` facturado
sumado a lo facturado; «RETESP fact.» = retención `DESCUENTO` de sus facturas, sin efecto):

| Obra | Pend. publicado | Pend. nuevo | Hueco publicado | Hueco D1 | RETESP fact. | Hueco D2 | Por delante D2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1-0608 | 3,394 | 3,394 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| 1-0676-B | 0,427 | 0,345 | 5,604 | 1,513 | 0,920 | 0,592 | 0,000 |
| 1-0678 | 3,328 | 3,328 | 0,342 | 0,342 | 0,450 | 0,000 | 0,108 |
| 1-0686 | 2,009 | 2,009 | 1,318 | 1,318 | 1,735 | 0,000 | 0,417 |
| 1-0690 | 0,050 | 0,050 | 0,000 | 0,000 | 0,000 | 0,000 | 0,001 |
| 1-0693 | 0,013 | 0,013 | 0,461 | 0,461 | 0,457 | 0,004 | 0,000 |
| 1-0694 | 5,226 | 4,392 | 0,312 | 0,000 | 0,126 | 0,000 | 0,246 |
| 1-0696 | 14,899 | 12,555 | 7,139 | 1,344 | 1,562 | 0,000 | 0,217 |
| 1-0697 | 1,297 | 1,091 | 0,342 | 0,153 | 0,000 | 0,153 | 0,000 |
| 1-0702 | 5,846 | 4,641 | 1,923 | 0,621 | 0,236 | 0,386 | 0,000 |
| 1-0704 | 2,848 | 2,848 | 0,000 | 0,000 | 0,382 | 0,000 | 0,442 |
| 1-0707 | 10,541 | 10,541 | 0,000 | 0,000 | 0,000 | 0,000 | 0,344 |
| 1-0710 | 5,239 | 4,403 | 0,194 | 0,000 | 0,294 | 0,000 | 1,022 |
| 1-0711 | 12,576 | 12,576 | 0,243 | 0,243 | 0,000 | 0,243 | 0,000 |
| 1-0713 | 12,537 | 10,535 | 1,880 | 0,867 | 0,138 | 0,729 | 0,000 |
| 1-0715 | 19,905 | 19,905 | 0,000 | 0,000 | 0,000 | 0,000 | 0,007 |
| 1-0719 | 1,973 | 1,658 | 0,230 | 0,000 | 0,000 | 0,000 | 0,032 |
| 1-0720 | 16,842 | 16,842 | 0,000 | 0,000 | 0,077 | 0,000 | 0,586 |
| 1-0723 | 1,196 | 1,196 | 0,185 | 0,185 | 0,030 | 0,154 | 0,000 |
| 1-0724 | 3,138 | 2,637 | 0,586 | 0,350 | 0,000 | 0,350 | 0,000 |
| 1-0726 | 23,099 | 23,099 | 0,000 | 0,000 | 0,046 | 0,000 | 0,089 |
| **Total** | **146,38** | **138,06** | **20,76** | **7,40** | **6,45** | **2,61** | **3,51** |

(El pendiente publicado es `pendiente_con_coeficientes`; el nuevo, `pendiente`. El hueco publicado
lleva facturado por delante 0,96; el D1, 1,84.) El hueco baja 13,36 y no 14,24 por el suelo 0 por
obra. Retención del pendiente: 6,80 → 6,43 (DESCUENTO 5,01 en 15 obras; EFECTO 1,42 en 5); base sin
retención del contrato, 4,71 (H10). IVA del pendiente: 0,281 → 0,237.

## 2. `RET5` frente a `RETESP` (punto 2)

Hoy F-150 NO los distingue: `retencion_porcentaje` (de `coegar` o del recargo `retide`) se aplica
igual y se «devuelve según H11» (meses tras el fin de obra) en los dos casos. Medido:
- Clase del recargo `retide` de los contratos de las 21 obras: 1 (`RETESP`, `RETESP(3)`) o 5 (`RET5`).
  `retencion_coestr` está vacío en todos (no hay `RET*` en su `coestr`).
- `RET5` (0690, 0697, 0707, 0711, 0719, 0724): 45 efectos de COBRO con `retencion_id`, todos a
  **365 días** de su factura (`365R` de la forma de cobro, `dias_retencion`): Sigrid crea el efecto
  y está en la cartera (PREVISTO; los de la 0690, BAJA). Bien cubiertos por el paso 7.
- `RETESP` (13 obras con facturas): 6,45 M EUR retenidos, `SIN_EFECTO` en `ventas.retencion_factura`
  (F-104). No están en la cartera ni en ningún ingrediente: **están dentro del hueco de H26**,
  porque `facturado_origen` (`dvf.totbas`) es la base ya descontada, y la receta los cobra el primer
  mes pendiente en vez de con la factura final. Es un segundo error, de calendario: D2 y D3.
- Calendario hoy (H11): 12 meses por defecto en 16 obras, SIGRID 12 / 5 / 3 en 6. Con D3-a, el
  `RET5` del pendiente vuelve a los 365 días del documento (como Sigrid) y el `RETESP` con la
  factura final a H11.
- Facturas con `RETESP` negativo en las 21 obras: solo 3 rectificativas (−0,03 M EUR). No se ve
  ninguna factura final de devolución (Sigrid no la marcaría).
- Discrepancia: la 0690 declara `RETESP` en el contrato y factura con `RET5` (0,05 M EUR pendientes).

## 3. D14 de F-160 y `coeficiente_contrato` (punto 3)

Tras quitar el coeficiente a la venta, la caja no usa ningún coeficiente: `coeficiente_contrato`
queda sin consumidor en `tesoreria`. Frente a la composición D14 (GG + BI sumados, otros y baja en
cascada) solo difiere la 0316 (1,28 frente a 1,2915), fuera de la receta. Recomendado (D5-a):
retirarlo con `factor_coeficientes`; la única composición queda en
`ventas.fn_coeficiente_certificacion` (F-160). Se conservan `fn_coeficientes`,
`leer_coeficientes_contrato`, `CLASE_POR_CODIGO` y `SEPARADOR_*`, que F-160 importa.
Fuera de alcance, observado: `CLASE_POR_CODIGO` dice `RETN`/`RETNT`, y el dato trae `RET5` (32
contratos), `RET10` (3) y `RET5T` (1), que dejan 36 `coestr` de solo retención «no reconocidos»
(ninguno con `COEF_*`; F-160 quita las `RET*` antes de leer).

## 4. Hipótesis, diccionario y tests (punto 4)

H26 (descripción y `fuente_defecto`: 2,61 M EUR), H10 y H11 (a qué se aplican); siguen 30. Receta:
pasos 1, 3, 5, 6 y 7. `R-VENTA-COEFICIENTES` sin las `tesoreria.devengo_*`;
`R-CAJA-HIPOTESIS.regla` con la venta sin coeficiente y la retención por mecanismo. Tests: tres
`test_f175_*` nuevos y los de F-150, F-159 y F-040 que fijan lo retirado (design §7).

## 5. Para el líder (no bloquean la spec, sí la implementación)

1. **`tests/test_f160_frontera.py`** (rama de F-160) exige «sin diff en `sql/tesoreria`, `stg` y
   `mart`» contra `git merge-base main HEAD`: integrado en `dev` con `main` por detrás, pone en rojo
   la rama de F-175 y la de cualquier feature futura que toque esos directorios. Conviene que F-160
   lo acote a su propia rama antes de integrarse (D7, design §8.2).
2. F-175 parte de 269f714; su implementación debe ir sobre `dev` con F-160 integrada (D7-a), porque
   las dos tocan `ventas.yaml` y `R-VENTA-COEFICIENTES`, y F-175 retira la vista que F-160 sustituye.
3. `build_tesoreria` tarda 535-674 s (8 noches); quitar la lectura de `stg.presupuesto` no debería
   alargarlo (R19, MANUAL).

## 6. Decisiones abiertas (tabla completa en `design.md` §10)

D1 retirar las columnas con coeficientes (a) · D2 el `RETESP` ya facturado fuera del hueco y
cobrado con la factura final (a) · D3 `RET5` a los `dias_retencion` del documento y `RETESP` a
H11 (a) · D4 sin mecanismo, H11 como hoy (a) · D5 retirar `coeficiente_contrato` (a) · D6 retirar
`ventas.v_contraste_certificado_obra` (a) · D7 F-160 primero (a).
