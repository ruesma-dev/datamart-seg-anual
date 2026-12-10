<!-- specs/F-160-ventas-contraste-fase2/design.md -->
# F-160 · Diseño · Contraste producido / certificado / facturado de todas las obras

**Rigor: `estandar`** (el de `harness/features.json`). Ningún disparador de `critico` de
`CHECKPOINTS.md`: publica cifras de solo lectura, no factura, paga ni contabiliza nada (1); no da
permisos ni toca datos personales (3; R17); no cambia ningún objeto publicado que lean otros, solo
añade tres y la ficha de uno (4; D6); no toca puertas (5). La escritura nocturna es la de siempre, en
el esquema propio `ventas` (2).

Cifras: spec-author, Azure en solo lectura (`filas_solo_lectura` con `_bootstrap_done`), 2026-12-10
entre las 09:00 y las 10:30 UTC, lote `20261210T000023Z-f66bc7`. Detalle: `progress/spec_F-160.md`.

## 1. Encaje, límite y frontera

Cabe en este ETL: es el lado de ingresos que F-040 dejó a medias, con lo que ya hay en `raw`, `mart`,
`tesoreria` y `ventas`. Sin ingesta nueva, sin `sigrid-api`, sin permisos (el MCP lee `ventas` por
esquema). No es de `sigrid-api`, `albaranes` ni `partes`.

**Frontera: ¿cruza la frontera del proyecto? Sí, solo en lo publicado.** Tres objetos nuevos en
`ventas` que lee el MCP (`mcp-bbdd`): su lista blanca es por esquema y no cambia, pero hay que
reiniciarlo para que coja el diccionario. Documento del ecosistema: `azure-apps/datamart_seg_anual.md`
(`git pull --rebase` antes, commit aparte y local, sin `push`). Power BI no cambia.

## 2. Ficheros

**Crear**
- `etl_sigrid/domain/ventas_contraste.py`: el oráculo puro (§4).
- `etl_sigrid/infrastructure/postgres/sql/ventas/06c_contraste.sql`: las tres (§3).
- `tests/test_f160_dominio.py`, `test_f160_sql.py`, `test_f160_pipeline.py`,
  `test_f160_diccionario.py`, `test_f160_frontera.py` y `test_f160_sandbox.py` (salta sin
  `F160_SANDBOX_DSN`, patrón de `test_f040_sandbox.py`).

**Modificar**
- `sql/ventas/00_setup.sql`: `ventas.fn_clase_coeficiente` y `ventas.fn_pista_contrato` (R8, R9, R19).
- `sql/ventas/07_guardas.sql`: las tres guardas de R16.
- `etl_sigrid/application/steps/build_ventas_step.py`: el sub-paso `contraste` en `SUB_PASOS` y el
  docstring (R14).
- `config/diccionario/ventas.yaml` (tres fichas y el aviso de R20) y `00_global.yaml` (R21, `version`).
- Tests que fijan listas o recuentos (sub-pasos de `build_ventas` en `test_f040_pipeline`, inventario
  de F-006, presupuesto de F-147): solo la lista o el recuento, con su motivo.
