<!-- progress/impl_F-173.md -->
# F-173 · Informe del implementer (`estandar`, sdd=false)

Rama `feature/F-173-conocimiento-sigrid-compartido`. Commits: `be136af` (T1),
`53516bb` (T2), `0294de8` (T3, `ver:`), `fa4ace2` (T4), `43ca2f4` (T5, punto 1 de
`R-SIGRID-CON`); review pasada 1: `e37a647` (T6), `ad1f663` (T7), `cae7e12` (T8).
azure-apps: commits aparte **`c047520`**, **`26ddae9`**, **`a924012`** y
**`0be7161`** en `main` (sin push; entre ellos, `31dc1d6` de `sigrid-api`).

## Hecho

Las reglas de SIGRID medidas por el datamart se publican en
`azure-apps/sigrid_conocimiento/datamart_{modelo,presupuesto,compras}.yaml`
(15 reglas, `dueno: datamart-seg-anual`), **generadas** desde este repositorio.

- **Fuente única**: `config/sigrid_conocimiento/<area>.yaml`. Con
  `desde_diccionario: true` la regla toma `titulo`, `severidad`, `resumen`,
  `regla` y `motivo` de `00_global.yaml` (hoy solo `R-SIGRID-CON`, sin copia).
- **Derivación reutilizada**: los puntos 3 y 4 de `R-SIGRID-CON` se derivan en
  `etl_sigrid/infrastructure/diccionario/derivacion_sql.py` (antes, en el test
  de F-006); el generador se niega a publicar si el diccionario no coincide.
- **planif**: `DM-PLANIF-LECTURA` rellena `{planif.numero}`, `{planif.decimales}`
  y `{planif.tope}` con las constantes de `etl_sigrid/domain/planif.py`.
- **Comando**: `python main.py generar-conocimiento-sigrid` (escribe; borra un
  `datamart_*.yaml` que ya no se genere; nunca toca ficheros de otro dueño) y
  `--comprobar` (no escribe, sale 1 y dice el comando). Sin red ni BBDD.
- **Validación al generar**: campos y orden del README, severidad, `aplica_a`,
  códigos únicos en la carpeta, `medido` con repositorio y fecha, patrones
  prohibidos (`raw`, `stg`, `mart.`, «el ETL», CIF, NIF, IP, GUID, `€`/`EUR`,
  secretos) e ida y vuelta del YAML.

## Ficheros

- `config/sigrid_conocimiento/{modelo,presupuesto,compras}.yaml`: fuentes (nuevo).
- `etl_sigrid/infrastructure/diccionario/conocimiento_sigrid.py`: generador (nuevo).
- `etl_sigrid/infrastructure/diccionario/derivacion_sql.py`: derivación (movida).
- `main.py`: comando `generar-conocimiento-sigrid` (sin cargar configuración, T8).
- `config/diccionario/00_global.yaml`: `R-SIGRID-CON` con nombres de Sigrid; v86.
- `tests/test_f006_fuente_que_gobierna.py`: importa la derivación.
- `tests/test_f173_conocimiento_sigrid.py`: 30 tests (nuevo); `tests/test_f006_copias.py` (O2).
- `progress/explore_F-173_log.md`: la medición de `dbo.log` (H3).
- azure-apps `c047520`: los tres `datamart_*.yaml` y una fila + una sección en
  `datamart_seg_anual.md`; `26ddae9`: solo los tres `datamart_*.yaml` (`ver:`).

## Review pasada 1 (CHANGES_REQUESTED): qué se corrigió

- **H1** (`e37a647`): `localizar_destino` prueba, si los ancestros no dan
  azure-apps, junto al worktree PRINCIPAL (padre de `git rev-parse
  --path-format=absolute --git-common-dir`). Test con un `git worktree add` real
  en `tmp_path` lejos de azure-apps, con control (sin azure-apps → `None`).
  Reproducido el caso del reviewer (`git worktree add --detach
  %TEMP%\mutacion_impl_f173\wk_0`): antes 3 FAILED; ahora **30 passed** (con
  T8 y sin `SIGRID_API_*` en el entorno).
