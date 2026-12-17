<!-- specs/F-099-expedientes-obra/design.md -->
# F-099 · Diseño · Los contratos de obra con el cliente y los pedidos de venta

**Rigor: `estandar`** (D2, decidido por el humano el 2026-12-17: «no hay problemas de
confidencialidad en esto»). Todo lo de esta feature va a `ventas`; nada nuevo a
`ventas_restringida` ni a `PREFIJOS_PROHIBIDOS_EN_VENTAS`. Los objetos de `ventas_restringida` de
F-040 no cambian. Mutación informativa; fase RED y cobertura, las del nivel.

**PENDIENTE (2026-12-17 18:22 UTC): T1b da `dvp` y `dvppro` VACÍAS en Sigrid.** El pedido de venta
no se usa en Ruesma: D1 (el corte) y D6 (adjuntos) se vuelven a proponer y las filas «B» de este
diseño quedan como estaban, sin implementar, hasta que el humano decida.

Cifras y porqués: `progress/spec_F-099.md`. Lo que solo está en Sigrid (`dvp` no se ingiere) o en
`raw` (el MCP no lo sirve) es MANUAL, T1a-T1o de `tasks.md`, y DECIDE partes de este diseño:
cada tarea dice qué.

## 1. La respuesta: dos objetos y una jerarquía

```
obra (con 42) ─1:N─► CONTRATO DE OBRA (raw.obrctr: 970 en 450 obras, NO es un con)
                       ├─1:N─► expedientes (obrctrexp, 75 en Sigrid el 2026-09-25)
                       ├─1:N─► situaciones, anualidades, prórrogas, gestiones (obrctr*)
                       ◄────── partida / capítulo (obrparpar.ctride, expide)
                       ◄────── certificación (cer.ctride 99,5 %) y factura de venta (dvf.ctride)
                       ◄────── PEDIDO DE VENTA (dvp.ctride, expide): un documento de con
                                 ├─ líneas dvppro (paride), recargos dvprec
                                 ├─ con.est, con.tex, rac (procesos), rcg (adjuntos)
                                 └─► cerpro / dvfpro (docoritip = tipo del pedido)
```

- **«El contrato» es `obrctr`**: es a lo que apuntan la partida, la certificación, la factura y el
  propio pedido, y donde viven los coeficientes (`coestr`) y la ficha que pidió Juan el 19/11.
  No es un `con`: no tiene estado de documento, ni memo, ni procesos, ni adjuntos propios; su
  situación es `obrctr.sitide` y su historia `obrctrsit`.
- **El pedido de venta es el DOCUMENTO** con el que, según la captura del 17/12, se da de alta el
  contrato. Es un `con`, así que a él se le aplica «el modelo de compras» (cabecera, líneas,
  texto, procesos, estado, adjuntos, trazabilidad). Hipótesis a medir (T1d): N pedidos por
  contrato, misma obra.
- **Corrección**: el tipo del pedido NO es 11 (`S-MOD-TIPOS-CONCEPTO`: 11 = factura de venta, y
  `ventas/02_facturas.sql` filtra `conest` tipo 11). Lo dan T1a (a qué `con.tip` apuntan
  `cerpro`/`dvfpro`) y T1b; vive en `TIPO_PEDIDO_VENTA`.
- **Los coeficientes son del contrato, no del expediente** (`obrctrexp` no tiene columnas de
  coeficiente: medido en F-109). El «con qué coeficiente se certifica cada unidad» es
  `ventas.partida_contrato.coeficiente_certificacion` (y el desglose, la fila del contrato en
  `tesoreria.condiciones_contrato_cliente`).

## 2. El corte en fases (D1)

| Fase | Qué | Depende de | Criterios `acceptance` |
|---|---|---|---|
| 0 | Mediciones T1a-T1o (MANUAL, solo lectura) | permiso del humano | 1 |
| A | Contrato de obra: ficha, historia, pestañas, partida → contrato, venta por contrato | T1j-T1n | 2-6 |
| B | Pedido de venta con el modelo de compras | T1a-T1i | 7 |

