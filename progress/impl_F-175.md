<!-- progress/impl_F-175.md -->
# F-175 · Informe del implementer · la caja sin coeficiente doble y la retención por mecanismo

Rama `feature/F-175-caja-coeficiente-doble` (worktree del subagente, sin `.env`). Spec aprobada
el 2026-12-10 (D1-D7 en la opción a). Rigor: `critico` en `harness/features.json` (el líder dijo
`estandar` al lanzarme; se aplicó lo más exigente: fase RED en todos los requisitos centrales).

## Qué cambió

- **Dominio** (`etl_sigrid/domain/proyeccion_caja.py`): fuera `factor_coeficientes`,
  `coeficiente_venta`, `_coeficiente_master`, `importe_con_coeficiente`, `coeficiente_medio`,
  `FUENTES_COEFICIENTE`, `AMBITO_COEFICIENTE` y `FUENTE_MEDIA_OBRA` (R4). Nuevos
  `MECANISMOS_RETENCION`, `CLASES_EFECTO`, `CLASE_DESCUENTO`, `mecanismo_retencion` (R9) y
  `hueco_facturacion(real, facturado, retencion_descuento=None)` con lo facturado comparable (R6).
- **SQL de `tesoreria`**: `00_setup.sql` tira `ventas.v_contraste_certificado_obra` antes de los
  `DROP COLUMN IF EXISTS` de las ocho columnas retiradas (R16, R1, R2, R5, R7), crea
  `tesoreria.fn_mecanismo_retencion` y añade al final las cinco columnas nuevas. `06` sin
  `coeficiente_contrato`, con `retencion_mecanismo` (R10). `07`: fuera `_dev_coef`,
  `stg.presupuesto` y la guarda D6 (R3); IVA y retención sobre `r.pendiente` (R2);
  `importe_retencion_descuento` (R11); hueco con `retencion_descuento_facturada` de `raw.dvfrec`
  (mismo `JOIN` que lo facturado) y `retencion_pendiente_facturar_descuento` (R7, R8); guardas R12
  (obra-mes y hueco, antes del `TRUNCATE` del corte).
- **`ventas/05_vistas.sql`**: ya no crea la vista; conserva su `DROP VIEW IF EXISTS ... CASCADE` (D6).
- **Diccionario**: `tesoreria.yaml` (receta pasos 1, 3, 5, 6 y 7; fichas de las cuatro tablas con las
  columnas nuevas al final y sin las retiradas; ficha de `fn_mecanismo_retencion`), `ventas.yaml`
  sin la ficha de la vista, `00_global.yaml` v88 (`R-VENTA-COEFICIENTES` sin `tesoreria`, frase
  nueva en la `regla` de `R-CAJA-HIPOTESIS`, `resumen` intacto). `config/hipotesis_caja.yaml`: H10,
  H11 y H26 (fuente: 2,61 M EUR en 21 obras, 2026-12-10); siguen 30, ningún `paso_receta` cambia.
- **Documentos**: `docs/ARCHITECTURE.md` (receta y F-160), mapa de `CLAUDE.md`,
  `azure-apps/datamart_seg_anual.md` (commit aparte **`289325b`** en `azure-apps`, sin push; el
  `pull --rebase` de antes y de después, sin conflicto); corrección de cifras tras el review en **`e7e8ff9`** (commit nuevo, no
  reescribe `289325b`; entre los dos hay un `1f91ae1` local de otro proyecto, F-077, que no es de F-175) y `progress/current.md` (T12).

## Commits (rama)

`3789e5d` T1 · `455a39d` T2 · `eda8cb9` T3 · `ce665f9` T4 · `64acb92` T5 · `be8b49b` T6 ·
`84dc65d` T7 · `c3bf2c9` T8 · `753a7b7` T9-T10 (un commit: `test_f150_diccionario` cruza diccionario
y `ARCHITECTURE.md`) · `3edb48e` T12 · `2bc18cb` tests N18/F-158 · y el del cierre (estado `in_review`).

