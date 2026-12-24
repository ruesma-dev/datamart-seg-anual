<!-- docs/referencia/09_glosario_terminos_ruesma.md -->
# Glosario de términos de negocio (Control de Costes, versión de 10/12/2026, 41 conceptos)

> Origen: «Glosario terminos Ruesma.pdf», adjunto al correo de Juan Romero (Dir. Admón y Control de Costes) «RE: expresiones ruesma» del 2026-12-10 · Fecha del documento: 2026-12-10 (versión de 10/12/2026)
> Convertido a Markdown el 2026-12-16 con la herramienta MCP `markitdown`.
> El original vive fuera del repositorio (Control de Costes lo guarda en su carpeta «Manual Sigrid»).
> Solo se ha limpiado el formato: saltos de página, pies «Página N», cabeceras repetidas, viñetas y líneas partidas. El contenido es literal, erratas incluidas.

Construcciones Ruesma, S.A. · Control de costes y administración. **Esta versión MANDA** sobre `07_glosario_incurrido.md` y `08_glosario_control_costes.md`, que transcribían los correos del 11, 16, 17 y 25-11-2026: el correo del 2026-12-10 dice que, terminado el diccionario, se detectaron incongruencias y contradicciones, que en el PDF «ya está todo arreglado» y que «puede ser que haya que pulir alguna cosa». Es la fuente de F-054 (`_meta.glosario`). Sin datos personales: solo códigos de obra y un importe genérico.

## Índice

1. ABC
2. Planificación inicial
3. Master y versión vigente del master
4. Cierre mensual
5. Fase 0
6. Objetivo
7. Oficina técnica (como origen de un precio o una planificación)
8. Comparativo
9. Liquidatoria (factura o albarán liquidatorio, liquidación del contrato)
10. Costes proporcionales y «generales»
11. Costes indirectos
12. Retención de garantía
13. Incurrido / coste incurrido
14. Almacén
15. Levantamiento / postventa
16. Certificación
17. PEM / PEC
18. Costes amortizables / periodificables
19. DPC
20. Producción (concepto controvertido)
21. Coste pendiente
22. Coste previsto (Fase 0)
23. Recurso
24. Parte
25. Precios contradictorios / órdenes de cambio
26. Previsión
27. Descompuesto / planificado
28. Centro de coste
29. Unidad de compra (No es de uso habitual)
30. Partida / subcapítulo / capítulo
31. Colchón / bolsa del jefe de obra
32. Texto largo (de partida)
33. Descripción larga (de producto)
34. Reimputación (IMPUT)
35. Cuatrimestral / valorada
36. Alarma y ventana Texto (documentos de Sigrid)
37. Estados de documento (Sigrid)
38. Naturaleza
39. Hoja de cierre
40. Contrato interno
41. Forma de pago / vencimiento

## 1. ABC

**Qué es.** La revisión del presupuesto de coste que hace el jefe de obra al arrancar la obra, partida a partida. Se guarda en Sigrid en una versión de Master y, desde ese momento, pasa a ser la versión de referencia de cara a los comparativos y la versión vigente del master hasta la primera cuatrimestral. Es la estimación de costes inicial del jefe de obra.

**Sinónimos.** Estudio Jefe de obra, planificación ABC.

**Cuándo y cómo.** Al inicio de la obra, una vez transcurridos 45 días desde que el presupuesto está subido a Sigrid o desde que se incorpora el jefe de obra, cuando el jefe de obra ya conoce el proyecto y los primeros precios. Se estudian las partidas de mayor peso, hasta sumar el 90 % del importe del presupuesto, incluyendo las instalaciones como partida alzada. El primer ABC es también la base contra la que se calcula el objetivo revisado de los comparativos. En este ABC se realiza también una primera planificación temporal valorada.

**Trampas.**

- El nombre viene de clasificar las partidas por su peso en el presupuesto (análisis ABC o de Pareto): se reestudian a fondo las que suman el 90 % del importe, unas 60 en una obra típica.
- El ABC es planificación, no cierre: no dice lo ejecutado.
- Los indirectos también se replanifican, pero el jefe de obra no puede cambiar los precios unitarios del equipo de obra: los fija control de costes. Es el precio unitario que tienen asociado los recursos de mano de obra (MO) que intervienen en la obra.
- Los ajustes de mediciones y precios se justifican y se consensúan con el jefe de grupo. A partir del ABC, dirección marca objetivos nuevos. Los nuevos objetivos de compras no son lineales, sino que se calculan por unidades de compra u oficios.

## 2. Planificación inicial

**Qué es.** La primera planificación valorada en el tiempo de una obra nueva, hecha a partir del planning contractual, si existe, mientras el jefe de obra prepara el ABC: el coste fase 0 repartido por meses, que después se copia a venta, y sobre esa venta se calculan los proporcionales. Es una valorada teórica, basada en el contrato, que hace el departamento de control de costes para las previsiones de tesorería, la planificación de resultados, etc. Se guarda como versión del master.

**Sinónimos.** «Planif Inicial» (tipo de versión en Sigrid), plan inicial, planificación valorada inicial, valorada inicial, planificación valorada contractual.

**Cuándo y cómo.** Al arrancar la obra, desde la vista «Planificación en el tiempo» del ámbito Coste fase 0, fijando la fecha inicial y el número de periodos. La realiza el departamento de control de costes. Después, la planificación valorada se rehace en cada cuatrimestral (febrero, junio y octubre), consolidando lo ya ejecutado; esas versiones ya no son la inicial.

**Trampas.**

- No es la referencia de comparación de la obra: hasta el ABC siempre se compara contra el master de Oficina técnica o Estudios (son lo mismo), exista o no planificación inicial.
- No siempre existe una planificación inicial. A discreción del departamento de control de costes.
- Tampoco se debe entender como planificación de compras, es solo una planificación valorada en el tiempo.

## 3. Master y versión vigente del master

**Qué es.** El master es el histórico de fotos del presupuesto de coste y venta fase 0 de la obra en un momento del tiempo. Cada foto es una versión numerada (ámbitos 8 de coste y 11 de venta en Sigrid). La versión vigente es la que rige como plan en un mes dado: la última de tipo ABC o Cuatrimestral con fecha anterior a ese mes. Mientras no hay ABC, la referencia para el coste directo es el master de Oficina técnica o Estudios (master 0); para los indirectos y proporcionales, a diferencia del coste directo, el master de referencia inicial es el master v1.

**Sinónimos.** Versiones master. Vigente: plan vigente, master vigente, versión en vigor. El master 0 es el de Oficina técnica o Estudios.

**Cuándo y cómo.** Cada master es una foto del coste o la venta fase 0. Se guarda una al terminar cada cierre mensual (cuando control de costes entrega el resumen de magnitudes), otra con el ABC y otra en cada planificación cuatrimestral; también la planificación inicial, cuando se hace. En la ventana de mantenimiento de fases se anota a qué corresponde cada versión, por ejemplo «cierre octubre-22» o «planificación valorada junio-22».

**Trampas.**

- La versión que vale depende de la pregunta. Para ver cómo ha cambiado el previsto en el mes, fase 0 frente a la versión N-1 (el cierre anterior). Para comparar lo planificado en su momento frente al real, la versión vigente en ese mes (ABC o cuatrimestral), no la última, que ya incorpora lo real de los meses pasados.
- Las versiones de tipo «Cierre mensual» no sustituyen al plan vigente.
- La planificación inicial, cuando existe, se guarda como versión del master pero no es versión vigente: es una valorada teórica para previsiones de tesorería y de resultados. Antes del ABC, la referencia es el master 0 para el coste directo y el master v1 para los indirectos y proporcionales.
- La versión vigente cambia cuando se guarda el ABC y con cada nueva cuatrimestral.
- El master 0 (Oficina técnica o Estudios) es inamovible.
- El master de referencia inicial no es el mismo para todo el coste: master 0 para el coste directo y master v1 para los indirectos y proporcionales.
- En el master, «fase» es el número de versión (v0, v1…), no un mes.
- En los master, la planificación de compras del jefe de obra se guarda en la pestaña «Descomposición»; en fase 0 esa pestaña es la de Estudios y la del jefe de obra es «Planificación compras».

## 4. Cierre mensual

**Qué es.** El proceso de fin de mes que fija la venta y el coste a origen hasta la fecha y la previsión de cómo acabará la obra. Conceptos:

- Venta: el avance de ingresos que nos reconocemos hasta la fecha (producción), siempre en PEC.
- Gasto total: suma de costes directos, costes indirectos y costes proporcionales.
- Beneficio: resultado de restar el gasto total a la venta.

**Sinónimos.** Cierre, cierre económico, cierre de mes, fase de cierre.

**Cuándo y cómo.** Cada mes y por obra, en este orden: crear la fase del mes (del día 1 al último del mes); imputar a su partida todo el coste incurrido (albaranes, proformas, facturas, partes de trabajo y previsiones, así como determinados costes que entran directamente desde contabilidad como asiento contable), que es tarea de los administrativos de obra; meter las mediciones de coste y de venta, que hace el jefe de obra; y calcular los proporcionales y analizar las desviaciones con los informes de cierre (análisis de coste, detalle por partidas, fase 0 frente a master y planificado frente a real), que hace control de costes. Control de costes prepara el resumen de magnitudes y en ese momento se guarda el master del mes. Cada cifra viene en pareja: la del mes y la acumulada a origen.

