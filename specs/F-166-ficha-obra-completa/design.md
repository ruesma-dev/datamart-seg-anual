<!-- specs/F-166-ficha-obra-completa/design.md -->
# F-166 · Diseño · La ficha de obra completa

**Rigor: `critico`.** Disparadores de `CHECKPOINTS.md`, «Niveles de rigor»:
- **3, seguridad / datos personales**: publica el NOMBRE de empleados y agentes (cinco cargos nuevos)
  y decide qué perfil lo ve (D2). Además, el código de esas personas (`con.cod`) es su número de
  afiliación a la Seguridad Social (109 de 119, medido): un `JOIN` de más lo publicaría en
  `maestro`, que lee el perfil restringido. Las guardas de R14 y R19 son lo único que lo impide.
- **4, contrato público**: cambia `maestro.obras` y `cierre.v_pbi_cierre_cabecera`, que leen el MCP
  (cinco perfiles) y Power BI. Aditivo (columnas al final), sin `GRANT` nuevo.
Coste: campaña de mutación exigida (Python: el dominio de R4-R5) y tabla MANUAL sobre los literales
y los `JOIN` del SQL, como F-172.

## 1. Lo medido (2026-12-10, solo lectura; detalle en `progress/spec_F-166.md`)

Dónde vive cada campo que pide Juan (todo en `raw.obr`, que ya se ingiere entero, salvo los
catálogos), y cuántas de las 928 fichas lo tienen:

| Pide | Campo | Fichas | Nota |
|---|---|---:|---|
| Delegación | `obr.delide` → `auxdel` | 35 | Todas de la empresa 1: MAD 29, AND 5, VALENCIA 1. 30 de las 183 EN CURSO; 0 antes de la 0672. `auxdel` NO se ingiere (3 filas) |
| Área (zona) | `obr.zonide` → `auxzon` | 1 | `auxzon` tiene **0 filas** en Sigrid: el 1 apunta a nada |
| División | `obr.divide` → `auxdiv` | 0 | `auxdiv` tiene **0 filas** |
| Es UTE | `obr.tipute` | 18 | 12 de la empresa 1 (`S-MOD-UTE-SIN-MARCA`) y 6 obras propias de UTE |
| Obra pública | `obr.tippub` | 47 | |
| Debe presentar documentación | `obr.tipdop` | 8 | |
| Agente comercial | `obr.ageide` → `con` tipo 7 | 486 | 30 agentes; 21 se llaman igual que un empleado y 20 tienen por código un número de afiliación: son personas |
| % incremento compra (K) y su marca | `obr.inccom`, `obr.incapl` | 0 y 0 | |
| Obra potencial | `obr.obrpotide` → `obr` | 27 | Las 27 de la misma empresa, código distinto (6 cifras); todas en obras CERRADAS |
| Usar fecha de tarifa ventas / compras | `obr.tarventip`, `obr.tarcomtip` | 0 y 0 | |
| Almacén / de alquiler | `obr.almide`, `obr.almmatide` → `con` tipo 2 | 674 y 0 | 671 almacenes distintos; nombre y código en `raw.con` |
| Delegado (+DATOS) | `conext` cod `25` (`valn` → `emp`) | 42 | 3 personas |
| Jefe de grupo | `conext` cod `20` | 43 | 11 personas |
| Jefe de administración | `conext` cod `5` | 44 | 2 personas |
| Administrativo de obra | `conext` cod `10` | 461 | 36 personas |
| Versión planificación informe | `conext` cod `15` | 127 | Ya publicada: `stg.version_master_vigente` (D7, F-165) |

- `defext` (no se ingiere; leído en Sigrid) da los rótulos del tipo 42 (obra): 25 «Delegado», 20
  «Jefe de grupo», 5 «Jefe Administracion», 10 «Administrativo de obra», 15 «Numero Versión
  Planificacion…». **Los mismos códigos `5` y `10` existen en el tipo 33** (recursos: «Recurso
  Asociado», «Franquicia Horas»): `conext` se filtra siempre por obra (R18).
