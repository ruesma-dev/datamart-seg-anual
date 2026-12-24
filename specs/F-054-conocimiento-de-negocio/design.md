<!-- specs/F-054-conocimiento-de-negocio/design.md -->
# F-054 · Diseño · Glosario de negocio para la IA (`_meta.glosario`)

**Rigor: `estandar`** (propuesto, D1; hoy `documental` en `features.json`, que no cabe: hay tabla
nueva en el DDL de `_meta`, cargador, validación, publicación y una comprobación nueva). No se
propone `critico`: el disparador 4 (contrato que consume `mcp-bbdd`) se cumple solo de forma
aditiva —una tabla nueva; lo publicado no cambia de forma— y el 5 en una puerta NUEVA, no en una
existente. Mismo caso que F-147 y F-149, que fueron `estandar`.

Fuente: `docs/referencia/09_glosario_terminos_ruesma.md` (41 conceptos, Control de Costes,
versión de 10/12/2026). Cifras: spec-author, Azure, SOLO LECTURA, MCP `bbdd-ruesma-azure`,
2026-12-16 (diccionario publicado v85; el árbol de `main` va por la v91). Detalle y consultas:
`progress/spec_F-054.md`.

## 1. Encaje y límite

Es la capa de SIGNIFICADO sobre lo que ya publica el diccionario de F-006: sin ingesta, sin build,
sin cifra nueva. Vive donde decidió la ficha (2026-10-20, no se reabre): un YAML propio en
`config/diccionario/`, publicado como TABLA en `_meta` por el MISMO paso `publicar_diccionario`, y
una línea en `convenciones`. `mcp-bbdd` no cambia: la lee con `consultar` y `buscar_valor`. No es
F-030 (planificar) ni F-039 (vistas puente). Dentro del límite del proyecto.

## 2. Frontera

**¿Cruza la frontera del proyecto? Sí, en lo publicado.** Aparece la tabla `_meta.glosario`, que lee
`mcp-bbdd` (lista blanca por esquema: `_meta` ya está), y una entrada nueva en
`_meta.diccionario_contexto`. `mcp-bbdd` cachea el contexto hasta reiniciar (memoria «El servidor
MCP: lista blanca y caché propias»): tras la primera publicación hay que reiniciarlo. Documento del
ecosistema: `azure-apps/datamart_seg_anual.md` (`pull --rebase` antes, solo ese documento, commit
aparte, sin push; ante conflicto, PARAR). Permisos: ninguno nuevo; `apply-grants` ya concede
`_meta` a los cinco perfiles (a comprobar en T12, R19).

## 3. Formato

### 3.1 `config/diccionario/glosario.yaml`

Raíz: `version` (entero), `dueno` (texto), `fuente` (fichero de `docs/referencia/` y versión),
`terminos` (mapa id -> término). Por término:

| Clave | Oblig. | Qué es |
|---|---|---|
| `numero` | sí | El número del PDF (1-41); `null` si no es de Control de Costes (D8) |
| `termino` | sí | El título literal del PDF («Incurrido / coste incurrido») |
| `sinonimos_texto` | no | El párrafo «Sinónimos.» literal (R21) |
| `nombres` | sí | Lista curada para buscar: el término y sus sinónimos sueltos (R7) |
| `significado` / `cuando` | sí / no | «Qué es» y «Cuándo y cómo», literales (R21) |
| `trampas` | no | Lista; las del PDF, literales |
| `definicion` | sí | `negocio` / `pendiente_negocio` |
| `contraste` | sí | `coincide` / `con_nota` / `difiere` / `sin_dato` (R4) |
| `discrepancias` | si difiere | Lista de `{negocio, datamart, resuelve}`; `resuelve` = `F-NNN` o `NEGOCIO` |
| `notas` | si con_nota | Lista de textos del datamart para la IA |
| `donde` | salvo sin_dato | Lista de `{objeto, columnas?, valores?: {columna: [..]}}` (R6) |
| `consulta_ejemplo` | no | SQL con `:parametros` (R8, R13) |
| `relacionados` | no | Ids de otros términos (R7) |
| `orden` | no | Por defecto, `numero` |

