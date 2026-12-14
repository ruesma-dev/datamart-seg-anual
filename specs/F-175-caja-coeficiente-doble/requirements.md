<!-- specs/F-175-caja-coeficiente-doble/requirements.md -->
# F-175 · Requisitos · La caja sin coeficiente doble en la venta, y la retención por su mecanismo

Origen: hallazgo del spec-author de F-160 (`progress/spec_F-160.md` §3 y §6 de su rama) y respuesta
de Juan Romero (Control de Costes) del 2026-12-10, `docs/referencia/06_correos_coeficientes_iva_caja.md`
§3 y §3.1: la venta (ámbito 7) es SIEMPRE «Importe Origen» y ya está en PEC, así que la caja no
puede volver a aplicarle el coeficiente; la retención solo afecta a la caja, y hay dos mecanismos.
Medido en Azure, solo lectura, lote `20261210T000023Z-f66bc7`: `design.md` §1 y `progress/spec_F-175.md`.
Estos requisitos son los de las opciones RECOMENDADAS de `design.md` §10 (D1-D7); si el humano
elige otra, se reescriben antes del implementer.

Glosario. **Venta**: `importe_pendiente` y `real_origen_corte` tal cual (PEC, sin multiplicar).
**Mecanismo de la retención**: `EFECTO` si la clase del recargo de Sigrid (`raw.rec.cla`,
`raw.dvfrec.reccla`) es 4 o 5 (`RET5`, «sobre base imponible»: un efecto propio por cobro);
`DESCUENTO` si es 1 (`RETESP`, «sin IVA»: se resta de la base y se cobra con una factura final por
el total retenido, sin efecto). **Facturado comparable**: la base facturada (`raw.dvf.totbas`) más
la retención `DESCUENTO` de esas facturas (la «total sin ret.» de los cierres).

## La venta pendiente, sin coeficiente (D1)

R1. `tesoreria.devengo_pendiente_partida` no debe publicar `coeficiente_venta`, `fuente_coeficiente`,
`coeficiente_master` ni `pendiente_con_coeficientes`: `00_setup.sql` las retira con `ALTER TABLE …
DROP COLUMN IF EXISTS` y no vuelve a añadirlas. (capa: unit)

R2. `tesoreria.devengo_pendiente_obra_mes` no debe publicar `importe_pendiente_con_coeficientes` ni
`coeficiente_venta`; en VENTA, `importe_iva_contrato` e `importe_retencion_contrato` deben ser
Σ (parte de `importe_pendiente` de cada partida × su % del contrato) / 100, redondeado al final, y
`base_sin_iva_contrato` / `base_sin_retencion_contrato` la Σ de `importe_pendiente` de las partidas
sin ese dato. (capa: unit)

R3. `07_devengo_pendiente.sql` no debe leer `stg.presupuesto` (ni sus ámbitos 9 y 11) ni tener la
guarda de la partida de venta «sin coeficiente» (D6 de F-150); la guarda de la suma del reparto
compara solo el pendiente y el personal. CUANDO una partida de venta no tenga coeficiente en
ninguna fuente, el paso debe seguir sin fallar. (capa: unit)

R4. El dominio (`etl_sigrid/domain/proyeccion_caja.py`) no debe exponer `coeficiente_venta`,
`_coeficiente_master`, `importe_con_coeficiente`, `coeficiente_medio`, `factor_coeficientes`,
`FUENTES_COEFICIENTE`, `AMBITO_COEFICIENTE` ni `FUENTE_MEDIA_OBRA`, y debe seguir exponiendo
`leer_coeficientes_contrato`, `CLASE_POR_CODIGO`, `SEPARADOR_LINEAS` y `SEPARADOR_CAMPOS` (los
usa F-160). (capa: unit)

## El coeficiente del contrato (D5)

R5. `tesoreria.condiciones_contrato_cliente` no debe publicar `coeficiente_contrato` (`DROP COLUMN IF
EXISTS`) y debe seguir publicando `coeficientes_texto`, `coeficientes_reconocidos`,
`coeficiente_gg`, `_bi`, `_otros`, `_baja` y `retencion_coestr`; `tesoreria.fn_coeficientes` y
`fn_coeficientes_reconocidos` no cambian. (capa: unit)

## El hueco de facturación de H26 (D1, D2)

R6. `hueco_facturacion(real, facturado, retencion_descuento)` (dominio) debe devolver
`(máx(0, real − c), máx(0, c − real))` al céntimo, con `c = facturado + retencion_descuento`;
`None` cuenta 0; nunca los dos positivos. (capa: unit)

R7. `tesoreria.devengo_corte_obra`, en VENTA (NULL en COSTE), debe publicar
`retencion_descuento_facturada` = Σ `raw.dvfrec.cuo` de los recargos de mecanismo `DESCUENTO` de
las facturas que suman `facturado_origen` (mismo universo: centro de coste de la obra,
rectificativas incluidas, sin corte de fecha), y `venta_pendiente_facturar` y
`facturado_por_delante` de R6 con `real` = `real_origen_corte`. No debe publicar
`venta_real_origen_con_coeficientes` ni `venta_real_media_obra`. (capa: unit)

