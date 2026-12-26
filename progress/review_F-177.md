<!-- progress/review_F-177.md -->
# F-177 · Review, pasada principal · CHANGES_REQUESTED

Revisión completa (pasada 1): `git diff 8c17212..c5561b5b` (HEAD `c5561b5ba306e457c4a39f56d981518fa7859c41`).

**Veredicto: CHANGES_REQUESTED.** Hay un único cambio requerido, y es de texto: una cifra publicada de la
vista nueva no sale de la vista. El código, el SQL y los tests quedan aprobados hasta `c5561b5b`; la
pasada 2 revisa solo el delta. El veredicto queda además **condicionado a la puerta completa del líder**
(T21, con `.env`), que no he lanzado porque me lo pidió así.

## Nivel de rigor

`critico`, declarado en `features.json` (disparadores 1, dinero, y 4, contrato público, en `design.md`).
Exige fase RED, cobertura de lo cambiado ≥ 90 %, campaña de mutación (uno por línea, 60 % acotado a
[100, 300], 0 supervivientes sin justificar) y MANUAL con su comando. La capa e2e es informativa.
`harness/rigor.local.json` no existe y la rama no lo toca.

## Lo que he comprobado yo (no lo he tomado del informe)

- **Tests de F-177**: 205 passed y 60 skipped sin la variable; la **sandbox**, en un PG 16 desechable
  (`scratchpad/pg177`, puerto 55179, parada al acabar; el servicio de Windows sin tocar): `60 passed`.
- **Mutantes del SQL**, en una copia: M3 (`WHERE f.clase = 'NORMAL'` → `'PREVISION'`) da 3 fallos y M5
  (precedencia invertida) da 4, como el informe. Los dos míos también mueren: quitar `x.clase` solo de
  `acumulado` da 60 errores (la guarda R18) y `LIKE '%IMPU%'` → `'IMPU%'` da 5 fallos.
- **Huellas de R9, R10 y R12**: las cuatro de `HUELLA_HOY`, recalculadas sobre `03_views.sql` de
  `8c17212`, coinciden. `03_views.sql` compila y responde sobre tablas mínimas.
- **Tests ajenos adaptados** (19 ficheros): 1310 passed y 5 skipped. Todos acotan la excepción a una
  lista cerrada o a un hash fijo; ninguno se ata al árbol de trabajo (C4).
- **Diccionario y guardián** (f006, f047, f054_contexto, f147, f149): 1738 passed, 391 skipped y 1 fallo
  del `.env` (`test_f006_r9`). Los 83 fallos del `.env` salen idénticos en la base según las listas del
  implementer; una muestra de 4 (f006 r9, f024 r19, f108 r12, f118 r25) falla igual en un `git archive`
  de `8c17212`, por `SigridApiSettings` y «Field required».
- **Resto**: `ruff` limpio en lo nuevo; `harness.tamano` en verde; `git status` limpio. `run-all`
  construye `stg` antes que `tesoreria` y `compras`; `execute_sql_file` sin parámetros no toca los `%` del
  `LIKE`; los permisos se heredan (`grants.py`) y la vista nueva no lee `tesoreria`.

## Cambios requeridos

1. **La cifra de `compras.v_previsiones_vivas` no es la que da la vista.** Hay que corregirla en tres
   sitios: la ficha `v_previsiones_vivas` de `config/diccionario/compras.yaml` (su `descripcion`), la nota
   del término `prevision` de `config/diccionario/glosario.yaml` y la fila de la vista en
   `azure-apps/datamart_seg_anual.md`. Los tres dicen que la previsión viva es de **13,50 M€, 7,04 de ellos
   de antes de 2025**, y azure-apps añade «con signo».
   - La vista publica `importe_prevision_viva` CON SIGNO (`agregacion: suma`) y deja dentro los pares
     negativos (`HAVING ... <> 0`). Sumarla da **≈ 12,62 M€**, no 13,50.
   - Según `progress/spec_F-177.md` §2, 13,498 es el neto «con suelo 0» de 876 pares, y otros 139 pares
     negativos suman −0,882. Las líneas con signo dan +241,69 − 229,07 = 12,62.
   - El 7,04 sale del FIFO línea a línea por fecha (§3), y la vista no lo puede reproducir.
   - Un agente que lea la ficha y sume la vista se encuentra un 7 % de diferencia sin explicación: es la
     «afirmación falsa» de `docs/CONVENTIONS.md` (sección del diccionario).
   - **Qué hacer.** Que cada cifra diga con qué consulta de la vista se reproduce: «13,50 = Σ de los pares
     con `importe_prevision_viva > 0`; con los 139 negativos (−0,88) la suma da 12,62». Que el 7,04 diga
     cómo se midió o se sustituya por una cifra que salga de la vista.
   - **Tests.** Que `test_f177_r23_la_ficha_de_la_vista_de_previsiones_vivas` fije también la cifra con
     signo.
   - **azure-apps.** Commit aparte, con `git pull --rebase` antes y sin push. No reabre ninguna decisión:
     D2 sigue igual y solo cambia el texto.

