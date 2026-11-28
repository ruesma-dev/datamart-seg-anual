<!-- specs/F-172-cuenta-contable-lineas/requirements.md -->
# F-172 · Requisitos · La cuenta contable y la analítica de cada línea de contrato, albarán y factura

Pedida por Antonio del Puerto (Director Financiero), correo del 2026-11-27: listar los albaranes en
estado CON y FAC con fecha del documento del proveedor entre el 01-01-2026 y el 30-09-2026, con la
cuenta del grupo 6 de cada línea. El humano la amplía a facturas y contratos y a la cuenta
analítica. Decisiones D1-D7 del humano del 2026-11-27 (`design.md` §9); D7 se decidió (a) ese
mismo día, y estos requisitos son los de esa opción. Cifras medidas en Azure (solo lectura):
`design.md` §1.

Glosario. **Cuenta de la línea**: la cuenta auxiliar del plan (`con.tip = 17`) de `ctrpro.cueide`,
`dcapro.cueide` y `dcfpro.cueide`. **Analítica de la línea**: la cuenta analítica (`con.tip = 19`)
de `caaide` en las mismas tablas. **Cuenta de cabecera**: `dca.cueide` / `dcf.cueide`, la del
PROVEEDOR, que `compras.albaranes.cuenta_contable` publica desde F-128. **CR**: cuenta restringida
de F-135 (`restriccion_personal.REGEX_CUENTA_RESTRINGIDA`). **CP**: cuenta analítica de
contrapartida de un trabajador, con el criterio C3 de F-127 tal cual (`08_mayor_analitico.sql`,
CTE `cp`); su nombre es el del trabajador. **Las seis columnas**: `cuenta_linea_id`,
`codigo_cuenta_linea`, `nombre_cuenta_linea`, `cuenta_analitica_linea_id`,
`codigo_cuenta_analitica_linea` y `nombre_cuenta_analitica_linea` (D5).

## Las tablas de líneas

R1. El sistema debe publicar las seis columnas AL FINAL de `compras.contrato_lineas`,
`compras.albaran_lineas` y `compras.factura_lineas`, detrás de `necesidad_linea_id` y en ese
orden, con `NULLIF(l.cueide, 0)` y `NULLIF(l.caaide, 0)` como ids y el `con.cod` de cada una como
código. (capa: unit)

R2. El sistema debe resolver cada cuenta con un `LEFT JOIN raw.con` por `NULLIF(l.<campo>, 0)` (la
expresión de la cabecera de F-128) y la marca CP con un `LEFT JOIN` a la tabla temporal de R5, sin
ningún otro `JOIN` nuevo y con el `WHERE EXISTS` de siempre. (capa: unit)

R3. El sistema debe publicar como `nombre_cuenta_linea` el `con.res` de la cuenta, SALVO si su
código casa con `REGEX_CUENTA_RESTRINGIDA`: entonces `TEXTO_CUENTA_ENMASCARADA` («(cuenta
restringida)»); el id y el código, siempre (D1). El SQL lleva los dos literales tal cual y un test
los compara con `etl_sigrid/domain/restriccion_personal.py`. (capa: unit)

R4. El sistema debe publicar como `nombre_cuenta_analitica_linea` el `con.res` de la analítica,
SALVO si es una CP: entonces el mismo `TEXTO_CUENTA_ENMASCARADA`; el id y el código, siempre
(D2, derivado de D1). (capa: unit)

R5. El sistema debe calcular las CP UNA vez por build, al principio de `01_documentos.sql`, en
`CREATE TEMP TABLE _f172_cuentas_cp ON COMMIT DROP` con clave por cuenta, y su `SELECT` debe ser el
de la CTE `cp` de `contabilidad/08_mayor_analitico.sql` (con sus CTE previas); un test compara los
dos textos normalizados. (capa: unit)

R6. SI la línea no trae cuenta (`cueide` o `caaide` 0 o nulo), ENTONCES su id, código y nombre deben
ser NULL. SI la trae pero no resuelve en `raw.con`, ENTONCES el id debe publicarse y el código y el
nombre deben ser NULL. (capa: unit)

R7. El sistema debe conservar el grano: `linea_id` sigue siendo clave primaria declarada de las tres
tablas y el número de filas es el de `raw.ctrpro` / `raw.dcapro` / `raw.dcfpro` con cabecera.
(capa: unit)

R8. El sistema debe conservar, sin mover ni renombrar, las 15 columnas de `contrato_lineas` y las 19
de `albaran_lineas` y de `factura_lineas`, en su orden. (capa: unit)

## La tabla unificada `compras.fact_compras_linea`

R9. El sistema debe añadir AL FINAL de las tres ramas del `UNION ALL`, detrás de `codigo_contrato`,
las seis columnas de su tabla de líneas (`l.`) y después `albaran_linea_id`: en la rama FACTURA,
`l.albaran_linea_id`; en CONTRATO y ALBARAN, `NULL` con el tipo de la rama FACTURA. (capa: unit)

