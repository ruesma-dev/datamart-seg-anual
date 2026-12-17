<!-- specs/F-099-expedientes-obra/requirements.md -->
# F-099 · Requisitos · Los contratos de obra con el cliente y los pedidos de venta

Petición: Juan Romero (Dir. Admón. y Control de Costes), en tres rondas: 2026-09-22 (expedientes,
adjudicado, coeficientes, partidas), 2026-11-19/24 (la ficha completa, el contrato de cada partida y
capítulo, la venta por contrato) y 2026-12-17 (la captura de la obra 0713; el humano: «meter los
contratos de venta al igual que se ha hecho con los de compras»). Medición, porqués y la
corrección del tipo: `progress/spec_F-099.md`. Diseño y decisiones D1-D9: `design.md`. El humano
decidió el 2026-12-17 D2-D5 y D7-D9 (rigor `estandar`, «no hay problemas de confidencialidad en
esto»: todo va a `ventas`, nada nuevo a `ventas_restringida`). **D1 (el corte) y D6 (adjuntos)
están PENDIENTES**: T1b da `dvp` y `dvppro` VACÍAS en Sigrid (2026-12-17 18:22 UTC), el pedido de
venta no se usa en Ruesma y el líder vuelve a proponer; §B queda como estaba, sin implementar.

**Dos objetos, no uno (design §1).** El CONTRATO DE OBRA es `obrctr`: la ficha de la pestaña
«Contratos» de la obra (cliente, importes, coeficientes, fechas, situaciones, expedientes), una
fila hija de la obra y NO un documento de `con`. El PEDIDO DE VENTA es `dvp`: el documento de
`con` con el que se da de alta el contrato según la captura, que apunta al contrato (`ctride`) y
al expediente (`expide`). **`con.tip` 11 NO es el pedido: es la factura de venta** (`dvf`; el «11»
de `sigrid_tablas.md` es el tipo de TABLA, «Propiedades de con», que llevan también `ctr` y
`dvf`). El tipo del pedido se MIDE (T1a, T1b) y vive en una constante del dominio.

## A · El contrato de obra (Fase A)

- R1. El sistema debe construir `ventas.contratos` en `build_ventas`, una fila por fila de
  `raw.obrctr`, sin filtro, con: identidad (código, descripción, obra, empresa de la obra,
  posición), tipo (`auxobrcon`), clase, situación (`auxobrcts`) y su último cambio, cliente,
  departamento y referencia del cliente, los importes (ejecución material, adjudicado, IVA,
  total, inicial y los tres SIE), la adjudicación (IVA diferido, interés de mora, fórmula de
  revisión, revisión de precios, días de pago, plazo de entrega del medio de pago, anualidades),
  las seis condiciones con sus dos porcentajes, los plazos inicial y de ampliaciones, todas las
  fechas de la pestaña «Fechas y plazos» y los cinco textos de adjudicación y el comentario
  (`obrctr.tex`, con el tope de 16.000 de `domain/texto_largo.py`, D8).
  (capa: unit)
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
  `NUMERIC(18, 2)` sin `ROUND`. La clase (`cla`) se publica en código y, DONDE T1k la explique,
  en literal desde `CLASES_CONTRATO` del dominio; sin explicar, el literal es NULL. (capa: unit)
- R6. El sistema debe construir `ventas.contrato_situaciones` (`raw.obrctrsit`): una fila por
  cambio de situación, con fecha, situación, si es de master y su número, y los seis importes.
  La ficha dice que el histórico NO guarda los coeficientes de cada momento. (capa: unit)
- R7. El sistema debe construir `ventas.contrato_expedientes` (`raw.obrctrexp`, con su tipo de
  `auxobrexp`, situación, importe, referencia del cliente y sus fechas) y
  `ventas.expediente_situaciones` (`raw.obrctrexpsit`). La ficha dice que el expediente no
  lleva coeficientes: son del contrato. (capa: unit)
