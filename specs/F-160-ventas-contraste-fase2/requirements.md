<!-- specs/F-160-ventas-contraste-fase2/requirements.md -->
# F-160 · Requisitos · Contraste producido / certificado / facturado de todas las obras y lo certificado fuera de coeficiente

Origen: D1 = A de F-040 (humano, 2026-11-07). **Rehecha por tercera vez el 2026-12-10 (tarde)** con las
respuestas de Control de Costes (`docs/referencia/06_correos_coeficientes_iva_caja.md` §3). Medido en
solo lectura sobre el lote `20261210T000023Z-f66bc7`: `progress/spec_F-160.md` §8 y `design.md` §6.

**El criterio, ya escrito (Juan Romero, 10-12):** la venta (ámbito 7) va SIEMPRE por «Importe Origen»,
ya en PEC: nunca se le añaden coeficientes. El coeficiente NO es del master: lo lleva cada CONTRATO de
venta de la obra (pestaña «Coeficientes», `raw.obrctr.coestr`) y cada partida del presupuesto se asocia
a un contrato (columna «Cto.», `raw.obrparpar.ctride`). «En el ámbito certificación, PEC es siempre
ImpOri + Coe»: el certificado comparable con la venta es el ámbito 5 (CERTIFICACION) por los
coeficientes del contrato de cada partida. Fuera de coeficiente = partidas de un contrato aparte
(órdenes de cambio, contradictorios) con otros coeficientes o sin ellos. El ámbito 14 se descarta.
Reproducido: la 0676-B da 19.885.094,80 € frente a los 19.885.094,79 de la captura (GG + BI SUMADOS).

Fuera: publicar la serie mensual de la certificación por partida (F-076, D8); arreglar el coeficiente
que la caja reaplica a la venta (F-175, D7); los expedientes y el contrato como objeto (F-099); la
retención y el cobro (F-104); cambiar `sql/tesoreria`, `sql/stg`, `sql/mart` o la ingesta.

## El contraste por partida

R1. El sistema debe publicar `ventas.contraste_partida` con UNA fila por (`obra_id`, `partida_id`) que
tenga venta REAL en `mart.fact_seguimiento_mensual` (`concepto` VENTA, `tipo_dato` REAL) o importe en
el ámbito 5 de `stg.presupuesto` en la fase de corte (R3). (capa: sandbox)

R2. `producido_origen` = Σ `importe_mes` de esa venta REAL: el «Importe Origen» del ámbito 7 al último
cierre, SIN ningún coeficiente; 0 si la partida no tiene venta REAL. `mes_ultimo_cierre` es el último
mes REAL de venta de la obra. (capa: sandbox)

R3. `fase_corte_certificacion` de una obra es la MAYOR fase >= 1 del ámbito 5 cuyo importe total en la
obra no es 0, y `mes_corte_certificacion` su mes (`stg.fases`). `certificado_ambito_origen` = Σ
`importe` del ámbito 5 de la partida en esa fase (0 si no tiene fila). Una obra sin esa fase no tiene
certificado de ámbito (NULL). (capa: unit + sandbox)

R4. `contrato_id` es el `ctride` PROPIO de la partida en `raw.obrparpar` (0 es NULL; no se hereda del
capítulo, D11). `coeficiente_certificacion` sale SOLO de `ventas.fn_coeficiente_certificacion` sobre
el `coestr` de ese contrato y `estado_coeficiente` vale CON_COEFICIENTES, SIN_COEFICIENTES (sin
`coestr` o solo retenciones), SIN_CONTRATO o NO_RECONOCIDO. (capa: unit + sandbox)

R5. `ventas.fn_coeficiente_certificacion(coestr)` lee `coestr` por líneas y por código, DESCARTA las
líneas `RET*` (D12) y devuelve (1 + (GG + BI) / 100) × (1 + otros / 100) × (1 + baja / 100) a 6
decimales (D14): GG y BI se SUMAN, otros y baja van en CASCADA. Devuelve 1 si no queda ninguna línea
de coeficiente y NULL si alguna línea no se entiende (código `COEF_*` desconocido o valor no
numérico): falla cerrado. Mismos códigos que `tesoreria.fn_coeficientes`, que no se toca. (capa: unit)

