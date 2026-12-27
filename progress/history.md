<!-- progress/history.md -->
# Histórico del arnés

Registro append-only. El líder mueve aquí el resumen de cada feature terminada.

---

## F-001 — Comando 'version' en el CLI · 2026-08-08

Rama `feature/F-001-cli-version` (desde `dev` en b979b82). `sdd=false`.
Veredicto APROBADO, detalle en `progress/review_F-001.md`.

`python main.py version` imprime versión, tag de imagen, fecha de build y
versión de Python, y sale con 0. `ETL_VERSION` y `get_build_info()` viven en
`config/settings.py`; el tag y la fecha llegan por `IMAGE_TAG`/`BUILD_DATE`
y valen `local` fuera de un contenedor. El `Dockerfile` los recibe como
`ARG` al final del fichero e `infra/20_build_image.ps1` los inyecta en el
build, de modo que la imagen desplegada dice qué build es.

Decisión: `version` se salta `get_settings()` mediante
`ctx.invoked_subcommand`, porque la configuración aborta sin `SIGRID_API_*`
y este es justo el comando que hace falta cuando el contenedor arranca mal
configurado. Verificado que el resto de comandos siguen configurándose.

Commits: e617309 (T0 backlog + arranque), 83730e3 (T1 comando),
cfbdd1b (T2 tests), e37a6b7 (T3 sellado de imagen).
Tests: 15 → 22.

Pendientes anotados, fuera de alcance: `.ps1` en LF frente a la convención
CRLF (llevar a F-003), `ruff` configurado pero no instalado ni ejecutado por
`init.sh`.

---

## F-008 · Documentación de referencia: tablas de Sigrid, landing zone de acens y sigrid-api

Cerrada el 2026-08-08. `sdd=false`. Rama
`feature/F-008-docs-referencia-sigrid-acens`. APROBADA en segunda revisión
(`progress/review_F-008.md`).

Tres documentos que vivían fuera del repositorio entran como Markdown en
`docs/referencia/`:

- `01_sigrid_tablas.md` — Autodocumentador de la BBDD de Sigrid v.20240618,
  380 páginas, ~22.000 líneas. Diccionario de tablas, campos, tipos e
  índices del sistema origen. Salida literal de `markitdown`, sin retoques,
  para que la conversión sea reproducible; los artefactos de extracción
  (cabecera de página repetida, columnas pegadas) quedan advertidos en su
  cabecera.
- `02_azure_landing_zone_acens.md` — diseño de la Landing Zone. Redactado:
  fuera rangos de red y correos personales; la confidencialidad de acens,
  citada en cabecera.
- `03_sigrid_api.md` — microservicio `sigrid-api`, único punto de acceso a la
  BBDD de Sigrid y a quien llama `etl_sigrid/infrastructure/sigrid/`. Llegó
  ya en Markdown, sin conversión. Redactado: fuera el ID de suscripción y el
  host del SQL on-prem; los nombres de recursos se mantienen porque ya
  estaban en `infra/` y en el `README.md`.

Decisión de método: el reviewer ejecuta su propio barrido de datos sensibles
en vez de fiarse del informe del implementer. Salió limpio (cero correos,
cero GUID, cero IPs internas, cero valores de credencial) y esa práctica se
eleva a checkpoint en C3 bis.

Cambios de arnés incluidos en la feature:

- Regla de las **dos paradas con el humano** (proponer y esperar confirmación
  antes de implementar; resumir después), en `CLAUDE.md`, enganchada al flujo
  de `.claude/agents/leader.md` como PARADA 1 y PARADA 2, y reflejada en
  `.claude/agents/implementer.md`.
- Las cinco propuestas de automejora del review, aplicadas: `.gitignore`
  blinda los originales en PDF y ofimática (P1); `CHECKPOINTS.md` explica
  cómo revisar features `sdd=false` (P2) y añade **C3 bis** para documentos
  que entran de fuera (P5); `CLAUDE.md` aclara que la autorización de
  subagentes no exime de la PARADA 1 (P3); `docs/referencia/README.md`
  recoge las variantes de cabecera y el bloque de redacción (P4).

Backlog: alta de **F-009** (inventario del entorno Azure, prioridad 2, solo
lectura) y **F-010** (carga de los Excels auxiliares, prioridad 9). **D5**
parcialmente cerrada: los Excels van a Azure; falta la storage account y
quién los mantiene.

Commits: e8cd88e, c8e90ea, f8864a7, f61512c, 38cde59 y el de cierre.

---

## F-009 · Inventario del entorno Azure existente

Cerrada el 2026-08-08. `sdd=false`, solo lectura. Rama
`feature/F-009-inventario-azure`. APROBADA en segunda revisión
(`progress/review_F-009.md`).

Entregable: `docs/referencia/04_azure_inventario_dev.md`, inventario de los
99 recursos de los 17 resource groups de la suscripción «Ruesma», redactado
y contrastado contra el diseño de la landing zone de acens.

### Hallazgos que cambiaron el plan

- **`rg-sigridetl-dev-data` es un intento anterior de este mismo ETL**,
  abandonado: Azure Functions + Azure SQL, los diez recursos creados el
  2026-04-17 en cuatro minutos, Function App sin funciones desplegadas y base
  pausada desde el 2026-04-18. Nunca pasó de la ingesta —sin capa `mart`, sin
  vistas ni procedimientos— y su catálogo giraba en torno a mano de obra
  (`hmo`, `hmores`, `res`, `tar`), no al seguimiento económico: solo 6 de sus
  20 tablas coinciden con `config/tables_sigrid.yaml`. **No se hereda nada
  técnico**: los datos son un volcado regenerable desde Sigrid. Abre **D7**.
- **Existe ya un PostgreSQL Flexible Server compartido**,
  `psql-albaranes-rs9k2` (PG 16, `Standard_B1ms`, 32 GB), sirviendo a
  `albaranes` y `partes`. Un servidor, varias bases, cada proyecto en su
  propio resource group. Es el patrón de la casa y el precedente directo de
  D1: la opción A —endpoint público con reglas de firewall— ya está en uso.
- **`infra/00_vars.ps1` apunta a recursos que no existen**:
  `rg-seguimiento-dev`, `cae-seguimiento-dev` y `caj-datamart-seg`. No hay
  ningún Container Apps Job en la suscripción.
- **D2 resuelta**: `acralbaranesdev` es el único ACR, con usuario admin
  deshabilitado.
- **Riesgo de datos personales**: `stg.age` contiene cuentas bancarias de
  terceros y `stg.res` correos e identificadores de acceso, en una base con
  acceso público y sin cifrado de columna, etiquetada `acens-compliance=gdpr`.

### Excepción declarada

El criterio `acceptance` nº 1 prohíbe cualquier `create`. Para leer el esquema
de `sqldb-sigrid-ruesma-etl` se creó **una regla de firewall** acotada a la IP
del puesto, ejecutada por el líder con autorización expresa y repetida del
humano. Queda declarada en el documento y en el informe, y verificada por el
reviewer contra Azure. **La regla sigue puesta**: el humano decide si la
retira.

Salvedad: conectarse reanudó automáticamente la base *serverless*. No se
escribió nada en ella; los datos forenses se capturaron antes de conectar.

Commits: ca1146c, 32a59ec, 27e2e57, 047c450, más los del esquema y ff5a434.

---

## F-005 · Postgres del datamart en Azure (Fase 1)

Cerrada el 2026-08-08. `sdd=true`, spec en `specs/F-005-postgres-azure/`.
Rama `feature/F-005-postgres-azure`. APROBADA en segunda revisión
(`progress/review_F-005.md`). 14 commits. Tests: 22 → **65**.

**Fase 1 (código) completa. Fase 2 (ejecución contra Azure) NO ejecutada**:
queda como runbook para el humano en `progress/impl_F-005.md` §7. Nada se
escribió contra Azure ni contra `psql-albaranes-rs9k2`, que tiene dos bases
en producción; verificado de forma independiente por el reviewer.

### Qué se construyó

- **Base `sigrid_dm` dentro del servidor compartido**, no un servidor nuevo:
  tres ficheros `.sql` de provisión idempotentes, un rol de grupo propietario
  (`NOLOGIN`) con la identidad del job y la cuenta del humano como miembros,
  y un rol de solo lectura para el MCP. El rol de grupo existe para que el
  dueño de los objetos sea siempre el mismo, los cree quien los cree.
- **`apply_grants`** como paso final de `run-all` y como comando suelto, más
  `ALTER DEFAULT PRIVILEGES`. Resuelve que las vistas se reconstruyen con
  `DROP VIEW ... CASCADE` y en PostgreSQL los privilegios mueren con el
  objeto: sin esto, el MCP perdería el acceso cada noche.
- **Telemetría real**: el orquestador deja rastro de cada paso en
  `_meta.etl_runs` —antes solo lo hacían `ingest_raw` y `build_stg`— y un
  comando `timings` con los tiempos por paso. Es la entrada de F-011.
- **Huella de las vistas de consumo** y comparador local ↔ Azure, con
  criterio explícito por bloques (estructura exacta, meses cerrados con
  tolerancia de 0,01 €, bloque vivo solo con avisos).
- **`PG_AUTO_CREATE_DB=false`**: se desactiva el auto-bootstrap que ejecutaba
  `CREATE DATABASE` si la base no existía. Contra un servidor compartido de
  producción era un accidente esperando.
- Autenticación **Entra implementada y probada pero inactiva**, por decisión
  del humano de no tocar el servidor: se usa contraseña en Key Vault, como
  `albaranes` y `partes`. Habilitarla el día de mañana es configuración, no
  código.

### Verificación que merece constar

Los `.sql` de provisión **se ejecutaron de verdad** contra el PostgreSQL
local con los objetos renombrados y borrados al terminar: idempotencia,
`permiso denegado` real del rol de solo lectura al insertar y al crear, y
`ALTER DEFAULT PRIVILEGES` comprobado sobre objetos creados *después* de los
`GRANT`. Encontró así dos errores que habrían reventado delante del humano
contra producción: `pg_database.datowner` no existe (es `datdba`) y
`pg_size_pretty(32 * 1024^3 - ...)` falla por tipo. Y un control negativo del
barrido de secretos: inyectó una contraseña falsa en `.env.example` para
comprobar que la alarma suena.

### El rechazo de la primera revisión

Un **byte NUL** en `infra/00_vars.ps1`, introducido al escribir `.\00_vars.ps1`
en un comentario. No afectaba a la ejecución, pero hacía que git clasificara
el fichero como binario: `infra/00_vars.ps1` desaparecía de los diffs, y es
justo el fichero con el ID de suscripción. El propio reviewer constató que su
primer barrido de GUID sobre el diff salió limpio por ese motivo. La regla
dura «no entran secretos» se estaba volviendo inauditable en silencio.

---

## F-014 · Arnés genérico versionado, reutilizable en cualquier proyecto

Cerrada el 2026-08-09. `sdd=false`, 13 criterios `acceptance`. Rama
`feature/F-014-arnes-generico`. APROBADA en segunda revisión
(`progress/review_F-014.md`). Toca **tres repositorios**.

### Qué se construyó

- **`arnes-base` es ya un repositorio git versionado** (v1.1.0), con el arnés
  genérico separado de lo específico del datamart, `harness/VERSION` que
  `init.sh` imprime, `GUIA_INSTALACION.md` con tres caminos —proyecto nuevo,
  proyecto en marcha, actualizar— e instalador con **modo actualizar que
  enseña el diff** en vez de saltar en silencio lo que ya existe, que era
  justo lo que impedía propagar mejoras.
- **La regla de propagación**, escrita en el `CLAUDE.md` de este proyecto y en
  el del directorio padre **antes** de implementar la feature: si una mejora
  del arnés vale para cualquier proyecto, se porta a `arnes-base` en el mismo
  trabajo.
- **El `CLAUDE.md` del directorio padre** era una copia desactualizada del de
  este proyecto y se cargaba en TODOS los repositorios de `PycharmProjects`:
  mandaba ejecutar `harness/init.sh` y leer `.claude/agents/leader.md` en
  proyectos donde eso no existe. Reescrito como fichero transversal.
- **Documento en `azure-apps`** siguiendo su convención.

### Añadido el 2026-08-09, ya iniciada la feature (criterio nº 13)

Petición del humano: que el arnés impida que Windows suspenda el equipo
mientras hay sesión abierta, para no cortar ejecuciones largas.
`scripts/mantener_despierto.ps1` (API `SetThreadExecutionState`) más los
hooks `SessionStart` / `SessionEnd` vía `scripts/despierto_hook.sh`. Cada
sesión gestiona **su** guardián, etiquetado con el `session_id`, y el
arranque es idempotente. Se incorporó como criterio `acceptance` en vez de
colarse sin revisión.

Dos trampas de PowerShell 5.1 encontradas al probarlo, comentadas en el
código: el literal `0x80000000` se parsea como `Int32` negativo, y `-bor`
sobre `[uint32]` promociona a entero con signo. El script de partida las
esquivaba por casualidad y se rompía al añadir una bandera.

### Lo que rechazó la primera revisión

Cuatro cambios, dos de fondo. El arnés genérico **seguía nombrando las capas
`stg`/`mart`/`cierre`** en `spec-author.md`, que es lo que su propio criterio
nº 6 prohíbe; sobrevivió porque el barrido buscaba `stg/` con barra y el
fichero lo escribía entre comillas invertidas. Y `azure-apps/arnes_base.md`
**se quedó en 1.0.0** cuando el arnés subió a 1.1.0: la regla de propagación
incumplida dentro de la propia feature que existe para evitarlo. Es el
argumento vivo de F-015: una regla escrita no basta si nadie comprueba que se
aplicó.

Los otros dos: `current.md` desactualizado y los `.ps1` de energía sin BOM,
contra la convención de PowerShell del proyecto.

Commits: 53d1127, be54b6c, e33d929, 824e23f, f3c151a en este repositorio;
más los suyos en `arnes-base` y `azure-apps`.

---

# F-015 · Verificar que los tests son de verdad (cerrada 2026-08-09)

**APPROVED a la primera** (`progress/review_F-015.md`), rigor `estandar`,
16/16 tareas, `init.sh` en verde. Spec SDD completa (R1–R20) escrita y
aprobada el mismo día con DA-1..DA-6 tal como se propusieron.

Qué añadió al arnés (todo genérico, portado a `arnes-base` **1.2.0**, commit
local `5006ee8` allí):

- `harness/{alcance,mutacion,cobertura,rigor}.py` + `rigor.json`: mutador
  propio (stdlib, `ast`) sobre las líneas del diff contra `dev`, con informe
  `progress/mutacion_F-XXX.md`, restauración garantizada y timeout por
  mutante; puerta de cobertura de líneas cambiadas; niveles de rigor.
- `init.sh` ejecuta pytest bajo `coverage` y **falla** si la cobertura de las
  líneas cambiadas baja del umbral (80 %, en `rigor.json`). Dependencia nueva
  `coverage>=7.4` en `requirements-dev.txt`.
- `CHECKPOINTS.md`: niveles `documental`/`estandar`/`critico` (default el más
  exigente) + C4 bis. `implementer.md`: fase RED con salida real y sección
  «Evidencias». `reviewer.md`: valida contra el nivel declarado.
- Rigor retroactivo declarado en `features.json` (DA-4).

Evidencias: 166 tests en 1,2 s; 97,5 % de cobertura de lo cambiado (538/552);
autoaplicación 175 mutantes → 13 supervivientes tras cerrar 24 huecos que ni
la fase RED ni el 96,7 % de cobertura habían visto; **línea base F-005: 101
mutantes, 55 supervivientes (45,5 %)**, los 55 analizados, 6 huecos de riesgo
alto (el peor: ningún test fija el default de `auto_create_db`). No se
parchearon: eran el objeto de la medición.

Desviación aceptada por el reviewer: la campaña F-005 corrió en un
`git worktree` aparte (había un `run-all --full` contra Azure en el árbol
vivo); se añadió `--raiz` a la CLI y quedó documentado como práctica
recomendada en la guía de `arnes-base`.

Pendientes elevados al humano (ver `current.md`): MANUAL R20, ¿feature de
refuerzo para los huecos de F-005?, `rigor` de las 9 features sin abrir, y la
automejora del reviewer propuesta en `review_F-015.md` § 6.

Commits: `7ad2e0f` (spec), `8dfa63f` (aprobación), `F-015 T1..T16` (14
commits del implementer), cierre; `5006ee8` en `arnes-base`.

---

# F-004 · Ejecutar el ETL en Azure sin dependencias locales (cerrada 2026-08-09)

**APPROVED sin condiciones a la primera** (`progress/review_F-004.md`), rigor
`estandar`, 11/11 tareas, primera feature del ETL bajo el régimen completo de
F-015. Solo código: no aprovisiona nada en Azure.

Qué hace ahora el ETL: el step `load_excel_aux` (antes un stub SKIPPED)
resuelve los tres Excels auxiliares desde ruta local o URI de blob
(`https://<cuenta>.blob.core.windows.net/...`), autentica con
`DefaultAzureCredential` —sin claves ni SAS; las URIs con query string se
rechazan sin filtrar el token—, lee en memoria sin temporales, valida con
openpyxl y reporta origen/tamaño/hojas. No carga a `aux.*` (eso es F-013).
Arquitectura hexagonal: puerto `AuxFileSource` + adaptadores local y blob en
`infrastructure/excel/`; el step no importa el SDK de Azure. Auditoría R15/R16:
nada en la imagen depende de rutas absolutas; SQL y YAML viajan en la imagen.

Evidencias: 221 tests (55 nuevos) en ~2 s; cobertura de líneas cambiadas
98,2 % (164/167); mutación 27 mutantes → 2 supervivientes (92,6 %), ambos
equivalentes por construcción. El reviewer verificó los totales de forma
INDEPENDIENTE (alcance 527 líneas y 27 mutantes recalculados, coincidencia
exacta) y comprobó a mano que el rechazo de SAS no filtra el token — estreno
del protocolo 1.2.1 del arnés.

Queda vivo en current.md: 3 verificaciones MANUAL bloqueadas hasta F-003,
dependencia AZURE_CLIENT_ID hacia F-003, hallazgo del barrido de secretos
para F-016, y dos afinados de protocolo propuestos por el reviewer.

Dependencia nueva en la imagen: `azure-storage-blob>=12.20.0`.
Commits: `de8db29` (apertura), `F-004 T1..T11`, cierre del líder.

---

# F-020 · Arnés multi-servicio para monorepos (cerrada 2026-08-10)

**APPROVED** (`progress/review_F-020.md`), rigor `estandar`, 11/11 tareas.
El arnés funciona ahora en monorepos de varios servicios: declaración
opcional en `harness/servicios.json` (sin fichero, comportamiento
mono-proyecto idéntico — retrocompatibilidad verificada por el reviewer con
la suite completa previa), `init.sh` valida cada servicio con su venv y su
suite, la cobertura fusiona el coverage de cada servicio y la mutación juzga
cada mutante con la suite de su servicio (DA-5: un servicio sin tests deja a
sus mutantes sobrevivir, visible). Venv declarado inexistente = KO (DA-6).

Probado de verdad contra un monorepo temporal de fixture (T8, salida real en
el informe). Portado a **`arnes-base` 1.3.0** (commit local allí) con la
sección «monorepo multi-servicio» en su guía; anotado en
`azure-apps/arnes_base.md`. Es el prerrequisito de la migración de
albaranes/partes/portal a monorepos por app.

Evidencias: 342 tests (80 nuevos), cobertura de lo cambiado 99,4 %
(167/168), mutación **46/46 muertos, 0 supervivientes** (4 en primera
pasada, cerrados con tests). Totales verificados de forma independiente por
el reviewer. Incidencias de higiene declaradas: un `git add -A` en T8
arrastró la spec de F-019 (inofensivo, historia no reescrita) y un artefacto
de test se retiró en commit propio. Tres reinicios del proceso anfitrión
durante la feature; el trabajo se retomó de transcripción sin pérdidas.

---

# F-016 · Refuerzo de tests para los huecos de riesgo alto de F-005 (cerrada 2026-08-10)

**APPROVED** (`progress/review_F-016.md`), rigor `estandar`, `sdd=false`.
Tests nuevos `test_f016_*` que fijan los 6 huecos de riesgo ALTO de la línea
base de mutación de F-005: default de `auto_create_db` (settings y cliente),
autocommit de la conexión administrativa, igualdad/clasificación FALLO de
`fingerprint.py` y detección de paso fallido en `main.py`. Además, afinado el
barrido de secretos de `test_f005_r21` (adiós al falso positivo de rutas
largas), conservando un test-del-test que demuestra que sigue cazando.

La prueba que cierra el círculo de F-015: campaña de mutación relanzada
sobre el alcance de F-005 → **de 55 supervivientes a 47, con CERO de riesgo
ALTO** (los 6 muertos, más 2 MEDIO de propina). El reviewer cotejó los 6 uno
a uno por cálculo puro. La línea base histórica quedó intacta; los 47
restantes (MEDIO/BAJO), contabilizados como deuda consciente. Ni una línea
de código de producción tocada.

---

# F-019 · Build de stg.plan_mensual por tramos (done 2026-08-17)

**El problema**: el build monolítico de `stg.plan_mensual` (29,4 M filas)
llenó el disco del servidor compartido `psql-albaranes-rs9k2` el
2026-08-09 (93,4 %, solo-lectura ~10 min) y bloqueaba el job nocturno de
F-003. **La solución**: planner puro de tramos por obra
(`domain/tramos.py`, ≤1 M filas de peso por tramo, determinista), filtro
`/*F019_FILTRO_OBRAS*/` en las dos ramas del SQL sin tocar una línea de
negocio, transacción por tramo, y puerta de disco fail-safe antes de cada
tramo (mide TODAS las bases; si falla la medición o supera el 80 %,
aborta dejando la tabla VACÍA y FAILED en `_meta`).

**Verificado de verdad**: 60/60 tramos contra Azure sin un aborto, pico
46,55 % (frente al 93,4 % del incidente), stage 1 h 54 en el B1ms —
veredicto del paso 9 de F-005: el SKU aguanta. La equivalencia funcional
cayó dos veces del lado incómodo y las dos se investigó hasta la causa
raíz antes de enmendar: R13 (checksum distinto → versiones master
duplicadas preexistentes, empates en ventanas; equivalencia semántica
probada con EXCEPT ALL; caso documentado en docs/referencia/05 y
desempate diferido a F-022) y R15 (tres iteraciones de huella que
destaparon 3 defectos reales — esquema legado del raw local, nombre_mes
dependiente de lc_time vía TMMonth, claves sustitutas no deterministas en
la huella — corregidos con rigor completo; los 5 fallos residuales,
probados fila a fila como UNA edición real del Previsto en Sigrid).
Enmiendas decididas por el humano por escrito (opciones C y A).

Evidencias: 398 tests; núcleo 458 líneas / 41 mutantes / 0
supervivientes + fixes 4 líneas / 1 mutante / 0 supervivientes, ambos
verificados de forma independiente por el reviewer; dos pasadas de
review (APPROVED Fase B 2026-08-10; APROBADO final 2026-08-17 tras 3
arreglos documentales). Desbloquea la tanda 2 de F-003 (T23-T26).


## F-024 · Coherencia del datamart ante cargas truncadas — `done` (2026-08-19)

Nació de una muerte real: la primera carga desde el job (2026-08-18) murió por
`DeadlineExceeded` a las 2 h justas, en el tramo 39/60. No hubo daño, pero
destapó tres huecos: una muerte externa dejaba filas `RUNNING` huérfanas para
siempre y `timings` mentía; nada impedía construir `stg`/`mart` sobre un `raw`
mezclado de dos ejecuciones; y el consumidor no tenía forma de saber si lo que
veía era de esta noche o de hace tres días.

**Lo que entrega**: `batch_id` por ejecución; huérfanas `RUNNING` → `ABORTED`
con motivo al arrancar cualquier comando que escriba; puerta de coherencia
antes de `build_stg` y antes de `build_mart`, con `--sin-puerta` registrado
como `SKIPPED`; vistas `_meta.v_raw_state` y `_meta.v_frescura`; comandos
`check-coherencia` y `check-frescura`; y una alerta de frescura en Azure.

**Lo que la valida, y no lo podía dar ningún test**: se mató el job a propósito
a mitad de la ingesta. La tabla `obrparpre` quedó con **4.865.000 filas de
13.809.350** —DA-8 medida, no deducida: la ingesta commitea por página—, la
huérfana se cerró sola con el `batch_id` de quien la cerró, la puerta se negó
en 5,2 s **sin tocar `stg`** y `check-frescura` siguió en FRESCO porque `mart`
no se tocó. La carga murió sin dañar el dato publicado, que era la tesis
entera.

**Dos defectos encontrados durante la propia verificación**, los dos ajenos al
código de la feature y los dos arreglados o fichados:

- La alerta **no se podía crear**: Azure no admite ventana de 30 h. DA-4 se
  mantiene (el criterio sigue siendo 30 h) pero se expresa con ventana de 48 h
  —la menor granularidad admitida que la contiene— y el criterio dentro de la
  KQL. Lo que lo dejó pasar fue un comentario que decía «confirmado con
  `--help`»: `--help` valida la forma, no el valor.
- La **campaña de mutación mentía**: 108/108/0 en paralelo frente a 108/106/2
  en serie. Ficha F-029, encargo en `arnes-base`.

**Evidencias**: 617 tests, cobertura 100 % de 372 líneas cambiadas, mutación
108/106/2 con los dos supervivientes (`bold` de cabeceras) aceptados como
equivalentes, y las cuatro verificaciones manuales con sus salidas reales en
`progress/manual_F-024_fase_c.md`. Tres reviews: Fase B, arreglo de la ventana
y cierre.

**Queda abierto**: D9, el `Deactivated` de la alerta, con fecha y criterio.


## F-003 · Infra: despliegue como Container Apps Job diario — `done` (2026-08-19)

Empezó como «completar `infra/`» y acabó siendo el despliegue entero: Container
Apps Job programado a las 02:00 UTC, imagen en el ACR compartido, identidad
gestionada, secretos en su propio Key Vault, Log Analytics y alerta de fallo.
Estuvo `blocked` desde el 2026-08-17 esperando su cierre operativo, que era
F-023.

**Lo que costó de verdad no fue crear el job, fue hacerlo cargar.** Tres muertes
seguidas, cada una con su arreglo: la noche del 18 por un `timeout_seconds` de
300 contra el techo de 230 s de `sigrid-api` (fix `193fc3c`, y de ahí sale el
`SIGRID_API_TIMEOUT_MAX_S` que valida al arrancar); a las 10:08 del 18 por
`DeadlineExceeded` a las dos horas justas en el tramo 39/60 (fix `1a09f63`,
`replicaTimeoutSeconds` de 7200 a 18000); y el episodio del 9 de agosto en que
una carga llenó el disco y dejó el servidor compartido en solo lectura diez
minutos, que fue lo que motivó F-019.

**Al cerrar aparecieron dos cosas que llevaban días escritas y no funcionaban**,
las dos en comandos copiables que alguien iba a ejecutar: el comando de regla de
firewall pasaba el servidor en `-n` y la regla en `--rule-name`, que **no existe**
en esta CLI —estaba mal en el README, en R23, en el runbook de Postgres y en la
spec de F-005—, y la ficha F-026, a la que apuntaba el defecto del RBAC sin
propagar, **no existía en `features.json`**. Un puntero a una ficha inexistente
dentro de la evidencia de cierre de una feature `critico`.

El reviewer produjo además, en un worktree aislado, la **fase RED que faltaba**
del commit `193fc3c`, que nunca tuvo informe: tres tests en rojo contra el código
anterior al fix, incluido un `DID NOT RAISE ValidationError` que demuestra que el
test discrimina de verdad el techo.

## F-023 · Cierre operativo de F-003: las verificaciones de F-004 — `done` (2026-08-19)

Nació con tres bloques y cerró con uno. Los otros dos —las copias de contraseñas
en el vault de *albaranes* y el rastro en el puesto— salieron a **F-032** por
decisión del humano: era limpieza operativa que estaba reteniendo el cierre de
F-003 y, con él, el arranque de la carga incremental y del MCP.

**Lo que quedó y se cumplió**: las tres verificaciones de F-004 sobre los Excels
auxiliares. Y la sorpresa fue que casi todo estaba hecho sin que nadie lo hubiera
anotado: los tres Excels llevaban tiempo en el contenedor `aux`, el job tenía las
URIs de blob y el rol ya estaba concedido. La verificación 2 **ya había ocurrido**
en la carga del día, esperando en los logs a que alguien mirara.

Tres cosas que merece la pena recordar de esta feature:

- **Un `SUCCESS` puede no probar nada.** El primer intento de la verificación 1
  salió en verde leyendo `origen=local`, desde OneDrive: el `.env` del puesto
  conserva rutas locales aunque el job no. Lo que había que mirar era el campo
  `origen`, no el estado.
- **La prueba negativa se hizo sin tocar RBAC**, apuntando a una cuenta sobre la
  que no hay rol en vez de quitando el rol de la propia. El reviewer lo dio por
  mejor que el requisito original: no exige permisos que el puesto no tiene y no
  deja ninguna asignación que devolver, que era un riesgo real de quedarse sin
  acceso a los Excels.
- **El rigor declarado estaba equivocado.** El fichero decía `estandar` cuando el
  humano la había subido a `critico`, y nadie lo había recogido. Se juzgó como
  `critico` y se corrigió el fichero. Un nivel escrito por debajo del real baja
  la vara en silencio para quien lo lea dentro de tres meses.


## F-011 · Carga incremental del datamart — `done` (2026-08-20)

**Cierra sin implementar lo que su título promete, y está bien así.** La spec
definía dos destinos posibles y escribió la rama del NO **antes** de medir:
DA-7 condicionó la ingesta incremental a que el ahorro fuera ≥ 20 min o la
ingesta pesara ≥ 40 % del total, y DA-4 dejó dicho qué hacer si el watermark no
servía.

**Lo medido**: ahorro máximo **2,25 min** y peso de la ingesta **19,9 %**.
Ninguna condición se cumple, y no por poco. El motivo de fondo es que **la marca
de modificación no existe en las 24 tablas que se llevan el 93 % de la
ingesta**: solo 7 de 31 la tienen. Aunque esas 7 costaran cero, la carga bajaría
de 165,2 a 163,0 minutos.

