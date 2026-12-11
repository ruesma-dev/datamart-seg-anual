# F-169 · Cobros agrupados (AGR) en sus facturas y la retención de cliente conciliada — requisitos (EARS)

Rigor `critico` (design, cabecera), prioridad 2. Mediciones: `progress/spec_F-169.md` (solo
lectura, 2026-12-10). Continúa F-104 (que dejó el AGR sin atribuir, D11) y revierte esa D11.
Los requisitos suponen las opciones recomendadas de design §9; si el humano elige otra, se
rehacen los afectados antes de lanzar el implementer.

## Contexto en cinco líneas

Sigrid SÍ guarda el vínculo del AGR: `dbo.cypcyp` (original → destino; `tip` 0 agrupación, 1
división). Con él, el 97,1 % de lo cobrado por AGR/DIV llega a su factura (141,6 M nuevos, 4.690
facturas). Y la diferencia de la 4308 (4,77 M) se descompone partida a partida: `RETESP` sin
efecto +13,78, facturas finales −5,55, AGR manuales −6,03, anulados +2,40, cuatro menores
(+0,38 netos) y un residuo de −0,20 M (0,48 en valor absoluto).

## A · La ingesta de `cypcyp`

- R1. El sistema debe ingerir `cypcyp` de Sigrid en `raw.cypcyp` con `ide`, `oriide`, `deside`,
  `tip` y `fec`, completa cada noche (sin columna incremental), y SIN `usu` ni `hor`
  (`exclude_columns`). (capa: unit)
- R2. El comentario de `cypcyp` en `config/tables_sigrid.yaml` debe decir el significado de `tip`
  (0 agrupación → `AGR`, 1 división → `DIV`) y que mezcla cobros y pagos. (capa: unit)

## B · Lo cobrado por AGR y DIV, atribuido a sus facturas (`ventas`)

- R3. El sistema debe publicar `ventas.cobro_agrupado_factura`: una fila por (efecto de COBRO de
  serie AGR o DIV SIN documento propio, factura de venta de origen), con `fraccion` = parte del
  efecto que corresponde a esa factura, recorriendo `raw.cypcyp` hacia atrás hasta los efectos
  originales. (capa: integración)
- R4. En una agrupación, cada original pesa su importe sobre la suma de los originales; en una
  división, el hijo hereda la composición de su padre; en cadena, los pesos se multiplican. (capa: unit)
- R5. CUANDO todas las hojas de un efecto son facturas de venta (`con.tip` 11), la suma de sus
  `fraccion` debe ser 1 (tolerancia 1e-9). (capa: unit)
- R6. SI la cadena de un efecto no llega a una factura de venta, ENTONCES la parte que no llega va
  en una fila con `factura_id` NULL y `motivo_sin_factura` = `SIN_ORIGEN` (sin padre ni documento),
  `ORIGINAL_SIN_DOCUMENTO` u `OTRO_DOCUMENTO`. (capa: unit)
- R7. Los efectos con documento propio NO entran en `cobro_agrupado_factura`: ya cuentan por su
  `documento_id` y no se cuentan dos veces. (capa: integración)
- R8. SI un original aparece en dos agrupaciones, una cadena supera 20 saltos o tiene un ciclo,
  ENTONCES `build_ventas` debe fallar con el efecto y la cifra en el mensaje. (capa: integración)
- R9. `ventas.v_factura_cobro` debe añadir AL FINAL `cobrado_agrupado`, `pendiente_agrupado`,
  `num_efectos_agrupados`, `cobrado_total` y `pendiente_total`: importe de `tesoreria.efectos` (al
  consultar) × `fraccion`, REALIZADO o PREVISTO; BAJA no suma (`R-TESORERIA-ESTADO`). `cobrado`
  y `pendiente` no cambian. (capa: integración)
- R10. `ventas.v_seguimiento_certificacion` debe calcular `cobrado`, `pendiente` y
  `estado_seguimiento` con `cobrado_total` y `pendiente_total` (D3). (capa: integración)

## C · El apunte de retención de cliente, con su documento (`retenciones`)

- R11. El sistema debe publicar `retenciones.apuntes_contables_cliente`: un apunte de las cuentas
  de `retenciones.cuentas_cliente` por fila, con su `clase` (CIERRE, APERTURA, SALDO_INICIAL,
  ALTA, BAJA: el CASE de `08_saldo_cliente.sql`, que pasa a existir UNA vez) y su documento por
  `raw.rac`: `origen_apunte` FACTURA (`con.tip` 11), COBRO (24), OTRO_DOCUMENTO o
  SIN_DOCUMENTO, con `factura_id` cuando es FACTURA, y `obra_id` por el centro del apunte. (capa: integración)
- R12. `retenciones.saldo_contable_cliente` debe agregarse de `apuntes_contables_cliente` y dar el
  mismo saldo por cuenta que hoy. (capa: integración)
- R13. Ninguna columna publicada lleva el concepto ni el texto del apunte. (capa: unit)

## D · La conciliación partida a partida (`ventas`)

- R14. El sistema debe publicar `ventas.retencion_conciliacion`: una fila por partida de una
  cuenta de `retenciones.v_cuadre_cliente`, con `cuenta_id`, `tipo_partida`, `factura_id`,
  `efecto_id`, `apunte_id`, `cliente_id`, `obra_id`, `importe_contable`, `importe_efectos`,
  `aporta` y `categoria`. (capa: integración)
