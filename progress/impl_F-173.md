<!-- progress/impl_F-173.md -->
# F-173 · Informe del implementer (`estandar`, sdd=false)

Rama `feature/F-173-conocimiento-sigrid-compartido`. Commits: `be136af` (T1),
`53516bb` (T2), `0294de8` (T3, `ver:`), `fa4ace2` (T4, informe y estado), T5 (punto 1 de
`R-SIGRID-CON`). azure-apps: commits aparte **`c047520`**, **`26ddae9`** y
**`a924012`** en `main` (sin push; entre ellos, `31dc1d6` de `sigrid-api`).

## Hecho

Las reglas de SIGRID medidas por el datamart se publican en
`azure-apps/sigrid_conocimiento/datamart_{modelo,presupuesto,compras}.yaml`
(15 reglas, `dueno: datamart-seg-anual`), **generadas** desde este repositorio.

- **Fuente única**: `config/sigrid_conocimiento/<area>.yaml` (una por fichero
  generado). Una regla con `desde_diccionario: true` toma `titulo`,
  `severidad`, `resumen`, `regla` y `motivo` de la regla del mismo código de
  `config/diccionario/00_global.yaml`: hoy solo `R-SIGRID-CON`, que así no
  tiene copia. La fuente solo añade `tablas`, `aplica_a`, `medido` y `ver`.
- **Derivación reutilizada, no copiada**: las funciones que derivan los puntos
  3 y 4 de `R-SIGRID-CON` desde `sql/**` se mudaron de
  `tests/test_f006_fuente_que_gobierna.py` a
  `etl_sigrid/infrastructure/diccionario/derivacion_sql.py`; el test las importa
  y el generador las usa para **negarse a publicar** si la lista del diccionario
  no es la derivada.
- **planif**: `DM-PLANIF-LECTURA` lleva marcadores `{planif.numero}`,
  `{planif.decimales}`, `{planif.tope}` que el generador rellena con las
  constantes de `etl_sigrid/domain/planif.py`: si el código cambia, el fichero
  generado cambia y el test de no divergencia obliga a regenerar.
- **Comando**: `python main.py generar-conocimiento-sigrid` (escribe; borra un
  `datamart_*.yaml` que ya no se genere; nunca toca ficheros de otro dueño) y
  `--comprobar` (no escribe, sale 1 y dice el comando). `--destino` opcional;
  por defecto busca `azure-apps/sigrid_conocimiento` junto al repositorio o a
  un ancestro (así lo encuentra un worktree de subagente). Sin red ni BBDD.
- **Validación al generar** (`validar`): campos y orden del README, severidad,
  `aplica_a`, códigos únicos en la carpeta (también contra los de `sigrid-api`),
  `medido` con repositorio y fecha, y patrones prohibidos: `raw`, `stg`,
  `mart.`, «el ETL», CIF, NIF, IP, GUID, `€`/`EUR`, secretos. Ida y vuelta: el
  YAML escrito, cargado, devuelve exactamente lo compuesto.

## Ficheros

- `config/sigrid_conocimiento/{modelo,presupuesto,compras}.yaml`: fuentes (nuevo).
- `etl_sigrid/infrastructure/diccionario/conocimiento_sigrid.py`: generador (nuevo).
- `etl_sigrid/infrastructure/diccionario/derivacion_sql.py`: derivación (movida).
- `main.py`: comando `generar-conocimiento-sigrid`.
- `config/diccionario/00_global.yaml`: `R-SIGRID-CON` con nombres de Sigrid; v86.
- `tests/test_f006_fuente_que_gobierna.py`: importa la derivación.
- `tests/test_f173_conocimiento_sigrid.py`: 25 tests (nuevo).
- azure-apps `c047520`: los tres `datamart_*.yaml` y una fila + una sección en
  `datamart_seg_anual.md`; `26ddae9`: solo los tres `datamart_*.yaml` (`ver:`).

## Corrección pedida por `sigrid-api` (`ver:` rotos)

Revisando `c047520`, `sigrid-api` vio seis `ver:` a `R-*` del diccionario que
no existen en la carpeta (`contexto_sigrid()` no las encuentra). Arreglado en el
generador: cada `DM-*` que es parte de Sigrid de una `R-*` lo declara con
`parte_de: R-XXX` (no se publica; el generador exige que `medido` cite esa
`R-*`), y `traducir_ver` cambia `R-XXX` por su `DM-*` en todo `ver:`, sin
autorreferencias ni repetidos. Al generar, un `ver:` a un código que no está en
la carpeta (leídos los YAML de `sigrid-api`) **no se publica**; sin esos
ficheros a mano, al menos se rechaza toda `R-*` que la carpeta no tenga.
Test nuevo `test_f173_todo_ver_generado_existe_en_la_carpeta` (lee los YAML de
`sigrid-api`). `pull --rebase` hecho con el árbol ya limpio («up to date»: el
`31dc1d6` de `sigrid-api` estaba en la misma copia local) y commit NUEVO
encima, sin amend ni rebase. Sus ficheros, sin tocar.

