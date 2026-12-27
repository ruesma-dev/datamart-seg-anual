# tests/test_f054_contenido.py
"""
F-054 · El contenido del glosario (R20-R24, R26).

* R20: los 41 conceptos de Control de Costes, uno por `numero`, más
  `analitica_contabilidad` (D8), pendiente de que Negocio la valide.
* R21: los textos de Negocio son LITERALES de `docs/referencia/09`: un `09`
  nuevo que cambie un texto rompe aquí el término que cambió (D7).
* R22: el contraste y los `resuelve` de cada término, fijados por id (la tabla
  de design §7, con las desviaciones del informe del implementer).
* R23: los textos del diccionario que contradecían el glosario (D4) ya no lo hacen.
* R24: el dueño y el procedimiento de mantenimiento, en el propio YAML.
* R26: la arquitectura y el mapa de `CLAUDE.md` nombran el glosario.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain.glosario import normalizar_nombre
from tests.glosario_fuente import normalizar, secciones

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "config" / "diccionario"
GLOSARIO = DIR / "glosario.yaml"


@cache
def _dicc():
    from tests.test_f006_publicacion import _diccionario_real

    return _diccionario_real()[0]


def _por_id() -> dict:
    return {t.id: t for t in _dicc().glosario}


def _por_numero() -> dict:
    return {t.numero: t for t in _dicc().glosario if t.numero is not None}


# ---------------------------------------------------------------------------
# El parser de la fuente
# ---------------------------------------------------------------------------


def test_f054_la_fuente_da_41_secciones_con_sus_rotulos() -> None:
    fuente = secciones()

    assert sorted(fuente) == list(range(1, 42))
    for numero, seccion in fuente.items():
        assert seccion.que_es and seccion.sinonimos and seccion.trampas, numero
        assert seccion.cuando or numero == 37, numero


# ---------------------------------------------------------------------------
# R20 · Los 41 y el del humano
# ---------------------------------------------------------------------------


def test_f054_r20_un_termino_por_cada_numero_del_1_al_41() -> None:
    numeros = [t.numero for t in _dicc().glosario if t.numero is not None]

    assert sorted(numeros) == list(range(1, 42))


def test_f054_r20_analitica_contabilidad_va_sin_numero_y_pendiente_de_negocio() -> None:
    sin_numero = [t for t in _dicc().glosario if t.numero is None]

    assert [t.id for t in sin_numero] == ["analitica_contabilidad"]
    assert sin_numero[0].definicion == "pendiente_negocio"
    assert all(t.definicion == "negocio" for t in _dicc().glosario if t.numero is not None)


# ---------------------------------------------------------------------------
# R21 · Literales de `09`
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("numero", range(1, 42))
def test_f054_r21_los_textos_son_literales_de_09(numero: int) -> None:
    fuente = secciones()[numero]
    termino = _por_numero()[numero]

    assert termino.termino == fuente.titulo
    assert normalizar(termino.significado) == normalizar(fuente.que_es)
    assert normalizar(termino.sinonimos_texto) == normalizar(fuente.sinonimos)
    assert normalizar(termino.cuando) == normalizar(fuente.cuando)
    assert tuple(normalizar(t) for t in termino.trampas) == fuente.trampas


@pytest.mark.parametrize("numero", range(1, 42))
def test_f054_r21_el_titulo_empieza_por_uno_de_sus_nombres(numero: int) -> None:
    """Los `nombres` son curados, pero el término se encuentra por su nombre."""
    termino = _por_numero()[numero]
    nombres = {normalizar_nombre(n) for n in termino.nombres}

    titulo = normalizar_nombre(termino.termino)
    assert any(titulo.startswith(n) for n in nombres), (termino.id, titulo, nombres)


# ---------------------------------------------------------------------------
# R22 · El contraste de cada término (design §7)
# ---------------------------------------------------------------------------

#: id -> (numero, contraste, conjunto de `resuelve`). Desviación registrada en
#: `progress/impl_F-054.md`: «esta feature (D4)» no es un `resuelve` posible
#: (R5 pondría la puerta en rojo al cerrar F-054); tras D4, 8 y 13 quedan con la
#: pregunta a Control de Costes (§8) y 17 ya no difiere (`con_nota`). D5 es F-177.
CONTRASTE = {
    "abc": (1, "difiere", {"F-165"}),
    "planificacion_inicial": (2, "difiere", {"F-165"}),
    "master_version_vigente": (3, "difiere", {"NEGOCIO", "F-165"}),
    "cierre_mensual": (4, "con_nota", set()),  # F-177 (R25) lo resuelve
    "fase_0": (5, "coincide", set()),
    "objetivo": (6, "con_nota", set()),
    "oficina_tecnica": (7, "difiere", {"F-165"}),
    "comparativo": (8, "difiere", {"NEGOCIO"}),
    "liquidatoria": (9, "coincide", set()),
    "costes_proporcionales": (10, "difiere", {"F-165"}),
    "costes_indirectos": (11, "difiere", {"F-165"}),
    "retencion_garantia": (12, "difiere", {"NEGOCIO"}),
    "incurrido": (13, "difiere", {"NEGOCIO"}),
    "almacen": (14, "sin_dato", set()),
    "postventa": (15, "con_nota", set()),
    "certificacion": (16, "con_nota", set()),
    "pem_pec": (17, "con_nota", set()),
    "amortizables_periodificables": (18, "sin_dato", set()),
    "dpc": (19, "con_nota", set()),
    "produccion": (20, "coincide", set()),
    "coste_pendiente": (21, "con_nota", set()),
    "coste_previsto": (22, "difiere", {"F-165"}),
    "recurso": (23, "coincide", set()),
    "parte": (24, "coincide", set()),
    "contradictorios": (25, "con_nota", set()),
    "prevision": (26, "con_nota", set()),  # F-177 (R25)
    "descompuesto_planificado": (27, "coincide", set()),
    "centro_coste": (28, "coincide", set()),
    "unidad_compra": (29, "sin_dato", set()),
    "partida_capitulo": (30, "coincide", set()),
    "colchon": (31, "sin_dato", set()),
    "texto_largo_partida": (32, "coincide", set()),
    "descripcion_larga_producto": (33, "coincide", set()),
    "reimputacion": (34, "con_nota", set()),  # F-177 (R25)
    "cuatrimestral_valorada": (35, "difiere", {"F-165"}),
    "alarma_ventana_texto": (36, "coincide", set()),
    "estados_documento": (37, "coincide", set()),
    "naturaleza": (38, "con_nota", set()),
    "hoja_cierre": (39, "con_nota", set()),
    "contrato_interno": (40, "con_nota", set()),
    "forma_pago_vencimiento": (41, "con_nota", set()),
    "analitica_contabilidad": (None, "coincide", set()),
}

#: Los que difieren y vuelven a Control de Costes: los dos que contradicen una
#: decisión ya tomada (3 y 12) y los dos cuya diferencia es una pregunta de §8
#: (8 y 13).
VUELVEN_A_NEGOCIO = {"master_version_vigente", "comparativo", "retencion_garantia", "incurrido"}


def test_f054_r22_estan_exactamente_los_terminos_de_la_tabla() -> None:
    assert set(_por_id()) == set(CONTRASTE)


@pytest.mark.parametrize("id_termino", sorted(CONTRASTE))
def test_f054_r22_contraste_y_resuelve_fijados_por_id(id_termino: str) -> None:
    numero, contraste, resuelve = CONTRASTE[id_termino]
    termino = _por_id()[id_termino]

    assert termino.numero == numero
    assert termino.contraste == contraste
    assert {d.resuelve for d in termino.discrepancias} == resuelve


def test_f054_r22_los_que_vuelven_a_negocio_son_exactamente_estos() -> None:
    vuelven = {
        t.id
        for t in _dicc().glosario
        if t.contraste == "difiere" and any(d.resuelve == "NEGOCIO" for d in t.discrepancias)
    }

    assert vuelven == VUELVEN_A_NEGOCIO


def test_f054_r22_los_nombres_compartidos_del_pdf_se_citan() -> None:
    """design §3.1: cuatro parejas comparten nombre en el PDF."""
    parejas = [
        ("cierre_mensual", "hoja_cierre"),
        ("fase_0", "coste_previsto"),
        ("dpc", "descompuesto_planificado"),
        ("costes_proporcionales", "amortizables_periodificables"),
    ]
    por_id = _por_id()
    for uno, otro in parejas:
        assert otro in por_id[uno].relacionados and uno in por_id[otro].relacionados, (uno, otro)


def test_f054_r22_el_glosario_real_valida() -> None:
    from etl_sigrid.domain.diccionario import validar
    from tests.test_f006_frescura import pasos_del_pipeline_nocturno

    errores = [e for e in validar(_dicc(), pasos_del_pipeline_nocturno()) if e.fichero == "glosario.yaml"]

    assert errores == [], "\n".join(f"{e.objeto}: {e.detalle}" for e in errores)


def test_f054_r22_hay_consultas_de_ejemplo() -> None:
    assert sum(1 for t in _dicc().glosario if t.consulta_ejemplo) >= 10


# ---------------------------------------------------------------------------
# R23 · Los textos de D4
# ---------------------------------------------------------------------------


def _textos_de_ficha(fila: tuple) -> str:
    from tests.test_f149_mcp_sin_reglas_no_publicadas import _texto

    return normalizar_nombre(_texto(fila))


def _filas(esquema: str) -> list[tuple]:
    from etl_sigrid.infrastructure.postgres.diccionario_sql import filas_diccionario

    return [f for f in filas_diccionario(_dicc()) if f[0] == esquema]


def test_f054_r23_ninguna_ficha_de_compras_llama_incurrido_al_coste_documental() -> None:
    llaman = [f"compras.{f[1]}" for f in _filas("compras") if "incurrid" in _textos_de_ficha(f)]

    assert llaman == []


def test_f054_r23_la_p14_no_llama_incurrido_al_coste_documental() -> None:
    p14 = next(p for p in _dicc().global_raw["preguntas_aceptacion"] if p["id"] == "P14")

    assert "incurrid" not in normalizar_nombre(f"{p14['pregunta']} {p14['respuesta_correcta']}")


def _columnas(nombre: str) -> list[tuple[str, str]]:
    return [
        (f.nombre, c.significado)
        for f in _dicc().fichas
        if f.esquema in ("mart", "stg")
        for c in f.columnas
        if c.nombre == nombre
    ]


@pytest.mark.parametrize("columna", ["total_incurrido", "total_incurrido_mes"])
def test_f054_r23_total_incurrido_no_lleva_los_proporcionales_calculados(columna: str) -> None:
    columnas = _columnas(columna)

    assert columnas
    faltan = [f for f, s in columnas if "proporcionales calculados" not in normalizar_nombre(s)]
    assert faltan == []


def test_f054_r23_el_incurrido_del_mes_abierto_no_es_cifra() -> None:
    faltan = [f for f, s in _columnas("total_incurrido_mes") if "no es cifra" not in normalizar_nombre(s)]

    assert faltan == []


def test_f054_r23_n_ofertas_reales_cuenta_ofertas_no_ofertantes() -> None:
    ficha = _dicc().por_nombre["compras.comparativos"]
    columnas = {c.nombre: c.significado for c in ficha.columnas}

    assert "ofertas, no ofertantes" in normalizar_nombre(columnas["n_ofertas_reales"])
    # `n_ofertas` mandaba a `n_ofertas_reales` para «cuantos proveedores ofertaron».
    assert "proveedores ofertaron" not in normalizar_nombre(columnas["n_ofertas"])


_LLAMA_FACTURADO = re.compile(r"(?<!no )(lo que se factura|es lo facturado)")


def _frases_que_llaman_facturado_a_los_coeficientes(texto: str) -> list[str]:
    """Frases que hablan de la venta con coeficientes y la llaman «lo facturado».

    Por frase y no por texto: `facturado_origen` de tesorería SÍ es lo facturado
    y comparte párrafo con un coeficiente; lo que R23 prohíbe es decírselo a
    `importe_oficial` / `*_con_coeficientes`.
    """
    frases = re.split(r"(?<=\.)\s+", normalizar_nombre(texto))
    return [f for f in frases if "coeficientes" in f and _LLAMA_FACTURADO.search(f)]


def test_f054_r23_nada_publicado_llama_a_la_venta_con_coeficientes_lo_que_se_factura() -> None:
    from tests.test_f149_mcp_sin_reglas_no_publicadas import textos_al_mcp

    dicen = [
        (sitio, frase)
        for sitio, texto in textos_al_mcp(_dicc())
        # El glosario es literal de Negocio (R21): «PEC ... es lo que se factura».
        if not sitio.startswith("glosario ")
        for frase in _frases_que_llaman_facturado_a_los_coeficientes(texto)
    ]

    assert dicen == []


def test_f054_r23_ninguna_columna_con_coeficientes_se_llama_lo_facturado() -> None:
    llaman = [
        f"{f.esquema}.{f.nombre}.{c.nombre}"
        for f in _dicc().fichas
        for c in f.columnas
        if c.nombre == "importe_oficial" or c.nombre.endswith("_con_coeficientes")
        if _LLAMA_FACTURADO.search(normalizar_nombre(c.significado))
    ]

    assert llaman == []


def test_f054_r23_la_guarda_de_lo_facturado_caza_el_texto_de_antes() -> None:
    antes = (
        "La CON coeficientes (`importe_oficial`, `*_con_coeficientes`) es lo "
        "facturado: nunca se suma."
    )
    tesoreria = "No se le aplica ningun coeficiente. `facturado_origen` es lo facturado al cliente."

    assert _frases_que_llaman_facturado_a_los_coeficientes(antes)
    assert _frases_que_llaman_facturado_a_los_coeficientes(tesoreria) == []


# ---------------------------------------------------------------------------
# R24 · Dueño y mantenimiento
# ---------------------------------------------------------------------------


def test_f054_r24_el_dueno_es_control_de_costes() -> None:
    datos = yaml.safe_load(GLOSARIO.read_text(encoding="utf-8"))

    assert datos["dueno"].startswith("Control de Costes")
    assert "09_glosario_terminos_ruesma.md" in datos["fuente"]


def test_f054_r24_la_cabecera_explica_el_procedimiento_de_d7() -> None:
    cabecera = "\n".join(
        linea for linea in GLOSARIO.read_text(encoding="utf-8").splitlines() if linea.startswith("#")
    )

    for pieza in ("markitdown", "09_glosario_terminos_ruesma.md", "R21", "sdd=false", "Manual Sigrid"):
        assert pieza in cabecera, pieza


# ---------------------------------------------------------------------------
# R26 · Documentos
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("documento", ["docs/ARCHITECTURE.md", "CLAUDE.md"])
def test_f054_r26_los_documentos_nombran_el_glosario(documento: str) -> None:
    texto = (RAIZ / documento).read_text(encoding="utf-8")

    assert "_meta.glosario" in texto
    assert "glosario.yaml" in texto


def test_f054_r17_los_nombres_van_sin_acentos_como_dice_su_ficha() -> None:
    """La ficha de `nombres` manda buscar sin tildes: un nombre con tilde no se encontraria."""
    import unicodedata

    con_tilde = [
        (t.id, n)
        for t in _dicc().glosario
        for n in t.nombres
        if any(unicodedata.combining(c) for c in unicodedata.normalize("NFKD", n))
    ]
    assert con_tilde == []
    ficha = _dicc().por_nombre["_meta.glosario"]
    nombres = next(c.significado for c in ficha.columnas if c.nombre == "nombres")
    assert "SIN ACENTOS" in nombres
