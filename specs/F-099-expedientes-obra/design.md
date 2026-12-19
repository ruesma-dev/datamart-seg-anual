<!-- specs/F-099-expedientes-obra/design.md -->
# F-099 · Diseño · Los contratos de obra con el cliente

**Rigor: `estandar`** (D2, decidido por el humano el 2026-12-17: «no hay problemas de
confidencialidad en esto»). Todo va a `ventas`; nada nuevo a `ventas_restringida` ni a
`PREFIJOS_PROHIBIDOS_EN_VENTAS`, y los objetos de `ventas_restringida` de F-040 no cambian. No
cumple ningún disparador de `critico`: no factura ni paga, no escribe en lo compartido, no toca
seguridad (por decisión del humano) ni una puerta. Fase RED, cobertura y mutación informativa.

Cifras (2026-12-17, solo lectura, Azure y Sigrid): `progress/spec_F-099.md` §6.

## 1. La respuesta: el contrato es `obrctr`, y no hay pedido de venta

```
obra (con 42) ─1:N─► CONTRATO DE OBRA (obrctr: 982 en Sigrid, 980 en raw; NO es un con)
   │                   ├─1:N─► situaciones obrctrsit (750)   expedientes obrctrexp (75)
   │                   ├─1:N─► anualidades obrctranu (3)     prórrogas obrctrpro (8)
   │                   ◄────── partida / capítulo (obrparpar.ctride: 182.613 / 26.791)
   │                   ◄────── certificación (cer.ctride) y factura de venta (dvf.ctride)
   └─ rcg (clase DG) ─► «CONTRATO…» (127 docs, ~106 obras) y «…ADENDA…» (31 docs, 19 obras)
```

- **El pedido de venta (`dvp`) tiene 0 filas en Sigrid** y `dvppro` también (2026-12-17 18:22
  UTC): Ruesma no lo usa. Ninguna línea de `cerpro` (todas con `docoritip` 0) ni de `dvfpro` (0,
  54, 11 y 10) apunta a un pedido. Es un hallazgo y una decisión (D1), no trabajo aplazado: no hay
  Fase B ni feature del pedido.
- **«El modelo de compras», sobre `obrctr` hasta donde Sigrid lo permite** (tabla de §2). Lo que
  no tiene, porque `obrctr` es una fila hija de la obra y no un `con`: estado de documento
  (`con.est`), procesos (`rac`) y memo (`con.tex`). Su estado es la SITUACIÓN (`sitide` y la
  historia `obrctrsit`) y su texto, el comentario (`obrctr.tex`) y los de adjudicación.
- **Los coeficientes son del contrato**, no del expediente (`obrctrexp` no tiene columnas de
  coeficiente, F-109): «con qué coeficiente se certifica cada unidad» es
  `ventas.partida_contrato.coeficiente_certificacion`, y el desglose, la fila del contrato en
  `tesoreria.condiciones_contrato_cliente`.

## 2. El modelo de compras frente al contrato de obra

| En compras (`con` 44) | En el contrato de obra | Objeto |
|---|---|---|
| Cabecera `compras.contratos` | Ficha `obrctr` | `ventas.contratos` (R1-R5) |
| Estado `con.est` y su antigüedad | Situación `sitide` + historia `obrctrsit` | `ventas.contratos`, `ventas.contrato_situaciones` (R7) |
| Líneas `compras.contrato_lineas` | Partidas y capítulos con `ctride`; venta por contrato | `ventas.partida_contrato`, `ventas.v_venta_contrato` (R11-R14) |
| Texto `compras.documento_texto` | Comentario y textos de adjudicación (campos de `obrctr`) | `ventas.contratos` (R1) |
| Procesos `compras.documento_procesos` | No existe (`obrctr` no está en `rac`) | — (R6) |
| Adjuntos `compras.documento_adjuntos` | Los de la OBRA, clase DG, «CONTRATO…» y adendas | `ventas.documento_adjuntos` (R16-R19) |
| — | Expedientes, anualidades, prórrogas | `ventas.contrato_expedientes`, `expediente_situaciones`, `contrato_anualidades`, `contrato_prorrogas` (R8, R9) |

## 3. Ingesta nueva (`config/tables_sigrid.yaml`)

