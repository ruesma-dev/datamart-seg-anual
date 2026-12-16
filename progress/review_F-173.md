<!-- progress/review_F-173.md -->
Revisión incremental desde 53e4191 (pasada 2), `git diff 53e4191..591dd88`

# F-173 · Review (pasada principal, ciclo 2 de 2)

- **Veredicto:** APPROVED (SHA aprobado: `591dd88`)
- **Pasada 1 (53e4191):** CHANGES_REQUESTED por H1 (worktrees de la campaña sin
  azure-apps), H2 (cifras y frases copiadas sin vigilar) y H3 (`medido` sin
  medición). Detalle en el historial de git de este fichero (`0defad7`).
- **Nivel de rigor:** `estandar` (declarado): fase RED, cobertura ≥ 80 % de lo
  cambiado; mutación INFORMATIVA (tras este APPROVED; H1 ya no la invalida).

## `ARNES_SIN_CACHE=1 bash harness/init.sh` (salida real, HEAD `591dd88`)

```
14375 passed, 2597 skipped, 2963 warnings in 2433.01s (0:40:33)
[OK] PUERTA COBERTURA: 94.9% de 293 líneas cambiadas cubiertas (278/293, umbral 80% ...)
[OK] PUERTA TAMAÑO: F-173 dentro de los topes (impl 218/220, review .../140)
[OK] PUERTA CARRIL: N/A · [OK] CAPA E2E: N/A (sin harness/servicios.json)
ENTORNO LISTO. Puedes trabajar.   (exit 0)
```

Sin caché de suites (C1). Coincide con el informe del implementer (14.375 passed).

## Comprobado de forma independiente

1. **H1, resuelto.** `git worktree add --detach %TEMP%\revisor_f173_p2\wk_0 HEAD`
   (sin `.env`, sin `SIGRID_*` en el entorno): `test_f173` → **30 passed**.
   Comprobado que los módulos se cargan del worktree y no del repo principal
   (`cs.RAIZ` = el worktree) y que `localizar_destino()` llega a
   `PycharmProjects\azure-apps\sigrid_conocimiento` por el worktree principal.
   **Control:** copia `git archive HEAD` en el scratchpad (no es repo git, sin
   azure-apps en sus ancestros) → **4 FAILED** (`no_diverge`, `ver_de_otros_duenos`,
   `codigos_son_unicos`, `todo_ver_generado`); con `SIGRID_CONOCIMIENTO_SIN_AZURE_APPS=1`,
   `26 passed, 4 skipped`. El test nuevo con `git worktree add` real en `tmp_path`
   trae su control (`None` sin azure-apps). Worktree retirado y `prune` hecho.
2. **H2, resuelto.** `test_f173_toda_cifra_publicada_esta_en_su_origen` ata cada
   cifra de ≥ 3 dígitos a su `R-*` de `parte_de`, a la ficha de `raw.yaml` o al
   informe de `progress/` que cita `medido`. **Cifras plantadas en la FUENTE**
   (copia desechable), una por tipo de origen: `5.202`→`5.209` (`parte_de`) FALLA;
   `1.502`→`1.503` (ficha `rcp`) FALLA; `34448`→`34999` (informe de progress) FALLA;
   una cifra nueva `7.777` FALLA. (`34448`→`34449` pasó, pero `34449` está de
   verdad en el informe, l. 115: plantada mal por mí, no fallo del test; ver O7.)
   **Frases:** re-medidas con `difflib` por frase contra la `R-*`: la 0,99 de
   `DM-FAS-MES-O-VERSION.motivo` ya no está; quedan 12 entre 0,75 y 0,90
   (máx. `DM-PARTIDA-CODIGO-REPETIDO.regla` 0,90): son adaptaciones del mismo
   hecho a nombres de Sigrid, y sus cifras ya las vigila el test (O9).
