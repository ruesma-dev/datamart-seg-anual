<!-- progress/spec_F-176.md -->
# F-176 · Mediciones del spec-author (2026-12-16)

Medido el 2026-12-16 entre las 15:15 y las 15:45 UTC, en **solo lectura**, contra el Postgres de
Azure (`sigrid_dm`) por el MCP `bbdd-ruesma-azure` (perfil total: lee `tesoreria_restringida`),
sobre la carga de la nocturna del 2026-12-16 (`raw.rac` cargada a las 00:29:25 UTC). Ningún
login, nombre, NIF ni DNI en este fichero: solo recuentos, códigos de estado, fechas y horas.

**Lo que NO se ha podido medir**: el MCP no sirve `raw` (queda fuera de su ámbito) y el MCP de
Sigrid está caído. Los pasos de `rac` de los tipos 25 y 24 solo están en `raw.rac`, y ningún objeto
publicado los trae (`compras.documento_procesos` publica las familias 15, 44, 46 y 42). Esas cifras
quedan como **medición MANUAL del humano, T1a-T1h de `tasks.md`**, con su consulta exacta, y van a
§6 de este fichero antes de implementar. Abajo, lo que sí está publicado y las cifras de octubre
de `progress/spec_F-085.md` §1, marcadas como tales.

## 1. Los estados de un efecto (catálogo publicado `maestro.estados_documento` = `raw.conest`)

| Tipo | Estados (`est` código «nombre») |
|---|---|
| 25 PAGO | 1 PDT «Pendiente» · 2 APR «Aprobado» · 3 EMI «Emitido» · 5 CAR «En cartera» · 7 REM «Remesado» · 10 PAG «Pagado» · 12 DEV «Devuelto» · 14 AGR «Agrupados» · 15 DIV «Divididos» · 20 ANT «Anticipado» |
| 24 COBRO | 1 PDT «Pendiente» · 5 CAR «Cartera» · 6 DESC «Descontado» · 7 REM «Remesado» · 10 COB «Cobrado» · 12 DEV «Devuelto» · 14 AGR «Agrupado» · 15 DIV «Dividido» |

**La traducción tiene que ir por la pareja**: el 2 es «Aprobado» en un pago y no existe en un
cobro; el 6 es «Descontado» en un cobro y no existe en un pago. La pareja (tipo, estado) es única en
el catálogo (193 de 193, ficha de `maestro.estados_documento`); T1h lo reconfirma para 24/25.

## 2. La cartera y su partición (`tesoreria_restringida.efectos`, hoy)

283.668 efectos = `raw.pag` 261.498 + `raw.cob` 22.170 (casan con `_meta.v_raw_state`).

| Sentido | Parte | Efectos | Por estado de Sigrid |
|---|---|---|---|
| COBRO | general | 22.170 | PDT 9.568 · CAR 121 · DESC 6 · COB 12.475 |
| PAGO | general | 224.445 | PDT 10.823 · APR 23.145 · EMI 290 · CAR 2.249 · REM 4 · PAG 130.000 · AGR 57.933 · DIV 1 |
| PAGO | **restringida** (personal) | **37.053** (14,2 % de los pagos) | PDT 5.099 · APR 142 · EMI 1 · REM 8.652 · PAG 19.733 · AGR 3.425 · DIV 1 |

- Los 37.053 restringidos son TODOS por `NATURALEZA` (nómina, embargo o cuota); 0 cobros. La cifra
  es la misma que el 2026-10-13: la frontera no se ha movido.
- **Lo restringido pasa por estados con proceso** (8.652 en REM, 19.733 en PAG, 142 en APR): tendrá
  pasos en `rac` con login y fecha. Es exactamente lo que no puede llegar a la general (guarda).
- Cuántos PASOS son de efectos restringidos: MANUAL (T1c). Por proporción de efectos, del orden del
  10-15 % de los pasos de pago.

## 3. Volumen de `rac` y referencias (octubre, F-085; hoy, el total)

- `raw.rac` hoy: **2.572.503 filas** (2.517.791 el 2026-10-07: +2,2 %), ingesta de 89 s anoche.
- **Octubre (spec_F-085 §1)**: tipo 25, **552.050 pasos de 233.527 efectos**; tipo 24, **18.288**
  pasos; de los 215.865 pasos con `conproide` = 0 (proceso fuera de catálogo) de todo `rac`,
  **138.932 son de efectos**: un cuarto de los pasos de pago no tienen proceso de catálogo y su
  nombre viene en `rac.res`. Hoy, por la misma proporción, ≈ 565.000 + 18.800 pasos.
- Cobertura estimada de octubre: 233.527 pagos con pasos de ~257.000 (≈ 91 %). La de hoy: T1c.
- Para comparar, `compras.documento_procesos` hoy: 1.032.733 pasos de 210.399 documentos (factura
  893.213 / 170.572, con asiento 170.518; contrato 70.209; comparativo 64.800; obra 4.511); 5.525
  fuera de catálogo; fechas 2008-11-22 → 2026-12-15.

## 4. El ejemplo de Juan: `FR26/11674_01`

**El efecto** (`tesoreria.efectos`, general: `restringido` = falso): `efecto_id` **2869178**, PAGO,
empresa 1, de la factura `FR26/11674` (`documento_id` 2869177, tipo 15), PAGARÉ, emitido el
2026-12-09, vence el 2027-03-15, **estado 3 EMI «Emitido»** (`estado_tesoreria` PREVISTO, sin
fecha real), en la remesa `RP26/0334` (sin fecha de remesa en `rpa`).

