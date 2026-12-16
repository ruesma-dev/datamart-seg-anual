# F-169 · Cobros agrupados (AGR) en sus facturas y la retención de cliente conciliada — diseño

**Rigor: `critico`** (el de la ficha). Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`:
**1, dinero**: atribuye a cada factura de venta lo cobrado por los AGR y DIV (141,6 M€ que hoy
no llegan a ninguna) y concilia la retención de cliente con la contabilidad (cuentas 4308, 4328
y 4338); y **4, contrato público**: cambia columnas que leen Power BI y el MCP
(`ventas.v_factura_cobro`, `ventas.v_seguimiento_certificacion`,
`ventas.retencion_cuenta.diferencia_sin_explicar`).

Requisitos: `requirements.md` (R1-R34). Mediciones y cifras: `progress/spec_F-169.md`.

## 1. Encaje y límite

SQL puro en dos pasos que ya existen, más una tabla nueva de la ingesta y un oráculo de dominio:

- `ingest_raw`: `raw.cypcyp` (R1). Ninguna lógica.
- `build_retenciones`: `08_saldo_cliente.sql` publica los apuntes de cliente con su clase y su
  documento (R11) y agrega el saldo de ellos (R12). Corre antes que `ventas`.
- `build_ventas`: la atribución de cobros agrupados (`04b`, R3-R8), las vistas de cobro (`05`,
  R9-R10), la retención por factura (`06b`, R27) y la conciliación (`06d`, R14-R26).

**Límite con F-175 (caja).** F-169 no toca `sql/tesoreria/` ni ninguna hipótesis, receta ni cifra
de caja. Publica hechos (cuánto RETESP queda pendiente de facturar por cuenta, cliente y obra);
si la caja los usa, lo decide F-175. Los 78.466 enlaces de PAGO de `cypcyp` (que podrían
sustituir la vía «originales de BAJA» de H29, F-150) quedan anotados para F-175, no se usan.

**Límite con F-160 (contraste de ventas, en implementación).** No se toca su rama. F-160 añade
`ventas/06c_contraste.sql` y cambia `00_setup.sql`, `07_guardas.sql`, `build_ventas_step.py`,
`ventas.yaml` y tests de F-040/F-104: F-169 se implementa DESPUÉS de integrarse F-160 (D10), por
eso usa `04b` y `06d` y no toca `00_setup.sql` ni `06c`.

**Límite con F-104.** Revierte su D11 (el AGR ya se atribuye) y sustituye su fórmula de
`diferencia_sin_explicar` (D6). El estado de los efectos (`retenciones/01`) no cambia.

**Microservicio.** Todo es lectura de Sigrid por la ingesta de siempre y SQL del datamart; nada
pertenece a otro servicio.

## 2. Ficheros

**Crear**
- `etl_sigrid/infrastructure/postgres/sql/ventas/00_guarda_entrada.sql` (review 1, cambio 3: **decisión
  (b) del humano, 2026-12-11**): la guarda R31 en un SQL propio, PRIMER sub-paso (`guarda_entrada`,
  delante de `00_setup.sql`), para que el paso falle antes de que `01`-`04` tiren nada y las vistas de
  `05` de la noche anterior sobrevivan. Las guardas de cabeza de `04b` y `06d` se quedan (defensa en
  profundidad). R31 no cambia.
- `etl_sigrid/infrastructure/postgres/sql/ventas/04b_cobro_agrupado.sql`: guarda R31 de
  `raw.cypcyp`, `ventas.cobro_agrupado_factura` y su guarda R8.
- `etl_sigrid/infrastructure/postgres/sql/ventas/06d_conciliacion_retencion.sql`: guarda R31 de
  `retenciones.apuntes_contables_cliente`, `ventas.retencion_conciliacion`, guarda R15, y
  `retencion_cuenta`, `v_retencion_cliente` (MOVIDAS desde `06b`) y `v_retencion_obra`.
- `etl_sigrid/domain/ventas_conciliacion.py`: el oráculo (§5).
- `tests/test_f169_ingesta.py`, `test_f169_dominio.py`, `test_f169_sql.py`,
  `test_f169_sandbox.py` (con `F169_SANDBOX_DSN`, `skip` sin él), `test_f169_diccionario.py`.

**Modificar**
- `config/tables_sigrid.yaml`: `cypcyp` (R1, R2), `incremental_column: null`,
  `exclude_columns: [usu, hor]`.
- `etl_sigrid/infrastructure/postgres/sql/retenciones/08_saldo_cliente.sql`: §3.
- `.../sql/ventas/05_vistas.sql`: R9 y R10 (§4.2).
- `.../sql/ventas/06b_retencion_cliente.sql`: queda SOLO `retencion_factura` (+ R27) y su guarda R33
  de F-104; `retencion_cuenta` y `v_retencion_cliente` pasan a `06d` (leen la conciliación).
- `etl_sigrid/application/steps/build_ventas_step.py`: `SUB_PASOS` con `cobro_agrupado` (`04b`)
  entre `enlace` y `vistas`, y `conciliacion_retencion` (`06d`) tras el `06c` de F-160 y antes de
  `guardas`; docstring.
- Diccionario: `raw.yaml`, `retenciones.yaml`, `ventas.yaml`, `00_global.yaml` (`version` + 1,
  nota de versión de D3 y D6) (R29).
- `docs/ARCHITECTURE.md` (R30): «Qué se copia de Sigrid» (101 tablas), frontera de `ventas`, el
  vínculo `cypcyp` y la frase falsa de `tesoreria/01` (ver §7).
- `CLAUDE.md`, mapa: una línea en `ventas/` (la atribución del AGR y la conciliación).
- Tests existentes: `test_f040_pipeline.py` (`FICHEROS`), `test_f040_sandbox.py` y
  `test_f104_sandbox.py` (el `raw` sintético gana `cypcyp` y `rac` vacíos), `test_f104_ventas_retencion.py`
  (`06b` partido, fórmula de R24), `test_f104_retenciones_cliente.py` (`08` con apuntes),
  `test_f040_sql.py` (columnas de `v_factura_cobro`), `test_f040_ingesta.py` si cuenta tablas.
- `../azure-apps/datamart_seg_anual.md` (R30): `pull --rebase`, commit aparte allí, sin push.

**NO se tocan**: `sql/tesoreria/` entero (frontera de F-040; su `01` mantiene la frase vieja),
`retenciones/00`-`07` (sobre todo `01_movimientos.sql`: estado y universo de CLIENTE, F-104),
`ventas/00_setup.sql`, `06c_contraste.sql` (F-160), `config/hipotesis_caja.yaml`,
`infra/sql/02_roles.sql`, el cliente de `sigrid-api`.

## 3. `retenciones/08_saldo_cliente.sql` (R11-R13, D7)

Primero `retenciones.apuntes_contables_cliente` (TABLA, PK `apunte_id`): la CTE `apuntes` y la
clase que hoy viven dentro de `saldo_contable_cliente`, más `asiento_id`, `centro_coste_id`,
`obra_id` (`maestro.centros_coste`) y el documento: `factura_id` = el `conide` de `raw.rac` del
asiento con `con.tip` 11 (medido: nunca hay dos por asiento; si hubiera, guarda), y
`origen_apunte` = FACTURA / COBRO (algún `conide` con `con.tip` 24) / OTRO_DOCUMENTO /
SIN_DOCUMENTO. Sin `res` ni `tex` (R13). Luego `saldo_contable_cliente` = `GROUP BY` de ella con
las mismas columnas y filtros que hoy (R12: test de que el saldo por cuenta no cambia) y
`v_cuadre_cliente` sin cambios. Índices `(cuenta_id)`, `(asiento_id)`.

## 4. `ventas`

### 4.1 `04b_cobro_agrupado.sql` (R3-R8, D2, D4)

`ventas.cobro_agrupado_factura` (TABLA; PK `(efecto_id, hoja_id)`): `efecto_id`, `serie_efecto`,
`hoja_id` (el original), `factura_id` (NULL si la hoja no es factura de venta), `obra_id` (de
`ventas.facturas`), `fraccion` NUMERIC, `profundidad`, `motivo_sin_factura`. Raíces: los efectos
de `raw.cob` cuya serie (`tesoreria.fn_serie` sobre `raw.con.cod`) es AGR o DIV y `conide` = 0
(R7), de TODOS los estados (la conciliación necesita también los anulados). `WITH RECURSIVE`
sobre `raw.cypcyp` unido a `raw.con` (`tip` 24 en `deside`): en `tip` 0, cada original pesa
`cob.tot` / Σ `cob.tot` de los originales de ese destino (Σ = 0: partes iguales); en `tip` ≠ 0
(división; hoy 2.098 + 1 enlace), el padre único con el mismo peso. Camino en un `int[]`; se para
en una hoja (sin fila en `cypcyp`) o a 21 saltos. Guarda R8 (`DO`), sobre el resultado en una
tabla temporal y ANTES de tirar la de la noche anterior: originales en dos destinos, divisiones
con dos padres, ciclos o profundidad > 20 → `RAISE EXCEPTION` con el efecto y la cifra. Una hoja cuyo `conide` no es `con.tip` 11: `OTRO_DOCUMENTO`; sin `conide`:
`ORIGINAL_SIN_DOCUMENTO`; una raíz sin padres: `SIN_ORIGEN` (R6). Agregado final por
(`efecto_id`, `factura_id`): una factura alcanzada por dos hojas suma sus fracciones.

### 4.2 `05_vistas.sql` (R9, R10, D3)

`v_factura_cobro`: CTE `agrupado` = `cobro_agrupado_factura` (factura no NULL) × `tesoreria.efectos`
(`sentido` COBRO, `estado_tesoreria` <> BAJA) por `efecto_id`; `importe × fraccion` por estado;
cinco columnas AL FINAL (R9), `cobrado_total = cobrado + cobrado_agrupado`. Lee `tesoreria` al
consultar, como hoy. `v_seguimiento_certificacion` usa los totales (R10); su CASE no cambia.

### 4.3 `06b` (R27) y `06d_conciliacion_retencion.sql` (R14-R26, D5, D6, D8, D9)

`06b`: `retencion_factura` añade al final `agrupado_viva` y `agrupado_liquidada` (Σ `importe ×
fraccion` de `retenciones.movimientos` CLIENTE de serie AGR/DIV por su `factura_id` de `04b`).

`06d`, `ventas.retencion_conciliacion` (TABLA, clave sustituta `partida_id` + únicas por
tipo). Universo: las cuentas de `retenciones.v_cuadre_cliente`. Partidas (R16-R21):

| `tipo_partida` | Grano | `aporta` | `categoria` |
|---|---|---|---|
| FACTURA | cuenta × factura | Σ apuntes FACTURA − Σ efectos ORIGINALES de la factura en la cuenta (`documento_id` = factura, sin padre en `cypcyp`, todos los estados) | CUADRA, RETESP_SIN_EFECTO, FACTURA_FINAL_RETENCION, FACTURA_SIN_RECARGO, OTRA_RETENCION_SIN_EFECTO |
| EFECTO | efecto LIQUIDADA | importe + apuntes COBRO del efecto en su cuenta (prorrateo por importe dentro del asiento × cuenta) | CUADRA, COBRO_DESCUADRADO |
| COBRO | asiento × cuenta sin efectos de esa cuenta | Σ apuntes | COBRO_OTRA_CUENTA |
| EFECTO | BAJA sin fila `oriide` en `cypcyp`, con factura o derivado | importe | EFECTO_ANULADO |
| EFECTO | sin documento ni padre, no anulado | −importe | EFECTO_SIN_ORIGEN(_FACTURADO) |
| ASIENTO | apunte SIN_DOCUMENTO u OTRO_DOCUMENTO | importe | ASIENTO_SIN_DOCUMENTO |
| RESIDUO | cuenta | diferencia − Σ resto | SIN_EXPLICAR |

«Recargo a la cuenta» = `retencion_factura.retencion` ≠ 0 en esa cuenta; RETESP =
`retencion_retesp` ≠ 0 (`ventas.facturas`: la clasificación sigue siendo de `fn_clase_recargo`,
D12 de F-104). Las partidas CUADRA se publican (es el «efecto a efecto» completo); `aporta` 0.

**Por qué cuadra (la identidad).** Sea O el importe de los efectos originales (con factura), L lo
liquidado, V lo vivo, A los anulados, SO los efectos sin origen y NC lo que una cadena no
conserva. Saldo = apuntes FACTURA + COBRO + ASIENTO; O = O_liq + O_viva + O_anul + O_agrupado, y
lo agrupado reaparece en los derivados (liquidados, vivos o anulados) salvo NC. Restando,
`saldo − V = Σ(FACTURA − O) + (COBRO + L) + ASIENTO + A − SO − NC`: cada término es una fila de la
tabla, y NC más los cruces de cuenta son el RESIDUO. Medido: residuo −0,20 M (0,48 en valor
absoluto, 9 cuentas); el resto queda categorizado.

Obra (R22): FACTURA por `ventas.facturas.obra_id`; EFECTO por `retenciones.movimientos.obra_id`
o, en un derivado, por `cobro_agrupado_factura` (una partida por factura de origen, con
`aporta × fraccion`); ASIENTO por `apuntes_contables_cliente.obra_id`; si no, NULL.

Luego, en `06d`: `retencion_cuenta` (la de F-104 más una columna por categoría y
`diferencia_sin_explicar` = SIN_EXPLICAR, R24), `v_retencion_cliente` (R25) y `v_retencion_obra`
(VISTA sobre la tabla, R26). Guarda R15 (`DO`): por cuenta, |Σ `aporta` − `diferencia`| ≥ 0,01 →
`RAISE EXCEPTION` con la cuenta y las dos cifras. Casteos a NUMERIC sin `ROUND` sobre `double`.

## 5. El oráculo: `etl_sigrid/domain/ventas_conciliacion.py` (R23)

Capa `domain`, sin dependencias. Funciones puras:
- `reparto_agrupado(efecto_id: int, enlaces: Mapping[int, Sequence[tuple[int, int]]], importes:
  Mapping[int, Decimal], documento: Mapping[int, tuple[int | None, int | None]]) ->
  list[Reparto]`: hojas, fracción y motivo (R4-R6); `ErrorCadena` en ciclo o > 20 saltos (R8).
- `categoria_factura(contable: Decimal, efectos: Decimal, retesp: Decimal, recargo: Decimal) -> str` (R16).
- `categoria_cobro(importe: Decimal, apuntes: Decimal) -> str` (R17).
- `categoria_efecto_sin_origen(importe: Decimal, finales_de_la_cuenta: Collection[Decimal]) -> str` (R19).
- `residuo(diferencia: Decimal, aportes: Iterable[Decimal]) -> Decimal` (R21).
Son la referencia de la sandbox y el objetivo de la campaña de mutación.

## 6. Tests y verificación

- Texto (sin red ni base, `test_f169_sql.py`): objetos y columnas en orden; `04b` y `06d` en
  `SUB_PASOS` en su sitio; las guardas antes de los `DROP`; ni `usu`, `res`, `tex` ni CIF en lo
  publicado (R13, R32); `tesoreria/` y `retenciones/00-07` sin diff (R28, con `test_f040_frontera`).
- Sandbox (`F169_SANDBOX_DSN`, base desechable, tipos reales de `raw`): un AGR de tres facturas,
  un DIV de un AGR, un DIV con documento propio (no entra), un AGR manual vivo, otro que casa con
  una factura final, un anulado, un cobro de remesa con dos efectos, un asiento manual, una factura
  RETESP sin efecto y una división parcial (residuo). Comprueba R3-R27 y que SQL = oráculo.
- Mutación (`critico`): sobre `ventas_conciliacion.py`, regla del nivel, cero supervivientes sin
  justificación aceptada.
- MANUAL (humano), tras la nocturna o `build-retenciones` + `build-ventas`: R33 y permisos (T12).

## 7. Riesgos

1. **Cambio de cifras publicadas** (D3, D6): `v_seguimiento_certificacion` cambia el estado de las
   certificaciones cobradas por AGR (pasan de PENDIENTE/PARCIAL a COBRADA) y
   `diferencia_sin_explicar` baja de 8,44 M a 0,48 M en valor absoluto. Nota de versión.
2. **`cypcyp` completa cada noche**: 91.430 filas sin `tiemod`; coste de ingesta despreciable
   frente a `apu` o `pag`. Si crece, F-011 sabe hacerla incremental por `ide`.
3. **Las categorías son heurísticas de lectura, no la verdad contable**: FACTURA_FINAL_RETENCION
   es «factura que baja la cuenta sin recargo» y _FACTURADO casa por importe exacto. Lo dicen las
   fichas; las confirma Administración con la lista (R34).
4. **La frase falsa de `tesoreria/01`** («Sigrid no guarda el vínculo del AGR») se queda por la
   frontera de F-040; ARCHITECTURE y la ficha de `cobro_agrupado_factura` lo corrigen.
5. **Orden con F-160** (D10): conflicto seguro en `build_ventas_step.py`, `ventas.yaml`, la
   `version` y tests compartidos.
6. **MCP**: si `ventas` sigue fuera de la lista blanca de `mcp-bbdd`, la IA no ve lo nuevo de
   `ventas`; sí lo de `retenciones`.

## 8. Frontera

**¿Cruza la frontera del proyecto? Sí, en lo que consume y publica; no en lo técnico.** Consume
una tabla más de Sigrid (`cypcyp`, por `sigrid-api`, la misma vía y el mismo endpoint: no cambia su
contrato ni su carga de forma apreciable). Publica objetos nuevos en `retenciones` y `ventas` y
cambia columnas de tres objetos de `ventas` que leen Power BI y el MCP. Ningún recurso compartido
cambia (`psql-albaranes-rs9k2` solo recibe las tablas de siempre del datamart). Se actualiza
`azure-apps/datamart_seg_anual.md` (R30), en commit aparte y con el protocolo de `CLAUDE.md`.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 ingesta de `cypcyp` | (a) entera, completa cada noche, sin `usu` ni `hor`; (b) solo los enlaces de cobro; (c) no ingerirla y aproximar el AGR por (cuenta, fecha de baja, importe), la D11 b de F-104 | (a) | (a) (OK del humano 2026-12-10) |
| D2 dónde y para qué sentido | (a) en `ventas`, solo cobros; los enlaces de pago, anotados para F-175 (H29); (b) en `tesoreria`, cobros y pagos (rompe la frontera de F-040 y toca la caja) | (a) | (a) (OK del humano 2026-12-10) |
| D3 cómo se publica lo atribuido | (a) cinco columnas nuevas en `v_factura_cobro` con `cobrado` y `pendiente` intactos, y el seguimiento de certificaciones con los totales; (b) `cobrado` pasa a incluir lo agrupado (misma columna, otra cifra); (c) solo la tabla, sin tocar vistas | (a) | (a) (OK del humano 2026-12-10) |
| D4 reparto de un AGR entre facturas | (a) por importe de los originales, multiplicado en cadena (1.071 de 1.082 AGR conservan); (b) por orden de vencimiento (FIFO); (c) no repartir: solo los AGR de una factura | (a) | (a) (OK del humano 2026-12-10) |
| D5 grano de la conciliación | (a) partida a partida (factura, efecto, cobro, asiento, residuo) con agregados por cuenta, cliente y obra; (b) solo por cuenta y categoría | (a) | (a) (OK del humano 2026-12-10) |
| D6 `diferencia_sin_explicar` de `retencion_cuenta` | (a) pasa a ser el residuo SIN_EXPLICAR y la fórmula de F-104 se retira; (b) se conserva y se añade `residuo` | (a) | (a) (OK del humano 2026-12-10) |
| D7 la clase del apunte | (a) tabla de apuntes en `retenciones/08` y el saldo agregado de ella (un solo CASE); (b) copiar el CASE en `ventas` | (a) | (a) (OK del humano 2026-12-10) |
| D8 AGR manual que casa con una factura final | (a) subcategoría EFECTO_SIN_ORIGEN_FACTURADO (cuenta e importe exactos) para Administración, sin corregir nada; (b) sin subcategoría | (a) | (a) (OK del humano 2026-12-10) |
| D9 vista por obra | (a) `v_retencion_obra` por el documento de cada partida (atribuye, no reparte el saldo), con fila sin obra; (b) sin vista por obra (como D5 de F-104) | (a) | (a) (OK del humano 2026-12-10) |
| D10 orden con F-160 | (a) implementar sobre `main` con F-160 integrada; la rama lleva solo la spec hasta entonces; (b) en paralelo y resolver al integrar | (a) | (a) (OK del humano 2026-12-10) |
