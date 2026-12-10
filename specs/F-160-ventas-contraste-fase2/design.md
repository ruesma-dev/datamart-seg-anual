<!-- specs/F-160-ventas-contraste-fase2/design.md -->
# F-160 · Diseño · Contraste producido / certificado / facturado de todas las obras

**Rigor: `estandar`** (el de `harness/features.json`). Ningún disparador de `critico` de
`CHECKPOINTS.md`: publica cifras de solo lectura, no factura, paga ni contabiliza nada (1); no da
permisos ni toca datos personales (3; R19); no cambia ningún objeto publicado que lean otros, solo
añade cinco y la ficha de uno (4; D6); no toca puertas (5). La escritura nocturna es la de siempre, en
el esquema propio `ventas` (2).

Cifras: spec-author, Azure en solo lectura (`filas_solo_lectura` con `_bootstrap_done`), 2026-12-10
entre las 09:00 y las 13:30 UTC, lote `20261210T000023Z-f66bc7`. Detalle: `progress/spec_F-160.md`.
Rehecha el mismo día por decisión del humano: D1 se decide partida a partida (antes, «la venta tal cual»).

## 1. Encaje, límite y frontera

Cabe en este ETL: es el lado de ingresos que F-040 dejó a medias, con lo que ya hay en `raw`, `stg`,
`mart`, `tesoreria` y `ventas`. Sin ingesta nueva, sin `sigrid-api`, sin permisos (el MCP lee `ventas`
por esquema). No es de `sigrid-api`, `albaranes` ni `partes`.

**Frontera: ¿cruza la frontera del proyecto? Sí, solo en lo publicado.** Cinco objetos nuevos en
`ventas` que lee el MCP (`mcp-bbdd`): su lista blanca es por esquema y no cambia, pero hay que
reiniciarlo para que coja el diccionario. Documento del ecosistema: `azure-apps/datamart_seg_anual.md`
(`git pull --rebase` antes, commit aparte y local, sin `push`). Power BI no cambia.

## 2. Ficheros

**Crear**
- `etl_sigrid/domain/ventas_contraste.py`: el oráculo puro (§4).
- `etl_sigrid/infrastructure/postgres/sql/ventas/06c_contraste.sql`: las cinco (§3).
- `tests/test_f160_dominio.py`, `test_f160_sql.py`, `test_f160_pipeline.py`,
  `test_f160_diccionario.py`, `test_f160_frontera.py` y `test_f160_sandbox.py` (salta sin
  `F160_SANDBOX_DSN`, patrón de `test_f040_sandbox.py`).

**Modificar**
- `sql/ventas/00_setup.sql`: `ventas.fn_clase_produccion`, `ventas.fn_clase_coeficiente` y
  `ventas.fn_pista_contrato` (R3, R11, R12, R21).
- `sql/ventas/07_guardas.sql`: las cuatro guardas de R18.
- `etl_sigrid/application/steps/build_ventas_step.py`: el sub-paso `contraste` en `SUB_PASOS` y el
  docstring (R16).
- `config/diccionario/ventas.yaml` (cinco fichas y el aviso de R22) y `00_global.yaml` (R23, `version`).
- Tests que fijan listas o recuentos (sub-pasos de `build_ventas` en `test_f040_pipeline`, inventario
  de F-006, presupuesto de F-147): solo la lista o el recuento, con su motivo.
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa, línea de `ventas/`), `azure-apps/datamart_seg_anual.md`.

**NO se tocan**: `sql/tesoreria/` (el coeficiente doble de la caja es F-175, D7), `sql/stg/` y
`sql/mart/` (publicar la certificación por partida es F-076, D8), `ventas/03_certificaciones.sql`,
`ventas/05_vistas.sql` (D6), `ventas/06b_retencion_cliente.sql`, `config/tables_sigrid.yaml`,
`grants.py` y `infra/sql/02_roles.sql`. R20 lo vigila.

## 3. SQL: `sql/ventas/06c_contraste.sql`

