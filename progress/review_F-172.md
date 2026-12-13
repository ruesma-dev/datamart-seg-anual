<!-- progress/review_F-172.md -->
Revisión de evidencias desde a568c0d (pasada 2) · delta `3f2cb2d..d7964ca` (4 commits, solo `progress/` y `specs/`)

**Pasada 1 (principal, commit `3f2cb2d`): APPROVED** sobre `a568c0d`, con la mutación pendiente de la tabla MANUAL y las observaciones O1-O5 (las que siguen abiertas, al final).

## Veredicto: APPROVED (pasada de evidencias)

La tabla MANUAL de `progress/mutacion_F-172.md` cumple C4 bis: 86 filas, cada una con `fichero:línea`, el texto exacto original → mutado y su número de fallos, y **86/86 muertos**. Lo he comprobado en un directorio nuevo y mío (`scratchpad\rev_f172_pasada2`, copia `git archive d7964ca`, sin `.env` ni git), por tres vías:
- **Las 86 filas existen.** Un script (`verificar_tabla.py`) lee la tabla y busca el texto original de cada fila en la línea que declara: aparece exactamente una vez en las 86 (0 discrepancias); 62 en `01_documentos.sql` y 24 en `02_fact_linea.sql`, como dice el informe.
- **14 filas reproducidas al pie de la letra**, ninguna de mis 18 de la pasada 1: los 14 números de fallos coinciden uno a uno (tabla abajo).
- **Las líneas cambiadas sin mutante.** El mismo script cruza la tabla con `git diff -U0 main..d7964ca`: quedan 10 líneas sin mutar. Les he puesto dos mutantes míos (X1 y X2, abajo): ninguno abre un hueco.

O1 y O2 quedan bien, y el delta no toca nada de producción, tests, diccionario ni `azure-apps`.

**Nivel de rigor:** `critico`, declarado (disparador 3). Esta pasada marca lo que la principal dejó «pendiente»: la mutación (tabla, RM1-RM7, supervivientes) y la capa e2e.

## Puerta (C1)

`ARNES_SIN_CACHE=1 bash harness/init.sh` sobre `d7964ca`: **exit 0**, «ENTORNO LISTO». Esta vez no cae `test_f059_r9`, así que la vía escrita de la pasada 1 ya no hace falta.
- **Suite:** `14341 passed, 2596 skipped` en 5233,70 s (1:27:13). Son 2 más que los 14.339 de la pasada 1: los casos de R20 que barren `review_F-172.md` y `mutacion_F-172.md`.
- **Sin caché:** ninguna línea «(caché: …)».
- **Puertas:**
  - `PUERTA COBERTURA: N/A (F-172 no cambia líneas Python de producción frente a main)`;
  - `TAMAÑO` [OK] (impl 160/220; la review medida era la de la pasada 1);
  - `CARRIL` N/A y `CAPA E2E: N/A`;
  - rama [OK];
  - `ruff`: 441 avisos, deuda previa que no bloquea.
- **Árbol limpio después** (`git status`: solo los dos `mutacion_*.json` previos).

## Mutación: tabla MANUAL (C4 bis)

| Punto | Estado |
|---|---|
| Alcance automático | [x] Recalculado sobre `d7964ca`: `alcance_de_feature("F-172", base="main", rama="d7964ca")` da `lineas={}`. El cero es por diseño (prueba de control de la pasada 1: 289 mutantes en los `.py` del diff y 0 en el SQL) |
| Tabla MANUAL | [x] Una fila por mutante, con `fichero:línea`, texto exacto y nº de fallos; las 86 comprobadas contra el fichero; 14 reproducidas |
| NO VÁLIDA / base rota | [x] Ni cabecera ni fila. La base va en verde antes y después: 164 passed y 3 skip en la del implementer (`3f2cb2d`), 165 y 3 en la mía (`d7964ca`). El test de más es el caso de R20 que barre el propio `mutacion_F-172.md` |
| Supervivientes | [x] Cero; no hay ninguno que reproducir ni que analizar |
| RM1 · SHA | [x] En el fondo: se midió sobre `3f2cb2d` (completo, `3f2cb2d5168aa4b7716f6350a87f76a337cca890`), y `git diff 3f2cb2d..d7964ca` no toca `etl_sigrid/`, `config/`, `tests/`, `docs/`, `harness/` ni `CLAUDE.md`: el alcance medido es el que reviso. Mi reproducción sobre `d7964ca` da los mismos fallos. La tabla pone el SHA abreviado y sin la fila «SHA de HEAD medido» (O6) |
| RM2 · tiempos, regla de 60 s y coste por mutante | N/A: son reglas sobre el informe de la herramienta, y la tabla MANUAL no trae tiempos. Lo que C4 bis pide en su lugar es la reproducción literal, hecha. Mis tiempos son coherentes: base 5,0 s (165 tests), cada mutante entre 3,9 y 5,5 s |
| RM3 · equivalentes muertos | [x] Cuatro de los reproducidos no cambian el resultado del `SELECT`: M02 (`WITH RECURSIVE` sin recursión), M12 y M20 (un `LEFT JOIN` que anula el `WHERE` o el `JOIN` siguiente) y M14 (`DISTINCT` dentro de un `UNION`). Mueren por R5 (`cada_cte_es_la_de_f127[08\|10-…]` y `la_temporal_…`), que fija el texto de la copia de F-127, con la base en verde antes y después: no es una suite roja. Es el caso de la nota de la pasada 1 (tests sobre el texto) |
| RM4 | [x] Es la reproducción: subconjunto de F-172, sin `-x`, sobre una copia de mi scratchpad |
| RM5 · equivalentes declarados | N/A: la tabla no declara ninguno, así que no hay muestra que elegir |
| RM6 · código defensivo | N/A: después de la campaña no cambia código (el delta no tiene producción) y ningún mutante muere quitando una guarda |
| RM7 · orden | N/A, como en la pasada 1: R5 es un orden dentro del fichero, no una puerta delante de un colaborador |
| Capa e2e | N/A: `CAPA E2E: N/A`, no hay `harness/servicios.json` |
| «Evidencias» del impl | [x] La fila de mutación dice 86/86 y remite a la tabla (`d7964ca`) |

