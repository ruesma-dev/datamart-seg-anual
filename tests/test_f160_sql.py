# tests/test_f160_sql.py
"""
F-160 · El SQL del contraste (`sql/ventas/06c_contraste.sql`, las cuatro
funciones de `00_setup.sql` y las guardas de `07_guardas.sql`), sobre su TEXTO.

Los SQL construyen objetos en un Postgres compartido con producción, así que
aquí no se ejecutan: se leen (criterio de `tests/test_f040_sql.py`). Que den
las cifras del oráculo lo prueba `tests/test_f160_sandbox.py`. Lo que este
fichero defiende:

1. **Los literales del SQL son los del dominio** (R5, R11, R14, R15, R24): el
   prefijo de retención, la composición del coeficiente, las tolerancias, el
   orden de las clases y las pistas del nombre, cada uno en UNA función.
2. **Las columnas publicadas** de las cinco (R1-R18) y que el coeficiente sale
   del `ctride` PROPIO de la partida, sin herencia del capítulo (R4, D11).
3. **La guarda de entrada antes de borrar nada** (R20) y las cuatro igualdades
   de `07_guardas.sql` con su cifra (R21).
4. **Nada que reviente en Azure**: sin `ROUND` (el cast a `NUMERIC` redondea
   igual) y sin escribir fuera de `ventas`.
"""

from __future__ import annotations

import re

import pytest

from etl_sigrid.domain import ventas_contraste as vc
from tests.test_f040_sql import DIR_V, _alias_publicados, _compacto, _create, _sql, _texto

FICHERO = "06c_contraste.sql"

#: Las fuentes de la guarda de entrada (R20), en el orden de la spec.
FUENTES = ("mart.fact_seguimiento_mensual", "stg.presupuesto", "stg.fases", "raw.obrparpar",
           "raw.obrctr")

COLUMNAS = {
    "ventas.contraste_partida": (
        "obra_id", "codigo_obra", "partida_id", "codigo_partida", "contrato_id",
        "codigo_contrato", "mes_ultimo_cierre", "producido_origen", "fase_corte_certificacion",
        "mes_corte_certificacion", "certificado_ambito_origen", "coeficiente_certificacion",
        "estado_coeficiente", "certificado_origen", "pendiente_certificar",
    ),
    "ventas.contraste_contrato": (
        "obra_id", "codigo_obra", "contrato_id", "codigo_contrato", "contrato_nombre",
        "coeficientes_texto", "coeficiente_certificacion", "modalidad", "clase_coeficiente",
        "pista_nombre", "num_partidas", "num_certificaciones", "mes_ultimo_cierre",
        "fase_corte_certificacion", "mes_corte_certificacion", "producido_origen",
        "certificado_ambito_origen", "certificado_origen", "certificado_no_reconocido",
        "pendiente_certificar", "certificado_documentos_a_cuenta",
        "certificado_documentos_coeficientes", "certificado_documentos_origen",
        "retencion_retesp_origen", "ultimo_mes_certificado", "cuadre_documentos",
        "facturado_origen", "certificado_sin_facturar",
    ),
    "ventas.contraste_obra": (
        "obra_id", "codigo_obra", "num_contratos", "coeficiente_mayoritario", "modalidad",
        "cobertura", "mes_ultimo_cierre", "fase_corte_certificacion", "mes_corte_certificacion",
        "producido_origen", "certificado_ambito_origen", "certificado_origen",
        "certificado_no_reconocido", "pendiente_certificar", "certificado_documentos_a_cuenta",
        "certificado_documentos_coeficientes", "certificado_documentos_origen",
        "retencion_retesp_origen", "ultimo_mes_certificado", "cuadre_documentos",
        "facturado_origen", "certificado_sin_facturar", "certificado_fuera_coeficiente",
        "certificado_sin_contrato",
    ),
}
VISTAS = {
    "ventas.v_cobertura_contraste": (
        "cobertura", "cuadre_documentos", "obras", "producido_origen",
        "certificado_ambito_origen", "certificado_origen", "certificado_documentos_origen",
        "facturado_origen",
    ),
    "ventas.v_cobertura_coeficientes": (
        "estado_coeficiente", "clase_coeficiente", "partidas", "obras", "contratos",
        "certificado_ambito_origen", "certificado_origen",
    ),
}
OBJETOS = tuple(COLUMNAS) + tuple(VISTAS)


