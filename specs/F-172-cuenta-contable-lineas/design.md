<!-- specs/F-172-cuenta-contable-lineas/design.md -->
# F-172 · Diseño · La cuenta contable de cada línea de albarán y de factura de compra

**Rigor: `estandar`.** No cumple ningún disparador de `critico` (`CHECKPOINTS.md`, «Niveles de
rigor»): no calcula ni mueve dinero (publica un atributo que Sigrid ya guarda), no escribe fuera del
datamart, no cambia permisos (R18: ni un `GRANT` ni un esquema nuevo) y el cambio de contrato es
ADITIVO (tres columnas al final, como F-067 y F-128, ambas de una tabla en producción; F-128 fue
`estandar`). El dato sensible —el nombre de las cuentas restringidas que llevan 1.817 líneas— se trata con el criterio ya
aprobado en F-135 (D1), no con uno nuevo. **Si el humano eligiera D1-(b)** (publicar esos nombres sin
máscara al perfil restringido) cambiaría lo que ve un perfil de seguridad: pasaría a `critico`
(disparador 3).

## 1. Lo medido (Azure, `sigrid_dm`, 2026-11-27, solo lectura con `filas_solo_lectura`)

| Medida | Albaranes (`dcapro`) | Facturas (`dcfpro`) |
|---|---:|---:|
| Líneas con cabecera (= filas de `compras.*_lineas` hoy) | 1.189.718 | 1.118.283 |
| Sin cuenta (`cueide` 0) | 10.454 (0,9 %) | 317 |
| Con cuenta que no resuelve en `raw.con` | 0 | 0 |
| Cuenta que no es auxiliar (`con.tip <> 17`) | 0 | 0 |
| Grupo 6 | 1.179.170 (99,1 %) | 240.564 (21,5 %) |
| En una CR (649 y 461) | 139 (8 cuentas) | 1.678 (15 cuentas) |
| Con cuenta analítica (`caaide`, todas `tip` 19) | 1.185.553 | 1.111.348 |

- **La de la línea no es la de cabecera**: coinciden en 301 de 1.189.718 líneas de albarán. La de
  cabecera es la del proveedor (4000 177.249, 4100 116.032, 4140 22.512...).
- **La factura de albarán lleva la cuenta PUENTE**: de las 873.494 líneas de factura con origen
  albarán (`docoritip = 14`), 871.691 van a un 4xx (4009 449.670, 4109 349.214, 4149 73.728) y la
  línea de albarán de la que vienen está en el grupo 6 en 871.604. Las directas (`docoritip` 0) son
  grupo 6 en 207.327 de 213.047, y las de contrato (44) en 31.431 de 31.455. Es el asiento de Sigrid:
  el albarán carga el gasto contra «facturas pendientes de recibir» y la factura cancela ese puente.
- La cuenta es de la MISMA empresa que el documento en las 1.179.264 líneas de albarán con cuenta
  (0 cruces). El código tiene siempre 10 dígitos; `con.res` llega a 96 caracteres.
- Las 1.678 líneas de factura en CR casan con cuentas que `contabilidad.plan_cuentas` YA enmascara
  (`restringida = TRUE` en las 1.678).
- **Filtro de Antonio** (`compras.albaranes`, `estado_codigo IN ('CON','FAC')`, `fecha_documento`
  01-01 a 30-09-2026): 30.000 albaranes, 133.018 líneas, 0 sin cuenta, 133.012 grupo 6, 6 grupo 2.
  **Facturas con `fecha_factura` en la misma ventana**: 13.532 facturas, 98.387 líneas, 52 sin
  cuenta; grupo 6 solo 9.265 (9.212 directas), 4xx 88.901 (88.798 de albarán).
- Objetos que leen estas tablas (catálogo): `compras.v_control_forma_pago`, `v_pbi_albaranes_sin_facturar`,
  `v_pbi_contrato_consumo`, `v_pbi_partida_coste`, `v_pbi_proveedor_obra` y `postventa.v_coste_obra`.
  Todos nombran sus columnas: ninguno usa `SELECT *` sobre ellas.

