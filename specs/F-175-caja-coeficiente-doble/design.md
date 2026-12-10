<!-- specs/F-175-caja-coeficiente-doble/design.md -->
# F-175 · Diseño · La caja sin coeficiente doble en la venta, y la retención por su mecanismo

**Rigor: `critico`** (decisión del humano, 2026-12-10). Disparadores de `CHECKPOINTS.md`:
- **1 · dinero**: corrige los ingredientes con que se proyectan los COBROS de 21 obras
  (`tesoreria.devengo_*`): −8,33 M EUR de cobro pendiente, −18,15 M EUR de hueco de facturación y
  6,45 M EUR de retención que pasan del primer mes pendiente a la factura final.
- **4 · contrato público**: retira columnas publicadas de tres tablas de `tesoreria` y de
  `condiciones_contrato_cliente`, y la vista `ventas.v_contraste_certificado_obra`, que leen el MCP
  (perfiles estándar y total) y Power BI.
Coste del nivel: campaña de mutación exigida (dominio) y cero supervivientes sin justificar.

## 1. Lo medido (Azure, solo lectura, lote `20261210T000023Z-f66bc7`; detalle en `progress/spec_F-175.md`)

| Cifra (21 obras de la receta, VENTA, M EUR) | Publicado hoy | Sin coeficiente (D1) | Y con D2 |
|---|---:|---:|---:|
| Cobro pendiente de devengo (Σ obra-mes) | 146,38 | 138,06 | 138,06 |
| Venta real a origen del hueco | 155,56 | 141,32 | 141,32 |
| Hueco de facturación (`venta_pendiente_facturar`) | 20,76 | 7,40 | **2,61** |
| Facturado por delante (no se cobra) | 0,96 | 1,84 | 3,51 |
| Retención `DESCUENTO` ya facturada, sin efecto (13 obras) | dentro del hueco | dentro del hueco | 6,45 aparte |
| Retención del pendiente (`DESCUENTO` / `EFECTO`) | 6,80 | 5,01 / 1,42 | 5,01 / 1,42 |
| IVA del pendiente (contrato) | 0,28 | 0,24 | 0,24 |

- **El coeficiente doble**: solo en la fuente CONTRATO (9.114 partidas, 9 obras: 0696 +2,34, 0713
  +2,00, 0702 +1,21, 0710 +0,84, 0694 +0,83, 0724 +0,50, 0719 +0,32, 0697 +0,21, 0676-B +0,08) y una
  partida MASTER_CERT (1.676 €). Las 12 obras restantes, a 1. Reproduce las cifras de F-160 (42,02 →
  50,34; 141,32 → 155,56).
- **Los dos mecanismos** (contratos de las 21 obras): `retide` de clase 1 (`RETESP`, `RETESP(3)`) en
  15 obras con 104,96 M EUR de pendiente; de clase 5 (`RET5`) en 5 con 28,38; sin `retide` 4,71
  (H10). Facturas: el `RETESP` va con motivo `SIN_EFECTO` en las 13 obras que lo facturan (6,45 M
  EUR, F-104); el `RET5`, con efecto PREVISTO a **365 días de la factura en 45 de 45 efectos**,
  justo el `365R` de la forma de cobro (`dias_retencion`; lo tienen todos los contratos con
  retención de las 21 obras salvo los de la 0690 y la 0715 y la ADENDA de la 0686). La 0690
  declara `RETESP` en el contrato y factura con `RET5` (0,05 M EUR pendientes).
- **Por qué el hueco baja a 2,61**: `facturado_origen` es `dvf.totbas`, que en `RETESP` es la base
  YA descontada (0702: 297.937,66 = 313.618,59 − 15.680,93). Restarla de la venta deja el retenido
  dentro del hueco y la receta lo cobra el primer mes pendiente, no con la factura final. La 0686:
  hueco 1,32 hoy = 1,74 de `RETESP` − 0,42 facturado por delante.
- **D14 de F-160**: `coeficiente_contrato` solo difiere de la composición correcta en la 0316 (1,28
  frente a 1,2915), fuera de la receta. 36 contratos con `coestr` de solo retenciones (`RET5`, `RET10`,
  `RET5T`) quedan «no reconocidos» por `fn_coeficientes`; ninguno lleva `COEF_*`.