R6. `certificado_origen` = `ROUND(certificado_ambito_origen × coeficiente_certificacion, 2)` («ImpOri
+ coe»); con SIN_CONTRATO el coeficiente es 1 y la partida se declara; con NO_RECONOCIDO,
`certificado_origen` es NULL y su `certificado_ambito_origen` va a `certificado_no_reconocido` de R9.
Nunca se adivina un coeficiente. (capa: unit + sandbox)

R7. `pendiente_certificar` = `producido_origen` − `certificado_origen`, CON SIGNO (negativo: certificado
por delante), NULL si `certificado_origen` es NULL. (capa: sandbox)

## El contraste por contrato

R8. El sistema debe publicar `ventas.contraste_contrato` con UNA fila por (`obra_id`, `contrato_id`)
de `contraste_partida`, de las certificaciones que `cuenta` o, en una obra que ya está por ellas (D9), de sus facturas (enmienda H1, OK del humano 2026-12-10).
`contrato_id` NULL es una clave válida y no se repite. (capa: sandbox)

R9. Por fila, de `contraste_partida`: `producido_origen`, `certificado_ambito_origen`,
`certificado_origen` (Σ de los no NULL), `certificado_no_reconocido` y `pendiente_certificar`. (capa: sandbox)

R10. De los DOCUMENTOS, solo certificaciones que `cuenta`, en columnas que no se solapan:
`certificado_documentos_a_cuenta`, `certificado_documentos_coeficientes` (Σ `importe_coeficientes`),
`certificado_documentos_origen` (la suma de las dos), `retencion_retesp_origen` aparte y
`ultimo_mes_certificado`; `base` no interviene (D2). (capa: sandbox)

R11. `cuadre_documentos` sale SOLO de `ventas.fn_cuadre_documentos(certificado_origen,
certificado_documentos_origen)`: CUADRA (a menos del 2 % o de 1.000 €), AMBITO_POR_ENCIMA,
AMBITO_POR_DEBAJO, SOLO_AMBITO o SOLO_DOCUMENTOS. Es la medida de fiabilidad del ámbito 5. (capa: unit + sandbox)

R12. `facturado_origen` = Σ (`base` + `retencion_retesp`) de `ventas.facturas` (sin retenciones, D15, OK del humano 2026-12-10) de la obra y el contrato, anuladas y
rectificativas incluidas (el criterio de F-040); sin contrato, a la fila de `contrato_id` NULL. (capa: sandbox)

R13. `modalidad` = PEM si el contrato tiene coeficientes (`coeficiente_certificacion` ≠ 1, Juan: «se
determina con los contratos que tienen los coeficientes alimentados»), PEC si es 1, NO_RECONOCIDO si
es NULL y SIN_CONTRATO en la fila NULL. (capa: unit + sandbox)

R14. `coeficiente_mayoritario` de la obra es el `coeficiente_certificacion` que más
`certificado_ambito_origen` acumula entre sus partidas CON contrato (empate: el menor). `clase_coeficiente`
sale SOLO de `ventas.fn_clase_coeficiente` y vale, en este orden: SIN_CONTRATO; NO_RECONOCIDO; DENTRO
(a menos de 0,0005 del mayoritario); FUERA_SIN_COEF (la fila con 1 y el mayoritario no);
FUERA_CON_COEF (la fila con coeficiente y el mayoritario 1); FUERA_COEF_DISTINTO. Único punto de
D4; no usa el contrato principal (D5). (capa: unit + sandbox)

R15. `pista_nombre` sale SOLO de `ventas.fn_pista_contrato` sobre el nombre del contrato:
REVISION_PRECIOS, CONTRADICTORIOS, ORDEN_CAMBIO o SIN_COEFICIENTES, por ese orden, o NULL. Es
informativa: ninguna suma, clase ni guarda la usa. (capa: unit + sandbox)

R16. La fila publica también `codigo_obra`, `codigo_contrato`, `contrato_nombre`, `coestr` tal cual
(`coeficientes_texto`), `coeficiente_certificacion`, `mes_ultimo_cierre`, `mes_corte_certificacion`
y `certificado_sin_facturar` = `certificado_documentos_origen` − `facturado_origen`, CON SIGNO; los dos sin retenciones (D2, D15). (capa: sandbox)

## El contraste por obra y su cobertura

