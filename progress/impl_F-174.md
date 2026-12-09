<!-- progress/impl_F-174.md -->
# F-174 · Informe del implementer (rigor `documental`, sdd=false)

Observaciones O7 y O8 de `progress/review_F-173.md`, por orden del humano del
2026-12-09. Rama `feature/F-174-observaciones-f173`.

## Hecho

- **O7**: `test_f173_toda_cifra_publicada_esta_en_su_origen` ya no compara por
  subcadena. `_cifras_huerfanas` compara cada cifra publicada contra el
  CONJUNTO de cifras del origen (`_cifras_enteras` = `CIFRA.findall` sin el
  punto de miles, en los dos lados). Control permanente nuevo:
  `test_f173_control_un_trozo_de_otra_cifra_no_pasa`, que elige de forma
  dinámica un trozo de 3 dígitos de una cifra mayor del origen de
  `DM-SERIE-MAXIMO-ARRASTRA` que no sea cifra por sí mismo y comprueba que sale
  huérfano. Es el único código tocado y es de test.
- **O8 (a)**: `DM-SERIE-MAXIMO-ARRASTRA.motivo`: «se corrigió 44 s después
  según `hor`».
- **O8 (b)**: la frase se buscó en toda la fuente (`config/sigrid_conocimiento/`
  y `config/diccionario/`): aparece en dos reglas de `modelo.yaml`.
  - `DM-LOG-AUDITORIA.regla`: «No está demostrado que un cambio en `sercon`
    (las series) deje o no rastro en `log`: en enero de 2026 no hubo filas de
    `log` con `tab` `ser%`, pero no se conoce un cambio de serie de ese mes con
    el que contrastarlo.»
  - `DM-SERIE-MAXIMO-ARRASTRA.motivo` decía «Ni el error ni el salto tocaron
    `sercon`», apoyado en la misma q31: ahora «Ni el error ni el salto dejaron
    filas de `log` con `tab` `ser%`» (el error es del 23-01 y q31 cubre todo
    enero: es exactamente lo medido).
  - `progress/explore_F-173_log.md`: el título de §4 pasa de «Una serie
    cambiada no deja rastro» a «Filas de `log` de las series en enero (q31)», y
    §7 recoge los dos puntos (sercon no demostrado; 44 s de `hor`).
- **Regenerado**: `python main.py generar-conocimiento-sigrid` cambió solo
  `datamart_modelo.yaml`; `--comprobar` → `OK: 3 ficheros al dia` (rc 0).
- **azure-apps**: `git pull --rebase` antes de regenerar («Already up to
  date»); antes del commit, `fetch` + `HEAD..@{u}` = 0 (el `pull --rebase` con
  el árbol sucio se niega); tras el commit, `pull --rebase` «Current branch main
  is up to date». Commit **`588ad2d`**, solo
  `sigrid_conocimiento/datamart_modelo.yaml` (10+, 8-). **Sin push.**
- **`progress/current.md`**: entrada de F-174; pendientes de F-173 cerrados
  (merge `57d694f`, push de azure-apps hecho por el humano, README de
  `sigrid-api` en azure-apps `ec6292b`; O7/O8 en F-174, O9 coste aceptado); y
  la constancia de que la nocturna ya no avisa
  `apply_grants_administrativo_inexistente` (comprobación del líder en
  `_meta.etl_runs`, del 30-11 al 09-12). El recuento «339 objetos, 2973
  columnas y 170 de consumo» no se tocó.

## Ficheros

- `tests/test_f173_conocimiento_sigrid.py`: `_cifras_enteras`, comparación por
  conjunto en `_cifras_huerfanas`, test de control nuevo.
- `config/sigrid_conocimiento/modelo.yaml`: tres frases (O8).
- `progress/explore_F-173_log.md`: título de §4 y dos puntos en §7.
- `progress/current.md`, `progress/impl_F-174.md`, `harness/features.json`
  (estado `in_review`).
