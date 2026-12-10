<!-- docs/referencia/06_correos_coeficientes_iva_caja.md -->
# Correos de Control de Costes sobre coeficientes de venta e IVA para la caja proyectada

> Origen: correos de Juan Romero (Dir. Admón y Control de Costes) con Pablo Gris · Fechas de los documentos: 2026-10-26, 2026-10-27 y 2026-12-10
> El de 2026-10-26 llegó en PDF (impresión de Outlook) y se convirtió a Markdown el 2026-10-27 con la herramienta MCP `markitdown`. El de 2026-10-27 llegó como texto pegado en la conversación y no requirió conversión.
> Los originales viven fuera del repositorio.

> **Redactado.** Se han quitado direcciones de correo, teléfonos, CIF y dirección postal de las firmas, los enlaces de Outlook y el pie legal de confidencialidad. La «captura» que cita el segundo correo no viene en el PDF: no está transcrita.

Contexto: las secciones 1 y 2 sirven a F-150 (receta de la caja) y a F-099 / F-040; la 3, a F-160, F-175 y F-121. Las mediciones que las contrastan están en `progress/spec_F-150.md`.

## 1. «coeficientes de venta» · 2026-10-26

**Pregunta (Pablo Gris, 17:37):**

> Estoy preparando una estructura procedural para generar los flujos de caja por obra (todos los que se quiera) con diversas hipótesis con ClaudIA, pero tengo una duda con la venta. Tenemos el master venta donde los números son sin coeficientes. Como lo convierto desde devengo a caja también debería meterle los coeficientes ya que ingresaremos el total. Eso lo puedo sacar del ámbito venta? Mi idea era sacar los coeficientes por partida y eso es lo que aplicará al flujo de caja a partir de master venta.

**Respuesta (Juan Romero, 18:06, con copia a Elena Díaz):**

> Que confirme Elena si tenemos alguna excepción, pero en el ámbito venta (NO certificación) trabajamos con las cifras incluyendo coeficientes. De todas formas, podemos verlo con detalle: todas las partidas tienen alimentado su contrato, y cada contrato tiene sus coeficientes. Pero ya te digo, esto aplica a la certificación. Y en venta trabajamos sin coeficientes.

## 2. Respuesta al planteamiento de la caja · 2026-10-27

Juan contesta intercalado (marcado aquí con **→**) al correo que se le envió con las dudas de coeficientes e IVA.

> Pablo, en este sentido te echo una mano, pero creo que debes concretarlo con AdP. Entiendo que esta materia es suya.

**Coeficiente**

- La producción pendiente sale del master de venta, que da la venta de gestión, sin coeficientes. **→ OK. Sería interesante contrastarla con el ámbito certificación (más coeficientes).**
- Si no aplicamos el coeficiente, el cobro sale corto, normalmente en torno a un 19 %. **→ Los coeficientes son variopintos, aunque en líneas generales suele ser el 13 % + 6 %.**

**IVA**

- Se suma a lo certificado para saber cuánto entra de verdad en el banco. **→ Totalmente, al igual que para nuestros pagos hay que incluir el IVA soportado.**
- Además decide cuánto IVA hay que ingresar a Hacienda en cada liquidación trimestral. **→ AdP.**

**1. Coeficientes: de dónde los sacamos**

- Calculamos el coeficiente partida a partida… **→ Tenemos informado a nivel de detalle en contratos; si no existe puedes deducirlo como dices.**
- Lo sacamos del master de certificación, en la misma versión del master de venta. **→ OK.**
- Si una partida no está en el master de certificación, usamos el del master de venta; la diferencia es de 0,02 M€. **→ OK.**
- El importe no lo cogemos del master de certificación, solo el coeficiente… **→ Efectivamente, el ámbito certificación no es un referente, ya que no actualizamos fase 0, pero sí arroja datos buenos en la certificación fase «n».**
- Qué incluye: en Sigrid solo vemos el coeficiente total… ¿De dónde sacamos el desglose? **→ Captura que te envié ayer: lo tenemos desglosado, incluso si en obra pública con coeficiente de baja.**

Dudas:

- ¿Es correcto pasar de la venta de gestión a lo que se certifica aplicando el coeficiente del master de certificación? **→ Necesito aclaración sobre este punto.**
- ¿Hay conceptos que se certifiquen fuera de ese coeficiente, por ejemplo la revisión de precios? **→ Sí, ocurre en muchas ocasiones. Órdenes de cambio y contradictorios que van con coeficientes diferentes; incluso dentro del propio capítulo puede haber partidas con distintos coeficientes.**

**2. IVA de venta**

- Por defecto poníamos un 21 %. **→ En líneas generales aplica la ISP, pero hay bastantes obras que sí tienen IVA (suele ser el 21 %). Es raro ver IVA al 10 %; incluso en obras de viviendas, las mejoras a propietarios se facturan con el 21 %.**
- En la 0696 pensamos que, al ser vivienda, debería ir al 10 %. **→ No, es ISP. El 10 % lo aplicará el promotor al comprador final, supongo.**
- Ninguna obra factura al 10 %. **→ Ya te digo, es raro.**

