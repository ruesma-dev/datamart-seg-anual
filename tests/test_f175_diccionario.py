# tests/test_f175_diccionario.py
"""F-175 · La receta, las hipótesis, las fichas, las reglas y los documentos.

R13: la receta de `tesoreria.hipotesis_caja` cobra la venta tal cual (ya en
PEC) y la retención por mecanismo. R14: H10, H11 y H26 en
`config/hipotesis_caja.yaml`. R15: fichas de `tesoreria.yaml` con las columnas
nuevas y sin las retiradas, `R-VENTA-COEFICIENTES` sin `tesoreria`,
`R-CAJA-HIPOTESIS.regla` con la frase nueva y la versión + 1. R17:
`docs/ARCHITECTURE.md`, el mapa de `CLAUDE.md` y, si está a mano,
`azure-apps/datamart_seg_anual.md`.

Sin red ni BBDD: se leen los YAML y los Markdown del repositorio.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain import proyeccion_caja as dom

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"
RUTA_HIPOTESIS = RAIZ / "config" / "hipotesis_caja.yaml"
RUTA_ARCHITECTURE = RAIZ / "docs" / "ARCHITECTURE.md"
RUTA_CLAUDE = RAIZ / "CLAUDE.md"

#: Las columnas que F-175 retira (R1, R2, R5, R7) y la fuente MEDIA_OBRA (R4).
RETIRADAS = (
    "coeficiente_contrato", "coeficiente_venta", "fuente_coeficiente", "coeficiente_master",
    "pendiente_con_coeficientes", "importe_pendiente_con_coeficientes",
    "venta_real_origen_con_coeficientes", "venta_real_media_obra", "MEDIA_OBRA",
)

#: Las columnas nuevas, por ficha (R7, R8, R10, R11).
NUEVAS = {
    "condiciones_contrato_cliente": ("retencion_mecanismo",),
    "devengo_pendiente_partida": ("retencion_mecanismo",),
    "devengo_pendiente_obra_mes": ("importe_retencion_descuento",),
    "devengo_corte_obra": ("retencion_descuento_facturada",
                           "retencion_pendiente_facturar_descuento"),
}

DEVENGO = ("devengo_corte_obra", "devengo_pendiente_obra_mes", "devengo_pendiente_partida")

#: El resumen de `R-CAJA-HIPOTESIS` antes de F-175: no crece (presupuesto de F-147).
RESUMEN_CAJA = (
    "No hay caja proyectada: sigue la receta de la ficha de `tesoreria.hipotesis_caja`, "
    "sin repetir la cartera, y declara TODAS las hipótesis de "
    "`tesoreria.hipotesis_caja_obra` con valor y nivel: DEFECTO, OBRA o USUARIO (manda)."
)


def _plano(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "")


@cache
def _yaml(nombre: str) -> dict:
    return yaml.safe_load((DICC / nombre).read_text(encoding="utf-8"))


def _fichas() -> dict:
    return _yaml("tesoreria.yaml")["objetos"]


def _reglas() -> dict:
    return {r["codigo"]: r for r in _yaml("00_global.yaml")["reglas"]}


def _receta() -> str:
    descripcion = _plano(_fichas()["hipotesis_caja"]["descripcion"])
    marca = "LA RECETA: DE DEVENGO A CAJA, EN ESTE ORDEN"
    assert marca in descripcion
    return descripcion[descripcion.index(marca):]


def _tramos() -> dict[str, str]:
    receta = _receta()
    posiciones = [receta.index(f" {n}. {paso}") for n, paso in enumerate(dom.PASOS_RECETA)]
    fines = [*posiciones[1:], len(receta)]
    return {p: receta[i:f] for p, i, f in zip(dom.PASOS_RECETA, posiciones, fines, strict=True)}


def _sin_retiradas(texto: str, donde: str) -> None:
    for nombre in RETIRADAS:
        assert nombre not in texto, f"{donde}: nombra {nombre}"


# ===========================================================================
# R13 · la receta
# ===========================================================================


def test_f175_r13_paso_3_la_venta_ya_va_en_pec() -> None:
    tramo = _tramos()["COEFICIENTES"]
    for cosa in ("PEC", "Importe Origen", "no se aplica ningun coeficiente", "F-160"):
        assert cosa in tramo, cosa


def test_f175_r13_paso_1_h26_con_lo_facturado_comparable() -> None:
    tramo = _tramos()["DEVENGO"]
    for cosa in ("venta_pendiente_facturar", "H26", "facturado_origen",
                 "retencion_descuento_facturada", "ya en PEC"):
        assert cosa in tramo, cosa
    assert "ya con coeficientes" not in tramo


def test_f175_r13_paso_5_los_dos_mecanismos_y_su_calendario() -> None:
    tramo = _tramos()["RETENCION"]
    for cosa in ("`EFECTO`", "`DESCUENTO`", "retencion_mecanismo", "dias_retencion",
                 "importe_retencion_descuento", "retencion_pendiente_facturar_descuento",
                 "factura final", "H11", "H10"):
        assert cosa in tramo, cosa


def test_f175_r13_paso_6_el_iva_del_descuento_va_con_la_factura_final() -> None:
    tramo = _tramos()["IVA"]
    assert "`DESCUENTO`" in tramo and "factura final" in tramo


def test_f175_r13_paso_7_el_efecto_facturado_ya_esta_en_la_cartera() -> None:
    tramo = _tramos()["CARTERA"]
    assert "`EFECTO`" in tramo and "retencion_descuento_facturada" in tramo


def test_f175_r13_la_receta_no_nombra_columnas_retiradas() -> None:
    _sin_retiradas(_receta(), "receta")
    assert "nunca un coeficiente medio de obra" not in _receta()


# ===========================================================================
# R14 · H10, H11 y H26
# ===========================================================================


def _catalogo() -> dict:
    from etl_sigrid.infrastructure.config.hipotesis_caja_yaml import cargar_hipotesis_caja

    return {h.codigo: h for h in cargar_hipotesis_caja(RUTA_HIPOTESIS).catalogo}


def _texto(h) -> str:
    return _plano(f"{h.descripcion} {h.fuente_defecto}")


def test_f175_r14_siguen_30_y_ningun_paso_cambia() -> None:
    catalogo = _catalogo()
    assert len(catalogo) == 31  # F-177 (R21): H31
    assert {c: catalogo[c].paso_receta for c in ("H10", "H11", "H26")} == {
        "H10": "RETENCION", "H11": "RETENCION", "H26": "DEVENGO",
    }


def test_f175_r14_h26_sin_coeficientes_y_con_lo_facturado_comparable() -> None:
    h = _catalogo()["H26"]
    texto = _texto(h)
    assert "coeficiente" not in texto
    for cosa in ("venta_pendiente_facturar", "facturado comparable",
                 "retencion_descuento_facturada", "facturado_por_delante"):
        assert cosa in texto, cosa
    fuente = _plano(h.fuente_defecto)
    for cosa in ("2,61 M EUR", "21 obras", "2026-12-10"):
        assert cosa in fuente, cosa
    assert "15,3" not in fuente


def test_f175_r14_h10_sobre_la_venta_tal_cual_y_por_mecanismo() -> None:
    texto = _texto(_catalogo()["H10"])
    for cosa in ("tal cual", "mecanismo", "sin_retencion_contrato", "va en el devengo"):
        assert cosa in texto, cosa


def test_f175_r14_h11_cubre_descuento_mecanismo_nulo_y_efecto_sin_dias() -> None:
    texto = _texto(_catalogo()["H11"])
    for cosa in ("`DESCUENTO`", "factura final", "sin mecanismo", "`EFECTO`", "dias_retencion"):
        assert cosa in texto, cosa


# ===========================================================================
# R15 · fichas, reglas y versión
# ===========================================================================


@pytest.mark.parametrize(("ficha", "columna"),
                         [(f, c) for f, cs in NUEVAS.items() for c in cs])
def test_f175_r15_ficha_de_cada_columna_nueva(ficha: str, columna: str) -> None:
    columnas = _fichas()[ficha]["columnas"]
    assert columna in columnas, f"{ficha}.{columna}"
    assert len(_plano(columnas[columna]["significado"])) >= 30
    if columna == "retencion_mecanismo":
        assert columnas[columna]["valores"] == list(dom.MECANISMOS_RETENCION)


def test_f175_r15_las_nuevas_van_al_final_de_cada_ficha() -> None:
    # F-099 (R3) añade dos columnas detrás en la del cliente
    posteriores = {"condiciones_contrato_cliente": ("coeficiente_costes_indirectos", "retencion_codigo")}
    for ficha, nuevas in NUEVAS.items():
        columnas = list(_fichas()[ficha]["columnas"])
        detras = posteriores.get(ficha, ())
        if detras:
            assert tuple(columnas[-len(detras):]) == detras, ficha
            columnas = columnas[:-len(detras)]
        assert tuple(columnas[-len(nuevas):]) == nuevas, ficha


def test_f175_r15_tesoreria_yaml_no_nombra_las_retiradas() -> None:
    _sin_retiradas((DICC / "tesoreria.yaml").read_text(encoding="utf-8"), "tesoreria.yaml")


def test_f175_r15_el_devengo_no_habla_de_venta_con_coeficientes() -> None:
    for nombre in DEVENGO:
        texto = _plano(yaml.safe_dump(_fichas()[nombre], allow_unicode=True)).lower()
        assert "con coeficientes" not in texto, nombre
        assert "f-175" in texto, nombre


def test_f175_r15_ficha_de_fn_mecanismo_retencion() -> None:
    ficha = _fichas()["fn_mecanismo_retencion"]
    assert (ficha["tipo"], ficha["capa"], ficha["consumo_recomendado"]) == (
        "funcion", "operacion", False)
    assert ficha["columnas"] == {} and ficha["paso_etl"] == "build_tesoreria"
    texto = _plano(ficha["descripcion"])
    for cosa in ("EFECTO", "DESCUENTO", "RET5", "RETESP", "F-175"):
        assert cosa in texto, cosa


def test_f175_r15_r_venta_coeficientes_sin_tesoreria() -> None:
    regla = _reglas()["R-VENTA-COEFICIENTES"]
    assert not [o for o in regla["ambito"] if o.startswith("tesoreria.")]
    motivo = _plano(regla["motivo"])
    assert "F-175" in motivo
    # Las cifras de design.md §1: el coeficiente subia el hueco de 7,40 a 20,76;
    # el paso a 2,61 es del RETESP facturado (D2). Nunca «~15» (review de F-175).
    assert "7,40" in motivo and "20,76" in motivo and "D2" in motivo
    assert "~15" not in motivo


def test_f175_r15_r_caja_hipotesis_venta_sin_coeficiente_y_retencion_por_mecanismo() -> None:
    regla = _reglas()["R-CAJA-HIPOTESIS"]
    texto = _plano(regla["regla"])
    assert "La venta se cobra tal cual, ya en PEC, sin coeficiente" in texto
    assert "la retencion, segun su mecanismo" in texto
    assert _plano(regla["resumen"]).strip() == RESUMEN_CAJA
    assert "la venta se cobra con el coeficiente" not in _plano(regla["motivo"])


def test_f175_r15_version_88_con_su_nota() -> None:
    assert int(_yaml("00_global.yaml")["version"]) >= 88
    texto = (DICC / "00_global.yaml").read_text(encoding="utf-8")
    assert "# version 88 (F-175, 2026-12-11)" in texto


# ===========================================================================
# R17 · los documentos
# ===========================================================================


def test_f175_r17_architecture() -> None:
    texto = RUTA_ARCHITECTURE.read_text(encoding="utf-8")
    tramo = texto[texto.index("**La receta de la caja (F-150"):]
    tramo = tramo[: tramo.index("**`descompuestos` (F-097")]
    _sin_retiradas(tramo, "ARCHITECTURE (receta)")
    for cosa in ("F-175", "EFECTO", "DESCUENTO", "fn_mecanismo_retencion",
                 "retencion_descuento_facturada"):
        assert cosa in tramo, cosa
    assert "v_contraste_certificado_obra` no se toca" not in texto


def test_f175_r17_mapa_de_claude_md() -> None:
    texto = RUTA_CLAUDE.read_text(encoding="utf-8")
    _sin_retiradas(texto, "CLAUDE.md")
    assert "la venta con el coeficiente, el IVA y la retención del" not in texto
    # «tal cual» no: `test_f028` toma el primer parrafo con esas palabras.
    assert "la venta sin coeficiente" in texto and "por mecanismo" in texto


def _azure_apps() -> Path | None:
    for padre in RAIZ.parents:
        ruta = padre / "azure-apps" / "datamart_seg_anual.md"
        if ruta.exists():
            return ruta
    return None


def test_f175_r17_azure_apps() -> None:
    ruta = _azure_apps()
    if ruta is None:
        pytest.skip("azure-apps no está a mano")
    texto = ruta.read_text(encoding="utf-8")
    _sin_retiradas(texto, "azure-apps")
    assert "v_contraste_certificado_obra` |" not in texto
    for cosa in ("F-175", "EFECTO", "DESCUENTO", "retencion_descuento_facturada"):
        assert cosa in texto, cosa
