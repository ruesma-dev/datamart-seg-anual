Revisión completa (pasada 1) · HEAD `95340d7` · `git diff main...HEAD` (merge-base `bf8eb0a`) · worktree `.claude/worktrees/f176`

# F-176 · Review · el historial de procesos de los efectos

**Veredicto: CHANGES_REQUESTED (RECHAZADO).** Hay tres tests de la suite en rojo por F-176 (hallazgos
1-3, MAYOR, fuera del bloque que pasó el implementer) y dos casillas de papeleo (4 y 5, MENOR). El
código de producción, el SQL, la guarda y el orden quedan **aprobados**. La pasada 2 será incremental:
dos tests y `progress/`.

**Rigor `critico`** (declarado; sin `harness/rigor.local.json`): fase RED, cobertura ≥ 90 %, mutación exigida
(uno por línea, 60 % en [100, 300]; entera con ≤ 100 candidatos), cero supervivientes sin aceptación del humano,
RM1-RM7 y MANUAL con comando y resultado real; e2e informativa. Mutación y RM1-RM6: **pendiente: evidencias**.

**Lo que no ejecuté, por orden del líder**: `ARNES_SIN_CACHE=1 bash harness/init.sh` (sin `.env` en el
worktree; es T14), la campaña (T12) y nada contra Postgres ni Sigrid. C1 queda condicionado a T14.

## Hallazgos

1. **MAYOR · C1, suite en rojo.** Falla `test_f006_copias.py::test_f006_r26_ninguna_guarda_de_prosa_compara_subcadenas_crudas`.
   El motivo es `tests/test_f176_diccionario.py:249`, `assert "perfil restringido" in descripcion`: una
   comparación cruda sobre prosa. **Arreglo**: `assert contiene(descripcion, "perfil restringido"), …`
   (`contiene` ya está importado).
2. **MAYOR · C1, suite en rojo.** Falla `test_f006_contexto.py::test_f006_los_recuentos_de_current_son_los_de_hoy`:
   `current.md` no dice el recuento de columnas, 3193. Su estado sigue en la v91 (355, 3148, 178).
   **Arreglo**: en la entrada de F-176, «Diccionario v92 (SIN PUBLICAR): 357 objetos, 3193 columnas y
   180 de consumo» (+2, +45, +2).
3. **MAYOR · C1, suite en rojo.** Falla `test_f166_diccionario.py::test_f166_r24_version_91_con_su_historia`:
   `== 91` en la l. 202, y la v92 lo rompe. **Arreglo**: `>= 91`, como F-169, F-171 y F-175, declarado
   como test ajeno: es el trinquete de la versión, no se afloja nada.
   - Los tres arreglos, probados en la copia desechable: `r26`, `recuentos`, `test_f176_diccionario` y
     `test_f166_diccionario` dan 72 + 50 passed (2 skipped).
4. **MENOR · C3 quater `[ ]`.** El SHA del commit de `azure-apps` (`72ec797`) no consta en
   `progress/impl_F-176.md`. Solo está en `features.json` y en el mensaje de `e7e37b0`, y C3 quater lo
   pide en el informe, con la ruta. **Arreglo**: en la fila `../azure-apps/datamart_seg_anual.md` de
   «Ficheros», escribir «commit `72ec797` en `azure-apps`, solo ese documento, sin push».
5. **MENOR · C4 `[ ]`.** Las verificaciones MANUAL T10 y T11 (R23-R25) no están en `progress/current.md`
   con su comando exacto: la entrada de F-176 solo remite a `impl_F-176.md`. **Arreglo**: copiar a esa
   entrada lo que pide el humano. De T10: `python main.py build-tesoreria` y las dos consultas `READ ONLY`.
   De T11: sus tres consultas. Todo con lo esperado, como hizo F-166.

**Observaciones (no bloquean; para el líder y el humano)**

- **O1 · Nadie ha compilado `03b`/`03c`**; la primera ejecución será T10. Revisé a mano los tipos,
  `INSERT … WITH`, la `WINDOW`, el `DO` y el `%` sin parámetros (como `02`): no veo error.
- **O2 · R8 acopla** (aprobado): si `03b`/`03c` fallan, esa noche no se construyen `04`-`10`. Es poco
  probable: `03b` solo cae por la clave (una pareja duplicada de `conest`) y `03c` por su guarda.
