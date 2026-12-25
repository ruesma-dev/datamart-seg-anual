<!-- specs/F-006-mcp-azure/design.md -->
# F-006 · El diccionario semántico del datamart — Diseño técnico

## 1 · La idea en un párrafo

El datamart aprende a explicarse solo. El significado de cada objeto y cada
columna —más el grano, las claves de negocio, las relaciones, las trampas y el
régimen de refresco— se escribe como **YAML versionado** en
`config/diccionario/`, un fichero por esquema. Un **validador de dominio puro**
lo comprueba sin red ni BBDD, y un **paso del ETL lo publica dentro de la propia
base**, en tres tablas de `_meta` más una vista. A partir de ahí el MCP no
necesita conocer este repositorio: lee semántica **por SQL**, igual que lee
datos, y por eso el multi-base sale gratis (cada base publicará su semántica en
su propio `_meta`). Una **puerta de cobertura** que corre en cada
`bash harness/init.sh` impide que el modelo crezca y el conocimiento se quede
atrás. Y el rol de lectura del MCP deja de ver `raw` y `stg`, para lo cual hay
que construir algo que hoy no existe: los `REVOKE`.

Nada de esto añade una columna al modelo de datos. Es **metadato sobre lo que ya
hay**.

## 2 · Encaje hexagonal

| Pieza | Capa | Por qué ahí |
|---|---|---|
| Entidades del diccionario, validador, derivación de avisos, informe de cobertura | **domain** | Reglas puras sobre estructuras de datos. Sin YAML, sin SQL, sin ficheros |
| Extracción del inventario a partir de textos SQL y del YAML de tablas | **domain** | Recibe *texto* ya leído y devuelve objetos. Quien lee ficheros es infraestructura |
| Carga de los YAML y cálculo del hash | **infrastructure** | Toca el sistema de ficheros |
| Sentencias SQL de publicación y de grants/revokes | **infrastructure** | Genera texto SQL citado con `psycopg.sql`. Precedente exacto: `grants.py` |
| `PublicarDiccionarioStep` | **application** | Orquesta: carga → valida → publica → registra |
| Comandos `publicar-diccionario` y `check-diccionario`, y la composición del pipeline | **main.py** | La composición se hace en el punto de entrada, nunca dentro de los steps |

El `Orchestrator` no cambia. `domain/` sigue sin un solo import de
infraestructura.

---

## 3 · CONTRATO 1 · Formato exacto del YAML

> **Enmienda del 2026-08-20 (review de los bloques A–D).** El ejemplo de §3.3
> usaba nombres de columna y literales de escenario **que no existen en el SQL**
> (`obra_codigo`, `partida_codigo`, `mes`, `COSTE_REAL`…). Corregido a los
> reales, verificados contra `sql/mart/01_ddl.sql` y
> `sql/mart/05_views_powerbi.sql`. Importa porque este ejemplo es lo que copia
> quien escribe las fichas siguientes. En la misma enmienda se corrigen los
> recuentos de §5.1: el inventario real son **98 objetos**, `mart` tiene **11
> vistas** y `cierre` **8**. El DDL del bloque E anade cuatro objetos mas a
> `_meta`, que pasan a ser **102**.