R10. El sistema debe conservar el grano y las 21 columnas de siempre de `fact_compras_linea`:
ninguna rama gana un `JOIN` ni un filtro. (capa: unit)

R11. En la rama FACTURA, el sistema debe publicar la cuenta de la LÍNEA DE FACTURA, no la del
albarán de origen, y ninguna columna derivada con la cuenta del albarán (D4). (capa: unit)

## El perfil total ve el nombre abierto (D1)

R12. El sistema no debe crear ningún objeto, esquema ni `GRANT` para el nombre abierto: el perfil
total lo lee por `cuenta_linea_id` en `contabilidad_restringida.plan_cuentas.nombre_cuenta`
(`cuenta_id`) y por `cuenta_analitica_linea_id` en `maestro.cuentas_analiticas.descripcion_cuenta`
mientras F-167 no la cambie (D7). Las fichas lo dicen y un test comprueba que las dos columnas de
destino existen en su SQL. (capa: unit)

## El diccionario

R13. Las fichas de las cuatro tablas deben documentar las columnas nuevas (significado,
`nulo_significa` y `agregacion: no_sumable` en los ids), sin pendientes nuevos. (capa: unit)

R14. La ficha de `codigo_cuenta_linea` debe decir que es la cuenta de la LÍNEA y no la de cabecera
(`compras.albaranes.cuenta_contable`, la del proveedor), y que el código solo es único dentro de su
empresa (`R-CODIGO-POR-EMPRESA`): se agrupa por el id. Igual la analítica. (capa: unit)

R15. Las fichas de `factura_lineas` y de `fact_compras_linea` deben avisar de que la línea
facturada DESDE UN ALBARÁN lleva la cuenta puente del proveedor (4009, 4109, 4149: el 99,8 % de
esas líneas) y dar la unión a su cuenta de gasto:
`factura_lineas.albaran_linea_id = albaran_lineas.linea_id` (en `fact_compras_linea`, con
`tipo_doc = 'ALBARAN'` y `linea_id`). (capa: unit)
*Nota de implementación (2026-11-28, desviación 3 de `progress/impl_F-172.md`, aceptada por el
reviewer):* desde `fact_compras_linea` la unión va por la rama de albarán con `tipo_doc` ALBARAN,
PROFORMA o NOTA, no solo 'ALBARAN': en Azure, el albarán de origen de las líneas de factura es
ALBARAN en 855.881, PROFORMA en 18.035, NOTA en 7 y OTRO en 1; con solo 'ALBARAN' se perderían
18.043. Queda fuera la línea OTRO, ambigua porque OTRO sale en las dos ramas.

R16. Las fichas de `nombre_cuenta_linea` y `nombre_cuenta_analitica_linea` deben decir que en las
CR y en las CP viene enmascarado, por qué, y dónde lo lee el perfil total (R12). (capa: unit)

R17. La ficha de `compras.albaranes.cuenta_contable` debe decir que es la cuenta de CABECERA (del
proveedor) y mandar a `albaran_lineas.codigo_cuenta_linea`. (capa: unit)

R18. `version` de `config/diccionario/00_global.yaml` debe ser la siguiente a la de `main` en el
momento del merge, con su entrada de historia «(F-172, ...)»; sin regla dura nueva. (capa: unit)

## Permisos y documentación

R19. Las cuatro tablas deben seguir en `compras` (que lee el perfil restringido) y fuera de
`DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES`, sin tocar `grants.py`, `settings.py` ni
`infra/sql/02_roles.sql`. (capa: unit)

R20. Ningún nombre ni código completo de una cuenta CR o CP debe aparecer en el repositorio (fichas,
SQL, tests, specs ni `progress/`). (capa: unit)

R21. `docs/ARCHITECTURE.md` debe explicar cabecera frente a línea, la cuenta puente, las dos
máscaras y dónde está el nombre abierto; el mapa de `CLAUDE.md` debe nombrar las columnas.
(capa: unit)

R22. `azure-apps/datamart_seg_anual.md` debe describir las columnas nuevas de las cuatro tablas,
quién las lee y que ninguna columna existente se mueve, en un commit aparte en `azure-apps`.
(capa: unit)

## Verificación contra la base (MANUAL, humano)

R23. CUANDO `compras` se reconstruya en Azure con la imagen nueva, las filas de cada tabla de
líneas deben ser las de su `raw` con cabecera y las de `fact_compras_linea`, la suma de sus ramas;
ninguna línea con código CR ni con analítica CP debe llevar un nombre distinto de «(cuenta
restringida)», y el número de líneas con analítica CP debe ser el del `cp` de F-127 de esa noche.
(capa: integración)

R24. CUANDO el login del perfil restringido consulte con el filtro de Antonio
(`estado_codigo IN ('CON','FAC')` y `fecha_documento` del 01-01-2026 al 30-09-2026), debe leer las
seis columnas y obtener del orden de 30.000 albaranes y 133.018 líneas, 133.012 del grupo 6; y el
login total debe leer el nombre abierto de una CR por R12. (capa: integración)