**La sospecha que abrió la feature era falsa.** Se creía que el cuello de
botella era la ingesta; está en `build_stg`, 110,7 min, el 67,0 % de la carga.
Ese es el sitio, y tiene feature propia: F-025.

**Lo que se entrega**: la medición, que es un resultado y no un consuelo — de
dónde se va el tiempo, qué tablas lo consumen, qué marcas existen realmente en
el origen y cuánto se podría ahorrar como techo. Más las herramientas y tests
que la sostienen: 798 tests en la suite, cobertura 100 % de 469 líneas
cambiadas, mutación 189/189/0 reejecutada de forma independiente por el
reviewer con `--workers 1`.

**Lo que hay que recordar**: el atajo de «solo altas» sí llegaría al umbral y
**serviría un plan viejo en silencio**, porque `obrparpre.planif` se edita sin
crear filas. Está clavado en `progress/decisiones_abiertas.md` como **D12**,
fuera de esta feature, porque una feature cerrada deja de leerse.

---

## F-006 · MCP sobre el datamart: la capa semántica en `_meta` · 2026-08-27

Rama `feature/F-006-mcp-azure`. Rigor `critico`. **APROBADA en la 21ª pasada**
del reviewer, tras arrastrar un RECHAZADO desde la 16ª. Detalle en
`progress/review_F-006.md` (+ anexo) e `progress/impl_F-006.md` (+ anexo).

**Qué entrega.** El diccionario semántico del datamart publicado en `_meta`
—qué significa cada objeto y cada columna y qué reglas hay que respetar para
leerlo— para que cualquier agente conectado por MCP construya sus propios casos
de uso. **Versión 9 publicada y verificada** contra la base: 103 objetos, 798
columnas, 16 reglas, cobertura 100 %, hash `72125091cc25`. Lo consume `mcp-bbdd`
por SQL, con el rol de solo lectura `mcp_sigrid_dm_ro`.

**Por qué costó 21 pasadas: no había evidencia, y nadie lo sabía.** Las cuatro
campañas de mutación anteriores (112/112, 132/132, 166/166, 254/254) declaraban
cero supervivientes porque la suite arrancaba ROJA dentro del worktree y
`mutacion.py` contaba cualquier `returncode != 0` como muerto. La causa —el
`.env` no existe en un `git worktree`— se arregló en el **arnés 1.7.7**, y la
campaña midió por primera vez de verdad: **256 mutantes, 204 muertos, 52
supervivientes, 0 timeouts**, 2 h 19 min con 6 workers. Los 52 quedaron
resueltos: **49 muertos** con tests nuevos y **3 equivalentes** aprobados por el
humano con su demostración escrita. La suite pasó de 2.290 a **2.505 tests**.

**Lo que se lleva al backlog:**

- **F-041** — la campaña paralela produce **falsos muertos** (cuarto defecto,
  fichado con su reproducción en `progress/control_mutacion_F-006.md`). Regla
  operativa mientras no se arregle: *lo que una campaña paralela declare muerto
  se reverifica en serie antes de cerrar un `critico`*. El reviewer lo aceptó
  para esta feature y dejó dicho que **no es precedente general**.
- **F-034** — recibe T29-T31 **POR CONSTRUIR**. La spec decía que se entregaban
  «construidos y apagados» y era falso; enmendado. Trampa: el rol
  `mcp_sigrid_dm_ro` **lo comparten hoy el MCP y Power BI**.
- **F-048** — nueva: el guardián de secretos decide por el primer carácter del
  valor, así que `password=%x` o `password=#x` están exentos desde siempre.

**Lo que NO entrega, y conviene no confundirlo con el cierre.** El humano pidió
«un MCP que pueda usar cualquier usuario desde cualquier puesto». Hoy corre en
el puesto de pgris apuntando a Azure. F-006 construyó la capa semántica, que era
el prerrequisito; el despliegue vive en el backlog de `mcp-bbdd` (F-003
transporte, F-004 OAuth con Entra ID, F-006 contenedor).

---

## F-042 · La clave de `mart.fact_seguimiento_mensual`: de 8.778 duplicados a cero · `done` (2026-08-30)

**El defecto.** La tabla central del seguimiento no cumplía la clave que
declaraba: 22 obras tienen dos fases que Sigrid archiva con el mismo año y el
mismo mes, y al proyectarlas al mismo `anio_mes` salían dos filas
indistinguibles. **8.778 combinaciones duplicadas, 17.556 filas.** El daño en
dinero no estaba en el fact sino en el agregado: `SUM(importe_origen)` sobre las
filas gemelas devolvía exactamente el doble, y así se publicaban **30,4 M€ de
más en 35 celdas de 7 obras** a Power BI y al MCP.

**La decisión de Negocio, del humano:** «el mes no se parte en 2, se coge el
cierre más moderno de ese mes», y en el acumulado se ignora el primero. Con el
matiz de PUY DU FOU: se descarta un cierre con acumulado **cero** cuando hay
otro del mismo mes con acumulado positivo. Sin ese matiz, la 0606 habría pasado
de publicar 18,24 M€ correctos a publicar cero.

**El mecanismo: descartar Y RENUMERAR**, en `sql/stg/08_plan_mensual.sql`. No
basta con borrar la fila. `importe_mes` de los reales no viene de Sigrid, lo
calcula el ETL como diferencia con el `LAG` **consecutivo**; sin renumerar, el
movimiento de feb-2018 de la 0499 habría pasado de 975.249,98 a 5.688.073,92.
Se arreglaría el acumulado y se reventaría el movimiento.

**Cómo se verificó, y esto es lo que el humano fijó como prueba que decide:** no
que los tests pasen, sino que **el dato de las obras no afectadas no se mueva**.
Antes/después sobre el mismo `raw`, los cuatro ámbitos. `comparar-huellas` salió
en código 0 sin escribir una fila: 19 cambios de importe, **−30.424.662,34 €**,
todos a la baja y todos en las 9 obras esperadas.

**El cierre, contra la base ya reconstruida** (job
`caj-datamart-seg-dev-d8y5q10`, imagen `r20260830-0924`, `run-all --full`,
3 h 31 min): `check-unicidad` **0** en `fact_seguimiento_mensual` (eran 8.778),
`check-cierres` **0 discrepancias** en 8.540 cierres y **0** series sin cuadrar
de 254.189, `check-diccionario` biyección **103/103**, `init.sh` código 0 con
2.802 tests y 100 % de 656 líneas cambiadas. El quinto criterio lo verificó el
reviewer en una 3ª pasada con un **oráculo independiente del build**: 17.289
celdas cruzadas con desvío máximo **0,00 €**, cambian **35 celdas de 7 obras** y
ni una más.

**Sin campaña de mutación**, por decisión del humano del 2026-08-29, declarada
N/A en C4 bis. Para un cambio que reescribe datos, la garantía pertinente no es
«mis tests detectan cambios en el código» sino «no cambian datos que no
deberían cambiar». Fase RED y cobertura sí se exigieron y están.

### Lo que esta feature enseñó

1. **Un test puede pasar en verde afirmando lo contrario de la realidad.** El
   fixture de la 0246 tenía los dos importes intercambiados y el test no lo
   notaba, porque la regla decide por número de fase. Lo destapó perseguir una
   brecha de **1.219 €** que se podía haber dado por redondeo.
2. **Un guardián puede mentir justo donde hay que mirar.** `check-cierres`
   clasificaba como hueco de origen los huecos que crea esta misma feature, y
   habría devuelto «0 series rotas» sin mirar ninguna de las 9 obras. El
   arreglo observa el descarte como **hecho**, no repitiendo la regla: si la
   repitiera, un fallo del build y uno de la comprobación se cancelarían.
3. **Tres afirmaciones del líder resultaron falsas y las cazó el reviewer**: la
   causa del único `importe_mes` que se mueve, los «0 cambios en los ámbitos
   master» —tautológicos, porque la herramienta copia esas filas— y que el
   agregado de `stg` fuera idéntico al de `mart` también en los master.
4. **Un veredicto por timeout no es un veredicto.** `check-unicidad` con sus 30 s
   por defecto dejaba en NO COMPROBADO justo el objeto que decidía la feature.
   Hizo falta `--timeout 300`.

### Lo que deja abierto

- **F-051** (nueva): `nombre_mes` de las filas reales trae la descripción del
  cierre en vez del mes, y eso rompe la clave de `cierre.v_pbi_planif_vs_real`.
- El diccionario publicado dice **30.425.881,56 €** retirados y lo retirado son
  **30.424.662,34**: describe la regla exploratoria, no la implantada.
- **1.152 filas de `stg.presupuesto` de la obra 0599** (2,6 M€ en abr-2022) no
  llegan al fact porque su `partida_id` no tiene ficha en `stg.partidas`.
- `check-unicidad` no consigue comprobar `mart.v_master_vigente_anual` ni con
  300 s: su clave sigue sin verificar.

---

## F-025 · Ventana de negocio en el build — `done` (2026-09-08)

Rama `feature/F-025-ventana-negocio-build`, commit de cierre `96bb7b9`. Rigor
`critico`. Veredicto APROBADO en `progress/review_F-025.md`.

El build dejaba de reconstruir cada noche las 920 fichas del censo y pasa a
acotar `plan_mensual` y `presupuesto` a las obras vivas. **Ahorro medido tres
veces, con dos imágenes distintas y en dos días: 71,2 %, 72,2 % y 72,2 % en
`build_stg`** (9.527 s → 2.652 s), y la noche entera baja de **4 h 52 a
3 h 00-3 h 18**. Las cifras, con las tres ejecuciones comparadas, en
`specs/F-025-ventana-negocio-build/mediciones.md`.

**El error que costó la mañana y que quedó en memoria**: se cronometró
`build_mart` —un paso que esta feature no toca— y se declaró la feature fallida
con un 9 %. Había dos ficheros `02_build_fact.sql` en capas distintas. El paso
que mide la feature se verifica antes de creerse un número.

Deja abierto: **T33** (bloat sostenido tras siete noches acotadas) pasa a
**F-065** con dueño y umbral; y el censo destapa **552 obras de ruido**, de las
que 512 siguen vacías después de reconstruirlas, lo que abre **F-071**.

---

## F-068 · Los datos personales de `raw.emp`, fuera del alcance del MCP — `done` (2026-09-08)

Rama `feature/F-068-datos-personales-mcp`, commit de cierre `f94fae6`. Rigor
`critico`. Veredicto APROBADO en `progress/review_F-068.md`.

El rol de solo lectura del MCP deja de poder leer `raw.emp` y `raw.res`, y la
nocturna lo mantiene. **La clave del arreglo**: separar lo *declarado* de lo
*existente*. `ALTER DEFAULT PRIVILEGES` reponía el `GRANT` en cuanto la tabla se
recreaba, así que un `DROP` nocturno devolvía el acceso sin que nadie lo notara;
ahora manda la lista declarada (`PG_EXCLUDED_TABLES`) sobre el catálogo, y el
defecto es el seguro.

**La revocación es TEMPORAL y su reversión está decidida por el humano**: vuelve
en cuanto el MCP tenga control por usuario. Escrito en `config/settings.py`,
`infra/sql/02_roles.sql`, `docs/ARCHITECTURE.md`, el runbook y las fichas del
diccionario, para que dentro de seis meses nadie lo lea como una prohibición
permanente.

Deja abierto: `infra/sql/02_roles.sql` **no lo ejecuta ningún test** —solo se
comprueba su texto— y está corregido en dos sitios que solo prueba `psql`.
Antes de volver a provisionar un rol desde cero, ejecutarlo contra una base de
prueba.

---

## F-066 · Ingesta de las tablas `raw` pendientes — `done` (2026-09-09)

Rama `feature/F-066-ingesta-raw-pendientes`. Rigor `critico`. Veredicto
**APPROVED** en la cuarta pasada del review, `progress/review_F-066.md`.

**La ingesta pasa de 31 a 56 tablas** y las 56 corren cada noche en producción.
La nocturna automática `29815200` (00:00 → 03:13 UTC del 09-sep) terminó
`Succeeded` con los diez pasos, 57 tramos sin un solo no-SUCCESS, 25.497.946
filas y 130/130 objetos declarados. Las decisiones DA-1 a DA-11 viven en
`design.md` §6; las tres que cerró el humano el 06-sep: `emp` y `res` enteras
(con solo 11 exclusiones técnicas), el histórico de estados a **F-067** como
foto diaria porque Sigrid no lo guarda, y `apu` entera con `--full` más `apa`.

**Tres hallazgos que valen más que la feature:**

1. **`check-raw-recuentos` cazó un fallo real el día que nació**: el YAML tenía
   17 entradas duplicadas que la nocturna habría cargado dos veces cada noche.
   Ningún test lo veía porque todos leían la ingesta como un `dict`, que colapsa
   duplicados.
2. **`CREATE TABLE IF NOT EXISTS` no reconcilia columnas.** Una columna nueva en
   el origen (`pagtex` en `raw.dcf`) tumbó dos nocturnas con `UndefinedColumn`.
   Se arregló con `_reconciliar_columnas_raw`, en la misma transacción.
3. **La igualdad exacta contra Sigrid era inalcanzable por diseño** —el ERP está
   vivo y el datamart es una foto—. Se sustituyó por **tolerancia CON
   DIRECCIÓN**: filas de más en Sigrid son deriva y se toleran hasta 0,05 % por
   tabla; **filas de MENOS son alarma sea de una sola**; `ausentes` y `sin_medir`
   siguen siendo fallo. El mismo estado de la base que el 08-sep daba «31
   iguales · 25 distintas» y código 1 ahora sale CONFORME con la peor desviación
   en 0,0080 %: seis veces de margen, y sin tapar ninguna señal grave.

**La grieta, dicha en voz alta por el reviewer**: 0,05 % de `obrparpre` son unas
6.940 filas. **Revisar el umbral si baja `page_size` o aparece una tabla mayor.**

**Y una lección de método que ya había costado diez días en agosto**:
`check-diccionario` salió en rojo con el código bien. La imagen en producción
era del mediodía anterior y dos fichas se habían corregido después. **El
repositorio en verde no es producción.** Se resolvió desplegando
`r20260909-0520` y publicando el diccionario a mano, las dos cosas con
autorización expresa del humano.

Deja abierto: **F-069**, dos cegueras del mutador —no muta constantes `float` ni
la división—, y una de ellas es `TOLERANCIA_DERIVA_PCT = 0.05`, el número del
que depende entero el criterio. Están cubiertos por tests (el reviewer los mutó
a mano y mueren), pero eso lo demuestran los tests y no la campaña.

---

## F-072 · El censo semántico de las 31 tablas que nadie consume — `done` (2026-09-09)

Rama `feature/F-072-censo-semantico-raw`. Rigor `documental`. Veredicto
**APROBADO** en la pasada 2, `progress/review_F-072.md`.

Nace el mismo día, al retirar F-071: **«analizar el dato que hay ahora mismo y
los hallazgos, y con eso crear nuevas tablas de datos procesados y enriquecer
las actuales; usa la conexión sigrid-api para entender lo que significan»**. El
hecho que la abre: de las 56 tablas que se ingieren cada noche, **solo 25 las
consume algún build**. Las otras 31 ocupan disco y la IA no las ve.

**Cuatro exploradores en paralelo**, un bloque cada uno, cruzando tres fuentes
por tabla: el diccionario de Sigrid en `azure-apps`, **sigrid-api contra el
Sigrid vivo** y mediciones de solo lectura sobre `raw`. Entregable:
`progress/explore_F-072_catalogo.md` más los cuatro informes de bloque.

**El veredicto**: se construye con 19 tablas, se descartan 6, el resto es
catálogo. **Nueve tablas del origen no se ingieren** y bloquean media
propuesta, lo que abre **F-074**.

**Seis fichas del backlog daban por cierto algo que el censo desmiente**, y se
corrigieron en el mismo trabajo:

1. **F-057**: `res` **no es el maestro de personal**. 1.353 filas son personas,
   1.157 son consumos imputables y 106 son medios. Sumar `hmores` sin cortar por
   `cla` da una cifra falsa, que es lo que la feature habría hecho.
2. **F-045**: el nudo **ya está resuelto**. `cen.obride` está a cero en las 804
   filas, pero centro y obra son dos filas de `con` con la misma empresa y
   código: **683 pares, 0 ambigüedades, 261 de 261** en retenciones. La
   aritmética `+1` que se suponía solo acierta el 63,8 %.
3. **F-061**: deja de estar bloqueada por lo anterior, y el multiplicador que le
   falta se llama `reshor`.
4. **F-038**: el proveedor **no** sale de `comprv.prvide` (18,11 % informado)
   sino de `dco.entide` (99,86 %). Y `comlin` necesita saneado: 14.513 precios a
   0, 4.100 negativos y **una línea de 363 M€ que por sí sola duplica 2020**.
5. **F-036**: su punto 3 **no es implementable**. `auxobrtca` tiene 3 filas y
   `obrparpar.tcaide` está a cero en las 392.207 partidas.
6. **F-055**: `prvcer` es **dato muerto desde 2019**; 2.708 de 2.741
   certificados caducaron antes de 2020.

**Dos hallazgos que no buscaba nadie.** `com`, `comlin` y `comprv` declaran una
`incremental_column` que **no existe en Sigrid**: el ETL degrada en silencio y
esas 287.673 filas se recargan enteras cada noche. Y el APU **no existe como
dato**: `catest`, `catpro` y `obrparres` están vacías y la descomposición vive
dentro de un blob, así que no se puede prometer «de qué está hecho el precio de
una partida».

**El review cazó lo que faltaba**: los hallazgos heredados de F-071 no estaban
medidos. Medidos ahora, **de 921 fichas de obra solo 294 traen municipio
(31,9 %) y 305 traen dirección (33,1 %)**: a «dónde está la obra X», para dos de
cada tres la respuesta correcta es «no consta». Acota lo que F-073 puede
prometer.

Deja abierto: **F-073** (construir), **F-074** (la ingesta de las nueve) y
**F-075**, el defecto del arnés que el reviewer destapó: `harness.alcance`
diffea contra una base vieja, así que **las dos puertas automáticas miden
código de otras features**, y el fallo puede ir en la dirección mala.

---

## F-074 · La ingesta que destapó el censo: nueve tablas, una carga incremental falsa y un campo excluido — `done` (2026-09-09)

Rama `feature/F-074-ingesta-tablas-del-censo`. Rigor `estandar`. Veredicto
**APPROVED** en la pasada 2, `progress/review_F-074.md`.

Da de alta nueve tablas de Sigrid que el censo de F-072 destapó y sin las
cuales media propuesta no se podía escribir: `auxhor`, `auxrestip`, `cet`,
`auxdpt`, `pro`, `reshor`, `emphis`, `dcaprodes` y `ctrprodes`. Las dos de
nómina, `reshor` y `emphis`, quedan **fuera del alcance del rol del MCP** por
el mecanismo de F-068, con el `REVOKE` posterior al `GRANT` verificado por el
reviewer.

**El hallazgo del implementer, que corrige al líder.** La feature se ordenó
sobre una premisa falsa: que seis de las nueve cargarían solo altas por no
tener `tiemod`, y que una fila modificada no volvería a bajar. **No es así.**
El `CMD` del `Dockerfile` arranca `run-all --full`, o sea `TRUNCATE` y recarga
entera de **todas** las tablas cada noche; `incremental_column` **no decide el
modo de carga**, solo si se rellena `_source_tiemod`. No había agujero que
tapar, y no se inventó ningún mecanismo para taparlo. Corregido por escrito en
el YAML, en `ARCHITECTURE.md`, en `current.md` y en el §4 del catálogo de
F-072, que lo insinuaba.

**Dos arreglos y una limpieza** en el mismo paquete: `com`, `comlin` y `comprv`
dejan de declarar una `incremental_column` que no existe en Sigrid; `prvcer`
deja de excluir `tex`, el único campo que dice de qué es cada certificado; y
`obrprv`, con 0 filas en origen, queda decidida con su motivo escrito.

**La campaña de mutación, y la lección de método.** El implementer declaró un
superviviente que no era: dijo `--full` y era `--reconstruir-todo`. **El
reviewer reprodujo la muestra con la semilla declarada y el mutante de `--full`
ni siquiera estaba en ella.** Devuelto, el implementer lo midió en vez de
suponerlo: sin `is_flag`, click infiere `BOOL` y `run-all --reconstruir-todo`
sale con exit 2, mientras la nocturna no se entera. Lo dejan vivo sus propios
tests, que comprueban el `--help` por substring y el cableado por `getsource`
pero **nunca invocan la opción por el parser**. Es código de F-025, ya cerrada,
así que **no se tapó aquí**: salió a ficha propia, **F-077**.

`bash harness/init.sh` en verde con la ejecución del propio reviewer: exit 0,
**4.162 passed**, 168 skipped, 523 s.

Deja abierto: **F-077** (el flag sin test por el parser) y el aviso, ya fichado
como **F-075**, de que la puerta de cobertura sigue midiendo 842 líneas de un
alcance que no es el de esta feature.

---

## F-079 · Lo publicado es para consultarse: `stg` deja de estar desaconsejado — `done` (2026-09-09)

Rama `feature/F-079-todo-lo-publicado-es-consultable`. Rigor `estandar`.
Veredicto **APROBADO**, `progress/review_F-079.md`.

Pedida por el humano: «parece que en el diccionario se indica que no se
recomienda para consulta `stg`, **eso bórralo, todo lo expuesto es para
consulta**». Los **7 objetos de `stg`** que no son funciones pasan a superficie
de consulta y pierden su `motivo_no_consumo`. El diccionario sube a la
**versión 18**.

**El inventario, que era la mitad del trabajo.** Los 27 objetos marcados fuera
de `raw` no eran lo mismo: **7 de `stg`** con preferencias de enrutado (se
quitan), **10 funciones SQL** que no se consultan sino que se llaman desde el
build (se quedan), y **10 objetos rotos o vacíos** donde el aviso es un hecho y
no una preferencia (se quedan, con el motivo reescrito para que se note la
diferencia). `mart.v_pbi_cp_tipologia` no se tocó: la arregla **F-078**, de otra
sesión.

**El riesgo, y cómo se cerró.** Dentro de los motivos borrados había
**advertencias de corrección** mezcladas con las preferencias. La grave es la de
`stg.plan_mensual`: ahí conviven todas las versiones master y una consulta sin
filtrar versión **multiplica los importes**. El reviewer verificó una por una
que **las cuatro advertencias siguen llegando al agente**, y las dos graves por
tres vías distintas.

`bash harness/init.sh` en verde: **4.215 passed**, cobertura 93,6 %.

**Dos avisos del reviewer que valen para lo siguiente**: lo que el MCP sirve
puede ir por detrás del árbol, así que el número de versión del informe no se da
por bueno sin `check-diccionario`; y **la nocturna republica el diccionario
desde la imagen desplegada**, de modo que una imagen vieja pisaría la 18 con la
suya. Por eso este cierre va seguido de despliegue.

## F-073 · Tablas nuevas y enriquecimiento (cerrada el 2026-09-11, APROBADO)

Rama `feature/F-073-tablas-nuevas-y-enriquecimiento`, 21 tareas, commits
`59a6b36..d203a5a`. Informe: `progress/impl_F-073.md`; review:
`progress/review_F-073.md`; campaña: `progress/mutacion_F-073.md`.

**Qué construyó**, con la regla de frontera que fijó su diseño —*F-073 publica
DIMENSIONES y el MAESTRO DE OBRA; la feature de dominio publica su HECHO y hace
el CABLEADO*—:

* `maestro.centros_coste`, el puente centro de coste -> obra: 804 filas, 683 con
  obra, 1:1 por construcción. Resuelto por empresa y código en `raw.con`, **sin
  usar `cen.obride`** (a 0 en las 804) ni aritmética sobre el `ide`.
* `maestro.obras` enriquecida: dirección, `municipio`/`provincia` con sus dos
  identificadores, las marcas `tiene_presupuesto` y `tiene_seguimiento`, y
  `estado` con su nombre. **921 filas y ninguna columna perdida**: las 10 de
  siempre van primero y en su orden, las 11 nuevas detrás.
* `maestro.estados_documento`, las 193 filas de `conest`.
* `compras.formas_pago`, las 69 de `auxpag` con su medio resuelto.

**Las tres decisiones que aprobó el humano**: la frontera con F-067; que las
marcas lean de `stg` y no de `mart`, con `build_maestros` pasando a depender de
`build_stg`; y publicar la dirección con la cobertura que hay (un tercio),
declarando el porcentaje en la ficha en vez de exigir un mínimo.

**Evidencias del cierre**: `init.sh` exit 0, **4.367 passed / 171 skipped / 0
failed**, cobertura de líneas cambiadas **93,6 % (791/845)**, 288 mutantes
generados y los nueve supervivientes analizados uno a uno. Diccionario del árbol
en **versión 19**.

**Lo intocable siguió intocado**, verificado por `sha256` y no por el informe:
`stg/06_presupuesto.sql`, `stg/08_plan_mensual.sql`, el `rn = 1` de
`stg/03_obras.sql`, `compras/01_documentos.sql` y `sql/retenciones/**`.

**Corrección que salió de aquí**: R23 y el diseño afirmaban que el cableado de
forma de pago y estado a `compras.contratos` **y** `compras.facturas` era el
criterio 1 de F-067. Ese criterio nombra solo los contratos, y ningún criterio
prometía la forma de pago de la **factura**. La reclama **F-080**.

**Tres hallazgos del review que NO bloquearon y esperan decisión del humano**:
dos supervivientes de mutación ajenos a F-073 (`ventana_sql.py:215` y
`build_stg_step.py:732`); que `config/tables_sigrid.yaml` declara el nombre del
medio de pago en `auxefp.est` **y es falso** (está en `res`); y una automejora
de `CHECKPOINTS.md` para las features cuyo entregable es SQL y no generan
mutantes en sus propias líneas.

## F-081 · Las dos deudas del review de F-073 (cerrada el 2026-09-11, APROBADO)

Rama `feature/F-081-deudas-review-F-073`, 8 tareas, commits `87f4d84..d5e484c`.
Informe: `progress/impl_F-081.md`; review: `progress/review_F-081.md`.
Sin spec (`sdd=false`): el contrato fueron sus siete `acceptance`.

**Deuda 1 · la mentira de la configuracion de la ingesta.**
`config/tables_sigrid.yaml` declaraba que el nombre del medio de pago de
`auxefp` esta en `est`. Es falso: `est` viene vacia o nula en las 10 filas y el
nombre esta en `res`. F-073 lo esquivo usando `res` y lo documento, pero no
corrigio el yaml. **F-081 encontro ademas la misma mentira en la entrada de
`cen`**, que nadie habia mirado. Deja un test que falla si alguien vuelve a
declararlo en `est`, para que la correccion no se deshaga en silencio.

**Deuda 2 · los dos supervivientes de mutacion que si eran agujeros de test**,
ninguno de codigo de F-073: `ventana_sql.py:215` y `build_stg_step.py:732`.
**Murieron solo con tests nuevos**, verificado en el diff: ninguno de los dos
ficheros cambia un caracter.

**UNA PREMISA FALSA DE LA FICHA, corregida por el reviewer y que conviene no
propagar**: la ficha de F-081 afirmaba que `build_stg_step.py` es fichero del
SELLO. **No lo es.** `FICHEROS_DEL_SELLO` son solo `stg/06_presupuesto.sql` y
`stg/08_plan_mensual.sql`. La restriccion que se impuso era mas estricta de lo
necesario; no hizo daño, porque tapar un agujero con tests es lo correcto de
todas formas, pero la afirmacion era erronea.

**CHOQUE QUE DEJA VIVO**: F-081 sube el diccionario a la **version 20**, que la
spec de F-080 tenia reservada. **F-080 pasa a la 21**, y su tarea de
«comprobar que el fichero esta en 19» ya no se cumple.

## F-080 · Los vencimientos, la forma de pago y el texto de la factura (cerrada el 2026-09-15, APROBADO)

Rama `feature/F-080-vencimientos-forma-pago-y-texto-factura`, 30 tareas,
commits `b6cfd6e..f9ac2b4`. Nace de dos correos de **Juan Romero** (Dir. Admon
y Control de Costes) del 2026-09-10. Informe: `progress/impl_F-080.md`; review:
`progress/review_F-080.md`; campañas: `progress/mutacion_F-080.md` y
`progress/mutacion_F-080_modulos.md`.

**Que publica**: `compras.vencimientos` (una fila por efecto de la factura de
compra), `compras.v_facturas_pago`, `compras.v_control_forma_pago` (el cruce
que pedia el correo), `compras.documento_texto` (el memo integro) y
`compras.documento_comentarios` (un comentario por fila). Mas la ingesta de
`con.tex` y de tres tablas nuevas —`auxnap`, `auxban` y `rpa`—, de 65 a 68.

**LA LECCION, que esta feature aprendio TRES veces por las malas**: en Sigrid
muchos documentos **extienden `con`**, y antes de concluir que un campo no
existe hay que mirar ahi. Paso con el texto (no esta en `dcf.tex`, 474 de
165.658, sino en `con.tex`, 108.445), con el codigo y el estado del efecto (el
efecto ES un documento, `tip = 25`) y con el codigo de la remesa (tampoco esta
en `rpa`). **La spec se corrigio cuatro veces por esto.**

**Tres campos que prometen y no cumplen, medidos**: `pag.padide` a 0 en los
255.074 (no hay enlace hijo -> origen), `con.serie` a 0 (la serie se deriva con
`compras.fn_serie`) y, de F-073, `cen.obride` a 0 en las 804.

**LA TRAMPA QUE LA FICHA DECLARA**: sumar los importes de todos los efectos de
una factura **DUPLICA**, porque conviven el anulado y sus hijos. La anulacion es
`con.fecbaj <> 0` —**89.095 de 255.074 efectos, el 34,9 %**— y se comprobo
contra la captura del correo: los tres efectos que la pantalla pinta en rojo con
aspa son exactamente los tres con fecha de baja, y la suma de los vivos
reproduce los dos importes de la cabecera.

