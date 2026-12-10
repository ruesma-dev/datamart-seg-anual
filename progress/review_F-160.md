<!-- progress/review_F-160.md -->
Revisión completa (pasada 1, principal) · `git diff main...8f30c16` (base `ad67b61`, 15 commits)

## Veredicto: CHANGES_REQUESTED

El contraste cumple D1, D3, D4, D11, D12 y D14, y la composición es la de Control de Costes. Lo facturado
tiene dos defectos que dan cifras plausibles y falsas, medidos en Azure en solo lectura:
- **H1:** se pierden al menos 19,47 M€ de facturas de obras del universo.
- **H2:** en las obras con `RETESP`, `certificado_sin_facturar` cuenta ese `RETESP` como «sin facturar».

La suite no ve ninguno de los dos. C1, además, no lo puedo cerrar yo (ver Puerta).

**Rigor:** `estandar`, declarado. Exige fase RED y cobertura ≥ 80 %; la mutación es informativa (después
del APPROVED). `rigor.local.json` no existe, y la capa e2e es N/A (sin `harness/servicios.json`).

## Puerta (C1)

- **Con `.env`: denegada.** Monté un worktree en mi scratchpad (`rev_f160/../f160_puerta`, rama temporal
  `feature/F-160-revisor-puerta` sobre `8f30c16`). Quise volcar el `.env` del checkout principal al
  entorno del proceso (como `mutacion_paralela.volcar_variables`) con un `.env` vacío. El clasificador de
  permisos lo denegó; no lo forcé y quité el `.env` vacío. F-172 y F-173 la pasaron en el checkout
  principal, que estaba en su rama. Hoy está en `chore/backlog-prioridades` y no le cambio la rama. **La
  puerta con `.env` la pasa el líder** (~1 h 30-2 h).
- **Sin `.env`, en ese worktree** (venv del repo, `ARNES_SIN_CACHE=1`): **exit 1, «3 comprobaciones
  fallidas», las tres por el entorno.**
  - `[KO] Falta .env`.
  - pytest, con `-x`: `1 failed, 612 passed, 1 skipped in 848 s`. El único rojo es
    `test_f006_t26_cli_dry_run_no_toca_la_base` (`SigridApiSettings base_url: Field required`), que
    también fallaba en las reviews anteriores.
  - Cobertura 31,4 %, porque `-x` corta la suite; con los tests de F-160 sale el 100 % (abajo).
  - Lo demás, en `[OK]`: TAMAÑO (149/150, 216/250, 190/220), CARRIL N/A, CAPA E2E N/A y la rama.
- **Ejecutado por mí:**
  - `pytest tests/test_f160_*.py` con `F160_SANDBOX_DSN` (mi Postgres 16, de usar y tirar): **266
    passed, 0 skip**. Incluye la sandbox (T12), 78 tests.
  - Cobertura con `harness.cobertura --base main`, sobre `coverage run` de F-160, `test_f040_pipeline` y
    `test_f104_ventas_retencion` (300 passed): **100 % (118/118)**.

## Los puntos del líder

| Punto | Resultado |
|---|---|
| D1 | [x] Producido = Σ `importe_mes` de la venta REAL, sin coeficiente (`06c` l. 79-87). Certificado = ámbito 5 al corte × coeficiente del `ctride` PROPIO (l. 161 y 171; `0` → NULL), redondeado por partida |
| D14 | [x] `(1+(c1+c2)/100)·(1+c3/100)·(1+c4/100)`; los `RET*` se quitan antes de `tesoreria.fn_coeficientes`, que no cambia. Las 23 cadenas de la sandbox (la 0316 a 1,2915, la baja, `13,5`, códigos desconocidos) dan lo mismo que el oráculo |
| D2 | [x] Documentos = a cuenta + coeficientes, sin retenciones (l. 222-232). 0702 en Azure: 4.710.019,59; cierre de Elena 4.710.027,23; Σ base ÷ 0,95 = 4.710.019,56. Lo que no casa con D2 es lo facturado (H2) |
| 0702 hoy | Fase de corte 18; ámbito 5 4.383.778,27 → «ImpOri + coe» 5.501.307,76; producido 5.095.771,15 (a 2026-11); documentos 4.710.019,59; RETESP 235.500,98; base facturada 4.474.518,58. El «4,71 frente a 4,31» es el cierre de marzo; hoy sale `AMBITO_POR_ENCIMA`, como anticipa `design.md` §6. No es un fallo |
| R23 | [x] `skip` fuera de `feature/F-160-*`; en la rama vigila (12 passed) |
| v87 y fichas | [x] Nueve fichas, el aviso F-175 y las dos reglas; `test_f160_diccionario` en verde. Hay textos atrasados: cambios 2 y 3 |
| `c44c9be` | [x] Commit aparte, solo `datamart_seg_anual.md`. **Ya está en `origin/main`**: lo subió alguien, no es local |

