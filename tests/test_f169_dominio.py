# tests/test_f169_dominio.py
"""
F-169 · El oráculo de la atribución del AGR y de la conciliación (R4-R6, R8, R16-R21, R23).

`etl_sigrid/domain/ventas_conciliacion.py`, puro: sin red ni base. El SQL que
corre es `sql/ventas/04b_cobro_agrupado.sql` y `06d_conciliacion_retencion.sql`;
`tests/test_f169_sandbox.py` comprueba que da lo mismo que esto.
"""

from __future__ import annotations

import ast
from decimal import Decimal
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
D = Decimal
FACTURA, OTRO = 11, 15


def _mod():
    from etl_sigrid.domain import ventas_conciliacion

    return ventas_conciliacion


def _reparto(efecto: int, enlaces: dict, importes: dict, documento: dict) -> dict:
    """{(factura_id, motivo): (fraccion, hoja_id, profundidad)}"""
    filas = _mod().reparto_agrupado(
        efecto, enlaces, {k: D(str(v)) for k, v in importes.items()}, documento)
    assert len({(f.factura_id, f.motivo_sin_factura) for f in filas}) == len(filas)
    return {(f.factura_id, f.motivo_sin_factura): (f.fraccion, f.hoja_id, f.profundidad)
            for f in filas}


def _cerca(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) < D("1e-9")


# ===========================================================================
# R4-R6, R8 · el reparto de un agrupado entre las facturas de sus originales
# ===========================================================================


def test_f169_r4_agrupacion_pesa_por_importe() -> None:
    filas = _reparto(10, {10: [(1, 0), (2, 0), (3, 0)]}, {1: 50, 2: 30, 3: 20},
                     {1: (101, FACTURA), 2: (102, FACTURA), 3: (103, FACTURA)})
    assert filas == {(101, None): (D("0.5"), 1, 1), (102, None): (D("0.3"), 2, 1),
                     (103, None): (D("0.2"), 3, 1)}


def test_f169_r4_division_hereda_la_composicion_del_padre() -> None:
    """20 y 21 son DIV del AGR 10: cada uno lleva la mezcla del AGR, no su importe."""
    enlaces = {10: [(1, 0), (2, 0)], 20: [(10, 1)], 21: [(10, 1)]}
    docs = {1: (101, FACTURA), 2: (102, FACTURA)}
    importes = {1: 75, 2: 25, 10: 100, 20: 60, 21: 40}
    esperado = {(101, None): (D("0.75"), 1, 2), (102, None): (D("0.25"), 2, 2)}
    assert _reparto(20, enlaces, importes, docs) == esperado
    assert _reparto(21, enlaces, importes, docs) == esperado


def test_f169_r4_el_tip_2_tambien_es_division() -> None:
    assert _reparto(20, {20: [(1, 2)]}, {1: 75}, {1: (101, FACTURA)}) == {
        (101, None): (D(1), 1, 1)}


def test_f169_r4_en_cadena_los_pesos_se_multiplican() -> None:
    """30 agrupa un DIV (20, mitad 101 y mitad 102) y un original (3)."""
    enlaces = {10: [(1, 0), (2, 0)], 20: [(10, 1)], 30: [(20, 0), (3, 0)]}
    filas = _reparto(30, enlaces, {1: 10, 2: 10, 10: 20, 20: 20, 3: 60},
                     {1: (101, FACTURA), 2: (102, FACTURA), 3: (103, FACTURA)})
    assert filas == {(101, None): (D("0.125"), 1, 3), (102, None): (D("0.125"), 2, 3),
                     (103, None): (D("0.75"), 3, 1)}


def test_f169_r4_una_factura_por_dos_hojas_suma_y_da_la_hoja_menor() -> None:
    filas = _reparto(10, {10: [(7, 0), (3, 0), (5, 0)]}, {7: 10, 3: 30, 5: 60},
                     {7: (101, FACTURA), 3: (101, FACTURA), 5: (102, FACTURA)})
    assert filas == {(101, None): (D("0.4"), 3, 1), (102, None): (D("0.6"), 5, 1)}