- **H2** (`ad1f663`): `test_f173_toda_cifra_publicada_esta_en_su_origen`: toda
  cifra de ≥ 3 dígitos de `resumen`/`regla`/`motivo` tiene que estar en su
  origen: la `R-*` de `parte_de` (o la propia, si `desde_diccionario`), la ficha
  de `raw.yaml` (`apu`, `rcp`) o el informe de `progress/` que cita `medido`; sin
  origen, toda cifra falla. Control: `98.765` plantada en tres reglas, y una
  regla sin origen. `DM-FAS-MES-O-VERSION.motivo` reescrito sin la frase 0,99.
- **H3** (`ad1f663`): `progress/explore_F-173_log.md` con las consultas y los
  recuentos (sin `usu`, proveedores, facturas ni importes). Repetí q1, q7-q9,
  q12-q14, q17, q18 el 2026-12-03 (mismos resultados) y añadí q19-q32. Lo que
  la medición **no** sostenía se quitó del texto: significado de `ope` 10, 20 y
  21 (sin texto en la fila: la regla lo dice), «dos cambios del mismo
  formulario llevan la misma `hor`» (q32: 0 casos) y «`hor` ES la apertura» (se
  mide que no sigue el orden de escritura, 400 inversiones; la apertura queda
  como lo más probable). El salto, reconstruido por `ide`: `AC26/00765` →
  `AC26/34447` (44 s), alta intermedia → `AC26/34448`; 138 renumerados el 26.
  Los dos `medido` apuntan a ese fichero.
- **Cambio 4**: regenerado; azure-apps `0be7161` (solo `datamart_modelo.yaml` y
  `datamart_presupuesto.yaml`), tras `pull --rebase` («up to date»).
- **O1**: `derivacion_sql.tablas_sueltas_no_avisadas`, usada por el test de
  F-006 y el generador; su rama de error, cubierta (`..._punto_4_no_avisa`).
- **O2**: `test_f006_copias.py` barre también `config/sigrid_conocimiento/`.
- **O4**: `test_f173_los_ver_de_otros_duenos_a_un_dm_existen`.
- **O6** (`cae7e12`, no pedido pero H1 lo destapó): en el worktree de la
  campaña, sin `.env`, los dos tests del CLI fallaban por `SigridApiSettings`.
  `generar-conocimiento-sigrid` se salta la configuración, como `version`.
- **O3, O5**: no tocadas (O3: `planif` no expone las constantes; O5: hoy no hay).

## Corrección pedida por `sigrid-api` (`ver:` rotos)

Seis `ver:` a `R-*` que no existen en la carpeta. Cada `DM-*` que es parte de
Sigrid de una `R-*` lo declara con `parte_de` (no se publica; `medido` tiene que
citarla) y `traducir_ver` cambia `R-XXX` por su `DM-*`. Un `ver:` a un código
que no está en la carpeta no se publica. Test
`test_f173_todo_ver_generado_existe_en_la_carpeta`. Commit nuevo `26ddae9`.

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
| `dbo.log` (2026-12-02/03) | **Sí** → `DM-LOG-AUDITORIA` | Completa `S-ESC-LOG-DE-ALTA`: `ope` leídos en la fila, `cod` actual, orden por `ide`, `CAST` y sin `TRANSLATE` |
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
`medido` apuntando a la `R-*`; desde H2 un test ata cada cifra a su origen. Partirlas de verdad exigiría que la publicación
en `_meta` compusiera texto de dos sitios, que es justo lo que se pidió no tocar.

## Diferencias en `_meta.diccionario_reglas`: **ninguna**

Comprobado con `filas_reglas()` (la función que escribe la tabla) sobre el
diccionario antes y después: 24 filas, JSON idéntico byte a byte (sha256
`37e04dbe…b5ea` en ambos). `R-SIGRID-CON` es `fuera_mcp`: no llega a la tabla.
Sí cambia el **`hash_fuente`** (cambió el texto de `00_global.yaml`), y por eso
se sube `version` a 86 con su entrada en la cabecera: la nocturna republicará
la v86 con las mismas reglas y fichas.

