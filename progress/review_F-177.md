<!-- progress/review_F-177.md -->
Revisión incremental desde `c5561b5b` (pasada 2): `git diff c5561b5b..HEAD` entero, HEAD `f54ecd03cba81493ebb6f320c8d876063780c383`.
# F-177 · Review, pasada principal 2 · APPROVED (condicionado a la puerta del líder)

**Veredicto: APPROVED.** El cambio requerido está hecho, y las observaciones 2, 5 y 6 también. La 1 queda
como aviso en `current.md` (decisión del líder). Lo aprobado hasta `c5561b5b` queda dado por bueno. El
delta no cambia ninguna firma ni mueve ningún fichero, y no toca el alcance de la campaña: del SQL solo
cambia un comentario. Dos condiciones, que no son mías:
1. **La puerta completa del líder** (T21: `ARNES_SIN_CACHE=1 bash harness/init.sh` en una copia con `.env`,
   con su `PUERTA COBERTURA`). No la he lanzado, por indicación suya: sin su verde, este veredicto no vale.
2. **Los puntos de mutación de C4 bis** son de la pasada de evidencias (T19), igual que la aceptación
   escrita del humano para M4.

**Pasada 1** (completa, sobre `c5561b5b`): CHANGES_REQUESTED por un único cambio, de texto. La cifra de
`compras.v_previsiones_vivas` («13,50 M€, 7,04 de antes de 2025») no salía de la vista. La vista publica
la columna con signo, y su suma da ≈ 12,62. El 7,04 sale de un FIFO por línea, y la vista no lo da.
Código, SQL y tests quedaron aprobados, con seis observaciones. Detalle: `git show 5e098b54:progress/review_F-177.md`.

## Nivel de rigor

`critico`, declarado en `features.json` (disparadores 1, dinero, y 4, contrato público). Exige fase RED,
cobertura de lo cambiado ≥ 90 %, campaña de mutación (uno por línea, 60 % acotado a [100, 300], cero
supervivientes sin justificar) y MANUAL con su comando; e2e, informativa. Sin `rigor.local.json`.

## El delta, punto por punto (comprobado por mí, no tomado del informe)

- **Cambio 1: hecho** (RED en `4a9edc13`, cambio en `6bbe7a49`). La ficha dice con qué consulta de la
  vista sale cada cifra: Σ con signo 12,62, las filas > 0 13,50 y las 139 negativas −0,88. Para lo que
  queda por anular, se suman las positivas. El 7,04 desaparece de la ficha, del glosario y de azure-apps.
  - **Cuadra de las dos formas** (`progress/spec_F-177.md` §2): 13,498 − 0,882 = 12,616, y por líneas
    +241,69 − 229,07 = 12,62.
  - **El universo es el de la vista** (leído en el SQL). ALBARAN/PROFORMA son las series AC/PROF
    (`compras.fn_tipo_documento`). La clase es la regla del `CASE` medido, y el filtro `< 1e8` es el mismo.
    Las otras cuatro columnas del `GROUP BY` dependen de (obra, proveedor): `v_obra_fichas` da una fila
    por `raw.obr.ide`, y `proveedor_nombre` es el `raw.con.res` del proveedor. Los importes son NUMERIC,
    así que el `round` de la MANUAL funciona.
  - **La cifra salió de la consulta equivalente, no de la vista**, que aún no está en Azure. La confirma la
    MANUAL nueva de T16 en `current.md` (12,62 / 13,50 / 139), que dice qué hacer si no casa.
  - **RED reproducida en una copia** (scratchpad). Con el YAML de `c5561b5b` fallan `salen_de_la_vista` y
    `con_signo` por la cifra. La fila de `fb707bb` no lleva el texto nuevo.
  - **Ni rastro del 7,04**: no queda en `config/`, `docs/`, el SQL, los `COMMENT` ni el documento de
    azure-apps. Las cifras de `tesoreria.yaml` y `hipotesis_caja.yaml` son sumas de su propia columna.
- **Observación 5: hecha** (`ca4034e4`). La `consulta_ejemplo` de `prevision` filtra como la vista
  (`a.clase_albaran`, ALBARAN/PROFORMA, los dos `< 1e8`), y en RED falla contra la consulta vieja
  (reproducido). Sus columnas existen (DDL de `compras/01`) y los dos objetos tienen ficha (f054 r8).