def test_f169_r4_la_profundidad_es_la_de_la_hoja_mas_lejana() -> None:
    enlaces = {10: [(1, 0)], 30: [(10, 0), (2, 0)]}
    filas = _reparto(30, enlaces, {1: 10, 2: 30, 10: 10}, {1: (101, FACTURA), 2: (101, FACTURA)})
    assert filas == {(101, None): (D(1), 1, 2)}


def test_f169_r4_originales_que_suman_cero_partes_iguales() -> None:
    filas = _reparto(10, {10: [(1, 0), (2, 0)]}, {1: 10, 2: -10},
                     {1: (101, FACTURA), 2: (102, FACTURA)})
    assert {k: v[0] for k, v in filas.items()} == {(101, None): D("0.5"), (102, None): D("0.5")}


def test_f169_r4_un_original_sin_importe_pesa_cero() -> None:
    filas = _reparto(10, {10: [(1, 0), (2, 0)]}, {1: 10}, {1: (101, FACTURA), 2: (102, FACTURA)})
    assert {k: v[0] for k, v in filas.items()} == {(101, None): D(1), (102, None): D(0)}


def test_f169_r5_las_fracciones_suman_uno() -> None:
    enlaces = {10: [(1, 0), (2, 0), (3, 0)], 11: [(4, 0), (5, 0), (6, 0)], 12: [(10, 0), (11, 0)]}
    importes = {1: "33.33", 2: "0.01", 3: "17.77", 4: "7", 5: "-2.5", 6: "1.11", 10: "51.11",
                11: "5.61"}
    docs = {i: (100 + i, FACTURA) for i in range(1, 7)}
    filas = _reparto(12, enlaces, importes, docs)
    assert len(filas) == 6 and all(k[1] is None for k in filas)
    assert _cerca(sum((v[0] for v in filas.values()), D(0)), D(1))


def test_f169_r6_los_tres_motivos() -> None:
    """2 no tiene documento; 3 y 4 apuntan a uno que no es una factura de venta."""
    filas = _reparto(10, {10: [(1, 0), (2, 0), (3, 0), (4, 0)]}, {1: 40, 2: 30, 3: 20, 4: 10},
                     {1: (101, FACTURA), 3: (900, OTRO), 4: (901, None)})
    assert filas == {(101, None): (D("0.4"), 1, 1),
                     (None, "ORIGINAL_SIN_DOCUMENTO"): (D("0.3"), 2, 1),
                     (None, "OTRO_DOCUMENTO"): (D("0.3"), 3, 1)}


def test_f169_r6_sin_padres_ni_documento_es_sin_origen() -> None:
    assert _reparto(10, {}, {10: 99}, {}) == {(None, "SIN_ORIGEN"): (D(1), 10, 0)}


def test_f169_r6_los_motivos_son_tres_y_en_orden() -> None:
    assert _mod().MOTIVOS_SIN_FACTURA == ("SIN_ORIGEN", "ORIGINAL_SIN_DOCUMENTO", "OTRO_DOCUMENTO")


def test_f169_r8_un_ciclo_falla_con_el_efecto() -> None:
    with pytest.raises(_mod().ErrorCadena, match=r"efecto 10\b.*ciclo"):
        _reparto(10, {10: [(1, 0)], 1: [(2, 1)], 2: [(10, 1)]}, {}, {})


def _cadena(saltos: int) -> dict:
    return {i: [(i - 1, 1)] for i in range(1, saltos + 1)}


def test_f169_r8_veinte_saltos_valen_y_veintiuno_no() -> None:
    assert _mod().MAX_SALTOS == 20
    assert _reparto(20, _cadena(20), {}, {0: (101, FACTURA)}) == {(101, None): (D(1), 0, 20)}
    with pytest.raises(_mod().ErrorCadena, match=r"efecto 21\b.*20 saltos"):
        _reparto(21, _cadena(21), {}, {0: (101, FACTURA)})


@pytest.mark.parametrize("enlaces", [{10: [(1, 1), (2, 1)]}, {10: [(1, 0), (2, 1)]}])
def test_f169_r8_una_division_con_dos_padres_falla(enlaces: dict) -> None:
    with pytest.raises(_mod().ErrorCadena, match=r"efecto 10\b.*dos padres"):
        _reparto(10, enlaces, {1: 1, 2: 1}, {1: (101, FACTURA), 2: (102, FACTURA)})