**Trampas.**

- La factura prevalece sobre el albarán. Un albarán ya facturado solo se tiene en cuenta si su factura es del mes siguiente.
- La medición a origen de una partida no puede superar la de fase 0: si la supera, primero se corrige fase 0.
- El informe de análisis de coste marca desviación si el avance de venta y el de gasto difieren más de un 5 %, o si el precio incurrido se aleja más de un 5 % del precio previsto en fase 0.
- Una versión master de cierre mensual no es plan: no sustituye a la vigente.
- La venta es el avance de ingresos que nos reconocemos y puede no coincidir con la certificación, que es lo que se factura a la propiedad. La venta está siempre en PEC: si hay coeficientes, los lleva.
- Los albaranes con referencia PREV son previsiones que se van anulando en los cierres y se crean de nuevo: no son albaranes pendientes de facturar. Los IMPUT o IMPU son reimputaciones y no cuentan en el análisis de albaranes.
- El coste de Sigrid no cuadra directamente con la hoja de cierre: la hoja añade el almacén (incurrido sin partida asignada) y los amortizables, que van en indirectos.
- Hay obras o fases llevadas con coste incurrido puro, sin mediciones ni precios en las partidas: su valorado sale a cero y no es un error.
- El coste se imputa por el centro de coste de la línea de detalle, que prevalece sobre la obra. Lo normal es que la obra y el centro de coste de la línea coincidan con los de la cabecera del documento, pero excepcionalmente pueden ser diferentes.
- La cifra a origen ya es acumulada: para una serie de meses se suman las cifras del mes, nunca las de origen.
- No confundir con el cierre definitivo de la obra, que se hace al terminarla.

## 5. Fase 0

**Qué es.** La fase del presupuesto que recoge lo previsto a fin de obra en cada momento del tiempo; por lo tanto, es una fase viva del presupuesto, ya sea de coste o de venta. Cada ámbito tiene su fase 0: la de coste recoge las mediciones reales que se van a ejecutar, a precio de coste; sobre ella se planifica, y su pestaña «Planificación compras» es la planificación de compras del jefe de obra. La de venta refleja las mediciones acordadas con la DF, coincidan o no con las reales, y los precios del presupuesto firmado con el cliente, además de las órdenes de cambio aprobadas.

**Sinónimos.** Previsto, presupuesto vivo, fase viva, coste previsto, venta prevista, coste fase 0, venta fase 0.

**Cuándo y cómo.** Para saber cómo está la obra hoy y compararla con el master vigente o con lo ejecutado. También aparece como oferta de referencia dentro de los comparativos, si nos referimos al ámbito coste. La mantiene el jefe de obra, que es quien planifica en ella tanto las mediciones como las compras, y se revisa en cada cierre mensual. Si cambia la venta prevista, hay que recalcular los proporcionales en fase 0.

**Trampas.**

- No guarda historia: cada día se sobrescribe. Para ver cómo era antes hay que ir a su foto en el master.
- Que la medición de coste fase 0 no coincida con la de venta fase 0 no es un error: una es la real y otra la contratada o aprobada por la DF.
- Al adjudicar un comparativo, Sigrid solo actualiza el precio unitario de coste fase 0, nunca la medición. Si se cambian mediciones o se añaden productos en las ofertas, fase 0 no se actualiza.
- No es el master 0 (Estudios). «Fase 0» en los ámbitos reales es el previsto; «versión 0» en el master es Estudios.
- La fase 0 es el planificado actual. El ABC y las cuatrimestrales son fotos del planificado en un momento concreto, guardadas en el master; el master vigente es la referencia para medir desviaciones, no el planificado de hoy.
- La medición a origen de una partida no puede superar la de fase 0: si la supera, primero se corrige fase 0.
- En coste fase 0, la pestaña «Descomposición» (el descompuesto de Estudios) pierde sentido, porque las mediciones se van actualizando. Para comparar con Estudios hay que ir al master 0.

## 6. Objetivo

**Qué es.** El porcentaje de mejora sobre el coste directo de estudio que marca dirección para alcanzar el beneficio previsto de la obra. Hay dos: uno para obra civil y otro para el conjunto de las instalaciones. En cada comparativo se refleja como una oferta ficticia «Objetivo»: una copia de la oferta Oficina técnica con ese porcentaje aplicado como descuento. En teoría, este objetivo se revisará tras el ABC, apareciendo entonces el objetivo revisado, que ya no será lineal, sino que cada unidad de compra tendrá un objetivo diferente; en la práctica, dirección no siempre lo revisa.

**Sinónimos.** Objetivo de compras, coste objetivo, oferta objetivo. ObjetivoRev u objetivo revisado: el que se fija después del ABC.

**Cuándo y cómo.** Dirección lo entrega en la hoja «Objetivo de Compras» al asignar la obra al jefe de obra, y es la referencia de los comparativos hasta el ABC (unos 45 días). Cuando el jefe de obra entrega el ABC, en teoría dirección marca objetivos nuevos y los comparativos pasan a llevar las ofertas «Planificación» y «ObjetivoRev» en lugar de «Oficina técnica» y «Objetivo».

**Trampas.**

- No es un proveedor: no cuenta en el número de ofertantes, la oferta más baja ni el ahorro. Esto en referencia a la oferta objetivo que introducimos en el comparativo.
- Objetivo y ObjetivoRev parten de bases distintas (el estudio o la planificación del jefe de obra). Comparar adjudicaciones de antes y de después del ABC contra «el objetivo» mezcla dos referencias.

## 7. Oficina técnica (como origen de un precio o una planificación)

**Qué es.** El precio o descompuesto que sale del estudio de la oferta, hecho por la oficina técnica. Se importa a Sigrid al adjudicar la obra como coste de estudio y queda bloqueado, solo para consulta. En los comparativos es la oferta ficticia «Oficina técnica».

**Sinónimos.** Estudio, coste de estudio, descompuesto de estudios, OT. Master 0.

**Cuándo y cómo.** Es la referencia de precio de los comparativos hasta que el jefe de obra entrega el ABC (unos 45 días). En la oferta Oficina técnica se ponen la medición y el precio unitario del descompuesto de estudios; si un producto no estaba en el estudio, va a cero. Desde el ABC la sustituye la oferta «Planificación».

**Trampas.**

- Es una referencia interna, no una oferta: se excluye de cualquier análisis de mercado.
- Por defecto el comparativo copia cantidades y precios del DPC (la planificación). Si la planificación ya cambió, hay que poner a mano los de oficina técnica. Es la única oferta del comparativo en la que se puede tocar la medición; en las ofertas reales está prohibido. El propósito de esto es poder contar con un importe exacto de estudios (OT) referente a la unidad que se está comparando.
- Es la referencia inicial del coste directo. Para los indirectos y proporcionales, la referencia inicial es el master v1, no el master 0.
- Los descompuestos de estudio no sirven para planificar: no son productos válidos porque no llevan cuenta analítica ni naturaleza.
- Si una partida no tiene descompuesto de estudios, el precio se estima a partir del de la partida; debe ser un caso residual.
- Para consultar el descompuesto de Estudios hay que ir al master 0: en coste fase 0 la pestaña «Descomposición» pierde sentido porque las mediciones se actualizan.

## 8. Comparativo

**Qué es.** El documento de compras que pone lado a lado las ofertas de varios proveedores para una misma unidad de compra, y deja constancia de a quién se adjudica. Pasa por un circuito de firmas (jefe de obra, jefe de grupo, dirección de compras…) y acaba en contrato.

**Sinónimos.** Comparativo de ofertas, cuadro comparativo.

**Cuándo y cómo.** Siempre se crea desde el Documento de Planificación de Compras (DPC), seleccionando las partidas; si es de instalaciones, se marca ese tipo de comparativo (serie propia, ya que el proceso de firmas es diferente). Se añaden las ofertas ficticias (Oficina técnica o Planificación, y Objetivo u ObjetivoRev, según sea antes o después del ABC) y al menos tres ofertas reales, todas en estado «Recibida» (REB). Después se generan las condiciones, se valida y se firma. Firmado queda en APR, administración genera el contrato y la oferta adjudicada actualiza el precio de coste fase 0. Para compras de menos de 3.000 € existe el comparativo directo, que lleva las ofertas ficticias pero no exige un mínimo de ofertas reales

**Trampas.**

