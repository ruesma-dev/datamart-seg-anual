<!-- progress/explore_F-173_log.md -->
# F-173 · Medición de `dbo.log` y de la serie `AC26/` (origen de `DM-LOG-AUDITORIA` y `DM-SERIE-MAXIMO-ARRASTRA`)

- **Cómo:** solo `SELECT`, contra Sigrid por sigrid-api `POST /api/sql/read`
  (cliente del repositorio, `SigridApiClient.leer_sql`). Nada escribe.
- **Cuándo:** primera pasada el 2026-12-02 (el líder, consultas q1-q18);
  repetida y ampliada el 2026-12-03 (el implementer, q19-q32). Los recuentos de
  abajo son los del 2026-12-03 y coinciden con los del 2026-12-02 donde se
  repitió la consulta (q1, q7, q8, q9, q12, q13, q14, q17, q18).
- **Qué NO hay aquí, a propósito:** ni usuarios (`usu`), ni nombres de
  proveedor (`res` de `con`), ni números de factura, ni importes. Solo códigos
  de serie, fechas, horas, `ide` de `log` y recuentos. Algunas consultas
  seleccionan `usu` o `res`; su salida se resume sin esas columnas.

## 1. Estructura (q21, q22, q7, q12)

```sql
-- q21
SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME IN ('serconcod', 'log') ORDER BY TABLE_NAME, ORDINAL_POSITION
-- q22
SELECT COUNT(*) AS filas_serconcod FROM dbo.serconcod
-- q7
SELECT ide, tip, cod, emp, res, tam, act, forzada, masnue, estini, rescon
FROM dbo.sercon WHERE tip = 14 ORDER BY emp, cod
```

- `log`: `ide, emp, ori, ope, fec, hor` (int), `usu, tab, cod, res` (varchar),
  `tip` (int), `tex` (**text**), `est` (int), `err` (text).
- `serconcod`: **0 filas** (la tabla entera): ninguna serie tiene contador.
- `sercon` con `tip` 14: 3 series, todas `emp` 0, `tam` 5: `AC<AÑO2>/`
  (albarán de compra, `ide` 87), `NTC<AÑO2>/` (228) y `PROF<AÑO2>/` (230).
- `TRANSLATE` no existe en ese SQL Server: q3 (`TRANSLATE(c.cod, ...)`) devuelve
  «'TRANSLATE' no es un nombre de función integrada reconocido».

## 2. Valores de `ope` (2026-01-23) (q1, q20, q24, q29, q30)

```sql
-- q1
SELECT tab, ope, ori, COUNT(*) AS n, MIN(hor) AS hmin, MAX(hor) AS hmax
FROM dbo.log WHERE fec = 20260123 GROUP BY tab, ope, ori ORDER BY n DESC
-- q29
SELECT l.ope, LEFT(CAST(l.tex AS varchar(60)), 18) AS tex_inicio, COUNT(*) AS n
FROM dbo.log l WHERE l.fec = 20260123 AND l.ope IN (3, 5, 6, 30)
GROUP BY l.ope, LEFT(CAST(l.tex AS varchar(60)), 18) HAVING COUNT(*) >= 5
-- q30
SELECT l.ope, LEFT(l.res, 40) AS res_inicio, COUNT(*) AS n
FROM dbo.log l WHERE l.fec = 20260123 AND l.ope IN (10, 20, 21, 23)
GROUP BY l.ope, LEFT(l.res, 40)
```