# ===========================================================================
# R16-R21 · las categorías
# ===========================================================================


@pytest.mark.parametrize(("contable", "efectos", "retesp", "recargo", "categoria"), [
    ("100", "100", "50", "0", "CUADRA"),
    ("100", "99.991", "0", "0", "CUADRA"),
    ("100", "99.99", "0", "5", "OTRA_RETENCION_SIN_EFECTO"),
    ("99.99", "100", "0", "5", "OTRA_RETENCION_SIN_EFECTO"),
    ("100", "0", "100", "100", "RETESP_SIN_EFECTO"),
    ("-100", "0", "-100", "0", "RETESP_SIN_EFECTO"),
    ("-100", "0", "0", "0", "FACTURA_FINAL_RETENCION"),
    ("-0.01", "0", "0", "0", "FACTURA_FINAL_RETENCION"),
    ("100", "0", "0", "0", "FACTURA_SIN_RECARGO"),
    ("0.01", "0", "0", "0", "FACTURA_SIN_RECARGO"),
    ("0", "100", "0", "0", "OTRA_RETENCION_SIN_EFECTO"),
    ("100", "0", "0", "100", "OTRA_RETENCION_SIN_EFECTO"),
    ("-100", "0", "0", "-100", "OTRA_RETENCION_SIN_EFECTO"),
])
def test_f169_r16_categoria_factura(contable, efectos, retesp, recargo, categoria) -> None:
    assert _mod().categoria_factura(D(contable), D(efectos), D(retesp), D(recargo)) == categoria


@pytest.mark.parametrize(("importe", "apuntes", "categoria"), [
    ("100", "-100", "CUADRA"), ("100", "-99.991", "CUADRA"), ("100", "-99.99", "COBRO_DESCUADRADO"),
    ("100", "-100.01", "COBRO_DESCUADRADO"), ("100", "0", "COBRO_DESCUADRADO"),
    ("-100", "100", "CUADRA"), ("100", "100", "COBRO_DESCUADRADO"),
])
def test_f169_r17_categoria_cobro(importe, apuntes, categoria) -> None:
    assert _mod().categoria_cobro(D(importe), D(apuntes)) == categoria


@pytest.mark.parametrize(("importe", "finales", "categoria"), [
    ("472500", ["472500", "1"], "EFECTO_SIN_ORIGEN_FACTURADO"),
    ("472500", ["472500.00"], "EFECTO_SIN_ORIGEN_FACTURADO"),
    ("472500", ["472500.01", "472499.99"], "EFECTO_SIN_ORIGEN"),
    ("472500", ["-472500"], "EFECTO_SIN_ORIGEN"),
    ("472500", [], "EFECTO_SIN_ORIGEN"),
])
def test_f169_r19_categoria_efecto_sin_origen(importe, finales, categoria) -> None:
    assert _mod().categoria_efecto_sin_origen(D(importe), [D(f) for f in finales]) == categoria


def test_f169_r21_residuo() -> None:
    assert _mod().residuo(D("10.05"), [D(3), D("-2.5"), D("0.05")]) == D("9.50")
    assert _mod().residuo(D("-1"), []) == D("-1")


def test_f169_r14_categorias_y_tipos_de_partida() -> None:
    mod = _mod()
    assert mod.CATEGORIAS == (
        "CUADRA", "RETESP_SIN_EFECTO", "FACTURA_FINAL_RETENCION", "FACTURA_SIN_RECARGO",
        "OTRA_RETENCION_SIN_EFECTO", "COBRO_DESCUADRADO", "COBRO_OTRA_CUENTA", "EFECTO_ANULADO",
        "EFECTO_SIN_ORIGEN", "EFECTO_SIN_ORIGEN_FACTURADO", "ASIENTO_SIN_DOCUMENTO",
        "SIN_EXPLICAR",
    )
    assert mod.TIPOS_PARTIDA == ("FACTURA", "EFECTO", "COBRO", "ASIENTO", "RESIDUO")