- Dentro hay ofertas ficticias (Oficina técnica o Planificación, Objetivo u ObjetivoRev): pueden ser casi la mitad de las ofertas registradas en Sigrid. El número de ofertantes y el ahorro solo cuentan las reales.
- Prohibido cambiar mediciones o añadir líneas en las ofertas: se cambian en la planificación de compras de la fase 0 y se actualiza el comparativo. Si no, el precio adjudicado no llega a fase 0.
- Un comparativo firmado no se modifica: cualquier cambio pasa por compras.
- Una ampliación lleva el código del comparativo maestro más una letra (A, B…) y solo admite una oferta de la empresa ya contratada.
- Si un comparativo rechazado vuelve al estado inicial, la oferta rechazada se queda en él. Para modificarla hay que duplicarla y proponer la copia, porque Sigrid no deja proponer dos veces la misma oferta. Por eso un mismo proveedor puede aparecer dos veces: el número de ofertantes se cuenta por proveedor, no por oferta.
- Los comparativos de instalaciones tienen serie propia y otro circuito de firmas: al medir plazos o circuitos, hay que separarlos de los de obra civil.
- Al adjudicar, solo se actualiza el precio unitario de coste fase 0, nunca la medición.
- En los comparativos directos puede haber una sola oferta real; eso no es falta de concurrencia. Al medir el número de ofertantes, hay que separarlos de los ordinarios.

## 9. Liquidatoria (factura o albarán liquidatorio, liquidación del contrato)

**Qué es.** El documento final de un contrato de compra, que cierra las cuentas con el proveedor: la factura (o el albarán o proforma) liquidatoria. La liquidación del contrato es el proceso de cerrarlo saldando lo pendiente.

**Sinónimos.** Factura de liquidación, factura última y liquidatoria, factura final, última factura, cierre del contrato. «Carta de liquidación» es la que se pide cuando la última factura no lo indica.

**Cuándo y cómo.** Al terminar los trabajos del contrato. Los administrativos de obra la marcan en Sigrid con una alarma de texto en el documento y avisan por correo al departamento financiero. Hasta la liquidatoria, el IVA de las facturas de los industriales (con o sin aporte de materiales) se difiere; desde ella ya no se difiere y no debería llegar ninguna factura más. Si, por error, la última factura de los trabajos no se pidió como liquidatoria, se pide al industrial una carta de liquidación.

**Trampas.**

- La marca es texto libre de una alarma, no un campo: puede faltar o estar mal escrita.
- Un contrato pendiente de carta de liquidación está cerrado igualmente.
- No confundir con la liquidación de la retención de garantía, la del IVA ni la liquidación final con el cliente.
- Una factura del mismo contrato posterior a la liquidatoria solo es correcta si corresponde a trabajos adicionales encargados después de la liquidación: entonces debe venir como «factura única y liquidatoria», ya no es a origen y se carga a la obra (no es postventa). No confundir con la «factura última y liquidatoria», que es la que cierra el contrato.

## 10. Costes proporcionales y «generales»

**Qué es.** Todos los costes de la obra que se calculan como un porcentaje de la venta. Al adjudicar la obra se cargan en Sigrid los proporcionales de estudio (master 0), a título informativo, y los reales que tendrá la obra (master 1), que después pueden cambiar. Los habituales son un 9 % de estructura, un 1 % de postventa (2 % en viviendas) y otros como el TRC, los avales o la contratación, además de los gastos de delegación o de calidad y medioambiente. Algunos son directamente imputables a la obra (avales, TRC); otros son una tasa de aportación al sostenimiento de la estructura (el 9 %). En el árbol de Sigrid se ven en verde. En el cuadro de cierre aparecen como «Generales»; el 9 % de estructura es la aportación de la obra a los gastos generales de la empresa

**Sinónimos.** CP, gastos proporcionales, periodificables, «Generales».

**Cuándo y cómo.** En cada cierre, con la venta del mes ya cerrada (candado), desde el coste del mes con Acciones → Calcular periodificables. Lo mismo en coste fase 0, porque si cambia la venta prevista cambian los proporcionales de toda la obra; en fase 0 no hace falta cerrar la fase. También se recalculan al hacer cada planificación valorada. Los calcula el departamento de control de costes.

**Trampas.**

- Se calculan sobre la venta: si se lanzan antes de meter y cerrar la venta del mes, salen mal.
- Olvidar recalcularlos en fase 0 deja el previsto de la obra descuadrado y la vista resumen de Sigrid con cifras erróneas.
- En el cierre se llaman «Generales», pero no son los gastos generales de la empresa en sí: son la parte que se imputa a la obra.
- La referencia inicial de los proporcionales es el master v1, no el master 0, que es solo informativo.
- El 1 % (o 2 %) de postventa es una provisión, no el coste real de postventa.
- En Sigrid, «periodificables» son los proporcionales; no hay que confundirlos con los amortizables de la hoja de cierre.
- Los GG del presupuesto de venta al cliente (el GG+BI que separa el PEM del PEC) son un coeficiente de venta, no un coste
- Algunos proporcionales, como los avales o la postventa, son provisiones: el coste real entra después por asiento contable y la diferencia con lo provisionado genera un resultado

## 11. Costes indirectos

**Qué es.** Los costes de la obra que no se asignan a una unidad de obra concreta, sino a la obra en su conjunto, y que dependen sobre todo de su duración. Son el equipo de obra (jefe de grupo, jefe de obra, encargado, capataz, técnico de prevención, administrativo…), las casetas, los medios auxiliares comunes y partidas como las tasas de ocupación de vía o las sanciones. En el árbol de Sigrid se ven en azul; los directos van en negro y los proporcionales en verde.

**Sinónimos.** Indirectos, CI, costes indirectos de obra, gastos de obra.

**Cuándo y cómo.** Se planifican en el estudio y se replanifican en el ABC y en cada cuatrimestral. El jefe de obra replanifica plazos y cantidades, pero los precios unitarios del equipo de obra los fija control de costes. Se imputan mes a mes mientras dura la obra, sobre todo con los partes de trabajo del equipo de obra y, en algunas partidas, con asientos contables que llegan de financiero.

**Trampas.**

- La referencia inicial es el master v1, no el master 0 (igual que en los proporcionales).
- La hoja de cierre suma a los indirectos los amortizables, que no están en Sigrid.
- Dependen del plazo, no de la producción: si la obra se alarga, el indirecto crece aunque la venta no cambie.
- No son los proporcionales ni los «Generales» del cuadro de cierre (término 10).
- Los avales no son indirectos aunque su coste real entre por asiento contable: son un proporcional provisionado (término 10).

## 12. Retención de garantía

**Qué es.** Un porcentaje que se descuenta del pago de cada factura o certificación como garantía de buena ejecución, y se devuelve al acabar el plazo de garantía. Va en dos sentidos: la que retenemos a los proveedores (dinero que les debemos) y la que nos retiene el cliente (dinero que nos debe).

**Sinónimos.** Retención, fondo de garantía, garantía retenida.

**Cuándo y cómo.** El porcentaje y el vencimiento los fija cada contrato. La retención se practica en cada factura o certificación. A los subcontratistas les suele vencer a los 12 meses de la RPO (recepción provisional de la obra), salvo que el contrato diga otra cosa. La que nos retiene el cliente depende de su contrato: suele ser también un año desde la RPO, pero puede ser de 15 meses o de otro plazo. La devolución no es automática: el industrial debe solicitarla expresamente a Ruesma con el modelo corporativo, y se inicia un proceso de validaciones. Si el contrato lo prevé, al terminar la obra el industrial puede entregar un aval por el importe retenido, y entonces se le devuelven las retenciones antes de su vencimiento.

**Trampas.**

- No mezclar los dos sentidos: retenido a proveedores y retenido por clientes son saldos opuestos.
- El saldo vivo a proveedores que manda es el de contabilidad, no el de los efectos.
- La retención que figura en el albarán y la de su factura son la misma: no se suman.
- No es la retención de IRPF ni otros descuentos que aparecen en la factura.
- El vencimiento se cuenta desde la RPO, no desde la fecha de cada factura. Mientras la obra no tenga RPO, la retención no tiene fecha de vencimiento cierta.
- Que una retención haya vencido no significa que se haya devuelto: la devolución exige la solicitud del industrial y las validaciones
- Los cargos de postventa (notas de cargo) se descuentan de la retención: reducen lo que se le devuelve al industrial, pero no son una devolución
- Una retención devuelta antes de vencer puede ser correcta: el industrial la ha sustituido por un aval. La garantía sigue existiendo, ahora en forma de aval. No es un error ni un pago anticipado indebido.
- Las facturas de industriales llevan retención aunque vayan fuera de contrato.

## 13. Incurrido / coste incurrido

**Qué es.** Es el coste registrado e imputado a una unidad de coste, sea capitulo, subcapitulo o partida, a una fecha de cierre. Lo integran todos los documentos de compra: albaranes no facturados (incluye proformas), facturas recibidas y partes de trabajo, prevaleciendo para el cálculo del mismo el documento factura. Para determinadas partidas de costes indirectos (tasas ocupación de vía, avales, sanciones, etc) el coste incurrido lo componen, además de los anteriores, los asientos contables (sin documentos) registrados. El coste incurrido es también el importe del coste incurrido en el cierre de obra (mes n), ya sea a origen o parcial.

**Sinónimos.** Coste real, coste incurrido, coste imputado, «lo que se ha gastado», coste de la fase, y lo creativo que se quiera poner alguno.

**Cuándo y cómo.** Se puede calcular en cualquier momento el coste total incurrido, pero lo normal es que se fije en cada cierre mensual. La fase de coste del mes, una vez cerrada, es la cifra de referencia para contrastarlo con los documentos. Lo alimentan los administrativos de obra al registrar albaranes y proformas, previsiones de coste, partes de trabajo y asientos que llegan del dpto financiero (solo indirectos y promoción delegada).