A no depende de que el pedido se use: todo sale de `obrctr*` y `obrparpar`. B depende entero de
T1a-T1i (si el pedido solo existe en obras recientes o no apunta al contrato, B se reduce). D1
(a): **F-099 = Fase 0 + A**, y B pasa a una feature nueva (F-178) que arranca detrás con las
filas «B» de §3-§7, R16-R25 y las cifras de T1. Con D1 (b), B se hace aquí tras una PARADA posterior a T1.

## 3. Ingesta nueva (`config/tables_sigrid.yaml`)

| Tabla | Fase | Cómo | Para |
|---|---|---|---|
| `obrctrsit`, `obrctrexp`, `obrctrexpsit`, `obrctranu`, `obrctrpro`, `obrctrges` | A | enteras, `tex` recortado a 16.000 | R6-R9 |
| `auxobrcon`, `auxobrcts`, `auxobrexp`, `auxobrctp` | A | catálogos enteros | R1, R7, R8 |
| `obrctr` | A | `tex` entra (comentario, recortado 16.000, D8); `obs` sale de `exclude_columns`: no existe (T1n) | R1 |
| `dvp` | B | `include_columns`: negocio + `entcif`, `entres`, `dir*`, `eleenvio`, `texent` (en `ventas`, D2) | R16, R17, R25 |
| `dvppro` | B | `include_columns` (las de `dvfpro` + `tex`, `canser`, `canfac`, `fec`, `dncproide`) | R19, R20 |
| `dvprec` | B | entera sin `tex` | R19 |
| `dvppropar` | B | solo si T1e da líneas repartidas en varias partidas | R16 |
| `rcg`, `gra` | B | el `where` crece con `TIPO_PEDIDO_VENTA` y la obra (D6) | R23 |

Ninguna lleva `tiemod` comprobado: `incremental_column: null` salvo que T1n lo mida. `dvpproana`
(analítica), `dvpprodes` (destinos: la trazabilidad sale de `cerpro`/`dvfpro`, ya ingeridas),
`dvpprores` y `obrctrrevpre` quedan fuera (§9).

## 4. Ficheros a crear

| Ruta | Fase | Qué |
|---|---|---|
| `etl_sigrid/domain/contratos_venta.py` | A+B | `TIPO_PEDIDO_VENTA`, `FAMILIA_PEDIDO = "PEDIDO_VENTA"`, `CENTINELAS_EXPEDIENTE = (-3, -4)`, `CLASES_CONTRATO` (de T1k), `PROFUNDIDAD_MAXIMA = 50`, `FAMILIAS_ADJUNTOS_VENTAS`; `expediente_publicado(expide) -> (id, centinela)`, `contrato_capitulo(partida_id, padres, propios) -> id | None` (oráculo de R10/R12) |
| `sql/ventas/06e_contratos.sql` | A | `ventas.contratos`, `contrato_situaciones`, `contrato_expedientes`, `expediente_situaciones`, `contrato_anualidades`, `contrato_prorrogas`, `contrato_gestiones` (R1-R9) |
| `sql/ventas/06g_partida_contrato.sql` | A | `ventas.partida_contrato` y la vista `ventas.v_venta_contrato` (R10-R13) |
| `sql/ventas/06h_pedidos.sql` | B | `ventas.pedidos`, `pedido_lineas`, `pedido_recargos`, `pedido_documentos` (R17-R19, R24) |
| `sql/ventas/06j_pedido_texto.sql` | B | `ventas.documento_texto`, `documento_comentarios`, `pedido_linea_texto` (R20) |
| `sql/ventas/06k_pedido_procesos.sql` | B | `ventas.documento_procesos` y la vista `ventas.v_estado_pedidos` (R21, R22) |
| `sql/ventas/06l_documento_adjuntos.sql` | B | `ventas.documento_adjuntos` y su guarda de huérfanos (R23, patrón F-090 R15) |
| `tests/test_f099_dominio.py` | A+B | oráculo caso a caso de las dos funciones y de las constantes |
| `tests/test_f099_sql.py` | A | texto de `06e`-`06g`, literales contra el dominio, columnas prohibidas (R2), sub-pasos |
| `tests/test_f099_ingesta.py` | A+B | entradas de `tables_sigrid.yaml` (R16) y filtro de `rcg`/`gra` (R23) |
| `tests/test_f099_sandbox.py` | A+B | con `F099_SANDBOX_DSN` (sin él, `skip`): R10-R13 y R24 ejecutados contra el oráculo |
| `tests/test_f099_diccionario.py` | A+B | fichas y documentos (R27, R28) |
| `tests/test_f099_pedidos_sql.py` | B | texto de `06h`-`06l` y su reutilización del dominio de F-080, F-085, F-132 y F-090 |