| Tabla | Cómo | Para |
|---|---|---|
| `obrctrsit`, `obrctrexp`, `obrctrexpsit`, `obrctranu`, `obrctrpro` | enteras; `tex` recortado a 16.000 | R7-R9 |
| `auxobrcon`, `auxobrcts`, `auxobrexp`, `auxobrctp` | catálogos enteros | R1, R8, R9 |
| `obrctr` | `tex` entra (recortado a 16.000; máximo medido 682 bytes, D8); `obs` sale de `exclude_columns` (la columna no existe en la ficha de Sigrid) | R1 |
| `rcg`, `gra` | su `where` crece con la obra (42) vía `TIPOS_INGESTA_GRAFICOS`: ~5.254 enlaces de obra más (todas las clases, solo metadatos); la publicación filtra (R17-R18) | R16 |

`incremental_column: null` en las nuevas (sin `tiemod` comprobado). `obrctrges` (0 filas) y
`obrctrrevpre` no se ingieren. Traer todos los enlaces de la obra a `raw` (y filtrar al publicar)
deja la ingesta por tipo, como hoy, y sirve tal cual a F-179.

## 4. Ficheros a crear

| Ruta | Qué |
|---|---|
| `etl_sigrid/domain/contratos_venta.py` | `CENTINELAS_EXPEDIENTE = (-3, -4)`, `CLASES_CONTRATO = {}` (hasta que el humano las confirme), `PROFUNDIDAD_MAXIMA = 50`, `TIPO_OBRA = 42`, `CLASE_GRAFICO_CONTRATO = "DG"`, `MARCA_ADENDA = "ADENDA"`, `PREFIJO_CONTRATO = "CONTRATO"`, `PREFIJO_FIRMADO = "CONTRATO FIRMADO"`, `FAMILIA_OBRA = "OBRA"`; `expediente_publicado(expide) -> (id, centinela)`, `contrato_capitulo(partida_id, padres, propios) -> id \| None`, `tipo_documento_venta(res) -> "ADENDA" \| "CONTRATO" \| None`, `contrato_firmado(res) -> bool` |
| `sql/ventas/06e_contratos.sql` | `ventas.contratos`, `contrato_situaciones`, `contrato_expedientes`, `expediente_situaciones`, `contrato_anualidades`, `contrato_prorrogas` (R1-R9) |
| `sql/ventas/06f_partida_contrato.sql` | `ventas.partida_contrato` y la vista `ventas.v_venta_contrato` (R11-R14) |
| `sql/ventas/06g_documento_adjuntos.sql` | `ventas.documento_adjuntos` y su guarda de huérfanos `rcg`→`gra` (R16-R19; patrón F-090 R15) |
| `tests/test_f099_dominio.py` | oráculo caso a caso de las cuatro funciones y las constantes |
| `tests/test_f099_sql.py` | texto de `06e`-`06g`, de `02`/`03` (R15) y de `tesoreria` (R3); literales contra el dominio; columnas prohibidas (R2, R6); sub-pasos |
| `tests/test_f099_ingesta.py` | entradas de `tables_sigrid.yaml` y filtro de `rcg`/`gra` (R16) |
| `tests/test_f099_sandbox.py` | con `F099_SANDBOX_DSN` (sin él, `skip`): R11-R14 y R17-R19 ejecutados contra el oráculo |
| `tests/test_f099_diccionario.py` | fichas y documentos (R21, R22) |

## 5. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `config/tables_sigrid.yaml` | §3, cada entrada con su cifra medida |
| `etl_sigrid/domain/documento_adjuntos.py` | `TIPOS_INGESTA_GRAFICOS` une `TIPO_OBRA`; `FAMILIAS_ADJUNTOS` NO cambia (lo vigila `test_f090_ingesta_sql.py`) |
| `etl_sigrid/application/steps/build_ventas_step.py` | `SUB_PASOS`: `06e`, `06f`, `06g` detrás de `06d` y delante de `guardas`, con su tabla contada |
| `sql/ventas/00_guarda_entrada.sql` | Las tablas nuevas de `raw` en la lista de R31 de F-169 (R10) |
| `sql/ventas/07_guardas.sql` | Recuentos de los objetos nuevos frente a `raw` (R20) |
| `sql/ventas/02_facturas.sql`, `03_certificaciones.sql` | `contrato_nombre` de `raw.obrctr.res` (R15) |
| `sql/tesoreria/00_setup.sql`, `06_condiciones_contrato_cliente.sql` | `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` de las dos columnas y su `INSERT` (R3) |
| `tests/test_f040_sandbox.py` y los que fijan `SUB_PASOS` de ventas (`test_f040_pipeline.py`, `test_f160_pipeline.py`, `test_f169_sql.py`, …) y el filtro de gráficos (`test_f090_ingesta_sql.py`, los de F-156) | `RAW_DDL` con las tablas nuevas (tipos de la ingesta: ids `integer`, importes `double precision`), la lista de sub-pasos y el tipo 42 en la ingesta de gráficos; no cambia qué prueban |
| `config/diccionario/ventas.yaml`, `raw.yaml`, `tesoreria.yaml`, `stg.yaml`, `compras.yaml`, `00_global.yaml` | R21 |
| `docs/ARCHITECTURE.md`, `CLAUDE.md`, `../azure-apps/datamart_seg_anual.md` | R22; `azure-apps` con `git pull --rebase` antes y commit aparte |

