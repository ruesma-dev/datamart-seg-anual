# tests/test_f099_dominio.py
"""
F-099 · El oráculo de los contratos de obra con el cliente
(`etl_sigrid/domain/contratos_venta.py`), sin red ni BBDD.

Fija, caso a caso y sin SQL, las cuatro reglas que ejecuta `sql/ventas/06f` y
`06g`: el expediente publicado y su centinela (R12), el contrato del capítulo
antecesor más cercano con su corta-ciclos y su tope (R13), el tipo de documento
de un adjunto de la obra y si es el contrato firmado (R18), y la clase del
contrato, que se publica en código mientras el humano no confirme sus literales
(R5). Que el SQL lleve los mismos literales lo vigila `tests/test_f099_sql.py`;
que dé los mismos resultados, `tests/test_f099_sandbox.py`.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from etl_sigrid.domain import contratos_venta as cv

RAIZ = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# Constantes (design §4)
# ---------------------------------------------------------------------------

def test_f099_constantes_del_diseno() -> None:
    assert cv.CENTINELAS_EXPEDIENTE == (-3, -4)
    assert cv.PROFUNDIDAD_MAXIMA == 50
    assert cv.TIPO_OBRA == 42
    assert cv.CLASE_GRAFICO_CONTRATO == "DG"
    assert cv.MARCA_ADENDA == "ADENDA"
    assert cv.PREFIJO_CONTRATO == "CONTRATO"
    assert cv.PREFIJO_FIRMADO == "CONTRATO FIRMADO"
    assert cv.FAMILIA_OBRA == "OBRA"
    assert cv.TIPOS_DOCUMENTO_VENTA == ("ADENDA", "CONTRATO")


def test_f099_r5_clases_contrato_vacias_hasta_que_el_humano_las_confirme() -> None:
    """R5: la clase (0, 1 o 2) se publica en código; su literal, solo si el humano
    confirma `CLASES_CONTRATO`. Vacío hoy: el literal es NULL en todos."""
    assert cv.CLASES_CONTRATO == {}
    for cla in (0, 1, 2, None):
        assert cv.clase_contrato_literal(cla) is None


def test_f099_el_dominio_es_puro() -> None:
    arbol = ast.parse((RAIZ / "etl_sigrid" / "domain" / "contratos_venta.py").read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom):
            assert nodo.module is not None and not nodo.module.startswith(
                ("etl_sigrid.infrastructure", "etl_sigrid.application", "config")), nodo.module
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith(("psycopg", "sqlalchemy", "config")), alias.name


# ---------------------------------------------------------------------------
# R12 · el expediente y su centinela
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("expide", "esperado"), [
    (None, (None, None)),
    (0, (None, None)),
    (17, (17, None)),
    (1, (1, None)),
    (-3, (None, -3)),
    (-4, (None, -4)),
    (-7, (None, -7)),   # cualquier negativo es centinela: nunca un expediente
])
def test_f099_r12_expediente_publicado(expide, esperado) -> None:
    assert cv.expediente_publicado(expide) == esperado


def test_f099_r12_los_centinelas_medidos_son_negativos() -> None:
    for c in cv.CENTINELAS_EXPEDIENTE:
        assert c < 0
        assert cv.expediente_publicado(c) == (None, c)


# ---------------------------------------------------------------------------
# R13 · el contrato del capítulo antecesor más cercano
# ---------------------------------------------------------------------------

#: Un árbol pequeño: 1 (raíz, contrato 900) > 2 (sin contrato) > 3 (contrato
#: 901) > 4 (partida, contrato propio 902) y 5 (partida sin contrato propio).
PADRES = {1: None, 2: 1, 3: 2, 4: 3, 5: 3, 6: 2}
PROPIOS = {1: 900, 2: None, 3: 901, 4: 902, 5: None, 6: None}


@pytest.mark.parametrize(("partida", "esperado"), [
    (1, None),    # la raíz no tiene antecesor
    (2, 900),     # su padre es la raíz
    (3, 900),     # el padre (2) no tiene: sube a la raíz
    (4, 901),     # el contrato PROPIO no cuenta: es el del antecesor
    (5, 901),
    (6, 900),     # atraviesa el capítulo sin contrato
])
def test_f099_r13_el_antecesor_mas_cercano(partida, esperado) -> None:
    assert cv.contrato_capitulo(partida, PADRES, PROPIOS) == esperado


def test_f099_r13_un_ciclo_da_none() -> None:
    padres = {10: 11, 11: 12, 12: 10}
    propios = {10: None, 11: None, 12: None}
    assert cv.contrato_capitulo(10, padres, propios) is None


def test_f099_r13_un_ciclo_por_encima_del_contrato_no_lo_tapa() -> None:
    """Gana el antecesor más cercano con contrato: el recorrido para al encontrarlo."""
    padres = {20: 21, 21: 22, 22: 23, 23: 22}
    propios = {20: None, 21: 777, 22: None, 23: None}
    assert cv.contrato_capitulo(20, padres, propios) == 777


def test_f099_r13_padre_inexistente_o_ausente_da_none() -> None:
    assert cv.contrato_capitulo(30, {30: 31}, {30: None}) is None
    assert cv.contrato_capitulo(99, {}, {}) is None


def _cadena(n: int, contrato_arriba: int | None) -> tuple[dict, dict]:
    """Partida 0 con n antecesores 1..n; el último (nivel n) lleva el contrato."""
    padres = {i: i + 1 for i in range(n)}
    padres[n] = None
    propios = {i: None for i in range(n + 1)}
    propios[n] = contrato_arriba
    return padres, propios


def test_f099_r13_a_50_niveles_aun_lo_encuentra() -> None:
    padres, propios = _cadena(50, 555)
    assert cv.contrato_capitulo(0, padres, propios) == 555


def test_f099_r13_pasado_el_tope_da_none() -> None:
    padres, propios = _cadena(51, 555)
    assert cv.contrato_capitulo(0, padres, propios) is None


# ---------------------------------------------------------------------------
# R18 · el tipo de documento de un adjunto de la obra
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("res", "tipo", "firmado"), [
    ("CONTRATO FIRMADO", "CONTRATO", True),
    ("  contrato firmado obra 0713 ", "CONTRATO", True),
    ("CONTRATO DE OBRA", "CONTRATO", False),
    ("Contrato", "CONTRATO", False),
    ("CONTRATOS VARIOS", "CONTRATO", False),          # empieza por CONTRATO
    ("ADENDA 1 AL CONTRATO", "ADENDA", False),
    ("CONTRATO FIRMADO ADENDA 2", "ADENDA", True),    # ADENDA manda en el tipo
    ("2ª adenda", "ADENDA", False),
    ("PRESUPUESTO DE CONTRATO", None, False),         # menciona CONTRATO sin empezar por él
    ("COPIA CONTRATO FIRMADO", None, False),
    ("PLANOS", None, False),
    ("", None, False),
    ("   ", None, False),
    (None, None, False),
])
def test_f099_r18_tipo_y_firmado(res, tipo, firmado) -> None:
    assert cv.tipo_documento_venta(res) == tipo
    assert cv.contrato_firmado(res) is firmado


def test_f099_r18_solo_espacios_a_los_lados_como_btrim() -> None:
    """`btrim` del SQL quita espacios, no tabuladores: igual aquí."""
    assert cv.tipo_documento_venta("\tCONTRATO") is None
    assert cv.tipo_documento_venta(" CONTRATO") == "CONTRATO"