def _contraste() -> str:
    return _sql(FICHERO)


def _cuerpo(nombre: str) -> str:
    """El cuerpo de una función de `00_setup.sql`: de su CREATE al siguiente."""
    sql = _sql("00_setup.sql")
    inicio = sql.index(f"CREATE OR REPLACE FUNCTION {nombre}(")
    fin = sql.find("CREATE OR REPLACE FUNCTION", inicio + 10)
    return sql[inicio: fin if fin > 0 else len(sql)]


def _lista_sql(valores: tuple[str, ...]) -> str:
    return "(" + ", ".join(f"'{v}'" for v in valores) + ")"


# ===========================================================================
# R5, R11, R14, R15, R24 · las cuatro funciones y sus literales
# ===========================================================================


def test_f160_r24_las_cuatro_funciones_en_setup() -> None:
    sql = _sql("00_setup.sql")
    for firma in ("ventas.fn_coeficiente_certificacion(f TEXT) RETURNS NUMERIC",
                  "ventas.fn_cuadre_documentos(a NUMERIC, d NUMERIC) RETURNS TEXT",
                  "ventas.fn_clase_coeficiente(tiene_contrato BOOLEAN, c NUMERIC, m NUMERIC) "
                  "RETURNS TEXT",
                  "ventas.fn_pista_contrato(nombre TEXT) RETURNS TEXT"):
        assert f"CREATE OR REPLACE FUNCTION {firma}" in sql, firma
        assert "IMMUTABLE" in _cuerpo(firma.split("(")[0]), firma


def test_f160_r5_coeficiente_quita_ret_y_llama_a_tesoreria() -> None:
    cuerpo = _cuerpo("ventas.fn_coeficiente_certificacion")
    # plpgsql: no resuelve `tesoreria.fn_coeficientes` al crearse (ventas no
    # depende del orden de construcción; la guarda de 06c lo comprueba)
    assert "LANGUAGE plpgsql" in cuerpo
    assert f"split_part(btrim(u.t), '|', 1) NOT LIKE '{vc.PREFIJO_RETENCION}%'" in cuerpo
    assert "regexp_split_to_array(COALESCE(f, ''), '\\r?\\n')" in cuerpo
    assert "btrim(u.t) <> ''" in cuerpo
    assert "c := tesoreria.fn_coeficientes(v_lineas);" in cuerpo


def test_f160_r5_d14_composicion_gg_bi_sumados_otros_y_baja_en_cascada() -> None:
    cuerpo = _cuerpo("ventas.fn_coeficiente_certificacion")
    assert ("((1 + (COALESCE(c[1], 0) + COALESCE(c[2], 0)) / 100) "
            "* (1 + COALESCE(c[3], 0) / 100) "
            "* (1 + COALESCE(c[4], 0) / 100))::NUMERIC(12, 6)") in cuerpo
    # Sin líneas de coeficiente, 1; sin reconocer, NULL (falla cerrado)
    assert "IF v_lineas IS NULL THEN RETURN 1::NUMERIC(12, 6);" in cuerpo
    assert "IF c IS NULL THEN RETURN NULL;" in cuerpo


def test_f160_r11_cuadre_con_las_tolerancias_del_dominio() -> None:
    cuerpo = _cuerpo("ventas.fn_cuadre_documentos")
    assert (f"WHEN abs(a - d) < {vc.TOLERANCIA_CUADRE_EUR} "
            f"OR abs(a - d) < {vc.TOLERANCIA_CUADRE_PCT} * abs(d) THEN 'CUADRA'") in cuerpo
    assert "WHEN COALESCE(a, 0) = 0 AND COALESCE(d, 0) = 0 THEN NULL" in cuerpo
    assert "WHEN COALESCE(d, 0) = 0 THEN 'SOLO_AMBITO'" in cuerpo
    assert "WHEN COALESCE(a, 0) = 0 THEN 'SOLO_DOCUMENTOS'" in cuerpo
    assert "WHEN a > d THEN 'AMBITO_POR_ENCIMA'" in cuerpo
    assert "ELSE 'AMBITO_POR_DEBAJO'" in cuerpo
    for cuadre in vc.CUADRES:
        assert f"'{cuadre}'" in cuerpo, cuadre