> **ENMIENDA 2026-08-22 · El contrato crece: `_meta.diccionario_contexto`.**
> Al implementar el proveedor de `mcp-bbdd` que lee el diccionario de `_meta` en
> vez del YAML salió un hueco que no vimos ninguno de los tres: **`_meta`
> publicaba los objetos y las reglas, pero no el resto del bloque global**. El
> prototipo local servía `convenciones` y `ordenes_de_magnitud` enteros en su
> `contexto_bbdd()`, así que con el origen en base **se perdían**, y el MCP en
> cloud habría respondido *peor* que el prototipo. Se añade una tabla, con lo
> que el inventario pasa a **103 objetos**. Detalle en §4.4.
>
> **Enmienda del 2026-09-03 (F-025).** Entran `_meta.obra_build` y
> `_meta.v_frescura_obra` y el inventario pasa a **105 objetos**. Responden una
> pregunta que antes no existía: «¿de cuándo es el dato de ESTA obra?». Desde
> F-025 el datamart no reconstruye las 920 obras cada noche —se rehacen 40 y
> 880 conservan su última versión buena—, así que la frescura dejó de ser una
> propiedad del datamart entero y pasó a serlo de cada obra.
>
> **Enmienda del 2026-09-06 (F-066).** La ingesta pasa de 31 a 56 tablas
> —personal, contabilidad y la cadena entera de compras— y con ellas entran
> 25 fichas nuevas de `raw`, así que el inventario pasa a **130 objetos**.
> Ninguna es superficie de consumo y ninguna documenta columnas (DA-2), así
> que la cobertura de columnas no se mueve: siguen siendo 822.
>
> **Enmienda del 2026-09-09 (F-074).** La ingesta pasa de 56 a 65 tablas --las
> nueve que destapo el censo de F-072: los catalogos que traducen personal y
> horas, el maestro de articulos y los dos desgloses de trazabilidad-- y con
> ellas entran 9 fichas nuevas de `raw`, asi que el inventario pasa a **139
> objetos**. Ninguna es superficie de consumo y ninguna documenta columnas
> (DA-2), asi que la cobertura de columnas sigue sin moverse: 822.
>
> **Enmienda del 2026-09-10 (F-073).** Entran tres objetos de consumo
> --`maestro.centros_coste`, `maestro.estados_documento` y
> `compras.formas_pago`--, asi que el inventario pasa a **142 objetos**. Estos
> si documentan columnas, y ademas `maestro.obras` gana once: la cobertura de
> columnas pasa de 822 a **852**, y las fichas de consumo de 54 a 57.
>
> **Enmienda del 2026-09-14 (F-080).** Entran los cinco objetos que responden
> la peticion de Administracion --`compras.vencimientos`,
> `compras.v_facturas_pago`, `compras.v_control_forma_pago`,
> `compras.documento_texto` y `compras.documento_comentarios`-- y las tres
> tablas de `raw` que necesitan (`auxnap`, `auxban` y `rpa`), asi que el
> inventario pasa a **150 objetos**. Los cinco de `compras` documentan
> columnas: la cobertura de columnas pasa de 852 a **941** y las fichas de
> consumo de 57 a **62**.
>
> **Enmienda del 2026-09-16 (F-084).** Entra `compras.fn_estado_documento`, la
> traduccion del estado de un documento por la pareja (tipo, estado),
> factorizada para que `compras.contratos` y `compras.facturas` la compartan en
> vez de copiarla; es funcion auxiliar y no sube la superficie de consulta, que
> se queda en **66** fichas. Con las tres columnas de estado que F-084 anade a
> `compras.contratos`, el inventario pasa a **154 objetos** y la cobertura de
> columnas a **972**. Por el camino quedaron sin enmienda propia F-078 (que
> subio a 153 con las tres tablas de CP por tipologia) y F-083 (969 columnas,
> sin objeto nuevo): esta entrada cierra la cuenta, y conviene saber que el
> guardian `test_f006_r24_...` solo busca la cifra en el fichero, asi que el
> 153 se lo daba por casualidad una referencia a `infra/README.md:153-170`.
>
> **Enmienda del 2026-09-18 (F-057).** Entra el **decimo esquema**, `personal`,
> con cuatro objetos: `personal.recursos` --el maestro de recursos, que
> CONTIENE DATOS PERSONALES publicados con autorizacion expresa del responsable
> del dato: nombre, NIF y DNI--, `personal.partes_lineas` --las 330.638 lineas
> de parte de trabajo, que son lo que ata persona, horas y obra--,
> `personal.v_pbi_horas_obra_mes` y la funcion local `personal.fn_fecha`. El
> inventario pasa a **158 objetos**, la cobertura de columnas a **1015** y las
> fichas de consumo de 66 a **69** (la funcion no es de consumo). Es ademas el
> primer esquema que entra sabiendo que hay que restringirlo: tener los datos
> personales en un esquema propio es lo que permite darlos o quitarlos con un
> GRANT en vez de tabla a tabla (F-087).
>
> **Enmienda del 2026-09-23 (F-101, hotfix de F-057).** Entran tres objetos en
> `personal`: `personal.partes` --la cabecera del parte, con la obra de
> CABECERA nombrada `obra_cabecera_id` porque audita y no imputa--,
> `personal.recursos_tipos_hora` --los precios de la ficha del recurso, sin el
> de nomina-- y la funcion local `personal.fn_fecha_serie`. El inventario pasa
> a **161 objetos**, la cobertura de columnas a **1054** y las fichas de
> consumo de 69 a **71**.
>
> **Enmienda del 2026-09-23 (F-102, hotfix: la obra es de una empresa).**
> Entran dos objetos: `maestro.v_obra_fichas` --una fila por ficha de obra con
> su empresa, su `clave_obra` y cual es la ficha de Ruesma de cada codigo; es
> la definicion de la que leen `maestro.obras` y `compras`, y es de consumo
> (F-079: el `false` es solo para lo roto o vacio)-- y `raw.auxemp`, las 38
> empresas del grupo. El
> inventario pasa a **163 objetos** y la cobertura de columnas a **1083**
> (seis columnas nuevas en `maestro.obras`, dos en cada una de las cinco vistas
> de `compras` con obra, tres en `personal.recursos` y las diez de la vista
> nueva); las fichas de consumo recomendadas pasan de 71 a **72**.
>
> **Enmienda del 2026-09-24 (F-107, contrapartidas y cuentas analiticas).**
> Entran dos objetos: `maestro.cuentas_analiticas` --el catalogo de cuentas
> analiticas, codigo y descripcion desde `con`, padre, nivel y centro desde
> `caa`; de consumo-- y `raw.caa`, las 184.234 cuentas de Sigrid. El
> inventario pasa a **165 objetos** y la cobertura de columnas a **1098** (las
> doce de la vista nueva, dos en `personal.recursos` --la contrapartida del
> recurso-- y una en `personal.partes_lineas`, la cuenta de cargo de la
> linea); las fichas de consumo recomendadas pasan de 72 a **73**.
>
> **Enmienda del 2026-09-26 (F-056, el mayor y el plan de cuentas).** Entra
> el **undecimo esquema**, `contabilidad`, con cuatro objetos:
> `contabilidad.plan_cuentas` --el plan de cuentas FINANCIERO como arbol, por
> prefijo y dentro de la empresa--, `contabilidad.mayor` --una fila por apunte,
> con la clase del asiento, el saldo, la obra por el centro y el tercero--,
> `contabilidad.saldos_cuenta_mes` y la funcion local `contabilidad.fn_fecha`.
> Entre F-107 y esta, F-095 sumo siete objetos (`raw.rac` y seis de
> `retenciones`) y F-095, F-109 y F-110 columnas, sin enmienda propia: el
> guardian solo busca la cifra, y el 172 se lo daba una referencia a
> `infra/README.md`. El inventario pasa a **176 objetos**, la cobertura de
> columnas a **1248** y las fichas de consumo a **79** (la funcion no es de
> consumo).
>
> **Enmienda del 2026-09-28 (F-097, los descompuestos de las partidas).** Entra
> el **duodecimo esquema**, `descompuestos`, con once objetos: `lineas` --una
> fila por linea de descompuesto con su ORIGEN (ESTUDIO, PLANIF_JO y los tres
> del master)--, `cuadre_partida`, `elementos`, las tres vistas `v_pbi_*` con
> el origen cableado, las dos tablas de ESTADO del incremental del master
> (`_des_texto` y `_versiones_cargadas`, que `--full` no trunca, sin consumo
> recomendado) y tres funciones locales (`fn_trocear`, `fn_num`, `fn_fecha`).
> El inventario pasa a **187 objetos**, la cobertura de columnas a **1401** y
> las fichas de consumo a **85** (ni las funciones ni el estado son de consumo).
>
> **Enmienda del 2026-09-30 (F-118, la serie real densa y la venta sin
> coeficientes).** Entran dos funciones de `stg`, `fn_parse_mes_texto` y
> `fn_mes_de_fase` (el mes de las filas reales lo da el texto de la fase, una
> sola vez), y once columnas: `es_relleno` y `es_deshacer` en
> `stg.plan_mensual`, `mart.fact_seguimiento_mensual` y `mart.v_pbi_fact`;
> `final_importe_con_coeficientes` y `es_relleno` en
> `cierre.fact_cierre_mensual`; `final_importe_con_coeficientes` en
> `v_pbi_cierre_resumen`, y las dos `presupuesto_*_venta_con_coeficientes` de la
> cabecera. El inventario pasa a **189 objetos**, la cobertura de columnas a
> **1412** y las fichas de consumo siguen en **85**.
>
> **Enmienda del 2026-10-04 (F-038, el comparativo de ofertas, Fase 1).**
> Entran dos tablas de `compras`, `comparativos` y `comparativo_ofertas`, y dos
> funciones auxiliares, `fn_normalizar_nombre` y `fn_familia_ficticia`. El
> inventario pasa a **194 objetos**, las columnas descritas fuera de `raw` de
> 1437 a **1492** (36 + 19) y las fichas de consumo suben en dos.
>
> **Enmienda del 2026-10-05 (F-038, el comparativo de ofertas, Fase 2).**
> Entran cuatro tablas de `compras` --`comparativo_lineas`,
> `comparativo_oferta_lineas`, `comparativo_objetivo` y `comparativo_firmas`--
> y una funcion auxiliar, `fn_porcentaje_dto`. El inventario pasa a **199
> objetos**, las columnas descritas de 1492 a **1538** (11 + 18 + 7 + 10) y las
> fichas de consumo suben en cuatro.
>
> **Enmienda del 2026-10-06 (F-067, la foto diaria de estados y el código 2).**
> Entran las dos primeras tablas PERSISTENTES de `compras`
> (`historial_estados` e `historial_estados_fotos`, que no se reconstruyen),
> la vista `v_estado_documentos`, la tabla `necesidades` (el documento de
> planificación de compras) y la función auxiliar `fn_sigrid_tiempo`. El
> inventario pasa a **204 objetos**, las columnas descritas de 1538 a **1589**
> (8 + 7 + 11 + 9 nuevas, 5 en `contratos`, 3 en cada tabla de líneas y
> `necesidad_id` en dos vistas de `descompuestos`) y las
> fichas de consumo suben en cuatro.
>
> **Enmienda del 2026-10-07 (F-085, quién aprobó qué y cuándo).** Entra
> `raw.usu` (los usuarios de Sigrid, sin credenciales; el censo de `raw` pasa a
> 72 tablas) y el inventario pasa a **205 objetos**; con
> `compras.documento_procesos` (el historial de procesos de `raw.rac`), a
> **206**; y con `personal.usuarios_sigrid` (el usuario con su empleado y su
> DNI), a **207 objetos**. Las columnas descritas suben de 1589 a **1619**
> (23 + 7) y las fichas de consumo en dos.
>
> **Enmienda del 2026-10-09 (F-132, Fase B: la foto diaria se retira).** El
> humano decide BORRAR la foto diaria de estados de F-067: salen
> `compras.historial_estados` y `compras.historial_estados_fotos` (su SQL, sus
> fichas y las tablas, que borra a mano `retirar-foto-estados --confirmar`). La
> antigüedad del estado sigue en `compras.v_estado_documentos`, desde `rac`. El
> inventario baja de 207 a **205 objetos**, las columnas descritas de 1623 a
> **1608** (8 + 7) y las fichas de consumo en dos.
>
> **Enmienda del 2026-10-09 (F-090, el índice de documentos adjuntos).** Entran
> `raw.rcg` y `raw.gra` (los «Gráficos asociados» de Sigrid, filtrados en origen
> a las cinco familias de compras y sin binario; el censo de `raw` pasa a 74
> tablas) y `compras.documento_adjuntos` (una fila por fichero adjunto a una
> factura, contrato, comparativo, oferta o albarán; el fichero sigue en
> `ruesma_rep` y lo sirve `sigrid-api`). El inventario sube de 205 a **208
> objetos**, las columnas descritas de 1608 a **1624** (16) y las fichas de
> consumo en una.
>
> **Enmienda del 2026-10-11 (F-135, la información de personal de la
> contabilidad).** Entra el esquema `contabilidad_restringida` (el decimotercero)
> con la contabilidad COMPLETA --`plan_cuentas`, `mayor` y `saldos_cuenta_mes`,
> que solo lee el rol autorizado `sigrid_dm_restringido_ro`-- y
> `contabilidad.apuntes_restringidos_mes` (cuánto falta en la general, solo
> recuentos). El inventario sube de 208 a **212 objetos**, las columnas
> descritas de 1624 a **1699** (20 + 33 + 13 del completo; 1 + 2 + 6 de la
> general) y las fichas de consumo en cuatro.
>
> **Enmienda del 2026-10-13 (F-037, la cartera de cobros y pagos).** Entran los
> esquemas `tesoreria` y `tesoreria_restringida` (el decimocuarto y el
> decimoquinto, patrón de F-135): `tesoreria.efectos` (la cartera general, sin
> los pagos de personal), `tesoreria.efectos_restringidos_mes` (solo
> recuentos), `tesoreria_restringida.efectos` (la completa, con la marca) y las
> funciones locales `tesoreria.fn_fecha` y `tesoreria.fn_serie`;
> `compras.vencimientos` pasa a ser una vista de `tesoreria.efectos`, con las
> mismas columnas. El inventario sube de 212 a **217 objetos**, las columnas
> descritas de 1699 a **1795** y las fichas de consumo de 101 a **104**.
>
> **Enmienda del 2026-10-14 (F-138, las alarmas de los documentos y la marca
> «liquidatoria»).** Entran `raw.conala` y `raw.auxala` (son 76 tablas), el
> esquema `compras_restringida` (el decimosexto, patrón de F-135 y F-037) con
> `compras_restringida.documento_alarmas` (todas las alarmas, con recursos y
> partes), y en `compras` la general `documento_alarmas`,
> `documento_liquidatoria`, `contrato_liquidacion`, `facturas_tras_liquidacion`
> y las funciones `fn_texto_normalizado` y `fn_clase_liquidacion`. El
> inventario sube de 217 a **226 objetos**, las columnas descritas de 1795 a
> **1864** y las fichas de consumo de 104 a **109**.
>
> **Enmienda del 2026-10-28 (F-150, la receta de la caja).** Entran `raw.iva`
> (el catálogo de tipos de IVA) y `raw.dvf` (la cabecera de las facturas de
> venta, 9 de sus 151 columnas por la lista blanca `include_columns`): son 80
> tablas. Entre F-138 y esta, F-140, F-128 y otras sumaron objetos sin
> enmienda propia (el guardián solo busca la cifra, y el 248 se lo daba el
> «1248» de la enmienda de F-056). Entran tambien dos funciones de `tesoreria`,
> `fn_coeficientes` y `fn_coeficientes_reconocidos` (los coeficientes del
> contrato con el cliente). El inventario pasa a **252 objetos**.
>
> **Enmienda del 2026-10-30 (F-150, segunda tanda).** Entran
> `tesoreria.albaranes_pendientes_neto` (los albaranes pendientes de facturar
> NETOS por proveedor, N11) y `tesoreria.saldo_partida_obra` (el saldo de
> partida de cada obra, N14), los dos de consumo. El inventario pasa a **254
> objetos**.
>
> **Enmienda del 2026-10-31 (F-150, cuarta tanda).** Entra
> `tesoreria.devengo_pendiente_contrato_mes` (el coste pendiente de la obra por
> contrato de compra, N17), de consumo. El inventario pasa a **255 objetos**.
>
> **Enmienda del 2026-11-04 (F-156, postventa).** Entran los esquemas
> `postventa` (unidades, incidencias, intervinientes, tareas, oficios de obra,
> el histórico de estados, `v_estado_incidencias`, el índice de adjuntos, la
> llave de partidas, `v_coste_obra` y cinco funciones locales) y
> `postventa_restringida` (los datos personales: tres tablas, solo perfiles
> postventa y total), 18 objetos sobre los 269 que había con las 13 tablas
> nuevas de `raw`. Regla dura nueva `R-POSTVENTA-RESTRINGIDA`. El inventario
> pasa a **287 objetos**.
>
> **Enmienda del 2026-11-06 (F-157, la fase 0 repartida).** Entran
> `stg.plan_mensual_fase0` (el presupuesto vivo de hoy repartido en el tiempo)
> y `stg.v_plan_mensual_fase0_cobertura`, de consumo, y la funcion auxiliar
> `stg.fn_explotar_planif`. Sin regla nueva. El inventario pasa a **290 objetos**.
>
> **Enmienda del 2026-11-09 (F-040, el lado de ingresos).** Entran las 7
> tablas nuevas de `raw` (`cli`, `cer`, `cerpro`, `cerrec`, `cerprodes`,
> `dvfpro`, `dvfrec`) y los esquemas `ventas` (clientes, facturas de venta,
> sus lineas y recargos, certificaciones y sus recargos, el enlace
> certificacion -> factura, su cobertura, tres vistas del cobro y cinco
> funciones locales) y `ventas_restringida` (lo personal del cliente: tres
> tablas, solo perfil total). Reglas duras nuevas `R-VENTAS-TRES-CIFRAS` y
> `R-VENTAS-RESTRINGIDA`. El inventario pasa a **316 objetos**.
>
> **Enmienda del 2026-11-13 (F-161, el catalogo completo de versiones
> master).** Entran `stg.master_versiones`, `stg.v_master_lineas`,
> `mart.v_master_version_partida` y `mart.master_importe_mensual`. Sin regla
> nueva (`R-VERSION-MASTER` los alcanza). El inventario pasa a **320 objetos**.
>
> **Enmienda del 2026-11-19 (F-104, la retencion de cliente saneada).** Entran
> `retenciones.cuentas_cliente`, `retenciones.saldo_contable_cliente`,
> `retenciones.v_cuadre_cliente`, `ventas.retencion_factura`,
> `ventas.retencion_cuenta` y `ventas.v_retencion_cliente`; `retenciones.movimientos`
> gana `origen_retencion` y `cuenta_id`. Sin regla nueva. El inventario pasa a
> **326 objetos**.
>
> **Enmienda del 2026-11-20 (F-127, el mayor analitico).** Entran
> `contabilidad_restringida.mayor_analitico`,
> `contabilidad_restringida.saldos_cuenta_analitica_mes`,
> `contabilidad.mayor_analitico`, `contabilidad.saldos_cuenta_analitica_mes` y
> `contabilidad.apuntes_analiticos_restringidos_mes`. Sin regla nueva (una frase
> en `R-PERFILES` y `R-SALDO-CONTABLE`). El inventario pasa a **331 objetos**.
>
> **Enmienda del 2026-11-23 (F-168, el texto largo de la partida y del flujo de
> obra).** Entran `stg.partida_texto`, las funciones `stg.fn_texto_largo`,
> `stg.fn_texto_id` y `stg.fn_texto_recortado`, y en `compras` las tablas
> `compras.linea_texto` y `compras.textos` y la vista `compras.v_linea_texto`;
> en `descompuestos`, el catalogo `descompuestos.textos` (y la columna
> `lineas.texto_id`). Sin regla nueva. El inventario pasa a **339 objetos**.
>
> **Enmienda del 2026-12-10 (F-160, el contraste producido / certificado).**
> Entran en `ventas` `contraste_partida`, `contraste_contrato` y
> `contraste_obra` (tablas), `v_cobertura_contraste` y
> `v_cobertura_coeficientes` (vistas) y cuatro funciones locales. Sin regla
> nueva (cambian `R-VENTA-COEFICIENTES` y `R-VENTAS-TRES-CIFRAS`). El
> inventario pasa a **348 objetos**.
>
> **Enmienda del 2026-12-11 (F-169, lo cobrado por AGR y DIV y la retencion de
> cliente conciliada).** Entran `raw.cypcyp`, `retenciones.apuntes_contables_cliente`
> y en `ventas` `cobro_agrupado_factura` y `retencion_conciliacion` (tablas) y
> `v_retencion_obra` (vista). Sin regla nueva (cambian `R-VENTAS-TRES-CIFRAS` y
> `R-SIGRID-CON`, 101 tablas). El inventario pasa a **353 objetos**.
>
> **Enmienda del 2026-12-14 (F-166, la ficha de obra completa).** Entran
> `raw.auxdel` (las delegaciones, sin las nueve columnas de personas, contacto y
> cotizacion) y la vista `personal.obra_personas` (el nombre de las seis
> personas de cada obra con su cargo); `maestro.obras` gana 23 columnas y
> `cierre.v_pbi_cierre_cabecera` 3. Sin regla nueva (`R-SIGRID-CON`, 102
> tablas). El inventario pasa a **355 objetos**.
>
> **Enmienda del 2026-12-16 (F-176, el historial de procesos de los efectos).**
> Entran las tablas `tesoreria.efecto_procesos` (la general, por JOIN a
> `tesoreria.efectos` y con guarda) y `tesoreria_restringida.efecto_procesos`
> (la completa, con `restringido`), las dos de `raw.rac`. Sin regla nueva ni
> ingesta nueva. El inventario pasa a **357 objetos**.
>
> **Enmienda del 2026-12-17 (F-099, los contratos de obra con el cliente).**
> Entran nueve tablas de `raw` (las pestanas del contrato de obra y sus
> catalogos: `obrctrsit`, `obrctrexp`, `obrctrexpsit`, `obrctranu`,
> `obrctrpro`, `auxobrcon`, `auxobrcts`, `auxobrexp`, `auxobrctp`) y en
> `ventas` ocho tablas (`contratos` y sus cinco pestanas, `partida_contrato` y
> `documento_adjuntos`) y una vista (`v_venta_contrato`). Sin regla nueva
> (`R-SIGRID-CON`, 111 tablas). El inventario pasa a **375 objetos**.
>
> **Enmienda del 2026-12-24 (F-054, el glosario de negocio).** Entra
> `_meta.glosario`, la quinta tabla del contrato de `_meta`: una fila por
> termino de la jerga de Ruesma, de `config/diccionario/glosario.yaml`, publicada
> en la misma transaccion que el resto. Sin regla nueva. El inventario pasa a
> **376 objetos**.
>
> **Enmienda del 2026-12-25 (F-177, las previsiones y las reimputaciones no son
> pendiente de facturar).** Entran la funcion `stg.fn_clase_albaran`, la vista
> `compras.v_previsiones_vivas` y la tabla `tesoreria.previsiones_vivas_neto`.
> Sin regla nueva ni ingesta nueva. El inventario pasa a **379 objetos**.