Dudas:

- ¿El 0 % es inversión del sujeto pasivo, por ser venta a promotoras? **→ Creo que sí, aunque depende de varios factores.**
- ¿Podemos tomar el tipo de IVA de la ficha de la obra como dato fiable para la caja? **→ SÍ.**
- ¿Hay obras con tipos mezclados que la ficha no recoja? **→ Sí, caso de mejoras en viviendas: aplica el 21 % frente a ISP al promotor.**

## 3. «Datamart: producción frente a certificación (dudas) y tres avisos» · 2026-12-10

Correo de Pablo Gris (11:41) con las cinco dudas de F-160 (`progress/spec_F-160.md` §7) y tres avisos. Juan
Romero contesta intercalado a las 13:00 (marcado aquí con **→**), con cuatro capturas de Sigrid que se describen
abajo pero no se transcriben. Pablo Gris replica a las 13:13 con dos preguntas nuevas, sin respuesta a la fecha.
Llegó por Outlook, no en PDF ni en ofimática: transcrito y resumido a mano, sin `markitdown`. Redactado igual que las
secciones anteriores.

**1. Dónde está el coeficiente de cada partida.** Se preguntó en qué campo de Sigrid se pone el coeficiente de cada
partida de un contrato y si es el mismo que usa el master.

> **→** No tiene nada que ver con los master. Se crean contratos en la pestaña «Contratos» de la obra y cada uno
> lleva sus coeficientes; luego cada contrato se asocia a capítulos o partidas del presupuesto. En muchas obras solo
> hay un «contrato principal».

Capturas (0676-B): la ficha del contrato «CONT MADERA», pestaña «Coeficientes», con `COEF_RECGG` (Gastos Generales)
3,5 % y `COEF_RECBI` (Beneficio Industrial) 3,5 %, retención `RETESP` 5 %; y el cuadro básico del ámbito
CERTIFICACION, fase 0, donde la columna «Cto.» dice a qué contrato va cada capítulo (CONT MADERA, F.2 S MADERA,
MAD MED AUX, UD PTES EJEC) y la columna «ImpOri + coe» aplica los coeficientes de ese contrato (total 16,51 M€ →
19,89 M€; los capítulos de MAD MED AUX y UD PTES EJEC no cambian).

**2. Venta con o sin coeficientes.** Se preguntó si en las obras que certifican en PEM el precio de venta ya lleva el
coeficiente, porque la caja publicada se lo vuelve a aplicar en 9 obras.

> **→** La venta ya se carga en PEC en el ámbito venta, por lo que no se pueden añadir coeficientes aparte. La venta,
> siempre la columna «Importe Origen»; **nunca** «Imp + coe» ni «ImpOri + coe». En muchas obras coinciden y no habría
> problema, pero por defecto se usa siempre «Importe Origen».

Captura (0700, ámbito VENTA, octubre 2026 [19]): «Importe Origen» 5.735.688,13 frente a «ImpOri + coe» 6.825.469,05.

Sobre la 0678, la 0680 y la 0721 (venta al precio de certificación y casi sin GG ni BI):

> **→** Algo no se está entendiendo bien, quizá de dónde sale el dato. En esas obras «ImpOrigen» e «Imp + coe» son
> iguales, así que no hay distorsión posible. Hay que coordinarse para ver de dónde sale el dato.

Captura (0678, ámbito VENTA, octubre 2026 [34]): «Importe Origen» = «ImpOri + coe» = 8.919.605,90.

**3. Fuera de coeficiente.**

> **→** Respondido en el punto 1. Generalmente hay un contrato para «órdenes de cambio» o «precios contradictorios»
> con sus coeficientes, si los tiene.

**4. Revisión de precios (ámbito 14, solo 0628 y 0644).**

> **→** Casos muy excepcionales, en obras muy particulares; el ámbito se creó por necesidades puntuales. Descartarlo de
> momento.

**5. Lo certificado** (con coeficientes, sin descontar la «Retención 5 % garantía (sin iva)», hasta el mes del último
cierre).

> **→** No lo entiende; pide desarrollarlo.

**Aviso: retención de cliente** (21,9 M€ antiguos; a 2026-11-25, cuenta 4308 con 14,67 M€ frente a 9,99 M€ en efectos).

> **→** El saldo de la 4308 es diferente al de los efectos: hay que hacer un chequeo y conciliar.

**Aviso: «Recurso asociado» en los recursos auxiliares** (F-121).

> **→** El campo extendido se creó para el portal: tener asociados los auxiliares del trabajador para el registro de
> dedicación. Hace un par de días desvinculó los recursos «viajes» y al sincronizar ya no aparecían.

Lo usa la app de dedicación (`porcentajes`) para vincular teléfono, gasoil o vehículo al trabajador y escribir su
línea en el parte (ver `azure-apps/dedicacion.md`, F-044). El humano lo confirma el 2026-12-10: el datamart no lo
necesita.