- **O3** `build-tesoreria` (`main.py` ≈ l. 5634) dice «las tres tablas» desde F-140. **O4** `r19_sin_logins`
  solo mira la general (la restringida, barrida a mano, está limpia). **O5** `72ec797` omite el perfil administrativo.

## Los seis puntos del líder

1. **Frontera** `[x]`.
   - `03b` une con `JOIN tesoreria_restringida.efectos` (no `LEFT`) y lee `e.restringido`.
   - `03c` sale de la completa por `JOIN tesoreria.efectos`, sin `WHERE`, sin `LEFT` y sin la marca. Esa
     tabla ya pasó en `02` la guarda que recalcula el criterio desde `raw`.
   - La guarda `DO` cuenta (a) pasos de la general con el efecto marcado, (b) pasos fuera de
     `tesoreria.efectos` y (c) general + restringidos = completa, y lanza un único `RAISE` con las cinco
     cifras. Todo va en una transacción: un solo `cur.execute` con `commit`/`rollback`.
   - Ni `03b` ni `03c` escriben el criterio de personal (regex, `640`, `natide`, `raw.pag`, 43, 306).
   - Perfiles: el restringido, el administrativo y el de postventa no tienen `tesoreria`.
     `tesoreria_restringida` está vetada al estándar, con privilegios por defecto por esquema. D7 no
     abre nada: F-135 oculta el asiento ENTERO si tiene un apunte de personal (AP, `contabilidad/02`).
2. **Reglas de F-085** `[x]`.
   - `usuarios`, la hora, la `WINDOW`, `encaja`, `dias`, el nombre con `NULLIF` y el login con
     `UPPER(BTRIM)` son literalmente los de `compras/12`, y los tests comparan los trozos.
   - `fn_fecha` es copia de `fn_sigrid_date`.
   - El estado va por (`con.tip`, est): equivale a `fn_estado_documento` con la pareja única (T1h). Si no
     lo fuera, `03b` caería por la clave (falla cerrado, documentado).
3. **Orden** `[x]`. `01` → `02` → `03` → `03b` → `03c` → `04` (alfabético); `depends_on`, `["ingest_raw"]`.
4. **Tests ajenos** `[x]`, ninguno aflojado.
   - `test_f037_paso`: las listas exactas ganan los dos sub-pasos; `7 × 12` son once tablas y la carga.
   - `test_f141`: gana una ficha que lleva el aviso. `test_f147`: el tope sube 264 con su motivo.
5. **Datos personales** `[x]`.
   - Barrí lo añadido en `git log main..HEAD -p`: correos, NIF y NIE, IBAN, GUID, IP, `login`/`usuario`
     con valor, mayúsculas de 4-12 letras y nombres propios. Solo salen el solicitante, ya en la spec
     aprobada, y un nombre que ya estaba en `main`.
   - T1g y las fichas van sin usuario. De `raw.usu`, solo `cod` y `res`.
6. **Diccionario** `[x]`.
   - R19-R21 cumplen: avisos de F-141, COMPLETA, «NUNCA se suman ni se unen», punteros y v91 → v92.
   - Cifras recalculadas contra §6 de `spec_F-176.md` (529.855, 581.941, 96,3 %, 99,90 %, 99,85 %).

## Mutantes a mano, en una copia desechable de HEAD (scratchpad; el árbol queda intacto)

Base: `test_f176_sql`, `test_f176_dominio` y `test_f037_paso`, 108 passed. **33 de 33 mutantes MUEREN**
(no sustituye a T12, la campaña sobre `domain/efecto_procesos.py`):

- **De fuga y de guarda**: la general desde la completa, el filtro por la marca y el `LEFT JOIN`;
  (a) con `NOT`, `<> 0` → `< 0`, `OR` → `AND`, `FILTER NOT`, `RAISE NOTICE`, `NOT EXISTS` → `EXISTS` y
  la guarda delante del `INSERT`.
- **De `03b`**: la marca a `FALSE`, el `LEFT JOIN` a la cartera, el estado sin `tip` o con `tip` fijo a
  25, y el criterio copiado (`c.tip <> 43`).
- **De las reglas de F-085**: hora `<= 60`, sin `NULLS LAST`, `es_ultimo`, `encaja` con `=`, `dias` a
  un decimal, sin `NULLIF` (asiento, proceso, nombre) y el login sin `UPPER`.
