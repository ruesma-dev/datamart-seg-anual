<!-- progress/spec_F-160.md -->
# F-160 · Mediciones del spec-author (solo lectura) y pregunta para Control de Costes

Spec-author, 2026-12-10, 09:00-13:30 UTC (fuera de la ventana 00:00-05:00). Todo en SOLO LECTURA contra
el datamart de Azure, con `PostgresClient.filas_solo_lectura` (transacción `READ ONLY`) y
`_bootstrap_done = True`, desde el checkout principal y su `.env` sin tocar ningún fichero suyo. Los
scripts (`q.py` y `m1.sql` a `m23.sql`) viven en el scratchpad de la sesión, fuera del repositorio.
Sigrid no hizo falta: todo lo necesario ya está en `raw`. Lote leído: nocturna
`20261210T000023Z-f66bc7` (diccionario v85 publicado a las 05:11 UTC). Solo cifras agregadas.

## 1. El criterio de Juan Romero: qué hay escrito

Buscado en `docs/referencia/` y `progress/` («fuera de coeficiente», «contradictorio», «CER_PEC»,
«Certificación PEC», «OEPC», «PEM/PEC», el correo del 2026-11-19). Lo que hay:

- `06_correos_coeficientes_iva_caja.md` (26 y 27-10): «en el ámbito venta (NO certificación) trabajamos
  con las cifras incluyendo coeficientes» y, en el mismo correo, «en venta trabajamos sin
  coeficientes»; «sería interesante contrastarla [la producción pendiente] con el ámbito certificación
  (más coeficientes)»; a la revisión de precios fuera de coeficiente: «Sí, ocurre en muchas ocasiones.
  Órdenes de cambio y contradictorios que van con coeficientes diferentes; incluso dentro del propio
  capítulo puede haber partidas con distintos coeficientes».
- `08_glosario_control_costes.md`, término 16 (Certificación): unas unidades llevan unos coeficientes,
  otras otros y otras ninguno (ICIO); PEC (coeficientes en el precio) o PEM (aparte) y, en las PEM, el
  ámbito «Certificación PEC» «nos permite comparar homogéneamente con el avance de venta»; trampas:
  «La certificación lleva coeficientes; la venta de los cierres no. No se comparan entre sí».
- Pendientes de definir: 17 (PEM / PEC), 20 (Producción), 25 (Precios contradictorios / órdenes de cambio).

**No hay criterio escrito** de cómo se reconoce un concepto fuera de coeficiente ni de contra qué
producción se contrasta cada obra. Además, lo escrito se contradice y lo medido (§3) contradice la
trampa del término 16. De ahí D1 y D4 provisionales y la pregunta de §7.

## 2. Universo y cobertura

| Medida | Valor |
|---|---|
| Certificaciones que cuentan (estados 2-4) | 4.202, 311 obras, 706 contratos, `base` 783,42 M€ |
| Obras con venta REAL en `mart.fact_seguimiento_mensual` | 307 (2009-02 a 2026-11) |
| Con las dos / solo certificado / solo producción | 275 / 36 / 32 → **343 obras** |
| Contraste de F-040 hoy (`tesoreria.devengo_corte_obra` VENTA) | 21 obras (20 con certificaciones) |
| Obras con recargos `COEF_RECGG`/`COEF_RECBI` (PEM) | 56 (101 contratos); 8 con otros de clase 0 (`COEF_DESADJ`, `RECCC`, `RECSYS`) |
| Obras PEM y PEC a la vez | 20; contratos mixtos 12 |
| Contratos certificados por obra | 1: 172 obras; 2: 58; 3-5: 60; 6 o más: 19 (hasta 33) |

Contraste por obra (M€; corte al último mes REAL de venta; «±2 %» = a menos del 2 % o 1.000 €):

| Grupo | Obras | Producido | Certificado con coef. | Al cierre | Facturado | ±2 % | Producción por delante | Certificado por delante |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AMBOS, PEC | 220 | 568,12 | 572,56 | 571,33 | 581,11 | 131 | 19,31 | 22,52 |
| AMBOS, PEM | 55 | 217,12 | 216,92 | 216,94 | 213,64 | 33 | 4,32 | 4,14 |
| SOLO_CERTIFICADO | 36 | — | 8,11 | — | 8,90 | — | — | — |
| SOLO_PRODUCCION | 32 | 65,66 | — | — | 76,24 | 0 | 65,66 | — |

