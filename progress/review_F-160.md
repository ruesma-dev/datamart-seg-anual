<!-- progress/review_F-160.md -->
Revisión incremental desde 8f30c16 (pasada 2, principal) · `git diff 8f30c16..6e33f8d` (7 commits)

## Veredicto: APPROVED (C1 cumplido: puerta del líder en verde el 2026-12-10)

H1 y H2 están corregidos según lo que decidió el humano el 2026-12-10: la enmienda de R8 y D15 (a). Los
textos, O1 y O2, también. Lo aprobado hasta `8f30c16` queda dado por bueno: el delta no cambia ninguna
firma pública ni mueve ficheros, y el alcance de la campaña sigue siendo `sql/ventas/` y los tests.

**El APPROVED vale solo si la puerta del líder sale en verde.** Me refiero a
`ARNES_SIN_CACHE=1 bash harness/init.sh` en el checkout principal, sobre `6e33f8d` y en la rama
`feature/F-160-puerta-lider`. Mientras no exista, C1 queda en `[ ]` pendiente. Si sale en rojo, el
veredicto pasa a CHANGES_REQUESTED.

**Rigor:** `estandar`, declarado. Exige fase RED y cobertura ≥ 80 %. La mutación es informativa: la
campaña va después del APPROVED. `rigor.local.json` no existe. La capa e2e es N/A, porque no hay
`harness/servicios.json`.

**Pasada 1** (`8f30c16`): CHANGES_REQUESTED por dos fallos.
- H1: 19,47 M€ de facturas de obras del universo se perdían.
- H2: con RETESP, el `RETESP` contaba como «sin facturar».

Además pedí poner al día tres textos y dejé las observaciones O1-O4. El detalle está en el historial de
git (`a6ad89f`).

## Puerta (C1)

- **Puerta del líder, en verde** (anotado por el líder, 2026-12-10): `bash harness/init.sh` en el checkout
  principal con `.env`, rama temporal `feature/F-160-puerta-lider` sobre `6e33f8d` (ya borrada). Sin caché
  efectiva (pytest entero): **14607 passed, 2683 skipped, 0 failed en 2 h 38 min**; cobertura 100 % de 118
  líneas cambiadas (umbral 80 %); tamaño dentro de topes; «ENTORNO LISTO», código 0.

- **Con `.env`:** la pasa el líder. Por indicación suya, no la lancé yo.
- **Ejecutado por mí** (worktree en `6e33f8d`, venv del repo y mi Postgres 16 de usar y tirar del
  scratchpad, con `F160_`, `F040_` y `F104_SANDBOX_DSN`):
  - `pytest tests/test_f160_*.py tests/test_f104_*.py tests/test_f040_*.py tests/test_f079*.py`:
    **2925 passed, 7 skipped, 0 failed, en 571 s**. Las tres sandboxes corrieron enteras.
  - Los skip son los esperados (ver «Skip»).

## Delta revisado

| Cambio | Comprobación | Resultado |
|---|---|---|
| H1 · `06c` l. 271-275: `claves` añade las de `_con_fac` de las obras que ya están por partidas o documentos | D9 no cambia (una obra que solo tiene facturas no entra). Las filas nuevas llevan `num_partidas` 0, `ob.*` de la obra y `k.*` del contrato | [x] |
| H1 · quinta igualdad en `07` l. 204-212 | Recorre `contraste_obra` frente a Σ (`base` + `retencion_retesp`) de `ventas.facturas` por obra, a 0,01. Es la guarda que faltaba (O3 de la pasada 1) | [x] |
| H2 = D15 · `_con_fac` = Σ (`base` + `retencion_retesp`) | `retencion_retesp` sale con `COALESCE(…, 0)` en `02_facturas.sql` l. 91, así que la suma no pierde facturas con NULL. **Signo, medido en Azure** (solo lectura, MCP, 2026-12-10) sobre las 1.091 facturas con RETESP, rectificativas incluidas: base y RETESP llevan SIEMPRE el mismo signo, en los cuatro grupos de (rectificativa, signo). `base + retesp` es correcto también en negativo | [x] |
| Spec | R8, R12, R16 y R21 enmendados; D15 en `design.md` §9 con el OK del humano. `requirements` 149/150 | [x] |
| Textos (cambio 3) | `00_global` l. 916 y R-VENTAS-TRES-CIFRAS, cabecera y `COMMENT` de `06c`, tres fichas de `ventas.yaml`, `current.md`. Ya no queda «neto del RETESP» ni «D2, provisional» | [x] |
| O1 | La sandbox de F-160 invierte el signo de `cerrec`/`dvfrec` de clase 1 en `DATOS_F160` y deja intactos los datos de F-040. El caso 0702 afirma `docs = base + retesp`, y la factura 1012 da `facturado` = documentos con `sin_facturar` igual a 0 | [x] |
| O2 | `_base_comun` de `test_f104_retenciones_cliente` salta fuera de `feature/F-104-*` (mismo patrón que R23) y la lista de r14 vuelve a la original | [x] |
| azure-apps (C3 quater) | `c44c9be` no dice qué es lo facturado («lo facturado», sin grano), así que D15 no lo invalida. No hace falta otro commit | [x] |

**RED del delta** (`impl_F-160.md`, «Pasada 2»), con trazas reales de antes del SQL:
- sandbox: 6 failed y 74 passed. Ahí están el `Right contains 2 more items` de H1, el `DID NOT RAISE`
  de la quinta y el 0702 de D15;
- `test_f160_sql`: 3 failed y 36 passed.

[x]

**Sandbox de H1** (`test_f160_sandbox_h1_…`), dentro de una transacción con ROLLBACK:
- en la obra 504, la factura sin contrato y sin fila NULL va a la fila NULL (25);
- la del contrato 705, sin partidas ni documentos, sale con base + RETESP (36,75);
- la obra suma 61,75;
- la 505, que solo tiene facturas, no entra.