## 6. Ficheros que NO se tocan

- `sql/stg/*` (D3): `stg.partidas` no gana columnas; `ventas.partida_contrato` se une por
  `partida_id`. `sql/mart/*`, `sql/cierre/*`, `sql/tesoreria/07_devengo_pendiente.sql` (sigue
  leyendo `obrparpar.ctride`) y `sql/ventas/06c_contraste.sql` (F-160).
- `sql/compras/*` y sus dominios: `compras.documento_adjuntos` sigue con sus cinco familias (su
  `IN` no cambia aunque `raw.rcg` traiga obras). `sql/postventa/06_adjuntos.sql`: filtra sus tipos.
- `grants.py`, `config/settings.py`, `infra/sql/02_roles.sql`: `ventas` ya tiene su régimen.
  Ningún esquema nuevo; `ventas_restringida` no se toca.

## 7. SQL, fichero a fichero (`DROP ... CASCADE` + `CREATE TABLE AS`, como `ventas/01`-`04`)

- **`06e`**. `ventas.contratos` FROM `raw.obrctr o` LEFT JOIN `raw.con` (obra), `ventas.clientes`
  (R4), `raw.auxobrcon` (tipo), `raw.auxobrcts` (situación). Columnas en el orden de R1, nombres en
  español sin prefijo de Sigrid (`importe_adjudicado`, `fecha_real_firma`, `condicion_premio`,
  `persona_contacto`, `comentario`…); la lista exacta va a la ficha. Los recuentos, por
  subconsultas agregadas ANTES de unir (`raw.obrparpar` por `tip`, `raw.obrctrexp`, `raw.cer`,
  `raw.dvf` por `ctride`). PK `contrato_id`. Las cinco hijas, una fila por fila de su `raw`, con
  `contrato_id` (o `expediente_id`) y su catálogo; PK su `ide`.
- **`06f`**. `ventas.partida_contrato` FROM `stg.partidas` JOIN `raw.obrparpar` (por `ide`;
  401.481 de 401.481 casan): propio, expediente (R12), `contrato_capitulo_id` con un `WITH
  RECURSIVE` que sube por `capitulo_padre_id` con `ARRAY` de visitados y tope
  `PROFUNDIDAD_MAXIMA` (R13), y `coeficiente_certificacion` =
  `ventas.fn_coeficiente_certificacion(obrctr.coestr)` del propio. `v_venta_contrato`:
  `stg.presupuesto` JOIN `ventas.partida_contrato` GROUP BY (obra, contrato, ámbito, fase), con
  `codigo_obra`, `importe`, `importe_oficial`, `importe_con_coeficiente_contrato` y
  `diferencia_oficial`; el coeficiente se aplica y se redondea por partida (criterio F-160).
- **`06g`**. La forma de `compras/14_documento_adjuntos.sql`: `raw.rcg` JOIN `raw.con` (tip 42)
  JOIN `raw.gra` JOIN `raw.auxgra ON ide = gra.gratipide AND cod = 'DG'`; `familia` = `OBRA`,
  `comparativo_id` NULL, `clase_fichero` con las mismas extensiones; el `CASE` de R18 sobre
  `upper(btrim(g.res))`; `contrato_id` por un `LEFT JOIN` a las obras con `count(*) = 1` en
  `raw.obrctr`. Guarda de huérfanos `rcg` → `gra` por encima del 1 %.

## 8. Datos personales (D2)

Decisión del humano (2026-12-17): ningún dato de esta feature es confidencial. Medido en Sigrid:
`entper` (persona de contacto) en 3 contratos, `dpttex` en 1 y `entref` en 1; van a
`ventas.contratos`. `codigo_cliente` sale de `ventas.clientes` con su máscara de persona física
(F-040 R24). `subido_por` del adjunto es el login, como en compras (D3 de F-090).

## 9. Fuera, y por qué

- **El pedido de venta** (`dvp`, `dvppro`, `dvprec`…): 0 filas en Sigrid (D1).
- **Las gestiones** (`obrctrges`): 0 filas (D4). `obrctrrevpre`: nadie lo pidió.
- **Coeficientes por expediente** y **de cada momento**: Sigrid no los guarda.
- **Los demás documentos de la obra** (el resto de DG, certificaciones, precios nuevos,
  prevención, calidad y medioambiente, propietarios, sin carpeta): **F-179**, con el mismo índice.
  Dentro de DG quedan fuera aquí «PRESUPUESTO DE CONTRATO» (4) y otros 53 que mencionan
  «CONTRATO» sin empezar por él.
