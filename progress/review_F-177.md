<!-- progress/review_F-177.md -->
Revisión de evidencias desde `cd957c68` (código aprobado en `f54ecd03`): `git diff cd957c68..8d000f32` entero, HEAD `8d000f32`.
# F-177 · Review, pasada de evidencias · APPROVED

**Principal (pasada 2, `cd957c68`): APPROVED**, condicionado a la puerta del líder (T21) y a la mutación (`git show cd957c68:progress/review_F-177.md`).

**Veredicto de esta pasada: APPROVED.** Las dos condiciones se cumplen: la puerta completa está en verde
y la he leído entera, y la evidencia de mutación se sostiene. He reproducido yo los 7 mutantes de dominio
y 4 de los 7 del SQL (con M4), en una copia desechable, y he comprobado la equivalencia de los dos
declarados equivalentes. El delta no toca código.

## Nivel de rigor

`critico`, declarado en `features.json`. Exige fase RED, cobertura de lo cambiado ≥ 90 %, mutación (uno por
línea, cero supervivientes sin justificar y aceptados por el humano), RM1-RM7 y MANUAL con su comando.
e2e, informativa. Sin `rigor.local.json`.

## El delta `cd957c68..8d000f32`

- **Ficheros**: `progress/current.md`, `progress/impl_F-177.md`, `progress/mutacion_F-177.md` (nuevo) y
  `specs/.../tasks.md` (T19 y T21 a `[x]`). **No toca código, SQL, YAML ni tests**: lo aprobado no queda
  invalidado, y el alcance de la campaña es el mismo (ver RM1).
- **Observación 1: hecha.** «Evidencias» dice 95 funciones (19/35/32/9) y diccionario 32. Las he contado
  con `grep -c '^def test_'`: cuadran.
- **Observación 2: hecha.** `current.md` dice que la consulta de `v_previsiones_vivas` de T16 solo está ahí.
- **Observación 3: hecha.** `current.md` avisa de que el 7,04 y el «7,0 M€» del borrador salen del FIFO
  por línea, no de la vista, y de qué tiene que decir el correo si sale. El correo sigue sin enviar (D6).
- **Observación 6 (M4): resuelta**, con la aceptación del humano (ver «Mutación»). Sin secretos en el delta.

## La puerta (C1)

No la he lanzado: el worktree no tiene `.env`, así que saldría roja por eso. He leído entera la salida del
líder (`ARNES_SIN_CACHE=1 bash harness/init.sh`, copia principal, 2026-12-26, `…/tasks/b5y7cjnl9.output`).
Da exit 0, `16620 passed, 2920 skipped` en 12.649,48 s, y `ENTORNO LISTO`. También salen
`PUERTA COBERTURA` OK al **100,0 % (28/28, umbral 90 %, `critico`, base `8c172123f9`)**, `PUERTA TAMAÑO`
OK, `CAPA E2E` N/A, `.env` presente y ninguna línea `SALIDA CORTA`. La rama era `tmp/puerta-f177`, ya
borrada, así que su SHA no se puede leer. Que era `cd957c68` lo confirma la propia salida:
`PUERTA TAMAÑO` mide `review 138/140` e `impl 205/220`, que son exactamente los de `cd957c68`.
**No hace falta repetirla sobre `8d000f32`**, porque el delta solo cambia papeleo. En su lugar he corrido:
- `python -m harness.tamano --feature F-177`: OK (impl 209/220).
- Los 75 ficheros de `tests/` que citan `current.md`, `tasks.md` o `impl_/review_/mutacion_F-`, más
  `test_estados`, `test_backlog_md` y los cuatro de F-177, con la sandbox: `12 failed, 3697 passed, 122
  skipped` en 55 min. Los 12 (`f066` r15 y once de `f078` r6/r7) son de `SigridApiSettings` («Field
  required», sin `.env`), y pasan en la puerta del líder. Los de F-177 pasan todos, también los 60 de la
  sandbox.

## Mutación (C4 bis, RM1-RM7)

**La campaña automática no vale como evidencia, y el informe lo dice**: 7 timeouts y 0 veredictos
(`--timeout 2400` frente a una base de 3.004,5 s). Su «Ninguno: cada mutación aplicada la cazó» está
anulado por escrito en la cabecera. No lleva «⚠ CAMPAÑA NO VÁLIDA», y «Sin veredicto (base rota)» es 0:
la base corrió y salió verde. **La sustituye el juicio a mano**, aceptado por el humano el 2026-12-27
(«Ok» a la pregunta literal del líder, con el precedente de F-176).

