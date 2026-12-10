<!-- specs/F-160-ventas-contraste-fase2/design.md -->
# F-160 · Diseño · Contraste producido / certificado / facturado de todas las obras

**Rigor: `estandar`** (el de `harness/features.json`). Ningún disparador de `critico` de
`CHECKPOINTS.md`: publica cifras de solo lectura, no factura, paga ni contabiliza nada (1); no da
permisos ni toca datos personales (3; R22); no cambia ningún objeto publicado que lean otros, solo
añade cinco y la ficha de uno (4; D6); no toca puertas (5). La escritura nocturna es la de siempre, en
el esquema propio `ventas` (2).

Cifras: spec-author, Azure en solo lectura (`filas_solo_lectura` con `_bootstrap_done`), 2026-12-10,
lote `20261210T000023Z-f66bc7`. Detalle: `progress/spec_F-160.md` §8. **Tercera versión** (2026-12-10,
tarde): las respuestas de Juan Romero (`docs/referencia/06_*` §3) llevan el coeficiente a la
CERTIFICACIÓN. Se retiran la clasificación de la producción (`fn_clase_produccion`, NO_DECIDIBLE*), el
coeficiente del master, el ámbito 13 y `es_principal`. Decisiones nuevas o cambiadas: marcadas en §9.

## 1. Encaje, límite y frontera

Cabe en este ETL: es el lado de ingresos que F-040 dejó a medias, con lo que ya hay en `raw`, `stg`,
`mart`, `tesoreria` y `ventas`. **Sin ingesta nueva**: los coeficientes de cada contrato de venta
están en `raw.obrctr.coestr` (la pestaña «Coeficientes»; ya ingerido, F-150 lo lee) y la asociación
partida → contrato (la columna «Cto.») en `raw.obrparpar.ctride` (ya ingerido). Sin `sigrid-api`, sin
permisos (el MCP lee `ventas` por esquema). No es de `sigrid-api`, `albaranes` ni `partes`.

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
- `sql/ventas/00_setup.sql`: `ventas.fn_coeficiente_certificacion`, `ventas.fn_cuadre_documentos`,
  `ventas.fn_clase_coeficiente` y `ventas.fn_pista_contrato` (R5, R11, R14, R15, R24).
- `sql/ventas/07_guardas.sql`: las cuatro guardas de R21.
- `etl_sigrid/application/steps/build_ventas_step.py`: el sub-paso `contraste` en `SUB_PASOS` y el
  docstring (R19).
- `config/diccionario/ventas.yaml` (cinco fichas y el aviso de R25) y `00_global.yaml` (R26, `version`).
- Tests que fijan listas o recuentos (sub-pasos de `build_ventas` en `test_f040_pipeline`, inventario
  de F-006, presupuesto de F-147): solo la lista o el recuento, con su motivo.
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa, línea de `ventas/`), `azure-apps/datamart_seg_anual.md`.

**NO se tocan**: `sql/tesoreria/` (ni `fn_coeficientes` ni el coeficiente doble de la caja, F-175, D7),
`sql/stg/` y `sql/mart/` (la serie de la certificación por partida es F-076, D8),
`ventas/03_certificaciones.sql`, `ventas/05_vistas.sql` (D6), `ventas/06b_retencion_cliente.sql`,
`config/tables_sigrid.yaml`, `etl_sigrid/domain/proyeccion_caja.py`, `grants.py` y
`infra/sql/02_roles.sql`. R23 lo vigila.

## 3. SQL: `sql/ventas/06c_contraste.sql`

Mismo patrón que `06b_retencion_cliente.sql`: lee `stg` y `mart` de la MISMA noche por POSICIÓN en
`run-all`, sin declararlos en `depends_on`: un fallo de esas capas no debe dejar sin construir
`ventas`. Si fallan, se leen sus tablas de la noche anterior; si no existen, la guarda de entrada
(R20) para el sub-paso con su nombre antes de borrar nada. Son TABLAS: la consulta entera tarda ~3-4
min (§6) y una vista la repetiría en cada pregunta del MCP.

1. **Guarda de entrada** (`DO`, `to_regclass` de las cinco fuentes de R20).
2. `_con_prod` (temporal): por (obra, partida) Σ `importe_mes` de la venta REAL de `mart` y, por obra,
   el último mes REAL. Una pasada por `mart` (~55 s). `ANALYZE`.