def test_f160_r14_clase_en_el_orden_del_dominio() -> None:
    cuerpo = _cuerpo("ventas.fn_clase_coeficiente")
    assert f"WHEN m IS NULL OR abs(c - m) < {vc.TOLERANCIA_COEFICIENTE} THEN 'DENTRO'" in cuerpo
    assert "WHEN NOT COALESCE(tiene_contrato, FALSE) THEN 'SIN_CONTRATO'" in cuerpo
    assert "WHEN c IS NULL THEN 'NO_RECONOCIDO'" in cuerpo
    assert "WHEN c = 1 THEN 'FUERA_SIN_COEF'" in cuerpo
    assert "WHEN m = 1 THEN 'FUERA_CON_COEF'" in cuerpo
    assert "ELSE 'FUERA_COEF_DISTINTO'" in cuerpo
    posiciones = [cuerpo.index(f"'{clase}'") for clase in vc.CLASES_COEFICIENTE]
    assert posiciones == sorted(posiciones), "el orden de R14"


def test_f160_r15_pistas_con_los_patrones_del_dominio_y_en_su_orden() -> None:
    cuerpo = _cuerpo("ventas.fn_pista_contrato")
    posiciones = []
    for pista, patron in vc.PISTAS_CONTRATO:
        fragmento = f"WHEN nombre ~* '{patron}' THEN '{pista}'"
        assert fragmento in cuerpo, fragmento
        posiciones.append(cuerpo.index(fragmento))
    assert posiciones == sorted(posiciones)
    assert "ELSE" not in cuerpo.split("CASE", 1)[1].split("END", 1)[0], "sin pista es NULL"


def test_f160_r15_la_pista_no_decide_nada() -> None:
    """Informativa: ninguna suma, clase ni guarda la usa."""
    sql = _contraste()
    assert sql.count("ventas.fn_pista_contrato(") == 1
    assert "pista_nombre" not in _sql("07_guardas.sql")
    assert not re.search(r"pista_nombre\s*(=|IN|<>)", sql)


def test_f160_r24_ningun_otro_fichero_repite_los_literales() -> None:
    """Los patrones, las tolerancias y la composición viven SOLO en sus funciones."""
    for fichero in ("06c_contraste.sql", "07_guardas.sql"):
        sql = _sql(fichero)
        assert "0.0005" not in sql and "0.02 *" not in sql, fichero
        assert "NOT LIKE 'RET%'" not in sql and "'COEF_" not in sql, fichero
        assert "~*" not in sql, fichero


# ===========================================================================
# R20 · la guarda de entrada, antes de borrar nada
# ===========================================================================


def test_f160_r20_guarda_de_entrada_con_las_cinco_fuentes() -> None:
    sql = _contraste()
    assert sql.startswith("DO $$"), "lo primero es la guarda"
    guarda = sql[: sql.index("END $$;")]
    assert f"ARRAY{list(FUENTES)}" in guarda
    assert "to_regclass(" in guarda and "RAISE EXCEPTION 'F-160 R20: " in guarda
    assert "to_regprocedure('tesoreria.fn_coeficientes(text)') IS NULL" in guarda
    assert sql.index("END $$;") < sql.index("DROP "), "falla antes de borrar nada"


def test_f160_r20_el_mensaje_nombra_lo_que_falta() -> None:
    sql = _contraste()
    guarda = sql[: sql.index("END $$;")]
    assert re.search(r"RAISE EXCEPTION 'F-160 R20: faltan %[^']*', v_falta", guarda)


# ===========================================================================
# R1-R7 · las temporales y ventas.contraste_partida
# ===========================================================================


