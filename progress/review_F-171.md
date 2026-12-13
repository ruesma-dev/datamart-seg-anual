# progress/review_F-171.md
Revisión de evidencias desde `938e04c` (el SHA que aprobó la pasada 2) · delta `3026ae5..4df5263`

Antes: pasada 1 (completa) CHANGES_REQUESTED por H1/RM7, C4 y el SHA de `azure-apps`; pasada 2
(incremental) APPROVED en `938e04c`, con C1 por la vía escrita y una condición para esta: una
puerta entera con exit 0 vista por el reviewer.

## Veredicto: APPROVED (APROBADO), con C1 otra vez por la vía de la pasada 2

La campaña es válida y cubre el alcance: la selección de 53 a 42 la he recalculado y coincide
mutante a mutante, y **los 42 caen también en mi copia** con solo los tests de F-171. `006fc0f` es
correcto, y es solo de tests. **Mi condición NO se ha cumplido**: la puerta, otra vez exit 1 en el
mismo test ajeno con carga. Aplico el criterio de la pasada 2, como indicó el líder: la suite entera
vista en verde por mí en tramos, con totales idénticos a los de la puerta del implementer (exit 0
sobre el mismo código). **Queda a la vista del humano**, que puede pedir una puerta en una máquina
en calma antes del `done`.

**Nivel de rigor:** `critico` (declarado): mutación exigida (uno por línea), cero supervivientes, RM1-RM7.

## El delta

- `006fc0f`, `58900d9`, `f3e181f` y `4df5263`. **Ninguno toca código de producción**: `006fc0f`
  cambia SOLO `tests/test_f171_perfil_administrativo.py` (+19 -1); los demás, `progress/`. El aviso
  del líder («`006fc0f` toca producción») no es exacto: la línea 350 de `apply_grants_step.py` es la
  de siempre, y lo que se añade son los tests que la fijan. Nada de lo aprobado queda invalidado.
- **`006fc0f`, correcto y sin ampliar nada.** Endurece `test_f171_r4_sin_meta_para_en_seco` (el
  administrativo nombra `PG_PERFIL_RESTRINGIDO_SCHEMAS`, que es la suya por D9, y nunca
  `PG_PERFIL_ADMINISTRATIVO_SCHEMAS`, que no existe en `config/` ni en `.env.example`) y añade
  `test_f171_r4_sin_meta_los_otros_perfiles_nombran_su_propia_variable` (el postventa, la suya).
  Solo asertos sobre un mensaje de error: ni permisos ni configuración. **Reproducido en una
  copia**: el mutante de la línea 350 (`is` → `is not`) **sobrevive** con los tests de `3026ae5`
  (150 passed) y **muere** con los de HEAD; sin mutar, los dos tests `sin_meta` pasan.

## La campaña (`progress/mutacion_F-171.md`), C4 bis

| Comprobación | Resultado |
|---|---|
| Cabecera «⚠ CAMPAÑA NO VÁLIDA» / «Sin veredicto (base rota)» | no / 0 |
| Base | corrió: 2461,8 s, verde al empezar y al terminar |
| RM1 · SHA medido | `006fc0f`; `006fc0f..4df5263` solo toca `progress/`: el alcance es el revisado |
| Alcance, recalculado (`harness.alcance` + `generar_mutantes`) | 4 ficheros, 408 líneas, **53 mutantes**: coincide |
| 53 → 42 | `seleccionar` con la regla del nivel y la semilla `20261030`: **42 candidatos** (42 líneas distintas, uno por línea), tope 100 → sin muestreo. **Los 42 elegidos son idénticos** (fichero, línea, columna, operador, original → mutado) a los 42 evaluados del JSON |
| Veredictos | 42 muertos, 0 supervivientes, 0 timeouts, 0 indeterminados, 0 podados |
| Selección de tests | activa; mapa medido sobre el mismo SHA; subconjuntos validados en verde antes de mutar; 0 descartados |
| Workers / timeout | 1 (en serie: sin falsos muertos de contención) / 2400 s a mano (memoria del proyecto) |
| `config/settings.py`, 0 mutantes | declaración del implementer, no `PENDIENTE`. **Control**: sin exclusión de alcance, el generador saca 40 mutantes del fichero; el cero es por diseño (las 30 líneas son constantes y `Field`) |