| `ope` | filas (q1, todas `ori`) | Lo que se lee en la fila |
|---|---|---|
| 1 | 639 (`tab` 'con') | alta: es la primera fila de cada albarán y sin `tex` (q14) |
| 3 | 114 (`con`) | modificación: `tex` = `campo: [anterior] <= [nuevo]` (q14, q27); también otros textos («Regeneración de ve…», 37) |
| 5 | 883 (`con`) + 475 (sin `tab`) | cambio de estado o proceso: «Comprobar albarán», «Aprobar factura», «Contabilización de…», «Proceso de Cambio…» |
| 6 | 88 (`con`) + 76 | acción: «Acción : Calcular…», «Acción (PAG…», «Importación (OBR…» |
| 10 | 535 (`tab` 'cab') | sin `res` ni `tex`: **no se lee su significado** |
| 20 / 21 | 210 / 169 | sin `res` ni `tex`: **no se lee su significado** (van en pareja) |
| 23 | 9 | «Acceso erroneo con usuario (…)» |
| 30 | 60 (`con`) | «DESHACER proceso (…)» |
| 2, 4, 8, 22, 24, 27, 99 | 47, 415, 6, 1, 71, 39, 17 | no se usan en las reglas |

## 3. `hor` no es el orden de escritura (q23, q32)

```sql
-- q23
SELECT COUNT(*) AS saltos_hor_hacia_atras FROM dbo.log a JOIN dbo.log b ON b.ide = a.ide + 1
WHERE a.fec = 20260123 AND b.fec = 20260123 AND b.hor < a.hor
-- q32
SELECT COUNT(*) AS grupos, SUM(n) AS filas FROM (SELECT l.tip, l.cod, l.hor, COUNT(*) AS n
  FROM dbo.log l WHERE l.fec = 20260123 AND l.ope = 3 AND l.tab = 'con'
  GROUP BY l.tip, l.cod, l.hor HAVING COUNT(*) > 1) g
```

- q23: **400** veces el 2026-01-23 la fila siguiente por `ide` tiene una `hor`
  MENOR. Ejemplo (q14): el alta de `ide` 7872847 lleva `hor` 10:42:56 y se
  escribió después de la de `ide` 7872826, que lleva 10:55:06. El orden real es
  `ide`. Que `hor` sea la apertura del formulario es la lectura que explica
  esas inversiones; no hay columna que lo diga.
- q32: **0** grupos con dos `ope` 3 del mismo concepto y la misma `hor` ese día:
  NO se midió que dos cambios del mismo formulario compartan `hor`, y la regla
  no lo afirma.

## 4. Filas de `log` de las series en enero (q31)

```sql
SELECT COUNT(*) AS filas_tab_ser FROM dbo.log l
WHERE l.fec BETWEEN 20260101 AND 20260131 AND l.tab LIKE 'ser%'
```

**0** filas en todo enero de 2026.

## 5. El salto de `AC26/` del 2026-01-23 (q13, q14, q25, q27, q28)

```sql
-- q27
SELECT l.ide, l.fec, l.hor, l.ope, l.cod, CAST(l.tex AS varchar(120)) AS tex
FROM dbo.log l WHERE l.tip = 14 AND l.fec BETWEEN 20260123 AND 20260126 AND l.ope = 3
  AND CAST(l.tex AS varchar(max)) LIKE '%AC26/3444[0-9]%' ORDER BY l.ide
-- q25
SELECT l.fec, l.ope, COUNT(*) AS n, MIN(l.ide), MAX(l.ide), MIN(l.cod), MAX(l.cod)
FROM dbo.log l WHERE l.tip = 14 AND l.ope = 1 AND l.fec BETWEEN 20260123 AND 20260126
  AND l.cod BETWEEN 'AC26/00862' AND 'AC26/00999' GROUP BY l.fec, l.ope
```

Secuencia por `ide` (todo `tip` 14, empresa 1):

| `ide` | Qué pasa |
|---|---|
| 7872754 | alta de `AC26/00861`: el último código bajo antes del salto |
| 7872826 | un albarán de diciembre pasa de `AC26/00765` a **`AC26/34447`** (errata de año; debía ser `AC25/`) |
| 7872847 | alta de un albarán nuevo: recibe **`AC26/34448`** (máximo del prefijo + 1) |
| 7872848 | el de 7872826 se corrige a `AC25/34447`: el código alto vivió 44 s de `hor` |
| 7872918 / 7872925 | lo mismo con `AC26/34449` → `AC25/34449` |

- q27 (2026-01-26, `ide` 7882765): `cod: [AC26/34448] <= [AC26/00863]`: el alta
  de 7872847 es hoy `AC26/00863`, y `log` la muestra con ese código también en
  la fila del 23 (`cod` es el código ACTUAL).
- q25 / q28: desde 7872847, **72** altas el 2026-01-23 y **62** el 2026-01-26
  que hoy llevan `AC26/00862`..`AC26/00999`.

## 6. La renumeración del 2026-01-26 (q17, q19, q18)

```sql
-- q19 (q17 agrupado sin usu)
SELECT l.fec, COUNT(*) AS n,
       MIN(SUBSTRING(CAST(l.tex AS varchar(max)), 7, 10)) AS antiguo_min,
       MAX(SUBSTRING(CAST(l.tex AS varchar(max)), 7, 10)) AS antiguo_max,
       MIN(l.cod) AS actual_min, MAX(l.cod) AS actual_max
FROM dbo.log l WHERE l.tip = 14 AND l.ope = 3 AND l.fec BETWEEN 20260123 AND 20260228
  AND CAST(l.tex AS varchar(max)) LIKE 'cod: [[]AC26/34%] <= [[]AC26/00%' GROUP BY l.fec
-- q18
SELECT COUNT(*) FROM dbo.con c
WHERE c.tip = 14 AND c.emp = 1 AND c.cod LIKE 'AC26/34%' AND c.fec < 20260201
```

- q19: **138** `ope` 3, todas el **2026-01-26** (17:39-18:50, una sola persona),
  de `AC26/34448`..`AC26/34678` a `AC26/00862`..`AC26/00999`.
- q18: **0** albaranes con `cod` `AC26/34%` y fecha anterior a febrero de 2026:
  no quedó ninguno del salto sin renumerar.
- q13: hoy `AC26/34440`..`AC26/34449` existen, pero con fecha de noviembre de
  2026: la serie llegó ahí por su curso normal, no por el salto.

## 7. Qué no se pudo medir

- El significado de `ope` 10, 20 y 21: sin texto en la fila. Las reglas no lo
  afirman.
- Que `hor` sea literalmente la hora de apertura del formulario: se mide que no
  sigue el orden de escritura (400 inversiones), no el porqué.
- Que un cambio en `sercon` no deje rastro en `log` (F-174, O8 de la review de
  F-173): q31 da 0 filas con `tab` `ser%` en enero de 2026, pero no se conoce
  un cambio de serie fechado ese mes con el que contrastarlo. Es un negativo
  sin caso: las reglas lo publican como no demostrado.
- Los 44 s del código alto (§5) son de `hor`, que no es la hora de guardado
  (§3): las reglas dicen «44 s según `hor`».