- R8. El sistema debe construir `ventas.contrato_anualidades` (`raw.obrctranu`) y
  `ventas.contrato_prorrogas` (`raw.obrctrpro`, con su tipo de `auxobrctp`). (capa: unit)
- R9. La persona de contacto (`obrctr.entper`), el departamento (`dpttex`) y la referencia del
  cliente (`entref`) deben publicarse en `ventas.contratos`, y las gestiones (`raw.obrctrges`:
  fecha, empleado y su nombre, tipo, estado y observaciones) en `ventas.contrato_gestiones` (D2,
  D4). Nada de esta feature va a `ventas_restringida`; sus objetos de F-040 no cambian. (capa: unit)
- R10. El sistema debe construir `ventas.partida_contrato`, una fila por fila de `stg.partidas`
  (partidas y capítulos, todas las obras), con el contrato PROPIO (`raw.obrparpar.ctride`, 0 es
  NULL, sin herencia: D11 de F-160), el del capítulo antecesor más cercano que lo tenga
  (`contrato_capitulo_id`, informativo), el expediente y el coeficiente de certificación del
  contrato propio (`ventas.fn_coeficiente_certificacion`, sin copiar sus códigos). (capa: unit)
- R11. SI `expide` es negativo (-3, -4), ENTONCES `expediente_id` debe ser NULL y el valor ir a
  `expediente_centinela`; la ficha dice que su significado no está documentado. (capa: unit)
- R12. SI la cadena de capítulos de una partida da vueltas o pasa de 50 niveles, ENTONCES
  `contrato_capitulo_id` debe ser NULL y la fila publicarse igual. (capa: unit)
- R13. El sistema debe publicar la vista `ventas.v_venta_contrato`, por (obra, contrato, ámbito,
  fase) de `stg.presupuesto`: la venta sin coeficientes (`importe`), la oficial
  (`importe_oficial`), la sin coeficientes por el coeficiente del contrato y la diferencia con la
  oficial, en columnas separadas que no se suman (`R-VENTA-COEFICIENTES`); las partidas sin
  contrato, en su fila con `contrato_id` NULL. (capa: unit)
- R14. DONDE T1j muestre que `raw.con.res` no es el nombre del contrato de venta, `contrato_nombre`
  de `ventas.facturas` y `ventas.certificaciones` debe leerse de `raw.obrctr.res`, en la misma
  posición y con el mismo nombre. (capa: unit)
- R15. CUANDO falte alguna de las tablas de `raw` que lee esta feature, `00_guarda_entrada.sql`
  debe fallar con sus nombres ANTES de tirar nada (patrón F-169 R31). (capa: unit)

## B · El pedido de venta, con el modelo de compras (Fase B; D1)

- R16. La ingesta debe traer `dvp` y `dvppro` por lista blanca (`include_columns`), `dvprec` sin
  `tex` y, DONDE T1e lo justifique, `dvppropar`; `dvppro.tex` recortado a 16.000 caracteres. Las
  columnas bancarias de `dvp` (`ban*`, `cpa*`, `mndide`) no se ingieren. (capa: unit)
- R17. El sistema debe construir `ventas.pedidos`, una fila por `raw.dvp`: código, descripción y
  fecha de alta (`con`), fecha del documento, empresa, obra, contrato y expediente, cliente
  (`ventas.clientes`), estado traducido por la PAREJA (tipo del pedido, `est`), las marcas
  pedido/servido/facturado, los importes de cabecera, el documento origen, la última
  modificación y el número de líneas. (capa: unit)
- R18. SI un `raw.dvp` no es de `con.tip` = `TIPO_PEDIDO_VENTA`, ENTONCES la guarda debe tumbar el
  paso con la cifra. (capa: unit)
