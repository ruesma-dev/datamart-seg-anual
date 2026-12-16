# tests/test_f160_dominio.py
"""
F-160 · El oráculo del contraste producido / certificado / facturado
(`etl_sigrid/domain/ventas_contraste.py`), sin red ni BBDD.

El criterio es el de Control de Costes (`docs/referencia/06_*` §3): la venta
(ámbito 7) va por «Importe Origen», ya en PEC, y lo comparable con ella es el
ámbito 5 por el coeficiente del CONTRATO de cada partida («ImpOri + coe»). Aquí
se fijan, sin SQL, el coeficiente de certificación (R5: GG + BI sumados, otros
y baja en cascada, `RET*` fuera, falla cerrado), el estado de la partida (R4),
el certificado y su pendiente (R6, R7), la fase de corte (R3), el cuadre con
los documentos (R11), la modalidad y la cobertura (R13, R17), el coeficiente
mayoritario y la clase de cada contrato (R14) y la pista del nombre (R15).
Que el SQL lleve los mismos literales lo vigila `tests/test_f160_sql.py`; que
dé los mismos resultados, `tests/test_f160_sandbox.py`.
"""

from __future__ import annotations

import ast
from decimal import Decimal
from pathlib import Path

import pytest

from etl_sigrid.domain import ventas_contraste as vc

RAIZ = Path(__file__).resolve().parents[1]
D = Decimal

#: Los `coestr` de los siete contratos de la 0676-B (obra 2442725), con la forma
#: real de Sigrid (`CODIGO|etiqueta|valor||base`, líneas `\r\n`).
COESTR_0676B = {
    "CONT MADERA": "COEF_RECGG|Gastos Generales|3.5||Total Ejecución Material\r\n"
                   "COEF_RECBI|Beneficio Industrial|3.5||Total Ejecución Material",
    "F.2 S MADERA": "COEF_RECGG|Gastos Generales+Beneficio Industrial|23.79||Total Ejecución Material",
    "MORTERO": "COEF_RECBI|Beneficio Industrial|7||Total Ejecución Material",
    "PCP_MOBI": "COEF_RECGG|Gastos Generales+Beneficio Industrial|23.79||Total Ejecución Material",
    "UD PTES EJEC": None,
    "MAD MED AUX": "",
    "PCP_PARADA": None,
}
ESPERADO_0676B = {
    "CONT MADERA": D("1.07"), "F.2 S MADERA": D("1.2379"), "MORTERO": D("1.07"),
    "PCP_MOBI": D("1.2379"), "UD PTES EJEC": D(1), "MAD MED AUX": D(1), "PCP_PARADA": D(1),
}

#: La 0316 (contrato 95): BI 23 sobre el PEM y CC 1,5 + SyS 3,5 sobre PEM x 1,23.
COESTR_0316 = ("COEF_RECBI|Beneficio Industrial|23||Total Ejecución Contrata\r\n"
               "COEF_RECCC|Control de calidad|1.5||Total Presupuesto\r\n"
               "COEF_RECSYS|Seguridad y salud|3.5||Total Presupuesto")


# ===========================================================================
# Constantes
# ===========================================================================


def test_f160_r24_constantes() -> None:
    assert vc.PREFIJO_RETENCION == "RET"
    assert vc.TOLERANCIA_COEFICIENTE == D("0.0005")
    assert vc.TOLERANCIA_CUADRE_PCT == D("0.02")
    assert vc.TOLERANCIA_CUADRE_EUR == D("1000")
    assert vc.ESTADOS_COEFICIENTE == ("CON_COEFICIENTES", "SIN_COEFICIENTES", "SIN_CONTRATO",
                                      "NO_RECONOCIDO")
    assert vc.CUADRES == ("CUADRA", "AMBITO_POR_ENCIMA", "AMBITO_POR_DEBAJO", "SOLO_AMBITO",
                          "SOLO_DOCUMENTOS")
    assert vc.CLASES_COEFICIENTE == ("SIN_CONTRATO", "NO_RECONOCIDO", "DENTRO", "FUERA_SIN_COEF",
                                     "FUERA_CON_COEF", "FUERA_COEF_DISTINTO")
    assert vc.CLASES_FUERA == ("FUERA_SIN_COEF", "FUERA_CON_COEF", "FUERA_COEF_DISTINTO")
    assert vc.MODALIDADES_CONTRATO == ("PEM", "PEC", "NO_RECONOCIDO", "SIN_CONTRATO")
    assert vc.MODALIDADES_OBRA == ("PEM", "PEC", "MIXTA", "SIN_CONTRATO")
    assert vc.COBERTURAS == ("AMBOS", "SOLO_PRODUCCION", "SOLO_CERTIFICADO")
    assert [p for p, _ in vc.PISTAS_CONTRATO] == ["REVISION_PRECIOS", "CONTRADICTORIOS",
                                                  "ORDEN_CAMBIO", "SIN_COEFICIENTES"]