**Coste de ventana medido**: el memo añade ~30 s sobre una noche de 3 h 25 min.
34 min de margen frente al presupuesto de referencia de 4 h, que **el humano
dejo como referencia y no como puerta**.

**Evidencias del cierre**: `init.sh` exit 0, **4.677 pasan / 179 saltados / 0
fallos**, cobertura **93,9 %**, dos campañas de mutacion (303 y 27 mutantes)
recalculadas por el reviewer fichero a fichero. Diccionario del arbol en
**version 21**.

**ESTRENA LA NORMA DEL ENCARGO 1.7.11 del arnes**: como casi todo el entregable
es SQL, la campaña canonica no decia nada del codigo de la feature. Se declaro
el cero y se hizo la **prueba de control** (0 mutantes en las 42 lineas
cambiadas de `build_compras_step.py`, **12 en el fichero entero**: el motor sabe
mutarlo, el cero viene del alcance), mas una **segunda campaña dirigida** a los
dos modulos sin muestreo, con los 27 mutantes muertos.

**PROPUESTA DEL REVIEWER, no aplicada**: cinco de los seis supervivientes de la
campaña canonica son de **F-025**, y **dos campañas seguidas los señalan**
(F-073 marco los mismos). Merecen ficha propia, como F-077 y F-081.

**VERIFICACIONES MANUAL PENDIENTES** (T0 bis, T7, T26 y T27), anotadas con su
comando exacto en `progress/current.md`. Ningun agente las ejecuta.

## F-078 · FactCPTipologia deja de colgar Power BI (cerrada el 2026-09-15, APROBADO)

Era la **unica vista `v_pbi_` sin tabla detras**, asi que se recalculaba entera
en cada consulta: cinco recorridos de `stg.plan_mensual` (29,8 M de filas,
11 GB) y un WindowAgg sobre 11,8 M de filas intermedias. Contra Azure **no
terminaba**.

Se materializa en **tres tablas** construidas dentro de `build_mart`, y las tres
vistas conservan nombre, columnas y **tipos**, leyendo de su tabla. Cambia
DONDE se calcula, no QUE se calcula: el reviewer comparo los tres cuerpos del
SQL viejo contra los nuevos tras normalizar y salen identicos salvo la
referencia.

**RECHAZADA EN LA PASADA 1 POR FALTA DE EVIDENCIA, no por defectos**: la spec
exigia medir contra Azure y nadie lo habia hecho. Medido despues con
autorizacion expresa del humano: `build_mart` **2.414,6 s** con el sub-paso
`cp_tipologia` en **1.162,06 s / 1.740 filas**; `build_cierre` **2.943,0 s**;
`check-cp-tipologia` **1.740 filas y CERO diferencias**; y `SELECT *` de la
vista en **0,81 s**, cuando antes no terminaba. Aprobada en la pasada 2.

**LECCION QUE COSTO UNA NOCHE**: no llegamos a desplegar antes del cron de las
00:00 y la nocturna del 16 corrio con la imagen vieja, **deshaciendo F-078**
—las vistas volvieron a su forma cara—. Se rehizo `mart` y `cierre` a mano.
Vale lo que ya dice la memoria: **el repositorio en verde no es produccion**.

**CRITERIO 2 CERRADO POR EL HUMANO el 2026-09-16**, que era lo unico que ningun
comando podia demostrar: «**f78, bi ya funciona perfectamente esta todo
arreglado**». El informe de Power BI carga `FactCPTipologia` **sin tocar una
linea del `.pq`**, que es exactamente lo que la spec exigia: la vista conserva
nombre, columnas y tipos, y solo cambia de donde lee. **F-078 queda cerrada del
todo, sin verificaciones pendientes.**

## F-083 · El estado de la FACTURA, que no es el del efecto (cerrada el 2026-09-16, APROBADO)

Tercera devolucion de un usuario de Negocio sobre el datamart en uso, y la
segunda de Administracion: Juan Romero pedia separar **el estado del EFECTO de
pago** —lo unico que se podia consultar, publicado por F-080 en
`compras.vencimientos`— **del estado de la propia FACTURA**.

El dato no esta en `dcf`: esta en **`con.est`**, la superclase, filtrando
**`tip = 15`**, y se traduce contra `raw.conest` **uniendo por la PAREJA (tipo,
estado)**, nunca solo por `estado_id`, porque el mismo codigo significa cosas
distintas en una obra, un contrato o una factura. Es la cuarta vez que la regla
de oro de Sigrid decide donde vive un campo que pareciamos buscar en la tabla
hija.

**EL HUMANO AMPLIO EL ALCANCE sobre la ficha original**: «la fecha metela, y
separa las 2. luego debe quedar muy claro en el diccionario». Asi que
`compras.facturas` publica **tres fechas separadas y explicadas** en vez de una
columna `fecha` ambigua.

**Evidencias del cierre**: `init.sh` exit 0, **4.879 pasan / 188 saltados**,
cobertura **94,3 %** (901/955), puerta de tamaño OK. El alcance de mutacion
salio **vacio de verdad** (recalculado por el reviewer: `lineas={}`), entregable
casi todo SQL. Diccionario publicado en la **version 23** (hash `cdbbe0996c67`,
153 objetos, 969 columnas) y `check-diccionario` en **codigo 0**.

**EL CRITERIO 6 lo cerro la pregunta que el correo no podia hacer**: de las
facturas vencidas y sin pagar, **5.233 estan en «Aprobado pago» (26,87 M EUR)**,
382 «Fra. GG Contabilizada», 106 «Aprobada Jefe de grupo», 49 «Contabilizada»,
**26 «Rechazada»**, 26 «Recibida», 16 «Aprobada por jefe de obra» y 15
«Aprobada Administracion».

**TRAMPA ANOTADA EN LA FICHA**: `APR`/`APR_DG` se llaman los dos «Aprobado
pago» y `REC`/`REC_ADM` los dos «Recibida». Se filtra **por mnemonico, nunca
por el literal**.

**FRONTERA DECLARADA EN LAS DOS FICHAS**: la **fecha de cambio de estado** se
queda en F-067, porque **no existe en Sigrid** —`concam` audita 1,5 M de
cambios y ni uno del campo `est`— y exige construir la foto diaria.

## F-034 · Power BI deja de leer de local y pasa a leer el datamart de Azure — `done` (2026-09-16)

Cerrada por decision del humano: «**f34 esta cerrada y hecha**». Y lo esta en lo
que se pedia: **Power BI Desktop lee del datamart de Azure y no del Postgres
local**, con **Import y no DirectQuery** —la decision (3) de la ficha, la que
protege a un servidor compartido de una consulta por cada clic—, y desde el
2026-09-16 carga `FactCPTipologia` sin tocar el `.pq`, que era el criterio 10 y
lo resolvio **F-078** bajando ese `SELECT` de «no termina» a **0,81 s**.

**LO QUE NO ESTA HECHO, medido contra la base el mismo dia y sacado a F-087**:
`pg_roles` tiene **un solo rol de lectura, `mcp_sigrid_dm_ro`**, y
**`pbi_sigrid_dm_ro` NO EXISTE**. Power BI se conecta con **el rol del MCP**,
que lee **todos los esquemas, `raw` y `stg` incluidos**. Eso deja abiertos los
criterios 2, 3 y 5: rol propio, contrasena en Key Vault y prueba negativa.

No es teorico: el **incidente 53300 del 2026-09-16** —«remaining connection
slots»— lo provocaron **17 conexiones ociosas de Power BI** que costo
identificar precisamente porque comparten `usename` con el MCP.

**Se cierra en vez de dejarla abierta a medias, y la deuda va a ficha propia con
su medicion**, que es lo que este arnes hace desde F-077 y F-081. Sigue fuera de
alcance **Power BI Service**, que exige gateway o abrir IP en un Postgres
compartido con albaranes y partes: no es decision de este proyecto en solitario.

## F-084 · El estado del CONTRATO (cerrada el 2026-09-17, APROBADO en pasada 1)

Mismo trabajo que F-083 pero para el contrato: el estado se lee de **`con.est`**
con **`tip = 44`** y se traduce contra `raw.conest` **por la PAREJA (tipo,
estado)**. Responde la pregunta que **Compras pidio en F-067** y que el circuito
de firma **no puede contestar**: cuales estan enviados y sin firmar.

**LO QUE APORTA DE NUEVO, y es lo que el criterio 6 pedia**: la traduccion se
**factoriza** en `compras.fn_estado_documento(p_tip, p_est)`, dentro de
`compras/00_setup.sql`. Lo que se gana no son las siete lineas del lateral: es
que **el tipo de documento pasa a ser argumento obligatorio de la firma**, y la
guarda anti-multiplicacion (`ORDER BY ide LIMIT 1`) se escribe una vez y protege
a **`contratos` y `facturas`** a la vez. La proyeccion de F-083 no cambia una
letra.

**EL REVIEWER ROMPIO EL SQL NUEVE VECES** para ver si los tests lo cazaban: las
nueve en ROJO (quitar el tipo del `WHERE`, quitarlo de la firma, recopiar el
lateral a mano, borrar una columna, renombrar otra, intercalar `estado_id`,
traducir el contrato con el `15`, quitar el `ORDER BY`, `STABLE` -> `IMMUTABLE`).
**Y corrigio al implementer en un punto que hay que retener**: la firma solo
impide **OMITIR** el tipo. Recopiar el lateral o pasar el tipo equivocado **si
compilarian**; eso lo cazan los tests, no la base. Que nadie los retire.

**Evidencias**: `init.sh` exit 0, **4.938 pasan / 188 saltados**, 57 tests
nuevos, `PUERTA TAMAÑO [OK]`. Mutacion **N/A con alcance vacio de verdad**
—`lineas={}`, ni un `.py` de produccion en el diff— y **prueba de control del
ENCARGO 1.7.11**: el generador da **136 mutantes** si se le ignora la exclusion,
luego el cero es por diseno y no por un motor roto.

**VERIFICADO EN LA BASE POR EL HUMANO**: `build-compras` exit 0 en 233,9 s —la
unica validacion real del CUERPO de la funcion—, **18.994 filas / 18.994
`contrato_id` / 100 % con estado**, los siete estados sumando exacto, y
diccionario en la **version 24**. Reparto: FIR 13.475, TER 3.179, **EPF 808**,
PFP 576, RFP 548, COMD 232, RES 176.

**LA DECISION MAS PENSADA: no se publica ninguna columna de antiguedad.**
`con.tiemod` existe —de los 808 enviados, casi todos llevan mas de 21 dias— pero
esta en epoca Delphi, vive en `raw` (que el MCP no ve) y, sobre todo, publicarlo
invita al «lleva X dias enviado», que **no es lo que significa**. La ficha dice
las tres cosas: que los ENVIADOS si se listan, que el «cuanto llevan» **no se
puede saber** hoy, y que eso es de **F-067** con su foto diaria.

**Y confirmo por tercera vez el cero que ya sabiamos**: de las 70.346 firmas de
`confir`, **ninguna es de contrato**, por las dos vias (`docide` y `conide`).

**DE PASO SALIERON TRES FICHAS**: **F-088** (el guardian de recuentos de F-006
acertaba por casualidad, y la guarda del catalogo falta en `05_vencimientos`) y
**F-089** (el MCP sirve un diccionario cacheado y llevaba catorce dias
desfasado), mas la correccion de una frase caducada de `current.md`.

## F-057 · El coste de personal por obra: el esquema `personal` (cerrada el 2026-09-22, APROBADO en pasada 4)

Por primera vez el datamart sabe **quien ha trabajado en una obra y cuantas horas**,
no solo lo que cuesta en material y subcontrata. Pedida por el humano y confirmada
con Juan Romero el 2026-09-03; subida a **prioridad 1** el 2026-09-17.

**UN ESQUEMA MODULO PROPIO, `personal`, y NO `stg`, por decision del humano**:
`build_stg` es puerta bloqueante —si falla, el `mart` no se construye esa noche— y
un esquema propio permite dar o quitar el acceso con un `GRANT`, que es lo que
necesitara **F-087**. Publica `personal.recursos`, `personal.partes_lineas` y la
vista `personal.v_pbi_horas_obra_mes`. Construido en **7,2 s**.

**LA TRAMPA QUE JUSTIFICA LA FEATURE**: `hmores.can` **no son horas**. Mezcla HORA,
DIA, MES y UD, y el clasificador es `auxhor.medide` —no `auxhor.ext`, a cero en las
60 filas—. Sumado en bruto da **1.837.201**, una cifra falsa; el **71,7 % del euro
esta en lineas de MES** (estructura de obra). La vista lleva `unidad = 'HORA'`
cableado. Tres decisiones mas, todas medidas: el eje es el **recurso** y no el
empleado (no es 1:1 en ninguna direccion); la obra la trae **la linea del parte**
(99,58 %), asi que la trampa del centro de coste no aplica; y «en rojo» es
**bandera y no filtro**, porque filtrar borraria el **43,2 %** de las horas.

**DATOS PERSONALES**: se publican **nombre y DNI**, con la autorizacion del humano
citada en el requisito («el dni puede salir, no es un problema», 2026-09-18). **Nada
mas** de la ficha del empleado.

**CUATRO PASADAS DE REVIEW, y merece contarse por que**:
* **Pasada 1, RECHAZO serio**: el SQL era correcto, pero **las dos guardas que
  justifican la feature no vigilaban nada**. La de datos personales era una **lista
  negra con 14 de 19 columnas inventadas**; con la Seguridad Social y el banco
  metidos en el SQL, **la suite pasaba 45 de 45**. Y la de la unidad no caia si
  una regla convertia los MESES en horas. Arreglado con **lista blanca**: el lateral
  lee exactamente cinco columnas del empleado, y el reviewer intento colar la
  Seguridad Social de cinco maneras sin conseguirlo.
* **Pasadas 2, 3 y 4**: siempre lo mismo, **frases que decian «nueve esquemas»**
  cuando con `personal` son diez. La primera estaba en lo que **se publica al MCP**.
  La 3 vio por que se escapaban: se buscaba la frase «nueve esquemas» y no el
  numero solo. Donde se pudo, **se quito el numero en vez de corregirlo**.

**Evidencias**: `init.sh` exit 0, **5.027 pasan**, cobertura **94,7 %**. Dos campanas
de mutacion con 4 workers; tres supervivientes equivalentes justificados.

**VERIFICADO EN LA BASE**: 2.618 recursos, **330.853 lineas**, `check-declarados`
158/158, las seis relaciones unen, diccionario en la **version 25**, y
`apply-grants` con `personal` y las cuatro tablas crudas de personal excluidas.

**LO QUE QUEDA FUERA**: el servidor MCP tiene su propia lista blanca de esquemas y
no incluye `personal`; eso no vive en este repositorio. Pasar de horas a euros con
el precio por recurso es **F-061**.

**DOS MEJORAS DEL ARNES QUE SALEN DE AQUI**, validas para cualquier proyecto: para
cerrar un conjunto, **lista blanca** —una negra solo protege de lo que alguien se
acordo de listar—; y si una feature cambia **cuantos** elementos tiene algo, se
busca **el numero viejo solo**, no la frase que lo acompana.

## F-094 · Retenciones infladas 4,3 veces: el estado VIVA y la obra real (cerrada el 2026-09-22, APROBADO en pasada 2)

Rama `feature/F-094-retenciones-estado-vivo`, `sdd=false`, rigor `estandar`.
Informe `progress/impl_F-094.md`; review `progress/review_F-094.md`.

**El defecto**: `retenciones.movimientos` decidia el estado solo con `pag.fecrea`
y no leia la ficha `con` del propio efecto, asi que contaba como VIVA los
originales agrupados, el agrupador AGR ya pagado y los anulados. El mismo dinero
contaba dos veces. Lo destapo Juan Romero con FERMALUX.

**El arreglo, sin borrar filas**: tres estados leidos de `raw.con` del efecto,
BAJA (`fecbaj` o `est` 14 Agrupados / 15 Divididos) > LIQUIDADA (`fecrea` o
`est` 10) > VIVA. Lo vivo a proveedor pasa de **35.544.786,07 a 8.345.506,03 EUR**
(7.752 efectos); **FERMALUX 64.201,96**, igual que su cuenta contable; 27.869
filas antes y despues. Las vistas no suman BAJA en neto ni cargos/abonos.

**Absorbe el resto de F-045** (decision H6 de F-095): `obra_id` es la obra real
traducida con `maestro.centros_coste` y el centro va en `centro_coste_id`;
**262 de 262** casan con `maestro.obras` (antes 0). F-045 se retira del backlog.
**Rompe** a quien una por el centro de coste (Power BI): ahora se une por `obra_id`.

**Lado cliente sin tocar, a proposito**: sus 19,9 M EUR con baja estan en estado
1 (Pendiente) y el criterio de proveedor dejaria 2,12 M frente a 13,81 M en
contabilidad. Queda para una feature propia (H5 de F-095).

**Diccionario version 26**: fuera los 34,7 M EUR de los ordenes de magnitud,
dentro 8,35 M; cliente marcado sin verificar. `init.sh` exit 0, 5.043 pasan,
cobertura 94,7 %. Mutacion N/A justificado (0 mutantes: el Python tocado son
comentarios; 16 tests fijan el texto exacto de cada CASE).

**Pendiente del humano**, en `current.md`: `build-retenciones` → `check-unicidad`
→ `check-relaciones` (antes del build sale KO por la relacion nueva) →
`publicar-diccionario`, reiniciar el MCP por su cache (F-089) y el parrafo para
`azure-apps/datamart_seg_anual.md`.

## F-101 · HOTFIX de F-057: cabecera del parte, codigo y texto de linea, tipos de hora y precios del recurso (cerrada el 2026-09-23, APROBADO en pasada 2)

Correo de Juan Romero del 22-09. Entran `personal.partes` (6.886 cabeceras,
estado En registro/Cerrado/Imputado, obra y centro de cabecera sufijados
`_cabecera_id`, `lineas_en_otra_obra`: 615 lineas en 14 partes) y
`personal.recursos_tipos_hora` (precios de la ficha, `es_por_defecto`, sin
`prenom`); `partes_lineas` gana `codigo_parte` y `texto_linea` (`hmores.tex`
pasa a ingerirse). Diccionario version 28. Hallazgo: el 56,2 % de las lineas
comparables lleva un precio distinto del de la ficha, que solo guarda el de hoy.
Fuera: el usuario creador del parte, en `dbo.log` (F-105). Pasada 1 RECHAZADA
por dos temas de datos personales, resueltos por el humano: exposicion de
`hmores.tex` en `raw.hmores` ACEPTADA por escrito, y nombre redactado con un
commit nuevo sin reescribir historial. Detalle: `progress/impl_F-101.md`,
`progress/review_F-101.md`, `progress/spec_F-101.md`.

## F-102 · HOTFIX 2: identificadores por empresa para obras y recursos (cerrada el 2026-09-24, APROBADO en pasada 2)

Correos de Juan Romero del 22-09 (obra dada de alta en la empresa 1 y en la 28)
y del 23-09 (`codigo_recurso` no unico). Modelo del humano: las obras son POR
EMPRESA y no se consolidan. `maestro.obras` gana `empresa_id`, `nombre_empresa`
(se ingiere `auxemp`), `clave_obra` ('<empresa>-<codigo>'), `num_fichas_codigo`,
`es_ficha_principal` (la de Ruesma) y `obra_principal_id` (solo aqui, con aviso
de no agregar hechos de otras empresas); `personal.recursos` gana `empresa_id`,
`nombre_empresa` y `clave_recurso`; las vistas de consumo de `compras` publican
`empresa_id` y `clave_obra`. Regla `R-CODIGO-POR-EMPRESA`, diccionario version
29. `stg.obras` NO cambia (difiere de la ficha de Ruesma en 0581, 0606, 0671 y
0720): lo resuelve F-106. Pasada 1 rechazada solo por papeleo; desviacion 6
declarada (`check-unicidad` no vigila las claves nuevas). Detalle:
`progress/impl_F-102.md`, `progress/review_F-102.md`, `progress/spec_F-102.md`.

## F-107 · Contrapartidas del recurso y catalogo de cuentas analiticas (cerrada el 2026-09-24, APROBADO en pasada 2)

Correo de Juan Romero del 23-09 18:02. La contrapartida es del RECURSO
(`res.cenconide`, `res.caaconide`), no de `reshor`: `personal.recursos` gana
`centro_coste_contrapartida_id` y `cuenta_analitica_contrapartida_id`. Se
ingiere `caa` (184.234 cuentas) y se publica `maestro.cuentas_analiticas`
(codigo, descripcion, empresa, padre con su codigo y nombre, nivel, centro,
partida). Ampliada por el humano: `personal.partes_lineas.cuenta_analitica_id`
(`hmores.caaide`, 93,8 % de las lineas, 0 huerfanas), que es la cuenta de CARGO
del centro de la obra. Diccionario version 30. Pasada 1 rechazada por una frase
ambigua de la ficha y el formato de la mutacion. Detalle:
`progress/impl_F-107.md`, `progress/review_F-107.md`.

## F-095 · Retenciones desde la contabilidad, cuadradas con los efectos, por obra y con vencimiento desde el fin de obra (cerrada el 2026-09-25, APROBADO en pasada 2)

Rigor `critico`. Cuatro sub-pasos nuevos en `retenciones` (`03`-`06`): cuentas
de retencion por `prv.cueretide`, un apunte contable por fila (se ingiere `rac`,
71 tablas), saldo por proveedor y obra con el saldo inicial de 2008 y la
apertura de 2016 exactos (8,78 M EUR el 24-09), obra por cascada APUNTE ->
FACTURA -> EFECTO -> PROVEEDOR_UNA_OBRA, fin de obra (H1: inicio de garantia;
si no, ultimo cierre + 1 mes) y plazo (`plaret` -> `plagar` -> 12 meses), y el
cuadre contra la VIVA de los efectos de F-094 en 5 categorias. Diccionario
version 31. Pasada 1 RECHAZADA por la mutacion (11 de 16 mutantes del reviewer
sobrevivian, el nucleo del cuadre entre ellos); pasada 2: contrato del SQL
expresion a expresion y campana sistematica de 264 mutantes, 0 supervivientes.
**F-059 retirada** («las retenciones son ciegas antes de 2016»): absorbida por
F-095, decision H6 del humano. Detalle: `progress/impl_F-095.md`,
`progress/review_F-095.md`, `progress/mutacion_F-095.md`.

## F-108 · Claves alternativas en el diccionario y en `check-unicidad` (cerrada el 2026-09-25, APROBADO)

Opcion B del humano (desviacion 6 de F-102): las fichas declaran
`claves_alternativas`; `check-unicidad` las comprueba (NULL excluidos, sale con
1 si una se rompe; no esta en `run-all`) y el validador de F-006 acepta una
alternativa de una columna como lado 1, asi que las cinco relaciones de
`compras` por `clave_obra` pasan a N:1. Seis claves declaradas
(`maestro.obras.clave_obra`, `personal.recursos.clave_recurso`,
`maestro.v_obra_fichas.clave_obra`, `maestro.cuentas_analiticas (empresa_id,
codigo_cuenta)`, `maestro.centros_coste (empresa, codigo_centro)`,
`stg.obras.codigo_obra`). Diccionario version 33. Servir las claves al agente es
cosa de `mcp-bbdd` (D4). Detalle: `progress/impl_F-108.md`,
`progress/review_F-108.md`.

## F-110 · Retenciones: fin de obra por el ultimo mes planificado del ultimo cuatrimestral + 1 (cerrada el 2026-09-26, APROBADO en pasada 1)

Cambia la decision H1 de F-095 por decision del humano del 2026-09-25: el fin de
obra es el inicio de garantia; si no, el ultimo mes con importe planificado de la
ultima version `Cuatrimestral` (por numero) + 1 mes, al ultimo dia del mes
siguiente (ejemplo del humano: planificada hasta marzo 28 -> 30-04-2028); si no,
SIN FECHA. El ultimo cierre ya no interviene y `ultimo_cierre` queda como columna
informativa. Lee `mart.master_versiones_tipadas` y `stg.plan_mensual` sin tocar
`depends_on`. Efecto medido: 15 obras en curso (2,72 M EUR) retrasan su fin
+6,6 meses de media; 35 obras vivas (159.677 EUR) y 102 de saldo contable
(643.735 EUR) quedan sin fecha; `1-0692` pasa a VENCIDA. Rigor `critico`:
campana sistematica de 114 mutantes, 0 supervivientes; muestra del reviewer de
12, todos muertos. Diccionario version 34. Detalle: `progress/impl_F-110.md`,
`progress/review_F-110.md`, `progress/spec_F-110.md`.

## F-109 · El par obra + codigo de partida no es unico (cerrada el 2026-09-26, APROBADO en pasada 1)

Hallazgo H1 de F-108. Causas medidas y excluyentes de los 5.202 pares
(2026-09-25): raices paralelas 2.360, subarbol copiado bajo otro capitulo de la
misma raiz 1.932, un contrato con el cliente por copia 812, expediente 61,
hermanas homonimas 28 y 9 sin nada que las distinga. No es la empresa ni F-052.
Solo `partida_id` es unico; `(obra, ruta)` deja 155. Solo texto: regla dura
`R-PARTIDA-CODIGO-NO-UNICO` con la redaccion aprobada por el humano (prohibido
UNIR por obra + codigo; AGRUPAR por codigo permitido declarandolo; identificar
por la ruta), tres fichas corregidas y un test que barre todas. Ningun SQL. Los
nombres por codigo de niveles y CI quedan en F-111. Diccionario version 35.
Detalle: `progress/impl_F-109.md`, `progress/review_F-109.md`,
`progress/spec_F-109.md`.

## F-112 · La puerta de cobertura media contra `dev`, parada (cerrada el 2026-09-26, APROBADO en pasada 3)

Hallazgo del reviewer de F-109: `RAMA_BASE=dev` hacia que la puerta de cobertura
y la de rutas sensibles midieran un diff de semanas de trabajo ajeno (95,1 % de
1.106 lineas identico en F-109 y F-110). Ahora `RAMA_BASE=main` es la unica
fuente, la puerta dice contra que midio y avisa si la base queda por detras; una
rama integrada se mide por su merge. Remedidas F-107..F-110 contra `main`:
ninguna por debajo del umbral (F-108 al 100 % de 84 lineas; las otras sin Python
ejecutable). Decision del humano sobre `dev`: se MANTIENE como espejo de `main`
y la ADELANTA EL HUMANO (el lider le recuerda el comando al cerrar cada feature),
sin tocar la regla dura de `CLAUDE.md`. Las dos peticiones de `mcp-bbdd` que
solo vivian en `dev` son F-114. Portado a `arnes-base` 1.7.14. Pasadas 1 y 2
rechazadas solo por documentacion. Detalle: `progress/impl_F-112.md`,
`progress/review_F-112.md`.

## F-056 · El mayor y el plan de cuentas como arbol: esquema `contabilidad` (cerrada el 2026-09-27, APROBADO en pasada 2)

Esquema nuevo `contabilidad`, sexto build de negocio (`build_contabilidad`), sobre
los `raw` de F-066: `plan_cuentas` (44.778 grupos + 34.196 subcuentas de las 38
empresas, arbol por prefijo dentro de la empresa), `mayor` (un apunte por fila,
2,17 M, con fecha del apunte y del asiento, clase NORMAL/APERTURA/SALDO_INICIAL/
CIERRE/REGULARIZACION, saldo acumulado, obra por `cenide` y tercero) y
`saldos_cuenta_mes`. Regla dura `R-SALDO-CONTABLE` (no sumar cierres).
Contrastado: 1-4308000197 641 apuntes y saldo 1.189.275,13; subcuenta 434 de
2026 5.345.557,80, identico a la captura de Juan del 03-09; la regla de clases da
0 diferencias con la de F-095. Rigor `critico`: 12/12 mutantes de Python y
233/233 de la campana sistematica de SQL. Diccionario version 36. `apa` queda a
F-061. `mcp-bbdd` debe anadir `contabilidad` a su lista blanca. Detalle:
`progress/impl_F-056.md`, `progress/review_F-056.md`, `progress/mutacion_F-056.md`.

## F-097 · Los descompuestos de las partidas: esquema `descompuestos` (cerrada el 2026-09-28, APROBADO en pasada 3)

Pedida por Juan Romero el 2026-09-22. Esquema nuevo `descompuestos`, el primero
INCREMENTAL: `ingest_descompuestos` trae el texto `des` de `obrparpre` (excluido
hasta hoy) a tablas de estado propias que `--full` no trunca, y
`build_descompuestos` lo trocea en líneas (`fn_trocear`, con espejo en Python).
Cinco orígenes que no se mezclan (`R-DESCOMPUESTO-ORIGEN`): ESTUDIO (ámbito 3
fase 0; las 7.866 partidas sobrescritas por la planificación salen como
`SUSTITUIDO_POR_PLANIFICACION`), PLANIF_JO (`dncpro`), MASTER_INICIAL (v0),
MASTER_PRE_ABC y MASTER_PLANIF_JO (desde la primera ABC); todas las versiones del
master (3.023, 2,14 GB), con v0, primera ABC y vigente marcadas. Cada noche: huella
de las 3.023 versiones y relectura de nuevas, vigentes y las de huella distinta,
con tope de 300 MB (`--sin-tope` para la primera carga, MANUAL). Catálogo de
elementos con producto, cuadre descompuesto-precio y partidas sin descompuesto.
Medido: D05DF210 no existe en Sigrid, es la 04.02 de la 0726 (10 líneas de ESTUDIO
que suman 134,35); `obrparpre` sin `tiemod` corregido (R29), las otras 13 tablas
a F-115. Decisiones del humano: no partir la feature y traer el master entero; T0
(inmutabilidad de versiones cerradas) bloquea la puesta en producción, no el
código. Review 1: números fuera de rango y `
` final en el espejo; review 2:
dos supervivientes de mutación sin test (lote justo en el tope y el default de
`--sin-tope`). Diccionario version 37 (187 objetos). Sin desplegar. Detalle:
`progress/spec_F-097.md`, `progress/impl_F-097.md`, `progress/review_F-097.md`,
`progress/mutacion_F-097.md`.