## Qué regla se lleva y cuál no

| Regla | Decisión | Por qué |
|---|---|---|
| R-SIGRID-CON | **Entera**, mismo código, texto del diccionario | Es toda de Sigrid y `fuera_mcp`; `sigrid-api` ya la cita en `ver:` |
| R-CODIGO-POR-EMPRESA | **Parte Sigrid** → `DM-CODIGO-POR-EMPRESA` | Fichas por (`emp`, `cod`) sin consolidar; añade a `S-MOD-UNICIDAD-COD` el «es la misma obra sin consolidar» y la medición |
| R-EMPRESA-POR-DEFECTO | **Parte Sigrid** → `DM-EMPRESA-POR-DEFECTO` | Criterio del responsable (no medición: lo dice); `con.emp = 1` |
| R-PARTIDA-CODIGO-NO-UNICO | **Parte Sigrid** → `DM-PARTIDA-CODIGO-REPETIDO` | Añade a `S-PRE-ARBOL-PARTIDAS` que ni contrato ni ruta son clave; sin importes de obra |
| R-FAS-AMBIGUO | **Parte Sigrid** → `DM-FAS-MES-O-VERSION` | `S-PRE-FILA-POR-AMBITO-Y-FASE` no dice que en 3/7 `fas` ≠ 0 es el mes |
| R-DESCOMPUESTO-ORIGEN | **Parte Sigrid** → `DM-DESCOMPUESTO-ORIGEN` | La fase viva es `dncpro`, no Estudios; copia por versión; sin precios de partidas |
| R-PROVEEDOR-INTRAGRUPO | **Parte Sigrid** → `DM-PROVEEDOR-INTRAGRUPO` | **Sin** el CIF ni los M€ (azure-apps es público); queda «más del doble» |
| R-ALBARAN-ABSURDO | **No se lleva** | F-150 midió (2026-10-27) que las líneas 588705 y 588733 **ya no están** en Sigrid: llevarla a la fuente de Sigrid sería publicar una trampa que no existe. Sigue en `_meta` como regla del datamart (su retirada es trabajo aparte, ya anotado en F-150) |
| `dbo.log` (líder, 2026-12-02) | **Sí** → `DM-LOG-AUDITORIA` | Completa `S-ESC-LOG-DE-ALTA` (que da `ope` 2, 5 «proceso», 24): aquí 5 = cambio de estado, 10, 20/21, 23, `cod` actual, `hor` de apertura, orden por `ide`, `CAST` y sin `TRANSLATE` |
| Series por máximo | **Sí** → `DM-SERIE-MAXIMO-ARRASTRA` (`aplica_a: [escribir, leer]`) | `S-MOD-SERIES-COD` ya dice `MAX`+1; esta añade el arrastre y el caso del 2026-01-23 (sin usuarios ni proveedores) |
| planif (F-157) | **Sí** → `DM-PLANIF-LECTURA`, constantes del código | Ver «Pendiente para `sigrid-api`» |
| `raw.yaml`: tablas vacías | **Sí** → `DM-TABLAS-VACIAS` | `obrprv`, `act`, `auxacttip`, `actent`, `actseg`, `PFfir`, `logfirdoc`, `auxfam`, `obrcer`, `uve`; `conact.homolo`, `cer.idefac/feccob`, `conala` |
| `raw.yaml`: trampas | **Sí** → `DM-APUNTE-OBRA-POR-CENTRO` (`apu`), `DM-INCIDENCIA-SIN-FILA` (`rcp`) | Cifras falsas al consultar en vivo |
| Mediciones de personal (SQL) | **Sí** → `DM-RECURSO-NO-ES-PERSONA`, `DM-HORAS-NO-SON-HORAS` | `res.cla`, `hmores.can` por `auxhor.medide`; solo recuentos y %, sin euros |
| `raw.yaml`: «se ingiere y no se usa», cargas, `--full` | **No** | Es del datamart, no de Sigrid |
| `rpa` es documento (tip 27) | **No** | Ya lo cubre `S-MOD-CABECERA-EN-CON` |
| R-SALDO-CONTABLE, R-TESORERIA-ESTADO, R-COMPRAS-*, R-RETENCION-* | **No** (esta vez) | Hablan de objetos del datamart; su parte de Sigrid la tiene `sigrid-api` en `compras.yaml` (que ya las cita en `ver:`). Candidatas a una segunda tanda si `mcp-sigrid` las echa en falta |