## 2. Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `etl_sigrid/domain/proyeccion_caja.py` | Fuera lo de R4; `hueco_facturacion` con su tercer argumento (R6); nuevos `MECANISMOS_RETENCION = ("EFECTO", "DESCUENTO")`, `CLASES_EFECTO = (4, 5)`, `CLASE_DESCUENTO = 1` y `mecanismo_retencion` (R9); docstring del módulo |
| `sql/tesoreria/00_setup.sql` | `DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra` (R16); los `ADD COLUMN` retirados pasan a `DROP COLUMN IF EXISTS` (R1, R2, R5, R7); `ADD COLUMN IF NOT EXISTS` de `retencion_mecanismo` (06 y partida), `importe_retencion_descuento`, `retencion_descuento_facturada`, `retencion_pendiente_facturar_descuento`; `fn_mecanismo_retencion` con COMMENT |
| `sql/tesoreria/06_condiciones_contrato_cliente.sql` | Sin `coeficiente_contrato`; `retencion_mecanismo` desde el `raw.rec r` que ya une; cabecera y COMMENT |
| `sql/tesoreria/07_devengo_pendiente.sql` | §5: fuera `_dev_coef`, el coeficiente de `_dev_contrato`, `hasta_con_coef`/`importe_con_coef`, la guarda D6 y la parte de coeficientes de la guarda de la suma; IVA/retención sobre `importe`; `_dev_hueco` sin coeficiente y con el `DESCUENTO` facturado; guarda R12; entrada con `raw.dvfrec` y `raw.rec`, sin `stg.presupuesto`; cabecera y COMMENT de las tres tablas |
| `sql/ventas/05_vistas.sql` | Sin la vista (se queda su `DROP VIEW IF EXISTS`); cabecera |
| `config/hipotesis_caja.yaml` | H10, H11, H26 (R14) |
| `config/diccionario/tesoreria.yaml` | Receta (R13), fichas de las cuatro tablas y de `fn_mecanismo_retencion` (R15) |
| `config/diccionario/ventas.yaml` | Fuera la ficha de la vista (R16) |
| `config/diccionario/00_global.yaml` | `R-VENTA-COEFICIENTES`, `R-CAJA-HIPOTESIS.regla`, versión + 1 (R15) |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa, `tesoreria/`) | R17 |
| `azure-apps/datamart_seg_anual.md` | R17, commit aparte (protocolo de `CLAUDE.md`) |
| Tests (§7) | Nuevos `tests/test_f175_*.py`; adaptados los de F-150, F-159 y F-040 que fijan lo retirado |

No se crea ningún fichero SQL ni sub-paso: `build_tesoreria` y `build_ventas` no cambian de forma.

## 3. Qué NO se toca

- `tesoreria.fn_coeficientes`, `fn_coeficientes_reconocidos`, `leer_coeficientes_contrato`,
  `CLASE_POR_CODIGO` y `SEPARADOR_*`: los usa `ventas.fn_coeficiente_certificacion` (F-160). Que no
  reconozcan `RET5`/`RET10`/`RET5T` (36 contratos de solo retención) no afecta a la caja: fuera.
- `ventas.fn_clase_recargo` (D4 de F-040: ¿el `RETESP` es garantía?): el mecanismo es otra
  pregunta (si genera efecto) y vive en `tesoreria` (§4). `ventas.facturas` y sus columnas, igual.
- `stg`, `mart`, `cierre`, `compras`, `retenciones`, los objetos de F-160 (`ventas.contraste_*`),
  `08_hipotesis_caja_obra.sql` (H10/H11 SIGRID se resuelven igual), `09`, `10`, la ingesta
  (`raw.dvfrec` y `raw.rec` ya se ingieren), `grants.py` y el MCP (lista blanca por esquema).
- El coste: el devengo de COSTE, el personal, el CP y el coste por contrato no cambian.
- `PASOS_RECETA` y la numeración de la receta: el paso 3 se queda y dice que no hay coeficiente.

## 4. Dominio (capa `domain`, sin dependencias)

