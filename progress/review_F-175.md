<!-- progress/review_F-175.md -->
Revisión completa (pasada 1, principal) · rama `feature/F-175-caja-coeficiente-doble`, HEAD `fceef37`, contra `main`

# F-175 · Review · la caja sin coeficiente doble y la retención por mecanismo

**Veredicto: CHANGES_REQUESTED** (un solo cambio, de texto publicado; el código, el SQL y los tests
están bien). **C1 (puerta) queda condicionado** a `bash harness/init.sh` del líder en el checkout con `.env`.

**Nivel de rigor:** `critico` (declarado en `harness/features.json`; disparadores 1 dinero y 4
contrato público, `design.md`). Exige fase RED, cobertura de lo cambiado, campaña de mutación exigida
con cero supervivientes sin justificar y MANUAL con comando exacto. Sin cambios en
`harness/rigor.local.json`. Capa e2e: N/A (ningún requisito `(capa: e2e)`).

## Cambios requeridos

1. **Cifra falsa publicada en la regla `R-VENTA-COEFICIENTES`** (`config/diccionario/00_global.yaml:1090-1092`,
   `motivo`): «la caja cobraba la venta real reescalada por el coeficiente [...] e inflaba el hueco de
   facturacion de 2,61 a ~15 M EUR en las 21 obras». Según `design.md` §1 (lote del 10-12): el hueco
   publicado era **20,76**; sin coeficiente (D1) **7,40**; el paso de 7,40 a **2,61** es D2 (el `RETESP`
   facturado), no el coeficiente; y «~15» es la cifra vieja del 27-10 (`fuente_defecto` anterior de H26).
   Lo que lee la IA por el MCP es un `motivo` de regla dura: tiene que ser exacto. Propuesta: «inflaba
   el hueco de facturacion de 7,40 a 20,76 M EUR en las 21 obras (y el `RETESP` facturado lo dejaba en
   7,40 en vez de 2,61)», o equivalente con las cifras de §1.
2. **Misma cifra en `azure-apps/datamart_seg_anual.md:1126`** (commit `289325b`, sin push): «2,61 M EUR
   [...] frente a los ~15 M que daba con la venta reescalada». Corregir igual, en un commit NUEVO en
   `azure-apps` (no reescribir `289325b`), solo ese documento, y anotar su SHA en `progress/impl_F-175.md`.

Sin tests nuevos obligatorios: si se quiere fijar, un aserto en `test_f175_diccionario.py` que el
`motivo` no diga «~15».

## Checkpoints

- **C1** `[ ]` pendiente del líder: `ARNES_SIN_CACHE=1 bash harness/init.sh` en la copia con `.env`
  (el worktree no lo tiene: `progress/impl_F-175.md`, 113 fallos de entorno iguales en `main`).
  `[x]` existen `CLAUDE.md`, `features.json`, `specs/SPECS.md` y demás.
- **C2** `[x]` una sola activa (F-175 `in_review`); prioridad 1; rama `feature/F-175-...`; `current.md`
  abre con la sesión de F-175 (el resto es histórico previo, no de esta feature); `history.md` sin cambios
  (F-175 no está `done`).
- **C3** `[x]` dominio puro (`proyeccion_caja.py` sin imports nuevos); SQL en su capa (`tesoreria/00`,
  `06`, `07`, `ventas/05`), sin ficheros nuevos; primera línea con ruta en los tres tests nuevos; sin
  prints, TODOs ni secretos; semántica Sigrid: `importe_mes` sumado hasta el cierre (no `importe_origen`),
  `raw.dvfrec.cuo`/`reccla` con los mismos casts que `ventas/02_facturas.sql`, `fn_mecanismo_retencion`
  coherente con `ventas.fn_clase_recargo` (1 = RETESP, 4/5 = garantía).
- **C3 bis** N/A: no entra ningún documento de fuera.
- **C3 ter** `[ ]` por el cambio 1 (cifra publicada que no corresponde a su origen, `design.md` §1). Las
  atribuciones a Control de Costes llevan fecha y origen (referencia 06 §3, 2026-12-10).