# ===========================================================================
# R17 · el prorrateo de un asiento entre sus efectos
# ===========================================================================


def test_f169_r17_prorrateo_al_centimo_y_sin_perder_nada() -> None:
    reparto = _mod().prorrateo
    assert reparto(D("-150"), [D(100), D(50)]) == [D("-100.00"), D("-50.00")]
    tercios = reparto(D("100"), [D(1), D(1), D(1)])
    assert tercios == [D("33.33"), D("33.34"), D("33.33")] and sum(tercios) == D(100)
    assert reparto(D("10"), [D(5), D(-5)]) == [D("5.00"), D("5.00")], "suma 0: partes iguales"
    assert reparto(D("-0.01"), [D(1), D(1)]) == [D("-0.01"), D("0.00")], "el medio, hacia fuera"
    assert reparto(D("7"), [D(3)]) == [D("7.00")]


# ===========================================================================
# R15-R21 · una cuenta entera
# ===========================================================================


def _cuenta():
    """Una cuenta con todo lo que puede pasar. Importes a mano en cada línea."""
    m = _mod()
    ap, ef = m.Apunte, m.Efecto
    apuntes = [
        ap(1, 901, D(200), "FACTURA", 101),        # RETESP sin efecto
        ap(2, 902, D(100), "FACTURA", 102),        # cuadra con el efecto 1
        ap(3, 903, D(-40), "FACTURA", 103),        # factura final
        ap(4, 904, D(30), "FACTURA", 104),         # sube sin recargo
        ap(5, 905, D(-100), "COBRO", None),        # cobro de 1 y 2 (100): 60 y 40
        ap(6, 906, D(-25), "COBRO", None),         # cobro de un efecto de otra cuenta
        ap(7, 907, D(9), "SIN_DOCUMENTO", None),
        ap(8, 908, D(-3), "OTRO_DOCUMENTO", None),
        ap(9, 902, D("0.50"), "FACTURA", 102),     # otro apunte de la misma factura
    ]
    efectos = [
        ef(1, D("60"), "LIQUIDADA", 102, True, False, False, frozenset({905})),
        ef(2, D("40.50"), "LIQUIDADA", 102, True, False, False, frozenset({905})),
        ef(3, D(40), "VIVA", None, False, False, False),    # manual, casa con la final
        ef(4, D(15), "VIVA", None, False, False, False),    # manual
        ef(5, D(8), "BAJA", 105, True, False, False),       # anulado con factura
        ef(6, D(70), "BAJA", None, False, False, False),    # anulado manual: no aporta
        ef(7, D(5), "BAJA", None, False, False, True),      # manual dividido: sin origen
        ef(8, D(4), "VIVA", None, False, True, False),      # su hijo, por 4: residuo
        ef(9, D(6), "VIVA", 106, True, False, False),       # vivo con factura sin apunte
        ef(10, D(2), "BAJA", None, False, True, False),     # derivado anulado
        ef(11, D(1), "VIVA", None, True, False, False),     # con otro documento: residuo
    ]
    recargos = {101: (D(200), D(200)), 102: (D(0), D(100)), 105: (D(0), D(8)), 106: (D(0), D(0))}
    return m.conciliar_cuenta(apuntes, efectos, recargos)


def _por_clave(partidas) -> dict:
    return {(p.tipo_partida, p.factura_id, p.efecto_id, p.apunte_id, p.categoria):
            (p.importe_contable, p.importe_efectos, p.aporta) for p in partidas}


