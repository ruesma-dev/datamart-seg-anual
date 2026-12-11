<!-- progress/spec_F-169.md -->
# F-169 · Mediciones del spec-author (2026-12-10)

Solo lecturas. Azure: `main._get_pg()` con `_bootstrap_done = True` y `filas_solo_lectura`
(datos de la nocturna del 2026-12-10: `ingest_raw` 00:37 UTC, `build_retenciones` y
`build_ventas` 03:40 UTC). Sigrid: `main._get_api().leer_sql` (valida que la sentencia sea de
lectura), para `dbo.cypcyp`, que NO está en `raw`, y dos consultas de `dbo.log` sobre dos efectos.
Leída a las 17:41 del mismo día: unas horas más nueva que `raw` (no cambia ninguna cifra de
millón). No se leyó ni se guarda `cypcyp.usu` ni `log.usu` (nombres de usuario). Los cruces
`raw` × `cypcyp` se hicieron en memoria, en el scratchpad de la sesión (no versionado). Spec:
`specs/F-169-cobros-agr-retencion-cliente/`.

## 1. Cómo enlaza Sigrid un AGR con lo que agrupa: `cypcyp`

- `cob.padide` («Cobro destino») está a 0 en las 22.143 filas de `raw.cob`: no sirve.
- `dbo.cypcyp` («Agrupaciones y divisiones de efectos», `azure-apps/sigrid_tablas.md`): `oriide`
  → `deside` (los dos son `con.ide` de efectos), `tip`, `usu`, `fec`, `hor`. 91.430 filas
  (2009-02 a hoy): `tip` 0 = 84.663, 1 = 5.729, 2 = 10.
- En cobros (`con.tip` 24): `tip` 0 → destino serie `AGR` (6.197 enlaces), `tip` 1 → destino `DIV`
  (2.098), `tip` 2 → 1. Los pagos (`con.tip` 25) tienen 78.466 + 3.631 + 9.
- Un original está en UN solo AGR (0 originales en dos). Profundidad máxima de la cadena: 10
  (2.570 destinos a 1 salto, 406 a 2, 152 a 3, 28 a 4, 21 a 5-10). Sin ciclos.
- Conservación: 1.071 de 1.082 AGR de cobro suman exactamente sus originales; 852 de 910
  divisiones reparten exactamente su padre (las demás, divisiones parciales).
- Los DIV con documento propio (`conide`) son 1.380 hojas: el 100 % coincide con la factura a la
  que llega la cadena. Ya cuentan hoy en `ventas.v_factura_cobro` por `documento_id`.
- `tesoreria/01_efectos_completo.sql` dice que Sigrid «no guarda el» vínculo del AGR: es falso,
  está en `cypcyp`. F-169 no toca `tesoreria/` (frontera de F-040); se anota en ARCHITECTURE.

## 2. Cobertura de la atribución, TODOS los cobros (no solo retención)

AGR y DIV de cobro no dados de BAJA: 2.348 efectos, 233,69 M€. Por la cadena de `cypcyp`:

| Destino de la cadena | M€ |
|---|---|
| Factura de venta (`con.tip` 11) | 226,92 (97,1 %) |
| · de ellos con documento propio (DIV, ya atribuidos hoy) | 85,30 |
| · SIN documento propio: lo nuevo | 141,62 (139,00 REALIZADO, 2,63 PREVISTO) |
| Original sin documento | 0,31 |
| Sin enlace (AGR sin originales en `cypcyp`) | 6,46 (71 efectos) |

Lo nuevo llega a 4.690 facturas desde 901 efectos; 894 de 2.277 AGR/DIV cubren más de una
factura (reparto necesario). Los 71 «sin enlace» son casi todos los AGR MANUALES de §4.

## 3. Retención de cliente: el cuadre de hoy

`retenciones.v_cuadre_cliente` (cifras del 2026-12-10; Juan citó las del 25-11: 14,67 / 9,99):

| Prefijo | Cuentas | Saldo contable | Efectos vivos | Diferencia |
|---|---|---|---|---|
| 4308 | 64 | 14,851 M | 10,079 M | 4,772 M |
| 4328 | 1 | 0,082 | 0,082 | 0 |
| 4338 | 2 | 1,480 | 0,449 | 1,030 |
| Total | 67 | 16,413 | 10,611 | 5,803 |

La explicación de F-104 (`ventas.retencion_cuenta.diferencia_sin_explicar`) deja 8,44 M en valor
absoluto (−5,57 con signo): suma la retención sin efecto de TODA la historia sin restar lo que ya
se cobró con la factura final, y no ve los AGR manuales.

