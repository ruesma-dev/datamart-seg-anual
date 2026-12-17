<!-- progress/review_F-099.md -->
Revisión completa (pasada 1) · HEAD `ac708c5` · `git diff main...HEAD` · worktree `.claude/worktrees/f099`

# F-099 · Review · los contratos de obra con el cliente

**Veredicto: APROBADO**, condicionado a la puerta del líder (T15) y con **una decisión del humano
pendiente antes de `done`**: la subida de `PRESUPUESTO_MAX` (hallazgo 1), que va contra la letra de
R21. Ningún hallazgo es de código que deba volver al implementer; el 2 y el 3 son mejoras baratas.

**Rigor `estandar`** (declarado en `features.json`; sin `harness/rigor.local.json`, ni en el diff):
fase RED de los centrales, cobertura del umbral global, mutación INFORMATIVA (20 mutantes con semilla),
e2e informativa. Sin RM1-RM7 ni análisis de supervivientes (carril `estandar`).

**Lo que no ejecuté, por orden del líder**: `ARNES_SIN_CACHE=1 bash harness/init.sh` (sin `.env` en el
worktree; es T15, la está pasando el líder sobre `tmp/puerta-F-099`), la campaña (T14) y T13 (humano).

## Lo que ejecuté yo

- Los 34 ficheros de test que toca el diff (los cinco `test_f099_*` y los ajustados de F-040, F-066,
  F-074, F-085, F-090, F-097, F-138, F-140, F-147, F-150, F-156, F-160, F-166, F-168, F-169, F-175),
  con el `.venv` del checkout principal: **1.427 passed, 2.243 skipped (sandboxes sin DSN), 0 failed**
  en 154 s.
- **Sandbox SQL propia** (PostgreSQL 16 desechable en mi scratchpad, puerto 55498, parado al acabar):
  `tests/test_f099_sandbox.py` **18 passed** en 42 s; y las de F-040, F-160 y F-169 con el mismo DSN:
  **2.223 passed**, 0 failed, en 385 s.

## Checkpoints

- C1 `[ ]→pendiente T15`: no la lancé (orden del líder). Mi parte (34 ficheros + sandboxes) en verde.
  El impl declara 22 rojos de `test_f006_comandos`/`r9_frescura` por falta de `.env`: los decide la puerta.
- C2 `[x]`: una activa (F-099 `in_review`), rama `feature/F-099-expedientes-obra`, F-179 en `todo`.
  Menor: el epígrafe de `current.md` dice «F-099 `in_progress`»; el cuerpo sí dice que pasa a revisión.
- C3 `[x]`: dominio puro (`contratos_venta.py` sin imports de fuera; `documento_adjuntos.py` importa
  dominio). Ruta en primera línea en los 14 ficheros nuevos; sin `print`, sin secretos. Semántica
  Sigrid: `obrctr` no es un `con` (R6), `fn_fecha`, importes a `NUMERIC(18,2)` sin `ROUND`. Ficheros:
  los de design §4-§5, más `specs/F-006-mcp-azure/design_detalle.md` (inventario 375), que piden sus tests.
- C3 bis `N/A`: no entra ningún documento de fuera. C3 ter `[x]`: la aprobación del humano consta con
  fecha y cita en `current.md`; las mediciones de §6 llevan fecha, hora y origen (Azure/Sigrid).
- C3 quater `[x]`: `azure-apps` `e7b90e7` toca SOLO `datamart_seg_anual.md` (+29/-1), commit aparte,
  sin push (`e7b90e7` no está en `origin/main`), SHA en `impl_F-099.md`; el contenido
  coincide con la Frontera (design §12): objetos nuevos, dos columnas de tesorería, `abrir_adjunto` F-040.
- C4 `[x]`: cada R1-R23 con su test (tabla abajo); los unit no tocan red ni BBDD (R23: la sandbox
  salta sin DSN); T13 MANUAL con comandos exactos en `tasks.md` y en el impl. Sin dobles nuevos.
- C4 bis: RED `[x]` (trazas reales por tarea; T5 es una RED de existencia, dicho por el implementer);
  cobertura `pendiente T15`; mutación `N/A por nivel` (informativa, T14); «Evidencias» `[x]` con los
  cuatro números (cobertura y mutantes, PENDIENTE de T15/T14); capa e2e `N/A`: ningún requisito
  `(capa: e2e)`.
- C4 ter `N/A`: sin `harness/rutas_sensibles.json` declarado.
- C5 `[x]`: T2-T12 `[x]`, un commit `F-099 Tn:` por tarea (T11+T12 juntas, justificado); árbol limpio.