## Hallazgos

**H1 · Facturas perdidas.** `claves` (`06c` l. 263-267) sale solo de las partidas y de los documentos, y
`_con_fac` entra por LEFT JOIN. Una factura sin clave desaparece en dos casos:
- va sin contrato y la obra no tiene fila NULL, cuando R12 dice «sin contrato, a la fila NULL»;
- es de un contrato sin partidas ni certificaciones que cuenten.

Medido en Azure con el universo exacto de D9 y las claves de partida por exceso, así que es una cota
inferior (`scratchpad/rev_f160/a4.sql`):

| Caso | Claves | Obras | Base (EUR) |
|---|---:|---:|---:|
| Factura de un contrato sin fila | 67 | 40 | 14.316.206,66 |
| Factura sin contrato | 45 | 45 | 5.151.636,38 |

Total 19.467.843,04: el 2,2 % de los 879,9 M€ facturados en el universo.
`contraste_obra.facturado_origen` sale por debajo y `certificado_sin_facturar` por encima. Ni la ficha lo
dice ni lo vigila ninguna guarda (R21 mira los documentos), y la sandbox no tiene ese caso.

**H2 · Granos mezclados.** Lo certificado de los documentos va SIN retenciones (D2), pero
`facturado_origen` es la `base`, neta del `RETESP`. En la 0702, `certificado_sin_facturar` = 235.500,98,
justo su RETESP, cuando para Control de Costes no falta nada (facturado = base ÷ 0,95). El RETESP de las
facturas suma 18,77 M€ en 57 obras. La spec dice `base` (R12), pero D2 se confirmó después: la cifra
contradice el criterio que adopta la feature. El implementer ya lo avisó al líder.

## Checkpoints

- **C1** [ ] Ver Puerta. [x] Ficheros base. **C2** [x] Una activa, la rama correcta y `current.md`
  (salvo el cambio 3); `history.md` N/A (no está `done`).
- **C3** [x] Hexagonal: el dominio solo importa `proyeccion_caja`, que `design.md` §4 permite. [x] Ruta en
  la primera línea; sin `print` ni secretos. [x] Semántica Sigrid.
- **C3 bis** N/A: no entra ningún documento nuevo (§3.1 viene de `f007610`). **C3 ter** [x] Juan y Elena,
  con fecha y origen; lo no medido (T11), pendiente.
- **C3 quater** [x] Solo el documento propio, en commit aparte y con el SHA en el informe; ningún agente
  hizo push. Si H1 o H2 cambian qué es «facturado», hay que volver a tocarlo.
- **C4** [ ] Hay test por requisito, pero **R12 solo tiene un test de texto** y la sandbox no prueba una
  factura sin fila (H1). [x] Unit sin red. [x] MANUAL en `tasks.md`. [x] El doble de `fn_coeficientes`
  se copia del original por regex.
- **C4 bis**
  - [x] `rigor` declarado. [x] RED con trazas reales (SQL: 37 failed, 1 passed); la del pipeline,
    resumida, basta para `estandar`.
  - [x] Cobertura 100 % (la mía; falta la puerta). [x] «Evidencias». N/A por nivel: mutación y RM1-RM7; e2e N/A.