**Reproducción.** Mi script aplica cada sustitución en la línea declarada, comprueba que el original sale una sola vez, corre `python -m pytest tests/test_f172_sql.py tests/test_f172_diccionario.py -q -p no:cacheprovider --tb=no -rf` sin `-x` y restaura los bytes; al final, `cmp` contra `git show d7964ca:` sale idéntico. «Fallos» = tests de F-172 en rojo.

| Id | Línea | Fallos tabla / míos | Cae |
|---|---|---:|---|
| M02 | 01:153 | 2 / 2 | R5 `la_temporal_selecciona_la_cte_cp`, `…_no_tiene_mas_cte_que_las_cuatro` |
| M12 | 01:170 | 2 / 2 | R5 `cada_cte_es_la_de_f127[08\|10-centro_cp]` |
| M14 | 01:175 | 2 / 2 | R5 `[08\|10-cp]` |
| M16 | 01:177 | 2 / 2 | R5 `[08\|10-cp]` |
| M20 | 01:181 | 2 / 2 | R5 `[08\|10-cp]` |
| M23 | 01:183 | 2 / 2 | R5 `[08\|10-cp]` |
| M32 | 01:651 | 1 / 1 | R1/R6 `ids_codigos_y_ceros_a_nulo[factura_lineas]` |
| M38 | 01:653 | 1 / 1 | R3 `el_nombre_de_una_cr_va_enmascarado[factura_lineas]` |
| M47 | 01:656 | 1 / 1 | R1/R6 `[factura_lineas]` |
| M52 | 01:511 | 2 / 2 | R4 `el_nombre_de_una_cp_va_enmascarado` y R3/R4 `solo_dos_case…` `[albaran_lineas]` |
| M56 | 01:660 | 2 / 2 | R2/R7 `tres_left_join…[factura_lineas]` y R6 `ninguna_union_por_el_campo_crudo` |
| M63 | 02:46 | 1 / 1 | R9/R10 `las_21_de_siempre_y_las_siete_al_final[CONTRATO]` |
| M70 | 02:54 | 1 / 1 | R9/R10 `[CONTRATO]` |
| M86 | 02:131 | 1 / 1 | R9/R10 `[FACTURA]` |

**Las 10 líneas sin mutante.** Son 7 de andamiaje de las CTE (`centros_cp AS (`, `centro_cp AS (`, `cp AS (`, tres `),` y el `)` de cierre, en 01:158-188) y las 3 comas añadidas detrás de `necesidad_linea_id` (01:285, 502 y 649), que hacen falta para colgar las columnas nuevas.
- **X1**, 01:159: `centros_cp AS (` → `centros_cq AS (`. **3 fallos**, todos de R5.
- **X2**, 01:285: `necesidad_linea_id,  -- dncpro` → `necesidad_linea_id   -- dncpro`. **0 fallos en F-172**; solo lo caza el sello de F-073 (`test_f073_r23_no_toca_el_sql_de_documentos_de_compra`).
- **X2 no es un superviviente.** Es un mutante que no parsea (`… AS necesidad_linea_id NULLIF(l.cueide, 0) …`), lo mismo que un mutante que no compila, y la mutación lo descarta igual.
- **No puede dar un número falso en silencio.** El `build-compras` fallaría y la noche saldría con código 1. Las comas de `02` (M63, M71, M79) se mutaron borrando la línea entera, y por eso sí mueren.

## O1 y O2, y el alcance del delta

