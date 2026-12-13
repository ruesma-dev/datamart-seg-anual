<!-- specs/F-172-cuenta-contable-lineas/design.md -->
# F-172 · Diseño · La cuenta contable y la analítica de cada línea de contrato, albarán y factura

**Rigor: `critico`** (revisado el 2026-11-27 con D1 y D2 decididas; la spec original proponía
`estandar`). Disparador 3 de `CHECKPOINTS.md` («Seguridad: … datos personales»):
- `nombre_cuenta_analitica_linea` lleva, en las CP, el NOMBRE DEL TRABAJADOR (medido: los nombres de
  las CP más usadas en líneas son nombres y apellidos; F-167 midió que 758 de 853 CP llevan al menos
  su primer nombre). Se publica en `compras`, que leen el estándar, el restringido, el de postventa
  y el administrativo: la máscara de R4 es lo único que lo impide.
- Cambia lo que ve un perfil de seguridad: el restringido no lee `contabilidad` (F-146) y pasa a ver
  los nombres de las cuentas del plan y de la analítica de cada línea (enmascarados en CR y CP).
El cambio de contrato sigue siendo aditivo y no hay `GRANT` nuevo. Coste del nivel: campaña de
mutación exigida y cero supervivientes sin justificar, sobre todo en los dos `CASE` de la máscara.

## 1. Lo medido (Azure, `sigrid_dm`, 2026-11-27, solo lectura con `filas_solo_lectura`)

| Medida | Contratos (`ctrpro`) | Albaranes (`dcapro`) | Facturas (`dcfpro`) |
|---|---:|---:|---:|
| Líneas con cabecera (= filas de `compras.*_lineas` hoy) | 249.946 | 1.189.718 | 1.118.283 |
| Sin cuenta (`cueide` 0) | 6.250 | 10.454 | 317 |
| Grupo 6 | 243.696 | 1.179.170 (99,1 %) | 240.564 (21,5 %) |
| En una CR (649 y 461) | 0 | 139 (8 cuentas) | 1.678 (15 cuentas) |
| Con analítica (`caaide`; todas `tip` 19, 0 sin resolver) | 243.909 | 1.185.553 | 1.111.348 |
| Con analítica CP (criterio de F-127) | 5 (1 cuenta) | 3.159 (212) | 36.178 (474) |

- Ninguna cuenta ni analítica de línea deja de resolver en `raw.con`; ninguna cuenta es de otro
  `tip` que 17. La cuenta es de la empresa del documento (0 cruces en albaranes).
- **Cabecera ≠ línea**: coinciden en 301 de 1.189.718 líneas de albarán. La de cabecera es la del
  proveedor (4000, 4100, 4140).
- **La factura de albarán lleva la cuenta PUENTE**: de las 873.494 líneas de factura con origen
  albarán (`docoritip = 14`), 871.691 van a un 4xx (4009, 4109, 4149) y su línea de albarán está en
  el grupo 6 en 871.604. Directas: grupo 6 en 207.327 de 213.047; de contrato, 31.431 de 31.455.
- **D4, el enlace ya existe en `factura_lineas`**: `albaran_linea_id` está en las 873.494 y las
  873.494 casan con `albaran_lineas.linea_id` (0 huérfanas). `fact_compras_linea` NO lo publica.
- **D1, el nombre abierto ya existe para el total**: las 5.120 cuentas distintas de las líneas
  están en `contabilidad_restringida.plan_cuentas` (0 sin fila), que el login total lee y el
  restringido no (`has_schema_privilege`). De las 20.879 analíticas distintas, 1.473 no están en
  `contabilidad_restringida.mayor_analitico` (sin movimiento), pero las 20.879 están en
  `maestro.cuentas_analiticas` (todo `raw.caa`), **sin enmascarar y legible por el restringido**:
  es la fuga ya conocida de F-167 (§8, D7).
- Las CP del criterio de F-127 son 891 cuentas; un criterio «ancho» (todas las cuentas de los
  centros de las CP) daría 1.248 y enmascararía 75.173 líneas de factura en vez de 36.178: se
  descarta, porque esos centros incluyen cuentas que no son de personas.
