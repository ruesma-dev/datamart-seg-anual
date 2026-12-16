# F-171 · Informe del implementer (`critico`) · perfil ADMINISTRATIVO por permisos de columna

Rama `feature/F-171-rol-administrativo-partes`. Spec aprobada el 2026-11-26 (D2 b, D4 b, D6 b; el
resto, a).

## Fase RED (T1)

Comando exacto, antes de escribir una línea de código de producción:

```
$ .venv/Scripts/python.exe -m pytest tests/test_f171_perfil_administrativo.py tests/test_f171_roles_sql.py -q -p no:cacheprovider --tb=line -rA
...
E   ImportError: cannot import name 'DEFAULT_PERFIL_ADMINISTRATIVO_GROUP' from 'config.settings'
E   AttributeError: 'PostgresSettings' object has no attribute 'perfil_administrativo_group'
E   ImportError: cannot import name 'PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO' from 'etl_sigrid.infrastructure.postgres.grants'
E   ImportError: cannot import name 'columnas_administrativo_en_conflicto' from 'etl_sigrid.infrastructure.postgres.grants'
E   AttributeError: 'PostgresClient' object has no attribute 'apply_columnas_administrativo'
tests\test_f171_perfil_administrativo.py:520: AssertionError: assert 'SUCCESS' == 'FAILED'   (R4: el grupo igual a otro rol no para)
tests\test_f171_perfil_administrativo.py:531: KeyError: 'rol_administrativo'                  (R1/R11: el bloque no existe)
tests\test_f171_perfil_administrativo.py:784: ValueError: not enough values to unpack (expected 1, got 0)  (R14: sin veto al grupo)
tests\test_f171_roles_sql.py:55: assert '\\getenv administrativo_pwd ADMINISTRATIVO_PWD' in "...   (R15)
tests\test_f171_roles_sql.py:98: assert 'GRANT CONNECT ON DATABASE sigrid_dm TO sigrid_dm_perfil_administrativo_ro;' in "...
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r2_la_lista_exacta
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r12_la_consulta_de_lecturas_cuenta_los_permisos_de_columna
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r6_el_bloque_detras_del_postventa_y_en_orden
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r8_una_columna_fuera_de_la_lista_falla_con_la_lista[mcp_sigrid_dm_administrativo]
FAILED tests/test_f171_roles_sql.py::test_f171_r15_las_columnas_son_las_de_r2_y_van_detras_del_veto
135 failed, 5 passed, 74 warnings in 2.13s
```

Los 5 que ya pasaban en RED fijan lo que F-171 NO debe cambiar: el job sin variables nuevas (R1),
la invariancia de los otros perfiles (R13: sin el bloque, trivialmente igual), el SQL de
`personal` sin `SECURITY DEFINER` (R16, con su barrido de control) y ninguna contraseña escrita.
Ningún fallo es de importación del módulo de test: todos son nombres, claves o texto que faltan.
Los de T7 (sandbox) y T8 (diccionario) se escribieron antes que su cambio: los de R20 fallaron
(`substring not found`, «Once roles» ausente) hasta escribir T9-T10.

### RED de H1 (review pasada 1, RM7): la verificación R8, detrás de conceder las columnas

Test nuevo `test_f171_r8_la_verificacion_va_detras_de_conceder_las_columnas` (`2cb94e2`): en
`GRUPO_A` y `LOGIN_A`, `lecturas_indebidas` y `columnas_legibles` van DESPUÉS de
`apply_columnas_administrativo`. Se aplicó en el árbol la mutación M2 del reviewer (la
verificación de R8 movida antes de la concesión; después, `git checkout` del fichero):

```
$ .venv/Scripts/python.exe -m pytest tests/test_f171_perfil_administrativo.py -q -p no:cacheprovider --tb=line -k "r8_la_verificacion_va_detras"
C:\Users\pgris\PycharmProjects\datamart-seg-anual\tests\test_f171_perfil_administrativo.py:645: AssertionError: sigrid_dm_perfil_administrativo_ro: lecturas_indebidas tras conceder
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r8_la_verificacion_va_detras_de_conceder_las_columnas
1 failed, 126 deselected, 2 warnings in 2.06s
```

Con el código restaurado, `test_f171_perfil_administrativo.py` + `test_f025_contrato_cliente.py`
dan **136 passed**.

