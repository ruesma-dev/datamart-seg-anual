# tests/test_f099_diccionario.py
"""
F-099 · Las fichas, la versión y los documentos (R21, R22), sin red ni base (R23).

Las columnas de cada ficha nueva se comparan con las que publica su SQL (las
lee del texto de `06e`-`06g`, como `tests/test_f099_sql.py`): una ficha que
describe una columna que no existe, o que se deja una, miente.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from tests.test_f099_sql import (
    COLUMNAS_COMPRAS,
    COLUMNAS_CONTRATOS,
    COLUMNAS_PARTIDA_CONTRATO,
    COLUMNAS_VENTA_ADJ,
    COLUMNAS_VENTA_CONTRATO,
    RUTA_06E,
    _create_as,
)

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"

#: Los nueve objetos nuevos de `ventas` (R21).
OBJETOS_NUEVOS = ("contratos", "contrato_situaciones", "contrato_expedientes",
                  "expediente_situaciones", "contrato_anualidades", "contrato_prorrogas",
                  "partida_contrato", "v_venta_contrato", "documento_adjuntos")

#: Las tablas nuevas de `raw` (R16, T3).
RAW_NUEVAS = ("obrctrsit", "obrctrexp", "obrctrexpsit", "obrctranu", "obrctrpro",
              "auxobrcon", "auxobrcts", "auxobrexp", "auxobrctp")


@cache
def _yaml(nombre: str) -> dict:
    return yaml.safe_load((DICC / nombre).read_text(encoding="utf-8"))


def _ficha(esquema: str, objeto: str) -> dict:
    fichas = _yaml(f"{esquema}.yaml")["objetos"]
    assert objeto in fichas, f"falta la ficha de {esquema}.{objeto}"
    return fichas[objeto]


def _plano(valor: object) -> str:
    return re.sub(r"\s+", " ", str(valor))


def _columnas_hija(tabla: str) -> tuple[str, ...]:
    cuerpo = _create_as(RUTA_06E, f"ventas.{tabla}")
    return tuple(re.findall(r"\bAS (\w+)(?=,| FROM )", cuerpo))


# ===========================================================================
# R21 · las fichas nuevas, columna a columna contra su SQL
# ===========================================================================

@pytest.mark.parametrize(("objeto", "tipo", "columnas"), [
    ("contratos", "tabla", COLUMNAS_CONTRATOS),
    ("partida_contrato", "tabla", COLUMNAS_PARTIDA_CONTRATO),
    ("v_venta_contrato", "vista", COLUMNAS_VENTA_CONTRATO),
    ("documento_adjuntos", "tabla", COLUMNAS_COMPRAS + COLUMNAS_VENTA_ADJ),
])
def test_f099_r21_fichas_con_las_columnas_de_su_sql(objeto, tipo, columnas) -> None:
    ficha = _ficha("ventas", objeto)
    assert (ficha["tipo"], ficha["paso_etl"], ficha["refresco"]) == (tipo, "build_ventas", "nocturno")
    assert tuple(ficha["columnas"]) == tuple(columnas)
    assert "F-099" in _plano(ficha["descripcion"])


@pytest.mark.parametrize("tabla", ["contrato_situaciones", "contrato_expedientes",
                                   "expediente_situaciones", "contrato_anualidades",
                                   "contrato_prorrogas"])
def test_f099_r21_las_cinco_pestanas_con_las_columnas_de_su_sql(tabla) -> None:
    ficha = _ficha("ventas", tabla)
    columnas = _columnas_hija(tabla)
    assert len(columnas) > 5
    assert tuple(ficha["columnas"]) == columnas
    assert "F-099" in _plano(ficha["descripcion"])


def test_f099_r2_r6_r9_la_ficha_del_contrato_dice_lo_que_no_tiene() -> None:
    texto = _plano(_ficha("ventas", "contratos")["descripcion"])
    for cosa in ("no tiene estado de documento, procesos ni memo", "SITUACION",
                 "tesoreria.condiciones_contrato_cliente", "`contrato_cliente_id` = `contrato_id`",
                 "pedido de venta", "obrctrges", "R-VENTAS-TRES-CIFRAS"):
        assert cosa in texto, cosa


def test_f099_r7_r8_sin_coeficientes_de_cada_momento() -> None:
    assert "NO guarda los coeficientes" in _plano(_ficha("ventas", "contrato_situaciones")["descripcion"])
    assert "no lleva coeficientes" in _plano(_ficha("ventas", "contrato_expedientes")["descripcion"])


def test_f099_r13_r14_propio_frente_a_capitulo_y_las_tres_ventas() -> None:
    partida = _plano(_ficha("ventas", "partida_contrato")["descripcion"])
    assert "PROPIO, sin herencia del capitulo" in partida and "INFORMATIVO" in partida
    venta = _plano(_ficha("ventas", "v_venta_contrato")["descripcion"])
    for cosa in ("R-VENTA-COEFICIENTES", "SIN coeficientes", "CON los coeficientes",
                 "POR PARTIDA", "R-VENTAS-TRES-CIFRAS"):
        assert cosa in venta, cosa


def test_f099_r17_r19_la_ficha_del_adjunto() -> None:
    ficha = _ficha("ventas", "documento_adjuntos")
    texto = _plano(ficha["descripcion"])
    for cosa in ("compras.documento_adjuntos", "abrir_adjunto", "F-040", "unico contrato"):
        assert cosa in texto, cosa
    from etl_sigrid.domain.contratos_venta import (
        CLASE_GRAFICO_CONTRATO,
        FAMILIA_OBRA,
        TIPOS_DOCUMENTO_VENTA,
    )

    columnas = ficha["columnas"]
    assert set(columnas["tipo_documento_venta"]["valores"]) == set(TIPOS_DOCUMENTO_VENTA)
    assert columnas["familia"]["valores"] == [FAMILIA_OBRA]
    assert columnas["clase_grafico"]["valores"] == [CLASE_GRAFICO_CONTRATO]


def test_f099_r21_las_fichas_nuevas_caben_en_el_presupuesto() -> None:
    """`PRESUPUESTO_MAX` de `contexto_bbdd`: dos ejemplos como mucho por ficha (F-168)."""
    for objeto in OBJETOS_NUEVOS:
        assert len(_ficha("ventas", objeto).get("ejemplos_preguntas") or []) <= 2, objeto


def test_f099_r21_raw_tiene_las_nueve_fichas() -> None:
    for tabla in RAW_NUEVAS:
        ficha = _ficha("raw", tabla)
        assert ficha["capa"] == "origen" and "F-099" in _plano(ficha), tabla


def test_f099_r3_tesoreria_sus_dos_columnas_al_final() -> None:
    ficha = _ficha("tesoreria", "condiciones_contrato_cliente")
    assert tuple(ficha["columnas"])[-2:] == ("coeficiente_costes_indirectos", "retencion_codigo")
    destinos = {r["a"] for r in ficha["relaciones"]}
    assert "ventas.contratos.contrato_id" in destinos


def test_f099_r21_los_punteros_a_los_objetos_nuevos() -> None:
    assert "ventas.partida_contrato" in _plano(_ficha("stg", "partidas")["descripcion"])
    assert "ventas.documento_adjuntos" in _plano(_ficha("compras", "documento_adjuntos")["descripcion"])
    for objeto in ("facturas", "certificaciones"):
        ficha = _ficha("ventas", objeto)
        assert "raw.obrctr.res" in _plano(ficha["columnas"]["contrato_nombre"]), objeto
        assert "ventas.contratos.contrato_id" in {r["a"] for r in ficha["relaciones"]}, objeto


def test_f099_r21_version_93_con_su_nota() -> None:
    assert int(_yaml("00_global.yaml")["version"]) >= 93
    cabecera = (DICC / "00_global.yaml").read_text(encoding="utf-8").split("\nversion:", 1)[0]
    nota = _plano(cabecera[cabecera.index("# version 93 (F-099, 2026-12-17)"):].replace("#", " "))
    for cosa in ("ventas.contratos", "ventas.partida_contrato", "ventas.v_venta_contrato",
                 "ventas.documento_adjuntos", "retencion_codigo", "pedido de venta"):
        assert cosa in nota, cosa


# ===========================================================================
# R22 · ARCHITECTURE, el mapa de CLAUDE.md y azure-apps
# ===========================================================================

OBJETOS_R22 = ("ventas.contratos", "ventas.partida_contrato", "ventas.v_venta_contrato",
               "ventas.documento_adjuntos")


def test_f099_r22_architecture() -> None:
    texto = (RAIZ / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    seccion = _plano(texto[texto.index("**Los contratos de obra con el cliente (F-099"):][:3500])
    for cosa in (*OBJETOS_R22, "no es un `con`", "No hay pedido de venta", "abrir_adjunto",
                 "F-040", "raw.obrctr.res"):
        assert cosa in seccion, cosa
    assert "### Qué se copia de Sigrid: 111 tablas" in texto


def test_f099_r22_mapa_de_claude_md() -> None:
    texto = _plano((RAIZ / "CLAUDE.md").read_text(encoding="utf-8"))
    for cosa in ("F-099", "`contratos`", "partida_contrato", "v_venta_contrato",
                 "documento_adjuntos", "no hay pedido de venta"):
        assert cosa in texto, cosa


def test_f099_r22_azure_apps() -> None:
    rutas = [p / "azure-apps" / "datamart_seg_anual.md" for p in RAIZ.parents]
    ruta = next((r for r in rutas if r.exists()), None)
    if ruta is None:
        pytest.skip("azure-apps no está a mano")
    texto = _plano(ruta.read_text(encoding="utf-8"))
    for cosa in ("F-099", *OBJETOS_R22, "111 tablas", "No hay pedido de venta", "abrir_adjunto",
                 "retencion_codigo"):
        assert cosa in texto, cosa