- **Del paso, el setup y el dominio**: `03c` a la restringida; `True` → los dos y `None` → la
  restringida; el índice y el `NOT NULL` del setup.
- **RM7, de orden**: `03b`+`03c` delante de `02`, `03c` delante de `02`, `03b` delante de `01` y `03c`
  delante de `03b`. Las cuatro mueren también **solo con los tests de F-176** (`r8`, `r17`).

## Checkpoints

- **C1** `[ ]` por los hallazgos 1-3; `init.sh` depende de T14. Suite entera en el worktree (sin `-x`):
  **115 failed**, 15.079 passed y 2.797 skipped, en 1 h 2 min. Tres fallos son de F-176. Los 112 restantes
  son CLI sin `.env`: sus 17 ficheros, con `SIGRID_API_*` ficticias, dan 679 passed.
- **C2** `[x]`. Una sola feature activa (F-176, `in_review`), por prioridad, en su rama. El volumen de
  `current.md` (445 KB) ya venía de `main`. `history.md`: N/A, porque no está `done`.
- **C3** `[x]`. Hexagonal: el dominio solo importa `domain/tesoreria.py`. Ruta en la primera línea, sin
  `print`, TODO ni secretos, y `03b`/`03c` siguen el precedente de `06c` y `01b`. Las trampas de
  ámbito/fase, `importe_*` y `obrfasamb` son N/A: no hay importes.
- **C3 bis** N/A: nada entra en `docs/referencia/`. **C3 ter** N/A: solo la petición, con fecha y origen.
- **C3 quater** `[ ]` por el hallazgo 4. Lo demás `[x]`: `72ec797` solo toca `datamart_seg_anual.md`, va
  aparte, sin push, y casa con design §9.
- **C4** `[ ]` por el hallazgo 5. Lo demás `[x]`: R1-R22 tienen su `test_f176_rN_*` (150 tests; R4 en
  `r1_r4`), sin red ni BBDD y sin dobles nuevos.
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`.
- **C4 bis**: `[x]` rigor declarado; `[x]` fase RED de T2 a T8 con salida real (la de T9, en una copia
  del commit base, vale como ruptura deliberada); `[x]` «Evidencias»; `[x]` RM7 a mano. Cobertura:
  pendiente de T14 (la medida dirigida da 100 % de 14 líneas). Mutación, RM1-RM6 y e2e: **pendiente:
  pasada de evidencias**.
- **C5** `[x]`. T2-T9 y T13 tienen su commit `F-176 Tn`. T10-T12 y T14 siguen abiertas, como toca en
  `in_review`. El árbol está limpio y `features.json` dice `in_review`.

## Cobertura requisito → test (`tests/test_f176_*`)

| Req. | Tests |
|---|---|
| R1, R4 / R2 / R3 | `sql::r1_*` (3, con `r1_r4`) / `sql::r2_*` (5) / `sql::r3_*` (×2 ficheros) |
| R5 / R6-R8 | `dominio::r5_*` (10 funciones, 17 casos) / `sql::r6_*` (5), `r7_*` (2), `r8` |
| R9-R15 | `sql::r9_*` (6), `r10`, `r11_*` (2), `r12`, `r13_*` (6), `r14_*` (3), `r15` |
| R16-R18 | `sql::r16_*` (7) + `diccionario::r16_*` (2), `sql::r17_*` (4), `sql::r18_*` (3) |
| R19-R22 | `diccionario::r19_*` (10), `r20_*` (7), `r21_*` (4), `r22_*` (3; azure-apps comprobado a mano) |
| R23-R25 | MANUAL, T10 y T11 (humano), con su SQL en `impl_F-176.md` |

## Automejora (propuesta, no aplicada)

- **`implementer.md`**: sin `.env`, pasar la suite entera sin `-x`, con `SIGRID_API_*` ficticias. El
  bloque de 19 ficheros no veía `r26`, `recuentos` ni el `== 91` de F-166. Ya lo propuso
  F-166 y ha vuelto a pasar.
- **`CHECKPOINTS.md` C4**: en las features `critico` cuya entrega es una guarda SQL de frontera,
  recomendar un test de sandbox (patrón `F169_SANDBOX_DSN`) que la haga **saltar** con un paso de
  personal sembrado. Los tests de texto fijan la redacción, y T10 solo ve la guarda pasar.