- `hueco_facturacion(real, facturado, retencion_descuento=None) -> tuple[Decimal, Decimal]`: R6.
- `mecanismo_retencion(clase: int | None) -> str | None`: R9. Lo llama el test que compara con
  `fn_mecanismo_retencion`. Es el oráculo de los dos sitios del SQL que clasifican (06 y 07).
- Lo retirado de R4 se borra con sus tests (§7); `importe_por_porcentaje` se queda (IVA/retención).

## 5. SQL de `07_devengo_pendiente.sql` (capa `tesoreria`, mismo fichero y orden)

1. `_dev_coef` desaparece, y con él la lectura de `stg.presupuesto` (R3) y su guarda de entrada.
2. `_dev_contrato`: contrato, IVA y retención del contrato con su fuente, y `retencion_mecanismo`
   del contrato (`k.retencion_mecanismo`); sin coeficiente.
3. `_dev_partida`: sin `coeficiente_*` ni `pendiente_con_coeficientes`; la guarda D6 se borra.
4. `_dev_reparto`: sin `hasta_con_coef` ni `importe_con_coef` (`partes`, `repartido`,
   `sin_perfil` y el `UNION`): el reparto es el de F-159 sobre `pendiente`.
5. Obra-mes: `iva_bruto`, `retencion_bruto`, `base_sin_iva`, `base_sin_retencion` sobre
   `r.pendiente`; `retencion_descuento_bruto` = `SUM(r.pendiente * r.retencion_porcentaje) FILTER
   (WHERE r.fuente_retencion = 'CONTRATO' AND r.retencion_mecanismo = 'DESCUENTO')`, `/ 100`
   redondeado al final como `importe_retencion_contrato`. Guardas R12: la de la obra-mes tras su
   `INSERT`; la del hueco sobre `_dev_hueco`, antes del `TRUNCATE` del corte (todo el fichero es
   una transacción: si falla, quedan las tablas de ayer).
6. `_dev_hueco`: fuera `media` y `MEDIA_OBRA`; `valorado` = `r.real_origen` con el IVA, la
   retención y el mecanismo del contrato; nueva CTE `descuento_facturado` = Σ `rc.cuo::NUMERIC(18,
   2)` de `raw.dvfrec rc` cuyo `rc.docide` es una `raw.dvf` del MISMO `JOIN raw.obr ON cenide` que
   `facturado`, con `tesoreria.fn_mecanismo_retencion(rc.reccla::INT) = 'DESCUENTO'`;
   `neto` con R6; el reparto del IVA y la retención del hueco, sobre `real_bruto` (venta sin
   coeficiente), y `retencion_pendiente_facturar_descuento` igual que la del contrato filtrada.
7. El corte publica `retencion_descuento_facturada` y `retencion_pendiente_facturar_descuento`;
   `real_origen_corte` ya existe y no cambia (es la misma Σ de `_dev_real`: un test lo fija).
8. Cabecera del fichero (lista «F-150, en VENTA»): los pasos 2 ter, 2 quater, 4, 5 y 6 bis
   reescritos con «F-175»; «Lee de» con `raw.dvfrec` y `raw.rec`, sin `stg.presupuesto`.

`00_setup.sql`, en este orden: `DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra;` (su
`venta_real_origen_con_coeficientes` impide el `DROP COLUMN`; `tesoreria` corre antes que
`ventas`), los `DROP COLUMN IF EXISTS` y los `ADD COLUMN IF NOT EXISTS` (idempotente; precedente
de `ALTER` en F-101 y F-150). `fn_mecanismo_retencion(c INT) RETURNS TEXT LANGUAGE sql IMMUTABLE`:
`CASE WHEN c IN (4, 5) THEN 'EFECTO' WHEN c = 1 THEN 'DESCUENTO' END`.

## 6. La receta y las hipótesis (`tesoreria.yaml`, `hipotesis_caja.yaml`)

- **Paso 1**: H26 = `venta_pendiente_facturar` = venta real a origen (ya en PEC) − (`facturado_origen`
  + `retencion_descuento_facturada`); lo facturado por delante no se cobra.
- **Paso 3 · COEFICIENTES**: «La venta ya va en PEC (Importe Origen, Control de Costes,
  2026-12-10): no se aplica ningún coeficiente. Lo certificado con coeficientes es de F-160».
