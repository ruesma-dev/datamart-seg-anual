# progress/review_F-171.md
Revisión incremental desde `79769f5` (pasada 2, principal) · `79769f5..938e04c` (6 commits)

Pasada 1 (completa, `dc4f4a4...79769f5`): **CHANGES_REQUESTED** por H1 (RM7: la verificación R8
se podía mover antes de conceder las columnas sin que nada cayera), C4 (T12 sin comandos en
`current.md`) y el SHA de `azure-apps` dado por pendiente. Lo demás quedó dado por bueno.

## Veredicto: APPROVED (APROBADO), con C1 por la vía escrita abajo

Los tres cambios cerrados, y el test nuevo cae con mi M2 (reproducido). El delta no toca producción.
**C1, a la vista:** mis dos puertas de esta pasada salieron con exit 1 por un test AJENO y sensible
a la carga (`test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`), que pasa solo. He visto en verde,
sobre `938e04c`, los 14172 tests de la suite (en tres tramos, totales idénticos a los de la puerta
del implementer) y la cobertura 115/115. Acepto su puerta (exit 0, mismo código) como el exit 0 de
C1, porque el líder me dejó decidirlo. **Condición:** la pasada de evidencias no se aprueba sin una
puerta entera con exit 0 vista por el reviewer.

**Nivel de rigor:** `critico` (declarado; el diff no toca `rigor.local.json`): fase RED, cobertura
≥ 90 %, mutación exigida con cero supervivientes sin justificar (tras este APPROVED), las MANUAL.

## Pasada 2 · el delta

- **Qué toca:** `tests/test_f171_perfil_administrativo.py` (+18), `progress/current.md`,
  `progress/impl_F-171.md` y este informe. **Ni una línea de producción**: no cambia firma, fichero
  ni alcance. Recalculado en HEAD con `harness.alcance` + `generar_mutantes`: 4 ficheros, 408
  líneas, 53 candidatos, lo mismo que en `79769f5`. Nada de lo aprobado queda invalidado.
- **Cambio 1 (H1)** cerrado. `test_f171_r8_la_verificacion_va_detras_de_conceder_las_columnas`:
  para `GRUPO_A` y `LOGIN_A`, el índice de `("columnas", GRUPO_A)` es menor que el de `verifica` y
  que el de `legibles`. **Reproducido por mí** en una copia nueva de `938e04c` (`git archive`, fuera
  del árbol), con la M2 de la pasada 1 aplicada por un script (las 11 líneas del bloque de columnas,
  movidas detrás del bucle de `lecturas_indebidas` + `columnas_legibles`):
  - base, `test_f171_perfil_administrativo.py` + `test_f171_roles_sql.py`: **141 passed**;
  - con M2: **1 failed, 140 passed**; cae el test nuevo, y solo él (`:645 AssertionError:
    sigrid_dm_perfil_administrativo_ro: lecturas_indebidas tras conceder`).
  La traza RED del informe coincide (misma línea y mensaje); el árbol quedó limpio. M1, M3, M4 y
  M5 ya caían en la pasada 1, y el delta no toca lo que las mataba.
- **Cambio 2 (C4)** cerrado. `current.md` lista T12 en ocho pasos, con su comando o la consulta
  entera, quién lanza (humano) y quién solo lee (líder), y remite a `tasks.md` §T12 y runbook §16.
- **Cambio 3** cerrado. `impl_F-171.md` («Pendiente», fila T10) y `current.md`: `dd00759` ya en
  `origin/main` (comprobado: lo contiene `origin/main` de `azure-apps`).
