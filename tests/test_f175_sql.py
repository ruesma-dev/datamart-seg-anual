# tests/test_f175_sql.py
"""
F-175 · El SQL de la caja sin coeficiente doble y con la retención por su
mecanismo (R1-R3, R5, R7-R12, R16), sin red ni BBDD.

Se lee el SQL como texto (patrón de F-135, F-140 y F-150): el SQL no llama al
dominio, pero lleva sus literales y aquí se comparan. `fn_mecanismo_retencion`
es el `CASE` de `mecanismo_retencion`; el hueco, la fórmula de
`hueco_facturacion` con lo facturado comparable.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

from etl_sigrid.domain import proyeccion_caja as dom

RAIZ = Path(__file__).resolve().parents[1]
DIR_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
RUTA_SETUP = DIR_SQL / "tesoreria" / "00_setup.sql"
RUTA_CLIENTE = DIR_SQL / "tesoreria" / "06_condiciones_contrato_cliente.sql"
RUTA_DEVENGO = DIR_SQL / "tesoreria" / "07_devengo_pendiente.sql"
RUTA_VISTAS_VENTAS = DIR_SQL / "ventas" / "05_vistas.sql"

#: Lo que F-175 retira de cada tabla (R1, R2, R5, R7).
RETIRADAS: dict[str, tuple[str, ...]] = {
    "tesoreria.condiciones_contrato_cliente": ("coeficiente_contrato",),
    "tesoreria.devengo_pendiente_partida": (
        "coeficiente_venta", "fuente_coeficiente", "coeficiente_master",
        "pendiente_con_coeficientes",
    ),
    "tesoreria.devengo_pendiente_obra_mes": (
        "importe_pendiente_con_coeficientes", "coeficiente_venta",
    ),
    "tesoreria.devengo_corte_obra": (
        "venta_real_origen_con_coeficientes", "venta_real_media_obra",
    ),
}

#: Lo que F-175 añade, en su orden y al final de cada tabla (R7, R8, R10, R11).
NUEVAS: dict[str, tuple[str, ...]] = {
    "tesoreria.condiciones_contrato_cliente": ("retencion_mecanismo",),
    "tesoreria.devengo_pendiente_partida": ("retencion_mecanismo",),
    "tesoreria.devengo_pendiente_obra_mes": ("importe_retencion_descuento",),
    "tesoreria.devengo_corte_obra": (
        "retencion_descuento_facturada", "retencion_pendiente_facturar_descuento",
    ),
}


#: Lo que añaden después features posteriores (F-099, R3), al final de la tabla.
POSTERIORES: frozenset[str] = frozenset({"coeficiente_costes_indirectos", "retencion_codigo"})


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


def _insert(ruta: Path, tabla: str) -> tuple[list[str], str]:
    m = re.search(rf"INSERT INTO {re.escape(tabla)} \((.*?)\) (SELECT .*?);", _sin_comment_on(ruta))
    assert m, f"falta el INSERT de {tabla}"
    return [c.strip() for c in m.group(1).split(",")], m.group(2)


def _devengo() -> str:
    return _sin_comment_on(RUTA_DEVENGO)


def _hueco() -> str:
    texto = _devengo()
    i = texto.index("CREATE TEMP TABLE _dev_hueco")
    return texto[i:texto.index("ANALYZE _dev_hueco;", i)]


# ===========================================================================
# R1, R2, R5, R7 · las columnas retiradas: DROP COLUMN y ningún ADD
# ===========================================================================

_PARES_RETIRADOS = [(t, c) for t, cs in RETIRADAS.items() for c in cs]


@pytest.mark.parametrize(("tabla", "columna"), _PARES_RETIRADOS)
def test_f175_setup_retira_cada_columna_con_drop_column(tabla: str, columna: str) -> None:
    texto = _ejecutable(RUTA_SETUP)
    assert f"ALTER TABLE {tabla} DROP COLUMN IF EXISTS {columna};" in texto
    assert f"ALTER TABLE {tabla} ADD COLUMN IF NOT EXISTS {columna} " not in texto


@pytest.mark.parametrize(("tabla", "columna"), _PARES_RETIRADOS)
def test_f175_ningun_insert_escribe_lo_retirado(tabla: str, columna: str) -> None:
    ruta = RUTA_CLIENTE if tabla.endswith("cliente") else RUTA_DEVENGO
    columnas, _select = _insert(ruta, tabla)
    assert columna not in columnas


@pytest.mark.parametrize("tabla", list(NUEVAS))
def test_f175_setup_las_columnas_nuevas_con_alter_al_final(tabla: str) -> None:
    alters = re.findall(rf"ALTER TABLE {re.escape(tabla)} ADD COLUMN IF NOT EXISTS (\w+) ",
                        _ejecutable(RUTA_SETUP))
    # F-099 (R3) añade después las suyas a la tabla del cliente: se apartan
    alters = [a for a in alters if a not in POSTERIORES]
    assert tuple(alters[-len(NUEVAS[tabla]):]) == NUEVAS[tabla]


@pytest.mark.parametrize("tabla", list(NUEVAS))
def test_f175_los_insert_escriben_lo_nuevo_al_final(tabla: str) -> None:
    ruta = RUTA_CLIENTE if tabla.endswith("cliente") else RUTA_DEVENGO
    columnas, _select = _insert(ruta, tabla)
    columnas = [c for c in columnas if c not in POSTERIORES]  # F-099 (R3), detrás
    assert tuple(columnas[-len(NUEVAS[tabla]):]) == NUEVAS[tabla]


def test_f175_setup_tipos_de_las_columnas_nuevas() -> None:
    texto = _ejecutable(RUTA_SETUP)
    for tabla in ("condiciones_contrato_cliente", "devengo_pendiente_partida"):
        assert (f"ALTER TABLE tesoreria.{tabla} ADD COLUMN IF NOT EXISTS retencion_mecanismo "
                "VARCHAR(10);") in texto
    assert max(len(m) for m in dom.MECANISMOS_RETENCION) <= 10
    for tabla, columna in (("devengo_pendiente_obra_mes", "importe_retencion_descuento"),
                           ("devengo_corte_obra", "retencion_descuento_facturada"),
                           ("devengo_corte_obra", "retencion_pendiente_facturar_descuento")):
        assert (f"ALTER TABLE tesoreria.{tabla} ADD COLUMN IF NOT EXISTS {columna} "
                "NUMERIC(18,2);") in texto


@pytest.mark.parametrize("columna", sorted({c for cs in NUEVAS.values() for c in cs}))
def test_f175_ninguna_columna_nueva_es_de_caja(columna: str) -> None:
    assert not dom.es_columna_de_caja(columna), columna


# ===========================================================================
# R16 · la vista de F-040 se va antes de retirar las columnas
# ===========================================================================


def test_f175_r16_setup_tira_la_vista_antes_del_primer_drop_column() -> None:
    texto = _ejecutable(RUTA_SETUP)
    drop_vista = "DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra;"
    assert drop_vista in texto
    assert texto.index(drop_vista) < texto.index("DROP COLUMN IF EXISTS")


def test_f175_r16_ventas_ya_no_crea_la_vista_y_la_sigue_tirando() -> None:
    texto = _ejecutable(RUTA_VISTAS_VENTAS)
    assert "CREATE VIEW ventas.v_contraste_certificado_obra" not in texto
    assert "COMMENT ON VIEW ventas.v_contraste_certificado_obra" not in texto
    assert "DROP VIEW IF EXISTS ventas.v_contraste_certificado_obra CASCADE;" in texto
    assert "devengo_corte_obra" not in texto


def test_f175_r16_setup_no_tira_nada_mas() -> None:
    """Ni tablas ni otras vistas: solo la vista de F-040 y las columnas retiradas."""
    texto = _ejecutable(RUTA_SETUP)
    drops = re.findall(r"DROP (\w+) IF EXISTS ([\w.]+)", texto)
    vistas = [n for tipo, n in drops if tipo == "VIEW"]
    assert vistas == ["ventas.v_contraste_certificado_obra"]
    assert {tipo for tipo, _n in drops} == {"VIEW", "COLUMN"}
    assert len([n for tipo, n in drops if tipo == "COLUMN"]) == len(_PARES_RETIRADOS)


# ===========================================================================
# R9 · `fn_mecanismo_retencion` = `mecanismo_retencion` del dominio
# ===========================================================================


def _cuerpo_mecanismo() -> str:
    m = re.search(
        r"CREATE OR REPLACE FUNCTION tesoreria\.fn_mecanismo_retencion\(c INT\) RETURNS TEXT "
        r"LANGUAGE sql IMMUTABLE AS \$\$(.*?)\$\$;", _ejecutable(RUTA_SETUP),
    )
    assert m, "falta fn_mecanismo_retencion(c INT) RETURNS TEXT LANGUAGE sql IMMUTABLE"
    return m.group(1).strip()


def test_f175_r9_la_funcion_es_el_case_del_dominio() -> None:
    efecto = ", ".join(str(c) for c in dom.CLASES_EFECTO)
    assert _cuerpo_mecanismo() == (
        f"SELECT CASE WHEN c IN ({efecto}) THEN '{dom.MECANISMOS_RETENCION[0]}' "
        f"WHEN c = {dom.CLASE_DESCUENTO} THEN '{dom.MECANISMOS_RETENCION[1]}' END;"
    )


def test_f175_r9_la_funcion_da_lo_mismo_que_el_dominio_clase_a_clase() -> None:
    """Interpreta el `CASE` del SQL y lo compara con el dominio en un rango de clases."""
    cuerpo = _cuerpo_mecanismo()
    efecto = {int(x) for x in re.search(r"c IN \(([\d, ]+)\)", cuerpo).group(1).split(",")}
    descuento = int(re.search(r"WHEN c = (\d+) THEN", cuerpo).group(1))
    for clase in [None, *range(-2, 16)]:
        sql = ("EFECTO" if clase in efecto else "DESCUENTO" if clase == descuento else None)
        assert sql == dom.mecanismo_retencion(clase), clase


def test_f175_r9_la_funcion_tiene_comment_f175() -> None:
    m = re.search(r"COMMENT ON FUNCTION tesoreria\.fn_mecanismo_retencion\(INT\) IS '(.*?)';",
                  _ejecutable(RUTA_SETUP))
    assert m, "fn_mecanismo_retencion sin COMMENT"
    assert m.group(1).startswith("F-175.")
    for trozo in ("EFECTO", "DESCUENTO", "RET5", "RETESP"):
        assert trozo in m.group(1), trozo


def test_f175_r9_la_funcion_va_antes_que_las_tablas_que_la_usan() -> None:
    """06 y 07 la llaman: 00 la crea (corre antes)."""
    assert "CREATE OR REPLACE FUNCTION tesoreria.fn_mecanismo_retencion" in _sql(RUTA_SETUP)
    assert "tesoreria.fn_mecanismo_retencion(" in _sql(RUTA_CLIENTE)
    assert "tesoreria.fn_mecanismo_retencion(" in _sql(RUTA_DEVENGO)


# ===========================================================================
# R5, R10 · `06`: sin factor, con el mecanismo del recargo `retide`
# ===========================================================================


def test_f175_r5_06_sigue_publicando_coestr_leido() -> None:
    columnas, select = _insert(RUTA_CLIENTE, "tesoreria.condiciones_contrato_cliente")
    for columna in ("coeficientes_texto", "coeficientes_reconocidos", "coeficiente_gg",
                    "coeficiente_bi", "coeficiente_otros", "coeficiente_baja", "retencion_coestr"):
        assert columna in columnas, columna
    assert "CROSS JOIN LATERAL (SELECT tesoreria.fn_coeficientes(o.coestr) AS c) AS k" in select
    assert "ROUND((1 + (" not in select, "el factor de F-150 se va (D5)"


def test_f175_r10_06_el_mecanismo_es_el_de_la_clase_del_recargo_retide() -> None:
    _cols, select = _insert(RUTA_CLIENTE, "tesoreria.condiciones_contrato_cliente")
    assert "tesoreria.fn_mecanismo_retencion(r.cla::INT) AS retencion_mecanismo" in select
    assert "LEFT JOIN raw.rec r ON r.ide = NULLIF(o.retide, 0)" in select


def test_f175_r10_06_cabecera_y_comment() -> None:
    texto = _sql(RUTA_CLIENTE)
    cabecera = texto[:texto.index("TRUNCATE")]
    assert "F-175" in cabecera and "retencion_mecanismo" in cabecera
    m = re.search(r"COMMENT ON TABLE tesoreria\.condiciones_contrato_cliente IS '(.*?)';",
                  _ejecutable(RUTA_CLIENTE))
    assert m
    assert "F-175" in m.group(1) and "retencion_mecanismo" in m.group(1)
    assert "coeficiente_contrato" not in m.group(1)


# ===========================================================================
# R3 · `07` ya no lee el master ni aplica coeficiente
# ===========================================================================


def test_f175_r3_07_no_lee_stg_presupuesto() -> None:
    texto = _sql(RUTA_DEVENGO)
    assert "stg.presupuesto" not in texto
    assert re.findall(r"\bstg\.\w+", _devengo()) == ["stg.plan_mensual", "stg.plan_mensual"]


def test_f175_r3_07_no_tiene_coeficiente_en_el_sql() -> None:
    texto = _devengo().lower()
    assert "coef" not in texto, re.findall(r"\w*coef\w*", texto)
    assert "_dev_coef" not in _sql(RUTA_DEVENGO)


def test_f175_r3_la_guarda_de_d6_ya_no_esta() -> None:
    assert "sin coeficiente (ni del contrato ni del master)" not in _sql(RUTA_DEVENGO)


def test_f175_r3_la_guarda_de_la_suma_mira_el_pendiente_y_el_personal() -> None:
    texto = _devengo()
    guarda = texto[texto.index("INSERT INTO tesoreria.devengo_pendiente_obra_mes"):]
    guarda = guarda[guarda.index("DO $$"):guarda.index("END $$;")]
    assert "WHERE COALESCE(p.total, 0) IS DISTINCT FROM COALESCE(m.total, 0) " \
           "OR COALESCE(p.total_personal, 0) IS DISTINCT FROM COALESCE(m.total_personal, 0)" in guarda
    assert "total_coef" not in guarda


def test_f175_r3_la_guarda_de_entrada() -> None:
    texto = _devengo()
    entrada = texto[texto.index("DO $$"):texto.index("END $$;")]
    assert "stg.presupuesto" not in entrada
    for objeto in ("raw.dvf", "raw.dvfrec", "raw.rec", "raw.obrparpar",
                   "tesoreria.condiciones_contrato_cliente"):
        assert f"to_regclass('{objeto}') IS NULL" in entrada, objeto


def test_f175_r3_el_reparto_es_solo_el_del_pendiente() -> None:
    texto = _devengo()
    i = texto.index("CREATE TEMP TABLE _dev_reparto")
    reparto = texto[i:texto.index("ANALYZE _dev_reparto;", i)]
    assert "CASE WHEN en.desde_el_final = 1 THEN d.pendiente ELSE ROUND(d.pendiente * " \
           "en.peso_acumulado / d.total_perfil, 2) END AS hasta" in reparto
    assert "hasta_con" not in reparto and "importe_con" not in reparto


# ===========================================================================
# R2, R11 · la partida y la obra-mes: IVA y retención sobre la venta tal cual
# ===========================================================================


def test_f175_r11_el_contrato_lleva_su_mecanismo() -> None:
    texto = _devengo()
    i = texto.index("CREATE TEMP TABLE _dev_contrato")
    contrato = texto[i:texto.index("ANALYZE _dev_contrato;", i)]
    assert "k.retencion_mecanismo" in contrato
    assert ("LEFT JOIN tesoreria.condiciones_contrato_cliente k "
            "ON k.contrato_cliente_id = NULLIF(op.ctride, 0) AND k.obra_id = pv.obra_id") in contrato


def test_f175_r11_la_partida_publica_el_mecanismo_solo_en_venta() -> None:
    texto = _devengo()
    assert ("LEFT JOIN _dev_contrato c ON c.obra_id = d.obra_id AND c.partida_id = d.partida_id "
            "AND d.concepto = 'VENTA'") in texto
    assert "c.retencion_mecanismo," in texto
    _cols, select = _insert(RUTA_DEVENGO, "tesoreria.devengo_pendiente_partida")
    assert "d.retencion_mecanismo AS retencion_mecanismo" in select


def test_f175_r2_iva_y_retencion_de_la_obra_mes_sobre_el_pendiente() -> None:
    texto = _devengo()
    for dato, fuente in (("iva", "fuente_iva"), ("retencion", "fuente_retencion")):
        assert (f"SUM(r.pendiente * r.{dato}_porcentaje) FILTER "
                f"(WHERE r.{fuente} = 'CONTRATO') AS {dato}_bruto") in texto
        assert (f"SUM(r.pendiente) FILTER (WHERE r.{fuente} = 'SIN') "
                f"AS base_sin_{dato}") in texto
        assert (f"CASE WHEN x.concepto = 'VENTA' THEN ROUND(COALESCE(x.{dato}_bruto, 0) / 100, 2) "
                f"END AS importe_{dato}_contrato") in texto


def test_f175_r11_la_retencion_descuento_del_mes_con_el_mismo_redondeo() -> None:
    texto = _devengo()
    assert ("SUM(r.pendiente * r.retencion_porcentaje) FILTER (WHERE r.fuente_retencion = "
            "'CONTRATO' AND r.retencion_mecanismo = 'DESCUENTO') AS retencion_descuento_bruto"
            ) in texto
    assert ("CASE WHEN x.concepto = 'VENTA' THEN ROUND(COALESCE(x.retencion_descuento_bruto, 0) "
            "/ 100, 2) END AS importe_retencion_descuento") in texto
    assert "d.retencion_mecanismo FROM _dev_reparto rp" in texto


def test_f175_literales_del_mecanismo_en_07_son_del_dominio() -> None:
    literales = set(re.findall(r"= '(EFECTO|DESCUENTO)'", _devengo()))
    assert literales <= set(dom.MECANISMOS_RETENCION)
    assert "DESCUENTO" in literales


# ===========================================================================
# R7, R8 · el hueco: venta tal cual, lo facturado comparable y su reparto
# ===========================================================================


def test_f175_r7_el_hueco_no_tiene_media_ni_coeficiente() -> None:
    hueco = _hueco()
    assert "media" not in hueco.lower()
    assert "coef" not in hueco.lower()


def test_f175_r7_el_descuento_facturado_con_el_mismo_universo_que_lo_facturado() -> None:
    hueco = _hueco()
    facturado = hueco.split(", facturado AS (", 1)[1].split(", descuento_facturado AS (", 1)[0]
    descuento = hueco.split(", descuento_facturado AS (", 1)[1].split(", h AS (", 1)[0]
    union = "JOIN raw.obr ob ON ob.cenide = fv.cenide"
    universo = "WHERE ob.ide IN (SELECT obra_id FROM _dev_version WHERE concepto = 'VENTA')"
    assert union in facturado and union in descuento
    assert universo in facturado and universo in descuento
    assert "FROM raw.dvfrec rc JOIN raw.dvf fv ON fv.ide = rc.docide" in descuento
    assert "SUM(rc.cuo::NUMERIC(18, 2)) AS retencion_descuento_facturada" in descuento
    assert "AND tesoreria.fn_mecanismo_retencion(rc.reccla::INT) = 'DESCUENTO'" in descuento
    assert "fecdoc" not in descuento, "sin corte de fecha, como lo facturado"


def test_f175_r7_el_neto_es_hueco_facturacion_del_dominio() -> None:
    """`(máx(0, real - c), máx(0, c - real))` con `c = facturado + retencion_descuento`."""
    hueco = _hueco()
    assert ("GREATEST(0, h.venta_real_origen - (h.facturado_origen + "
            "h.retencion_descuento_facturada)) AS venta_pendiente_facturar") in hueco
    assert ("GREATEST(0, (h.facturado_origen + h.retencion_descuento_facturada) - "
            "h.venta_real_origen) AS facturado_por_delante") in hueco


def test_f175_r7_la_venta_real_es_la_suma_de_lo_real_sin_multiplicar() -> None:
    hueco = _hueco()
    assert "SUM(real_origen) AS real_bruto" in hueco
    assert "ROUND(SUM(real_origen), 2) AS venta_real_origen" in hueco
    assert "SELECT r.obra_id, r.real_origen, " in hueco
    # `real_origen_corte` del corte sigue siendo la misma Σ de lo real hasta el cierre.
    assert ("SELECT SUM(f.importe_mes) AS real_origen_corte FROM mart.fact_seguimiento_mensual f "
            "WHERE f.obra_id = v.obra_id AND f.concepto = v.concepto AND f.tipo_dato = 'REAL' "
            "AND f.anio_mes <= v.mes_ultimo_cierre") in _devengo()


def test_f175_r8_iva_y_retencion_del_hueco_por_el_peso_en_la_venta_sin_coeficiente() -> None:
    hueco = _hueco()
    for dato in ("iva", "retencion"):
        assert (f"ROUND(h.venta_pendiente_facturar * h.{dato}_ponderado / 100 / "
                f"NULLIF(h.real_bruto, 0), 2)") in hueco
        assert (f"ROUND(h.venta_pendiente_facturar * h.real_sin_{dato} / "
                f"NULLIF(h.real_bruto, 0), 2)") in hueco
    assert ("SUM(real_origen * retencion_porcentaje) FILTER (WHERE fuente_retencion = 'CONTRATO' "
            "AND retencion_mecanismo = 'DESCUENTO') AS retencion_descuento_ponderado") in hueco
    assert ("COALESCE(ROUND(h.venta_pendiente_facturar * h.retencion_descuento_ponderado / 100 / "
            "NULLIF(h.real_bruto, 0), 2), 0) AS retencion_pendiente_facturar_descuento") in hueco


def test_f175_r7_la_obra_sin_descuento_facturado_no_se_pierde_y_va_al_centimo() -> None:
    """Mutantes M16 y M17: redondeo a euros y `JOIN` (perdería 8 de las 21 obras)."""
    hueco = _hueco()
    assert ("ROUND(COALESCE(df.retencion_descuento_facturada, 0), 2) "
            "AS retencion_descuento_facturada") in hueco
    assert "LEFT JOIN descuento_facturado df ON df.obra_id = v.obra_id" in hueco


def test_f175_r8_el_mecanismo_y_el_peso_descuento_llegan_al_hueco() -> None:
    """Mutantes M25 y M28: el mecanismo es el del contrato de la partida y el peso
    DESCUENTO no es el de toda la retención."""
    hueco = _hueco()
    assert "c.fuente_retencion, c.retencion_mecanismo FROM _dev_real r" in hueco
    assert ("COALESCE(ro.retencion_descuento_ponderado, 0) "
            "AS retencion_descuento_ponderado") in hueco


def test_f175_r7_el_corte_publica_lo_nuevo_solo_en_venta() -> None:
    _cols, select = _insert(RUTA_DEVENGO, "tesoreria.devengo_corte_obra")
    assert "hu.retencion_descuento_facturada AS retencion_descuento_facturada" in select
    assert ("hu.retencion_pendiente_facturar_descuento AS "
            "retencion_pendiente_facturar_descuento") in select
    assert "LEFT JOIN _dev_hueco hu ON hu.obra_id = v.obra_id AND v.concepto = 'VENTA'" in select


# ===========================================================================
# R12 · las guardas de la retención DESCUENTO
# ===========================================================================


def _guarda(texto: str, marca: str) -> str:
    i = texto.index(marca)
    return texto[texto.rindex("DO $$", 0, i):texto.index("END $$;", i)]


def test_f175_r12_la_guarda_de_la_obra_mes_tras_su_insert() -> None:
    texto = _devengo()
    guarda = _guarda(texto, "importe_retencion_descuento < 0")
    assert ("WHERE concepto = 'VENTA' AND (importe_retencion_descuento < 0 OR "
            "importe_retencion_descuento > importe_retencion_contrato)") in guarda
    assert "FROM tesoreria.devengo_pendiente_obra_mes" in guarda
    # M11: la condicion que dispara es FOUND, no una constante.
    assert "LIMIT 1; IF FOUND THEN RAISE EXCEPTION" in guarda
    assert "fallo.obra_id" in guarda and "fallo.anio_mes" in guarda
    i_guarda = texto.index(guarda)
    assert texto.index("INSERT INTO tesoreria.devengo_pendiente_obra_mes") < i_guarda
    assert i_guarda < texto.index("TRUNCATE tesoreria.devengo_corte_obra")


def test_f175_r12_la_guarda_del_hueco_antes_de_vaciar_el_corte() -> None:
    texto = _devengo()
    guarda = _guarda(texto, "retencion_pendiente_facturar_descuento < 0")
    assert ("FROM _dev_hueco WHERE retencion_pendiente_facturar_descuento < 0 OR "
            "retencion_pendiente_facturar_descuento > retencion_pendiente_facturar_contrato "
            "ORDER BY obra_id") in guarda  # M31: sin holgura en el limite superior
    # M32: la condicion que dispara es FOUND, no una constante.
    assert "LIMIT 1; IF FOUND THEN RAISE EXCEPTION" in guarda and "fallo.obra_id" in guarda
    i_guarda = texto.index(guarda)
    assert texto.index("ANALYZE _dev_hueco;") < i_guarda
    assert i_guarda < texto.index("TRUNCATE tesoreria.devengo_corte_obra")


# ===========================================================================
# Cabecera y COMMENT de `07`
# ===========================================================================


def test_f175_07_cabecera_dice_f175_y_lo_que_lee() -> None:
    texto = _sql(RUTA_DEVENGO)
    cabecera = texto[:texto.index("DO $$")]
    assert "F-175" in cabecera
    assert "raw.dvfrec" in cabecera
    assert "MEDIA_OBRA" not in cabecera and "coeficiente_venta" not in cabecera


@pytest.mark.parametrize("tabla", ("devengo_pendiente_partida", "devengo_pendiente_obra_mes",
                                   "devengo_corte_obra"))
def test_f175_07_los_comment_dicen_f175_y_no_coeficientes(tabla: str) -> None:
    m = re.search(rf"COMMENT ON TABLE tesoreria\.{tabla} IS '(.*?)';", _ejecutable(RUTA_DEVENGO))
    assert m, tabla
    assert "F-175" in m.group(1)
    assert "con coeficientes" not in m.group(1)
    for retirada in (c for cs in RETIRADAS.values() for c in cs):
        assert retirada not in m.group(1), retirada
