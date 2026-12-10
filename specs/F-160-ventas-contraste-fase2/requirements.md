<!-- specs/F-160-ventas-contraste-fase2/requirements.md -->
# F-160 · Requisitos · Contraste producido / certificado / facturado de todas las obras y lo certificado fuera de coeficiente

Origen: D1 = A de F-040 (humano, 2026-11-07). Rehecha el 2026-12-10 por decisión del humano (D1
partida a partida). Medido en solo lectura sobre el lote `20261210T000023Z-f66bc7`:
`progress/spec_F-160.md` (cifras) y `design.md` §6 (resumen).

**El criterio de Juan Romero NO consta por escrito.** Lo escrito (`docs/referencia/06_*` y `08_*`,
término 16): órdenes de cambio y contradictorios «van con coeficientes diferentes», unas unidades
llevan unos, otras otros y otras ninguno (ICIO), y en las obras PEM el ámbito «Certificación PEC»
permite «comparar homogéneamente con el avance de venta». Por eso D1 y D4 son PROVISIONALES y la
pregunta para Juan está en `progress/spec_F-160.md` §7. Sin su respuesta escrita en
`docs/referencia/`, la feature no pasa a `done` (acceptance 1).

**Lo medido que manda el diseño** (D1): si la venta producida YA lleva el coeficiente depende de la
obra y de la partida. En casi todas las PEM el precio del ámbito 7 (VENTA) es el del 13 (CERTIFICACIÓN
PEC) y el del 5 (CERTIFICACIÓN) por el coeficiente; en la 0678, la 0680 y la 0721, el del 5 (y
certifican casi sin coeficientes: 1,007, 1,001 y 1,026). El coeficiente no es único (1,19; 1,26;
1,238…) y cambia por partida. Por eso se decide PARTIDA A PARTIDA y lo no decidible se declara.

Fuera: publicar la certificación por partida y su cuadre con los documentos (F-076, D8); arreglar el
coeficiente doble de la caja (F-175, D7); los expedientes y el contrato como objeto (F-099); la
retención y el cobro (F-104); cambiar `sql/tesoreria`, `sql/stg`, `sql/mart` o la ingesta.

## La producción homogénea, partida a partida

R1. El sistema debe publicar `ventas.produccion_partida` con UNA fila por (`obra_id`, `partida_id`)
con venta REAL en `mart.fact_seguimiento_mensual` (`concepto` VENTA, `tipo_dato` REAL):
`producido_origen` (Σ `importe_mes`, sin coeficiente), `contrato_id` (`raw.obrparpar.ctride`, 0 es
NULL), `mes_ultimo_cierre` de la obra, y `precio_venta`, `precio_certificacion` y
`precio_certificacion_pec`: el `precio` de `stg.presupuesto` de los ámbitos 7, 5 y 13 en la ÚLTIMA fase
en que la partida tiene fila (NULL si no la tiene). (capa: sandbox)

R2. `coeficiente_partida` y `fuente_coeficiente` deben salir, por este orden (D11): del contrato de la
partida (`coeficiente_contrato` de `tesoreria.condiciones_contrato_cliente`, CONTRATO); si no,
`importe_oficial` / `importe` de la partida en la última versión del master 9 de `stg.presupuesto`,
solo si son distintos (MASTER_CERT); si no, lo mismo del 11 (MASTER_VENTA); si no, NULL y SIN. Es el
orden de F-150. Redondeo a 6 decimales. (capa: unit + sandbox)

R3. `clase_produccion` debe salir SOLO de `ventas.fn_clase_produccion(precio_venta, precio_certificacion,
precio_certificacion_pec, coeficiente_partida)`, con «igual» a menos del 0,5 % y «coeficiente 1» a
menos de 0,0005, y valer, en este orden: NEUTRA (venta = certificación, PEC NULL o = certificación,
coeficiente NULL o 1: no hay nada que aplicar); CON_COEF_PEC (PEC ≠ certificación y venta = PEC);
SIN_COEF_PEC (PEC ≠ certificación y venta = certificación); CON_COEF_CONTRATO (PEC NULL o =
certificación, coeficiente ≠ 1 y venta = certificación × coeficiente); SIN_COEF_CONTRATO (PEC NULL o =
certificación, coeficiente ≠ 1 y venta = certificación); NO_DECIDIBLE_SIN_CERTIFICACION (sin precio de
certificación); NO_DECIDIBLE_SIN_COEFICIENTE (sin coeficiente y venta ≠ certificación); NO_DECIDIBLE
(el resto: las fuentes no casan). El PEC solo decide cuando difiere de la certificación. Es el único
punto de D1. (capa: unit + sandbox)