## Ficheros tocados

- Código: `etl_sigrid/domain/proyeccion_caja.py`, `sql/tesoreria/00_setup.sql`,
  `sql/tesoreria/06_condiciones_contrato_cliente.sql`, `sql/tesoreria/07_devengo_pendiente.sql`,
  `sql/ventas/05_vistas.sql`.
- Configuración: `config/hipotesis_caja.yaml`, `config/diccionario/{tesoreria,ventas,00_global}.yaml`.
- Tests nuevos: `tests/test_f175_dominio.py`, `tests/test_f175_sql.py`, `tests/test_f175_diccionario.py`.
- Tests adaptados (cada uno con su porqué en el docstring o en un comentario `F-175`):
  `test_f040_frontera.py` (T1: solo en su rama, como `119e246`), `test_f150_coeficiente.py`
  (R9, R11, R14 de F-150: solo queda `importe_por_porcentaje`), `test_f150_contrato.py`
  (`factor_coeficientes`), `test_f150_hueco.py` (sin `coeficiente_medio`), `test_f150_sql.py`
  (columnas, 06 y 07 sin coeficiente; ocho tests sustituidos por comentarios `# F-175 retira`),
  `test_f150_diccionario.py` (R3, R6, R15 de F-150), `test_f159_reparto_envolvente.py`,
  `test_f040_sql.py`, `test_f040_sandbox.py`, `test_f040_diccionario.py` (la vista, R19 de F-040),
  `test_f160_diccionario.py` (R25 de F-160: el aviso ya no hace falta), `test_f160_dominio.py`,
  `test_f079_stg_consultable.py` (inventario: `fn_mecanismo_retencion`).
- Documentos: `docs/ARCHITECTURE.md`, `CLAUDE.md`, `progress/current.md`, este informe.

## Desviaciones respecto a la spec (justificadas)

1. `test_f160_dominio.py` no estaba en la lista de adaptados: su caso R5/D14 (la 0316) afirmaba
   `factor_coeficientes`, que R4 retira. Se quitó solo esa aserción.
2. La ficha de la vista sale de `ventas.yaml` en T7 y no en T9: `test_f040_diccionario` exige ficha =
   objeto del SQL, y T7 no se podía verificar sin ella.
3. `test_f079_stg_consultable.py`: una función nueva no recomendada debe estar en su inventario.
4. `test_f140_sql.py`, `test_f150_personal_n18.py`, `test_f158_reparto_personal.py` y
   `test_f028`/`test_f006_punteros` (indirectos): ver «Salida de los tests».
5. `test_f040_sandbox.py`: se quitó el stub de `tesoreria.devengo_corte_obra` (la vista que lo leía
   ya no existe).
6. Ninguna en el SQL ni en el dominio. La ficha de `contraste_obra` nombra la vista sin esquema
   (`v_contraste_certificado_obra`), porque `test_f160_diccionario` la exige y `test_f006_punteros`
   prohíbe punteros a objetos inexistentes.

## Riesgo para el reviewer

La guarda R12 del hueco (retención `DESCUENTO` ponderada ≤ retención total ponderada) podría saltar
en una obra que mezcle contratos `DESCUENTO` y `EFECTO` con venta real NEGATIVA en alguna partida
(el peso deja de ser convexo). Implementada como dice la spec; si salta, tumba `build_tesoreria`
antes de borrar nada. La verificación MANUAL T13 lo dirá con los datos reales.

## Fase RED (trazas reales)

**T2 · dominio** — `python -m pytest tests/test_f175_dominio.py` antes de T3:

```
E   TypeError: hueco_facturacion() takes 2 positional arguments but 3 were given
tests\test_f175_dominio.py:73: TypeError: hueco_facturacion() takes 2 positional arguments but 3 were given
FAILED tests/test_f175_dominio.py::test_f175_r9_mecanismo_por_clase[15-None]
FAILED tests/test_f175_dominio.py::test_f175_r9_todo_mecanismo_es_uno_de_los_dos
36 failed, 6 passed in 1.19s
```