- **Filtro de Antonio**: 30.000 albaranes, 133.018 líneas, 0 sin cuenta, 133.012 grupo 6, 6 grupo 2.
  Facturas con `fecha_factura` en la ventana: 13.532, 98.387 líneas, solo 9.265 del grupo 6.
- Leen estas tablas (catálogo): `compras.v_control_forma_pago`, `v_pbi_albaranes_sin_facturar`,
  `v_pbi_contrato_consumo`, `v_pbi_partida_coste`, `v_pbi_proveedor_obra` y
  `postventa.v_coste_obra`, todas por nombre de columna. Tipos en `raw`: `cueide`, `caaide`,
  `linoriide` son `integer`; `con.cod` y `con.res`, `character varying`.

## 2. Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `etl_sigrid/infrastructure/postgres/sql/compras/01_documentos.sql` | La tabla temporal de R5 antes de CONTRATOS; las seis columnas y sus tres `LEFT JOIN` en `contrato_lineas`, `albaran_lineas` y `factura_lineas`; nota «F-172» en la cabecera |
| `etl_sigrid/infrastructure/postgres/sql/compras/02_fact_linea.sql` | Las siete columnas al final de cada rama (R9); nota en la cabecera |
| `config/diccionario/compras.yaml` | Fichas de las cuatro tablas (R13-R16), `albaranes.cuenta_contable` (R17), una `ejemplos_preguntas` en 3.ª posición en `albaran_lineas` |
| `config/diccionario/00_global.yaml` | `version` + 1 y su historia (R18) |
| `tests/test_f067_sql.py` | R17/R18 de F-067 fijan hoy el final exacto y el `FROM` exacto de las tres tablas de líneas: pasan a prefijo + universo (`WHERE EXISTS` de siempre) y el invariante entero lo hereda `test_f172_sql.py` |
| `docs/ARCHITECTURE.md` | Un punto en `compras`, junto al de F-128 (R21) |
| `CLAUDE.md` | Media frase en el mapa de `compras/` (R21) |
| `azure-apps/datamart_seg_anual.md` | Sección F-172 (R22), commit aparte |

**Creados**: `tests/test_f172_sql.py` y `tests/test_f172_diccionario.py`.

## 3. Ficheros que NO se tocan

- `01_documentos.sql`: bloques `contratos`, `albaranes`, `facturas`, recargos y cuenta bancaria.
- `contabilidad/08_mayor_analitico.sql` y `10_...`: se COPIA su CTE `cp` (R5), no se cambia.
- `maestro/06_cuentas_analiticas.sql`: su máscara es F-167 (D7).
- `etl_sigrid/domain/restriccion_personal.py`: se importa (R3), no se cambia.
- `grants.py`, `config/settings.py`, `infra/sql/02_roles.sql`, `config/tables_sigrid.yaml` (`cueide`
  y `caaide` ya se ingieren), `build_compras_step.py` (ni fichero ni sub-paso nuevo), todo
  `contabilidad`, `03_views.sql`, `06_pago_factura.sql` y `postventa/08_coste_obra.sql`.

## 4. SQL (capa `compras`, `build_compras`, sin fichero nuevo)

**La tabla temporal**, antes de CONTRATOS (patrón de `_f168_fuentes` en `16_textos_linea.sql`: el
fichero va en una transacción). Su `SELECT` es la CTE `cp` de `08_mayor_analitico.sql` con
`cp_recurso`, `centros_cp` y `centro_cp`, copiada tal cual (lee `raw.res`, `raw.caa`, `raw.cen`,
`raw.con` y `raw.apa`, ya ingeridas):

```sql
CREATE TEMP TABLE _f172_cuentas_cp ON COMMIT DROP AS
WITH cp_recurso AS (...), centros_cp AS (...), centro_cp AS (...), cp AS (...)  -- = 08
SELECT cuenta_analitica_id FROM cp;
ALTER TABLE _f172_cuentas_cp ADD PRIMARY KEY (cuenta_analitica_id);
```