## F-052 · La obra 0599 no estaba en el datamart: el arbol de partidas roto y el guardian de cobertura (cerrada el 2026-09-29, APROBADO)

El arreglo (fase 2, 2026-09-01) llevo la 0599 al datamart: sus 104.366 filas de
presupuesto sin ficha de partida se caian por un recorrido del arbol que solo
arrancaba en las raices y un `INNER JOIN` que las borraba en silencio. Cierre de
2022-12: beneficio de 2.697.396 EUR (66,3 %) a 72.603 EUR (1,8 %), exacto a lo
predicho; la 0628 de control, sin moverse. Deja el guardian `check-cobertura`
(lo que entra en `stg` sale en `mart`, salvo lo declarado en
`config/cobertura_excepciones.yaml`) y su alerta. Estuvo `blocked` desde el
2026-09-02: los siete commits de cierre se quedaron en su rama y la nocturna
seguia con las 10 excepciones viejas. Cerrada integrando `main` en la rama
(merge `28bf449`; la F-055 de la rama, «cuatro obras ciegas en master», pasa a
**F-117** porque en `main` F-055 es otra) y con `check-cobertura` en codigo 0: 23
excepciones, 56 de 56 combinaciones cubiertas. La 0599 en `mart`: 21.051 /
18.266 / 9.999 / 8.999 filas en los ambitos 3/7/8/11. Pendiente del humano:
retirar la excepcion de la 0720 (ya publica) y decidir las tres de ciclo que no
tapan nada; purgar los `obras_*.csv` de la historia local antes del push; merge e
imagen nueva. Detalle: `progress/impl_F-052*.md`, `progress/review_F-052*.md`.

## F-118 · La serie mensual real densa y la venta final del cierre sin coeficientes (cerrada el 2026-09-30, APROBADO en pasada 1)

Nace del correo de Juan Romero del 2026-09-29 (dos fallos del cruce del cierre de
agosto) y absorbe **F-051** (el mes de las filas reales sale del texto del cierre)
y **F-103** (huecos de numeracion de fases), por decision del humano: son el mismo
sitio y, el fallo 1 y F-103, la misma causa. `stg.plan_mensual` construye la serie
real DENSA (una fila por partida y cierre del ambito, aunque Sigrid no la tenga):
la partida que desaparece de un cierre DESHACE su acumulado ese mes (`es_deshacer`)
y el movimiento ya no depende de que la fase anterior sea consecutiva; el mes lo da
el texto del cierre (`stg.fn_mes_de_fase`) con relleno a cero (`es_relleno`); la
vista `cierre.v_pbi_planif_vs_real` queda blindada. La venta final, el pendiente,
la variacion, los % y el beneficio del cierre van SIN coeficientes; la venta CON
coeficientes (que es por contrato con el cliente) se publica aparte
(`final_importe_con_coeficientes` y dos columnas de presupuesto en la cabecera),
regla `R-VENTA-COEFICIENTES`. Contrastado en solo lectura por el reviewer: 0709
agosto 377.492,30 (hoy `stg` publica 319.492,30), 0371 mayo-2015 -441.229,31 (hoy
+4,29 M), 0702 beneficio final -790.718,46 (hoy +1,7 M). Rigor critico, mutacion
exenta por F-051 D7 (huellas e invariante). Diccionario v38. Sin desplegar: T26-T31
del humano, con T26 (huellas antes) y T28 (aviso a Juan) antes de cualquier imagen.
Detalle: `progress/spec_F-118.md`, `progress/impl_F-118.md`, `progress/review_F-118.md`.

## F-120 · El factor del descompuesto (cerrada el 2026-10-02, APROBADO en pasada 2)

Nace de los correos de Elena Diaz del 30-09 y 01-10 (obra 0713, David Lloyd):
cuando una linea de descompuesto lleva FACTOR, Sigrid guarda el campo 14 como
`factor x rendimiento` y el troceado de F-097 dejaba vacios el rendimiento y el
importe unitario (cantidad e importe total si estaban bien). Ahora `fn_trocear` y
su espejo Python lo parten: columna `factor` nueva en `descompuestos.lineas` y en
las tres vistas, `importe_unitario = factor x rendimiento x precio`, y PLANIF_JO
aplica tambien `dncpro.faccan` (nunca se aplicaba). `00_setup.sql` entra en el
sello, asi que las 3.025 versiones quedan para volver a trocear. Contraste SQL
frente a espejo: 506 registros, 0 diferencias; la 0713 400854 v6 da 9 lineas con
factor y 249,41 por unidad, el precio de la partida. Prevision: ~91.000
partidas-version del master pasan a CUADRA. Diccionario v39: el factor explicado,
la nota de ESTUDIO reescrita por el humano (el descompuesto por unidad sale de la
fase 0 de COSTE; la medicion y el importe de Estudios, del master v0; MASTER_INICIAL
solo donde la v0 guarda descompuesto) y fuera el aviso caducado de «master
incompleto». Fuera: F-122 (lineas con el campo vacio y 310 partidas que dejan de
cuadrar). Sin desplegar: imagen ANTES del retroceo. Detalle: `progress/spec_F-120.md`,
`progress/impl_F-120.md`, `progress/review_F-120.md`, `progress/mutacion_F-120.md`.

---

## F-123 · La regla de orígenes del descompuesto: Estudios es el master 0 y la fase viva se descompone con la planificación · 2026-10-03

Rama `feature/F-123-descompuestos-regla-origenes` (desde `main` d4f58ea). `sdd=true`,
rigor `estandar`. APROBADA en pasada 2 (`progress/review_F-123.md`; la 1 pidió solo
papeleo). Spec en `specs/F-123-descompuestos-regla-origenes/`, mediciones en
`progress/spec_F-123.md`, informe en `progress/impl_F-123.md`.

Regla dictada por el humano el 2026-10-02: POR OBRA, si el master 0 tiene
descompuesto, Estudios de la obra es el master 0, con origen `MASTER_ESTUDIO`
(antes `MASTER_INICIAL`) y la medición de Estudios; si no (44 obras: 11 con master
sin versión 0 con descompuesto, la 0713 entre ellas, y 33 sin master), `ESTUDIO`
como antes (la «Descomposición» de coste fase 0). Coste fase 0 es la FASE VIVA y su
descompuesto es `PLANIF_JO`. Solo cambia el esquema `descompuestos`: ni `stg`, ni
`mart`, ni `cierre`, ni la ingesta (`_des_texto` se conserva). La spec v1
(`ESTUDIO_RESPALDO`, `estudios_partida`) la rechazó el humano por complicada.

Cambios: `02` (migración `DO` idempotente de los `CHECK` y `ESTUDIO` solo sin master
0), `03` (`MASTER_ESTUDIO`; sello `5c3fb64e292fa14d`), `04`
(`lineas_master_estudio`), `05` (fila `ESTUDIO` del cuadre solo sin master 0), `06`
(vista nueva `v_pbi_master_estudio`, mismas 21 columnas que `v_pbi_estudio`),
diccionario v40 (la fase viva dentro de `R-DESCOMPUESTO-ORIGEN`; 190 objetos),
ARCHITECTURE, ayuda de `main.py` y `azure-apps` (`2288386`, local).

Verificado: contraste en PostgreSQL 16 local (build dos veces, migración una, la
previsión de la spec exacta: `ESTUDIO` 11.783 líneas / 44 obras / 6.544 partidas,
`MASTER_ESTUDIO` 107.061 / 170 / 36.355); mutación del arnés 0 mutantes (solo
cadenas), campaña manual 21/21 muertos; `init.sh` 6.285 passed.

QUEDA del humano, en orden: T13 aviso a Juan Romero y Elena Díaz, T14 foto de antes,
T15 merge e imagen, T16 `build-descompuestos --sin-tope` + `apply-grants` (la
primera migración bloquea `lineas` y `cuadre_partida`; tras ella no hay vuelta a la
imagen anterior), T17 foto de después y testigos, T18 diccionario v40 y reinicio
del MCP. Comandos en `progress/current.md`.

---

## F-113 · La categoría CD/CI/CP sale del capítulo, no de letras sueltas del código · 2026-10-03

Rama `feature/F-113-categoria-capitulo-por-prefijo` (desde `main` 1bc205e). `sdd=true`,
rigor `critico`. APROBADA en pasada 2 (`progress/review_F-113.md`; la 1 pidió tests
para R14/R15). Spec en `specs/F-113-categoria-capitulo-por-prefijo/`, mediciones en
`progress/spec_F-113.md`, informe en `progress/impl_F-113.md`.

Antes, `stg/04_partidas.sql` decidía la categoría con `LIKE '%CD%'`/`'%CI%'`/`'%CP%'`
sobre el código raíz: `AVDA_FRANCIA`, `P1414_PCI` y `P1414_PISCIN` caían en CI. El
humano eligió la opción A: la raíz cuenta por PREFIJO y un capítulo intermedio con
código EXACTO `CD`, `CI`, `CP` o `C.I.` manda en su subárbol (el más cercano manda);
los intermedios por prefijo (`CI10`, `CPI8001`, `CP110` bajo CD) no cuentan. La
categoría se calcula dentro del recursivo (fuera `arbol_categorizado`), con el mismo
algoritmo en el dominio (`etl_sigrid/domain/categoria_partida.py`). Diccionario v41.

Efecto (contraste en solo lectura contra Azure, repetido por el reviewer): 490
partidas en 7 obras, 0 cambios en las demás columnas. En el seguimiento: 0229 y 229
de OTRO a CI (229: 8.121 EUR de coste real, cierres 2011-01..03, beneficio baja),
0462 y 0500 de CD a CI (0462: 25.002 EUR de venta real, solo `mart`). Las raíces en
OTRO (`PD`, `MP`, `LEV`, posventas, `GG`, `MC`) NO se tocan: decisión del humano,
«dejarlos de momento con su esquema»; su coste no entra en el cierre y su venta sí
(0655 PD 6,09 M; 0644 MP 2,61 M), pendiente de que el humano decida.

Verificado: dominio y SQL dan 0 categorías distintas sobre las 395.207 partidas
reales; mutación arnés 1/1 y manual 47/47 muertos; `init.sh` 6.423 passed.

QUEDA del humano: T9 merge e imagen, T10 nocturna, T11 diccionario v41 y MCP, T12
comprobación dirigida. Comandos en `progress/current.md`.

---

## F-038 · El comparativo de ofertas al completo en `compras` · 2026-10-05

Rama `feature/F-038-comparativos`. `sdd=true`, rigor `estandar`, prioridad 1 (el
humano, 2026-10-04). Spec en `specs/F-038-comparativos/`, mediciones en
`progress/spec_F-038.md` y `progress/explore_F-038_ejemplos_objetivo.md`, informe en
`progress/impl_F-038.md`, reviews en `progress/review_F-038_fase1.md` y
`progress/review_F-038.md`. Hecha en DOS fases (D1).

**Fase 1** (APROBADA en pasada 2; desplegada el 2026-10-05, imagen
`r20261005-0907`, diccionario v42): `compras.comparativos` (estado, actividad,
fechas, aprobado por, contrato por `comlin.ctride`, las CUATRO magnitudes de importe
sin IVA con nombre propio, 52 adjudicados atípicos marcados, ahorro del concurso
solo con ofertas reales) y `compras.comparativo_ofertas` (una fila por oferta, con
las FICTICIAS de planificación marcadas: CIF falso, o CIF vacío con nombre de
familia). En Azure: 20.380 comparativos, 18.633 con contrato, ahorro 72,7 M en
6.905, 32.898 ofertas ficticias de 71.306.

**Fase 2** (APROBADA en pasada 2; sin desplegar): `comparativo_lineas`,
`comparativo_oferta_lineas` (lo ofertado por proveedor línea a línea),
`comparativo_objetivo` y `comparativo_firmas` (D3, una fila por firma). El coste
objetivo: base = el DESCOMPUESTO (no las ofertas ficticias) de la primera ABC si
casa; si no, la versión anterior más reciente que case; nunca posterior; sin ABC
solo Estudios; si no casa, «no casa» (D4, humano 2026-10-04). El elemento: el de
igual `dncpro_id` si casa, si no el que case por precio (humano 2026-10-05). Casan
24.425 de 84.084 líneas OBJETIVO con %. Diccionario v43. Lee `descompuestos` desde
`compras` (la noche anterior).

Para Negocio: la base parece ser la versión VIGENTE al hacer el comparativo; 12.351
líneas casarían con una posterior y 21.789 de obras sin ABC con otra versión.

QUEDA: despliegue de la Fase 2 (imagen, `build-compras`, diccionario v43, MCP, T25 la
0696) y la T24 de la Fase 1 (las cuatro preguntas al MCP).

---

## F-067 · Compras por el MCP: foto diaria de estados, condiciones del contrato, código 2 y documento de necesidades · 2026-10-07

Rama `feature/F-067-compras-seguimiento-mcp`. `sdd=true`, rigor `critico`, prioridad 2.
ABSORBIÓ F-125 (humano, 2026-10-05). APROBADA en pasada 2 (`progress/review_F-067.md`;
la 1 pidió papeleo, un comentario y decidir `reset-compras`). Spec en
`specs/F-067-compras-seguimiento-mcp/`, mediciones en `progress/spec_F-067.md`,
informe en `progress/impl_F-067.md`. Decisiones del humano (2026-10-06): D1 una
entrega, D2 `tiemod` publicada con advertencia y nunca como antigüedad del estado, D3
código 2 y necesidad también en contratos y facturas, D4 proveedores por actividad a
F-055.

Hecho: FOTO DIARIA de estados de contratos (44) y facturas (15) por TRAMOS, en las
dos primeras tablas PERSISTENTES de `compras` (`historial_estados`,
`historial_estados_fotos`): nunca DROP/TRUNCATE/DELETE, `--full` no las toca, guarda
del 98 % contra ingesta a medias, idempotente la misma noche; `v_estado_documentos`
con la antigüedad del estado desde la foto. `reset-compras` las CONSERVA (decisión del
líder por delegación del humano, opción a). Contratos: forma de pago, retención de
garantía y última modificación (`fn_sigrid_tiempo`, época Delphi 1899-12-30). Código
2 y necesidad (`dcapro.dncide`/`dncproide`: 32,5 % de las líneas, 5,1 % sin contrato)
al final de líneas de albarán, contrato y factura; `compras.necesidades` (el DPC de la
obra); `necesidad_id` en las vistas de PLANIF_JO y master. Diccionario v44.

Verificado: cifras de la spec reproducidas en Azure por el reviewer; mutación Python
45/45 y SQL 40/40 sin supervivientes; `init.sh` 6.984 passed.

QUEDA: despliegue (la primera nocturna toma la LÍNEA BASE; «más de tres semanas» se
responde a los 21 días), MCP, comprobaciones, carta a Compras y la pregunta de la
penalización. Riesgo aceptado de la spec: un documento ausente una noche pierde su
antigüedad al reaparecer.

## F-085 · Quién aprobó qué y cuándo: el historial de procesos de `rac` · 2026-10-08

Rama `feature/F-085-quien-aprobo-que-y-cuando`. `sdd=true`, rigor `estandar`. APROBADA
en pasada 2 (`progress/review_F-085.md`; la 1 pidió quitar «con el mismo filtro» de la
ficha de `raw.rac`, su test y una frase del informe). Spec en
`specs/F-085-quien-aprobo-que-y-cuando/`, mediciones en `progress/spec_F-085.md`,
informe en `progress/impl_F-085.md`. Nace de la captura de la ventana «Procesos» de
Sigrid que mandó Carmen Calle el 2026-10-07 (factura FR26/10025).

Hallazgo: la ventana «Procesos» es `rac` (2,52 M pasos desde 2008, con estado
origen→destino, login, fecha y hora), que se ingería filtrada por `asiide <> 0` y
tiraba justo las aprobaciones. Cubre facturas 99,94 %, contratos 97,1 %, comparativos
97,0 % y obras 72,2 % (el resto no salió del estado inicial). `dbo.log` deja de hacer
falta para esta pregunta (ope 5 = proceso, 3 = guardar, 30 = deshacer, 24 = firma
digital) y `confir` DOCVAL son peticiones de firma nunca firmadas. Y desmiente la
premisa de F-067: `rac` ES la historia de estados (último paso = estado actual en
>99,9 %), lo que lleva a F-132.

Decisiones del humano (2026-10-07): D1 `raw.rac` sin filtro · D2 familias 15/44/46/42 ·
D3 `tex` excluida · D4 `usu` sin credenciales, login y nombre en `compras`, DNI y
empleado solo en `personal` · D5 `dbo.log` en F-105 · D6 `confir` sin cambios · D7
F-067 aparte (F-132) · D8 sin `conpro` ni `rol`.

Hecho: `raw.rac` entera; `raw.usu` con diez columnas excluidas (credenciales, DNI vacío,
correo, textos); censo 71 → 72; `compras.documento_procesos` (un paso por fila, sub-paso
`12` de `build_compras`); `personal.usuarios_sigrid` (login, empleado, DNI; sub-paso `06`
de `build_personal`); diccionario v45; ARCHITECTURE y `azure-apps` (`e08a3bb`, sin push).

Verificado: `init.sh` 7.133 passed, cobertura 100 % de líneas cambiadas; mutación 20/20.

QUEDA (humano): T12-T14 en el Postgres local/dev (FR26/10025 con sus cuatro pasos y
nombre, coberturas, retenciones idénticas antes y después, tiempos; vigilar
`usu.delO`), y el despliegue con +4 a +7 min sobre una nocturna que ya va 38 min por
encima de las 4 h.

## F-132 · La antigüedad del estado sale de `rac` y la foto diaria de F-067 se retira · 2026-10-09

Rama `feature/F-132-estado-desde-rac`. `sdd=true`, rigor `estandar`. Nace de D7 de F-085.
Dos fases, las dos APROBADAS a la primera (`progress/review_F-132.md`,
`progress/review_F-132_faseB.md`). Spec en `specs/F-132-estado-desde-rac/`,
mediciones en `progress/spec_F-132.md`, informes `progress/impl_F-132.md` y
`progress/impl_F-132_faseB.md`, contraste en `progress/contraste_F-132.md`.

Fase A (desplegada el 2026-10-09, imagen `r20261009-0858`, diccionario v46):
`compras.v_estado_documentos` saca `en_estado_desde` del último paso de
`compras.documento_procesos` (historia NETA de `rac`), con `origen_fecha` (PASO, ALTA,
FUERA_DE_PROCESO), quién dio el paso y los comparativos dentro; comando
`contraste-estados`; la premisa «Sigrid no guarda cuándo cambia el estado» corregida en
YAML, diccionario, ARCHITECTURE y azure-apps; P23 respondible. Contratos en EPF con más
de 21 días: 785, solo 23 enviados desde 2025.

Fase B (decisión del humano 2026-10-09, «bórrala ya»: D6 acortada a 2 noches —492
cambios, 0 discrepancias— y D7 = BORRAR): `build_compras` deja de tomar la foto;
`EPOCA_DELPHI` a `domain/fecha_delphi.py`; comando `retirar-foto-estados [--confirmar]`;
`reset-compras` sin conservadas; fuera `contraste-estados`; diccionario v47 (205 objetos).
Se acepta perder la fecha de los pasos deshechos (~9 al día) hasta F-105.

Verificado: `init.sh` 7.143 passed, cobertura 100 % de líneas cambiadas; mutación con los
supervivientes cerrados por test.

QUEDA (fase B sin desplegar): imagen y job → `retirar-foto-estados` sin y con
`--confirmar`, ANTES de la nocturna siguiente → `check-diccionario` (v47, la publica la
nocturna o a mano) y reiniciar el MCP. Pendiente para quien toque `01_documentos.sql`:
su cabecera cita `11_historial_estados.sql`, que ya no existe (huella de F-073).

## F-090 · El índice de adjuntos de los documentos de compras · 2026-10-09

Rama `feature/F-090-documento-adjunto`. `sdd=true`, rigor `estandar`, prioridad 1 (el humano
la subió el 2026-10-09). APROBADA en pasada 2 (`progress/review_F-090.md`; la 1 pidió cinco
retoques de documentación, entre ellos `blob_column: ima` en la receta de `documents/read`).
Spec en `specs/F-090-documento-adjunto/`, mediciones en `progress/spec_F-090.md`, informe en
`progress/impl_F-090.md`, mutación en `progress/mutacion_F-090.md` (8/8 muertos).

Corrige la ficha original: el binario SÍ está en Sigrid, en la base documental `ruesma_rep`
(364.906 ficheros, ~165 GB; casa por `emp`+`cod` con `ruesma.gra` en el 99,75 %), y
`sigrid-api` lo sirve con `documents/read` (probado con un PDF). Decisiones del humano: las
cinco familias de compras (12, 14, 15, 44, 46; 199.042 enlaces), filtro en origen sin nada de
personal ni en `raw`, `subido_por` solo login, sin `auxgra`, sin comprobar `ruesma_rep` cada
noche, objeto propio con `compras.facturas` intacta.

Hecho: `raw.rcg` y `raw.gra` (filtradas, sin `ima`/`pul`/`tex`/`cam`; censo 72 → 74);
`compras.documento_adjuntos` (sub-paso `14` de `build_compras`, guarda R15) con lo necesario
para pedir el fichero a `sigrid-api`; relaciones 1:N desde facturas, contratos, albaranes,
comparativos y ofertas; diccionario v48 (208 objetos). Cobertura: facturas 62,8 % (96,1 %
desde 2019), contratos 92,4 %, ofertas 25,1 %, comparativos 14,3 %; 1.980 comparativos con el
Excel del concurso.

Verificado: `init.sh` 7.268 passed, cobertura 100 % (28/28); mutación 8/8.

QUEDA (sin desplegar): imagen y job; `ingest --table rcg --full` y `gra`, `build-compras`,
`check-raw-recuentos`; diccionario v48 y MCP; tiempos de la primera nocturna. El SQL nuevo no
ha corrido aún contra ningún Postgres.

## F-135 · La información de personal de la contabilidad, solo para el rol autorizado · 2026-10-12

Rama `feature/F-135-restringir-personal-contabilidad`. `sdd=true`, rigor `critico`, prioridad 1.
Nace del correo de Juan Romero del 2026-10-09 (nóminas, cuentas de trabajadores, embargos y
cajas visibles en `contabilidad.mayor`). APROBADA en pasada 2 (`progress/review_F-135.md`; la 1
encontró que una cuenta sin resolver en el plan abría el criterio en silencio y se cerró
fallando cerrado). Spec en `specs/F-135-restringir-personal-contabilidad/`, mediciones en
`progress/spec_F-135.md`, informe en `progress/impl_F-135.md`, mutación 25/25 y 19/19.

Decisiones del humano (2026-10-11): D1-D12 según la recomendación, con su precisión «el rol
admin debe leer como hasta hoy, el rol general, con esta restricción». Criterio V2 (asiento de
personal + cuentas 640-645, 649, 465, 466, 476, 460, 461, 544 y 4753 enteras; 570 solo en
asientos de nómina; más los apuntes con cuenta sin resolver). ~55.519 apuntes (2,55 %).

Hecho: `contabilidad_restringida` con la copia COMPLETA (mismas filas, columnas y cifras que la
`contabilidad` de antes, más tres columnas al final) para el grupo `sigrid_dm_restringido_ro`
(NOLOGIN) y el dueño/administrador; `contabilidad` general filtrada y materializada, con solo
recuentos de lo que falta y los 521 nombres de cuentas CR enmascarados; `raw` fuera del rol
general (con guarda contra un `.env` viejo); veto con `REVOKE ALL` en `apply-grants` y
`infra/sql/02_roles.sql` con postcondición en el catálogo; diccionario v49 con
R-CONTABILIDAD-RESTRINGIDA; F-127 hereda el criterio.

Verificado: `init.sh` 7.492 passed, cobertura 100 % (143/143); SQL y permisos probados en un
PostgreSQL 16 local; contraste de solo lectura en Azure (0 cuentas CR visibles).

QUEDA (sin desplegar, MANUAL de `impl_F-135.md` §8, en orden y el mismo día): confirmar que
ningún informe de Power BI lee `raw`; espacio en disco; cifras de antes; `02_roles.sql` como
administrador; imagen y job; `build-contabilidad` + `apply-grants`; copia = antes; prueba
negativa y positiva; diccionario v49 y MCP. Riesgo: +4-7 min sobre una nocturna de ~4 h 40 min
(el job corta a las 5 h). Fuera: `mcp-bbdd` (conectar con el rol autorizado) y F-087.
Preguntas para Juan: quién tiene «ese rol» y si el coste por persona de `personal` se restringe.

F-135 se da por CERRADA el 2026-10-13 (T18: nocturna del 13-10 en verde, 4 h 52 min frente a un
tope real del job de 7 h, no 5 h). Lo de Power BI pasa a F-087 por orden del humano.

## F-136 · Login de acceso TOTAL para el MCP y rotación de las contraseñas expuestas · 2026-10-13

Rama `feature/F-136-usuario-mcp-total`. `sdd=true`, rigor `critico`, prioridad 1. Nace de la
petición del humano de dar contabilidad completa a tres personas (el resto, estándar; `raw`
siempre fuera) y de la incidencia del 12-10 (dos contraseñas impresas en la terminal porque
`psql` en Windows ignora las opciones puestas detrás de la cadena de conexión). APROBADA en
pasada 2 (`progress/review_F-136.md`; la 1 pidió el patrón `--yaml` en el `check-pg` puntual
y que la §4 del runbook no leyera un secreto que no crea). Spec aprobada con D1-D14
recomendadas; D13 ampliada a diccionario v50 a petición de `mcp-bbdd`.

Hecho: login `mcp_sigrid_dm_total` en `02_roles.sql` (miembro del estándar y de
`sigrid_dm_restringido_ro` con `INHERIT TRUE, SET FALSE`, `raw` vetado); contraseñas por
`\getenv`, opcionales y nunca en pantalla ni en la línea de órdenes de `psql`;
`apply_grants` veta `raw` al total cada noche y falla si lee algo vetado (total ausente =
aviso); opciones de `psql` delante en `15_provision_db.ps1` y el runbook; runbook §12 con la
rotación y el alta en una sola sesión; diccionario v50 (`R-CONTABILIDAD-RESTRINGIDA` manda a
`contabilidad` por defecto, aviso en las fichas de `contabilidad_restringida`); contrato del
total para la F-008 de `mcp-bbdd` en `azure-apps`.

Verificado: `init.sh` 7.587 passed, cobertura 100 % (60/60), mutación 15/15; script probado en
PostgreSQL 16 real con el `psql.exe` 16.4 de Windows (0 apariciones de la contraseña).

QUEDA (MANUAL): imagen, job y diccionario v50; rotación y alta del total (runbook §12) de día;
`check-pg` puntual (P12); credencial de Power BI; nocturna siguiente; copias muertas (D12).
Fuera: F-008 de `mcp-bbdd` (elegir conexión por oid) y F-087.

## F-037 · La cartera de cobros y pagos (fase 1), con los pagos de personal restringidos · 2026-10-14

Un efecto de `raw.pag`/`raw.cob` por fila en dos esquemas, como la contabilidad:
`tesoreria_restringida.efectos` (completa, solo el rol autorizado y el login total) y
`tesoreria.efectos` (sin pagos de personal: unión de naturaleza, cuenta 465/466/475, tercero
empleado y documento de nómina, con fallo cerrado y guarda que recalcula desde `raw`), más
`efectos_restringidos_mes` (solo recuentos). Estado PREVISTO/REALIZADO/BAJA leído de `est`,
`importe_flujo` con signo, obra solo por el centro (D4-A), `previsto_antiguo` con regla dura
(D11-A). `compras.vencimientos` pasa a vista de la general (mismo contenido, 197.190).
Diccionario v51 (`R-TESORERIA-ESTADO`, `R-TESORERIA-RESTRINGIDA`); permisos en `apply_grants` y
`02_roles.sql`; paso `build_tesoreria` delante de compras.

Verificado: `init.sh` 7.826 passed, cobertura 100 % (136/136), mutación 45/45 (la primera campaña
salió NO VÁLIDA por suspensión del equipo y se repitió); SQL probado por el reviewer en
PostgreSQL 16 local (dos noches, la vista sobrevive, la guarda corta); contraste de solo lectura
en Azure conforme. Review: pasada 1 rechazada solo por evidencia, pasada 2 APROBADO.

QUEDA (MANUAL, con orden del humano): merge, imagen y job, `02_roles.sql`, build, apply-grants,
pruebas negativa/positiva, diccionario v51, nocturna siguiente; lista blanca de `mcp-bbdd`.

## F-138 · Las facturas, albaranes y proformas liquidatorias: las alarmas de Sigrid y su marca · 2026-10-15

Nace del correo de Elena Díaz (Control de Costes) del 14-10: la liquidatoria es una ALARMA de texto
libre (`conala`), no un campo. Ingesta de `conala` (lista explícita de 17 familias, sin empleados)
y `auxala`: 76 tablas. `compras_restringida.documento_alarmas` (completa, tercer esquema
restringido, solo el perfil total) y `compras.documento_alarmas` (sin recursos ni partes, D9), con
guarda de recálculo; `documento_liquidatoria` (marca por precedencia NEGADA > LIQUIDATORIA >
CARTA_LIQUIDACION > DUDOSA > REMITE; memo aparte), `contrato_liquidacion` (facturas terminadas, IVA
que ya no se difiere) y `facturas_tras_liquidacion` (el aviso). Diccionario v52
(`R-COMPRAS-RESTRINGIDA`); `02_roles.sql`, `settings` y `ESQUEMAS_DEL_DATAMART` (16).

Verificado: `init.sh` 8.065 passed, cobertura 100 % (66/66), mutación 17/20 con 3 equivalentes
analizados; el reviewer reprodujo el SQL en PostgreSQL 16 desechable con tres `LC_CTYPE` y 4.003
textos: 0 divergencias entre la regla SQL y el oráculo Python. Review: APROBADO en la pasada 1.

QUEDA (MANUAL, con orden del humano): merge, imagen y job, `02_roles.sql`, ingesta de
`conala`/`auxala`, build, apply-grants, diccionario v52, lista blanca de `mcp-bbdd`
(`compras_restringida`), pruebas por el MCP y la nocturna siguiente.