Tras T3: `42 passed` (y los adaptados de F-150/F-160: 202 passed).

**T4 · SQL** — `python -m pytest tests/test_f175_sql.py` antes de T5-T7:

```
E   AssertionError: assert 'ALTER TABLE tesoreria.condiciones_contrato_cliente DROP COLUMN IF EXISTS coeficiente_contrato;' in ' CREATE SCHEMA IF NOT EXISTS tesoreria; ... personal_irpf_ss_pendiente NUMERIC(18,2);'
E   AssertionError: assert 'ALTER TABLE tesoreria.devengo_pendiente_partida DROP COLUMN IF EXISTS coeficiente_venta;' in ' CREATE SCHEMA ...'
E   assert 'stg.presupuesto' not in "-- etl_sigr...resa_id.';\n"
FAILED tests/test_f175_sql.py::test_f175_07_los_comment_dicen_f175_y_no_coeficientes[devengo_corte_obra]
60 failed, 4 passed in 2.74s
```

Tras T6: 1 fallo (R16, la vista); tras T7: todos en verde.

**T8 · diccionario y documentos** — `python -m pytest tests/test_f175_diccionario.py` antes de T9-T11:

```
E   AssertionError: PEC
E   AssertionError: `EFECTO`
E   AssertionError: receta: nombra fuente_coeficiente
E   KeyError: 'fn_mecanismo_retencion'
E   AssertionError: assert not ['tesoreria.devengo_pendiente_partida', 'tesoreria.devengo_pendiente_obra_mes', 'tesoreria.devengo_corte_obra']
E   AssertionError: ARCHITECTURE (receta): nombra coeficiente_venta
E   AssertionError: azure-apps: nombra coeficiente_venta
24 failed, 1 passed in 2.02s
```

Tras T9-T11: `25 passed` (con `test_f150_diccionario.py`: 66 passed).

## Verificación contra un Postgres real (de usar y tirar, PostgreSQL 16 local en el scratchpad)

- `00_setup.sql` dos veces seguidas, `06` y `07` (cada uno en una transacción, como el paso): sin
  error, y 0 columnas retiradas en `information_schema`.
- **Migración desde `main`**: esquema y vista de `main` construidos primero, luego los SQL de F-175:
  `00` tira la vista y las columnas sin error; `06` y `07`, en verde. (El `05_vistas.sql` de `main`
  ejecutado DESPUÉS de `00` nuevo falla al no encontrar la columna: por eso `00` tira la vista y el
  `05` nuevo ya no la crea.)
- **Cifras de un caso a mano** (obra con un contrato RETESP 5 %, uno RET5 5 % y una partida sin
  contrato): `retencion_mecanismo` DESCUENTO / EFECTO / NULL; obra-mes nov: pendiente 1.800,00, IVA
  336,00, retención 80,00, de ella DESCUENTO 30,00, base sin retención 200,00; corte: real 1.800,00,
  facturado 1.430,00 (con una rectificativa), `retencion_descuento_facturada` 70,00, hueco 300,00
  (= 1.800 − 1.500), retención del hueco 15,00 y su parte DESCUENTO 6,67. Todo cuadra a mano.
- Sandboxes de F-040 (2072 passed), F-104 y F-160 (92 passed) contra ese Postgres, en verde.

## Salida de los tests (sin BBDD)

Suite completa en el worktree (sin `.env`), `python -m pytest tests`: **14538 passed, 120 failed,
2721 skipped en 4279 s (1 h 11 min)**. De los 120:

- 7 eran de F-175 y están corregidos y verificados después: `test_f150_personal_n18` (3: las
  columnas nuevas van detrás y la guarda D6 ya no existe), `test_f158_reparto_personal` (1:
  `importe_con_coef`), `test_f006_punteros` (la ficha de `contraste_obra` citaba la vista retirada),
  `test_f028` (la frase «la venta tal cual» del mapa de `CLAUDE.md` le robaba el párrafo «tal
  cual»: reescrita) y `test_f006_contexto` (recuentos v88 en `current.md`: 348 objetos, 3044
  columnas, 174 de consumo). Reejecutados: en verde.