def test_f169_r16_r21_la_cuenta_partida_a_partida() -> None:
    cero = D("0.00")
    assert _por_clave(_cuenta()) == {
        ("FACTURA", 101, None, None, "RETESP_SIN_EFECTO"): (D(200), D(0), D(200)),
        ("FACTURA", 102, None, None, "CUADRA"): (D("100.50"), D("100.50"), cero),
        ("FACTURA", 103, None, None, "FACTURA_FINAL_RETENCION"): (D(-40), D(0), D(-40)),
        ("FACTURA", 104, None, None, "FACTURA_SIN_RECARGO"): (D(30), D(0), D(30)),
        ("FACTURA", 105, None, None, "OTRA_RETENCION_SIN_EFECTO"): (D(0), D(8), D(-8)),
        ("FACTURA", 106, None, None, "OTRA_RETENCION_SIN_EFECTO"): (D(0), D(6), D(-6)),
        # -100 entre 60 y 40,50: -59,70 y -40,30
        ("EFECTO", 102, 1, None, "COBRO_DESCUADRADO"): (D("-59.70"), D(-60), D("0.30")),
        ("EFECTO", 102, 2, None, "COBRO_DESCUADRADO"): (D("-40.30"), D("-40.50"), D("0.20")),
        ("COBRO", None, None, 6, "COBRO_OTRA_CUENTA"): (D(-25), D(0), D(-25)),
        ("EFECTO", 105, 5, None, "EFECTO_ANULADO"): (D(0), D(-8), D(8)),
        ("EFECTO", None, 10, None, "EFECTO_ANULADO"): (D(0), D(-2), D(2)),
        ("EFECTO", None, 3, None, "EFECTO_SIN_ORIGEN_FACTURADO"): (D(0), D(40), D(-40)),
        ("EFECTO", None, 4, None, "EFECTO_SIN_ORIGEN"): (D(0), D(15), D(-15)),
        ("EFECTO", None, 7, None, "EFECTO_SIN_ORIGEN"): (D(0), D(5), D(-5)),
        ("ASIENTO", None, None, 7, "ASIENTO_SIN_DOCUMENTO"): (D(9), D(0), D(9)),
        ("ASIENTO", None, None, 8, "ASIENTO_SIN_DOCUMENTO"): (D(-3), D(0), D(-3)),
        # saldo 171,50 - viva 66 = 105,50; las demas suman 107,50
        ("RESIDUO", None, None, None, "SIN_EXPLICAR"): (D(0), D("2.00"), D("-2.00")),
    }


def test_f169_r15_las_partidas_suman_la_diferencia() -> None:
    assert sum((p.aporta for p in _cuenta()), D(0)) == D("171.50") - D(66)


def test_f169_r17_un_efecto_liquidado_sin_apunte_de_cobro_descuadra() -> None:
    m = _mod()
    [factura, efecto] = m.conciliar_cuenta(
        [m.Apunte(1, 900, D(10), "FACTURA", 101)],
        [m.Efecto(1, D(10), "LIQUIDADA", 101, True, False, False)], {101: (D(0), D(10))})
    assert (factura.categoria, efecto.categoria, efecto.aporta) == (
        "CUADRA", "COBRO_DESCUADRADO", D(10))


def test_f169_r17_un_efecto_cobrado_en_dos_asientos_suma_los_dos() -> None:
    m = _mod()
    partidas = m.conciliar_cuenta(
        [m.Apunte(1, 900, D(10), "FACTURA", 101), m.Apunte(2, 901, D(-4), "COBRO", None),
         m.Apunte(3, 902, D(-6), "COBRO", None)],
        [m.Efecto(1, D(10), "LIQUIDADA", 101, True, False, False, frozenset({901, 902}))],
        {101: (D(0), D(10))})
    assert [p.categoria for p in partidas] == ["CUADRA", "CUADRA"]


def test_f169_r17_el_cobro_de_un_efecto_no_liquidado_queda_sin_explicar() -> None:
    """El efecto es de la cuenta, asi que no es COBRO_OTRA_CUENTA; y sigue VIVA."""
    m = _mod()
    partidas = m.conciliar_cuenta(
        [m.Apunte(1, 900, D(10), "FACTURA", 101), m.Apunte(2, 901, D(-10), "COBRO", None)],
        [m.Efecto(1, D(10), "VIVA", 101, True, False, False, frozenset({901}))],
        {101: (D(0), D(10))})
    assert _por_clave(partidas) == {
        ("FACTURA", 101, None, None, "CUADRA"): (D(10), D(10), D(0)),
        ("RESIDUO", None, None, None, "SIN_EXPLICAR"): (D(-10), D(0), D(-10)),
    }