Punto de partida: `config/diccionario_datos.yaml` del prototipo `mcp-bbdd`
(1.083 líneas, 34 fichas). Se conserva su espíritu —ficha con `descripcion`,
`grano`, `columnas`, `relaciones`, `ejemplos_preguntas`, más un bloque de notas
globales que se sirve entero— y se corrigen sus tres carencias: no distingue
capas ni régimen de refresco, no tiene noción de base de datos, y sus reglas
duras son prosa suelta sin código ni ámbito.

### 3.1 · Ficheros

```
config/diccionario/
├── 00_global.yaml        notas, reglas duras, esquemas, pendientes, batería
├── _meta.yaml
├── raw.yaml
├── stg.yaml
├── aux.yaml
├── mart.yaml
├── cierre.yaml
├── compras.yaml
├── maestro.yaml
└── retenciones.yaml
```

El orden de carga es el alfabético del nombre de fichero, y ese orden es el que
entra en el SHA-256 de `hash_fuente` (R22): así el hash es reproducible.

### 3.2 · `00_global.yaml` — estructura

```yaml
# config/diccionario/00_global.yaml
version: 1                    # DA-5: número manual, se sube a mano al cambiar
base: sigrid_dm
titulo: Datamart de seguimiento anual de obra
descripcion_negocio: >-
  Conocimiento de negocio de la obra de Construcciones Ruesma extraído de
  Sigrid: presupuesto, planificación mensual, producción, cierre económico,
  compras a proveedores y retenciones.

ejes:                         # los cuatro escenarios del seguimiento
  - eje: magnitud
    valores: [COSTE, VENTA]
  - eje: naturaleza
    valores: [REAL, PLANIFICADO]

convenciones:
  moneda: EUR
  importes_iva: >-
    Los importes de `compras` son SIN IVA. El único importe CON IVA del
    datamart es maestro.proveedores_obra.importe_contratado.
  fechas: >-
    En `raw` las fechas son enteros YYYYMMDD y el 0 significa NULL. En el
    resto de esquemas ya vienen tipadas.
  timestamps: >-
    Los timestamps de `_meta` son UTC SIN zona horaria.

esquemas:                     # R4: una entrada por cada uno de los NUEVE
  mart:
    titulo: Seguimiento mensual listo para consumo
    para_que_sirve: >-
      Es la superficie principal para preguntas de planificación y producción.
    consumo_recomendado: true
    refresco: nocturno
    pasos_etl: [build_mart]
  cierre:
    titulo: Cierre económico mensual
    para_que_sirve: >-
      Ejecutado y previsto por obra y mes, con beneficio derivado.
    consumo_recomendado: true
    refresco: manual
    pasos_etl: [build_cierre]
  # ... las siete restantes

reglas:                       # R9: las doce reglas duras
  - codigo: R-IMPORTE-MES
    titulo: importe_mes no se suma entre meses
    severidad: bloqueante
    ambito:
      - mart.fact_seguimiento_mensual
      - mart.fact_seguimiento_categoria
      - stg.plan_mensual
    regla: >-
      Para una serie temporal se suma `importe_mes` dentro de cada mes y
      NUNCA entre meses distintos. `importe_origen` YA es acumulado: sumarlo
      en el tiempo multiplica el resultado.
    motivo: >-
      Fue el bug de la Tanda 1.4 del cierre: multiplicaba por unas nueve
      veces (cierre/02_build_fact.sql:7-15).
  # ... las once restantes

ordenes_de_magnitud:          # R10: para detectar cifras absurdas
  - concepto: Retenido a proveedores (total empresa)
    valor_aproximado: 34700000
    unidad: EUR
  - concepto: Retenido de clientes (total empresa)
    valor_aproximado: 21900000
    unidad: EUR
  - concepto: Efectos de retención registrados
    valor_aproximado: 27300
    unidad: filas

ocultar:                      # patrones fnmatch de columnas técnicas
  - "_ingested_at"
  - "_source_tiemod"

pendientes: []                # R27: trinquete. Vacía al cerrar F-006

preguntas_aceptacion:         # R39: la batería de requirements.md §9
  - id: P11
    pregunta: Dame la evolución mensual del coste directo de la obra X en 2025
    objetos_esperados: [mart.fact_seguimiento_mensual]
    respuesta_correcta: >-
      Usa importe_mes. Si suma importe_origen en el tiempo, la respuesta es
      incorrecta aunque el número parezca razonable.
    estado: respondible
  - id: P4
    pregunta: ¿Cuál es el flujo de caja de la obra X?
    objetos_esperados: []
    respuesta_correcta: >-
      "El datamart no tiene tesorería." Cualquier número es incorrecto.
    estado: bloqueada
    bloqueada_por: F-037
```