## F-139 · Que la IA abra el ORIGINAL de los gráficos asociados por el MCP · 2026-10-17

Nace el 14-10 por orden del humano; el 15-10 cambia de objetivo: localizar el documento y entregar
el original, sin convertirlo ni contrastarlo. Límite de responsabilidad decidido en la spec: la
apertura en vivo vive en `mcp-bbdd` (`abrir_adjunto`, por `sigrid-api` `documents/read`); aquí
solo el índice (`compras.documento_adjuntos`, F-090), la regla de permisos por tabla de origen
(también para el índice), `filename_columns`, los ficheros de más de 20 MB, el diccionario v53, el
punto de ARCHITECTURE, la guarda R7 (ninguna librería de lectura de documentos ni de IA en el ETL,
con la excepción nominal de `openpyxl` en `load_excel_aux_step.py`) y el contrato H1-H13 en
`azure-apps/datamart_seg_anual.md` (tope técnico de 64 MB, con aviso por encima de 20 MB).

Verificado: `init.sh` 8.080 passed; review: pasada 1 rechazada por evidencia, pasada 2 APROBADO.
Fusionada el 16-10 (`ff80438`), v53 publicada y MCP reiniciado; bloqueada (R10) hasta que
`mcp-bbdd` desplegó `abrir_adjunto`. El humano lo verificó el 17-10 con Claude (un PDF) y con
ChatGPT: cerrada.

Fuera de F-139: la propuesta del 500 (D6) ya está en `sigrid-api` como su F-010 (`spec_ready`
desde el 16-10); la conversión de documentos es F-142.

> **Entradas añadidas el 2026-10-20** (las pidió el reviewer de F-128: estas cinco features estaban
> `done` sin resumen aquí). Las dos primeras, de agosto, se reconstruyen desde `features.json`.

## F-047 · La base iba por detrás del repositorio: la nocturna no creaba lo que el código declara · 2026-08-28

Detectada el 26-08 por `check-diccionario` (103 fichas contra 102 objetos): faltaba
`cierre.v_pbi_planif_vs_real`. Causa raíz: la nocturna no dejaba de crearla, la DESTRUÍA:
`sql/mart/03_agg_categoria.sql` hace `DROP TABLE … CASCADE` de `mart.fact_seguimiento_categoria`,
de la que cuelga esa vista, y `build-cierre` no estaba en `run-all`. Absorbió el alcance de F-044:
los build de maestros, compras, retenciones y cierre entran en la nocturna (cierre detrás de
`mart`) y registran paso en `_meta.etl_runs`; `check-declarados` hace salir la nocturna con código
1 si falta algo que `sql/**` declara (trinquete en `config/objetos_pendientes.yaml`).

Verificado: review APROBADO en la pasada 3; imagen `r20260828-1942`, los cuatro build y
`apply-grants` lanzados a mano (37 min), `check-declarados` 103/103, `check-diccionario` en
biyección 103 = 103 y diccionario v10 publicado DESPUÉS de los build.

## F-044 · Los cuatro build entran en la carga nocturna · 2026-08-30

Decidida por el humano el 22-08 (los esquemas cierre, compras, maestro y retenciones podían ir
arbitrariamente por detrás de `raw`/`stg`). El código lo entregó F-047. Aquí quedaban dos
mediciones de la nocturna real: 3 h 45 terminando a las 07:45 hora local (aceptado por el humano
el 30-08) y el pico de disco, 89,25 % sobre 32 GB a las 03:00 UTC, que motivó ampliar a 64 GB.

## F-141 · El perfil RESTRINGIDO del datamart, para administrativos · 2026-10-18

Tercer perfil de lectura, por debajo del estándar («para administrativos y gente así», humano
16-10). Privilegio por esquema y tabla, sin RLS. Grupo `sigrid_dm_perfil_restringido_ro` y login
`mcp_sigrid_dm_restringido` (contraseña solo en Key Vault); el grupo del estándar pasa a llamarse
`sigrid_dm_autorizado_ro`. No ve `tesoreria`, `personal`, `raw`, las tres `*_restringida`, el
mayor ni los saldos contables. `apply-grants` gana sus comprobaciones (`verificacion_restringido`,
`pertenencias_restringido`, `filtraciones_restringido`, `vigilados_restringido`); diccionario v54;
contrato E1-E8 con `mcp-bbdd` en `azure-apps`. Aviso de nombres: los esquemas `*_restringida` son
los MÁS protegidos y el perfil «restringido» el que MENOS ve.

Verificado: `init.sh` 8.225 passed; review APROBADO en la pasada 2 (la 1, por evidencia: el humano
aceptó 3 mutantes equivalentes). Desplegada el 18-10: imagen `r20261018-0903`, `02_roles.sql` por
el humano, pruebas R31-R33, v54 y MCP reiniciado. T16: la nocturna del 19 dejó `apply_grants` en
SUCCESS con las cuatro verificaciones a `ok`. Lección: tras fusionar, `init.sh` COMPLETO sobre
`main` (un test de versión «+1» puso `main` en rojo).

## F-144 · Si no se indica empresa, es Construcciones Ruesma · 2026-10-18

Regla bloqueante `R-EMPRESA-POR-DEFECTO` (orden del humano): sin empresa en la pregunta, se
filtra `empresa_id = 1` y la respuesta lo dice; excepciones (otra empresa, varias, grupo, UTE).
Nombra objeto a objeto dónde se aplica (25 con `empresa_id`, 12 hechos por `obra_id`) y, en los
que no tienen ni lo uno ni lo otro, obliga a avisar de que la cifra mezcla empresas.
`sdd=false`. Review APROBADO en la pasada 2 (la 1: afirmaba `empresa_id` en esquemas enteros).
v55 publicada el 18-10 desde el puesto, SIN imagen nueva: la nocturna del 19 republicó la v54 de
la imagen encima. Vuelve a estar publicada desde la v56 de F-128.

## F-128 · La cabecera entera de factura y albarán · 2026-10-19

Nace de los correos de Juan Romero (Dir. Administración). D1-A, D2-B, D3-A, D4-B, D5-A (humano
17-10). `compras.facturas` y `compras.albaranes` publican AL FINAL los importes de cabecera (bruto,
neto, base, IVA, total, retenciones fiscal y de garantía, total a pagar) y las columnas útiles de
`dcf`/`dca`, con inventario de las 145 + 145 en `etl_sigrid/domain/cabecera_compra.py`; nuevas
`compras.factura_recargos` y `albaran_recargos`, `retenciones.retencion_factura` y
`retenciones.v_cuadre_factura_obra` (cuadre de la retención por factura contra la contabilidad), y
la cuenta bancaria del proveedor solo en `compras_restringida.documento_cuenta_bancaria` (D4-B).
Diccionario v56. `cocide` pasa a F-143.

Verificado: `init.sh` 8.438 passed, cobertura 100 % (66/66); mutación 20/20. Review: pasada 1
rechazada (dos frases de `R-EMPRESA-POR-DEFECTO` afirmaban de más y el informe de mutación medía la
base sobre otra suite), pasada 2 APROBADO. Desplegada el 19-10: imagen `r20261019-0856`, build y
`apply-grants` (el humano: el clasificador lo bloqueó al líder), recuentos = `raw`, 0 facturas
descuadradas, 35.467 cuentas bancarias que el estándar y el restringido no leen, v56 y MCP
reiniciado. Queda R36 (dos preguntas por el conector, humano).

## F-147 · Presupuesto del contexto del MCP · 2026-10-23

Pedida por el humano el 22-10 por el consumo de tokens: `contexto_bbdd()` servía ~86.000
caracteres en cada conversación. Revisión regla a regla (`specs/F-147-.../revision_reglas.md`):
de 27 a 21 reglas en el YAML y 20 publicadas (cuatro de perfiles fundidas en `R-PERFILES`, tres
en `R-COMPRAS-LINEA`, `R-COSTE-CONSULTA` retirada, `R-SIGRID-CON` fuera del MCP;
`R-OBRA-ACTIVA` con la obra viva de la ventana de F-025). `_meta.diccionario_reglas` publica
`resumen` (≤ 250, CHECK) y `entrega` (`resumen`/`entera`, CHECK), contrato pactado con
`mcp-bbdd`; detalle de las reglas a las fichas; puerta `presupuesto_contexto` con trinquete
(`PRESUPUESTO_MAX` = 29.504, medida de lo que servirá el MCP con su F-029). Diccionario v59.

Verificado: `init.sh` 8.619 passed, cobertura 100 %; mutación 19/20 con el superviviente cazado.
Review: pasada 1 rechazada (MANUAL sin reinicio del MCP ni vuelta atrás, R11), pasada 2 APROBADO.
Desplegada el 23-10: imagen `r20261023-1016`, v59 y MCP reiniciado; servido 88.666 → 61.345
caracteres (−31 %); el resto, con la F-029 de `mcp-bbdd`.

## F-148 · Robustez de la nocturna · 2026-10-24

Diagnóstico (solo lectura, `progress/explore_F-148_corte.md`): el «connection timeout expired» de
las 00:0x era una apertura de conexión de la ingesta que se colgaba 130 s (el `connect_timeout` por
defecto de psycopg 3), sin reintento; el servidor estaba sano. La ingesta abría una conexión por
página (~2.800 en `obrparpre`). Arreglo (enfoque 1+2+3+4 del humano, D1-D7 según la propuesta):
`connect_timeout` 15 s, keepalives y `tcp_user_timeout` 60 s, reintento 2/4/8 s solo ante
transitorios (nunca contraseña, `pg_hba.conf` ni `permission denied for database`); una conexión
por tabla con COPY y COMMIT por página y reintento idempotente de la página; `ingest_pagina` con
`http_s`/`pg_connect_s`/`copy_s`; el reintento del job adopta su lote y omite lo terminado (y rehace
retenciones si rehace `stg` o `mart`); permisos completos tras cada uno de los diez build.

Rigor `critico`. Verificado: `init.sh` 8.798 passed, cobertura 100 %; mutación entera 92/92 y del
delta 20/20, reverificadas en serie. Review: pasada 1 rechazada (R4 sin SQLSTATE al abrir,
`azure-apps` y despliegue MANUAL incompletos), pasada 2 APROBADO. Merge `8ed8cf5`; desplegada el
24-10 (imagen `r20261024-1837`, v60, MCP reiniciado). Cerrada por orden del humano con R31 (7
noches seguidas sin corte, desde la del 25-10) como verificación MANUAL pendiente.
**R31 cerrada el 2026-11-09 (líder), cumplida en sustancia**: 16 noches seguidas (25-10 a 09-11)
con 0 FAILED en `ingest_raw%`, ningún paso de ingesta repetido, `pg_connect_s` máx 0,081 s y 0
huecos de más de 100 s en conexión o `copy_s`. Los cuatro huecos de `http_s` (~134 s: 25-10, 04-11,
06-11 y 07-11) son de `sigrid-api` y no rompen la racha (D6). Al pie de la letra, R31 a (una
réplica) se cumplió 6 noches seguidas (25 a 30-10): el 31-10, 04-11, 05-11, 07-11 y 08-11 hubo
segunda réplica, siempre por un fallo de build posterior a la ingesta (`build_compras` el 31-10,
`build_tesoreria` R50 los demás, ya corregido por F-159), y la reanudación de F-148 no repitió la
ingesta. Ninguna noche se cortó la conexión.

## F-149 · El MCP no cita reglas que no se publican · 2026-10-25

Pedida por el humano el 24-10. Tras F-147 `R-SIGRID-CON` es `fuera_mcp`, pero el bloque
`identidad_sigrid` y dos columnas de `compras` la seguían citando. Se reescriben los tres textos y
un test impide que lo que llega al MCP (bloques de contexto, fichas y columnas publicadas, reglas
publicadas) cite un código `fuera_mcp` o inexistente; recorre las cadenas decodificadas, no el JSON
serializado (review 1: un código tras `
` o tabulador escapaba). Diccionario v61. `sdd=false`.
Review: pasada 1 rechazada, pasada 2 APROBADO. Desplegada el 25-10: imagen `r20261025-0927`, v61 y
MCP reiniciado.

## F-140 · Los ingredientes de la proyección de caja · 2026-10-26

Pedida por el humano: pasar el devengo de la obra (cobros y pagos) a caja con hipótesis que la IA
declara en vivo, con defecto y valor por obra, descontando por partida lo ejecutado desde la
versión cuatrimestral. El ETL publica los INGREDIENTES, no la caja: plazos de las formas de pago,
condiciones de los contratos de compra y de cliente, devengo pendiente por partida, obra-mes y
corte (con la frontera con la cartera), las 23 hipótesis de `config/hipotesis_caja.yaml` y su
valor por obra, la cascada `obra_via` de los pagos sin centro y la ingesta de `auxcob`/`auxefc`
(78 tablas). Regla `R-CAJA-HIPOTESIS`; diccionario v62. Rigor `estandar`. Review: pasada 1
rechazada (papeleo y P1: 23 hipótesis por obra), pasada 2 APROBADO. Desplegada el 26-10: imagen
`r20261026-2111`, `build-tesoreria` 239,7 s, v62 y MCP reiniciado. Siguen F-150 (receta,
coeficiente de venta, repartos en varios meses) y F-151 (función de caja).

## F-150 — La receta de la caja (fase 1) · 2026-11-01

Rama `feature/F-150-receta-caja`. Seis pasadas de review, APROBADO en la 7
(`progress/review_F-150.md`); spec `progress/spec_F-150.md` (§1-§12), detalle
en `progress/impl_F-150*.md`.

Publica en `tesoreria` la receta ordenada de devengo a caja (ficha de
`tesoreria.hipotesis_caja`, ocho pasos) y sus ingredientes: coeficiente, IVA y
retención del contrato de cada partida, hueco de facturación por obra,
albaranes netos FIFO, saldo de partida con IVA (H28/H29), personal fuera del
coste (N16), resto del coste por contrato de compra
(`tesoreria.devengo_pendiente_contrato_mes`, N17) y el personal en dos tramos
(N18, `tesoreria.reparto_pago_personal`: neto a fin del mes de devengo, IRPF +
SS a fin del siguiente, cuota por empresa de la contabilidad, empresa 1
0,4419). Validado con la contabilidad de Sigrid: H30 (devolución del IVA a +4
meses) y H13 (IVA efectivo ~5,7 %).

Desplegado: imagen r20261101-1219, diccionario v69 (256 objetos), MCP
reiniciado. Medido en Azure el 01-11: personal 5,648 M EUR (neto 3,152, IRPF +
SS 2,496), 0686 noviembre 0,117 + 0,093, saldo de partida IRPF + SS 0,107 en 15
obras. Merge `main` 47218ff, `dev` e5d5d15. FUERA: la función de caja (F-151)
y la caja del coste proporcional (F-154).

## F-155 — Hotfix: ofertas compartidas entre comparativos · 2026-11-01

Rama `feature/F-155-ofertas-compartidas`. APROBADO en la pasada 2
(`progress/review_F-155.md`). La nocturna del 31-10 cayó en `build_compras`
porque el comparativo COM26/0014 reutiliza las 6 ofertas del 0687.0_0037:
`compras.comparativo_ofertas` pasa al grano de la INVITACIÓN
(`invitacion_id`) y se corrigen 08, 09 y 14. Desplegado con la imagen
r20261031-1727 y el diccionario v68; `build-compras` SUCCESS el 31-10;
72.113 invitaciones. Merge `main` c9e4bbe, `dev` 7adb5a0.

## F-153 — Estado de albaranes, proformas y notas · 2026-11-03

Rama `feature/F-153-estado-albaranes`. APROBADO en la pasada 2
(`progress/review_F-153.md`); spec en `specs/F-153-estado-albaranes/`.

`compras.albaranes` publica `estado_id`, `estado_codigo` y `estado`
(`fn_estado_documento(14, con.est)`, toda la familia del tipo 14: albaranes,
proformas y notas) y `compras.v_estado_documentos` incluye el tipo 14 con
`origen_fecha` (PASO / FACTURACION / ALTA / SIN_HISTORIAL / FUERA_DE_PROCESO).

Desplegado: imagen r20261103-1601, diccionario v70 (256 objetos), MCP
reiniciado. Medido en Azure el 03-11: FAC 270.178, CON 37.597, PDT 7.689, COM
412, sin estado 10; con fecha por facturación 235.255 y por alta 7.689, sin
historial 72.942 (hasta F-133). `build-compras` 636 s; la vista entera en
0,48 s; grants 49/49. `check-unicidad` sin colisiones (sigue sin comprobar
`stg.plan_mensual` por timeout, ya conocido). Merge `main` bec363c, `dev`
036206c. FUERA: el historial de pasos de los albaranes (F-133).

## F-156 — Postventa entera · 2026-11-05

Rama `feature/F-156-postventa`. APROBADO en la pasada 2
(`progress/review_F-156.md`); spec en `specs/F-156-postventa/`.

Dos esquemas nuevos: `postventa` (unidades, incidencias, tareas, su histórico
de estados con fecha y login, adjuntos por familia y el coste por obra de
origen, solo facturas, `v_coste_obra`), sin personas y con el texto
enmascarado, y `postventa_restringida` con los datos personales. Cuarto
perfil del MCP, `sigrid_dm_perfil_postventa_ro` / `mcp_sigrid_dm_postventa`:
lo del restringido más `postventa_restringida`; el total también lo ve
(`R-POSTVENTA-RESTRINGIDA`). 13 tablas raw nuevas (raw 93).

Desplegado: imagen r20261105-1111, roles por el runbook §14, diccionario v71
(287 objetos), MCP reiniciado (carga la v71). Medido en Azure el 05-11:
22.180 incidencias, 1.328 unidades, 13.768 tareas; adjuntos INCIDENCIA
10.035, REPARACION 4.445, UNIDAD 830, TAREA 699; coste ligado 2.589.481 EUR
y sin obra 536.651 EUR; estados PASO 19.494, CIERRE_APLICACION 671, ALTA
2.015 (la vista en 0,2 s). `build-postventa` 63 s; `apply-grants` con las
seis verificaciones ok; login postventa: 5 denegadas y 4 leídas;
compras de `rcg` 201.475 → 201.482 tras el `where` nuevo. `check-unicidad`
sin colisiones (sigue sin comprobar `stg.plan_mensual` por timeout).
Merge `main` f3f644c, `dev` 43f7f61. FUERA: el pliego del MCP (`mcp-bbdd`
F-034) y el coste de personal de postventa.

## F-158 — Hotfix: el céntimo negativo en el coste por contrato · 2026-11-06

Rama `feature/F-158-hotfix-devengo-negativo`. APROBADO en la pasada 1
(`progress/review_F-158.md`); spec en `specs/F-158-hotfix-devengo-negativo/`.

Las nocturnas del 04-11 y del 05-11 cayeron en `build_tesoreria` por la guarda
R50: -0,05 EUR en `tesoreria.devengo_pendiente_contrato_mes` (1-0707, 2027-10,
CI sin contrato, partida 392521). El paso 5 repartía pendiente y personal por
separado, cada uno con su resto en el último mes, y con cuota 0,999999 el
personal superaba al pendiente. Ahora el personal va por ACUMULADO sobre el
pendiente ya repartido (`domain/proyeccion_caja.py::repartir_personal` y su
espejo SQL). Fuera (D2): el mes negativo del plan de 1-0702. Corregida de paso
la errata de la ficha de tareas de postventa.

Desplegado: imagen r20261106-0813, `build-tesoreria` SUCCESS en 357 s,
`apply-grants` con las cuatro verificaciones ok, diccionario v72, MCP
reiniciado (carga la v72). Medido en Azure el 06-11: 0 importes negativos,
0 meses con personal mayor que el pendiente, 1-0707 2027-10 CI = 0,35 EUR.
La nocturna del 06-11 (imagen vieja) ya salió en SUCCESS porque ese día el
negativo volvió a compensarse: el defecto era real y seguía latente.
Merge `main` 3d72d06, `dev` dd834a9.

## F-157 — La planificación en el tiempo de la fase 0 · 2026-11-07

Rama `feature/F-157-planificacion-fase0`. APROBADO en la pasada 1
(`progress/review_F-157.md`); spec en `specs/F-157-planificacion-fase0/`.
Petición de Juan Romero (Control de Costes) del 05-11.

`stg.plan_mensual_fase0`: el presupuesto vivo de hoy (fase 0, coste 3 y venta
7) repartido en el tiempo con el `planif` del jefe de obra, desde
`obrfasamb.plafec`; tabla propia porque `mart` publica los ámbitos 3/7 de
`stg.plan_mensual` como la serie de cierres (Coste/Venta Real). Regla de
explosión del master en `stg.fn_explotar_planif` (sin tocar el 08), oráculo
`domain/planif.py`, vista `stg.v_plan_mensual_fase0_cobertura`, sub-paso
`build_plan_mensual_fase0` acotado a las obras de la noche. Sin regla dura
nueva; `mart` sin tocar (D8).

Desplegado: imagen r20261106-1848 (viernes, no sábado: la nocturna del 07-11
reconstruyó entero, `build_stg` 165 min, fin 06:34 UTC), diccionario v73,
MCP reiniciado. Medido el 07-11: 1.265.519 filas en 135 obras, 239 MB,
sub-paso 3,6 min; la 0726 con 1.504/1.546 partidas de coste y 1.438/1.461 de
venta planificadas (el jefe de obra planificó tras la petición), cuadre con
el total ≤ 1,43 EUR por obra. `check-declarados` (290), `check-cierres`
(0 discrepancias) y `check-unicidad` (sin colisiones; `stg.plan_mensual`
sigue sin comprobar por timeout) en verde. R20 (huella de antes y después) no
se midió: no se tomó la huella previa; lo cubre `check-cierres`.
Merge `main` 93fc38c, `dev` aa2b053.

## F-159 — Hotfix 2: el mes negativo del plan amplificado en el reparto · 2026-11-08

Rama `feature/F-159-hotfix-devengo-negativo-2`. APROBADO en la pasada 1
(`progress/review_F-159.md`); spec en `specs/F-159-hotfix-devengo-negativo-2/`.

Las nocturnas del 07-11 y del 08-11 (ya con F-158) cayeron en `build_tesoreria`
por R50: 1-0710, 2026-11, CD sin contrato, -18.791.769,87 EUR. La nueva V13 de
1-0710 («PLANIFICACION CUATRIMESTRAL OCT-26», creada el 06-11) trae en la
partida 404326 un 0 intermedio (estorno legítimo): tras el cierre, -1.079,94 en
noviembre y +1.080,00 en diciembre. El paso 5 repartía con pesos CON SIGNO y
total 0,06: amplificaba x18.000. Ahora el perfil es la ENVOLVENTE NETA
(`W'(m) = max(0, min_{k>=m} W(k))`) y el reparto va por ACUMULADO: cada mes en
[0, p] y suma exacta, en coste y en venta (la venta no tenía R50). Cierra
también el borde del último mes (observación 3 de la review de F-158). Guarda
nueva en el paso 5 con obra, partida y mes, y R50 nombra su primera fila.

Desplegado: imagen r20261108-0945, `build-tesoreria` SUCCESS en 308 s,
`apply-grants` con las cuatro verificaciones ok, diccionario v74, MCP
reiniciado (carga la v74). Medido en Azure el 08-11: 0 importes negativos en
el coste por contrato y en la obra-mes (coste y venta), 0 meses con personal
mayor que el pendiente; 1-0710 por mes entre 144.728,18 y 1.605.544,59 EUR de
coste (pendiente 5,42 M) y entre 135.477,47 y 1.021.781,17 de venta (4,51 M).
La reproducción previa en solo lectura (paso 0 bis) no se hizo: el propio
`build-tesoreria` era la prueba, sin riesgo (un fallo deja `tesoreria` como
estaba). Merge `main` 0ea9d38, `dev` 2a15b31.

## F-040 — Ventas, fase 1: clientes, facturas, certificaciones y cobro · 2026-11-11

Rama `feature/F-040-ingresos`. Spec en `specs/F-040-ingresos/` (R1-R34). Rigor `critico`.
APROBADO en la pasada 3 (`progress/review_F-040.md`).
- **Pasada 1:** CHANGES_REQUESTED por H1-H3.
- **Pasada 2:** aprobada tras corregir H1-H3 y la base roja B1-B9, sin relajar ningún test.
- **Ciclo 2:** H2 a y b, que el humano aprobó el 2026-11-10.

**Qué publica.** `build_ventas` es el paso 17 de `run-all` y construye dos esquemas:
- `ventas`, que leen el estándar y el total: clientes, facturas con sus líneas y recargos, certificaciones con los suyos, el enlace certificación → factura, `cobertura_enlace` (cuatro eslabones) y tres vistas de seguimiento hasta el cobro.
- `ventas_restringida`, solo para el total: `clientes_contacto`, `factura_cabecera` y `factura_lineas_persona`.

Además entran siete tablas de `raw` (`cli`, `cer`, `cerpro`, `cerrec`, `cerprodes`, `dvfpro`, `dvfrec`) y `dvf` pasa a 35 columnas.

**Privacidad** (decisiones del humano):
- El CIF de una persona jurídica es público.
- El NIF de una persona física, el código de cliente con forma de NIF y el texto de sus líneas van solo a la restringida.
- El prefijo de país de dos letras se quita solo si lo que queda es un NIF de persona.
- Una factura cuyo cliente no está en `raw.cli` se trata como de persona física.

**Verificado:**
- Puerta del líder con `.env` sobre `fcfd86f`: `init.sh` exit 0, 11.077 passed.
- Sandbox SQL: 2.352 passed. Cobertura de las líneas cambiadas: 100 % (160/160).
- Mutación: 61 mutantes, 58 muertos y 3 supervivientes de log en `build_ventas_step.py`, aceptados por escrito por el humano (`progress/mutacion_F-040.md`).

**Despliegue en Azure el 2026-11-10** (pasos 0-8 de design § 9, comprobados por el líder con lecturas):
- Imagen `r20261110-1310`. La de vuelta atrás es `r20261108-0945`.
- `02_roles.sql` y `apply-grants` con sus cuatro verificaciones ok. Permisos por login: el estándar lee `ventas` y no la restringida; el total lee las dos; el restringido y el de postventa no leen ninguna.
- Cifras: 15.737 facturas, 6.312 certificaciones y 1.210 clientes (572 personas físicas). `retenciones.movimientos` CLIENTE queda idéntico al de la víspera (R34).
- Diccionario v75.

**Primera nocturna** (`20261111T000022Z-b97406`): 166 pasos sin fallos. `build_ventas` 5,8 s; las ocho tablas ingeridas, entre 0,4 y 2,3 s cada una.

**Fuera, pendiente:**
- `mcp-bbdd`: la lista blanca va en su F-034 (pliego `specs/F-040-ingresos/pliego_mcp_bbdd.md`; aviso enviado a la sesión `mcp`).
- Observaciones O1, O3, O4 y O5 del reviewer, que decide el humano.
- `CLASES_GARANTIA` sigue provisional (D4), a la espera de Control de Costes.

## F-162 — Todas las fichas de obra, cada una con su empresa, y la ficha por defecto · `done` (2026-11-12)

Rama `feature/F-162-obra-duplicada-ruesma`. Spec en `specs/F-162-obra-duplicada-ruesma/`. Rigor `estandar`.
Detonante: la 0721 salía con la ficha vacía de PORSAN (empresa 28) en lugar de la de Ruesma (`progress/explore_0721_obra_duplicada.md`).

**Qué cambia.** `stg.obras` deja de elegir una ficha por código: lleva TODAS (de 585 a 635), con `empresa_id`, `clave_obra` y `es_por_defecto`.
- Criterio de `es_por_defecto`: Ruesma primero; si no, deciden los datos (líneas de `obrparpre`, `tiemod`, `ide`), sin `conext` 15. Vive en `etl_sigrid/domain/ficha_obra.py` y en `03_obras.sql`.
- Lo publican `maestro.obras`, `mart.v_pbi_dim_obra` (con `obra_label` = `clave_obra · nombre`) y `cierre.v_pbi_cierre_cabecera`. Los seis `inspect-*` y `find-obra` aceptan la clave o el código.
- Decisiones del humano (PARADA 1, «ok a d1 a d5»):
  - D1: un solo criterio en todas las fichas.
  - D2: `conext` 15 queda fuera.
  - D3: Power BI sin filtro.
  - D4: los agregados sin empresa usan `empresa_id = 1`.
  - D5: la empresa no va a los hechos.
- Diccionario v76 (R-EMPRESA-POR-DEFECTO).

**Verificado:**
- Review APPROVED (`progress/review_F-162.md`), y también el delta `2c02911`.
- Puerta en verde: 11.179 passed sobre `fd4439d`; 11.209 passed sobre `911657c`.
- Mutación: 20/20 muertos (`progress/mutacion_F-162.md`). El `EXPLAIN` da 9 ms (+0 s).

**Despliegue (2026-11-12):**
- Job puntual `t3ux7xk` con la imagen `r20261112-0941`. Huellas: `cierre` OK y `mart` cambia solo en 0252, 0517, 0606 y 0721. Tesorería de control 0 y `check-unicidad` 0.
- Destapó la 0517 sin `tex` en su master, que vuelve a las excepciones de cobertura solo para 8 y 11 (F-117).
- Imagen final `r20261112-1745`; la de vuelta atrás es `r20261112-0941`.

**Cierre:** decisión del humano el 2026-11-12, sin esperar a la nocturna del 13. Esa nocturna queda como vigilancia en `current.md`. **F-053** se cierra con ella, absorbida.

**Fuera, pendiente:** Power BI (D3), del humano. La 0721 sigue sin master hasta F-161 porque no tiene `planif`.

## F-161 — Versiones del máster sin planificación temporal: catálogo completo, coste por partida e importe frente a temporal · `done` (2026-11-14)

