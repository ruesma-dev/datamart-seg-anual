<!-- progress/impl_F-160.md -->
# F-160 · Informe del implementer (`estandar`)

Rama `feature/F-160-ventas-contraste-fase2` (worktree del implementer). Commits, de
`59e8697` (T1) a `bdae2d5`, uno por tarea; pasada 2, de `0ae4377` a `119e246`. azure-apps: `c44c9be` (local, **sin push**).

## Qué cambió

`build_ventas` tiene un sub-paso nuevo, `contraste` (`06c_contraste.sql`), entre
`retencion_cliente` y `guardas`. Publica en `ventas` lo siguiente:

- `contraste_partida`, `contraste_contrato` y `contraste_obra` (tablas).
- `v_cobertura_contraste` y `v_cobertura_coeficientes` (vistas).

Sigue el criterio de Control de Costes. El producido es el «Importe Origen» (venta REAL de
`mart`, sin coeficientes). El certificado comparable es «ImpOri + coe»: el ámbito 5 en la fase
de corte por el coeficiente del contrato PROPIO de cada partida (`obrparpar.ctride`), redondeado
por partida. `07_guardas.sql` comprueba cuatro igualdades (R21). La vista antigua
`v_contraste_certificado_obra` no se toca (D6): su ficha avisa y remite (F-175).

## Ficheros