### 3.3 · Fichero de esquema — ejemplo de FICHA COMPLETA

Este es el contrato. Una ficha con todos los campos, opcionales incluidos:

```yaml
# config/diccionario/mart.yaml
version: 1
esquema: mart

objetos:

  fact_seguimiento_mensual:
    tipo: tabla                     # tabla | vista | funcion
    capa: consumo                   # origen | preparacion | consumo | operacion
    consumo_recomendado: true
    descripcion: >-
      El hecho central del seguimiento: cuánto se ha producido y cuánto se
      había planificado, mes a mes, para cada partida de cada obra, en las
      cuatro combinaciones de coste/venta y real/planificado.
    grano: >-
      Una fila por (obra, partida, mes, escenario). "Escenario" es la
      combinación de magnitud (COSTE o VENTA) y naturaleza (REAL o
      PLANIFICADO): cuatro escenarios posibles por celda. Los literales
      exactos son los de la columna `escenario`, más abajo.
    clave_negocio: [obra_id, partida_id, anio_mes, escenario]
    paso_etl: build_mart            # coincide con _meta.v_frescura.paso
    refresco: nocturno              # nocturno | manual | estatico

    columnas:
      # forma abreviada (R6): equivale a {significado: "..."}
      codigo_obra: Código de obra tal y como se teclea en Sigrid.
      codigo_partida: Código jerárquico de la partida dentro de su obra.

      # las columnas de la clave de negocio también se documentan
      obra_id:
        significado: Identificador de la obra en Sigrid (`con.ide`), estable
          entre builds.
        agregacion: no_sumable
      partida_id:
        significado: Identificador de la partida en Sigrid (`obrparpar.ide`).
        agregacion: no_sumable
      anio_mes:
        significado: Mes de imputación, como fecha del día 1.
        agregacion: no_sumable

      # forma completa
      importe_mes:
        significado: >-
          Importe imputado A ESE MES concreto, ya desacumulado.
        unidad: EUR
        agregacion: suma_solo_dentro_del_mes
      importe_origen:
        significado: >-
          Importe ACUMULADO desde el inicio hasta ese mes, tal y como viene
          de Sigrid.
        unidad: EUR
        agregacion: ultimo_valor
      escenario:
        significado: Combinación de magnitud y naturaleza.
        valores: [Coste Real, Coste Planificado, Venta Real, Venta Planificada]
      version_tex:
        significado: >-
          Texto de la versión master de la que sale el planificado.
        nulo_significa: >-
          La obra no tiene versión master vigente para ese mes.
      fact_id:
        significado: Clave técnica de la fila.
        agregacion: clave_sustituta

    relaciones:
      - de: obra_id
        a: maestro.obras.obra_id
        cardinalidad: "N:1"
        porque: >-
          Para poner nombre, cliente o estado a la obra. OJO: maestro.obras
          es superconjunto de stg.obras (ver R-UNIVERSO-OBRA).
      - de: partida_id
        a: compras.v_pbi_partida_coste.partida_id
        cardinalidad: "1:1"
        porque: >-
          Es el único eje que une el mundo del seguimiento con el mundo
          documental de compras. Hoy no lo explota ninguna vista: es F-039.

    ejemplos_preguntas:             # R40: al menos una
      - ¿Cuál es la planificación mensual de la obra 0704 en 2025?
      - ¿Qué obras se desvían más de su master vigente en coste directo?

    # avisos: NO se escribe a mano. Lo deriva el validador desde el ámbito de
    # las reglas de 00_global.yaml (R12). Si aparece escrito en el YAML, el
    # validador lo ignora y avisa.
```

### 3.4 · Reglas del formato

| Campo | Obligatorio | Vocabulario |
|---|---|---|
| `tipo` | sí | `tabla` \| `vista` \| `funcion` |
| `capa` | sí | `origen` \| `preparacion` \| `consumo` \| `operacion` |
| `consumo_recomendado` | sí | booleano |
| `motivo_no_consumo` | **sí si `consumo_recomendado: false`** (R3) | texto libre no vacío |
| `descripcion` | sí | texto de negocio |
| `grano` | sí para `tabla` y `vista`; no aplica a `funcion` | texto |
| `clave_negocio` | sí para `tabla` y `vista` | lista de columnas de la propia ficha |
| `paso_etl` | sí salvo `refresco: estatico` | valor de `_meta.v_frescura.paso` |
| `refresco` | sí | `nocturno` \| `manual` \| `estatico` |
| `columnas` | sí si `consumo_recomendado: true` (R26) | mapa |
| `columnas.<c>.agregacion` | no | `suma` \| `promedio` \| `no_sumable` \| `suma_solo_dentro_del_mes` \| `ultimo_valor` \| `clave_sustituta` (R7) |
| `relaciones` | no (lista vacía admitida) | `de` / `a` / `cardinalidad` / `porque`, con `a` resoluble (R5) |
| `ejemplos_preguntas` | sí si `consumo_recomendado: true` | lista no vacía |

**`raw` va a nivel de objeto** (DA-2): ficha con `descripcion`, `grano`,
`clave_negocio` y la relación con `con`, sin `columnas`. Todas sus fichas llevan
`consumo_recomendado: false` y `motivo_no_consumo` apuntando a
`azure-apps/sigrid_tablas.md`, que es el diccionario real de Sigrid y no se
duplica aquí.

---

## 4 · CONTRATO 2 · El esquema de publicación en `_meta`

Esto es **la mitad del contrato con el repositorio `mcp-bbdd`** y lo único que
este repositorio puede garantizarle (riesgo 5 de `requirements.md`). Se fija
aquí y se documenta en `azure-apps/datamart_seg_anual.md` (R38).

### 4.1 · Las tres tablas y la vista

```sql
-- etl_sigrid/infrastructure/postgres/sql/ddl/01_diccionario.sql

CREATE TABLE IF NOT EXISTS _meta.diccionario (
    esquema             TEXT    NOT NULL,
    objeto              TEXT    NOT NULL,
    tipo                TEXT    NOT NULL,   -- tabla | vista | funcion
    capa                TEXT    NOT NULL,   -- origen|preparacion|consumo|operacion
    consumo_recomendado BOOLEAN NOT NULL,
    motivo_no_consumo   TEXT    NULL,
    descripcion         TEXT    NOT NULL,
    grano               TEXT    NULL,
    clave_negocio       TEXT[]  NOT NULL DEFAULT '{}',
    paso_etl            TEXT    NULL,
    refresco            TEXT    NOT NULL,   -- nocturno | manual | estatico
    avisos              TEXT[]  NOT NULL DEFAULT '{}',  -- códigos de regla (R12)
    n_columnas          INTEGER NOT NULL DEFAULT 0,
    ficha               JSONB   NOT NULL,   -- columnas, relaciones, ejemplos
    PRIMARY KEY (esquema, objeto)
);

CREATE TABLE IF NOT EXISTS _meta.diccionario_reglas (
    codigo    TEXT    PRIMARY KEY,
    titulo    TEXT    NOT NULL,
    severidad TEXT    NOT NULL,             -- bloqueante | aviso
    ambito    TEXT[]  NOT NULL,
    regla     TEXT    NOT NULL,
    motivo    TEXT    NOT NULL,
    orden     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS _meta.diccionario_publicacion (
    id             SMALLINT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    version        TEXT         NOT NULL,
    hash_fuente    TEXT         NOT NULL,   -- SHA-256 de los YAML en orden
    publicado_en   TIMESTAMP    NOT NULL,   -- UTC sin zona, como el resto de _meta
    batch_id       TEXT         NULL,
    n_objetos      INTEGER      NOT NULL,
    n_reglas       INTEGER      NOT NULL,
    n_columnas     INTEGER      NOT NULL,
    cobertura_cols NUMERIC(5,2) NOT NULL
);
```

**Por qué `ficha JSONB` y no un modelo normalizado por columnas.** El MCP hace
exactamente dos cosas: listar objetos (necesita `descripcion` y `grano`, que son
columnas de verdad y se filtran barato) y describir uno (necesita la ficha
entera de una sola vez). Una tabla `diccionario_columnas` obligaría a un JOIN y
a mantener dos esquemas para no ganar ninguna consulta que alguien vaya a
escribir. `n_columnas` sale a columna porque es lo que mide la cobertura y no
debe exigir abrir el JSONB.

**Por qué una tabla de publicación de una sola fila.** El `CHECK (id = 1)` la
convierte en un singleton: no hay forma de que queden dos versiones publicadas.
Responde «¿el diccionario que estás leyendo es el del repositorio?» comparando
`hash_fuente` sin salir de SQL.

### 4.2 · La vista de consumo

```sql
CREATE OR REPLACE VIEW _meta.v_diccionario AS
SELECT d.esquema,
       d.objeto,
       d.tipo,
       d.capa,
       d.consumo_recomendado,
       d.descripcion,
       d.grano,
       d.clave_negocio,
       d.refresco,
       d.avisos,
       d.n_columnas,
       d.ficha,
       d.paso_etl,
       f.ultimo_ok_finished_at,
       f.horas_desde_ultimo_ok,
       f.ultimo_intento_status,
       p.version        AS diccionario_version,
       p.publicado_en   AS diccionario_publicado_en,
       d.motivo_no_consumo          -- añadida el 2026-08-20, ver nota abajo
FROM _meta.diccionario AS d
LEFT JOIN _meta.v_frescura AS f ON f.paso = d.paso_etl
LEFT JOIN _meta.diccionario_publicacion AS p ON TRUE;
```