- **Paso 5 · RETENCIÓN** (D3, D4), sobre la base sin IVA: `EFECTO` se descuenta de cada cobro y
  vuelve a los `dias_retencion` de la forma de cobro del contrato desde el documento (Sigrid lo
  hace así: 45 de 45); sin `dias_retencion`, H11. `DESCUENTO` (`importe_retencion_descuento`,
  `retencion_pendiente_facturar_descuento` y `retencion_descuento_facturada`) no genera efecto: se
  cobra en UNA factura final a H11 meses del fin de obra. Mecanismo NULL y bases de H10: H11, y se
  declara.
- **Paso 6 · IVA**: en `DESCUENTO`, el IVA de lo retenido va con la factura final (el del
  contrato de cada partida; hoy 0 % en las 13 obras con `RETESP` facturado: inversión del sujeto
  pasivo).
- **Paso 7 · CARTERA**: la retención `EFECTO` ya facturada está en `tesoreria.efectos` (PREVISTO):
  no se suma. La `DESCUENTO` facturada no está: se suma con el paso 5.
- `hipotesis_caja.yaml`: H26 (`descripcion` y `fuente_defecto`), H10 y H11 (`descripcion`) según
  R14. Siguen 30; `paso_receta` y unidades, iguales.
- `R-VENTA-COEFICIENTES` deja de nombrar `tesoreria` (ya no tiene columnas con coeficientes);
  `R-CAJA-HIPOTESIS.regla` gana una frase (venta sin coeficiente; retención por mecanismo, paso
  5). Su `resumen`, igual (presupuesto de F-147).

## 7. Tests

Nuevos, sin red ni BBDD (patrón de F-150: dominio como oráculo + texto del SQL):
- `tests/test_f175_dominio.py`: R4, R6, R9 (tabla de casos, bordes `None`, 0, negativos; R6
  con `facturado` negativo por rectificativas).
- `tests/test_f175_sql.py`: R1-R3, R5, R7, R8, R10-R12, R16 (columnas en `00_setup` y en los
  `INSERT`, `07` sin `stg.presupuesto` ni `coeficiente`, CTE del descuento con el mismo `JOIN` que
  `facturado`, la guarda R12 antes del `TRUNCATE` del corte, `fn_mecanismo_retencion` = dominio).
- `tests/test_f175_diccionario.py`: R13-R15, R17 (receta, YAML, fichas, reglas, versión, docs y,
  si existe la ruta hermana, `azure-apps`).

Adaptados (cada cambio citado en `progress/impl_F-175.md` con el R de F-150 que sustituye):
`test_f150_coeficiente.py` (R9, R11, R14 de F-150: se retira o se queda solo `importe_por_porcentaje`),
`test_f150_contrato.py` (`factor_coeficientes`), `test_f150_hueco.py` (`coeficiente_medio`, nueva
firma), `test_f150_sql.py` (columnas, D6, `_coeficiente_master`), `test_f150_diccionario.py` (R6,
R15 de F-150), `test_f159_reparto_envolvente.py` (las dos líneas de `hasta_con_coef`),
`test_f040_sql.py`, `test_f040_sandbox.py` y `test_f040_diccionario.py` (la vista), y
`test_f079_stg_consultable.py` si su lista de funciones cambia (no debería).

## 8. Riesgos y alternativas descartadas

1. **Orden con F-160** (en `in_progress`): F-160 añade el aviso F-175 a la ficha de la vista y
   reescribe `R-VENTA-COEFICIENTES`; F-175 retira la vista y edita esa regla. Conflictos de texto
   en `ventas.yaml` y `00_global.yaml` si se integran a la vez: D7.
2. **El test de frontera de F-160** (`tests/test_f160_frontera.py`, en su rama) exige «sin diff en
   `sql/tesoreria`» contra `git merge-base main HEAD`. Con F-160 en `dev` y `main` por detrás, la
   rama de F-175 lo pone en ROJO (y a cualquier feature futura que toque `tesoreria`, `stg` o
   `mart`). Debe acotarse en F-160 antes de integrarla; si no, en T1 de F-175 (D7).
