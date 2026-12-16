Revisión incremental desde 7bac383 (pasada 2) · HEAD `9c9ff64` · `git diff 7bac383..9c9ff64` · worktree `.claude/worktrees/f176`
Pasada 1: revisión completa sobre `95340d7`, `git diff main...HEAD` (merge-base `bf8eb0a`).

# F-176 · Review · el historial de procesos de los efectos

**Veredicto vigente (pasada 2): APROBADO, condicionado a la puerta (T14) y a la pasada de evidencias
(T12).** La pasada 1 dio CHANGES_REQUESTED por tres tests de la suite en rojo (1-3, MAYOR) y dos casillas
de papeleo (4-5, MENOR); los cinco están cerrados (sección «Pasada 2»). El código de producción, el SQL,
la guarda y el orden quedaron **aprobados** en la pasada 1.

**Rigor `critico`** (declarado; sin `harness/rigor.local.json`): fase RED, cobertura ≥ 90 %, mutación exigida
(uno por línea, 60 % en [100, 300]; entera con ≤ 100 candidatos), cero supervivientes sin aceptación del humano,
RM1-RM7 y MANUAL con comando y resultado real; e2e informativa. Mutación y RM1-RM6: **pendiente: evidencias**.

**Lo que no ejecuté, por orden del líder (en las dos pasadas)**: `ARNES_SIN_CACHE=1 bash harness/init.sh`
(sin `.env` en el worktree; es T14), la campaña (T12) y nada contra Postgres ni Sigrid.

## Pasada 1, resumida (íntegra: `git show 7bac383:progress/review_F-176.md`)

**Hallazgos** (todos cerrados en la pasada 2):

1. MAYOR · C1. `test_f006_copias::…r26…` caía por la comparación cruda de `test_f176_diccionario.py:249`.
2. MAYOR · C1. `test_f006_contexto::…recuentos…`: `current.md` no decía las 3193 columnas de la v92.
3. MAYOR · C1. `test_f166_diccionario::…r24_version_91…`: `== 91` (l. 202) contra la v92.
4. MENOR · C3 quater. El SHA del commit de `azure-apps` (`72ec797`) no constaba en `impl_F-176.md`.
5. MENOR · C4. T10 y T11 (R23-R25) no estaban en `progress/current.md` con su comando exacto.

**Los seis puntos del líder, `[x]` los seis**:

- **Frontera**: `03b` con `JOIN` a la cartera completa; `03c` por `JOIN tesoreria.efectos`, sin la marca
  ni el criterio de personal; guarda `DO` con (a), (b) y (c) y un único `RAISE`; D7 no abre nada (F-135).
- **Reglas de F-085**: literalmente las de `compras/12`; el estado por (`con.tip`, est), con la pareja única (T1h).
- **Orden**: `01` → `02` → `03` → `03b` → `03c` → `04`. **Tests ajenos**: `f037_paso`, `f141`, `f147`, sin aflojar.
- **Datos personales**: barrido de `git log main..HEAD -p` limpio. **Diccionario**: R19-R21 y cifras de §6.

**Mutantes a mano** (copia desechable): **33 de 33 MUEREN** (fuga y guarda, `03b`, reglas de F-085, paso,
setup y dominio). **RM7**: cuatro mutaciones de orden (`03b`/`03c` antes de `02`, `03b` antes de `01`, `03c`
antes de `03b`), muertas también solo con los tests de F-176 (`r8`, `r17`). No sustituye a T12.

**Observaciones** (no bloquean): **O1** nadie ha compilado `03b`/`03c` (la primera vez será T10; revisados
a mano). **O2** R8 acopla: si `03b`/`03c` fallan, esa noche no se construyen `04`-`10`. **O3** la ayuda de
`build-tesoreria` (cerrada en la pasada 2). **O4** `r19_sin_logins` solo mira la general. **O5** `72ec797`
omite el perfil administrativo.

## Checkpoints (estado tras la pasada 2)

