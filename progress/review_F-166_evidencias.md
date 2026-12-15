<!-- progress/review_F-166_evidencias.md -->
Revisión de evidencias desde 2487585 (pasada 3)

# F-166 · Review de evidencias (pasada 3)

**Veredicto: APROBADO.** Nivel `critico` (declarado en `features.json`): fase RED, cobertura y
mutación, todas bloqueantes. Pasada principal: APPROVED en la pasada 2 (`review_F-166.md`).

## Lo comprobado

| Punto | Resultado |
|---|---|
| Delta desde el SHA aprobado | `git diff --stat 2487585..HEAD`: solo `progress/impl_F-166.md` y `progress/mutacion_F-166.md`. Nada que reabrir de la pasada principal |
| Puerta completa (líder, sobre `39ace6a`) | `git diff --stat 39ace6a..HEAD`: solo `progress/` (3 ficheros). La puerta cubre el código de HEAD. **No la reejecuté**: el worktree no tiene `.env` y dura ~3,5 h; me quedo con la evidencia del líder (exit 0, 15056 passed, COBERTURA 100 % 6/6) |
| RM1 · SHA medido | `2487585` (completo en el informe); hasta HEAD solo `progress/`: válido para HEAD |
| RM2 · tiempos | Base 7375,5 s; 9 × 6411,4 = 57702,6 s = «Tiempo total». Coherente. Pasa de 60 s: **campaña no reejecutada** (16 h según el informe) |
| «⚠ CAMPAÑA NO VÁLIDA» / base rota | No / 0. La línea base corrió y salió verde |
| Recálculo puro del alcance declarado | `alcance_de_ficheros(["etl_sigrid/domain/ficha_obra.py"])`: 126 líneas, **15 mutantes**, 9 líneas distintas = 9 candidatos ≤ tope 100: campaña completa. Coincide |
| RM3 / RM5 / RM6 / RM7 | Sin equivalentes declarados, sin guardas quitadas, ningún requisito central de ORDEN entre colaboradores: N/A con ese motivo |

## Observaciones (numeradas)

1. **El 9/9 mide código de F-162, no de F-166.** Los 15 mutantes caen en las líneas 47-90 de
   `ficha_obra.py` (`EMPRESA_RUESMA`, la dataclass, `clave_por_defecto`, `ficha_por_defecto`), que la
   feature no cambió. El alcance automático de F-166 (`alcance_de_feature`) da **2 ficheros, 59
   líneas, 0 mutantes**: `ficha_obra.py` (mapas de literales y `.get(cod.strip(" "))`) y
   `build_personal_step.py` (una entrada de la tupla `SUB_PASOS` y el docstring). Prueba de control:
   sobre los ficheros enteros el generador da 15 y 18 mutantes, así que el cero es legítimo (no hay
   operador para literales de texto), no un generador roto.
   Como el informe no lo dice, lo suplí con **RM4 sobre una copia en mi scratchpad** (nunca en el
   árbol), mutando a mano el Python de F-166 contra `test_f166_dominio` + `test_f166_sql`:
   `cod.strip(" ")`→`cod.strip()` **3 fallos**; `"25": "DELEGADO"`→`"26": …` **9 fallos**;
   `"ageide": "AGENTE_COMERCIAL"`→`"TECNICO_RESPONSABLE"` **4 fallos**. 3/3 muertos (base: 54 verdes en
   `test_f166_sql`). El registro del paso lo fijan `test_f057_personal` (lista exacta de `SUB_PASOS`) y
   `test_f085_sql` (`07_obra_personas.sql` el último). Nivel `critico` **cumplido**.
2. **Selección de tests degradada.** Solo observación, no riesgo para el cierre: sin mapa, cada
   mutante se juzgó con la suite entera (criterio más estricto) y la línea base salió verde; el mapa
   solo poda, no decide muertos. Hace la campaña cara (16 h), no menos fiable. Apoyo la automejora del
   líder (que `mapa_tests.py` guarde la cola de la salida al degradar).
3. **Tabla MANUAL del SQL: reproducida, pero no cumple el formato.** Agrupa varios mutantes por fila
   y no trae el número de fallos. Reproduje seis filas al pie de su descripción, con
   `tests/test_f166_sql.py` sobre la copia:

   | # | Mutación aplicada | Fallos | Test que cae |
   |---|---|---|---|
   | M31 | `LEFT JOIN raw.con po ON`→`JOIN …` (`01_obras`) | 1 | `r15_…left_exactas[po]` |
   | M32 | idem `al` | 1 | `r15_…left_exactas[al]` |
   | M33 | idem `aa` | 1 | `r15_…left_exactas[aa]` |
   | M34 | `LEFT JOIN raw.con pe ON`→`JOIN …` (`07_obra_personas`) | 1 | `r17_la_persona_se_une_con_left_exacto` |
   | M01 | `BTRIM(x.cod) = '25'`→`'26'` (`01_obras`) | 3 | `r6` (×2), `r13[25]` |
   | M28 | `'AGENTE_COMERCIAL', o.ageide`→`'TECNICO_RESPONSABLE', …` (`07`) | 1 | `r6_personas_los_cargos_de_la_ficha…` |

   6/6 muertos. No bloquea porque reproduce; queda como automejora (abajo). Límite que sigue en pie,
   ya declarado por el implementer: son tests de TEXTO; que el SQL compile lo cubre la compilación
   contra Azure en solo lectura de la nota del líder (no repetida: sin acceso ni permiso), y las cifras,
   T13-T14 tras la nocturna.
4. **Árbol limpio**: las mutaciones se hicieron sobre un `git archive HEAD` en el scratchpad; el
   worktree solo cambia por este fichero y la línea que lo enlaza en `review_F-166.md`.

## Automejora (propuesta, no aplicada)

- **`reviewer.md`, punto 4 de la validación**: cuando la campaña usa alcance «declarado en la orden»,
  recalcular además `alcance_de_feature` y exigir que el informe diga cuántos mutantes caen en
  líneas QUE CAMBIÓ la feature; si son cero, la sección «Ficheros sin mutantes» con su declaración.
  Un 9/9 sobre código vecino se lee como evidencia de la feature y no lo es.
- **`implementer.md` / C4 bis**: la tabla manual de mutantes (también la de SQL) va con una fila por
  mutante, texto exacto original → mutado y número de fallos, como ya pide el punto 4 para la manual.