**Los pasos de su FACTURA** (`compras.documento_procesos`, hoy; el usuario se omite a propósito):

| Orden | Proceso (catálogo) | Origen → destino | Fecha y hora (Madrid) | Asiento |
|---|---|---|---|---|
| 1 | Comprobar factura (1539) | REC → COM | 2026-11-05 19:13:16 | no |
| 2 | Contabilizar factura (1540) | COM → CON | 2026-11-05 19:13:26 | **sí** |
| 3 | Aprobar factura (1541) | CON → APJO | 2026-11-10 08:05:46 | no |
| 4 | Aprobar factura (1542) | APJO → APRJG | 2026-11-10 08:12:05 | no |
| 5 | Aprobar factura (1543) | APRJG → APRADM | 2026-11-24 11:39:14 | no |
| 6 | Aprobar factura (1544) | APRADM → APR | 2026-11-27 13:05:36 | no (último) |

**Los pasos de su EFECTO** están solo en `raw.rac` (`conide` = 2869178): **MANUAL, T1g**. Lo que se
espera por su estado actual: al menos los pasos que lo llevan de PDT a APR y a EMI (el pagaré
emitido), con el último en `est2` = 3. Hoy el datamart enseña la factura hasta APR (27-11) y el efecto
en EMI, sin el «cuándo» ni el «quién» del efecto: **eso es justo el hueco que señala Juan**. Tras la
feature: factura → `tesoreria.efectos.documento_id` → `efecto_id` → `tesoreria.efecto_procesos`.

## 5. Coste en la nocturna

- Nocturna del 2026-12-16: **00:00:23 → 05:17:38 UTC, 5 h 17 min 15 s** (lote único, todo SUCCESS).
  `build_tesoreria` 9 min 16 s (556 s) a las 03:26; `build_compras` 17 min 47 s, con
  `documento_procesos` (1,03 M filas, las mismas reglas) dentro.
- Sin ingesta nueva: `rac`, `con`, `conest`, `usu` ya se copian (89 s, 93 s, 0 s, 0 s anoche).
- Estimación de los dos sub-pasos nuevos: **1-3 min** (≈ 0,58 M filas la completa y ≈ 0,5 M la
  general, con el JOIN a la cartera ya indexada por `efecto_id`). Disco ≈ 2 × 100-150 MB con
  índices. Se mide en T10.

## 6. Medición MANUAL (T1a-T1h): resultados

Lanzadas por el líder el 2026-12-16 con permiso del humano («ok a ambos»), contra el Postgres de
Azure (`sigrid_dm`, `raw` de la nocturna del 16) en una transacción `READ ONLY` con `ROLLBACK`.
Solo recuentos; ningún usuario copiado. **Ninguna condición de parada se cumple** (T1d = 0, T1h = 0 y 0).

| Tarea | Resultado |
|---|---|
| T1a | tipo 25: **563.398 pasos de 238.181 efectos**, 222.157 con asiento, 141.941 fuera de catálogo, 0 sin hora, 2008-11-23 → 2026-12-15. Tipo 24: **18.543 pasos de 17.249 efectos**, 13.548 con asiento, 6.843 fuera de catálogo, 0 sin hora, mismas fechas |
| T1b | 112 transiciones (proceso, origen, destino), todas traducidas por la pareja salvo 7 pasos con proceso vacío y estados 0 → 0 (5 de ellos con asiento). Las de más peso en pagos: «Aprobar factura» PDT→APR 137.174; «Pagaré a cartera» EMI→CAR 56.946; «Emisión de carta de pago» APR→EMI 50.923; «Efecto agrupado» APR→AGR 40.851; «Pagar pagaré» CAR→PAG 33.219. Hay vueltas atrás («Volver a Pendiente» REM→PDT 1.582, «Desaprobación pago» APR→PDT 289) y pasos sin cambio de estado (APR→APR 21.024 + 3.651) |
| T1c | COBRO general: 22.170 efectos, **17.249 con pasos (77,8 %)**, 18.543 pasos. PAGO general: 224.445, **209.522 (93,4 %)**, 511.312 pasos. PAGO restringido: 37.053, **28.659 (77,3 %)**, **52.086 pasos (9,2 % de los de pago)** |
| T1d | **0 pasos** de tipo 24/25 sin efecto en la cartera (D6 no se activa hoy) |
| T1e | último paso = estado actual: PAGO 237.931 de 238.181 (**99,90 %**); COBRO 17.223 de 17.249 (**99,85 %**) |
| T1f | 560.294 de 581.941 pasos con nombre de usuario (**96,3 %**) |
| T1g | el efecto 2869178 (`FR26/11674_01`) tiene **2 pasos**: «Aprobar factura» (1544) PDT→APR el 2026-11-27 13:05:36, sin asiento (el mismo instante del último paso de su factura: aprobar la factura aprueba su efecto), y «Emisión de carta de pago» (1519) APR→EMI el 2026-12-11 13:20:46, sin asiento. Nota: la emisión del paso es el 11-12 y la `fecha_emision` del efecto, el 09-12 |
| T1h | pareja tipo-estado duplicada en `conest` 24/25: **0**; efectos de la cartera con `tip` distinto de 24/25: **0** |

## 7. Decisiones que necesita el humano (detalle y alternativas en `design.md` §11)

D1 rigor `critico` (disparador 3) · D2 login + nombre como F-085 · D3 cobros en el mismo objeto ·
D4 restringida COMPLETA con marca · D5 guarda que hereda de `tesoreria.efectos` + `DO` · D6 pasos
sin efecto, fuera · D7 `asiento_id` en las dos. Todas con la (a) recomendada.