**Trampas.**

- No es lo facturado. Cuenta lo entregado por su fecha de entrega, aunque la factura llegue el mes siguiente.
- Manda la imputación de la factura. Si la factura pasa un albarán a otra partida, el incurrido se mueve con ella. Por eso, sumar albaranes por partida no cuadra. Si el documento albaran facturado de fecha “mes n” se ha facturado con fecha “mes n+1” el documento que prevalece en cierre del “mes n” es el albarán.
- Incluye las previsiones (albaranes PREV o «PREVISION»). Cuentan como incurrido, pero no son pendiente de facturar.
- Un documento registrado después de cerrar un mes entra en el mes siguiente. El incurrido a origen es correcto, pero el del mes queda desplazado.
- No es el valorado. El valorado es la medición por el precio de la partida, y no siempre coincide con el incurrido. En el coste real de Sigrid, el precio unitario es el resultado de dividir el incurrido entre la medición, no un precio contratado.
- Centro coste y obra no coinciden: Se imputa por el centro de coste de la línea de detalle, que prevalece sobre el campo obra.
- Almacén: coste incurrido sin partida asociada en las líneas registradas.

## 14. Almacén

**Qué es.** El coste incurrido de una obra que no tiene partida asociada en sus líneas registradas. Es una parte del incurrido (ver «Incurrido / coste incurrido», término 13).

**Sinónimos.** Acopio, incurrido sin partida, coste sin partida, «lo que está en almacén».

**Cuándo y cómo.** Aparece cuando un albarán, una proforma, una factura o un parte se registran sin partida en sus líneas. En cada cierre, la hoja de cierre lo recoge en una línea aparte («Almacén»), separada del coste por partidas. Al terminar la obra, a veces se pasa directamente al coste directo sin llegar a imputarlo a partidas.

**Trampas.**

- Sigue siendo coste incurrido de la obra: no tener partida no lo saca del coste.
- Si se suma el incurrido partida a partida, no aparece, pero el total de la obra sí lo incluye. Es una de las causas de que el coste por partidas de Sigrid no cuadre con la hoja de cierre.
- En almacén solo debe quedar lo acopiable; lo que no es acopiable debe imputarse a su partida.
- Tiene implicaciones fiscales a cierre de año: es un coste que no se considera gasto en la cuenta de resultados.

## 15. Levantamiento / postventa

**Qué es.** Los costes de postventa de las obras en periodo de garantía. Tiene dos vertientes:

- El coste provisionado durante la vida de la obra, que es un porcentaje de la venta. Ahorramas suele cargar el 0,5%, Viviendas 2% y el resto de las obras el 1%.
- El coste incurrido propio de los trabajos de repasos en periodo de garantía, que va contra esa bolsa provisionada. Es el coste de levantamiento o postventa propiamente dicho, el incurrido que se destina a atender todas las reparaciones en periodo de garantía.

A efectos prácticos, el coste de levantamiento y el de postventa se equiparan, aunque la postventa puede ser algo más amplia: puede englobar trabajos adicionales que paga el cliente.

**Sinónimos.** Postventa, PV, provisión de postventa, incurrido de postventa.

**Cuándo y cómo.**

- Provisión. Se dota durante la obra como coste proporcional sobre la venta: lo habitual es el 1 %, el 0,5 % en las obras de Ahorramas y el 2 % en las de viviendas.
- Coste real. Se carga en el centro de coste POSTV2, imputado a su obra (en forma de partida) y llega en los incurridos mensuales de postventa.
- Seguimiento. En el cuadro de levantamiento (una pestaña por año) y en el cuadro de mando de obras (provisionado).
- Cargos a industriales. De los incurridos salen las notas de cargo, que se recogen en el «Resumen cargos PV» y se aplican como cargos y abonos sobre sus retenciones.
- Liquidaciones. El paso final son las liquidaciones, provisionales o definitivas, a los industriales.

**Trampas.**

- Un cargo de postventa sobre la retención de un industrial no es una devolución de retención: reduce lo que se le debe.
- Las notas de cargo (NTC) antiguas están dadas de alta en Sigrid como albaranes codificados con NTC; hay que contarlas al revisar saldos de retenciones y cargos de postventa.
- El coste real de postventa no se carga en la obra en garantía, sino en el centro de coste POSTV2.
- Los trabajos adicionales de postventa que paga el cliente no consumen la provisión: tienen su propia venta.
- No confundir la provisión (lo dotado) con el coste real de postventa (lo gastado).

## 16. Certificación

**Qué es.** Documento que certifica el nivel de avance de ejecución de la obra, con el que se factura al cliente, e incluye las mediciones acordadas con la dirección facultativa o la propiedad, coincidan o no con las realmente ejecutadas, y los precios del contrato firmado con el cliente. En Sigrid tiene su propio ámbito, «Certificación». Las certificaciones se emiten “a buena cuenta”, lo que supone que cualquier medición es provisional y se puede volver a revisar en cualquier momento. En ocasiones la facturación es independiente de la certificación (por ej., facturación por hitos).

**Sinónimos.** Cert., certificación a origen, certificación a cuenta, lo certificado, relación valorada.

**Cuándo y cómo.** Cada mes. Se certifica con los criterios del cliente, que se definen en los contratos de obra (expedientes) de Sigrid: el importe adjudicado y los coeficientes de cada uno, de modo que unas unidades llevan unos coeficientes, otras llevan otros y otras ninguno (por ejemplo, por el ICIO). Según la obra, se certifica de una de dos formas:

- En PEC (ejecución por contrata): directamente al precio final, con los coeficientes ya incluidos.
- En PEM (ejecución material): los coeficientes (GG, BI…) se aplican aparte. En estas obras, como las de Ahorramas, se usa además el ámbito «Certificación PEC», que nos permite comparar homogéneamente con el avance de venta.

**Trampas.**

- No es la producción (venta): lo certificado puede ir por delante o por detrás de ella. Eso origina un adelanto de certificación o una obra ejecutada pendiente de certificar (OEPC)
- Certificado, facturado y cobrado son tres cifras distintas; restarlas da una medida con nombre propio (certificado sin facturar, facturado sin cobrar), nunca un total.
- La venta está siempre en PEC, con coeficientes; la certificación puede ir en PEC o en PEM. Solo se comparan en PEC (en las obras que certifican en PEM, con el ámbito Certificación PEC).
- Antes de comparar o sumar certificaciones de distintas obras, hay que saber si cada una certifica en PEM o en PEC; si no, se mezclan importes con y sin coeficientes.

## 17. PEM / PEC

**Qué es.** Son las dos formas de expresar el presupuesto de venta de una obra.

- El PEM (presupuesto de ejecución material) es la suma de las mediciones por los precios unitarios de las unidades de obra, más las partidas alzadas, sin gastos generales ni beneficio industrial.
- El PEC (presupuesto de ejecución por contrata) es el PEM más los gastos generales (GG) y el beneficio industrial (BI). En contratación pública los GG van del 13 % al 17 % y el BI es del 6 %, de ahí el 1,19 habitual.

Ninguno de los dos incluye el IVA, que se aplica después sobre el PEC.

**Sinónimos.** Ejecución material, ejecución por contrata. «Sin coeficientes» (PEM) y «con coeficientes» (PEC).

**Cuándo y cómo.**

- Venta (producción). En Sigrid los precios unitarios de venta (ámbito Venta, fase 0 y master de venta) son siempre PEC, con todos los coeficientes incluidos. La venta (producción) está siempre en PEC y es la base de los cierres y del beneficio.
- Columna Imp+Coe. Cuando la obra tiene coeficientes de contrato, el ámbito Venta muestra una columna «Imp+Coe» (importe más coeficientes). Pierde su sentido, porque los precios ya son PEC.
- Coeficientes. Se definen en cada contrato de obra (expediente) con el cliente. Una obra puede tener varios contratos con coeficientes distintos (por ejemplo, 1,07 y 1,24 en la 0676-B), y hay unidades sin coeficiente (por ejemplo, por el ICIO).
- Certificación. Se certifica según lo que diga el contrato.
- La mayoría de las obras certifican directamente en PEC, igual que la venta (producción), y se comparan sin más.
- Cuando hay que facturar en PEM (Ahorramas y algunas otras), el ámbito Certificación queda en PEM y no es comparable con la venta (producción). Por ejemplo, no se ve el adelanto de certificación. Para eso se crea el ámbito «Certificación PEC», con las mismas mediciones y los precios ×1,19, que permite comparar certificación y venta (producción) en términos homogéneos.

**Trampas.**