def test_f169_r17_los_apuntes_de_un_cobro_ajeno_van_en_una_partida() -> None:
    m = _mod()
    [partida] = m.conciliar_cuenta(
        [m.Apunte(9, 900, D(-4), "COBRO", None), m.Apunte(8, 900, D(-6), "COBRO", None)], [], {})
    assert (partida.tipo_partida, partida.apunte_id, partida.aporta, partida.categoria) == (
        "COBRO", 8, D(-10), "COBRO_OTRA_CUENTA")


def test_f169_r21_el_residuo_solo_sale_desde_un_centimo() -> None:
    m = _mod()

    def una(importe: str) -> list[str]:
        return [p.categoria for p in m.conciliar_cuenta(
            [], [m.Efecto(1, D(importe), "VIVA", None, False, True, False)], {})]

    assert una("0.01") == ["SIN_EXPLICAR"] and una("-0.01") == ["SIN_EXPLICAR"]
    assert una("0.009") == []


def test_f169_r23_capa_domain_sin_dependencias() -> None:
    ruta = RAIZ / "etl_sigrid" / "domain" / "ventas_conciliacion.py"
    assert ruta.exists(), "falta el oráculo"
    texto = ruta.read_text(encoding="utf-8")
    assert texto.splitlines()[0] == "# etl_sigrid/domain/ventas_conciliacion.py"
    modulos = set()
    for nodo in ast.walk(ast.parse(texto)):
        if isinstance(nodo, ast.Import):
            modulos |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom):
            modulos.add(nodo.module if nodo.module.startswith("etl_sigrid") else
                        nodo.module.split(".")[0])
    assert modulos <= {"__future__", "collections", "dataclasses", "decimal", "typing",
                       "etl_sigrid.domain.ventas"}, modulos


# ===========================================================================
# T12 · los supervivientes de la campaña de mutación (sobre `4335670`)
# ===========================================================================


def test_f169_r4_r22_el_orden_es_por_factura_y_el_centimo_va_a_la_primera() -> None:
    """Las hojas se recorren en pila: la 1002 entra antes que la 1001. El orden de salida
    es el de la factura (como `ORDER BY factura_id NULLS LAST` en `06d`), y con 100,01 a
    medias el céntimo de más es de la primera fila, la 1001 (mutante `:155`, `or` -> `and`)."""
    m = _mod()
    filas = m.reparto_agrupado(73, {73: [(70, 0), (71, 0)]},
                               {70: D(1), 71: D(1), 73: D("100.01")},
                               {70: (1001, FACTURA), 71: (1002, FACTURA)})
    assert [f.factura_id for f in filas] == [1001, 1002]
    partes = m.prorrateo(D("100.01"), [f.fraccion for f in filas])
    assert dict(zip([f.factura_id for f in filas], partes, strict=True)) == {
        1001: D("50.01"), 1002: D("50.00")}


def test_f169_r16_una_factura_0_es_una_factura() -> None:
    """El oráculo decide como `06d`, por `IS NOT NULL` y no por el valor: un `factura_id` 0
    cuenta en lo contable y en los originales (mutantes `:264` y `:267`)."""
    m = _mod()
    [factura] = m.conciliar_cuenta(
        [m.Apunte(1, 900, D(10), "FACTURA", 0)],
        [m.Efecto(1, D(10), "VIVA", 0, True, False, False)], {0: (D(0), D(10))})
    assert (factura.factura_id, factura.importe_contable, factura.importe_efectos,
            factura.categoria) == (0, D(10), D(10), "CUADRA")


def test_f169_r17_un_asiento_0_es_un_asiento() -> None:
    """Como `06d` (`asiento_id IS NOT NULL`): el cobro del asiento 0 llega a su efecto
    (mutante `:282`)."""
    m = _mod()
    partidas = m.conciliar_cuenta(
        [m.Apunte(1, 900, D(10), "FACTURA", 101), m.Apunte(2, 0, D(-10), "COBRO", None)],
        [m.Efecto(1, D(10), "LIQUIDADA", 101, True, False, False, frozenset({0}))],
        {101: (D(0), D(10))})
    assert _por_clave(partidas) == {
        ("FACTURA", 101, None, None, "CUADRA"): (D(10), D(10), D(0)),
        ("EFECTO", 101, 1, None, "CUADRA"): (D(-10), D(-10), D(0)),
    }
