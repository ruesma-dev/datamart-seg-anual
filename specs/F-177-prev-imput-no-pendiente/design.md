<!-- specs/F-177-prev-imput-no-pendiente/design.md -->
# F-177 · Diseño · Las previsiones (PREV) y las reimputaciones (IMPUT) no son pendiente de facturar

**Rigor: `critico`** (provisional del líder, 2026-12-16; se confirma aquí). Disparadores de `CHECKPOINTS.md`:
- **1 · dinero**: cambia el pendiente de facturar publicado (`compras.v_pbi_albaranes_sin_facturar`,
  de 300,9 a 27,8 M€) y el ingrediente de PAGOS de la caja de 21 obras
  (`tesoreria.albaranes_pendientes_neto`, paso 7 de la receta: de 9,49 a 4,30 M€ de albaranes).
- **4 · contrato público**: cambia el contenido de una vista y de una tabla que leen Power BI y el MCP,
  añade columnas a tres tablas de `compras` y publica dos objetos y una hipótesis (H31) nuevos.
Coste del nivel: campaña de mutación exigida (dominio) y cero supervivientes sin justificar.

## 1. Lo medido (Azure, solo lectura, 2026-12-25; consultas y detalle en `progress/spec_F-177.md`)

| Cifra (M€) | Hoy | Con F-177 (recomendado) |
|---|---:|---:|
| `v_pbi_albaranes_sin_facturar`, toda la empresa (129.009 líneas) | 300,90 | **27,84** (18.181 líneas) |
| … de previsiones / de reimputaciones | 241,69 / 31,37 | fuera |
| Previsión viva, neta por (obra, proveedor), todas las obras | dentro | 13,50 aparte (7,04 de antes de 2025) |
| `v_pbi_contrato_consumo`, Σ `importe_albaranado_sin_facturar` | 11,81 | 8,20 |
| `tesoreria.albaranes_pendientes_neto`, 21 obras (neto / paso 7) | 10,256 / 9,491 | **5,063 / 4,303** |
| `tesoreria.previsiones_vivas_neto` (neto / paso 7) | — | **5,188 / 5,159** |
| Obra 0696 (neto): albaranes / previsión viva | 2,378 | 0,595 / 1,782 |

Lo que responde a las preguntas del encargo:

1. **La marca**: «contiene PREV» o «contiene IMPU» en la REFERENCIA. Los 3.841 PREV en medio son el
   prefijo `XX`/`XXX` del glosario (2.038) y las ANULACIONES `ANUL…`/`AB…` (1.754, −18,58 M€). El
   94,2 % de las líneas PREV negativas empareja con una positiva de su proveedor, obra, partida e
   importe. Falsos positivos hoy: 1 albarán de 50 €. La descripción no sirve (1.338 albaranes, 935
   de ellos «preventivo», «prevención» y razones sociales).
2. **La previsión está dentro de lo ejecutado**: en la 0696, 303 de las 372 partidas con previsión
   viva cuadran al euro el incurrido del cierre con la previsión dentro, y 1 sin ella. El devengo
   pendiente descuenta ese ejecutado, la previsión no tiene factura (no está en la cartera) y no está
   pagada (no está en el saldo): **si se quita de los albaranes y no se pone en otro sitio, 5,16 M€ de
   pagos de 21 obras desaparecen de la caja** (1,78 en la 0696). El 98,5 % de esa previsión viva es
   del último cierre (noviembre: 5,11 de 5,19).
3. **El orden del FIFO**: sacarlas antes deja 5,063 M€ de albaranes; después, 4,817 (−0,246).
4. **IMPUT que no suman cero**: 333 albaranes, +33,4 k€ netos (Σ |importe| 1,81 M€); 237 IMPUT mueven
   coste entre obras.

## 2. Encaje y límite