R8. El IVA y la retención del hueco deben repartirse por el peso de cada contrato en la venta real
SIN coeficiente; `retencion_pendiente_facturar_descuento` (nueva) es la parte de
`retencion_pendiente_facturar_contrato` de contratos `DESCUENTO`. (capa: unit)

## La retención por su mecanismo (D3, D4)

R9. `mecanismo_retencion(clase)` (dominio) debe devolver `EFECTO` para 4 y 5, `DESCUENTO` para 1 y
`None` para cualquier otra o `None`; `tesoreria.fn_mecanismo_retencion(INT)` (SQL, `IMMUTABLE`, con
COMMENT F-175) con los mismos literales, comparados por test. (capa: unit)

R10. `condiciones_contrato_cliente` debe publicar `retencion_mecanismo` =
`fn_mecanismo_retencion` de la clase del recargo `retide` del contrato; sin `retide`, NULL.
(capa: unit)

R11. `devengo_pendiente_partida`, en VENTA, debe publicar `retencion_mecanismo` del contrato de la
partida, y `devengo_pendiente_obra_mes`, en VENTA, `importe_retencion_descuento`: la parte de
`importe_retencion_contrato` de las partidas `DESCUENTO`, con el mismo redondeo. (capa: unit)

R12. SI en alguna fila de VENTA `importe_retencion_descuento` (obra-mes) o
`retencion_pendiente_facturar_descuento` (corte) es negativa o mayor que su retención del contrato,
ENTONCES el paso debe fallar con la obra (y el mes) y dejar las tablas de la noche anterior.
(capa: unit)

## La receta, las hipótesis y el diccionario (`R-CAJA-HIPOTESIS`)

R13. La receta de la ficha de `tesoreria.hipotesis_caja` debe decir: en el paso 3 (COEFICIENTES),
que la venta ya va en PEC («Importe Origen», referencia 06 §3) y no se le aplica ningún
coeficiente; en el paso 1, que H26 es la venta real menos lo facturado comparable; en el paso 5,
los dos mecanismos y su calendario (D3); en el paso 6, que el IVA de la retención `DESCUENTO` va
con su factura final; en el paso 7, que la retención `EFECTO` ya facturada está en la cartera y la
`DESCUENTO` facturada no (`retencion_descuento_facturada`). Ninguna columna retirada se nombra.
(capa: unit)

R14. `config/hipotesis_caja.yaml` debe describir H26 sin coeficientes y con el facturado comparable,
con su `fuente_defecto` medida (2,61 M EUR en 21 obras, 2026-12-10); H10 sobre la venta tal cual
y por mecanismo; H11 aplicada a la retención `DESCUENTO`, a la de mecanismo NULL y a la `EFECTO`
sin `dias_retencion`. Siguen 30 hipótesis y ninguna cambia de `paso_receta`. (capa: unit)

R15. `config/diccionario/tesoreria.yaml` debe tener ficha de cada columna nueva y ninguna de las
retiradas, y sus descripciones no deben hablar de venta «con coeficientes»; `00_global.yaml`:
`R-VENTA-COEFICIENTES` sin las tres `tesoreria.devengo_*` en su `ambito`, la `regla` de
`R-CAJA-HIPOTESIS` con la venta sin coeficiente y la retención por mecanismo (su `resumen` no
crece), y la `version` + 1 con su nota F-175. (capa: unit)

R16. `ventas.v_contraste_certificado_obra` debe dejar de existir (D6): `00_setup.sql` de `tesoreria`
la tira con `DROP VIEW IF EXISTS` antes de retirar las columnas, `ventas/05_vistas.sql` ya no la
crea y `ventas.yaml` no tiene su ficha. (capa: unit)

R17. `docs/ARCHITECTURE.md`, el mapa de `CLAUDE.md` y `azure-apps/datamart_seg_anual.md` deben
describir la caja sin coeficiente en la venta y la retención por mecanismo, y no nombrar ninguna
columna retirada como vigente. (capa: unit)

## Verificación con datos reales (MANUAL, tras la nocturna con la imagen nueva)

R18. CUANDO corra la nocturna con la imagen de F-175, en VENTA: Σ `importe_pendiente` (obra-mes) =
Σ `pendiente` (partida) al céntimo; Σ `venta_pendiente_facturar` = la que da la consulta de
`tasks.md` T13 sobre los datos del día (2,61 M EUR el 10-12); `retencion_descuento_facturada` =
Σ `retencion_retesp` de `ventas.facturas` de la obra (6,45 M EUR en 13 obras el 10-12); y la tabla
obra a obra antes / después en `progress/impl_F-175.md`. (capa: integración)

R19. CUANDO corra esa nocturna, `build_tesoreria` debe terminar en SUCCESS sin tardar más que la
mediana de sus 7 noches anteriores (`_meta.etl_runs`). (capa: integración)