## Cobertura requisito -> test

| Req | Tests |
|---|---|
| R1 | `test_f099_sql::r1_*` (orden de columnas, sin filtro, recuentos antes de unir, `tex`); sandbox `r1_*` |
| R2 | `sql::r2_ninguna_columna_de_lo_pactado`; sandbox `r2_lo_pactado_no_esta`; `diccionario::r2_r6_r9` |
| R3 | `sql::r3_*` (tres); `diccionario::r3_tesoreria_sus_dos_columnas_al_final`; `test_f175_*` (orden) |
| R4 | `sql::r4_*`; sandbox `r4_el_cliente_de_ventas_clientes` (persona física sin código) |
| R5 | `sql::r5_*`; `dominio::r5_clases_contrato_vacias...`; sandbox `r1_r5_la_ficha_del_800` |
| R6 | `sql::r6_sin_estado_de_documento_procesos_ni_memo`; `diccionario::r2_r6_r9` |
| R7-R9 | `sql::r7_r9_*`, `r8_r9_*`, `r9_las_gestiones_no_se_leen`; `ingesta::r7_r9_*`; sandbox `r7_r9_las_pestanas` |
| R10 | `sql::r10_*`; sandbox `r10_falta_una_tabla_y_lo_dice` |
| R11-R13 | `sql::r11_*`, `r12_*`, `r13_*`; `dominio::r12_*`, `r13_*` (ciclo, tope 50, padre ausente); sandbox `r11_r13_igual_al_oraculo_partida_a_partida` |
| R14 | `sql::r14_*`; sandbox `r14_la_venta_por_contrato` (redondeo por partida), `r14_cuadra_con_stg_presupuesto` |
| R15 | `sql::r15_*` (facturas, certificaciones, mismo nombre y posición) |
| R16 | `ingesta::r16_*` (obra en la ingesta, familias de compras intactas, filtros del dominio) |
| R17-R19 | `sql::r17_*`, `r18_*`, `r19_*`; `dominio::r18_*`; sandbox `r17_r18_igual_al_oraculo`, `r17_r19_las_filas`, `r17_los_tipos_son_los_de_compras`, `r17_la_guarda_de_huerfanos` |
| R20 | `sql::r20_*`; sandbox `r20_un_recuento_que_no_cuadra` (que además prueba que las guardas previas de `07` pasan con los objetos nuevos) |
| R21 | `diccionario::r21_*` (fichas = columnas del SQL, raw, punteros, v93, presupuesto); `test_f147` |
| R22 | `diccionario::r22_architecture`, `r22_mapa_de_claude_md`, `r22_azure_apps` |
| R23 | todos los `test_f099_*` salvo la sandbox, que salta sin `F099_SANDBOX_DSN` |

## Los puntos que pidió el líder

- **`ventas.documento_adjuntos` (R17-R19) `[x]`.** `06g`: `JOIN raw.con ... tip = 42` + `JOIN raw.auxgra
  ... btrim(a.cod) = 'DG'`; `tipo_documento_venta` = ADENDA si `strpos(upper(btrim(res)),'ADENDA') > 0`,
  si no CONTRATO si `starts_with(..., 'CONTRATO')`, y `WHERE tipo_documento_venta IS NOT NULL`: entra
  EXACTAMENTE DG + «empieza por CONTRATO o contiene ADENDA». `documento_id` = `obra_id` = `r.con`;
  `contrato_id` por `LEFT JOIN` a las obras con `count(*) = 1` en `raw.obrctr`. El oráculo
  (`strip(" ").upper()`) es el mismo que `upper(btrim())`, y la sandbox los compara fila a fila.
- **`contrato_nombre` (R15) `[x]`.** `02_facturas.sql`: `LEFT JOIN raw.obrctr kc` (antes `raw.con`) y
  `kc.res`; `03_certificaciones.sql`: `oc.res` del `raw.obrctr oc` que ya existía, quitado el `raw.con
  kc`. Mismo nombre y posición.
- **Datos personales `[x]`.** Barrido del diff añadido (NIF/NIE/CIF, correos, nueves cifras): cero
  coincidencias. Los fixtures de la sandbox son sintéticos («Persona de contacto», «REF-1»). §6 de
  `spec_F-099.md` solo trae agregados. El único nombre propio es el del peticionario de negocio, como en
  todas las specs del repositorio; ningún nombre, NIF ni código de persona sacado de Sigrid.