def test_f160_r2_produccion_es_la_venta_real_de_mart_sin_coeficientes() -> None:
    sql = _contraste()
    prod = sql[sql.index("CREATE TEMP TABLE _con_prod"):]
    prod = prod[: prod.index(";")]
    assert "FROM mart.fact_seguimiento_mensual f" in prod
    assert "WHERE f.concepto = 'VENTA' AND f.tipo_dato = 'REAL'" in prod
    assert "SUM(f.importe_mes)" in prod and "MAX(f.anio_mes)" in prod
    assert "coef" not in prod.lower(), "la venta va tal cual («Importe Origen»)"


def test_f160_r3_fase_de_corte_la_mayor_con_total_distinto_de_cero() -> None:
    sql = _contraste()
    corte = sql[sql.index("CREATE TEMP TABLE _con_corte"):]
    corte = corte[: corte.index(";")]
    assert "WHERE p.ambito_id = 5 AND p.fase_num >= 1" in corte
    assert "HAVING SUM(COALESCE(p.importe, 0)) <> 0" in corte
    assert "MAX(t.fase_num)" in corte
    assert "FROM stg.fases" in corte and "make_date(" in corte
    cert = sql[sql.index("CREATE TEMP TABLE _con_cert"):]
    cert = cert[: cert.index(";")]
    assert "p.ambito_id = 5 AND p.fase_num = c.fase_corte_certificacion" in cert


def test_f160_r4_coeficiente_una_vez_por_contrato() -> None:
    sql = _contraste()
    ctr = sql[sql.index("CREATE TEMP TABLE _con_ctr"):]
    ctr = ctr[: ctr.index(";")]
    assert "FROM raw.obrctr o" in ctr
    assert "ventas.fn_coeficiente_certificacion(o.coestr)" in ctr
    assert sql.count("ventas.fn_coeficiente_certificacion(") == 1, "solo en `_con_ctr`"


def test_f160_r4_d11_el_ctride_propio_sin_herencia_del_capitulo() -> None:
    create = _create(FICHERO, "ventas.contraste_partida")
    assert "LEFT JOIN raw.obrparpar op ON op.ide = u.partida_id" in create
    assert "NULLIF(op.ctride, 0)" in create
    for herencia in ("padre", "capitulo", "obrparpar pp", "pariderel", "WITH RECURSIVE"):
        assert herencia not in create, herencia


def test_f160_r4_r6_estado_y_certificado() -> None:
    create = _create(FICHERO, "ventas.contraste_partida")
    assert ("CASE WHEN x.contrato_id IS NULL THEN 'SIN_CONTRATO' "
            "WHEN x.coeficiente IS NULL THEN 'NO_RECONOCIDO' "
            "WHEN x.coeficiente <> 1 THEN 'CON_COEFICIENTES' "
            "ELSE 'SIN_COEFICIENTES' END") in create
    assert "CASE WHEN j.contrato_id IS NULL THEN 1 ELSE j.coeficiente_contrato END" in create
    # «ImpOri + coe», redondeado POR PARTIDA (el cast a NUMERIC(18, 2) es el ROUND)
    assert "(x.certificado_ambito_origen * x.coeficiente)::NUMERIC(18, 2)" in create
    assert ("(x.producido_origen - (x.certificado_ambito_origen * x.coeficiente)"
            "::NUMERIC(18, 2))::NUMERIC(18, 2)") in create


def test_f160_r3_sin_fase_de_corte_el_ambito_es_null() -> None:
    create = _create(FICHERO, "ventas.contraste_partida")
    assert ("CASE WHEN j.fase_corte_certificacion IS NOT NULL "
            "THEN COALESCE(j.certificado_ambito_origen, 0) END") in create


def test_f160_r1_universo_full_join_y_clave() -> None:
    sql = _contraste()
    create = _create(FICHERO, "ventas.contraste_partida")
    assert "FROM _con_prod p FULL JOIN _con_cert a" in create
    assert "ALTER TABLE ventas.contraste_partida ADD PRIMARY KEY (obra_id, partida_id);" in sql


# ===========================================================================
# R8-R16 · ventas.contraste_contrato
# ===========================================================================