Todo cae dentro de este ETL: una clasificación de `raw.dca` y tres objetos de capas que ya existen.
No hay responsabilidad que pertenezca a otro servicio. Hexagonal: la regla, en `domain` (pura,
probada sin base); el SQL de `infrastructure/postgres/sql` la refleja y un test ata los dos.
`stg` se construye antes que `tesoreria` y que `compras`: por eso la función vive en `stg`
(precedente: `stg/11_texto_largo.sql`, F-168, con su espejo en `domain/texto_largo.py`).

## 3. Ficheros a crear

| Fichero | Qué es |
|---|---|
| `etl_sigrid/domain/clase_albaran.py` | Constantes y `clase_albaran()` (R1, R2). Sin dependencias |
| `etl_sigrid/infrastructure/postgres/sql/stg/13_clase_albaran.sql` | Solo `stg.fn_clase_albaran` y su `COMMENT` (R3). Capa `stg` |
| `tests/test_f177_dominio.py`, `test_f177_sql.py`, `test_f177_diccionario.py`, `test_f177_sandbox.py` | §9 |

## 4. Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `etl_sigrid/domain/proyeccion_caja.py` | `neto_fifo_por_clase` (R14); `neto_fifo` no se toca |
| `etl_sigrid/application/steps/build_stg_step.py` | Un `_SubStep("clase_albaran", "13_clase_albaran.sql")` tras `12`; docstring. `FICHEROS_DEL_SELLO` igual |
| `sql/compras/01_documentos.sql` | `clase_albaran` al final de `albaranes` y de `albaran_lineas` (R6, R7); cabecera |
| `sql/compras/02_fact_linea.sql` | `clase_albaran` al final de las tres ramas (R8) |
| `sql/compras/03_views.sql` | Filtro de la vista sin facturar (R9), `FILTER` del pendiente del consumo (R10), vista nueva (R11); cabecera y `COMMENT` |
| `sql/tesoreria/00_setup.sql` | `CREATE TABLE IF NOT EXISTS tesoreria.previsiones_vivas_neto` y su índice único (R17) |
| `sql/tesoreria/09_albaranes_pendientes.sql` | §7.3 (R15-R19); cabecera y los dos `COMMENT` |
| `sql/tesoreria/08_hipotesis_caja_obra.sql` | Solo el texto del `COMMENT` (R26) |
| `etl_sigrid/application/steps/build_tesoreria_step.py` | Docstring del sub-paso `albaranes_pendientes` (dos tablas) |
| `main.py` | Ayuda y cabecera de `inspect-albaranes-sin-facturar` (R13) |
| `config/hipotesis_caja.yaml` | H31; textos de H20 y H27; cabecera (R21) |
| `config/diccionario/compras.yaml`, `tesoreria.yaml`, `00_global.yaml`, `glosario.yaml` | R22-R25 (§8) |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa: `tesoreria/` y `compras/`) | R26 |
| `azure-apps/datamart_seg_anual.md` | §11, commit aparte (protocolo de `CLAUDE.md`) |
| Tests de otras features | Los que fijan el texto de `09`, los sub-pasos de `build_stg` o «30 hipótesis» (`test_f150_albaranes.py` r34, `test_f150_receta.py` r42 y r47, `test_f150_diccionario.py`, los de F-025 que enumeran sub-pasos): se adaptan citando su R, nunca se borran |

## 5. Ficheros que NO se tocan

- `sql/compras/13_estado_documentos.sql`, `15_alarmas_liquidatoria.sql`, `06_pago_factura.sql`: leen
  albaranes por columnas con nombre; una columna al final no les afecta. La palabra «PREVISION» de
  `15` busca en el texto de una ALARMA, no en la referencia: no es esta marca.
- `sql/retenciones/`: no lee albaranes. `sql/tesoreria/07_devengo_pendiente.sql` y `10_saldo_partida.sql`.
- `compras.v_pbi_partida_coste` y `v_pbi_proveedor_obra` (R12): el coste incurrido no cambia.
- `etl_sigrid/infrastructure/postgres/grants.py`: `tesoreria` se veta ENTERO al perfil restringido y
  `compras` se concede entero; los objetos nuevos heredan. Ninguna vista de `compras` lee `tesoreria`.