def test_f160_r24_dominio_sin_infraestructura() -> None:
    """Capa `domain`: ni psycopg, ni settings, ni nada de `infrastructure`."""
    arbol = ast.parse((RAIZ / "etl_sigrid" / "domain" / "ventas_contraste.py").read_text(
        encoding="utf-8"))
    modulos = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos |= {a.name for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom):
            modulos.add(nodo.module or "")
    for modulo in modulos:
        assert "infrastructure" not in modulo and "config" not in modulo, modulo
        assert not modulo.startswith(("psycopg", "sqlalchemy", "click")), modulo


# ===========================================================================
# R5 · el coeficiente de certificación
# ===========================================================================


@pytest.mark.parametrize("contrato", list(COESTR_0676B))
def test_f160_r5_los_siete_contratos_de_la_0676b(contrato: str) -> None:
    assert vc.coeficiente_certificacion(COESTR_0676B[contrato]) == ESPERADO_0676B[contrato]


def test_f160_r5_gg_y_bi_se_suman_no_se_multiplican() -> None:
    """La captura de la 0676-B: con 1,035 x 1,035 saldrían ~2.850 EUR de más."""
    assert vc.coeficiente_certificacion(COESTR_0676B["CONT MADERA"]) == D("1.070000")
    assert vc.coeficiente_certificacion(COESTR_0676B["CONT MADERA"]) != D("1.071225")


def test_f160_r5_d14_otros_en_cascada_la_0316() -> None:
    """D14: 1,23 x 1,05 = 1,2915 (los documentos); F-150 los sumaba y daba 1,28.

    F-175 (D5) retira `factor_coeficientes` de F-150: esta es ya la única
    composición del coeficiente del contrato, y la aserción que fijaba la
    discrepancia con F-150 se va con él.
    """
    assert vc.coeficiente_certificacion(COESTR_0316) == D("1.291500")


@pytest.mark.parametrize(("coestr", "esperado"), [
    # Baja en cascada sobre GG + BI (13 + 6): 1,19 x 0,8723
    ("COEF_RECGG|GG|13||\r\nCOEF_RECBI|BI|6||\r\nCOEF_DESADJ|Baja|-12.77||", D("1.038037")),
    # GG + BI, otros y baja: (1,19) x (1,05) x (0,9)
    ("COEF_RECGG|GG|13||\nCOEF_RECBI|BI|6||\nCOEF_RECCC|CC|1.5||\nCOEF_RECSYS|SyS|3.5||\n"
     "COEF_DESADJ|Baja|-10||", D("1.124550")),
    # Solo la baja
    ("COEF_DESADJ|Baja|-5||", D("0.950000")),
    # La 0700: 13 + 6
    ("COEF_RECGG|GG|13||TOTAL EJECUCION MATERIAL\r\nCOEF_RECBI|BI|6||TOTAL EJECUCION CONTRATA",
     D("1.190000")),
    # Espacios alrededor de las líneas y del valor; líneas vacías
    ("  COEF_RECGG|GG| 13 ||  \r\n\r\n  ", D("1.130000")),
])
def test_f160_r5_composicion(coestr: str, esperado: Decimal) -> None:
    assert vc.coeficiente_certificacion(coestr) == esperado