Las palabras de Negocio NO se reescriben (R21): lo que el dato no sigue se dice al lado, en
`discrepancias`; lo que hay que saber para usar el dato, en `notas`. **Nombres compartidos en el
PDF** (medidos con un script sobre `09`): «cierre» y «cierre mensual» (4 y 39), «fase 0», «coste
fase 0», «coste previsto» y «previsto» (5 y 22), «DPC» y «planificación de compras» (19 y 27),
«periodificables» (10 y 18). Se publican en los dos y cada pareja se cita en `relacionados`: la
IA ve los dos términos y elige; no se inventa un dueño único.

### 3.2 `_meta.glosario` (capa `_meta`, `etl_sigrid/infrastructure/postgres/sql/ddl/01_diccionario.sql`)

`termino_id TEXT PK`, `numero INTEGER`, `termino TEXT NOT NULL`, `nombres TEXT NOT NULL` (para
`buscar_valor` e `ILIKE`), `significado TEXT NOT NULL`, `sinonimos_texto TEXT`, `cuando TEXT`,
`trampas TEXT[] NOT NULL DEFAULT '{}'`, `definicion TEXT NOT NULL CHECK (definicion IN
('negocio','pendiente_negocio'))`, `fuente TEXT NOT NULL`, `contraste TEXT NOT NULL CHECK (contraste
IN ('coincide','con_nota','difiere','sin_dato'))`, `discrepancias JSONB NOT NULL DEFAULT '[]'`,
`notas JSONB NOT NULL DEFAULT '[]'`, `donde JSONB NOT NULL DEFAULT '[]'`, `consulta_ejemplo TEXT`,
`relacionados TEXT[] NOT NULL DEFAULT '{}'`, `orden INTEGER NOT NULL`. Los `CHECK` van en el
`CREATE` (nace vacía). Crece añadiendo columnas AL FINAL, como el resto de `_meta` (su `COMMENT`).
Tamaño estimado: ~95.000 caracteres (las 41 secciones de `09` miden ~75.000, más contraste y
`donde`); NO entra en el contexto: se lee bajo demanda.

## 4. Ficheros

**Crear**
- `config/diccionario/glosario.yaml` (§3.1, §7).
- `etl_sigrid/domain/glosario.py` (domain): `Termino`, `Ubicacion`, `Discrepancia` (dataclasses
  congeladas), `CONTRASTES`, `DEFINICIONES` y `validar_glosario(terminos, fichas, esquemas_mcp,
  reglas_publicables, features) -> list[ErrorValidacion]` (R3-R9). No importa `diccionario.py` en
  ejecución (las fichas llegan como mapa `nombre -> Ficha`; tipo bajo `TYPE_CHECKING`).
- `tests/glosario_fuente.py` (helper de test): parsea `09` por `## N. Título` y los rótulos
  `**Qué es.**`, `**Sinónimos.**`, `**Cuándo y cómo.**`, `**Trampas.**` (R21).
- Tests: `tests/test_f054_carga.py` (R1-R2), `test_f054_validacion.py` (R3-R9),
  `test_f054_publicacion.py` (R10-R13), `test_f054_contexto.py` (R15-R18),
  `test_f054_contenido.py` (R20-R24, R26).

**Modificar**
- `etl_sigrid/domain/diccionario.py`: `Diccionario.glosario: tuple[Termino, ...] = ()` (al final,
  con defecto); `validar` llama a `validar_glosario`.
- `etl_sigrid/infrastructure/diccionario/cargador_yaml.py`: `FICHERO_GLOSARIO = "glosario.yaml"`,
  dentro del hash y fuera de `documentos` antes de cargar fichas (R1); claves admitidas y
  `_cargar_glosario` (R2).
- `etl_sigrid/infrastructure/postgres/diccionario_sql.py`: `SQL_BORRAR_GLOSARIO`,
  `SQL_INSERT_GLOSARIO`, `SQL_LEER_GLOSARIO`, `filas_glosario(dicc)` y `sustituir_parametros(sql)`.
- `etl_sigrid/infrastructure/postgres/postgres_client.py`: `publicar_diccionario` borra e inserta
  el glosario en su transacción (R11); `fetch_glosario_publicado()` y `explain_solo_lectura(sql)`.