## Checkpoints

- **C1 · condicionado.** No he lanzado `ARNES_SIN_CACHE=1 bash harness/init.sh`: lo pasa el líder en una
  copia con `.env` (T21), y sin su verde no se cierra. Los ficheros base existen: [x].
- **C2 · [x].** Una sola feature activa (F-177, `in_review`), arrancada por orden del humano el
  2026-12-25, en su rama. `current.md` describe la sesión (ver la observación 4).
- **C3 · [x].** Hexagonal: el dominio es puro (`proyeccion_caja` solo importa `clase_albaran`) y el SQL
  va en su capa, con `NN_`. Ruta en la primera línea de los ficheros nuevos. Sin `print`, TODO ni
  secretos (barrido del diff con los patrones de clave, IP, GUID y correo: ninguno). Sin dependencias
  nuevas: `hypothesis` no entra (desviación 1). Las trampas de Sigrid (ámbito y fase, origen frente a
  mes, `obrfasamb`) no aplican.
- **C3 bis · N/A.** La rama no toca `docs/referencia/`.
- **C3 ter · [x].** Cada decisión lleva fecha y origen (D1-D7 del 2026-12-25, desviaciones del
  2026-12-26, «Ok»). D6 consta como pendiente del humano, antes de desplegar, en `current.md`.
- **C3 quater.** [x] `fb707bb` va aparte y toca solo `datamart_seg_anual.md` (35 líneas más, 4 menos).
  [x] Su SHA consta en el informe. [x] Sin push: ninguna rama remota lo contiene (`main` va 5 por
  delante). [ ] El documento no dice lo que hace el código: «con signo (13,50 M€)», cambio 1. El resto
  casa con §11 de la spec.
- **C4 · [x].** Cada R tiene su test (tabla de abajo) y todos pasan. Los unitarios no tocan red ni base
  (la sandbox se salta sin `F177_SANDBOX_DSN`). T16-T18 están en `current.md` con su comando exacto, y
  T18 usa los nombres de paso reales de `_meta.etl_runs` (`record_run_completed`). Opciones repetibles:
  N/A, no hay argumentos nuevos. Los tests ajenos adaptados están acotados. Dobles: `_Pg.connection`
  existe en `PostgresClient` (la comprobación automática es de `init.sh`).
- **C4 bis.**
  - [x] Rigor declarado.
  - [x] **Fase RED** con traza real: T1 (`ImportError` del módulo y luego de `neto_fifo_por_clase`), T3
    («31 failed, 62 passed» con sus nombres) y T9 (dos `AssertionError` pegados). Para R20, la ruptura
    deliberada de los mutantes del SQL.
  - [ ] **Cobertura**: depende de la línea `PUERTA COBERTURA` de la puerta del líder (condición).
  - [x] «Evidencias» con los cuatro números, salvo la cobertura (puerta) y los workers (no hay campaña
    todavía).
  - **Pendiente: pasada de evidencias** (T19): totales, RM1-RM7 y supervivientes. Para T19: la tabla
    manual del SQL describe los mutantes con palabras y le faltan fichero, línea y texto exacto original
    → mutado (C4 bis). M4, declarado «equivalente», necesita la aceptación escrita del humano (`critico`).
  - Capa e2e: N/A, la spec no marca ningún requisito `(capa: e2e)`.
- **C4 ter · N/A.** No hay `harness/rutas_sensibles.json`.
- **C5 · [x]** para lo que toca ahora. Cada tarea hecha tiene su commit `F-177 Tn:`. Quedan abiertas
  T16-T18 (MANUAL tras la nocturna), T19 (después de esta revisión) y T21 (puerta). Nada sin rastrear;
  `features.json` dice `in_review`.