- `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa, línea de `ventas/`), `azure-apps/datamart_seg_anual.md`.

**NO se tocan**: `sql/tesoreria/` (el coeficiente de F-150 es D7, otra feature), `sql/stg/` y
`sql/mart/` (los ámbitos 5 y 13 son de F-076, D8), `ventas/03_certificaciones.sql`,
`ventas/05_vistas.sql` (D6), `ventas/06b_retencion_cliente.sql`, `config/tables_sigrid.yaml`,
`grants.py` y `infra/sql/02_roles.sql`. R18 lo vigila.

## 3. SQL: `sql/ventas/06c_contraste.sql`

Mismo patrón que `06b_retencion_cliente.sql`: lee `mart` y `tesoreria` de la MISMA noche por POSICIÓN
en `run-all` (`build_mart` y `build_tesoreria` corren antes), sin declararlos en `depends_on`: un fallo
de esas capas no debe dejar sin construir `ventas`. Si fallan, se leen sus tablas de la noche anterior;
si no existen, la guarda de entrada (R15) para el sub-paso con su nombre antes de borrar nada. Son
TABLAS: `mart.fact_seguimiento_mensual` se vacía y se llena cada noche.

1. **Guarda de entrada** (`DO`, `to_regclass` de las tres fuentes).
2. `_con_prod` (temporal): por (obra, contrato) Σ `importe_mes` de la venta REAL de `mart`, contrato
   por `raw.obrparpar.ctride` (`NULLIF 0`), y por obra el último mes REAL (`mes_ultimo_cierre`). Una
   sola pasada por `mart` (medido: ~55 s, §6). `ANALYZE`.
3. `_con_cert` (temporal): por (obra, contrato) de `ventas.certificaciones` que `cuenta`: las cuatro
   sumas de R3, la del cierre (R4, une con el mes de `_con_prod`), el último mes certificado y la
   modalidad (R6: `bool_or` de `EXISTS` en `ventas.certificacion_recargos` con
   `codigo_recargo IN ('COEF_RECGG','COEF_RECBI')`).
4. `_con_fac` (temporal): Σ `base` de `ventas.facturas` por (obra, contrato) de las obras de 2 ∪ 3.
5. `ventas.contraste_contrato` (`DROP` + `CREATE AS`): `FULL JOIN` de 2 y 3 con `IS NOT DISTINCT FROM`
   en el contrato, `LEFT JOIN` de 4, de `tesoreria.condiciones_contrato_cliente` (coeficiente) y de
   `raw.obrctr` / `raw.con` (código y nombre). La principal (R7) con `row_number()` por obra ordenado
   por `certificado_origen DESC, contrato_id ASC NULLS LAST`; la clase con
   `ventas.fn_clase_coeficiente(es_principal, contrato_id IS NOT NULL, coef, coef_principal)`.
   Índice único `(obra_id, contrato_id) NULLS NOT DISTINCT` (precedente: `albaranes_pendientes_neto`).
6. `ventas.contraste_obra` (`DROP` + `CREATE AS`): `GROUP BY obra_id` de 5 (R11, R12). PK `obra_id`.
7. `ventas.v_cobertura_contraste` (`CREATE OR REPLACE VIEW`, R13).
8. `COMMENT ON` de las tres.

Tipos: importes `NUMERIC(18,2)`; `raw` en `double precision` se castea sin `ROUND` (lección de
`sandbox-tipos-raw-double`). Sin `ROUND` sobre `double`.

**Guardas en `07_guardas.sql`** (R16, R17): las tres igualdades de R16 con tolerancia 0,01 por obra y
el recuento de las que fallan en el `RAISE`; la guarda de columnas personales de F-040 ya recorre todo
`ventas` (R17 no cambia su lista).

## 4. Dominio: `etl_sigrid/domain/ventas_contraste.py`

Sin imports de infraestructura (R19). Es el oráculo que comparan los tests y la sandbox.

- `RECARGOS_PEM: tuple[str, ...] = ("COEF_RECGG", "COEF_RECBI")`
- `TOLERANCIA_COEFICIENTE: Decimal = Decimal("0.0005")`
- `CLASES_COEFICIENTE` (las seis de R8, en su orden) y `CLASES_FUERA` (las dos FUERA_*).
- `PISTAS_CONTRATO: tuple[tuple[str, str], ...]`: (clase, patrón regex) en el orden de R9.
- `modalidad_contrato(codigos_recargo: Iterable[str], tiene_certificaciones: bool) -> str` (R6).
- `modalidad_obra(modalidades: Iterable[str]) -> str` (R12).
- `contrato_principal(certificado: Mapping[int | None, Decimal]) -> int | None` (R7).
- `clase_coeficiente(es_principal: bool, tiene_contrato: bool, coef: Decimal | None,
  coef_principal: Decimal | None) -> str` (R8; con certificaciones en la obra).
- `pista_contrato(nombre: str | None) -> str | None` (R9).
- `cobertura(tiene_produccion: bool, tiene_certificado: bool) -> str` (R12).

## 5. Funciones SQL en `00_setup.sql`

`ventas.fn_clase_coeficiente(boolean, boolean, numeric, numeric) RETURNS text IMMUTABLE` y
`ventas.fn_pista_contrato(text) RETURNS text IMMUTABLE` (`upper` + `~` con los patrones del dominio,
en su orden). Mismo patrón que `ventas.fn_clase_recargo`: un único punto, copiado letra a letra del
dominio y comparado por test. Cambiar D4 tras la respuesta de Juan es tocar estas dos y el dominio.

## 6. Lo medido (resumen; detalle en `progress/spec_F-160.md`)

**Universo** (D9): 311 obras con certificaciones que cuentan (4.202, 783,42 M€ de `base`, 706
contratos), 307 con venta REAL, 275 con las dos: **343 obras**. Hoy el contraste de F-040 cubre 21.

| Cobertura | Obras | Producido | Certificado con coef. | Al cierre | Facturado | ±2 % |
|---|---:|---:|---:|---:|---:|---:|
| AMBOS, PEC | 220 | 568,12 | 572,56 | 571,33 | 581,11 | 131 |
| AMBOS, PEM | 55 | 217,12 | 216,92 | 216,94 | 213,64 | 33 |
| SOLO_CERTIFICADO | 36 | — | 8,11 | — | 8,90 | — |
| SOLO_PRODUCCION | 32 | 65,66 | — | — | 76,24 | — |

(M€; «±2 %»: obras con producido y certificado al cierre a menos del 2 % o de 1.000 €.) Las 32 solo
con producción facturan sin certificar (hitos, término 16 del glosario).

**D1, la producción ya lleva el coeficiente en las PEM.** Precio de la misma partida, fase 0, mediana
por obra, en las 41 obras PEM con ámbito 13: precio 7 / precio 13 = 1,000 en 39; precio 7 / precio 5
= coeficiente del contrato en 36 (1,19; 1,26 en la 0702; 1,238 en la 0676-B) y 1,000 en la 0678, 0680
y 0721. Precio del master 11 = precio 7 en las 11 obras miradas (5 PEM). En las PEC, precio 7 =
precio 5 en 17.360 de 18.089 partidas (23 obras recientes). La 0700:
producido 5.736 k€ = certificado con coeficientes 5.736 k€ = ámbito 13; ámbito 5 4.820 k€ (= /1,19).

**D2**: `base` = a cuenta + coeficientes − `RETESP` en 932 de 948 certificaciones con `RETESP`;
certificado con coeficientes 797,60 M€ frente a 783,42 de `base` (14,18 M€ de `RETESP`).

**D4, fuera de coeficiente.** Sigrid no lo marca: `obrcer` vacía, `obrctr.conrev`/`forrev`/`fecrevpre`
a 0 en los 980 contratos, `obrparpar.mesrevpre`/`codcoecal` vacíos; la base de `COEF_RECGG`/`RECBI`
iguala las líneas en 862/883 y 891/908 certificaciones (fuera de la base, 0,08 M€). Por contrato,
certificado con coeficientes según la clase de R8:

| Clase | Contratos | Obras | M€ |
|---|---:|---:|---:|
| PRINCIPAL | 311 | 311 | 715,59 |
| DENTRO | 35 | 22 | 24,08 |
| FUERA_COEF_DISTINTO | 10 | 3 | 3,19 |
| FUERA_SIN_COEF | 27 | 14 | 1,53 |
| NO_CLASIFICABLE | 325 | 109 | 53,13 |
| SIN_CONTRATO | 5 | 5 | 0,07 |

Por nombre (pista de R9, sobre `base`): órdenes de cambio / modificados 67 contratos y 9,17 M€,
contradictorios 9 y 2,54, «sin coeficientes» 6 y 0,39. Por partida (solo ámbito 13, 43 obras): 298
partidas en 28 obras con cociente 13/5 distinto del de su obra, 86 sin coeficiente. Revisión de
precios: ámbito 14 solo en la 0628 (1,36 M€) y la 0644 (10,85 M€), y una línea de `cerpro`.

**Por contrato**: 639 pares con producción y certificado (443 a ±2 %); producción sin contrato
75,59 M€ de 850,89. **Ventana**: la pasada por `mart` tarda ~55 s; las de `ventas`, < 1 s. La nocturna
del 10-12 acabó a las 05:11 UTC: el minuto se suma a un margen que ya no existe (riesgo 3).

**Hallazgo para F-150 (D7)**: en las 21 obras de la receta, `pendiente_con_coeficientes` de fuente
CONTRATO suma 50,34 M€ sobre 42,02 de pendiente (+8,32 M€ en 9 obras) y el hueco usa 155,56 M€ de
venta «con coeficientes» sobre 141,32 de producido (+14,24 M€). Si D1 se confirma, sobran.

## 7. Riesgos y alternativas descartadas

1. **D1 contradice una regla publicada.** `R-VENTA-COEFICIENTES` dice que no hay ejecutado con
   coeficientes y prohíbe restar la venta de lo «con coeficientes». Lo medido dice que, en las PEM, la
   venta real ya está a precio PEC; lo que va «con coeficientes» por segunda vez es el `importe_oficial`
   del master. R21 la corrige solo en lo que toca a `ventas`; la caja es D7.
2. **Criterio provisional (D4).** Aislado en dos funciones y el dominio (§5); las fichas lo dicen.
3. **Ventana nocturna**: +~1 min con la noche ya pasada de las 05:00. Alternativa descartada: vista en
   vez de tabla (60 s por consulta del MCP). T10 mide el sub-paso antes de desplegar.
4. **Contrato de la partida frente al de la certificación**: se cruzan por el mismo `ctride`; 75,59 M€
   de producción van sin contrato a la fila NULL y entran en `certificado_no_clasificable` si se
   certifican sin contrato. Descartado repartirlos: sería inventar.
5. **Descartado** leer los ámbitos 5/13 aquí (D8): el 13 está incompleto (43 obras, 173,04 M€ frente a
   200,68 de certificado con coeficientes) y su publicación por partida es F-076.

## 8. Despliegue (MANUAL, humano; vuelta atrás: la imagen anterior)

0. Antes, en solo lectura: recuentos y sumas de `ventas.certificaciones` y `ventas.facturas`.
1. Imagen nueva; `build-ventas` puntual o la nocturna; `apply-grants` (sin cambios de permisos).
2. R23: `SELECT cobertura, modalidad, ... FROM ventas.v_cobertura_contraste` frente a §6, y el tiempo
   del sub-paso en `_meta.etl_runs`.
3. Las cifras de 0 no cambian (F-040 intacta). `publicar-diccionario` con la imagen; reiniciar `mcp-bbdd`.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Contra qué producción se contrasta | (a) la venta REAL (ámbito 7) tal cual: en las PEM ya está a precio con coeficientes (§6); (b) la venta REAL × coeficiente del contrato, como F-150 (+~19 % en las PEM); (c) los ámbitos 13/5 de Sigrid | (a), a confirmar por Juan (P1) | |
| D2 · Qué es lo certificado | (a) a cuenta + coeficientes de clase 0, con el `RETESP` aparte; (b) `base` de cabecera (neta de `RETESP`, 14,18 M€ menos); (c) los ámbitos 5/13 | (a) | |
| D3 · Corte temporal | (a) a origen total y al mes del último cierre; `pendiente_certificar` sobre el del cierre; (b) solo a hoy | (a) | |
| D4 · Qué es «fuera de coeficiente» (provisional) | (a) por contrato frente al principal, por el coeficiente de `coestr`, con NO_CLASIFICABLE declarado y la pista del nombre solo informativa; (b) por el nombre del contrato; (c) por partida con el cociente 13/5 (43 obras) | (a) | |
| D5 · Contrato principal | (a) el de más certificado; (b) el que se llama «PRINCIPAL» (coinciden en 264 de 311) | (a) | |
| D6 · `ventas.v_contraste_certificado_obra` (F-040) | (a) no se toca; su ficha avisa y remite a `contraste_obra`; se retira con D7; (b) se elimina ya; (c) se redefine sobre `contraste_obra` | (a) | |
| D7 · El coeficiente doble de F-150 (+8,32 M€ de cobro pendiente, +14,24 M€ de hueco) | (a) feature nueva tras la respuesta a P1, fuera de F-160; (b) dentro de F-160 | (a) | |
| D8 · Ámbitos 5 y 13 (F-076) | (a) F-160 no los lee: los publica F-076 por partida con su cuadre; (b) F-160 publica su a origen por obra (+~60 s) | (a) | |
| D9 · Universo | (a) obras con certificación que cuenta ∪ con venta REAL (343); (b) además las que solo tienen facturas | (a) | |
| D10 · Cuándo arranca el implementer | (a) con la respuesta completa de Juan; (b) con la respuesta a P1 (D1), y D4 provisional y aislado; (c) ya | (b) | |