@pytest.mark.parametrize("coestr", [
    None, "", "   ", "\r\n\r\n",
    # D12: solo retenciones (también las que F-150 no reconoce) = coeficiente 1
    "RET5|Retención 5%|5||", "RET10|Retención 10%|10||", "RET5T|Retención|5||",
    "RETESP|Retención especial|5||", "RETN|x|5||\r\nRETNT|y|5||",
])
def test_f160_r5_sin_coeficientes_es_uno(coestr: str | None) -> None:
    assert vc.coeficiente_certificacion(coestr) == D(1)


def test_f160_r5_las_retenciones_se_descartan_y_el_resto_cuenta() -> None:
    coestr = "RET5|Retención 5%|5||\r\nCOEF_RECGG|GG|13||\r\nRETESP|x|abc||"
    assert vc.coeficiente_certificacion(coestr) == D("1.130000")


@pytest.mark.parametrize("coestr", [
    "COEF_NUEVO|Algo|3||",                              # código desconocido
    "COEF_RECGG|GG|13||\r\nCOEF_RAROS|x|1||",           # uno desconocido tumba todo
    "COEF_RECGG|GG|abc||",                              # valor no numérico
    "COEF_RECGG|GG|13,5||",                             # coma decimal: no se entiende
    "COEF_RECGG",                                       # sin valor
])
def test_f160_r5_falla_cerrado(coestr: str) -> None:
    assert vc.coeficiente_certificacion(coestr) is None


def test_f160_r5_lineas_de_coeficiente() -> None:
    assert vc.lineas_coeficiente(None) == []
    assert vc.lineas_coeficiente(" RET5|x|5|| \r\n COEF_RECGG|GG|13|| \r\n\r\n") == [
        "COEF_RECGG|GG|13||"]


# ===========================================================================
# R4, R6, R7 · el estado, el certificado y su pendiente
# ===========================================================================


@pytest.mark.parametrize(("tiene_contrato", "coef", "esperado"), [
    (False, D(1), "SIN_CONTRATO"),
    (False, None, "SIN_CONTRATO"),
    (True, None, "NO_RECONOCIDO"),
    (True, D("1.07"), "CON_COEFICIENTES"),
    (True, D("0.95"), "CON_COEFICIENTES"),
    (True, D(1), "SIN_COEFICIENTES"),
])
def test_f160_r4_estado_coeficiente(tiene_contrato: bool, coef: Decimal | None,
                                    esperado: str) -> None:
    assert vc.estado_coeficiente(tiene_contrato, coef) == esperado
    assert esperado in vc.ESTADOS_COEFICIENTE


@pytest.mark.parametrize(("ambito", "coef", "esperado"), [
    (D("1000.00"), D("1.2379"), D("1237.90")),
    (D("10.05"), D("1.1"), D("11.06")),        # 11,055: medio hacia arriba
    (D("-10.05"), D("1.1"), D("-11.06")),      # y hacia fuera con signo
    (D("0.05"), D("1.07"), D("0.05")),         # 0,0535
    (D("16511290.04"), D(1), D("16511290.04")),
    (D("0"), D("1.19"), D("0.00")),
    (D("100"), None, None),                    # NO_RECONOCIDO: nunca se adivina
])
def test_f160_r6_certificado_origen(ambito: Decimal, coef: Decimal | None,
                                    esperado: Decimal | None) -> None:
    assert vc.certificado_origen(ambito, coef) == esperado


def test_f160_r6_redondeo_por_partida_reproduce_la_captura() -> None:
    """La suma de ROUND por partida no es el ROUND de la suma (,80 frente a ,60)."""
    partidas = [(D("0.05"), D("1.07"))] * 10
    por_partida = sum(vc.certificado_origen(a, c) for a, c in partidas)
    assert por_partida == D("0.50")
    assert (sum(a for a, _ in partidas) * D("1.07")).quantize(D("0.01")) == D("0.54")