- `conext` es único por (`conide`, `cod`) en las obras (0 repetidos). Las 590 filas de +DATOS
  resuelven en `raw.emp` y en `raw.con` tipo 43, de la MISMA empresa que la obra (0 cruces).
- **El código de persona es el número de afiliación**: formas `99/99999999/99` (49) y
  `99/9999999999` (48), 12 de 12 cifras y 10 de 6; ninguno contiene cifras del DNI.
- La 0723 (`1-0723`, una sola ficha): delegación 2 (MAD), agente comercial, almacén propio y los
  cuatro cargos; K, tarifas, UTE, pública y documentación a 0. Su fin previsto en Sigrid ya es
  13/04/**2027** (el correo decía 2026: lo corrigieron) y la cabecera publica 12/04/2027 (`obrctr`).
- `auxdel` en Sigrid: 18 columnas; las de personas (`empdelcod`…), `emails`, `dir` y cuenta de
  cotización, vacías en las 3 filas. `obr.arcmencon` (contraseña Menfis), vacía en las 928.
- Dependencias en Azure: de `maestro.obras` no depende ninguna vista; de la cabecera,
  `cierre.v_pbi_cierre_indirectos_detalle` y `cierre.v_pbi_cierre_resumen` (ya se recrean hoy).

## 2. Ficheros a crear

| Fichero | Qué |
|---|---|
| `etl_sigrid/infrastructure/postgres/sql/personal/07_obra_personas.sql` | La vista `personal.obra_personas` (§5.3) |
| `tests/test_f166_dominio.py` | R4, R5 |
| `tests/test_f166_sql.py` | R1, R2, R6-R20 (texto del SQL y del YAML de ingesta) |
| `tests/test_f166_diccionario.py` | R3, R21-R26 |

## 3. Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `config/tables_sigrid.yaml` | Entrada `auxdel` junto a `auxemp` (R1) |
| `etl_sigrid/domain/ficha_obra.py` | `CARGOS_CAMPO_EXTENDIDO`, `CARGOS_FICHA`, `cargo_de_campo_extendido` (R4, R5) |
| `etl_sigrid/infrastructure/postgres/sql/maestro/01_obras.sql` | Las 23 columnas al final y sus laterales (§5.1); nota F-166 en la cabecera |
| `etl_sigrid/infrastructure/postgres/sql/cierre/05_views_cabecera.sql` | Tres columnas al final y su lateral (§5.2); nota en la cabecera y en el `COMMENT` |
| `etl_sigrid/application/steps/build_personal_step.py` | Sub-paso `obra_personas` tras `usuarios_sigrid` (R20) y la línea en su docstring |
| Tests que fijan 101 tablas (`test_f090_ingesta_sql.py`, `test_f085_sql.py` y los que salgan del `grep`) | 102 (R2) |
| Tests que fijan los sub-pasos de `build_personal` o el final exacto de `maestro.obras` / la cabecera | Lo nuevo, al final; el implementer los localiza con `grep -ln "06_usuarios_sigrid\|01_obras.sql\|05_views_cabecera" tests/` |
| `config/diccionario/maestro.yaml`, `cierre.yaml`, `personal.yaml`, `raw.yaml`, `00_global.yaml` | R3, R21-R24 |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` | R25 |
| `azure-apps/datamart_seg_anual.md` | R26, commit aparte en `azure-apps` |

## 4. Ficheros que NO se tocan

- `maestro/00_setup.sql` (`v_obra_fichas` y su `conext` 15), `stg/03_obras.sql`,
  `stg/07_version_master_vigente.sql`, `mart/05_views_powerbi.sql` (D1: `mart` no lee `raw` hoy y
  no empieza aquí).
- `grants.py` (ni `COLUMNAS_ADMINISTRATIVO` ni listas de esquemas), `config/settings.py`,
  `infra/sql/02_roles.sql`, `build_maestros_step.py` (sin fichero nuevo en `maestro`),
  `build_cierre_step.py`.
- `personal/01_recursos.sql` a `06_usuarios_sigrid.sql`: la lista blanca de `raw.emp` de F-057 sigue
  siendo la única lectura de `raw.emp` (R19).
- `cierre.v_pbi_cierre_cabecera.tecnico_responsable` (nombre del técnico ya público): D5.
- La alarma de fechas incoherentes: D6.

## 5. SQL

### 5.1 `maestro/01_obras.sql` (capa `maestro`, `build_maestros`, sin fichero nuevo)

Al final del `SELECT`, tras `es_por_defecto` (`CREATE OR REPLACE VIEW` solo admite columnas nuevas
al final), con el comentario «F-166, AL FINAL por la misma razón»:

```sql
    NULLIF(o.delide, 0)              AS delegacion_id,
    de.cod                           AS codigo_delegacion,
    de.res                           AS nombre_delegacion,
    COALESCE(o.tipute, 0) <> 0       AS es_ute,            -- R9: igual tippub, tipdop, incapl, tarventip, tarcomtip
    ...
    NULLIF(o.ageide, 0)              AS agente_comercial_id,  -- solo el id (R14)
    o.inccom::NUMERIC                AS incremento_precio_compra,
    NULLIF(o.obrpotide, 0)           AS obra_potencial_id,
    po.emp::text || '-' || po.cod    AS clave_obra_potencial, -- empresa de la POTENCIAL (R11)
    NULLIF(o.almide, 0)              AS almacen_id,  al.cod AS codigo_almacen,  al.res AS nombre_almacen,
    NULLIF(o.almmatide, 0)           AS almacen_alquiler_id, ...,
    p25.persona_id AS delegado_id, p20.persona_id AS jefe_grupo_id,
    p5.persona_id  AS jefe_administracion_id, p10.persona_id AS administrativo_obra_id
```

Uniones nuevas: `LEFT JOIN LATERAL (SELECT d.cod, d.res FROM raw.auxdel d WHERE d.ide =
NULLIF(o.delide, 0) ORDER BY d.ide LIMIT 1) de ON TRUE`; `LEFT JOIN raw.con po ON po.ide =
NULLIF(o.obrpotide, 0)`; `raw.con al` y `raw.con aa` por `almide` y `almmatide` (`con.ide` es clave
primaria: no multiplican); y un lateral por cargo:
`LEFT JOIN LATERAL (SELECT NULLIF(x.valn, 0) AS persona_id FROM raw.conext x WHERE x.conide = o.ide
AND BTRIM(x.cod) = '25' ORDER BY x.ide LIMIT 1) p25 ON TRUE` (ídem `'20'`, `'5'`, `'10'`). Aquí no hace
falta `JOIN raw.obr`: la vista ya parte de `raw.obr o` y `x.conide = o.ide` es la obra (R18 aplica a
`personal`). **Vetado** (R14): unir `raw.con` por `ageide`, `empide` o `valn`, y `raw.emp`.

### 5.2 `cierre/05_views_cabecera.sql`

Tras `o.es_por_defecto`: `NULLIF(obr.delide, 0) AS delegacion_id, de.cod AS codigo_delegacion,
de.res AS nombre_delegacion`, con el MISMO lateral de §5.1 sobre `obr` (R16: un test compara las dos
expresiones normalizando espacios y alias). La vista es `DROP ... CASCADE` + `CREATE`, como hoy.

### 5.3 `personal/07_obra_personas.sql` (capa `personal`, `build_personal`)

Cabecera: qué es, que lleva datos personales (nombre) autorizados como el resto de `personal`, que
el código de persona es el número de afiliación y por eso no se lee. Cuerpo:

```sql
CREATE OR REPLACE VIEW personal.obra_personas AS
WITH cargos AS (
    SELECT x.conide AS obra_id,
           CASE BTRIM(x.cod) WHEN '25' THEN 'DELEGADO' WHEN '20' THEN 'JEFE_GRUPO'
                             WHEN '5'  THEN 'JEFE_ADMINISTRACION' WHEN '10' THEN 'ADMINISTRATIVO_OBRA' END AS cargo,
           x.valn AS persona_id
    FROM   raw.conext x
    JOIN   raw.obr o ON o.ide = x.conide                  -- solo obras (R18)
    WHERE  BTRIM(x.cod) IN ('25', '20', '5', '10') AND COALESCE(x.valn, 0) <> 0
    UNION ALL SELECT o.ide, 'AGENTE_COMERCIAL',    o.ageide FROM raw.obr o WHERE COALESCE(o.ageide, 0) <> 0
    UNION ALL SELECT o.ide, 'TECNICO_RESPONSABLE', o.empide FROM raw.obr o WHERE COALESCE(o.empide, 0) <> 0
)
SELECT c.obra_id, co.emp AS empresa_id, co.emp::text || '-' || co.cod AS clave_obra,
       c.cargo, c.persona_id, pe.res AS nombre_persona
FROM   cargos c
JOIN   raw.con co ON co.ide = c.obra_id                    -- la obra
LEFT JOIN raw.con pe ON pe.ide = c.persona_id;              -- SOLO pe.res (R19)
```

`COMMENT ON VIEW` con grano (ficha × cargo), recuento del día de la medición y el aviso de datos
personales. Grano: `conext` es único por (`conide`, `cod`) hoy; si un día no lo es, saldrían dos
filas del mismo cargo, y eso es lo que el dato DICE (dos personas): no se recorta, y la ficha lo
declara. `clave_obra` se construye igual que en `maestro.v_obra_fichas` (`c.emp || '-' || c.cod`).

## 6. Clases y funciones (dominio puro)

En `etl_sigrid/domain/ficha_obra.py`, junto a lo de F-162:

```python
CARGOS_CAMPO_EXTENDIDO: Mapping[str, str]   # {'25': 'DELEGADO', '20': 'JEFE_GRUPO', '5': 'JEFE_ADMINISTRACION', '10': 'ADMINISTRATIVO_OBRA'}
CARGOS_FICHA: Mapping[str, str]             # {'ageide': 'AGENTE_COMERCIAL', 'empide': 'TECNICO_RESPONSABLE'}
def cargo_de_campo_extendido(cod: str) -> str | None: ...   # BTRIM y busca; None si no es de R4
```

Los mapas son `MappingProxyType` (inmutables). La docstring cita `defext` tipo 42 y la colisión de
códigos con el tipo 33.

## 7. Riesgos y alternativas descartadas

- **Publicar el código de la persona «en vez del nombre»** (lo que sugería el encargo como opción
  segura): descartado por la medición. Es el número de afiliación a la Seguridad Social, más
  sensible que el nombre. Solo se publica el `ide` técnico, como ya hace la cabecera con
  `tecnico_ide` y `director_obra_ide`.
- **Una vista `maestro.v_obra_personas` como fuente única de los cargos**: descartada. `personal`
  se construye después de `maestro` y podría leerla, pero añade un objeto publicado que el
  restringido leería sin aportar nada; la unicidad la da el test de R6 contra el dominio.
- **La delegación por otra vía** (centro de coste `cen.delide`, delegación del técnico
  `emp.delide`): medidas, 0 de 689 y 0 de 83. No hay de dónde inferirla: la delegación se rellena
  en Sigrid o no existe. La ficha lo dice; completarla es trabajo de Negocio (aviso en el resumen).
- **`es_ute` como «es una UTE»**: no lo es (`S-MOD-UTE-SIN-MARCA`). Se publica la marca de la ficha
  tal cual y la ficha remite a `empresa_id` para saber de qué empresa es.
- **Primera noche**: `build_cierre` y `build_maestros` leen `raw.auxdel`, que crea `ingest_raw` de
  la misma ejecución. Un `build-maestros` o `build-cierre` a mano antes de la primera ingesta con
  esta versión fallaría: `python main.py ingest --table auxdel --full` antes (nota en ARCHITECTURE,
  como la de `caa` en F-107).
- **Un `UNION ALL` con `persona_id` de dos tipos de concepto** (empleado 43, agente 7): `persona_id`
  es `con.ide`, único en todo Sigrid; la ficha lo explica. `cargo` dice qué es.

## 8. Frontera

**¿Cruza la frontera del proyecto? Sí.**
- Consume de `sigrid-api` una tabla más (`auxdel`, 3 filas, refresco completo, columnas excluidas):
  carga despreciable, sin cambio en `sigrid-api`.
- Cambia lo publicado en el PostgreSQL compartido `psql-albaranes-rs9k2` (base del datamart):
  23 columnas al final de `maestro.obras`, 3 al final de `cierre.v_pbi_cierre_cabecera` y la vista
  `personal.obra_personas`. Aditivo; Power BI y `mcp-bbdd` no se rompen (columnas por nombre).
  `mcp-bbdd` no cambia: `personal` ya está en su lista blanca y el diccionario se republica solo.
- Documento: `azure-apps/datamart_seg_anual.md` (R26), con el protocolo de `CLAUDE.md` (`pull
  --rebase`, solo ese fichero, commit aparte, push del humano; conflicto = `blocked`).

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Dónde se publica la ficha | (a) todo en `maestro.obras` (la ficha de la IA, todas las fichas) y la delegación también al final de `cierre.v_pbi_cierre_cabecera` (Power BI ya la lee y ya lee `raw.obr`); (b) solo `maestro.obras`; (c) (a) y además `mart.v_pbi_dim_obra` (el segmentador de Power BI; `mart` leería `raw` por primera vez) | (a) | (a), humano 2026-12-14 |
| D2 Las personas de la obra (delegado, jefe de grupo, jefe de administración, administrativo y agente comercial) | (a) en `maestro.obras` solo su `ide` técnico, y el nombre con su cargo en `personal.obra_personas` (lo leen estándar, total y Power BI; no restringido, postventa ni administrativo); (b) también el nombre en `maestro.obras` (lo leería el restringido; precedente: `tecnico_responsable` en la cabecera); (c) solo el `ide`, sin nombre en ningún esquema. En las tres, NUNCA el código (número de afiliación) | (a) | (a), humano 2026-12-14 |
| D3 Área (zona) y división | (a) fuera de alcance: `auxzon` y `auxdiv` están vacíos en Sigrid y `obr` los tiene a 0 (1 ficha apunta a una zona que no existe); la ficha lo dice; (b) ingerir los dos catálogos vacíos y publicar columnas siempre nulas | (a) | (a), humano 2026-12-14 |
| D4 Lo que hoy nadie rellena: K y su marca, las dos marcas de tarifa y el almacén de alquiler (0 de 928) | (a) publicarlos igualmente, con «0 de 928 el 2026-12-10» en la ficha: la IA contesta «ninguna» con verdad y el día que se usen aparecen solos; (b) fuera de alcance con ese motivo (7 columnas menos) | (a) | (a), humano 2026-12-14 |
| D5 El nombre del técnico responsable, ya público en la cabecera (lo lee el restringido) | (a) no se toca en F-166 (`personal.obra_personas` lo repite con su cargo; si se quiere retirar de la cabecera, alta aparte: rompe Power BI); (b) retirarlo aquí | (a) | (a), humano 2026-12-14 |
| D6 Fechas incoherentes (fin previsto antes que el inicio) | (a) fuera: alta aparte como alarma de calidad (hoy 4 de 637 fichas en la cabecera; la 0723 ya está corregida en Sigrid); (b) una marca en la cabecera dentro de F-166 | (a) | (a), humano 2026-12-14 |
| D7 La versión de planificación para el informe (+DATOS, `conext` 15) | (a) no se republica: ya es `stg.version_master_vigente` (127 fichas) y su significado lo decide F-165; la ficha de `maestro.obras` remite allí; (b) añadirla a `maestro.obras` | (a) | (a), humano 2026-12-14 |

Con D2 (b), `personal/07` no se crea y `maestro.obras` lleva cinco `nombre_*` (R14, R17-R20 y R23
cambian); con D2 (c), `personal/07` no se crea. Con D4 (b) salen siete columnas de R7 y R9-R12.