- Los **113 restantes** (21 ficheros: CLI con `SigridApiSettings` sin `.env`, huellas, `check-*`,
  `test_f006_reglas` r9, `test_f025_huella`, `test_f067_reset`...) fallan **igual en un checkout
  limpio de `main`** en esta misma máquina (21 ficheros: 113 failed, 1050 passed): son del entorno
  sin `.env`, no de F-175. La puerta real es la del líder.

Antes, `test_f140_sql.py` (2: `DROP VIEW` del setup y la lectura de `stg.presupuesto`) adaptado.

## Verificaciones MANUAL pendientes

- **T13 y T14** (tras la nocturna con la imagen nueva, solo lectura): comandos exactos y la tabla
  «antes» en `progress/current.md`. Aquí irá la tabla obra a obra antes / después (R18).
- `python main.py check-diccionario` necesita BBDD: no se pudo correr en el worktree (sin `.env`).
- **T15**: `bash harness/init.sh` lo pasa el líder en una copia con `.env`.

## Qué queda fuera

La caja proyectada (F-151), el `RETESP` del pago, la revisión de precios (F-040) y el contraste
(F-160). El push de la rama y de `azure-apps` `289325b` lo hace el humano.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados (worktree sin `.env`) | 14538 passed, 120 failed (7 de F-175, corregidos; 113 iguales en `main` sin `.env`), 2721 skipped |
| Tests nuevos de F-175 | 42 dominio + 64 SQL + 25 diccionario |
| Sandboxes con Postgres local | F-040 2072 passed; F-104 + F-160 92 passed |
| Cobertura de las líneas cambiadas | PENDIENTE de la puerta del líder (`PUERTA COBERTURA` de `init.sh`) |
| Mutantes generados / supervivientes | 12 de dominio y 35 de SQL (manual) / **0 supervivientes** (`progress/mutacion_F-175.md`). La campaña OFICIAL (`--workers 1 --timeout 2400`) salió con código 3 sin evaluar nada: la base está en rojo sin `.env`. **PENDIENTE de que la lance el líder; T16 sin marcar** |
| Tiempo de la suite | 4279 s en el worktree (secuencial); el de la puerta, del líder |
| Capa e2e | N/A: ningún requisito `(capa: e2e)` |

## Cambios del review (CHANGES_REQUESTED, `progress/review_F-175.md`)

- `00_global.yaml`, `motivo` de `R-VENTA-COEFICIENTES`: fuera «de 2,61 a ~15 M EUR» (falso). Ahora,
  las cifras de `design.md` §1: con el coeficiente el hueco publicado subía de 7,40 a 20,76 M EUR en
  las 21 obras; el paso de 7,40 a 2,61 es el RETESP facturado (D2). Aserto nuevo en
  `test_f175_r15_r_venta_coeficientes_sin_tesoreria`: exige 7,40, 20,76 y D2, y prohíbe «~15».
- `azure-apps/datamart_seg_anual.md`: la misma cifra, corregida en `e7e8ff9` (sin push).
- Buscado «~15» en lo demás que tocó F-175 (H26, `tesoreria.yaml`, `ARCHITECTURE.md`, `CLAUDE.md`,
  `current.md`): no aparece como cifra del hueco (en `current.md` solo queda la nota histórica de
  F-150 del 2026-10-28, cierta entonces, que F-175 no tocó).
- Tests dirigidos tras el cambio (`test_f175_*`, `test_f150_diccionario`, `test_f006_*`, `test_f028`):
  **3275 passed, 22 failed, 367 skipped (791 s)**. Los 22 son `test_f006_comandos` (21, CLI con
  `SigridApiSettings` sin `.env`) y `test_f006_reglas` r9, los mismos que fallan en `main` limpio sin
  `.env` (ver «Salida de los tests»); todos los de F-175 en verde.