## Hecho, tarea a tarea (un commit por tarea, `F-171 Tn: ...`)

| Tarea | Commit | Qué |
|---|---|---|
| T1 | `7015f29` | Tests en rojo de R1-R16 |
| T2 | `e0b3a64` | `settings.py`: `PG_PERFIL_ADMINISTRATIVO_GROUP`/`_LOGIN` con defectos; `.env.example`. Sin variable de esquemas (D9) |
| T3 | `67b1364` | `grants.py`: `COLUMNAS_ADMINISTRATIVO` (R2), patrón prohibido, `columnas_administrativo_en_conflicto`, `build_columnas_administrativo_statements` |
| T4 | `e2fcf79` | `postgres_client.py`: lecturas indebidas con `has_any_column_privilege` (R12, D8); `columnas_existentes`, `apply_columnas_administrativo`, `columnas_legibles` |
| T5 | `51f1734` | `apply_grants_step.py`: bloque administrativo con `_PerfilRestringido` y rótulos propios; guardas R4-R5; columnas DETRÁS del veto (R6); verificación columna a columna (R8); último bloque |
| T6 | `d660ac5` | `infra/sql/02_roles.sql`: guarda 0, roles, contraseña opcional, CONNECT, 5 septies a) y b), punto 6 |
| T7 | `632e921` | `test_f171_sandbox.py`: PostgreSQL 16 real, paso y cliente reales (R17) |
| T8 | `883e35b` | Diccionario v84: cuatro fichas de `personal` y `cantidad`/`tipo_hora`/`partida_id` (R18); `R-PERFILES` con cinco perfiles (R19) |
| T9 | `1e9d463` | `ARCHITECTURE.md` («Once roles» y bloque nuevo), runbook §16, `CLAUDE.md` (R20) |
| T10 | `azure-apps` `dd00759` | Fila del perfil y sección A1-A8 en `datamart_seg_anual.md`; tras `git pull --rebase` («Already up to date»); commit aparte, sin push del agente; **ya está en `origin/main`** (lo vio el reviewer, pasada 1) |
| T11 | este commit | Puerta, informe, `in_review` y `BACKLOG.md` |
| T12 | — | MANUAL del humano: no ejecutado |

Producción: `config/settings.py`, `.env.example`, `etl_sigrid/infrastructure/postgres/grants.py` y
`postgres_client.py`, `etl_sigrid/application/steps/apply_grants_step.py`, `infra/sql/02_roles.sql`,
`config/diccionario/personal.yaml` y `00_global.yaml`. Documentación: `docs/ARCHITECTURE.md`,
`docs/runbook_postgres_azure.md`, `CLAUDE.md`. Tests nuevos: `tests/test_f171_*.py` (179).
Retocados de otras features (desviación 2): `test_f040_grants.py`, `test_f135_grants.py`,
`test_f136_login_total.py`, `test_f141_perfil_restringido.py`, `test_f156_diccionario.py`.

## Decisiones de diseño

- **D4 b y D6 b, como se decidieron**: `tipo_hora`, `tipo_hora_id` y `partida_id` están en la lista
  (`design.md` ya los asumía). La ficha de `partes_lineas` y las columnas `tipo_hora` y `partida_id`
  declaran qué se ve (ausencias, horas extra) y que el coste de una persona se infiere.
- **La lista vive en código, una vez** (`COLUMNAS_ADMINISTRATIVO`): la usan el paso, la guarda, los
  tests y las fichas (R18 compara la ficha con la constante). `02_roles.sql` la repite en SQL y
  `_columnas_del_sql` exige que sea la misma.
- **Columnas que no existen**: no se conceden y se avisa (`columnas_administrativo`), sin FAILED:
  leer de menos no expone nada. Una suya que existe y no lee va a `acceso_administrativo` (aviso).
- **R4, una comprobación más**: hereda la guarda de esquemas del restringido; sin variable propia,
  el mensaje nombra `PG_PERFIL_RESTRINGIDO_SCHEMAS`.

## Desviaciones respecto a la spec (justificadas)