- **Puerta.** La del implementer corrió sobre `1dff2a7`: empezó a las 17:18 UTC, después del último
  commit con código, y `1dff2a7..938e04c` solo toca `impl_F-171.md`. Por sí sola **no me basta**,
  porque no la vi ejecutarse. **La repetí dos veces, tal cual**, sobre `938e04c`, con campañas de
  mutación y suites de otros cinco proyectos en la máquina:
  - las dos, `1 failed, 6856 passed, 2455 skipped`, cortadas por `-x` en `test_f059_r9_timeout_
    mata_el_arbol_y_no_es_rojo`: `FileNotFoundError` de `nieto.pid`. El test da al hijo
    `timeout_s=3` fijos para arrancar Python y escribir el pid, y no usa `harness/tiempos.py`;
  - ese test solo: 98 passed; bajo `coverage`, falla 1 de 2 (4,9 s frente a 6,2 s). Es de F-059
    (arnés), y F-171 no toca `harness/` ni ese test. La de la pasada 1 cayó en otro ajeno
    (`test_f023_r12…`, `0xC0000142`; solo, 8 passed);
  - **el resto de la suite, ejecutado por mí** (los 179 ficheros detrás de `test_f059_ejecucion.py`,
    con F-135/136/141/146/156/171 dentro), bajo `coverage`: **7228 passed, 141 skipped, 0 failed**.
    6856 + 1 + 87 restantes de F-059 + 7228 = **14172 passed**, y 2455 + 141 = **2596 skipped**:
    los mismos números que la puerta del implementer;
  - `python -m harness.cobertura --base main` sobre esa medición: **100,0 % (115/115)**;
  - lo demás de mi puerta, `[OK]` (TAMAÑO, CARRIL y CAPA E2E N/A, rama, BACKLOG); árbol limpio.

## Lo verificado en la pasada 1 (en copias y en un PostgreSQL 16.4 desechable propio)

- `02_roles.sql` como en Azure (admin no superusuario) y la nocturna real: los **nueve roles
  anteriores, idénticos** entre `main` y HEAD; ambos idempotentes. El login lee nombre, obra, unidad
  y cantidad; `nif`, `dni`, `importe`, `SELECT *` y los esquemas restringidos, «permission denied».
  Vuelta atrás §16 y guarda 0, bien. Sandbox R17: 22 passed. RM7: M1, M3, M4 y M5, muertas; M2 vivía
  (con un `GRANT` de más, SUCCESS y el login leyendo `nif`), y ahora la mata el test nuevo.

## Checkpoints (estado tras la pasada 2)

- **C1** [x] Exit 0 en la puerta del implementer (`1dff2a7`, mismo código), con su suite vista en
  verde por mí en tramos (arriba); mis dos puertas, exit 1 por el test ajeno. [x] Los siete ficheros.
- **C2** [x] Una sola activa (F-171, `in_review`), cogida de `todo` con el OK del humano, en su rama.
- **C3** [x] Hexagonal: lista y sentencias puras en `grants.py`, catálogo en el cliente,
  orquestación en el paso; dominio intacto; `sql/personal/` sin tocar (R16). Cabecera con ruta;
  sin `print`, TODO, secretos ni dependencias; `ruff` limpio en lo nuevo (O4). Trampas Sigrid: no
  aplican (permisos); `cantidad` en MES = fracción, bien contada.
- **C3 bis** N/A: no toca `docs/referencia/`.
- **C3 ter** [x] Decisiones del humano con fecha (2026-11-26) y origen (correo de Juan Romero del
  2026-11-25); lo recomendado y lo decidido, en columnas separadas (D1-D10).
- **C3 quater** [x] `azure-apps` `dd00759`: solo `datamart_seg_anual.md` (+45), commit aparte, SHA en
  el informe, contenido = Frontera y A1-A8; ya en `origin/main`, y el informe ya lo dice.
- **C4** [x] Cada requisito con test trazable en verde (tabla), el orden de R8 incluido.
  [x] Unit sin red ni BBDD (la sandbox, `skip` sin DSN). [x] MANUAL en `current.md` con su comando.
  [x] Dobles contra el original (`test_f025_contrato_cliente`; arreglado en `66c39d3`).
- **C4 bis** [x] Nivel. [x] Fase RED con salida real (135 failed sin errores de importación; y la
  de H1). [x] Cobertura 100 % (115/115), medida por mí. [x] «Evidencias»: cuatro números y capa.
  **Mutación, RM1-RM6, supervivientes y workers: pendiente, pasada de evidencias** (53 mutantes en
  el alcance; el SQL y `02_roles.sql` no los muta la herramienta: tests de texto y mutaciones de orden).
  **RM7** [x] Cinco mutaciones de orden, todas muertas (M2 desde `2cb94e2`). Capa e2e: N/A (`CAPA
  E2E: N/A`, sin `servicios.json` ni requisitos `(capa: e2e)`).