- **RM2 · tiempo, coherente.** La media (196,1 s) no llega a la décima parte de la base, pero no es
  un salto sospechoso: es `Tiempo total / evaluados` (42 × 196,1 = 8236), y el total incluye la
  base (2461,8 s) y el mapa (5288,0 s), los dos dentro del reloj (`harness/mutacion.py`, desde la
  línea 1945). Quedan 485,8 s para 42 mutantes con subconjuntos de 42 tests de media: 11,6 s cada
  uno, en línea con lo que mido yo abajo.
- **Campaña no reejecutada: 137 min según el informe** (más de 60 s). En su lugar, **RM4 sobre los
  42**: en una copia nueva de `4df5263`, cada mutante aplicado por un script desde el JSON y
  restaurado después, contra `test_f171_perfil_administrativo.py` + `test_f171_roles_sql.py` +
  `test_f025_contrato_cliente.py` (base: 151 passed). **Los 42 caen** (`1 failed` cada uno, de 6 a
  27 s). Ningún muerto depende de una suite vecina.
- **RM3 · ningún equivalente muerto.** Repasados los 42: los `+=` → `-=` sobre listas revientan
  (`TypeError`); `fila[0]` → `fila[1]`, `rsplit(...)[0]` → `[1]`, los `or` → `and` y los
  ternarios cambian lo que se devuelve o se concede; el de la línea 425 (`if ausentes:` → `if not`)
  cambia un aviso de log que los tests leen. Ninguno es equivalente.
- **RM5:** N/A, no hay equivalentes declarados. **RM6:** N/A, no se quitó ninguna guarda (el delta
  no toca producción). **RM7:** sin cambios desde la pasada 2 (cinco mutaciones de orden, muertas).
- Los dos intentos anteriores (base roja por `test_f059_r9`) se descartaron bien; el timeout de la
  línea 350 era un hueco real, y se cerró con tests, no con una justificación.

## La puerta (la condición de la pasada 2)

