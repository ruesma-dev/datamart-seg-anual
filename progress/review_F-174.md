<!-- progress/review_F-174.md -->
Revisión completa (pasada 1) · `git diff main..HEAD`, HEAD `e562313`

# F-174 · Review (rigor `documental`, sdd=false)

- **Veredicto:** APPROVED
- **SHA revisado:** `e562313` (rama `feature/F-174-observaciones-f173`).
- **Nivel de rigor:** `documental`, declarado en `features.json`. Exige C1-C3,
  C3 bis/ter si aplican y C5; sin fase RED, sin cobertura y sin mutación
  (`harness/rigor.json`). Excepción declarada en el `acceptance` por orden del
  humano (2026-12-09): toca un test (O7), y es el único código. Comprobado: el
  diff solo toca `tests/test_f173_conocimiento_sigrid.py` como código; no hay
  `harness/rigor.local.json`.
- **Validado contra:** los 5 `acceptance` de F-174, O7 y O8 de
  `progress/review_F-173.md` y `CHECKPOINTS.md`.

## Verificaciones independientes

1. **O7 (test de cifras).** Script propio en el scratchpad
   (`.../scratchpad/f174/plantar.py`): copia de `datamart_modelo.yaml` de
   azure-apps al scratchpad, planto trozos en el `motivo` de la copia y comparo
   la lógica vieja (subcadena, reescrita en el script) con la nueva
   (`_cifras_huerfanas` del repo). Salida real:
   - lo publicado: viejo `{}`, nuevo `{}` (sigue en verde);
   - `DM-SERIE-MAXIMO-ARRASTRA` + `872` (trozo de `7872754`...): viejo `[]`,
     nuevo `['872']`;
   - `DM-SERIE-MAXIMO-ARRASTRA` + `2826` (SUFIJO de `7872826`): viejo `[]`,
     nuevo `['2826']`;
   - `DM-LOG-AUDITORIA` + `2826`: viejo `[]`, nuevo `['2826']`;
   - control: `3444` sí es cifra entera del origen, pasa en las dos (correcto);
     `7.872` (no está en ningún lado) sale huérfano en las dos.
   No se ha relajado nada: el diff del test solo añade `_cifras_enteras`,
   cambia la comparación final de `_cifras_huerfanas` y añade
   `test_f173_control_un_trozo_de_otra_cifra_no_pasa`; el control previo
   (`98.765`, `123`) queda intacto y la normalización del punto de miles es
   simétrica (más estricta con decimales: `1580` no casa con `1580,5`).
   Árbol del repo y de azure-apps limpios tras la prueba (`git status`).
2. **O8.** Contrasté cada afirmación de `DM-LOG-AUDITORIA` y
   `DM-SERIE-MAXIMO-ARRASTRA` (`config/sigrid_conocimiento/modelo.yaml`) con
   `progress/explore_F-173_log.md`:
   - columnas y tipos (q21), `ope` 1/3/5/6/23/30 y 10/20/21 sin texto (§2),
     400 inversiones de `hor` (q23), `cod` actual (q27), `tex` `text` y sin
     `TRANSLATE` (q21, q3), `serconcod` vacía y `tam` 5 (q22, q7), el salto
     `00765` -> `34447`, el alta `34448` entre medias, `00861` y los 138
     renumerados del 26-01 (§5, §6, q19): cuadran.
   - «se corrigió 44 s después según `hor`»: es lo que dice §5 («44 s de
     `hor`») y §7 lo recoge. Resuelto.
   - `sercon`: estaba en las dos reglas, como dice el encargo; las dos
     rebajadas. `DM-LOG-AUDITORIA` lo da como no demostrado con el porqué
     (q31 = 0 filas `tab` `ser%` en enero, sin cambio de serie conocido para
     contrastar); `DM-SERIE-MAXIMO-ARRASTRA` dice ahora «no dejaron filas de
     `log` con `tab` `ser%`», que es exactamente q31 (enero entero cubre el
     23 y el 26). §4 retitulado y §7 con los dos puntos. Ninguna otra copia de
     la frase vieja en `config/`, `docs/` ni `azure-apps/sigrid_conocimiento/`.
3. **azure-apps.** `588ad2d` existe, aparte, solo
   `sigrid_conocimiento/datamart_modelo.yaml` (10+, 8-), con exactamente las
   tres frases de la fuente; `main...origin/main [ahead 1]`: **sin push**.
   `python main.py generar-conocimiento-sigrid --comprobar` → `OK: 3 ficheros
   al dia`, rc 0. Nada sensible en el diff: solo códigos de serie ya
   publicados en F-173; ni usuarios, ni proveedores, ni facturas, ni
   importes, ni secretos.