## Test de no divergencia y azure-apps ausente

`test_f173_azure_apps_no_diverge_de_lo_generado` compara (falta, distinto o
sobrante) y dice el comando y el commit aparte. **Sin azure-apps, FALLA** (en el
puesto siempre está, también desde un worktree: ancestros o junto al principal);
en una máquina sin él, `SIGRID_CONOCIMIENTO_SIN_AZURE_APPS=1` lo salta diciendo
por qué. El diccionario no lee de azure-apps.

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

Review pasada 1: los tests nuevos contra el código y la fuente ANTERIORES
(`git stash` de `conocimiento_sigrid.py`, `derivacion_sql.py` y los YAML fuente;
`-k "fuera_del_repo or toda_cifra or control_una_cifra or otros_duenos or punto_4"`):

```
E   AssertionError: assert None == WindowsPath('C:/Users/pgris/AppData/Local/Temp/pytest-of-pgris/pytest-171464/test_f173_localiza_azure_apps_0/puesto/azure-apps/sigrid_conocimiento')
E   AssertionError: cifras que no están en la `R-*` de `parte_de`, en la ficha de raw.yaml ni en el informe de progress/ que cita `medido`: {'DM-SERIE-MAXIMO-ARRASTRA': ['00861', '34448']}
E   AssertionError: assert ['00861', '34448'] == []
FAILED ...::test_f173_localiza_azure_apps_desde_un_worktree_fuera_del_repo
FAILED ...::test_f173_toda_cifra_publicada_esta_en_su_origen
FAILED ...::test_f173_control_una_cifra_plantada_no_pasa
3 failed, 2 passed, 25 deselected in 15.09s
```

(Los dos que pasan, O1 y O4, son guardas nuevas sobre código que ya era correcto.)

## Desviaciones

- Primer commit de azure-apps: `fetch` en vez de `pull --rebase` (árbol sucio
  de otra sesión; 0 por detrás). Los siguientes, ya con `pull --rebase`.
- `area` = nombre del fichero; prefijo `DM-` para lo nuevo; `R-SIGRID-CON`
  conserva su código (`sigrid-api` ya lo cita).
- T8 (`main.py`) no lo pedía la review: sin él H1 dejaba dos FAILED en la campaña.

## Pendiente para `sigrid-api` (pedírselo; no se tocan sus ficheros)

- README: la fila `datamart_*.yaml` dice «(pendiente)»; ya están, y conviene
  decir que son GENERADOS. (Su `S-PRE-PLANIF-LECTURA` y sus `ver:` a `R-*`:
  hechos en `31dc1d6`.)

## Pendiente / fuera de alcance

- **Push**: el humano, en los dos repositorios. azure-apps: `git -C
  C:\Users\pgris\PycharmProjects\azure-apps pull --rebase` y luego `push`.
- Retirar `R-ALBARAN-ABSURDO` del diccionario (ya anotado en F-150; no es de F-173).
- MANUAL: ninguna; la v86 la publica la nocturna con la imagen nueva.

## Salida de `init.sh`

**VERDE** (`bash harness/init.sh`, 2026-12-03, HEAD `37258e4`):

```
14375 passed, 2597 skipped, 2963 warnings in 2911.07s (0:48:31)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: 94.9% de 293 líneas cambiadas cubiertas (278/293, umbral 80% (global), nivel estandar)
[OK] PUERTA TAMAÑO: F-173 dentro de los topes (impl 209/220, review 140/140)
[OK] PUERTA CARRIL: N/A · [OK] CAPA E2E: N/A
EXIT=0
```

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | Suite completa: 14.375 passed, 2.597 skipped, 0 failed; F-173 + F-006 (fuente y copias): 374 passed |
| Cobertura líneas cambiadas | `PUERTA COBERTURA` 94,9 % (278/293) |
| Mutación | Se lanza en la pasada de campaña, tras el APPROVED (H1 ya no la invalida) |
| Tiempo de la suite | 2.911,07 s (48 min 31 s) en `init.sh`; F-173 sola, ~25 s |
| Capa e2e | N/A (sin `harness/servicios.json`) |