3. `_con_cert` (temporal): UNA pasada por `stg.presupuesto` del ámbito 5 (`fase_num >= 1`): el total
   por (obra, fase), la fase de corte de R3 (la mayor con total ≠ 0) y, de esa fase, el `importe` por
   partida. El mes, de `stg.fases` (`anio`, `mes`), sin recalcularlo.
4. `_con_ctr` (temporal): por contrato de `raw.obrctr`: código, nombre, `coestr` y
   `ventas.fn_coeficiente_certificacion(coestr)` UNA vez por contrato (980 filas, no por partida).
5. `ventas.contraste_partida` (`DROP` + `CREATE AS`): `_con_prod` `FULL JOIN` `_con_cert` +
   `raw.obrparpar.ctride` + `_con_ctr`; `estado_coeficiente` con un `CASE` (R4) y `certificado_origen`
   con `ROUND(..., 2)` (R6). PK (`obra_id`, `partida_id`).
6. `_con_doc` y `_con_fac` (temporales): por (obra, contrato), las sumas de R10 y R12.
7. `ventas.contraste_contrato`: `contraste_partida` agregada por (obra, contrato) `FULL JOIN`
   `_con_doc` con `IS NOT DISTINCT FROM`, `LEFT JOIN` de `_con_fac` y `_con_ctr`. El mayoritario por
   obra con `DISTINCT ON (obra_id) ... ORDER BY Σ certificado_ambito_origen DESC, coeficiente`
   (R14); las clases con las funciones. Índice único `(obra_id, contrato_id) NULLS NOT DISTINCT`
   (precedente: `albaranes_pendientes_neto`).
8. `ventas.contraste_obra`: `GROUP BY obra_id` de 7 (R17). PK `obra_id`.
9. `ventas.v_cobertura_contraste` y `ventas.v_cobertura_coeficientes` (`CREATE OR REPLACE VIEW`, R18).
10. `COMMENT ON` de las cinco.

Tipos: importes `NUMERIC(18,2)`; coeficientes `NUMERIC(12,6)`; `raw` en `double precision` se castea
antes de multiplicar o redondear (lección de `sandbox-tipos-raw-double`). Las divisiones, con
`NULLIF(…, 0)`.

**Guardas en `07_guardas.sql`** (R21, R22): las cuatro igualdades con tolerancia 0,01 por obra (o por
partida) y el recuento de las que fallan en el `RAISE`; la guarda de columnas personales de F-040 ya
recorre todo `ventas`.

## 4. Dominio: `etl_sigrid/domain/ventas_contraste.py`

Sin imports de infraestructura (R24). Es el oráculo que comparan los tests y la sandbox. Puede
importar del dominio `proyeccion_caja` (`CLASE_POR_CODIGO`, `REGEX_PORCENTAJE_COEF`), sin cambiarlo.

- `PREFIJO_RETENCION = "RET"`, `TOLERANCIA_COEFICIENTE = Decimal("0.0005")`,
  `TOLERANCIA_CUADRE_PCT = Decimal("0.02")`, `TOLERANCIA_CUADRE_EUR = Decimal("1000")`.
- `coeficiente_certificacion(coestr: str | None) -> Decimal | None` (R5): líneas `RET*` fuera; GG y BI
  sumados; otros y baja en cascada; 1 sin líneas de coeficiente; `None` si no se entiende.
- `ESTADOS_COEFICIENTE` y `estado_coeficiente(tiene_contrato, coeficiente, coestr)` (R4).
- `certificado_origen(ambito, coeficiente) -> Decimal | None` (R6), `fase_corte(totales_por_fase)` (R3).
- `CUADRES` y `cuadre_documentos(ambito, documentos) -> str` (R11).
- `modalidad_contrato(...)`, `modalidad_obra(...)` y `cobertura(...)` (R13, R17).
- `coeficiente_mayoritario(pares)` (R14), `CLASES_COEFICIENTE` y `clase_coeficiente(...)` (R14).
- `PISTAS_CONTRATO` y `pista_contrato(nombre)` (R15).

## 5. Funciones SQL en `00_setup.sql`