- **C3 quater** `[x]` commit aparte `289325b` en `azure-apps`, solo `datamart_seg_anual.md` (37 líneas),
  sin secretos ni datos personales, sin push (`main...origin/main [ahead 2]`: el otro es `b493725`, de
  F-134, ajeno); coincide con la «Frontera» de `design.md` §9. La cifra de la línea 1126, en el cambio 2.
- **C4** `[x]` trazabilidad R1-R17 (tabla abajo); tests sin red ni BBDD (los sandbox, `skip` sin DSN);
  MANUAL T13/T14 (R18, R19) en `current.md` con su SQL exacto y la tabla «antes». Dobles: sin cambios.
- **C4 bis** `[x]` rigor declarado; `[x]` fase RED con salida real en T2 (36 failed), T4 (60 failed) y
  T8 (24 failed); cobertura: pendiente de la `PUERTA COBERTURA` del líder (va con C1); `[x]` sección
  «Evidencias» con las filas de tests, tiempo y capa e2e. **Mutación, RM1-RM7 y supervivientes:
  pendiente: pasada de evidencias** (T16, tras la campaña).
- **C4 ter** N/A: el repositorio no tiene `harness/rutas_sensibles.json`.
- **C5** `[x]` T1-T12 `[x]` con commit `F-175 Tn` cada una (T9-T10 en un commit, justificado); T13-T14
  MANUAL, T15 puerta del líder y T16 campaña, abiertas por diseño; árbol del worktree limpio;
  `features.json` en `in_review`.

## Los puntos pedidos por el líder

**1 · Tests adaptados.** Revisados uno a uno (`git diff main...HEAD -- tests/`). Cada retirada fija SOLO
lo que F-175 retira por spec (D1, D5, D6): el coeficiente del master, el orden del `COALESCE`, la guarda
D6, el reparto con coeficientes, su cociente y su suma en la guarda, la media de obra y `FUENTE_MEDIA_OBRA`.
Los **ocho** de `test_f150_sql.py` sustituidos por comentario no tienen verificación vigente que perder;
lo que sigue vivo quedó reafirmado: la guarda de la suma (pendiente + personal) en
`test_f175_r3_la_guarda_de_la_suma_...`, el reparto del pendiente en `test_f175_r3_el_reparto_...` y
`test_f159_r8`, el hueco y su reparto en `test_f150_r23_*` reescritos y `test_f175_r7/r8`. El único
debilitamiento, `test_f150_setup_sin_drop_ni_grant` (admite cualquier `DROP COLUMN`), lo compensa
`test_f175_r16_setup_no_tira_nada_mas`, que fija una sola vista y exactamente 8 `DROP COLUMN`.
`test_f040_frontera.py` (de otra feature) se acota a su rama como `119e246` hizo con F-104; estaba
anunciado como primera tarea de F-175 en `current.md` al cerrar F-160 con el OK del humano, pero el OK
explícito a editar ESE test no consta: **observación** para que el líder lo diga en el resumen.

**2 · Migración de `00_setup.sql`.** `DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra` va antes
del primer `DROP COLUMN` (test); sin esquema `ventas`, `IF EXISTS` da NOTICE y sigue. Nada más depende
de las columnas retiradas: barrido de `etl_sigrid/` y `config/` sin lecturas (la única vista de
`tesoreria`, `plazos_forma_pago`, no las toca; `06c_contraste.sql` usa un alias propio
`coeficiente_contrato` de `fn_coeficiente_certificacion`). `DROP/ADD ... IF EXISTS / IF NOT EXISTS`:
idempotente (el implementer lo corrió dos veces y desde el esquema de `main` contra un Postgres 16
local). Columnas nuevas al final de cada tabla y de cada `INSERT` (tests). `ventas/05_vistas.sql`
conserva su `DROP VIEW ... CASCADE`.

