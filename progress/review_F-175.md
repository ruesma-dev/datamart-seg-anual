Revisión de evidencias desde 4de55db (pasada 3) · HEAD `3b2c3a6`

# F-175 · Review · la caja sin coeficiente doble y la retención por mecanismo

**Veredicto: CHANGES_REQUESTED**, solo por el papeleo de la campaña: los tests, los 7/7 y los 35/35 están
bien y comprobados. Falta que `progress/` conserve los datos que exigen RM1, RM2 y «Evidencias».
**Pasada 1** (`fceef37`): CHANGES_REQUESTED por la cifra «~15 M EUR» del hueco en `R-VENTA-COEFICIENTES` y
`azure-apps`. **Pasada 2** (`69581ed`, `azure-apps` `e7e8ff9`): corregida; APPROVED condicionado a C1.

## Cambios requeridos (pasada 3)

1. **`progress/mutacion_F-175.md`, tabla «Oficial»** (RM1, RM2): es una transcripción a mano del informe de
   la herramienta y se dejó filas obligatorias. El original solo vive en un directorio temporal: cuando se
   borre, nadie podrá aplicar RM1 ni RM2. Añadir, tal cual salen del original:
   - SHA de HEAD medido COMPLETO: `dc10b8b9cf160ed7f1f0e1f7ebf8ec9b8ed421d7` (hoy solo `dc10b8b`);
   - Media por mutante evaluado 1384,8 s y **media por mutante juzgado con la suite entera 1749,0 s (2
     mutantes)**, la que RM2 compara con la línea base cuando la selección está activa;
   - Medición del mapa 3665,5 s, timeout efectivo 2400 s (a mano), workers 1, selección activa e
     indeterminados 0. Sin el mapa, los 9693,9 s no se explican.
2. **`progress/impl_F-175.md`, «Evidencias»**: falta el nº de workers de la campaña (C4 bis lo pide ahí: 1)
   y «Tests nuevos» sigue en 64 SQL; desde `57276da` son **66** (42 + 66 + 25 = 133, recontados).

## Pasada 3 · lo comprobado

- **Tests de `57276da` `[x]`**: aseveran lo que dicen y no debilitan nada. Las dos aserciones cambiadas son
  más estrictas: `LIMIT 1; IF FOUND THEN RAISE EXCEPTION` incluye el `RAISE EXCEPTION` de antes, y el
  `ORDER BY obra_id` cierra el límite superior. «Perdería 8 de las 21 obras» cuadra (13 con `RETESP`).
- **Cifras del líder frente al original `[x]`**: 58 líneas, 12 generados, 7 evaluados y muertos, 0
  supervivientes, timeouts, podados y sin veredicto, 5 + 2 juzgados, 2503,6 y 9693,9 s: todas coinciden.
- **Recálculo independiente `[x]`** (`harness.alcance`, `generar_mutantes`, `reducir_por_linea`): 58 líneas,
  12 mutantes con los textos de D01-D12, 7 candidatos (tope 100: sin muestreo).
- **Campaña no reejecutada**: 9693,9 s (2 h 42 min) según el informe, más de 60 s.
- **Mutantes de SQL `[x]`**: en una copia (`git archive`) apliqué los **35** con el texto literal de la
  tabla: 35 muertos, cada uno por el test que se declara y con el mismo número de fallos (base: 155
  passed). Con el `test_f175_sql.py` de `4de55db`, los 7 citados SOBREVIVEN: eran huecos reales.
- **Columna «Postgres»**: no reproducida; es informativa y no sostiene ningún veredicto.
- **RM1** `[ ]` por el cambio 1. En sustancia cumple: `dc10b8b`..HEAD solo toca `progress/` y `specs/`, y
  el alcance es idéntico en los dos commits.
- **RM2** `[ ]` por el cambio 1. Con el original es coherente: 1749,0 s frente a 2503,6 s de base (`-x`), y
  base + mapa + 2 × 1749,0 = 9667 s; quedan 27 s para los 5 subconjuntos de ~19 tests.
- **RM3** `[x]` con matiz: los 7 de dominio cambian el resultado. En el SQL, M05 es equivalente en la
  práctica (si hay mecanismo `DESCUENTO`, el contrato ya trae su porcentaje) y M08, M09 y M11 tocan una guarda
  que no puede saltar (cada mes está en `[0, pendiente]`). Mueren porque el juez compara TEXTO, no porque la
  suite estuviera rota: base en verde y cada uno cae en su aserción. Los 35/35 miden que el SQL es el
  escrito, no su conducta; `mutacion_F-175.md` ya lo avisa y la conducta la cierra T13.
- **RM4**: es la vía usada con el SQL. **RM5** N/A: ningún superviviente declarado equivalente. **RM6**
  `[x]`: `57276da` no toca producción ni quita defensas.
- **RM7** `[x]` (el orden no es el requisito central, pero hay dos): bajé la guarda del hueco tras el
  `TRUNCATE` y el `DROP VIEW` tras los `DROP COLUMN`; los dos mueren con tests de F-175. Otros cuatro
  míos (sin guarda de obra-mes, clase 5 fuera, mecanismo NULL en `06` y en `_dev_contrato`) también mueren.

## Checkpoints

- **C1** pendiente del líder: puerta completa sobre `3b2c3a6`, en curso (T15 abierta). La anterior, sobre
  `a2fbad1`: exit 0, 14696 passed, cobertura 13/13 (dato anotado por él en `4de55db`, no visto por mí).
- **C2** `[x]` una sola activa, prioridad 1, rama correcta; `current.md` abre con F-175.
- **C3** `[x]` dominio puro, SQL en su capa, rutas en primera línea, sin secretos; `cuo`/`reccla` con los
  casts de `ventas/02_facturas.sql`. **C3 bis** N/A: ningún documento de fuera. **C3 ter** `[x]`.
- **C3 quater** `[x]` `289325b` y `e7e8ff9` en `azure-apps`, solo `datamart_seg_anual.md`, sin push.
- **C4** `[x]` R1-R17 con test (tabla); T13/T14 MANUAL en `current.md` con su SQL exacto.
- **C4 bis** `[x]` rigor `critico` (dinero y contrato público), fase RED (T2 36, T4 60 y T8 24 failed),
  mutación con 0 supervivientes; `[ ]` RM1, RM2 y workers (cambios 1 y 2). Capa e2e N/A: ningún requisito.
- **C4 ter** N/A: sin `harness/rutas_sensibles.json`. **C5** `[x]` T1-T12 y T16 con commit; T13-T14 MANUAL.

## Los puntos pedidos por el líder (pasada 1)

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

**2 · Migración de `00_setup.sql`.** `DROP VIEW` antes del primer `DROP COLUMN`, idempotente, columnas
nuevas al final de cada tabla e `INSERT` (tests). Barrido de `etl_sigrid/` y `config/`: nadie más lee las
columnas retiradas (`06c_contraste.sql` usa un alias propio). `ventas/05_vistas.sql` conserva su `DROP VIEW`.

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
- O2. R18 manual: además del total, conviene mirar en T13 si alguna obra mezcla mecanismos con venta
  negativa en partidas sin plan (lo que el MCP no deja ver).

## Automejora (propuesta, no aplicada)

- Para `reviewer.md`: cuando una guarda de tipo «la parte no supera al todo» se calcula con PESOS que
  pueden ser negativos, el reviewer mide en producción (solo lectura) si hoy saltaría. Aquí costó cuatro
  consultas y convierte un «riesgo teórico» en una cifra.