- **Decisiones 1-9 del implementer.** 1 `[x]`: el primer antecesor con contrato gana; igual en oráculo,
  SQL y sandbox. 2: ver hallazgo 4. 3 `[x]`: R1 pide «todas las fechas de Fechas y plazos» y R2 veta el
  INICIO de garantía; `fecfingar` y `fecdevret` no están en `tesoreria`, así que no hay dos copias.
  4 `[x]`: `DG` es lo que se lee. 5 `[x]`: R14 no limita ámbitos; T13 agrupa por ámbito. 6: hallazgo 1.
  7, 8, 9 `[x]`: justificados y verificados por los tests que corrí.

## Hallazgos

1. **MAYOR (decisión del humano, no del código) · R21.** `tests/test_f147_presupuesto_contexto.py:176`
   sube `PRESUPUESTO_MAX` de 39.917 a 40.575 (+658), y R21 dice que el tope «se respeta». Mi criterio:
   es la práctica del repositorio (más de una docena de subidas «con motivo» en la historia del test; F-168 y F-176 lo
   hicieron igual) y el motivo es sólido (nueve fichas recomendadas; recortado de +1.213 a +658 antes de
   subir), pero **va contra la letra de una spec que aprobó el humano**: no lo puede dar por bueno el
   líder ni yo. Precedente exacto: F-168, «aceptado por el humano frente a R25» (`history.md`). Que
   conste su OK en `progress/` antes de `done`; si no lo da, la salida es dejar sin recomendar las cinco
   pestañas (se llega a ellas desde `ventas.contratos`) y volver a medir.
2. **MENOR · coherencia.** `06f_partida_contrato.sql`, vista `v_venta_contrato`: `k.cod AS
   codigo_contrato` va SIN `BTRIM`, mientras `ventas.contratos` y `ventas.partida_contrato` publican
   `NULLIF(BTRIM(o.cod), '')`. El fixture de la sandbox (`' PPAL '`) es justo ese caso: el mismo
   contrato sale con dos códigos distintos en objetos de la misma feature. (`06c_contraste` de F-160
   tampoco recorta, así que no es regresión.) Arreglo de una línea; no bloquea.
3. **MENOR · robustez.** `tesoreria/00_setup.sql`: `retencion_codigo VARCHAR(24)`, y `raw.con.cod` es
   «Texto de 48» en `sigrid_tablas.md`. Un recargo de código largo tumbaría `build_tesoreria` («value
   too long»). Los códigos medidos son cortos (RET5, RETESP) y la tabla ya usa `VARCHAR(24)` para otros
   códigos de `con`; `TEXT` o `VARCHAR(48)` lo quita de en medio. No bloquea.
4. **OBSERVACIÓN · decisión 2 (`observaciones` en las cinco pestañas).** La acepto: R7-R9 enumeran
   contenido sin cerrar la lista, y design §3 ingiere el `tex` de las cinco «para R7-R9»; traerlo y no
   publicarlo no tendría sentido. Pero T1m midió datos personales solo en `obrctr`, no en el `tex` de las
   hijas (texto libre, más de 836 filas). Lo cubre D2 («no hay confidencialidad»), y conviene decirlo en la
   segunda parada para que el humano lo vea.
5. **OBSERVACIÓN · `raw`.** R16 trae a `raw.rcg`/`raw.gra` TODOS los enlaces de la obra, incluida la
   clase PRO (propietarios, 84 documentos en 4 obras): nombre de fichero y descripción, solo metadatos.
   Es D6 y design §3, aprobados; lo apunto porque el comentario de `rcg` en `tables_sigrid.yaml` recuerda
   que «el MCP lee `raw`». Para F-179 más que para aquí.
6. **OBSERVACIÓN · T13.** Las sandboxes usan los tipos de `sigrid_tablas.md` (los comprobé para
   `pagdia`, `forrev`, `codctr`, `parpre`, `entper`: texto; `intmor`, `plaini`, `dur`: real), pero solo
   la ingesta real los confirma: T13 sigue siendo la única prueba contra Sigrid, y cronometra el
   recursivo de `06f` sobre 401.481 filas.

## Para el líder

- Antes de `done`: puerta T15 en verde (cobertura incluida), campaña T14 (informativa), T13 del humano
  y su OK explícito al hallazgo 1. Los hallazgos 2 y 3 se pueden arreglar sin nueva pasada completa
  (revisión incremental de una línea cada uno) o dejarse anotados.
- Sandboxes vecinas (F-040, F-160, F-169) con mi DSN: **2.223 passed** en 385 s, 0 failed.