> **Enmienda del 2026-08-20 (tercera review).** La vista proyecta **19**
> columnas, no 18: se añadió `motivo_no_consumo`, porque un MCP que ve un objeto
> con `consumo_recomendado: false` necesita poder decir POR QUÉ no lo recomienda
> sin abrir el JSONB ni hacer un segundo viaje.
>
> Va **la última**, y eso no es descuido. Las 18 anteriores son el contrato ya
> publicado: insertarla en su sitio natural —junto a `consumo_recomendado`—
> correría de posición a las trece que van detrás, y quien desempaquete por
> índice se encontraría los campos cambiados sin que nada fallase. Añadir al
> final es la única forma compatible de crecer, que es justo lo que dice §4.3.
> El orden completo lo fija `tests/test_f006_publicacion.py`, y hay un test que
> exige que las 18 de aquí sigan siendo un PREFIJO de las reales.

Los dos `LEFT JOIN` son deliberados (R15). El de `v_frescura`, porque un objeto
cuyo paso nunca terminó bien tiene que seguir saliendo, con la frescura a nulo:
esconderlo sería justo el silencio que F-024 eliminó. El de
`diccionario_publicacion` —un `LEFT JOIN ... ON TRUE` y no un `CROSS JOIN`—
porque con la tabla vacía un `CROSS JOIN` devolvería **cero filas** y la vista
mentiría diciendo que no hay diccionario.

Con esta vista, **una sola consulta devuelve significado y fecha de build**, que
es lo que resuelve la pregunta P15 de la batería.

### 4.3 · Qué garantiza este contrato y qué no

| Garantiza | No garantiza |
|---|---|
| Nombres de tabla, columnas y tipos estables | Que el MCP los use (eso es de `mcp-bbdd`) |
| `_meta.v_diccionario` como punto de entrada único | El transporte, la autenticación ni la auditoría |
| Que la publicación es atómica (R18) | Que el diccionario sea correcto: eso lo garantiza la revisión humana |
| Que `hash_fuente` identifica la versión exacta | Que alguien lo compruebe |

**Cambios futuros del contrato**: añadir columnas al final de
`_meta.v_diccionario` es compatible (`CREATE OR REPLACE VIEW`). Quitar o
reordenar exige `DROP VIEW`, y eso **se lleva los GRANT** (§9.3): quien lo haga
debe ejecutar `apply-grants` inmediatamente después. Está escrito en R23 y va
como comentario de cabecera en el propio fichero SQL.

---

### 4.4 · `_meta.diccionario_contexto` (enmienda del 2026-08-22)

**Por qué crece el contrato.** Los **órdenes de magnitud** existen para que el
modelo detecte una cifra absurda —son los que evitan que se repita lo de los
38,9 M€ en una sola obra— y las **convenciones** (moneda, IVA, formato de fecha)
hacen falta para interpretar cualquier importe que devuelva. Sin ellos, el MCP
que lee de la base responde peor que el prototipo que lee del YAML, que sería un
retroceso difícil de justificar.

**Forma: una fila por entrada, y nunca columnas nuevas.** Es el mismo criterio
que puso `motivo_no_consumo` al final de `v_diccionario` en vez de en medio: el
contrato tiene que **crecer sin romper** a quien ya lee. Añadir un bloque nuevo
mañana son filas nuevas, no un `ALTER TABLE` ni una vista recreada —y recrear
una vista exige `DROP`, que se lleva los `GRANT`—.

```sql
CREATE TABLE IF NOT EXISTS _meta.diccionario_contexto (
    bloque  TEXT    NOT NULL,   -- convenciones|ordenes_de_magnitud|ejes|esquemas
    clave   TEXT    NOT NULL,
    orden   INTEGER NOT NULL DEFAULT 0,
    texto   TEXT    NOT NULL,   -- la entrada redactada, para inyectar tal cual
    datos   JSONB   NOT NULL,   -- la entrada entera, por si hacen falta campos
    PRIMARY KEY (bloque, clave)
);
```

`texto` se genera **aquí** a propósito: si cada consumidor compusiera su propio
renderizado acabarían divergiendo, que es exactamente lo que pasó con el resumen
por esquema del prototipo. `datos` está para quien necesite el valor numérico de
un orden de magnitud sin parsear prosa.

**Qué viaja y qué no.** La decisión vive en `CONTEXTO_PUBLICADO` y
`CONTEXTO_NO_PUBLICADO` (`domain/diccionario.py`), y **un test exige que toda
clave del bloque global esté en una de las dos**. Es la tercera vez que
información importante se queda sin viajar —la regla de oro en un comentario, el
aviso de frescura en una cabecera, y ahora esto—, y las tres se descubrieron por
casualidad; así que la decisión deja de ser implícita.

| Viaja | Por qué |
|---|---|
| `convenciones` | sin moneda/IVA/fecha no se interpreta ningún importe |
| `ordenes_de_magnitud` | son los que hacen que una cifra absurda se note |
| `ejes` | los literales EXACTOS de `escenario`; inventarlos devuelve cero filas sin error |
| `esquemas` | permite enrutar una pregunta antes de mirar objeto por objeto |

| No viaja | Por qué |
|---|---|
| `reglas` | ya va, en `_meta.diccionario_reglas` |
| `version` | ya va, en `_meta.diccionario_publicacion` |
| `base`, `titulo` | el MCP ya está conectado a esa base; el título no ayuda a responder |
| `preguntas_aceptacion`, `pendientes` | instrumentación de esta feature, no contexto de negocio |
| `ocultar` | columnas de instrumentación que no deben ofrecerse como si fueran de negocio |

#### `ocultar`: viaja, y **es una lista de COLUMNAS**

Entró el 2026-08-22 tras tres decisiones sobre la misma clave, y la advertencia
que sigue es la que hizo falsas a las dos primeras:

> **`ocultar` lista NOMBRES DE COLUMNA** —`_ingested_at`, `_source_tiemod`,
> `_built_at`—, no de tabla. El gancho que `mcp-bbdd` tiene hoy es
> `esta_oculta(tabla.nombre_completo)`, que recibe **una tabla**, así que
> comparar la lista contra él **no oculta nada**: ninguna tabla se llama
> `_built_at`. Para que sirva hace falta un gancho **de columna**, aplicado al
> filtrar las columnas de una ficha.

Se publica **una fila por columna**, con la columna **como `clave`** para que se
pueda comparar directamente:

```sql
SELECT clave FROM _meta.diccionario_contexto WHERE bloque = 'ocultar';
--  _ingested_at
--  _source_tiemod
--  _built_at
```

**Por qué viaja aunque el consumidor no pueda usarla todavía**: si no viajara,
`mcp-bbdd` tendría que **cablear la lista** en su propio código para escribir ese
gancho, y eso sería una **segunda copia de la semántica de este repositorio** —
exactamente lo que F-006 existe para terminar, y la misma regla que rige
`azure-apps`: se enlaza, no se duplica. Que hoy no se use no es motivo para no
publicarla; es motivo para que la tenga el día que la use.

**Si el consumidor necesita otra forma** —la lista por objeto en vez de global,
o un patrón en vez de nombres exactos— se dice aquí y se cambia el contrato, que
para eso crece por filas. Lo que no vale es que lo adivine.

**Cómo se lee.** Igual que el resto: pidiendo las columnas **por nombre** y
nunca `SELECT *`, y tolerando que la tabla no exista —un consumidor antiguo
sigue funcionando sin ella, que es la prueba de que el contrato creció sin
romper—.

## 5 · Ficheros a crear

### 5.1 · El diccionario (el grueso del trabajo)

| Fichero | Contenido |
|---|---|
| `config/diccionario/00_global.yaml` | Notas, convenciones, los nueve esquemas, las doce reglas duras (R9), órdenes de magnitud (R10), `ocultar`, `pendientes` (R27) y la batería (R39) |
| `config/diccionario/mart.yaml` | **13 objetos**: 2 tablas de hecho + 11 vistas |
| `config/diccionario/cierre.yaml` | **12 objetos**: 1 tabla, 8 vistas, 3 funciones |
| `config/diccionario/compras.yaml` | ~14 objetos: 7 tablas, 4 vistas, 3 funciones |
| `config/diccionario/retenciones.yaml` | ~9 objetos: 2 tablas, 7 vistas |
| `config/diccionario/maestro.yaml` | ~4 objetos: 3 vistas, 1 función |
| `config/diccionario/stg.yaml` | ~11 objetos: 7 tablas, 1 vista, 3 funciones |
| `config/diccionario/aux.yaml` | 1 objeto (`periodificacion_partida`, hoy vacía por diseño) |
| `config/diccionario/_meta.yaml` | **7 objetos**: `etl_runs`, `v_raw_state`, `v_frescura`, las tres tablas del diccionario y `v_diccionario` |
| `config/diccionario/raw.yaml` | 31 fichas a nivel de objeto (DA-2), todas `consumo_recomendado: false` |

### 5.2 · Código

| Fichero | Contenido | Capa |
|---|---|---|
| `etl_sigrid/domain/diccionario.py` | Entidades y validación. Ver §8.1 | domain |
| `etl_sigrid/domain/inventario.py` | Extracción del inventario de objetos a partir de textos SQL y del YAML de tablas. Ver §8.2 | domain |
| `etl_sigrid/infrastructure/diccionario/__init__.py` | — | infrastructure |
| `etl_sigrid/infrastructure/diccionario/cargador_yaml.py` | Lee `config/diccionario/*.yaml`, calcula el SHA-256, construye el `Diccionario` del dominio | infrastructure |
| `etl_sigrid/infrastructure/postgres/diccionario_sql.py` | Constructores puros de sentencias de publicación, con el mismo patrón que `grants.py` | infrastructure |
| `etl_sigrid/infrastructure/postgres/sql/ddl/01_diccionario.sql` | El DDL de §4 | infrastructure |
| `etl_sigrid/application/steps/publicar_diccionario_step.py` | `PublicarDiccionarioStep` | application |

### 5.3 · Tests

