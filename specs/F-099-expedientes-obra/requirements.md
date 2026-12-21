<!-- specs/F-099-expedientes-obra/requirements.md -->
# F-099 · Requisitos · Los contratos de obra con el cliente

Petición: Juan Romero (Dir. Admón. y Control de Costes), en tres rondas: 2026-09-22 (expedientes,
adjudicado, coeficientes, partidas), 2026-11-19/24 (la ficha completa, el contrato de cada partida y
capítulo, la venta por contrato) y 2026-12-17 (la captura de la obra 0713; el humano: «meter los
contratos de venta al igual que se ha hecho con los de compras»). Mediciones (2026-12-17, solo
lectura) y porqués: `progress/spec_F-099.md`. Diseño: `design.md`. **D1-D9 decididas por el
humano el 2026-12-17** (design §13). Rigor `estandar`: «no hay problemas de confidencialidad en
esto»; todo va a `ventas`, nada nuevo a `ventas_restringida`.

**El contrato es `obrctr`, y no hay pedido de venta (D1).** El contrato de obra es la ficha de la
pestaña «Contratos» de la obra (982 en Sigrid): cliente, importes, coeficientes, fechas,
situaciones y expedientes; a él apuntan la partida y el capítulo (`obrparpar.ctride`), la
certificación (`cer.ctride`) y la factura de venta (`dvf.ctride`). El PEDIDO DE VENTA (`dvp`), que
la captura sugería, **tiene 0 filas en Sigrid** (y `dvppro` 0): Ruesma no lo usa, y ninguna línea
de certificación o de factura apunta a un pedido. «El modelo de compras» se aplica a `obrctr`
hasta donde Sigrid lo permite: ficha, historial de situaciones, expedientes, anualidades,
prórrogas, «líneas» (sus partidas y capítulos y su venta) y el adjunto del contrato firmado y sus
adendas. **Lo que no tiene, porque `obrctr` no es un `con`**: estado de documento (`con.est`),
procesos (`rac`) y memo (`con.tex`); su estado es la SITUACIÓN. Nota: `con.tip` 11 es la factura
de venta, no un pedido.

## A · La ficha y sus pestañas

- R1. El sistema debe construir `ventas.contratos` en `build_ventas`, una fila por fila de
  `raw.obrctr`, sin filtro, con: identidad (código, descripción, obra, empresa de la obra,
  posición), tipo (`auxobrcon`), clase, situación (`auxobrcts`) y su último cambio, cliente,
  persona de contacto, departamento y referencia del cliente, los importes (ejecución material,
  adjudicado, IVA, total, inicial y los tres SIE), la adjudicación (IVA diferido, interés de mora,
  fórmula de revisión, revisión de precios, días de pago, plazo de entrega del medio de pago,
  anualidades), las seis condiciones con sus dos porcentajes, los plazos inicial y de
  ampliaciones, todas las fechas de «Fechas y plazos», los cinco textos de adjudicación, el
  comentario (`obrctr.tex`, con el tope de `domain/texto_largo.py`, D8) y los recuentos de sus
  partidas, capítulos, expedientes, certificaciones y facturas. (capa: unit)
- R2. `ventas.contratos` NO debe publicar la forma de cobro, la retención, los plazos de
  retención y garantía, el inicio de garantía, los coeficientes ni el IVA: viven en
  `tesoreria.condiciones_contrato_cliente` con la misma clave (`contrato_cliente_id` =
  `contrato_id`), y su ficha lo dice. Un test prohíbe esas columnas de `raw.obrctr` en su SQL.
  (capa: unit)
- R3. `tesoreria.condiciones_contrato_cliente` debe ganar AL FINAL `coeficiente_costes_indirectos`
  (`coeind`, 0 es NULL) y `retencion_codigo` (el código del recargo `retide`, p. ej. `RET5`,
  `RETESP`), sin mover ninguna columna. (capa: unit)
- R4. El cliente del contrato (`cliente_id`, `codigo_cliente`, `nombre_cliente`) debe salir de
  `ventas.clientes`, nunca de `raw.cli`: hereda su regla de persona física (F-040 R24). (capa: unit)
- R5. Las fechas se tipan con `ventas.fn_fecha` (0 es NULL) y los importes se castean a
  `NUMERIC(18, 2)` sin `ROUND`. La clase (`cla`: 0, 1 o 2) se publica en código; su literal, solo
  si el humano confirma `CLASES_CONTRATO` del dominio (vacío hasta entonces: NULL). (capa: unit)
- R6. El SQL de `ventas.contratos` y de sus tablas hijas NO debe leer `raw.rac`, `raw.conest` ni
  `con.tex` para el contrato, y su ficha debe decir que el contrato no tiene estado de documento,
  procesos ni memo: tiene situación y comentario. (capa: unit)
- R7. El sistema debe construir `ventas.contrato_situaciones` (`raw.obrctrsit`): una fila por
  cambio de situación, con fecha, situación, si es de master y su número, y los seis importes.
  La ficha dice que el histórico NO guarda los coeficientes de cada momento. (capa: unit)
- R8. El sistema debe construir `ventas.contrato_expedientes` (`raw.obrctrexp`, con su tipo de
  `auxobrexp`, situación, importe, referencia del cliente y sus fechas) y
  `ventas.expediente_situaciones` (`raw.obrctrexpsit`). La ficha dice que el expediente no lleva
  coeficientes: son del contrato. (capa: unit)
