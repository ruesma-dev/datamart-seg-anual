<!-- specs/F-160-ventas-contraste-fase2/requirements.md -->
# F-160 · Requisitos · Contraste producido / certificado / facturado de todas las obras y lo certificado fuera de coeficiente

Origen: D1 = A de F-040 (humano, 2026-11-07). Medido en solo lectura el 2026-12-10 sobre el lote
nocturno `20261210T000023Z-f66bc7`: `progress/spec_F-160.md` (cifras) y `design.md` §6 (resumen).

**El criterio de Juan Romero NO consta por escrito.** Lo único escrito (`docs/referencia/06_*` y
`08_*`, término 16) dice que órdenes de cambio y contradictorios «van con coeficientes diferentes»,
que unas unidades llevan unos, otras otros y otras ninguno (ICIO), y que en las obras PEM el ámbito
«Certificación PEC» permite «comparar homogéneamente con el avance de venta». Los términos 17
(PEM/PEC), 20 (Producción) y 25 (contradictorios / órdenes de cambio) están pendientes. Por eso D1
(contra qué producción) y D4 (qué es «fuera de coeficiente») son PROVISIONALES y la pregunta para Juan
está redactada en `progress/spec_F-160.md` §7. Sin su respuesta escrita en `docs/referencia/`, la
feature no pasa a `done` (acceptance 1).

**Lo medido que manda el diseño** (D1): en las obras que certifican en PEM (recargos `COEF_RECGG` /
`COEF_RECBI` aparte), el precio de la partida en el ámbito 7 (VENTA) y en el master de venta (11) es
1,19 veces el del ámbito 5 (CERTIFICACIÓN) e IGUAL al del 13 (CERTIFICACIÓN PEC): la producción YA
está a precio con coeficientes. En las 55 obras PEM con producción, producido 217,12 M€ frente a
certificado con coeficientes al mes del cierre 216,94 M€. Multiplicarla otra vez por el coeficiente (lo que hace F-150)
la infla un ~19 %.

Fuera: el contraste por PARTIDA y la publicación de los ámbitos 5 y 13 (F-076, D8); arreglar el
coeficiente de F-150 en la caja (D7, feature aparte); los expedientes y el contrato como objeto (F-099);
la retención y el cobro (`ventas.v_*`, F-104); `sql/tesoreria`, `sql/stg`, `sql/mart` y la ingesta.

## El contraste por contrato

R1. El sistema debe publicar la tabla `ventas.contraste_contrato` con UNA fila por (`obra_id`,
`contrato_id`) del universo de D9: los pares con alguna certificación que `cuenta` en
`ventas.certificaciones` y los pares con venta REAL en `mart.fact_seguimiento_mensual`. `contrato_id`
NULL es una clave válida (partidas o certificaciones sin contrato) y no se repite. (capa: unit + sandbox)

R2. `producido_origen` debe ser la suma de `importe_mes` de `mart.fact_seguimiento_mensual` con
`concepto` = 'VENTA' y `tipo_dato` = 'REAL' de las partidas cuyo contrato es el de la fila
(`raw.obrparpar.ctride`, 0 es NULL), hasta el último mes REAL de la obra, SIN multiplicar por ningún
coeficiente (D1). (capa: sandbox)

R3. El certificado debe salir solo de las certificaciones que `cuenta`, en cuatro columnas que no se
solapan: `certificado_a_cuenta_origen` (Σ `importe_a_cuenta`), `certificado_coeficientes_origen`
(Σ `importe_coeficientes`), `certificado_origen` (la suma de las dos) y `retencion_retesp_origen`
(Σ `retencion_retesp`, aparte). `base` no interviene (D2). (capa: sandbox)

R4. `certificado_origen_al_cierre` debe sumar solo las certificaciones con `mes` <= `mes_ultimo_cierre`
(el último mes REAL de venta de la obra); si la obra no tiene venta REAL, NULL (D3). (capa: sandbox)

R5. `facturado_origen` debe ser la suma de `base` de `ventas.facturas` de la obra y el contrato de la
fila, las anuladas y rectificativas incluidas (el mismo criterio que `ventas.v_contraste_certificado_obra`
de F-040); las facturas sin contrato van a la fila de `contrato_id` NULL. (capa: sandbox)

R6. `modalidad` debe valer PEM si alguna certificación que cuenta del contrato lleva un recargo de
código `COEF_RECGG` o `COEF_RECBI`; PEC si tiene certificaciones que cuentan y ninguna lo lleva; y
SIN_CERTIFICACIONES si no tiene ninguna. Los códigos viven solo en el dominio y en el SQL que los
copia (un test compara). (capa: unit + sandbox)

R7. `es_principal` debe ser VERDADERO en una sola fila por obra con certificaciones: la de mayor
`certificado_origen`, y ante empate la de menor `contrato_id` (NULL la última). Una obra sin
certificaciones no tiene principal (D5). (capa: unit + sandbox)

R8. `clase_coeficiente` debe salir SOLO de `ventas.fn_clase_coeficiente`, con el `coeficiente_contrato`
de `tesoreria.condiciones_contrato_cliente` de la fila y el de la principal, y valer, en este orden:
PRINCIPAL; SIN_CONTRATO; FUERA_COEF_DISTINTO (los dos con coeficiente y difieren en más de 0,0005);
DENTRO (los dos con coeficiente e iguales); FUERA_SIN_COEF (la fila sin coeficiente y la principal
con él); NO_CLASIFICABLE (ninguno de los dos lo tiene: el coeficiente va dentro del precio). En una obra
sin certificaciones, NO_CLASIFICABLE. Es el único punto de D4. (capa: unit + sandbox)