Mixtas: **no se parten**. La regla `R-*` sigue en `_meta` tal cual (orden del
humano: `_meta` no cambia de significado) y la parte de Sigrid es una regla
`DM-*` nueva, escrita en nombres de Sigrid, con `ver:` a su `R-*`. Cada `DM-*`
tiene una sola fuente (`config/sigrid_conocimiento/`); el hecho medido que
comparten (p. ej. 922 fichas para 846 códigos) aparece en las dos, con su
`medido` apuntando a la `R-*`. Partirlas de verdad exigiría que la publicación
en `_meta` compusiera texto de dos sitios, que es justo lo que se pidió no tocar.

## Diferencias en `_meta.diccionario_reglas`: **ninguna**

Comprobado con `filas_reglas()` (la función que escribe la tabla) sobre el
diccionario antes y después: 24 filas, JSON idéntico byte a byte (sha256
`37e04dbe…b5ea` en ambos). `R-SIGRID-CON` es `fuera_mcp`: no llega a la tabla.
Sí cambia el **`hash_fuente`** (cambió el texto de `00_global.yaml`), y por eso
se sube `version` a 86 con su entrada en la cabecera: la nocturna republicará
la v86 con las mismas reglas y fichas.

## Test de no divergencia y azure-apps ausente

`test_f173_azure_apps_no_diverge_de_lo_generado` compara los `datamart_*.yaml`
de azure-apps con lo generado (falta, distinto o sobrante) y el mensaje dice
`python main.py generar-conocimiento-sigrid` y el commit aparte. **Si no
encuentra azure-apps, FALLA**: en el puesto siempre está (también desde un
worktree, que se busca subiendo por los ancestros), y un skip ahí dejaría la
comprobación muerta donde sirve. Para una máquina sin azure-apps hay un
apagado explícito, `SIGRID_CONOCIMIENTO_SIN_AZURE_APPS=1`, que salta **diciendo
por qué**. La imagen del job no corre tests (`.dockerignore` excluye `tests/`) y
el diccionario no lee de azure-apps. El resto de tests de F-173 (formato,
nombres, constantes, CLI) no necesitan azure-apps.

## Fase RED

Tests escritos antes del comando, de la reescritura de `R-SIGRID-CON` y de los
ficheros de azure-apps. Comando:
`python -m pytest tests/test_f173_conocimiento_sigrid.py -q --tb=line -p no:cacheprovider`

```
E   etl_sigrid.infrastructure.diccionario.conocimiento_sigrid.ErrorConocimiento:
    datamart_modelo.yaml R-SIGRID-CON: lleva nombre del datamart: `raw` («`raw`»);
    datamart_modelo.yaml R-SIGRID-CON: lleva nombre del datamart: `stg` («stg.»);
    datamart_modelo.yaml R-SIGRID-CON: lleva nombre del datamart: «el ETL» («el ETL»); ...
E   AssertionError: Usage: cli [OPTIONS] COMMAND [ARGS]...
      Error: No such command 'generar-conocimiento-sigrid'.
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_azure_apps_no_diverge_de_lo_generado
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_cada_fichero_cumple_el_formato_del_readme
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_los_codigos_son_unicos_en_toda_la_carpeta
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_el_texto_generado_usa_nombres_de_sigrid
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_r_sigrid_con_sale_del_diccionario_sin_copia
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_la_lectura_de_planif_lleva_las_constantes_del_codigo
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_el_comando_genera_y_comprueba
FAILED tests/test_f173_conocimiento_sigrid.py::test_f173_el_comando_sin_destino_dice_que_no_encuentra_azure_apps
8 failed, 14 passed in 42.02s
```

Y con todo lo del repositorio hecho pero sin escribir en azure-apps:

```
E   AssertionError: azure-apps/sigrid_conocimiento no coincide con lo que genera el repositorio:
    [('datamart_compras.yaml', 'no existe en azure-apps'), ('datamart_modelo.yaml', 'no existe en azure-apps'),
     ('datamart_presupuesto.yaml', 'no existe en azure-apps')]. Regenera con
    `python main.py generar-conocimiento-sigrid` y haz el commit APARTE en azure-apps ...
1 failed, 340 passed in 62.17s
```

Verde después: ver «Salida de `init.sh`».

## Desviaciones

- **`git pull --rebase` en azure-apps → `git fetch` + estado**: azure-apps tenía
  cambios SIN commitear de otra sesión (`README.md`, `mcp_sigrid.md`); `pull
  --rebase` se niega con el árbol sucio y `--autostash` habría movido trabajo
  ajeno. `fetch` dio `main...origin/main [ahead 3]`, **0 por detrás**: el pull
  no habría traído nada. Esos dos ficheros no se tocaron ni entraron en el commit.
