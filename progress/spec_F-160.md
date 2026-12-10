<!-- progress/spec_F-160.md -->
# F-160 · Mediciones del spec-author (solo lectura) y pregunta para Control de Costes

Spec-author, 2026-12-10, 09:00-13:30 UTC (fuera de la ventana 00:00-05:00). Todo en SOLO LECTURA contra
el datamart de Azure, con `PostgresClient.filas_solo_lectura` (transacción `READ ONLY`) y
`_bootstrap_done = True`, desde el checkout principal y su `.env` sin tocar ningún fichero suyo. Los
scripts (`q.py` y `m1.sql` a `m23.sql`) viven en el scratchpad de la sesión, fuera del repositorio.
Sigrid no hizo falta: todo lo necesario ya está en `raw`. Lote leído: nocturna
`20261210T000023Z-f66bc7` (diccionario v85 publicado a las 05:11 UTC). Solo cifras agregadas.

> **2026-12-10, tarde: §8 manda.** Con las respuestas de Juan Romero (`docs/referencia/06_*` §3) el
> coeficiente pasa a la certificación. §3 (clasificación de la producción, master, ámbito 13), §5 (fuera
> de coeficiente frente al principal) y §7 (la pregunta, ya contestada) quedan como historia; §2, §4 y
> §6 siguen valiendo como contexto.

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

## 8. Tercera versión con las respuestas de Control de Costes (2026-12-10, tarde)

Spec-author, 2026-12-10, ~13:30-14:10 UTC, mismo método (solo lectura, `_bootstrap_done`, lote
`20261210T000023Z-f66bc7`), scripts `m24.sql` a `m35.sql` en el scratchpad. Fuente del criterio:
`docs/referencia/06_correos_coeficientes_iva_caja.md` §3 (copiado a la rama). Solo cifras agregadas.

### 8.1 Dónde están los datos (sin ingesta nueva)

- **Coeficientes de cada contrato de venta** (pestaña «Coeficientes»): `raw.obrctr.coestr`
  («Coeficientes», texto; `sigrid_tablas.md`, tabla `obrctr`), una línea `CODIGO|etiqueta|valor||base`
  por concepto, el mismo campo que ya lee F-150. Lo «visto en 164 de 980 contratos» ERA este campo:
  solo 164 contratos tienen la pestaña rellena, y los demás no llevan coeficientes (PEC). Los
  `coegen`/`coeben`/`coebaj`/`coe1-4` son OBSOLETOS; `ctrrec` es de contratos de COMPRA.
- **Asociación partida → contrato** (columna «Cto.»): `raw.obrparpar.ctride` (índice a `obrctr`), en
  partidas (`tip` 1) y capítulos (`tip` 0). No hace falta tocar `config/tables_sigrid.yaml`.
- 0676-B (obra 2442725), sus siete contratos: CONT MADERA `COEF_RECGG` 3,5 + `COEF_RECBI` 3,5 → 1,07;
  F.2 S MADERA y PCP_MOBI `COEF_RECGG` «Gastos Generales+Beneficio Industrial» 23,79 → 1,2379; MORTERO
  `COEF_RECBI` 7 → 1,07; UD PTES EJEC, MAD MED AUX y PCP_PARADA sin coeficientes. 0700: CONT_PPAL 13 + 6
  → 1,19. 0678: ocho contratos, ninguno con coeficientes.

### 8.2 Reproducción de la captura y de 0700 y 0678 (m26, m30)

| Obra | Ámbito 5 (fase) | «ImpOri» | «ImpOri + coe» (Σ ROUND por partida) | Documentos (a cuenta + coef.) | Producido (ámbito 7, último cierre) |
|---|---|---:|---:|---:|---:|
| 0676-B | 0 | 16.511.290,04 | **19.885.094,80** (Sigrid ,79; sin ROUND ,60) | — | — |
| 0676-B | 23 (corte) | 15.737.925,51 | 18.927.746,68 | 18.920.230,75 (a cuenta 15.737.925,73) | 19.662.667,01 |
| 0700 | 20 | 4.819.905,62 | 5.735.687,76 | 5.735.688,05 | 5.735.688,13 |
| 0678 | 35 | 9.295.460,68 | 9.295.460,68 | 9.277.388,20 (64.783,81 de recargos en la certificación) | 8.918.738,67 |
| 0680 | 27 | 11.396.934,00 | 11.406.099,35 | 11.407.436,62 | 11.249.497,34 |
| 0696 | 27 | 29.075.164,72 | 34.522.044,12 | 31.241.085,17 | 31.023.804,33 |
| 0702 | 18 | 4.383.778,27 | 5.501.307,76 | 4.710.019,59 | 5.095.771,15 |
| 0721 | 6 | 884.843,27 | 884.843,27 | 677.947,26 | 663.856,71 |