La clave primaria es la guarda de grano del `LEFT JOIN` (el `UNION` ya deduplica; si un cambio lo
rompiera, falla aquí y no multiplica líneas). Coste: un recorrido de `raw.apa` (722.704 filas),
el que ya hace dos veces `build_contabilidad`.

**Cada tabla de líneas** (albarán; factura y contrato igual, con su `raw` y su `EXISTS`):

```sql
    NULLIF(l.dncproide, 0)                  AS necesidad_linea_id,
    -- F-172: la cuenta y la analítica de la LÍNEA, AL FINAL (no son las de cabecera).
    NULLIF(l.cueide, 0)                     AS cuenta_linea_id,
    cue.cod                                 AS codigo_cuenta_linea,
    CASE WHEN cue.cod ~ '^(640|641|642|643|644|645|649|465|466|476|460|461|544|4753)'
         THEN '(cuenta restringida)' ELSE cue.res END AS nombre_cuenta_linea,
    NULLIF(l.caaide, 0)                     AS cuenta_analitica_linea_id,
    caa.cod                                 AS codigo_cuenta_analitica_linea,
    CASE WHEN cp.cuenta_analitica_id IS NOT NULL
         THEN '(cuenta restringida)' ELSE caa.res END AS nombre_cuenta_analitica_linea
FROM raw.dcapro l
LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0)
LEFT JOIN raw.con caa ON caa.ide = NULLIF(l.caaide, 0)
LEFT JOIN _f172_cuentas_cp cp ON cp.cuenta_analitica_id = NULLIF(l.caaide, 0)
WHERE EXISTS (SELECT 1 FROM raw.dca a WHERE a.ide = l.docide);
```

- Regex y texto: `REGEX_CUENTA_RESTRINGIDA` y `TEXTO_CUENTA_ENMASCARADA`, tal cual, como
  `contabilidad/04_plan_cuentas_general.sql` (R4 de F-135). Sin resolver, `cue.res`/`caa.res` son
  NULL: no hay nombre que filtrar (R6). Falla cerrado: una CP de una analítica sin fila en `raw.con`
  sigue marcada por id, y el nombre es NULL igualmente.
- Grano: `raw.con` por su clave de ingesta (`ide`) y la temporal por su PK, todo `LEFT`; y el
  `ADD PRIMARY KEY (linea_id)` de siempre hace fallar el build si una línea saliera dos veces.
- Sin índice nuevo: Antonio filtra por cabecera y agrupa por cuenta.

**`02_fact_linea.sql`**: tras `codigo_contrato`, en cada rama, las seis de su tabla (`l.`) y luego
`albaran_linea_id`: FACTURA `l.albaran_linea_id`; CONTRATO y ALBARAN `NULL::INTEGER`. Sin `JOIN`
nuevo (las tres tablas ya tienen las columnas). Tipos de las seis: los de `raw` (§1), para que el
`UNION ALL` no promocione.

## 5. El nombre abierto para el perfil total (D1), sin objetos nuevos

**Elegida**: nada nuevo. El total ya lee los dos nombres abiertos: el de la cuenta en
`contabilidad_restringida.plan_cuentas.nombre_cuenta` (`cuenta_id = cuenta_linea_id`, cobertura
100 % medida) y el de la analítica en `maestro.cuentas_analiticas.descripcion_cuenta`
(`cuenta_analitica_id = cuenta_analitica_linea_id`, 100 %). Las fichas dan las dos uniones.
**Descartadas**: (a) una tabla nueva en `compras_restringida` con los nombres abiertos (más un
objeto, su ficha, su guarda y otra copia de datos personales, para servir lo que el total ya lee);
(b) columnas abiertas en `compras` con permiso de columna (un `GRANT` por perfil: es la mecánica de
F-171 y toca `grants.py`); (c) `contabilidad_restringida.mayor_analitico` para la analítica (le
faltan 1.473 cuentas sin movimiento).
**Lo que depende de F-167 (D7)**: hoy `maestro.cuentas_analiticas` da el nombre de la CP a TODOS
los perfiles. Cuando F-167 lo enmascare, el nombre abierto de la CP pasará al esquema que ella
decida y esa feature tiene que actualizar la ficha de F-172 (el test de R12 lo hará fallar si la
columna `descripcion_cuenta` cambia).