- **C1** `[x]` **condicionado a T14**. En la pasada 1 era `[ ]` por los hallazgos 1-3: suite entera sin
  `-x`, 115 failed (3 de F-176; 112 de CLI sin `.env`, que con `SIGRID_API_*` ficticias dan 679 passed),
  15.079 passed, 2.797 skipped. Los tres de F-176, en verde en la pasada 2.
- **C2** `[x]`. Una sola feature activa (F-176, `in_review`), en su rama. `history.md`: N/A, no está `done`.
- **C3** `[x]`. Hexagonal (el dominio solo importa `domain/tesoreria.py`), ruta en la primera línea, sin
  `print`, TODO ni secretos. Trampas de ámbito/fase, `importe_*` y `obrfasamb`: N/A, no hay importes.
- **C3 bis** N/A: nada entra en `docs/referencia/`. **C3 ter** N/A: solo la petición, con fecha y origen.
- **C3 quater** `[x]` (era `[ ]` por el hallazgo 4). `72ec797` solo toca `datamart_seg_anual.md`, aparte, sin push.
- **C4** `[x]` (era `[ ]` por el hallazgo 5). R1-R22 con su `test_f176_rN_*`, sin red ni BBDD.
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`.
- **C4 bis**: `[x]` rigor declarado; `[x]` fase RED T2-T8 con salida real (T9, ruptura deliberada en copia
  del commit base); `[x]` «Evidencias»; `[x]` RM7 a mano. Cobertura: pendiente de T14 (la medida dirigida da
  100 % de 14 líneas). Mutación, RM1-RM6 y e2e: **pendiente: pasada de evidencias**.
- **C5** `[x]`. T2-T9 y T13 con su commit `F-176 Tn`; T10-T12 y T14 abiertas, como toca en `in_review`.

## Cobertura requisito → test (`tests/test_f176_*`)

| Req. | Tests |
|---|---|
| R1, R4 / R2 / R3 | `sql::r1_*` (3, con `r1_r4`) / `sql::r2_*` (5) / `sql::r3_*` (×2 ficheros) |
| R5 / R6-R8 | `dominio::r5_*` (10 funciones, 17 casos) / `sql::r6_*` (5), `r7_*` (2), `r8` |
| R9-R15 | `sql::r9_*` (6), `r10`, `r11_*` (2), `r12`, `r13_*` (6), `r14_*` (3), `r15` |
| R16-R18 | `sql::r16_*` (7) + `diccionario::r16_*` (2), `sql::r17_*` (4), `sql::r18_*` (3) |
| R19-R22 | `diccionario::r19_*` (10), `r20_*` (7), `r21_*` (4), `r22_*` (3; azure-apps comprobado a mano) |
| R23-R25 | MANUAL, T10 y T11 (humano), con su SQL en `impl_F-176.md` y en `current.md` |

## Automejora (propuesta, no aplicada)

- **`implementer.md`**: sin `.env`, pasar la suite entera sin `-x`, con `SIGRID_API_*` ficticias. El bloque
  de 19 ficheros no veía `r26`, `recuentos` ni el `== 91` de F-166. Ya lo propuso F-166 y ha vuelto a pasar.
- **`CHECKPOINTS.md` C4**: en las features `critico` cuya entrega es una guarda SQL de frontera,
  recomendar un test de sandbox (patrón `F169_SANDBOX_DSN`) que la haga **saltar** con un paso de
  personal sembrado. Los tests de texto fijan la redacción, y T10 solo ve la guarda pasar.

## Pasada 2 (2026-12-16) · incremental desde `7bac383`, HEAD `9c9ff64`

**Veredicto: APROBADO, condicionado a T14 (la puerta con `.env`, del líder) y a la pasada de evidencias
(T12 y su RM1-RM6, cobertura).** Delta: `main.py` (solo la ayuda), `current.md`, `impl_F-176.md` y dos
tests. Ningún cambio de firma, fichero movido ni código ejecutable: nada de lo aprobado se reabre.

**Los cinco hallazgos, cerrados**

1. `test_f176_diccionario.py:249` usa `contiene(descripcion, "perfil restringido")`; `contiene` ya estaba
   importado (l. 21) y normaliza los dos lados. `r26` pasa.
2. `current.md` dice «357 objetos, 3193 columnas y 180 de consumo» (+2, +45, +2). `recuentos` pasa.
3. `test_f166_diccionario.py:203`, `>= 91` con su comentario. **No afloja nada**: el test sigue exigiendo
   la marca `# version 91 (F-166, 2026-12-14)` y sus cuatro objetos (l. 204-209); la 92 la fija el test
   de F-176 (`r21_la_version_sube`: `>= 92` y la marca `# version 92 (F-176, 2026-12-16)`); y el `>=`
   es el trinquete de una veintena de tests de versión (F-085, F-090, F-107, F-138, F-140, F-141…).
