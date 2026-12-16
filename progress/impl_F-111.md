# F-111 · Informe del implementer (`estandar`)

Rama `feature/F-111-nombres-partida-por-ancestro`, worktree `.claude/worktrees/f111`, desde `da595c6`
(main con F-169). Spec aprobada (D1-D5 = a). Fecha: 2026-12-13.

## Qué cambió

El NOMBRE de cada escalón deja de resolverse por `(obra_id, codigo_partida)` con `MAX(descripcion_corta)`
y sale del ANCESTRO REAL por `capitulo_padre_id`:

- `mart.v_pbi_dim_partida_niveles`: un `WITH RECURSIVE nombres_ruta` (tope 40) acumula los nombres de la
  ruta; `LEFT JOIN ... USING (partida_id)`. Mismas filas, columnas, orden y formato `código · nombre`.
- `cierre.v_pbi_dim_subcategoria_ci` y `cierre.v_pbi_cierre_indirectos_detalle`: cuatro CTE escritos
  IGUAL en las dos (`arbol_ci`, `partidas_ci`, `nombre_grupo`, `nombre_subcategoria`); el grupo y la
  subcategoría se siguen agrupando por código (D1) y, si funden nodos de nombre distinto, los nombres van
  unidos por ` / ` (D2). La subcategoría del detalle se une ya por `(obra, grupo_cod, subcategoria_cod)`.
  Importes, grano, respaldos `'CI'` / `'(sin detalle)'` y `es_infraestructura`: intactos.
- Dominio nuevo `etl_sigrid/domain/nombres_arbol.py` (`NodoArbol`, `escalones`, `nombre_fundido`,
  `catalogo_ci`), con `ValueError` que nombra la partida ante padre inexistente, ciclo o tope (R12).
- Fichas (`mart.yaml`, `cierre.yaml`), regla `R-PARTIDA-CODIGO-NO-UNICO` con el detalle CI en su ámbito
  (texto `regla` intacto, fijado por huella), diccionario **v90**, `ARCHITECTURE.md`.
- Trinquete: la lista de F-109 queda VACÍA y F-111 vigila además `codigo_partida = <alias>.<col>`.

## Ficheros

| Fichero | Cambio |
|---|---|
| `etl_sigrid/domain/nombres_arbol.py` | nuevo (T2, T3) |
| `tests/test_f111_nombres_por_ancestro.py` | nuevo, 46 tests (T1) |
| `sql/mart/05b_view_dim_partida_niveles.sql` | recursivo `nombres_ruta`, cabecera y `COMMENT` (T4) |
| `sql/cierre/04_views_detalle.sql` | CTE comunes en las dos vistas CI; fuera `nombres_por_obra`, `sub_nombres` y el `nombre_grupo` viejo (T5) |
| `tests/test_f109_partidas_codigo.py` | `AGRUPAN_POR_OBRA_Y_CODIGO = frozenset()`; r15 renombrado; r13/r14 retirados con nota (T6, T8) |
| `config/diccionario/mart.yaml`, `cierre.yaml` | `nivel_1..6`, `partida_label` de niveles; `grupo_nombre`, `subcategoria_nombre` de las dos vistas CI; `grano` del detalle (T8) |
| `config/diccionario/00_global.yaml` | ámbito de la regla; `version: 90` + historia (T9) |
| `docs/ARCHITECTURE.md` | «desde F-111, por el ancestro» (T9) |
| `progress/current.md` | sección F-111, T7 y la T11 preparada para el humano |

Commits: `6e4297f` T1 · `7ad719b` T2 · `fb2bedc` T3 · `a3fc039` T4 · `12b9527` T5 · `a80d0d5` + `9c51234` T6
· `63d2d33` T8 · `1cdbcc5` T9 · T10 y cierre: ver `git log` de la rama.

## Desviaciones respecto a la spec (justificadas)