- `azure-apps/sigrid_conocimiento/datamart_modelo.yaml` (generado, commit
  aparte `588ad2d`).

No se tocaron `.env`, `progress/mutacion_F-164.json` ni
`progress/mutacion_F-171.json`.

## Commits

- `ea0aa40` F-174 T1: test de cifras por números enteros (O7).
- `9dee596` F-174 T2: frases de `dbo.log` (O8).
- `56ec3e1` F-174 T3: `current.md`.
- F-174 T4: informe y estado `in_review`.

## Demostración O7: una cifra plantada que es trozo de otra mayor

Copia desechable en memoria (no escribe en el repo ni en azure-apps), script en
el scratchpad de la sesión `plantar_trozo.py`, ejecutado desde la raíz del repo
con `python <scratchpad>/plantar_trozo.py`. Toma la regla generada
`DM-SERIE-MAXIMO-ARRASTRA`, cuyo origen es `progress/explore_F-173_log.md`, y le
añade al `motivo` « Son 787.» (`787` solo existe en el origen como trozo de los
`ide` `7872754`, `7872826`, `7872847`...).

Con el test VIEJO (antes de `ea0aa40`), salida real:

```
cifras del origen que contienen 787 : ['7872754', '7872826', '7872847']
787 es cifra entera del origen: False
sin plantar: []
plantada   : []
```

`plantada: []` = la cifra inventada pasa: el hueco de O7.

Con el test NUEVO, salida real:

```
cifras del origen que contienen 787 : ['7872754', '7872826', '7872847']
787 es cifra entera del origen: False
sin plantar: []
plantada   : ['787']
```

La cifra plantada sale huérfana, así que `test_f173_toda_cifra_publicada_...`
fallaría. Lo publicado sigue en verde: ninguna cifra legítima dejó de
encontrarse, no hubo que tocar fuente ni origen por esto.

## Tests

- `python -m pytest tests/test_f173_conocimiento_sigrid.py -q -k "cifra or
  trozo"` tras T1: **3 passed** en 14,43 s.
- `python -m pytest tests/test_f173_conocimiento_sigrid.py -q` tras T2 y la
  regeneración: **31 passed** en 26,61 s.
- `ruff check` del test: limpio. `ruff format --check` ya marcaba el fichero
  entero antes de F-174 (formato heredado de F-173); las líneas nuevas siguen
  el formato de ruff y no se reformateó el resto para no mezclar cambios.

## Salida de `init.sh`

`bash harness/init.sh` (repo principal, con `.env`), salida real, exit 0:

```
14376 passed, 2597 skipped, 2963 warnings in 7227.24s (2:00:27)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: N/A (F-174 es de nivel documental: no exige cobertura)
[OK] PUERTA TAMAÑO: F-174 dentro de los topes (impl 127/220)
[OK] PUERTA CARRIL: N/A (F-174 es de nivel documental: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: ...)
[OK] Rama actual: feature/F-174-observaciones-f173
ENTORNO LISTO. Puedes trabajar.
```

Ruff: 441 avisos de deuda previa (no bloquea). Se pasó sobre `56ec3e1`; después
solo cambian este informe, `features.json` (estado) y `BACKLOG.md`.

## Evidencias

Rigor `documental` (`harness/rigor.json`): sin fase RED, sin cobertura ni
mutación exigidas. La demostración con la cifra plantada (arriba) es la prueba
de O7 que pide el `acceptance`. Capa e2e: no aplica (sin interfaz).

## Fuera del alcance y pendiente

- O9 y O10 de la review de F-173: no se tocan (O9, coste aceptado).
- No se buscó un cambio de `sercon` fechado para cerrar la duda de O8 (b): la
  orden era rebajar la frase, no medir de nuevo.
- **Push del humano**: azure-apps `588ad2d` (`git -C <azure-apps> pull` y
  después `push`) y esta rama tras el merge.