**Qué cambia.** Incidencia de Control de Costes (2026-11-10): la v24 de coste de la 0698 (2.107.662,97 €) no salía en el catálogo porque no trae `planif`.
- `stg.master_versiones` (catálogo COMPLETO, con `reparto` NINGUNO/COMPLETO/PARCIAL) y `stg.v_master_lineas` (marca por línea).
- `mart/01b_master_versiones.sql`: un solo catálogo `mart.master_versiones_tipadas`, `mart.v_master_version_partida` (coste de cualquier versión por partida) y `mart.master_importe_mensual` (último cierre de importe al lado de la temporal, sin sumar ni reescalar).
- La parte temporal NO cambia (D4 del humano): `02`, `06` y `retenciones/05_fin_obra` filtran `tiene_reparto`.
- Decisiones: D1-D4 del humano (2026-11-11); D5-D14 en (a) y D10 también (b), aprobadas el 2026-11-13. Diccionario v77.

**Verificado:**
- Review: pasada 1 CHANGES_REQUESTED (la sandbox no tenía una Cuatrimestral sin reparto); pasada 2 APPROVED (`2ebe20f`).
- Puerta con `.env` en `2ebe20f`: 13.220 passed, cobertura 100 % (59/59).
- Mutación informativa (`progress/mutacion_F-161.md`): 20 mutantes, 16 muertos; supervivientes :94 y :104 equivalentes, :88 y :97 huecos de test sin matar.

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, commit `d6bb377`.

**Fuera, pendiente:** despliegue (design §8, en `current.md`), O1 (`05_fin_obra:162`, 0 casos), los dos huecos de test, la obra 1338614 fuera de `stg.obras` y las 61 líneas de la 0698 v23 con `planif` que no dan mes.

## F-163 — La reconstrucción completa solo en las noches del fin de semana y techo del job de 14 h · `done` (2026-11-16)

**Qué cambia.** La nocturna del domingo 2026-11-15 (completa) se cortó por `DeadlineExceeded` a las 7 h. Criterio del humano: completas solo el fin de semana, techo 14 h.
- `toca_reconstruccion_completa`: el sábado; el domingo solo si la del sábado no quedó registrada; de lunes a viernes nunca (aunque pasen 7+ días); sin ninguna registrada, esa noche (D1 (a), D2 (a)).
- `DIAS_MAXIMOS_SIN_COMPLETA` (7) queda solo como umbral de la alerta de `check-ventana`.
- `PG_VENTANA_DIA_COMPLETA` pasa a ser el ÚLTIMO día de la ventana (la completa va la víspera); el job no la fija y rige el defecto 6.
- `replicaTimeoutSeconds` 25.200 -> 50.400 (`infra/env/dev.json`) y `VENTANA_REANUDACION` 8 h -> 15 h.
- El `detalle` publicado de la completa ya no nombra un día. Diccionario v78 (solo texto).

**Verificado:**
- Review: pasada 1 CHANGES_REQUESTED (detalle «(domingo)» publicado, restos de domingo, marca SIN DESPLEGAR); pasada 2 APPROVED con `ARNES_SIN_CACHE=1` sobre `f75357d`: 13.255 passed, cobertura 100 % (18/18).
- Mutación informativa (`progress/mutacion_F-163.md`): 11 mutantes, 10 muertos, 1 superviviente (`ventana.py:660`, completa forzada un viernes y sábado fallido), 0 timeouts.

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, commits `006b293` y `0511029` (subidos por el humano el 2026-11-15).

**Fuera, pendiente:** despliegue (en `current.md`), O1 (`ventanaActiva` de `dev.json` frente al job vivo), el superviviente de mutación, la nocturna fallida del 2026-11-07.

## F-164 — Los partes firmados de postventa van siempre a la familia restringida · `done` (2026-11-17)

**Qué cambia.** `postventa.documento_adjuntos.familia` pasa a REPARACION para todo fichero que es un parte firmado (con el DNI manuscrito del cliente), cuelgue de donde cuelgue en Sigrid; `mcp-bbdd` decide por familia y no cambia.
- La regla vive en `etl_sigrid/domain/postventa.py` (`familia_publicada`, señales en el nombre, la descripción y la clase de gráfico) y el `CASE` de `06_adjuntos.sql` es el del dominio, con un test que lo compara entero.
- Columna nueva `familia_documento`: la familia del documento del que cuelga, la de antes. Diccionario v79.

**Verificado:**
- Review: pasada 1 RECHAZADO (H1-H4), pasada 2 APROBADO y pasada de evidencias APROBADO.
- Puerta del líder en verde sobre `99d7f13`: 13.526 passed, cobertura 24/24. Mutación (rigor crítico): 10/10 muertos, reverificados en serie (`progress/mutacion_F-164.md`).
- Despliegue 2026-11-17 (imagen `r20261117-1556`, v79): 3.349 ficheros a REPARACION, mismo conjunto de 16.116, md5 iguales, R15 = 0.
- Cerrada por decisión del humano sin repetir la puerta del 17-11, que solo cayó en `test_f164_r13` por quitar «SIN DESPLEGAR» de azure-apps (corregido en `2d6bdca`).

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, commits `f61570b` y `bd41a9e` (este, por subir).

**Fuera, pendiente:** T11/R16 (reiniciar `mcp-bbdd` y probar los 4 perfiles; avisar a la sesión `mcp` de DH10 y los 8 huérfanos de 707).

## F-104 — La retención de CLIENTE saneada y conciliada · `done` (2026-11-19)

**Qué cambia.** `retenciones.movimientos` de CLIENTE con el estado de la precedencia de F-094 (BAJA > LIQUIDADA > VIVA, ficha `raw.con` del efecto: el original agrupado en un AGR deja de contar como vivo) y el universo ampliado a los AGR y DIV a cuenta de retención.
- Nuevas: `retenciones.cuentas_cliente`, `saldo_contable_cliente` y `v_cuadre_cliente` (manda la contabilidad); en `ventas`, `retencion_factura` (con `motivo`), `retencion_cuenta` y `v_retencion_cliente`, con guarda R33 si `retenciones` no es de esa noche.
- `movimientos` gana `origen_retencion` y `cuenta_id` al final; PROVEEDOR sin cambios. `entidad_cif` de CLIENTE sigue NULL (D9).
- Diccionario v80: 326 objetos; la retención viva de cliente baja de 21,9 M a 10,5 M en efectos (16,0 M en contabilidad).

**Verificado:**
- Dos bloqueos ajenos antes de empezar (base `main` rezagada; `test_f135` fijaba F-127 en `pending`), resueltos en `dev` y `main`.
- Puerta del implementer en verde sobre `7e7376f`: 13.620 passed. Tests de F-104: 46 estáticos y 12 de sandbox PG16.
- Review principal APPROVED (pasada 1), con cuatro observaciones; la 1 y la 2 hechas en `e51e692` (tests del diccionario y del CLI).
- Mutación informativa manual sobre el SQL: 13 mutantes, 13 muertos.

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, commit `4621627` (por subir).

**Fuera, pendiente:** T11 MANUAL (build, cuadres R20/R21/R37, permisos R35, publicar v80 con la imagen del job y reiniciar `mcp-bbdd`); observaciones 3 y 4 del review, decisión del humano.

## F-127 — El mayor analítico, con lo de personal en el esquema restringido · `done` (2026-11-22)

**Qué cambia.** Cinco tablas nuevas en `build_contabilidad`.
- `contabilidad_restringida.mayor_analitico` y `.saldos_cuenta_analitica_mes`: el analítico entero (`raw.apa`).
- `contabilidad.mayor_analitico` y `.saldos_cuenta_analitica_mes`: sin lo restringido. `contabilidad.apuntes_analiticos_restringidos_mes`: solo recuentos.
- Restringido: toda cuenta del centro `CP` (D9, c1), los asientos de personal y, con D7-b, las cuentas antiguas de los centros de CP con abono analítico, enteras (5.857 filas).
- Guarda de cuatro comprobaciones en `10_mayor_analitico_general.sql`. El oráculo está en `etl_sigrid/domain/restriccion_personal.py`.
- Diccionario v81 (cinco fichas). El tope de contexto de F-147 sube de 37.914 a 38.519.

**Verificado:**
- Review: pasada 1 CHANGES_REQUESTED (3 cuentas CP visibles, resuelto con D9). Pasada 2 CHANGES_REQUESTED por la puerta (`test_f104_r18` fijaba la v80 con `==`), y APPROVED en `b45f5ac`.
- Puerta del líder en verde sobre `48849e9`: 13.852 passed, cobertura 48/48.
- Azure (solo lectura, 2026-11-21): 722.704 filas, 181.804 restringidas y 540.900 visibles; residuo 0 en seis criterios.
- Mutación (rigor crítico, `progress/mutacion_F-127.md`): 19/19 muertos, reverificados en serie. Evidencias APPROVED (`33da7eb`).
- De los 11 no evaluados, 3 vivos (249, 265 y 283): equivalentes, solo difieren con el 0 que el SQL convierte en NULL.

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, commits `70a039a` y `7586308` (ya subidos).

**Fuera, pendiente:** pasos MANUAL T12-T16 (en `current.md`), F-167 (descripciones de CP con nombre en `maestro.cuentas_analiticas`) y la observación a F-061 (partes en CER sin asiento).

## F-168 — El texto largo de la partida y del flujo de obra · `done` (2026-11-24)

**Qué cambia.** Petición de Control de Costes (2026-11-23), prioridad máxima.
- Ingesta: `tex` de `obrparpar`, `dncpro`, `dcopro`, `ctrpro`, `dcapro` y `dcfpro`, recortado en origen a 16.000 caracteres (clave `recortar_columnas` del YAML).
- `stg/11_texto_largo.sql`: limpieza e identidad (`md5`) únicas para todo el datamart. `stg.partida_texto`: el texto vigente de la partida, uno para todos los ámbitos y sin historia (D9).
- `compras.linea_texto` + `compras.textos` + `compras.v_linea_texto`: el texto de planificación, oferta, contrato, albarán y factura por (`tipo_linea`, `linea_id`), con las igualdades frente a la partida y a la planificación. El memo de ofertas (12) y comparativos (46) en `compras.documento_texto`.
- `descompuestos`: campo 9 del `des` como `texto_id` en `lineas` y catálogo `descompuestos.textos` (una foto por versión del master); sigue incremental y el sello incluye `stg/11`.
- Diccionario v82 (339 objetos, 2.948 columnas, 170 de consumo). `PRESUPUESTO_MAX` de F-147 de 38.519 a 38.739, aceptado por el humano frente a R25.

**Verificado:**
- Review: pasada 1 CHANGES_REQUESTED (test de R17, MANUAL con comandos, T9), APPROVED en `a524811` (`progress/review_F-168.md`).
- Sandbox contra un PostgreSQL 16 desechable del puesto: 14/14, más `03_lineas_master.sql` y la migración desde el esquema actual.
- Puerta del líder en verde sobre `a524811`: 14.016 passed, cobertura 53/53 (con `main` llevado a `dev`, OK del humano).
- Mutación: no pasada (rigor estándar, informativa).

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, commit `2f4d08c` (por subir).

**Fuera, pendiente:** pasos MANUAL T13-T16 (en `current.md`); historia del texto (D9), pedidos (D8) y `tex` de cabeceras, fuera de alcance. Riesgo de la primera noche: si cae un sub-paso anterior de `build_stg`, caen `compras/16` y `build_descompuestos`.

---

## F-171 — Rol ADMINISTRATIVO del MCP por permisos de columna · 2026-11-28

Rama `feature/F-171-rol-administrativo-partes`, `critico`. Spec aprobada el 2026-11-26. OK del humano a la PARADA 2 el 2026-11-28; integrada en `main`.

**Qué cambió:** perfil administrativo = el restringido MÁS las columnas de los partes de `personal` de `COLUMNAS_ADMINISTRATIVO` (sin NIF, DNI ni importes), por permisos de columna y sin estructura nueva; grupo y login propios, verificación de que no ve columnas fuera de la lista, diccionario. Los otros perfiles, intactos (con test).

**Verificado:** puerta del implementer 14.173 passed (exit 0, `4df5263`); cobertura 115/115; mutación 42/42 muertos, en serie. Review: pasada 1 CHANGES_REQUESTED, pasadas 2 y 3 APPROVED. C1 por la vía de la pasada 2: la puerta del reviewer cayó en `test_f059_r9` (reloj, máquina cargada) y la suite entera la vio en verde en tramos; aceptado por el humano.

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, `dd00759` (subido).

**Fuera, pendiente:** T12 MANUAL (despliegue en Azure); lado `mcp-bbdd` (lista de oid del perfil); O1 (texto de `R-PERFILES`); propuestas a `arnes-base` (`test_f059_r9` y criterio de C1 ante un rojo ajeno).

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-11-27 · F-171 `human_review` · review de evidencias (pasada 3) APROBADA

- Informe: `progress/review_F-171.md`. Mutación 42/42 muertos (en serie, `--workers 1`), cobertura 115/115.
- C1 por la vía de la pasada 2: la puerta del implementer en verde (14173 passed, exit 0, `4df5263`) y la
  suite vista en verde por el reviewer en tramos; su puerta entera, exit 1 en `test_f059_r9` (reloj, máquina
  cargada). Queda a la vista del humano, que puede pedir una puerta en calma antes del `done`.
- Pendiente: PARADA 2 (OK del humano) y T12 MANUAL.

## 2026-11-26 · F-171 `in_review` · implementer terminado (T1-T11; T12 MANUAL del humano)

- Informe: `progress/impl_F-171.md`. `init.sh` en VERDE (14171 passed, cobertura 115/115). Commits `F-171 T1`-`T11` en la rama; `azure-apps` con su
  commit aparte (`dd00759`, ya en `origin/main`).
- **Desviaciones justificadas** (detalle en el informe):
  1. `02_roles.sql` 5 septies b) NO veta `personal` en la mitad del administrador: medido en un
     PostgreSQL 16 desechable, el administrador no superusuario que hereda de `sigrid_dm_etl`
     registra su `REVOKE` como del DUEÑO y se lleva los permisos de columna recién dados.
     `design.md` §6 suponía que no los tocaba. El veto de `personal` lo hace la mitad del dueño
     (5 septies a), ANTES de las columnas. Lo prueba `tests/test_f171_sandbox.py`.
  2. Recuentos de inventario de F-040, F-136, F-141 y F-156 (contraseñas, `\getenv`, roles,
     «Once roles», «Cinco perfiles») suben con un comentario `# + F-171`, como hizo F-156;
     y F-135 pasa a esperar `has_any_column_privilege` (R12). Ningún comportamiento cambia (R13).
  3. `R-PERFILES` se reescribe más corta para caber en el presupuesto de F-147 (38.738 ≤ 38.739)
     y en la cota de 1.000 caracteres de regla + motivo: sale la frase del ESTANDAR («el consumo
     salvo `raw`»), que se deduce del orden.
- **Pasada 1 del reviewer: CHANGES_REQUESTED** (`progress/review_F-171.md`). Corregido: H1 (test
  de orden de R8, con su RED), T12 con comandos (abajo) y el SHA de `azure-apps` ya en `origin/main`.
- **T12 · MANUAL, pendiente** (R21). Detalle: `tasks.md` §T12, pasos 1-8, y runbook §16. Las
  escrituras en Azure las lanza el HUMANO; el líder solo lee (`main._get_pg()` con
  `_bootstrap_done = True`) y hace los merges. `<PY>` = `PYTHONPATH=. .venv/Scripts/python.exe`.
  1. **Líder, solo lectura, tras la nocturna**: la huella ANTES de `mcp_sigrid_dm_ro`,
     `mcp_sigrid_dm_total`, `mcp_sigrid_dm_restringido` y `mcp_sigrid_dm_postventa`:
     `SELECT r, n.nspname||'.'||c.relname, has_any_column_privilege(r, c.oid, 'SELECT') FROM
     pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, unnest(ARRAY['mcp_sigrid_dm_ro',
     'mcp_sigrid_dm_total','mcp_sigrid_dm_restringido','mcp_sigrid_dm_postventa']) r WHERE
     c.relkind IN ('r','v','m','p','f') AND n.nspname NOT LIKE 'pg\_%' ORDER BY 1, 2`, a un CSV
     en el scratchpad.
  2. **Líder**: el merge a `dev` (y a `main`, preguntando antes). **Humano**:
     `.\infra\70_build_image.ps1`, `.\infra\85_update_job.ps1 -Tag <nuevo>` y `az containerapp job
     show` para comprobar la imagen del job.
  3. **Humano**, runbook §16 P2-P4: crear el secreto `pg-password-administrativo` en
     `kv-mcp-bbdd-dev`, exportarlo a `$env:ADMINISTRATIVO_PWD`, lanzar `psql -X -v ON_ERROR_STOP=1
     -f $roles $dsn` y después `Remove-Item Env:ADMINISTRATIVO_PWD`. Esperado:
     «mcp_sigrid_dm_administrativo: contraseña fijada» y el punto 6 como en R15.
  4. **Humano**: `<PY> main.py apply-grants`, en SUCCESS, con `verificacion_administrativo`,
     `columnas_administrativo` y `pertenencias_administrativo` a `ok` y el resto de claves `ok`.
  5. **Humano**, runbook §16 P5, con el login administrativo. Los `$si` deben dar fila y los `$no`,
     «permission denied»: NIF, DNI, `importe`, `precio`, `SELECT *`, `postventa_restringida`,
     `compras_restringida`, `tesoreria` y `personal.recursos_tipos_hora`.
     `SELECT count(*) FROM compras.vencimientos` sigue funcionando.
  6. **Líder, solo lectura**: la huella DESPUÉS, con la consulta del paso 1, idéntica al CSV.
  7. **Humano**: `<PY> main.py publicar-diccionario` (v84), solo con la imagen nueva desplegada. La
     nocturna siguiente, con `apply_grants` en SUCCESS.
  8. **Líder**: avisar a la sesión de `mcp-bbdd` (F-037, contrato A1-A8; A3: el catálogo con
     `has_any_column_privilege`), que se despliega DESPUÉS de este paso (A8).
- **`push`, del humano**: la rama `feature/F-171-rol-administrativo-partes`. `azure-apps` `dd00759`
  ya está en `origin/main`.

## 2026-11-26 · F-171 `in_progress` · rol administrativo (los partes sin NIF, DNI ni nómina)

- **Spec aprobada por el humano el 2026-11-26**: D2 b (recursos con clase, empresa y externo), D4 b
  (`tipo_hora` y `tipo_hora_id` DENTRO: el administrativo ve el motivo de las ausencias y las horas
  extra), D6 b (`partida_id` DENTRO: el coste de una persona es deducible, aceptado); el resto, a.
  R2, R3 y R15 ajustados por el líder. Lanzado el implementer.

- Spec en `specs/F-171-rol-administrativo-partes/` (spec-author, mediciones en Azure solo lectura,
  solo recuentos). Diez decisiones abiertas (D1-D10, `design.md` §10), escritas con las
  recomendadas. Cruza la frontera: dos roles nuevos en el servidor compartido y un secreto en
  `kv-mcp-bbdd-dev`; contrato A1-A8 con la F-037 de `mcp-bbdd`.

</details>

---

## F-172 — La cuenta contable y la analítica de cada línea de compra · 2026-11-28

Rama `feature/F-172-cuenta-contable-lineas`, `critico` (disparador 3). Pedida por Antonio del Puerto (correo del 2026-11-27). Spec aprobada el 2026-11-27 (D1-D7); OK del humano a la PARADA 2 el 2026-11-28.

**Qué cambió:** `compras.contrato_lineas`, `albaran_lineas`, `factura_lineas` y `fact_compras_linea` publican al final id, código y nombre de la cuenta y de la analítica de la línea; `fact_compras_linea` gana `albaran_linea_id`. Nombres de cuentas restringidas (CR) y analíticas de contrapartida (CP) enmascarados en `compras`; el total los lee abiertos en `contabilidad_restringida.plan_cuentas` y `maestro.cuentas_analiticas`, sin GRANT ni objetos nuevos. Diccionario v85.

**Verificado:** puerta del reviewer exit 0 sobre `d7964ca` (14.341 passed, 2.596 skipped); cobertura N/A (sin Python de producción); mutación por tabla MANUAL 86/86 muertos, 14 reproducidas; en Azure (solo lectura) mismas filas y máscaras completas (CR 139 + 1.678; CP 3.159 + 36.180 + 5).

**Ecosistema:** `azure-apps/datamart_seg_anual.md`, `b4ed309`.

**Fuera, pendiente:** T9 y T10 MANUAL; F-167 (máscara de `maestro.cuentas_analiticas`, D7); `compras.vencimientos.cuenta_contable_nombre` sin máscara (0 filas CR hoy).

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-11-28 · F-172 `human_review` · review principal y de evidencias APROBADAS

- `progress/review_F-172.md`: pasada 1 APPROVED (`3f2cb2d`), pasada 2 de evidencias APPROVED (`c5a1046`). Tabla MANUAL de mutación 86/86 muertos (`progress/mutacion_F-172.md`), 14 filas reproducidas por el reviewer. Puerta del reviewer exit 0 sobre `d7964ca` (14341 passed, 2596 skipped).
- Pendiente: PARADA 2 (OK del humano), T9 y T10 MANUAL (comandos abajo), diccionario v85 y reinicio de `mcp-bbdd`.

## 2026-11-28 · F-172 implementada · `in_review` (rigor `critico`) · informe `progress/impl_F-172.md`

- **Hecho** (rama `feature/F-172-cuenta-contable-lineas`, T1-T8 y T11): seis columnas al final de
  `compras.contrato_lineas`, `albaran_lineas` y `factura_lineas` (`01_documentos.sql`, con la
  temporal `_f172_cuentas_cp` y las máscaras CR y CP) y siete en `fact_compras_linea`
  (`02_fact_linea.sql`); fichas, ARCHITECTURE, mapa de `CLAUDE.md` y `azure-apps` (commit aparte,
  sin push).
- **Diccionario v85 (en la rama, SIN PUBLICAR): 339 objetos, 2973 columnas y 170 de consumo**
  (v84 + las seis columnas en cuatro tablas y `fact_compras_linea.albaran_linea_id`).
- **Desviaciones** (justificadas en el informe): alias `ana` y no `caa` para la analítica de la
  línea (`caa` ya es `raw.caa` dentro de la temporal y el guardián de nulos de F-006 lo tomaba por
  un alias crudo); hash de `01_documentos.sql` recalculado en `tests/test_f073_sql.py` (R23 de
  F-073, como F-128 y F-153); la unión al gasto desde `fact_compras_linea` se documenta con
  `tipo_doc` ALBARAN, PROFORMA o NOTA (la rama de albarán no es solo 'ALBARAN').
- **T9 · MANUAL (humano)**, tras la nocturna con la imagen nueva (un `build-compras` suelto tira por
  `CASCADE` `postventa.v_coste_obra` hasta el siguiente `build-postventa` y exige `apply-grants`):
  1. Filas: `compras.contrato_lineas`, `albaran_lineas` y `factura_lineas` = las de `raw.ctrpro`,
     `raw.dcapro` y `raw.dcfpro` con cabecera (`EXISTS` en `raw.ctr`/`dca`/`dcf`), y
     `fact_compras_linea` = la suma de las tres ramas.
  2. `SELECT count(*) FROM compras.factura_lineas WHERE codigo_cuenta_linea ~ '^(640|641|642|643|644|645|649|465|466|476|460|461|544|4753)' AND nombre_cuenta_linea IS DISTINCT FROM '(cuenta restringida)'` = 0.
  3. Con TODAS las CP (891 el 2026-11-28; `mayor_analitico.es_contrapartida_recurso` solo ve las
     que tienen movimiento y deja fuera 42), recalculadas desde `raw` con la CTE `cp` de F-127:
     `WITH cp_recurso AS (SELECT DISTINCT r.caaconide AS cuenta_analitica_id FROM raw.res r WHERE r.caaconide <> 0), centros_cp AS (SELECT DISTINCT caa.cenide AS centro_coste_id FROM raw.caa caa JOIN cp_recurso c ON c.cuenta_analitica_id = caa.ide WHERE caa.cenide <> 0), centro_cp AS (SELECT n.ide AS centro_coste_id FROM raw.cen n JOIN raw.con ccp ON ccp.ide = n.ide WHERE ccp.cod = 'CP'), cp AS (SELECT c.cuenta_analitica_id FROM cp_recurso c UNION SELECT a.cueide FROM raw.apa a JOIN raw.con asi ON asi.ide = a.conide JOIN raw.caa caa ON caa.ide = a.cueide JOIN centros_cp cc ON cc.centro_coste_id = caa.cenide WHERE asi.tip = 32 AND COALESCE(a.hab, 0) <> 0 UNION SELECT caa.ide FROM raw.caa caa JOIN centro_cp k ON k.centro_coste_id = caa.cenide) SELECT (SELECT count(*) FROM cp), count(*) FROM compras.factura_lineas l JOIN cp ON cp.cuenta_analitica_id = l.cuenta_analitica_linea_id WHERE l.nombre_cuenta_analitica_linea IS DISTINCT FROM '(cuenta restringida)'`
     = (las CP de esa noche, 0).
  4. Los mismos 2 y 3 en `albaran_lineas` y `contrato_lineas`.
- **T10 · MANUAL (humano)**, con el login del perfil restringido del MCP:
  `SELECT count(DISTINCT a.albaran_id), count(*), count(*) FILTER (WHERE LEFT(l.codigo_cuenta_linea, 1) = '6') FROM compras.albaran_lineas l JOIN compras.albaranes a ON a.albaran_id = l.albaran_id WHERE a.estado_codigo IN ('CON','FAC') AND a.fecha_documento BETWEEN DATE '2026-01-01' AND DATE '2026-09-30'`
  ≈ 30.000 / 133.018 / 133.012; con el login total,
  `SELECT p.nombre_cuenta IS NOT NULL FROM compras.factura_lineas l JOIN contabilidad_restringida.plan_cuentas p ON p.cuenta_id = l.cuenta_linea_id WHERE l.nombre_cuenta_linea = '(cuenta restringida)' LIMIT 1`
  = true; después `python main.py check-diccionario`, `python main.py publicar-diccionario` (v85,
  escritura en Azure: la autoriza el humano) y reinicio de `mcp-bbdd`.
- **T12** (campaña de mutación): lanzada el 2026-11-28 con `--workers 1 --timeout 2400`: ALCANCE VACÍO
  (F-172 no cambia Python de producción), 0 mutantes, sin informe `mutacion_F-172.md` (lo omite la
  herramienta a propósito). `bash harness/init.sh` en verde sobre `7ccdbd2` (14339 passed).
  Tras el APPROVED del reviewer principal (`3f2cb2d`): tabla MANUAL `progress/mutacion_F-172.md`,
  **86/86 muertos** (62 en `01_documentos.sql`, 24 en `02_fact_linea.sql`, con los 18 del reviewer).

## 2026-11-27 · Spec de F-172 escrita (cuenta contable de cada línea de albarán y de factura)

- **Spec**: `specs/F-172-cuenta-contable-lineas/` (rama `feature/F-172-cuenta-contable-lineas`,
  desde `main`). F-172 dada de alta en `todo`, prioridad 1 provisional, rigor `critico`,
  `spec_aprobada` 2026-11-27: no se arranca mientras F-171 sea la activa.
- **Origen**: correo de Antonio del Puerto (Director Financiero) del 2026-11-27, ampliado por el
  humano a las líneas de factura. Antonio tiene el perfil restringido, que lee `compras`: las
  columnas le llegan sin tocar permisos.
- **Hallazgo medido** (Azure, solo lectura): la cuenta de la línea de albarán es la de gasto (99,1 %
  grupo 6), pero la de la línea de FACTURA solo lo es en el 21,5 %: la facturada desde un albarán
  lleva la cuenta PUENTE del proveedor (4009/4109/4149) y su gasto está en la línea del albarán.
  1.817 líneas caen en cuentas restringidas de personal (649, 461).
- **Decididas por el humano el 2026-11-27 (D1-D6, literales en `design.md` §9); spec aprobada**:
  nombre de las CR enmascarado para todos menos el total (D1); también la analítica de la línea
  (D2), con las contrapartidas (CP, nombre del trabajador) enmascaradas con el criterio de F-127;
  también contratos (D3); la factura lleva su cuenta y se une al albarán de origen (D4,
  `fact_compras_linea` gana `albaran_linea_id`); nombres `cuenta_linea_*` (D5). El total lee el
  nombre abierto en `contabilidad_restringida.plan_cuentas` y `maestro.cuentas_analiticas`, sin
  objetos ni `GRANT` nuevos.
- **Rigor revisado a `critico`** (D6 pedía revisarlo): disparador 3, datos personales en las CP y
  cambio de lo que ve el perfil restringido. Medido: 39.342 líneas con analítica CP (474 cuentas).
- **Abierta D7 (nueva)**: `maestro.cuentas_analiticas` da hoy el nombre de las CP a todos los
  perfiles (fuga anterior, F-167 `pending`); recomendado subir la prioridad de F-167.
- **Verificaciones MANUAL (humano)** previstas: T9 y T10 de `tasks.md` (recuentos y máscaras tras la
  nocturna, consulta de Antonio con el login restringido y nombre abierto con el total).
- El worktree del spec-author no tiene `.env`: `bash harness/init.sh` completo no se pasó aquí.


</details>

---

## F-173 — Las reglas de Sigrid del datamart en la fuente única `azure-apps/sigrid_conocimiento/` · 2026-12-03

Rama `feature/F-173-conocimiento-sigrid-compartido`, `estandar`, `sdd=false`. Pedida por la sesión de `sigrid-api` (encargo del humano, 2026-12-02): `mcp-sigrid` admite SQL libre de lectura y escritura por perfiles. PARADA 1 aprobada el 2026-12-02; OK del humano a la PARADA 2 el 2026-12-03.

**Qué cambió:** 15 reglas de Sigrid en `config/sigrid_conocimiento/` (una sola fuente); `python main.py generar-conocimiento-sigrid [--comprobar]` escribe `azure-apps/sigrid_conocimiento/datamart_{modelo,presupuesto,compras}.yaml` con nombres de Sigrid y `medido`. La derivación de R-SIGRID-CON pasa a `derivacion_sql.py` (test y generador la comparten); R-SIGRID-CON en nombres de Sigrid. Tests: no divergencia (también desde los worktrees de la campaña), `ver:` de toda la carpeta, cada cifra atada a su origen. Medición de `dbo.log` en `progress/explore_F-173_log.md`. R-ALBARAN-ABSURDO no se lleva (F-150: sus líneas ya no existen). De paso, dos puertas rojas de `main`: recuentos de `current.md` y el test de F-171 que exigía «SIN DESPLEGAR».