## 2. Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `etl_sigrid/infrastructure/postgres/sql/compras/01_documentos.sql` | Bloques `albaran_lineas` y `factura_lineas`: las tres columnas al final y el `LEFT JOIN` de R3 entre el `FROM` y el `WHERE EXISTS`; nota «F-172» en la cabecera del fichero, debajo de la de F-153 |
| `etl_sigrid/infrastructure/postgres/sql/compras/02_fact_linea.sql` | Las tres columnas al final de cada rama (R9); nota en la cabecera |
| `config/diccionario/compras.yaml` | Fichas de `albaran_lineas`, `factura_lineas` y `fact_compras_linea` (R12-R15); `albaranes.cuenta_contable` (R16); una `ejemplos_preguntas` en `albaran_lineas` |
| `config/diccionario/00_global.yaml` | `version` + 1 y su entrada de historia (R17) |
| `tests/test_f067_sql.py` | R17 y R18 de F-067 fijan HOY el final exacto y el `FROM` exacto de las líneas: pasan a exigir que las tres de F-067 vayan detrás de las de siempre y que el universo sea el `WHERE EXISTS` de siempre, admitiendo el `LEFT JOIN` de F-172 (el invariante lo hereda `test_f172_sql.py`) |
| `docs/ARCHITECTURE.md` | Un punto en la sección de `compras` (junto al de F-128): cabecera frente a línea y la cuenta puente (R19) |
| `CLAUDE.md` | Media frase en el mapa, en la parte de `compras/` (R19) |
| `progress/current.md` | Lo de siempre (spec escrita, decisiones, MANUAL) |
| `azure-apps/datamart_seg_anual.md` | Sección «La cuenta contable de cada línea (F-172, …)» (R20), commit aparte |

## 3. Ficheros a crear

- `tests/test_f172_sql.py` — sobre el TEXTO del SQL (sin BBDD), como `test_f128_sql.py`.
- `tests/test_f172_diccionario.py` — sobre los YAML, `ARCHITECTURE.md`, `CLAUDE.md` y, si está al
  lado, `azure-apps` (`skip` si no), como `test_f128_diccionario.py`.

## 4. Ficheros que NO se tocan

- `compras/01_documentos.sql`, bloques `albaranes`, `facturas`, `contratos`, `contrato_lineas` y
  los recargos: la cabecera ya publica su cuenta (F-128) y el contrato queda fuera (D3).
- `compras/03_views.sql`, `06_pago_factura.sql`, `15_alarmas_liquidatoria.sql`,
  `tesoreria/09_albaranes_pendientes.sql`, `postventa/08_coste_obra.sql`: leen las líneas por nombre
  de columna y no necesitan la cuenta. Ninguna `v_pbi_` cambia.
- `etl_sigrid/domain/restriccion_personal.py`: se IMPORTA (R4), no se cambia.
- `grants.py`, `config/settings.py`, `infra/sql/02_roles.sql` (R18), `config/tables_sigrid.yaml`
  (`cueide` ya se ingiere: no está en `exclude_columns`), `build_compras_step.py` (no hay fichero ni
  sub-paso nuevo) y todo `contabilidad`.

## 5. SQL (capa `compras`, `build_compras`, sin fichero nuevo)

En las dos tablas de líneas, el bloque queda así (factura igual, con `raw.dcfpro` y `raw.dcf f`):

```sql
    NULLIF(l.dncproide, 0)                  AS necesidad_linea_id,
    -- F-172: la cuenta de la LÍNEA, AL FINAL (no es la de cabecera).
    NULLIF(l.cueide, 0)                     AS cuenta_linea_id,
    cue.cod                                 AS codigo_cuenta_linea,
    CASE WHEN cue.cod ~ '^(640|641|642|643|644|645|649|465|466|476|460|461|544|4753)'
         THEN '(cuenta restringida)' ELSE cue.res END AS nombre_cuenta_linea
FROM raw.dcapro l
LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0)
WHERE EXISTS (SELECT 1 FROM raw.dca a WHERE a.ide = l.docide);
```

- La regex y el texto son `REGEX_CUENTA_RESTRINGIDA` y `TEXTO_CUENTA_ENMASCARADA`, escritos tal cual
  como en `04_plan_cuentas_general.sql` (R4 de F-135): el test los compara con el dominio. Con
  `cue.cod` NULL el `CASE` da `cue.res`, que también es NULL (R5): no hay nombre que filtrar.
- **El grano lo protege la clave**: `raw.con.ide` es la clave de su ingesta (`id_column: ide`, la
  superclase de Sigrid) y la unión es `LEFT`; además el `ADD PRIMARY KEY (linea_id)` de siempre hace fallar el build si una línea
  saliera dos veces. Coste: dos uniones por clave sobre ~2,3 M de filas, las mismas que ya hace la
  cabecera de F-128 sobre `dca`/`dcf`.
- Sin índice nuevo: Antonio filtra por la cabecera (`albaranes.estado_codigo`, `fecha_documento`) y
  agrupa por cuenta; un índice por `cuenta_linea_id` no lo acelera y alarga la nocturna.