4. Fila de `azure-apps` en «Ficheros»: «commit `72ec797` en `azure-apps`, solo ese documento, sin push».
   Comprobado: `git -C ../azure-apps show --stat 72ec797` → solo `datamart_seg_anual.md`, +20.
5. T10 y T11 en `current.md`, **exactas**:
   - Los dos bloques SQL y los dos «Esperado» son idénticos, carácter a carácter, a los de
     `impl_F-176.md`. Frente a `tasks.md` T10/T11 solo añaden `BEGIN READ ONLY`/`ROLLBACK`, el alias
     `con_asiento` y una tercera consulta (general frente a completa).
   - Columnas y tipos, contra `00_setup.sql` y `03b`: todas existen. `p.estado_destino_id = e.estado_codigo`
     compara INTEGER con INTEGER, los dos el `est` de Sigrid (`r.est2` y `c.est`), como T1e.
   - «Fuera de catálogo» = `proceso_id IS NULL` = `conproide = 0` (T1a), y «con asiento» =
     `count(asiento_id)` = `asiide <> 0`.
   - Los esperados casan con §6 de `spec_F-176.md`: 511.312 + 52.086 + 18.543 = 581.941 (T1a);
     general 529.855 = 581.941 − 52.086; 209.522 + 28.659 + 17.249 = 255.430 efectos; 237.931 + 17.223
     de 255.430 = 99,89 %; 560.294 / 581.941 = 96,28 %. T10 = T1g al pie de la letra.

**O3, cerrada**: la ayuda dice «las tablas», `03b`/`03c` y `04`-`10` (F-140 y F-150, comprobado en
las cabeceras de los SQL). Ningún test la lee.

**Tests** (`.venv`, `-p no:cacheprovider`, en el worktree):

- `test_f006_copias`, `test_f006_contexto`, `test_f166_diccionario`, `test_f176_*` y `test_f024_cli`:
  **323 passed, 1 skipped, 1 failed** (35,6 s). El fallo es `test_f024_r19_la_ayuda_ensena_el_umbral…`,
  `'30' in ''`: entorno, sin `.env`. Con `SIGRID_API_*` ficticias, `test_f024_cli` da 71 passed.
- Vecinos de `main.py` y de la pasada 1 (`f037_paso`, `f140_paso`, `f037_diccionario`, `f141`, `f147`),
  con las mismas variables ficticias: **240 passed, 3 skipped** (126,6 s).

**Para la pasada de evidencias** (recálculo puro con `harness.alcance` y `generar_mutantes` sobre HEAD):
`main.py` entra en el alcance con 5 líneas de ayuda y 0 mutantes, como `build_tesoreria_step.py` (28
líneas, 0). La campaña los listará en «Ficheros sin mutantes» y necesitan su declaración, no `PENDIENTE`.
Candidatos hoy: **4**, todos de `domain/efecto_procesos.py` (l. 68, 70 y 74): campaña entera.

**Observaciones nuevas (no bloquean)**

- **O6** La cabecera de F-176 en `current.md` dice `in_progress`; la feature está en `in_review`.
- **O7** La ayuda de `build-tesoreria` sigue cerrando con «Es caja/cartera, no devengo: la fase 2 no
  existe», falso desde F-140 (`07_devengo_pendiente`). Es anterior a F-176; para quien toque la ayuda.
- **O8** En T11, `count(nombre_usuario)` cuenta los nombres no vacíos y T1f contaba los logins emparejados:
  si sale por debajo de 560.294, mirar primero los logins con `res` vacío en `raw.usu` antes de alarmarse.