- **O1, cerrada (`fb75805`).**
  - La línea 7 de `requirements.md` ya dice que D1-D7 están decididas y que D7 es la opción (a).
  - R15 lleva su nota de implementación con las cuatro cifras que medí en Azure (ALBARAN, PROFORMA, NOTA y OTRO).
  - Las 18.043 son lo que se perdería con solo 'ALBARAN'. Con la regla implementada solo se pierde la línea OTRO.
- **O2, cerrada (`d6f2b6f`).**
  - T9 en `tasks.md` y el punto 3 de `current.md` ya no usan el mayor analítico: recalculan las 891 CP desde `raw` con la CTE `cp`.
  - El texto de esa CTE, normalizado, es idéntico al de `01_documentos.sql:153-188` en los dos sitios (comprobado por script), y no queda ningún `es_contrapartida` suelto.
  - La consulta lee `cuenta_analitica_linea_id`, que solo existe tras la nocturna con la imagen nueva. Es correcto en una MANUAL de después del despliegue.
- **Nada fuera de alcance.** El delta son 5 ficheros, 155 líneas añadidas y 17 borradas:
  - `current.md`: T9 y T12;
  - `impl_F-172.md`: «Evidencias» y T12;
  - `mutacion_F-172.md`: nuevo;
  - `requirements.md`: O1;
  - `tasks.md`: O2 y T12.

  Ni producción, ni tests, ni diccionario, ni `azure-apps`.

## Checkpoints

| Bloque | Estado |
|---|---|
| **C1** | [x] exit 0 sin caché, 14341 passed (sección Puerta) · [x] los siete ficheros |
| **C2** | [x] una activa (F-172, `in_review`), en su rama · [x] `current.md` al día con T9 y T12 (sigue grande: O4) |
| **C3 / C3 bis / C3 ter / C3 quater** | Sin cambios desde la pasada 1: el delta no toca código, `docs/referencia/` ni `azure-apps`. C3 ter: D7, ya escrita como decidida (O1) |
| **C4** | [x] La trazabilidad no cambia (el delta no toca tests): R1-R22 con test y R23/R24 MANUAL en T9/T10, con su comando ya corregido (O2) |
| **C4 bis** | [x] rigor, fase RED, cobertura y «Evidencias» (pasada 1) · [x] mutación, con la tabla MANUAL de arriba · N/A justificado: RM2, la regla de 60 s y el coste por mutante, RM5, RM6, RM7, la capa e2e y la capa local |
| **C4 ter** | N/A: no hay `rutas_sensibles.json` |
| **C5** | [x] T1-T8, T11 y T12 en `[x]`; T12 ya con commits `F-172 T12:` (`7488ceb`, `d7964ca`) · T9 y T10, MANUAL y abiertas para el humano · [x] sin temporales nuevos (los dos `mutacion_*.json` son previos y no los he tocado) |

**Cobertura requisito → test:** la de la pasada 1, sin cambios. Es la tabla «Trazabilidad» de `progress/impl_F-172.md`:
- `test_f172_sql.py`: R1-R12, R19 y R20;
- `test_f172_diccionario.py`: R13-R18, R21 y R22;
- MANUAL: R23 y R24 (T9 y T10).

## Observaciones (no bloquean)

- **O3, O4 y O5 siguen abiertas**, para el humano o el líder:
  - O3: `compras.vencimientos.cuenta_contable_nombre` no tiene máscara (hoy, 0 filas CR);
  - O4: hay que purgar `current.md`;
  - O5: el `push` de `azure-apps` arrastra commits de otros proyectos, así que antes hay que hacer `pull`.
- **O6 · Forma de la tabla MANUAL.**
  - El SHA va abreviado y sin la fila «SHA de HEAD medido».
  - La regla «una mutación por cada línea lógica de SQL cambiada» deja 10 líneas sin decir cuáles ni por qué. Las dos cosas las he verificado yo, arriba.
- **O7 · «Incluye los 18 del reviewer»** son 17 más un análogo. Mi M17 (la máscara CP de 01:294) está como M39, sobre la máscara CR de 01:290. Mi M17 ya murió en la pasada 1 con 2 fallos, así que la evidencia existe; solo falla la frase.

## Automejora (propuesta, no aplicada)

**`CHECKPOINTS.md`, C4 bis, la tabla MANUAL:**
- Que declare el SHA completo.
- Que liste las líneas cambiadas que quedan sin mutante, con su motivo (andamiaje, coma que no parsea), para que «una por línea» se pueda comprobar.
- Mi `verificar_tabla.py` lo comprueba en segundos: es candidato al `mutar_sql.py` común de F-095 (`harness/` y `arnes-base`).

**De la pasada 1, siguen pendientes de tu aprobación:**
- En `critico`, un alcance vacío de SQL no cierra la mutación sin la tabla MANUAL.
- RM3, con tests sobre el TEXTO: un mutante equivalente en comportamiento muere legítimamente.