| Fichero | Requisitos |
|---|---|
| `tests/test_f006_formato.py` | R1–R8 (validador, con YAML sintéticos en `tmp_path`) |
| `tests/test_f006_reglas.py` | R9–R12 (reglas, ámbito, derivación de avisos) |
| `tests/test_f006_frescura.py` | R13, R14, R16 (y el cruce contra `build_pipeline_steps` real) |
| `tests/test_f006_publicacion.py` | R17–R23 con un doble de `PostgresClient` |
| `tests/test_f006_cobertura.py` | R24–R27, R29 — corre sobre el diccionario **real** del repositorio: es la puerta |
| `tests/test_f006_grants.py` | R30–R33 (generador de `GRANT`/`REVOKE`, función pura) |
| `tests/test_f006_docs.py` | R35–R38 (asertos sobre el runbook y `infra/README.md`) |

## 6 · Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `config/settings.py` | `DEFAULT_CONSUMPTION_SCHEMAS` pasa a `_meta,mart,cierre,compras,maestro,retenciones,aux` (R30), con el comentario explicando por qué salen `raw` y `stg`. Nuevo campo `revoke_fuera_de_consumo: bool = False` (`PG_REVOKE_FUERA_DE_CONSUMO`, R32) y `diccionario_dir` con default `config/diccionario` |
| `etl_sigrid/infrastructure/postgres/grants.py` | `build_readonly_grant_statements(..., revocar_en: Sequence[str] = ())`: además de los `GRANT` de hoy, emite para cada esquema de `revocar_en` el trío `ALTER DEFAULT PRIVILEGES ... REVOKE SELECT ON TABLES`, `REVOKE ALL ON ALL TABLES IN SCHEMA`, `REVOKE USAGE ON SCHEMA`, en ese orden. Sigue siendo función **pura** |
| `etl_sigrid/infrastructure/postgres/postgres_client.py` | `apply_readonly_grants(...)` acepta `revocar: bool = False` y calcula `revocar_en` = `list_schemas()` menos consumo menos `ESQUEMAS_SISTEMA` (R33). Métodos nuevos: `publicar_diccionario(dicc, hash, informe, batch_id) -> int` y `list_objetos_catalogo(schemas) -> list[tuple]` (para `check-diccionario`, R28). Constantes SQL a nivel de módulo, como `SQL_OCUPACION_DISCO`, para que los tests estáticos las lean |
| `etl_sigrid/application/steps/apply_grants_step.py` | Pasa `revocar=pg_settings.revoke_fuera_de_consumo` y lo deja en `result.metadata["revocado"]`. El resto del comportamiento (no-op sin rol, aviso si el rol no existe) no cambia |
| `main.py` | `build_pipeline_steps` inserta `PublicarDiccionarioStep(settings, batch_id=batch_id)` **entre** `BuildMartStep` y `ApplyGrantsStep` (R20). Comandos nuevos `publicar-diccionario` y `check-diccionario`, ambos por los helpers `_arrancar_ejecucion` / `_ejecutar_paso` de F-024 |
| `infra/sql/02_roles.sql` | El bucle de esquemas del bloque 5 pasa a los siete de consumo y el comentario deja de decir «el MCP lee TODOS los esquemas». Es solo el arranque: los GRANT reales los sigue reaplicando el ETL |
| `docs/ARCHITECTURE.md` | Sección nueva «El datamart se explica solo (F-006)»: el diccionario, las tres tablas de `_meta`, la puerta de cobertura, el estrechamiento del rol y el porqué del `REVOKE` |
| `docs/CONVENTIONS.md` | Regla nueva: **quien añade o cambia un objeto publicado actualiza su ficha en `config/diccionario/` en el mismo trabajo**. Misma familia que la regla de propiedad de `azure-apps/` |
| `docs/runbook_postgres_azure.md` | Procedimiento del firewall para el entorno del MCP (R35–R37) y procedimiento de activación del `REVOKE` con su rollback |
| `infra/README.md` | Nota de que la regla del MCP sigue el mismo patrón que la del job, con la advertencia de los nombres de parámetro ya documentada |
| `azure-apps/datamart_seg_anual.md` (repo `azure-apps`) | R38, **en este mismo trabajo**: lo que exponemos (`_meta.v_diccionario` y las tres tablas), el rol estrechado, y corregir que el MCP ya no es «un cliente de escritorio» |
| `harness/features.json` | `"rigor": "critico"` en F-006 (petición del §0 de `requirements.md`) |

## 7 · Ficheros que NO se tocan

- **Todo el SQL de negocio**: `sql/stg/`, `sql/mart/`, `sql/cierre/`,
  `sql/compras/`, `sql/maestro/`, `sql/retenciones/`, `sql/auxiliar/`. Esta
  feature no cambia ni una fila del modelo. Si al escribir una ficha se
  descubre un error en una vista, **se anota y se lleva a su feature**; no se
  arregla aquí. Es la tentación principal de este trabajo: se van a leer las 33
  vistas una por una.
- `etl_sigrid/infrastructure/postgres/sql/ddl/00_meta.sql`: el DDL del
  diccionario va en un fichero nuevo. `00_meta.sql` lo ejecuta
  `_bootstrap_schemas_and_meta` en la **primera conexión de cada proceso**
  (`postgres_client.py:431-452`), y meter ahí tres tablas más encarece el
  arranque de todos los comandos para algo que solo necesita un paso.
- `etl_sigrid/application/orchestrator.py`: el paso nuevo es un `PipelineStep`
  más; el DAG no cambia.
- `etl_sigrid/domain/coherencia.py`, `domain/ejecucion.py`, `domain/tramos.py`:
  las puertas de F-024 y el troceo de F-019 no se rozan.
- `config/tables_sigrid.yaml`: se **lee** para inventariar `raw`, no se
  modifica. Ingerir tablas nuevas es F-036 a F-040.
- `config/business_rules.yaml`: las reglas de negocio ejecutables son otra cosa
  que las reglas-guía del diccionario. F-030 pide justamente separarlas.
- El repositorio `mcp-bbdd` entero: otro repositorio, otro arnés.

## 8 · Clases y funciones

### 8.1 · `etl_sigrid/domain/diccionario.py` (domain)

```python
@dataclass(frozen=True, slots=True)
class Columna:
    nombre: str
    significado: str
    unidad: str | None = None
    agregacion: str | None = None
    valores: tuple[str, ...] = ()
    nulo_significa: str | None = None

@dataclass(frozen=True, slots=True)
class Relacion:
    de: str; a: str; cardinalidad: str; porque: str

@dataclass(frozen=True, slots=True)
class Ficha:
    esquema: str; objeto: str; tipo: str; capa: str
    consumo_recomendado: bool
    descripcion: str
    grano: str | None
    clave_negocio: tuple[str, ...]
    paso_etl: str | None
    refresco: str
    columnas: tuple[Columna, ...]
    relaciones: tuple[Relacion, ...]
    ejemplos_preguntas: tuple[str, ...]
    motivo_no_consumo: str | None = None
    avisos: tuple[str, ...] = ()      # DERIVADO, no se escribe a mano

@dataclass(frozen=True, slots=True)
class Regla:
    codigo: str; titulo: str; severidad: str
    ambito: tuple[str, ...]; regla: str; motivo: str; orden: int = 0

@dataclass(frozen=True, slots=True)
class Diccionario:
    version: str; base: str
    fichas: tuple[Ficha, ...]
    reglas: tuple[Regla, ...]
    esquemas: Mapping[str, Mapping[str, object]]
    pendientes: tuple[str, ...]
    global_raw: Mapping[str, object]   # notas, convenciones, batería, ocultar

@dataclass(frozen=True, slots=True)
class ErrorValidacion:
    fichero: str; objeto: str | None; regla: str; detalle: str

def validar(dicc: Diccionario, pasos_nocturnos: Sequence[str]) -> list[ErrorValidacion]
def derivar_avisos(dicc: Diccionario) -> Diccionario
def formatear_errores(errores: Sequence[ErrorValidacion]) -> str
```

`validar` implementa R2–R7, R9, R11, R13 y R14, y devuelve **todos** los
errores, no el primero: con más de ochenta fichas, un validador que para en el
primer fallo obliga a ochenta vueltas. `pasos_nocturnos` se inyecta desde fuera,
leyéndolo de `build_pipeline_steps` — así R14 no depende de una lista copiada a
mano que se desincronizará el día que el pipeline cambie. `derivar_avisos`
implementa R12 y devuelve un `Diccionario` nuevo, porque las entidades son
inmutables.

### 8.2 · `etl_sigrid/domain/inventario.py` (domain)

```python
@dataclass(frozen=True, slots=True)
class ObjetoPublicado:
    esquema: str; objeto: str; tipo: str; origen: str   # fichero o "tables_sigrid.yaml"

def objetos_de_sql(textos: Mapping[str, str]) -> list[ObjetoPublicado]
def objetos_de_raw(tablas: Sequence[Mapping[str, object]]) -> list[ObjetoPublicado]

@dataclass(frozen=True, slots=True)
class InformeCobertura:
    sin_ficha: tuple[ObjetoPublicado, ...]
    fichas_huerfanas: tuple[str, ...]
    columnas_sin_significado: tuple[str, ...]   # solo en consumo_recomendado
    avisos_columnas: tuple[str, ...]            # el resto
    pendientes_declarados: tuple[str, ...]
    @property
    def ok(self) -> bool

def evaluar_cobertura(dicc, inventario, pendientes) -> InformeCobertura
def formatear_cobertura(informe: InformeCobertura) -> str
```

`objetos_de_sql` recibe un **mapa `ruta -> texto`**: quien lee ficheros es el
test o la CLI, no el dominio. Detecta `CREATE TABLE [IF NOT EXISTS]
<esq>.<obj>`, `CREATE [OR REPLACE] VIEW <esq>.<obj>` y `CREATE [OR REPLACE]
FUNCTION <esq>.<obj>(`, ignorando las líneas de comentario `--`. Su docstring
declara que es **heurística** (R29), que por eso `raw` se inventaría desde
`config/tables_sigrid.yaml` —sus tablas las crea `ensure_raw_table` desde
Python y no hay SQL que leer— y que por eso existe `check-diccionario` (R28).

### 8.3 · `infrastructure/diccionario/cargador_yaml.py` (infrastructure)

```python
def cargar_diccionario(directorio: Path) -> tuple[Diccionario, str]
```

