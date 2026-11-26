# progress/review_F-171.md
Revisión completa (pasada 1, principal) · `dc4f4a4...79769f5` (base `main`, 14 commits)

## Veredicto: CHANGES_REQUESTED (RECHAZADO)

Lo de fondo está bien y lo he comprobado contra PostgreSQL 16 real: el administrativo lee de
`personal` EXACTAMENTE las 45 columnas de `COLUMNAS_ADMINISTRATIVO` (ni NIF, ni DNI, ni importes,
ni `SELECT *`), y `02_roles.sql` y la nocturna son idempotentes y no cambian ni un permiso de los
otros nueve roles. Se rechaza por **RM7**: la verificación R8 («tras las concesiones») se puede
mover ANTES de conceder las columnas y la suite entera, sandbox incluida, sigue en verde; con ese
cambio y un fallo en la concesión, el login lee el NIF cada noche con `verificacion_administrativo
= ok` (H1, reproducido). El arreglo es un test de orden. Además, mi puerta salió en rojo por el
entorno (C1, abajo): no bloquea a F-171, pero aún no la he visto verde.

**Nivel de rigor:** `critico` (declarado; el diff no toca `rigor.local.json`): fase RED, cobertura
≥ 90 %, mutación exigida con cero supervivientes sin justificar (tras el APPROVED) y las MANUAL.

## Lo que he ejecutado yo (en copias `git archive` y un clúster PG 16.4 desechable propio)

- **Puerta** (`ARNES_SIN_CACHE=1 bash harness/init.sh`, `79769f5`): **ROJO, por el entorno**:
  `4293 passed, 1 error` y corte de `-x` en la preparación de `test_f023_r12_con_criterio_no_se_
  compila_nada` (`git commit` salió con `0xC0000142`, STATUS_DLL_INIT_FAILED, con las suites de
  otros seis proyectos a la vez). Ese fichero solo: 8 passed. No es de F-171; la del implementer
  (mismo SHA) dio `14171 passed`. La pasada 2 necesita verla entera y verde.
- **Sandbox R17** con `F171_SANDBOX_DSN`: **22 passed** (no es el servicio local del `.env`).
- **`02_roles.sql` como en Azure** (administrador NO superusuario, `CREATEROLE`,
  `createrole_self_grant = 'set, inherit'`, `01_create_database.sql` antes y `personal` con las
  columnas reales 16/19/22/10 más una tabla ajena a la lista): el de `main` y luego el de HEAD →
  huella `has_column/table/schema_privilege` + pertenencias + `pg_default_acl` de los **nueve roles
  anteriores idéntica**; punto 6 exactamente como R15; segunda pasada sin contraseñas, seis «SIN
  CAMBIOS» y **huella de los once idéntica**. Con el login, nombre, obra, unidad y cantidad dan
  fila; `nif`, `dni`, `importe` (también en `WHERE`), `SELECT *`, el importe de la vista, otra tabla
  de `personal`, `postventa_restringida`, `compras_restringida` y `tesoreria`, «permission denied».
- **La nocturna real** (paso y cliente reales, `sigrid_dm_app` + `SET ROLE sigrid_dm_etl`): la de
  `main` y luego la de HEAD → los nueve roles **idénticos**; HEAD en SUCCESS, todas las claves de
  perfiles en `ok`, al administrativo le deja lo de `02_roles.sql`; segunda pasada idéntica.
- **Vuelta atrás del runbook §16** como administrador no superusuario: `rc=0`, los otros intactos,
  nocturna sin el grupo en SUCCESS; sin `ADMINISTRATIVO_PWD`, la guarda 0 para sin crear nada; con
  ella reprovisiona. Árbol de trabajo intacto (solo `?? progress/mutacion_F-164.json`, ajeno).

## H1 · RM7: la postcondición R8 no está atada a su sitio (BLOQUEA)

Mutaciones de orden a mano en una copia; base de `test_f171_perfil_administrativo.py` +
`test_f171_roles_sql.py`: 140 passed. Las del paso, también contra la sandbox:

| Mutación (copia) | Resultado |
|---|---|
| M1 `apply_veto` DETRÁS de `apply_columnas_administrativo` | muerto: `r6_el_bloque_detras_del_postventa_y_en_orden`; sandbox 3 failed |
| M2 `apply_columnas_administrativo` DETRÁS de `lecturas_indebidas` + `columnas_legibles` | **VIVO**: 140 passed; sandbox **22 passed** |
| M3 `02_roles.sql` 5 septies a): columnas ANTES del bucle de veto | muerto: `r15_las_columnas_son_las_de_r2_y_van_detras_del_veto` |
| M4 la pertenencia del login ANTES del 5 septies b) | muerto: `r15_la_mitad_del_administrador_veto_y_pertenencia_al_final` |
| M5 el 5 septies b) vuelve a vetar `personal` | muerto: el mismo test |

M2 no es teórico: la verificación corre entonces entre el veto (que deja `personal` limpio) y la
concesión, así que **nunca ve lo que el propio bloque concede**. Medido en la sandbox con un fallo
inyectado en la concesión (además de las columnas, `GRANT SELECT` de la tabla entera
`personal.recursos`): HEAD → **FAILED** con `personal.recursos.nif (SELECT)` y las demás; HEAD+M2
→ **SUCCESS**, `verificacion_administrativo = ok` dos noches seguidas, y el login lee `nif`. R8 es
la defensa en profundidad de «nunca el NIF» y ningún test sostiene que vaya detrás.

## Checkpoints

- **C1** [ ] Mi puerta, en rojo por el entorno (arriba): hay que verla verde en la pasada 2.
  [x] Existen los siete ficheros del arnés.
- **C2** [x] Una sola activa (F-171, `in_review`), cogida de `todo` con el OK del humano, en su rama.
- **C3** [x] Hexagonal: lista y sentencias puras en `grants.py`, catálogo en el cliente,
  orquestación en el paso; dominio intacto; `sql/personal/` sin tocar (R16). Cabecera con ruta;
  sin `print`, TODO, secretos ni dependencias; `ruff` limpio en lo nuevo (O4). Trampas Sigrid: no
  aplican (permisos); `cantidad` en MES = fracción, bien contada.
- **C3 bis** N/A: no toca `docs/referencia/`.
- **C3 ter** [x] Decisiones del humano con fecha (2026-11-26) y origen (correo de Juan Romero del
  2026-11-25); lo recomendado y lo decidido, en columnas separadas (D1-D10).
- **C3 quater** [x] `azure-apps` `dd00759`: solo `datamart_seg_anual.md` (+45), commit aparte, SHA en
  el informe, contenido = Frontera y A1-A8. Ya está en `origin/main`, empujado con commits
  posteriores de otros proyectos; el informe aún lo da por pendiente (cambio 3).
- **C4** [ ] Cada requisito con test en verde (tabla), **pero el orden de R8 sin test (H1)**.
  [x] Unit sin red ni BBDD. [ ] MANUAL: `current.md` dice «T12 (despliegue, runbook §16 y R21)»
  sin comandos (cambio 2). [x] Dobles contra el original (`test_f025_contrato_cliente`; arreglado
  en `66c39d3`).
- **C4 bis** [x] Nivel. [x] Fase RED con salida real (135 failed, sin errores de importación).
  Cobertura: `[OK]` 100 % (115/115) en la puerta del implementer; la mía dio 27,8 % porque el
  corte de `-x` no dejó correr los tests de F-171: se vuelve a mirar en la pasada 2.
  [x] «Evidencias» con los cuatro números y la capa.
  **Mutación, RM1-RM6, supervivientes y workers:** pendiente, pasada de evidencias (el SQL de
  catálogo y `02_roles.sql` no los muta la herramienta: los cubren sus tests de texto y H1).
  **RM7** [ ] H1 (aplicado ya aquí: el requisito central es un orden). Capa e2e: N/A (`CAPA E2E:
  N/A`, sin `servicios.json` ni requisitos `(capa: e2e)`).
- **C4 ter** N/A: no existe `harness/rutas_sensibles.json`.
- **C5** [x] T1-T11 `[x]` con commits `F-171 Tn:` (T9-T10 juntos; T10 es el de `azure-apps`); T12
  MANUAL, pendiente con su receta en `tasks.md`. Sin temporales propios; `features.json` al día.

