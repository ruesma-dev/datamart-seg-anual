<!-- progress/spec_F-177.md -->
# F-177 · Notas del spec-author (2026-12-25)

Spec: `specs/F-177-prev-imput-no-pendiente/`. Rama `feature/F-177-prev-imput-no-pendiente`, worktree
`.claude/worktrees/f177`, desde `main` `8c17212`. No se ha tocado código ni `harness/features.json`.

## Cómo se midió

Azure, SOLO LECTURA, MCP `bbdd-ruesma-azure`, 2026-12-25 (entre las 13:30 y las 15:00 UTC),
diccionario publicado v94 (05:47 UTC), sobre la nocturna del 25. Solo agregados. `contexto_bbdd()` y
`describir_tabla()` antes de cada objeto. Las tablas por posición, por clase y obra a obra se
volvieron a medir a las 15:30 UTC antes de escribirlas aquí.

**`raw` no se puede leer por el MCP** («`raw` no se consulta desde el MCP»). No se buscó otra vía.
No ha hecho falta: `compras.albaranes.referencia_proveedor` es `raw.dca.entref`, y
`compras.albaran_lineas.importe_pendiente_facturar` lleva la misma fórmula que `tesoreria/09`.
Prueba: la réplica de `tesoreria.albaranes_pendientes_neto` hecha desde `compras` da EXACTAMENTE lo
publicado (bruto 65,719; sobrefacturado 55,532; neto 10,256; paso 7 de la receta 9,491 M€). No
queda ninguna consulta pendiente sobre `raw`.

Las dos piezas que se repiten en todas las consultas:

```sql
-- la clase (la de D1-a del design)
CASE WHEN upper(a.referencia_proveedor) LIKE '%IMPU%' THEN 'REIMPUTACION'
     WHEN upper(a.referencia_proveedor) LIKE '%PREV%' THEN 'PREVISION' ELSE 'NORMAL' END
-- el FIFO de tesoreria/09, con y sin `clase` en la partición (p = importe_pendiente_facturar)
CASE WHEN p > 0 THEN LEAST(p, GREATEST(0, a_comp - (acum - p))) ELSE 0 END   -- compensado
--   a_comp = SUM(GREATEST(-p,0)) OVER (PARTITION BY obra_id, proveedor_id [, clase])
--   acum   = SUM(GREATEST(p,0))  OVER (PARTITION BY obra_id, proveedor_id [, clase] ORDER BY fecha NULLS FIRST, linea_id)
-- universo de la receta: obra_id IN (SELECT obra_id FROM tesoreria.devengo_corte_obra WHERE concepto='COSTE'),
-- a.serie IN ('AC','PROF'), p <> 0, abs(importe) < 1e8, abs(p) < 1e8
```

### La réplica por clase (la consulta de la huella «después», T17)

Validada el 2026-12-25 a las 15:20 UTC: NORMAL 3.994 líneas / 5,063 M€; PREVISION 29.775 / 5,188;
REIMPUTACION 3.193 / 0,033. Quitando `clase` de las dos particiones da lo publicado hoy (10,256).

```sql
WITH lin AS (
  SELECT l.obra_id, a.proveedor_id, l.linea_id, a.fecha,
         CASE WHEN upper(a.referencia_proveedor) LIKE '%IMPU%' THEN 'REIMPUTACION'
              WHEN upper(a.referencia_proveedor) LIKE '%PREV%' THEN 'PREVISION' ELSE 'NORMAL' END AS clase,
         l.importe_pendiente_facturar AS p
  FROM compras.albaran_lineas l
  JOIN compras.albaranes a ON a.albaran_id = l.albaran_id
  WHERE a.serie IN ('AC','PROF')
    AND l.obra_id IN (SELECT obra_id FROM tesoreria.devengo_corte_obra WHERE concepto = 'COSTE')
    AND l.importe_pendiente_facturar <> 0
    AND abs(l.importe) < 1e8 AND abs(l.importe_pendiente_facturar) < 1e8
), f AS (
  SELECT clase, p,
         CASE WHEN proveedor_id IS NULL THEN 0
              ELSE SUM(GREATEST(-p, 0)) OVER (PARTITION BY obra_id, proveedor_id, clase) END AS a_comp,
         SUM(GREATEST(p, 0)) OVER (PARTITION BY obra_id, proveedor_id, clase
                                   ORDER BY fecha NULLS FIRST, linea_id) AS acum
  FROM lin
)
SELECT clase, count(*) AS lineas,
       round(sum(CASE WHEN p > 0 THEN p - LEAST(p, GREATEST(0, a_comp - (acum - p))) ELSE 0 END) / 1e6, 3) AS neto_meur
FROM f GROUP BY clase ORDER BY clase;
```