@pytest.mark.parametrize(("producido", "certificado", "esperado"), [
    (D("100"), D("80"), D("20")),
    (D("80"), D("100"), D("-20")),             # certificado por delante: con signo
    (D("100"), None, None),
    (D("0"), D("0"), D("0")),
])
def test_f160_r7_pendiente_certificar(producido: Decimal, certificado: Decimal | None,
                                      esperado: Decimal | None) -> None:
    assert vc.pendiente_certificar(producido, certificado) == esperado


# ===========================================================================
# R3 · la fase de corte
# ===========================================================================


@pytest.mark.parametrize(("totales", "esperado"), [
    ({1: D(10), 2: D(0), 3: D(5), 4: D(0)}, 3),    # la mayor con total distinto de 0
    ({1: D(10), 2: D(-3)}, 2),                      # un negativo también es importe
    ({0: D(50)}, None),                             # la fase 0 no es un cierre
    ({0: D(50), 1: D(0)}, None),
    ({}, None),
    ({23: D("15737925.51"), 24: D(0)}, 23),         # obra cerrada con la última a 0
])
def test_f160_r3_fase_corte(totales: dict[int, Decimal], esperado: int | None) -> None:
    assert vc.fase_corte(totales) == esperado


# ===========================================================================
# R11 · el cuadre con los documentos
# ===========================================================================


@pytest.mark.parametrize(("ambito", "documentos", "esperado"), [
    (D("5735687.76"), D("5735688.05"), "CUADRA"),          # la 0700
    (D("18927746.68"), D("18920230.75"), "CUADRA"),        # la 0676-B al corte (-0,04 %)
    (D("100"), D("1099"), "CUADRA"),                       # a menos de 1.000 EUR
    (D("100000"), D("101000"), "CUADRA"),                  # a menos del 2 %
    (D("100000"), D("102100"), "AMBITO_POR_DEBAJO"),       # 2.100 > 2 % de 102.100
    (D("34522044.12"), D("31241085.17"), "AMBITO_POR_ENCIMA"),  # la 0696
    (D("884843.27"), D("677947.26"), "AMBITO_POR_ENCIMA"),      # la 0721
    (D("5"), D("0"), "SOLO_AMBITO"),
    (D("5000"), None, "SOLO_AMBITO"),
    (None, D("5000"), "SOLO_DOCUMENTOS"),
    (D("0"), D("5000"), "SOLO_DOCUMENTOS"),
    (D("0"), D("0"), None),                                # nada que cuadrar
    (None, None, None),
])
def test_f160_r11_cuadre_documentos(ambito: Decimal | None, documentos: Decimal | None,
                                    esperado: str | None) -> None:
    assert vc.cuadre_documentos(ambito, documentos) == esperado


def test_f160_r11_el_borde_de_mil_euros_es_estricto() -> None:
    assert vc.cuadre_documentos(D("1000"), D("2000")) == "AMBITO_POR_DEBAJO"
    assert vc.cuadre_documentos(D("1000.01"), D("2000")) == "CUADRA"


# ===========================================================================
# R13, R17 · modalidad y cobertura
# ===========================================================================


@pytest.mark.parametrize(("tiene_contrato", "coef", "esperado"), [
    (True, D("1.19"), "PEM"),
    (True, D("0.95"), "PEM"),
    (True, D(1), "PEC"),
    (True, None, "NO_RECONOCIDO"),
    (False, D(1), "SIN_CONTRATO"),
])
def test_f160_r13_modalidad_contrato(tiene_contrato: bool, coef: Decimal | None,
                                     esperado: str) -> None:
    assert vc.modalidad_contrato(tiene_contrato, coef) == esperado


@pytest.mark.parametrize(("modalidades", "esperado"), [
    (["PEM", "PEM", "SIN_CONTRATO"], "PEM"),
    (["PEC"], "PEC"),
    (["PEM", "PEC"], "MIXTA"),
    (["SIN_CONTRATO"], "SIN_CONTRATO"),
    ([], "SIN_CONTRATO"),
    (["NO_RECONOCIDO", "PEC"], "PEC"),
])
def test_f160_r17_modalidad_obra(modalidades: list[str], esperado: str) -> None:
    assert vc.modalidad_obra(modalidades) == esperado