- **C4 ter** N/A: no existe `harness/rutas_sensibles.json`.
- **C5** [x] T1-T11 `[x]` con commits `F-171 Tn:` (T9-T10 juntos; T10 es el de `azure-apps`) y los
  de la pasada 1 con `F-171 H1/C4`; T12 MANUAL, pendiente con su receta. `features.json` al día.

## Cobertura: requisito → test (`tests/test_f171_*.py`)

| Req. | Tests |
|---|---|
| R1 | `r1_*` (5) + `r1_sin_grupo…`, `r1_configuracion_anterior…` |
| R2, R3 | `r2_la_lista_exacta`, `r2_…inmutable…`; `r3_*` (1 + 16 + 45 parametrizados) |
| R4, R5 | `r4_*` (16 + 3), `r5_*` (1 + 6 + 3) |
| R6, R7 | `r6_build_*` (3), `r6_r7_apply_columnas…`, `r6_el_bloque…en_orden`, `r6_una_vista…`; `r7_*` (4); sandbox `r6_el_revoke…` |
| R8 | `r8_*` (6) + `r8_la_verificacion_va_detras_de_conceder_las_columnas` (H1) |
| R9-R11 | `r9_*`, `r10_*` (2), `r11_*` (2) |
| R12 | `r12_*` (2); sandbox `r17_un_permiso_de_columna_en_lo_vetado…` |
| R13, R14 | `r13_*` (2) + suites de F-135/136/141/146/156; `r14_*`; y las huellas en PG real |
| R15, R16 | `roles_sql::r15_*` (12), `r16_*` (2) |
| R17 | sandbox (22): `skip` en la puerta; 22 passed con DSN (yo) |
| R18-R20 | `diccionario::r18_*` (4), `r19_*` (4), `r20_*` (4) |
| R21 | MANUAL (T12) |

## Cambios requeridos

Ninguno para el implementer. Para la pasada de evidencias: la puerta entera con exit 0 vista por el
reviewer, mejor sin campañas de otros proyectos a la vez. Y la campaña sobre este mismo alcance.

## Observaciones (no bloquean)

- **O1 ·** `R-PERFILES` dice «RESTRINGIDO (administrativos)» (lo exige `test_f141_r26`): con un
  perfil llamado ADMINISTRATIVO, el modelo puede entender que los administrativos no ven
  `personal`. Si el humano quiere, «(administrativos sin partes)»; cuesta caracteres del tope F-147.
- **O2 ·** R12 endurece la verificación de TODOS. Leído en Azure (solo catálogo, como
  `sigrid_dm_app`): **0 columnas** con ACL propia fuera de `pg_*` y los dos roles nuevos aún no
  existen. La primera nocturna no dará falsos positivos por R12.
- **O3 ·** `columnas_administrativo_en_conflicto` admite `personal.obj`, pero el `build` lo citaría
  `"personal"."personal.obj"` (saldría como ausente; no expone). **O4 ·** El I001 de `ruff`, de `main`.
- **O5 ·** `current.md` arrastra ~6.200 líneas de sesiones cerradas (deuda previa de C2), y su
  primera línea de F-171 aún dice «14171 passed». **O6 ·** `feature/F-165-version-vigente-master`
  sigue en v83: quien fusione segundo, v85.
- **O7 ·** Desviaciones 1-3, justificadas: la 1 la reproduce la sandbox (`r15_el_revoke_del_
  administrador…`), la 2 no cambia comportamiento (huellas idénticas) y la 3 pasa F-147 (38.738).

## Automejora (propuesta, no aplicada)

- **RM7, la otra cara** (`reviewer.md`): «una VERIFICACIÓN posterior también protege un orden: se
  prueba moviéndola antes de lo que verifica». Hoy invita a mutar solo las puertas previas.
- **`test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`** (genérico: a `arnes-base`): esperar a
  `nieto.pid` antes de contar el timeout, o escalarlo con `harness/tiempos.py`. Hoy, con carga, da
  dos rojos seguidos de la puerta sin culpa de nadie.
- **C1 ante un rojo del entorno** (`reviewer.md`, protocolo 1): escribir qué vale cuando la puerta
  cae en un test ajeno que pasa solo. Aquí fue: suite entera vista en tramos con totales idénticos,
  más el exit 0 de otra ejecución del mismo código. Que lo decida el humano, no cada reviewer.