Mismo patrón que `06b_retencion_cliente.sql`: lee `stg`, `mart` y `tesoreria` de la MISMA noche por
POSICIÓN en `run-all`, sin declararlos en `depends_on`: un fallo de esas capas no debe dejar sin
construir `ventas`. Si fallan, se leen sus tablas de la noche anterior; si no existen, la guarda de
entrada (R17) para el sub-paso con su nombre antes de borrar nada. Son TABLAS: la consulta entera
tarda ~3,5-4,5 min (§6) y una vista la repetiría en cada pregunta del MCP.

1. **Guarda de entrada** (`DO`, `to_regclass` de las cinco fuentes de R17).
2. `_con_prod` (temporal): por (obra, partida) Σ `importe_mes` de la venta REAL de `mart` y, por obra,
   el último mes REAL (`mes_ultimo_cierre`). Una pasada por `mart` (~55 s). `ANALYZE`.
3. `_con_precio` (temporal): UNA pasada por `stg.presupuesto`, ámbitos 5, 7, 9, 11 y 13, solo obras
   de `_con_prod`, con `DISTINCT ON (obra_id, partida_id, ambito_id) ... ORDER BY fase_num DESC`: el
   `precio` de la última fase de 5, 7 y 13 (D11), y `importe` / `importe_oficial` de la última versión
   del master 9 y del 11 de la obra (la versión, `MAX(fase_num)` del ámbito en la obra).
4. `ventas.produccion_partida` (`DROP` + `CREATE AS`): `_con_prod` + `_con_precio` +
   `raw.obrparpar.ctride` + `tesoreria.condiciones_contrato_cliente`; el coeficiente y
   su fuente por el orden de R2 (`ROUND(..., 6)`; el master, solo si `importe_oficial <> importe`); la
   clase con `ventas.fn_clase_produccion` y el homogéneo con un `CASE` sobre la clase (R4). PK
   (`obra_id`, `partida_id`).
5. `_con_cert` y `_con_fac` (temporales): por (obra, contrato), las sumas de R7 y R8, el último mes
   certificado y la modalidad (R9: `bool_or` de `EXISTS` en `ventas.certificacion_recargos` con
   `codigo_recargo IN ('COEF_RECGG','COEF_RECBI')`).
6. `ventas.contraste_contrato`: `FULL JOIN` de `produccion_partida` agregada por (obra, contrato) y
   `_con_cert` con `IS NOT DISTINCT FROM` en el contrato, `LEFT JOIN` de `_con_fac`, del coeficiente y
   de `raw.obrctr` / `raw.con` (código y nombre). La principal con `row_number()` por obra
   (`certificado_origen DESC, contrato_id ASC NULLS LAST`); la clase con `ventas.fn_clase_coeficiente`.
   Índice único `(obra_id, contrato_id) NULLS NOT DISTINCT` (precedente: `albaranes_pendientes_neto`).
7. `ventas.contraste_obra`: `GROUP BY obra_id` de 6 (R14). PK `obra_id`.
8. `ventas.v_cobertura_contraste` y `ventas.v_cobertura_produccion` (`CREATE OR REPLACE VIEW`, R15).
9. `COMMENT ON` de las cinco.

Tipos: importes `NUMERIC(18,2)`; precios y coeficientes `NUMERIC`; `raw` en `double precision` se
castea antes de dividir o redondear (lección de `sandbox-tipos-raw-double`). Las divisiones, con
`NULLIF(…, 0)`: el orden de un `AND` en SQL no está garantizado.

**Guardas en `07_guardas.sql`** (R18, R19): las cuatro igualdades con tolerancia 0,01 por obra (o por
partida) y el recuento de las que fallan en el `RAISE`; la guarda de columnas personales de F-040 ya
recorre todo `ventas`.

## 4. Dominio: `etl_sigrid/domain/ventas_contraste.py`

Sin imports de infraestructura (R21). Es el oráculo que comparan los tests y la sandbox.

- `TOLERANCIA_PRECIO = Decimal("0.005")`, `TOLERANCIA_COEFICIENTE = Decimal("0.0005")`.
- `FUENTES_COEFICIENTE = ("CONTRATO", "MASTER_CERT", "MASTER_VENTA")` y `"SIN"`.
- `CLASES_PRODUCCION` (las ocho de R3, en su orden) y `CLASES_NO_DECIDIBLES` (las tres NO_DECIDIBLE*).
- `clase_produccion(precio_venta, precio_certificacion, precio_pec, coeficiente) -> str` (R3).
- `producido_homogeneo(clase, producido, precio_certificacion, precio_pec, coeficiente)
  -> Decimal | None` (R4).