- **C4 ter** N/A: sin `harness/rutas_sensibles.json`. **C5** [x] T1-T10 `[x]` con su commit; T11-T14
  MANUAL o del líder (T12, corrida por mí en verde). [x] Árbol limpio. [x] `in_review`.

## Requisito → test

| R | Tests | R | Tests |
|---|---|---|---|
| 1-4 | `sql` r1-r4, `dominio`, `sandbox` r1_r7 | 13-15 | `dominio`, `sql`, `sandbox` r14/r15 |
| 5 | `dominio` (11), `sql` r5, `sandbox` r5 (23) | 16-18 | `sql`, `sandbox` r8_r16/r17/r18 |
| 6, 7 | `dominio`, `sql`, `sandbox` r6/r1_r7 | 19, 20 | `pipeline`, `sql`, `sandbox` r20 |
| 8-11 | `sql`, `dominio`, `sandbox` r8_r16/r11 | 21-24 | `sql`, `sandbox`, `frontera`, `dominio` |
| 12 | **solo `sql` r12 (texto)**: H1 | 25-28 | `diccionario` (12); R28 MANUAL (T11, T13) |

## Cambios requeridos

1. **H1.** En `06c_contraste.sql` l. 263-267, añadir a `claves` las de `_con_fac` de las obras que ya
   están en el universo. D9 no cambia: no entra ninguna obra que solo tenga facturas. Además:
   - una **quinta igualdad en `07_guardas.sql`**: Σ `facturado_origen` por obra de `contraste_obra` =
     Σ `base` de `ventas.facturas` de esa obra;
   - **un caso en la sandbox**: una factura sin contrato en una obra sin fila NULL y otra de un contrato
     sin partidas ni certificaciones, con su estropeo;
   - R8 en `requirements.md` y la ficha de `contraste_contrato` al día, con el OK del humano.

   Si el líder elige otra vía, perderlas no puede quedar en silencio: tiene que constar en la ficha y
   medirse en la cobertura.
2. **H2, decisión del líder o del humano antes de tocar código.**
   - (a) **Recomendada:** `facturado_origen` = Σ (`base` + `retencion_retesp`), sin retenciones y
     homogéneo con D2 y con Control de Costes. Enmiendas a R12 y R16, y la 0702 en la sandbox.
   - (b) **Mínima:** mantener la `base`. Entonces las fichas de `facturado_origen` y
     `certificado_sin_facturar` (`ventas.yaml` l. 1378-1383 y 1495-1500) y R-VENTAS-TRES-CIFRAS dicen que,
     con RETESP, la diferencia lo incluye (`retencion_retesp_origen`), con la 0702 como ejemplo.
3. **Textos atrasados tras confirmarse D2:**
   - `00_global.yaml` l. 917: «neto del RETESP» es al revés, va sin retenciones;
   - `06c` l. 19: «(D2, provisional)»;
   - `progress/current.md`: «D2 sigue pendiente de Juan».

## Observaciones (no bloquean)

- **O1.** La sandbox de D2 usa el RETESP en negativo (−15.680,93). En Azure es positivo (0702:
  +235.500,98; en certificaciones, +14,18 M€): el test afirma `base − retesp` donde la realidad es
  `base + retesp`. Conviene alinear el signo.
- **O2.** `test_f104_r14_en_ventas_solo_06b_es_nuevo` tiene el defecto que ya se corrigió en R23: romperá
  la próxima feature que toque `sql/ventas/`. Propuesta: el mismo `skip` fuera de su rama.
- **O3.** `LECTURAS_PARA_REANUDAR` sin tocar (precedente F-104): lo acepto; decide el líder. Las guardas 1
  y 4 son casi tautológicas: la que falta es la de lo facturado.
- **O4.** Incidencia mía: arranqué un momento (puerto 55433) el Postgres del implementer
  (`scratchpad/pgdata`) y sobrescribí `scratchpad/initdb.log`. Lo paré sin conectarme a ninguna base.
- **Automejora** (`CHECKPOINTS.md` C4, propuesta): si una tabla junta varias fuentes con LEFT JOIN sobre
  un universo de claves, una guarda compara cada fuente con su origen, no solo la que pone la clave (H1).
