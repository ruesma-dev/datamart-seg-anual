# tests/test_f160_diccionario.py
"""F-160 · Diccionario y documentación del contraste (R25-R27), sin red ni BBDD.

Las fichas de las cinco (una por objeto del SQL, con las columnas EXACTAS que
publica, el criterio de Control de Costes y sus trampas), las cuatro funciones
nuevas como auxiliares del build, el aviso de `v_contraste_certificado_obra`
(F-175), las dos reglas que cambian (`R-VENTA-COEFICIENTES`,
`R-VENTAS-TRES-CIFRAS`), la versión y la documentación del repositorio y del
ecosistema.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from etl_sigrid.domain import ventas_contraste as vc
from tests.test_f040_diccionario import _fichas, _global, _regla, _texto
from tests.test_f160_sql import COLUMNAS, VISTAS

RAIZ = Path(__file__).resolve().parents[1]
DIR_DICC = RAIZ / "config" / "diccionario"
AZURE_APPS = Path("C:/Users/pgris/PycharmProjects/azure-apps/datamart_seg_anual.md")

VERSION_ANTERIOR = 86
OBJETOS = {**COLUMNAS, **VISTAS}
FUNCIONES = ("fn_coeficiente_certificacion", "fn_cuadre_documentos", "fn_clase_coeficiente",
             "fn_pista_contrato")


# ===========================================================================
# R25 · las fichas
# ===========================================================================


@pytest.mark.parametrize("objeto", sorted(OBJETOS))
def test_f160_r25_ficha_con_las_columnas_del_sql(objeto: str) -> None:
    ficha = _fichas("ventas")[objeto.split(".")[1]]
    assert tuple(ficha["columnas"]) == OBJETOS[objeto]
    for columna, datos in ficha["columnas"].items():
        assert len(datos["significado"].strip()) >= 15, columna
    assert ficha["paso_etl"] == "build_ventas" and ficha["refresco"] == "nocturno"
    assert ficha["tipo"] == ("vista" if objeto in VISTAS else "tabla")


@pytest.mark.parametrize("objeto", sorted(OBJETOS))
def test_f160_r25_ficha_cita_el_criterio_de_control_de_costes(objeto: str) -> None:
    texto = _texto(_fichas("ventas")[objeto.split(".")[1]])
    assert "F-160" in texto
    assert "Importe Origen" in texto or "ImpOri + coe" in texto, objeto


def test_f160_r25_las_trampas_estan_en_las_fichas() -> None:
    f = _fichas("ventas")
    partida = _texto(f["contraste_partida"])
    for cosa in ("Juan Romero", "06_correos_coeficientes_iva_caja", "ImpOri + coe",
                 "Importe Origen", "ctride", "coestr", "R-VENTA-COEFICIENTES"):
        assert cosa in partida, cosa
    contrato = _texto(f["contraste_contrato"])
    for cosa in ("mayoritario", "cuadre_documentos", "RETESP", "pista_nombre", "D2"):
        assert cosa in contrato, cosa
    obra = _texto(f["contraste_obra"])
    for cosa in ("R-VENTAS-TRES-CIFRAS", "cobertura", "fuera de coeficiente", "v_contraste_certificado_obra"):
        assert cosa in obra, cosa


def test_f160_r25_valores_contra_el_dominio() -> None:
    f = _fichas("ventas")
    partida = f["contraste_partida"]["columnas"]
    assert partida["estado_coeficiente"]["valores"] == list(vc.ESTADOS_COEFICIENTE)
    contrato = f["contraste_contrato"]["columnas"]
    assert contrato["clase_coeficiente"]["valores"] == list(vc.CLASES_COEFICIENTE)
    assert contrato["modalidad"]["valores"] == list(vc.MODALIDADES_CONTRATO)
    assert contrato["cuadre_documentos"]["valores"] == list(vc.CUADRES)
    assert contrato["pista_nombre"]["valores"] == [p for p, _ in vc.PISTAS_CONTRATO]
    obra = f["contraste_obra"]["columnas"]
    assert obra["modalidad"]["valores"] == list(vc.MODALIDADES_OBRA)
    assert obra["cobertura"]["valores"] == list(vc.COBERTURAS)
    assert obra["cuadre_documentos"]["valores"] == list(vc.CUADRES)
    assert f["v_cobertura_contraste"]["columnas"]["cobertura"]["valores"] == list(vc.COBERTURAS)
    cob = f["v_cobertura_coeficientes"]["columnas"]
    assert cob["estado_coeficiente"]["valores"] == list(vc.ESTADOS_COEFICIENTE)
    assert cob["clase_coeficiente"]["valores"] == list(vc.CLASES_COEFICIENTE)


def test_f160_r25_las_cuatro_funciones_de_operacion() -> None:
    f = _fichas("ventas")
    for nombre in FUNCIONES:
        ficha = f[nombre]
        assert ficha["tipo"] == "funcion" and ficha["capa"] == "operacion", nombre
        assert ficha["consumo_recomendado"] is False and ficha["columnas"] == {}, nombre
        assert "F-160" in _texto(ficha), nombre
    assert "D14" in _texto(f["fn_coeficiente_certificacion"])
    assert "D4" in _texto(f["fn_clase_coeficiente"])


def test_f160_r25_v_contraste_certificado_obra_retirada_por_f175() -> None:
    """El aviso que pedía R25 ya no hace falta: F-175 (D6, R16) retira la vista y
    su ficha; `contraste_obra` dice que la sustituye."""
    fichas = _fichas("ventas")
    assert "v_contraste_certificado_obra" not in fichas
    assert "F-175" in _texto(fichas["contraste_obra"])


def test_f160_r25_ejemplos_preguntas_que_enrutan() -> None:
    f = _fichas("ventas")
    assert any("certificar" in p for p in f["contraste_obra"]["ejemplos_preguntas"][:2])
    assert any("coeficiente" in p for p in f["contraste_contrato"]["ejemplos_preguntas"][:2])
    assert any("partida" in p for p in f["contraste_partida"]["ejemplos_preguntas"][:2])


# ===========================================================================
# R26 · las reglas y la versión
# ===========================================================================


def test_f160_r26_venta_coeficientes_dice_lo_comparable() -> None:
    regla = _regla("R-VENTA-COEFICIENTES")
    texto = " ".join(str(regla[k]) for k in ("regla", "resumen"))
    for cosa in ("Importe Origen", "PEC", "certificado_origen", "ImpOri + coe", "ambito 5"):
        assert cosa in texto, cosa
    assert "PEM" in regla["regla"]
    assert {"ventas.contraste_partida", "ventas.contraste_contrato",
            "ventas.contraste_obra"} <= set(regla["ambito"])
    assert 40 <= len(regla["resumen"].strip()) <= 250
    assert "F-160" in regla["motivo"]


def test_f160_r26_tres_cifras_base_neta_de_retesp() -> None:
    regla = _regla("R-VENTAS-TRES-CIFRAS")
    assert "RETESP" in regla["regla"] and "neta" in regla["regla"]
    assert "F-160" in regla["motivo"]
    assert 40 <= len(regla["resumen"].strip()) <= 250


def test_f160_r26_la_version_sube() -> None:
    assert _global()["version"] >= VERSION_ANTERIOR + 1
    texto = (DIR_DICC / "00_global.yaml").read_text(encoding="utf-8")
    assert re.search(r"# version 87 \(F-160, 2026-12-1\d\)", texto.split("\nversion:", 1)[0])


# ===========================================================================
# R27 · la documentación
# ===========================================================================


@pytest.mark.parametrize("ruta", ["docs/ARCHITECTURE.md", "CLAUDE.md"])
def test_f160_r27_el_repositorio_nombra_las_cinco(ruta: str) -> None:
    texto = (RAIZ / ruta).read_text(encoding="utf-8")
    assert "F-160" in texto
    for objeto in ("contraste_partida", "contraste_contrato", "contraste_obra",
                   "v_cobertura_contraste", "v_cobertura_coeficientes"):
        assert objeto in texto, f"{ruta}: {objeto}"


def test_f160_r27_azure_apps_nombra_las_cinco() -> None:
    if not AZURE_APPS.exists():
        pytest.skip("R27: el repositorio azure-apps no está en este puesto")
    texto = AZURE_APPS.read_text(encoding="utf-8")
    assert "F-160" in texto
    for objeto in ("contraste_partida", "contraste_contrato", "contraste_obra",
                   "v_cobertura_contraste", "v_cobertura_coeficientes"):
        assert objeto in texto, objeto
