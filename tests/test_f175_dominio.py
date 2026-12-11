# tests/test_f175_dominio.py
"""
F-175 · La caja sin coeficiente doble en la venta y la retención por su
mecanismo, en el dominio (R4, R6, R9).

La venta (ámbito 7) es «Importe Origen» y ya va en PEC (Control de Costes,
2026-12-10, `docs/referencia/06_correos_coeficientes_iva_caja.md` §3): la caja
no le reaplica ningún coeficiente, así que el dominio deja de exponer el
coeficiente de venta de F-150 (R4). El hueco de H26 compara la venta real con
lo facturado COMPARABLE: la base facturada más la retención `DESCUENTO`
(`RETESP`) de esas facturas (R6). Y la retención tiene dos mecanismos (§3.1):
`EFECTO` (clases 4 y 5, `RET5`) y `DESCUENTO` (clase 1, `RETESP`) (R9).
Dominio puro: sin BBDD.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from etl_sigrid.domain import proyeccion_caja as dom

D = Decimal


# ---------------------------------------------------------------------------
# R4 · lo retirado no está; lo que usa F-160 sigue
# ---------------------------------------------------------------------------

RETIRADOS = (
    "coeficiente_venta", "_coeficiente_master", "importe_con_coeficiente",
    "coeficiente_medio", "factor_coeficientes", "FUENTES_COEFICIENTE",
    "AMBITO_COEFICIENTE", "FUENTE_MEDIA_OBRA",
)


@pytest.mark.parametrize("nombre", RETIRADOS)
def test_f175_r4_el_dominio_no_expone_el_coeficiente_de_venta(nombre: str) -> None:
    assert not hasattr(dom, nombre), nombre


@pytest.mark.parametrize("nombre", (
    "leer_coeficientes_contrato", "CLASE_POR_CODIGO", "SEPARADOR_LINEAS", "SEPARADOR_CAMPOS",
))
def test_f175_r4_sigue_lo_que_usa_f160(nombre: str) -> None:
    assert hasattr(dom, nombre), nombre


def test_f175_r4_importe_por_porcentaje_se_queda() -> None:
    """El IVA y la retención del contrato siguen saliendo de un porcentaje."""
    assert dom.importe_por_porcentaje(D("1000.00"), D("5")) == D("50.00")


# ---------------------------------------------------------------------------
# R6 · el hueco con lo facturado comparable
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("real", "facturado", "descuento", "esperado"), [
    # La 0702: 313.618,59 de venta, 297.937,66 de base facturada y 15.680,93 de
    # RETESP retenido: lo facturado comparable cubre la venta, hueco 0.
    (D("313618.59"), D("297937.66"), D("15680.93"), (D("0.00"), D("0.00"))),
    # Sin el descuento, el retenido quedaba DENTRO del hueco (el error de D2).
    (D("313618.59"), D("297937.66"), None, (D("15680.93"), D("0.00"))),
    (D("1500"), D("1000"), D("100"), (D("400.00"), D("0.00"))),
    (D("1000"), D("1000"), D("100"), (D("0.00"), D("100.00"))),
    (D("1000"), D("900"), D("100"), (D("0.00"), D("0.00"))),
    (D("100.005"), D("0"), D("0"), (D("100.01"), D("0.00"))),
    (D("0"), D("0"), D("100.005"), (D("0.00"), D("100.01"))),
])
def test_f175_r6_hueco_con_lo_facturado_comparable(real, facturado, descuento, esperado) -> None:
    assert dom.hueco_facturacion(real, facturado, descuento) == esperado


@pytest.mark.parametrize(("real", "facturado", "descuento", "esperado"), [
    (None, None, None, (D("0.00"), D("0.00"))),
    (D("300"), None, None, (D("300.00"), D("0.00"))),
    (None, D("100"), D("50"), (D("0.00"), D("150.00"))),
    (D("300"), None, D("50"), (D("250.00"), D("0.00"))),
    (D("300"), D("50"), None, (D("250.00"), D("0.00"))),
])
def test_f175_r6_none_cuenta_cero(real, facturado, descuento, esperado) -> None:
    assert dom.hueco_facturacion(real, facturado, descuento) == esperado


def test_f175_r6_el_tercer_argumento_es_opcional() -> None:
    """Sin descuento, el hueco de F-150 sobre la venta tal cual."""
    assert dom.hueco_facturacion(D("1500"), D("1000")) == (D("500.00"), D("0.00"))


def test_f175_r6_facturado_negativo_por_rectificativas() -> None:
    """Las rectificativas restan en `totbas` y en `dvfrec.cuo`: el neto puede ser negativo."""
    assert dom.hueco_facturacion(D("100"), D("-50"), D("-10")) == (D("160.00"), D("0.00"))
    assert dom.hueco_facturacion(D("100"), D("50"), D("-10")) == (D("60.00"), D("0.00"))


def test_f175_r6_nunca_los_dos_positivos_y_al_centimo() -> None:
    for real in (D("0"), D("99.994"), D("100"), D("250.555")):
        for facturado in (D("-20"), D("0"), D("80"), D("300")):
            for descuento in (D("0"), D("20.005"), D("-5")):
                pendiente, por_delante = dom.hueco_facturacion(real, facturado, descuento)
                assert pendiente == 0 or por_delante == 0
                assert pendiente.as_tuple().exponent == -2
                assert por_delante.as_tuple().exponent == -2
                c = facturado + descuento
                assert pendiente == max(D(0), real - c).quantize(D("0.01"), rounding="ROUND_HALF_UP")
                assert por_delante == max(D(0), c - real).quantize(D("0.01"), rounding="ROUND_HALF_UP")


# ---------------------------------------------------------------------------
# R9 · el mecanismo de la retención
# ---------------------------------------------------------------------------


def test_f175_r9_los_literales() -> None:
    assert dom.MECANISMOS_RETENCION == ("EFECTO", "DESCUENTO")
    assert dom.CLASES_EFECTO == (4, 5)
    assert dom.CLASE_DESCUENTO == 1


@pytest.mark.parametrize(("clase", "esperado"), [
    (4, "EFECTO"),
    (5, "EFECTO"),
    (1, "DESCUENTO"),
    (None, None),
    (0, None),
    (2, None),
    (3, None),
    (6, None),
    (-1, None),
    (-5, None),
    (14, None),
    (15, None),
])
def test_f175_r9_mecanismo_por_clase(clase, esperado) -> None:
    assert dom.mecanismo_retencion(clase) == esperado


def test_f175_r9_todo_mecanismo_es_uno_de_los_dos() -> None:
    for clase in range(-3, 20):
        mecanismo = dom.mecanismo_retencion(clase)
        assert mecanismo is None or mecanismo in dom.MECANISMOS_RETENCION