`ventas.fn_coeficiente_certificacion(text) RETURNS numeric`, `ventas.fn_cuadre_documentos(numeric,
numeric) RETURNS text`, `ventas.fn_clase_coeficiente(boolean, numeric, numeric) RETURNS text` y
`ventas.fn_pista_contrato(text) RETURNS text`, todas `IMMUTABLE`. Mismo patrón que
`ventas.fn_clase_recargo`: un único punto, copiado letra a letra del dominio y comparado por test.
`fn_coeficiente_certificacion` quita las líneas `RET*`, llama a `tesoreria.fn_coeficientes` (que no
cambia: los códigos viven en un solo sitio) y compone el factor con su array: `(1 + (c[1] + c[2]) /
100) × (1 + c[3] / 100) × (1 + c[4] / 100)`. NO es el `coeficiente_contrato` de F-150, que suma los
otros: difieren solo en la 0316 (1,2915 frente a 1,28; los documentos dan 1,2915, D14).

## 6. Lo medido (resumen; detalle en `progress/spec_F-160.md` §8)

**Reproducción de la captura** (0676-B, ámbito 5, fase 0, Σ por partida de `ROUND(importe ×
coeficiente, 2)`): 16.511.290,04 → **19.885.094,80** frente a 19.885.094,79 de Sigrid (sin redondear
por partida, ,60). GG y BI se SUMAN (CONT MADERA 3,5 + 3,5 → 1,07; multiplicados, +2.850 €). Todas
sus partidas con importe llevan contrato propio: sin herencia de capítulo. Por contrato: CONT MADERA
1,07 (2,33 M€), F.2 S MADERA 1,2379 (13,43), MORTERO 1,07, PCP_MOBI 1,2379, y sin coeficientes UD PTES
EJEC, MAD MED AUX y PCP_PARADA. Al corte (fase 23): 18.927.746,68 frente a 18.920.230,75 de los
documentos (−0,04 %); ámbito 5 sin coeficientes = a cuenta de los documentos al céntimo.

**0700** (CONT_PPAL, 13 + 6 = 1,19): ámbito 5 al corte 4.819.905,62 × 1,19 = 5.735.687,76; documentos
5.735.688,05; producido 5.735.688,13. Cuadran los tres. **0678** (ningún contrato con coeficientes:
PEC): ámbito 5 9.295.460,68, documentos 9.277.388,20 (64.783,81 de recargos puestos en la propia
certificación, sin `coestr`), producido 8.918.738,67. **0680** 11.406.099 frente a 11.407.437.
Pendientes de cuadrar: 0696 (34,52 M€ de ámbito × coef. frente a 31,24 de documentos), 0702 y 0721:
el ámbito 5 va por delante de los documentos.

**De dónde sale el coeficiente** (ámbito 5 al corte; M€ sin coef. → con coef.):

| Estado de la partida | Partidas | Obras | Ámbito 5 | «ImpOri + coe» |
|---|---:|---:|---:|---:|
| CON_COEFICIENTES | 21.085 | 57 | 163,73 | 194,23 |
| SIN_COEFICIENTES (`coestr` vacío) | 91.093 | 264 | 510,71 | 510,71 |
| SIN_COEFICIENTES (`coestr` solo retenciones `RET5`/`RET10`/`RET5T`/`RETESP`) | 2.246 | 10 | 6,96 | 6,96 |
| SIN_CONTRATO (sin `ctride` propio; 335 y 0,59 M€ bajo un capítulo con contrato) | 730 | 13 + 37 | 4,15 | 4,15 |

(Última fase del ámbito 5 sin la regla «≠ 0» de R3; con ella, SIN_CONTRATO es 4,17 M€ en 49 obras.
Ningún `coestr` con un `COEF_*` desconocido: NO_RECONOCIDO hoy es 0.) Contratos con `coestr`: 164 de 980 (la pestaña rellena: el
resto no lleva coeficientes, son PEC). **Composición, contrastada con los documentos** (a cuenta +
coeficientes / a cuenta): la baja (`COEF_DESADJ`) va en cascada sobre GG + BI en los 8 contratos que la
llevan (0246 1,038; 0247 0,961838; 0252 1,06624; 0327 0,7735; 0660 0,96685…, al millonésimo); los
«otros» (`COEF_RECCC`, `COEF_RECSYS`) también: la 0316 certifica BI 23 sobre el PEM y CC 1,5 + SyS 3,5
sobre el PEM × 1,23 → 1,2915. En los 11 contratos, ámbito 5 sin coef. = a cuenta al euro. Excepción:
la 0391 declara CC 1 % y no lo certifica (0,70 M€). Detalle en §8.4 del informe.