1. **5 septies b) NO veta `personal`** en la mitad del administrador. `design.md` §6 suponía que ese
   veto «no toca los permisos de columna». Es falso: en PostgreSQL 16, el administrador no
   superusuario y miembro de `sigrid_dm_etl` con INHERIT (como en Azure) registra su `REVOKE ... ON
   ALL TABLES` como del DUEÑO y se lleva las columnas recién dadas (`recurso_id`: `t` → `f`). El veto
   de `personal` lo hace la mitad del dueño (5 septies a), ANTES de las columnas; lo prueba
   `test_f171_r15_el_revoke_del_administrador_se_lleva_las_columnas_del_dueno`.
2. **Recuentos de inventario de otras features**, con `# + F-171` (como hizo F-156): `\getenv` y
   `PASSWORD` de 5 a 6 (F-040, F-136, F-141); roles con `rolsuper` y `_ROLES_DEL_REPOSITORIO`, de
   nueve a once (F-141); «Siete roles» → «Once roles» (F-136, F-141; lo pide `design.md`);
   «Cuatro perfiles» → «Cinco perfiles» (F-156); F-135 espera `has_any_column_privilege` (R12). R13
   habla de sentencias y metadata de los otros perfiles, y esas no cambian: sus suites pasan.
3. **`R-PERFILES` más corta**: el presupuesto de F-147 estaba en el tope (38.739) y regla + motivo
   en 996 de 1.000. «Si se pasa, se acorta» (`design.md` §7): siguen todos los términos que exigen
   los tests de F-037, F-040, F-127, F-135, F-136, F-141, F-146 y F-156; sale «ESTANDAR: el consumo
   salvo `raw` y `*_restringida`» (se deduce del orden y de la frase de «restringida») y «(D2/D6)»
   del motivo. Medida nueva: **38.738** (reglas 8.393, enrutado 20.246, bloques 10.099).
4. **Precondición `init.sh` al empezar**: no se lanzó (la rama venía recién aprobada); sí al final.

## Verificación con PostgreSQL real (T6, T7)

Clúster PostgreSQL 16 desechable en el scratchpad (puerto local, `trust`), parado al terminar.

- **T6**: `01_create_database.sql` + `02_roles.sql` como `az_admin` NO superusuario
  (`createrole_self_grant='set, inherit'`, como Azure), con tablas de `personal` de columnas REALES
  (16/19/22/10): `rc=0`. Punto 6: pertenencia `t/f`; `t` en `personal` y `_meta`; `f` en las
  restringidas, `tesoreria`, `contabilidad`, `raw` y `ventas`; `t` en la lista; `f` en `nif`, `dni`,
  `empleado_id`, `codigo_recurso`, `precio`, `importe`; `f` en `has_table_privilege` de los cuatro;
  0 filas en `table_privileges`. Segunda pasada sin contraseñas: `rc=0`, seis «SIN CAMBIOS», punto 6
  idéntico (solo cambian los NOTICE de «ya existe»). Con el login: nombre, obra, fecha, unidad,
  cantidad, horas de la vista y `mart` dan filas; `nif`, `dni`, `importe`, `precio`, `SELECT *`, el
  importe de la vista, `descripcion` y `postventa_restringida` dan «permission denied».
- **T7** (`F171_SANDBOX_DSN=... pytest tests/test_f171_sandbox.py`): **22 passed en 50,7 s**. SUCCESS
  con todo `ok`; lista legible; 15 negativas; idempotencia (huella `has_*_privilege` de todo el
  catálogo idéntica tras dos pasadas); el `REVOKE` de tabla se lleva las columnas y la nocturna lo
  repone; un `GRANT SELECT (importe)` de otro concedente da FAILED con
  `personal.partes_lineas.importe (SELECT)`; una columna de esquema vetado al estándar da FAILED
  (R12); el `REVOKE` del administrador. Sin la variable: 22 skipped.

## Salida de `init.sh` (T11)

`bash harness/init.sh`, tal cual, el 2026-11-26 (14:00-16:00 UTC): **ENTORNO LISTO**.

```
14171 passed, 2596 skipped, 2959 warnings in 7103.75s (1:58:23)
[OK] PUERTA COBERTURA: 100.0% de 115 líneas cambiadas cubiertas (115/115, umbral 90% (del nivel critico), nivel critico; diff desde dc4f4a4032, merge-base con main)
[OK] PUERTA TAMAÑO: F-171 dentro de los topes (requirements 130/150, design 221/250, impl 139/220)
[OK] PUERTA CARRIL: N/A (F-171 es de nivel critico: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: declara el proyecto como servicio para usar la capa e2e)
```