3. **H3, resuelto.** `progress/explore_F-173_log.md` (150 l.) trae las consultas
   (q1-q32, solo `SELECT`), los recuentos y lo que NO se pudo medir (§7). Los dos
   `medido` apuntan ahí, con puntos. Lo que no sostenía la medición se quitó:
   significado de `ope` 10/20/21, «misma `hor` en un formulario» (q32 = 0) y «`hor`
   ES la apertura» (queda como lo más probable). Cada cifra del texto publicado
   (400, 00861, 34447, 34448, 138, 34678, 00862, 00999) está en el fichero.
4. **Nada sensible.** Leído entero `explore_F-173_log.md`: ni `usu`, ni nombres de
   proveedor (`res` resumido), ni números de factura, ni importes; «una sola
   persona» sin nombre; «Acceso erroneo con usuario (…)» elidido. Solo códigos de
   serie de albarán, `ide`, fechas, horas y recuentos. Barrido de los tres
   `datamart_*.yaml` de azure-apps (CIF, NIF, NIE, IP, GUID, `@`, `€`, EUR,
   euros, millones, S.L./S.A., password/secret/token, `Server=`): 0, salvo
   «el euro» genérico en `DM-HORAS-NO-SON-HORAS` (sin cifra).
5. **`_meta` igual que en `main`.** `config/diccionario` no cambia desde
   `53e4191`; recalculado igualmente sobre `git archive main` y la rama:
   `filas_reglas` 24 (`dc0735f04188`), `filas_diccionario` 339 (`fc6be1929f6c`),
   `filas_contexto` 42 (`a358fdc72034`), idénticos. Solo `version` 85 → 86.
6. **`python main.py generar-conocimiento-sigrid --comprobar`** →
   `OK: 3 ficheros al dia en ...\azure-apps\sigrid_conocimiento`, exit 0.
7. **T8 (`main.py`), justificado y sin daño.** El comando solo lee el repo y
   escribe en azure-apps; no usa `settings` ni `_get_pg`/`_get_api`, y el
   callback ya hacía lo mismo para `version`. Sin él, los dos tests del CLI
   fallaban en los worktrees de la campaña (sin `.env`): es parte de H1 (era mi
   O6). Ruff: los 71 avisos de `main.py` son previos (mismos 71 en `53e4191`),
   ninguno en las líneas nuevas.
8. **O1, O2, O4 hechos.** `tablas_sueltas_no_avisadas` en `derivacion_sql`, usada
   por el test de F-006 y el generador, con su rama de error cubierta;
   `test_f006_copias.py` barre `config/sigrid_conocimiento/`; test de `ver:` de
   otros dueños a `DM-*`. O3 y O5 sin tocar, razonado en el informe.
9. **azure-apps.** `0be7161` solo toca `datamart_modelo.yaml` y
   `datamart_presupuesto.yaml`; commit aparte, árbol limpio, `[ahead 9]`, sin push.
10. **Árbol.** `git status`: solo `mutacion_F-164.json` y `mutacion_F-171.json`
    (ajenos, intactos). Ruff limpio en los `.py` nuevos o cambiados de F-173.

## Observaciones (no bloquean)

- **O7.** El test de H2 compara por subcadena (`c not in origen`): una cifra que
  sea trozo de otra mayor del origen pasa (`158` dentro de `1580`). Con el informe
  de progress entero como origen, el riesgo crece. Propuesta: comparar contra
  `CIFRA.findall(origen)` en vez de contra el texto.
- **O8.** Dos frases publicadas dicen algo más que su medición:
  (a) `DM-SERIE-MAXIMO-ARRASTRA.motivo` «se corrigió 44 segundos después»: el
  informe dice «44 s de `hor`», y la regla hermana dice que `hor` no es la hora
  de guardado; mejor «44 s según `hor`». (b) «Un cambio en `sercon` no deja
  rastro en `log`» se apoya en q31 (0 filas `tab` `ser%` en enero), que no
  demuestra que hubiera un cambio de serie ese mes: es un negativo sin caso.
  Venía de la pasada 1 (y de una observación previa del humano); anotarlo en
  §7 del informe o buscar un cambio de `sercon` fechado.