4. **`progress/current.md`.** Merge `57d694f` en `main` (y `dev`);
   `c047520`, `26ddae9`, `a924012`, `0be7161` y `ec6292b` (README de
   `sigrid_conocimiento`) en `origin/main` de azure-apps. La nocturna:
   consulta propia de solo lectura a `_meta.etl_runs` (cliente con
   `_bootstrap_done = True`, transacción `READ ONLY`): del 30-11 al 09-12, 13
   ejecuciones `apply_grants*` por noche, las 13 en SUCCESS, y todas las
   comprobaciones del perfil administrativo en `ok`; la nocturna del 29-11,
   13 ejecuciones en «no aplica» (las dos manuales de esa mañana, ya en `ok`).
   Cierto, con un matiz de número (observación 1). El recuento «339 objetos,
   2973 columnas y 170 de consumo» no se tocó y
   `test_f006_los_recuentos_de_current_son_los_de_hoy` PASA.
5. **La puerta.** `python -m pytest -q tests/test_f173_conocimiento_sigrid.py
   tests/test_f006_copias.py tests/test_f006_fuente_que_gobierna.py` →
   **375 passed** (91,7 s). `pytest tests -k recuentos` → **89 passed**.
   `ruff check` del test: limpio. No relancé `init.sh` entero: el diff no
   tiene cambios fuera de lo declarado (test, `modelo.yaml`, explore,
   `current.md`, informe, `features.json`, `BACKLOG.md`); el implementer
   aporta la salida real (exit 0, 14376 passed) sobre `56ec3e1`, y después
   solo cambian informe, estado y BACKLOG.

## Checkpoints

- [x] **C1** · `init.sh` exit 0 según el informe (salida real pegada); la
  verificación acotada que pide el nivel, hecha por mí y en verde. Ficheros
  del arnés presentes.
- [x] **C2** · Una sola activa (F-174 `in_review`), rama correcta, `current.md`
  con la entrada de la sesión, F-173 `done` con su resumen en `history.md`.
- [x] **C3** · Único código: el test, con su ruta en la primera línea, sin
  `print` ni TODO ni secretos ni dependencias nuevas. Hexagonal: N/A (no hay
  código de producción). Semántica Sigrid: N/A (no toca SQL ni importes).
- N/A **C3 bis** · No entra ningún documento de fuera.
- N/A **C3 ter** · No se atribuyen afirmaciones a personas (la orden del
  humano se cita en `features.json`, literal).
- [x] **C3 quater** · Cruza la frontera (azure-apps): solo el documento propio
  generado, commit aparte `588ad2d` citado en `impl_F-174.md`, sin push; lo
  cambiado son las tres frases de O8.
- N/A **C4 / C4 bis** · Nivel `documental`: sin fase RED, cobertura ni
  mutación. La prueba de O7 que exige el `acceptance` (cifra plantada en copia
  desechable, salida real) está en el informe y la he reproducido con otros
  trozos (prefijo, sufijo y en otra regla). Capa e2e: N/A (sin interfaz).
- N/A **C4 ter** · Ninguna ruta sensible.
- [x] **C5** · sdd=false: sin `tasks.md`; commits `F-174 T1..T4` uno por paso.
  Sin artefactos nuevos sin trackear (los dos `mutacion_F-1xx.json` son previos
  y fuera de la feature). `features.json` en `in_review`.

## Cobertura acceptance → evidencia

| Acceptance | Evidencia |
|---|---|
| Sin spec, informe | `progress/impl_F-174.md` |
| Test por enteros, falla con un trozo | `test_f173_control_un_trozo_de_otra_cifra_no_pasa` + `test_f173_toda_cifra_publicada_esta_en_su_origen`; demostración del informe y la mía (punto 1) |
| Frases de `dbo.log` = lo medido | punto 2; §4 y §7 de `explore_F-173_log.md` |
| `--comprobar` verde, commit aparte, sin push | punto 3 |
| `init.sh` verde + APROBADO | punto 5 y este informe |

## Observaciones (no bloquean)

1. `progress/current.md` (entrada F-171) dice «las 9 comprobaciones del perfil
   administrativo en «ok»». En `metadata` hay 9 claves con `administrativo`,
   pero dos son nombres (`rol_administrativo`, `login_administrativo`): las
   comprobaciones en `ok` son **7** (acceso, columnas, vigilados,
   filtraciones, pertenencias, verificacion, excepciones_sobrantes). Basta con
   cambiar «9» por «7» al cerrar.
2. `DM-SERIE-MAXIMO-ARRASTRA.resumen` dice «aunque viva segundos»: es una
   concesión del mecanismo (máximo + 1), no una cifra, pero su único apoyo
   medido son los 44 s de `hor`. Si se vuelve a tocar la regla, «aunque viva
   poco» diría lo mismo sin depender de `hor`.
3. «solo se ven en `cod` y en el `tex` de `log`» (misma regla) y «la tabla es
   muy grande» (`DM-LOG-AUDITORIA`) no tienen medición propia en el informe de
   exploración (lo primero se sostiene en que `serconcod` está vacía y
   `sercon` no tiene contador; lo segundo, en los `ide` de 7,8 millones).
   Heredadas de F-173, fuera del alcance de O8.

## Automejora (propuesta, no aplicada)

- Ninguna nueva. La propuesta de la review de F-173 (contrastar cada
  afirmación con su medición, no solo las cifras) sigue siendo la que habría
  cazado O8 y las observaciones 2-3.