Tras F-177 la misma consulta vale cambiando el `CASE` por `a.clase_albaran`.

## 1. La marca (pregunta 1)

`compras.albaranes`, `abs(importe_neto) < 1e8`, por `upper(btrim(referencia_proveedor))`:

| Referencia | Albaranes | Negativos | Neto M€ (+ / −) | Facturados |
|---|---:|---:|---:|---:|
| Empieza por PREV (ALBARAN / PROFORMA) | 46.817 / 217 | 12.877 / 69 | 52,14 (+216,34 / −164,20) / 0,50 | 17.570 / 47 |
| PREV en medio (todas ALBARAN) | 3.841 | 2.746 | −19,23 (+27,58 / −46,81) | 105 |
| Empieza por IMPU (ALBARAN / PROFORMA) | 3.298 / 8 | 146 / 0 | 0,03 | 1 en toda la clase |
| IMPU en medio (21 ALBARAN + 1 PROFORMA) | 22 | 4 | 0,00 | — |
| PREV e IMPU a la vez | 3 | 2 | 0,00 | — |
| Resto (ALBARAN / PROFORMA / NOTA / OTRO) | 264.492 / 2.951 / 278 / 1 | — | 642,48 / 42,90 / −0,82 / 0,01 | — |

**Qué son los PREV en medio (resuelto con el dato).** Su prefijo (dígitos enmascarados):

- `XX`, `XXX` (con o sin espacio o guion): 2.038 albaranes, 1.020 negativos, −0,65 M€. Es el prefijo
  que el término 26 cita («XXPREV», «XXX PREV»).
- `ANUL…`, `ANULAC…`, `NUL…`, `AB_`, `ABONO…`: 1.754 albaranes, casi todos negativos, −18,58 M€: las
  ANULACIONES de previsión.
- Otros 49 (5.021,92 € netos): un número de documento o un paréntesis delante de PREV.

**Las anulaciones emparejan** (líneas de AC/PROF con PREV y sin IMPU, importe ≠ 0): 82.327 líneas
negativas (−235,30 M€) y 169.245 positivas (+268,71). **77.517 negativas (94,2 %; 226,56 M€, el
96,3 %) tienen una positiva del mismo proveedor, obra, partida e importe** (`GROUP BY obra_id,
proveedor_id, partida_id, abs(importe)`, `LEAST(n_neg, n_pos)`). Sin pareja: 4.810 (8,74 M€). Solo
8.271 negativas llevan ANUL/AB delante: la mayoría de las anulaciones repite la misma referencia
PREV en negativo. Coincide con el glosario («se van anulando en los cierres y se crean otras
nuevas») y con `azure-apps/sigrid_conocimiento/compras.yaml`, regla `S-COM-PROFORMA-ES-ALBARAN` (de
sigrid-api, 2026-12-02): «provisiones de coste del cierre (y su anulación negativa al mes siguiente)».

**Variantes y falsos positivos.** Lo que sigue a PREV: nada o un separador 32.967; `PREVMAQ` 5.168;
`PREVISION` 3.098 (+ `PREVISIÓN` 87, `PREVISIONES` 6); `PREVALQ` 1.997; `PREVRUESMA` 1.763;
`PREVVEH` 1.731; `PREVCAS` 1.023; y cientos de colas pegadas (agua, luz, grúa…). PREV es un prefijo
que se pega a cualquier cosa: la marca es «contiene PREV».

- `PREVEN…` (prevención, preventivo) en la REFERENCIA: 1 albarán, 50 €. Es el único falso positivo
  posible hoy, y no se puede distinguir de «PREV + ENCOFRADO».
- En la DESCRIPCIÓN (`con.res`) sin marca en la referencia: 1.338 albaranes, 5,22 M€; 935 son
  «preventivo», «prevención» o una razón social que empieza por PREVEN: la descripción NO sirve de
  marca. Con «PREVISION» en la descripción y sin PREV en la referencia: 307 albaranes, 0,008 M€.