- `config/sigrid_conocimiento/` y `azure-apps/sigrid_conocimiento/`: la regla de Sigrid sobre `PREV…`
  es de sigrid-api (`S-COM-PROFORMA-ES-ALBARAN`); aquí no se duplica. `python main.py
  generar-conocimiento-sigrid` no debe cambiar nada (no se lee ninguna tabla nueva de `raw`).
- `harness/features.json`, `config/tables_sigrid.yaml` (`entref` ya se ingiere), `.env`.

## 6. Dominio (capa `domain`, sin dependencias)

- `clase_albaran.py`: `MARCA_REIMPUTACION`, `MARCA_PREVISION`, `CLASES`, `CLASE_PENDIENTE_FACTURAR` y
  `clase_albaran(referencia: str | None) -> str`: `r = (referencia or "").upper()`; `IMPU` en `r` →
  `REIMPUTACION`; si no, `PREV` en `r` → `PREVISION`; si no, `NORMAL`. La precedencia es de R2: un
  IMPUT de una previsión (3 albaranes) es una reimputación.
- `proyeccion_caja.py`: `neto_fifo_por_clase(lineas: Sequence[tuple[str, Decimal | None]]) ->
  list[Decimal]`: agrupa las posiciones por clase, llama a `neto_fifo` con las de cada una en su
  orden y devuelve los restos en la posición original; `REIMPUTACION` → 0 siempre. Es el espejo de
  la partición por clase de `09`.

## 7. SQL

### 7.1 `stg/13_clase_albaran.sql` (capa `stg`; solo una función, fuera de los dos sellos)

```sql
CREATE OR REPLACE FUNCTION stg.fn_clase_albaran(referencia TEXT)
RETURNS TEXT LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
SELECT CASE WHEN upper(COALESCE(referencia, '')) LIKE '%IMPU%' THEN 'REIMPUTACION'
            WHEN upper(COALESCE(referencia, '')) LIKE '%PREV%' THEN 'PREVISION'
            ELSE 'NORMAL' END;
$$;
```

Los dos literales (`IMPU`, `PREV`) y los tres nombres de clase son los del dominio: `test_f177_sql.py`
los extrae del fichero y los compara. Es el ÚNICO sitio del SQL donde aparecen (R4).

### 7.2 `compras` (capa `compras`)

- `01_documentos.sql`, `albaranes`: `stg.fn_clase_albaran(a.entref) AS clase_albaran`, la ÚLTIMA
  columna (tras `estado`, F-153). `albaran_lineas`: `COALESCE(alb.clase_albaran, 'NORMAL')` la última
  (tras las de F-172), con `LEFT JOIN compras.albaranes alb ON alb.albaran_id = l.docide`; el `WHERE
  EXISTS` sobre `raw.dca` se queda y el grano no cambia (`albaran_id` es clave; 1.207.877 filas).
- `02_fact_linea.sql`: `a.clase_albaran` en la rama de albaranes (ya une `compras.albaranes a`) y
  `NULL::TEXT` en las de contrato y factura; la última columna de las tres.
- `03_views.sql`: en `v_pbi_albaranes_sin_facturar`, `AND a.clase_albaran = 'NORMAL'`. En
  `v_pbi_contrato_consumo`, `lineas_alb` gana `SUM(l.importe_pendiente_facturar) FILTER (WHERE
  a.clase_albaran = 'NORMAL') AS pendiente_facturar` (el `SUM(l.importe)` no se filtra).
  `v_previsiones_vivas` (nueva, al final): de `compras.albaran_lineas l JOIN compras.albaranes a`,
  `WHERE a.clase_albaran = 'PREVISION' AND a.tipo_documento IN ('ALBARAN','PROFORMA') AND
  abs(l.importe) < 1e8 AND abs(l.importe_pendiente_facturar) < 1e8`, `LEFT JOIN raw.con` (código de
  obra) y `maestro.v_obra_fichas` antes de agregar (patrón de F-102), `GROUP BY` obra y proveedor,
  `HAVING round(SUM(l.importe_pendiente_facturar), 2) <> 0`. Sale también la previsión viva
  NEGATIVA (anulado de más: −0,88 M€ en 139 pares): es una anomalía que hay que poder ver.