**Cuadre con los documentos por obra** (R3 con «total ≠ 0»; M€, ámbito × coef. frente a documentos
a cuenta + coeficientes): CUADRA 273 obras, 640,50 / 640,36; AMBITO_POR_ENCIMA 26, 128,64 / 118,48;
AMBITO_POR_DEBAJO 11, 23,55 / 37,84; SOLO_AMBITO 9, 4,59; SOLO_DOCUMENTOS 1, 0,92. **Total 797,27 /
797,60.** Con la última fase sin más (D3 b), 28 obras cerradas tienen el ámbito 5 a 0 en su última fase
y el certificado de ámbito cae a 716,05 (33 obras «por debajo», 109 M€ de documentos).

**Fuera de coeficiente** (R14, frente al mayoritario; certificado con coef., M€): DENTRO 788,20 (307
obras, 668 contratos; de ellos 9,04 en contratos con nombre de orden de cambio o modificado);
FUERA_COEF_DISTINTO 3,19 (3 obras, 10 contratos); FUERA_SIN_COEF 1,52 (13, 21); FUERA_CON_COEF 0,19
(4, 5); SIN_CONTRATO 4,17 (49). Obras con 1 coeficiente 299, con 2 18, con 3 2.

**Universo** (D9): **346 obras**: 281 con producción y certificado, 39 solo certificado, 26 solo
producción (una con documentos y sin ámbito 5). Hoy el contraste de F-040 cubre 21. **Ventana**: la pasada por la venta REAL de `mart` tarda
~55 s y la del ámbito 5 con el corte ~60-95 s; el contraste entero, ~3 min de día (riesgo 3).

**F-175 (D7)**: la caja de F-150 reaplica el coeficiente a la venta (+8,32 M€ de cobro pendiente, +14,24
M€ de hueco). Juan lo confirma: «la venta, siempre Importe Origen». Se cita, no se arregla aquí.

## 7. Riesgos y alternativas descartadas

1. **Una regla publicada cambia.** `R-VENTA-COEFICIENTES` hoy prohíbe mezclar «con» y «sin»
   coeficientes; R26 la precisa: la venta ya va en PEC y lo que se le compara es `certificado_origen`.
2. **El ámbito 5 no siempre cuadra con los documentos** (37 obras fuera del 2 %, 152 M€ de ámbito).
   Se publica `cuadre_documentos` por contrato y por obra en vez de corregir nada: quien lea
   `pendiente_certificar` de una obra AMBITO_POR_* sabe que el ámbito y los papeles no van a la par.
3. **Ventana nocturna**: +3-4 min con la noche ya pasada de las 05:00. T11 mide con `EXPLAIN (ANALYZE)`
   antes de desplegar; si pasa de 4 min, PARAR y volver a proponer.
4. **La composición** (GG + BI sumados, otros y baja en cascada) sale de una captura (0676-B) y de los
   documentos de 11 contratos (§6), no de un manual de Sigrid. Un contrato futuro con otra mezcla lo
   delata `cuadre_documentos`; un código `COEF_*` nuevo, NO_RECONOCIDO (falla cerrado).
5. **Descartados**: el coeficiente en la producción (versión anterior: Juan, «la venta ya se carga en
   PEC»); el master (Juan: «no tiene nada que ver con los master»); el ámbito 13 (incompleto, 43 obras,
   y redundante con «ImpOri + coe»); el ámbito 14 (Juan: descartarlo); repartir la producción sin
   contrato (sería inventar).

## 8. Despliegue (MANUAL, humano; vuelta atrás: la imagen anterior)

0. Antes, en solo lectura: recuentos y sumas de `ventas.certificaciones` y `ventas.facturas`.
1. Imagen nueva; `build-ventas` puntual o la nocturna; `apply-grants` (sin cambios de permisos).
2. R28: `ventas.v_cobertura_contraste` y `ventas.v_cobertura_coeficientes` frente a §6, la 0676-B
   (fase 0, consulta de T11) y el tiempo del sub-paso en `_meta.etl_runs`.
3. Las cifras de 0 no cambian (F-040 intacta). `publicar-diccionario` con la imagen; reiniciar `mcp-bbdd`.

## 9. Decisiones