R9. `pista_nombre` debe salir SOLO de `ventas.fn_pista_contrato` sobre el nombre del contrato:
REVISION_PRECIOS, CONTRADICTORIOS, ORDEN_CAMBIO o SIN_COEFICIENTES, por ese orden, o NULL. Es
informativa: ninguna suma, clase ni guarda la usa (D4). (capa: unit + sandbox)

R10. La fila debe publicar también `codigo_obra`, `codigo_contrato`, `contrato_nombre`,
`coeficiente_contrato`, `mes_ultimo_cierre`, `ultimo_mes_certificado` y dos diferencias CON SIGNO,
sin suelo: `pendiente_certificar` = `producido_origen` − `certificado_origen_al_cierre` (NULL si este
es NULL) y `certificado_sin_facturar` = `certificado_origen` − `facturado_origen`. (capa: sandbox)

## El contraste por obra y su cobertura

R11. El sistema debe publicar la tabla `ventas.contraste_obra` con UNA fila por obra del universo de
R1, con las sumas de sus filas de `contraste_contrato` (producido, las cuatro del certificado, al
cierre, facturado y las dos diferencias) y `num_contratos`. (capa: sandbox)

R12. `contraste_obra` debe llevar `modalidad` (PEM, PEC, MIXTA si tiene contratos de las dos, o
SIN_CERTIFICACIONES), `cobertura` (AMBOS, SOLO_PRODUCCION o SOLO_CERTIFICADO, por PRESENCIA de venta
REAL y de certificaciones que cuentan, no por importe), `certificado_fuera_coeficiente` (Σ
`certificado_origen` de las clases FUERA_*) y `certificado_no_clasificable` (Σ de NO_CLASIFICABLE y
SIN_CONTRATO). (capa: unit + sandbox)

R13. El sistema debe publicar la vista `ventas.v_cobertura_contraste`: una fila por (`cobertura`,
`modalidad`) con el número de obras y las sumas de producido, certificado, certificado al cierre y
facturado de `ventas.contraste_obra`. (capa: sandbox)

## Construcción, guardas y frontera

R14. CUANDO corre `build_ventas`, el sistema debe construir las tres en el sub-paso `contraste`
(`06c_contraste.sql`), tras `retencion_cliente` y antes de `guardas`, contando filas de
`ventas.contraste_obra`; `depends_on` sigue siendo `["ingest_raw"]`. (capa: unit)

R15. SI falta `mart.fact_seguimiento_mensual`, `raw.obrparpar` o `tesoreria.condiciones_contrato_cliente`,
ENTONCES el sub-paso debe fallar con el nombre de la fuente ANTES de borrar nada. (capa: unit + sandbox)

R16. SI la suma por obra de `contraste_contrato` no iguala `contraste_obra` al céntimo, o Σ
`certificado_origen` difiere de Σ (`importe_a_cuenta` + `importe_coeficientes`) de las certificaciones
que cuentan, o Σ `producido_origen` difiere de la venta REAL de `mart` de las obras del universo,
ENTONCES `07_guardas.sql` debe tumbar el paso con el recuento. (capa: sandbox)

R17. Ninguna de las tres publica una columna personal: la guarda de `ventas` (R24 de F-040) las
recorre sin cambio de lista. (capa: sandbox)

R18. El sistema NO debe cambiar `sql/tesoreria/`, `sql/stg/`, `sql/mart/`,
`ventas/03_certificaciones.sql` ni `ventas/05_vistas.sql` (`ventas.v_contraste_certificado_obra` queda
como está, D6): un test sobre el diff contra `main` lo vigila. (capa: unit)

R19. Las dos funciones de R8 y R9 deben estar en `ventas/00_setup.sql` con los literales del oráculo
`etl_sigrid/domain/ventas_contraste.py`, que no importa infraestructura; un test compara literales,
tolerancia y orden. (capa: unit)

## Diccionario y documentación

R20. El diccionario debe tener ficha de `ventas.contraste_contrato`, `ventas.contraste_obra` y
`ventas.v_cobertura_contraste` con todas sus columnas, y las de las dos tablas deben decir que la
clase es PROVISIONAL a falta del criterio de Control de Costes. La ficha de
`ventas.v_contraste_certificado_obra` debe avisar de que su venta lleva el coeficiente aplicado dos
veces en las obras PEM (D1, D7) y remitir a `ventas.contraste_obra`. (capa: unit)

R21. `R-VENTA-COEFICIENTES` debe decir que la venta REAL (ámbito 7) está a precio de contrato, en las
obras PEM ya con coeficientes, y que restarla de `certificado_origen` de `ventas.contraste_*` es
homogéneo (D1); y `R-VENTAS-TRES-CIFRAS`, que `base` de la certificación va neta del `RETESP` (D2).
`version` sube y el presupuesto de F-147 se respeta o se sube con su motivo. (capa: unit)

R22. `docs/ARCHITECTURE.md`, el mapa de `CLAUDE.md` y `azure-apps/datamart_seg_anual.md` deben nombrar
las tres y el hallazgo de D1. (capa: unit)

R23. CUANDO se despliegue, `ventas.contraste_obra` debe dar el universo y las cifras de `design.md` §6
con una tolerancia del 1 % (con los datos de esa noche) y el sub-paso `contraste` debe tardar menos de
2 minutos. (capa: MANUAL)