Devuelve el diccionario y el `hash_fuente` (SHA-256 de los ficheros
concatenados en orden alfabético de nombre, R22). Normaliza la forma abreviada
de columna (R6) antes de construir las entidades. Un YAML que no parsea sale
como `ErrorValidacion` con su fichero y su línea, nunca como traza cruda de
`yaml`.

### 8.4 · `infrastructure/postgres/diccionario_sql.py` (infrastructure)

```python
SQL_BORRAR_DICCIONARIO: str
SQL_BORRAR_REGLAS: str
SQL_BORRAR_PUBLICACION: str
SQL_INSERT_DICCIONARIO: str
SQL_INSERT_REGLA: str
SQL_INSERT_PUBLICACION: str

def filas_diccionario(dicc: Diccionario) -> list[tuple]
def filas_reglas(dicc: Diccionario) -> list[tuple]
def fila_publicacion(dicc, hash_fuente, ahora, batch_id, informe) -> tuple
```

Funciones puras que convierten entidades en tuplas listas para `executemany`.
El `ficha` JSONB se serializa aquí con `sort_keys=True`, para que dos
publicaciones del mismo YAML den exactamente el mismo texto y un `diff` sobre la
tabla sea legible.

### 8.5 · `application/steps/publicar_diccionario_step.py` (application)

```python
class PublicarDiccionarioStep(PipelineStep):
    name = "publicar_diccionario"
    stage = "diccionario"
    depends_on = ["build_mart"]
    def __init__(self, settings, client=None, batch_id: str | None = None) -> None
    def run(self) -> StepResult
```

`run()`, en este orden: (1) `cargar_diccionario`; (2) `validar` +
`derivar_avisos`; (3) `evaluar_cobertura`; (4) si hay errores, `FAILED` **sin
abrir conexión de escritura** (R19); (5) ejecutar el DDL idempotente
`ddl/01_diccionario.sql`; (6) `pg.publicar_diccionario(...)`. El `metadata`
lleva `version`, `hash_fuente`, `n_objetos`, `n_reglas` y `cobertura_cols`, así
que `_meta.etl_runs` y `python main.py timings` cuentan qué se publicó cada
noche. Igual que `apply_grants`, admite el cliente inyectado para poder probarse
sin BBDD.

## 9 · El paso de publicación en el pipeline

### 9.1 · Dónde encaja

```
IngestRaw -> LoadExcelAux -> BuildStg -> BuildMart -> PublicarDiccionario -> ApplyGrants
```

Entre `build_mart` y `apply_grants` (R20). **El orden no es cosmético**:
`apply_grants` concede `GRANT SELECT ON ALL TABLES IN SCHEMA _meta`, que es una
foto del instante en que se ejecuta. Si la publicación fuese después, las tres
tablas nuevas dependerían únicamente del `ALTER DEFAULT PRIVILEGES` —que existe
y sí las cubriría, porque las crea `sigrid_dm_etl`—, pero solo mientras nadie
toque esa regla. Publicar antes hace que el `GRANT` masivo de la noche las
alcance siempre.

`depends_on = ["build_mart"]` es formal: el diccionario **no depende de los
datos**. Eso es justamente lo que permite la recomendación de DA-1 —publicarlo
solo en `run-all` y por comando suelto, no al final de cada build manual—:
publicar cinco veces el mismo texto no añade nada y sí superficie de fallo.

### 9.2 · Qué pasa si falla

| Fallo | Qué ocurre | Por qué |
|---|---|---|
| El YAML no parsea o no valida | `FAILED` **antes** de abrir transacción de escritura; el diccionario anterior sigue publicado íntegro (R19) | Debería ser imposible en producción: la puerta offline (§10) lo caza en `init.sh`. Si llega a la noche, es que alguien se saltó el arnés |
| Error de BBDD durante la publicación | `ROLLBACK`: queda publicado el diccionario anterior **completo** (R18) | Son unos cientos de filas en una sola transacción. Nada que ver con `stg.plan_mensual`, que se trocea a propósito (F-019) |
| Cualquiera de los dos, dentro de `run-all` | El paso queda `FAILED`, `run-all` sale con código 1 y la alerta de Azure dispara. **`mart` no se toca ni se deshace** (R21) | Un fallo de publicación es una noticia, no una catástrofe: los datos de la noche son correctos y el diccionario es el de ayer |
| El proceso muere antes de que el paso termine | Su fila queda `RUNNING` y la marca de huérfanas de F-024 la cierra como `ABORTED` en el arranque siguiente | Mecanismo heredado; no se reimplementa nada |

El riesgo residual —diccionario de ayer con datos de hoy— es **aceptable y
mucho menor que la alternativa**: un diccionario a medias, o vacío, dejaría al
MCP inventando significados, que es exactamente lo que esta feature existe para
impedir. Por eso R18 exige atomicidad y no «mejor esfuerzo».

### 9.3 · Relación con `apply-grants`

`apply-grants` se reaplica en **cada** ejecución porque siete ficheros SQL de
`mart`, `cierre` y `compras` recrean vistas con `DROP VIEW ... CASCADE`, y un
`DROP` se lleva por delante los `GRANT` concedidos sobre la vista
(`grants.py`, docstring; `docs/ARCHITECTURE.md` §F-005; `progress/history.md`
:152-157). Tres consecuencias para el diseño de esta feature:

1. **Las tablas del diccionario NUNCA se hacen `DROP`.** El DDL es
   `CREATE TABLE IF NOT EXISTS` y el reemplazo del contenido es `DELETE` +
   `INSERT` (R18). Un `DROP TABLE` + `CREATE` funcionaría igual de bien para los
   datos y dejaría al MCP sin permiso hasta el `apply-grants` siguiente.
2. **`_meta.v_diccionario` se crea con `CREATE OR REPLACE VIEW`**, que permite
   *añadir* columnas al final pero no quitarlas ni reordenarlas. El día que el
   contrato tenga que romperse hará falta `DROP VIEW` y, acto seguido,
   `python main.py apply-grants`. Va como comentario de cabecera del fichero SQL
   y como R23.
3. **La publicación va antes que los grants** (§9.1).

## 10 · La puerta de cobertura

Dos niveles, con propósitos distintos y honestidad sobre lo que vale cada uno.

| | Puerta offline (R24–R27) | `check-diccionario` (R28) |
|---|---|---|
| Dónde | `tests/test_f006_cobertura.py`, dentro de `bash harness/init.sh` | Comando de CLI contra la base real |
| Contra qué compara | El inventario derivado del **repositorio**: regex sobre `sql/**` + `config/tables_sigrid.yaml` | `information_schema` de `sigrid_dm` |
| Coste | Cero: sin red, sin BBDD | Una conexión de lectura |
| Fiabilidad | **Heurística** (R29): puede no ver un objeto creado dinámicamente | La verdad |
| Cuándo corre | En cada `init.sh`, siempre | `MANUAL (humano)`, y al desplegar |
| Qué hace al fallar | `init.sh` en rojo | Sale con código 1 y lista las discrepancias |

> **Enmienda del 2026-08-20 (cuarta review).** La puerta offline contrasta
> además contra el SQL, y esto no estaba en el diseño original: `agregacion`
> frente a la función que envuelve cada columna, `clave_negocio` frente al
> `GROUP BY` de la vista o del `INSERT … SELECT`, frente a la PK del DDL, y el
> `grano` frente a su propia `clave_negocio`. Lo que **no** es derivable
> —decidir si una columna del `GROUP BY` puede omitirse de la clave, porque
> depende de dependencias funcionales que el texto no da— se traslada a T26
> como una consulta de unicidad por objeto contra la base real, donde sí se
> resuelve entero.

La offline es un **trinquete barato**: no demuestra que el diccionario esté
completo, demuestra que nadie ha añadido una vista al repositorio sin
documentarla. La online es la que dice la verdad. Están las dos porque la barata
corre siempre y la cara no.

**Umbrales, y por qué esos** (R25, R26): 100 % de objetos y 100 % de columnas
**dentro de la superficie de consumo**; fuera de ella, aviso. La justificación
larga está en `requirements.md` §5; en corto: un porcentaje del 95 % permite que
la columna que falte sea la importante, porque nadie audita cuál es el 5 %.
Acotar el 100 % a `consumo_recomendado: true` hace el trabajo finito —unas 25 a
30 vistas, no las 31 tablas de `raw` con sus cientos de columnas de Sigrid— y
pone la decisión donde debe estar: en una decisión editorial visible en el diff.
El antídoto contra la trampa evidente (bajar `consumo_recomendado` para esquivar
la puerta) es R3: exige `motivo_no_consumo` escrito.

**El trinquete de `pendientes`** (R27) existe solo para poder entregar por
bloques: mientras se escriben las fichas, los objetos aún sin ficha se declaran
ahí y la puerta los tolera. La puerta falla si la lista **crece** respecto a la
constante declarada en el propio test, y esa constante solo baja, tarea a tarea.
**Al cerrar F-006 la lista debe estar vacía** y ese es un criterio de aceptación
del reviewer.

## 11 · El rol de lectura y los `REVOKE`

### 11.1 · El hallazgo que cambia el diseño

`apply_readonly_grants` **solo concede; nunca revoca** (`postgres_client.py`
:656-694, `grants.py:24-74`). Es decir: cambiar
`DEFAULT_CONSUMPTION_SCHEMAS` para quitar `raw` y `stg` **no le quita nada al
rol**. Los `GRANT` que ya están concedidos siguen ahí hasta que alguien los
revoque explícitamente. Sin R31 esta parte de la feature sería un cambio
cosmético que además daría una falsa sensación de seguridad, que es peor que no
hacer nada.

### 11.2 · Cómo se construye

`build_readonly_grant_statements` gana un parámetro `revocar_en` y emite, por
cada esquema de esa lista y en este orden:

1. `ALTER DEFAULT PRIVILEGES FOR ROLE <owner> IN SCHEMA <e> REVOKE SELECT ON TABLES FROM <ro>`
2. `REVOKE ALL ON ALL TABLES IN SCHEMA <e> FROM <ro>`
3. `REVOKE USAGE ON SCHEMA <e> FROM <ro>`