Hasta el verde, tres vueltas (todas en la rama, con su commit):

- La primera la cortó el fin de sesión al 3 %; no quedó ningún proceso suyo.
- La segunda paró en `-x` en `test_f025_contrato_cliente`: el doble
  `_ClienteFalso.apply_columnas_administrativo` llamaba `columnas` al posicional que el cliente
  real llama `columns`. Por eso la cobertura salió en 27,8 %: los tests de F-171 no llegaron a
  correr. Se arregló en `66c39d3`.
- Antes de la tercera, los 158 ficheros de test que leen lo tocado (8312 passed) sacaron dos
  fallos más, arreglados en `4b80302`:
  - `R-PERFILES` había fundido «… `ventas`; SI lee» en una frase, y `test_f146_r5` exige que la
    frase del «SI lee» no nombre `contabilidad`: vuelve el punto;
  - el test de la § 15 de F-040 leía hasta el final del runbook y veía el `$env:ADMINISTRATIVO_PWD`
    de la § 16: se acota a su sección (`# + F-171`).

Tras las correcciones de la pasada 1 (`2cb94e2`..`1dff2a7`), `bash harness/init.sh` tal cual
(2026-11-26, 17:18-19:43 UTC), **ENTORNO LISTO**, sin `0xC0000142`:
`14172 passed, 2596 skipped in 8651.13s (2:24:11)`; `PUERTA COBERTURA: 100.0%` (115/115);
`PUERTA TAMAÑO` dentro (impl 178/220, review 140/140); `CAPA E2E: N/A`.

## Pasada de campaña (tras el APPROVED de la pasada 2)

Detalle en `progress/mutacion_F-171.md` («Análisis del implementer»).

- La campaña paralela no arranca con `progress/mutacion_F-164.json` sin versionar en el árbol, y
  ese fichero no se toca. Se lanzó en serie: no da falsos muertos, así que no hubo que reverificar
  los muertos.
- Dos intentos se cayeron por `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` con la máquina
  cargada; a solas pasa.
- El único hueco era el mutante de la línea 350 del paso: qué variable nombra el mensaje sin
  `_meta`. Se reprodujo a mano (351 passed con el mutante) y se cerró con dos tests (`006fc0f`),
  con su RED: los dos caen con el mutante.
- La campaña válida: 42/42 muertos.
- Puerta final, tras la campaña (`f3e181f`): `bash harness/init.sh` tal cual, exit 0, **ENTORNO LISTO**:
  `14173 passed, 2596 skipped in 9236.06s (2:33:56)`, `PUERTA COBERTURA: 100.0%` (115/115), `CAPA E2E: N/A`.

## Pendiente (MANUAL y fuera de alcance)

- **T12 / R21, del humano**: desplegar la imagen; runbook §16 (vault, `02_roles.sql`, negativas y
  positivas con el login, `apply-grants`); huella de los otros cuatro perfiles antes y después; la
  nocturna siguiente en `ok`. El diccionario v84 se publica solo con su imagen.
- **`push`, del humano**: la rama `feature/F-171-rol-administrativo-partes`. `azure-apps`
  `dd00759` ya está en `origin/main`: no queda nada suyo por subir.
- **Fuera de este repositorio**: la F-037 de `mcp-bbdd` (A1-A8; A3 es código: catálogo con
  `has_any_column_privilege` y `has_column_privilege`), DESPUÉS de R21 (A8).
- Documento del ecosistema: `azure-apps/datamart_seg_anual.md`, commit `dd00759` (en `origin/main`).

## T12 · paso 1, huella ANTES (2026-11-29, líder, solo lectura)

Tras la nocturna con `r20261128-2300` (lleva F-171; `apply_grants` avisó `apply_grants_administrativo_inexistente` y siguió). Huella = `md5(string_agg(esquema.objeto:has_any_column_privilege(rol, objeto, 'SELECT'), '|' ORDER BY esquema, objeto))` sobre los 358 objetos r/v/m/p/f fuera de `pg_*`.