- **O9.** Quedan 12 frases parafraseadas (0,75-0,90) entre `DM-*` y su `R-*`; si
  una `R-*` cambia de sentido sin cambiar cifras, la `DM-*` no se entera. Es el
  coste aceptado de no partir las reglas mixtas; las cifras sí están atadas.
- **O10.** En la explicación del salto, 72 + 62 = 134 altas frente a 138
  renumerados (§5 y §6 del informe de exploración); el texto publicado solo
  afirma 138 (q19), que cuadra con `00862..00999`. Sin efecto en la regla.

## Checkpoints (estandar)

- C1 [x] init.sh sin caché en verde (salida arriba). [x] ficheros base.
- C2 [x] una activa (F-173), rama correcta, `features.json` y `current.md`
  coherentes (entrada de la pasada 1 corregida).
- C3 [x] hexagonal (generador en `infrastructure/diccionario`, CLI en `main.py`),
  ruta en línea 1 de los ficheros nuevos, sin prints, secretos ni dependencias.
  [x] H3: cada `medido` apunta a una medición real del repositorio.
- C3 bis N/A: no toca `docs/referencia/`. C3 ter [x] el criterio de empresa lleva
  fecha y origen. C3 quater [x] punto 9 (commit aparte, solo lo propio, sin push).
- C4 [x] H1: la suite pasa en un worktree de `%TEMP%` y falla donde no hay
  azure-apps. [x] trazabilidad (abajo), sin red ni BBDD en los tests.
- C4 bis [x] rigor declarado (`estandar`); [x] fase RED con salida real, también
  para las correcciones (3 FAILED contra el código anterior, en el informe);
  [x] cobertura 94,9 %; mutación y RM1-RM7: N/A por nivel (informativa, corre tras
  este APPROVED); [x] «Evidencias» completa, con fila «Capa e2e».
- C4 ter N/A: sin `harness/rutas_sensibles.json`. C5 [x] sin temporales propios
  (worktree retirado; scratchpad fuera del repo); `tasks.md` N/A (sdd=false,
  validado contra los `acceptance`).

## Cobertura acceptance → test

| Criterio | Test |
|---|---|
| 1 qué se lleva y qué no | `progress/impl_F-173.md` (tabla «Qué regla se lleva») |
| 2 fuente única, comando, formato | `..._cada_fichero_cumple_el_formato_del_readme`, `..._codigos_son_unicos_en_toda_la_carpeta`, `..._r_sigrid_con_sale_del_diccionario_sin_copia`, `..._el_comando_genera_y_comprueba`, `..._toda_cifra_publicada_esta_en_su_origen` (+ control) |
| 3 nombres de Sigrid, nada sensible | `..._el_texto_generado_usa_nombres_de_sigrid`, `..._el_validador_rechaza_lo_prohibido`; barrido a mano (punto 4) |
| 4 `_meta` sin cambio | sin test; verificado a mano (punto 5) |
| 5 no divergencia, copias en verde | `..._azure_apps_no_diverge_de_lo_generado`, `..._localiza_azure_apps_desde_un_worktree_fuera_del_repo`, `..._los_ver_de_otros_duenos_a_un_dm_existen`, `test_f006_copias.py` |
| 6 commit aparte en azure-apps | a mano (punto 9) |
| 7 init.sh y review | este informe |

## Automejora (propuesta, no aplicada)

- En `reviewer.md`, punto 2 del protocolo: cuando una regla publicada cita un
  informe de `progress/` como `medido`, leer ese informe y contrastar cada
  afirmación de la regla con lo que mide, no solo que exista (habría cazado O8
  en la pasada 1).