**Réplica de Pablo Gris (13:13), pendiente:** ¿el ámbito CERTIFICACION (sin más) va siempre en PEM, frente al de
CERTIFICACIÓN PEC y el de revisión de precios? ¿Qué es el «contrato principal», el primero, y hay forma de saber cuál
es?

**Respuesta de Juan Romero a la réplica (2026-12-10, tarde), sobre PEM y PEC** (pegada por el humano en la conversación):

> Depende de la obra y, sobre todo, del contrato firmado con el cliente. En Ahorramas (0700) se certifica en PEM y se
> añaden coeficientes; por eso se creó el ámbito «Certificación PEC», para homogeneizar y comparar con los avances de
> venta. «Certificación revisión de precios» se descarta: se usó puntualmente; si volviera a hacer falta, se comenta.
> Para saber si el ámbito certificación es PEM o PEC hay que analizarlo junto con los contratos asociados (que tienen
> los coeficientes alimentados). **En el ámbito certificación, PEC es siempre «ImpOri + Coe».** Cree que hay que
> ahondar más en este apartado.

Comprobación del líder con la captura de la 0676-B: el capítulo 01 sube de 2.419.817,65 a 2.582.611,59 porque las
partidas del contrato CONT MADERA (3,5 % + 3,5 %) van por 1,07 (GG y BI se SUMAN sobre la misma base, no se
multiplican) y la 01.05 (contrato MAD MED AUX, 94.189,89) no lleva coeficiente: (2.419.817,65 − 94.189,89) × 1,07 +
94.189,89 = 2.582.611,6. En la 0700, las certificaciones aplican 13 % + 6 % sobre la misma base (1,19).

Consecuencias para el backlog (líder, 2026-12-10): F-175 confirmada (la caja no debe reaplicar el coeficiente a la
venta); F-160 lleva el coeficiente a la certificación (ámbito 5 por los coeficientes del contrato de cada partida), no
a la producción, y deja fuera el ámbito 14; F-121 sin consumidor en el datamart.

### 3.1 La retención: solo afecta a la caja · 2026-12-10 (tarde)

**Pregunta de Pablo Gris:** si lo certificado es «ImpOri + coe» del ámbito 5, en obras con `RETESP` (como la 0696)
no coincidirá con la base de las certificaciones, porque la retención se resta de la base. ¿Hay que sumarla? ¿Cómo
funciona `RETESP`?

**Respuesta de Juan Romero (resumida):**

> La retención, sea sobre base imponible o «sin IVA», solo afecta a los flujos de caja. En los cierres y en cualquier
> cuadro de mando la certificación se refleja **sin tener en cuenta retenciones ni IVA**; eso es para las
> estimaciones de tesorería, donde sí tiene impacto. Con retención sobre la base imponible (por ejemplo, la 0721) se
> genera una línea de efecto a cobrar. Con `RETESP` («sin IVA», por ejemplo, la 0726) la retención **no genera
> efecto**: cuando llega el momento se gira una factura por el total de retenciones. Cuando se usa `RETESP`, en sus
> números **dividen entre 0,95** para homogeneizar la base de lo certificado.

**Ejemplos de Elena Díaz (Control de Costes), capturas de factura de venta y de cierre:**

| | 0702 (`RETESP`, «Retención 5 % garantía (sin iva)») | 0700 Ahorramas (`RET5`, «Retención garantía 5 % (sobre base imponible)») |
|---|---|---|
| Factura de ejemplo | 26/03/0039 (contrato CONT_SEG) | 25/12/0034 (CONT_PPAL) |
| Neto | 250.148,23 | 231.837,67 |
| Recargos GG + BI | 63.470,36 (20 % + 6 %) | 44.049,16 (13 % + 6 %) |
| Retención | 15.680,93 como DESCUENTO sobre 313.618,59: resta de la base | 13.794,34 sobre la base, como RETENCIÓN (8) |
| Base imponible = total documento | 297.937,66 | 275.886,83 |
| Total a pagar | 297.937,66 | 262.092,49 |
| Cierre (origen): venta / certificación | 4.312.699,79 / 4.710.027,23 (adelanto de certificación 397.327,44) | 5.735.688,13 / 5.735.688,13 |
| Cierre: facturado | 4.710.019,56 = Σ «total sin ret.» = Σ base ÷ 0,95 | 5.735.688,04 = Σ base imponible |

Consecuencias (líder, 2026-12-10):
- **F-160, D2 confirmada:** lo certificado es «ImpOri + coe» del ámbito 5 sin descontar retenciones. En el cuadre con
  los documentos, en las obras con `RETESP` se compara con la base más la retención (base ÷ 0,95), no con la base. La
  0702 es caso de control: unos 4,71 M€ certificados frente a 4,31 M€ de venta.
- **F-175 (caja):** las dos retenciones tienen calendario de cobro distinto. `RET5` se descuenta del cobro de cada
  certificación y genera su propio efecto; `RETESP` se descuenta de la base y se cobra con una factura final aparte.