- **GG y BI se SUMAN**: con 1,035² la 0676-B daría ~2.850 € más (CONT MADERA, 2,33 M€). Todas sus
  partidas con importe tienen contrato propio: no hay herencia de capítulo en la captura. El
  capítulo 01 lo comprobó el líder (`06_*` §3): (2.419.817,65 − 94.189,89 de MAD MED AUX) × 1,07 + 94.189,89.
- En la 0700 coinciden los tres (venta ya en PEC). En la 0696, la 0702 y la 0721 el ámbito 5 va por
  delante de los documentos (certificado en el ámbito antes de emitir el papel); `cuadre_documentos` lo
  publica.

### 8.3 Cobertura del coeficiente (m27; ámbito 5 en su última fase, sin la regla «≠ 0»)

| Estado | Partidas | Obras | Ámbito 5 M€ | Con coef. M€ |
|---|---:|---:|---:|---:|
| Contrato con coeficientes | 21.085 | 57 | 163,73 | 194,23 |
| Contrato con `coestr` vacío | 91.093 | 264 | 510,71 | 510,71 |
| `coestr` solo con retenciones (`RET5` 32 contratos, `RETESP` 5, `RET10` 3, `RET5T` 1; F-150 no reconoce los `RET5`/`RET10`/`RET5T`) | 2.246 | 10 | 6,96 | 6,96 |
| Sin `ctride` propio pero con capítulo con contrato | 335 | 37 | 0,59 | 0,59 |
| Sin contrato | 395 | 13 | 3,56 | 3,56 |
| **Total** | **115.154** | **322** | **685,55** | **716,05** |

Contrato de otra obra: ninguno. Ningún `COEF_*` desconocido. Obras por número de coeficientes distintos
en su ámbito 5 (con importe): 1 → 299; 2 → 18; 3 → 2.

### 8.4 Composición, contrastada con los documentos (m34, m35)

Contratos con baja u «otros» (11): ámbito 5 sin coef. = a cuenta de sus documentos al euro en los 10 que
certifican, y (a cuenta + coef.) / a cuenta:

- **Baja en cascada** sobre GG + BI (13 + 6): 0246 1,038000; 0247 0,961838; 0248 0,952818 (dos
  contratos); 0252 1,066240; 0272 1,142400; 0327 0,773500; 0660 0,966850. Iguales al millonésimo a
  `coeficiente_contrato` de F-150 (cascada); sumada daría 1,062269, 0,998267… No.
- **Otros en cascada**: 0316 (contrato 95: BI 23 «Total Ejecución Contrata», CC 1,5, SyS 3,5 «Total
  Presupuesto»): los documentos aplican BI sobre 702.905 (el PEM) y CC y SyS sobre 864.573 (= PEM ×
  1,23) → 1,2915. F-150 da 1,28 (los suma). Es la única obra donde difieren (D14).
- 0391 (CC 1 %): sus documentos no aplican recargo (factor 1,000): 0,70 M€ con un 1 % de diferencia que
  verá `cuadre_documentos` (dentro del 2 %). 0392: sin certificaciones.
- El quinto campo de `coestr` («base») no sirve para componer: en la 0700 el BI dice «TOTAL EJECUCION
  CONTRATA» y se aplica sobre el PEM como el GG.

### 8.5 Corte, cuadre con los documentos, universo y «fuera» (m29, m31-m34)

