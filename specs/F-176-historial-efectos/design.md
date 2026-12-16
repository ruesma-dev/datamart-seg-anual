<!-- specs/F-176-historial-efectos/design.md -->
# F-176 · Diseño · El historial de procesos de los efectos de pago y de cobro

**Rigor: `critico`** (propuesta del spec-author; D1). Disparador de `CHECKPOINTS.md` §«Niveles de
rigor»: **3, seguridad y datos personales**. La feature parte por esquema el historial de los
pagos de NÓMINA, EMBARGO y CUOTA (`tesoreria_restringida`, vetado al estándar desde F-037) y su
guarda es una frontera de autorización: un paso de nómina en `tesoreria.efecto_procesos` diría
al rol estándar quién pagó qué nómina y cuándo. Mismo nivel que F-037 y F-135, que crearon esa
frontera. No lo justifican el tamaño ni el dinero (no calcula importes). Coste del nivel:
mutación exigida sobre `domain/efecto_procesos.py` y las verificaciones MANUAL de `tasks.md`.

Cifras: `progress/spec_F-176.md` (Azure por el MCP, solo lectura, 2026-12-16). Lo que solo está
en `raw.rac` (el MCP no lee `raw` y el de Sigrid está caído) queda como medición MANUAL en T1.

## 1. Encaje y límite

```
raw.rac ──JOIN efecto_id──► tesoreria_restringida.efectos (01, con `restringido`)
   │                                  │
   ▼ 03b                              ▼ 02 (guarda recalculada desde raw)
tesoreria_restringida.efecto_procesos   tesoreria.efectos
   (COMPLETA + restringido)               │
   │ 03c: solo efectos de tesoreria.efectos, + guarda DO
   ▼
tesoreria.efecto_procesos (GENERAL)
```

- **Dentro del límite**: ETL puro sobre tablas que ya se ingieren (`rac`, `con`, `conest`, `usu`)
  y sobre la cartera del mismo paso. Nada cruza a `sigrid-api`, `albaranes` ni `partes`.
- **`tesoreria`, no `compras`** (decisión del humano, 2026-12-16): el perfil restringido lee
  `compras` y no `tesoreria`; los efectos de personal ya viven partidos en dos esquemas.
- **Mismo formato que `compras.documento_procesos`**, cambiando `documento_id`/`familia`/
  `codigo_documento` por `efecto_id`/`sentido`/`codigo_efecto`, los nombres de la cartera.
- **Fuera**: `dbo.log` (F-105: pasos deshechos, firma digital), los albaranes (F-133), el vínculo
  efecto original → agrupación `AGR` de pago (Sigrid no lo guarda; el de cobro es F-169), y un
  `efecto_procesos_restringidos_mes`: lo que falta ya lo cuenta `efectos_restringidos_mes`.

## 2. Ficheros a crear

| Ruta | Qué |
|---|---|
| `etl_sigrid/domain/efecto_procesos.py` | `TIPOS_EFECTO`, `ESQUEMA_GENERAL`, `ESQUEMA_RESTRINGIDO`, `esquemas_del_paso` (§4) |
| `etl_sigrid/infrastructure/postgres/sql/tesoreria/03b_efecto_procesos_completo.sql` | `TRUNCATE` + `INSERT` de `tesoreria_restringida.efecto_procesos` (§5) |
| `etl_sigrid/infrastructure/postgres/sql/tesoreria/03c_efecto_procesos_general.sql` | `TRUNCATE` + `INSERT` de `tesoreria.efecto_procesos` y la guarda `DO` (§6) |
| `tests/test_f176_dominio.py` | oráculo caso a caso: R5 |
| `tests/test_f176_sql.py` | texto del SQL y del setup, literales contra el dominio, sub-pasos: R1-R4, R6-R18 |
| `tests/test_f176_diccionario.py` | fichas y documentos: R19-R22 |