- En el código del albarán: 0.
- IMPU: `IMPUT` 2.390, `IMPUTAC` 608, `IMPUTACION` 207 y erratas (`IMPUNT`, `IMPUC`, `IMPUPT`).
  Ningún `IMPUES…`. En la descripción sin la referencia: 10 albaranes.

Por clase (AC y PROF): PREVISION 50.875 albaranes (17.722 `FAC`, 29.369 `CON`, 3.784 `PDT`/`COM`;
24.629 con contrato; retención de garantía neta 0,269 M€; IVA 4,92 M€); REIMPUTACION 3.331 (1 `FAC`;
garantía 0,010); NORMAL 267.627 (garantía 21,377).

## 2. El pendiente de `compras` (pregunta 2)

`compras.v_pbi_albaranes_sin_facturar` (con `abs(...) < 1e8`): **300,90 M€ en 129.009 líneas**.

| Clase | Líneas | Albaranes | Pendiente M€ | De antes de 2026-06 |
|---|---:|---:|---:|---:|
| NORMAL (ALBARAN + PROFORMA) | 17.272 + 909 | 6.202 + 114 | 25,41 + 2,43 = **27,84** | 18,55 |
| PREVISION | 94.235 + 451 | 18.571 + 106 | 240,23 + 1,46 = **241,69** | 200,03 |
| REIMPUTACION | 16.078 + 64 | 3.149 + 8 | 31,30 + 0,07 = **31,37** | 28,11 |

Todas las líneas de AC/PROF, con signo (M€): NORMAL +27,84 / −17,99 = 9,84; PREVISION +241,69 /
−229,07 = **12,62**; REIMPUTACION +31,37 / −31,32 = 0,05. Neto por (obra, proveedor) con suelo 0:
NORMAL 11,469 (878 pares; residuo −1,626 en 365); **PREVISION 13,498 (876 pares; −0,882 en 139)**;
REIMPUTACION 1,013 (337) y −0,959 (278).

`compras.v_pbi_contrato_consumo.importe_albaranado_sin_facturar` (suma con signo, sin filtrar tipo):
NORMAL 8,201 M€ (13.984 contratos), PREVISION **3,657** (4.007), REIMPUTACION −0,049 (1.267). Lo
albaranado del contrato lleva 17,69 M€ de PREV: es coste incurrido y no cambia.

Invariantes de hoy (para la huella): `compras.albaranes` 322.112 filas; `compras.albaran_lineas`
1.207.877; `compras.fact_compras_linea` (importe, `abs < 1e8`): ALBARAN 675.543.282,78; PROFORMA
43.395.174,28; FACTURA 877.448.198,41; CONTRATO 728.662.533,36; NOTA −818.337,67.

## 3. La caja (preguntas 3 y 4)

Las 21 obras con filas (22 en `devengo_corte_obra`), M€. «Paso 7» = no `tras_cierre` y ≤ 6 meses (H27):

| Clase de la línea | Bruto | Negativo | Neto hoy (FIFO conjunto) | Neto con FIFO por clase | Paso 7 hoy | Paso 7 por clase |
|---|---:|---:|---:|---:|---:|---:|
| NORMAL | 6,636 | 1,619 | 4,817 | **5,063** | 4,132 | **4,303** |
| PREVISION | 54,050 | 48,896 | 5,102 | **5,188** | 5,058 | **5,159** |
| REIMPUTACION | 5,033 | 5,017 | 0,337 | 0,033 | 0,301 | 0,010 |
| Total | 65,719 | 55,532 | **10,256** | 10,283 | **9,491** | 9,472 |

- **El orden respecto al FIFO**: sacar PREV e IMPUT ANTES deja 5,063 M€ de albaranes; quitarlos
  DESPUÉS de un FIFO conjunto, 4,817 (−0,246): las anulaciones de previsión y las líneas negativas
  de las reimputaciones siguen compensando albaranes reales. En el paso 7: 4,303 frente a 4,132.
- **Antigüedad de la previsión viva** (FIFO solo de PREV, por (obra, proveedor)): en la receta,
  dic-2026 0,012; **nov-2026 5,110**; sep-oct 0,035; jun-ago 0,011; ene-may 0,018; 2025 0,003; antes
  0,000. Fuera de la receta: dic 0,107; nov 0,592; sep-oct 0,076; jun-ago 0,320; ene-may 0,100;
  2025 0,081; **antes de 2025, 7,036 M€ en 370 obras** (14.013 líneas): previsiones que nadie anuló.