def test_f160_r10_documentos_solo_los_que_cuentan_y_sin_base() -> None:
    sql = _contraste()
    doc = sql[sql.index("CREATE TEMP TABLE _con_doc"):]
    doc = doc[: doc.index(";")]
    assert "FROM ventas.certificaciones k WHERE k.cuenta AND k.obra_id IS NOT NULL" in doc
    for columna in ("importe_a_cuenta", "importe_coeficientes", "retencion_retesp", "mes"):
        assert f"k.{columna}" in doc, columna
    assert "k.base" not in doc, "D2: la base no interviene"


def test_f160_r12_facturado_es_base_mas_retesp_de_todas_las_facturas() -> None:
    """D15 (H2 de la review, OK del humano 2026-12-10): sin retenciones, como D2."""
    sql = _contraste()
    fac = sql[sql.index("CREATE TEMP TABLE _con_fac"):]
    fac = fac[: fac.index(";")]
    assert "SUM(fa.base + fa.retencion_retesp)" in fac
    assert "FROM ventas.facturas fa WHERE fa.obra_id IS NOT NULL" in fac
    assert "anulada" not in fac, "anuladas y rectificativas incluidas (criterio de F-040)"


def test_f160_r8_claves_con_el_contrato_null_y_unico() -> None:
    sql = _contraste()
    assert "IS NOT DISTINCT FROM" in sql
    assert ("CREATE UNIQUE INDEX ux_ven_contraste_contrato ON ventas.contraste_contrato "
            "(obra_id, contrato_id) NULLS NOT DISTINCT;") in sql
    assert "FULL JOIN _con_doc" not in sql, "FULL JOIN con IS NOT DISTINCT FROM no existe en PG"


def test_f160_r8_las_facturas_ponen_clave_en_las_obras_del_universo() -> None:
    """H1 de la review: una factura sin fila (sin contrato en una obra sin fila
    NULL, o de un contrato sin partidas ni documentos) no se pierde; D9 no
    cambia: una obra que solo tiene facturas no entra."""
    sql = _contraste()
    claves = sql[sql.index("), claves AS ("):]
    claves = claves[: claves.index("), obra AS (")]
    assert "SELECT obra_id, contrato_id FROM _con_doc" in claves
    assert ("SELECT fa.obra_id, fa.contrato_id FROM _con_fac fa WHERE fa.obra_id IN "
            "(SELECT obra_id FROM partidas UNION SELECT obra_id FROM _con_doc)") in claves


def test_f160_r13_r14_modalidad_mayoritario_y_clase() -> None:
    sql = _contraste()
    assert ("CASE WHEN f.contrato_id IS NULL THEN 'SIN_CONTRATO' "
            "WHEN f.coeficiente_certificacion IS NULL THEN 'NO_RECONOCIDO' "
            "WHEN f.coeficiente_certificacion <> 1 THEN 'PEM' ELSE 'PEC' END") in sql
    may = sql[sql.index("CREATE TEMP TABLE _con_mayoritario"):]
    may = may[: may.index(";")]
    assert "SELECT DISTINCT ON (g.obra_id)" in may
    assert "ORDER BY g.obra_id, g.peso DESC, g.coeficiente" in may
    assert "WHERE f.contrato_id IS NOT NULL AND f.coeficiente_certificacion IS NOT NULL" in may
    create = _create(FICHERO, "ventas.contraste_contrato")
    assert ("ventas.fn_clase_coeficiente(f.contrato_id IS NOT NULL, "
            "f.coeficiente_certificacion, m.coeficiente_mayoritario)") in create
    assert "ventas.fn_pista_contrato(f.contrato_nombre)" in create
    assert ("ventas.fn_cuadre_documentos(f.certificado_origen, "
            "f.certificado_documentos_origen)") in create
    assert "es_principal" not in sql, "D5: sin contrato principal"


def test_f160_r16_sin_facturar_con_signo() -> None:
    create = _create(FICHERO, "ventas.contraste_contrato")
    assert ("(f.certificado_documentos_origen - f.facturado_origen)::NUMERIC(18, 2) "
            "AS certificado_sin_facturar") in create


# ===========================================================================
# R17, R18 · ventas.contraste_obra y las dos vistas
# ===========================================================================