- `coeficiente_partida(contrato, master_cert, master_venta) -> tuple[Decimal | None, str]` (R2).
- `RECARGOS_PEM = ("COEF_RECGG", "COEF_RECBI")`, `modalidad_contrato(...)` (R9), `modalidad_obra(...)`
  y `cobertura(...)` (R14), `contrato_principal(...)` (R10).
- `CLASES_COEFICIENTE` (las seis de R11), `clase_coeficiente(...)` (R11), `PISTAS_CONTRATO` y
  `pista_contrato(...)` (R12).

## 5. Funciones SQL en `00_setup.sql`

`ventas.fn_clase_produccion(numeric, numeric, numeric, numeric) RETURNS text IMMUTABLE`,
`ventas.fn_clase_coeficiente(boolean, boolean, numeric, numeric) RETURNS text IMMUTABLE` y
`ventas.fn_pista_contrato(text) RETURNS text IMMUTABLE`. Mismo patrón que `ventas.fn_clase_recargo`:
un único punto, copiado letra a letra del dominio y comparado por test. Cambiar D1 o D4 tras la
respuesta de Juan es tocar estas funciones y el dominio, no el resto del SQL.

## 6. Lo medido (resumen; detalle en `progress/spec_F-160.md`)

**Universo** (D9): 311 obras con certificaciones que cuentan (4.202, 783,42 M€ de `base`, 706
contratos), 307 con venta REAL, 275 con las dos: **343 obras**. Hoy el contraste de F-040 cubre 21.

| Cobertura | Obras | Producido | Certificado con coef. | Al cierre | Facturado |
|---|---:|---:|---:|---:|---:|
| AMBOS, PEC | 220 | 568,12 | 572,56 | 571,33 | 581,11 |
| AMBOS, PEM | 55 | 217,12 | 216,92 | 216,94 | 213,64 |
| SOLO_CERTIFICADO | 36 | — | 8,11 | — | 8,90 |
| SOLO_PRODUCCION | 32 | 65,66 | — | — | 76,24 |

(M€.) Las 32 solo con producción facturan sin certificar (hitos, término 16 del glosario).

**D1, partida a partida.** No hay un coeficiente por obra: el cociente precio 7 / precio 5 es 1,19 en
la mayoría de las PEM, 1,26 en la 0702, 1,238 en la 0676-B, 1,292 solo en la mitad de las partidas de
la 0316, 1 en la 0678, la 0680 y la 0721 y < 1 en cinco obras (líder, `lider1.out`). Dónde vive el
coeficiente POR PARTIDA (medido): en ningún campo de los ámbitos 5, 7 y 13 (`obrparpre.coepas`,
`impcoe`, `impOcoe` a 0; `obrfasamb.coestr` vacío); en el contrato, `coestr` (164 de 980 contratos;
uno por contrato, la partida lo hereda por `ctride`); en el master, `impcoe` / importe por partida
(9: 21.704 partidas de 76 obras con coeficiente ≠ 1; 11: 21.479 de 79); en la certificación, los
recargos PEM por contrato. Las tres PEM con la venta sin coeficientes CERTIFICAN casi sin ellos
((a cuenta + coeficientes) / a cuenta: 1,007 la 0678, 1,001 la 0680, 1,026 la 0721; 1,19 la 0700):
su venta y su certificación van al mismo precio y son NEUTRA, no hay que aplicarles el 1,19.
Clasificación de R3 con el orden de R2 (136.801 partidas, 307 obras; M€):

| Clase | Partidas | Obras | Producido | Homogéneo | Producido en PEM |
|---|---:|---:|---:|---:|---:|
| NEUTRA | 72.672 | 238 | 513,27 | 513,27 | 12,88 |
| CON_COEF_PEC | 15.185 | 40 | 164,63 | 164,63 | 164,53 |
| CON_COEF_CONTRATO | 4.637 | 60 | 22,88 | 22,88 | 18,05 |
| SIN_COEF_PEC / SIN_COEF_CONTRATO | 1.163 / 546 | 9 / 16 | 11,24 / 3,56 | 11,85 / 3,79 | 7,83 / 2,58 |
| NO_DECIDIBLE_SIN_CERTIFICACION | 34.118 | 279 | 105,78 | — | 9,58 |
| NO_DECIDIBLE_SIN_COEFICIENTE / NO_DECIDIBLE | 3.913 / 4.567 | 137 / 122 | 13,89 / 15,65 | — | 0,04 / 1,62 |
| **Total** | **136.801** | **307** | **850,89** | **716,42** | **217,12** |