- `02_fact_linea.sql`: rama ALBARAN `l.cuenta_linea_id, l.codigo_cuenta_linea,
  l.nombre_cuenta_linea`; rama FACTURA lo mismo de `compras.factura_lineas`; rama CONTRATO
  `NULL::INTEGER, NULL::VARCHAR, NULL::VARCHAR` con los alias (el tipo exacto, el de `raw`: el
  implementer lo copia de `cueide`, `con.cod` y `con.res` para que el `UNION ALL` no promocione).
  En la rama ALBARAN, el `LEFT JOIN raw.con obr_con` de siempre no cambia.
- Comentario de cabecera de `01_documentos.sql`: «F-172 (2026-11-27) · LA CUENTA DE LA LÍNEA» con
  las cifras de §1 en tres o cuatro líneas: cabecera ≠ línea, la cuenta puente, la máscara.

## 6. El diccionario (`config/diccionario/compras.yaml`)

Columnas en las tres fichas (los textos, resumidos; las cifras, las de §1 con su fecha):

- `cuenta_linea_id` — «La cuenta contable de la LÍNEA (`dcapro.cueide` / `dcfpro.cueide`): el `ide`
  de la cuenta auxiliar del plan. Es por donde se agrupa: el código se repite en cada empresa».
  `agregacion: no_sumable`; `nulo_significa`: la línea no lleva cuenta (0,9 % de las de albarán).
- `codigo_cuenta_linea` — el número de la cuenta (10 dígitos). **NO es `compras.albaranes.cuenta_contable`**,
  que es la de CABECERA, la del proveedor (400, 410, 414): coinciden en el 0,03 %. Grupo 6 = el
  primer dígito. Único solo dentro de la empresa (R-CODIGO-POR-EMPRESA); la empresa de la línea, la
  de su obra (`maestro.obras.empresa_id`): la cuenta es de la empresa del documento (medido).
- `nombre_cuenta_linea` — `con.res`; en las cuentas restringidas de personal (649, 461...: 139 líneas
  de albarán y 1.678 de factura) vale «(cuenta restringida)», como en `contabilidad.plan_cuentas`:
  el código queda para poder agrupar.
- En `factura_lineas` y en la rama FACTURA de `fact_compras_linea`, el aviso de R14 en el
  `significado` de `codigo_cuenta_linea` y en la descripción de la ficha: «la línea facturada desde
  un albarán lleva la cuenta PUENTE del proveedor (4009, 4109, 4149); su cuenta de gasto es la de la
  línea del albarán (`albaran_linea_id`). Sumar el grupo 6 de las facturas no da el gasto».
- En `fact_compras_linea`: en CONTRATO las tres son NULL «porque el contrato no se contabiliza»
  (D3). Sin cambio de grano ni de clave.
- `albaranes.cuenta_contable` (R16): «la cuenta de CABECERA, la del proveedor; la de gasto es la de
  cada línea, `albaran_lineas.codigo_cuenta_linea`».
- `ejemplos_preguntas` de `albaran_lineas`: «Albaranes contabilizados o facturados de 2026 por cuenta
  del grupo 6» en TERCERA posición: las dos primeras son las que enrutan y entran en el presupuesto
  de `tests/test_f147_presupuesto_contexto.py`, que así no se mueve.
- Las fichas no llevan ningún nombre ni código completo de cuenta: solo prefijos de grupo (3 o 4
  dígitos). Un nombre de una CR en el YAML sería justo lo que la máscara protege.
- **Sin regla dura nueva**: cada regla se sirve en todas las conversaciones y cuesta presupuesto
  (F-147); la trampa de la cuenta puente solo la necesita quien lee estas tres fichas, y ahí está.
- `00_global.yaml`: `version` = la de `main` + 1 (hoy 84; F-171 también puede subirla: el test es el
  de F-128, «≥ main + 1 antes del merge, ≥ main después»).

## 7. Tests (sin red ni BBDD)

`tests/test_f172_sql.py`, sobre el texto con el ayudante `_bloque`/`_alias_del_select` de
`test_f067_sql.py` (o el suyo propio, igual):

- R1/R2/R7: los alias del `SELECT` de cada tabla son EXACTAMENTE las 16 de siempre + las 3 de F-067
  + las 3 de F-172, en ese orden.
- R3/R6: desde el `FROM`, el bloque es exactamente `FROM raw.dcapro l LEFT JOIN raw.con cue ON
  cue.ide = NULLIF(l.cueide, 0) WHERE EXISTS (...)` (y su gemelo de factura), y siguen el
  `ADD PRIMARY KEY (linea_id)` y los índices de siempre.
- R4: la regex y el literal del `CASE` son `REGEX_CUENTA_RESTRINGIDA` y `TEXTO_CUENTA_ENMASCARADA`
  importados del dominio; y un caso negativo fabricado (un `CASE` con 13 prefijos) falla.