### 7.3 `tesoreria/09_albaranes_pendientes.sql` (capa `tesoreria`, misma transacción y orden)

1. Guarda de entrada: además de sus cuatro fuentes, `to_regprocedure('stg.fn_clase_albaran(text)')`
   (R19).
2. `_alb_linea`: la subconsulta interior gana `stg.fn_clase_albaran(a.entref) AS clase`; el `WHERE`
   exterior, `AND x.clase <> 'REIMPUTACION'`. La fórmula del pendiente sigue copiada letra a letra.
3. `_alb_fifo`: `clase` en la lista y en el `PARTITION BY` de las DOS ventanas (`a_compensar` y
   `acumulado`).
4. `TRUNCATE` + `INSERT` de `albaranes_pendientes_neto` con `WHERE f.clase = 'NORMAL'`; `TRUNCATE` +
   `INSERT` de `previsiones_vivas_neto` con `WHERE f.clase = 'PREVISION'` y los nombres de R17
   (`mes_prevision`, `importe_previsto` = Σ bruto, `importe_anulado` = Σ negativo).
5. La guarda de R18, una vez por tabla, y la de las líneas de `_alb_fifo`, como hoy.

`00_setup.sql`: la tabla nueva debajo de la de albaranes, con los tipos de aquella y
`uq_tes_previsiones_vivas_neto (obra_id, proveedor_id, contrato_id, mes_prevision) NULLS NOT DISTINCT`.
Sin `GRANT`. Ninguna tabla se dropea.

## 8. Hipótesis, receta, diccionario y glosario

- **H31** (R21), tras H30: «Qué hace la caja con las previsiones vivas: coste ya contado en el
  cierre cuyo albarán o factura no ha llegado». `fuente_defecto`: las cifras de §1 y que el 98,5 %
  es del último cierre. No se toca `PASOS_RECETA`.
- **Receta** (R22): solo cambia el paso 7 y la cuenta «31 hipótesis (H01-H31)». La excepción D1 de
  `docs/CONVENTIONS.md` la cubre: sigue siendo el orden de objetos del datamart, sin cifras.
- **Fichas** (R23, R24): las cifras que envejecen van a la ficha o al `motivo`, nunca al `resumen`
  de una regla. `PRESUPUESTO_MAX` (`test_f147_presupuesto_contexto.py`, hoy 41.760) puede subir por
  el texto del paso 7 y de `R-CAJA-HIPOTESIS`: se acorta o se sube el tope con su motivo.
- **Glosario** (R25): `cierre_mensual` conserva su nota y gana la de la clase; `prevision`: la marca
  se lee SOLO en la referencia (307 albaranes dicen «PREVISION» solo en la descripción y quedan
  `NORMAL`), una previsión facturada sigue siendo `PREVISION`, la viva está en
  `compras.v_previsiones_vivas` y en `tesoreria.previsiones_vivas_neto`; `reimputacion`: la que no
  suma cero se encuentra con `clase_albaran = 'REIMPUTACION' AND round(importe_neto, 2) <> 0`.
  `incurrido` (13) y `colchon` (31) no cambian: el datamart no distingue una previsión ficticia.

## 9. Tests (sin red ni base, salvo `test_f177_sandbox.py`)

- `test_f177_dominio.py` (R1, R2, R14): tabla de referencias con la forma de las reales (sin nombres
  de personas), propiedades con `hypothesis` (independencia entre clases; Σ por clase = máx(0, Σ)).
  Es lo que mide la campaña de mutación.
- `test_f177_sql.py` (R3, R4, R6-R12, R15-R19, R26): sobre el texto de los ficheros, con los
  ayudantes de `test_f150_albaranes.py` (`_ejecutable`, `_sin_comment_on`): literales del dominio,
  última columna, `PARTITION BY` con clase, orden guarda → `TRUNCATE` → `INSERT` → guarda, y el
  cuerpo de las dos vistas de R12 con su huella de hoy fijada en el test.