1. **`string_agg(DISTINCT x::TEXT COLLATE "C", ' / ' ORDER BY x::TEXT COLLATE "C")`.** El SQL de
   `design.md` §4 no se puede crear: `descripcion_corta` es `VARCHAR(128)` y `string_agg` la convierte a
   `TEXT`, así que con `DISTINCT` el `ORDER BY` deja de ser la misma expresión. PostgreSQL 16 lo rechaza
   (`in an aggregate with DISTINCT, ORDER BY expressions must appear in argument list`, medido en local).
   El cast explícito en los dos lados lo arregla; el test r6 lo fija.
2. **Ancla de `arbol_ci`.** El diseño anclaba en `capitulo_padre_id IS NULL AND categoria = 'CI'`. Desde
   F-113 un intermedio con código exacto `CI` bajo otra raíz también es CI, y con aquella ancla su grupo
   perdería el nombre (caería al código). Se ancla en la raíz de cada partida CI
   (`partida_id IN (SELECT capitulo_raiz_id ... WHERE categoria = 'CI')`). Medido en T7: 0 partidas CI
   sin alcanzar (64.525). El modelo Python ya se comporta así (fixture `AVDA > CI > CI.9`).
3. **R18 frente a T6.** T6 decía retirar r13/r14 de F-109; R18 manda hacerlo en el mismo commit que
   cambia las fichas. Manda el requisito: van en el commit de T8 (`63d2d33`). T6 solo vació el trinquete
   (con un segundo commit que arregla el caso sintético, que ya no tenía carpeta `mart/`).
4. **Fase RED: 5 verdes, no 2.** Además de las guardas r4 y r13 (INFRA y meses), pasan en RED r8 (la
   huella de los CTE de importe, que es una guarda: F-111 no debe tocarlos) y los dos casos de r10 (el
   trinquete sintético vive en el propio test).
5. **T10 sin campaña del arnés.** `python -m harness.mutacion --feature F-111 --base main --ficheros
   etl_sigrid/domain/nombres_arbol.py --con-seleccion` midió el mapa línea -> tests 2.400 s y expiró
   («SIN selección de tests, se juzga todo con la suite entera»); su línea base iba a salir ROJA (exit 3)
   porque la suite tiene tests que necesitan `.env` (p. ej. `test_f006_t26_cli_dry_run_no_toca_la_base`:
   `2 validation errors for SigridApiSettings`). La paré (sin informe ni estado escritos; worktrees
   `mutacion_F-111_*` retirados) y la **lanza el líder en el checkout principal**. A cambio, una mutación
   MANUAL informativa sobre una copia (abajo).
6. **T7 por el MCP `bbdd-sigrid`.** `bbdd-ruesma-azure` no conectó (404 «Server not found», dos
   intentos). `bbdd-sigrid` sirve la misma base `sigrid_dm`, solo SELECT y 30 s por consulta.

## Fase RED (T1, antes de existir el código)

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f111_nombres_por_ancestro.py -q -rA --tb=line`
(con el `.venv` del checkout principal), sobre `6e4297f`:

```
     19 E   ModuleNotFoundError: No module named 'etl_sigrid.domain.nombres_arbol'
      2 E   AssertionError: no hay CTE `arbol_ci`
      1 E   AssertionError: nivel_1 cambia de formato
      1 E   AssertionError: cierre/04_views_detalle.sql resuelve algo por (obra_id, codigo_partida), que NO es unico (F-109): une por partida_id o resuelve el nombre por capitulo_padre_id (F-111)
      1 E   AssertionError: cierre.v_pbi_dim_subcategoria_ci: grupo y subcategoria con ' / '
      1 E   AssertionError: assert 'sub_nombres' not in '\n\n\n\n\n\... cl.obra_id;'
      1 E   AssertionError: assert 'MAX(descripcion_corta)' not in '\n\n\n\n\n\... cl.obra_id;'
      1 E   assert 'WITH RECURSIVE' in "\n\n...DROP VIEW IF EXISTS mart.v_pbi_dim_partida_niveles CASCADE;..."
      1 E   AssertionError: nivel_1 no explica el nombre por el ancestro: falta ['capitulo_padre_id', '2026-09-26']
      1 E   AssertionError: assert 'cierre.v_pbi_cierre_indirectos_detalle' in ('stg.partidas', 'mart.v_pbi_dim_partida', ...)
      1 E   assert 89 > 89
      1 E   AssertionError: assert 'lo arregla f-111' not in '<!-- docs/a...a/readme.md.'
      1 E   assert 'def test_f109_r13_' not in '# tests/tes... {faltan}"\n'
      PASSED test_f111_r4_guardas_de_partida_label_y_es_hoja
      PASSED test_f111_r13_la_bandera_infra_y_los_meses_siguen_igual
      PASSED test_f111_r8_el_detalle_no_toca_ni_un_importe
      PASSED test_f111_r10_el_trinquete_nombra_al_intruso[...-agrupa] / [...-une]
