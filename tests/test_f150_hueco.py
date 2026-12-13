# tests/test_f150_hueco.py
"""
F-150 · El hueco de facturación de H26 (R22, N6), en el dominio.

Lo ejecutado y no facturado también se cobra: el hueco de una obra es lo real
a origen menos lo facturado, NETO POR OBRA y nunca por contrato. Lo facturado
por delante NUNCA es caja a cobrar: se publica aparte y el hueco se queda en 0.

F-175 (D1, D2): la venta real va tal cual (ya en PEC, sin coeficiente), y lo
facturado se compara con la retención `DESCUENTO` sumada (tercer argumento,
`tests/test_f175_dominio.py`). Fuera, con la media de la obra, los tests de
`coeficiente_medio` y `FUENTE_MEDIA_OBRA` (R22 de F-150, `MEDIA_OBRA`). Los de
abajo siguen valiendo con dos argumentos. Dominio puro: sin BBDD.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from etl_sigrid.domain.proyeccion_caja import hueco_facturacion

D = Decimal


# ---------------------------------------------------------------------------
# R22 · el hueco, neto y con suelo 0
# ---------------------------------------------------------------------------


def test_f150_r22_lo_real_por_encima_de_lo_facturado_es_hueco() -> None:
    assert hueco_facturacion(D("1500.00"), D("1000.00")) == (D("500.00"), D("0.00"))


def test_f150_r22_lo_facturado_por_delante_no_es_hueco() -> None:
    assert hueco_facturacion(D("1000.00"), D("1500.00")) == (D("0.00"), D("500.00"))


def test_f150_r22_igual_es_cero_y_cero() -> None:
    assert hueco_facturacion(D("1000"), D("1000")) == (D("0.00"), D("0.00"))


@pytest.mark.parametrize(("real", "facturado", "esperado"), [
    (None, D("300"), (D("0.00"), D("300.00"))),
    (D("300"), None, (D("300.00"), D("0.00"))),
    (None, None, (D("0.00"), D("0.00"))),
])
def test_f150_r22_none_cuenta_cero(real, facturado, esperado) -> None:
    assert hueco_facturacion(real, facturado) == esperado


def test_f150_r22_al_centimo_la_mitad_hacia_arriba() -> None:
    assert hueco_facturacion(D("100.005"), D("0")) == (D("100.01"), D("0.00"))
    assert hueco_facturacion(D("0"), D("100.005")) == (D("0.00"), D("100.01"))
    pendiente, por_delante = hueco_facturacion(D("1"), D("0"))
    assert pendiente.as_tuple().exponent == -2 and por_delante.as_tuple().exponent == -2


def test_f150_r22_facturado_negativo_por_rectificativas() -> None:
    """Las rectificativas (`cla` 1024) ya restan en `totbas`: el neto puede ser negativo."""
    assert hueco_facturacion(D("100"), D("-50")) == (D("150.00"), D("0.00"))
