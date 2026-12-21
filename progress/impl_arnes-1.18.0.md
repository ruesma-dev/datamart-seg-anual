# Arnés 1.10.1 → 1.18.0 · Informe del implementer

Tarea de mantenimiento del arnés (sin spec; plan aprobado por el humano el
2026-12-20). Rama `chore/arnes-1.18.0` desde `main` `4a193fc`, worktree
`.claude/worktrees/arnes118`. Origen: `arnes-base` `433f3df` (sin tocar). Solo
commits locales, sin push. Precedente: `chore/arnes-1.10.0` (merge `d450937`).

## Commits

| Commit | Bloque |
|---|---|
| `911c32c` | Lo genérico del instalador (`-Modo actualizar`, adaptados conservados) |
| `1b2f570` | Fusión a mano de los adaptados |
| `71c038f` | `test_f020_r10` descuenta el cuerpo de `ok()` (único rojo no ambiental) |

## 1. Instalador

`instalar_arnes.ps1 -Destino <worktree> -Modo actualizar`, con
`powershell -NonInteractive`: cada adaptado salió «Sin consola de la que leer:
se CONSERVA», que es lo buscado. Código de salida 0.

- **Nuevos (36)**: `harness/consumo.py`, `consumo.json`, `manifiesto.py`,
  `modelos.py` y 32 tests (`test_f013_*`, `f041`, `f069_*`, `f072_*`, `f080_*`,
  `f081_*`, `f082_*`, `f083`, `f086_*`). Ninguno homónimo de un test propio.
- **Actualizados (29, `arnes_puro`)**: los 5 agentes, `e2e.py`, `mapa_tests.py`,
  `mutacion.py`, `mutacion_paralela.py`, `servicios.py`,
  `servicios.ejemplo.json`, `VERSION`, `specs/SPECS.md` y 16 tests del payload.
  **Antes** comparé cada uno (sin CR) con el payload 1.10.1 (`2d78f08` de
  arnes-base): los 29 eran idénticos. **Ningún cambio propio se pierde.**
- **Conservados (6, adaptados)**: ver §2.
- **Protegidos**: `features.json`, `BACKLOG.md`, `ARCHITECTURE.md`,
  `current.md`, `history.md`. Ninguna versión pide tocarlos.
- **Escritos por el instalador**: `harness/ARNES_VERSION.md` (1.18.0, fecha
  2026-12-12; la línea del comando cita la ruta del worktree, como la 1.10.1
  citaba la del suyo) y `harness/ARNES_MANIFIESTO.json` (154 ficheros), ambos
  commiteados. `.gitignore`: el bloque ya estaba.
- Aviso esperado: 9 commits por detrás de `dev` (espejo; `RAMA_BASE=main`).
- Backup del instalador: `%LOCALAPPDATA%\arnes-base\backups\arnes118\20261220-111255`.

## 2. Adaptados: fusión a tres bandas

`git merge-file` con base = payload 1.10.1, nuestro = el del proyecto, suyo =
payload 1.18.0. **Cero conflictos.** Lo propio queda íntegro.

| Fichero | Genérico entrado | Conservado |
|---|---|---|
| `harness/init.sh` | Salida corta `ARNES_SALIDA` (cabecera, `ok()` con lista cerrada, `_suite_corta`, `_ocultar/_imprimir_detalle`, ramas en §3b/§7/§7 bis, línea `SALIDA CORTA:`) (1.16.0); §4 bis «Modelos por rol» (1.18.0) | Bloque «Configuración de este proyecto» (`RAMA_BASE=main`, `REQUIERE_ENV`, `RUTAS_PYTHON`, `LINT_BLOQUEA=0`…), §9 y el resto propio |
| `CHECKPOINTS.md` | Tres puntos de C4 (1.17.0); comprobación del incremental «con pista» en C4 bis (1.12.0) | Todo lo propio |
| `.claude/settings.json` | `allow`: `ARNES_SALIDA=corta bash harness/init.sh` (1.16.0) y `python -m harness.consumo*` (1.14.0); hook `Stop` con `ARNES_SALIDA=corta`; `$adaptar` ampliado | Todos los permisos existentes (ninguno retirado). JSON validado |
| `CLAUDE.md` | La regla «tal cual» admite `ARNES_SALIDA=corta bash harness/init.sh` (1.16.0) | Todo: datamart, mapa, reglas duras, convenios de Ruesma |
| `docs/CONVENTIONS.md`, `docs/referencia/README.md` | Nada: el payload no los cambia desde la 1.10.1 | Íntegros |

`bash -n harness/init.sh` OK.

## 3. Versiones repasadas («Qué hacer al actualizar»)