- **Observación 2: hecha** (`89d18c3c`). `test_f150_r32` se adapta al texto exacto, no lo abre.
- **Observación 6: hecha** (`4633bc01`). Solo cambia el comentario (diff leído), y lo que dice ahora es
  cierto: `albaranes` es `raw.dca JOIN raw.con`, y el `EXISTS` de las líneas mira `raw.dca`.
  `HASH_01_DOCUMENTOS` recalculado y en verde.
- **Observación 1: aviso en `current.md`, sin código** (`47435cdd`). Lo acepto, porque la función
  persiste: no hay ningún `DROP SCHEMA stg` ni `DROP FUNCTION` de `stg` en `etl_sigrid/` ni en `main.py`,
  y `13` es `CREATE OR REPLACE`. El riesgo queda en la primera noche, la de T16-T18. El docstring
  sigue mal (ver observación 4).
- **Tabla de mutantes del SQL** (`227481c9`). Ya lleva fichero:línea y el texto exacto original → mutado,
  y las líneas casan con HEAD (`09`:119, 141, 142 y 174; `13`:31-32). Reproducir dos filas es de la pasada
  de evidencias.

## Lo que he ejecutado

- **Tests de las zonas del delta** (55 ficheros: f177 entero; f054, f147, f149 y `f150_diccionario`; f006
  salvo `comandos`; y los 20 que citan `01_documentos`): `8 failed, 4843 passed, 456 skipped` en 41 min.
  Los 8 (`f006` r9 y siete de `f132` r26) son de `SigridApiSettings` («Field required», sin `.env`), y
  fallan igual en un `git archive` de `c5561b5b`. El test de azure-apps corre de verdad: no se salta.
- **ruff** sobre los tres tests tocados: limpio, salvo un `RUF001` de `test_f150_diccionario.py:428` que
  ya estaba en `c5561b5b`.
- **El resto**: `harness.tamano` en verde y `git status` limpio. No he lanzado `init.sh`, la suite entera
  ni la campaña (lo pidió el líder).

## Checkpoints (la feature entera; lo de la pasada 1 sigue en pie)

- **C1 · condicionado.** Falta el verde de T21, del líder. Los ficheros base existen: [x].
- **C2 · [x].** Una sola feature activa (F-177, `in_review`), en su rama y por orden del humano. Lo de
  `current.md` va en la observación 5.
- **C3 · [x].** Hexagonal; ruta en la primera línea; sin `print`, sin TODO, sin secretos (ni en el delta)
  y sin dependencias nuevas. Las trampas de Sigrid no aplican.
- **C3 bis · N/A.** La rama no toca `docs/referencia/`.
- **C3 ter · [x].** D1-D7 llevan fecha y origen (2026-12-25), y las desviaciones también (2026-12-26,
  «Ok»). D6 consta como pendiente antes de desplegar.
- **C3 quater · [x], los cuatro.** `fb707bb` y `59fc8b5` van aparte y solo tocan `datamart_seg_anual.md`
  (`59fc8b5`: una fila). Sus SHA constan en el informe. Ninguna rama remota los contiene: no hay push. El
  documento dice ya lo que hace el código, y el resto casa con §11 de la spec.
- **C4 · [x].** Cada R tiene su test, y pasan. Los unitarios no tocan red ni base. T16-T18 están en
  `current.md` con su comando. El test nuevo de azure-apps lee el documento hermano, con `skipif` si
  falta, como f037, f056 o f085. Los tests ajenos adaptados están acotados. Opciones repetibles: N/A, no
  hay argumentos nuevos.
- **C4 bis.**
  - [x] Rigor declarado.
  - [x] **Fase RED**: las trazas de T1, T3 y T9 (pasada 1) y la del ciclo («3 failed, 40 passed»),
    reproducida.
  - **Cobertura: condicionada** a la línea `PUERTA COBERTURA` de T21.
  - [x] «Evidencias» con los cuatro números (ver la observación 1). La cobertura sale de la puerta, y los
    workers, de la campaña.
  - **Pendiente, pasada de evidencias**: totales, RM1-RM7, supervivientes, la tabla del SQL y la
    aceptación escrita de M4 (`critico`).
  - Capa e2e: N/A, la spec no marca ningún requisito `(capa: e2e)`.