Decidible: 715,58 M€ (84,1 %); en las PEM, 205,88 de 217,12 (94,8 %). Coeficiente por CONTRATO en
25.169 partidas, MASTER_CERT 40.377, MASTER_VENTA 4.066, sin él 67.189. Por obra: 0700 y 0724 100 %
CON_COEF, 0696 97,3 %, 0702 89,6 %, 0660 86,3 % (con su coeficiente < 1 del master, 0,967: una baja);
0316 97,6 % no decidible; 0241 (PEC) 100 % no decidible, sin precio en el ámbito 5.

**D2**: `base` = a cuenta + coeficientes − `RETESP` en 932 de 948 certificaciones con `RETESP`;
certificado con coeficientes 797,60 M€ frente a 783,42 de `base` (14,18 M€ de `RETESP`).

**D4, fuera de coeficiente.** Sigrid no lo marca: `obrcer` vacía, `obrctr.conrev`/`forrev`/`fecrevpre`
a 0 en los 980 contratos, `obrparpar.mesrevpre`/`codcoecal` vacíos; la base de `COEF_RECGG`/`RECBI`
iguala las líneas en 862/883 y 891/908 certificaciones. Por contrato (R11), M€ de certificado con
coeficientes: PRINCIPAL 715,59 (311 obras); DENTRO 24,08 (22); FUERA_COEF_DISTINTO 3,19 (3);
FUERA_SIN_COEF 1,53 (14); NO_CLASIFICABLE 53,13 (109); SIN_CONTRATO 0,07 (5). Por nombre (R12, sobre
`base`): órdenes de cambio 67 contratos y 9,17 M€, contradictorios 9 y 2,54, «sin coeficientes» 6 y
0,39. Revisión de precios: ámbito 14 solo en la 0628 (1,36 M€) y la 0644 (10,85 M€).

**Por contrato**: 639 pares con producción y certificado; producción sin contrato 75,59 M€ de 850,89.
**Ventana**: la consulta de clasificación entera (mart + `stg.presupuesto` + certificaciones) tardó
209-272 s de día; la nocturna del 10-12 acabó a las 05:11 UTC (riesgo 3).

**F-175 (D7)**: en las 21 obras de la receta, la caja de F-150 suma 50,34 M€ de cobro pendiente «con
coeficientes» de fuente CONTRATO sobre 42,02 (+8,32 M€, 9 obras) y el hueco usa 155,56 M€ de venta
«con coeficientes» sobre 141,32 de producido (+14,24 M€). `produccion_partida` es la vara de medir.

## 7. Riesgos y alternativas descartadas

1. **D1 contradice una regla publicada.** `R-VENTA-COEFICIENTES` prohíbe restar la venta de lo «con
   coeficientes». R23 la corrige: lo homogéneo es `producido_homogeneo`, nunca `producido_origen`.
2. **Lo no decidible es grande** (135,32 M€, 15,9 %; 105,78 sin precio en el ámbito 5, D12). Se publica aparte (`producido_no_decidible_origen`) y
   `pendiente_certificar` solo usa lo homogéneo: una obra con mucho no decidible se lee en
   `v_cobertura_produccion`, no se corrige a ojo. Bajarlo es la respuesta de Juan (P1, P2), no el SQL.
3. **Ventana nocturna**: +3,5-4,5 min con la noche ya pasada de las 05:00. T11 mide el sub-paso con
   `EXPLAIN (ANALYZE)` antes de desplegar; si pasa de 4 min, PARAR y volver a proponer (p. ej.
   restringir `_con_precio` a las partidas de `_con_prod` por índice).