- `impadjsie`/`impivasie`/`imptotsie` se publican tal cual; qué es «SIE» se pregunta a Juan.
- La certificación como objeto con su modelo (F-076).

## 10. Coste en la nocturna

Nueve tablas pequeñas nuevas en `raw` (la mayor, `obrctrsit` con 750 filas; `obrctr`, 980, ya está) y ~5.254 enlaces más en
`rcg`/`gra` (hoy 222.623 y 222.207). SQL sobre `raw` y `stg`: segundos, más el recursivo de
`06f` sobre 401.481 filas (T13 lo cronometra). Referencia: nocturna del 2026-12-16, 5 h 17 min;
`build_ventas` < 2 min.

## 11. Riesgos y alternativas descartadas

- **Columnas en `stg.partidas`** (D3 b): lo literal de Juan, pero toca `01_ddl`/`04_partidas` y
  sus tests, y `stg` no sabe de contratos.
- **Repetir en `ventas.contratos` los coeficientes, el IVA y la retención** (R2): dos copias de lo
  que ya publica F-150.
- **Filtrar en la ingesta solo los adjuntos DG de contrato**: ahorra ~5.000 filas de metadatos y
  obliga a cambiar el filtro en F-179; descartado.
- **Casar el adjunto con el contrato por la descripción**: la descripción no trae el código del
  contrato; con varios contratos en la obra (166 obras), `contrato_id` NULL antes que adivinar.
- **La descripción la escribe una persona**: los dos criterios se midieron el 2026-12-17; un
  documento mal titulado no entra o entra con otro tipo. La ficha lo dice; F-179 indexará el resto.

## 12. Frontera

**¿Cruza la frontera del proyecto? Sí.** (1) Contrato publicado: objetos nuevos en `ventas` y dos
columnas en `tesoreria.condiciones_contrato_cliente`, que leen `mcp-bbdd` y Power BI; `ventas` ya
está en su lista blanca (reiniciarlo para el diccionario nuevo). (2) Más lecturas a Sigrid por
`sigrid-api` (solo lectura, tablas pequeñas). (3) Dependencia hacia fuera: `abrir_adjunto` sobre
`ventas.documento_adjuntos` es la F-040 de `mcp-bbdd`, ya integrada en su `dev` (D7); el índice
tiene que respetar las columnas de `compras.documento_adjuntos`. Documento del ecosistema:
`azure-apps/datamart_seg_anual.md`, commit aparte.

## 13. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 El pedido de venta | (a) Fase B aparte (F-178); (b) no hay Fase B: `dvp` y `dvppro` vacías | (b) | (b): no hay pedido; el modelo de compras se aplica a `obrctr` (humano, 2026-12-17) |
| D2 Rigor | (a) `critico` (datos personales); (b) `estandar` | (b) | (b), todo en `ventas` (humano, 2026-12-17) |
| D3 El contrato de cada partida y capítulo | (a) `ventas.partida_contrato`; (b) columnas en `stg.partidas` | (a) | (a) (humano, 2026-12-17) |
| D4 Las gestiones | (a) en `ventas`; (b) fuera | (b) | (b): `obrctrges` tiene 0 filas; se declara (humano, 2026-12-17) |
| D5 Estado, procesos y memo | (a) objetos propios como compras; (b) no existen para `obrctr` | (b) | (b): `obrctr` no es un `con`; se dice en la ficha (humano, 2026-12-17) |
| D6 Adjuntos | (a) DG de la obra que empiezan por «CONTRATO» o contienen «ADENDA», a la obra y al contrato si es único; (b) toda la obra | (a) | (a); el resto de la obra, F-179 (humano, 2026-12-17) |
| D7 Abrir los adjuntos | (a) `mcp-bbdd`; (b) solo el índice | (a) | (a), ya hecho: F-040 de `mcp-bbdd`, en su `dev` (humano, 2026-12-17) |
| D8 El comentario (`obrctr.tex`) | (a) dentro con el tope de 16.000; (b) fuera | (a) | (a), tope por convención: máximo 682 bytes (humano, 2026-12-17) |
| D9 `contrato_nombre` | (a) de `raw.obrctr.res`; (b) dejarlo | (a) | (a): hoy vacío en 4.734 facturas y 6.373 certificaciones (humano, 2026-12-17) |