Las 32 solo con producción: 31 con facturas (76,24 M€), 7 con venta en 2025-2026: facturan sin
certificar. En las PEM el certificado al cierre supera en 0,02 M€ al total (lo explicarían
certificaciones negativas posteriores al cierre; no medido).

## 3. La producción frente a la certificación, partida a partida (D1, D11)

`stg.presupuesto` guarda A ORIGEN por fase (la suma de fases no sirve: 7.620 M€ en el ámbito 5).

**Por obra no basta** (líder, `lider1.out`, cociente precio 7 / precio 5 de la fase 0): 215 de 242
obras PEC con 7/5 = 1 en ≥ 95 % de sus partidas; 47 de 55 PEM con 7/5 > 1, pero 1,19 la 0696 solo en el
87,8 % (63 cocientes distintos), 1,26 la 0702, 1,238 la 0676-B, 1,292 la 0316 en la mitad; 7/5 = 1 en
la 0678, la 0680 y la 0721; < 1 en la 0246, 0247, 0248, 0327 y 0660.

**Dónde vive el coeficiente de la partida** (m15, m16):
- Ámbitos 5, 7 y 13: en ningún campo. `obrparpre.coepas` ∈ {0, 1}; `impcoe` e `"impOcoe"` a 0;
  `obrfasamb.coestr`, `coepas`, `coeficpor`, `coeficval` y `coeind` vacíos o a 0 (solo hay `coestr` en
  el ámbito 2, estudio, en pocas filas).
- Contrato: `obrctr.coestr` en 164 de 980 contratos (`coeficiente_contrato` reconocido en 123),
  `coeind` en 1; `coegen`/`coeben`/`coebaj` a 0 (obsoletos). Uno por contrato: la partida lo hereda
  por `obrparpar.ctride`.
- Master: `impcoe` / importe por partida en la última versión. 9: 126.793 partidas de 206 obras, con
  coeficiente ≠ 1 en 21.704 (76 obras). 11: 149.044 de 232, ≠ 1 en 21.479 (79). Es el coeficiente que
  Sigrid aplica al calcular el importe oficial.
- Certificación: los recargos PEM por contrato, (a cuenta + coeficientes) / a cuenta.
- Precio del ámbito 13 frente al del 5 (43 obras).

**Las tres PEM con la venta sin coeficientes CERTIFICAN casi sin ellos** (m23): a cuenta + coeficientes
/ a cuenta = 1,0070 en la 0678 (9,21 M€ a cuenta; GG y BI solo en 8 de 89 certificaciones), 1,0009 en
la 0680 (en 1 de 39) y 1,0256 en la 0721 (2 de 12), frente a 1,187 en la 0696 y 1,190 en la 0700. No
son obras a las que haya que aplicar el 1,19: su venta y su certificación van al mismo precio.

**Fase**: entre la fase 0 y la última con fila, cambia el precio 5 en 392 partidas y el 7 en 146 de
142.679 (m17): la regla «última fase» (D11) apenas mueve nada.

**Clasificación de R3** (m22, regla final, fuentes CONTRATO > MASTER_CERT > MASTER_VENTA, el orden de
F-150; tolerancia de precio 0,5 %, de coeficiente 0,0005; 136.801 partidas con venta REAL, 307 obras,
850,89 M€; importes en M€):

| Clase | Partidas | Obras | Producido | Homogéneo | Producido en PEM |
|---|---:|---:|---:|---:|---:|
| NEUTRA | 72.672 | 238 | 513,27 | 513,27 | 12,88 |
| CON_COEF_PEC | 15.185 | 40 | 164,63 | 164,63 | 164,53 |
| CON_COEF_CONTRATO | 4.637 | 60 | 22,88 | 22,88 | 18,05 |
| SIN_COEF_PEC | 1.163 | 9 | 11,24 | 11,85 | 7,83 |
| SIN_COEF_CONTRATO | 546 | 16 | 3,56 | 3,79 | 2,58 |
| NO_DECIDIBLE_SIN_CERTIFICACION | 34.118 | 279 | 105,78 | — | 9,58 |
| NO_DECIDIBLE_SIN_COEFICIENTE | 3.913 | 137 | 13,89 | — | 0,04 |
| NO_DECIDIBLE | 4.567 | 122 | 15,65 | — | 1,62 |
| **Total** | **136.801** | **307** | **850,89** | **716,42** | **217,12** |