- Un importe en PEM no se compara con uno en PEC: la diferencia es el coeficiente, no una desviación.
- La columna Imp+Coe (en el datamart, el «importe oficial» de la venta) aplica el coeficiente sobre precios que ya son PEC, así que lo duplica. No se usa para cierres, venta (producción) ni beneficio. Cuando el datamart habla de venta «sin coeficientes», se refiere a la venta en PEC tal como está en Sigrid, sin ese coeficiente añadido encima.
- El adelanto de certificación (o la obra ejecutada pendiente de certificar) se calcula siempre comparando en PEC. En las obras que facturan en PEM, la comparación se hace con el ámbito Certificación PEC, no con el ámbito Certificación.
- El 1,19 no vale para todo: hay que mirar el coeficiente del contrato de cada unidad.
- Entre Certificación ×1,19 y Certificación PEC puede haber pequeños desajustes por redondeo; no son errores.
- Los GG del PEC son un coeficiente de venta, no un coste. No se confunden con los «Generales» del cierre, que son los costes proporcionales (término 10).
- El PEM y el PEC son venta, no coste. El margen es la venta (producción) en PEC menos el coste.
- Si el contrato se adjudica con baja sobre el PEC de licitación, el importe contratado no es el PEC del proyecto.
- Antes de sumar certificaciones de varias obras hay que saber si cada una certifica en PEM o en PEC.

## 18. Costes amortizables / periodificables

**Qué es.** Son dos cosas distintas que se suelen nombrar juntas.

- Amortizables. Son costes indirectos que se incurren de una vez o al principio de la obra, pero dan servicio durante toda ella. En general son los que se registran en Sigrid dentro del capítulo «Infraestructuras»: implantación, casetas, vallados, implantación de grúas, acometidas e imagen corporativa. En el cierre no se llevan enteros al mes en que se incurren: la hoja de cierre los reparte a lo largo de la obra.
- Periodificables. En Sigrid es el nombre de la acción «Calcular periodificables», que calcula los costes proporcionales sobre la venta (producción). Están explicados en el término 10.

**Sinónimos.** Amortizables: infraestructuras, costes de implantación, costes a amortizar. Periodificables: proporcionales.

**Cuándo y cómo.**

- Amortizables. El coste se incurre en Sigrid en las partidas del capítulo Infraestructuras, a medida que llegan albaranes y facturas. En cada cierre, la hoja de cierre los amortiza dentro de los indirectos, de una de dos formas:
- Unos, en proporción al avance de la venta (producción). El porcentaje de avance se aplica sobre el coste total previsto en fase 0, no sobre lo incurrido a la fecha. En ocasiones la fórmula no se aplica literalmente, sino condicionada a que la partida tenga ya algún coste incurrido; mientras no lo tenga, se amortiza cero.
- Otros, como las casetas, linealmente durante la vida de la obra.

Las fórmulas se definen en la hoja de cierre de cada obra.

- Periodificables. Se calculan en cada cierre, con la venta (producción) del mes ya cerrada, desde Coste → Acciones → Calcular periodificables. También se calculan en coste fase 0 y al hacer la planificación valorada.

**Trampas.**

- «Periodificable» y «amortizable» no son lo mismo: uno es un cálculo de Sigrid sobre la venta (producción) y el otro, un reparto en el tiempo que hace la hoja de cierre.
- La amortización está en la hoja de cierre, no en Sigrid. Junto con el almacén (término 14), es una de las causas de que el coste de Sigrid no cuadre con el de la hoja de cierre.
- El incurrido del capítulo Infraestructuras en Sigrid no es el coste que pesa en el resultado del mes: para eso hay que ir a la hoja de cierre.
- Cuando se amortiza por avance, se reparte el coste total previsto en fase 0, no el incurrido en cada momento. Si cambia el previsto, cambia lo amortizado a origen.
- Un amortizable a cero con la obra en marcha no es necesariamente un error: si la partida aún no tiene coste incurrido, la hoja puede no amortizar nada aunque haya avance de venta (producción).
- Pesa sobre todo al principio. Con la implantación, lo incurrido en Sigrid va muy por delante de lo amortizado, y en esos meses la comparación entre el avance del coste y el de la venta (producción) da una desviación falsa.
- Cada hoja de cierre tiene sus propias fórmulas; no hay una regla única para todas las obras.
- No todo lo amortizable está siempre en Infraestructuras, ni todo lo que está en Infraestructuras se amortiza: es la regla general, no un criterio automático.

## 19. DPC

**Qué es.** El documento de planificación de compras de Sigrid. Transcribe literalmente la planificación de compras del jefe de obra en coste fase 0, línea a línea, con las cantidades ya llevadas a comparativo y a contrato y las pendientes de comparativo y de contrato. Cada línea lleva además dos campos de referencia: «Can ref» y «Pre ref», que son la medición y el precio de esa línea en el último master guardado. Hoy no se usan, porque los masters guardados no son referencia para comprar.

**Sinónimos.** Documento de planificación de compras, planificación de compras, necesidades de compra.

**Cuándo y cómo.** Lo alimenta el jefe de obra desde la pestaña «Planificación compras» de cada partida de coste fase 0. Los comparativos se crean siempre desde el DPC, seleccionando las partidas, y por defecto copian de él cantidades y precios. Existen dos series de comparativos: al crearlo se indica específicamente cuando se trata de compra de instalaciones (serie COMINST); el resto va a la serie general.

**Trampas.**

- «Can ref» y «Pre ref» no son una referencia de compra: no se comparan con lo adjudicado ni con lo planificado para medir desviaciones.
- El precio de la línea es el planificado por el jefe de obra hasta que se adjudica una oferta y se genera el contrato. En ese momento Sigrid actualiza el precio con el de la oferta adjudicataria. Por tanto, una línea sin contrato lleva precio planificado y una con contrato lleva precio adjudicado: no se comparan como si fueran lo mismo.
- El código 2 sirve al jefe de obra para agrupar sus compras y viaja hasta el albarán.
- Las mediciones se cambian en la planificación de compras, no en las ofertas del comparativo. Si se cambian en la oferta, el precio adjudicado no llega a fase 0.
- Sirve para ver qué queda por comparar y por contratar, no lo que queda por gastar.

## 20. Producción (concepto controvertido)

**Qué es.** El avance del ingreso de cada unidad de obra en base a lo realmente ejecutado, aplicado sobre la medición de venta contratada. Se valora a precio de venta fase 0, en PEC. Por ejemplo: se contratan 3.000 m², la medición real a ejecutar es de 4.000 m² y ya se han ejecutado 2.000 m². El avance es del 50 % y la venta es de 1.500 m². Se registra en el ámbito Venta, fase del mes.

**Sinónimos.** Venta, “producción real”, obra ejecutada, venta del mes / a origen. “producción real” entre comillas ya que NO es siempre una realidad.

**Cuándo y cómo.** En cada cierre se meten las mediciones de venta del mes en la fase de venta y se cierra con candado. Sobre esa cifra se calculan los proporcionales y el beneficio.

**Trampas.**

- Se suele confundir con la medición ejecutada valorada a precio de venta, pero no es eso: es el ingreso que nos reconocemos en cada partida. En un presupuesto cerrado a veces se vende lo que no se ejecuta y se ejecuta lo que no se vende. En un presupuesto abierto la venta puede ser mayor que lo realmente ejecutado, porque es lo que intentamos que reconozca la DF.
- No es la certificación. La producción es el avance de ingresos que nos reconocemos; la certificación es lo que facturamos a la propiedad. La diferencia es obra ejecutada pendiente de certificar, o certificada de más.
- La medición de venta a origen no puede superar la de venta fase 0 a nivel de partida. Si la supera, primero la propiedad tiene que aprobar ese incremento y después hay que corregir fase 0.
- La medición realmente ejecutada es la del coste real, no la de venta.
- En Sigrid la venta del cierre puede meterse a origen, y entonces calcula el parcial, o en parcial, y entonces calcula el origen.

## 21. Coste pendiente

**Qué es.** Lo que falta por gastar hasta terminar la obra: el coste fase 0 menos el coste incurrido a origen, partida a partida.

**Sinónimos.** Pendiente, coste por incurrir, resto por ejecutar, coste a terminar.

**Cuándo y cómo.** En cada cierre, para revisar que la previsión a fin de obra se sostiene. En cada cuatrimestral se reparte en el tiempo.

**Trampas.**

- Es una resta: si fase 0 no está al día, el pendiente no es correcto.
- Un pendiente negativo en una partida significa que el incurrido ya supera lo previsto. Hay que corregir fase 0, no dejarlo así.
- No es lo pendiente de pagar ni de facturar. Tampoco es lo contratado pendiente de recibir.
- La analítica solo recoge lo contabilizado o imputado. Si hay albaranes en PDT o COM, facturas en REC o COM, o partes sin pasar a IMP, el incurrido sale más bajo y el pendiente más alto de lo real.

## 22. Coste previsto (Fase 0)

**Qué es.** El coste total con el que se espera acabar la obra: el incurrido a origen más el pendiente. Es el coste fase 0.

**Sinónimos.** Previsto, coste fase 0, coste a fin de obra, previsión final.

**Cuándo y cómo.** Está vivo: se va actualizando cada día con las contrataciones y las contingencias que surgen en obra. En el cierre, junto con la venta prevista, da el beneficio previsto de la obra. Para medir la desviación, mientras la obra no tiene ABC se compara con el máster 0 en coste directo y con el máster v1 en indirectos y proporcionales. Desde el ABC, se compara con el último ABC o cuatrimestral anterior al mes que se analiza.

