<!-- progress/review_F-099.md -->
Revisión de evidencias desde 37d5e8b (pasada 2) · HEAD `79fe09c` · worktree `.claude/worktrees/f099`
Pasada 1: revisión completa, HEAD `ac708c5`, `git diff main...HEAD`

# F-099 · Review · los contratos de obra con el cliente

**Veredicto: APPROVED (pasada 2)**, condicionado a que la puerta completa salga verde sobre `79fe09c`.
Pasada 1: APROBADO, condicionado a T15 y al OK del humano al hallazgo 1 (ya dado). Abajo, «Pasada 2».

**Rigor `estandar`** (declarado en `features.json`; sin `harness/rigor.local.json`, ni en el diff):
fase RED de los centrales, cobertura del umbral global, mutación INFORMATIVA (20 mutantes con semilla),
e2e informativa. Sin RM1-RM7 ni análisis de supervivientes (carril `estandar`).

## Lo que ejecuté en la pasada 1

Los 34 ficheros de test del diff: **1.427 passed, 2.243 skipped, 0 failed**. Sandbox propia (PostgreSQL 16
desechable): F-099 **18 passed**; F-040, F-160 y F-169 **2.223 passed**. Ni puerta, ni campaña, ni T13.

## Checkpoints (pasada 1; lo pendiente se resuelve en «Pasada 2»)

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

## Los puntos que pidió el líder (pasada 1)

- **R17-R19 `[x]`**: entra EXACTAMENTE DG + «empieza por CONTRATO o contiene ADENDA»; ADENDA decide antes;
  `contrato_id` solo con un contrato en la obra; el oráculo y el SQL, iguales fila a fila.
- **R15 `[x]`**: `contrato_nombre` sale de `raw.obrctr.res`, mismo nombre y posición en las dos tablas.
- **Datos personales `[x]`**: barrido del diff sin coincidencias; fixtures sintéticos; §6 solo agregados.
- **Decisiones 1-9 del implementer**: 1, 3, 4, 5, 7, 8 y 9 `[x]`; la 2, hallazgo 4; la 6, hallazgo 1.

## Hallazgos de la pasada 1

1. **MAYOR (decisión del humano) · R21 · CERRADO.** `PRESUPUESTO_MAX` subía de 39.917 a 40.575 contra la
   letra de R21. OK del humano el 2026-12-18 en `current.md`, con holgura: 41.500.
2. **MENOR · CERRADO (`1f5ed89`).** `v_venta_contrato.codigo_contrato` iba sin `BTRIM`.
3. **MENOR · CERRADO (`1f5ed89`).** `retencion_codigo VARCHAR(24)` frente a los 48 de `raw.con.cod`.
4. **OBSERVACIÓN · decisión 2 (`observaciones` en las cinco pestañas).** La acepto: R7-R9 enumeran
   contenido sin cerrar la lista, y design §3 ingiere el `tex` de las cinco «para R7-R9»; traerlo y no
   publicarlo no tendría sentido. Pero T1m midió datos personales solo en `obrctr`, no en el `tex` de las
   hijas (texto libre, más de 836 filas). Lo cubre D2 («no hay confidencialidad»), y conviene decirlo en la
   segunda parada para que el humano lo vea.
5. **OBSERVACIÓN · `raw`.** R16 trae a `raw.rcg`/`raw.gra` TODOS los enlaces de la obra, incluida la
   clase PRO (propietarios, 84 documentos en 4 obras): nombre de fichero y descripción, solo metadatos.
   Es D6 y design §3, aprobados; lo apunto porque el comentario de `rcg` en `tables_sigrid.yaml` recuerda
   que «el MCP lee `raw`». Para F-179 más que para aquí.
6. **OBSERVACIÓN · T13 · CERRADO.** Los tipos reales solo los confirmaba la ingesta: hecho, sin fallos.

## Pasada 2 · evidencias

**Ejecutado**: f099 (sin sandbox), f147, f085, f138, f040_sql y f109: **330 passed, 2 skipped**. La puerta no.

- **Cambios `[x]`.** H2 y H3 bien y con test; `GROUP BY k.cod` no altera filas (agrupa por `contrato_id`).
  Censos 102 -> 111 (+9). La ficha de `codigo_contrato` ya manda cruzar por `contrato_id`. 41.500 deja
  925 de holgura, bajo los 1.000 del trinquete. Desde `c7cf953` no cambia ni Python ni SQL de producción.
- **T13 / R18 `[x]`.** El log confirma las doce ingestas, los dos build en SUCCESS, los tiempos y las filas
  (982; 403.489; 158 = 127 + 31). Las consultas no están en el log: esas cifras las acepto del informe; las
  de la 0700 coinciden con F-160 §8.2. **31 adendas es lo correcto**: R18 pide «contiene ADENDA», sin
  exigir «CONTRATO», y así lo hacen dominio, SQL y sandbox; lo errado era la medida previa.
- **T14: vale como informativa.** Recalculado: 35 mutantes, 16 candidatos, todos existen. El aborto oficial
  consta (base roja en `test_f059`). Juez estrecho: no infla los muertos. **Los 3 supervivientes son
  equivalentes**: cero diferencias en 40.000 árboles al azar, también con padre 0. El #10 exige un contrato
  0, que `06f` convierte en NULL (`NULLIF(ctride, 0)`); el #4, solo mientras `CLASES_CONTRATO` esté vacío.
- **Checkpoints**: C3 ter y C4 `[x]`; C4 bis: cobertura `[x]` 100 % (54/54, log sobre `c7cf953`), mutación
  informativa hecha, e2e `N/A` (ningún requisito e2e); C3 quater `[x]`, también `eeb11d8` (un solo fichero,
  el modelo generado desde aquí, commit aparte sin push de agente); C5 `[x]` salvo T15; C1 `[ ]` hasta esa puerta.

**Hallazgos nuevos: 3 menores, ninguno bloquea.**
7. **MENOR.** `harness/features.json:1591` (nota D6 de F-099) sigue diciendo «ADENDA» (21): son 31.
8. **MENOR.** `impl_F-099.md`, «Evidencias»: cobertura y mutantes siguen en PENDIENTE; poner 100 % (54/54)
   y 16 / 13 / 3.
9. **MENOR · rastro.** `tasks.md` dice «Postgres LOCAL/dev» y T13 escribió en el servidor compartido de
   Azure. La autorización solo consta en `verificacion_F-099.md`, sin cita: anotarla en `current.md` y
   decirlo en la PARADA 2. Hasta desplegar, la nocturna con la imagen anterior no refresca los objetos
   nuevos y vuelve a dejar vacío `contrato_nombre` (deducido del código; no consulté Azure).
