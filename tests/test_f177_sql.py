# tests/test_f177_sql.py
"""
F-177 · El SQL de la clase del albarán, leído como texto (sin red ni base).

- `stg/13_clase_albaran.sql`: `stg.fn_clase_albaran`, con los literales y la
  precedencia del dominio (R3), y su sub-paso en `build_stg`, fuera de los dos
  sellos.
- Ningún SQL de `compras` ni de `tesoreria` compara la referencia con un
  literal: la clase sale solo de esa función (R4).
- `compras`: la columna `clase_albaran` al final de tres tablas (R6-R8), las
  dos vistas que dejan de contar previsiones y reimputaciones como pendiente
  (R9, R10), la vista nueva de previsiones vivas (R11) y las dos que NO cambian,
  con la huella de su cuerpo fijada (R12).
- `tesoreria/09`: la clase en cada línea, el FIFO por clase y las dos tablas,
  con sus guardas (R15-R19).
- Los documentos (R26).

Lo que hace el SQL de verdad lo prueba `tests/test_f177_sandbox.py` contra un
Postgres de usar y tirar (R5, R20).
"""

from __future__ import annotations

import hashlib
import re
from functools import cache
from pathlib import Path

import pytest

from etl_sigrid.domain import clase_albaran as cla

RAIZ = Path(__file__).resolve().parents[1]
DIR_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
CLASE_SQL = DIR_SQL / "stg" / "13_clase_albaran.sql"
DOCUMENTOS = DIR_SQL / "compras" / "01_documentos.sql"
FACT_LINEA = DIR_SQL / "compras" / "02_fact_linea.sql"
VISTAS = DIR_SQL / "compras" / "03_views.sql"
SETUP_TES = DIR_SQL / "tesoreria" / "00_setup.sql"
HIPOTESIS_OBRA = DIR_SQL / "tesoreria" / "08_hipotesis_caja_obra.sql"
ALBARANES_TES = DIR_SQL / "tesoreria" / "09_albaranes_pendientes.sql"
STEP_STG = RAIZ / "etl_sigrid" / "application" / "steps" / "build_stg_step.py"

LLAMADA = "stg.fn_clase_albaran("


# ---------------------------------------------------------------------------
# Ayudantes (los de `test_f150_albaranes.py`, más el troceo de un SELECT)
# ---------------------------------------------------------------------------


@cache
def _sql(ruta: Path) -> str:
    assert ruta.exists(), f"SQL no encontrado: {ruta}"
    return ruta.read_text(encoding="utf-8")


def _ejecutable(ruta: Path) -> str:
    """Sin líneas de comentario ni comentarios al final de línea, en una línea."""
    lineas = []
    for linea in _sql(ruta).splitlines():
        if linea.lstrip().startswith("--"):
            continue
        lineas.append(re.sub(r"\s--\s.*$", "", linea))
    return re.sub(r"\s+", " ", "\n".join(lineas))


def _sin_comment_on(ruta: Path) -> str:
    return re.sub(r"COMMENT ON .*?';", "", _ejecutable(ruta))


def _entre(texto: str, inicio: str, fin: str) -> str:
    """El texto desde `inicio` (incluido) hasta el primer `fin` posterior."""
    i = texto.index(inicio)
    return texto[i: texto.index(fin, i + len(inicio))]


def _items(lista: str) -> list[str]:
    """Los elementos de una lista SQL separados por comas de nivel 0."""
    items, nivel, actual = [], 0, []
    for car in lista:
        if car == "(":
            nivel += 1
        elif car == ")":
            nivel -= 1
        if car == "," and nivel == 0:
            items.append("".join(actual).strip())
            actual = []
        else:
            actual.append(car)
    if "".join(actual).strip():
        items.append("".join(actual).strip())
    return items


def _alias(item: str) -> str:
    m = re.search(r"\bAS (\w+)$", item)
    return m.group(1) if m else item.split(".")[-1]


def _columnas(texto: str, inicio: str, fin: str) -> list[str]:
    """Los alias del SELECT entre `inicio ... SELECT` y `fin` (el FROM)."""
    bloque = _entre(texto, inicio, fin)
    lista = bloque[bloque.index(" SELECT ") + len(" SELECT "):]
    return [_alias(x) for x in _items(lista)]