**Trampas.**

- Cuando el jefe de obra entrega el ABC, su coste planificado se convierte en el coste fase 0. A partir de ese momento el previsto sigue vivo y se aleja del ABC, que queda guardado en su máster como referencia. Esas diferencias, y las que hay con el estudio inicial de oficina técnica, son justo lo que se analiza.
- No confundir con albarán «previsión», que es un documento de coste del cierre.
- Si no se recalculan los proporcionales en fase 0, el previsto queda descuadrado.

## 23. Recurso

**Qué es.** En Sigrid, un recurso es la ficha de mano de obra (cada trabajador) o de un recurso auxiliar (gasoil, teléfono, casetas o cajas de obra, vehículos), con sus tipos de hora y sus precios. Es lo que se mete en los partes de trabajo. No es una línea del descompuesto: las partidas se descomponen en productos del catálogo, y cada producto está vinculado a su naturaleza y a su cuenta analítica.

**Sinónimos.** Ficha de recurso

**Cuándo y cómo.** Los recursos se dan de alta por empresa. Cada tipo de hora lleva una cuenta analítica de cargo y una contrapartida (centro de coste y cuenta analítica), que sirven para descargar los partes contra el coste real de nómina. Los precios se actualizan cada cierto tiempo.

**Trampas.**

- No confundir con producto. Coloquialmente se llama «recurso» a cualquier elemento del descompuesto, pero en Sigrid el descompuesto se hace con productos.
- Un mismo código de recurso puede existir en varias empresas (Ruesma, Porsan…) y corresponder a recursos distintos.
- Entre dos cambios de precio, todas las líneas de parte del mismo recurso y tipo de hora deben llevar el mismo precio unitario. La excepción es la obra GG, donde se imputan las incidencias con importes reales.
- La analítica de un vehículo (CM.VE…) es del vehículo, no del trabajador que lo tenga asignado en ese momento.

## 24. Parte

**Qué es.** El parte de trabajo: el registro de las horas o jornadas del personal y de los recursos auxiliares, imputado a partidas y valorado a precio de coste. Es uno de los documentos de coste del cierre, junto con los albaranes, las facturas y las previsiones. El parte contiene el registro de todos los recursos que han tenido dedicación a una obra. Generalmente el parte de trabajo es mensual y dentro se registran líneas diarias (personal operario) y líneas a final de mes para contemplar los recursos que entran por porcentajes.

**Sinónimos.** Parte de trabajo, parte diario (operarios), parte de horas, dedicación

**Cuándo y cómo.** Durante el mes se van grabando en Sigrid las líneas diarias del personal operario, con la partida de cada hora. A final de mes, antes del cierre, se añaden las líneas de los recursos que entran por porcentajes. El precio unitario viene casi siempre de la ficha del recurso; las excepciones son la caja de obra y los kilómetros. El parte pasa por varios estados: en CER (cerrado) ya no se puede editar, pero solo al pasar a IMP (imputado) se genera el asiento contable y, con él, el asiento analítico que abona la cuenta CP del trabajador.

**Trampas.**

- Un parte que no se graba antes del cierre es coste que no aparece.
- Un parte en CER todavía no está en la analítica. Si faltan asientos analíticos, lo probable es que haya partes sin pasar a IMP.
- Los partes se imputan a su partida, de coste directo o indirecto. La excepción es la obra GG, donde no se ponen partidas.

## 25. Precios contradictorios / órdenes de cambio

**Qué es.** Un precio contradictorio es un precio nuevo para una unidad de obra que no estaba en el presupuesto del contrato, y se pacta con la DF y la propiedad. Una orden de cambio es una modificación aprobada del alcance: unidades nuevas, cambios de medición o de solución.

**Sinónimos.** PC, contradictorio, precio nuevo; OC, modificado, adicional, unidades nuevas, adenda.

**Cuándo y cómo.** Cuando aparece una unidad no prevista, se valora con su descompuesto de coste y su precio de venta, y se negocia. Una vez aprobada, la venta entra en venta fase 0 y el coste en coste fase 0.

**Trampas.**

- La venta fase 0 puede incluir contradictorios en trámite, aún no aprobados. Si no se aprueban, o se aprueban por menos, la venta y el beneficio previstos están inflados. Conviene saber cuáles son y seguirlos aparte.
- Si no se mete en venta fase 0 hasta que se aprueba y el coste ya se está incurriendo, la obra parece peor de lo que es.
- La obra ejecutada sin contradictorio aprobado es un riesgo de cobro.
- Lo que está en el texto largo de la partida no es contradictorio y no puede cobrarse aparte (ver término 32).
- Un incremento de medición aprobado por la propiedad debe meterse primero en venta fase 0. Sin eso, la medición de venta a origen no puede superarla (ver término 20).

## 26. Previsión

**Qué es.** Una previsión es un documento de coste provisional que se imputa en el cierre para recoger coste ya incurrido cuyo albarán o factura todavía no ha llegado. Se da de alta como albarán con «PREV» en la referencia.

**Sinónimos.** Previsión de coste, albarán PREV, provisión

**Cuándo y cómo.** En el cierre del mes, por partida y por proveedor, cuando se sabe que hay coste ejecutado sin documento. Las previsiones se van anulando en los cierres y se crean otras nuevas. Si la previsión corresponde a un coste real, se anula cuando llega su albarán o factura, pero no siempre es así.

**Trampas.**

- Si no se anula al llegar la factura, el coste se duplica.
- No es el «previsto» (fase 0) ni la previsión a fin de obra.
- Debe ser temporal: una previsión con meses de antigüedad hay que revisarla.
- Los albaranes PREV no son albaranes pendientes de facturar. La referencia puede llevar prefijo, como «XXPREV» o «XXX PREV».
- A veces se meten previsiones ficticias para guardar un colchón. Si no se consumen, acaban llevándose a beneficio (ver término 31).

## 27. Descompuesto / planificado

**Qué es.** El descompuesto es el desglose de una partida en productos, con sus cantidades y precios, que suman su precio unitario. El planificado es el descompuesto de coste fase 0 que hace el jefe de obra, es decir, su planificación de compras.

**Sinónimos.** Descomposición; planificación de compras, DPC (Documento de Planificación de Compras).

**Cuándo y cómo.** El jefe de obra lo rehace en el ABC y lo va modificando según las necesidades de la obra. Desde el DPC se crean los comparativos. Hasta que se adjudica la oferta, el precio de cada línea es el que planificó el jefe de obra; al generarse el contrato, Sigrid lo actualiza con el de la oferta adjudicataria.

**Trampas.**

- Hay varios descompuestos: el de estudio (oficina técnica), que se guarda en el máster V0 y no se toca; el de coste fase 0 (el planificado); y los guardados en cada máster.
- En coste fase 0, la pestaña «Descomposición» es el descompuesto de estudios y la pestaña «Planificación compras» es el planificado del jefe de obra. Pero en los másters la planificación de compras se guarda en una pestaña llamada «Descomposición», y eso se confunde fácilmente.
- «Planificado» también se usa para la planificación en el tiempo. Sin contexto, es ambiguo.
- Los productos del descompuesto de estudios no son productos válidos: no tienen cuenta analítica ni naturaleza.
- Un producto que se añade en una oferta del comparativo no llega a fase 0. Hay que planificarlo antes en fase 0.
- Un mismo producto puede estar en varias partidas, y entonces el incurrido hay que repartirlo bien entre ellas.

## 28. Centro de coste

**Qué es.** La unidad contable a la que se imputa el coste. En Ruesma, el centro de coste tiene el mismo código que la obra (por ejemplo, 0729): al crear una obra se crean también su centro de coste y su almacén, con el mismo código. Cada centro de coste se desarrolla como un árbol de cuentas analíticas:

- C · Costes
- CD · Costes directos: materiales, maquinaria (alquiler, compra, reparaciones), subcontrata de mano de obra, subcontrata con materiales y medios auxiliares.
- CI · Costes indirectos: consumos, infraestructura, maquinaria ajena y propia, mano de obra indirecta, seguridad y salud, trabajos profesionales externos y otros.
- CP · Costes proporcionales.
- I · Ingresos.

Cada línea de coste se imputa a una cuenta de ese árbol, que se escribe como centro.cuenta; por ejemplo, 0719.CDQA12 es maquinaria en alquiler de la obra 0719. La postventa y la estructura tienen sus propios centros.

**Sinónimos.** CC, centro, código de obra.

**Cuándo y cómo.** Todo documento de coste lleva su centro y su cuenta analítica, tanto en la cabecera como en cada línea de detalle.

**Trampas.**

- Aunque el código coincida con el de la obra, en la línea de detalle el centro de coste y la obra son campos distintos, y el coste se registra por el centro. Si el administrativo teclea mal el centro, el coste va a la obra equivocada y descuadra dos obras a la vez.
- La cabecera y las líneas deben coincidir en obra y centro de coste. Las excepciones son los gastos que se reparten entre obras, como el alquiler de un vehículo o una compra puntual de ferretería.
- Una obra puede existir en otra empresa del grupo (por ejemplo, una copia en Porsan). Hay que usar la ficha de Ruesma.
- El coste real de postventa de una obra va al centro POSTV2 (término 15), así que no aparece en el centro de la obra original.

