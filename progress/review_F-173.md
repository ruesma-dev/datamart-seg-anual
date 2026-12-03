<!-- progress/review_F-173.md -->
Revisión completa (pasada 1), `git diff main...HEAD` con HEAD = `53e4191`

# F-173 · Review (pasada principal)

- **Veredicto:** CHANGES_REQUESTED
- **Nivel de rigor:** `estandar` (declarado): fase RED, cobertura ≥ 80 % de las
  líneas cambiadas y campaña de mutación INFORMATIVA (tras el APPROVED).

## `ARNES_SIN_CACHE=1 bash harness/init.sh` (salida real)

```
14367 passed, 2597 skipped, 2963 warnings in 4610.43s (1:16:50)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: 94.6% de 276 líneas cambiadas cubiertas (261/276, umbral 80% ...)
[KO] PUERTA TAMAÑO: progress/review_F-173.md: 148 líneas > tope 140
[OK] PUERTA CARRIL: N/A · [OK] CAPA E2E: N/A (sin harness/servicios.json)
1 comprobaciones fallidas.
```

El único KO era este informe (su borrador estaba en el árbol mientras corría);
recortado, `python -m harness.tamano --feature F-173` en verde. Medida aparte:
`conocimiento_sigrid.py` 94 % (sin cubrir l. 111, 131, 137, 159-166, 248, 285-6,
296, 305, 376), `derivacion_sql.py` 100 %.

## Comprobado de forma independiente

1. **`_meta` igual.** `filas_reglas`, `filas_diccionario` y `filas_contexto` sobre
   `config/diccionario` de `main` (`git archive`) y de la rama: 24 / 339 / 42
   filas, JSON idéntico (sha256 `dc0735f04188`, `fc6be1929f6c`, `a358fdc72034`
   en ambos). Solo cambian `version` 85 → 86 y `hash_fuente`.
2. **Derivación en un sitio.** `derivacion_sql.py` barre y lee; el test de F-006
   y el generador la importan. Solo se repite la comprobación de una línea del
   punto 4 (O1).
3. **`--comprobar`:** `OK: 3 ficheros al dia en ...\sigrid_conocimiento`, exit 0.
4. **`ver:`** (script sobre los 8 YAML, `sigrid-api` incluido): 0 códigos repetidos, 0 rotos.
5. **Sin azure-apps** (copia `git archive HEAD` en el scratchpad): 3 FAILED con
   el mensaje que dice cómo apagarlo; con `SIGRID_CONOCIMIENTO_SIN_AZURE_APPS=1`,
   `22 passed, 3 skipped` con el motivo. Hace lo que dice (pero ver H1).
6. **Texto generado** (leído entero y barrido): CIF, NIF, NIE, IP, GUID, `@`,
   `€`/EUR/millones, password/secret/token, `Server=` → 0. Nombre propio: solo
   «Construcciones Ruesma». Nombres del datamart: solo `config/diccionario/raw.yaml`
   como procedencia en `medido`. Habla de `dbo.log`, `dcapro`, `obrparpar.ide`.
7. **Frases rechazadas** de `test_f006_copias.py` en la fuente nueva y los generados: ninguna.
8. **Exclusiones.** `R-ALBARAN-ABSURDO`: `progress/spec_F-150.md:283` dice que
   588705 y 588733 ya no están en `raw.dcapro`. Las demás, razonadas en el informe.
9. **Commits del líder.** `45fcda0`: la sección de azure-apps dice hoy «desplegado
   y verificado el 2026-11-29» (`cffb01d`); el test sigue exigiendo login, grupo,
   secreto por nombre, F-171, las dos funciones y A1-A8: misma fuerza, estado
   actual; no rebaja. `3718062`: 339 objetos y 2973 columnas cuadran con
   `filas_diccionario`. `53e4191`: estado y BACKLOG. Correctos.
10. **azure-apps:** `c047520` (3 YAML + `datamart_seg_anual.md`), `26ddae9` y
    `a924012` (solo `datamart_*.yaml`): aparte, solo lo propio, `[ahead 8]`, sin push.

## Hallazgos que bloquean

**H1 · El test de no divergencia rompe toda campaña de mutación paralela.**
`harness/mutacion_paralela.py:380` crea los worktrees en el temp del sistema;
desde ahí `localizar_destino` no halla azure-apps y los tests FALLAN. Reproducido:
`git worktree add --detach %TEMP%\mutacion_revisor_*\wk_0 HEAD` + pytest de
`test_f173` → `3 failed, 22 passed` (`..._no_diverge...`, `..._codigos_son_unicos...`,
`..._todo_ver_generado_existe...`). La línea base de cualquier campaña —la de F-173
y las `critico`— saldría «⚠ CAMPAÑA NO VÁLIDA». El informe solo previó `.claude/worktrees`.

**H2 · Copias sin vigilar entre `config/sigrid_conocimiento/` y `config/diccionario/`.**
«El hecho medido que comparten» son frases y cifras en dos fuentes sin test que
las ate: si se vuelve a medir la `R-*`, la `DM-*` publica la cifra vieja (README
de la carpeta, regla 1). `difflib` por frases: `DM-FAS-MES-O-VERSION.motivo` 0,99
con `R-FAS-AMBIGUO`, `DM-PARTIDA-CODIGO-REPETIDO.regla` 0,90,
`DM-PROVEEDOR-INTRAGRUPO.motivo` 0,88 y 14 más entre 0,75 y 0,85. Cifras repetidas:
`DM-DESCOMPUESTO-ORIGEN` 10 (7.866, 42.958, 3.023…), `DM-PARTIDA-CODIGO-REPETIDO`
4 (5.202, 158, 4.437, 155), `DM-CODIGO-POR-EMPRESA` (84.233),
`DM-INCIDENCIA-SIN-FILA` (1.502) y `DM-APUNTE-OBRA-POR-CENTRO` (142).