## 3. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `sql/tesoreria/00_setup.sql` | Las dos tablas con `CREATE TABLE IF NOT EXISTS` y sus índices (R16), en un bloque nuevo tras `efectos_restringidos_mes`; cabecera: «Tres tablas» → cinco |
| `etl_sigrid/application/steps/build_tesoreria_step.py` | `SUB_PASOS`: `efecto_procesos_completo` (`03b`, cuenta `tesoreria_restringida.efecto_procesos`) y `efecto_procesos_general` (`03c`, cuenta `tesoreria.efecto_procesos`) detrás de `03`; docstring |
| `tests/test_f037_paso.py` | La lista de `test_f037_r17_los_sub_pasos_en_orden_con_su_tabla`, `contados` y `rows_processed` (de 7 × 10 a 9 × 10) del test de encadenado. Fija el ORDEN del paso, no el objeto de F-037 |
| `tests/test_f037_diccionario.py` | `test_f037_r19_*`: añadir los dos objetos al inventario esperado y sus claves a `check-unicidad` (o hacerlo en `test_f176_diccionario.py` y no tocar este; preferible lo segundo) |
| `config/diccionario/tesoreria.yaml` | Ficha nueva `efecto_procesos` (R19); la de `efectos` apunta a ella (R21) |
| `config/diccionario/tesoreria_restringida.yaml` | Ficha nueva `efecto_procesos` (R20); la de `efectos` apunta a ella; cabecera (lo construye `01` y `03b`) |
| `config/diccionario/compras.yaml` | Ficha `documento_procesos`: «los pasos del EFECTO de la factura, en `tesoreria.efecto_procesos`» (R21) |
| `config/diccionario/00_global.yaml` | `version` +1 con comentario F-176 (R21) |
| `docs/ARCHITECTURE.md` | Sección de `tesoreria` (~l. 192-215): el historial y su guarda (R22) |
| `CLAUDE.md` | Mapa, entrada `tesoreria/ (F-037)`: una frase con `efecto_procesos` (R22) |
| `../azure-apps/datamart_seg_anual.md` | Los dos objetos nuevos en lo que expone `tesoreria` (R22); commit aparte en `azure-apps` con `git pull --rebase` antes |

## 4. Ficheros que NO se tocan

- `sql/compras/12_documento_procesos.sql` y `domain/documento_procesos.py`: se REUTILIZAN sus
  reglas (`hora_sigrid`, `normalizar_login`, `encadenar`) y su test de literales es el modelo;
  `FAMILIAS` no crece (los efectos no van a `compras`).
- `sql/tesoreria/01_efectos_completo.sql`, `02_efectos_general.sql`, `domain/tesoreria.py`,
  `domain/restriccion_personal.py`: el criterio de personal vive ahí y NO se copia (R3).
- `etl_sigrid/infrastructure/postgres/grants.py`, `config/settings.py`: los dos esquemas ya
  tienen su régimen (R18). `config/tables_sigrid.yaml`: sin ingesta nueva.
- `sql/tesoreria/04`-`10` (F-140, F-150): no leen el historial.

## 5. `03b_efecto_procesos_completo.sql` (R1, R4, R9-R16)

```sql
TRUNCATE tesoreria_restringida.efecto_procesos;
INSERT INTO tesoreria_restringida.efecto_procesos (<las 23 columnas de R9>)
WITH usuarios AS (            -- idéntica a la de compras/12 (R14)
    SELECT UPPER(BTRIM(u.cod)) AS login_norm, MIN(u.res) AS nombre
    FROM raw.usu u WHERE BTRIM(u.cod) <> '' GROUP BY UPPER(BTRIM(u.cod))
), pasos AS (
    SELECT r.ide AS paso_id, r.conide AS efecto_id, e.sentido, e.codigo_efecto,
           c.tip AS tip_efecto, e.restringido,
           NULLIF(r.conproide, 0) AS proceso_id, BTRIM(r.res) AS proceso,
           r.est1 AS estado_origen_id, r.est2 AS estado_destino_id,
           r.usu AS usuario, NULLIF(BTRIM(us.nombre), '') AS nombre_usuario,
           tesoreria.fn_fecha(r.fec) AS fecha,
           CASE WHEN r.hor BETWEEN 1 AND 235959 AND (r.hor / 100) % 100 < 60
                     AND r.hor % 100 < 60
                THEN make_time(...) END AS hora,   -- literal de compras/12
           NULLIF(r.asiide, 0) AS asiento_id
    FROM raw.rac r
    JOIN tesoreria_restringida.efectos e ON e.efecto_id = r.conide   -- R1, R4: sin efecto, fuera
    JOIN raw.con c ON c.ide = r.conide                               -- el tip para traducir
    LEFT JOIN usuarios us ON us.login_norm = UPPER(BTRIM(r.usu))
), ordenados AS ( ... WINDOW w AS (PARTITION BY p.efecto_id
                     ORDER BY p.fecha NULLS LAST, p.hora NULLS LAST, p.paso_id) )
SELECT ..., eo.cod, eo.res, ..., ed.cod, ed.res, ...
FROM ordenados o
LEFT JOIN raw.conest eo ON eo.tip = o.tip_efecto AND eo.est = o.estado_origen_id   -- R11
LEFT JOIN raw.conest ed ON ed.tip = o.tip_efecto AND ed.est = o.estado_destino_id;
```