- `etl_sigrid/infrastructure/postgres/sql/ddl/01_diccionario.sql`: la tabla y sus `COMMENT` (§3.2).
- `main.py` (`check-diccionario`): las dos comprobaciones de R13, detrás de las de hoy.
- `config/diccionario/00_global.yaml`: `convenciones.glosario` (§6), `version` +1, P14 y el texto
  de `R-VENTA-COEFICIENTES` que llama a `importe_oficial` «lo facturado» (D4).
- `config/diccionario/_meta.yaml`: ficha de `glosario` (R17).
- `config/diccionario/compras.yaml`, `mart.yaml`, `stg.yaml`, `cierre.yaml`: los textos de D4.
- `tests/test_f147_presupuesto_contexto.py` (R16), `tests/test_f149_mcp_sin_reglas_no_publicadas.py`
  (barrido de `filas_glosario`, R9).
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) y `../azure-apps/datamart_seg_anual.md` (R26).

**No se tocan**: `apply_grants_step.py` y `grants.py`; `_meta.v_diccionario` y
`_meta.diccionario_publicacion` (misma transacción, mismo `hash_fuente`); `Dockerfile` (D9 (a): el
texto viaja en `config/`); cualquier SQL de negocio (`mart/`, `compras/`, `tesoreria/`…), incluido
el filtro de PREV/IMPUT (D5) y la versión vigente (F-165); la ficha de `tipo_master` (la cambia
F-165); `mcp-bbdd`; `docs/referencia/07`, `08` y `09` (ya entregados en este trabajo de spec).

## 5. Validación, publicación y comprobación

`validar_glosario` corre dentro de `validar`: la puerta de `init.sh` (pytest sobre el diccionario
real) y `publicar_diccionario` (FAILED antes de abrir conexión) la aplican sin cambiar. La cadena
«apunta a lo que existe» (acceptance 2): (1) offline, término -> ficha, columna y `valores` (R6);
(2) offline, ya existente, ficha -> SQL (`test_f006_cobertura`); (3) contra la base,
`check-diccionario`: filas publicadas = YAML y `EXPLAIN` de cada consulta (R13), manual como hoy.
«Que no envejezca»: R5 (una discrepancia `F-NNN` caduca con su feature) y R21 (un `09` nuevo
rompe los términos cuyo texto cambió).

`publicar_diccionario`: tras los `DELETE` de hoy, `DELETE FROM _meta.glosario`, y tras los
`INSERT`, `executemany(SQL_INSERT_GLOSARIO, filas_glosario(dicc))`, en el mismo `with`: el MCP ve el
glosario de ayer entero o el de hoy entero. El DDL idempotente ya corre en cada publicación, y
`apply-grants` va detrás en `run-all`. `check-diccionario`: (a) `SELECT … ORDER BY orden,
termino_id` frente a `filas_glosario`, campo a campo; (b) por consulta, `BEGIN READ ONLY; EXPLAIN
<sql con NULL>; ROLLBACK`, `statement_timeout` 30 s. Nada escribe.

## 6. Contexto del MCP (F-147)

Línea propuesta (redacción final del implementer, ≤ 220 caracteres): `glosario: Jerga de Ruesma
(incurrido, ABC, valorada, previsión...): búscala en _meta.glosario (columna nombres) antes de
consultar. Si su contraste no es coincide, léelo y avísalo.` Más la ficha recomendada con una
pregunta corta («Qué significa en Ruesma el término X»). El contexto crece ~250 caracteres más lo
que muevan los textos de D4; medido hoy, `contexto_bbdd()` sirve ~79.900 caracteres (v85) y
`PRESUPUESTO_MAX` es 39.653.

## 7. Contraste de los 41 conceptos (lo que publica HOY el datamart)

T = tal cual (`coincide`), N = con nota, D = `difiere`, X = contradice y vuelve a Negocio (`difiere`
con `resuelve: NEGOCIO`), S = `sin_dato`. Cifras: `progress/spec_F-054.md`.