def test_f160_r17_obra_sumas_modalidad_cobertura_y_fuera() -> None:
    create = _create(FICHERO, "ventas.contraste_obra")
    assert "FROM ventas.contraste_contrato c" in create and "GROUP BY c.obra_id" in create
    assert (f"FILTER (WHERE c.clase_coeficiente IN {_lista_sql(vc.CLASES_FUERA)})") in create
    assert "FILTER (WHERE c.contrato_id IS NULL)" in create
    assert ("CASE WHEN bool_or(c.modalidad = 'PEM') AND bool_or(c.modalidad = 'PEC') "
            "THEN 'MIXTA' WHEN bool_or(c.modalidad = 'PEM') THEN 'PEM' "
            "WHEN bool_or(c.modalidad = 'PEC') THEN 'PEC' ELSE 'SIN_CONTRATO' END") in create
    assert ("CASE WHEN o.tiene_produccion AND o.tiene_certificado THEN 'AMBOS' "
            "WHEN o.tiene_produccion THEN 'SOLO_PRODUCCION' "
            "WHEN o.tiene_certificado THEN 'SOLO_CERTIFICADO' END") in create
    assert ("ventas.fn_cuadre_documentos(o.certificado_origen, "
            "o.certificado_documentos_origen)") in create
    sql = _contraste()
    assert "ALTER TABLE ventas.contraste_obra ADD PRIMARY KEY (obra_id);" in sql


def test_f160_r18_vistas_agrupan_por_su_pareja() -> None:
    cob = _create(FICHERO, "ventas.v_cobertura_contraste", "OR REPLACE VIEW")
    assert "GROUP BY o.cobertura, o.cuadre_documentos" in cob
    coef = _create(FICHERO, "ventas.v_cobertura_coeficientes", "OR REPLACE VIEW")
    assert "GROUP BY p.estado_coeficiente, c.clase_coeficiente" in coef
    assert "c.contrato_id IS NOT DISTINCT FROM p.contrato_id" in coef


@pytest.mark.parametrize(("objeto", "columnas"), list(COLUMNAS.items()))
def test_f160_r1_r16_r17_columnas_de_cada_tabla(objeto: str, columnas: tuple[str, ...]) -> None:
    assert tuple(_alias_publicados(_create(FICHERO, objeto))) == columnas


@pytest.mark.parametrize(("objeto", "columnas"), list(VISTAS.items()))
def test_f160_r18_columnas_de_cada_vista(objeto: str, columnas: tuple[str, ...]) -> None:
    assert tuple(_alias_publicados(_create(FICHERO, objeto, "OR REPLACE VIEW"))) == columnas


# ===========================================================================
# Estilo, cabecera y frontera del fichero
# ===========================================================================


def test_f160_cabecera_ruta_lectura_y_escritura() -> None:
    texto = _texto(DIR_V / FICHERO)
    assert texto.splitlines()[0] == f"-- etl_sigrid/infrastructure/postgres/sql/ventas/{FICHERO}"
    assert "F-160" in texto and "F-040" in texto
    assert "Lee de:" in texto and "Escribe en:" in texto
    for objeto in OBJETOS:
        assert objeto in texto.split("Escribe en:", 1)[1].split("=====", 1)[0], objeto


def test_f160_tablas_con_drop_y_create_y_temporales_de_la_transaccion() -> None:
    sql = _contraste()
    for objeto in COLUMNAS:
        assert f"DROP TABLE IF EXISTS {objeto} CASCADE;" in sql, objeto
        assert f"CREATE TABLE {objeto} AS" in sql, objeto
    for temporal in re.findall(r"CREATE TEMP TABLE (\w+)", sql):
        assert f"CREATE TEMP TABLE {temporal} ON COMMIT DROP AS" in sql, temporal
        assert temporal.startswith("_con_"), temporal
    assert sql.count("ANALYZE _con_") >= 3


def test_f160_comment_de_los_cinco() -> None:
    sql = _contraste()
    for objeto in COLUMNAS:
        assert f"COMMENT ON TABLE {objeto} IS 'F-160." in sql, objeto
    for objeto in VISTAS:
        assert f"COMMENT ON VIEW {objeto} IS 'F-160." in sql, objeto