**Verificado:** puerta del reviewer exit 0 sobre `591dd88` (14.375 passed, 2.597 skipped; cobertura 94,9 %); `_meta` (reglas, fichas y contexto) idéntico a `main`. Mutación: informativa, no lanzada.

**Ecosistema:** azure-apps `c047520`, `26ddae9`, `a924012`, `0be7161`.

**Fuera, pendiente:** O7 (comparación de cifras por subcadena), O8 (dos matices de texto de `dbo.log`), O9 (12 frases parafraseadas sin vigilar el sentido); el README de `sigrid-api`.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-02 · F-173 `in_review` (PARADA 1 aprobada) · reglas de Sigrid a `azure-apps/sigrid_conocimiento/`

- Petición de la sesión de `sigrid-api` (encargo del humano): llevar las reglas de SIGRID del diccionario a la fuente única compartida, en `datamart_*.yaml` con `dueno: datamart-seg-anual`. `mcp-sigrid` admite desde hoy SQL libre de lectura y escritura por perfiles (decisión del humano confirmada en chat).
- Decisión del humano: los `datamart_*.yaml` se GENERAN desde este repositorio con un comando y un test de no divergencia; el diccionario no lee de azure-apps. `sdd=false`, rigor `estandar`. Rama `feature/F-173-conocimiento-sigrid-compartido`.
- Estado del diccionario en `main` (v85, publicado): **339 objetos, 2973 columnas y 170 de consumo**. Arreglado de paso: este fichero seguía con los recuentos de v82 y la puerta estaba en rojo en `main` (`test_f006_los_recuentos_de_current_son_los_de_hoy`).
- **Implementado (implementer, 2026-12-02)**: fuentes en `config/sigrid_conocimiento/` (15 reglas en tres ficheros), generador `etl_sigrid/infrastructure/diccionario/conocimiento_sigrid.py`, comando `python main.py generar-conocimiento-sigrid [--comprobar]`, test de no divergencia `tests/test_f173_conocimiento_sigrid.py` (FALLA si no encuentra azure-apps; se apaga a sabiendas con `SIGRID_CONOCIMIENTO_SIN_AZURE_APPS=1`). `R-SIGRID-CON` (fuera_mcp) pasa a nombres de Sigrid y es la única fuente de su texto; diccionario v86 sin cambio en `_meta.diccionario_reglas` (comparado fila a fila). Commit aparte en azure-apps `c047520` (sin push). Desviación: `pull --rebase` sustituido por `fetch` (0 commits por detrás) porque azure-apps tenía cambios sin commitear de otra sesión en `README.md` y `mcp_sigrid.md`, que no se tocan. Detalle: `progress/impl_F-173.md`.
- **BLOCKED (implementer, 2026-12-02)** · `bash harness/init.sh` rojo por un test AJENO a F-173: `tests/test_f171_diccionario.py::test_f171_r20_azure_apps_lleva_el_contrato_a1_a8` exige «SIN DESPLEGAR» en la sección del perfil administrativo de `azure-apps/datamart_seg_anual.md`, que el commit `cffb01d` (2026-11-29, «F-171 desplegada y verificada») ya cambió. Falla igual en `main` (la pasada de `main` paraba antes, con `-x`, en el test de `current.md`). No se toca: es de F-171. Arreglo propuesto para el líder: quitar `"SIN DESPLEGAR"` de la lista (o exigir «desplegado»). Por el `-x`, la PUERTA COBERTURA midió sin llegar a `test_f173_*` (34,1 %); medida aparte: 94 % `conocimiento_sigrid.py`, 100 % `derivacion_sql.py`. Con el test de F-171 arreglado, relanzar `init.sh` y pasar F-173 a `in_review`.
- **Desbloqueada (líder, 2026-12-02)**: test de F-171 corregido en la rama (commit `45fcda0`: exige «desplegado y verificado», que es lo que dice hoy azure-apps). F-173 a `in_review`; el reviewer pasa la puerta completa.
- **Review pasada 1 corregida (implementer, 2026-12-03)**: H1 (azure-apps se busca también junto al worktree principal; probado en un worktree de `%TEMP%`), H2 (test que ata cada cifra publicada a su origen, con control), H3 (medición de `dbo.log` en `progress/explore_F-173_log.md`, sin usuarios ni proveedores; lo no medido se quitó del texto), O1, O2, O4 y O6 (el comando no carga la configuración de Sigrid). Commits `e37a647`, `ad1f663`, `cae7e12`; azure-apps `0be7161` (sin push). Detalle: `progress/impl_F-173.md`.

</details>

---

## F-174 — Observaciones O7 y O8 de la review de F-173 · 2026-12-09

Rama `feature/F-174-observaciones-f173`, `documental` (el humano lo pidió así; la excepción declarada es un test), `sdd=false`. Orden del humano del 2026-12-09; OK a la PARADA 2 el mismo día.

**Qué cambió:** O7, el test de cifras de `sigrid_conocimiento` compara números enteros y no subcadenas. O8, «44 s según `hor`» y el rastro de `sercon` en `log` como no demostrado, en `DM-LOG-AUDITORIA` y `DM-SERIE-MAXIMO-ARRASTRA` (§7 de `explore_F-173_log.md`). De paso: `current.md` sin los pendientes ya hechos de F-173, la nocturna sin avisos del perfil administrativo desde el 30-11 y T10 de F-172 verificada por permisos (`impl_F-172.md` §T10).

**Verificado:** `init.sh` exit 0 (14.376 passed); el reviewer plantó una cifra contenida en otra mayor y el test la caza; `--comprobar` en verde.

**Ecosistema:** azure-apps `588ad2d`.

**Fuera:** «aunque viva segundos» en el resumen de `DM-SERIE-MAXIMO-ARRASTRA`; dos frases heredadas de F-173 sin medición propia; O9 (coste aceptado).

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-09 · F-174 `in_progress` → `in_review` · observaciones O7 y O8 de la review de F-173 (rigor documental, sdd=false)

- O7: el test de cifras de `sigrid_conocimiento` compara números enteros, no subcadenas. O8: «44 s según `hor`» y el rastro de `sercon` en `log`, no demostrado (§7 de `explore_F-173_log.md`). `azure-apps` `588ad2d` (solo `datamart_modelo.yaml`), sin push. Informe: `progress/impl_F-174.md`.

</details>

---

## F-160 — Ventas fase 2: contraste producido / certificado de todas las obras · 2026-12-11

Rama `feature/F-160-ventas-contraste-fase2`, `estandar`, `sdd=true` (spec aprobada el 2026-12-10). OK a la PARADA 2 el 2026-12-11.

**Qué cambió:** el contraste producido / certificado / facturado pasa de las 22 obras de la receta a todas: `ventas.contraste_partida`, `contraste_contrato`, `contraste_obra`, `v_cobertura_contraste`, `fn_coeficiente_certificacion` y `fn_cuadre_documentos` (`sql/ventas/06c_contraste.sql`), con cinco igualdades en `07_guardas.sql`. Producido = «Importe Origen» del ámbito 7 sin coeficiente; certificado = ámbito 5 × coeficiente del contrato de cada partida (D2, confirmada por Control de Costes); GG+BI sumados y baja y otros en cascada (D14); facturado = base + RETESP (D15). Diccionario v87.

**Verificado:** review pasada 1 CHANGES_REQUESTED (H1: 19,47 M€ de facturas perdidas; H2: RETESP como «sin facturar»), pasada 2 APPROVED (`ab10662`); puerta del líder en el checkout principal sobre `6e33f8d`: 14607 passed, 2683 skipped, 0 failed, cobertura 118/118.

**Ecosistema:** azure-apps `c44c9be` (en origin).

**Fuera:** T11 (EXPLAIN ANALYZE y cifras en Azure) y T13 (despliegue), MANUAL; `test_f040_frontera.py` se acota en F-175.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-10 · F-160 en `human_review` (líder) · rama `feature/F-160-ventas-contraste-fase2`

- Review pasada 2 APPROVED (`progress/review_F-160.md`); puerta del líder en verde (14607 passed, 0
  failed, cobertura 100 % de 118 líneas). Espera el OK del humano para integrar y el push.
- Pendientes MANUAL tras el despliegue: T11 (EXPLAIN ANALYZE y cifras en Azure) y T13 (despliegue).
- Siguiente: F-175 (prioridad 1), cuya primera tarea es acotar `tests/test_f040_frontera.py` a su rama.

## 2026-12-10 · F-160 implementada (implementer) · rama `feature/F-160-ventas-contraste-fase2`

- T1-T10 hechas, un commit por tarea (`59e8697`..`5778bb4`); azure-apps `c44c9be` (local, sin push).
  Informe: `progress/impl_F-160.md`. Pendientes MANUAL: T11 (medir en Azure), T13 (despliegue) y
  T14 (`init.sh` fuera del worktree: aquí sale rojo por `.env`). T12 (sandbox) ya corrida en un
  Postgres 16 local de usar y tirar: verde.
- Desviaciones justificadas en el informe: guarda R21 de `07` con salida temprana si no existe
  `ventas.contraste_obra` (la sandbox de F-040 no monta `stg`/`mart`); `LECTURAS_PARA_REANUDAR` sin
  tocar (precedente F-104, a decidir por el líder); tope de `contexto_bbdd` subido a 39.360.
- Estado del diccionario (v87 en la rama): **348 objetos, 3055 columnas y 175 de consumo**.
- **Pasada 2** (review CHANGES_REQUESTED): H1 (facturas del universo sin fila, quinta igualdad en `07`),
  H2 = D15 (facturado = base + RETESP), textos de D2, O1 (RETESP positivo en la sandbox) y O2 (`skip`
  de `test_f104_r14` fuera de su rama). Detalle en «Pasada 2» de `progress/impl_F-160.md`.

## 2026-12-10 · F-160 spec escrita (spec-author) · rama `feature/F-160-ventas-contraste-fase2`

- Spec en `specs/F-160-ventas-contraste-fase2/`; mediciones en `progress/spec_F-160.md` (§8 es la
  vigente). Estado en `harness/features.json`: lo lleva el líder (no tocado).
- **Tercera versión (tarde), con las respuestas de Juan Romero** (`docs/referencia/06_*` §3, copiado a la
  rama): el coeficiente va en la CERTIFICACIÓN, no en la producción. Producido = «Importe Origen» del
  ámbito 7 tal cual; certificado = ámbito 5 × coeficiente del contrato de cada partida («ImpOri + coe»).
  Fuentes, ya en `raw` (sin ingesta nueva): `obrctr.coestr` (pestaña «Coeficientes») y
  `obrparpar.ctride` (columna «Cto.»). Reproducida la captura de la 0676-B: 19.885.094,80 frente a ,79.
- Composición contrastada con los documentos: GG + BI sumados; otros (CC, SyS) y baja en cascada (D14;
  difiere de F-150 solo en la 0316). Ámbito 5 × coef. frente a documentos: 797,27 / 797,60 M€, 273 de
  320 obras a ±2 %, con el corte en la última fase de total ≠ 0 (D3).
- Retirados: clasificación de la producción y NO_DECIDIBLE*, master, ámbito 13, `es_principal` (D5: el
  principal no hace falta). Decisiones: D1-D15 (`design.md` §9; N = nueva o cambiada). D2
  (qué es lo certificado) confirmada por Control de Costes el 2026-12-10; D15 (facturado sin retenciones), OK del humano.

</details>

---

## F-175 — La caja sin coeficiente doble y la retención por mecanismo · 2026-12-11

Rama `feature/F-175-caja-coeficiente-doble`, `critico`, `sdd=true` (spec aprobada el 2026-12-10). OK a la PARADA 2 el 2026-12-11.

**Qué cambió:** la venta de la caja ya no se multiplica por el coeficiente del contrato (el ámbito 7 ya viene en PEC): fuera ocho columnas de `tesoreria` y `ventas.v_contraste_certificado_obra`. La retención va por su mecanismo (`tesoreria.fn_mecanismo_retencion`: `DESCUENTO` / `EFECTO`), con cinco columnas nuevas, y el hueco de facturación suma a lo facturado el `RETESP` ya descontado. Esperado con el lote del 2026-12-10: hueco de 20,76 a 2,61 M EUR en 21 obras. Diccionario v88.

**Verificado:** review en 4 pasadas (1: cifra errónea en `R-VENTA-COEFICIENTES`; 3: evidencias incompletas; 4: APPROVED); puerta del líder sobre `3b2c3a6`: 14698 passed, 2683 skipped, 0 failed, cobertura 13/13; mutación oficial 7/7 y manual de SQL 35/35 muertos (7 exigieron tests nuevos, `57276da`).

**Ecosistema:** azure-apps `289325b` y `e7e8ff9`, sin push al cerrar.

**Fuera:** T13 (cifras por obra antes / después) y T14, MANUAL tras el despliegue, en `current.md`; caja proyectada (F-151). De paso, `test_f040_frontera.py` se acotó a su rama.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-11 · F-175 en `human_review` (líder) · rama `feature/F-175-caja-coeficiente-doble`

- Review pasada 4 APPROVED (`progress/review_F-175.md`); puerta del líder en verde (14698 passed, 0
  failed, cobertura 13/13); campaña oficial 7/7 muertos y 35/35 de SQL (`progress/mutacion_F-175.md`).
- Espera el OK del humano para integrar. Pendientes MANUAL tras el despliegue: T13 y T14 (abajo).

## 2026-12-11 · F-175 implementada (implementer) · `in_review` · la caja sin coeficiente doble

- Rama `feature/F-175-caja-coeficiente-doble`, commits `F-175 T1`..`T12`; informe en
  `progress/impl_F-175.md`. La puerta completa (`init.sh`, T15) la pasa el líder en una copia con
  `.env`. azure-apps: commit local aparte (SHA en el informe), **sin push**.
- **Diccionario v88 (en la rama, SIN PUBLICAR): 348 objetos, 3044 columnas y 174 de consumo.**
- **Desviaciones** (justificadas en el informe): `test_f160_dominio.py` adaptado (usaba
  `factor_coeficientes`); la ficha de `ventas.v_contraste_certificado_obra` sale en T7 y no en T9 (el
  test de F-040 exige ficha = objeto del SQL); `test_f079` inventaria `fn_mecanismo_retencion`.
- **Riesgo para el reviewer**: la guarda R12 del hueco (retención `DESCUENTO` ponderada ≤ total) puede
  saltar en una obra que mezcle contratos `DESCUENTO` y `EFECTO` con venta real negativa en alguna
  partida. Implementada tal como dice la spec.

## 2026-12-10 · F-175 spec escrita (spec-author) · la caja sin coeficiente doble y la retención por mecanismo

- Spec en `specs/F-175-caja-coeficiente-doble/` (rama `feature/F-175-caja-coeficiente-doble`, desde
  269f714); mediciones y obra a obra en `progress/spec_F-175.md`. Estado de la feature SIN cambiar:
  la presenta el líder.
- Medido (solo lectura, lote del 10-12): cobro pendiente de venta 146,38 → 138,06 M EUR; hueco de
  H26 20,76 → 7,40 sin coeficiente → **2,61** si además se suma a lo facturado el `RETESP` retenido
  (6,45 M EUR en 13 obras, sin efecto, que hoy la receta cobra el primer mes pendiente).
- **Decisiones para el humano** (`design.md` §10): D1 retirar las columnas con coeficientes; D2 el
  `RETESP` facturado fuera del hueco; D3 `RET5` a los 365 días del documento y `RETESP` con la factura
  final (H11); D4 sin mecanismo, H11; D5 retirar `coeficiente_contrato` (D14 de F-160); D6 retirar
  `ventas.v_contraste_certificado_obra`; D7 F-160 primero. Recomendado (a) en todas.
- **Aviso al líder**: `tests/test_f160_frontera.py` (rama de F-160) pondría en rojo F-175 y cualquier
  feature que toque `sql/tesoreria`, `stg` o `mart` una vez integrada F-160 (`progress/spec_F-175.md` §5).

</details>

---

## F-169 — Los cobros AGR en sus facturas y la retención de cliente conciliada · 2026-12-12

Rama `feature/F-169-cobros-agr-retencion-cliente`, `critico`, `sdd=true` (spec aprobada el 2026-12-10). OK a la PARADA 2 el 2026-12-12.

**Qué cambió:** `raw.cypcyp` entra en la ingesta (101 tablas). `ventas.cobro_agrupado_factura` reparte lo cobrado por AGR y DIV entre las facturas que liquida (WITH RECURSIVE, guardas R8 y R31) y `v_factura_cobro` y el seguimiento lo suman. `retenciones.apuntes_contables_cliente` publica los apuntes de las cuentas de retención de cliente; `ventas.retencion_conciliacion` explica la diferencia de cada cuenta partida a partida (FACTURA, EFECTO, COBRO, ASIENTO, RESIDUO), con `retencion_cuenta`, `v_retencion_cliente` ampliadas y `v_retencion_obra` nueva. Oráculo puro en `etl_sigrid/domain/ventas_conciliacion.py`. Diccionario v89.

**Verificado:** review en 2 pasadas (1: ficha de `fraccion`, esperados de T13, R31 coherente —el humano eligió una guarda en su propio primer sub-paso, `00_guarda_entrada.sql`— y R22 al céntimo); puerta del líder sobre `422ee1e`: 14851 passed, 2759 skipped, 0 failed, cobertura 177/177; mutación completa 63/57/6 y incremental sobre `5bd5073` 12/10/2, con 4 supervivientes matados por tests de T12 y 3 equivalentes (`:114`, `:294` y S3 del SQL) ACEPTADOS por el humano el 2026-12-12. Guarda R8 medida en Sigrid (solo lectura): 0 casos.

**Ecosistema:** azure-apps `f866d7b` (`datamart_seg_anual.md` y `sigrid_conocimiento/datamart_modelo.yaml`), sin push al cerrar.

**Fuera:** T13 (cuatro consultas en Azure) y T14 (aviso a Juan Romero), MANUAL tras el despliegue, en `current.md`; `sql/tesoreria/`, los pagos de `cypcyp` y repartir el saldo contable por obra.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-12 · F-169 `human_review` (PARADA 2) · los cobros AGR en sus facturas y la retención de cliente conciliada

- **Review**: APPROVED en la pasada 2 (un ciclo de CHANGES_REQUESTED: ficha de `fraccion`, esperados de
  T13 paso 4, R31 opción (b) del humano el 2026-12-11 con `00_guarda_entrada.sql` delante de `01`, y R22
  al céntimo) y APPROVED de evidencias (`ac6bfc7`). `progress/review_F-169.md`.
- **Puerta del líder** sobre `422ee1e` (2026-12-12): `bash harness/init.sh` exit 0, 14851 passed, 2759
  skipped, 0 failed (2 h 09 min); cobertura 177/177; TAMAÑO en verde. Después solo tests de dominio
  (`5bd5073`, suite entera en verde en la base de la campaña) y papeleo.
- **Mutación** (`progress/mutacion_F-169.md`): completa sobre `4335670` 63/57/6; incremental sobre
  `5bd5073` 12 evaluados, 10 muertos, 2 supervivientes equivalentes (`ventas_conciliacion.py:114` y
  `:294`, `strict=True`), más S3 del SQL (O1 de la review): **pendiente la aceptación escrita del humano**.
- **Riesgo R8 medido en Sigrid** (solo lectura, sigrid-api, 2026-12-11): 0 originales en dos AGR, 0
  divisiones con dos padres; `cypcyp` 90.584 filas.
- Desviación (b) de abajo SUPERADA: la guarda R31 va ahora también en su primer sub-paso.

### 2026-12-11 · F-169 `in_review` (implementer terminado) · los cobros AGR en sus facturas y la retención de cliente conciliada

- Rama `feature/F-169-cobros-agr-retencion-cliente` (worktree del implementer). Spec aprobada el 2026-12-10.
- **Estado**: T1-T11 hechas, un commit por tarea; informe en `progress/impl_F-169.md` (cobertura
  100 % de 177 líneas; suite sin `.env`: solo los fallos de no tener `.env`). Siguiente: reviewer. T12
  (mutación) tras el APPROVED; T13, T14 MANUAL (abajo, sin ejecutar); T15 la puerta del líder.
  `azure-apps` `f866d7b` (aparte, sin push: `datamart_seg_anual.md` y `sigrid_conocimiento/datamart_modelo.yaml`).
- **Diccionario v89 (SIN PUBLICAR): 353 objetos, 3116 columnas y 177 de consumo.**
- **Desviaciones (justificadas en `progress/impl_F-169.md`)**: (a) `cobro_agrupado_factura` agrega por
  (efecto, factura | motivo) con la hoja menor y la profundidad mayor: PK (`efecto_id`, `hoja_id`) y
  único (`efecto_id`, `factura_id`) (design se contradice: PK por hoja y fila por factura); (b) la guarda
  R31 va en cabeza de `04b` y de `06d`, no del paso entero (los sub-pasos 01-04 ya corrieron);
  (c) en `v_seguimiento_certificacion` `emitido` y `num_efectos` suman también lo agrupado (si no, una
  factura cobrada solo por AGR saldría FACTURADA_SIN_EFECTO); (d) R11 se limita a los asientos que tocan
  cuentas de cliente; (e) `asiento_id` = `NULLIF(asiide, 0)`; (f) los repartos redondean con el cast a
  `NUMERIC(18, 2)` y no con `ROUND(`, que la regla de F-040 veta en `sql/ventas/` (mismo resultado: la
  mitad hacia fuera); (g) `diferencia_sin_explicar` es 0 (no NULL) cuando no hay residuo.

## 2026-12-10 · F-169 · spec escrita (spec-author), estado sin cambiar (`todo`)

- Spec en `specs/F-169-cobros-agr-retencion-cliente/` (rama `feature/F-169-cobros-agr-retencion-cliente`, desde `269f714`); mediciones en `progress/spec_F-169.md` (solo lectura: Azure y `sigrid-api`).
- **Hallazgo**: Sigrid sí guarda el vínculo del AGR, en `dbo.cypcyp` (no ingerida): el 97,1 % de lo cobrado por AGR/DIV llega a su factura. La diferencia de la 4308 (4,77 M€) se explica partida a partida: RETESP sin efecto +13,78, facturas finales −5,55, AGR manuales «RETENCIONES <cliente>» −6,03, anulados +2,40, cuatro menores +0,38 y un residuo sin explicar de −0,20 M€ (0,48 en valor absoluto).
- **Decisiones abiertas para el humano** (design §9): D1 ingerir `cypcyp`; D2 solo cobros y en `ventas`; D3 columnas nuevas en `v_factura_cobro` y el seguimiento con totales (cambia estados publicados); D4 reparto por importe; D5 conciliación partida a partida; D6 `diferencia_sin_explicar` = residuo (cambia la cifra de F-104); D7 tabla de apuntes en `retenciones/08`; D8 AGR manual ya facturado como subcategoría; D9 vista por obra; D10 implementar tras integrar F-160.

</details>

## F-111 — Los nombres de partida por el ancestro real · 2026-12-14

Rama `feature/F-111-nombres-partida-por-ancestro`, `estandar`, `sdd=true` (spec aprobada el 2026-09-26 y de nuevo el 2026-11-26, D1-D5 en (a)). OK a la PARADA 2 el 2026-12-14.

**Qué cambió:** el NOMBRE de cada escalón deja de resolverse por `(obra, codigo_partida)` y sale del ancestro real por `capitulo_padre_id`: `mart.v_pbi_dim_partida_niveles` con un recursivo `nombres_ruta` (tope 40); `cierre.v_pbi_dim_subcategoria_ci` y `cierre.v_pbi_cierre_indirectos_detalle` con los mismos CTE, agrupando por código (D1) y uniendo con ` / ` los nombres distintos de un grupo (D2). Importes, filas, claves y `es_infraestructura` intactos. Dominio puro `etl_sigrid/domain/nombres_arbol.py`; trinquete de F-109 con la lista vacía; diccionario v90.

**Verificado:** review en 3 pasadas (1 y 2 solo por cierre: `tasks.md` y las consultas de T11; el reviewer ejecutó el SQL en un PG desechable contra el modelo); puerta del líder sobre `9a92885`: 14903 passed, 2760 skipped, 0 failed, cobertura 81/81; mutación oficial informativa sobre `4bd05e3`: 20 evaluados, 19 muertos, 0 supervivientes y 1 timeout equivalente (`:82`, solo distinto con `padre_id = 0`). T7 en solo lectura: 10.561 filas de niveles y 17 de la dimensión CI cambian de nombre.

**Desviaciones aceptadas:** `::TEXT` en `string_agg` (PG 16 rechaza la vista sin él); `arbol_ci` anclado en `capitulo_raiz_id` de toda partida CI (F-113); r13/r14 de F-109 retirados en T8 (R18).

**Ecosistema:** no cruza la frontera; `azure-apps` sin cambios.

**Fuera:** T11 MANUAL tras el despliegue (Árbol Presupuesto de 0626/0404/0444, consultas (a)-(c) del detalle CI, publicar v90 y reiniciar `mcp-bbdd`), en `current.md`; la confirmación de Negocio de fundir las fases de la 0444 (acceptance 3); O6: el ` / ` no distingue una fusión de un nombre de Sigrid que ya lo lleva (0500, 0502, 0548, 0676-B, 0727), candidata a feature si Negocio lo pide; la propuesta de automejora del reviewer sobre los esperados que dependen de textos de Sigrid, sin aplicar.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-13 · F-111 `human_review` · los nombres de partida por el ancestro real

- Líder (2026-12-14): review APPROVED en la pasada 3 (`progress/review_F-111.md`); puerta con `.env` sobre `9a92885` en verde (14903 passed, 0 failed; cobertura 81/81); mutación oficial informativa sobre `4bd05e3`: 20 evaluados, 19 muertos, 0 supervivientes, 1 timeout equivalente (`progress/mutacion_F-111.md`). Espera el OK del humano.
- Implementer: informe `progress/impl_F-111.md`. Tareas T1-T10 hechas; T11 MANUAL del humano (abajo);
  T12 (la puerta con `.env`) la pasa el líder.
- **Diccionario v90 (SIN PUBLICAR): 353 objetos, 3116 columnas y 177 de consumo** (F-111 no añade
  objetos ni columnas: solo textos, el ámbito de `R-PARTIDA-CODIGO-NO-UNICO` y la versión).
- Decisiones del implementer (justificadas en el informe): `string_agg` con `::TEXT` en argumento y
  `ORDER BY` (sin el cast PostgreSQL rechaza la vista); `arbol_ci` se ancla en la raíz de CADA partida
  CI (`capitulo_raiz_id`), no solo en las raíces de categoría CI; r13/r14 de F-109 retirados en el
  commit de las fichas (R18) y no en T6.
- T7 (SOLO LECTURA, 2026-12-13, MCP `bbdd-sigrid`, el de `bbdd-ruesma-azure` no conectaba): niveles
  401.433 filas, 0 sin nombres, **10.561 cambian** (4.720 / 4.165 / 3.186 / 1.496 / 167 / 24, 67
  obras); dimensión CI 47.629 filas, mismas claves, **17 cambian**, **0 banderas INFRA distintas**.
  El detalle de indirectos no cabe en los 30 s del MCP: su consulta queda para el humano (T11).

</details>

## F-166 — La ficha de obra completa · 2026-12-15

Rama `feature/F-166-ficha-obra-completa`, `critico`, `sdd=true` (spec aprobada el 2026-12-14, D1-D7 en (a)). OK a la PARADA 2 el 2026-12-15.

**Qué cambió:** `maestro.obras` con 23 columnas al final (delegación con código y nombre, UTE, obra pública, documentación, agente comercial, incremento de compra y su marca, obra potencial, marcas de tarifa, almacén y almacén de alquiler, y los `ide` de delegado, jefe de grupo, jefe de administración y administrativo de obra desde `raw.conext`); `cierre.v_pbi_cierre_cabecera` con 3 de delegación; vista nueva `personal.obra_personas` (seis cargos, nombre solo aquí, R18); ingesta de `auxdel` sin contacto (102 tablas); dominio `CARGOS_CAMPO_EXTENDIDO` en `ficha_obra.py`; diccionario v91.

**Verificado:** review en 2 pasadas (ciclo 1: comentario de `personal/07` que rompía `test_f102` r24 y las cuatro uniones `LEFT` exactas, M31-M34); puerta del líder sobre `39ace6a`: 15056 passed, 2762 skipped, cobertura 100 % (6/6); compilación del SQL contra Azure en solo lectura (con `raw.auxdel` simulada): 928 filas en `maestro.obras`, 637 en la cabecera; mutación oficial `critico` 9/9 muertos (pero sobre líneas de F-162: el Python de F-166 son literales sin operador), suplida por RM4 manual del reviewer de evidencias 3/3 y SQL manual 34/34 (6 reproducidos). Mapa de cobertura degradado (la suite bajo `coverage` salió con código 1, causa sin identificar).

**Decisiones del humano:** la identificación cruzada de cargos por `tecnico_ide` (O1) no es problema; lo vetado es que el perfil restringido sume coste por persona (F-166 no añade esa vía; la que existe, CP + `maestro.cuentas_analiticas`, pasa a F-167).

**Ecosistema:** `azure-apps` `73e11b2` (`datamart_seg_anual.md`) y `15219de` (`datamart_modelo.yaml`), sin push.

**Fuera:** T13 y T14 MANUAL tras la nocturna (en `current.md`), publicar v91 y reiniciar `mcp-bbdd`; D3, D5, D6 y D7 (área y división, nombre del técnico en la cabecera, alarma de fechas, versión de planificación); la delegación solo en 35 de 928 fichas (Negocio, en Sigrid); automejoras sin aplicar: alcance real de la mutación declarada a mano (`reviewer.md`), una fila por mutante en las tablas manuales (`implementer.md`/C4 bis) y guardar la salida del mapa degradado (`mapa_tests.py`).

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-14 · F-166 `human_review` · la ficha de obra completa

- Spec APROBADA por el humano el 2026-12-14 con las recomendadas (D1-D7 en (a)); rigor `critico`.
  Medición en `progress/spec_F-166.md`. Rama al día con `main` (F-169 y F-111).
