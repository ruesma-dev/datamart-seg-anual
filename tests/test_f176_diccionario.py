# tests/test_f176_diccionario.py
"""
F-176 · Las fichas del historial de los efectos y los documentos (R19-R22).

Quien consulta el datamart es un agente que no puede preguntar: lo que la ficha
no diga —que la general no tiene la nómina, que la historia es NETA, que el
estado actual es el último paso, cuántos pasos tienen nombre, cómo se llega de
la factura a su efecto— lo va a suponer. Aquí se fija que lo dice, con las
cifras medidas el 2026-12-16 (`progress/spec_F-176.md` §6). Ni red ni BBDD:
el cargador real y el texto de los YAML y los documentos.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

from tests._texto import contiene
from tests.test_f176_sql import COLUMNAS_COMPLETO, COLUMNAS_GENERAL

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"


@cache
def _dicc():
    from etl_sigrid.infrastructure.diccionario.cargador_yaml import cargar_diccionario

    dicc, _hash = cargar_diccionario(DICC)
    return dicc


def _ficha(nombre: str):
    ficha = _dicc().por_nombre.get(nombre)
    assert ficha is not None, f"falta la ficha de {nombre}"
    return ficha


def _texto(ficha) -> str:
    partes = [ficha.descripcion or "", ficha.grano or ""]
    for c in ficha.columnas:
        partes += [c.significado or "", c.nulo_significa or ""]
    return "\n".join(partes)


def _plano(texto: str) -> str:
    return re.sub(r"\s+", " ", texto)


GENERAL = "tesoreria.efecto_procesos"
COMPLETA = "tesoreria_restringida.efecto_procesos"


# ===========================================================================
# R19 · la ficha de la general
# ===========================================================================

def test_f176_r19_la_general_con_todas_sus_columnas_en_orden() -> None:
    ficha = _ficha(GENERAL)
    assert ficha.tipo == "tabla"
    assert ficha.consumo_recomendado is True
    assert ficha.paso_etl == "build_tesoreria" and ficha.refresco == "nocturno"
    assert ficha.clave_negocio == ("paso_id",)
    assert [c.nombre for c in ficha.columnas] == list(COLUMNAS_GENERAL)
    for columna in ficha.columnas:
        assert columna.significado, f"`{columna.nombre}` sin significado"


def test_f176_r19_empieza_por_el_aviso_del_perfil_restringido() -> None:
    """F-141: el perfil restringido no lee `tesoreria`; el MCP no filtra fichas."""
    primera = _plano(_ficha(GENERAL).descripcion.split("\n", 1)[0])
    assert primera.startswith("**No disponible para el perfil restringido**")
    assert "permission denied" in primera and "`R-PERFILES`" in primera


@pytest.mark.parametrize(
    "dato",
    [
        # grano y clave: la cartera GENERAL, sin nómina, embargo ni cuota
        "tesoreria.efectos", "NOMINA, EMBARGO NI CUOTA", "tesoreria_restringida.efecto_procesos",
        "NUNCA se suman ni se unen", "efectos_restringidos_mes",
        # cobertura medida (T1c) y volumen
        "209.522", "224.445", "93,4", "17.249", "22.170", "77,8", "529.855", "52.086",
        "2026-12-16",
        # historia NETA
        "NETA", "Deshacer proceso", "dbo.log", "F-105",
        # estado actual = destino del último paso (T1e)
        "es_ultimo", "99,90", "99,85",
        # proceso fuera de catálogo (T1a, T1b)
        "141.941", "6.843", "proceso_id",
        # pasos sin efecto que no entran (T1d)
        "falla cerrado",
        # quién: login, nombre y su cobertura (T1f); el DNI en personal
        "LOGIN", "nombre_usuario", "96,3", "personal.usuarios_sigrid",
        # de la factura a su efecto
        "compras.documento_procesos", "documento_id", "efecto_id",
        # el ejemplo de la petición, sin el usuario
        "FR26/11674_01",
    ],
)
def test_f176_r19_la_ficha_de_la_general_dice(dato: str) -> None:
    assert contiene(_ficha(GENERAL).descripcion, dato), f"la ficha no dice «{dato}»"


def test_f176_r19_el_nombre_explica_su_nulo_y_su_cobertura() -> None:
    columna = {c.nombre: c for c in _ficha(GENERAL).columnas}["nombre_usuario"]
    assert "ficha" in columna.nulo_significa and "3,7" in columna.nulo_significa


def test_f176_r19_estados_traducidos_por_la_pareja() -> None:
    columnas = {c.nombre: c for c in _ficha(GENERAL).columnas}
    assert contiene(columnas["estado_origen_id"].significado, "Solo significa algo")
    assert "pareja" in columnas["estado_destino_codigo"].significado
    assert "es_ultimo" in columnas["estado_destino_codigo"].significado


def test_f176_r19_el_asiento_se_une_al_mayor() -> None:
    columna = {c.nombre: c for c in _ficha(GENERAL).columnas}["asiento_id"]
    assert "contabilidad.mayor.asiento_id" in columna.significado
    assert "222.157" in columna.significado and "13.548" in columna.significado


def test_f176_r19_relaciones_con_la_cartera_y_el_mayor() -> None:
    relaciones = {(r.de, r.a, r.cardinalidad) for r in _ficha(GENERAL).relaciones}
    assert relaciones == {
        ("efecto_id", "tesoreria.efectos.efecto_id", "N:1"),
        ("asiento_id", "contabilidad.mayor.asiento_id", "N:N"),
    }


def test_f176_r19_dos_preguntas_que_enrutan_primero() -> None:
    preguntas = _ficha(GENERAL).ejemplos_preguntas
    assert len(preguntas) >= 2
    assert "pagare" in preguntas[0].lower() or "efecto" in preguntas[0].lower()


# ===========================================================================
# check-declarados y check-unicidad conocen los dos objetos
# ===========================================================================

def test_f176_r16_check_declarados_cuenta_las_dos_tablas() -> None:
    from tests.test_f006_cobertura import _inventario_del_repositorio

    publicados = {(o.esquema, o.objeto): o.tipo for o in _inventario_del_repositorio()}
    assert publicados.get(("tesoreria", "efecto_procesos")) == "tabla"
    assert publicados.get(("tesoreria_restringida", "efecto_procesos")) == "tabla"


def test_f176_r16_check_unicidad_comprueba_la_clave_de_la_general() -> None:
    from etl_sigrid.infrastructure.postgres.unicidad_sql import consultas_de_unicidad

    claves = {(c.objeto, tuple(c.clave)) for c in consultas_de_unicidad(_dicc())}
    assert (GENERAL, ("paso_id",)) in claves


def test_f176_r19_el_diccionario_valida_entero() -> None:
    """El validador real, con los pasos reales de la nocturna: cero errores."""
    from etl_sigrid.domain.diccionario import validar
    from tests.test_f006_frescura import pasos_del_pipeline_nocturno

    assert validar(_dicc(), pasos_del_pipeline_nocturno()) == []


def test_f176_r19_sin_logins_ni_nombres_en_las_fichas() -> None:
    """Solo agregados: el ejemplo de la petición va sin su usuario (`spec_F-176.md`)."""
    texto = _texto(_ficha(GENERAL))
    assert not re.search(r"\b\d{8}[A-Z]\b", texto), "parece un NIF"
    for usuario in re.findall(r"`([a-z]{3,})`", texto):
        assert usuario in {"usuario", "proceso", "fecha", "hora", "momento", "orden",
                           "sentido"}, f"¿un login en la ficha? `{usuario}`"


# ===========================================================================
# R20 · la ficha de la completa
# ===========================================================================

def test_f176_r20_la_completa_con_todas_sus_columnas_en_orden() -> None:
    ficha = _ficha(COMPLETA)
    assert ficha.tipo == "tabla"
    assert ficha.paso_etl == "build_tesoreria" and ficha.refresco == "nocturno"
    assert ficha.clave_negocio == ("paso_id",)
    assert [c.nombre for c in ficha.columnas] == list(COLUMNAS_COMPLETO)


def test_f176_r20_empieza_por_el_aviso_de_acceso_restringido() -> None:
    """Como `tesoreria_restringida.efectos`: el MCP no filtra fichas por perfil."""
    descripcion = _ficha(COMPLETA).descripcion
    assert descripcion.startswith("**ACCESO RESTRINGIDO: solo el perfil total del MCP.**")
    primera = descripcion.split("\n", 1)[0]
    assert "`tesoreria.efecto_procesos`" in primera, "y adónde ir si no se tiene"
    assert "permission denied" in primera and "`R-PERFILES`" in primera


@pytest.mark.parametrize(
    "dato",
    ["COMPLETO", "NUNCA se suman ni se unen", "restringido", "52.086", "581.941",
     "529.855", "28.659", "37.053", "77,3", "falla cerrado", "NETA", "es_ultimo"],
)
def test_f176_r20_la_ficha_de_la_completa_dice(dato: str) -> None:
    assert contiene(_ficha(COMPLETA).descripcion, dato), f"la ficha no dice «{dato}»"


def test_f176_r20_la_marca_dice_que_se_lee_y_que_significa() -> None:
    columna = {c.nombre: c for c in _ficha(COMPLETA).columnas}["restringido"]
    texto = _plano(columna.significado)
    assert "tesoreria_restringida.efectos" in texto and "no se recalcula" in texto
    assert "tesoreria.efecto_procesos" in texto and "PERSONAL" in texto


def test_f176_r20_las_columnas_comunes_dicen_lo_mismo_que_la_general() -> None:
    """Una sola descripción por columna, salvo las que nombran su esquema."""
    general = {c.nombre: c for c in _ficha(GENERAL).columnas}
    distintas = {
        c.nombre for c in _ficha(COMPLETA).columnas
        if c.nombre in general and c.significado != general[c.nombre].significado
    }
    assert distintas == {"efecto_id", "asiento_id"}


def test_f176_r20_check_unicidad_comprueba_la_clave_de_la_completa() -> None:
    from etl_sigrid.infrastructure.postgres.unicidad_sql import consultas_de_unicidad

    claves = {(c.objeto, tuple(c.clave)) for c in consultas_de_unicidad(_dicc())}
    assert (COMPLETA, ("paso_id",)) in claves


# ===========================================================================
# R21 · las fichas vecinas apuntan al historial; la versión sube
# ===========================================================================

@pytest.mark.parametrize(
    ("ficha", "destino"),
    [
        ("tesoreria.efectos", GENERAL),
        ("tesoreria_restringida.efectos", COMPLETA),
        ("compras.documento_procesos", GENERAL),
    ],
)
def test_f176_r21_las_fichas_vecinas_apuntan_al_historial(ficha: str, destino: str) -> None:
    assert f"`{destino}`" in _ficha(ficha).descripcion, f"{ficha} no apunta a {destino}"


def test_f176_r21_documento_procesos_dice_como_se_llega_al_efecto() -> None:
    descripcion = _plano(_ficha("compras.documento_procesos").descripcion)
    assert "tesoreria.efectos.documento_id" in descripcion
    assert contiene(descripcion, "perfil restringido"), "el restringido lee compras y no tesoreria"


def test_f176_r21_la_version_sube() -> None:
    """La 91 la dejó F-166 en el árbol (2026-12-14): F-176 sube a la 92."""
    import yaml

    global_ = yaml.safe_load((DICC / "00_global.yaml").read_text(encoding="utf-8"))
    assert global_["version"] >= 92
    texto = (DICC / "00_global.yaml").read_text(encoding="utf-8")
    assert re.search(r"# version 92 \(F-176, 2026-12-16\)", texto)


def test_f176_r21_la_lista_de_pendientes_no_crece() -> None:
    """Ficha escrita, no aplazada: ninguno de los dos objetos está pendiente."""
    pendientes = set(_dicc().pendientes)
    assert GENERAL not in pendientes and COMPLETA not in pendientes


def test_f176_r20_la_cabecera_de_la_restringida_dice_quien_la_construye() -> None:
    cabecera = (DICC / "tesoreria_restringida.yaml").read_text(encoding="utf-8").split(
        "objetos:", 1
    )[0]
    assert "03b" in cabecera and "F-176" in cabecera


# ===========================================================================
# R22 · la documentación, en el mismo trabajo (T9)
# ===========================================================================

DOC_ARQUITECTURA = RAIZ / "docs" / "ARCHITECTURE.md"
DOC_CLAUDE = RAIZ / "CLAUDE.md"
DOC_AZURE_APPS = RAIZ.parent / "azure-apps" / "datamart_seg_anual.md"


def test_f176_r22_arquitectura_explica_el_historial_y_su_guarda() -> None:
    texto = _plano(DOC_ARQUITECTURA.read_text(encoding="utf-8"))
    for termino in (
        "F-176", GENERAL, COMPLETA, "03b_efecto_procesos_completo.sql",
        "03c_efecto_procesos_general.sql", "guarda `DO`", "domain/efecto_procesos.py",
        "raw.rac",
    ):
        assert termino in texto, f"ARCHITECTURE.md no dice «{termino}» (R22)"


def test_f176_r22_el_mapa_de_claude_lo_cita() -> None:
    texto = _plano(DOC_CLAUDE.read_text(encoding="utf-8"))
    tramo = texto[texto.index("**`tesoreria/` (F-037)**") :][:1200]
    assert "F-176" in tramo and "efecto_procesos" in tramo


def test_f176_r22_azure_apps() -> None:
    if not DOC_AZURE_APPS.exists():
        pytest.skip("azure-apps no esta junto a este repositorio")
    texto = DOC_AZURE_APPS.read_text(encoding="utf-8")
    for termino in ("F-176", GENERAL, COMPLETA, "build_tesoreria", "raw.rac"):
        assert termino in texto, f"azure-apps no dice «{termino}» (R22)"