## 5. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `config/tables_sigrid.yaml` | §3, cada entrada con su cifra medida en T1 |
| `etl_sigrid/application/steps/build_ventas_step.py` | `SUB_PASOS`: `06e`-`06g` (A) y `06h`-`06l` (B) detrás de `06d` y delante de `guardas`, con su tabla contada |
| `sql/ventas/00_guarda_entrada.sql` | Las tablas nuevas de `raw` en la lista de R31 de F-169 (R15) |
| `sql/ventas/07_guardas.sql` | Recuentos de los objetos nuevos (R18, R26); los prefijos prohibidos no cambian (D2) |
| `sql/ventas/02_facturas.sql`, `03_certificaciones.sql` | Solo con D9 (a) y T1j: `contrato_nombre` de `raw.obrctr.res` (R14) |
| `sql/tesoreria/00_setup.sql`, `06_condiciones_contrato_cliente.sql` | `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` de las dos columnas y su `INSERT` (R3) |
| `etl_sigrid/domain/documento_adjuntos.py` | B: `TIPOS_INGESTA_GRAFICOS` une `FAMILIAS_ADJUNTOS_VENTAS`; `FAMILIAS_ADJUNTOS` (compras) NO cambia |
| `tests/test_f040_sandbox.py` y los tests que fijan `SUB_PASOS` de ventas (`test_f040_pipeline.py`, `test_f160_pipeline.py`, `test_f169_sql.py`, …) | `RAW_DDL` con las tablas nuevas (tipos de la ingesta: ids `integer`, importes `double precision`) y la lista de sub-pasos; no cambia qué prueban |
| `config/diccionario/ventas.yaml`, `raw.yaml`, `tesoreria.yaml`, `stg.yaml`, `00_global.yaml` | R27 |
| `docs/ARCHITECTURE.md`, `CLAUDE.md`, `../azure-apps/datamart_seg_anual.md` | R28; `azure-apps` en commit aparte con `git pull --rebase` antes |

## 6. Ficheros que NO se tocan

- `sql/stg/*` (D3 a): `stg.partidas` no gana columnas; `ventas.partida_contrato` se une por
  `partida_id`. `sql/mart/*`, `sql/cierre/*`, `sql/tesoreria/07_devengo_pendiente.sql` (sigue
  leyendo `obrparpar.ctride`) y `sql/ventas/06c_contraste.sql` (F-160): no leen nada nuevo.
- `sql/compras/07`, `12`, `13`, `14`, `16` y sus dominios (`texto_comentarios.py`,
  `documento_procesos.py`, `estado_documentos.py`, `texto_largo.py`): se REUTILIZAN sus reglas y
  literales, no se copian ni crecen sus familias (D5). Sus tests de literales son el modelo.
- `grants.py`, `config/settings.py`, `infra/sql/02_roles.sql`: `ventas` y `ventas_restringida`
  ya tienen su régimen (estándar + total; solo total). Ningún esquema nuevo.

## 7. SQL, fichero a fichero (todos `DROP ... CASCADE` + `CREATE TABLE AS`, como `ventas/01`-`04`)

- **`06e`**. `ventas.contratos` FROM `raw.obrctr o` LEFT JOIN `raw.con` (obra), `ventas.clientes`
  (R4), `raw.auxobrcon` (tipo), `raw.auxobrcts` (situación). Grupos de columnas en el orden de
  R1; nombres en español sin prefijo de Sigrid (`importe_adjudicado`, `fecha_real_firma`,
  `condicion_premio`…), la lista exacta va a la ficha. `num_partidas` y `num_capitulos` (de
  `raw.obrparpar` con ese `ctride`) y `num_expedientes`. PK `contrato_id`. Las cinco hijas, una
  fila por fila de su `raw`, con `contrato_id` (o `expediente_id`) y su catálogo; PK su `ide`.
  En `ventas.contratos` también `persona_contacto` (`entper`), `departamento` y
  `referencia_cliente` (R9); `contrato_gestiones` es `raw.obrctrges` entera, con el
  `empleado_id` y su nombre de `raw.con` (D4).