- `ARNES_SIN_CACHE=1 bash harness/init.sh` sobre `4df5263`, tal cual (sin `servicios.json` es lo
  mismo que `bash harness/init.sh`): **exit 1**, `1 failed, 6856 passed, 2455 skipped in 1:58:04`,
  cortada por `-x` en `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`nieto.pid`). Es la misma
  caída de la pasada 2, con suites de otros ocho proyectos y una campaña de `sigrid-api` en marcha.
- **Ese fichero solo**: con esa carga, la primera vez `2 failed, 96 passed`, porque también cayó
  `test_f059_r7_el_arranque_va_antes…[…TIMEOUT]`, otro de reloj; después, **98 passed** dos veces
  (36 y 38 s).
- **El resto, ejecutado por mí** (los 179 ficheros detrás de `test_f059_ejecucion.py`, bajo
  `coverage`): **7229 passed, 141 skipped, 0 failed**. 6856 + 1 + 87 + 7229 = **14173 passed** y
  **2596 skipped**: los números de la puerta del implementer (`f3e181f`, exit 0; hasta `4df5263`
  solo cambia `impl_F-171.md`).
- `python -m harness.cobertura --base main` sobre mi medición: **100,0 % (115/115)**. Lo demás de la
  puerta, `[OK]`. Árbol limpio después: solo los dos `mutacion_*.json` sin versionar.

## Checkpoints (estado final)

- **C1** [x] Por la vía de la pasada 2 (arriba): exit 0 del implementer sobre el mismo código y la
  suite entera vista en verde por mí en tramos; mi puerta, exit 1 en `test_f059_r9`. [x] Los siete ficheros.
- **C2** [x] Una sola activa (F-171, `in_review`), en su rama. **C3** [x] Sin cambios desde la
  pasada 2 (hexagonal, convenciones, sin secretos; el delta son tests y `progress/`).
- **C3 bis** N/A (no toca `docs/referencia/`). **C3 ter** [x] D1-D10 con fecha y origen.
  **C3 quater** [x] `azure-apps` `dd00759`, ya en `origin/main`.
- **C4** [x] Requisitos con test (tabla), el orden de R8 y el mensaje sin `_meta` incluidos; unit
  sin red ni BBDD; MANUAL en `current.md` con su comando; dobles contra el original (`f025`).
- **C4 bis** [x] Nivel. [x] Fase RED (T1, H1 y `006fc0f`). [x] Cobertura 115/115, medida por mí.
  [x] «Evidencias» con los cuatro números. [x] Mutación exigida: 42/42, campaña válida, alcance y
  selección recalculados. [x] Cero supervivientes. [x] Sin ficheros `PENDIENTE`. [x] RM1-RM7.
  [x] Workers: 1, en serie. Capa e2e: N/A (`CAPA E2E: N/A`, sin `servicios.json`).
- **C4 ter** N/A: no existe `harness/rutas_sensibles.json`.
- **C5** [x] T1-T11 `[x]` con sus commits; los de las pasadas, con `F-171 H1/C4` y `F-171
  mutación`; T12 MANUAL, pendiente con su receta. `features.json` al día.

## Cobertura: requisito → test (`tests/test_f171_*.py`)

| Req. | Tests |
|---|---|
| R1 | `r1_*` (5) + `r1_sin_grupo…`, `r1_configuracion_anterior…` |
| R2, R3 | `r2_la_lista_exacta`, `r2_…inmutable…`; `r3_*` (1 + 16 + 45 parametrizados) |
| R4, R5 | `r4_*` (16 + 3, con los dos `sin_meta` de `006fc0f`), `r5_*` (1 + 6 + 3) |
| R6, R7 | `r6_build_*` (3), `r6_r7_apply_columnas…`, `r6_el_bloque…en_orden`, `r6_una_vista…`; `r7_*` (4); sandbox `r6_el_revoke…` |
| R8 | `r8_*` (6) + `r8_la_verificacion_va_detras_de_conceder_las_columnas` (H1) |
| R9-R12 | `r9_*`, `r10_*` (2), `r11_*` (2), `r12_*` (2); sandbox `r17_un_permiso_de_columna…` |
| R13, R14 | `r13_*` (2) + suites de F-135/136/141/146/156; `r14_*`; y las huellas en PG real |
| R15-R17 | `roles_sql::r15_*` (12), `r16_*` (2); sandbox (22): `skip` en la puerta, 22 passed con DSN |
| R18-R20 | `diccionario::r18_*` (4), `r19_*` (4), `r20_*` (4) |
| R21 | MANUAL (T12) |

## Cambios requeridos

Ninguno. Antes del `done`, si el humano quiere el exit 0 visto, una puerta en una máquina sin otras
suites ni campañas a la vez: con la carga de hoy, `test_f059_r9` cae siempre en la puerta.

## Observaciones (no bloquean)

- **O1 ·** `R-PERFILES` dice «RESTRINGIDO (administrativos)» (lo exige `test_f141_r26`): con un
  perfil ADMINISTRATIVO puede leerse al revés. Si el humano quiere, «(administrativos sin partes)».
- **O2 ·** En Azure (solo catálogo), 0 columnas con ACL propia. **O3 ·** `personal.obj` en la
  lista saldría como ausente (no expone). **O4 ·** El I001 de `ruff`, de `main`.
- **O5 ·** `current.md`, ~6.200 líneas de sesiones cerradas. **O6 ·** `feature/F-165` sigue en v83:
  quien fusione segundo, v85.
- **O8 ·** `progress/mutacion_F-171.json` queda sin versionar, como el de F-164: ninguno de la
  serie lo está. Es el estado de `--incremental`; que el líder decida si se versiona o se borra.

## Automejora (propuesta, no aplicada)

- **RM7, la otra cara** (`reviewer.md`): una VERIFICACIÓN posterior también protege un orden.
- **`test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`** (a `arnes-base`): con carga tumbó dos de mis
  puertas y dos campañas del implementer. Esperar a `nieto.pid` o escalar con `harness/tiempos.py`.
- **C1 ante un rojo del entorno** (`reviewer.md`): que el humano fije qué vale.
- **RM2 con selección de tests** (`reviewer.md`): la regla «media < base / 10 = rechazo» no vale
  si la selección está activa: la media incluye base y mapa, y cada mutante corre un subconjunto.
  Comparar con `(total - base - mapa) / evaluados` frente al tamaño medio del subconjunto.