- **La traducción del estado** va por `LEFT JOIN raw.conest` por (tip, est), como `01`, y no por
  `compras.fn_estado_documento`: `compras` se construye DESPUÉS de `tesoreria` y un módulo no
  depende de otro posterior (regla de `00_setup.sql`). La pareja es única en `conest` (193 de
  193, ficha de `maestro.estados_documento`), así que el JOIN no multiplica; el implementer lo
  confirma con un `COUNT` en T1 por si `conest` cambió.
- **`fecha` con `tesoreria.fn_fecha`**, la copia de `compras.fn_sigrid_date` que ya existe.
- **Las reglas de orden y hora se COPIAN de `compras/12`** (un `CASE` y una `WINDOW`), no se
  factorizan: compartir una función SQL entre `compras` y `tesoreria` rompería el orden de
  construcción. `test_f176_sql.py` las compara con el dominio de F-085, igual que `test_f085_sql.py`
  hace con `12`: si una cambia y la otra no, falla.
- **`restringido` se LEE de `e.restringido`** (R1, R3); `codigo_efecto` y `sentido`, de `e`.

## 6. `03c_efecto_procesos_general.sql` (R2, R6, R7)

```sql
TRUNCATE tesoreria.efecto_procesos;
INSERT INTO tesoreria.efecto_procesos (<las 22 columnas, sin restringido>)
SELECT p.paso_id, ..., p.dias_desde_anterior
FROM tesoreria_restringida.efecto_procesos p
JOIN tesoreria.efectos g ON g.efecto_id = p.efecto_id;     -- la general YA filtrada y guardada

DO $$ ... BEGIN
  -- (a) ningún paso de un efecto marcado restringido
  SELECT count(*) INTO v_personal FROM tesoreria.efecto_procesos g
  JOIN tesoreria_restringida.efectos r ON r.efecto_id = g.efecto_id WHERE r.restringido;
  -- (b) ningún paso cuyo efecto no esté en la cartera general
  SELECT count(*) INTO v_huerfanos FROM tesoreria.efecto_procesos g
  WHERE NOT EXISTS (SELECT 1 FROM tesoreria.efectos e WHERE e.efecto_id = g.efecto_id);
  -- (c) general + restringidos = completa
  IF v_personal <> 0 OR v_huerfanos <> 0 OR v_general + v_restr <> v_completo THEN
     RAISE EXCEPTION 'efecto_procesos_general: ...';
  END IF;
END $$;
```

- **La pertenencia se hereda de `tesoreria.efectos`** (JOIN), no de `NOT p.restringido`: la general
  de pasos es, por construcción, la de efectos, y esa ya pasó en `02` la guarda que RECALCULA el
  criterio desde `raw`. Dos puertas independientes y el criterio escrito una sola vez (R3).
- **La guarda (a) lee la MARCA y (b) la TABLA general**: si alguien quitara o cambiara el JOIN,
  (a) y (b) lo cazan; si la marca de `01` estuviera mal, ya habría fallado la guarda de `02`, que
  la recalcula desde `raw` antes de que `03b` corra (R8).
- **Riesgo aceptado (igual que en F-037)**: si `03c` falla, queda la general de pasos de ayer,
  validada contra la cartera de ayer. Un efecto que pase hoy a restringido seguiría un día en la
  general de pasos. Es la misma ventana que tiene hoy `tesoreria.efectos` cuando `02` falla, y el
  paso sale FAILED, que la nocturna avisa. Hacer `03b`+`03c` un solo fichero no la cierra.

## 7. Dominio: `etl_sigrid/domain/efecto_procesos.py`

```python
TIPOS_EFECTO: Final[dict[int, str]] = {TIP_EFECTO_PAGO: SENTIDO_PAGO, TIP_EFECTO_COBRO: SENTIDO_COBRO}
ESQUEMA_GENERAL: Final = "tesoreria"
ESQUEMA_RESTRINGIDO: Final = "tesoreria_restringida"

def esquemas_del_paso(restringido: bool | None) -> frozenset[str]:
    """None = el paso no tiene efecto en la cartera → frozenset() (falla cerrado, D6).
    True → solo ESQUEMA_RESTRINGIDO. False → los dos."""
```