**3 · Guarda R12 del hueco.** Implementada como manda la spec (antes del `TRUNCATE` del corte; todo `07`
es una transacción, `build_tesoreria`). La obra-mes no puede saltar: cada mes queda en `[0, pendiente]`
(F-159) y `ROUND` es monótono. El hueco sí, en teoría: si en una obra la parte no-`DESCUENTO` con
retención de contrato (EFECTO o mecanismo NULL) suma venta real NEGATIVA. **Medido en Azure (solo
lectura, MCP, 2026-12-11)**: hay partidas de venta real negativa (p. ej. 0686: 26, −0,84 M EUR; 0678:
18, −0,23), pero por la `retencion_concepto` de los contratos con pendiente, **cada obra de la receta
tiene un único mecanismo** («sin iva» = RETESP / «sobre base imponible» = RET5); la única mezcla es la
0686 (contratos sin `retide`, mecanismo NULL), cuyas partidas suman venta real POSITIVA. Hoy no salta.
Límite de la medida: `raw` no está en el MCP, así que las partidas con real y sin plan (p. ej. 734 en la
0693) no se pudieron asignar a contrato. Si salta, tumba la noche con la obra en el mensaje: es el
comportamiento pedido por R12. Propuesta abajo.

**4 · `azure-apps` `289325b`.** Ver C3 quater y el cambio 2. Ni push ni pull hechos por mí.

## Cobertura requisito → test

| R | Tests (todos en verde, ejecución dirigida) |
|---|---|
| R1, R2 | `test_f175_setup_retira_cada_columna_con_drop_column`, `..._ningun_insert_escribe_lo_retirado`, `test_f175_r2_iva_y_retencion_de_la_obra_mes_sobre_el_pendiente` |
| R3 | `test_f175_r3_*` (sin `stg.presupuesto`, sin `coef`, sin guarda D6, guarda de la suma, entrada, reparto) |
| R4 | `test_f175_r4_*` (dominio sin lo retirado; sigue lo que usa F-160) |
| R5 | `test_f175_r5_06_sigue_publicando_coestr_leido`, `test_f150_r8_06_sin_factor_desde_f175` |
| R6 | `test_f175_r6_*` (casos, `None`, rectificativas, barrido «nunca los dos») |
| R7 | `test_f175_r7_*` (mismo universo que `facturado`, neto = dominio, sin media, corte) |
| R8 | `test_f175_r8_iva_y_retencion_del_hueco_por_el_peso_...` |
| R9 | `test_f175_r9_*` (literales, `CASE` = dominio clase a clase −2..15 y `None`, COMMENT) |
| R10, R11 | `test_f175_r10_*`, `test_f175_r11_*` |
| R12 | `test_f175_r12_la_guarda_de_la_obra_mes_tras_su_insert`, `..._del_hueco_antes_de_vaciar_el_corte` |
| R13-R15 | `test_f175_r13_*`, `test_f175_r14_*`, `test_f175_r15_*` (`test_f175_diccionario.py`) |
| R16 | `test_f175_r16_*`, `test_f040_r19_...`, `test_f040_sandbox_r19_...` (con DSN) |
| R17 | `test_f175_r17_architecture`, `..._mapa_de_claude_md`, `..._azure_apps` |
| R18, R19 | MANUAL T13, T14 (`current.md`) |

**Tests ejecutados por mí** (venv del proyecto, sin `.env`): los 3 de F-175 y los 22 adaptados o
indirectos (F-006 fichas y punteros, F-028, F-040, F-079, F-140, F-147, F-150, F-158, F-159, F-160):
**2869 passed, 2437 skipped (sandboxes sin DSN), 0 failed** en 600 s.

## Observaciones (no bloquean)

- O1. `test_f040_frontera.py`: que el resumen al humano diga que se editó un test de F-040 (punto 1).
- O2. El hueco de `azure-apps` en la sección histórica de F-150 sigue diciendo «lee también
  `stg.presupuesto`»; la viñeta anterior ya avisa de que F-175 lo retira. Aceptable como histórico.
- O3. R18 manual: además del total, conviene mirar en T13 si alguna obra mezcla mecanismos con venta
  negativa en partidas sin plan (lo que el MCP no deja ver).

## Automejora (propuesta, no aplicada)

- Para `reviewer.md`: cuando una guarda de tipo «la parte no supera al todo» se calcula con PESOS que
  pueden ser negativos, el reviewer mide en producción (solo lectura) si hoy saltaría. Aquí costó cuatro
  consultas y convierte un «riesgo teórico» en una cifra.