41 failed, 5 passed in 21.28s
```

Tras T2-T9: `46 passed in 13.35s`.

## Verificación por tarea (resultados reales)

- **T2/T3** `-k "r1 r2 r3 r11 r12"` → 11 passed; `-k "r5 r6 r11 r12"` → 12 passed.
- **T4** tests de niveles y r4 → 5 passed; `test_f006_stg_trampas.py test_f052_sql.py` → 82 passed.
- **T5** `test_f019_t13_portabilidad.py test_f079_stg_consultable.py test_f118_sql.py` → en verde;
  F-111 sin fichas → 35 passed / 11 failed (las 11, de T8-T9).
- **Contraste SQL = modelo (PostgreSQL 16.4 local y desechable, puerto 55433, en el scratchpad).** Se
  crearon `stg.partidas` y las tablas mínimas que leen las vistas, se cargaron las fixtures del test
  (0626, 0404, homónimas, rama de 9, 0444) y se ejecutaron los dos ficheros SQL tal cual:
  niveles 44 filas, **0 distintas de `escalones`**; dimensión CI 8 filas, **claves y nombres iguales a
  `catalogo_ci`**; detalle 8 filas con los mismos nombres que la dimensión y suma 150,00 (15 partidas CI
  × 10, ninguna perdida). Script: `scratchpad/f111/sql_vs_modelo.py` (no versionado).
- **T6** `test_f109_partidas_codigo.py` → 23 passed.
- **T8/T9** `test_f109_partidas_codigo.py test_f111_nombres_por_ancestro.py` → en verde.

## T7 · Contra la base (SOLO LECTURA, 2026-12-13, `stg` de la nocturna de hoy)

Cuerpo nuevo como `SELECT` frente a la vista vigente, por `partida_id` o por terna; nada se escribió.

| Medida | Spec (2026-09-26) | Hoy |
|---|---|---|
| Filas de niveles (nuevo = vigente, todas casan) | 394.046 | **401.433** |
| Partidas sin nombres (no alcanzadas) | 0 | **0** |
| Descuadre `cardinality(nombres)` frente a la ruta | 0 | **0** (saltos máx. 8) |
| Filas que cambian algún escalón | 10.560 | **10.561** (67 obras) |
| Por escalón 1-6 | 4.720/4.165/3.186/1.496/166/24 | **4.720/4.165/3.186/1.496/167/24** |
| Dimensión CI: filas (mismas claves) | 47.636 | **47.629** |
| Dimensión CI: filas que cambian | 156 (11 del seguimiento) | **17** (16 con hecho) |
| Banderas `es_infraestructura` distintas | 0 | **0** (7.370 INFRA en las dos) |
| Partidas CI no alcanzadas por `arbol_ci` | — | **0** de 64.525 |
| Tiempo de lectura | niveles 16,5 s → 4,5 s | recursivo sobre todo `stg`: 2,8 s; CI nueva: 1,5 s (vigente 3,4 s) |

Las 17 filas CI: 0444 (`CI`/(sin detalle), `CI.1.1`, `CI.1.2`, `CI.6.5`), 0517 (dos obras con ese código:
`CI`/(sin detalle) ×2 y `CI.1.3`, `CI.1.4`, `CI.1.5`, `CI.1.10`, `CI.1.11`) y el respaldo
`CI`/(sin detalle) de 0584, 0644, 0676, 0692, 0693 y 0694. Son las 11 de la spec más las 6 de la 0517,
que hoy tiene cierre (la spec lo anticipaba). Las 145 de fuera del seguimiento ya no salen: la raíz
`AVDA_FRANCIA` no es CI hoy (la categoría por prefijo de F-113), así que el hallazgo H1 ya no aplica a ella.
Ejemplos comprobados: 0626 `CD` y 0404 `CD` son «COSTES DIRECTOS» y 0404 `CD > 6` «FASE 6».
**Pendiente (no cabe en 30 s):** el detalle de indirectos, que agota el tiempo hasta con una obra (ficha);
sus nombres salen de los mismos CTE que la dimensión y su bandera INFRA del mismo `nombre_grupo`, así que
0 INFRA distintas en la dimensión implica 0 importes distintos. Las tres consultas exactas, en
`current.md` (T11, paso 3): (a) filas, INFRA y las siete sumas de importe antes y después; (b) detalle
frente a la dimensión, 0 nombres distintos; (c) las obras con « / ».

## Pendiente / fuera del alcance

- **T11 MANUAL (humano)**: despliegue, «Árbol Presupuesto» de 0626/0404/0444 antes y después (R20), la
  consulta del detalle (R19), `publicar-diccionario` v90 y reinicio de `mcp-bbdd` (R21).
- **T12**: la puerta con `.env` la pasa el líder (el worktree no tiene `.env` ni `.venv`).
- Fuera: separar las fases CI (D1 b, otra feature); `POWERBI.md` (D4); la heurística de categoría (H1).
- **Frontera: no cruza la frontera del proyecto.** Ningún objeto ni columna cambia; `azure-apps` no se toca.

## T10 · Mutación manual informativa (no sustituye a la campaña del arnés)

Copia de HEAD (`git archive`) en el scratchpad; 20 mutantes escritos a mano sobre las ramas de
`nombres_arbol.py` (tope, padre inexistente, orden de la cadena, etiqueta nula/vacía, segmentos, orden y
nulos del fundido, filtro CI, niveles 1 y 2, respaldos); cada uno juzgado con
`pytest tests/test_f111_nombres_por_ancestro.py -x`. Primera pasada: **15 muertos, 5 supervivientes**.

| Mutante | Por qué sobrevivía | Veredicto |
|---|---|---|
| M07 `nombres[-1]` si la ruta es más larga que la cadena | ningún fixture con ruta más larga que sus ancestros | hueco real: test `r2_una_ruta_mas_larga...` |
| M09 `sorted(..., key=str.lower)` | `["b","B"]` empataba la clave y el orden del conjunto acertaba | hueco real: test `r6_el_orden_es_por_punto_de_codigo...` |
| M12 sin `codigos[k] != ""` | ningún segmento vacío | hueco real: test `r5_un_segmento_vacio...` |
| M18 `sub_nombre or sub_cod` | ninguna subcategoría de nombre `''` | hueco real: test `r5_una_subcategoria_de_nombre_vacio...` |
| M16 `sub_nombre = None` en `(sin detalle)` | luego cae a `sub_cod`, que ES `'(sin detalle)'` | **equivalente** |

Segunda pasada con los cuatro tests nuevos: **19 muertos, 1 superviviente (M16, equivalente)**.

## Evidencias

| Evidencia | Resultado real |
|---|---|
| Tests de F-111 | **50 passed** en 10-19 s (`tests/test_f111_nombres_por_ancestro.py`); F-109: 23 passed |
| Suite completa (sin `.env`, `.venv` del checkout principal) | **14.758 passed, 112 failed, 2.793 skipped en 5.477 s (1 h 31 min**, equipo cargado con suites de otros proyectos) |
| Los 112 fallos | **todos de entorno**: los mismos 112 fallan en una copia de `main` sin `.env` (`git archive main`, mismos ficheros: diff vacío; la copia de `main` añade un 113.º, `test_f047_r8_...versionado`, solo porque no es repositorio git). Causa: la CLI de `main.py` carga `SigridApiSettings` y sin `.env` sale con 1 (`2 validation errors for SigridApiSettings`). Ficheros: `test_f006_comandos` 21, `test_f025_cli` 21, `test_f052_comparar_huellas` 13, `test_f078_sql` 11, `test_f118_check` 10, `test_f132_retirada` 7, `test_f042_check_cierres` 5, `test_f052_cobertura` 5, `test_f108_claves_alternativas` 5, `test_f042_huella` 4, `test_f047_guardian_puerta` 4 y uno en `test_f006_reglas`, `test_f024_cli`, `test_f025_huella`, `test_f066_recuentos`, `test_f066_tolerancia_recuentos`, `test_f067_reset` |
| `bash harness/init.sh` (worktree) | ROJO solo por entorno: «Falta .env» y «pytest en rojo (¿pytest instalado en el venv?)» (el worktree no tiene `.venv`); `PUERTA TAMAÑO`, `CARRIL`, `CAPA E2E` en OK. **T12 con `.env`: la pasa el líder** |
| Cobertura de las líneas cambiadas | `nombres_arbol.py` **81/81 sentencias (100 %)** con `coverage` del `.venv` sobre el test de F-111. La `PUERTA COBERTURA` de `init.sh` dio N/A al empezar (sin Python de producción); con el módulo nuevo la mide el líder en T12 |
| Mutación (campaña del arnés) | **no medida aquí**: el mapa expiró a los 2.400 s y la línea base iba a salir roja por `.env` (exit 3). La lanza el líder: `python -m harness.mutacion --feature F-111 --base main --ficheros etl_sigrid/domain/nombres_arbol.py` |
| Mutación manual (informativa) | 20 mutantes: 1.ª pasada 15 muertos / 5 supervivientes; con 4 tests nuevos, **19 muertos / 1 superviviente equivalente** (M16) |
| SQL = modelo | PostgreSQL 16.4 local: niveles 44/44, dimensión CI 8/8, detalle 8/8, importes 150,00 |
| Capa e2e | N/A (`CAPA E2E: N/A`, sin `harness/servicios.json`) |

## Ciclo 1 (2026-12-14, CHANGES_REQUESTED de la pasada 1)

Solo los dos cambios requeridos; ni código, ni SQL, ni tests, ni diccionario, ni `features.json`.

1. `tasks.md`: T1-T10 en `[x]` (T10 con su nota: cobertura 81/81 y mutación manual hechas, la campaña
   oficial la lanza el líder); T11 (humano) y T12 (líder) en `[ ]`, con su nota.
2. `current.md`, paso 3 de T11: las consultas (a), (b) y (c) del review, cada una en `BEGIN READ ONLY;
   SET LOCAL statement_timeout = '300s'; ... ROLLBACK;` y con su resultado esperado. Columnas
   comprobadas en `cierre/04_views_detalle.sql`; sintaxis validada con el MCP `bbdd-sigrid` envolviendo
   la vista en `LIMIT 0` (sin leer datos). En (b) la dimensión entra con columnas renombradas: el
   validador del MCP toma `IS DISTINCT FROM dim.col` por un `FROM` de esquema y la rechaza.
   El esperado de (c) quedó corregido en el ciclo 2.

## Ciclo 2 (2026-12-14, CHANGES_REQUESTED de la pasada 2)

Solo el cambio requerido 1; ni código, ni SQL, ni tests, ni diccionario, ni specs, ni `features.json`.
`current.md`, paso 3 de T11, consulta (c): se lanza **antes y después** del despliegue. Esperado: las
obras nuevas después son solo de la lista (0444, 0517, 0584, 0644, 0676, 0692, 0693, 0694) e incluyen
0444 y 0517; una nueva fuera de la lista es un fallo. Las que ya salían antes (0500, 0502, 0548, 0676-B
y 0727, medido por el reviewer el 2026-12-14) son « / » escritos en Sigrid y siguen igual. Las seis del
respaldo también funden en `CI`/(sin detalle) y salen con « / ». O1-O6 no aplicadas.