@pytest.mark.parametrize(("produccion", "certificado", "esperado"), [
    (True, True, "AMBOS"), (True, False, "SOLO_PRODUCCION"),
    (False, True, "SOLO_CERTIFICADO"), (False, False, None),
])
def test_f160_r17_cobertura(produccion: bool, certificado: bool, esperado: str | None) -> None:
    assert vc.cobertura(produccion, certificado) == esperado


# ===========================================================================
# R14 · el coeficiente mayoritario y la clase
# ===========================================================================


def test_f160_r14_mayoritario_por_certificado_de_ambito() -> None:
    pares = [(D("1.07"), D("2330000")), (D("1.2379"), D("13430000")), (D("1.07"), D("1000")),
             (D(1), D("500000")), (None, D("99999999"))]
    assert vc.coeficiente_mayoritario(pares) == D("1.2379")


def test_f160_r14_mayoritario_empate_el_menor_y_vacio() -> None:
    assert vc.coeficiente_mayoritario([(D("1.19"), D(100)), (D(1), D(100))]) == D(1)
    assert vc.coeficiente_mayoritario([(D("1.19"), D(0)), (D("1.07"), D(0))]) == D("1.07")
    assert vc.coeficiente_mayoritario([]) is None
    assert vc.coeficiente_mayoritario([(None, D(5))]) is None


@pytest.mark.parametrize(("tiene_contrato", "coef", "mayoritario", "esperado"), [
    (False, D(1), D("1.19"), "SIN_CONTRATO"),
    (True, None, D("1.19"), "NO_RECONOCIDO"),
    (True, D("1.19"), D("1.19"), "DENTRO"),
    (True, D("1.0703"), D("1.07"), "DENTRO"),            # a menos de 0,0005
    (True, D("1.0705"), D("1.07"), "FUERA_COEF_DISTINTO"),  # el borde es estricto
    (True, D(1), D("1.19"), "FUERA_SIN_COEF"),
    (True, D("1.19"), D(1), "FUERA_CON_COEF"),
    (True, D(1), D(1), "DENTRO"),
    (True, D("1.07"), D("1.2379"), "FUERA_COEF_DISTINTO"),
    (True, D("1.07"), None, "DENTRO"),                    # sin referencia, no hay «fuera»
])
def test_f160_r14_clase_coeficiente(tiene_contrato: bool, coef: Decimal | None,
                                    mayoritario: Decimal | None, esperado: str) -> None:
    assert vc.clase_coeficiente(tiene_contrato, coef, mayoritario) == esperado
    assert esperado in vc.CLASES_COEFICIENTE


# ===========================================================================
# R15 · la pista del nombre del contrato
# ===========================================================================


@pytest.mark.parametrize(("nombre", "esperado"), [
    ("REVISION DE PRECIOS 2024", "REVISION_PRECIOS"),
    ("Revisión precios", "REVISION_PRECIOS"),
    ("REV. PRECIOS", "REVISION_PRECIOS"),
    ("PRECIOS CONTRADICTORIOS", "CONTRADICTORIOS"),
    ("contradictorio nº 3", "CONTRADICTORIOS"),
    ("ORDEN DE CAMBIO 3", "ORDEN_CAMBIO"),
    ("ORDENES CAMBIO", "ORDEN_CAMBIO"),
    ("MODIFICADO Nº1", "ORDEN_CAMBIO"),
    ("AMPLIACION GARAJE", "ORDEN_CAMBIO"),
    ("MEJORAS FACHADA", "ORDEN_CAMBIO"),
    ("UD SIN COEFICIENTES", "SIN_COEFICIENTES"),
    ("CONTRADICTORIOS ORDEN DE CAMBIO", "CONTRADICTORIOS"),   # gana el orden
    ("CONT_PPAL", None),
    ("", None),
    (None, None),
])
def test_f160_r15_pista_contrato(nombre: str | None, esperado: str | None) -> None:
    assert vc.pista_contrato(nombre) == esperado