- **`06g`**. `ventas.partida_contrato` FROM `stg.partidas` JOIN `raw.obrparpar` (por `ide`):
  propio, expediente (R11), `contrato_capitulo_id` con un `WITH RECURSIVE` que sube por
  `capitulo_padre_id` con `ARRAY` de visitados y tope `PROFUNDIDAD_MAXIMA` (R12), y
  `coeficiente_certificacion` = `ventas.fn_coeficiente_certificacion(obrctr.coestr)` del propio.
  `v_venta_contrato`: `stg.presupuesto` JOIN `ventas.partida_contrato` GROUP BY (obra, contrato,
  ámbito, fase), con `codigo_obra`, `importe`, `importe_oficial`, `importe_con_coeficiente_contrato` y
  `diferencia_oficial`; el coeficiente se aplica y se redondea por partida (criterio F-160).
- **`06h`**. Como `ventas/02_facturas.sql` (agregar líneas y recargos ANTES de unir). Estado con
  `raw.conest ON tip = <TIPO_PEDIDO_VENTA> AND est = con.est`. `pedido_documentos`: dos ramas
  `UNION ALL` (cerpro, dvfpro), cada una con el `JOIN raw.dvppro` que exige que `linoriide` sea
  línea del `docoriide` (la misma comprobación que `02_facturas.sql` l. 132).
- **`06j`, `06k`, `06l`**. Copia de la FORMA de `compras/07`, `12`+`13` y `14` cambiando la familia
  por `TIPO_PEDIDO_VENTA` (y la obra en `06l`, D6); los literales que esos tests vigilan salen del
  mismo dominio, y `test_f099_pedidos_sql.py` lo comprueba igual que `test_f080/f085/f132/f090`.

## 8. Datos personales (R9, R25, R26; D2)

Decisión del humano (2026-12-17): ningún dato de esta feature es confidencial. La persona de
contacto, el departamento, la referencia del cliente, las gestiones (con su empleado y sus
observaciones) y, si se traen, los datos de contacto del pedido van a `ventas`. Siguen igual: las
columnas bancarias de `dvp` no se ingieren, y `codigo_cliente` sale de `ventas.clientes` con su
máscara de persona física (F-040 R24). La guarda de prefijos de `ventas` no cambia.

## 9. Fuera, y por qué

- **Coeficientes por expediente** y **coeficientes de cada momento**: Sigrid no los guarda
  (`obrctrexp` sin columnas de coeficiente; `obrctrsit` solo importes). Se declara en las fichas.
- `obrctrrevpre` (histórico de la revisión de precios), `dvpproana`, `dvpprodes`, `dvpprores`:
  nadie los pidió; se añaden después sin rehacer nada.
- `obrctr.impadjsie`/`impivasie`/`imptotsie` se publican tal cual; qué es «SIE» lo pregunta
  `progress/spec_F-099.md` §5 a Juan (no bloquea).
- La certificación como objeto con su modelo (F-076). Los demás documentos de la obra (acta de
  replanteo, licencias de obra y de grúa, estudio geotécnico, certificaciones y precios nuevos):
  **F-179**, con el mismo índice `ventas.documento_adjuntos`.
- `abrir_adjunto` sobre `ventas.documento_adjuntos`: ya está hecho fuera, F-040 de `mcp-bbdd` (D7).

## 10. Coste en la nocturna

Fase A: diez tablas pequeñas (`obrctr` 970 filas; `obrctrexp` 75) y SQL sobre `raw` y `stg`:
segundos (T1k da las cifras). Fase B: `dvp`/`dvppro` desconocidos (T1b, T1e); `rcg`/`gra` de la
obra puede ser grande en filas (solo metadatos, sin binario): T1i lo mide y D6 lo acota. Si T1i
pasa de 100.000 enlaces, PARAR y volver a proponer D6. Referencia: nocturna del 2026-12-16,
5 h 17 min; `build_ventas` < 2 min.

## 11. Riesgos y alternativas descartadas

- **Columnas en `stg.partidas`** (D3 b): lo literal de Juan, pero toca `01_ddl`/`04_partidas` y
  sus tests, y `stg` no sabe de contratos; descartada en la recomendación.