- **Totales recalculados por mí** (`alcance_de_feature('F-177', base='main', rama='HEAD')` y
  `generar_mutantes`, cálculo puro): 5 ficheros, **103 líneas**, **8 mutantes** (3 + 5) y **7 candidatos**
  con uno por línea. Coinciden con el informe. Los operadores y el texto original → mutado de las 7 filas
  son los del generador. Línea 475: el sorteo eligió `strict=False` y dejó fuera `lineas[i][1]` → `[2]`.
- **Ficheros sin mutantes: prueba de control.** Sin exclusión de alcance, el generador saca 97 mutantes de
  `build_stg_step.py`, 31 de `build_tesoreria_step.py` y 1.362 de `main.py`, así que el cero es legítimo.
  He leído las tres declaraciones (docstring, comentario y el literal de la lista y de la cabecera) y
  cuadran con el diff. Los tests que citan existen. Ninguna está en `PENDIENTE`.
- **Juicio a mano reproducido entero** en una copia `git archive 8d000f32` de mi scratchpad, siguiendo los
  pasos del informe. Base 72 passed, antes y después:

| Fichero:línea | Mutación | Informe | Mío |
|---|---|---|---|
| `clase_albaran.py:48` | `or ""` → `and ""` | 44 failed | 44 failed (6 funciones) |
| `clase_albaran.py:49` | `in r` → `not in r` | 59 failed | 59 failed (6) |
| `clase_albaran.py:51` | `in r` → `not in r` | 45 failed | 45 failed (6) |
| `proyeccion_caja.py:468` | `not in` → `in` | 10 failed | 10 failed (10) |
| `proyeccion_caja.py:471` | `*` → `//` | 10 failed | 10 failed (10) |
| `proyeccion_caja.py:473` | `==` → `!=` | 6 failed | 6 failed (6) |
| `proyeccion_caja.py:475` | `strict=True` → `False` | 72 passed, equivalente | 72 passed |
| `proyeccion_caja.py:475` (extra, no sorteado) | `lineas[i][1]` → `[2]` | — | 8 failed: muerto |

- **El equivalente `strict=False` lo es.** `neto_fifo` (`proyeccion_caja.py:430-452`) añade un resto por
  cada entrada en las dos ramas del bucle: el `zip` siempre recibe longitudes iguales.
- **SQL a mano, contra una sandbox PG 16 mía** (`initdb` desechable, puerto 55178; base 60 passed en la
  sandbox y 93 en `test_f177_sql`). M4 da 60 passed en la sandbox y 1 failed en el test de texto. M3 da 3
  fallos, M1 60 errores (la guarda R18) y R2 5 fallos: los cuatro, como en el informe.
- **M4 es equivalente en el contenido de las tablas**, y lo he razonado sobre el SQL. Las REIMPUTACION que
  dejaría pasar caen en `_alb_fifo` en su propia partición, porque las ventanas parten por `x.clase`.
  Ningún `INSERT` las lee (filtran `NORMAL`, en la línea 174, y `PREVISION`, en la 201). La guarda de
  líneas no puede saltar con ellas: `compensado = min(p, max(0, N - acumulado))` está siempre en
  [0, bruto]. Solo lo caza `test_f177_r15_cada_linea_lleva_su_clase_y_fuera_las_reimputaciones`, de texto.
  Aceptado por el humano el 2026-12-27, sabiendo eso.
- **RM1 · [x].** Medido contra `cd957c686bf08c82fd4bfcda3155f0618c2dc0ab`. Desde entonces solo cambian
  ficheros de `progress/` y `specs/`, y ninguno está en el alcance. El juicio a mano corrió sobre
  `cd957c68` (líder e implementer) y sobre `8d000f32` (yo), con el mismo código.
- **RM2 · [x].** 7 × 4.546,2 = 31.823 s, que es el «Tiempo total». La media pasa de la base porque cada
  timeout agota sus 2.400 s y además se revalida. Es coherente. Pasa de 60 s, así que no he reejecutado
  la campaña, que no daría veredicto con ese `--timeout`. La he sustituido por la reproducción de arriba.