Importa las constantes de `domain/tesoreria.py` (no las copia). Los casos de `test_f176_dominio.py`:
None, True, False, y que el general nunca va sin el restringido. Mutación exigida sobre este
módulo (critico). Las reglas de hora, login y cadena NO se reescriben: son las de F-085.

## 8. Rendimiento y volumen

- Filas: tipo 25 ≈ 565.000 pasos y tipo 24 ≈ 18.800 (552.050 y 18.288 el 2026-10-07, `rac` ha
  crecido un 2,2 % desde entonces); la completa ≈ 0,58 M y la general ≈ 0,5 M. Medida real en T1.
- Coste: `compras.documento_procesos` (1,03 M filas, mismas reglas) va dentro de los 17 min 47 s
  de `build_compras`; los dos sub-pasos nuevos se estiman en 1-3 min sobre los 9 min 16 s de
  `build_tesoreria` y una nocturna que ya va en 5 h 17 min 15 s (2026-12-16). Se mide en T10.
- Disco: ≈ 2 × 100-150 MB con índices sobre los 64 GB del servidor compartido; se mide en T10.

## 9. Frontera

**¿Cruza la frontera del proyecto? Sí**, como contrato publicado: dos tablas nuevas que leen el MCP
(`mcp-bbdd`, perfiles estándar y total) y Power BI. No cambia ningún endpoint, variable de entorno
ni recurso compartido: el MCP ya tiene `tesoreria` y `tesoreria_restringida` en su lista blanca
(los sirve hoy) y no hace falta tocar su `config.yaml`; sí reiniciarlo o esperar a su refresco
para que vea las fichas nuevas (cachea el diccionario). Documento del ecosistema:
`azure-apps/datamart_seg_anual.md`, commit aparte (protocolo de `CLAUDE.md`).

## 10. Riesgos y alternativas descartadas

- **Ponerlo en `compras.documento_procesos`** (ampliar `FAMILIAS` con 25 y 24): descartado por el
  humano; además el perfil restringido lo leería entero, con las nóminas.
- **Recalcular el criterio de personal en `03c`** (copiar la guarda de `02`): sería la tercera copia
  del criterio; si cambia en el dominio, la copia se queda atrás. Descartado (D5).
- **Restringida solo con los pasos de personal**: obligaría al total a unir dos tablas para ver un
  historial y rompería el patrón de la cartera (completa + marca). Ver D4.
- **Pasos de cobro aparte o más tarde**: 18.800 filas y la misma regla; separarlos no ahorra nada.
- **Cadena por efecto que salta de estado** (`encaja_con_anterior` falso): esperable en los efectos
  agrupados o remesados fuera de un proceso; se mide en T1 y la ficha lo dice, no es un error.

## 11. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Rigor | (a) `critico`, disparador 3 (frontera de autorización de la nómina, como F-037/F-135); (b) `estandar`, como F-085 (solo lectura, sin dinero) | (a) | (a), humano 2026-12-16 |
| D2 Quién lanzó el paso | (a) login + nombre (`usu.res`), DNI solo en `personal`: el criterio D4 de F-085; (b) solo el login; (c) ni login ni nombre | (a) | (a), humano 2026-12-16 |
| D3 Cobros (tipo 24) | (a) en el mismo objeto, con `sentido` PAGO/COBRO como `tesoreria.efectos`; (b) solo pagos en esta feature | (a) | (a), humano 2026-12-16 |
| D4 Qué guarda la restringida | (a) la COMPLETA (todos los pasos) con `restringido`, como `tesoreria_restringida.efectos`; (b) solo los pasos de nómina, embargo y cuota | (a) | (a), humano 2026-12-16 |
| D5 La guarda | (a) heredar la pertenencia de `tesoreria.efectos` (validada desde `raw` en `02`) + `DO` con (a) 0 marcados, (b) 0 fuera de la general y (c) cuadre; (b) además recalcular el criterio desde `raw` (copia); (c) sin guarda propia | (a) | (a), humano 2026-12-16 |
| D6 Pasos de un efecto que no está en la cartera | (a) fuera de las dos tablas (falla cerrado) y su número en la ficha; (b) en la restringida con `restringido` = verdadero | (a) | (a), humano 2026-12-16 |
| D7 `asiento_id` | (a) en las dos tablas, unible a `contabilidad.mayor` (cuyos apuntes de personal ya filtra F-135); (b) solo en la restringida; (c) no publicarlo | (a) | (a), humano 2026-12-16 |