| # | Id | | Dónde (objeto principal) | Qué difiere o qué nota | Resuelve |
|---|---|---|---|---|---|
| 1 | `abc` | D | `mart.master_versiones_tipadas` (`tipo_master='ABC'`) | Antes del ABC rige hoy la Planif Inicial, no el master 0 / v1 | F-165 |
| 2 | `planificacion_inicial` | D | ídem (`'Planif Inicial'`) | Hoy ES vigente (55 obras, 349 obra-meses, F-165 §2); la ficha de `tipo_master` lo dice | F-165 |
| 3 | `master_version_vigente` | X | `mart.fact_seguimiento_mensual` (`version_master`, `tipo_master`) | «Con fecha anterior a ese mes» frente a D2 (b) de F-165, decidida por el humano: rige desde el mes de su nombre. Y lo de F-165 | NEGOCIO, F-165 |
| 4 | `cierre_mensual` | D | `cierre.v_pbi_cierre_resumen` | Conceptos y signo coinciden; PREV e IMPUT cuentan como pendiente de facturar (ver 26) | F-177 (D5) |
| 5 | `fase_0` | T | `stg.presupuesto` (`fase_num = 0`), `stg.plan_mensual_fase0` | — | — |
| 6 | `objetivo` | N | `compras.comparativo_objetivo` (`base_regla`) | ObjetivoRev no se separa por nombre; la base ABC/ESTUDIOS sí | — |
| 7 | `oficina_tecnica` | D | `descompuestos.v_pbi_estudio`, familia `OFICINA_TECNICA` | Referencia v1 de CI y CP: no la sigue hasta F-165 | F-165 |
| 8 | `comparativo` | D | `compras.comparativos` | `n_ofertas_reales` cuenta ofertas, no ofertantes (D4); COMINST solo por prefijo de código (619 de 20.955); los directos no se distinguen | esta feature (D4) |
| 9 | `liquidatoria` | T | `compras.documento_liquidatoria` (F-138) | — | — |
| 10 | `costes_proporcionales` | D | `categoria = 'CP'`, concepto `GENERALES` | Referencia v1: F-165. % de postventa distinto del término 15 (pulir, §8) | F-165 |
| 11 | `costes_indirectos` | D | `categoria = 'CI'`, concepto `INDIRECTOS` | Referencia v1: F-165; los amortizables no están (término 18) | F-165 |
| 12 | `retencion_garantia` | X | `retenciones.fin_obra`, `compras.facturas` | Vencimiento desde la RPO; el datamart, desde el inicio de garantía o la última cuatrimestral + 1 mes (decisión del humano, F-095/F-110). Lo demás coincide | NEGOCIO |
| 13 | `incurrido` | D | `mart.fact_seguimiento_mensual`, `total_incurrido(_mes)` | Textos de D4: en CP `importe_mes` no es incurrido (oct-2026: 1,556 M€ frente a 0,031); el mes abierto da `total_incurrido_mes` negativo | esta feature (D4) |
| 14 | `almacen` | S | — | El seguimiento solo tiene partidas | — |
| 15 | `postventa` | N | `postventa.v_coste_obra`, `categoria='CP'` | El coste por obra de origen es solo de facturas y sin personal; la provisión es CP | — |
| 16 | `certificacion` | N | `ventas.contraste_*` (F-160) | Lo comparable es el ámbito 5 por el coeficiente del contrato, no el ámbito «Certificación PEC» | — |
| 17 | `pem_pec` | D | `stg.presupuesto.importe_oficial`, `R-VENTA-COEFICIENTES` | El dato coincide (F-175); los textos llaman a `importe_oficial` «lo que se factura» y para Negocio duplica el coeficiente | esta feature (D4) |
| 18 | `amortizables_periodificables` | S | — (periodificables = `categoria='CP'`) | Los amortizables viven en la hoja de cierre | — |
| 19 | `dpc` | N | `compras.necesidades`, `descompuestos.v_pbi_planif_jo` | Precio de línea planificado o adjudicado según tenga contrato | — |
| 20 | `produccion` | T | `escenario='Venta Real'`, `importe_origen` | (Negocio lo titula «controvertido»: pregunta en §8) | — |
| 21 | `coste_pendiente` | N | `stg.presupuesto` fase 0 − `total_incurrido` | Sin objeto propio; NO es `tesoreria.devengo_pendiente_*` (última versión master, no fase 0) | — |
| 22 | `coste_previsto` | D | `stg.presupuesto` (`fase_num = 0`) | La referencia de la desviación (master 0 / v1, luego ABC o cuatrimestral) es F-165 | F-165 |
| 23 | `recurso` | T | `personal.recursos`, `personal.recursos_tipos_hora` | — | — |
| 24 | `parte` | T | `personal.partes`, `personal.partes_lineas` | — | — |
| 25 | `contradictorios` | N | `ventas.contraste_*` (motivo `CONTRADICTORIOS`) | Solo clasifica diferencias; no hay registro de PC/OC en trámite | — |
| 26 | `prevision` | D | `compras.albaranes` (`referencia_proveedor`) | PREV = 239,24 M€ de los 291,35 de `v_pbi_albaranes_sin_facturar`; también en `tesoreria.albaranes_pendientes_neto` y la caja | F-177 (D5) |
| 27 | `descompuesto_planificado` | T | `descompuestos.lineas` (ORIGEN) | — | — |
| 28 | `centro_coste` | T | `maestro.centros_coste`, obra de la LÍNEA en `compras` | — | — |
| 29 | `unidad_compra` | S | — | — | — |
| 30 | `partida_capitulo` | T | `stg.partidas` (`categoria`, `ruta_capitulos`) | — | — |
| 31 | `colchon` | S | — | — | — |
| 32 | `texto_largo_partida` | T | `stg.partida_texto` (F-168) | — | — |
| 33 | `descripcion_larga_producto` | T | `compras.v_linea_texto` (F-168) | — | — |
| 34 | `reimputacion` | D | `compras.albaranes` (`referencia_proveedor`) | IMPU = 30,77 M€ de líneas positivas en `v_pbi_albaranes_sin_facturar`; 329 de 3.299 no suman 0 | F-177 (D5) |
| 35 | `cuatrimestral_valorada` | D | `tipo_master='Cuatrimestral'` | El tipo coincide; su vigencia, la de F-165 | F-165 |
| 36 | `alarma_ventana_texto` | T | `compras.documento_alarmas`, `compras.documento_texto` | — | — |
| 37 | `estados_documento` | T | `maestro.estados_documento`, `estado_codigo` | — | — |
| 38 | `naturaleza` | N | `descompuestos.lineas` (`naturaleza_codigo`), cuenta de línea (F-172) | La naturaleza no viaja en las líneas de `compras`; su cuenta analítica sí | — |
| 39 | `hoja_cierre` | N | — (`cierre.*` sale de Sigrid) | El esquema `cierre` NO es la hoja de cierre: no tiene almacén ni amortizables | — |
| 40 | `contrato_interno` | N | `compras.documento_alarmas` (`familia='CONTRATO'`) | Solo por el texto de la alarma: 1.293 contratos | — |
| 41 | `forma_pago_vencimiento` | N | `compras.formas_pago`, `compras.v_control_forma_pago` | El datamart no recalcula vencimientos: publica los de Sigrid | — |
| — | `analitica_contabilidad` | T | `mart`, `cierre` / `contabilidad` | Del humano (2026-09-03), `pendiente_negocio` (D8) | — |