El estropeo de la quinta toca contrato y obra a la vez, para que no salte antes la 3. [x]

## Skip

Con `-rs` sobre las fronteras, `f104_retenciones_cliente`, `f079` y los `f160` que no son de sandbox
(292 passed), solo saltan los dos `test_f104_r14_*`. Saltan fuera de `feature/F-104-*`, que es lo
esperado tras O2. Los otros 5 skip de la corrida grande están en los ficheros de F-040 y F-104: ninguno
es de F-160 y no los identifiqué uno a uno.

## Checkpoints

- **C1** [x] Puerta del líder en verde (ver arriba). [x] Ficheros base. **C2** [x] Una sola
  feature activa (`in_review`), la rama correcta y `current.md` al día. `history.md` es N/A porque la
  feature no está `done`.
- **C3** [x] Hexagonal: el delta es SQL de `infrastructure` y tests. [x] Ruta en la primera línea, sin
  `print` ni secretos. [x] Semántica Sigrid: RETESP en clase 1, con signo medido.
- **C3 bis** N/A: no entra ningún documento nuevo. **C3 ter** [x] D2 está confirmada por Control de
  Costes y D15 tiene el OK del humano, los dos con fecha.
- **C3 quater** [x] Sin cambios en `azure-apps` (ver tabla) y sin push de ningún agente.
- **C4** [x] Cada requisito tiene su test. R12, que en la pasada 1 solo tenía un test de texto, ahora
  tiene sandbox: el 0702 por D15 y la 504 por H1. [x] Los unit van sin red. [x] MANUAL en `tasks.md`.
- **C4 bis**
  - [x] `rigor` declarado. [x] RED con trazas reales.
  - [x] Cobertura: en la pasada 1 fue del 100 % con mis medios. El delta solo toca SQL y tests, así que
    no hay líneas Python nuevas que medir. La cifra oficial es la `PUERTA COBERTURA` del líder.
  - [x] «Evidencias». N/A por nivel `estandar`: la mutación es informativa y no hay RM1-RM7. La e2e es N/A.
- **C4 ter** N/A: no existe `harness/rutas_sensibles.json`.
- **C5**
  - [x] T1-T10 `[x]` con sus commits. Las correcciones van en commits `F-160 pasada 2 …`, sin `Tn`,
    como en las pasadas 2 anteriores del repositorio.
  - T11 y T13 son MANUAL; T12 la corrí yo (sandbox en verde); T14 es la puerta del líder.
  - [x] Árbol limpio. [x] `in_review`.

## Requisito → test (solo lo que cambia respecto de la pasada 1)

| R | Tests |
|---|---|
| 8 | `sql` r8 (claves con facturas), `sandbox` h1 (504/505), r8_r16 |
| 12 | `sql` r12 (base + retesp), `sandbox` d2_0702 (facturado = documentos), h1 |
| 16 | `sandbox` r8_r16 (500/700: 105,11 y 44,99), d2_0702 (`sin_facturar` sin cambios) |
| 21 | `sql` r21 (cinco igualdades, cinco mensajes), `sandbox` r21 (estropeo «facturas») |

## Pendiente de la pasada 2: `tests/test_f040_frontera.py`

**No lo exijo en F-160. Lo dejo para F-175**, como su primera tarea. Motivos:
- F-160 no toca `retenciones/` ni `tesoreria/`: el test está en verde en esta rama y en `main`;
- el defecto no lo introduce F-160: viene de F-040 y se ha ido parcheando con la lista
  `TOCADOS_DESPUES` (F-161, F-104);
- arreglarlo aquí metería en el diff un cambio a una frontera ajena, sin requisito detrás.

Hay que tener en cuenta dos cosas:
- el arreglo es el mismo de R23 y O2: `skip` fuera de `feature/F-040-*` y la lista vuelve a vaciarse;
- **si F-169 (`retenciones`) arranca antes que F-175, la tarea pasa a F-169.**

Es el último test de frontera que queda sin esa guarda: lo comprobé con un `grep` de
`merge-base", "main"` en `tests/`. El líder lo anota en `current.md` o en la spec de F-175.

## Observaciones (no bloquean)

- **O5 · Efecto lateral de H1 en la clasificación de la obra.** Un contrato que solo tiene facturas
  ahora es una fila más. Eso tiene tres efectos:
  - entra en `num_contratos`;
  - entra en la `modalidad` de la obra: un contrato sin `coestr` da PEC, así que una obra PEM puede pasar
    a MIXTA;
  - entra en el desempate del mayoritario (R14): su peso es 0, así que solo influye cuando todos pesan 0,
    y entonces gana el coeficiente menor.

  En Azure son como mucho 67 contratos de 40 obras (la cota de la pasada 1). Las cifras no cambian:
  `certificado_fuera_coeficiente` suma `certificado_origen`, que en esas filas es NULL. Propongo una frase
  en la ficha de `contraste_obra.modalidad`/`num_contratos` («incluye los contratos que solo tienen
  facturas»), o excluirlos de la modalidad. Que lo decida el líder; la cifra de T11 lo medirá.
- **O3** queda resuelta con la quinta igualdad. **O4** (mi incidencia de la pasada 1), sin consecuencias.
- **Automejora** (se mantiene la de la pasada 1, `CHECKPOINTS.md` C4): si una tabla junta varias fuentes
  con LEFT JOIN sobre un universo de claves, debe haber una guarda que compare **cada** fuente con su
  origen. H1 la habría cazado la quinta igualdad, que ahora existe.

## Cambios requeridos

Ninguno, salvo que la puerta del líder salga en rojo.