**H3 · `medido` apunta a donde no está la medición.** `DM-LOG-AUDITORIA` y
`DM-SERIE-MAXIMO-ARRASTRA` citan «lectura de `dbo.log` … 2026-12-02
(progress/impl_F-173.md)», y ese informe no trae ni consulta ni resultado. Los
valores de `ope` y el salto `AC26/` 00861 → 34448 (2026-01-23, renumerado el
26) no están en ningún fichero del repositorio (grep de `34448`: solo la fuente
nueva). README, regla 3: «Cada regla dice dónde se midió».

## Cambios requeridos

1. **H1.** `conocimiento_sigrid.localizar_destino` (l. 366): si no halla
   azure-apps por ancestros, probar junto al worktree principal (padre de
   `git rev-parse --path-format=absolute --git-common-dir`). Así sigue fallando
   donde no hay azure-apps y funciona en la campaña. Test con un `git worktree
   add` en `tmp_path` (o el cálculo sobre un common-dir simulado).
2. **H2.** Copias vigiladas o fuera: un test en `test_f173` que, para cada regla
   con `parte_de`, exija que toda cifra de ≥ 3 dígitos de `resumen`/`regla`/`motivo`
   esté en el texto de esa `R-*`, y para `DM-APUNTE-OBRA-POR-CENTRO` y
   `DM-INCIDENCIA-SIN-FILA`, en la ficha de `raw.yaml` que citan; con control (una
   cifra plantada lo hace fallar). Y reescribir sin copiar la frase 0,99 de
   `DM-FAS-MES-O-VERSION.motivo`.
3. **H3.** Dejar en el repositorio la medición del 2026-12-02 de `dbo.log` y de la
   serie (consultas de solo lectura y recuentos, sin usuarios) y que el `medido`
   apunte ahí. Si no se puede reconstruir, que el humano decida el `medido`.
4. Regenerar y commit aparte en azure-apps si el texto cambia.

## Observaciones (no bloquean)

- **O1.** Llevar la comprobación del punto 4 a `derivacion_sql` (la línea
  `f"`{t}`" not in regla` está en el test y en `conocimiento_sigrid.py:109`); su
  rama de error (l. 111) no la cubre ningún test.
- **O2.** `FRASES_RECHAZADAS` de `test_f006_copias.py` solo barre `config/diccionario/`:
  extenderlo a `config/sigrid_conocimiento/`, que también publica.
- **O3.** `_MARCADORES` lee privados de `domain/planif.py` (`_NUMERO`, `_SEIS_DECIMALES`, `_TOPE_CORDURA`).
- **O4.** Nadie vigila los `ver:` de `sigrid-api` hacia los `DM-*`: renombrar uno
  aquí los rompería sin aviso. Recorrer los `ver:` de TODA la carpeta lo cubre.
- **O5.** `PROHIBIDOS` no cubre NIE ni «euros» en minúsculas (hoy no hay). **O6.** Los
  tests del CLI piden las variables de `SigridApiSettings` (previo a F-173).

## Checkpoints (estandar)

- C1 [x] init.sh: pytest verde y cobertura OK; el KO de tamaño era este informe. [x] ficheros base.
- C2 [x] una activa (F-173), rama correcta, `features.json` y `current.md` coherentes.
- C3 [x] hexagonal (generador en `infrastructure/diccionario`, CLI en `main.py`),
  ruta en línea 1, ruff limpio en lo nuevo, sin prints, secretos ni dependencias.
  [ ] H3: dato publicado sin origen rastreable.
- C3 bis N/A: no toca `docs/referencia/`. C3 ter [x] el criterio de empresa lleva
  fecha y origen. C3 quater [x] punto 10.
- C4 [ ] H1: la suite falla en los worktrees de la campaña. [x] trazabilidad
  (abajo), sin red ni BBDD, sin dobles nuevos.
- C4 bis [x] rigor declarado; [x] fase RED con traza real (8 FAILED antes del
  código); [x] cobertura 94,6 %; mutación y RM1-RM7: N/A por nivel (informativa,
  tras el APPROVED; con H1 saldría NO VÁLIDA); [x] «Evidencias» completa.
- C4 ter N/A: sin `harness/rutas_sensibles.json`. C5 [x] sin temporales propios
  (`mutacion_F-164/171.json`, ajenos, intactos); `tasks.md` N/A (sdd=false).

## Cobertura acceptance → test

| Criterio | Test |
|---|---|
| 1 qué se lleva y qué no | `progress/impl_F-173.md` (punto 8) |
| 2 fuente única, comando, formato | `test_f173_cada_fichero_cumple_el_formato_del_readme`, `..._codigos_son_unicos_en_toda_la_carpeta`, `..._r_sigrid_con_sale_del_diccionario_sin_copia`, `..._el_comando_genera_y_comprueba` (ver H2) |
| 3 nombres de Sigrid, nada sensible | `test_f173_el_texto_generado_usa_nombres_de_sigrid`, `..._el_validador_rechaza_lo_prohibido` |
| 4 `_meta` sin cambio | sin test; verificado a mano (punto 1) |
| 5 no divergencia, copias en verde | `test_f173_azure_apps_no_diverge_de_lo_generado`, `..._comprobar_detecta_cada_tipo_de_divergencia`, `test_f006_copias.py` |
| 6 commit aparte en azure-apps | a mano (punto 10) |
| 7 init.sh y review | este informe |