3. **Columnas publicadas que desaparecen**: un consumidor que las lea (MCP, Power BI) falla al
   consultar. Alternativa descartada: dejarlas a coeficiente 1 (nombres que mienten, D1-b).
4. **`DROP VIEW` de `ventas` desde `tesoreria`**: necesario por el orden de `run-all`; el
   `05_vistas.sql` ya no la crea, así que no reaparece. Si F-175 se integrara ANTES que F-160, la
   receta se queda sin contraste hasta F-160 (D6-b lo evita).
5. **La factura final de `RETESP` ya emitida**: Sigrid no la marca. Si una obra ya facturó la
   devolución, `retencion_descuento_facturada` la contaría pendiente. En las 21 obras no hay
   `RETESP` negativo salvo rectificativas (−0,03 M EUR); se declara en la ficha.
6. **0690**: contrato `RETESP`, facturas `RET5`. El pendiente sigue al contrato (0,05 M EUR); se
   declara en `progress/` y no se corrige.
7. **Lo que el coeficiente doble hizo publicar**: ninguna cifra histórica se guarda (TRUNCATE +
   INSERT); lo que se dijo con la caja anterior lo avisa el humano a Control de Costes.

## 9. Frontera

**¿Cruza la frontera del proyecto? Sí.** Cambia el contrato público del datamart (columnas de
cuatro tablas de `tesoreria` y una vista de `ventas`), que consumen `mcp-bbdd` y Power BI. No
cambia ningún endpoint, variable de entorno ni recurso compartido de Azure, ni la lista blanca
del MCP. Se actualiza `azure-apps/datamart_seg_anual.md` (sección de la receta y tabla de
`ventas`), en commit aparte, con `git pull --rebase` antes; el push lo hace el humano.
**Límite de responsabilidad**: dentro del ETL (es corregir un ingrediente que ya publica).

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Cómo se quita el coeficiente de la venta | (a) retirar las columnas «con coeficientes», el coeficiente de partida y el master 9/11; IVA, retención y hueco sobre la venta tal cual; (b) dejar las columnas a coeficiente 1; (c) dejar el coeficiente publicado como dato sin uso en la receta | (a) | (a) (OK del humano 2026-12-10) |
| D2 · El `RETESP` ya facturado en el hueco | (a) facturado comparable = base + `RETESP`; lo retenido, aparte (`retencion_descuento_facturada`, 6,45 M EUR) y cobrado con la factura final; (b) dejarlo dentro del hueco (hoy: 4,79 M EUR cobrados el primer mes pendiente) | (a) | (a) (OK del humano 2026-12-10) |
| D3 · Calendario de la retención del pendiente | (a) `EFECTO` a los `dias_retencion` del contrato desde el documento (sin ellos, H11); `DESCUENTO` en una factura final a H11 tras el fin de obra; (b) hipótesis nueva H31 (`OPCION` `[SIGRID, FIN_OBRA]`, como H07 en el pago) para el `EFECTO`: 31 hipótesis; (c) las dos a H11, como hoy | (a) | (a) (OK del humano 2026-12-10) |
| D4 · Retención sin mecanismo (contrato sin `retide`, clase distinta de 1, 4, 5, o base de H10) | (a) H11 como hoy, y se declara; (b) tratarla como `DESCUENTO` | (a) | (a) (OK del humano 2026-12-10) |
| D5 · `coeficiente_contrato` (D14 de F-160) | (a) se retira de `tesoreria` con `factor_coeficientes`: la única composición, `ventas.fn_coeficiente_certificacion` (F-160); (b) se queda, recalculado con D14 y un test que lo compare con F-160; (c) se queda como está (dos definiciones) | (a) | (a) (OK del humano 2026-12-10) |
| D6 · `ventas.v_contraste_certificado_obra` | (a) se retira (D6 de F-160: la sustituye `ventas.contraste_obra`); (b) se redefine sobre `real_origen_corte` si F-175 se integra antes que F-160 | (a) | (a) (OK del humano 2026-12-10) |
| D7 · Orden con F-160 | (a) F-160 se integra primero, con su test de frontera acotado a su rama (lo arregla F-160), y F-175 se implementa sobre `dev`; (b) F-175 primero (D6-b y F-160 rebasa) | (a) | (a) (OK del humano 2026-12-10) |