## Cobertura: requisito → test (`tests/test_f171_*.py`)

| Req. | Tests |
|---|---|
| R1 | `r1_*` (5) + `r1_sin_grupo…`, `r1_configuracion_anterior…` |
| R2, R3 | `r2_la_lista_exacta`, `r2_…inmutable…`; `r3_*` (1 + 16 + 45 parametrizados) |
| R4, R5 | `r4_*` (16 + 3), `r5_*` (1 + 6 + 3) |
| R6, R7 | `r6_build_*` (3), `r6_r7_apply_columnas…`, `r6_el_bloque…en_orden`, `r6_una_vista…`; `r7_*` (4); sandbox `r6_el_revoke…` |
| R8 | `r8_*` (6) — **falta el orden respecto a la concesión (H1)** |
| R9-R11 | `r9_*`, `r10_*` (2), `r11_*` (2) |
| R12 | `r12_*` (2); sandbox `r17_un_permiso_de_columna_en_lo_vetado…` |
| R13, R14 | `r13_*` (2) + suites de F-135/136/141/146/156; `r14_*`; y las huellas en PG real |
| R15, R16 | `roles_sql::r15_*` (12), `r16_*` (2) |
| R17 | sandbox (22): `skip` en la puerta; 22 passed con DSN (yo) |
| R18-R20 | `diccionario::r18_*` (4), `r19_*` (4), `r20_*` (4) |
| R21 | MANUAL (T12) |

## Cambios requeridos

1. **H1:** en `tests/test_f171_perfil_administrativo.py` (test nuevo o ampliando
   `test_f171_r6_el_bloque_detras_del_postventa_y_en_orden`, línea 607), para `GRUPO_A` y
   `LOGIN_A`: índice de `("columnas", GRUPO_A)` menor que el de `"verifica"` y que el de
   `"legibles"` de cada uno. Probado en una copia: pasa en HEAD y **falla con M2**. Con su RED en
   `progress/impl_F-171.md` (orden roto en una copia y el fallo pegado). Opcional: en la sandbox,
   una concesión de más inyectada debe dar FAILED.
2. **C4:** la sección de F-171 de `progress/current.md` lista T12 con sus comandos exactos (o remite
   a «`tasks.md` §T12 pasos 1-8 y runbook §16»), diciendo qué es del líder y qué del humano.
3. `progress/impl_F-171.md` («Pendiente» y fila T10): `dd00759` ya está en `origin/main`.

## Observaciones (no bloquean)

- **O1 ·** `R-PERFILES` dice «RESTRINGIDO (administrativos)» (lo exige `test_f141_r26`): con un
  perfil llamado ADMINISTRATIVO, el modelo puede entender que los administrativos no ven
  `personal`. Si el humano quiere, «(administrativos sin partes)»; cuesta caracteres del tope F-147.
- **O2 ·** R12 endurece la verificación de TODOS. Leído en Azure hoy (solo catálogo, como
  `sigrid_dm_app`): **0 columnas** con ACL propia fuera de `pg_*`, y los dos roles nuevos aún no
  existen. La primera nocturna no dará falsos positivos por R12.
- **O3 ·** `columnas_administrativo_en_conflicto` admite `personal.obj`, pero el `build` lo citaría
  `"personal"."personal.obj"` (saldría como ausente; no expone). Hoy la lista va sin prefijo.
- **O4 ·** El I001 de `ruff` en `apply_grants_step.py` (`ESQUEMAS_PROPIOS_POSTVENTA`) viene de `main`.
- **O5 ·** `current.md` arrastra ~6.200 líneas de sesiones cerradas (deuda previa de C2). **O6 ·**
  `feature/F-165-version-vigente-master` sigue en v83: quien fusione segundo, v85.
- **O7 ·** Desviaciones 1-3, justificadas: la 1 la reproduce la sandbox (`r15_el_revoke_del_
  administrador…`), la 2 no cambia comportamiento (huellas idénticas) y la 3 pasa F-147 (38.738).

## Automejora (propuesta, no aplicada)

- **RM7, la otra cara** (`reviewer.md`): «una VERIFICACIÓN posterior también protege un orden: se
  prueba moviéndola antes de lo que verifica». Hoy invita a mutar solo las puertas previas.