- R5: `NULLIF(l.cueide, 0) AS cuenta_linea_id` literal en los dos bloques.
- R8: `caaide` no aparece en ninguna expresión de los bloques de líneas ni de `02_fact_linea.sql`.
- R9/R10/R11: en `02_fact_linea.sql`, cada rama termina en `codigo_contrato` + las tres; la rama
  FACTURA las lee de `l.` (no de `alb_l.`), la CONTRATO las da `NULL` con tipo; el número de
  `JOIN` de cada rama y el `UNION ALL` son los de antes.
- R18: `compras` está en `DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS` y ninguna de las tres tablas en
  `DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES`.

`tests/test_f172_diccionario.py`: R12-R17 (las tres columnas con ficha en las tres tablas, las
frases que no pueden faltar —«CABECERA», «PUENTE», `albaran_linea_id`, «(cuenta restringida)»,
`R-CODIGO-POR-EMPRESA`—, la versión), R19 (`ARCHITECTURE.md` y `CLAUDE.md` nombran
`codigo_cuenta_linea`) y R20 (`azure-apps`, con `skip` si no está al lado). La puerta de fichas de
`init.sh` y `test_f006_*` cubren el resto. Fase RED: `test_f172_sql.py` falla antes de T2 y
`test_f172_diccionario.py` antes de T4.

**Sin sandbox**: ejecutar `01_documentos.sql` entero pide una docena de tablas de `raw` y el
comportamiento es una unión por clave; lo que un sandbox añadiría (recuento y máscara reales) lo
dan R21 y R22 sobre la base de verdad.

## 8. Frontera

**¿Cruza la frontera del proyecto? Sí.** Cambia el contrato que consumen Power BI y `mcp-bbdd`: tres
columnas nuevas AL FINAL de `compras.albaran_lineas`, `compras.factura_lineas` y
`compras.fact_compras_linea`. Ninguna columna existente se mueve ni se renombra; `mcp-bbdd` no
cambia (`compras` ya está en su lista blanca), solo se reinicia tras publicar el diccionario. Se
actualiza `azure-apps/datamart_seg_anual.md` (protocolo de `CLAUDE.md`: `pull --rebase`, solo ese
documento, commit aparte, sin push). No toca `sigrid-api` (sin ingesta nueva), ni el servidor del
Postgres compartido, ni el ACR.

**Límite de microservicio**: dentro. Es publicar un campo de Sigrid que ya se copia, en el esquema
que ya lo modela. El listado de Antonio (133.018 líneas) no es trabajo del ETL: el MCP limita las
filas por respuesta, así que el líder le ofrecerá el agregado por cuenta o la salida por Power BI.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Nombre de las cuentas restringidas (649 y 461: 8 cuentas en albaranes y 15 en facturas, 1.817 líneas) | (a) enmascarar el nombre con el criterio de F-135 (código e id visibles); (b) publicarlo tal cual; (c) no publicar ni el código de esas líneas | (a): es lo que ya ve el estándar en `contabilidad.plan_cuentas`; (b) se lo daría al perfil restringido, que no lee `contabilidad` | |
| D2 Cuenta analítica de la línea (`caaide`) | (a) fuera; (b) solo el id, como `cuenta_analitica_cabecera_id` de F-128; (c) id, código y nombre | (a): Antonio no la pide; la analítica es de `contabilidad` (F-127), que el restringido no ve, y entre esas cuentas están las de contrapartida de recursos (personas, F-127 C3); el id solo no le sirve a nadie | |
| D3 Alcance en `fact_compras_linea` y contratos | (a) las tres columnas en ALBARAN y FACTURA, NULL en CONTRATO; (b) no tocar `fact_compras_linea`; (c) (a) más `contrato_lineas` y la rama CONTRATO (`ctrpro.cueide`: 97,5 % grupo 6) | (a): es «la tabla a la que hay que ir» y el humano la nombró; el contrato no se contabiliza y su cuenta es solo la propuesta para sus albaranes | |
| D4 La cuenta de gasto de la factura de albarán | (a) publicar la de la línea tal cual y avisar en la ficha de la cuenta puente; (b) además tres columnas derivadas con la cuenta del albarán de origen | (a): (b) inventa una regla (1.583 líneas de factura de albarán ya llevan el grupo 6) y duplica el gasto que ya está en `albaran_lineas` | |
| D5 Nombres de las columnas | (a) `cuenta_linea_id`, `codigo_cuenta_linea`, `nombre_cuenta_linea`; (b) `cuenta_id`, `cuenta_contable`, `cuenta_contable_nombre`, como recargos y vencimientos | (a): con (b), `albaranes JOIN albaran_lineas` da dos `cuenta_contable` con distinto significado | |
| D6 Rigor | (a) `estandar`; (b) `critico` | (a), salvo D1-(b): entonces (b) | |