- **Desviaciones.** Las cinco filas tienen su test (o un N/A con motivo) y la aprobación del humano con
  fecha. La otra lectura de R14 la ejecuté en una copia: sin el `raise`, `test_f177_r14_una_clase_
  desconocida_falla` se pone rojo (`KeyError` en vez de `ValueError`). El cruce de la rama con §3-§4 no
  encuentra ningún fichero sin prever salvo `specs/F-054-.../tasks.md` (observación 3). Ningún commit
  dice compactar la spec.

## Trazabilidad R → test (todos en verde; la sandbox, contra PG 16)

| R | Test(s) | R | Test(s) |
|---|---|---|---|
| R1, R2 | `dominio` r1_* (5; 48 referencias), r2_* (3) | R15, R16 | `sql` r15_* (2), r16; `test_f150_albaranes` r34 |
| R3 | `sql` r3_* (7); f157, f161 y f168 adaptados | R17 | `sql` r17_* (4); `sandbox` r17 |
| R4 | `sql` r4_* (2, por fichero), r4 de la llamada | R18 | `sql` r18, r17_r18 (orden); mutante «acumulado» |
| R5 | `sandbox` r5 (52 casos + immutable) | R19 | `sql` r19; `sandbox` r19 |
| R6-R8 | `sql` r6_* (3), r7_* (3), r8; f128, f153, f172 | R20 | `sandbox` r20_* (5) |
| R9, R10 | `sql` r9_* (2), r10, con huella | R21, R22 | `diccionario` r21_* (5), r22_* (3); f140, f150, f175 |
| R11, R12 | `sql` r11_* (3), r12 (2, huella de la base) | R23, R24 | `diccionario` r23_* (8), r24_* (5) |
| R13 | `diccionario` r13_* (2) | R25, R26 | `diccionario` r25_* (5; literal contra `8c17212`); `sql` r26_* (2) |
| R14 | `dominio` r14_* (11; 2 propiedades de 400 casos) | R27, R28 | MANUAL T16-T18 (`current.md`) |

## Observaciones (no bloquean; conviene arreglarlas en la misma pasada)

1. **`build_compras_step.py`, línea 24.** Dice «No necesita `stg` ni `mart`», y desde F-177 `01` llama a
   `stg.fn_clase_albaran` (desde F-168 ya lo hacía `16`). La primera noche con la imagen nueva, si
   `build_stg` falla antes de su último sub-paso, la función aún no existe y falla `compras/01`, el
   corazón de `compras`; después la función persiste. Conviene decirlo, con su fila en «Desviaciones».
2. **`docs/ARCHITECTURE.md`, línea 280.** Pone «las 31 (H01-H31 desde F-150)», pero H31 es de F-177.
3. **Fichero de otra feature.** `specs/F-054-.../tasks.md` (T13 marcada) entró con el arranque del líder
   (`77c91264`): es papeleo de F-054, no implementación. Consta y no lo rechazo.
4. **`progress/current.md` pesa 466 KB** (462 en la base) y arrastra sesiones cerradas desde septiembre.
   No lo empeora F-177, pero C2 pide solo la sesión activa.
5. **Glosario, `prevision`.** Su `consulta_ejemplo` suma `compras.albaran_lineas` sin filtrar
   ALBARAN/PROFORMA ni `R-ALBARAN-ABSURDO` (regla dura), y llama `prevision_viva` a algo que no es lo de la
   vista. Conviene alinearla con `v_previsiones_vivas`, con el mismo filtro y sin dejar `clase_albaran`.
6. **Comentario de `compras/01_documentos.sql`.** Dice que «el `WHERE EXISTS` garantiza que lo tiene»,
   pero el `EXISTS` mira `raw.dca` y `compras.albaranes` une `raw.con` con `JOIN`: quien evita el NULL es
   el `COALESCE`.

## Propuesta de automejora (para el humano; no aplicada)

En `.claude/agents/implementer.md`, o como punto de C4: «Toda cifra que una ficha atribuye a un objeto
publicado dice con qué agregación de ESE objeto se reproduce». La cifra de esta revisión venía de la spec,
medida con otro método (suelo por par, FIFO por línea), y ningún test lo ve.