| Fichero | Qué |
|---|---|
| `etl_sigrid/domain/ventas_contraste.py` | Oráculo: constantes, coeficiente (D14), estado, corte, cuadre, modalidades, cobertura, mayoritario, clase (D4) y pista |
| `sql/ventas/00_setup.sql` | Cuatro funciones: `fn_coeficiente_certificacion`, `fn_cuadre_documentos`, `fn_clase_coeficiente` y `fn_pista_contrato` |
| `sql/ventas/06c_contraste.sql` | Guarda R20, temporales, las tres tablas (PK, o índice único NULLS NOT DISTINCT), las dos vistas y los `COMMENT` |
| `sql/ventas/07_guardas.sql` | Segundo bloque `DO`: las cuatro igualdades de R21 |
| `application/steps/build_ventas_step.py` | Sub-paso `contraste` y docstring (lee `stg` y `mart` por POSICIÓN); `depends_on` sin cambio |
| `config/diccionario/ventas.yaml`, `00_global.yaml` | Nueve fichas (5 objetos y 4 funciones), aviso F-175, `R-VENTA-COEFICIENTES` y `R-VENTAS-TRES-CIFRAS` reescritas, versión 87 |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` | Párrafo y línea del mapa (R27) |
| `specs/F-006-mcp-azure/design_detalle.md` | Enmienda de inventario: 348 objetos |
| `specs/F-160-*/design.md` | D2 marcada como confirmada (mensaje del líder) |
| `tests/test_f160_{dominio,sql,pipeline,frontera,diccionario,sandbox}.py` | Nuevos |
| Tests de F-040, F-104, F-147 y F-079 | Listas, recuentos y tope al día, cada cambio con su motivo en un comentario (detalle abajo) |
| `azure-apps/datamart_seg_anual.md` | Sección nueva del contraste (commit aparte `c44c9be`) |

## Decisiones e interpretaciones (la spec no las fijaba del todo)

1. El cuadre devuelve NULL si los dos lados son 0 o NULL. El porcentaje se mide sobre los documentos.
2. `estado_coeficiente` depende del valor: CON_COEFICIENTES si el coeficiente ≠ 1. Un `coestr` que
   solo trae `RET*` da 1 y SIN_COEFICIENTES (D12).
3. Una obra sin coeficiente mayoritario da la clase DENTRO. `modalidad_obra` ignora NO_RECONOCIDO.
   En el mayoritario, un empate se resuelve a favor del menor.
4. Los patrones de `pista_nombre` los definí yo, porque la spec no los daba: revisión de precios,
   contradictorios, orden de cambio/modificado/ampliación/mejora y «sin coef». Son solo
   informativos y ninguna cifra los usa.
5. El universo de partidas son las que tienen venta REAL o importe ≠ 0 en el ámbito 5 en la fase
   de corte. Un `ctride` colgante (sin fila en `obrctr`) da NO_RECONOCIDO.
6. Los documentos y las facturas con obra NULL quedan fuera.
7. El ámbito se lee en dos pasadas: el corte y luego un join indexado.
8. En contrato y obra, el certificado y el pendiente son SUM, con NULL si todos son NULL.
9. Columnas añadidas: `num_certificaciones` y `fase_corte_certificacion`. La guarda R20 también
   exige `tesoreria.fn_coeficientes(text)`. Esa función es plpgsql y no se resuelve al crearla.
10. Redondeo por cast `::NUMERIC(18, 2)` (half away from zero = `ROUND_HALF_UP` del oráculo), sin
    `ROUND(`, que los tests de F-040 prohíben en `ventas`.
11. PostgreSQL no admite `FULL JOIN … IS NOT DISTINCT FROM`. Por eso uso la unión de claves más
    LEFT JOIN.

### Desviaciones (justificadas)

- **La guarda R21 sale temprano** (`IF to_regclass('ventas.contraste_obra') IS NULL THEN RETURN`).
  La sandbox de F-040 no monta `stg` ni `mart` y excluye `06c`, igual que ya excluía `06b`. En el
  paso, 06c siempre corre antes, y si falla el paso para allí.
- **`LECTURAS_PARA_REANUDAR` (domain/reanudacion.py) no se toca.** `build_ventas` lee ahora
  `stg` y `mart`, pero `test_f040_r26_lecturas_para_reanudar_no_cambia` lo fija, y F-104 sentó
  el mismo precedente con `retenciones`. **Lo decide el líder.**
- **Frontera R23 acotada** (lo pidió el líder): el test del diff solo vigila en una rama
  `feature/F-160-*`. En cualquier otra rama o con HEAD desacoplado, `skip` con el motivo, para no
  bloquear F-175. Verificado: con HEAD desacoplado dio `11 passed, 1 skipped`.
  **Ojo:** `test_f104_r14_en_ventas_solo_06b_es_nuevo` tiene el mismo defecto de origen (mide
  contra `merge-base main`). Lo amplié con los tres ficheros de F-160, pero se romperá con la
  siguiente feature que toque `sql/ventas/`.
- **Tope de `contexto_bbdd` subido de 38.739 a 39.360** (+622 de enrutado: cinco fichas
  recomendadas nuevas, con 8 preguntas). El motivo está en el historial de
  `test_f147_presupuesto_contexto.py`.
- Tests de otras features tocados, cada uno con su motivo:
  - `test_f040_sql`, `_pipeline` y `_sandbox`: listas de ficheros y sub-pasos, y los mensajes
    «F-160 R21» de `07`.
  - `test_f040_diccionario`: de 22 a 31 objetos, y las cuatro funciones nuevas.
  - `test_f104_retenciones_cliente` y `test_f104_ventas_retencion`: ficheros permitidos y orden
    de sub-pasos.
  - `test_f079_stg_consultable`: las cuatro funciones inventariadas.

## D2 confirmada (mensaje del líder, 2026-12-10 tarde)

El SQL no cambió: los documentos ya eran a cuenta + coeficientes, es decir, base + RETESP. Caso
de control de la 0702 (factura 26/03/0039) en la sandbox: a cuenta 250.148,23 + coeficientes
63.470,36 = 313.618,59 = `totbas` 297.937,66 + RETESP 15.680,93 (en positivo desde la pasada 2,
O1). Mi observación sobre `facturado_origen` es el H2 de la review, resuelto como D15 (pasada 2).

## Fase RED (trazas reales)

**T1.** Comando: `.venv/Scripts/python.exe -m pytest tests/test_f160_*.py -q -p no:cacheprovider`,
antes del dominio:

```
ERROR tests/test_f160_dominio.py
E   ImportError: cannot import name 'ventas_contraste' from 'etl_sigrid.domain'
ERROR tests/test_f160_sql.py        (misma ImportError)
ERROR tests/test_f160_diccionario.py (misma ImportError)
ERROR tests/test_f160_sandbox.py    (misma ImportError)
```

`test_f160_pipeline.py` dio 4 failed: `ValueError: 'contraste' is not in list`, el docstring sin
`06c_contraste.sql`, la lista de ficheros ejecutados sin `06c` y SUCCESS donde se esperaba FAILED.
`test_f160_frontera.py` pasó, como debía: comprueba que no hay cambios. Esta traza del pipeline la
anoté resumida en su momento, no copiada entera.

**SQL tras T2, antes de T3** (`pytest tests/test_f160_sql.py`): `37 failed, 1 passed`, por ejemplo:

```
FAILED tests/test_f160_sql.py::test_f160_r24_las_cuatro_funciones_en_setup
E  AssertionError: ventas.fn_coeficiente_certificacion(f TEXT) RETURNS NUMERIC
E  assert 'CREATE OR REPLACE FUNCTION ventas.fn_coeficiente_certificacion(f TEXT) RETURNS NUMERIC' in "CREATE SCHEMA IF NOT EXISTS ventas; ..."
FAILED tests/test_f160_sql.py::test_f160_r5_coeficiente_quita_ret_y_llama_a_tesoreria
FAILED tests/test_f160_sql.py::test_f160_r5_d14_composicion_gg_bi_sumados_otros_y_baja_en_cascada
E  ValueError: substring not found          (06c no existía)
```

Luego, en verde: tras T3, `-k "r5 or r11 or r14 or r15 or r24"` daba 6 passed y 3 failed (las 3
que necesitan 06c). Tras T4 y T5, 36 passed y 2 failed (las dos de R21, por el `DO $$` que aún no
estaba en `07`). Tras T6, `38 passed`.

## Verificación (resultados reales)

- `test_f160_*` (sin la sandbox): dominio 112, SQL 38, pipeline, frontera y diccionario 21. Todo verde.
- **Sandbox (T12 adelantada)**, en un PostgreSQL 16.4 local de usar y tirar (initdb en el
  scratchpad, puerto 55432, trust):
  - `F160_SANDBOX_DSN=… pytest tests/test_f160_sandbox.py`: **78 passed**, sin skip.
  - `test_f040_sandbox` + `test_f104_sandbox` con DSN: **2084 passed**.
- F-040, F-104 y F-160 juntos (sin DSN): `662 passed` antes de los cambios del diccionario. Los
  de diccionario, F-006, F-147 y F-149, después: `1507 passed`.
- **Suite completa**, con el venv del repo principal y los tres DSN de sandbox:
  `114 failed, 16622 passed, 550 skipped en 3294 s (54:54)`. Desglose de los fallos:
  - 112 son tests de CLI que importan `main.py` y exigen `.env` (falta en el worktree):
    `ValidationError … SigridApiSettings base_url / function_key`.
  - 2 eran míos y están corregidos después: `test_f006_contexto` (recuentos de `current.md`:
    348 / 3055 / 175) y `test_f079` (inventario).
- **`bash harness/init.sh` en el worktree: exit 1.** Los KO son «Falta .env», «pytest en rojo»
  (el Python del sistema no tiene pytest) y la cobertura sin medir. Hay OK en PUERTA TAMAÑO
  (requirements 149/150, design 216/250), PUERTA CARRIL N/A y CAPA E2E N/A. **El líder pasa la
  puerta fuera, en una copia con `.env`.**

## Pasada 2 (review CHANGES_REQUESTED; H1 y D15 con OK del humano 2026-12-10)

Commits: `0ae4377` (H1 + H2, código y tests), `5acd2e2` (spec), `ae3eccf` (textos), `119e246` (O2).
- **H1.** `claves` de `_con_filas` suma las de `_con_fac` de las obras que ya están por partidas
  o documentos (D9 igual). Quinta igualdad en `07`: Σ `facturado_origen` de `contraste_obra` =
  Σ (`base` + `retencion_retesp`) de sus facturas. Sandbox: obra 504 (factura 1010 sin contrato
  y sin fila NULL; 1011 del contrato 705, sin partidas ni certificaciones), 505 solo con facturas,
  fuera (D9), y el estropeo de la quinta. Todo dentro de una transacción con ROLLBACK.
- **H2 = D15.** `facturado_origen` = Σ (`base` + `retencion_retesp`). La 0702 de la sandbox ya
  lleva su factura: facturado sube 313.618,59, lo mismo que los documentos, y
  `certificado_sin_facturar` no se mueve. R8, R12, R16 y R21 enmendados sin añadir líneas
  (requirements 149/150); D15 en `design.md` §9.
- **Textos.** `00_global` (comentario v87 y `R-VENTAS-TRES-CIFRAS`), cabecera y `COMMENT` de
  `06c`, fichas de `contraste_contrato`, `contraste_obra` y `v_cobertura_contraste`, y
  `current.md`. azure-apps no cambia: su texto no decía qué es lo facturado.
- **O1.** En `DATOS_F160`, el RETESP de `cerrec`/`dvfrec` cambia de signo (positivo, como Azure).
  Los datos de F-040 siguen igual. Cifras de la sandbox nuevas: (500, 700) facturado 105,11 y sin
  facturar 44,99; obra 500, 105,11 y 64,99.
- **O2.** `_base_comun` de `test_f104_retenciones_cliente` salta fuera de `feature/F-104-*`.
  Afecta a sus DOS tests de diff, porque el de `retenciones`/`tesoreria` rompería F-175. La
  lista de r14 vuelve a la original. **Ojo:** `test_f040_frontera` (`TOCADOS_DESPUES`) puede
  tener el mismo defecto; no lo he tocado.
- **RED** (`F160_SANDBOX_DSN=… pytest tests/test_f160_sandbox.py`, antes del SQL): `6 failed, 74 passed`
  ```
  E  At index 11 diff: Decimal('100.10') != Decimal('105.11')        (r8_r16, contrato 500/700)
  E  At index 10 diff: Decimal('100.10') != Decimal('105.11')        (r17, obra 500)
  E  {('AMBOS','AMBITO_POR_ENCIMA'): (..., Decimal('100.10'))} != {... Decimal('105.11'))}  (r18)
  E  Failed: DID NOT RAISE RaiseException                            (estropeo de la quinta)
  E  assert (Decimal('298037.76') - Decimal('100.10')) == Decimal('313618.59')   (0702, D15)
  E  Right contains 2 more items: {None: (Decimal('25'), ...), 705: (Decimal('36.75'), ...)}  (H1)
  ```
  En `test_f160_sql.py` (texto): `3 failed, 36 passed` (r12, r8 de las facturas y r21 de las cinco).
- **Verde:** `test_f160_sql` 39 passed. Sandbox 80 passed. F-040, F-104, F-160, F-006 fichas,
  F-147, F-149 y F-079, con los tres DSN: `4402 passed, 371 skipped` en 723 s.

## Pendiente

- **T11 (MANUAL)**: medir en Azure, en solo lectura y fuera de 00:00-05:00 UTC:
  - el `EXPLAIN ANALYZE` de las temporales y de `contraste_partida`;
  - las cifras de `design.md` §6;
  - la 0676-B (19.885.094,79 ± 0,05) y la 0702 (≈4,71 / 4,31 M€).

  No lo he hecho: el worktree no tiene `.env`. R28: si el sub-paso pasa de 4 min o se aparta más
  del 1 %, PARAR.
- **T13 (MANUAL, humano)**: despliegue y reinicio de `mcp-bbdd`.
- **T14**: `init.sh` en verde fuera del worktree (líder).
- Push del humano: datamart (rama) y azure-apps `c44c9be` (primero `pull`, luego `push`).
- Documento del ecosistema: `azure-apps/datamart_seg_anual.md`, SHA `c44c9be`.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | suite completa: 16.622 passed, 550 skipped, 114 failed (112 por falta de `.env`, 2 corregidos); F-160: 112 + 38 + 21 + pipeline/frontera en verde; sandbox 78/78 |
| Cobertura de líneas cambiadas | **sin medir** en el worktree: `PUERTA COBERTURA: falta la medición` (sin `requirements-dev` instalado en el Python del sistema). La mide `init.sh` del líder |
| Mutación | PENDIENTE de la pasada de campaña (`python -m harness.mutacion --feature F-160`, tras el APPROVED) |
| Tiempo de la suite | 3294 s (54:54), en serie y con las sandboxes |
| Capa e2e | N/A (`CAPA E2E: N/A`, sin `harness/servicios.json`) |