**N** = nueva o cambiada en esta versión.

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Cómo se hacen comparables (N) | (a) el coeficiente va en la CERTIFICACIÓN: ámbito 5 × coeficiente del contrato de cada partida («ImpOri + coe»), y la producción tal cual («Importe Origen»); (b) partida a partida sobre la producción (versión anterior; Juan lo descarta) | (a) | (a) (OK del humano 2026-12-10) |
| D2 · Qué es lo certificado (N; Juan no entendió la pregunta, el líder se la reformula) | (a) la cifra del contraste es «ImpOri + coe» del ámbito 5 al corte, y los documentos (a cuenta + recargos de clase 0, `RETESP` aparte) van al lado como cuadre (R11); (b) los documentos como cifra del contraste, por contrato; (c) `base` (neta de `RETESP`, 14,18 M€ menos) | (a) | (a), confirmada por Control de Costes 2026-12-10 (la certificación va sin retenciones ni IVA; con `RETESP`, base / 0,95: los documentos son base + `RETESP`) |
| D3 · Corte temporal (N) | (a) el ámbito 5 en su última fase con total ≠ 0 y la producción al último cierre REAL, con los dos meses publicados; (b) la última fase sin más (28 obras cerradas a 0); (c) los documentos hasta el mes del último cierre | (a) | (a) (OK del humano 2026-12-10) |
| D4 · Qué es «fuera de coeficiente» (N) | (a) por contrato frente al coeficiente MAYORITARIO de la obra (R14), con la pista del nombre solo informativa; (b) frente al contrato de más certificado; (c) por el nombre del contrato | (a) | (a) (OK del humano 2026-12-10) |
| D5 · Contrato principal (N) | (a) no hace falta: cada partida lleva el coeficiente de SU contrato y la referencia de «fuera» es el mayoritario; la pregunta a Juan queda informativa; (b) publicar `es_principal` (el de más certificado) | (a) | (a) (OK del humano 2026-12-10) |
| D6 · `ventas.v_contraste_certificado_obra` (F-040) | (a) no se toca; su ficha avisa y remite a `contraste_obra`; se retira con F-175; (b) se elimina ya; (c) se redefine sobre `contraste_obra` | (a) | (a) (OK del humano 2026-12-10) |
| D7 · El coeficiente que la caja reaplica a la venta | (a) F-175 (ya en `todo`); (b) dentro de F-160 | (a) | (a) (OK del humano 2026-12-10) |
| D8 · El ámbito 5 por partida (N) | (a) F-160 publica solo su a origen al corte, para el contraste; la serie mensual y su cuadre por documento siguen en F-076; (b) F-160 publica también la serie | (a) | (a) (OK del humano 2026-12-10) |
| D9 · Universo | (a) obras con venta REAL ∪ con ámbito 5 al corte ∪ con certificaciones que cuentan; (b) además las que solo tienen facturas | (a) | (a) (OK del humano 2026-12-10) |
| D10 · Cuándo arranca el implementer (N) | (a) ya: D1 y D4 tienen criterio escrito, y D2 y las dos preguntas de Pablo (PEM siempre, contrato principal) no cambian el SQL; (b) con la respuesta a D2 | (a) | (a) (OK del humano 2026-12-10) |
| D11 · De dónde sale el coeficiente de la partida (N) | (a) del `ctride` PROPIO de la partida (la columna «Cto.»), sin herencia (0,59 M€ en partidas sin contrato bajo un capítulo con él); (b) heredado del capítulo | (a) | (a) (OK del humano 2026-12-10) |
| D12 · `coestr` con solo códigos de retención (N; 41 contratos, 10 obras, 6,96 M€) | (a) coeficiente 1: una retención no es coeficiente (N10 de F-150); (b) NO_RECONOCIDO, fuera del contraste | (a) | (a) (OK del humano 2026-12-10) |
| D13 · PEM o PEC (N) | (a) por contrato: PEM si su `coestr` trae coeficientes (Juan); (b) por los recargos de sus certificaciones (versión anterior: la 0678 los pone en la certificación sin `coestr`) | (a) | (a) (OK del humano 2026-12-10) |
| D14 · Cómo se componen los coeficientes (N) | (a) GG + BI sumados; otros (CC, SyS) y baja en cascada: lo que certifican los documentos; (b) todo sumado salvo la baja, como `coeficiente_contrato` de F-150 (la 0316 a 1,28 en vez de 1,2915) | (a) | (a) (OK del humano 2026-12-10) |
| D15 · Qué es lo facturado (N; H2 de la review, pasada 1) | (a) Σ (`base` + `retencion_retesp`): sin retenciones, como los documentos (D2) y el cierre de Control de Costes (Σ base ÷ 0,95); (b) la `base`, neta del RETESP, y las fichas avisan de que `certificado_sin_facturar` incluye el RETESP (0702: 235.500,98) | (a) | (a) (OK del humano 2026-12-10) |