## 29. Unidad de compra (No es de uso habitual)

**Qué es.** Una agrupación de productos, de una o varias partidas, que se contratan juntos con un mismo proveedor. Es la unidad sobre la que se hace un comparativo.

**Sinónimos.** UC, paquete de compra, lote.

**Cuándo y cómo.** Las unidades de compra se definen en el DPC al preparar los comparativos. Tras el ABC, el objetivo revisado se fija por unidad de compra, no con un porcentaje lineal para toda la obra.

**Trampas.**

- Si un mismo comparativo incluye productos de varias unidades de compra, hay que meter el objetivo de cada unidad de compra por separado

## 30. Partida / subcapítulo / capítulo

**Qué es.** Son los tres niveles del presupuesto. El capítulo es el nivel superior (por ejemplo, Estructura) y el subcapítulo es una subdivisión del capítulo. La partida es la unidad de obra, con su medición, su unidad y su precio: es el nivel en el que se mide, se planifica y se imputa el coste.

**Sinónimos.** Partida: unidad de obra. Capítulo: grupo, apartado.

**Cuándo y cómo.** Siempre: el coste y la venta se trabajan por partida, y los informes agregan por capítulo. En venta, cada capítulo o partida lleva asociado su contrato de venta (columna «Cto.» del seguimiento), y cada contrato puede tener coeficientes distintos.

**Trampas.**

- El árbol de coste y el de venta no tienen por qué coincidir partida a partida: hay partidas de coste sin venta y de venta sin coste.
- Los indirectos y los proporcionales también son capítulos del árbol de coste.

## 31. Colchón / bolsa del jefe de obra

**Qué es.** El margen que el jefe de obra se reserva sin declararlo, para absorber desviaciones futuras: coste previsto inflado en alguna partida, o una partida de imprevistos.

**Sinónimos.** Colchón, bolsa, reserva, imprevistos.

**Cuándo y cómo.** Suele aparecer en el ABC y crecer en los cierres. Control de costes lo detecta por partidas con pendiente sin justificar, o por precios de fase 0 muy por encima de lo adjudicado. En los cierres se mete a veces como previsiones ficticias, que, si al final no se consumen, se llevan a beneficio.

**Trampas.**

- Infravalora el beneficio previsto, y la obra da el beneficio tarde y de golpe cuando se libera.
- Al estar repartido en varias partidas no se ve en el total: hay que buscarlo partida a partida, comparando el ABC, las cuatrimestrales y el cierre definitivo.
- Si un comparativo se adjudica por debajo y fase 0 no baja, el ahorro se convierte en colchón.
- La distancia entre el ABC y el objetivo de compras no es colchón por sí misma: el objetivo es solo una referencia de hacia dónde debe tender el coste.
- Las instalaciones se contratan en Central, no las contrata el jefe de obra, así que su ahorro no lo puede esconder él.
- Los costes indirectos no se suelen contratar (son sobre todo coste interno), así que es difícil demostrar un colchón en ellos comparándolos con contratos.

## 32. Texto largo (de partida)

**Qué es.** La descripción completa de la unidad de obra en el presupuesto: qué incluye, materiales, ejecución y criterio de medición. El texto corto o resumen solo la nombra.

**Sinónimos.** Descripción de la partida, texto del presupuesto, texto de la unidad.

**Cuándo y cómo.** Define el alcance contratado. Se lleva a las condiciones del comparativo para que el proveedor oferte lo mismo, y es lo que se consulta para decidir si algo es contradictorio.

**Trampas.**

- Lo que no está en el texto largo puede ser un contradictorio, y lo que sí está no se puede cobrar aparte.
- No confundir con la descripción larga del producto (término 33).

## 33. Descripción larga (de producto)

**Qué es.** La descripción detallada que se asocia al producto planificado dentro de cada partida: características técnicas, calidades, marca o modelo y criterios de medición. El producto del catálogo de Sigrid es genérico; lo que concreta qué se compra en cada partida es esta descripción larga.

**Sinónimos.** Descripción ampliada.

**Cuándo y cómo.** Se escribe al planificar el producto en la partida, en coste fase 0. Se usa en pedidos y comparativos, para que el proveedor sepa exactamente qué está ofertando. Es la descripción que se lleva al contrato con el proveedor, así que hay que revisarla bien.

**Trampas.**

- Describe el producto planificado, no la unidad de obra: es distinta del texto largo de la partida (término 32).
- El mismo producto genérico del catálogo puede llevar descripciones largas distintas en cada partida. Para saber qué se ha comprado, hay que mirar la descripción de la partida, no la del catálogo.

## 34. Reimputación (IMPUT)

**Qué es.** Un albarán que reparte entre varias partidas el coste que se imputó a una sola. No recoge coste nuevo: solo lo mueve de partida. Se identifica por «IMPUT» o «IMPU» en la referencia.

**Sinónimos.** Albarán IMPUT, reimputación de costes.

**Cuándo y cómo.** Se suele hacer en los cierres mensuales, cuando un coste ya registrado se imputó a una partida y hay que repartirlo correctamente. El albarán lleva líneas en negativo que descargan la partida donde se imputó originalmente, y líneas en positivo con el nuevo destino.

**Trampas.**

- No es una previsión (término 26): no anticipa coste, lo redistribuye.
- En teoría, todo albarán IMPUT tiene importe total cero. Si no suma cero, está metiendo o quitando coste a la obra y hay que revisarlo.
- No es un albarán pendiente de facturar y no se tiene en cuenta en el análisis de albaranes.

## 35. Cuatrimestral / valorada

**Qué es.** La cuatrimestral es la revisión periódica de la obra que hace el jefe de obra. Debe contener:

- la replanificación del fase 0 (revisión del coste pendiente);
- la evolución del plan de compras;
- la revisión de las compras pendientes;
- la valorada: la planificación en el tiempo, tipo Gantt, que reparte mes a mes el coste y la venta por partida;
- el análisis de la obra y las conclusiones del jefe de obra.

En Sigrid queda guardada como un máster.

**Sinónimos.** Cuatrimestral, revisión cuatrimestral, máster cuatrimestral. «Valorada» se usa a menudo como sinónimo, aunque en rigor es solo una parte de la cuatrimestral.

**Cuándo y cómo.** La primera planificación se hace con el ABC. Después se revisa cada cuatro meses, en febrero, junio y octubre. El calendario es el mismo para todas las obras, sea cual sea la fecha del ABC, y se repite hasta el fin de obra.

**Trampas.**

- La valorada no es toda la cuatrimestral: es su parte de planificación en el tiempo.
- Cada cierre mensual se compara con la cuatrimestral vigente en ese mes, no con el último máster. Por ejemplo, abril y mayo se comparan con el máster de febrero. El último máster ya incorpora lo real de los meses pasados, así que compararlo con esos meses no mide ninguna desviación.
- «La valorada» (la planificación en el tiempo) no es «el valorado», que es la medición por el precio de la partida (ver término 13).
- No es la planificación inicial (término 2), que es una valorada previa que hace control de costes para tesorería y previsiones, y que no sirve de referencia.
- «Planificado» también se usa para el descompuesto del jefe de obra (término 27). Sin contexto, es ambiguo.

## 36. Alarma y ventana Texto (documentos de Sigrid)

**Qué es.** Son dos sitios distintos donde se dejan anotaciones en un documento de Sigrid (factura, contrato, albarán…) o en una ficha (recurso, proveedor…):

- Ventana Texto: el campo de comentarios del documento. Ahí se anotan las incidencias y su seguimiento, con fecha.
- Alarma: un aviso que se configura aparte y puede saltar al abrir el documento. En su ficha se definen la clase de alarma, el modo al seleccionar (solo visual, mensaje de aviso que permite continuar, o mensaje de error que no deja usar el documento), las fechas de vigencia, los roles o usuarios a los que afecta y el texto del mensaje.

**Sinónimos.** Ventana Texto: texto, comentarios, observaciones. Alarma: aviso.

**Cuándo y cómo.**

- Ventana Texto: cuando una factura de proveedor queda bloqueada se apunta el motivo, por ejemplo documentación pendiente (DOC), falta de comparativo o que la retiene el Director de Construcción. Si está pendiente de firma del jefe de grupo (APJO), es él quien apunta el motivo. Cuando se resuelve, se anota el «OK documentación» con su fecha.
- Alarma: sobre todo para marcar las facturas liquidatorias, con la alarma 03 (informativa) en modo mensaje de aviso, para que salte al abrir la factura. Excepcionalmente se usa para otras advertencias.

**Trampas.**

- No son lo mismo: lo escrito en la ventana Texto no salta al abrir el documento, y la alarma no es un historial de comentarios.
- En la ventana Texto manda el comentario más reciente. Por ejemplo, el último «OK documentación» marca desde cuándo corre el vencimiento de una factura que estuvo bloqueada.
- Una factura liquidatoria sin alarma pasa desapercibida, y con ella se pierde la regla del IVA diferido.
- Las «Observaciones» de la factura son otro campo distinto, donde van el total del contrato y el total facturado.

