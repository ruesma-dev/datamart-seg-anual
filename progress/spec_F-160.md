<!-- progress/spec_F-160.md -->
# F-160 · Mediciones del spec-author (solo lectura) y pregunta para Control de Costes

Spec-author, 2026-12-10, 09:00-10:30 UTC (fuera de la ventana 00:00-05:00). Todo en SOLO LECTURA contra
el datamart de Azure, con `PostgresClient.filas_solo_lectura` (transacción `READ ONLY`) y
`_bootstrap_done = True`, desde el checkout principal y su `.env` sin tocar ningún fichero suyo. Los
scripts (`q.py` y `m1.sql` a `m14.sql`) viven en el scratchpad de la sesión, fuera del repositorio.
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

## 3. La producción ya va a precio con coeficientes en las obras PEM (D1)

`stg.presupuesto` guarda A ORIGEN por fase (la suma de fases no sirve: 7.620 M€ en el ámbito 5). Precio
de la MISMA partida en fase 0, mediana por obra:

| Obras | precio 7 / precio 5 | precio 7 / precio 13 | precio 13 / precio 5 |
|---|---|---|---|
| 41 PEM con ámbito 13 | = coeficiente en 36 (1,19; 0702 1,26; 0676-B 1,238); 1,000 en 0678, 0680, 0721 | 1,000 en 39 (0654 y 0657 no) | = coeficiente |
| 23 PEC recientes | 1,000 en 17.360 de 18.089 partidas | — | — |

Master: en 11 obras miradas (0672, 0677, 0678, 0686, 0695, 0696, 0700, 0702, 0704, 0721, 0724) el precio
del 11 = el del 7 y el del 9 = el del 5; `importe_oficial / importe` del 11 = 1,19 (0702 1,2574) en las
PEM y 1,0000 en las PEC. O sea, la venta de gestión está a precio PEC y el `importe_oficial` del master
aplica el coeficiente una segunda vez.

Ejemplos (k€): 0700 producido 5.736, a cuenta + coeficientes 5.736, ámbito 13 5.736, ámbito 5 4.820.
0696 producido 31.024, certificado con coeficientes 31.241, F-150 «con coeficientes» 36.818. 0724
producido 1.246, ámbito 13 1.260.

En el ámbito 5 (última fase con importe): = a cuenta de los documentos `cer` en 228 de 255 obras PEC y
39 de 56 PEM. El 13 está en 43 obras e incompleto: 173,04 M€ frente a 200,68 de certificado con
coeficientes; iguala lo certificado (±2 %) en 22 y la producción en 24. El ámbito 14 (CERTIFICACION
REVISION PRECIOS) solo en la 0628 (1,36 M€ a origen) y la 0644 (10,85 M€); el 15 en una obra.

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
- **F-150**: `tesoreria.devengo_pendiente_partida` VENTA de fuente CONTRATO: pendiente 42,02 M€ →
  con coeficientes 50,34 (+8,32, 9 obras); MASTER_CERT y MASTER_VENTA sin diferencia. Corte: producido
  141,32 M€ → 155,56 «con coeficientes» (+14,24); hueco publicado 20,76 M€.
- **Ventana**: la pasada por la venta REAL de `mart` agrupada por partida tarda 54-56 s; las sumas de
  `ventas` < 1 s; las de `stg.presupuesto` por ámbito, ~60 s (por eso D8). Nocturna del 10-12: fin a
  las 05:11 UTC.

## 7. Pregunta para Juan Romero (borrador; la envía el líder si lo decide el humano)

> Asunto: Datamart · contraste de lo producido con lo certificado: cuatro dudas
>
> Juan, estamos extendiendo a todas las obras el contraste entre producción, certificación y
> facturación. Antes de publicarlo necesitamos tu criterio en cuatro puntos:
>
> 1. **Producción y coeficientes.** En las obras que certifican en PEM (con GG y BI como recargos aparte,
>    como la 0700, la 0696 o la 0724), el precio de cada partida en el ámbito VENTA (y en el master de
>    venta) es 1,19 veces el del ámbito CERTIFICACIÓN e igual al de CERTIFICACIÓN PEC. En la 0700: venta
>    a origen 5,74 M€, certificado con coeficientes 5,74 M€, ámbito CERTIFICACIÓN 4,82 M€. ¿Confirmas que
>    la venta ya va a precio con coeficientes y que se compara tal cual con lo certificado con
>    coeficientes, sin volver a aplicarlos? (Si es así, la caja de las obras con coeficientes en el
>    contrato los está aplicando dos veces.)
> 2. **Fuera de coeficiente.** Sigrid no marca ninguna línea como revisión de precios, contradictorio u
>    orden de cambio. Lo que proponemos: comparar cada contrato de venta con el principal de su obra; si
>    su coeficiente es distinto, o no tiene y el principal sí, es «fuera de coeficiente» (4,7 M€ en 3 + 14
>    obras); en las obras que certifican con el coeficiente dentro del precio (109 obras, 53 M€ de
>    contratos no principales) no se puede saber. ¿Es así como lo registráis (un contrato aparte para
>    órdenes de cambio, contradictorios o partidas sin coeficientes)? ¿Hay otro sitio donde se vea?
> 3. **Revisión de precios.** Solo vemos el ámbito «Certificación revisión precios» en la 0628 y la 0644.
>    ¿Se certifica en una certificación o contrato aparte? ¿Cómo la reconocemos en el resto?
> 4. **Lo certificado.** En la cabecera de la certificación, la base va ya descontada la «Retención 5 %
>    garantía (sin iva)» (14,2 M€ en total). Para comparar con la producción tomamos lo certificado SIN
>    descontarla y la retención aparte. ¿Correcto? ¿Y el corte: certificado hasta el mes del último
>    cierre de la obra?