- **Las familias del pedido en `compras`** (D5 b): sin cambio en `mcp-bbdd`, pero el perfil
  restringido (lee `compras`, no `ventas`) vería pedidos de venta y procesos de cliente.
- **Repetir en `ventas.contratos` los coeficientes, el IVA y la retención** (R2): serían dos copias
  de lo que ya publica F-150; la ficha remite a `tesoreria.condiciones_contrato_cliente`.
- **Recalcular el criterio de persona física**: `ventas.clientes` ya lo trae (R4); no hay copia.
- **`contrato_nombre` de `raw.con`** (`02`, `03`): `obrctr` no es un `con` y su `ide` puede casar
  con otro concepto. Si T1j lo confirma, R14 lo corrige; cambia el VALOR de una columna publicada,
  no su nombre ni su tipo (D9).

## 12. Frontera

**¿Cruza la frontera del proyecto? Sí.** (1) Contrato publicado: objetos nuevos en `ventas` y dos
columnas en `tesoreria.condiciones_contrato_cliente`, que leen `mcp-bbdd` y Power BI; `ventas` ya
está en su lista blanca: no cambia su
`config.yaml`, pero hay que reiniciarlo para el diccionario nuevo. (2) Más lecturas a Sigrid por
`sigrid-api` (solo lectura, tablas pequeñas). (3) Dependencia hacia fuera: `abrir_adjunto` sobre
`ventas.documento_adjuntos` es la F-040 de `mcp-bbdd`, ya integrada en su `dev` (D7); aquí no se
implementa, y el índice tiene que respetar sus columnas. Documento del ecosistema: `azure-apps/datamart_seg_anual.md`, commit aparte. El
mapa de `con.tip` (`azure-apps/sigrid_conocimiento/modelo.yaml`, `S-MOD-TIPOS-CONCEPTO`) debería
ganar el tipo del pedido medido: no es documento de este proyecto, se le propone al humano.

## 13. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 El corte | (a) F-099 = mediciones + Fase A; la Fase B a una feature nueva (F-178) con las filas «B» de §3-§7, R16-R25 y las cifras de T1; (b) A y B en F-099, con PARADA tras T1 y una sola review | (a) | PENDIENTE: `dvp` vacía (T1b), se vuelve a proponer |
| D2 Rigor | (a) `critico`, disparador 3 (partición de datos personales, como F-040); (b) `estandar` (lo que dice el backlog) | (a) | (b) `estandar`, todo en `ventas` (humano, 2026-12-17) |
| D3 El contrato de cada partida y capítulo | (a) objeto nuevo `ventas.partida_contrato`, una fila por `stg.partidas`; (b) dos columnas al final de `stg.partidas` | (a) | (a) (humano, 2026-12-17) |
| D4 Las gestiones del contrato | (a) enteras a `ventas_restringida`; (b) fecha, tipo y estado en `ventas` y el resto en la restringida; (c) fuera | (a) | todas en `ventas` (humano, 2026-12-17; D2) |
| D5 Procesos, estado, texto y adjuntos del pedido | (a) objetos propios en `ventas` con el formato de compras y su dominio; (b) ampliar las familias de los objetos de `compras` | (a) | (a) (humano, 2026-12-17) |
| D6 Adjuntos de la obra (el contrato firmado) | (a) solo la carpeta «DOCUMENTOS GENERALES» de la obra, si T1i la localiza en un campo; (b) todos los de la obra; (c) ninguno, solo los del pedido | (a) | PENDIENTE: `dvp` vacía (T1b), se vuelve a proponer |
| D7 Abrir los adjuntos de ventas | (a) pedir a `mcp-bbdd` que busque en `ventas.documento_adjuntos` (feature allí); (b) solo el índice, sin abrirlos | (a) | (a), ya hecho: F-040 de `mcp-bbdd`, en su `dev` (humano, 2026-12-17) |
| D8 El comentario del contrato (`obrctr.tex`) | (a) ingerirlo recortado a 16.000 y publicarlo en `ventas.contratos`; (b) dejarlo fuera como hoy | (a) | (a), con el tope de `domain/texto_largo.py` (humano, 2026-12-17) |
| D9 `contrato_nombre` de facturas y certificaciones | (a) corregirlo a `raw.obrctr.res` si T1j muestra discrepancias; (b) documentarlo y no tocarlo | (a) | (a) (humano, 2026-12-17) |