- **La previsión está en lo ejecutado del cierre** (obra 0696, cierre de noviembre, por partida,
  documentos hasta el 30-11): incurrido (`total_incurrido`) 34,107 M€; facturas 28,598; albaranes
  normales pendientes 0,054; PREV pendiente 1,758; IMPUT 0,110. De las 372 partidas con previsión
  viva, **303 cuadran al euro con la previsión dentro (1,404 M€) y 1 sin ella**. `07_devengo_pendiente`
  descuenta `importe_mes` REAL: la previsión viva ya no es devengo pendiente.

Por obra, k€ (cierre = `mes_ultimo_cierre`):

| Obra | Cierre | Neto hoy | Paso 7 hoy | Albaranes (por clase) | Paso 7 albaranes | Previsión viva | Paso 7 previsión |
|---|---|---:|---:|---:|---:|---:|---:|
| 1-0696 | 2026-12 | 2.377,8 | 2.376,2 | 594,9 | 593,0 | **1.781,9** | 1.781,4 |
| 1-0713 | 2026-12 | 1.733,0 | 1.731,5 | 735,3 | 735,2 | 994,9 | 994,9 |
| 1-0704 | 2026-12 | 1.195,1 | 1.187,8 | 399,0 | 397,3 | 789,2 | 789,2 |
| 1-0686 | 2026-11 | 1.148,0 | 862,0 | 529,9 | 229,3 | 617,9 | 612,0 |
| 1-0678 | 2026-12 | 561,6 | 561,4 | 571,7 | 558,9 | 4,6 | 4,6 |
| 1-0692 | 2026-11 | 461,3 | 252,6 | 283,0 | 92,4 | 162,1 | 157,3 |
| 1-0697 | 2026-11 | 393,2 | 245,6 | 181,9 | 33,8 | 211,2 | 211,2 |
| 1-0726 | 2026-12 | 377,6 | 377,6 | 374,3 | 374,3 | 3,3 | 3,3 |
| 1-0710 | 2026-12 | 364,8 | 364,8 | 334,7 | 334,7 | 30,1 | 30,1 |
| 1-0727 | 2026-12 | 301,1 | 301,1 | 214,4 | 214,4 | 86,7 | 86,7 |
| 1-0707 | 2026-12 | 290,9 | 289,5 | 287,3 | 286,3 | 1,8 | 1,4 |
| 1-0719 | 2026-12 | 277,9 | 277,9 | 34,5 | 34,5 | 243,4 | 243,4 |
| 1-0724 | 2026-11 | 173,6 | 171,9 | 32,7 | 31,0 | 140,5 | 140,5 |
| 1-0723 | 2026-12 | 163,6 | 163,6 | 163,6 | 163,6 | 0,0 | 0,0 |
| 1-0702 | 2026-12 | 150,7 | 150,2 | 129,1 | 128,5 | 21,6 | 21,6 |
| 1-0720 | 2026-11 | 135,3 | 43,8 | 89,4 | 0,2 | 44,3 | 41,9 |
| 1-0711 | 2026-12 | 103,2 | 102,3 | 71,5 | 71,5 | 30,8 | 30,8 |
| 1-0694, 1-0693, 1-0608, 1-0690 | — | 47,1 | 31,7 | 35,7 | 23,7 | 23,4 | 8,5 |

## 4. Las reimputaciones que no suman cero (pregunta 5)

3.331 albaranes con IMPU; **333 no suman cero** (eran 329 el 16-12): neto +33,4 k€, Σ |importe|
1.812,6 k€. 237 albaranes IMPUT tienen líneas en VARIAS obras: mueven coste de una obra a otra, así
que por (obra, proveedor) no netean aunque el albarán sume cero (1,013 y −0,959 M€).

## 5. Otros consumidores (pregunta 6)

- `retenciones/`: ningún SQL lee albaranes. Sin cambio.
- `compras.v_pbi_partida_coste` y `v_pbi_proveedor_obra`: lo albaranado es incurrido documental y
  lleva las previsiones (netas de sus anulaciones). No se tocan.