- **C4 ter · N/A.** No hay `harness/rutas_sensibles.json`.
- **C5 · [x] para lo que toca ahora.** Cada tarea hecha tiene su commit. Quedan T16-T18 (MANUAL), T19 y T21.
- **Desviaciones.** Las cinco, con test (o N/A con motivo) y la aprobación del humano con fecha. El delta
  no añade fichero ni requisito fuera de §3-§4. Ningún commit dice compactar la spec.

## Trazabilidad R → test (todos en verde; la sandbox, en la pasada 1 contra PG 16)

| R | Test(s) | R | Test(s) |
|---|---|---|---|
| R1, R2 | `dominio` r1_* (5), r2_* (3) | R15, R16 | `sql` r15_* (2), r16; `test_f150_albaranes` r34 |
| R3 | `sql` r3_* (7); f157, f161 y f168 adaptados | R17 | `sql` r17_* (4); `sandbox` r17 |
| R4 | `sql` r4_* (2), r4 de la llamada | R18 | `sql` r18, r17_r18 (orden) |
| R5 | `sandbox` r5 (52 casos + immutable) | R19 | `sql` r19; `sandbox` r19 |
| R6-R8 | `sql` r6_* (3), r7_* (3), r8; f073 (hash), f128, f153, f172 | R20 | `sandbox` r20_* (5) |
| R9, R10 | `sql` r9_* (2), r10, con huella | R21, R22 | `diccionario` r21_* (5), r22_* (3); f140, f150, f175 |
| R11, R12 | `sql` r11_* (3), r12 (2) | R23 | `diccionario` r23_* (10: + `salen_de_la_vista`, `azure_apps`) |
| R13 | `diccionario` r13_* (2) | R24 | `diccionario` r24_* (5) |
| R14 | `dominio` r14_* (11) | R25 | `diccionario` r25_* (7: + `con_signo`, `filtra_como_la_vista`) |
| R26 | `sql` r26_* (2); `test_f150_r32` | R27, R28 | MANUAL T16-T18 (`current.md`) |

## Observaciones (no bloquean)

1. **«Evidencias» de `impl_F-177.md`, sin actualizar.** Dice «91 funciones» y «diccionario 28», y hoy
   son 95 y 32. Conviene ponerlo al día en la pasada de evidencias.
2. **`current.md` dice que el comando exacto de T16 está «entero» en `tasks.md`.** La consulta nueva de
   la vista solo está en `current.md`: conviene decirlo ahí.
3. **El 7,04 sigue en `current.md`** (punto (2), para el humano), y el «7,0 M€» en el borrador a Juan
   Romero (`spec_F-177.md`). Los dos salen del FIFO por línea (§3), y la vista no los reproduce. Si el
   correo sale, que diga cómo se midió o que remita a `dias_desde_ultima_prevision`.
4. **`build_compras_step.py`, línea 24.** Sigue diciendo «No necesita `stg` ni `mart`», y es falso desde
   F-168. Lo arreglará la próxima feature que toque el fichero, o una entrada en el backlog.
5. **Siguen las observaciones 3 y 4 de la pasada 1**: `specs/F-054-.../tasks.md` entró con el arranque, y
   `current.md` pesa 466 KB y arrastra sesiones cerradas.
6. **Para la pasada de evidencias, M4.** Con la suite entera lo caza un test de TEXTO (`test_f177_r15_*`),
   no uno de comportamiento. Esa pasada decide si choca con RM3, y se lo dice al humano al pedir la aceptación.

## Propuestas de automejora (para el humano; no aplicadas)

1. **Cifras de una ficha** (de la pasada 1). En `implementer.md` o como punto de C4: «Toda cifra que una
   ficha atribuye a un objeto publicado dice con qué agregación de ESE objeto se reproduce».
2. **Cuando el reviewer no puede pasar la puerta.** `reviewer.md` dice «Si falla → CHANGES_REQUESTED», y
   no prevé no poder ejecutarla (worktree sin `.env`, las dos pasadas). Propuesta: «C1 condicionado»,
   con quién pasa la puerta y dónde, y el líder deja su salida en `progress/` antes de cerrar.