- R9. El sistema debe construir `ventas.contrato_anualidades` (`raw.obrctranu`) y
  `ventas.contrato_prorrogas` (`raw.obrctrpro`, con su tipo de `auxobrctp`). Las gestiones
  (`obrctrges`) tienen 0 filas: no se ingieren ni se publican, y la ficha del contrato lo declara
  (D4). (capa: unit)
- R10. SI falta alguna de las tablas de `raw` que lee esta feature, ENTONCES
  `00_guarda_entrada.sql` debe fallar con sus nombres ANTES de tirar nada (patrón F-169 R31).
  (capa: unit)

## B · Las «líneas»: partidas, capítulos y venta por contrato

- R11. El sistema debe construir `ventas.partida_contrato`, una fila por fila de `stg.partidas`
  (partidas y capítulos, todas las obras), con el contrato PROPIO (`raw.obrparpar.ctride`, 0 es
  NULL, sin herencia: D11 de F-160), el del capítulo antecesor más cercano que lo tenga
  (`contrato_capitulo_id`, informativo), el expediente y el coeficiente de certificación del
  contrato propio (`ventas.fn_coeficiente_certificacion`, sin copiar sus códigos). (capa: unit)
- R12. SI `expide` es negativo (-3, -4), ENTONCES `expediente_id` debe ser NULL y el valor ir a
  `expediente_centinela`; la ficha dice que su significado no está documentado. (capa: unit)
- R13. SI la cadena de capítulos de una partida da vueltas o pasa de 50 niveles, ENTONCES
  `contrato_capitulo_id` debe ser NULL y la fila publicarse igual. (capa: unit)
- R14. El sistema debe publicar la vista `ventas.v_venta_contrato`, por (obra, contrato, ámbito,
  fase) de `stg.presupuesto`: la venta sin coeficientes (`importe`), la oficial
  (`importe_oficial`), la sin coeficientes por el coeficiente del contrato y la diferencia con la
  oficial, en columnas separadas que no se suman (`R-VENTA-COEFICIENTES`); las partidas sin
  contrato, en su fila con `contrato_id` NULL. (capa: unit)
- R15. `contrato_nombre` de `ventas.facturas` y `ventas.certificaciones` debe leerse de
  `raw.obrctr.res` (hoy sale vacío en las 4.734 facturas y 6.373 certificaciones con contrato:
  `obrctr` no es un `con`), en la misma posición y con el mismo nombre (D9). (capa: unit)

## C · El adjunto del contrato firmado y sus adendas (D6)

- R16. La ingesta de `rcg` y `gra` debe traer también los enlaces de la obra (`con.tip` 42): el
  tipo entra en `TIPOS_INGESTA_GRAFICOS` del dominio; `FAMILIAS_ADJUNTOS` (compras) no cambia.
  (capa: unit)
- R17. El sistema debe construir `ventas.documento_adjuntos`, con las MISMAS columnas, tipos y
  orden que `compras.documento_adjuntos` (`empresa_repositorio` entera: contrato F-145 y F-040 de
  `mcp-bbdd`) y AL FINAL `clase_grafico`, `tipo_documento_venta`, `contrato_firmado`, `obra_id`,
  `codigo_obra` y `contrato_id`; una fila por enlace de `raw.rcg` de una obra cuyo gráfico sea de
  la clase `DG` («DOCUMENTOS GENERALES», `gra.gratipide` → `auxgra`). (capa: unit)
- R18. `tipo_documento_venta` debe ser `ADENDA` si la descripción (`gra.res`, en mayúsculas y sin
  espacios a los lados) contiene `ADENDA`; si no, `CONTRATO` si empieza por `CONTRATO`; y SI no es
  ninguna de las dos, ENTONCES el enlace no entra. `contrato_firmado` es verdadero si empieza por
  `CONTRATO FIRMADO`. Los literales viven en el dominio. (capa: unit)
- R19. Cada adjunto debe ir enlazado a su obra (`documento_id` = `obra_id`) y, SOLO cuando la obra
  tiene un único contrato en `raw.obrctr`, también a ese contrato (`contrato_id`); con varios,
  `contrato_id` es NULL y la ficha lo dice. Abrirlo es `abrir_adjunto` de `mcp-bbdd` (su F-040):
  aquí solo el índice. (capa: unit)

## D · Guarda, diccionario y documentos

- R20. `07_guardas.sql` debe tumbar el paso si `ventas.contratos` y sus tablas hijas no cuadran en
  filas con su tabla de `raw`. `PREFIJOS_PROHIBIDOS_EN_VENTAS` no cambia (D2). (capa: unit)
- R21. Cada objeto nuevo debe tener su ficha en `ventas.yaml` (y en `raw.yaml` las tablas nuevas de
  `raw`), y `tesoreria.yaml` sus dos columnas; `00_global.yaml` sube `version`; `stg.partidas`,
  `ventas.facturas`, `ventas.certificaciones` y `compras.documento_adjuntos` apuntan a los
  objetos nuevos; el presupuesto de `contexto_bbdd` (`PRESUPUESTO_MAX`) se respeta. (capa: unit)
- R22. `docs/ARCHITECTURE.md` (sección de `ventas` y «Qué se copia de Sigrid»), `CLAUDE.md` (mapa)
  y `azure-apps/datamart_seg_anual.md` (commit aparte) deben describir los objetos nuevos, que el
  pedido de venta no se usa en Ruesma y que `abrir_adjunto` del índice es F-040 de `mcp-bbdd`.
  (capa: unit)
- R23. Ningún test de esta feature debe tocar red ni BBDD: leen el texto del SQL, del YAML y del
  dominio; lo que exige base es MANUAL en `tasks.md`. (capa: unit)