- **RM3 · [x].** Ningún equivalente sale muerto en el juicio de comportamiento. M4 lo mata solo un test
  que lee el TEXTO del SQL: no es una suite roja por su cuenta ni un informe falso, y el humano lo aceptó
  sabiéndolo. Con la suite entera, una campaña lo daría como MUERTO, y eso no invalida nada (ver la
  propuesta 1).
- **RM4 · [x]** (subconjuntos de F-177 en la copia). **RM5 · [x]**: los dos equivalentes, reproducidos.
- **RM6 · N/A.** No se ha quitado ninguna guarda: el delta no toca código.
- **RM7 · [x].** R19 es un orden: la guarda de entrada va antes de vaciar ninguna tabla. En la copia he
  bajado la guarda de entrada por debajo del `TRUNCATE tesoreria.albaranes_pendientes_neto`, y con los
  tests de F-177, sin `-x`, caen 3: `test_f177_r17_r18_orden_guarda_truncate_insert_guarda`,
  `test_f177_r19_la_guarda_de_entrada_exige_la_funcion` y el de comportamiento
  `test_f177_sandbox_r19_sin_la_funcion_falla_y_conserva_las_filas`. Los tres son de la feature.
- **Supervivientes**: ninguno sin justificar (475 y M4, equivalentes, demostrados y aceptados por escrito).

## Checkpoints (la feature entera; lo de la principal sigue en pie)

- **C1 · [x].** La puerta del líder está en verde y la he leído entera (arriba). El delta es papeleo, y
  sus tests están en verde.
- **C2 · [x].** Una sola feature activa. No he tocado el estado en `features.json`.
- **C3 · [x]** (sin código ni secretos en el delta). **C3 bis · N/A** (no toca `docs/referencia/`).
  **C3 ter · [x]** (aceptación del 2026-12-27 con fecha y texto). **C3 quater · [x]**, como en la principal.
- **C4 · [x].** Cada R tiene su test, y pasan. R27 y R28 son MANUAL (T16-T18), tras el despliegue, con
  su comando en `tasks.md` y en `current.md`.
- **C4 bis.** Rigor [x]; fase RED [x] (principal); **cobertura [x]**, al 100,0 %; «Evidencias» [x], con
  los cuatro números y la capa e2e; **mutación [x]** (arriba); capa e2e N/A, porque ningún requisito
  lleva `(capa: e2e)` y `CAPA E2E` sale N/A. **C4 ter · N/A**: no hay `harness/rutas_sensibles.json`.
- **C5 · [x].** T1-T15 y T19-T21 están en `[x]`, con sus commits. **T16-T18 siguen abiertas por
  diseño**: son MANUAL tras la primera nocturna con la imagen nueva. Para el cierre, consta el aviso a
  Control de Costes (D6), antes de desplegar.

## Observaciones (no bloquean)

1. **Para el humano**: el correo de D6 antes de desplegar, T16-T18 tras la nocturna y los dos push.
2. **El informe de mutación conserva la frase «Ninguno: cada mutación aplicada la cazó»** de la
   herramienta. Está anulada por escrito en la cabecera, pero leída suelta engaña. Ver la propuesta 2.
3. **Siguen en pie las observaciones 4 y 5 de la principal** (`build_compras_step.py:24`; `current.md`).

## Propuestas de automejora (para el humano; no aplicadas)

1. **RM3 en `reviewer.md`**: añadir «Salvo que lo mate solo un test que lee el TEXTO del fichero mutado
   (SQL, YAML): entonces es equivalente en comportamiento, se declara así y necesita la aceptación del
   humano». M4 lo muestra, y F-176 también.
2. **`harness.mutacion`**: si todos los evaluados son timeout, que el informe lleve «⚠ CAMPAÑA NO VÁLIDA»
   en lugar de «Ninguno: cada mutación aplicada la cazó», y que avise cuando `--timeout` quede por debajo
   de la línea base medida.
3. **Sigue en pie la propuesta 2 de la principal** («C1 condicionado» cuando el reviewer no puede pasar la
   puerta). Aquí se resolvió leyendo la salida entera del líder, y su SHA se dedujo de `PUERTA TAMAÑO`
   porque la rama temporal ya no existe. Propuesta: que la puerta imprima el SHA de HEAD, además de la rama.