4. **Criterio provisional (D1, D4).** Aislado en tres funciones y el dominio (§5); las fichas lo dicen.
5. **Fase**: Juan dice que la certificación no actualiza la fase 0; se toma la última fase con fila
   (D11). Medido: entre la fase 0 y la última cambia el precio 5 en 392 partidas y el 7 en 146 de
   142.679: el efecto es pequeño, la regla es la prudente.
6. **Contrato de la partida frente al de la certificación**: se cruzan por el mismo `ctride`; 75,59 M€
   de producción van sin contrato a la fila NULL. Descartado repartirlos: sería inventar.
7. **Descartado** el coeficiente por obra (mediana o media ponderada, como el `MEDIA_OBRA` de F-150):
   lo rechazó el humano, y la 0316 y la 0696 lo desmienten (varios coeficientes en la misma obra).

## 8. Despliegue (MANUAL, humano; vuelta atrás: la imagen anterior)

0. Antes, en solo lectura: recuentos y sumas de `ventas.certificaciones` y `ventas.facturas`.
1. Imagen nueva; `build-ventas` puntual o la nocturna; `apply-grants` (sin cambios de permisos).
2. R25: `ventas.v_cobertura_contraste` y `ventas.v_cobertura_produccion` frente a §6, y el tiempo del
   sub-paso en `_meta.etl_runs`.
3. Las cifras de 0 no cambian (F-040 intacta). `publicar-diccionario` con la imagen; reiniciar `mcp-bbdd`.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Cómo se hace homogénea la producción | (a) partida a partida (R3): el ámbito 13 manda si difiere del 5; si no, el coeficiente de la partida; lo no decidible se declara aparte; (b) por obra (mediana de 7/5); (c) la venta tal cual; (d) venta × coeficiente siempre, como F-150 | (a), a confirmar por Juan (P1, P2) | |
| D2 · Qué es lo certificado | (a) a cuenta + coeficientes de clase 0, con el `RETESP` aparte; (b) `base` de cabecera (neta de `RETESP`, 14,18 M€ menos); (c) los ámbitos 5/13 | (a) | |
| D3 · Corte temporal | (a) a origen total y al mes del último cierre; `pendiente_certificar` sobre el del cierre; (b) solo a hoy | (a) | |
| D4 · Qué es «fuera de coeficiente» (provisional) | (a) por contrato frente al principal, por el coeficiente de `coestr`, con NO_CLASIFICABLE declarado y la pista del nombre solo informativa; (b) por el nombre del contrato; (c) por partida con `clase_produccion` | (a) | |
| D5 · Contrato principal | (a) el de más certificado; (b) el que se llama «PRINCIPAL» (coinciden en 264 de 311) | (a) | |
| D6 · `ventas.v_contraste_certificado_obra` (F-040) | (a) no se toca; su ficha avisa y remite a `contraste_obra`; se retira con F-175; (b) se elimina ya; (c) se redefine sobre `contraste_obra` | (a) | |
| D7 · El coeficiente doble de la caja (+8,32 M€ de cobro pendiente, +14,24 M€ de hueco) | (a) F-175 (ya registrada, `pending`), que puede usar `produccion_partida`; (b) dentro de F-160 | (a) | |
| D8 · Ámbitos 5 y 13 | (a) F-160 lee su PRECIO por partida solo para clasificar y no los publica: su publicación y cuadre es F-076; (b) F-160 publica también su a origen | (a) | |
| D9 · Universo | (a) obras con certificación que cuenta ∪ con venta REAL (343); (b) además las que solo tienen facturas | (a) | |
| D10 · Cuándo arranca el implementer | (a) con la respuesta completa de Juan; (b) con la respuesta a P1 y P2 (D1, D11), y D4 provisional y aislado; (c) ya | (b) | |
| D11 · De dónde sale el coeficiente y el precio de la partida | (a) coeficiente CONTRATO > master 9 > master 11 (el orden de F-150), precio de la última fase con fila; (b) además el coeficiente CERTIFICADO del contrato antes del master (+1 temporal; 8,9 M€ de NEUTRA a SIN_COEF, homogéneo +0,08 M€); (c) precio de la fase 0 | (a) | |
| D12 · Partidas sin precio de certificación (34.118, 105,78 M€, 279 obras) | (a) NO_DECIDIBLE declarado; (b) NEUTRA si no hay coeficiente o es 1 (supone que no hay nada que aplicar) | (a) | |