Resumen: 12 T (+1 del humano), 10 N, 13 D (7 F-165, 3 de F-177 (D5), 3 textos de D4), 2 X y
4 S. Los `donde` exactos (columnas y valores) los fija el implementer contra las fichas (R6 falla
si no existen); la columna «Dónde» de arriba es el punto de partida.

## 8. Lo que vuelve a Control de Costes (lista para el humano; no se envía desde aquí)

**Contradicen una decisión ya tomada** (X): el 3 («con fecha anterior a ese mes» y el 22 «anterior
al mes que se analiza», frente a D2 (b) de F-165) y el 12 (vencimiento desde la RPO frente a
F-095/F-110). **A pulir** (incongruencias dentro del PDF): el 2 («hasta el ABC siempre se compara
contra el master de Oficina técnica») frente al 3, 7, 10, 11 y 22 (v1 para CI y CP); y el 10
(«1 % de postventa, 2 % en viviendas») frente al 15 (además 0,5 % en Ahorramas). **Preguntas**:
cómo se reconoce en Sigrid el ObjetivoRev (6) y el comparativo directo (8); si la referencia PREV
con prefijo («XXPREV»: 3.832 albaranes con PREV que no empieza por ella, −19,22 M€ netos) es una
previsión o su anulación (26); qué queda «controvertido» de la producción (20); si el incurrido es
el «Imp. Incurrido» sin los proporcionales calculados (13). Borrador en `progress/spec_F-054.md`.