## 6. El diccionario (`config/diccionario/compras.yaml`)

- Ids: «la cuenta (o la analítica) de la LÍNEA (`*.cueide` / `*.caaide`); se agrupa por el id: el
  código se repite en cada empresa» (`R-CODIGO-POR-EMPRESA`). `nulo_significa`: sin cuenta.
- `codigo_cuenta_linea`: **NO es `compras.albaranes.cuenta_contable`**, la de CABECERA, del
  proveedor (coinciden en el 0,03 %). Grupo 6 = primer dígito. La analítica: su código lleva el del
  centro de coste delante.
- Nombres: «(cuenta restringida)» en las CR de personal (F-135) y en las CP (F-127: el nombre es el
  del trabajador); el total lo lee abierto por §5.
- `factura_lineas` y la rama FACTURA de `fact_compras_linea`: el aviso de R15 con su unión, en la
  descripción de la ficha y en `codigo_cuenta_linea`: «sumar el grupo 6 de las facturas no da el
  gasto».
- `fact_compras_linea.albaran_linea_id` (nueva): la línea de albarán de origen de la factura, NULL
  en CONTRATO y ALBARAN; con `tipo_doc = 'ALBARAN'` y `linea_id` da su cuenta de gasto.
- `contrato_lineas`: la cuenta y la analítica PROPUESTAS para sus albaranes; el contrato no se
  contabiliza.
- `albaranes.cuenta_contable` (R17). `ejemplos_preguntas` de `albaran_lineas`: «Albaranes
  contabilizados o facturados de 2026 por cuenta del grupo 6», en 3.ª posición (fuera del
  presupuesto de `tests/test_f147_presupuesto_contexto.py`).
- Ningún nombre ni código completo de cuenta en el YAML: solo prefijos de grupo (R20).
- Sin regla dura nueva (cada regla se sirve en todas las conversaciones, F-147).
- `00_global.yaml`: `version` = la de `main` + 1 (hoy 84; F-171 también puede subirla: el test es el
  de F-128, «≥ main + 1 antes del merge, ≥ main después»).

## 7. Tests (sin red ni BBDD)

`tests/test_f172_sql.py`, sobre el texto, con los ayudantes de `test_f067_sql.py`:
- R1/R8: los alias de cada tabla son EXACTAMENTE los de siempre + los 3 de F-067 + los 6, en orden.
- R2/R7: desde el `FROM`, el bloque es exactamente los tres `LEFT JOIN` de §4 y el `WHERE EXISTS`
  de siempre; siguen el `ADD PRIMARY KEY (linea_id)` y los índices.
- R3/R4: los `CASE` llevan la regex y el texto del dominio; positivos fabricados (13 prefijos; otro
  texto) fallan.
- R5: la temporal existe ANTES de `contrato_lineas`, con `ON COMMIT DROP` y su PK, y su `SELECT`
  normalizado es igual a la CTE `cp` de `08_mayor_analitico.sql` (y a la de `10_...`).
- R6: `NULLIF(l.cueide, 0)` y `NULLIF(l.caaide, 0)` literales.
- R9-R11: cada rama de `02_fact_linea.sql` termina en `codigo_contrato` + las siete; FACTURA lee de
  `l.` (nunca de `alb_l.`), las otras dan `NULL` tipado; el número de `JOIN` por rama no cambia.
- R12: `contabilidad_restringida.plan_cuentas` publica `cuenta_id` y `nombre_cuenta` (SQL de `01`)
  y `maestro.cuentas_analiticas`, `cuenta_analitica_id` y `descripcion_cuenta` (SQL de `06`).