- **Corte**: 28 obras (26 con la misma última fase en 5 y 7) tienen el ámbito 5 a 0 en su última fase:
  obras cerradas (0581, 0561, 0592, 0606, 0517…). Con la última fase sin más, el ámbito × coef. da 716,05
  M€ y 33 obras «por debajo» con 109,30 M€ de documentos. Con la última fase de total ≠ 0 (R3, D3):
  | Cuadre (obra, ±2 % o 1.000 €) | Obras | Ámbito 5 | Ámbito × coef. | Docs a cuenta | Docs con coef. |
  |---|---:|---:|---:|---:|---:|
  | CUADRA | 273 | 621,94 | 640,50 | 621,76 | 640,36 |
  | AMBITO_POR_ENCIMA | 26 | 117,57 | 128,64 | 108,53 | 118,48 |
  | AMBITO_POR_DEBAJO | 11 | 22,49 | 23,55 | 36,52 | 37,84 |
  | SOLO_AMBITO / SOLO_DOCUMENTOS | 9 / 1 | 4,59 / — | 4,59 / — | — / 0,92 | — / 0,92 |
  | **Total** | **320** | **766,58** | **797,27** | **767,72** | **797,60** |
- Alineación de fases (ámbito 5 frente a 7): igual 265 obras, el 5 antes 19, después 1, sin ámbito 5 32,
  sin ámbito 7 37. Por eso se publican los dos meses (R2, R3).
- **Universo** (venta REAL ∪ ámbito 5 ≠ 0 ∪ certificaciones que cuentan): 346 obras; 281 con las dos
  cifras, 39 solo certificado, 26 solo producción; 1 con documentos y sin ámbito 5.
- **Fuera de coeficiente frente al MAYORITARIO** (certificado con coef., M€): DENTRO 788,20 (307 obras,
  668 contratos; 9,04 en contratos llamados orden de cambio / modificado / ampliación / mejora y 2,35
  contradictorios o PCP); FUERA_COEF_DISTINTO 3,19 (3 obras, 10 contratos; 0,63 de orden de cambio);
  FUERA_CON_COEF 0,19 (4, 5); FUERA_SIN_COEF 1,52 (13, 21); SIN_CONTRATO 4,17 (49 obras). Lo de «contrato
  aparte para órdenes de cambio» de Juan es real, pero casi siempre con los MISMOS coeficientes.
- **Ventana**: cada consulta de m29-m34 (pasada por el ámbito 5 con el corte y los contratos) tardó
  65-150 s de día; la de `mart` ~55 s. El contraste entero se estima en ~3 min (T11 lo mide).

### 8.6 Lo que contestan y lo que no las respuestas pendientes

- **Contrato principal** (pregunta de Pablo): con la asociación partida → contrato NO hace falta. Cada
  partida lleva el coeficiente de su contrato, y la referencia de «fuera» es el coeficiente mayoritario de
  la obra (D4, D5). La respuesta solo serviría para nombrar un contrato, no para ninguna cifra.
- **¿El ámbito CERTIFICACION va siempre en PEM?** Juan ya lo contestó: depende del contrato, y se sabe por
  sus coeficientes alimentados (D13). Lo medido lo confirma: ámbito 5 = a cuenta (sin coeficientes) en
  las obras con `coestr`, y la 0678 (sin `coestr`) va en PEC.
- **Lo certificado** (D2): sin respuesta. Recomendación: la cifra del contraste es «ImpOri + coe» del
  ámbito 5 al corte (partida a partida y en la misma fase que la producción) y los documentos van al
  lado como cuadre; la retención `RETESP` no se descuenta. Reformulación propuesta para Juan: «Para
  comparar con la venta tomamos, en cada partida, el ámbito CERTIFICACION a origen del último cierre con
  los coeficientes de su contrato ("ImpOri + coe"). ¿Es esa la cifra que usáis vosotros como
  "certificado", o la de las certificaciones emitidas? ¿Y la retención del 5 % se descuenta?»
- **F-175**: confirmado por Juan («la venta, siempre Importe Origen»). F-160 solo lo cita (D7).

### 8.7 Qué cambia en la spec

Nuevo: `ventas.contraste_partida` (sustituye a `produccion_partida`), `ventas.v_cobertura_coeficientes`
(sustituye a `v_cobertura_produccion`), `fn_coeficiente_certificacion` y `fn_cuadre_documentos`.
Retirado: `fn_clase_produccion`, `producido_homogeneo` y las clases NO_DECIDIBLE*, el coeficiente del
master, el ámbito 13, `es_principal` y la tarea de esperar a Juan. Decisiones: D1-D5, D8, D10-D14
nuevas o cambiadas (marcadas «N» en `design.md` §9); D6, D7 y D9 se mantienen.
