Revisión de evidencias desde 9c9ff64 (pasada 3)

# F-176 · Review de evidencias (pasada 3)

**Veredicto: APROBADO, condicionado a la decisión del humano sobre la mutación** y a cuatro arreglos de
papeleo antes del merge (sección «Condiciones»). Pasada principal: APPROVED en la pasada 2
(`progress/review_F-176.md`). **Nivel `critico`**, el declarado en `features.json`. Exige fase RED,
cobertura del 90 % y mutación con un mutante por línea, campaña completa hasta 100 candidatos y cero
supervivientes. La capa e2e es informativa y aquí no aplica.

**Recomendación al humano: aceptar la evidencia actual y no repetir la campaña.** Los motivos están en el
punto 2. La casilla de C4 bis «sin ⚠ CAMPAÑA NO VÁLIDA» queda `[ ]`. Solo la puede dispensar el humano, y
tiene que hacerlo **por escrito**.

## 1. Puerta completa (T14)

| Punto | Resultado |
|---|---|
| Delta desde el SHA de la puerta | `git diff --stat 9c9ff64..5e6ccac`: solo `progress/mutacion_F-176.md` y `progress/review_F-176.md`. No hay código, tests ni SQL. La puerta del líder sobre `9c9ff64` vale para HEAD |
| Resultado (log del líder) | 15228 passed, 2763 skipped, `[OK]` pytest con cobertura, **PUERTA COBERTURA 100 % (14/14, umbral 90 % del nivel)**, PUERTA TAMAÑO en verde, EXIT=0 |
| Primer intento | Rojo en `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`FileNotFoundError` en `nieto.pid`). Es el test de reloj que ya cita `progress/history.md` (F-171, aceptado por el humano). Se repitió la puerta **entera**, no solo ese test: correcto |
| No reejecutada por mí | Por encargo (sin `init.sh` ni Postgres). Además, el worktree no tiene `.env` y la puerta dura ~2 h 42 min. Doy por buena la evidencia del líder, como en F-166 |

C1 `[x]`. C4 bis, cobertura: `[x]`.

## 2. Mutación (T12)

| Punto | Resultado |
|---|---|
| Recálculo puro del alcance (`alcance_de_feature("F-176", base="main")`) | Base `bf8eb0a`, que es el `merge-base` con `main`: **3 ficheros, 109 líneas**. `build_tesoreria_step.py` 28 líneas y 0 mutantes, `efecto_procesos.py` 76 y **4**, `main.py` 5 y 0. **Coincide** con el informe |
| Candidatos (uno por línea) | 4 mutantes en las líneas 68 (×2), 70 y 74, así que **3 candidatos**, menos que el tope de 100: campaña completa. Coincide |
| Python de F-176 sin mutar | Ninguno. Todo el Python de producción del diff (`git diff main...HEAD`) cae en esos tres ficheros. A diferencia de F-166, **los mutantes caen en líneas de F-176**: `esquemas_del_paso`, código nuevo |
| Prueba de control de los ficheros sin mutantes | Con `generar_mutantes` sobre el fichero entero, `build_tesoreria_step.py` da 31 y `main.py` 1348: el generador funciona. **El cero es legítimo.** Las líneas en alcance son docstring, comentarios y dos `_SubStep(...)` de literales en `build_tesoreria_step.py`, y texto de ayuda de `click` en `main.py`. No hay operador que mutar |
| RM1 · SHA medido | `9c9ff643…`, completo. De ahí a HEAD solo cambia `progress/`: el alcance medido es el revisado |
| RM2 · tiempos | Base 4136,4 s. «Media por mutante juzgado con la suite entera» 3423,5 s, por debajo de la base y del mismo orden (−x con 3/3 muertos). 3 × 8616,3 = 25849 s, el «Tiempo total». Coherente. Pasa de 60 s: **campaña no reejecutada (7 h 11 min según el informe)** |
| **⚠ CAMPAÑA NO VÁLIDA** | **Sí.** La base salió verde al empezar y roja al terminar, en 6 tests de `tests/test_f019_plugin.py` (pytest hijo con tope de 240 s). «Sin veredicto (base rota)»: 0 |
| RM3 / RM5 | No hay equivalentes ni supervivientes: N/A con ese motivo |
| RM6 | No se quitó ninguna guarda: la guarda `is None` y la de `isinstance` siguen en el código y los mutantes que las atacan mueren |
| RM7 | Hecho en la pasada principal: 4 mutaciones de orden, todas muertas (`review_F-176.md`) |

**RM4 · Reproducción independiente** sobre una copia `git archive HEAD` en mi scratchpad, nunca en el
árbol, con `tests/test_f176_dominio.py`. Sin mutar: **17 passed**. Restaurado: 17 passed.

| Línea | Original → mutado | Resultado |
|---|---|---|
| 68 | `if restringido is None:` → `if not restringido:` (el candidato elegido) | **3 failed**, 14 passed |
| 68 | `if restringido is None:` → `if restringido is not None:` (el no elegido) | **10 failed**, 7 passed |
| 70 | `if not isinstance(restringido, bool):` → `if isinstance(restringido, bool):` | **11 failed**, 6 passed |
| 74 | `if restringido:` → `if not restringido:` | **3 failed**, 14 passed |

**4/4 muertos**, con los mismos recuentos de fallos que la tabla del líder (3, 11 y 3). Todos los mata un
test **de F-176**, sobre una base verde, sin la suite ajena de por medio.

**El SQL** (`00_setup`, `03b`, `03c`) queda fuera del generador, que solo muta Python. Lo cubren mis 33/33
manuales y las 4 de orden de las pasadas 1 y 2.

**Por qué recomiendo aceptar y no repetir:**

1. La invalidez significa una cosa concreta: un «muerto» puede deberse a una suite rota y no al mutante.
   Esa duda la despeja RM4 mutante a mutante. Los cuatro caen en el test de la propia feature y con la base
   en verde, verificado por dos personas por separado.
2. La rotura es ajena a F-176, que no toca `harness/` ni `tests/test_f019_plugin.py`, y esos tests no leen
   nada de la feature. Es dependencia del reloj con la máquina cargada. El líder la reprodujo en reposo,
   con otro test distinto del plugin: `TimeoutExpired` a los 240 s.
3. Repetir cuesta ~7 h de CPU y es probable que vuelva a caer igual. Mientras no se arregle
   `test_f019_plugin.py` (automejora 1), repetir no compra información.
4. El alcance es diminuto (3 candidatos) y lo he recalculado entero. No hay muestreo que validar.

**Si el humano prefiere repetir:** que la campaña excluya `test_f019_plugin.py` de la base o que
antes se arregle su reloj. Con la base igual de frágil, el resultado más probable es otro NO VÁLIDA.

## 3. `tasks.md`

| Tarea | Estado | Juicio |
|---|---|---|
| T1a-T1h, T2-T9, T13 | `[x]` | Correcto |
| T10, T11 | `[ ]` MANUAL (humano) | Correcto: contra la base, tras el merge. Comandos exactos en `tasks.md`. **Comprobar** que figuran en `progress/current.md` (C5), condición 4 |
| **T12** | `[ ]` | **Desmarcada**: la campaña se lanzó. Marcar `[x]` con la nota «NO VÁLIDA por base ajena; 3/3 (4/4) reproducidos en verde; pendiente de la aceptación del humano» |
| **T14** | `[ ]` | **Desmarcada**: la puerta salió en verde (EXIT=0). Marcar `[x]` |

## Checkpoints de esta pasada

- [x] C1 · `init.sh` en verde sobre el código de HEAD (puerta del líder, delta solo `progress/`).
- [x] C4 bis · cobertura 100 % de lo cambiado, 14 de 14.
- [ ] C4 bis · informe sin «⚠ CAMPAÑA NO VÁLIDA». **Motivo:** base rota por `test_f019_plugin.py`.
  Necesita la dispensa escrita del humano (recomendada) o repetir la campaña.
- [x] C4 bis · RM1, RM2, totales verificados de forma independiente (recálculo puro y RM4).
- [ ] C4 bis · «Ficheros sin mutantes» sin `PENDIENTE`. **Motivo:** las secciones de
  `build_tesoreria_step.py` y `main.py` siguen en `PENDIENTE`. La nota del líder lo explica en prosa,
  pero no rellena las secciones. El cero lo he comprobado legítimo con la prueba de control. Condición 1.
- [x] C4 bis · RM3, RM5 y RM6: N/A justificado (sin supervivientes ni equivalentes, guardas intactas). RM7 hecho.
- [ ] C4 bis · sección «Evidencias» del implementer con los cuatro números y los workers. **Motivo:**
  `impl_F-176.md` l. 202 y 205 siguen en «PENDIENTE» y «No ejecutado». Condición 2.
- [x] Capa e2e: N/A (no aplica: sin requisitos `(capa: e2e)`; informativa en `critico`).
- [ ] Tareas: T12 y T14 sin marcar. Condición 3.

## Condiciones (las hace el líder antes del merge; ninguna toca código)

1. `progress/mutacion_F-176.md`, «Ficheros sin mutantes». Sustituir cada `PENDIENTE` por la declaración:
   `build_tesoreria_step.py`: «docstring, comentarios y dos `_SubStep(...)` de literales. Sin operador.
   Control: 31 mutantes sobre el fichero entero. Los cubren `test_f037_paso` (lista exacta de `SUB_PASOS`)
   y el test de R8 de `test_f176_sql`». `main.py`: «texto de la ayuda de `build-tesoreria`. Control: 1348
   mutantes sobre el fichero entero».
2. `progress/impl_F-176.md`, «Evidencias» (l. 202 y 205). Mutantes 4, candidatos 3, muertos 3,
   supervivientes 0, workers 1, campaña NO VÁLIDA más RM4 4/4. Puerta: 15228 passed, cobertura 14/14,
   EXIT=0. Sin pasar de 220 líneas: se sustituyen las celdas, no se añaden filas.
3. `tasks.md`: T12 y T14 a `[x]`, con la nota de la tabla del punto 3.
4. `progress/current.md`: la cabecera de F-176 en su estado real (O6 de la pasada 2), y T10/T11 listadas
   con su comando exacto como MANUAL pendientes (C5).

Más la **decisión escrita del humano**: aceptar esta evidencia o repetir la campaña. Si acepta, el
veredicto pasa a APROBADO sin otra pasada. Si repite y sale válida con 0 supervivientes, también.

## Árbol

Las mutaciones se hicieron en `scratchpad/f176copia` (un `git archive HEAD`). Este worktree solo cambia
por este fichero. No se ejecutó `init.sh`, ni la campaña, ni nada contra Postgres.

## Automejora (propuesta, no aplicada)

1. **`tests/test_f019_plugin.py` y `test_f059_r9` no deben depender del reloj** de una máquina cargada.
   Ya los cita el líder: en dos features seguidas (F-171 y F-176) han tumbado una puerta o una campaña sin
   relación con ellas. Vale para `arnes-base`.
2. **`CHECKPOINTS.md`, C4 bis: prever la vía de este caso.** Una campaña NO VÁLIDA por base rota en tests
   que la feature no toca, con **todos** los mutantes generados (no una muestra) reproducidos por RM4 sobre
   base verde con su recuento de fallos, se puede cerrar con la aceptación escrita del humano sin repetir.
   Solo si los candidatos no pasan de ~10. Por encima, se repite. Hoy la casilla obliga a repetir siempre,
   aunque la repetición no aporte nada. Vale para `arnes-base`.
3. **`harness.mutacion`**: que la línea base de cierre que rompe la campaña diga si los tests rotos
   **importan algún fichero del alcance**. Si ninguno lo importa, el informe puede señalarlo como
   «rotura ajena» sin dejar de marcarlo NO VÁLIDA.