## 4. Lo que explica cada causa (4308; total entre paréntesis)

Cada apunte de las cuentas de cliente (clase de `08_saldo_cliente.sql`) se ata a su documento por
`raw.rac` (`asiide` → `conide`): factura de venta (4.156 apuntes, 35,92 M netos), cobro de un
efecto (505, −18,84 M), otro documento (4, −0,11 M) o ninguno (378, −0,55 M; altas y bajas brutas
de ±19 M que casi se anulan). Con eso, `saldo − vivo` se descompone sin residuo por construcción
(identidad en design §4) en estas partidas:

| Categoría | 4308 (M€) | Total (M€) | Qué es |
|---|---|---|---|
| RETESP retenido sin efecto | +13,777 | +14,473 | 1.079 facturas con `RETESP` a la cuenta y sin efecto |
| Factura final de retención | −5,552 | −5,552 | 37 facturas que bajan la cuenta sin recargo: cobran el RETESP |
| Efecto sin origen (AGR manual) | −6,029 | −6,045 | 60 AGR vivos sin agrupación ni documento («RETENCIONES <cliente>») |
| Efecto anulado con su alta | +2,398 | +2,398 | BAJA sin destino en `cypcyp` |
| Factura sin recargo que sube | +1,300 | +1,300 | 9 facturas |
| Asiento sin documento | −0,816 | −0,481 | cobros, compensaciones y anulaciones a mano |
| Otra retención sin efecto | −0,256 | −0,240 | garantía sin efecto, abonos |
| Cobro descuadrado | +0,152 | +0,152 | apunte de cobro ≠ efecto liquidado |
| Residuo (sin explicar) | −0,201 | −0,201 | divisiones parciales y cruces de cuenta; 9 cuentas, 0,48 M en valor absoluto |
| **Diferencia** | **4,772** | **5,803** | |

Lectura: el RETESP pendiente de facturar es 13,78 − 5,55 = **8,22 M** en la 4308; de él, 6,03 M
tienen un efecto MANUAL vivo (Administración crea un AGR «RETENCIONES <cliente>» por periodo,
sin agrupar nada: `dbo.log`, alta manual) y unos 2,2 M no tienen ninguno. La hipótesis del líder
se confirma y se matiza: `RETESP` explica el grueso, pero compensado en parte por los efectos
manuales y por las facturas finales; los anulados (2,40 M) son la segunda causa.

Casos (4308): LEVITT (1,56 M de RETESP, 0,33 M en efectos manuales), ESPACIO PROMOCIÓN VIII
(0686: 1,74 / 0,62), MK MADRID II (1,35 / 0,32), CUYAM (0,81 / 0,50), REDES 2 (0,75 / 0,43): en
los cinco, diferencia = RETESP − efectos manuales (al euro). ARCHER HOTEL PALACE: saldo 0 y
945.000 € vivos en dos AGR manuales de 472.500 que casan al céntimo con dos facturas finales ya
emitidas (25/04/0031 y 25/07/0033): **efectos que sobran** (en total 3 casan así, 0,955 M). SABINA
ESTATES TARIDA: 525.732 € vivos y un asiento manual de cobro por lo mismo sin liquidar el efecto.
VÍA CÉLERE: 1,45 M de efectos anulados sustituidos por facturas finales (se compensan).

## 5. Efecto a efecto: el cobro

De 405 pares (asiento de cobro, cuenta), 359 cuadran al céntimo con sus efectos de esa cuenta; 27
apuntes (−0,62 M) son de un asiento cuyo efecto vive en OTRA cuenta (cruce). Cuando un asiento
cobra varios efectos de la misma cuenta, el apunte casa con uno exacto en 98 de 110 casos; el
resto se prorratea por importe.

## 6. Decisiones que necesita el humano

En `design.md` §9 (D1-D10), con su recomendada. Las que cambian cifras publicadas: D3
(`v_factura_cobro` y el estado del seguimiento de certificaciones) y D6 (`diferencia_sin_explicar`
de F-104 pasa a ser el residuo: de 8,44 M a 0,48 M en valor absoluto).

## 7. Para Juan Romero (aviso, T13)

La cifra publicada no es 21,9 M€ desde F-104: a 2026-12-10, 14,85 M€ contables en la 4308 frente
a 10,08 M€ en efectos vivos; la diferencia (4,77 M€) queda explicada por las partidas de §4 salvo
0,20 M€ (0,48 M€ en valor absoluto, 9 cuentas). Más la lista de cuentas para revisar: efectos
manuales ya facturados (ARCHER), cobros por asiento sin liquidar el efecto (SABINA) y RETESP
pendiente sin ningún efecto.