| Rol | Con SELECT | Huella |
|---|---|---|
| `mcp_sigrid_dm_postventa` | 198 | `ea28e6647d85233a87b23172a66f81df` |
| `mcp_sigrid_dm_restringido` | 195 | `46581134f9bf530078a8019a79db1f29` |
| `mcp_sigrid_dm_ro` | 237 | `5437bfde31a7b1a2e47a844717794944` |
| `mcp_sigrid_dm_total` | 251 | `80afad0630615b1f7458f3deabc518f9` |

El paso 6 (DESPUÉS) es la misma consulta, lanzada por el humano con `psql` como administrador; tiene que dar lo mismo. Si un objeto nuevo entra entre las dos (otra nocturna), cambian las cuatro huellas a la vez y se repite el paso 1.

## T12 · pasos 2-7, resultado real (2026-11-29, los lanza el humano; el líder lee)

Script en el scratchpad de la sesión (runbook §16 tal cual, sin imprimir secretos); dos pasadas, la segunda solo para capturar la salida de `psql` y `python`.

- **P0**: 10:50 hora local, job parado en `r20261128-2300`.
- **P2-P3**: `kv-mcp-bbdd-dev/pg-password-administrativo` creado; 64 caracteres.
- **P4** (`02_roles.sql`, exit 0): en la primera pasada «contraseña fijada»; en la segunda, las seis «SIN CAMBIOS» y `COMMIT`. Once roles con `rolsuper = f`; el login administrativo con una sola pertenencia (`sigrid_dm_perfil_administrativo_ro`, `hereda = t`, `set_role = f`); `t` en `personal` y `_meta`, `f` en `postventa_restringida`, `compras_restringida`, `tesoreria`, `contabilidad`, `raw` y `ventas`; `t` en una columna de la lista de cada uno de los cuatro objetos; `f` en `nif`, `dni`, `empleado_id`, `codigo_recurso`, `precio` e `importe`; `f` en `has_table_privilege` de los cuatro; cero privilegios de tabla propios.
- **P5** (login real): 10/10 negativas «permission denied» (las siete de `personal` y los esquemas `postventa_restringida`, `compras_restringida` y `tesoreria`); 5/5 positivas con fila (nombre del recurso, obra/fecha/unidad/cantidad de los partes, horas de la vista, `compras.facturas`, `_meta.v_diccionario`); `compras.vencimientos` = 200.006 (lo del restringido sigue).
- **P5 bis** `apply-grants`: SUCCESS (267 sentencias, 20,7 s); `grants_columnas_administrativo_aplicadas ausentes=[]`. SUCCESS exige que no haya motivos en ninguna verificación, también las del administrativo (R8).
- **P6** huella DESPUÉS = ANTES en los cuatro: postventa 198 `ea28e664…`, restringido 195 `46581134…`, ro 237 `5437bfde…`, total 251 `80afad06…`. Tomada tras el `apply-grants` de la primera pasada (el de la segunda es idempotente).
- **Paso 7**: el diccionario v85 (que lleva el de F-171) lo publicó la nocturna del 29 con esta misma imagen; no hace falta republicarlo.
- **Paso 8**: pendiente, fuera de este repositorio (F-037 de `mcp-bbdd`).

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados (suite de `init.sh`) | 14173 passed, 2596 skipped, 0 failed (puerta final, tras la campaña); aparte, sandbox 22 passed |
| Tests de F-171 | 179: 128 + 14 + 15 + 22 de la sandbox (en la puerta, `skipped` sin `F171_SANDBOX_DSN`; corridos aparte: 22 passed) |
| Cobertura de las líneas cambiadas | **100,0 %** (115/115, umbral 90 % del nivel crítico), sin la sandbox |
| Mutantes | **53 generados, 42 evaluados (campaña completa), 42 muertos, 0 supervivientes, 0 timeouts**, en serie (`--workers 1 --timeout 2400 --con-seleccion`), 8235,6 s, HEAD `006fc0f`. Un hueco cerrado con tests antes (`apply_grants_step.py:350`) y `settings.py` declarado: `progress/mutacion_F-171.md` |
| Tiempo de la suite | 8651,13 s (2 h 24 min; antes 7103,75 s) la suite completa con coverage; la sandbox, 50,7 s |
| Capa e2e | N/A (`CAPA E2E`: sin `harness/servicios.json`); no hay interfaz, son permisos de PostgreSQL |