- `test_f177_diccionario.py` (R13, R21-R25): YAML y `main.py` (ayuda con `CliRunner`).
- `test_f177_sandbox.py` (R5, R20): PostgreSQL desechable con `F177_SANDBOX_DSN` (patrón de
  `test_f099_sandbox.py`: base nueva, tipos de la ingesta, `double precision` en los importes de
  `raw`); sin la variable, `skip`. Lo pasa el líder en su copia con `.env`.
- Tabla MANUAL de mutantes del SQL (como F-175): quitar `clase` de una ventana, cambiar `NORMAL` por
  `PREVISION` en un `INSERT`, invertir la precedencia de la función: los mata R20 o R5.

## 10. Riesgos, huella y alternativas descartadas

1. **Pago duplicado con H31 `COMO_ALBARAN`**: si la factura llega y la previsión no se anula, la
   caja cuenta las dos (el glosario lo avisa para el coste). No hay enlace entre una previsión y su
   documento real. Lo acota H27 y que casi toda la viva es del último cierre; la receta lo declara.
2. **La marca es texto tecleado**: una errata (`PRV`, `PREB`) deja la previsión como `NORMAL`. No se
   puede medir. La función es el único punto que habría que afinar.
3. **Falso positivo**: cualquier referencia con `PREV` o `IMPU` dentro («prevención», «impuesto»).
   Hoy, 1 albarán de 50 €. Excluir `PREVEN` se descartó: rompería «PREV + ENCOFRADO».
4. **`build_stg`** gana un sub-paso de una función: fuera de los sellos, no retrocea nada. Si se
   metiera en `00_functions.sql` cambiaría el sello y reconstruiría todo `stg` una noche.
5. **Power BI**: mismas columnas y orden, pero el total de la vista baja un 91 %. Un informe con una
   cifra fija o un umbral cambia sin avisar: por eso el aviso va ANTES de desplegar (D6).
6. **`mcp-bbdd`** cachea el diccionario: tras publicar la v95, `estado_servidor()` o reinicio.
7. **Previsión viva por (obra, proveedor)**: una anulación metida a otro proveedor deja una viva
   falsa y un residuo negativo. El 94,2 % empareja; el resto (4.810 líneas) es lo que la vista enseña.
8. **Fuera de alcance, para el humano**: en 13 de las 22 obras el «último cierre» de la caja es el
   mes ABIERTO (diciembre; real de la 0696: −246.775 €). `progress/spec_F-177.md`, hallazgo 1.

**Huella y aviso.** «Antes» = §1 y la tabla obra a obra de `progress/spec_F-177.md`. «Después» =
las consultas de `tasks.md` (T16-T18), solo lectura, tras la primera nocturna con la imagen nueva.
El aviso a Control de Costes lo envía el humano ANTES de desplegar (borrador en
`progress/spec_F-177.md`), como en F-123.

Descartado: (a) copiar la función en `compras` y `tesoreria` con un test que compare los cuerpos
(patrón de `fn_serie`): dos puntos de verdad para una regla que Negocio puede afinar; (b) que
`compras` llame a una función de `tesoreria`: la vigilancia de fugas de F-141 mira justo eso; (c)
añadir `clase_albaran` a la clave de `albaranes_pendientes_neto` en vez de una tabla aparte: quien
sume la tabla entera volvería a contar previsiones como pendiente de facturar; (d) poner a 0 el
pendiente de las líneas PREV: se pierde la previsión viva, que es justo lo que hay que poder ver.

## 11. Frontera