- R19: `compras` en `DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS`; ninguna tabla en las excluidas.
- R20: barrido de `specs/F-172-*`, los YAML, los tests y `progress/*F-172*` sin códigos de 10 dígitos
  de un prefijo CR ni el patrón `CP.` seguido de código.

`tests/test_f172_diccionario.py`: R13-R18, R21 y R22 (`azure-apps` con `skip` si no está al
lado). Fase RED: los dos ficheros fallan antes de T2 y T5. **Sin sandbox**: el comportamiento son
uniones por clave y dos `CASE`; lo real lo dan R23 y R24 sobre la base de verdad.

## 8. Frontera y límite

**¿Cruza la frontera del proyecto? Sí.** Cambia el contrato que consumen Power BI y `mcp-bbdd`:
seis columnas al final de `compras.contrato_lineas`, `albaran_lineas` y `factura_lineas`, y siete en
`fact_compras_linea`. Nada se mueve ni se renombra; `mcp-bbdd` no cambia (`compras` ya está en su
lista blanca), solo se reinicia tras publicar el diccionario. Se actualiza
`azure-apps/datamart_seg_anual.md` (`pull --rebase`, solo ese documento, commit aparte, sin push).
Sin ingesta nueva, sin tocar `sigrid-api`, el servidor del Postgres compartido ni el ACR.

**Límite de microservicio**: dentro. El listado de Antonio (133.018 líneas) no lo sirve el MCP de
una vez: el líder le ofrecerá el agregado por cuenta o Power BI.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Nombre de las cuentas restringidas (649 y 461) | (a) enmascarar el nombre (código e id visibles); (b) publicarlo tal cual; (c) no publicar ni el código | (a) | 2026-11-27, humano: «para total publicar abierto, para otros perfiles enmascarado». Enmascarado en `compras`; el total, abierto por §5 sin objetos ni `GRANT` nuevos |
| D2 Cuenta analítica de la línea (`caaide`) | (a) fuera; (b) solo el id; (c) id, código y nombre | (a) | 2026-11-27, humano: «(c)». Las CP llevan el nombre del trabajador: por D1, enmascaradas con el criterio de F-127 y abiertas para el total (§5) |
| D3 Alcance en `fact_compras_linea` y contratos | (a) ALBARAN y FACTURA, NULL en CONTRATO; (b) no tocar `fact_compras_linea`; (c) (a) más `contrato_lineas` y la rama CONTRATO | (a) | 2026-11-27, humano: «(c)», con la analítica del contrato |
| D4 La cuenta de gasto de la factura de albarán | (a) la de la línea tal cual, con aviso; (b) columnas derivadas con la del albarán | (a) | 2026-11-27, humano: «(a)» «pero que se pueda hacer la relación con la cuenta del albarán de origen»: `factura_lineas.albaran_linea_id` ya está (unión documentada y probada); `fact_compras_linea` gana `albaran_linea_id` al final |
| D5 Nombres de las columnas | (a) `cuenta_linea_id`, `codigo_cuenta_linea`, `nombre_cuenta_linea`; (b) `cuenta_id`, `cuenta_contable`, `cuenta_contable_nombre` | (a) | 2026-11-27, humano: «(a)»; la analítica, con el mismo patrón |
| D6 Rigor | (a) `estandar`; (b) `critico` | (a) | 2026-11-27, humano: «(a)», a revisar con D1 y D2. Revisado: `critico` (disparador 3, ver cabecera) |
| D7 (NUEVA) Mientras F-167 no se haga, `maestro.cuentas_analiticas` da el nombre de las CP a todos los perfiles, también los de las 474 CP de las líneas: la máscara de F-172 no lo impide | (a) F-172 tal cual y subir la prioridad de F-167 (hoy `pending`, 86); (b) meter en F-172 la máscara de `maestro.cuentas_analiticas` (alcance de F-167, cambia F-107 y su dónde-abierto); (c) no publicar en F-172 el nombre de la analítica hasta F-167 | (a): F-172 no empeora la fuga y deja la máscara hecha; F-167 es crítica y merece su spec | 2026-11-27, humano: «a». F-167 sube a prioridad 2, justo detrás de F-172 |