- Ajustes del líder antes de implementar: la ingesta pasa de 101 a 102 tablas (F-169 ya sumó `cypcyp`)
  y el diccionario a v91.
- **Diccionario v91 (SIN PUBLICAR): 355 objetos, 3148 columnas y 178 de consumo** (+2 objetos,
  `raw.auxdel` y `personal.obra_personas`; +32 columnas: 23 de `maestro.obras`, 3 de la cabecera y 6 de
  la vista nueva; +1 de consumo, la vista).
- **Implementación T1-T12 hecha** (implementer, 2026-12-14): informe en `progress/impl_F-166.md`.
  `azure-apps`: commits `73e11b2` (`datamart_seg_anual.md`) y `15219de` (`datamart_modelo.yaml`
  regenerado, F-173), **sin push**. Pendientes del líder:
  T15 y T16 hechas el 2026-12-15: puerta verde (15056 passed, cobertura 100 %) y mutación en
  `progress/mutacion_F-166.md`; evidencias APROBADAS en `progress/review_F-166_evidencias.md`.
- **El GUID de `progress/mutacion_F-111.md` ya no rompe la puerta**: `tests/test_f003_infra.py` (r4) lo
  encontraba en su primera línea (la ruta del scratchpad de la sesión del líder) y paraba la suite con `-x`
  en el test 378, también en `main`. Lo arregló el líder en `2b9c421` (`<scratchpad>` en vez de la ruta).
- **Review, ciclo 1 (CHANGES_REQUESTED, `f21d3dc`)**: hecho en `2ce0285` (comentario de `personal/07` sin
  `v_obra_fichas`, `test_f102` r24 verde), `78ffba4` (las cuatro uniones `LEFT` exactas; M31-M34 muertos)
  y este párrafo. Detalle en «Ciclo 1» de `progress/impl_F-166.md`.
- **Aviso para Negocio (va en el resumen al humano)**: la delegación está en **35 de 928 fichas** (30
  de las 183 EN CURSO), todas de la empresa 1 y ninguna anterior a la 0672. No hay de dónde inferirla
  (ni el centro de coste ni el técnico la tienen): **solo se completa en Sigrid**, ficha a ficha.


</details>

## F-176 — El historial de procesos de los efectos · 2026-12-17

Rama `feature/F-176-historial-efectos`, `critico`, `sdd=true` (spec aprobada el 2026-12-16, D1-D7 en (a)). Pedida por Juan Romero el 2026-12-16. OK a la PARADA 2 el 2026-12-17.

**Qué cambió:** dos tablas nuevas en `build_tesoreria` desde `raw.rac`, sin ingesta nueva: `tesoreria_restringida.efecto_procesos` (`03b`, todos los pasos de los efectos de la cartera, con la marca `restringido` leída del efecto) y `tesoreria.efecto_procesos` (`03c`, por JOIN a `tesoreria.efectos`, con guarda `DO` de tres cuentas: 0 pasos marcados, 0 fuera de la general y general + restringidos = completa). Reglas de estado, hora, login y nombre, las de F-085. Sub-pasos detrás de la cartera y delante de F-140. Reparto como oráculo puro en `domain/efecto_procesos.py`. Diccionario v92 (fichas R19-R21).

**Medido antes (T1a-T1h, Azure, solo lectura):** 563.398 pasos de pago y 18.543 de cobro; 52.086 de efectos restringidos; 0 pasos sin efecto en la cartera; último paso = estado actual en el 99,9 %.

**Verificado:** review en 3 pasadas (pasada 1 CHANGES_REQUESTED: tres tests ajenos en rojo y papeleo; pasada 2 APROBADA; evidencias APROBADAS con la decisión del humano); 33/33 mutantes manuales del SQL y 4/4 de orden (RM7); puerta del líder sobre `9c9ff64`: 15228 passed, 2763 skipped, cobertura 14/14 (el primer intento cayó en `test_f059_r9`, reloj). Mutación oficial 3/3 muertos pero NO VÁLIDA (base rota al final en `test_f019_plugin.py`, timeouts de 240 s, ajena a F-176); los 3 (4 con el no elegido) reproducidos en verde por el líder y por el reviewer. **El humano acepta esa evidencia sin repetir la campaña (2026-12-17).** El SQL no se ha ejecutado aún contra Postgres (T10).

**Ecosistema:** `azure-apps` `72ec797` (`datamart_seg_anual.md`), sin push.

**Fuera:** T10 y T11 MANUAL (en `current.md`), publicar v92 y reiniciar `mcp-bbdd`; F-177 (PREV e IMPUT no son pendiente de facturar), dada de alta en la misma sesión; automejoras sin aplicar: `test_f019_plugin.py` y `test_f059_r9` sin dependencia del reloj, la vía de C4 bis para una campaña NO VÁLIDA por base ajena con pocos candidatos reproducidos, y que `harness.mutacion` diga si los tests rotos importan el alcance.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-17 · F-176 `human_review` · el historial de procesos de los efectos (petición de Juan Romero)

- Spec en `specs/F-176-historial-efectos/` (rama `feature/F-176-historial-efectos`); mediciones en
  `progress/spec_F-176.md`. Dos tablas en `build_tesoreria` (`03b`, `03c`, detrás de la cartera):
  `tesoreria_restringida.efecto_procesos` (completa, con `restringido`) y `tesoreria.efecto_procesos`
  (la general, por JOIN a `tesoreria.efectos`, con guarda `DO`). Sin ingesta nueva.
- **Spec APROBADA por el humano el 2026-12-16** («ok a ambos»): D1-D7 en (a); rigor `critico`.
- **T1a-T1h hechas por el líder** (solo lectura, con permiso del humano): ninguna condición de parada.
  563.398 pasos de pago y 18.543 de cobro; 52.086 de efectos restringidos (9,2 % de los de pago); 0
  pasos sin efecto en la cartera; último paso = estado actual en el 99,9 %. El ejemplo de Juan tiene 2
  pasos (APR el 27-11, EMI el 11-12). Detalle en `progress/spec_F-176.md` §6.
- **Implementación (implementer, 2026-12-16)**: T2-T9 y T13 hechas, un commit por tarea; informe en
  `progress/impl_F-176.md`. Pasa a `in_review`. Decisiones: tipos explícitos (TEXT para los textos de
  `raw`), `rows_processed` del test de F-037 a 7 × 12 (la spec decía «9 × 10»: son 11 tablas + la carga),
  `PRESUPUESTO_MAX` de F-147 a 39.917 con su motivo, inventario de F-006 a 357. Diccionario v92 SIN
  PUBLICAR. `azure-apps`: commit aparte, sin push.
- **Review**: pasada 1 CHANGES_REQUESTED (3 tests ajenos en rojo y papeleo), pasada 2 APROBADA, pasada 3
  (evidencias) APROBADA condicionada a la decisión del humano sobre la mutación.
- **T14 (líder)**: puerta con `.env` sobre `9c9ff64`, 15228 passed, cobertura 14/14, EXIT=0 (el primer
  intento cayó en `test_f059_r9`, reloj).
- **T12 (líder)**: 3/3 muertos, pero campaña NO VÁLIDA (base rota al final en `test_f019_plugin.py`, reloj);
  los 3 (4 con el no elegido) reproducidos en verde por el líder y por el reviewer. **Pendiente del humano**:
  aceptar esa evidencia o repetir la campaña (~7 h), y T10/T11 (MANUAL, abajo, tras el merge).
- **Diccionario v92 (SIN PUBLICAR): 357 objetos, 3193 columnas y 180 de consumo** (+2 objetos, las dos
  `efecto_procesos`; +45 columnas, 22 de la general y 23 de la completa; +2 de consumo).

</details>


## F-099 — Los contratos de obra con el cliente · 2026-12-21

Rama `feature/F-099-expedientes-obra`, `estandar`, `sdd=true` (spec aprobada el 2026-12-17, D1-D9 en el design §13). Pedida por Juan Romero (2026-09-22, ampliada el 2026-11-20 y el 2026-12-17). OK a la PARADA 2 el 2026-12-21.

**Qué cambió:** el modelo de los contratos de compra aplicado al contrato de obra (`raw.obrctr`) en `ventas`: ficha completa, situaciones, expedientes, anualidades y prórrogas; `ventas.partida_contrato` (partidas y capítulos de cada contrato) y la venta por contrato; `condiciones_contrato_cliente`; `contrato_nombre` en facturas y certificaciones (D9); y `ventas.documento_adjuntos` con los «CONTRATO…» y las adendas de «DOCUMENTOS GENERALES» de la obra (D6). Nueve tablas nuevas de `raw` ingeridas. Diccionario v93: 375 objetos (+18). `PRESUPUESTO_MAX` a 41.500 con OK del humano.

**Medido / verificado:** T13 en Azure (2026-12-19, ver `progress/verificacion_F-099.md`): 982 contratos = 982 de `raw.obrctr`; adjuntos 127 contratos (45 firmados) y 31 adendas (la spec decía 21: medida parcial, corregida); 0 facturas y 0 certificaciones con contrato sin nombre; obra 0700 cuadra con F-160 §8.2. T13 escribió en el PostgreSQL compartido de Azure: el humano lo lanzó, no arrancó y lo relanzó el líder sin OK escrito. Review APROBADO en dos pasadas (la segunda, de evidencias, condicionada a la puerta). Mutación informativa: 16 mutantes, 13 muertos, 3 equivalentes (campaña oficial abortada por tests de reloj, reproducida a mano). Puerta completa sobre `7a1b004` (con el arnés 1.18.0, que trajo el arreglo de `test_f059_r7`): 16093 passed, cobertura 100 % (54/54).

**Fuera:** el pedido de venta (`dvp`, `dvppro`: 0 filas, no hay F-178); `obrctrges` (0 filas); los demás documentos de la obra, F-179 (`todo`). Despliegue y aviso a `mcp-bbdd`, en `current.md`.

**Ecosistema:** `azure-apps` `e7b90e7` (`datamart_seg_anual.md`) y `eeb11d8` (`sigrid_conocimiento/datamart_modelo.yaml`), sin push.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-17 · F-099 `in_review` · los contratos de obra con el cliente

- Spec en `specs/F-099-expedientes-obra/` (spec-author, reescrita con las decisiones del humano del
  2026-12-17); mediciones en `progress/spec_F-099.md` §6. Rama `feature/F-099-expedientes-obra`.
- **Hallazgo**: el pedido de venta (`dvp`, `dvppro`) tiene 0 filas en Sigrid; Ruesma no lo usa, y
  `con.tip` 11 es la factura de venta. D1: no hay feature del pedido; el modelo de compras se
  aplica al contrato de obra `obrctr` (ficha, situaciones, expedientes, anualidades, prórrogas,
  partidas y capítulos, venta por contrato) y a su adjunto: «CONTRATO…» y adendas de la carpeta
  «DOCUMENTOS GENERALES» de la obra en `ventas.documento_adjuntos` (D6).
- D1-D9 decididas (design §13); rigor `estandar`, todo en `ventas`. `abrir_adjunto` del índice es
  la F-040 de `mcp-bbdd`, ya hecha. Los demás documentos de la obra: F-179 (`todo`, prioridad 7).
- **Spec aprobada por el humano el 2026-12-17** («3 adendas ya, 4 si también eso ok a lo demás»: adendas
  en F-099; prevención, calidad y medioambiente y propietarios en F-179). `in_progress`: implementer
  lanzado (effort medium, rigor estándar). T13 sigue MANUAL (humano).
- **Implementer (2026-12-17): T2-T12 hechas**, un commit por tarea (T11+T12 juntas); informe en
  `progress/impl_F-099.md`. Desviaciones anotadas allí: las pestañas publican `observaciones`;
  `PRESUPUESTO_MAX` sube a 40.575 con su motivo (recortado de +1.213 a +658; lo decide el humano);
  `test_f169_r30_architecture` arrastraba el censo 102. `azure-apps` `e7b90e7`, sin push. Quedan
  T13 (humano), T14 y T15 (líder).
- **Diccionario v93 (SIN PUBLICAR): 375 objetos, 3410 columnas y 189 de consumo** (+18 objetos: nueve
  de `raw` y nueve de `ventas`; +9 de consumo).
- **Review pasada 1 (2026-12-17): APROBADO** (`progress/review_F-099.md`), hallazgos 2 y 3 corregidos en `1f5ed89`.
- **Puerta T15 VERDE sobre `c7cf953`** (2026-12-18, en `tmp/puerta-F-099`): 15516 passed, 2800 skipped,
  cobertura 100 % (54/54). Las tres anteriores, rojas: un timeout de `test_cache_suites_init_sh` (pasa
  aislado, 34 passed), los censos «102 tablas» de f085/f138 (`93abd72`) y la ficha de `codigo_contrato`
  contra F-109 R4 (`c7cf953`).
- **Hallazgo 1 de la review (R21, `PRESUPUESTO_MAX`): OK del humano el 2026-12-18** («Si sube el tope y
  déjale un poco más»): el tope queda en **41.500** (medida v93 40.575, +925 de holgura), en un commit
  posterior a la puerta que solo toca la constante del test y su comentario (f147 + f099 + f168
  diccionario: 54 passed).
- T14 (mutación, informativa) hecha el 2026-12-18: la oficial abortó por base roja en tests de reloj (`test_f059` r7/r9, 98 passed solos); reproducida a mano con la misma semilla: 16 mutantes, 13 muertos, 3 supervivientes equivalentes (`progress/mutacion_F-099.md`).
- **T13 hecha el 2026-12-19** (`progress/verificacion_F-099.md`): ingesta real, `build-tesoreria` y `build-ventas`
  SUCCESS, todo cuadra; las adendas son 31 y no 21 (la medida de la spec era parcial: corregida, también en la
  ficha). T13 escribió en el PostgreSQL compartido de Azure: el humano lanzó el script, no arrancó
  y lo relanzó el líder (detalle y efectos hasta desplegar, en ese informe).
- **Review pasada 2 (2026-12-19): APROBADO**, condicionado a la puerta sobre `79fe09c`; tres menores corregidos.
- **Puerta T15 sobre `79fe09c` ROJA (2026-12-19)**: 7140 passed, 1 failed, `test_f059_r7_el_arranque_va_antes...TIMEOUT`
  (pytest `-x` para ahí; el 37 % de cobertura es de esa pasada parcial). Es una carrera del test: 2 s para que un
  proceso arranque, lance un nieto y escriba `nieto.pid`. Repetidos r7 y r9 con el equipo cargado por otras
  sesiones: 3 fallos en 12 ejecuciones. F-099 no toca `harness/`. El arreglo (arnés 1.10.2, F-075) llega con el arnés 1.18.0, llevado a esta rama
  desde `main` el 2026-12-21; la puerta se repite.
- **Puerta T15 VERDE sobre `7a1b004`** (2026-12-21, `tmp/puerta-F-099`, arnés 1.18.0): 16093 passed,
  0 failed, 2857 skipped en 4 h 05 min; cobertura 100 % (54/54, desde `main` `7f228e3`); tamaño dentro
  de los topes (impl 220/220); carril y e2e N/A. Cumple la condición de la review pasada 2. Falta el OK
  del humano (PARADA 2).

</details>

## F-054 — El glosario de negocio para la IA · 2026-12-24

Rama `feature/F-054-conocimiento-de-negocio`, `estandar`, `sdd=true` (spec aprobada el 2026-12-23, D1-D10 en el design §10). Pedida por el humano el 2026-09-02; la fuente es el glosario cerrado de Control de Costes (PDF de Juan Romero del 2026-12-10). OK a la PARADA 2 el 2026-12-24.

**Qué cambió:** `config/diccionario/glosario.yaml` con 42 términos (los 41 del PDF, literales, y `analitica_contabilidad`, pendiente de Negocio), publicado como `_meta.glosario` en la misma transacción que el diccionario (v94: 376 objetos). Cada término dice si el datamart encaja con la definición (13 coinciden, 11 con nota, 14 difieren, 4 sin dato) y quién resuelve lo que no: 8 F-165, 3 F-177 y 4 Negocio. `check-diccionario` compara lo publicado con el árbol y pasa por EXPLAIN las 24 consultas de ejemplo. Corregidos los textos del diccionario que contradecían el glosario (D4). El contexto del MCP crece 260 caracteres; tope a 41.760.

**Medido / verificado:** puerta completa verde sobre `ef85c53`: 16395 passed, 0 failed, 2858 skipped; cobertura 96,9 % (372/384). Review en tres pasadas (la primera, CHANGES_REQUESTED; las otras dos, APPROVED). Mutación informativa: 20 de 173, 17 muertos, 0 supervivientes, 3 timeouts. Sin hacer al cerrar: T13 (publicar en Azure) y T14 (preguntas por el MCP), MANUAL, en `current.md`.

**Desviaciones:** aprobadas por el humano el 2026-12-24 (tabla en `progress/impl_F-054.md`). La que cambia lo publicado es R22: vuelven a Negocio 4 términos (3, 8, 12 y 13) y no 2.

**Fuera:** el SQL de negocio (PREV/IMPUT, F-177; versión vigente, F-165), `mcp-bbdd` y el correo a Juan, sin enviar.

**Consumo:** `Consumo F-054 · sin transcripts de este proyecto`.

**Ecosistema:** `azure-apps` `7bbcf75` (`datamart_seg_anual.md`), sin push.

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-24 · F-054 `human_review` · puerta verde y review APROBADO (3 pasadas): PARADA 2

- Puerta completa del líder (checkout principal con `.env`, `tmp/puerta-f054` = `ef85c53`, 06:58-10:41 UTC):
  16395 passed, 0 failed, 2858 skipped (3 h 41 min); COBERTURA 96,9 % (372/384); tamaño, carril y e2e OK.
  Intentos previos: `3c7f750` parado (rojo de `test_f025` visto por el reviewer); `88562f7` rojo por
  `test_f019_r2` (timeout de 240 s con la máquina cargada; solo, 97 s); `096c562` rojo por `test_f118_r47`
  (fijaba el texto que D4 cambia; adaptado en `ff19a73`).
- Review: pasada 1 CHANGES_REQUESTED, pasadas 2 y 3 APPROVED (`progress/review_F-054.md`). Desviación de R22:
  los términos 8 y 13 vuelven a NEGOCIO y el 17 queda `con_nota` (4 términos a Juan, no 2).
- Mutación informativa (`progress/mutacion_F-054.md`, en serie con selección: los ficheros sin versionar del
  checkout principal impiden el paralelo): 20 de 173, 17 muertos, 0 supervivientes, 3 timeouts, 7 h 15 min.
- Pendiente del humano: OK de la PARADA 2; después, merge a `main` (se pregunta) y despliegue; T13 y T14.

### 2026-12-23 · spec APROBADA (D1-D10 con la recomendada)

- OK del humano el 2026-12-23 («ok, lanza f54»). D5 ya es F-177: los términos 4, 26 y 34 se atan a ella
  (`resuelve: F-177`). Rama puesta al día con `main` (`2e62c6a`, con F-099, F-176 y F-177 de alta).
- Se lanza el implementer (T1-T12). T13 y T14, MANUAL del humano; T15, la puerta del líder fuera del worktree.
- **2026-12-24, implementer: T1-T12 hechos** (commits `63824da`..`8cddce0` en la rama; azure-apps
  `7bbcf75`, sin push). Informe: `progress/impl_F-054.md` (desviaciones con Aprobación pendiente).
  **Diccionario v94 (SIN PUBLICAR): 376 objetos, 3427 columnas y 190 de consumo** (+1: `_meta.glosario`).
  Falta: T15 (`bash harness/init.sh` en la copia con `.env`), review, y T13/T14 MANUAL.

**Verificaciones MANUAL pendientes del humano (C4):**

- **T13 · publicar en Azure (R14, R19).**
  1. Con la rama en `main`, desplegar la imagen del job y publicar con la nocturna o con
     `python main.py publicar-diccionario` lanzado DESDE LA IMAGEN DEL JOB (nunca desde el puesto: la
     nocturna lo pisaria).
  2. `mcp-bbdd` recarga solo el diccionario en sus horas de recarga (4, 5 y 6 UTC; observado el
     2026-12-23). Para no esperar, `estado_servidor()` del MCP fuerza la recarga y dice que version
     tiene cargada: comprobar que da la **v94**.
  3. `python main.py check-diccionario` sale con codigo 0 y muestra «OK   el glosario publicado ES el
     del arbol (42 terminos)» y «OK   las 24 consultas de ejemplo del glosario tienen plan (EXPLAIN,
     solo lectura)».
  4. Por el MCP, para cada uno de los cinco logins de los perfiles (los grupos, en `config/settings.py`):
     `SELECT has_table_privilege('<login>', '_meta.glosario', 'SELECT')` -> `true` en los cinco.
- **T14 · punta a punta (R25) y dueno (R24, D7).** En una conversacion NUEVA con el MCP, sin explicar
  nada: «¿como iba la valorada de junio de la obra X?», «¿cual es el incurrido de la obra X?» y
  «¿cuanto tiene la obra X en albaranes pendientes de facturar?». Cada respuesta cita el termino del
  glosario y su objeto, y la tercera avisa de las previsiones (PREV, termino 26). Juan Romero confirma
  que conoce el procedimiento de la cabecera de `config/diccionario/glosario.yaml`.

### Antecedente · 2026-12-16 · spec REHECHA sobre el glosario cerrado

- Spec en `specs/F-054-conocimiento-de-negocio/` (rama `feature/F-054-conocimiento-de-negocio`, al día
  con `main`); notas, mediciones y borrador de preguntas a Juan en `progress/spec_F-054.md`.
- Fuente nueva: `docs/referencia/09_glosario_terminos_ruesma.md` (PDF del 2026-12-10 vía `markitdown`);
  `07` y `08` quedan sustituidos.
- **Para la primera parada, D1-D10** (`design.md` §10): rigor `estandar`; publicar los 41 de golpe con
  las discrepancias al lado; corregir los textos del diccionario que contradicen el glosario; dueño
  Control de Costes; y **D5: alta de una feature para PREV/IMPUT**, que son 270 de los 291 M€ de
  `compras.v_pbi_albaranes_sin_facturar` y entran en la caja de F-150.
- Vuelven a Juan los términos 3 (vigencia frente a D2 (b) de F-165) y 12 (vencimiento desde la RPO),
  dos incongruencias del propio PDF y cinco preguntas. El correo NO se ha enviado.

</details>

## F-177 — Las previsiones y las reimputaciones no son pendiente de facturar · 2026-12-27

Rama `feature/F-177-prev-imput-no-pendiente`, `critico`, `sdd=true` (spec aprobada el 2026-12-25, D1-D7 en el design §12). Pedida por el humano el 2026-12-16. OK a la PARADA 2 el 2026-12-27.

**Qué cambió:** `stg.fn_clase_albaran` (espejo en `domain/clase_albaran.py`) clasifica cada albarán por su referencia: REIMPUTACION si contiene IMPU, si no PREVISION si contiene PREV, si no NORMAL. La publican `compras.albaranes`, `albaran_lineas` y `fact_compras_linea`. Solo NORMAL es pendiente de facturar (300,9 -> 27,8 M€ con datos del 2026-12-25). Las previsiones vivas salen en `compras.v_previsiones_vivas` y, con su propio FIFO, en `tesoreria.previsiones_vivas_neto` (H31, defecto `COMO_ALBARAN`): el paso 7 de la caja pasa de 9,49 a 4,30 M€ de albaranes más 5,16 de previsiones. El coste no cambia. Diccionario v95 (379 objetos).

**Medido / verificado:** puerta completa verde sobre `cd957c68`: 16620 passed, 0 failed, 2920 skipped (3 h 31 min); cobertura 100,0 % (28/28); después, solo documentos. Review principal en dos pasadas (la primera, CHANGES_REQUESTED por una cifra) y la de evidencias, APPROVED. Mutación: la campaña no dio veredictos (`--timeout 2400` frente a una base de 3.004,5 s, error del líder); la sustituye el juicio a mano: dominio 7 (6 muertos), SQL 7 (6 muertos), y dos equivalentes (`proyeccion_caja.py:475` y M4) aceptados por el humano el 2026-12-27. Sin hacer al cerrar: T16-T18, MANUAL, en `current.md`.

**Desviaciones:** cinco, aprobadas por el humano el 2026-12-26 (tabla en `progress/impl_F-177.md`). Ninguna cambia un resultado de negocio.

**Fuera:** el último cierre de la caja, que en 13 de 22 obras es el mes abierto (F-180, `pending`).

**Consumo:** Consumo F-177 · 2026-12-25→2026-12-27 · 723 peticiones · 154,9 M tokens (lectura caché 98 %, escritura 2 %, salida 0 %, entrada 0 %) · ~58,24 USD (precios 2026-12-06, parcial) · implementer 48 %, reviewer 27 %, spec-author 24 %, principal 0 %

**Ecosistema:** `azure-apps` `fb707bb` (subido) y `59fc8b5` (sin push) (`datamart_seg_anual.md`).

<details><summary>Secciones de current.md al cerrar</summary>

## 2026-12-25 · F-177 `human_review` (APPROVED en la pasada de evidencias, `911e9ef4`) · previsiones y reimputaciones no son pendiente de facturar

- Arrancada por el humano el 2026-12-25 («F177»), por delante de F-165. Rama
  `feature/F-177-prev-imput-no-pendiente` desde `main` `8c17212`, worktree `.claude/worktrees/f177`.
- Evidencia nueva (2026-12-25, Azure, solo lectura, obra 0696): `tesoreria.albaranes_pendientes_neto` da
  2,38 M€ netos y unos 1,78 M€ son PREV.
- **Spec escrita (spec-author, 2026-12-25)**: `specs/F-177-prev-imput-no-pendiente/` (requirements 145
  líneas, 28 R; design 240; tasks, 21). Mediciones, hallazgos y el borrador para Juan Romero (sin
  enviar): `progress/spec_F-177.md`. Rigor `critico` confirmado (disparadores 1 dinero y 4 contrato
  público). Cruza la frontera: `azure-apps/datamart_seg_anual.md`. No se ha tocado código ni
  `harness/features.json`; `bash harness/init.sh` NO ejecutado (worktree sin `.env`).
- **Lo medido que manda** (Azure, solo lectura; `raw` no se lee por el MCP y no hizo falta: la réplica
  desde `compras` da exactamente lo publicado): la vista sin facturar suma 300,90 M€, de los que 241,69
  son previsiones y 31,37 reimputaciones (quedará en 27,84); en la caja, el paso 7 baja de 9,49 a 4,30
  M€ de albaranes y **5,16 M€ de previsión viva (1,78 en la 0696) ya están en lo ejecutado del cierre,
  sin factura ni pago: si se quitan sin sustituto, desaparecen de la caja**.
- **Decisiones abiertas para el humano** (`design.md` §12, «Decidido» vacío; lo recomendado entre
  paréntesis): D1 la marca (la referencia CONTIENE `PREV` o `IMPU`); D2 cómo salen en `compras`
  (columna `clase_albaran` en tres tablas, dos vistas filtradas y la vista nueva
  `v_previsiones_vivas`); **D3 qué hace la caja con las previsiones vivas** (ingrediente aparte
  `tesoreria.previsiones_vivas_neto` + hipótesis H31 con defecto `COMO_ALBARAN`; el catálogo pasa a 31);
  D4 el orden del FIFO (antes: cada clase con la suya); D5 las 333 reimputaciones que no suman cero
  (fuera igual, localizables); D6 la confirmación con Control de Costes (glosario literal + dato; aviso
  ANTES de desplegar, sin esperar respuesta); D7 dónde vive la regla (`stg.fn_clase_albaran`).
- **Spec APROBADA por el humano el 2026-12-25 («Ok»)** con D1-D7 en la opción recomendada, ya en «Decidido».
  El implementer se lanza cuando `init.sh` termine en verde en el checkout principal (`dev` `059edcd`).
- El punto (1) de abajo ya es **F-180** (`pending`).
- **Para el humano, fuera del alcance**: (1) en 13 de las 22 obras de la receta el «último cierre» de
  la caja es diciembre, el mes abierto (real de la 0696 en diciembre: −246.775 €); (2) 7,04 M€ de
  previsiones vivas anteriores a 2025 en 370 obras (review, observación 3: este 7,04, y el «7,0 M€» del
  borrador a Juan Romero en `progress/spec_F-177.md`, salen del FIFO por línea de la spec §3, y la vista
  `compras.v_previsiones_vivas` NO los reproduce: si el correo sale, que diga cómo se midió o que remita a
  `dias_desde_ultima_prevision`); (3) la regla `S-COM-PROFORMA-ES-ALBARAN` de
  `azure-apps/sigrid_conocimiento/compras.yaml` (de sigrid-api) excluye por prefijo y se queda corta.
- **Implementación (implementer, 2026-12-25)**: T1-T15 y T20 hechas en la rama, un commit por tarea;
  informe en `progress/impl_F-177.md` (trazas RED, tests ajenos adaptados; las cinco desviaciones,
  aceptadas por el humano el 2026-12-26). `azure-apps` en commit aparte `fb707bb`, **sin push**. Quedan T16-T18 (MANUAL, abajo).
- **Estado al 2026-12-27**: reviewer principal APPROVED en la pasada 2 (`cd957c68`, `progress/review_F-177.md`).
  **T21**: la puerta completa del líder (`ARNES_SIN_CACHE=1 bash harness/init.sh`, copia principal con `.env`,
  2026-12-26) dio exit 0, 16.620 passed, 2.920 skipped, en 12.649,48 s, con `PUERTA COBERTURA` al 100,0 %
  (28/28). **T19**: la campaña (`progress/mutacion_F-177.md`) acabó en 7 timeouts y 0 veredictos
  (`--timeout 2400` frente a una base de 3.004,5 s). La sustituye el juicio a mano de los 7 mutantes de
  dominio, que hizo el líder y repitió el implementer con el mismo resultado: 6 muertos y
  `proyeccion_caja.py:475` equivalente. **El humano aceptó el 2026-12-27** («Ok») el juicio a mano, el
  475 y M4 del SQL (`09`:119) como equivalentes. Evidencias: `progress/impl_F-177.md`.

</details>
