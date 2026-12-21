# tests/test_f150_sql.py
"""
F-150 · El SQL de la receta en `sql/tesoreria/` (R8, R10-R14, R18-R21, R23, R27).

Se lee el SQL como texto: ni red ni BBDD. El SQL no llama al dominio, pero
lleva sus mismos literales (patrón de F-135 y F-140) y aquí se comparan: la
gramática de `coestr`, el suelo 0 del hueco y el motivo de H12.

F-175 (D1, D5) retira el coeficiente de la venta: fuera los tests de las
fuentes del coeficiente, los ámbitos 9 y 11, el orden del `COALESCE`, la guarda
D6, el reparto con coeficientes y la media de la obra (cada uno, con su motivo,
donde estaba). Lo nuevo de F-175, en `tests/test_f175_sql.py`.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

from etl_sigrid.domain import proyeccion_caja as dom

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESORERIA = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql" / "tesoreria"
RUTA_SETUP = DIR_TESORERIA / "00_setup.sql"
RUTA_CLIENTE = DIR_TESORERIA / "06_condiciones_contrato_cliente.sql"
RUTA_DEVENGO = DIR_TESORERIA / "07_devengo_pendiente.sql"
RUTA_HIPOTESIS_OBRA = DIR_TESORERIA / "08_hipotesis_caja_obra.sql"

#: Las columnas que F-150 añade a cada tabla, en su orden (design.md §5, R8-R23).
#: F-175 (D1, D5) retira las de la venta con coeficientes (`coeficiente_contrato`,
#: `coeficiente_venta`, `fuente_coeficiente`, `coeficiente_master`,
#: `pendiente_con_coeficientes`, `importe_pendiente_con_coeficientes`,
#: `venta_real_origen_con_coeficientes`, `venta_real_media_obra`) y añade las de
#: la retención por mecanismo al final: van aquí porque el orden se mide entero.
COLUMNAS_NUEVAS: dict[str, tuple[str, ...]] = {
    "tesoreria.condiciones_contrato_cliente": (
        "coeficientes_texto", "coeficientes_reconocidos", "coeficiente_gg", "coeficiente_bi",
        "coeficiente_otros", "coeficiente_baja", "retencion_coestr",
        "iva_id", "iva_porcentaje",
        # F-175 (R10)
        "retencion_mecanismo",
        # F-099 (R3)
        "coeficiente_costes_indirectos", "retencion_codigo",
    ),
    "tesoreria.devengo_pendiente_partida": (
        "contrato_cliente_id", "iva_porcentaje", "fuente_iva", "retencion_porcentaje",
        "fuente_retencion",
        # N16 (31-10): el personal de la partida, solo en COSTE.
        "cuota_personal", "pendiente_personal", "fuente_personal",
        # F-175 (R11)
        "retencion_mecanismo",
    ),
    "tesoreria.devengo_pendiente_obra_mes": (
        "importe_iva_contrato",
        "base_sin_iva_contrato", "importe_retencion_contrato", "base_sin_retencion_contrato",
        # N16 (31-10): el personal del mes, solo en COSTE.
        "importe_pendiente_personal",
        # N18 (31-10): sus dos tramos, solo en COSTE.
        "importe_personal_neto", "importe_personal_irpf_ss",
        # F-175 (R11)
        "importe_retencion_descuento",
    ),
    "tesoreria.devengo_corte_obra": (
        "facturado_origen",
        "venta_pendiente_facturar", "facturado_por_delante", "iva_pendiente_facturar_contrato",
        "base_pendiente_facturar_sin_iva_contrato", "retencion_pendiente_facturar_contrato",
        "base_pendiente_facturar_sin_retencion_contrato",
        # N12 (29-10): la parte de coste proporcional de la cartera, solo en COSTE.
        "cartera_viva_coste_proporcional", "cartera_emitida_tras_cierre_coste_proporcional",
        # N16 (31-10): el personal pendiente de la obra; N17: lo que va por contrato.
        "pendiente_personal", "pendiente_enlazado_contrato",
        # N18 (31-10): la parte IRPF + SS del personal pendiente.
        "pendiente_personal_irpf_ss",
        # F-175 (R7, R8)
        "retencion_descuento_facturada", "retencion_pendiente_facturar_descuento",
    ),
    "tesoreria.hipotesis_caja": ("paso_receta",),
}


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
    return re.sub(r"\s+", " ", _sin_comentarios(_sql(ruta)))


def _sin_comment_on(ruta: Path) -> str:
    return re.sub(r"COMMENT ON .*?';", "", _ejecutable(ruta))


def _cuerpo_funcion(nombre: str) -> str:
    m = re.search(
        rf"CREATE OR REPLACE FUNCTION {re.escape(nombre)}\(.*?\$\$(.*?)\$\$;",
        _sql(RUTA_SETUP), re.S,
    )
    assert m, f"no encuentro {nombre}"
    return re.sub(r"\s+", " ", m.group(1))


def _alters(tabla: str) -> list[str]:
    return re.findall(
        rf"ALTER TABLE {re.escape(tabla)} ADD COLUMN IF NOT EXISTS (\w+) ", _ejecutable(RUTA_SETUP)
    )


# ===========================================================================
# setup · las funciones de `coestr` (R8): literales = dominio
# ===========================================================================

FUNCIONES = ("tesoreria.fn_coeficientes", "tesoreria.fn_coeficientes_reconocidos")


def test_f150_setup_las_firmas_de_las_funciones() -> None:
    texto = _ejecutable(RUTA_SETUP)
    assert ("CREATE OR REPLACE FUNCTION tesoreria.fn_coeficientes(f TEXT) RETURNS NUMERIC[] "
            "LANGUAGE sql IMMUTABLE") in texto
    assert ("CREATE OR REPLACE FUNCTION tesoreria.fn_coeficientes_reconocidos(f TEXT) "
            "RETURNS BOOLEAN LANGUAGE sql IMMUTABLE") in texto


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_f150_setup_cada_funcion_tiene_comment_con_f150(funcion: str) -> None:
    m = re.search(rf"COMMENT ON FUNCTION {re.escape(funcion)}\(TEXT\) IS '(.*?)';",
                  _ejecutable(RUTA_SETUP))
    assert m, f"{funcion} sin COMMENT"
    assert m.group(1).startswith("F-150.")


def test_f150_r8_setup_fn_coeficientes_parte_por_lineas_y_campos_del_dominio() -> None:
    cuerpo = _cuerpo_funcion("tesoreria.fn_coeficientes")
    assert f"regexp_split_to_array(f, '{dom.SEPARADOR_LINEAS}')" in cuerpo
    assert f"split_part(l.t, '{dom.SEPARADOR_CAMPOS}', 1) AS codigo" in cuerpo
    assert f"btrim(split_part(l.t, '{dom.SEPARADOR_CAMPOS}', 3)) AS valor" in cuerpo
    assert "WHERE btrim(u.t0) <> ''" in cuerpo, "las líneas vacías se ignoran"
    assert f"WHEN valor ~ '{dom.REGEX_PORCENTAJE_COEF}' THEN valor::NUMERIC" in cuerpo


def test_f150_r8_setup_fn_coeficientes_clasifica_con_la_tabla_del_dominio() -> None:
    cuerpo = _cuerpo_funcion("tesoreria.fn_coeficientes")
    pares = dict(re.findall(r"WHEN '(\w+)' THEN '(\w+)'", cuerpo))
    assert pares == dom.CLASE_POR_CODIGO


def test_f150_r8_setup_fn_coeficientes_falla_cerrado_y_suma_por_clase() -> None:
    cuerpo = _cuerpo_funcion("tesoreria.fn_coeficientes")
    assert "WHEN count(*) > 0 AND count(*) = count(clase) AND count(*) = count(v)" in cuerpo
    clases = re.findall(r"sum\(v\) FILTER \(WHERE clase = '(\w+)'\)", cuerpo)
    assert tuple(clases) == dom.CoeficientesContrato._fields[:5], "{gg, bi, otros, baja, retencion}"


def test_f150_r8_setup_reconocidos_es_no_nulo() -> None:
    cuerpo = _cuerpo_funcion("tesoreria.fn_coeficientes_reconocidos")
    assert cuerpo.strip() == "SELECT tesoreria.fn_coeficientes(f) IS NOT NULL;"


# ===========================================================================
# setup · las columnas nuevas, con ALTER idempotente (R8, R11, R14, R19, R20, R23)
# ===========================================================================


@pytest.mark.parametrize("tabla", list(COLUMNAS_NUEVAS))
def test_f150_setup_las_columnas_nuevas_van_con_alter_y_en_orden(tabla: str) -> None:
    assert tuple(_alters(tabla)) == COLUMNAS_NUEVAS[tabla]


def test_f150_setup_sin_drop_ni_grant() -> None:
    """Ningún DROP salvo los de F-175 (R16): la vista de F-040 y las columnas retiradas."""
    texto = _ejecutable(RUTA_SETUP)
    sin_f175 = re.sub(r"ALTER TABLE [\w.]+ DROP COLUMN IF EXISTS \w+;", "", texto)
    sin_f175 = sin_f175.replace("DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra;", "")
    assert "DROP " not in sin_f175.upper()
    assert "GRANT " not in texto.upper() and "REVOKE " not in texto.upper()


def test_f150_setup_los_alter_no_llevan_not_null() -> None:
    """Las tablas tienen filas en Azure: un `ADD COLUMN ... NOT NULL` sin defecto falla."""
    for linea in re.findall(r"ALTER TABLE [^;]*ADD COLUMN[^;]*;", _ejecutable(RUTA_SETUP)):
        assert "NOT NULL" not in linea, linea


# ===========================================================================
# R13 · ninguna columna nueva es de caja
# ===========================================================================


@pytest.mark.parametrize("columna", sorted({c for cs in COLUMNAS_NUEVAS.values() for c in cs}))
def test_f150_r13_ninguna_columna_nueva_es_de_caja(columna: str) -> None:
    assert not dom.es_columna_de_caja(columna), columna


# ===========================================================================
# R27 · la unidad admite PERFIL_MESES
# ===========================================================================


def test_f150_r27_unidad_ensanchada_en_create_y_en_alter() -> None:
    texto = _ejecutable(RUTA_SETUP)
    assert "unidad VARCHAR(20) NOT NULL" in texto
    assert "ALTER TABLE tesoreria.hipotesis_caja ALTER COLUMN unidad TYPE VARCHAR(20);" in texto
    assert max(len(u) for u in dom.UNIDADES) <= 20


# ===========================================================================
# 06 · los coeficientes y el IVA del contrato con el cliente (R8, R18)
# ===========================================================================


def _insert(ruta: Path, tabla: str) -> tuple[list[str], str]:
    compacto = _sin_comment_on(ruta)
    m = re.search(rf"INSERT INTO {re.escape(tabla)} \((.*?)\) (SELECT .*?);", compacto)
    assert m, f"falta el INSERT de {tabla}"
    return [c.strip() for c in m.group(1).split(",")], m.group(2)


def test_f150_r8_06_publica_coestr_tal_cual_y_lo_lee_una_vez() -> None:
    columnas, select = _insert(RUTA_CLIENTE, "tesoreria.condiciones_contrato_cliente")
    nuevas = COLUMNAS_NUEVAS["tesoreria.condiciones_contrato_cliente"]
    assert columnas[-len(nuevas):] == list(nuevas)
    # vacío en Sigrid = NULL publicado: es lo que dice su `nulo_significa` (guardián de F-006)
    assert "NULLIF(o.coestr, '') AS coeficientes_texto" in select
    assert "tesoreria.fn_coeficientes_reconocidos(o.coestr) AS coeficientes_reconocidos" in select
    assert "CROSS JOIN LATERAL (SELECT tesoreria.fn_coeficientes(o.coestr) AS c) AS k" in select
    assert select.count("tesoreria.fn_coeficientes(") == 1, "una sola lectura por contrato"


def test_f150_r8_06_cada_clase_en_su_posicion_del_array() -> None:
    _cols, select = _insert(RUTA_CLIENTE, "tesoreria.condiciones_contrato_cliente")
    for n, columna in enumerate(("coeficiente_gg", "coeficiente_bi", "coeficiente_otros",
                                 "coeficiente_baja", "retencion_coestr"), start=1):
        assert f"k.c[{n}] AS {columna}" in select, columna


def test_f150_r8_06_sin_factor_desde_f175() -> None:
    """F-175 (D5) retira `coeficiente_contrato` y su `factor_coeficientes` (R7/R8 de F-150)."""
    _cols, select = _insert(RUTA_CLIENTE, "tesoreria.condiciones_contrato_cliente")
    assert "coeficiente_contrato" not in select
    assert "COALESCE(k.c[" not in select


def test_f150_r18_06_el_iva_del_catalogo_en_tanto_por_cien() -> None:
    _cols, select = _insert(RUTA_CLIENTE, "tesoreria.condiciones_contrato_cliente")
    assert "NULLIF(o.ivaide, 0) AS iva_id" in select
    assert "ROUND((i.iva * 100)::NUMERIC, 4) AS iva_porcentaje" in select
    assert select.endswith("LEFT JOIN raw.iva i ON i.ide = NULLIF(o.ivaide, 0)")


def test_f150_r8_06_el_comment_dice_coeficientes_e_iva() -> None:
    m = re.search(r"COMMENT ON TABLE tesoreria\.condiciones_contrato_cliente IS '(.*?)';",
                  _ejecutable(RUTA_CLIENTE))
    assert m
    # F-175 (D5): sin factor; ni `coeficiente_contrato` ni la cascada.
    for trozo in ("F-150", "coestr", "IVA", "raw.iva"):
        assert trozo in m.group(1), trozo


def test_f150_r8_06_lee_raw_iva() -> None:
    assert "-- Lee de: raw.obrctr, raw.con, raw.auxcob, raw.auxefc, raw.rec, raw.iva." in _sql(
        RUTA_CLIENTE
    )


# ===========================================================================
# 07 · el coeficiente, el IVA y la retención de cada partida (R10-R14, R19, R20)
# ===========================================================================


def _devengo() -> str:
    return _sin_comment_on(RUTA_DEVENGO)


def _sin_to_regclass(texto: str) -> str:
    return re.sub(r"to_regclass\('[^']*'\)", "", texto)


def test_f150_r10_07_solo_lee_el_plan_de_stg() -> None:
    """F-175 (R3): sin el coeficiente del master, `stg.presupuesto` ya no se lee."""
    texto = _sin_to_regclass(_devengo())
    assert re.findall(r"\bstg\.\w+", texto) == ["stg.plan_mensual"]


@pytest.mark.parametrize("ruta", sorted(DIR_TESORERIA.glob("*.sql")), ids=lambda r: r.name)
def test_f150_r10_ninguna_lectura_de_presupuesto_sin_sus_tres_filtros(ruta: Path) -> None:
    texto = _sin_to_regclass(_sin_comment_on(ruta))
    lecturas = re.findall(r"stg\.presupuesto (\w+) ON (.*?)(?= WHERE | GROUP BY |;)", texto)
    assert texto.count("stg.presupuesto") == len(lecturas), ruta.name
    for alias, condicion in lecturas:
        assert f"{alias}.obra_id = " in condicion
        assert f"{alias}.ambito_id IN (9, 11)" in condicion
        assert f"{alias}.fase_num = " in condicion


# F-175 retira `test_f150_r9_el_coeficiente_del_master_como_el_dominio`: el coeficiente del master (R9 de F-150) ya no existe (D1).


# F-175 retira `test_f150_r9_manda_el_contrato_y_el_orden_del_coalesce_es_el_del_dominio`: sin coeficiente de venta no hay orden de fuentes (R9 de F-150, D1).


def test_f150_r11_el_contrato_solo_si_es_de_la_misma_obra() -> None:
    texto = _devengo()
    assert "LEFT JOIN raw.obrparpar op ON op.ide = pv.partida_id" in texto
    assert (
        "LEFT JOIN tesoreria.condiciones_contrato_cliente k "
        "ON k.contrato_cliente_id = NULLIF(op.ctride, 0) AND k.obra_id = pv.obra_id"
    ) in texto


def test_f150_r11_r19_las_columnas_de_la_partida_solo_en_venta() -> None:
    texto = _devengo()
    assert (
        "LEFT JOIN _dev_contrato c ON c.obra_id = d.obra_id AND c.partida_id = d.partida_id "
        "AND d.concepto = 'VENTA'"
    ) in texto
    # F-175 (R1): sin `pendiente_con_coeficientes`.
    assert "pendiente_con_coeficientes" not in texto
    columnas, _select = _insert(RUTA_DEVENGO, "tesoreria.devengo_pendiente_partida")
    nuevas = COLUMNAS_NUEVAS["tesoreria.devengo_pendiente_partida"]
    assert columnas[-len(nuevas):] == list(nuevas)


def test_f150_r19_fuente_del_iva_y_de_la_retencion() -> None:
    texto = _devengo()
    assert ("CASE WHEN k.iva_porcentaje IS NOT NULL THEN 'CONTRATO' ELSE 'SIN' END "
            "AS fuente_iva") in texto
    assert ("CASE WHEN k.retencion_porcentaje IS NOT NULL THEN 'CONTRATO' ELSE 'SIN' END "
            "AS fuente_retencion") in texto
    assert dom.FUENTES_DATO_CONTRATO == ("CONTRATO", "SIN")


# F-175 retira `test_f150_r12_la_guarda_de_d6_antes_de_vaciar`: la guarda de la partida de venta sin coeficiente (D6 de F-150) se va (R3).


def test_f150_r12_la_guarda_de_entrada_exige_las_fuentes_nuevas() -> None:
    texto = _devengo()
    entrada = texto[texto.index("DO $$"):texto.index("END $$;")]
    # F-175 (R3): sin `stg.presupuesto`.
    for objeto in ("raw.obrparpar", "raw.obr", "raw.dvf",
                   "tesoreria.condiciones_contrato_cliente"):
        assert f"to_regclass('{objeto}') IS NULL" in entrada, objeto


# F-175 retira `test_f150_r14_el_reparto_con_coeficientes_es_el_mismo_reparto`: no hay pendiente con coeficientes que repartir (R14 de F-150, D1).


# F-175 retira `test_f150_r14_el_cociente_del_mes_a_seis_decimales`: sin el cociente `coeficiente_venta` del mes (R14 de F-150, R2).


# F-175 retira `test_f150_r14_la_guarda_de_la_suma_mira_tambien_la_suma_con_coeficientes`: la guarda mira el pendiente y el personal (R3; `test_f175_sql.py`).


def test_f150_r20_iva_y_retencion_de_la_obra_mes_redondeados_al_final() -> None:
    texto = _devengo()
    for dato, fuente in (("iva", "fuente_iva"), ("retencion", "fuente_retencion")):
        # F-175 (R2): sobre el pendiente tal cual, sin coeficiente.
        assert (f"SUM(r.pendiente * r.{dato}_porcentaje) FILTER "
                f"(WHERE r.{fuente} = 'CONTRATO') AS {dato}_bruto") in texto
        assert (f"SUM(r.pendiente) FILTER (WHERE r.{fuente} = 'SIN') "
                f"AS base_sin_{dato}") in texto
        assert (f"CASE WHEN x.concepto = 'VENTA' THEN ROUND(COALESCE(x.{dato}_bruto, 0) / 100, 2) "
                f"END AS importe_{dato}_contrato") in texto
        assert (f"CASE WHEN x.concepto = 'VENTA' THEN COALESCE(x.base_sin_{dato}, 0) END "
                f"AS base_sin_{dato}_contrato") in texto


def test_f150_r14_r20_las_columnas_del_mes_en_orden() -> None:
    columnas, _select = _insert(RUTA_DEVENGO, "tesoreria.devengo_pendiente_obra_mes")
    nuevas = COLUMNAS_NUEVAS["tesoreria.devengo_pendiente_obra_mes"]
    assert columnas[-len(nuevas):] == list(nuevas)


# ===========================================================================
# 07 · el hueco de facturación de H26, NETO POR OBRA (R23, N9)
# ===========================================================================


def test_f150_r23_lo_real_a_origen_hasta_el_cierre_por_partida() -> None:
    texto = _devengo()
    assert (
        "JOIN mart.fact_seguimiento_mensual f ON f.obra_id = v.obra_id AND f.concepto = v.concepto "
        "AND f.tipo_dato = 'REAL' AND f.anio_mes <= v.mes_ultimo_cierre "
        "GROUP BY v.obra_id, v.concepto, f.partida_id"
    ) in texto
    # N16: `_dev_real` cubre los dos conceptos; el hueco y el contrato leen solo la venta.
    assert "SELECT obra_id, partida_id FROM _dev_real WHERE concepto = 'VENTA'" in texto
    # F-175: sin la media de la obra, solo `valorado` lee la venta real.
    assert texto.count("WHERE r.concepto = 'VENTA'") == 1


# F-175 retira `test_f150_r23_la_media_de_la_obra_como_el_dominio`: sin coeficiente no hay media de obra (R22 de F-150, MEDIA_OBRA; D1).


def test_f150_r23_lo_facturado_por_el_centro_de_coste_de_la_obra() -> None:
    texto = _devengo()
    assert "FROM raw.dvf fv JOIN raw.obr ob ON ob.cenide = fv.cenide" in texto
    assert "SUM(fv.totbas::NUMERIC(18, 2)) AS facturado_origen" in texto
    assert "fecdoc" not in texto, "sin corte de fecha (riesgo 6)"


def test_f150_r23_los_importes_de_raw_dvf_se_castean_a_numeric() -> None:
    """Arreglo del despliegue del 29-10: en Azure la ingesta guarda los importes
    de `raw.dvf` (`totbas`, `totiva`, `totdoc`) como `double precision`, y
    `ROUND(double precision, integer)` no existe en PostgreSQL. Todo importe de
    `raw.dvf` se lee con `::NUMERIC(18, 2)`, como `c.totbas` en 05 (F-140)."""
    texto = _devengo()
    cte = texto.split(", facturado AS (", 1)[1].split(", h AS (", 1)[0]
    assert "FROM raw.dvf" in cte
    usos = re.findall(r"fv\.(totbas|totiva|totdoc)(::NUMERIC\(18, 2\))?", cte)
    assert usos, "el CTE facturado debe leer algun importe de raw.dvf"
    sin_cast = [col for col, cast in usos if not cast]
    assert not sin_cast, f"importes de raw.dvf sin ::NUMERIC(18, 2): {sin_cast}"
    usos_fuera = re.findall(r"fv\.(totbas|totiva|totdoc)(?!::NUMERIC\(18, 2\))",
                            texto.replace(cte, ""))
    assert not usos_fuera, f"importes de raw.dvf fuera del CTE sin cast: {usos_fuera}"


def test_f150_r23_el_hueco_neto_por_obra_con_suelo_cero() -> None:
    texto = _devengo()
    # F-175 (R7): la venta tal cual frente a lo facturado comparable.
    assert ("GREATEST(0, h.venta_real_origen - (h.facturado_origen + "
            "h.retencion_descuento_facturada)) AS venta_pendiente_facturar") in texto
    assert ("GREATEST(0, (h.facturado_origen + h.retencion_descuento_facturada) - "
            "h.venta_real_origen) AS facturado_por_delante") in texto
    tramo_dvf = texto.split("FROM raw.dvf", 1)[1].split(";", 1)[0]
    assert "ctride" not in tramo_dvf, "nunca por contrato: solo 4.665 de 15.665 facturas lo llevan"


def test_f150_r23_iva_y_retencion_del_hueco_por_peso_de_contrato() -> None:
    texto = _devengo()
    for dato in ("iva", "retencion"):
        # F-175 (R8): por el peso en la venta real SIN coeficiente.
        assert (f"ROUND(h.venta_pendiente_facturar * h.{dato}_ponderado / 100 / "
                f"NULLIF(h.real_bruto, 0), 2)") in texto
        assert (f"ROUND(h.venta_pendiente_facturar * h.real_sin_{dato} / "
                f"NULLIF(h.real_bruto, 0), 2)") in texto


def test_f150_r23_las_columnas_del_corte_en_orden_y_null_en_coste() -> None:
    columnas, select = _insert(RUTA_DEVENGO, "tesoreria.devengo_corte_obra")
    # 9 del hueco (R23), detrás las 2 de la cartera de CP (N12, R36) y las de N16-N17.
    nuevas = COLUMNAS_NUEVAS["tesoreria.devengo_corte_obra"]
    assert columnas[-len(nuevas):] == list(nuevas)
    assert ("LEFT JOIN _dev_hueco hu ON hu.obra_id = v.obra_id AND v.concepto = 'VENTA'"
            in select)


# F-175 retira `test_f150_r23_la_fuente_media_obra_no_se_escribe_como_fuente_de_partida`: `FUENTE_MEDIA_OBRA` ya no existe en el dominio (R4).


def test_f150_r13_07_sigue_sin_leer_hipotesis() -> None:
    assert "hipotesis" not in _devengo().lower()


# ===========================================================================
# R21 · `08`: H12 SIGRID desde la ficha de la obra (N2, T10)
# ===========================================================================


def _hipotesis_obra() -> str:
    return _sin_comment_on(RUTA_HIPOTESIS_OBRA)


def test_f150_r21_h12_es_codigo_sigrid() -> None:
    """H12 se suma a los códigos que `08` resuelve como SIGRID; H09-H11 siguen
    (y N15 suma H13 detrás: `test_f150_iva_isp.py`)."""
    assert dom.CODIGOS_SIGRID[:4] == ("H09", "H10", "H11", "H12")
    codigos = re.findall(r"'(H[0-9]{2})'::VARCHAR\(3\) AS codigo", _hipotesis_obra())
    assert tuple(codigos) == dom.CODIGOS_SIGRID


def test_f150_r21_h12_sale_de_la_ficha_de_la_obra_por_cien() -> None:
    texto = _hipotesis_obra()
    rama = texto[texto.index("'H12'::VARCHAR(3) AS codigo"):]
    rama = rama[: rama.index("'H13'::VARCHAR(3) AS codigo")]
    assert "FROM raw.obr ob JOIN raw.iva i ON i.ide = NULLIF(ob.ivaide, 0)" in rama
    assert "to_jsonb(ROUND((i.iva * 100)::NUMERIC, 4)) AS valor" in rama
    assert f"'{dom.MOTIVO_H12_FICHA}' AS motivo" in rama
    assert "SELECT ob.ide AS obra_id, 'H12'::VARCHAR(3) AS codigo" in texto
    assert "condiciones_contrato_cliente" not in rama, "la ficha, no los contratos (N2)"


def test_f150_r21_el_orden_y_h10_no_cambian() -> None:
    texto = _hipotesis_obra()
    assert ("CASE WHEN m.valor IS NOT NULL THEN m.valor WHEN s.valor IS NOT NULL THEN s.valor "
            "ELSE h.valor_defecto END AS valor") in texto
    assert "k.retencion_porcentaje AS valor" in texto, "H10: la regla de F-140 (N3)"
    assert texto.count("FROM tesoreria.condiciones_contrato_cliente k") == 3


def test_f150_r21_el_comment_dice_cuantas_y_h12() -> None:
    comment = _sql(RUTA_HIPOTESIS_OBRA)
    comment = comment[comment.index("COMMENT ON TABLE tesoreria.hipotesis_caja_obra"):]
    assert f"las {_n_hipotesis()} hipotesis" in comment
    assert "H12" in comment and "ficha de la obra" in comment


def _n_hipotesis() -> int:
    """Cuantas hipotesis tiene el catalogo: los textos dicen ESA cifra (N14 y N15 la suben)."""
    import yaml as _yaml

    ruta = Path(__file__).resolve().parents[1] / "config" / "hipotesis_caja.yaml"
    return len(_yaml.safe_load(ruta.read_text(encoding="utf-8"))["hipotesis"])