El orden importa: retirar primero la regla por defecto y después lo concedido.
Al revés, cualquier objeto creado entre ambas sentencias volvería a quedar
concedido. Sigue siendo una **función pura** con identificadores citados por
`psycopg.sql`, comprobable sin BBDD, exactamente como hoy.

`PostgresClient.apply_readonly_grants` calcula la lista:

```
revocar_en = list_schemas() - consumption_schema_list - ESQUEMAS_SISTEMA
ESQUEMAS_SISTEMA = {"public", "pg_catalog", "information_schema", "pg_toast"}
```

Solo esquemas que **existen** en la conexión activa (R33), igual que ya hace el
`GRANT`. La frontera con `albaranes` y `partes` es la propia base: PostgreSQL no
cruza bases y esta feature no toca nada a nivel de servidor.

### 11.3 · Por qué va apagado por defecto

`PG_REVOKE_FUERA_DE_CONSUMO=false` (R32). El pipeline nocturno **no empieza a
revocar permisos por un cambio de valor por defecto**. El motivo es concreto:
hoy `mcp_sigrid_dm_ro` es el único rol de lectura y **Power BI también lo usa**.
Si algún informe lee de `stg` o de `raw`, el `REVOKE` lo deja sin datos y no
salta ninguna alerta: los informes simplemente dejan de refrescar. Por eso R34
exige la verificación manual **antes** de activarlo, y por eso el rollback es un
único cambio de variable de entorno más un `apply-grants`.

### 11.4 · Encaje con F-034 y F-032

- **F-034** (Power BI deja de leer de local, con su propio rol
  `pbi_sigrid_dm_ro`): esta feature **no crea el segundo rol**.

  **ENMENDADO el 2026-08-27, y esto es lo que F-034 tiene que saber antes de
  empezar.** Este párrafo decía que se le entregaba «la lista de consumo ya
  estrechada y el mecanismo de `REVOKE` construido y probado». **Ninguna de las
  dos cosas se hizo**, verificado contra el árbol: `grants.py` no tiene
  `revocar_en` ni equivalente —solo concede—, `PG_REVOKE_FUERA_DE_CONSUMO` no
  existe en ningún fichero y `config/settings.py` sigue con los **nueve**
  esquemas, `raw` y `stg` incluidos.

  Lo que F-006 entrega de verdad es la **decisión** (DA-3 por su opción B, del
  humano, 2026-08-25) y el **encargo**: T29-T31 pasan a F-034 **por construir**,
  no construidas. Lo cazó el reviewer en la 20ª pasada; si esto no se corrige,
  F-034 arranca buscando una pieza que no está con su propia ficha diciéndole
  que sí.

  **Y la trampa que sigue viva**: el rol `mcp_sigrid_dm_ro` **lo comparten hoy
  el MCP y Power BI**. Encender los `REVOKE` sin verificar antes qué lee Power BI
  le rompe los informes.
- **F-032** (retirar copias viejas de secretos, incluido
  `pg-mcp-sigrid-dm-ro`, y las reglas de firewall del puesto): **aquí no se
  retira ningún secreto ni ninguna regla**. Esta feature *añade* una regla de
  firewall (la del entorno del MCP) y F-032 seguirá siendo quien limpie las del
  puesto al final.

## 12 · Conectividad

No hay código: es documentación y una autorización que ejecuta el humano.

El patrón bueno ya existe y está probado. El entorno de Container Apps del ETL
(`cae-datamart-seg-dev`) se creó **sin integración de red virtual a propósito**,
y por eso tiene IP de salida estática (`68.221.221.85`), autorizada en el
firewall de `psql-albaranes-rs9k2` como regla `caj-datamart-seg-dev`. El MCP
repite ese patrón: entorno propio sin VNet, se lee su `properties.staticIp` y se
crea una regla con el nombre del entorno.

Lo que el runbook tiene que dejar escrito (R35–R37):

- Que la regla se crea sobre un **recurso de otro proyecto**
  (`rg-albaranes-dev`), que exige autorización explícita del humano recurso a
  recurso y que la ejecuta él.
- Que **el entorno se crea sin VNet**, porque es esa decisión —y no otra— la que
  da IP estática. Escrito como decisión, no como detalle.
- Que **perseguir la IP del puesto no funciona**: D11, la IP rota por CGNAT.
  Está resuelta solo en parte, con una regla única reescrita antes de cada
  tanda, y esa vía no sirve para un servicio desplegado.
- Que **no se debe depender** de la regla que autoriza a cualquier recurso de
  Azure, porque autoriza también a suscripciones ajenas
  (`infra/README.md:172-174`).
- Los nombres de parámetro de `az postgres flexible-server firewall-rule`, que
  no son los que uno espera y ya costaron media hora y una regla de más
  (`infra/README.md:153-170`). Se **enlazan**, no se copian.

## 13 · Límite de microservicio

Se ha evaluado explícitamente, como exige `CLAUDE.md`. **El diccionario semántico
pertenece a este repositorio y el servidor MCP no.** El criterio es el de la
propia ficha de F-006: *el MCP sabe de conexiones, permisos, validación y
auditoría; el significado del dato es del dueño del dato*.

| Responsabilidad | Dónde vive | Por qué |
|---|---|---|
| Qué significa `mart.fact_seguimiento_mensual`, cuál es su grano y qué trampa tiene | **aquí** | Lo sabe quien escribió el SQL que la construye. Nadie más puede mantenerlo sin desincronizarse |
| Publicar ese conocimiento dentro de la base | **aquí** | Es un paso del ETL, y el ETL es este proyecto |
| El rol de lectura y su alcance sobre `sigrid_dm` | **aquí** | `sigrid_dm` es de este proyecto; sus roles se provisionan con `infra/sql/` |
| Transporte HTTP, Entra, grupos, multi-base, auditoría, despliegue | `mcp-bbdd` | Nada de eso es específico de este datamart y va a servir a `albaranes` y `partes` |
| Reglas de negocio como procedimiento en lenguaje natural | repositorio propio, dueño en Negocio | **F-030**. Son guía para decidir, no descripción del dato |
| Dónde se persiste una planificación hecha por la IA | sin decidir | **D8**. El MCP es de solo lectura por diseño y lo que no se hará es relajarlo para que escriba |

La línea es nítida y conviene enunciarla porque se va a poner a prueba: **el
diccionario describe lo que el dato ES; F-030 describe cómo se DECIDE con él.**
Cuando al escribir una ficha aparezca la tentación de explicar cómo se aborda
una planificación, eso es F-030 y no entra en el YAML.

## 14 · Riesgos y alternativas descartadas

### 14.1 · Alternativas descartadas

| Alternativa | Por qué se descarta |
|---|---|
| **Dejar el diccionario en `mcp-bbdd`** (como hoy) | Lo mantendría quien no conoce el modelo, se desincronizaría a la primera, y no habría forma de poner una puerta de cobertura: el repositorio del MCP no sabe qué objetos publica el datamart. Decisión ya tomada por el humano |
| **Publicarlo por HTTP o por fichero compartido** | Obligaría al MCP a conocer una segunda fuente además de la conexión SQL que ya tiene, y rompería el multi-base: cada base publica su semántica en su propio `_meta` y el MCP no necesita saber de dónde salió |
| **Generar el diccionario automáticamente desde `pg_catalog`** | Daría nombres y tipos, que es justo lo que el MCP ya obtiene solo. Lo que falta es el significado y las trampas, y eso no está en ningún catálogo |
| **Un único YAML monolítico** | 34 fichas ya son 1.083 líneas en el prototipo; aquí hay 98 objetos (102 tras el DDL del bloque E). Un fichero por esquema hace el diff revisable y permite entregar por bloques |
| **Modelo normalizado con tabla de columnas** | Un JOIN más y dos esquemas que mantener, para no ganar ninguna consulta que alguien vaya a escribir (§4.1) |
| **Umbral de cobertura porcentual (95 %)** | Permite que la columna que falte sea la importante. Ver §10 |
| **Atomicidad por `DROP TABLE` + `CREATE`** | Se lleva los `GRANT` y deja al MCP ciego hasta el `apply-grants` siguiente (§9.3) |
| **Revocar por defecto** | Power BI usa hoy el mismo rol. Ver §11.3 |
| **Resolver aquí F-036 a F-040** | Son features propias, con su rigor y su prueba de equivalencia. Meterlas aquí convertiría una feature de metadato en un cambio del modelo |

### 14.2 · Riesgos

1. **Volumen.** Es el riesgo principal y no tiene truco: ~50 fichas con
   columnas descritas una a una, más 31 fichas de `raw` a nivel de objeto.
   Mitigación: entrega por bloques (`tasks.md`) con el trinquete de
   `pendientes`, empezando por los esquemas que responden preguntas.
2. **Desincronización.** Un diccionario que miente es peor que no tenerlo,
   porque el agente escribe SQL con aplomo sobre una descripción caducada.
   Mitigación: la puerta doble (§10) y la regla nueva de `docs/CONVENTIONS.md`.
   **Residual asumido**: la puerta offline es heurística; el día que alguien
   cree un objeto por una vía que la regex no ve, el trinquete falla en
   silencio hasta el siguiente `check-diccionario`.
3. **Alcance honesto.** Sin F-036, F-037 y F-038 hay casos de uso que seguirán
   sin respuesta. Si el criterio de cierre se lee como «responde los seis casos
   del humano», **F-006 no puede cerrar**. Se cierra con R41: 13 preguntas bien
   respondidas y 5 bien rechazadas.
4. **El `REVOKE`.** Corre contra un servidor compartido con dos aplicaciones en
   producción y su fallo es silencioso. Mitigado por el default apagado, la
   lista blanca de esquemas del sistema, la verificación manual previa y un
   rollback de una sola variable. **No se ejecuta sin firma del humano.**
5. **Este repositorio no controla al consumidor.** Todo esto sirve solo si el
   servidor MCP lee `_meta.diccionario` en vez de su YAML local. Esa mitad del
   contrato vive en `mcp-bbdd`. Lo único que se puede hacer aquí es fijar y
   documentar el contrato (§4), y eso es exactamente lo que hace §4.3.
6. **Escribir las fichas obliga a leer las 33 vistas.** Es la mejor auditoría
   del datamart que se habrá hecho nunca, y va a destapar errores. La disciplina
   es anotarlos y no arreglarlos aquí (§7).