**¿Cruza la frontera del proyecto? Sí.** Cambia lo que el datamart EXPONE en la base compartida
`sigrid_dm` (`psql-albaranes-rs9k2`) a `mcp-bbdd` y a Power BI: el contenido de
`compras.v_pbi_albaranes_sin_facturar` y de `tesoreria.albaranes_pendientes_neto`, una columna nueva
en `compras.albaranes`, `albaran_lineas` y `fact_compras_linea`, la vista `compras.v_previsiones_vivas`,
la tabla `tesoreria.previsiones_vivas_neto`, la función `stg.fn_clase_albaran` y la hipótesis H31.
No cambia nada a nivel de servidor, ni esquemas (el `config.yaml` de `mcp-bbdd` no se toca), ni lo
que se consume de `sigrid-api`. Documento que se actualiza: `azure-apps/datamart_seg_anual.md` (la
fila de las vistas de `compras`, la tabla de objetos de `tesoreria` y «31 hipótesis»), con `git pull
--rebase` antes, en commit aparte y sin push. `azure-apps/sigrid_conocimiento/compras.yaml` es de
sigrid-api: su regla excluye por PREFIJO (`PREV%`, `IMPUT%`) y se queda corta; se le dice al humano.

## 12. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · La marca | (a) la referencia CONTIENE `IMPU` → reimputación; si no, CONTIENE `PREV` → previsión (entran `XX…PREV` y las anulaciones `ANUL…PREV`); solo la referencia; (b) solo las que EMPIEZAN por PREV o IMPU: 3.863 albaranes seguirían como pendiente y sus anulaciones (−18,6 M€) compensarían albaranes reales; (c) como (a) y además la descripción: mete 935 falsos positivos («preventivo», razones sociales) | (a) | (a) · humano, 2026-12-25 |
| D2 · Cómo salen del pendiente en `compras` | (a) columna `clase_albaran` en albaranes, líneas y `fact_compras_linea`; la vista sin facturar y el pendiente del consumo de contrato, solo `NORMAL`; vista nueva `v_previsiones_vivas` por obra y proveedor; (b) como (a) sin la vista nueva; (c) poner a 0 el pendiente de sus líneas: se pierde la previsión viva | (a) | (a) · humano, 2026-12-25 |
| D3 · Qué hace la caja con las previsiones vivas (5,16 M€ en el paso 7; 1,78 en la 0696) | (a) fuera y sin sustituto: los pagos de albaranes bajan de 9,49 a 4,30 M€ y ese coste, ya contado en el cierre y sin pagar, no aparece en ningún paso; (b) ingrediente aparte (`tesoreria.previsiones_vivas_neto`) e hipótesis nueva H31 con defecto `COMO_ALBARAN`: la caja queda en 4,30 + 5,16 = 9,46 (−0,03) y dice qué es albarán y qué previsión; (c) como (b) con defecto `EXCLUIR` | (b) | (b) · humano, 2026-12-25 |
| D4 · Orden respecto al FIFO por proveedor | (a) antes: cada clase compensa solo con la suya (albaranes 5,063 M€); (b) FIFO conjunto y quitarlas después (4,817): las anulaciones de previsión seguirían pagando albaranes reales | (a) | (a) · humano, 2026-12-25 |
| D5 · Reimputaciones que no suman cero (333; +33,4 k€) | (a) fuera del pendiente y de la caja como las demás; se encuentran con `clase_albaran` e `importe_neto` (ficha y glosario); (b) como (a) más una vista de excepciones; (c) si no suma cero, cuenta como albarán normal | (a) | (a) · humano, 2026-12-25 |
| D6 · Confirmación con Control de Costes (criterio 1 del `acceptance`) y aviso | (a) darla por hecha con el glosario literal del 10-12 y lo medido; el humano envía el borrador ANTES de desplegar y la implementación no espera respuesta; (b) esperar la respuesta de Juan Romero antes de implementar | (a) | (a) · humano, 2026-12-25 |
| D7 · Dónde vive la regla | (a) `stg.fn_clase_albaran` (un punto; un sub-paso nuevo de `build_stg`, fuera de los sellos) con su espejo en el dominio; (b) dos copias, en `compras` y `tesoreria`, atadas por un test | (a) | (a) · humano, 2026-12-25 |