- R15. La suma de `aporta` de una cuenta debe ser su `diferencia` de `v_cuadre_cliente` al
  céntimo; una guarda tumba el paso si no. (capa: integración)
- R16. Partida FACTURA (cuenta × factura): `aporta` = apuntes de la factura en la cuenta − efectos
  originales de la factura en la cuenta (sin padre en `cypcyp`, todos los estados); `categoria` CUADRA (|aporta| < 0,01),
  RETESP_SIN_EFECTO (la factura tiene `retencion_retesp` ≠ 0), FACTURA_FINAL_RETENCION (sin
  recargo a la cuenta y apuntes < 0), FACTURA_SIN_RECARGO (sin recargo y > 0) u
  OTRA_RETENCION_SIN_EFECTO, en ese orden. (capa: unit)
- R17. Partida EFECTO LIQUIDADA: `aporta` = importe + apuntes de su cobro en la cuenta (si el
  asiento cobra varios efectos de la cuenta, prorrateo por importe); CUADRA o COBRO_DESCUADRADO.
  Los apuntes de cobro de un efecto de OTRA cuenta: COBRO_OTRA_CUENTA. (capa: unit)
- R18. Partida EFECTO de BAJA sin destino en `cypcyp` (anulado) con factura o derivado:
  `aporta` = importe, EFECTO_ANULADO. (capa: unit)
- R19. Partida EFECTO sin origen (sin documento ni padre en `cypcyp`) y no anulado: `aporta` =
  −importe, EFECTO_SIN_ORIGEN; EFECTO_SIN_ORIGEN_FACTURADO si en la misma cuenta hay una
  FACTURA_FINAL_RETENCION por el mismo importe al céntimo (D8). (capa: unit)
- R20. Partida ASIENTO (apunte SIN_DOCUMENTO u OTRO_DOCUMENTO): `aporta` = importe,
  ASIENTO_SIN_DOCUMENTO. (capa: unit)
- R21. Partida RESIDUO, una por cuenta si |resto| ≥ 0,01: `aporta` = diferencia − Σ las demás,
  `categoria` SIN_EXPLICAR. Es lo único «sin explicar». (capa: unit)
- R22. La `obra_id` de una partida es la de su factura (`ventas.facturas`), la de su efecto
  (`retenciones.movimientos`), la de un efecto derivado por su factura de origen de R3 (si tiene
  varias, la partida se reparte por `fraccion`), la del centro del apunte por
  `maestro.centros_coste`, o NULL. (capa: integración)
- R23. Un oráculo Python (`etl_sigrid/domain/`) debe calcular `categoria` y `aporta` de R16-R21 y
  el reparto de R4-R6, y el SQL debe dar lo mismo en la sandbox. (capa: unit)

## E · Por cuenta, cliente y obra; F-104 al día

- R24. `ventas.retencion_cuenta` debe añadir una columna por categoría (Σ `aporta`) y
  `diferencia_sin_explicar` pasa a ser la de SIN_EXPLICAR (D6); la fórmula de F-104 desaparece.
  (capa: integración)
- R25. `ventas.v_retencion_cliente` debe sumar las mismas columnas por `cliente_id`. (capa: integración)
- R26. El sistema debe publicar la vista `ventas.v_retencion_obra`: por `obra_id` (NULL = sin
  obra), Σ `importe_contable`, Σ `importe_efectos` y Σ `aporta` por categoría de las partidas. (capa: integración)
- R27. `ventas.retencion_factura` debe añadir `agrupado_viva` y `agrupado_liquidada`: lo de sus
  efectos agrupados que llegó a la factura por R3 (D11 de F-104 revertida). (capa: integración)

## F · Frontera, diccionario y documentación

- R28. No cambian `sql/tesoreria/` ni de `sql/retenciones/` nada salvo `08_saldo_cliente.sql`
  (ya en `TOCADOS_DESPUES` de `tests/test_f040_frontera.py`). (capa: unit)
- R29. Ficha del diccionario para `raw.cypcyp`, `retenciones.apuntes_contables_cliente`,
  `ventas.cobro_agrupado_factura`, `ventas.retencion_conciliacion` y `ventas.v_retencion_obra`, y
  las columnas nuevas o cambiadas de R9, R10, R24, R25 y R27; `version` de `00_global.yaml` + 1.
  Las fichas de `v_factura_cobro` y `retencion_cuenta` dejan de decir que el AGR no se atribuye. (capa: unit)
- R30. `docs/ARCHITECTURE.md` (tablas de Sigrid copiadas, frontera de `ventas`, el vínculo
  `cypcyp`) y `azure-apps/datamart_seg_anual.md` (consume `cypcyp`; publica lo nuevo) al día. (capa: unit)
- R31. SI falta `raw.cypcyp` o `retenciones.apuntes_contables_cliente` al empezar el paso de
  `ventas`, ENTONCES `build_ventas` falla antes de tirar nada, con los dos nombres. (capa: integración)
- R32. Sin datos personales: ni `usu`, ni conceptos de apunte, ni CIF en lo publicado. (capa: unit)

## G · Verificación en Azure (MANUAL, tras la nocturna)

- R33. En Azure, Σ `aporta` = `diferencia` en las 67 cuentas; SIN_EXPLICAR ≤ 0,6 M€ en valor
  absoluto; cobertura de R3 ≥ 95 % del importe AGR/DIV no BAJA. (capa: integración)
- R34. Juan Romero recibe el aviso (la cifra ya no es 21,9 M€) con el cuadre del día y la lista de
  cuentas a revisar (lo envía el humano). (capa: integración)