R4. `producido_homogeneo` debe ser `producido_origen` en NEUTRA y CON_COEF_*; `producido_origen` ×
(`precio_certificacion_pec` / `precio_certificacion`) en SIN_COEF_PEC; `producido_origen` ×
`coeficiente_partida` en SIN_COEF_CONTRATO; y NULL en NO_DECIDIBLE_*, cuyo importe va a
`producido_no_decidible`. Nunca se adivina un coeficiente. (capa: unit + sandbox)

## El contraste por contrato

R5. El sistema debe publicar `ventas.contraste_contrato` con UNA fila por (`obra_id`, `contrato_id`)
del universo de D9: los pares con certificaciones que `cuenta` en `ventas.certificaciones` y los pares
de `ventas.produccion_partida`. `contrato_id` NULL es una clave válida y no se repite. (capa: sandbox)

R6. Por fila, de `produccion_partida`: `producido_origen`, `producido_homogeneo_origen` (Σ de los no
NULL) y `producido_no_decidible_origen`. (capa: sandbox)

R7. El certificado, solo de certificaciones que `cuenta`, en columnas que no se solapan:
`certificado_a_cuenta_origen`, `certificado_coeficientes_origen` (Σ `importe_coeficientes`),
`certificado_origen` (la suma de las dos) y `retencion_retesp_origen`, aparte; `base` no interviene
(D2). `certificado_origen_al_cierre` suma solo las de `mes` <= `mes_ultimo_cierre`, NULL si la obra no
tiene venta REAL (D3). (capa: sandbox)

R8. `facturado_origen` = Σ `base` de `ventas.facturas` de la obra y el contrato, anuladas y
rectificativas incluidas (el criterio de F-040); sin contrato, a la fila de `contrato_id` NULL. (capa: sandbox)

R9. `modalidad` = PEM si alguna certificación que cuenta del contrato lleva un recargo `COEF_RECGG` o
`COEF_RECBI`; PEC si tiene certificaciones y ninguna lo lleva; SIN_CERTIFICACIONES si no. Los códigos
viven en el dominio y en el SQL que los copia. (capa: unit + sandbox)

R10. `es_principal` = VERDADERO en una sola fila por obra con certificaciones: la de mayor
`certificado_origen`, ante empate la de menor `contrato_id` (NULL la última) (D5). (capa: unit + sandbox)

R11. `clase_coeficiente` sale SOLO de `ventas.fn_clase_coeficiente` con el `coeficiente_contrato` de la
fila y el de la principal y vale, en este orden: PRINCIPAL; SIN_CONTRATO; FUERA_COEF_DISTINTO (los dos
con coeficiente y difieren en más de 0,0005); DENTRO; FUERA_SIN_COEF (la fila sin él y la principal
con él); NO_CLASIFICABLE (ninguno lo tiene). Sin certificaciones en la obra, NO_CLASIFICABLE. Único
punto de D4. (capa: unit + sandbox)

R12. `pista_nombre` sale SOLO de `ventas.fn_pista_contrato` sobre el nombre del contrato:
REVISION_PRECIOS, CONTRADICTORIOS, ORDEN_CAMBIO o SIN_COEFICIENTES, por ese orden, o NULL. Es
informativa: ninguna suma, clase ni guarda la usa. (capa: unit + sandbox)

R13. La fila publica también `codigo_obra`, `codigo_contrato`, `contrato_nombre`,
`coeficiente_contrato`, `mes_ultimo_cierre`, `ultimo_mes_certificado` y dos diferencias CON SIGNO:
`pendiente_certificar` = `producido_homogeneo_origen` − `certificado_origen_al_cierre` (NULL si este es
NULL) y `certificado_sin_facturar` = `certificado_origen` − `facturado_origen`. (capa: sandbox)