- `main.py`: `inspect-albaranes-sin-facturar` lee la vista; `inspect-contrato-consumo`, la otra.
- `mcp-bbdd`: sin esquema nuevo no hay que tocar su `config.yaml`; cachea el diccionario hasta
  `estado_servidor()` o reinicio.
- Power BI: desde el repositorio solo se ve que las `v_pbi_*` son las vistas pensadas para él
  (`README_COMPRAS_C1_C2.md`); no consta qué informes leen `v_pbi_albaranes_sin_facturar`.
- `azure-apps/datamart_seg_anual.md`: nombra la vista (l. 351), la tabla de tesorería (l. 1020 y
  1073-1079) y «30 hipótesis» (l. 1024 y 1103).
- `azure-apps/sigrid_conocimiento/compras.yaml` (dueño: sigrid-api): su regla dice excluir `PREV%` e
  `IMPUT%` por PREFIJO. Se queda corta en 3.841 + 22 albaranes. No es nuestro documento: se avisa.

## Hallazgos fuera del alcance

1. **El «último cierre» de la caja es el mes abierto**: 13 de las 22 obras tienen `mes_ultimo_cierre`
   = 2026-12. En la 0696 el real de diciembre es **−246.775,04 €** (se han anulado previsiones de
   noviembre y aún no han entrado sus documentos). El devengo pendiente descuenta ese mes a medias
   y `tras_cierre` da por cerrado diciembre. No lo cambia F-177; merece su propia feature.
2. **7,04 M€ de previsiones vivas anteriores a 2025 en 370 obras**: nunca se anularon. Con la vista
   nueva (`compras.v_previsiones_vivas`) Control de Costes las puede revisar.
3. La regla de `sigrid_conocimiento` citada arriba, para su dueño.
4. 17.722 albaranes PREV están FACTURADOS: la previsión se factura a veces en vez de anularse. No
   afecta al pendiente (su pendiente es 0); siguen siendo `clase_albaran = 'PREVISION'`.

## Lo que no he podido comprobar

- Qué informes de Power BI usan la vista, y si alguno suma su total.
- Si una previsión viva del último cierre acaba SIEMPRE en un pago (pregunta 2 del borrador).
- `bash harness/init.sh` no se ha ejecutado: el worktree no tiene `.env` (memoria «La puerta
  completa, fuera del worktree»). Este trabajo solo añade specs y este fichero.

## Preguntas a Juan Romero (BORRADOR para el humano, sin enviar)

> Asunto: Datamart · las previsiones y las reimputaciones dejan de contar como pendiente de facturar
>
> Juan, siguiendo tu glosario (términos 4, 26 y 34) vamos a sacar del «pendiente de facturar» los
> albaranes de previsión y de reimputación. Te cuento cómo queda y te pido cinco confirmaciones.
>
> **Qué cambia.** Hoy el listado de albaranes sin facturar suma 300,9 M€; 241,7 son previsiones y
> 31,4 reimputaciones. Quedará en 27,8 M€. El coste incurrido no cambia: las previsiones siguen
> contando como coste.
>
> 1. **La marca.** Tomamos como previsión todo albarán cuya referencia CONTIENE «PREV» (también
>    XXPREV, ANULACPREV, ABONO PREV…) y como reimputación el que contiene «IMPU». ¿Correcto? ¿Qué
>    indica el prefijo XX / XXX (2.038 albaranes)?
> 2. **La caja.** Una previsión del último cierre que sigue sin anular (5,2 M€ en las obras vivas;
>    1,78 M€ en la 0696) es coste ya contado en el cierre, sin factura y sin pagar. Proponemos que la
>    caja la siga contando como un pago futuro, aparte de los albaranes. ¿Es así, o preferís no verla?
> 3. **Previsiones antiguas.** Hay 7,0 M€ de previsiones anteriores a 2025 sin anular, en 370 obras.
>    Os dejamos un listado por obra y proveedor. ¿Las revisáis?
> 4. **Reimputaciones que no suman cero.** Son 333 albaranes (+33.400 € netos). Las dejamos fuera del
>    pendiente igual que las demás y os damos el listado. ¿De acuerdo?
> 5. **Dos detalles.** 307 albaranes dicen «PREVISION» solo en la descripción, no en la referencia
>    (8.000 €): no los tratamos como previsión. Y 17.722 albaranes PREV están facturados: ¿es normal
>    que la previsión se facture en vez de anularse?