def test_f160_sin_round_y_tipos() -> None:
    """`ROUND(double, 2)` no existe en PostgreSQL: se redondea con el cast."""
    for fichero in ("00_setup.sql", FICHERO, "07_guardas.sql"):
        assert "ROUND(" not in _sql(fichero).upper(), fichero
    sql = _contraste()
    assert "::NUMERIC(12, 6)" in sql and "::NUMERIC(18, 2)" in sql


def test_f160_d6_no_toca_el_contraste_de_f040() -> None:
    sql = _contraste()
    assert "v_contraste_certificado_obra" not in sql
    assert not re.search(r"(FROM|JOIN) tesoreria\.", sql), "no lee la caja (F-175)"


# ===========================================================================
# R21, R22 · las guardas
# ===========================================================================


def _guarda_f160() -> str:
    sql = _sql("07_guardas.sql")
    # F-099 añade detrás su bloque de recuentos (R20): el de F-160 es el segundo
    assert sql.count("DO $$") == 3, "la de F-040, la de F-160 y la de F-099"
    inicio = sql.index("DO $$", sql.index("DO $$") + 1)
    return sql[inicio:sql.index("DO $$", inicio + 1)]


def test_f160_r21_las_cinco_igualdades() -> None:
    guarda = _guarda_f160()
    assert "FROM ventas.contraste_obra o" in guarda and "FROM ventas.contraste_contrato" in guarda
    assert "FROM mart.fact_seguimiento_mensual f WHERE f.concepto = 'VENTA' AND f.tipo_dato = 'REAL'" in guarda
    assert ("SUM(k.importe_a_cuenta + k.importe_coeficientes) AS docs "
            "FROM ventas.certificaciones k WHERE k.cuenta AND k.obra_id IS NOT NULL") in guarda
    assert ("p.estado_coeficiente = 'CON_COEFICIENTES' AND p.certificado_origen IS DISTINCT FROM "
            "(p.certificado_ambito_origen * p.coeficiente_certificacion)::NUMERIC(18, 2)") in guarda
    assert guarda.count("> 0.01") >= 3
    # H1 de la review: la quinta, lo facturado frente a las facturas de la obra
    assert ("SUM(fa.base + fa.retencion_retesp) AS facturado FROM ventas.facturas fa "
            "WHERE fa.obra_id IS NOT NULL") in guarda
    mensajes = re.findall(r"RAISE EXCEPTION '([^']*)'", guarda)
    assert len(mensajes) == 5
    for mensaje in mensajes:
        assert mensaje.startswith("F-160 R21: ") and "%" in mensaje, mensaje


def test_f160_r21_la_guarda_corre_tras_construir() -> None:
    """La guarda se evalúa solo con `ventas.contraste_obra` construida (la sandbox de F-040)."""
    guarda = _guarda_f160()
    assert "IF to_regclass('ventas.contraste_obra') IS NULL THEN RETURN; END IF;" in guarda


def test_f160_r22_la_guarda_de_columnas_personales_no_cambia() -> None:
    sql = _sql("07_guardas.sql")
    assert "WHERE table_schema = 'ventas' AND (column_name LIKE 'direccion%'" in sql
    for columnas in COLUMNAS.values():
        for columna in columnas:
            assert not columna.startswith(("direccion", "telefono", "correo", "cif",
                                           "nombre_cabecera", "nif", "dni")), columna
    for columnas in VISTAS.values():
        for columna in columnas:
            assert not columna.startswith(("direccion", "telefono", "correo", "cif")), columna


def test_f160_solo_escribe_en_ventas() -> None:
    texto = _compacto(_texto(DIR_V / FICHERO))
    destinos = re.findall(
        r"\b(?:CREATE(?:\s+OR\s+REPLACE)?\s+(?:TABLE|VIEW|FUNCTION)|DROP\s+(?:TABLE|VIEW)"
        r"(?:\s+IF\s+EXISTS)?|INSERT\s+INTO|DELETE\s+FROM|TRUNCATE)\s+(\w+)\.", texto)
    assert destinos and set(destinos) == {"ventas"}, destinos
