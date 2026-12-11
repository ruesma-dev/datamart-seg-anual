# tests/test_f150_coeficiente.py
"""
F-150 · Los importes que salen del contrato de cada partida de venta (R20) y
los literales de su fuente, en el dominio.

F-175 (D1, R4) retira el coeficiente de VENTA de F-150: la venta es «Importe
Origen» y ya va en PEC (referencia 06 §3), así que la caja no le aplica
ninguno. Se van con él los tests de R9 (el orden contrato > master 9 > master
11 > SIN de `coeficiente_venta` y sus literales `FUENTES_COEFICIENTE` y
`AMBITO_COEFICIENTE`), de R11 (`importe_con_coeficiente`) y de R14 (el reparto
del pendiente con coeficientes y su cociente por mes). Queda lo que sigue
vigente: la fuente del IVA y la retención del contrato, el motivo de H12 y
`importe_por_porcentaje` (R20). Dominio puro: sin BBDD.
"""

from __future__ import annotations

from decimal import Decimal

from etl_sigrid.domain.proyeccion_caja import (
    FUENTES_DATO_CONTRATO,
    MOTIVO_H12_FICHA,
    importe_por_porcentaje,
)

D = Decimal


def test_f150_r19_las_fuentes_del_dato_del_contrato() -> None:
    assert FUENTES_DATO_CONTRATO == ("CONTRATO", "SIN")
    assert MOTIVO_H12_FICHA == "Ficha de la obra (tipo de IVA)"


def test_f150_r20_importe_por_porcentaje() -> None:
    assert importe_por_porcentaje(D("1190.00"), D("21.0000")) == D("249.90")
    assert importe_por_porcentaje(D("0.50"), D("1")) == D("0.01"), "0,005 -> 0,01 (HALF_UP)"
    assert importe_por_porcentaje(D("1190.00"), D("0")) == D("0.00")
    assert importe_por_porcentaje(D("1190.00"), None) is None