def _vista(nombre: str) -> str:
    """El cuerpo de una vista de `03_views.sql`, compacto y sin comentarios."""
    return _entre(_sin_comment_on(VISTAS), f"CREATE OR REPLACE VIEW {nombre} AS", ";")


def _huella(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def _sub_pasos_stg() -> list[tuple[str, str]]:
    return re.findall(r'_SubStep\(\s*"(\w+)",\s*"([\w.]*)"', STEP_STG.read_text(encoding="utf-8"))


# ===========================================================================
# R3 · stg.fn_clase_albaran, con los literales del dominio
# ===========================================================================


def test_f177_r3_cabecera_con_la_ruta() -> None:
    assert _sql(CLASE_SQL).splitlines()[0] == f"-- {CLASE_SQL.relative_to(RAIZ).as_posix()}"


def test_f177_r3_la_funcion_es_immutable_y_devuelve_texto() -> None:
    texto = _sin_comment_on(CLASE_SQL)
    assert ("CREATE OR REPLACE FUNCTION stg.fn_clase_albaran(referencia TEXT) RETURNS TEXT "
            "LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$") in texto


def test_f177_r3_los_literales_y_la_precedencia_son_los_del_dominio() -> None:
    texto = _sin_comment_on(CLASE_SQL)
    reimputacion, prevision, normal = (cla.CLASES[2], cla.CLASES[1], cla.CLASES[0])
    caso = (
        f"SELECT CASE WHEN upper(COALESCE(referencia, '')) LIKE '%{cla.MARCA_REIMPUTACION}%' "
        f"THEN '{reimputacion}' "
        f"WHEN upper(COALESCE(referencia, '')) LIKE '%{cla.MARCA_PREVISION}%' "
        f"THEN '{prevision}' ELSE '{normal}' END;"
    )
    assert caso in texto
    # Ningún otro literal: los cinco del dominio y el vacío del COALESCE.
    assert set(re.findall(r"'([^']*)'", texto)) == {
        "", f"%{cla.MARCA_REIMPUTACION}%", f"%{cla.MARCA_PREVISION}%", *cla.CLASES,
    }
    assert normal == cla.CLASE_PENDIENTE_FACTURAR


def test_f177_r3_solo_crea_la_funcion() -> None:
    texto = _sin_comment_on(CLASE_SQL).upper()
    assert texto.count("CREATE ") == 1
    for palabra in ("TABLE", "VIEW", "INSERT", "TRUNCATE", "DROP", "GRANT"):
        assert not re.search(rf"\b{palabra}\b", texto), palabra


def test_f177_r3_tiene_su_comment() -> None:
    m = re.search(r"COMMENT ON FUNCTION stg\.fn_clase_albaran\(TEXT\) IS '(.*?)';",
                  _ejecutable(CLASE_SQL))
    assert m and m.group(1).startswith("F-177.")


def test_f177_r3_el_sub_paso_va_detras_de_partida_texto_y_es_el_ultimo() -> None:
    pasos = _sub_pasos_stg()
    assert pasos[-2:] == [
        ("build_partida_texto", "12_partida_texto.sql"),
        ("clase_albaran", "13_clase_albaran.sql"),
    ]
    bloque = re.search(r'_SubStep\("clase_albaran", "13_clase_albaran.sql"\)',
                       STEP_STG.read_text(encoding="utf-8"))
    assert bloque, "el sub-paso va sin tabla, ni ventana, ni tramos"


def test_f177_r3_fuera_de_los_dos_sellos() -> None:
    from etl_sigrid.application.steps.build_descompuestos_step import (
        FICHEROS_DEL_SELLO as SELLO_DESCOMPUESTOS,
    )
    from etl_sigrid.application.steps.build_stg_step import FICHEROS_DEL_SELLO

    assert "13_clase_albaran.sql" not in FICHEROS_DEL_SELLO
    assert not any("13_clase_albaran" in f for f in SELLO_DESCOMPUESTOS)


# ===========================================================================
# R4 · la clase sale solo de la función, llamada una vez en cada sitio
# ===========================================================================

FICHEROS_R4 = sorted((DIR_SQL / "compras").glob("*.sql")) + sorted(
    (DIR_SQL / "tesoreria").glob("*.sql"))


@pytest.mark.parametrize("ruta", FICHEROS_R4, ids=lambda r: f"{r.parent.name}/{r.name}")
def test_f177_r4_ningun_sql_compara_la_referencia_con_un_literal(ruta: Path) -> None:
    texto = _sin_comment_on(ruta)
    assert not re.search(
        r"(entref|referencia_proveedor)\b[^,;]*?(\bI?LIKE\b|~|=|<>|\bSIMILAR\b|\bIN\b)\s*\(?\s*'",
        texto, re.I), "compara la referencia con un literal"
    assert not re.search(r"\b(upper|lower|position|strpos)\s*\(\s*[\w.]*\b(entref|"
                         r"referencia_proveedor)\b", texto, re.I)
    for marca in (cla.MARCA_PREVISION, cla.MARCA_REIMPUTACION):
        assert f"%{marca}" not in texto.upper()


@pytest.mark.parametrize("ruta", FICHEROS_R4, ids=lambda r: f"{r.parent.name}/{r.name}")
def test_f177_r4_la_funcion_se_llama_solo_donde_toca(ruta: Path) -> None:
    """Una LLAMADA; el nombre dentro de un literal (la guarda de entrada de 09,
    `to_regprocedure('stg.fn_clase_albaran(text)')`) no cuenta."""
    esperado = 1 if ruta in (DOCUMENTOS, ALBARANES_TES) else 0
    llamadas = re.findall(r"(?<!')" + re.escape(LLAMADA), _sin_comment_on(ruta))
    assert len(llamadas) == esperado


def test_f177_r4_la_llamada_lleva_la_referencia_de_raw() -> None:
    assert "stg.fn_clase_albaran(a.entref) AS clase_albaran" in _sin_comment_on(DOCUMENTOS)
    assert "stg.fn_clase_albaran(a.entref) AS clase" in _sin_comment_on(ALBARANES_TES)


# ===========================================================================
# R6 · R7 · R8 · `clase_albaran` al final de las tres tablas
# ===========================================================================

#: Las columnas de `compras.albaranes` del 2026-12-25 (F-153), en su orden.
COLUMNAS_ALBARANES = [
    "albaran_id", "codigo_albaran", "serie", "tipo_documento", "descripcion", "fecha",
    "contrato_id", "comparativo_id", "proveedor_id", "proveedor_nombre", "proveedor_cif",
    "referencia_proveedor", "importe_bruto", "importe_neto", "importe_descuentos",
    "importe_recargos", "base_imponible", "cuota_iva", "total_documento",
    "importe_retenciones", "importe_retencion_garantia", "importe_retencion_fiscal",
    "total_a_pagar", "fecha_documento", "forma_pago_id", "forma_pago", "medio_pago_id",
    "medio_pago", "cuenta_contable", "obra_cabecera_id", "codigo_obra_cabecera",
    "nombre_obra_cabecera", "centro_coste_cabecera_id", "codigo_centro_coste_cabecera",
    "nombre_centro_coste_cabecera", "cuenta_analitica_cabecera_id", "proveedor_codigo",
    "proveedor_nombre_documento", "proveedor_tipo_identificacion",
    "proveedor_pais_identificacion", "iva_diferido", "fecha_entrega_prevista",
    "fecha_limite", "facturado_sigrid", "fecha_facturacion", "factura_cabecera_id",
    "estado_id", "estado_codigo", "estado",
]

#: Las columnas de `compras.albaran_lineas` del 2026-12-25 (F-172), en su orden.
COLUMNAS_ALBARAN_LINEAS = [
    "linea_id", "albaran_id", "obra_id", "partida_id", "producto_id", "descripcion",
    "unidad_medida", "centro_coste_id", "cantidad", "precio", "importe", "cuota_iva",
    "cantidad_facturada", "contrato_linea_id", "contrato_id_linea",
    "importe_pendiente_facturar", "codigo_alternativo", "necesidad_id",
    "necesidad_linea_id", "cuenta_linea_id", "codigo_cuenta_linea", "nombre_cuenta_linea",
    "cuenta_analitica_linea_id", "codigo_cuenta_analitica_linea",
    "nombre_cuenta_analitica_linea",
]

#: Las columnas de `compras.fact_compras_linea` del 2026-12-25 (F-172), en su orden.
COLUMNAS_FACT_LINEA = [
    "tipo_doc", "serie", "linea_id", "documento_id", "codigo_documento", "fecha", "anio",
    "obra_id", "codigo_obra", "proveedor_id", "proveedor_nombre", "proveedor_cif",
    "partida_id", "producto_id", "descripcion", "cantidad", "precio", "importe",
    "importe_pendiente_facturar", "contrato_id", "codigo_contrato", "cuenta_linea_id",
    "codigo_cuenta_linea", "nombre_cuenta_linea", "cuenta_analitica_linea_id",
    "codigo_cuenta_analitica_linea", "nombre_cuenta_analitica_linea", "albaran_linea_id",
]


def _bloque_albaranes() -> str:
    return _entre(_sin_comment_on(DOCUMENTOS), "CREATE TABLE compras.albaranes AS", ";")


def _bloque_lineas() -> str:
    return _entre(_sin_comment_on(DOCUMENTOS), "CREATE TABLE compras.albaran_lineas AS", ";")


def test_f177_r6_albaranes_gana_clase_albaran_la_ultima() -> None:
    columnas = _columnas(_sin_comment_on(DOCUMENTOS), "CREATE TABLE compras.albaranes AS",
                         " FROM raw.dca a ")
    assert columnas == [*COLUMNAS_ALBARANES, "clase_albaran"]
    assert "est.nombre_estado AS estado, stg.fn_clase_albaran(a.entref) AS clase_albaran " \
           "FROM raw.dca a" in _bloque_albaranes()


def test_f177_r6_albaranes_no_pierde_documentos() -> None:
    """Ni `WHERE` ni `JOIN` interno nuevo: solo el de `raw.con` de siempre."""
    desde = _bloque_albaranes()[_bloque_albaranes().index(" FROM raw.dca a "):]
    internos = re.findall(r"(?<!LEFT )JOIN (?!LATERAL)[\w.]+ \w+", desde)
    assert internos == ["JOIN raw.con con"]
    assert " WHERE " not in desde.replace("WHERE es_retencion_garantia", "").replace(
        "WHERE clase_recargo", "")


def test_f177_r6_la_clase_nunca_es_null() -> None:
    """La función acaba en `ELSE 'NORMAL'` y trata `NULL` como vacía."""
    texto = _sin_comment_on(CLASE_SQL)
    assert texto.count("upper(COALESCE(referencia, ''))") == 2
    assert f"ELSE '{cla.CLASE_PENDIENTE_FACTURAR}' END" in texto


def test_f177_r7_albaran_lineas_gana_la_clase_de_su_albaran_la_ultima() -> None:
    columnas = _columnas(_sin_comment_on(DOCUMENTOS), "CREATE TABLE compras.albaran_lineas AS",
                         " FROM raw.dcapro l ")
    assert columnas == [*COLUMNAS_ALBARAN_LINEAS, "clase_albaran"]
    bloque = _bloque_lineas()
    assert (f"COALESCE(alb.clase_albaran, '{cla.CLASE_PENDIENTE_FACTURAR}') AS clase_albaran "
            "FROM raw.dcapro l") in bloque
    assert "LEFT JOIN compras.albaranes alb ON alb.albaran_id = l.docide" in bloque


def test_f177_r7_albaran_lineas_no_cambia_de_grano() -> None:
    """El `LEFT JOIN` va por la clave primaria de `albaranes`, creada antes, y el
    `WHERE EXISTS` de siempre se queda."""
    texto = _sin_comment_on(DOCUMENTOS)
    assert texto.index("ALTER TABLE compras.albaranes ADD PRIMARY KEY (albaran_id);") < \
        texto.index("CREATE TABLE compras.albaran_lineas AS")
    assert _bloque_lineas().endswith(
        "WHERE EXISTS (SELECT 1 FROM raw.dca a WHERE a.ide = l.docide)")


def test_f177_r7_la_formula_del_pendiente_no_cambia() -> None:
    assert ("CASE WHEN COALESCE(l.can, 0) = 0 THEN CASE WHEN COALESCE(l.canfac, 0) <> 0 "
            "THEN 0::NUMERIC(18,2) ELSE COALESCE(l.tot, 0)::NUMERIC(18,2) END ELSE "
            "ROUND((COALESCE(l.tot, 0) * (1 - COALESCE(l.canfac, 0) / l.can))::NUMERIC, 2) "
            "END AS importe_pendiente_facturar") in _bloque_lineas()
    assert "clase_albaran" not in _entre(_bloque_lineas(), "CASE WHEN COALESCE(l.can",
                                         "AS importe_pendiente_facturar")


def _ramas_fact_linea() -> list[str]:
    cuerpo = _entre(_sin_comment_on(FACT_LINEA), "CREATE TABLE compras.fact_compras_linea AS",
                    "; CREATE INDEX")
    return cuerpo.split(" UNION ALL ")


def test_f177_r8_fact_compras_linea_gana_clase_albaran_en_sus_tres_ramas() -> None:
    ramas = _ramas_fact_linea()
    assert len(ramas) == 3
    finales = []
    for rama in ramas:
        lista = rama[rama.index("SELECT ") + len("SELECT "): rama.index(" FROM compras.")]
        items = _items(lista)
        assert [_alias(x) for x in items] == [*COLUMNAS_FACT_LINEA, "clase_albaran"]
        finales.append(items[-1])
    assert finales == ["NULL::TEXT AS clase_albaran", "a.clase_albaran",
                       "NULL::TEXT AS clase_albaran"]
    assert " FROM compras.albaran_lineas l JOIN compras.albaranes a " in ramas[1]


# ===========================================================================
# R9 · R10 · R11 · R12 · las vistas de compras
# ===========================================================================

#: La huella del cuerpo de cada vista el 2026-12-25 (antes de F-177).
HUELLA_HOY = {
    "compras.v_pbi_contrato_consumo": "0213a69725a14b8c",
    "compras.v_pbi_proveedor_obra": "ddc1ea1729437682",
    "compras.v_pbi_albaranes_sin_facturar": "aa9be7dac7f2bf79",
    "compras.v_pbi_partida_coste": "e875a5f87dadad9f",
}

FILTRO_SIN_FACTURAR = f" AND a.clase_albaran = '{cla.CLASE_PENDIENTE_FACTURAR}'"
PENDIENTE_CONSUMO_HOY = "SUM(l.importe_pendiente_facturar) AS pendiente_facturar"
PENDIENTE_CONSUMO = (f"SUM(l.importe_pendiente_facturar) FILTER (WHERE a.clase_albaran = "
                     f"'{cla.CLASE_PENDIENTE_FACTURAR}') AS pendiente_facturar")


def test_f177_r9_la_vista_sin_facturar_solo_lleva_normales() -> None:
    cuerpo = _vista("compras.v_pbi_albaranes_sin_facturar")
    assert cuerpo.endswith("WHERE l.importe_pendiente_facturar > 0 AND a.tipo_documento IN "
                           f"('ALBARAN', 'PROFORMA'){FILTRO_SIN_FACTURAR}")


def test_f177_r9_la_vista_sin_facturar_solo_cambia_el_filtro() -> None:
    """Mismas columnas, nombres y orden: quitando el filtro, es la de hoy."""
    cuerpo = _vista("compras.v_pbi_albaranes_sin_facturar")
    assert cuerpo.count(FILTRO_SIN_FACTURAR) == 1
    assert _huella(cuerpo.replace(FILTRO_SIN_FACTURAR, "")) == \
        HUELLA_HOY["compras.v_pbi_albaranes_sin_facturar"]


def test_f177_r10_el_consumo_solo_filtra_el_pendiente() -> None:
    cuerpo = _vista("compras.v_pbi_contrato_consumo")
    lineas_alb = _entre(cuerpo, "WITH lineas_alb AS (", "GROUP BY 1, 2")
    assert "SUM(l.importe) AS importe," in lineas_alb, "lo albaranado cuenta las tres clases"
    assert PENDIENTE_CONSUMO in lineas_alb
    assert cuerpo.count("clase_albaran") == 1
    assert _huella(cuerpo.replace(PENDIENTE_CONSUMO, PENDIENTE_CONSUMO_HOY)) == \
        HUELLA_HOY["compras.v_pbi_contrato_consumo"]


@pytest.mark.parametrize("vista", ["compras.v_pbi_partida_coste", "compras.v_pbi_proveedor_obra"])
def test_f177_r12_el_coste_incurrido_no_cambia(vista: str) -> None:
    cuerpo = _vista(vista)
    assert "clase_albaran" not in cuerpo
    assert _huella(cuerpo) == HUELLA_HOY[vista]


COLUMNAS_PREVISIONES_VIVAS = [
    "obra_id", "codigo_obra", "proveedor_id", "proveedor_nombre", "importe_previsto",
    "importe_anulado", "importe_prevision_viva", "num_albaranes", "fecha_primera_prevision",
    "fecha_ultima_prevision", "dias_desde_ultima_prevision", "empresa_id", "clave_obra",
]


def test_f177_r11_la_vista_de_previsiones_vivas_y_sus_columnas() -> None:
    cuerpo = _vista("compras.v_previsiones_vivas")
    lista = cuerpo[cuerpo.index(" AS SELECT ") + len(" AS SELECT "):
                   cuerpo.index(" FROM compras.albaran_lineas l ")]
    items = _items(lista)
    assert [_alias(x) for x in items] == COLUMNAS_PREVISIONES_VIVAS
    assert items[4:11] == [
        "SUM(GREATEST(l.importe_pendiente_facturar, 0)) AS importe_previsto",
        "SUM(GREATEST(-l.importe_pendiente_facturar, 0)) AS importe_anulado",
        "SUM(l.importe_pendiente_facturar) AS importe_prevision_viva",
        "COUNT(DISTINCT a.albaran_id) AS num_albaranes",
        "MIN(a.fecha) AS fecha_primera_prevision",
        "MAX(a.fecha) AS fecha_ultima_prevision",
        "(CURRENT_DATE - MAX(a.fecha)) AS dias_desde_ultima_prevision",
    ]


def test_f177_r11_la_vista_de_previsiones_vivas_filtra_y_agrupa() -> None:
    cuerpo = _vista("compras.v_previsiones_vivas")
    assert (" FROM compras.albaran_lineas l JOIN compras.albaranes a ON a.albaran_id = "
            "l.albaran_id LEFT JOIN raw.con obr_con ON obr_con.ide = l.obra_id LEFT JOIN "
            "maestro.v_obra_fichas fo ON fo.obra_id = l.obra_id ") in cuerpo
    assert (f"WHERE a.clase_albaran = '{cla.CLASES[1]}' AND a.tipo_documento IN ('ALBARAN', "
            "'PROFORMA') AND abs(l.importe) < 1e8 AND abs(l.importe_pendiente_facturar) < 1e8 "
            "GROUP BY l.obra_id, obr_con.cod, a.proveedor_id, a.proveedor_nombre, "
            "fo.empresa_id, fo.clave_obra") in cuerpo
    assert cuerpo.endswith("HAVING round(SUM(l.importe_pendiente_facturar), 2) <> 0")


def test_f177_r11_la_vista_tiene_su_comment() -> None:
    m = re.search(r"COMMENT ON VIEW compras\.v_previsiones_vivas IS '(.*?)';",
                  _ejecutable(VISTAS))
    assert m and m.group(1).startswith("F-177.")


# ===========================================================================
# R15 · R16 · R17 · R18 · R19 · tesoreria/09
# ===========================================================================

COLUMNAS_PREVISIONES_NETO = (
    "obra_id", "empresa_id", "clave_obra", "proveedor_id", "contrato_id", "mes_prevision",
    "importe_previsto", "importe_anulado", "importe_compensado", "importe_prevision_neta",
    "meses_antiguedad", "tras_cierre",
)


def _tes() -> str:
    return _sin_comment_on(ALBARANES_TES)


def test_f177_r15_cada_linea_lleva_su_clase_y_fuera_las_reimputaciones() -> None:
    texto = _tes()
    linea = _entre(texto, "CREATE TEMP TABLE _alb_linea", "ANALYZE _alb_linea;")
    assert linea.startswith("CREATE TEMP TABLE _alb_linea ON COMMIT DROP AS SELECT x.linea_id, "
                            "x.obra_id, x.proveedor_id, x.contrato_id, x.fecha, x.pendiente, "
                            "x.clase FROM")
    assert "x0.importe_pendiente_facturar AS pendiente, x0.clase FROM" in linea
    assert "stg.fn_clase_albaran(a.entref) AS clase, COALESCE(l.tot, 0) AS tot" in linea
    assert linea.endswith(f"AND abs(x.pendiente) < 1e8 AND x.clase <> '{cla.CLASES[2]}'; ")


def test_f177_r15_las_dos_ventanas_parten_por_clase() -> None:
    texto = _tes()
    assert ("CASE WHEN x.proveedor_id IS NULL THEN 0 ELSE SUM(GREATEST(-x.pendiente, 0)) "
            "OVER (PARTITION BY x.obra_id, x.proveedor_id, x.clase) END AS a_compensar") in texto
    assert ("SUM(GREATEST(x.pendiente, 0)) OVER (PARTITION BY x.obra_id, x.proveedor_id, "
            "x.clase ORDER BY x.fecha NULLS FIRST, x.linea_id) AS acumulado") in texto
    assert texto.count("PARTITION BY") == 2
    assert "y.clase," in _entre(texto, "CREATE TEMP TABLE _alb_fifo", "FROM (")


def _insert(tabla: str) -> tuple[list[str], str]:
    m = re.search(rf"INSERT INTO tesoreria\.{tabla} \((.*?)\) (SELECT .*?);", _tes())
    assert m, f"falta el INSERT de {tabla}"
    return [c.strip() for c in m.group(1).split(",")], m.group(2)


def test_f177_r16_los_albaranes_solo_con_lineas_normales() -> None:
    _, select = _insert("albaranes_pendientes_neto")
    assert f"FROM _alb_fifo f JOIN _alb_obra o ON o.obra_id = f.obra_id WHERE f.clase = " \
           f"'{cla.CLASE_PENDIENTE_FACTURAR}' GROUP BY" in select


def test_f177_r17_setup_crea_la_tabla_de_previsiones_y_su_indice() -> None:
    texto = _ejecutable(SETUP_TES)
    m = re.search(r"CREATE TABLE IF NOT EXISTS tesoreria\.previsiones_vivas_neto \((.*?)\);",
                  texto)
    assert m, "falta la tabla en 00_setup.sql"
    columnas = [c.strip().split(" ")[0] for c in re.split(r",(?![^()]*\))", m.group(1))]
    assert tuple(columnas) == COLUMNAS_PREVISIONES_NETO
    for importe in COLUMNAS_PREVISIONES_NETO[6:10]:
        assert re.search(rf"{importe} +NUMERIC\(18,2\) +NOT NULL", m.group(1)), importe
    assert re.search(r"obra_id +INTEGER +NOT NULL", m.group(1))
    assert re.search(r"mes_prevision +DATE", m.group(1))
    assert re.search(r"meses_antiguedad +INTEGER", m.group(1))
    assert re.search(r"tras_cierre +BOOLEAN +NOT NULL", m.group(1))
    assert ("CREATE UNIQUE INDEX IF NOT EXISTS uq_tes_previsiones_vivas_neto ON "
            "tesoreria.previsiones_vivas_neto (obra_id, proveedor_id, contrato_id, "
            "mes_prevision) NULLS NOT DISTINCT;") in texto
    assert texto.index("tesoreria.albaranes_pendientes_neto (") < texto.index(
        "tesoreria.previsiones_vivas_neto (")


def test_f177_r17_las_previsiones_con_sus_columnas_y_calculos() -> None:
    columnas, select = _insert("previsiones_vivas_neto")
    assert tuple(columnas) == COLUMNAS_PREVISIONES_NETO
    for trozo in (
        "date_trunc('month', f.fecha)::DATE AS mes_prevision",
        "SUM(f.bruto) AS importe_previsto",
        "SUM(f.sobrefacturado) AS importe_anulado",
        "SUM(f.compensado) AS importe_compensado",
        "SUM(f.bruto - f.compensado) AS importe_prevision_neta",
        f"WHERE f.clase = '{cla.CLASES[1]}' GROUP BY",
        "HAVING SUM(f.bruto) > 0 OR SUM(f.sobrefacturado) > 0",
    ):
        assert trozo in select, trozo
    # La antigüedad y `tras_cierre`, letra a letra como en la de albaranes.
    _, select_alb = _insert("albaranes_pendientes_neto")
    for alias in ("meses_antiguedad", "tras_cierre"):
        expr = [x for x in _items(select_alb[len("SELECT "): select_alb.index(" FROM ")])
                if x.endswith(f"AS {alias}")]
        assert len(expr) == 1 and expr[0] in select, alias


def test_f177_r17_r18_orden_guarda_truncate_insert_guarda() -> None:
    texto = _tes()
    posiciones = [texto.index(t) for t in (
        "to_regprocedure('stg.fn_clase_albaran(text)') IS NULL",
        "CREATE TEMP TABLE _alb_linea",
        "TRUNCATE tesoreria.albaranes_pendientes_neto;",
        "INSERT INTO tesoreria.albaranes_pendientes_neto",
        "TRUNCATE tesoreria.previsiones_vivas_neto;",
        "INSERT INTO tesoreria.previsiones_vivas_neto",
        "RAISE EXCEPTION 'albaranes_pendientes: %",
    )]
    assert posiciones == sorted(posiciones)
    assert texto.count("TRUNCATE ") == 2


def test_f177_r18_la_guarda_mira_las_dos_tablas() -> None:
    texto = _tes()
    guarda = texto[texto.index("INSERT INTO tesoreria.previsiones_vivas_neto"):]
    guarda = guarda[guarda.index("DO $$"):]
    assert "FROM tesoreria.albaranes_pendientes_neto t GROUP BY t.obra_id, t.proveedor_id" \
        in guarda
    assert "FROM tesoreria.previsiones_vivas_neto t GROUP BY t.obra_id, t.proveedor_id" in guarda
    assert ("SUM(t.importe_prevision_neta) AS neto, SUM(t.importe_previsto) AS bruto, "
            "SUM(t.importe_anulado) AS sobrefacturado") in guarda
    assert ("p.neto <> CASE WHEN p.proveedor_id IS NULL THEN p.bruto "
            "ELSE GREATEST(0, p.bruto - p.sobrefacturado) END") in guarda
    assert "f.compensado < 0 OR f.compensado > f.bruto" in guarda
    assert "IF n_pares_albaranes > 0 OR n_pares_previsiones > 0 OR n_lineas > 0 THEN" in guarda


def test_f177_r19_la_guarda_de_entrada_exige_la_funcion() -> None:
    texto = _tes()
    entrada = texto[: texto.index("CREATE TEMP TABLE")]
    assert "to_regprocedure('stg.fn_clase_albaran(text)') IS NULL" in entrada
    for fuente in ("raw.dca", "raw.dcapro", "raw.con", "tesoreria.devengo_corte_obra"):
        assert f"to_regclass('{fuente}') IS NULL" in entrada
    assert "TRUNCATE" not in entrada


def test_f177_r17_comment_de_la_tabla_de_previsiones() -> None:
    m = re.search(r"COMMENT ON TABLE tesoreria\.previsiones_vivas_neto IS '(.*?)';",
                  _ejecutable(ALBARANES_TES))
    assert m and m.group(1).startswith("F-177.")
    assert "Clave: obra_id, proveedor_id, contrato_id, mes_prevision" in m.group(1)
    m = re.search(r"COMMENT ON TABLE tesoreria\.albaranes_pendientes_neto IS '(.*?)';",
                  _ejecutable(ALBARANES_TES))
    assert m and "F-177" in m.group(1) and "NORMAL" in m.group(1)


# ===========================================================================
# R26 · los documentos
# ===========================================================================


def test_f177_r26_el_comment_de_hipotesis_obra_no_dice_30() -> None:
    m = re.search(r"COMMENT ON TABLE tesoreria\.hipotesis_caja_obra IS '(.*?)';",
                  _ejecutable(HIPOTESIS_OBRA))
    assert m
    assert "30 hipotesis" not in m.group(1) and "31 hipotesis" in m.group(1)


@pytest.mark.parametrize("ruta", ["docs/ARCHITECTURE.md", "CLAUDE.md"])
def test_f177_r26_los_documentos_describen_la_clase_y_las_dos_tablas(ruta: str) -> None:
    texto = (RAIZ / ruta).read_text(encoding="utf-8")
    for trozo in ("clase_albaran", "stg.fn_clase_albaran", "tesoreria.previsiones_vivas_neto",
                  "compras.v_previsiones_vivas", "31 hipótesis"):
        assert trozo in texto, f"{ruta}: {trozo}"
    assert "30 hipótesis" not in texto, ruta
