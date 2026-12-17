# tests/test_f169_sql.py
"""
F-169 · El TEXTO del SQL de la atribución del AGR y de la conciliación.

Sin red ni base: objetos, columnas en orden, guardas antes de los DROP,
literales del dominio y nada personal en lo publicado. **Comparar texto no
prueba la conducta**: la de R3-R8, R9-R12, R15-R22 y R24-R27 la prueba
`tests/test_f169_sandbox.py`, que EJECUTA el SQL contra un Postgres desechable.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from functools import cache
from pathlib import Path

import pytest

from etl_sigrid.domain import ventas as dom

RAIZ = Path(__file__).resolve().parents[1]
SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
AGRUPADO, VISTAS, FACTURA, CONCILIACION, SALDO = (
    "ventas/04b_cobro_agrupado.sql", "ventas/05_vistas.sql", "ventas/06b_retencion_cliente.sql",
    "ventas/06d_conciliacion_retencion.sql", "retenciones/08_saldo_cliente.sql",
)

COLUMNAS_APUNTES = (
    "apunte_id", "asiento_id", "fecha", "ejercicio", "cuenta_id", "clase", "importe",
    "origen_apunte", "factura_id", "centro_coste_id", "obra_id",
)
COLUMNAS_AGRUPADO = (
    "efecto_id", "serie_efecto", "hoja_id", "factura_id", "obra_id", "fraccion", "profundidad",
    "motivo_sin_factura",
)
COLUMNAS_COBRO = ("cobrado_agrupado", "pendiente_agrupado", "num_efectos_agrupados",
                  "cobrado_total", "pendiente_total")
COLUMNAS_CONCILIACION = (
    "partida_id", "cuenta_id", "tipo_partida", "factura_id", "efecto_id", "apunte_id",
    "cliente_id", "obra_id", "importe_contable", "importe_efectos", "aporta", "categoria",
)
#: Una columna por categoría menos CUADRA (aporta 0) y SIN_EXPLICAR (`diferencia_sin_explicar`).
COLUMNAS_CATEGORIA = (
    "retesp_sin_efecto", "factura_final_retencion", "factura_sin_recargo",
    "otra_retencion_sin_efecto", "cobro_descuadrado", "cobro_otra_cuenta", "efecto_anulado",
    "efecto_sin_origen", "efecto_sin_origen_facturado", "asiento_sin_documento",
)


def _dominio():
    from etl_sigrid.domain import ventas_conciliacion

    return ventas_conciliacion


@cache
def _texto(nombre: str) -> str:
    ruta = SQL / nombre
    assert ruta.exists(), f"no existe {ruta.relative_to(RAIZ)}"
    return ruta.read_text(encoding="utf-8")


def _sql(nombre: str) -> str:
    sin = "\n".join(linea.split("--", 1)[0] for linea in _texto(nombre).splitlines())
    return re.sub(r"\s+", " ", sin).strip()


def _primer_drop(sql: str) -> int:
    """Donde se tira el primer objeto (no el `ON COMMIT DROP` de una tabla temporal)."""
    m = re.search(r"\bDROP (?:TABLE|VIEW) ", sql)
    assert m, "no se tira nada"
    return m.start()


def _create(nombre: str, objeto: str, clase: str = "TABLE") -> str:
    sql = _sql(nombre)
    cabecera = f"CREATE {clase} {objeto} AS"
    assert cabecera in sql, f"falta «{cabecera}» en {nombre}"
    inicio = sql.index(cabecera)
    return sql[inicio: sql.index(";", inicio)]


def _alias_final(create: str) -> tuple[str, ...]:
    """Los nombres del último SELECT de nivel 0 (los paréntesis se vacían)."""
    plano, nivel = [], 0
    for c in create:
        nivel -= c == ")"
        if nivel == 0:
            plano.append(c)
        nivel += c == "("
    final = "".join(plano)
    final = final[final.rindex("SELECT "):]
    final = final[: final.index(" FROM ")]
    return tuple(re.findall(r" AS (\w+)(?=,|$)", final))


# ===========================================================================
# R11-R13 · retenciones.apuntes_contables_cliente
# ===========================================================================


def test_f169_r11_apuntes_contables_cliente_columnas_y_clave() -> None:
    create = _create(SALDO, "retenciones.apuntes_contables_cliente")
    assert _alias_final(create) == COLUMNAS_APUNTES
    sql = _sql(SALDO)
    assert "ALTER TABLE retenciones.apuntes_contables_cliente ADD PRIMARY KEY (apunte_id);" in sql
    for indice in ("(cuenta_id)", "(asiento_id)"):
        assert re.search(r"CREATE INDEX \w+ ON retenciones\.apuntes_contables_cliente "
                         + re.escape(indice), sql), indice
    assert "FROM raw.apu a" in create
    assert "JOIN retenciones.cuentas_cliente" in create
    assert "(COALESCE(a.deb, 0) - COALESCE(a.hab, 0))::NUMERIC(18, 2) AS importe" in create


def test_f169_r11_el_case_de_la_clase_existe_una_vez() -> None:
    assert _sql(SALDO).count("THEN 'SALDO_INICIAL'") == 1
    assert "THEN 'SALDO_INICIAL'" in _create(SALDO, "retenciones.apuntes_contables_cliente")


def test_f169_r11_origen_del_apunte_por_rac_con_su_precedencia() -> None:
    sql = _sql(SALDO)
    assert "raw.rac" in sql and "d.tip = 11" in sql and "d.tip = 24" in sql
    create = _create(SALDO, "retenciones.apuntes_contables_cliente")
    caso = create[create.index("CASE WHEN da.factura_id IS NOT NULL"):]
    posiciones = [caso.index(f"'{o}'") for o in ("FACTURA", "COBRO", "OTRO_DOCUMENTO", "SIN_DOCUMENTO")]
    assert posiciones == sorted(posiciones)
    assert "maestro.centros_coste" in create


def test_f169_r11_guarda_de_dos_facturas_en_un_asiento_antes_de_tirar() -> None:
    sql = _sql(SALDO)
    guarda = sql[sql.index("DO $$"): sql.index("END $$;")]
    assert "num_facturas > 1" in guarda and "F-169 R11" in guarda
    assert sql.index("END $$;") < _primer_drop(sql)


def test_f169_r12_el_saldo_se_agrega_de_los_apuntes() -> None:
    create = _create(SALDO, "retenciones.saldo_contable_cliente")
    assert "FROM retenciones.apuntes_contables_cliente k" in create
    assert "raw.apu" not in create and "'Asiento de" not in create


def test_f169_r13_r32_ni_concepto_ni_usuario_en_los_apuntes() -> None:
    publicadas = _alias_final(_create(SALDO, "retenciones.apuntes_contables_cliente"))
    assert not {"concepto", "res", "tex", "usuario", "usu", "cif"} & set(publicadas)
    assert "a.tex" not in _sql(SALDO) and "r.usu" not in _sql(SALDO)


# ===========================================================================
# R3, R7, R8, R31 · ventas.cobro_agrupado_factura
# ===========================================================================


def test_f169_r3_cobro_agrupado_factura_columnas_y_clave() -> None:
    assert _alias_final(_create(AGRUPADO, "ventas.cobro_agrupado_factura")) == COLUMNAS_AGRUPADO
    sql = _sql(AGRUPADO)
    assert "ALTER TABLE ventas.cobro_agrupado_factura ADD PRIMARY KEY (efecto_id, hoja_id);" in sql
    assert re.search(r"CREATE UNIQUE INDEX \w+ ON ventas\.cobro_agrupado_factura "
                     r"\(efecto_id, factura_id\);", sql), "R3: una fila por efecto y factura"
    for cosa in ("WITH RECURSIVE", "raw.cypcyp", "tesoreria.fn_serie(", "IN ('AGR', 'DIV')"):
        assert cosa in sql, cosa


def test_f169_r7_solo_raices_sin_documento_propio() -> None:
    assert "COALESCE(b.conide, 0) = 0" in _sql(AGRUPADO)


def test_f169_r6_los_motivos_son_los_del_dominio() -> None:
    create = _create(AGRUPADO, "ventas.cobro_agrupado_factura")
    for motivo in _dominio().MOTIVOS_SIN_FACTURA:
        assert f"'{motivo}'" in create, motivo


def test_f169_r8_r31_las_guardas_van_antes_de_ningun_drop() -> None:
    sql = _sql(AGRUPADO)
    primer_drop = _primer_drop(sql)
    mensajes = re.findall(r"RAISE EXCEPTION '([^']*)'", sql[:primer_drop])
    assert sum("F-169 R31" in m for m in mensajes) == 1
    assert sum("F-169 R8" in m for m in mensajes) == 4, mensajes
    assert all(m.count("%") >= 2 for m in mensajes if "R8" in m), "el efecto y la cifra"
    assert "RAISE EXCEPTION" not in sql[primer_drop:]
    assert f"> {_dominio().MAX_SALTOS}" in sql


def test_f169_r31_las_dos_guardas_nombran_los_dos_objetos() -> None:
    for fichero in (AGRUPADO, CONCILIACION):
        sql = _sql(fichero)
        mensaje = re.search(r"RAISE EXCEPTION '(F-169 R31[^']*)'", sql)
        assert mensaje, fichero
        for objeto in ("raw.cypcyp", "retenciones.apuntes_contables_cliente"):
            assert objeto in mensaje.group(1), (fichero, objeto)
        assert sql.index(mensaje.group(1)) < _primer_drop(sql), fichero


def test_f169_r31_la_guarda_va_en_el_primer_sub_paso() -> None:
    """Decision (b) del humano (2026-12-11): R31 se comprueba ANTES de que ningun
    sub-paso tire nada, en un SQL propio que no construye nada."""
    from etl_sigrid.application.steps import build_ventas_step as paso

    primero = paso.SUB_PASOS[0]
    assert (primero.name, primero.sql_file, primero.target_table) == (
        "guarda_entrada", "00_guarda_entrada.sql", None)
    sql = _sql("ventas/00_guarda_entrada.sql")
    mensaje = re.search(r"RAISE EXCEPTION '(F-169 R31[^']*)'", sql)
    assert mensaje
    for objeto in ("raw.cypcyp", "retenciones.apuntes_contables_cliente"):
        assert f"to_regclass('{objeto}')" in sql and objeto in mensaje.group(1), objeto
    assert not re.search(r"\b(DROP|CREATE|TRUNCATE|INSERT|ALTER)\b", sql, re.IGNORECASE)


def test_f169_r3_r14_sub_pasos_en_su_sitio() -> None:
    from etl_sigrid.application.steps import build_ventas_step as paso

    nombres = [s.name for s in paso.SUB_PASOS]
    i = nombres.index("cobro_agrupado")
    assert nombres[i - 1: i + 2] == ["enlace", "cobro_agrupado", "vistas"]
    # F-099 mete sus tres sub-pasos de contratos delante de la guarda
    assert nombres[-6:] == ["contraste", "conciliacion_retencion", "contratos",
                            "partida_contrato", "documento_adjuntos_venta", "guardas"]
    por_nombre = {s.name: (s.sql_file, s.target_schema, s.target_table) for s in paso.SUB_PASOS}
    assert por_nombre["cobro_agrupado"] == (
        "04b_cobro_agrupado.sql", "ventas", "cobro_agrupado_factura")
    assert por_nombre["conciliacion_retencion"] == (
        "06d_conciliacion_retencion.sql", "ventas", "retencion_conciliacion")
    doc = paso.__doc__ or ""
    for cosa in ("04b_cobro_agrupado.sql", "06d_conciliacion_retencion.sql", "F-169", "cypcyp"):
        assert cosa in doc, cosa
    assert paso.BuildVentasStep(None).depends_on == ["ingest_raw"]  # type: ignore[arg-type]


# ===========================================================================
# R9, R10 · las vistas del cobro
# ===========================================================================


def test_f169_r9_cinco_columnas_al_final_de_v_factura_cobro() -> None:
    vista = _create(VISTAS, "ventas.v_factura_cobro", "VIEW")
    columnas = _alias_final(vista)
    assert columnas[:6] == ("factura_id", "emitido", "cobrado", "pendiente", "num_efectos",
                            "ultima_fecha_cobro"), "lo de F-040 no se mueve"
    assert columnas[6:] == COLUMNAS_COBRO
    assert "FROM ventas.cobro_agrupado_factura a" in vista
    assert "e.importe * a.fraccion" in vista
    assert vista.count("e.estado_tesoreria <> 'BAJA'") == 2, "BAJA no suma en ninguna de las dos"


def test_f169_r10_el_seguimiento_usa_los_totales_con_el_mismo_case() -> None:
    vista = _create(VISTAS, "ventas.v_seguimiento_certificacion", "VIEW")
    assert "SUM(c.cobrado_total) AS cobrado" in vista
    assert "SUM(c.pendiente_total) AS pendiente" in vista
    assert "SUM(c.cobrado)" not in vista and "SUM(c.pendiente)" not in vista
    assert ("WHEN COALESCE(p.cobrado, 0) < COALESCE(p.emitido, 0) - 0.01 THEN 'COBRADA_PARCIAL'"
            in vista), "el CASE de F-040 no cambia"


def test_f169_r9_no_se_reintroduce_la_vista_retirada_por_f175() -> None:
    assert "CREATE VIEW ventas.v_contraste_certificado_obra" not in _texto(VISTAS)


# ===========================================================================
# R27 · ventas.retencion_factura
# ===========================================================================


def test_f169_r27_agrupado_al_final_de_retencion_factura() -> None:
    create = _create(FACTURA, "ventas.retencion_factura")
    assert _alias_final(create)[-3:] == ("motivo", "agrupado_viva", "agrupado_liquidada")
    assert "ventas.cobro_agrupado_factura" in create and "m.importe * a.fraccion" in create


def test_f169_r27_cuenta_y_cliente_salen_de_06b() -> None:
    sql = _sql(FACTURA)
    assert re.findall(r"CREATE (?:TABLE|VIEW) (\S+) AS", sql) == ["ventas.retencion_factura"]
    assert "ventas.retencion_cuenta" not in sql and "ventas.v_retencion_cliente" not in sql


# ===========================================================================
# R14-R26 · la conciliación
# ===========================================================================


def test_f169_r14_conciliacion_columnas_clave_y_unicas_por_tipo() -> None:
    assert _alias_final(_create(CONCILIACION, "ventas.retencion_conciliacion")) == COLUMNAS_CONCILIACION
    sql = _sql(CONCILIACION)
    assert "ALTER TABLE ventas.retencion_conciliacion ADD PRIMARY KEY (partida_id);" in sql
    unicas = re.findall(r"CREATE UNIQUE INDEX \w+ ON ventas\.retencion_conciliacion (.*?);", sql)
    tipos = " ".join(unicas)
    for tipo in _dominio().TIPOS_PARTIDA:
        assert f"'{tipo}'" in tipos, tipo
    assert "retenciones.v_cuadre_cliente" in sql


def test_f169_r14_r16_r21_las_categorias_son_las_del_dominio() -> None:
    sql = _sql(CONCILIACION)
    cuerpo = sql[: sql.index("CREATE TABLE ventas.retencion_cuenta AS")]
    for categoria in _dominio().CATEGORIAS:
        assert f"'{categoria}'" in cuerpo, categoria
    caso = cuerpo[cuerpo.index("'RETESP_SIN_EFECTO'") - 200:]
    orden = [caso.index(f"'{c}'") for c in (
        "RETESP_SIN_EFECTO", "FACTURA_FINAL_RETENCION", "FACTURA_SIN_RECARGO",
        "OTRA_RETENCION_SIN_EFECTO")]
    assert orden == sorted(orden), "la precedencia de R16"


def test_f169_r15_guarda_de_la_suma_despues_de_construir() -> None:
    sql = _sql(CONCILIACION)
    mensaje = re.search(r"RAISE EXCEPTION '(F-169 R15[^']*)'", sql)
    assert mensaje and mensaje.group(1).count("%") >= 4, "la cuenta y las dos cifras"
    assert sql.index("CREATE TABLE ventas.retencion_conciliacion AS") < sql.index(mensaje.group(1))


def test_f169_r22_la_obra_del_efecto_derivado_es_la_de_sus_facturas() -> None:
    assert "ventas.cobro_agrupado_factura" in _sql(CONCILIACION)


def test_f169_r24_retencion_cuenta_gana_una_columna_por_categoria_al_final() -> None:
    from tests.test_f104_ventas_retencion import COLUMNAS_CUENTA

    create = _create(CONCILIACION, "ventas.retencion_cuenta")
    assert COLUMNAS_CUENTA[-10:] == COLUMNAS_CATEGORIA
    assert _alias_final(create) == COLUMNAS_CUENTA
    for categoria, columna in zip(_dominio().CATEGORIAS[1:-1], COLUMNAS_CATEGORIA, strict=True):
        assert columna == categoria.lower()
        assert f"FILTER (WHERE c.categoria = '{categoria}')" in create, categoria
    assert "FILTER (WHERE c.categoria = 'SIN_EXPLICAR')" in create
    assert "retencion_sin_efecto - x.viva_sin_factura" not in create, "la fórmula de F-104, fuera"


def test_f169_r25_v_retencion_cliente_suma_las_mismas() -> None:
    from tests.test_f104_ventas_retencion import COLUMNAS_CLIENTE

    vista = _create(CONCILIACION, "ventas.v_retencion_cliente", "VIEW")
    assert _alias_final(vista) == COLUMNAS_CLIENTE
    assert COLUMNAS_CLIENTE[-10:] == COLUMNAS_CATEGORIA
    for columna in (*COLUMNAS_CATEGORIA, "diferencia_sin_explicar"):
        assert f"SUM(rc.{columna})" in vista, columna


def test_f169_r26_v_retencion_obra() -> None:
    vista = _create(CONCILIACION, "ventas.v_retencion_obra", "VIEW")
    assert _alias_final(vista) == ("obra_id", "importe_contable", "importe_efectos",
                                   *COLUMNAS_CATEGORIA, "diferencia_sin_explicar")
    assert "FROM ventas.retencion_conciliacion c" in vista and "GROUP BY c.obra_id" in vista


# ===========================================================================
# R28, R32 · frontera y nada personal
# ===========================================================================


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True,
                          encoding="utf-8", check=False)


def test_f169_r28_sin_diff_en_tesoreria_ni_en_retenciones_salvo_08() -> None:
    """Solo vigila en la rama de F-169, como las fronteras de F-040, F-104 y F-160."""
    if shutil.which("git") is None:
        pytest.skip("R28: sin git")
    rama = _git("branch", "--show-current").stdout.strip()
    if not rama.startswith("feature/F-169-"):
        pytest.skip(f"R28: solo vigila en la rama de F-169, no en `{rama}`")
    base = _git("merge-base", "main", "HEAD")
    if base.returncode != 0 or not base.stdout.strip():
        pytest.skip("R28: sin `main` con la que comparar")
    ruta = "etl_sigrid/infrastructure/postgres/sql/"
    diff = _git("diff", "--name-only", base.stdout.strip(), "--", ruta + "tesoreria",
                ruta + "retenciones", ruta + "ventas/00_setup.sql", ruta + "ventas/06c_contraste.sql",
                "config/hipotesis_caja.yaml", "infra/sql/02_roles.sql")
    assert diff.returncode == 0, diff.stderr
    assert set(diff.stdout.split()) <= {ruta + SALDO}, diff.stdout


@pytest.mark.parametrize("fichero", [AGRUPADO, CONCILIACION])
def test_f169_r32_nada_personal_en_lo_publicado(fichero: str) -> None:
    sql = _sql(fichero).lower()
    for vetado in ("cif", "usu", ".tex", ".res ", "concepto", "nombre_cliente_"):
        if vetado == ".res " and fichero == CONCILIACION:
            continue  # `cue.res`: el nombre de la cuenta contable, publico desde F-104
        assert vetado not in sql, vetado
    for columna in (*COLUMNAS_AGRUPADO, *COLUMNAS_CONCILIACION, *COLUMNAS_CATEGORIA, *COLUMNAS_COBRO):
        assert not columna.startswith(dom.PREFIJOS_PROHIBIDOS_EN_VENTAS), columna


@pytest.mark.parametrize("fichero", [AGRUPADO, CONCILIACION])
def test_f169_cabecera_con_ruta_y_lectura(fichero: str) -> None:
    texto = _texto(fichero)
    assert texto.splitlines()[0] == f"-- etl_sigrid/infrastructure/postgres/sql/{fichero}"
    assert "F-169" in texto and "Lee de" in texto and "Escribe en" in texto