Decidible: 715,58 M€ de producido (84,1 %); en las PEM, 205,88 de 217,12 (94,8 %). Fuente del
coeficiente: CONTRATO 25.169 partidas, MASTER_CERT 40.377, MASTER_VENTA 4.066, sin él 67.189. Lo no
decidible es sobre todo partidas SIN precio en el ámbito 5 (105,78 M€, 83,30 en obras PEC): D12.
La medición leyó el master de `raw.obrparpre` (`impcoe` ≠ 0) y la venta de `mart`; R2 lo lee de
`stg.presupuesto` (`importe_oficial` ≠ `importe`): un coeficiente exactamente 1 pasa de 1 a NULL, y eso
solo mueve partidas entre las NO_DECIDIBLE* (R25 lo comprueba al desplegar).

**Variante con el coeficiente CERTIFICADO** (m21; CONTRATO > CERTIFICACION > MASTER_CERT >
MASTER_VENTA, con CERTIFICACION = (a cuenta + coeficientes) / a cuenta de las certificaciones del
contrato si llevan coeficientes): 1.697 partidas cambian de fuente; 8,9 M€ pasan de NEUTRA a
SIN_COEF_CONTRATO (sobre todo la 0678, la 0680 y la 0721, a 1,001-1,026) y el homogéneo sube 0,08 M€
(716,50). No compensa otra fuente (D11).

Por obra (m21, % del producido; en la variante elegida cambian solo la 0678, la 0680 y la 0721, que
pasan a NEUTRA): 0700 y 0724 100 % CON_COEF; 0696 97,3 %; 0702 89,6 %; 0676-B 84,0 % CON y 12,7 % SIN;
0660 86,3 % CON_COEF con su coeficiente < 1 (0,967 del master: una baja, no una revalorización); 0680
31,9 % no decidible; 0316 97,6 % no decidible; 0241 (PEC) 100 % no decidible (sin precio en el 5).

Master: en 11 obras miradas el precio del 11 = el del 7 y el del 9 = el del 5; `importe_oficial /
importe` del 11 = 1,19 (0702 1,2574) en las PEM y 1 en las PEC: aplicar el `importe_oficial` del master
a la venta es aplicar el coeficiente dos veces (F-175). Ejemplo 0700 (k€): producido 5.736, a cuenta +
coeficientes 5.736, ámbito 13 5.736, ámbito 5 4.820. El 13 está en 43 obras e incompleto (173,04 M€
frente a 200,68 de certificado con coeficientes); el 14 (CERTIFICACION REVISION PRECIOS) solo en la
0628 (1,36 M€) y la 0644 (10,85 M€).

## 4. Qué es lo certificado (D2)

`cer.totbas` (`base`) = a cuenta + recargos de clase 0 − `RETESP` («Retención 5 % garantía (sin
iva)») en 932 de 948 certificaciones con `RETESP`, y = a cuenta + clase 0 en las 3.254 sin él. Total:
a cuenta + clase 0 = 797,60 M€; `base` 783,42; `RETESP` 14,18. Ejemplo 0686: `base` 33.388 k€,
a cuenta 35.124 k€, `RETESP` 1.735 k€. `importe_a_origen` de la última certificación del contrato =
Σ a cuenta en 690 de 706 contratos (767,46 frente a 763,54 M€).

## 5. Lo fuera de coeficiente (D4)

Sigrid no lo marca en ningún campo: `obrcer` vacía; `obrctr.conrev`, `forrev`, `fecrevpre` y
`codforrevpre` a 0 o vacíos en los 980 contratos; `obrparpar.mesrevpre`, `ejerevpre` y `codcoecal`
vacíos en 401.424 partidas. La base de `COEF_RECGG` iguala las líneas en 862 de 883 certificaciones y la
de `COEF_RECBI` en 891 de 908: fuera de la base del recargo, 0,08 M€. `COEF_DESADJ` (100, 7 obras) es
un ajuste negativo (−1,63 M€), no un coeficiente.

Por contrato frente al de más certificado de su obra (coeficiente de `coestr`, a cuenta + clase 0):
PRINCIPAL 311 contratos, 715,59 M€; mismo coeficiente 35 / 22 obras / 24,08; coeficiente distinto 10 /
3 / 3,19; sin coeficiente en obra con coeficiente 27 / 14 / 1,53; ninguno con coeficiente (va en el
precio) 325 / 109 / 53,13; sin contrato 5 / 5 / 0,07. El de más certificado se llama «PRINCIPAL» en 264
de 311 obras.