## El contraste por obra y su cobertura

R14. `ventas.contraste_obra`: UNA fila por obra del universo de R5 con las sumas de sus filas de
`contraste_contrato` y `num_contratos`; `modalidad` (PEM, PEC, MIXTA o SIN_CERTIFICACIONES);
`cobertura` (AMBOS, SOLO_PRODUCCION o SOLO_CERTIFICADO, por PRESENCIA); `certificado_fuera_coeficiente`
(clases FUERA_*) y `certificado_no_clasificable` (NO_CLASIFICABLE y SIN_CONTRATO). (capa: unit + sandbox)

R15. `ventas.v_cobertura_contraste`: una fila por (`cobertura`, `modalidad`) con el número de obras y
las sumas de producido, homogéneo, no decidible, certificado, al cierre y facturado; y
`ventas.v_cobertura_produccion`: una fila por (`clase_produccion`, `fuente_coeficiente`) con partidas,
obras y las sumas de `producido_origen` y `producido_homogeneo`. (capa: sandbox)

## Construcción, guardas y frontera

R16. CUANDO corre `build_ventas`, el sistema debe construir las cinco en el sub-paso `contraste`
(`06c_contraste.sql`), tras `retencion_cliente` y antes de `guardas`, contando filas de
`ventas.contraste_obra`; `depends_on` sigue siendo `["ingest_raw"]`. (capa: unit)

R17. SI falta `mart.fact_seguimiento_mensual`, `stg.presupuesto`, `raw.obrparpar`, `raw.obrctr` o
`tesoreria.condiciones_contrato_cliente`, ENTONCES el sub-paso falla con su nombre ANTES de borrar
nada. (capa: unit + sandbox)

R18. SI la suma por obra de `contraste_contrato` no iguala `contraste_obra` al céntimo, o Σ
`producido_origen` de `produccion_partida` difiere de la venta REAL de `mart`, o en una partida
homogéneo + no decidible no es el producido (con su coeficiente), o Σ `certificado_origen` difiere de
Σ (`importe_a_cuenta` + `importe_coeficientes`) de las que cuentan, ENTONCES `07_guardas.sql` tumba el
paso con el recuento. (capa: sandbox)

R19. Ninguna publica una columna personal: la guarda de `ventas` (R24 de F-040) las recorre sin
cambio de lista. (capa: sandbox)

R20. El sistema NO debe cambiar `sql/tesoreria/`, `sql/stg/`, `sql/mart/`, `ventas/03_certificaciones.sql`
ni `ventas/05_vistas.sql` (D6): un test sobre el diff contra `main` lo vigila. (capa: unit)

R21. Las tres funciones (R3, R11, R12) están en `ventas/00_setup.sql` con los literales del oráculo
`etl_sigrid/domain/ventas_contraste.py`, sin imports de infraestructura; un test compara literales,
tolerancias y orden. (capa: unit)

## Diccionario y documentación

R22. Fichas completas de las cinco, que digan que `clase_produccion` y `clase_coeficiente` son
PROVISIONALES a falta del criterio de Control de Costes; la de `ventas.v_contraste_certificado_obra`
avisa de que su venta reaplica el coeficiente donde la producción ya lo lleva y remite a
`ventas.contraste_obra` y a F-175. (capa: unit)

R23. `R-VENTA-COEFICIENTES` dice que restar `producido_homogeneo` de `certificado_origen` es homogéneo y
que `producido_origen` no lo es; `R-VENTAS-TRES-CIFRAS`, que `base` va neta del `RETESP`. `version`
sube y el presupuesto de F-147 se respeta o se sube con su motivo. (capa: unit)

R24. `docs/ARCHITECTURE.md`, el mapa de `CLAUDE.md` y `azure-apps/datamart_seg_anual.md` nombran las
cinco. (capa: unit)

R25. CUANDO se despliegue, las coberturas de `design.md` §6 se reproducen a ±1 % (con los datos de esa
noche) y el sub-paso `contraste` tarda menos de 4 minutos. (capa: MANUAL)