- R19. El sistema debe construir `ventas.pedido_lineas` (`raw.dvppro`: partida, obra, cantidad,
  precio, importe, IVA, unidad, cantidades servida y facturada, fecha prevista y su origen) y
  `ventas.pedido_recargos` (`raw.dvprec`, repartidos por `ventas.fn_clase_recargo`). La
  descripción de línea de un pedido de persona física es NULL (regla F-040 R24). (capa: unit)
- R20. El sistema debe publicar el texto del pedido como el de compras: `ventas.documento_texto`
  y `ventas.documento_comentarios` desde `con.tex`, con el separador y el sello de
  `domain/texto_comentarios.py` (ningún literal nuevo), y `ventas.pedido_linea_texto` con el
  texto largo limpio de cada línea por `stg.fn_texto_largo` y `stg.fn_texto_id`. (capa: unit)
- R21. El sistema debe construir `ventas.documento_procesos` con los pasos de `raw.rac` de los
  pedidos, las mismas columnas y reglas que `compras.documento_procesos` (`hora_sigrid`,
  `normalizar_login`, `encadenar` del dominio de F-085) y familia `PEDIDO_VENTA`. NO van a
  `compras`: el perfil restringido lee `compras` y no `ventas` (D5). (capa: unit)
- R22. El sistema debe publicar `ventas.v_estado_pedidos`: el estado actual de cada pedido y desde
  cuándo, con la regla de F-132 (orígenes PASO, ALTA y FUERA_DE_PROCESO) de
  `domain/estado_documentos.py`. (capa: unit)
- R23. El sistema debe construir `ventas.documento_adjuntos`, con las MISMAS columnas y tipos que
  `compras.documento_adjuntos` (`empresa_repositorio` entera, contrato F-145), para los
  adjuntos del pedido y, por D6, los de la obra de la carpeta «DOCUMENTOS GENERALES»; el filtro
  de `rcg`/`gra` de la ingesta crece con esos tipos y el índice de compras no cambia. (capa: unit)
- R24. El sistema debe construir `ventas.pedido_documentos`: una fila por línea de certificación
  (`raw.cerpro`) o de factura de venta (`raw.dvfpro`) cuyo origen sea una línea de pedido
  (`docoritip` = `TIPO_PEDIDO_VENTA` y `linoriide` línea de `raw.dvppro` del `docoriide`), con
  pedido, línea, tipo de destino, documento, línea e importe. (capa: unit)
- R25. Los datos de contacto del pedido (`entcif`, `entres`, direcciones, `eleenvio`, `texent`), si
  se traen, van a `ventas.pedidos`, no a `ventas_restringida` (D2). (capa: unit)

## C · Guarda, diccionario y documentos

- R26. `07_guardas.sql` debe tumbar el paso si un objeto nuevo no cuadra en filas con su tabla de
  `raw` (contratos, situaciones, expedientes, anualidades, prórrogas, gestiones, pedidos y
  líneas). `PREFIJOS_PROHIBIDOS_EN_VENTAS` no cambia (D2). (capa: unit)
- R27. Cada objeto nuevo debe tener su ficha (`ventas.yaml`; `raw.yaml` para las tablas nuevas de
  `raw`) y `tesoreria.yaml` sus dos columnas; `00_global.yaml` sube
  `version`; `stg.partidas`, `ventas.facturas` y `ventas.certificaciones` apuntan a los objetos
  nuevos; el presupuesto de `contexto_bbdd` (`PRESUPUESTO_MAX`) se respeta. (capa: unit)
- R28. `docs/ARCHITECTURE.md` (sección de `ventas` y «Qué se copia de Sigrid»), `CLAUDE.md` (mapa)
  y `azure-apps/datamart_seg_anual.md` (commit aparte) deben describir los objetos nuevos y que el
  tipo 11 es la factura de venta. (capa: unit)
- R29. Ningún test de esta feature debe tocar red ni BBDD: leen el texto del SQL, del YAML y del
  dominio; lo que exige base es MANUAL en `tasks.md`. (capa: unit)