## 9. Riesgos y alternativas descartadas

- **Fichas de tipo «concepto» o bloque de `diccionario_contexto`**: descartadas el 2026-10-20.
- **Reescribir las definiciones para que casen con el dato**: no; son de Negocio (§3.1).
- **Validar la prosa**: imposible. Se valida lo validable (objetos, columnas, valores, consultas,
  literalidad frente a `09`) y cada discrepancia se ata a su feature (R5).
- **El glosario y F-165 tocan lo mismo** (`version` de `00_global.yaml`). El segundo rebasa; si
  F-165 entra antes, los términos 1, 2, 7, 10, 11, 22 y 35 pasan a `coincide` (R5 lo obliga).
- **Juan cambia el PDF** («puede ser que haya que pulir alguna cosa»): R21 lo detecta en el
  primer `init.sh` tras reconvertir `09`; el procedimiento es D7.
- **El publicado va por detrás del árbol** (v85 frente a v91 hoy): el glosario sale con la imagen
  del job, nunca desde el puesto (memoria «Publicar el diccionario solo con su imagen»).

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Rigor | (a) `estandar`; (b) `critico` (disparadores 4 y 5, aditivos); (c) `documental` (no cabe: hay código) | (a) || (a) (humano, 2026-12-23) |
| D2 Términos que contradicen el dato o una decisión (13 D + 2 X) | (a) publicarlos con su discrepancia al lado y la IA avisa; los X, además, a Juan; (b) aplazarlos hasta que se resuelvan; (c) devolverlos a Negocio antes de publicar nada | (a) || (a) (humano, 2026-12-23) |
| D3 Entrega | (a) los 41 (+1) en una sola entrega; (b) lote 1 con los 26 T/N/S y lote 2 con los D/X tras F-165 y la respuesta de Juan | (a): el mecanismo de discrepancias existe para esto y Juan entregó el glosario cerrado || (a) (humano, 2026-12-23) |
| D4 Textos del diccionario que contradicen el glosario | (a) corregirlos aquí: «coste incurrido documental» de `compras` y P14, `total_incurrido(_mes)` (CP y mes abierto), `n_ofertas_reales`, «lo que se factura» de `importe_oficial` en `R-VENTA-COEFICIENTES` y `cierre`; (b) solo publicar la discrepancia | (a) || (a) (humano, 2026-12-23) |
| D5 PREV e IMPUT como pendiente de facturar (términos 4, 26 y 34: 270 M€ de 291) | (a) alta de feature nueva (compras + `tesoreria.albaranes_pendientes_neto` + caja de F-150) tras confirmar con Juan la marca; (b) solo el glosario | (a), prioridad alta: toca la caja || (a), ya es F-177 (alta del 2026-12-16) (humano, 2026-12-23) |
| D6 Discrepancia atada a su feature (R5) | (a) el test falla cuando la feature pasa a `done`; (b) sin atadura | (a) || (a) (humano, 2026-12-23) |
| D7 Dueño y mantenimiento | (a) Control de Costes (Juan Romero) es el dueño; el original es el PDF de su carpeta «Manual Sigrid»; cada versión nueva llega por correo, se convierte con `markitdown` sobre `09` (git guarda la anterior), R21 marca los términos que cambian, se contrastan y se publican (`sdd=false`) y Juan revisa la fila publicada; (b) Negocio edita el YAML | (a) || (a) (humano, 2026-12-23) |
| D8 «Analítica frente a contabilidad» (del humano, 2026-09-03, no está en el PDF) | (a) publicarlo como término sin número, `pendiente_negocio`, y pedir a Juan que lo valide; (b) dejarlo fuera | (a) || (a) (humano, 2026-12-23) |
| D9 Dónde vive el texto | (a) copia literal en el YAML, atada a `09` por R21; (b) leerlo de `09` al publicar (una copia, pero `docs/` entra en la imagen: cambia el `Dockerfile`) | (a) || (a) (humano, 2026-12-23) |
| D10 Crecimiento del contexto (acceptance 3) | (a) la línea + el enrutado de la ficha (~250) más lo que muevan los textos de D4; (b) ficha `consumo_recomendado: false`, solo la línea | (a) || (a) (humano, 2026-12-23) |