| Versión | Qué pide | Qué se hizo |
|---|---|---|
| 1.10.2 | Solo tests del payload (r7, r9, r19, r20 de F-059) | Llegan con el instalador. r7/r9: 5 de 5 en verde (§4) |
| 1.10.3 | `test_f063_r2` con marca `es_el_taller` | Llega con el instalador; se salta aquí, como debe |
| 1.11.0 | Commitear `ARNES_MANIFIESTO.json` | Hecho en `911c32c`. Tests de versiones anteriores que sobren: ninguno detectado |
| 1.12.0 | Nada que adaptar; C4 bis con texto nuevo | Entra por la fusión de `CHECKPOINTS.md`. La primera campaña tras actualizar sortea otra muestra (estado v2) |
| 1.13.0 | Mirar `UI SIN DECLARAR` en `CAPA E2E` | `git ls-files` sin `.html/.jinja/.vue/...` fuera de las carpetas excluidas: no hay interfaz, no hace falta `servicios.json`. Confirmar en la línea `CAPA E2E` de la puerta |
| 1.14.0 | Aceptar `harness.consumo*`; correr `python -m harness.consumo` una vez | Permiso aceptado. Desde el worktree: «sin transcripts» (normal); con `--raiz` del checkout principal: 11.138 peticiones, 1.027,75 USD estimados desde 2026-11-12 |
| 1.15.0 | Nada (agentes) | Llegan solos |
| 1.16.0 | Bloques `ARNES_SALIDA` en `init.sh`, `settings.json` y `CLAUDE.md` | Aceptados los tres (§2). `ARNES_SALIDA` no se define en `env` |
| 1.17.0 | Tres puntos de C4 | Aceptados; no había puntos parecidos que reconciliar |
| 1.18.0 | §4 bis de `init.sh`; `modelos.local.json` si se quiere cambiar | §4 bis aceptada. **Sin `modelos.local.json`**: valores de serie (spec-author `claude-fable-5-2` high; leader y reviewer `claude-opus-5-5` high; implementer y qa-e2e `claude-opus-5-5` medium). `python -m harness.modelos --comprobar` → 0 |

## 4. Verificación (cifras reales)

No se corrió `bash harness/init.sh` (el worktree no tiene `.env`): **la puerta
la pasa el líder fuera**. Intérprete: el `.venv` del checkout principal.

- `python -m compileall -q harness tests`: sin errores (solo los
  `SyntaxWarning` de siempre en `test_f038_dominio.py`, propio).
- **Tests del arnés** (`tests/test_f0[0-8]*.py tests/test_mutacion*.py
  tests/test_cache*.py`, que incluye los nuevos y los f0xx propios), en serie:
  **9437 passed, 91 failed, 2537 skipped en 3720 s (1 h 02 min)**.
  - **90 rojos son del entorno**: CLI de `main.py` (`test_f006_comandos`,
    `f006_reglas` r9, `f024_cli`, `f025_cli`, `f025_huella`, `f042_*`,
    `f047_guardian_puerta`, `f052_*`, `f066_*`, `f067_reset`, `f078_sql`), todos
    con `ValidationError: SigridApiSettings base_url / function_key Field
    required`: falta el `.env`. Ninguno toca el arnés. Que salgan verdes lo dice
    la puerta del líder.
  - **1 rojo real**: `test_f020_r10_seccion_multiservicio_condicionada_a_la_declaracion`
    (test PROPIO de F-020, no del payload). Exige que fuera de la sección
    multi-servicio el código de `init.sh` no nombre `harness/servicios.json`, y
    la lista cerrada de `ok()` de la 1.16.0 trae la etiqueta «harness/servicios.json
    válido». Arreglo mecánico y acotado (3.er commit): se descuenta **solo** el
    cuerpo de `ok()`. Tras él: `test_f020_init_multiservicio.py` 12 passed.
  - Skips: los `es_el_taller` del payload (guía, política, `rigor.json`, diff
    contra `dev`), `test_cache_suites_init_sh` («init.sh es el del proyecto»),
    3 de «azure-apps no está junto a este repositorio» (el worktree anidado no
    lo ve), 82 de `test_f006_fichas` y 16 de `test_f040_sandbox` (base o `.env`),
    y las barreras de rama de F-011/F-040. Ninguno silenciado por mí.
- **`test_f059_r7` / `r9`** (`-k "r7 or r9"` de `test_f059_ejecucion.py`):
  **5 de 5 en verde**, 21 passed cada vez, entre 24,7 y 35,4 s.
- **Muestra del datamart** (`test_f0*_diccionario.py`, `test_f1*_diccionario.py`,
  `test_f147*`): **1047 passed, 11 skipped en 347 s**, sin rojos. Skips:
  «azure-apps no está junto a este repositorio» (worktree anidado) y
  «F-172 ya está en main». `test_f099*` **no existe en esta rama**: F-099 vive
  en su propia rama/worktree.

## 5. Pendiente y decisiones

- **Puerta completa** (`bash harness/init.sh`) en una copia con `.env`: la
  hace el líder. Mirar en ella las líneas `CAPA E2E` (esperado N/A sin `UI SIN
  DECLARAR`), `MODELOS POR ROL` y que los 90 rojos de CLI salen verdes.
- **Modelo del spec-author**: pasa a `claude-fable-5-2` por defecto. Si se
  quiere seguir con Opus, `harness/modelos.local.json` con
  `{"modelos": {"spec-author": "claude-opus-5-5"}}` y `python -m harness.modelos
  --aplicar`. Decisión del humano, no tomada aquí.
- El sello cita la ruta del worktree en su comando de ejemplo (lo escribe el
  instalador; no se edita a mano).
- Merge a `main` y push: los decide el humano.