- `area` de los ficheros: `datamart_modelo`, `datamart_presupuesto`,
  `datamart_compras` (igual que el nombre), para no confundirse con las áreas
  de `sigrid-api`. `datamart_compras.yaml` lleva también personal (recursos y
  horas): no merecía un cuarto fichero.
- Prefijo de código `DM-` para lo nuevo; `R-SIGRID-CON` conserva el suyo porque
  `sigrid-api` ya lo cita en `ver:` y es la misma regla.

## Pendiente para `sigrid-api` (pedírselo; no se tocan sus ficheros)

1. ~~`S-PRE-PLANIF-LECTURA` duplica `DM-PLANIF-LECTURA`~~: **hecho** por
   `sigrid-api` en `31dc1d6` (remite a `DM-PLANIF-LECTURA`).
2. **README**: la fila `datamart_*.yaml` dice «(pendiente)» y la cabecera «las
   reglas de Sigrid medidas por el datamart están pendientes de traer»: ya
   están. Y conviene que diga que los `datamart_*` son GENERADOS.
3. Formato: no hace falta campo nuevo. Sugerencia opcional: un campo `fuente`
   para decir «generado, no editar», que hoy va en la cabecera de comentario.
4. ~~Su `ver:` a `R-*`~~: **hecho** en `31dc1d6` para las `DM-*` que citaban.

## Pendiente / fuera de alcance

- **Push**: el humano, en los dos repositorios. azure-apps: `git -C
  C:\Users\pgris\PycharmProjects\azure-apps pull --rebase` y luego `push` (el
  pull, con los cambios sin commitear de la otra sesión resueltos antes).
- Retirar `R-ALBARAN-ABSURDO` del diccionario (ya anotado en F-150; no es de F-173).
- MANUAL: ninguna verificación contra Azure; la publicación v86 la hace la
  nocturna con la imagen nueva.

## Salida de `init.sh`

**ROJO por un test ajeno a F-173** (segunda pasada, tras arreglar la primera):

```
FAILED tests/test_f171_diccionario.py::test_f171_r20_azure_apps_lleva_el_contrato_a1_a8
E   AssertionError: SIN DESPLEGAR
1 failed, 13606 passed, 2555 skipped, 2879 warnings in 6707.65s (1:51:47)
[KO] pytest en rojo
[KO] PUERTA COBERTURA: 34.1% de 276 líneas cambiadas cubiertas (94/276, umbral 80% (global), nivel estandar)
[OK] PUERTA TAMAÑO: F-173 dentro de los topes (impl 196/220)
[OK] PUERTA CARRIL: N/A (F-173 es de nivel estandar: no declara límites)
[OK] CAPA E2E: N/A
2 comprobaciones fallidas. EXIT=1
```

- Ese test de F-171 exige «SIN DESPLEGAR» en la sección del perfil
  administrativo de `azure-apps/datamart_seg_anual.md`, que `cffb01d`
  (2026-11-29, F-171 desplegada) ya cambió: la sección no lo dice ni antes ni
  después de `c047520` (comprobado con `git show` de `ccd9c0d`, `c047520` y
  `HEAD`). Falla igual en `main`. **No lo toco (es de F-171): F-173 `blocked`.**
  Arreglo propuesto: quitar `"SIN DESPLEGAR"` de la tupla de la línea 201 (o
  exigir «desplegado»).
- Primera pasada: `test_f066_r13_la_regla_de_oro_cuenta_las_tablas_que_hay`
  (pedía «100 tablas» en `00_global.yaml`; mi reescritura del punto 1 lo había
  quitado). Arreglado en T5 y regenerado en azure-apps (`a924012`).
- La cobertura de 34,1 % es un efecto del `-x`: la suite paró en `test_f171`
  antes de llegar a `test_f173_*`. Medida aparte con
  `coverage run -m pytest tests/test_f173_conocimiento_sigrid.py tests/test_f006_fuente_que_gobierna.py`:
  `conocimiento_sigrid.py` 94 % (208 sentencias, 13 sin cubrir: ramas de error),
  `derivacion_sql.py` 100 %.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | Suite completa: 1 failed (ajeno), 13.606 passed, 2.555 skipped; F-173 + F-006 fuente: 337 passed |
| Cobertura líneas cambiadas | `PUERTA COBERTURA` 34,1 % (truncada por `-x`, ver arriba); módulos nuevos 94 % y 100 % |
| Mutación | Se lanza en la pasada de campaña, tras el APPROVED |
| Tiempo de la suite | 6.707,65 s (1 h 51 min) en `init.sh`; F-173 sola, 26,6 s |
| Capa e2e | N/A (sin `harness/servicios.json`) |