Por nombre del contrato (sobre `base`): órdenes de cambio, modificados, ampliaciones, mejoras 67
contratos, 47 obras, 9,17 M€; contradictorios 9 / 7 / 2,54; «sin coeficientes», «sin PEM», «no
acreditadas» 6 / 6 / 0,39; otros no principales 194 / 72 / 56,01. Por línea de `cerpro`:
contradictorio 25 líneas (3 obras, 1,09 M€), orden de cambio 28 (4, 0,71), revisión 1 (0,48),
liquidación 339 (22,82). Por título de partida: «ICIO» 679 partidas en 663 obras, contradictorio 94,
orden de cambio 76, revisión de precios 19. Por partida con ámbito 13: 298 partidas de 28 obras con
cociente 13/5 distinto del de su obra, 86 a 1 en obras con coeficiente.

## 6. Producción por contrato, F-150 y ventana

- Partidas con venta REAL: 136.801 en 307 obras; 120.636 con contrato (`obrparpar.ctride`); 75,59 de
  850,89 M€ sin contrato; ninguna con contrato de otra obra. Pares (obra, contrato) con las dos cifras
  639 (443 a ±2 %); solo producción 275 (84,97 M€); solo certificado 74 (8,93 M€). Facturas de esas
  obras: 4.884, 4.318 con contrato; 23,47 M€ sin él.
- 19.692 partidas con coeficiente de contrato reconocido (56 obras); 36 obras con más de un coeficiente.
- **F-150 (lo arregla F-175, D7)**: `tesoreria.devengo_pendiente_partida` VENTA de fuente CONTRATO: pendiente 42,02 M€ →
  con coeficientes 50,34 (+8,32, 9 obras); MASTER_CERT y MASTER_VENTA sin diferencia. Corte: producido
  141,32 M€ → 155,56 «con coeficientes» (+14,24); hueco publicado 20,76 M€.
- **Ventana**: la pasada por la venta REAL de `mart` agrupada por partida tarda 54-56 s; las sumas de
  `ventas` < 1 s; las de `stg.presupuesto` por ámbito, ~60 s (por eso D8). Nocturna del 10-12: fin a
  las 05:11 UTC.

## 7. Pregunta para Juan Romero (borrador; la envía el líder si lo decide el humano)

> Asunto: Datamart · producción frente a certificación: cinco dudas
>
> Juan, estamos comparando en todas las obras lo producido con lo certificado y lo facturado.
> Para que la comparación sea justa, la producción tiene que ir con los mismos coeficientes que la
> certificación, y eso lo decidimos partida a partida. Necesitamos tu criterio en cinco puntos:
>
> 1. **Dónde está el coeficiente de cada partida.** Nos dijiste que el coeficiente se informa en el
>    detalle de los contratos. En el contrato vemos un coeficiente general (en 164 de 980 contratos) y,
>    partida a partida, solo el que aplica el master al calcular el importe oficial. ¿En qué pantalla o
>    campo de Sigrid se pone el coeficiente de cada partida de un contrato? ¿Es el mismo que usa el master?
> 2. **Venta con o sin coeficientes.** En casi todas las obras que certifican en PEM (0700, 0696, 0724…) el
>    precio de venta de cada partida ya lleva el coeficiente (igual que la «Certificación PEC»). En la
>    0678, la 0680 y la 0721 no: su venta va al precio de certificación, y además certifican casi sin
>    GG ni BI (en la 0678, solo 8 de 89 certificaciones los llevan). ¿Por qué estas tres son distintas?
>    ¿Es un criterio de la obra, del contrato con el cliente, del jefe de obra, de una época? ¿Hay
>    alguna marca en Sigrid que lo diga? Mientras no lo sepamos, las comparamos tal cual (venta y
>    certificación van al mismo precio) y, donde no se puede saber, la partida queda como «no
>    decidible» y no la ajustamos.
> 3. **Fuera de coeficiente.** Sigrid no marca ninguna línea como revisión de precios, contradictorio u
>    orden de cambio. Proponemos compararlo por contrato: si un contrato de venta tiene un coeficiente
>    distinto del principal de su obra, o no tiene y el principal sí, es «fuera de coeficiente». ¿Lo
>    registráis así (un contrato aparte para órdenes de cambio, contradictorios o partidas sin
>    coeficientes)? ¿Hay otro sitio donde se vea?
> 4. **Revisión de precios.** Solo vemos el ámbito «Certificación revisión precios» en la 0628 y la 0644.
>    ¿Se certifica en una certificación o un contrato aparte? ¿Cómo la reconocemos en el resto?
> 5. **Lo certificado.** Tomamos lo certificado con coeficientes SIN descontar la «Retención 5 % garantía
>    (sin iva)» (esa retención, aparte) y hasta el mes del último cierre de la obra. ¿Correcto?
