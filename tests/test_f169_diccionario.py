# tests/test_f169_diccionario.py
"""
F-169 · Las fichas, la versión y los documentos (R29, R30, R32), sin red ni base.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from tests.test_f169_sql import (
    COLUMNAS_AGRUPADO,
    COLUMNAS_APUNTES,
    COLUMNAS_CATEGORIA,
    COLUMNAS_COBRO,
    COLUMNAS_CONCILIACION,
)

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"


def _dominio():
    from etl_sigrid.domain import ventas_conciliacion

    return ventas_conciliacion


@cache
def _yaml(nombre: str) -> dict:
    return yaml.safe_load((DICC / nombre).read_text(encoding="utf-8"))


def _ficha(esquema: str, objeto: str) -> dict:
    fichas = _yaml(f"{esquema}.yaml")["objetos"]
    assert objeto in fichas, f"falta la ficha de {esquema}.{objeto}"
    return fichas[objeto]


def _plano(valor: object) -> str:
    return re.sub(r"\s+", " ", str(valor))


@pytest.mark.parametrize(("esquema", "objeto", "tipo", "paso", "columnas"), [
    ("retenciones", "apuntes_contables_cliente", "tabla", "build_retenciones", COLUMNAS_APUNTES),
    ("ventas", "cobro_agrupado_factura", "tabla", "build_ventas", COLUMNAS_AGRUPADO),
    ("ventas", "retencion_conciliacion", "tabla", "build_ventas", COLUMNAS_CONCILIACION),
    ("ventas", "v_retencion_obra", "vista", "build_ventas",
     ("obra_id", "importe_contable", "importe_efectos", *COLUMNAS_CATEGORIA,
      "diferencia_sin_explicar")),
])
def test_f169_r29_fichas_de_los_objetos_nuevos(esquema, objeto, tipo, paso, columnas) -> None:
    ficha = _ficha(esquema, objeto)
    assert (ficha["tipo"], ficha["paso_etl"]) == (tipo, paso)
    assert tuple(ficha["columnas"]) == tuple(columnas)
    assert "F-169" in _plano(ficha["descripcion"])


def test_f169_r29_valores_contra_el_dominio() -> None:
    mod = _dominio()
    conciliacion = _ficha("ventas", "retencion_conciliacion")["columnas"]
    assert conciliacion["categoria"]["valores"] == list(mod.CATEGORIAS)
    assert conciliacion["tipo_partida"]["valores"] == list(mod.TIPOS_PARTIDA)
    agrupado = _ficha("ventas", "cobro_agrupado_factura")["columnas"]
    assert agrupado["motivo_sin_factura"]["valores"] == list(mod.MOTIVOS_SIN_FACTURA)
    assert agrupado["serie_efecto"]["valores"] == ["AGR", "DIV"]
    apuntes = _ficha("retenciones", "apuntes_contables_cliente")["columnas"]
    assert apuntes["origen_apunte"]["valores"] == ["FACTURA", "COBRO", "OTRO_DOCUMENTO",
                                                   "SIN_DOCUMENTO"]
    assert apuntes["clase"]["valores"] == ["CIERRE", "APERTURA", "SALDO_INICIAL", "ALTA", "BAJA"]


def test_f169_r5_la_fraccion_suma_uno_siempre() -> None:
    """Review 1, cambio 1: «suman 1 salvo en las divisiones parciales» era falso
    (lo asevera la sandbox, `r5`): suman 1 siempre, y lo que una division parcial
    no paso a ningun DIV no esta en la tabla."""
    texto = _plano(_ficha("ventas", "cobro_agrupado_factura")["columnas"]["fraccion"])
    assert "suman 1 siempre" in texto
    assert "salvo en las divisiones parciales" not in texto
    assert "division parcial" in texto and "no esta aqui" in texto and "RESIDUO" in texto


def test_f169_r29_ficha_de_raw_cypcyp() -> None:
    texto = _plano(_ficha("raw", "cypcyp"))
    for cosa in ("F-169", "oriide", "deside", "AGR", "DIV", "cobros y pagos", "`usu`", "personal"):
        assert cosa in texto, cosa


def test_f169_r29_columnas_nuevas_de_los_objetos_que_ya_existian() -> None:
    assert tuple(_ficha("ventas", "v_factura_cobro")["columnas"])[-5:] == COLUMNAS_COBRO
    assert tuple(_ficha("ventas", "retencion_factura")["columnas"])[-2:] == (
        "agrupado_viva", "agrupado_liquidada")
    for objeto in ("retencion_cuenta", "v_retencion_cliente"):
        assert tuple(_ficha("ventas", objeto)["columnas"])[-10:] == COLUMNAS_CATEGORIA, objeto


def test_f169_r29_ninguna_ficha_dice_ya_que_el_agr_no_se_atribuye() -> None:
    crudo = _plano((DICC / "ventas.yaml").read_text(encoding="utf-8").replace("#", " "))
    for frase in ("NO se atribuye", "no se atribuye a ninguna", "No se atribuyen a ninguna",
                  "no atribuido"):
        assert frase not in crudo, frase
    for objeto in ("v_factura_cobro", "retencion_factura", "retencion_cuenta",
                   "v_seguimiento_certificacion"):
        assert "F-169" in _plano(_ficha("ventas", objeto)), objeto
    sin_explicar = _plano(_ficha("ventas", "retencion_cuenta")["columnas"]["diferencia_sin_explicar"])
    assert "SIN_EXPLICAR" in sin_explicar


def test_f169_r29_las_categorias_son_una_lectura_y_lo_dicen() -> None:
    """Riesgo 3 del diseño: no son la verdad contable."""
    assert "Administracion" in _plano(_ficha("ventas", "retencion_conciliacion")["descripcion"])


def test_f169_r29_version_89_con_su_nota() -> None:
    assert int(_yaml("00_global.yaml")["version"]) >= 89
    cabecera = (DICC / "00_global.yaml").read_text(encoding="utf-8").split("\nversion:", 1)[0]
    nota = _plano(cabecera[cabecera.index("# version 89 (F-169, 2026-12-11)"):].replace("#", " "))
    for cosa in ("D3", "D6", "v_seguimiento_certificacion", "diferencia_sin_explicar"):
        assert cosa in nota, cosa


def test_f169_r32_ninguna_ficha_nueva_publica_texto_ni_usuario() -> None:
    for esquema, objeto in (("retenciones", "apuntes_contables_cliente"),
                            ("ventas", "cobro_agrupado_factura"),
                            ("ventas", "retencion_conciliacion")):
        columnas = set(_ficha(esquema, objeto)["columnas"])
        assert not {"concepto", "texto", "usuario", "cif", "nombre_cliente"} & columnas, objeto


# ===========================================================================
# R30 · ARCHITECTURE, el mapa y azure-apps
# ===========================================================================


def test_f169_r30_architecture() -> None:
    texto = (RAIZ / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    # +1 de F-166 (`auxdel`) y +9 de F-099 (las pestañas del contrato de obra)
    assert "### Qué se copia de Sigrid: 111 tablas" in texto
    assert "declara **111 tablas**" in texto
    frontera = _plano(texto[texto.index("**Frontera con F-104**"):][:2500])
    for cosa in ("F-169", "cobro_agrupado_factura", "retencion_conciliacion", "v_retencion_obra"):
        assert cosa in frontera, cosa
    plano = _plano(texto)
    assert "`cypcyp`" in plano and "tesoreria/01_efectos_completo.sql" in plano
    assert "no se atribuye a ninguna factura" not in plano


def test_f169_r30_mapa_de_claude_md() -> None:
    texto = _plano((RAIZ / "CLAUDE.md").read_text(encoding="utf-8"))
    for cosa in ("F-169", "cobro_agrupado_factura", "retencion_conciliacion"):
        assert cosa in texto, cosa


def test_f169_r30_azure_apps() -> None:
    rutas = [p / "azure-apps" / "datamart_seg_anual.md" for p in RAIZ.parents]
    ruta = next((r for r in rutas if r.exists()), None)
    if ruta is None:
        pytest.skip("azure-apps no está a mano")
    texto = ruta.read_text(encoding="utf-8")
    for cosa in ("F-169", "cypcyp", "cobro_agrupado_factura", "retencion_conciliacion",
                 "v_retencion_obra", "apuntes_contables_cliente"):
        assert cosa in texto, cosa