## 37. Estados de documento (Sigrid)

**Qué es.** La situación de cada documento dentro de su circuito en Sigrid. El estado es un número cuyo significado depende del tipo de documento: el mismo número quiere decir cosas distintas en una factura, un albarán o una obra.

Factura de proveedor

- REC Recibida → COM Comprobada → CON Contabilizada → APJO Aprobada por jefe de obra → APRJG Aprobada por jefe de grupo → APRADM Aprobada por Administración → APR Aprobado pago.
- RECH Rechazada; FRARET Factura retenida.
- Las facturas de la obra GG tienen su propio circuito: RECGG, COMGG, CONGG.
- Hay además circuitos específicos de UTE, de otras empresas del grupo y de la fábrica (por ejemplo, APR_DG «Aprobado Pago», estado 115).

Albarán, proforma y nota: PDT Pendiente → COM Comprobado → CON Contabilizado → FAC Facturado.

Parte de trabajo: REG En registro → CER Cerrado → IMP Imputado.

Contrato de proveedor: PFP Pendiente de envío a firma → EPF Enviado → RFP Recibido → COMD Comprobada documentación → FIR Firmado → TER Terminado; RES Rescindido.

Obra: En estudio, Presentada, Adjudicada, En curso, Parada, Terminada, Recibida provisional / definitiva, Cerrada…

**Sinónimos.** Estado, situación del documento.

**Trampas.**

- El estado se traduce siempre junto con el tipo de documento: el mismo número significa cosas distintas.
- La analítica solo recoge lo contabilizado o imputado. Los albaranes en PDT o COM, las facturas en REC o COM y los partes en REG o CER son documentos pendientes: hay que sumarlos para conocer el resultado real del mes.
- Una factura parada no tiene por qué estar en RECH ni en FRARET. En la práctica se queda en el escalón donde se ha detenido: en APJO si espera la firma del jefe de grupo, o en APRJG si está bloqueada antes de que la apruebe Administración. El motivo se apunta en la ventana Texto.
- El estado de la factura no es el estado de su efecto de pago.
- Los contratos en EPF (enviados) se acumulan: hay muchos envíos antiguos que nadie cerró en Sigrid.

## 38. Naturaleza

**Qué es.** La clasificación de lo que se compra. Cada producto del catálogo lleva su naturaleza, y cada naturaleza determina dos cosas: la cuenta contable de compras y la cuenta analítica a la que va el coste. Tiene tres niveles; por ejemplo, SM (subcontrata con materiales) → SM10 (estructuras y demoliciones) → SM1002 (estructura de hormigón). Los grupos son:

- MA Materiales → cuenta contable 600 → analítica CDMA
- SM Subcontrata con materiales → 606 → CDSM
- SB Subcontrata de mano de obra → 606 → CDSB
- QA / QC / QR Maquinaria (alquiler, compra, repuestos y reparaciones) → 621 / – / 622 → CDQA / CDQC / CDQR
- XA / XC Medios auxiliares (alquiler y compra) → CDXA / CDXC
- CI Costes indirectos (consumos, infraestructura, mano de obra indirecta, seguridad y salud…)

En la naturaleza, la cuenta analítica figura como plantilla: «MOD.CDSM10». Al imputar el coste, «MOD» se sustituye por el código de la obra; así sale, por ejemplo, 0719.CDQA12.

**Sinónimos.** Actividad (en los comparativos), familia.

**Cuándo y cómo.** Se asigna al dar de alta el producto. Al elegir un producto en un documento o en el descompuesto, la línea hereda su naturaleza, y con ella la cuenta analítica.

**Trampas.**

- Si una línea lleva una naturaleza distinta de la de su producto, lo más probable es que se haya modificado a mano, y entonces el coste puede ir a una cuenta analítica equivocada.
- Hay grupos con el mismo nombre que significan cosas distintas: «Carpintería y cerrajería» existe como material (MA13), como subcontrata con materiales (SM04) y como subcontrata solo de mano de obra (SB04).
- Los productos del descompuesto de estudios no tienen naturaleza ni cuenta analítica (ver término 27).
- La naturaleza no es la partida: la partida dice en qué unidad de obra va el coste, y la naturaleza, qué tipo de coste es.

## 39. Hoja de cierre

**Qué es.** El Excel mensual de cada obra con el cierre económico: la venta, el coste y el resultado del mes y a origen. Recoge el coste de Sigrid y le aplica ajustes que Sigrid no hace, sobre todo la amortización de los costes amortizables y el almacén. Es la cifra de resultado de referencia de la obra.

**Sinónimos.** Cierre, hoja del cierre, cierre mensual; al final de la obra, cierre definitivo.

**Cuándo y cómo.** La elabora cada mes el departamento de Control de Costes a partir de la información de Sigrid, después de cerrar las fases de coste y de venta. Las hojas se guardan en OneDrive, en la carpeta de cierres de cada año (por ejemplo, «cierres del 2026»).

**Trampas.**

- El coste de Sigrid no cuadra con el de la hoja de cierre. Para armonizarlos hay que tener en cuenta el incurrido sin partida, que la hoja recoge en el campo «Almacén», y los amortizables, que la hoja reparte en el tiempo dentro de los indirectos.
- Las fórmulas de amortización son propias de cada hoja: no hay una regla única para todas las obras.
- Cuando la obra está terminada, a veces el almacén se suma directamente al coste directo, sin imputarlo a partidas.
- La hoja de cierre sirve también para contrastar la producción de Sigrid.
- El resultado del mes que da Sigrid solo con su analítica no es el de la hoja: faltan los documentos pendientes y los ajustes de la hoja.

## 40. Contrato interno

**Qué es.** Un contrato que no se firma con el proveedor o subcontratista. Se hace solo por motivos internos de la empresa: sirve para aprobar internamente un importe que el jefe de obra puede gastar con ese proveedor.

**Sinónimos.** Contrato «INTERNO».

**Cuándo y cómo.** Se da de alta en Sigrid como cualquier otro contrato, y se identifica con una alarma 03 (informativa) que dice «CONTRATO INTERNO» y salta al abrirlo. Aunque no se firme con el proveedor, normalmente se pasa a Firmado (FIR) y, al acabar, a Terminado (TER). En las Observaciones de sus facturas se pone «TOTAL CONTRATO: X € (INTERNO)» y, debajo, «TOTAL FACTURADO: Y €».

**Trampas.**

- El estado FIR no quiere decir que el proveedor lo haya firmado. Para saber si un contrato es interno, hay que mirar la alarma.
- No tiene PDF firmado por el proveedor, así que no se puede contrastar con él la forma de pago, la retención o el vencimiento, como se hace con los contratos firmados.
- Su importe es un límite de gasto aprobado internamente, no un compromiso pactado con el proveedor.

## 41. Forma de pago / vencimiento

**Qué es.** La forma de pago es cómo y en qué plazo se paga a un proveedor: medio (confirming, pagaré, transferencia…) y días (60, 90, 120…). El vencimiento es la fecha concreta de pago de cada factura que resulta de aplicarla. En Sigrid se graba en los efectos de la factura, que son los que se usan para emitir los pagos.

**Sinónimos.** Condiciones de pago, plazo de pago, fecha de pago.

**Cuándo y cómo.**

- De dónde sale: de la forma de pago del contrato, que es la pactada para esa obra. Sin contrato, de la ficha del proveedor, que recoge su forma de pago genérica, o de sus facturas anteriores en esa misma obra.
- Cómo se calcula: el plazo se cuenta desde la fecha de recepción de la factura, que es lo que los contratos llaman «fecha de entrega». En Sigrid se hace coincidir con la fecha de alta. El plazo en días se cuenta en meses (90 días = 3 meses, 120 = 4…), y después se va al siguiente día de pago. Por ejemplo: 16/10 + 120 días → 16/02 → vencimiento el 28/02.
- Días de pago: como norma general, los industriales vencen el día 15, y los suministros y alquileres, el 15 y el 30. Es una norma genérica: hay contratos de industriales que vencen el 15 y el 30. Manda lo que diga el contrato.
- Meses inhábiles: agosto y diciembre. Si el contrato lo dice expresamente, los vencimientos que caen en esos meses pasan a septiembre y a enero.
- Documentación pendiente: si la factura estuvo bloqueada, el plazo se cuenta desde el desbloqueo, es decir, desde el último «OK documentación» de la ventana Texto.

**Trampas.**

- La forma de pago de la ficha del contrato en Sigrid a veces no coincide con la del PDF firmado. En caso de duda, manda el PDF.
- Que agosto y diciembre sean inhábiles solo se aplica si el contrato lo dice: si no lo dice, un vencimiento en esos meses no es un error.
- Cuando el contrato dice «pagarés o confirming», se paga siempre por confirming.
- Un contrato interno no tiene PDF firmado con el que contrastar la forma de pago (término 40).
- Si una factura se da de alta en Sigrid días después de recibirla, el vencimiento calculado desde el alta sale más tarde de lo que corresponde.
- En las facturas con documentación pendiente no se regeneran los vencimientos al detalle: lo importante es que coincidan la forma de pago y el día de pago del contrato.