R17. `ventas.contraste_obra`: UNA fila por obra del universo de R8 con las sumas de sus filas de
`contraste_contrato`, `num_contratos`, `coeficiente_mayoritario`, `modalidad` (PEM, PEC, MIXTA o
SIN_CONTRATO), `cobertura` (AMBOS, SOLO_PRODUCCION o SOLO_CERTIFICADO, por PRESENCIA de producido y de
certificado de ámbito o de documentos), `cuadre_documentos` de la obra (R11 sobre sus sumas),
`certificado_fuera_coeficiente` (clases FUERA_*) y `certificado_sin_contrato`. (capa: unit + sandbox)

R18. `ventas.v_cobertura_contraste`: una fila por (`cobertura`, `cuadre_documentos`) con obras y las
sumas de producido, certificado de ámbito, certificado, documentos y facturado; y
`ventas.v_cobertura_coeficientes`: una fila por (`estado_coeficiente`, `clase_coeficiente`) con
partidas, obras, contratos y las sumas de `certificado_ambito_origen` y `certificado_origen`. (capa: sandbox)

## Construcción, guardas y frontera

R19. CUANDO corre `build_ventas`, el sistema debe construir las cinco en el sub-paso `contraste`
(`06c_contraste.sql`), tras `retencion_cliente` y antes de `guardas`, contando filas de
`ventas.contraste_obra`; `depends_on` sigue siendo `["ingest_raw"]`. (capa: unit)

R20. SI falta `mart.fact_seguimiento_mensual`, `stg.presupuesto`, `stg.fases`, `raw.obrparpar` o
`raw.obrctr`, ENTONCES el sub-paso falla con su nombre ANTES de borrar nada. (capa: unit + sandbox)

R21. SI la suma por obra de `contraste_contrato` no iguala `contraste_obra` al céntimo, o Σ
`producido_origen` difiere de la venta REAL de `mart`, o Σ `certificado_documentos_origen` difiere de Σ
(`importe_a_cuenta` + `importe_coeficientes`) de las que cuentan, o una partida con coeficiente tiene
`certificado_origen` distinto de su `ROUND(ámbito × coeficiente, 2)`, o Σ `facturado_origen` de una obra difiere de Σ (`base` + `retencion_retesp`) de sus facturas (H1), ENTONCES `07_guardas.sql` tumba
el paso con el recuento. (capa: sandbox)

R22. Ninguna publica una columna personal: la guarda de `ventas` (R24 de F-040) las recorre sin cambio
de lista. (capa: sandbox)

R23. El sistema NO debe cambiar `sql/tesoreria/`, `sql/stg/`, `sql/mart/`, `ventas/03_certificaciones.sql`
ni `ventas/05_vistas.sql` (D6): un test sobre el diff contra `main` lo vigila. (capa: unit)

R24. Las cuatro funciones (R5, R11, R14, R15) están en `ventas/00_setup.sql` con los literales del
oráculo `etl_sigrid/domain/ventas_contraste.py`, sin imports de infraestructura; un test compara
códigos, tolerancias y orden. (capa: unit)

## Diccionario y documentación

R25. Fichas completas de las cinco, que citen el criterio de Juan (§3 del `06_*`); la de
`ventas.v_contraste_certificado_obra` avisa de que su venta reaplica el coeficiente y remite a
`ventas.contraste_obra` y a F-175. (capa: unit)

R26. `R-VENTA-COEFICIENTES` dice que la venta («Importe Origen») ya va en PEC y no lleva coeficientes,
que el ámbito 5 va SIN ellos en los contratos PEM y que lo comparable con la venta es
`certificado_origen` («ImpOri + coe»), nunca el ámbito 5 a secas; `R-VENTAS-TRES-CIFRAS`, que `base` va
neta del `RETESP`. `version` sube y el presupuesto de F-147 se respeta o se sube con su motivo. (capa: unit)

R27. `docs/ARCHITECTURE.md`, el mapa de `CLAUDE.md` y `azure-apps/datamart_seg_anual.md` nombran las
cinco. (capa: unit)

R28. CUANDO se despliegue, las cifras de `design.md` §6 se reproducen a ±1 % (con los datos de esa
noche), la 0676-B da su «ImpOri + coe» de la fase 0 al céntimo (19.885.094,79 ± 0,05) y el sub-paso
`contraste` tarda menos de 4 minutos. (capa: MANUAL)
