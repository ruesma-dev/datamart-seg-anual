# tests/test_f099_sql.py
"""
F-099 · El SQL de los contratos de obra con el cliente, sobre su TEXTO (sin red
ni base, R23).

- R3: las dos columnas nuevas de `tesoreria.condiciones_contrato_cliente`, al
  final y sin mover ninguna.
- R1-R9: `06e_contratos.sql`, la ficha (columnas en orden, sin filtro, cliente
  de `ventas.clientes`, sin lo pactado, sin estado, procesos ni memo) y sus cinco
  pestañas, una fila por fila de su `raw`.
- R11-R14: `06f_partida_contrato.sql`, el contrato de cada partida y la venta.
- R17-R19: `06g_documento_adjuntos.sql`, el índice de los adjuntos de contrato
  de la obra con las columnas de `compras.documento_adjuntos` y los literales
  del dominio.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
DIR_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
DIR_VENTAS = DIR_SQL / "ventas"
RUTA_TES_SETUP = DIR_SQL / "tesoreria" / "00_setup.sql"
RUTA_TES_CLIENTE = DIR_SQL / "tesoreria" / "06_condiciones_contrato_cliente.sql"

#: Lo que F-099 añade a `tesoreria.condiciones_contrato_cliente`, en su orden (R3).
NUEVAS_TESORERIA = ("coeficiente_costes_indirectos", "retencion_codigo")


@cache
def _sql(ruta: Path) -> str:
    assert ruta.exists(), f"SQL no encontrado: {ruta}"
    return ruta.read_text(encoding="utf-8")


def _sin_comentarios(texto: str) -> str:
    lineas = []
    for linea in texto.splitlines():
        if linea.lstrip().startswith("--"):
            continue
        lineas.append(re.sub(r"\s--\s.*$", "", linea))
    return "\n".join(lineas)


def _ejecutable(ruta: Path) -> str:
    """El SQL sin comentarios ni `COMMENT ON`, en una línea."""
    plano = re.sub(r"\s+", " ", _sin_comentarios(_sql(ruta)))
    return re.sub(r"COMMENT ON .*?';", "", plano)


# ===========================================================================
# R3 · tesoreria.condiciones_contrato_cliente
# ===========================================================================

def test_f099_r3_las_dos_columnas_con_alter_al_final_de_la_tabla() -> None:
    alters = re.findall(
        r"ALTER TABLE tesoreria\.condiciones_contrato_cliente ADD COLUMN IF NOT EXISTS (\w+) (\w+(?:\(\d+(?:,\s*\d+)?\))?);",
        _ejecutable(RUTA_TES_SETUP))
    nombres = [a[0] for a in alters]
    assert tuple(nombres[-2:]) == NUEVAS_TESORERIA, nombres
    tipos = dict(alters)
    assert tipos["coeficiente_costes_indirectos"].startswith("NUMERIC")
    # Hallazgo 3 de la review: la longitud de con.cod, de donde sale.
    assert tipos["retencion_codigo"] == "VARCHAR(48)"


def test_f099_r3_el_insert_las_escribe_al_final() -> None:
    m = re.search(r"INSERT INTO tesoreria\.condiciones_contrato_cliente \((.*?)\) (SELECT .*?);",
                  _ejecutable(RUTA_TES_CLIENTE))
    assert m, "falta el INSERT"
    columnas = [c.strip() for c in m.group(1).split(",")]
    assert tuple(columnas[-3:]) == ("retencion_mecanismo", *NUEVAS_TESORERIA), columnas
    select = m.group(2)
    # el SELECT las calcula en el mismo orden, detrás del mecanismo
    i_mec = select.index("AS retencion_mecanismo")
    i_coe = select.index("AS coeficiente_costes_indirectos")
    i_ret = select.index("AS retencion_codigo")
    assert i_mec < i_coe < i_ret


def test_f099_r3_coeind_cero_es_null_y_el_codigo_es_el_del_recargo() -> None:
    select = _ejecutable(RUTA_TES_CLIENTE)
    assert re.search(r"NULLIF\(o\.coeind, 0\)(::NUMERIC\(\d+, \d+\))? AS coeficiente_costes_indirectos", select)
    # el recargo `retide` ya se une como `x` (raw.con): su código
    assert "LEFT JOIN raw.con x ON x.ide = NULLIF(o.retide, 0)" in select
    assert re.search(r"NULLIF\(BTRIM\(x\.cod\), ''\) AS retencion_codigo", select)


# ===========================================================================
# R1-R9 · 06e_contratos.sql: la ficha y sus cinco pestañas
# ===========================================================================

RUTA_06E = DIR_VENTAS / "06e_contratos.sql"

#: Las columnas de `ventas.contratos`, en el orden de R1.
COLUMNAS_CONTRATOS = (
    "contrato_id", "codigo_contrato", "descripcion", "obra_id", "codigo_obra", "empresa_id",
    "posicion", "tipo_contrato_id", "tipo_contrato_codigo", "tipo_contrato", "clase",
    "clase_nombre", "situacion_id", "situacion_codigo", "situacion",
    "fecha_ultimo_cambio_situacion", "cliente_id", "codigo_cliente", "nombre_cliente",
    "persona_contacto", "departamento_cliente", "referencia_cliente",
    "importe_ejecucion_material", "importe_adjudicado", "importe_iva", "importe_total",
    "importe_inicial", "importe_adjudicado_sie", "importe_iva_sie", "importe_total_sie",
    "iva_diferido", "interes_mora", "interes_mora_descripcion", "formula_revision",
    "revision_precios_fecha_inicial", "revision_precios_formula", "dias_pago",
    "plazo_entrega_medio_pago", "tiene_anualidades",
    "condicion_premio", "condicion_anticipo", "condicion_penalizacion", "condicion_revision",
    "condicion_control_calidad", "condicion_tasas", "porcentaje_control_calidad",
    "porcentaje_tasas", "plazo_inicial", "plazo_ampliaciones",
    "fecha_prevista_licitacion", "fecha_real_licitacion", "fecha_prevista_adjudicacion",
    "fecha_real_adjudicacion", "fecha_prevista_firma", "fecha_real_firma",
    "fecha_prevista_fin_contrato", "fecha_real_fin_contrato", "fecha_prevista_acta_replanteo",
    "fecha_real_acta_replanteo", "fecha_prevista_inicio_obra", "fecha_real_inicio_obra",
    "fecha_prevista_fin_obra", "fecha_real_fin_obra", "fecha_provisional_solicitud",
    "fecha_provisional_recepcion", "fecha_provisional_liquidacion",
    "fecha_provisional_aprobacion", "fecha_definitiva_solicitud", "fecha_definitiva_recepcion",
    "fecha_definitiva_liquidacion", "fecha_definitiva_aprobacion", "fecha_inicio_plazos",
    "fecha_fin_garantia", "fecha_devolucion_retencion", "fecha_aprobacion_tecnica",
    "fecha_aprobacion_economica",
    "texto_financiacion_promotor", "texto_garantias_promotor", "texto_garantia_empresa",
    "texto_seguros", "texto_observaciones", "comentario",
    "num_partidas", "num_capitulos", "num_expedientes", "num_certificaciones", "num_facturas",
)

#: Las cinco pestañas: tabla publicada -> (tabla de raw, clave, columnas que R7-R9 exigen).
HIJAS = {
    "contrato_situaciones": ("obrctrsit", "contrato_situacion_id", (
        "contrato_id", "fecha", "situacion_id", "situacion", "es_master", "numero_master",
        "importe_adjudicado", "importe_iva", "importe_total", "importe_adjudicado_sie",
        "importe_iva_sie", "importe_total_sie")),
    "contrato_expedientes": ("obrctrexp", "expediente_id", (
        "contrato_id", "tipo_expediente_id", "tipo_expediente", "situacion_id", "situacion",
        "importe_total", "referencia_cliente", "fecha_prevista_envio", "fecha_real_envio",
        "fecha_denegacion", "fecha_firma_contrato")),
    "expediente_situaciones": ("obrctrexpsit", "expediente_situacion_id", (
        "expediente_id", "fecha", "situacion_id", "situacion", "importe_cambio")),
    "contrato_anualidades": ("obrctranu", "anualidad_id", (
        "contrato_id", "anio", "importe_adjudicado", "importe_ampliado", "importe_certificado")),
    "contrato_prorrogas": ("obrctrpro", "prorroga_id", (
        "contrato_id", "fecha_acta", "duracion_meses", "tipo_prorroga_id", "tipo_prorroga")),
}

#: Las columnas de `raw.obrctr` que viven en tesoreria (R2): cobro, retención,
#: plazos de retención y garantía, inicio de garantía, coeficientes e IVA (y el
#: bloque de cobro, `cob*`, que es de la forma de cobro).
PROHIBIDAS_R2 = (
    "pagide", "retide", "coegar", "plaret", "plagar", "fecinigar", "coestr", "coeind",
    "coegen", "coeben", "coebaj", "coeact", "coe1", "coe2", "coe3", "coe4", "ivaide",
    "cobporret", "cobfecret", "cobfecret2", "cobfecpor1", "cobfecpor2", "cobmeses",
)


def _create_as(ruta: Path, tabla: str) -> str:
    """El cuerpo de `CREATE TABLE <tabla> AS ...;` (sin comentarios)."""
    texto = _ejecutable(ruta)
    m = re.search(rf"CREATE TABLE {re.escape(tabla)} AS (.*?);", texto)
    assert m, f"falta CREATE TABLE {tabla} AS en {ruta.name}"
    return m.group(1)


def test_f099_r1_contratos_columnas_en_orden() -> None:
    cuerpo = _create_as(RUTA_06E, "ventas.contratos")
    select = cuerpo[cuerpo.rindex(") SELECT ") + 2:]
    columnas = re.findall(r"\bAS (\w+)(?=,| FROM )", select.split(" FROM raw.obrctr o")[0] + " FROM ")
    assert tuple(columnas) == COLUMNAS_CONTRATOS


def test_f099_r1_una_fila_por_obrctr_sin_filtro_y_con_su_clave() -> None:
    cuerpo = _create_as(RUTA_06E, "ventas.contratos")
    final = cuerpo[cuerpo.rindex("FROM raw.obrctr o"):]
    assert " WHERE " not in final, "sin filtro (R1)"
    assert " JOIN " in final and " INNER JOIN " not in final
    for join in re.findall(r"(\w*) ?JOIN", final):
        assert join == "LEFT", "todas las uniones son LEFT: ninguna quita filas"
    assert "ALTER TABLE ventas.contratos ADD PRIMARY KEY (contrato_id);" in _ejecutable(RUTA_06E)


def test_f099_r1_los_recuentos_se_agregan_antes_de_unir() -> None:
    cuerpo = _create_as(RUTA_06E, "ventas.contratos")
    for fuente in ("raw.obrparpar", "raw.obrctrexp", "raw.cer", "raw.dvf"):
        assert re.search(rf"FROM {re.escape(fuente)} \w+ WHERE COALESCE\(\w+\.ctride, 0\) <> 0 GROUP BY \w+\.ctride", cuerpo), fuente
    assert "count(*) FILTER (WHERE pp.tip = 1) AS num_partidas" in cuerpo
    assert "count(*) FILTER (WHERE pp.tip = 0) AS num_capitulos" in cuerpo


def test_f099_r1_d8_el_comentario_es_tex_de_obrctr() -> None:
    assert "NULLIF(BTRIM(o.tex), '') AS comentario" in _create_as(RUTA_06E, "ventas.contratos")


def test_f099_r2_ninguna_columna_de_lo_pactado() -> None:
    texto = _ejecutable(RUTA_06E)
    for col in PROHIBIDAS_R2:
        assert not re.search(rf"\b\w+\.{col}\b", texto), f"06e lee obrctr.{col}: vive en tesoreria (R2)"


def test_f099_r4_el_cliente_de_ventas_clientes_nunca_de_raw_cli() -> None:
    texto = _ejecutable(RUTA_06E)
    assert "raw.cli " not in texto and "raw.cli)" not in texto
    cuerpo = _create_as(RUTA_06E, "ventas.contratos")
    assert "LEFT JOIN ventas.clientes vc ON vc.cliente_id = NULLIF(o.cliide, 0)" in cuerpo
    for exp, col in (("vc.cliente_id", "cliente_id"), ("vc.codigo_cliente", "codigo_cliente"),
                     ("vc.nombre", "nombre_cliente")):
        assert f"{exp} AS {col}" in cuerpo


def test_f099_r5_fechas_con_fn_fecha_e_importes_sin_round() -> None:
    texto = _ejecutable(RUTA_06E)
    assert "ROUND(" not in texto.upper()
    cuerpo = _create_as(RUTA_06E, "ventas.contratos")
    for col in COLUMNAS_CONTRATOS:
        if col.startswith("fecha_") or col == "revision_precios_fecha_inicial":
            assert re.search(rf"ventas\.fn_fecha\(o\.\w+\) AS {col}\b", cuerpo), col
        if col.startswith("importe_"):
            assert re.search(rf"COALESCE\(o\.\w+, 0\)::NUMERIC\(18, 2\) AS {col}\b", cuerpo), col


def test_f099_r5_la_clase_en_codigo_y_su_literal_del_dominio() -> None:
    from etl_sigrid.domain.contratos_venta import CLASES_CONTRATO

    cuerpo = _create_as(RUTA_06E, "ventas.contratos")
    assert "o.cla AS clase" in cuerpo
    if not CLASES_CONTRATO:
        assert "NULL::TEXT AS clase_nombre" in cuerpo, "sin confirmar, el literal es NULL (R5)"
    else:  # pragma: no cover - el día que el humano las confirme
        for cla, nombre in CLASES_CONTRATO.items():
            assert f"WHEN {cla} THEN '{nombre}'" in cuerpo


def test_f099_r6_sin_estado_de_documento_procesos_ni_memo() -> None:
    texto = _ejecutable(RUTA_06E)
    assert "raw.rac" not in texto
    assert "raw.conest" not in texto
    for alias in re.findall(r"raw\.con (\w+)", texto):
        assert f"{alias}.tex" not in texto, f"06e lee el memo (con.tex) por {alias} (R6)"
        assert f"{alias}.est" not in texto, f"06e lee el estado (con.est) por {alias} (R6)"


@pytest.mark.parametrize("tabla", list(HIJAS))
def test_f099_r7_r9_cada_pestana_una_fila_por_su_raw(tabla: str) -> None:
    origen, clave, columnas = HIJAS[tabla]
    cuerpo = _create_as(RUTA_06E, f"ventas.{tabla}")
    assert re.search(rf"FROM raw\.{origen} \w+( LEFT JOIN|$)", cuerpo), origen
    assert " WHERE " not in cuerpo and " INNER JOIN " not in cuerpo
    for join in re.findall(r"(\w*) ?JOIN", cuerpo):
        assert join == "LEFT"
    publicados = re.findall(r"\bAS (\w+)(?=,| FROM )", cuerpo)
    assert publicados[0] == clave
    for col in columnas:
        assert col in publicados, f"ventas.{tabla} no publica {col}"
    assert f"ALTER TABLE ventas.{tabla} ADD PRIMARY KEY ({clave});" in _ejecutable(RUTA_06E)


def test_f099_r8_r9_cada_pestana_con_su_catalogo() -> None:
    texto = _ejecutable(RUTA_06E)
    for catalogo in ("raw.auxobrcon", "raw.auxobrcts", "raw.auxobrexp", "raw.auxobrctp"):
        assert f"LEFT JOIN {catalogo} " in texto, catalogo


def test_f099_r9_las_gestiones_no_se_leen() -> None:
    texto = _ejecutable(RUTA_06E)
    assert "obrctrges" not in texto
    assert "obrctrrevpre" not in texto


def test_f099_06e_tira_antes_de_crear_y_con_cascade() -> None:
    texto = _ejecutable(RUTA_06E)
    for tabla in ("contratos", *HIJAS):
        drop = f"DROP TABLE IF EXISTS ventas.{tabla} CASCADE;"
        assert drop in texto, tabla
        assert texto.index(drop) < texto.index(f"CREATE TABLE ventas.{tabla} AS")
    assert "ventas_restringida" not in texto, "nada nuevo a ventas_restringida (D2)"


# ===========================================================================
# R11-R14 · 06f_partida_contrato.sql: las «líneas» del contrato
# ===========================================================================

RUTA_06F = DIR_VENTAS / "06f_partida_contrato.sql"

COLUMNAS_PARTIDA_CONTRATO = (
    "partida_id", "obra_id", "codigo_obra", "codigo_partida", "es_capitulo", "contrato_id",
    "codigo_contrato", "contrato_capitulo_id", "codigo_contrato_capitulo", "expediente_id",
    "expediente_centinela", "coeficiente_certificacion",
)

COLUMNAS_VENTA_CONTRATO = (
    "obra_id", "codigo_obra", "contrato_id", "codigo_contrato", "ambito_id", "fase_num",
    "num_partidas", "importe", "importe_oficial", "importe_con_coeficiente_contrato",
    "diferencia_oficial",
)


def test_f099_r11_la_guarda_de_entrada_antes_de_tirar_nada() -> None:
    texto = _ejecutable(RUTA_06F)
    i_guarda = texto.index("RAISE EXCEPTION 'F-099")
    i_drop = texto.index("DROP ")
    assert i_guarda < i_drop
    cabeza = texto[:i_drop]
    for objeto in ("stg.partidas", "stg.presupuesto", "raw.obrparpar", "raw.obrctr"):
        assert f"'{objeto}'" in cabeza, objeto
    assert "to_regprocedure('tesoreria.fn_coeficientes(text)')" in cabeza


def test_f099_r11_una_fila_por_fila_de_stg_partidas() -> None:
    cuerpo = _create_as(RUTA_06F, "ventas.partida_contrato")
    assert "FROM _pc_base b" in cuerpo
    texto = _ejecutable(RUTA_06F)
    base = texto[texto.index("CREATE TEMP TABLE _pc_base"):texto.index("ANALYZE _pc_base;")]
    assert "FROM stg.partidas p LEFT JOIN raw.obrparpar op ON op.ide = p.partida_id" in base
    assert " WHERE " not in base, "todas las partidas y capítulos (R11)"
    assert "ALTER TABLE ventas.partida_contrato ADD PRIMARY KEY (partida_id);" in texto
    publicados = re.findall(r"\bAS (\w+)(?=,| FROM )", cuerpo)
    assert tuple(publicados) == COLUMNAS_PARTIDA_CONTRATO


def test_f099_r11_el_contrato_es_el_propio_sin_herencia() -> None:
    texto = _ejecutable(RUTA_06F)
    assert "NULLIF(op.ctride, 0) AS contrato_id" in texto
    cuerpo = _create_as(RUTA_06F, "ventas.partida_contrato")
    assert "b.contrato_id AS contrato_id" in cuerpo
    assert "COALESCE(b.contrato_id" not in cuerpo, "D11 de F-160: sin herencia del capítulo"
    assert "cc.contrato_capitulo_id AS contrato_capitulo_id" in cuerpo


def test_f099_r11_el_coeficiente_una_vez_por_contrato_con_la_funcion_de_f160() -> None:
    texto = _ejecutable(RUTA_06F)
    assert texto.count("ventas.fn_coeficiente_certificacion(") == 1
    assert "ventas.fn_coeficiente_certificacion(o.coestr)::NUMERIC(12, 6) AS coeficiente_certificacion FROM raw.obrctr o" in texto
    assert "tesoreria.fn_coeficientes(" not in texto.replace("to_regprocedure('tesoreria.fn_coeficientes(text)')", "")


def test_f099_r12_el_centinela_va_aparte() -> None:
    from etl_sigrid.domain.contratos_venta import CENTINELAS_EXPEDIENTE

    texto = _ejecutable(RUTA_06F)
    assert "CASE WHEN op.expide > 0 THEN op.expide END AS expediente_id" in texto
    assert "CASE WHEN op.expide < 0 THEN op.expide END AS expediente_centinela" in texto
    assert all(c < 0 for c in CENTINELAS_EXPEDIENTE), "los centinelas medidos caen en `< 0`"


def test_f099_r13_el_recursivo_con_visitados_y_el_tope_del_dominio() -> None:
    from etl_sigrid.domain.contratos_venta import PROFUNDIDAD_MAXIMA

    texto = _ejecutable(RUTA_06F)
    rec = texto[texto.index("WITH RECURSIVE sube"):texto.index("ANALYZE _pc_capitulo;")]
    assert "ARRAY[b.partida_id]" in rec, "arranca con la propia partida como visitada"
    assert "c.contrato_id IS NULL" in rec, "sube solo mientras no encuentra contrato"
    assert "NOT (c.capitulo_padre_id = ANY (s.visitados || s.actual))" in rec, "corta ciclos"
    assert f"s.nivel < {PROFUNDIDAD_MAXIMA}" in rec, "el tope del dominio"
    assert f"s.nivel <= {PROFUNDIDAD_MAXIMA}" in rec
    assert "NOT (s.actual = ANY (s.visitados))" in rec


def test_f099_r14_la_vista_por_obra_contrato_ambito_y_fase() -> None:
    texto = _ejecutable(RUTA_06F)
    m = re.search(r"CREATE VIEW ventas\.v_venta_contrato AS (SELECT .*?);", texto)
    assert m, "falta la vista"
    vista = m.group(1)
    publicados = re.findall(r"\bAS (\w+)(?=,| FROM )", vista)
    assert tuple(publicados) == COLUMNAS_VENTA_CONTRATO
    assert "FROM stg.presupuesto p LEFT JOIN ventas.partida_contrato pc ON pc.partida_id = p.partida_id" in vista
    assert "GROUP BY p.obra_id, ob.cod, pc.contrato_id, k.cod, p.ambito_id, p.fase_num" in vista
    # Hallazgo 2 de la review: el codigo, limpio como en contratos y partida_contrato
    assert "NULLIF(BTRIM(k.cod), '') AS codigo_contrato" in vista
    assert "k.cod AS codigo_contrato" not in vista
    # el coeficiente se aplica y se redondea POR PARTIDA, antes de sumar (criterio F-160)
    assert "SUM((p.importe * pc.coeficiente_certificacion)::NUMERIC(18, 2))" in vista
    assert "ROUND(" not in vista.upper()
    # sin contrato: su fila, con contrato_id NULL (el LEFT JOIN no la quita)
    assert " WHERE " not in vista


def test_f099_r14_las_columnas_no_se_suman_entre_si() -> None:
    """`importe` y `importe_oficial` van separadas (R-VENTA-COEFICIENTES): ninguna
    expresión las suma; la única resta es la diferencia, con su nombre."""
    texto = _ejecutable(RUTA_06F)
    vista = re.search(r"CREATE VIEW ventas\.v_venta_contrato AS (SELECT .*?);", texto).group(1)
    assert "SUM(p.importe) + " not in vista and "+ SUM(p.importe_oficial)" not in vista
    assert vista.count(" - ") == 1


def test_f099_06f_tira_antes_de_crear() -> None:
    texto = _ejecutable(RUTA_06F)
    assert texto.index("DROP VIEW IF EXISTS ventas.v_venta_contrato CASCADE;") < texto.index("CREATE VIEW ventas.v_venta_contrato")
    assert texto.index("DROP TABLE IF EXISTS ventas.partida_contrato CASCADE;") < texto.index("CREATE TABLE ventas.partida_contrato AS")
    assert "sql/stg" not in texto and "stg.partidas ADD" not in texto, "D3: stg no cambia"


# ===========================================================================
# R16-R19 · 06g_documento_adjuntos.sql: el contrato firmado y sus adendas
# ===========================================================================

RUTA_06G = DIR_VENTAS / "06g_documento_adjuntos.sql"
RUTA_COMPRAS_ADJ = DIR_SQL / "compras" / "14_documento_adjuntos.sql"

#: Las de `compras.documento_adjuntos` (F-090 R12), en su orden: contrato con
#: `abrir_adjunto` de `mcp-bbdd` (F-145 y su F-040).
COLUMNAS_COMPRAS = (
    "adjunto_id", "documento_id", "tipo_documento_codigo", "familia",
    "codigo_documento", "comparativo_id", "grafico_id", "cod_repositorio",
    "empresa_repositorio", "nombre_fichero", "extension", "clase_fichero",
    "descripcion", "fecha_alta", "subido_por", "posicion",
)
COLUMNAS_VENTA_ADJ = ("clase_grafico", "tipo_documento_venta", "contrato_firmado",
                      "obra_id", "codigo_obra", "contrato_id")


def _bloque(texto: str, inicio: str, fin: str) -> str:
    i = texto.index(inicio)
    return texto[i:texto.index(fin, i) + len(fin)]


def _final_06g() -> str:
    cuerpo = _create_as(RUTA_06G, "ventas.documento_adjuntos")
    return cuerpo[cuerpo.rindex(") SELECT ") + 2:]


def test_f099_r17_las_columnas_de_compras_y_las_seis_al_final() -> None:
    publicados = re.findall(r"\bAS (\w+)(?=,| FROM )", _final_06g())
    assert tuple(publicados) == COLUMNAS_COMPRAS + COLUMNAS_VENTA_ADJ


def test_f099_r17_la_extension_y_la_clase_son_las_de_compras() -> None:
    compras = _ejecutable(RUTA_COMPRAS_ADJ)
    ventas = _ejecutable(RUTA_06G)
    ext = "lower(substring(btrim(g.nom) from '\\.([^.\\s]+)$')) AS extension"
    assert ext in compras and ext in ventas
    clase_c = _bloque(compras, "CASE WHEN b.extension IS NULL", "END::TEXT AS clase_fichero")
    clase_v = _bloque(ventas, "CASE WHEN b.extension IS NULL", "END::TEXT AS clase_fichero")
    assert clase_c == clase_v


def test_f099_r17_empresa_repositorio_entera_y_los_tipos_de_compras() -> None:
    from etl_sigrid.domain.contratos_venta import FAMILIA_OBRA

    texto = _ejecutable(RUTA_06G)
    assert "g.emp AS empresa_repositorio" in texto, "ENTERA, tal cual (F-145)"
    assert f"'{FAMILIA_OBRA}'::TEXT AS familia" in texto
    assert "NULL::INTEGER AS comparativo_id" in texto
    assert "ventas.fn_fecha(g.fec) AS fecha_alta" in texto


def test_f099_r16_r17_la_obra_y_la_clase_dg_del_dominio() -> None:
    from etl_sigrid.domain.contratos_venta import CLASE_GRAFICO_CONTRATO, TIPO_OBRA

    texto = _ejecutable(RUTA_06G)
    base = _create_as(RUTA_06G, "ventas.documento_adjuntos")
    assert f"JOIN raw.con c ON c.ide = r.con AND c.tip = {TIPO_OBRA}" in base
    assert "JOIN raw.gra g ON g.ide = r.gra" in base and "LEFT JOIN raw.gra" not in base
    assert f"JOIN raw.auxgra a ON a.ide = g.gratipide AND btrim(a.cod) = '{CLASE_GRAFICO_CONTRATO}'" in base
    # la guarda de huérfanos mira los enlaces de la obra, antes de tirar nada
    guarda = texto[:texto.index("DROP TABLE")]
    assert f"c.tip = {TIPO_OBRA}" in guarda and "v_total * 0.01" in guarda
    assert "RAISE EXCEPTION 'F-099" in guarda


def test_f099_r18_el_tipo_y_el_firmado_con_los_literales_del_dominio() -> None:
    from etl_sigrid.domain.contratos_venta import MARCA_ADENDA, PREFIJO_CONTRATO, PREFIJO_FIRMADO

    texto = _ejecutable(RUTA_06G)
    assert (f"CASE WHEN strpos(upper(btrim(g.res)), '{MARCA_ADENDA}') > 0 THEN 'ADENDA' "
            f"WHEN starts_with(upper(btrim(g.res)), '{PREFIJO_CONTRATO}') THEN 'CONTRATO' "
            "END AS tipo_documento_venta") in texto
    assert (f"COALESCE(starts_with(upper(btrim(g.res)), '{PREFIJO_FIRMADO}'), FALSE) "
            "AS contrato_firmado") in texto
    assert "WHERE b.tipo_documento_venta IS NOT NULL" in _final_06g(), "lo demás no entra (R18)"


def test_f099_r19_a_la_obra_y_al_contrato_solo_si_es_unico() -> None:
    final = _final_06g()
    assert "b.documento_id AS obra_id" in final or "b.obra_id AS obra_id" in final
    base = _create_as(RUTA_06G, "ventas.documento_adjuntos")
    assert re.search(r"LEFT JOIN \( SELECT o\.obride, min\(o\.ide\) AS contrato_id FROM raw\.obrctr o "
                     r"WHERE COALESCE\(o\.obride, 0\) <> 0 GROUP BY o\.obride HAVING count\(\*\) = 1 \) u "
                     r"ON u\.obride = r\.con", base)


def test_f099_r17_compras_no_cambia() -> None:
    compras = _ejecutable(RUTA_COMPRAS_ADJ)
    assert "c.tip IN (12, 14, 15, 44, 46)" in compras
    assert " 42" not in compras


def test_f099_06g_tira_antes_de_crear_y_lleva_su_clave() -> None:
    texto = _ejecutable(RUTA_06G)
    assert texto.index("DROP TABLE IF EXISTS ventas.documento_adjuntos CASCADE;") < \
        texto.index("CREATE TABLE ventas.documento_adjuntos AS")
    assert "ALTER TABLE ventas.documento_adjuntos ADD PRIMARY KEY (adjunto_id);" in texto
    assert "ruesma_rep" not in texto.lower() or "binario" in _sql(RUTA_06G).lower()


# ===========================================================================
# R15 · contrato_nombre de facturas y certificaciones, del CONTRATO (obrctr)
# ===========================================================================

RUTA_02 = DIR_VENTAS / "02_facturas.sql"
RUTA_03 = DIR_VENTAS / "03_certificaciones.sql"


def test_f099_r15_facturas_el_nombre_de_obrctr() -> None:
    texto = _ejecutable(RUTA_02)
    assert "LEFT JOIN raw.obrctr kc ON kc.ide = NULLIF(f.ctride, 0)" in texto
    assert "LEFT JOIN raw.con kc" not in texto, "el contrato no es un con: daba NULL"
    assert "kc.res AS contrato_nombre" in texto


def test_f099_r15_certificaciones_el_nombre_de_obrctr() -> None:
    texto = _ejecutable(RUTA_03)
    assert "LEFT JOIN raw.obrctr oc ON oc.ide = NULLIF(k.ctride, 0)" in texto
    assert "oc.res AS contrato_nombre" in texto
    assert "raw.con kc" not in texto and "kc." not in texto


def test_f099_r15_mismo_nombre_y_posicion() -> None:
    """La columna no cambia de sitio: `ventas.facturas` y `certificaciones` siguen igual (F-040)."""
    for ruta, anterior in ((RUTA_02, "AS contrato_id"), (RUTA_03, "AS contrato_id")):
        texto = _ejecutable(ruta)
        i = texto.index(anterior)
        assert texto.index("AS contrato_nombre") > i
        assert texto[i:texto.index("AS contrato_nombre")].count(" AS ") == 0


# ===========================================================================
# R10 · la guarda de entrada; R20 · los recuentos de 07_guardas.sql
# ===========================================================================

RUTA_GUARDA_ENTRADA = DIR_VENTAS / "00_guarda_entrada.sql"
RUTA_GUARDAS = DIR_VENTAS / "07_guardas.sql"

#: Las tablas de `raw` que lee F-099 (`06e`-`06g`, `02` y `03`).
RAW_F099 = ("raw.obrctr", "raw.obrctrsit", "raw.obrctrexp", "raw.obrctrexpsit",
            "raw.obrctranu", "raw.obrctrpro", "raw.auxobrcon", "raw.auxobrcts",
            "raw.auxobrexp", "raw.auxobrctp", "raw.obrparpar", "raw.rcg", "raw.gra",
            "raw.auxgra")

#: (objeto publicado, su origen): el mismo número de filas (R20).
RECUENTOS_R20 = (
    ("ventas.contratos", "raw.obrctr"),
    ("ventas.contrato_situaciones", "raw.obrctrsit"),
    ("ventas.contrato_expedientes", "raw.obrctrexp"),
    ("ventas.expediente_situaciones", "raw.obrctrexpsit"),
    ("ventas.contrato_anualidades", "raw.obrctranu"),
    ("ventas.contrato_prorrogas", "raw.obrctrpro"),
    ("ventas.partida_contrato", "stg.partidas"),
)


def _bloque_f099(ruta: Path) -> str:
    texto = _ejecutable(ruta)
    i = texto.index("F-099")
    inicio = texto.rindex("DO $$", 0, i)
    return texto[inicio:texto.index("END $$;", i) + len("END $$;")]


def test_f099_r10_la_guarda_de_entrada_nombra_cada_tabla() -> None:
    bloque = _bloque_f099(RUTA_GUARDA_ENTRADA)
    for tabla in RAW_F099:
        assert f"CASE WHEN to_regclass('{tabla}') IS NULL THEN '{tabla}' END" in bloque, tabla
    assert "RAISE EXCEPTION 'F-099 R10: falta %" in bloque


def test_f099_r10_la_de_f169_sigue_y_no_se_tira_nada() -> None:
    texto = _ejecutable(RUTA_GUARDA_ENTRADA)
    assert "F-169 R31" in texto
    for prohibido in ("DROP ", "CREATE TABLE", "TRUNCATE"):
        assert prohibido not in texto


def test_f099_r20_los_recuentos_frente_a_su_origen() -> None:
    bloque = _bloque_f099(RUTA_GUARDAS)
    assert "IF to_regclass('ventas.contratos') IS NULL THEN RETURN; END IF;" in bloque
    for publicado, origen in RECUENTOS_R20:
        assert (f"v_publicadas := (SELECT count(*) FROM {publicado}); "
                f"v_origen := (SELECT count(*) FROM {origen});") in bloque, publicado
        assert f"RAISE EXCEPTION 'F-099 R20: {publicado} tiene % filas y {origen} %'" in bloque


def test_f099_r20_los_prefijos_prohibidos_no_cambian() -> None:
    from etl_sigrid.domain.ventas import PREFIJOS_PROHIBIDOS_EN_VENTAS

    assert PREFIJOS_PROHIBIDOS_EN_VENTAS == ("direccion", "telefono", "correo", "cif_cabecera",
                                             "nombre_cabecera")


# ===========================================================================
# Los sub-pasos de build_ventas
# ===========================================================================

def test_f099_sub_pasos_tras_06d_y_antes_de_la_guarda() -> None:
    from etl_sigrid.application.steps.build_ventas_step import SUB_PASOS

    ficheros = [s.sql_file for s in SUB_PASOS]
    i = ficheros.index("06d_conciliacion_retencion.sql")
    assert ficheros[i + 1:] == ["06e_contratos.sql", "06f_partida_contrato.sql",
                                "06g_documento_adjuntos.sql", "07_guardas.sql"]
    contados = {s.sql_file: (s.target_schema, s.target_table) for s in SUB_PASOS}
    assert contados["06e_contratos.sql"] == ("ventas", "contratos")
    assert contados["06f_partida_contrato.sql"] == ("ventas", "partida_contrato")
    assert contados["06g_documento_adjuntos.sql"] == ("ventas", "documento_adjuntos")
    for fichero in ficheros:
        assert (DIR_VENTAS / fichero).exists(), fichero
