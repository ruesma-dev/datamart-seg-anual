# tests/test_f176_sql.py
"""
F-176 · El SQL del historial de procesos de los efectos, sobre su TEXTO.

Los SQL construyen tablas en un Postgres compartido con producción, así que
aquí no se ejecutan: se leen. Mismo criterio que `tests/test_f037_sql.py` y
`tests/test_f085_sql.py`.

LO QUE ESTE FICHERO DEFIENDE, por orden de lo que costaría un error:

1. **Ningún paso de un efecto de personal llega a `tesoreria.efecto_procesos`**
   (R2, R6, R7): la general se hereda de `tesoreria.efectos` por JOIN y la
   guarda `DO` lo comprueba con tres cuentas antes de publicar.
2. **El criterio de personal no se copia** (R3): ni `03b` ni `03c` escriben la
   regex de cuentas, `natide` ni los tipos 43 y 306.
3. **Los literales de cada paso son los de F-085** (R13, R14): la hora, el
   login y el orden de la cadena, comparados con `domain/documento_procesos.py`.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

from etl_sigrid.domain import efecto_procesos as dom

RAIZ = Path(__file__).resolve().parents[1]
DIRECTORIO_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
DIR_TESORERIA = DIRECTORIO_SQL / "tesoreria"
RUTA_SETUP = DIR_TESORERIA / "00_setup.sql"
RUTA_COMPLETO = DIR_TESORERIA / "03b_efecto_procesos_completo.sql"
RUTA_GENERAL = DIR_TESORERIA / "03c_efecto_procesos_general.sql"
RUTA_PROCESOS_F085 = DIRECTORIO_SQL / "compras" / "12_documento_procesos.sql"

TABLA_COMPLETA = f"{dom.ESQUEMA_RESTRINGIDO}.efecto_procesos"
TABLA_GENERAL = f"{dom.ESQUEMA_GENERAL}.efecto_procesos"

#: Las columnas de R9, en su orden. La restringida lleva además `restringido`.
COLUMNAS_GENERAL = (
    "paso_id", "efecto_id", "sentido", "codigo_efecto",
    "proceso_id", "proceso",
    "estado_origen_id", "estado_origen_codigo", "estado_origen",
    "estado_destino_id", "estado_destino_codigo", "estado_destino",
    "usuario", "nombre_usuario", "fecha", "hora", "momento",
    "asiento_id", "orden", "es_ultimo", "encaja_con_anterior",
    "dias_desde_anterior",
)
COLUMNAS_COMPLETO = (*COLUMNAS_GENERAL, "restringido")


@cache
def _sql(ruta: Path) -> str:
    assert ruta.exists(), f"SQL no encontrado: {ruta}"
    return ruta.read_text(encoding="utf-8")


def _sin_comentarios(texto: str) -> str:
    """El texto ejecutable: sin comentarios `--` (de línea o al final de una)."""
    return "\n".join(re.sub(r"--.*$", "", linea) for linea in texto.splitlines())


def _compacto(texto: str) -> str:
    return re.sub(r"\s+", " ", _sin_comentarios(texto)).strip()


def _ejecutable(ruta: Path) -> str:
    return _compacto(_sql(ruta))


def _sin_comment_on(ruta: Path) -> str:
    """El ejecutable sin las sentencias `COMMENT ON ... IS '...';` (prosa)."""
    return re.sub(r"COMMENT ON .*?';", "", _ejecutable(ruta))


def _cuerpo_tabla(tabla: str) -> str:
    m = re.search(
        rf"CREATE TABLE IF NOT EXISTS {re.escape(tabla)} \((.*?)\);", _ejecutable(RUTA_SETUP)
    )
    assert m, f"falta el CREATE TABLE IF NOT EXISTS de {tabla} en 00_setup.sql (R16)"
    return m.group(1)


def _columnas_de_tabla(tabla: str) -> list[str]:
    columnas = []
    for trozo in re.split(r",(?![^()]*\))", _cuerpo_tabla(tabla)):
        nombre = trozo.strip().split(" ")[0]
        if nombre and nombre.upper() != "PRIMARY":
            columnas.append(nombre)
    return columnas


# ===========================================================================
# R9, R16 · las dos tablas, en `00_setup.sql`, sin DROP
# ===========================================================================

@pytest.mark.parametrize(
    ("tabla", "columnas"),
    [(TABLA_COMPLETA, COLUMNAS_COMPLETO), (TABLA_GENERAL, COLUMNAS_GENERAL)],
    ids=["completa", "general"],
)
def test_f176_r9_columnas_en_su_orden(tabla: str, columnas: tuple) -> None:
    assert _columnas_de_tabla(tabla) == list(columnas)


@pytest.mark.parametrize("tabla", [TABLA_COMPLETA, TABLA_GENERAL])
def test_f176_r9_la_clave_es_el_paso(tabla: str) -> None:
    cuerpo = _cuerpo_tabla(tabla)
    assert re.match(r"\s*paso_id INTEGER PRIMARY KEY,", cuerpo), "clave `paso_id` (R9)"
    assert cuerpo.count("PRIMARY KEY") == 1


def test_f176_r9_tipos_iguales_en_completa_y_general() -> None:
    """La general es la completa sin `restringido`: mismos tipos, mismo orden."""
    completa = _cuerpo_tabla(TABLA_COMPLETA)
    general = _cuerpo_tabla(TABLA_GENERAL)
    corte = completa.index(", restringido ")
    assert completa[:corte].strip() == general.strip()
    assert completa[corte:].strip() == ", restringido BOOLEAN NOT NULL"


def test_f176_r9_los_tipos_de_la_cartera() -> None:
    """`sentido` y `codigo_efecto` con los tipos de `tesoreria.efectos`."""
    cuerpo = _cuerpo_tabla(TABLA_GENERAL)
    for fragmento in (
        "efecto_id INTEGER NOT NULL",
        "sentido VARCHAR(5) NOT NULL",
        "codigo_efecto VARCHAR(24)",
        "fecha DATE",
        "hora TIME",
        "momento TIMESTAMP",
        "orden INTEGER NOT NULL",
        "es_ultimo BOOLEAN NOT NULL",
        "encaja_con_anterior BOOLEAN",
        "dias_desde_anterior NUMERIC",
    ):
        assert fragmento in cuerpo, f"falta «{fragmento}» (R9)"


@pytest.mark.parametrize("tabla", [TABLA_COMPLETA, TABLA_GENERAL])
@pytest.mark.parametrize("columnas", ["efecto_id, orden", "usuario", "fecha"])
def test_f176_r16_los_indices(tabla: str, columnas: str) -> None:
    assert re.search(
        rf"CREATE INDEX IF NOT EXISTS \w+ ON {re.escape(tabla)} \({columnas}\);",
        _ejecutable(RUTA_SETUP),
    ), f"{tabla} necesita índice en ({columnas}) (R16)"


def test_f176_r16_los_nombres_de_indice_no_se_repiten() -> None:
    nombres = re.findall(r"CREATE INDEX IF NOT EXISTS (\w+) ON", _ejecutable(RUTA_SETUP))
    assert len(nombres) == len(set(nombres)), "un índice repetido no se crearía (R16)"


def test_f176_r16_las_tablas_van_tras_los_recuentos() -> None:
    """Bloque nuevo tras `efectos_restringidos_mes` y delante de F-140."""
    compacto = _ejecutable(RUTA_SETUP)
    i_mes = compacto.index("CREATE TABLE IF NOT EXISTS tesoreria.efectos_restringidos_mes (")
    i_completa = compacto.index(f"CREATE TABLE IF NOT EXISTS {TABLA_COMPLETA} (")
    i_general = compacto.index(f"CREATE TABLE IF NOT EXISTS {TABLA_GENERAL} (")
    i_f140 = compacto.index("CREATE OR REPLACE FUNCTION tesoreria.fn_plazo_reconocido(")
    assert i_mes < i_completa < i_general < i_f140


def test_f176_r16_la_cabecera_del_setup_cuenta_cinco_tablas() -> None:
    cabecera = _sql(RUTA_SETUP).split("CREATE SCHEMA", 1)[0]
    assert "Cinco tablas" in cabecera and "Tres tablas" not in cabecera
    assert "03b_efecto_procesos_completo.sql" in cabecera
    assert "03c_efecto_procesos_general.sql" in cabecera


def test_f176_r16_el_setup_no_dropea_ni_concede() -> None:
    ejecutable = _ejecutable(RUTA_SETUP).upper()
    assert "DROP TABLE" not in ejecutable
    assert not re.search(r"\bGRANT\b|\bREVOKE\b", ejecutable)


# ===========================================================================
# R18 · las dos tablas caen en sus esquemas, con su régimen de permisos
# ===========================================================================

def _lista(valor: str) -> set[str]:
    return {e.strip() for e in valor.split(",") if e.strip()}


def test_f176_r18_las_tablas_estan_en_sus_dos_esquemas_y_en_ninguno_mas() -> None:
    creadas = set(re.findall(
        r"CREATE TABLE IF NOT EXISTS (\w+)\.efecto_procesos \(", _ejecutable(RUTA_SETUP)
    ))
    assert creadas == {dom.ESQUEMA_GENERAL, dom.ESQUEMA_RESTRINGIDO}


def test_f176_r18_el_regimen_de_los_dos_esquemas_no_cambia() -> None:
    """`tesoreria` al estándar, `tesoreria_restringida` vetada al estándar y del
    autorizado; los perfiles restringido, administrativo y postventa no leen
    ninguna de las dos (el administrativo es el restringido más columnas de
    `personal`)."""
    from config import settings as s

    consumo = _lista(s.DEFAULT_CONSUMPTION_SCHEMAS)
    vetados = _lista(s.DEFAULT_VETOED_SCHEMAS)
    autorizado = _lista(s.DEFAULT_RESTRICTED_SCHEMAS)
    assert dom.ESQUEMA_GENERAL in consumo and dom.ESQUEMA_GENERAL not in vetados
    assert dom.ESQUEMA_RESTRINGIDO in vetados and dom.ESQUEMA_RESTRINGIDO in autorizado
    assert dom.ESQUEMA_RESTRINGIDO not in consumo
    for perfil in (s.DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS, s.DEFAULT_PERFIL_POSTVENTA_SCHEMAS):
        assert not _lista(perfil) & {dom.ESQUEMA_GENERAL, dom.ESQUEMA_RESTRINGIDO}


def test_f176_r18_ni_grants_ni_settings_nombran_el_historial() -> None:
    """R18: no se tocan; el régimen les llega por esquema, no por objeto."""
    for ruta in (
        RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "grants.py",
        RAIZ / "config" / "settings.py",
    ):
        assert "efecto_procesos" not in ruta.read_text(encoding="utf-8"), ruta.name


# ===========================================================================
# 03b · la COMPLETA: R1, R3, R4, R9-R15
# ===========================================================================

def _completo() -> str:
    return _sin_comment_on(RUTA_COMPLETO)


def _f085() -> str:
    return _compacto(_sql(RUTA_PROCESOS_F085))


def test_f176_r16_la_completa_es_truncate_mas_insert_sin_drop() -> None:
    compacto = _completo()
    assert f"TRUNCATE {TABLA_COMPLETA};" in compacto
    assert compacto.index(f"TRUNCATE {TABLA_COMPLETA};") < compacto.index(
        f"INSERT INTO {TABLA_COMPLETA} ("
    )
    for prohibido in ("DROP ", "CREATE TABLE", "GRANT ", "REVOKE "):
        assert prohibido not in compacto.upper(), f"`{prohibido.strip()}` en 03b (R16)"


def test_f176_r9_la_completa_inserta_sus_columnas_en_orden() -> None:
    m = re.search(rf"INSERT INTO {re.escape(TABLA_COMPLETA)} \((.*?)\)", _completo())
    assert m, "falta el INSERT de la completa (R1)"
    assert [c.strip() for c in m.group(1).split(",")] == list(COLUMNAS_COMPLETO)


def _select_final(compacto: str) -> list[str]:
    """Los alias del SELECT exterior, en su orden (como `test_f085_r7`)."""
    select_final = compacto[compacto.rindex(") SELECT ") : compacto.index(" FROM ordenados o")]
    select_final += " FROM"
    alias = re.findall(r"(?:AS (\w+)|o\.(\w+))\s*(?:,|FROM)", select_final)
    return [a or b for a, b in alias]


def test_f176_r9_el_select_da_las_columnas_en_el_orden_del_insert() -> None:
    assert _select_final(_completo()) == list(COLUMNAS_COMPLETO)


def test_f176_r1_r4_solo_pasos_de_un_efecto_de_la_cartera() -> None:
    """JOIN (no LEFT JOIN) a la cartera completa: sin efecto, fuera (D6)."""
    compacto = _completo()
    assert re.search(
        r"FROM raw\.rac r JOIN tesoreria_restringida\.efectos e ON e\.efecto_id = r\.conide ",
        compacto,
    ), "R1/R4: el paso entra por su efecto de la cartera"
    assert "LEFT JOIN tesoreria_restringida.efectos" not in compacto
    assert "JOIN raw.con c ON c.ide = r.conide" in compacto, "el tipo del efecto, para traducir"
    assert "LEFT JOIN raw.con " not in compacto


def test_f176_r1_la_marca_se_lee_de_la_cartera() -> None:
    """D4: `restringido` es el del efecto, leído; nunca recalculado (R3)."""
    compacto = _completo()
    assert "e.restringido AS restringido" in compacto
    assert re.search(r"o\.restringido\s*FROM ordenados o", compacto), "la última columna"


def test_f176_r10_sentido_y_codigo_de_la_cartera() -> None:
    compacto = _completo()
    assert "e.sentido AS sentido" in compacto
    assert "e.codigo_efecto AS codigo_efecto" in compacto


#: Los literales del criterio de PERSONAL que viven en `domain/tesoreria.py`,
#: `01` y la guarda de `02`. Ninguno puede aparecer en el SQL del historial.
def _criterio_de_personal() -> tuple[str, ...]:
    from etl_sigrid.domain import tesoreria as dom_tes

    return (
        dom_tes.REGEX_CUENTA_RESTRINGIDA,
        "natide",
        "raw.pag",
        "raw.cob",
        "motivo_restriccion",
        rf"\b{dom_tes.TIP_TERCERO_EMPLEADO}\b",
        rf"\b{dom_tes.TIP_DOCUMENTO_NOMINA}\b",
    )


@pytest.mark.parametrize("ruta", [RUTA_COMPLETO, RUTA_GENERAL], ids=lambda r: r.name)
def test_f176_r3_ninguno_de_los_dos_escribe_el_criterio_de_personal(ruta: Path) -> None:
    ejecutable = _ejecutable(ruta)
    regex_cuentas = _criterio_de_personal()[0]
    assert regex_cuentas not in ejecutable, "la regex de cuentas de F-135 (R3)"
    assert not re.search(r"\b640\b", ejecutable), "un prefijo de cuenta de personal (R3)"
    for literal in _criterio_de_personal()[1:5]:
        assert literal not in ejecutable, f"«{literal}» en {ruta.name} (R3)"
    for patron in _criterio_de_personal()[5:]:
        assert not re.search(patron, ejecutable), f"el tipo {patron} en {ruta.name} (R3)"


def test_f176_r11_los_estados_se_traducen_por_la_pareja() -> None:
    compacto = _completo()
    uniones = re.findall(r"JOIN raw\.conest (\w+) ON ([^J]*?)(?= LEFT JOIN| ;|;)", compacto)
    assert [a for a, _ in uniones] == ["eo", "ed"], "dos traducciones: origen y destino"
    assert re.search(
        r"LEFT JOIN raw\.conest eo ON eo\.tip = o\.tip_efecto AND eo\.est = o\.estado_origen_id",
        compacto,
    )
    assert re.search(
        r"LEFT JOIN raw\.conest ed ON ed\.tip = o\.tip_efecto AND ed\.est = o\.estado_destino_id",
        compacto,
    )
    assert compacto.count("raw.conest") == 2, "nunca solo por el estado (R11)"
    assert "c.tip AS tip_efecto" in compacto, "el tipo es el del propio efecto (`con.tip`)"
    for fragmento in (
        "eo.cod::TEXT AS estado_origen_codigo", "eo.res::TEXT AS estado_origen",
        "ed.cod::TEXT AS estado_destino_codigo", "ed.res::TEXT AS estado_destino",
    ):
        assert fragmento in compacto, f"falta «{fragmento}» (R11)"


def test_f176_r11_no_depende_de_compras() -> None:
    """`compras` se construye DESPUÉS de `tesoreria`: ni una función suya."""
    assert "compras." not in _completo()
    assert "compras." not in _sin_comment_on(RUTA_GENERAL)


def test_f176_r12_proceso_fuera_de_catalogo() -> None:
    compacto = _completo()
    assert "NULLIF(r.conproide, 0) AS proceso_id" in compacto
    assert "BTRIM(r.res) AS proceso" in compacto


def test_f176_r15_el_asiento() -> None:
    assert "NULLIF(r.asiide, 0) AS asiento_id" in _completo()


def test_f176_r13_la_fecha_con_la_funcion_de_tesoreria() -> None:
    compacto = _completo()
    assert "tesoreria.fn_fecha(r.fec) AS fecha" in compacto
    assert "p.fecha + p.hora AS momento" in compacto


def _trozo(compacto: str, desde: str, hasta: str) -> str:
    inicio = compacto.index(desde)
    return compacto[inicio : compacto.index(hasta, inicio) + len(hasta)]


def test_f176_r13_la_hora_es_literalmente_la_de_f085() -> None:
    """`hora_sigrid`: el mismo CASE que `compras/12` (que `test_f085_r10` fija
    contra el dominio). Si uno cambia y el otro no, falla aquí."""
    desde, hasta = "CASE WHEN r.hor BETWEEN", "AS hora"
    assert _trozo(_completo(), desde, hasta) == _trozo(_f085(), desde, hasta)


def test_f176_r13_la_hora_valida_es_la_del_dominio() -> None:
    from etl_sigrid.domain.documento_procesos import hora_sigrid

    compacto = _completo()
    assert re.search(
        r"CASE WHEN r\.hor BETWEEN 1 AND 235959 AND \(r\.hor / 100\) % 100 < 60 "
        r"AND r\.hor % 100 < 60 THEN make_time\(",
        compacto,
    )
    # Los extremos que el CASE escribe, con el oráculo:
    assert hora_sigrid(0) is None and hora_sigrid(1) is not None
    assert hora_sigrid(235959) is not None and hora_sigrid(240000) is None
    assert hora_sigrid(1060) is None and hora_sigrid(6000) is None


def test_f176_r13_el_orden_de_la_cadena_es_el_de_f085_por_efecto() -> None:
    compacto = _completo()
    ventana = (
        "WINDOW w AS (PARTITION BY p.efecto_id "
        "ORDER BY p.fecha NULLS LAST, p.hora NULLS LAST, p.paso_id)"
    )
    assert ventana in compacto, "el orden y el desempate de `encadenar` (R13)"
    assert ventana.replace("efecto_id", "documento_id") in _f085(), "y es el de F-085"
    assert "ROW_NUMBER() OVER w AS orden" in compacto
    assert "COUNT(*) OVER (PARTITION BY p.efecto_id) AS n_pasos" in compacto
    assert "(o.orden = o.n_pasos) AS es_ultimo" in compacto
    assert "o.orden::INT AS orden" in compacto


@pytest.mark.parametrize(
    "fragmento",
    [
        "LAG(p.estado_destino_id) OVER w AS destino_anterior",
        "LAG(p.fecha + p.hora) OVER w AS momento_anterior",
        "CASE WHEN o.orden = 1 THEN NULL ELSE o.estado_origen_id "
        "IS NOT DISTINCT FROM o.destino_anterior END AS encaja_con_anterior",
        "ROUND(EXTRACT(EPOCH FROM (o.momento - o.momento_anterior))::NUMERIC / 86400, 2) "
        "AS dias_desde_anterior",
    ],
)
def test_f176_r13_encaja_y_dias_como_f085(fragmento: str) -> None:
    assert fragmento in _completo(), f"falta «{fragmento}» (R13)"
    assert fragmento in _f085(), f"F-085 ya no dice «{fragmento}»: muévelos juntos"


def test_f176_r14_el_login_y_el_nombre_como_f085() -> None:
    desde, hasta = "WITH usuarios AS (", "GROUP BY UPPER(BTRIM(u.cod)) )"
    assert _trozo(_completo(), desde, hasta) == _trozo(_f085(), desde, hasta)
    compacto = _completo()
    assert "LEFT JOIN usuarios us ON us.login_norm = UPPER(BTRIM(r.usu))" in compacto
    assert "r.usu AS usuario" in compacto, "el login tal cual (R14)"
    assert "NULLIF(BTRIM(us.nombre), '') AS nombre_usuario" in compacto


def test_f176_r14_el_login_se_normaliza_como_el_dominio() -> None:
    from etl_sigrid.domain.documento_procesos import normalizar_login

    assert normalizar_login("  abc ") == "ABC" and normalizar_login("   ") is None
    assert "WHERE BTRIM(u.cod) <> ''" in _completo(), "un login en blanco no casa"


def test_f176_r14_ni_dni_ni_empleado_ni_credenciales() -> None:
    from etl_sigrid.domain.documento_procesos import COLUMNAS_CREDENCIALES_USU

    compacto = _completo().lower()
    for prohibido in ("dni", "raw.emp", "codemp", "empleado", "personal."):
        assert prohibido not in compacto, f"`{prohibido}` no entra (R14, D2)"
    usadas = set(re.findall(r"\bu\.(\w+)", _completo()))
    assert usadas == {"cod", "res"}, f"de `raw.usu`, solo login y nombre: {usadas}"
    assert not usadas & COLUMNAS_CREDENCIALES_USU


def test_f176_r13_el_sql_remite_a_sus_oraculos() -> None:
    texto = _sql(RUTA_COMPLETO)
    assert "domain/documento_procesos.py" in texto and "domain/efecto_procesos.py" in texto
    assert "12_documento_procesos.sql" in texto, "dice de dónde copia las reglas"


def test_f176_r1_la_completa_lleva_su_comentario() -> None:
    texto = _ejecutable(RUTA_COMPLETO)
    m = re.search(rf"COMMENT ON TABLE {re.escape(TABLA_COMPLETA)} IS '(.*?)';", texto)
    assert m, "la tabla se explica en el catálogo"
    assert "F-176" in m.group(1) and "restringido" in m.group(1)


# ===========================================================================
# 03c · la GENERAL y su guarda: R2, R6, R7
# ===========================================================================

def _general() -> str:
    return _sin_comment_on(RUTA_GENERAL)


def _insert_general() -> str:
    """Del TRUNCATE al final del INSERT, sin la guarda."""
    compacto = _general()
    return compacto[: compacto.index("DO $$")]


def _guarda() -> str:
    compacto = _general()
    return compacto[compacto.index("DO $$") :]


def test_f176_r16_la_general_es_truncate_mas_insert_sin_drop() -> None:
    compacto = _general()
    assert f"TRUNCATE {TABLA_GENERAL};" in compacto
    assert compacto.index(f"TRUNCATE {TABLA_GENERAL};") < compacto.index(
        f"INSERT INTO {TABLA_GENERAL} ("
    )
    for prohibido in ("DROP ", "CREATE TABLE", "GRANT ", "REVOKE "):
        assert prohibido not in compacto.upper(), f"`{prohibido.strip()}` en 03c (R16)"


def test_f176_r2_la_general_inserta_sus_columnas_sin_la_marca() -> None:
    m = re.search(rf"INSERT INTO {re.escape(TABLA_GENERAL)} \((.*?)\)", _general())
    assert m, "falta el INSERT de la general (R2)"
    assert [c.strip() for c in m.group(1).split(",")] == list(COLUMNAS_GENERAL)


def test_f176_r2_copia_cada_columna_de_la_completa_en_su_orden() -> None:
    insert = _insert_general()
    m = re.search(r"\) SELECT (.*?) FROM tesoreria_restringida\.efecto_procesos p ", insert)
    assert m, "la general sale de la completa (R2)"
    assert [c.strip() for c in m.group(1).split(",")] == [f"p.{c}" for c in COLUMNAS_GENERAL]


def test_f176_r2_la_pertenencia_se_hereda_de_la_cartera_general() -> None:
    """D5: JOIN a `tesoreria.efectos` (ya guardada en `02` desde `raw`), y NO un
    filtro por la marca: el criterio se escribe una vez."""
    insert = _insert_general()
    assert re.search(
        r"FROM tesoreria_restringida\.efecto_procesos p "
        r"JOIN tesoreria\.efectos g ON g\.efecto_id = p\.efecto_id\s?;",
        insert,
    ), "la general de pasos es la de efectos (R2)"
    assert "LEFT JOIN" not in insert
    assert "WHERE" not in insert, "ni un filtro propio: la pertenencia es el JOIN"
    assert "restringido" not in insert, "la marca no decide la general: la decide `02`"


def test_f176_r6_la_guarda_va_detras_del_insert() -> None:
    compacto = _general()
    assert compacto.count("DO $$") == 1
    assert compacto.index(f"INSERT INTO {TABLA_GENERAL} (") < compacto.index("DO $$")
    assert compacto.rstrip().endswith("END $$;"), "la guarda es lo último del fichero"


def test_f176_r6_a_ningun_paso_de_un_efecto_marcado() -> None:
    """(a) lee la MARCA de la cartera completa."""
    assert (
        "SELECT count(*) INTO v_personal FROM tesoreria.efecto_procesos g "
        "JOIN tesoreria_restringida.efectos r ON r.efecto_id = g.efecto_id "
        "WHERE r.restringido;"
    ) in _guarda()


def test_f176_r6_b_ningun_paso_fuera_de_la_cartera_general() -> None:
    """(b) lee la TABLA general: si alguien quitara el JOIN, lo caza."""
    assert (
        "SELECT count(*) INTO v_huerfanos FROM tesoreria.efecto_procesos g "
        "WHERE NOT EXISTS (SELECT 1 FROM tesoreria.efectos e WHERE e.efecto_id = g.efecto_id);"
    ) in _guarda()


def test_f176_r6_c_general_mas_restringidos_es_la_completa() -> None:
    guarda = _guarda()
    assert "SELECT count(*) INTO v_general FROM tesoreria.efecto_procesos;" in guarda
    assert (
        "SELECT count(*), count(*) FILTER (WHERE restringido) INTO v_completo, v_restringidos "
        "FROM tesoreria_restringida.efecto_procesos;"
    ) in guarda


def test_f176_r7_cualquiera_de_las_tres_lanza_con_las_cifras() -> None:
    guarda = _guarda()
    assert (
        "IF v_personal <> 0 OR v_huerfanos <> 0 "
        "OR v_general + v_restringidos <> v_completo THEN RAISE EXCEPTION"
    ) in guarda
    m = re.search(r"RAISE EXCEPTION '(efecto_procesos_general: [^']*)'((?:, \w+)+);", guarda)
    assert m, "un RAISE con el nombre del fichero y las cifras (R7)"
    assert m.group(1).count("%") == 5
    assert [v.strip() for v in m.group(2).split(",") if v.strip()] == [
        "v_personal", "v_huerfanos", "v_general", "v_restringidos", "v_completo",
    ]
    assert guarda.count("RAISE EXCEPTION") == 1


def test_f176_r7_la_guarda_declara_sus_cuentas() -> None:
    guarda = _guarda()
    for variable in ("v_personal", "v_huerfanos", "v_general", "v_completo", "v_restringidos"):
        assert re.search(rf"{variable} BIGINT;", guarda), f"falta {variable} (R6)"


def test_f176_r6_la_guarda_no_recalcula_el_criterio() -> None:
    """D5-a: hereda; recalcularlo seria la tercera copia del criterio."""
    guarda = _guarda()
    assert "raw." not in guarda


def test_f176_r2_la_general_lleva_su_comentario() -> None:
    texto = _ejecutable(RUTA_GENERAL)
    m = re.search(rf"COMMENT ON TABLE {re.escape(TABLA_GENERAL)} IS '(.*?)';", texto)
    assert m, "la tabla se explica en el catalogo"
    assert "F-176" in m.group(1) and "tesoreria_restringida.efecto_procesos" in m.group(1)


def test_f176_r2_el_sql_remite_a_su_oraculo() -> None:
    texto = _sql(RUTA_GENERAL)
    assert "domain/efecto_procesos.py" in texto and "esquemas_del_paso" in texto


# ===========================================================================
# R8, R17 · el sitio de los dos sub-pasos en `build_tesoreria`
# ===========================================================================

def _sub_pasos():
    from etl_sigrid.application.steps import build_tesoreria_step

    return build_tesoreria_step.SUB_PASOS


def test_f176_r17_los_dos_sub_pasos_con_su_tabla() -> None:
    por_nombre = {s.name: s for s in _sub_pasos()}
    completo = por_nombre["efecto_procesos_completo"]
    general = por_nombre["efecto_procesos_general"]
    assert (completo.sql_file, completo.target_schema, completo.target_table) == (
        RUTA_COMPLETO.name, dom.ESQUEMA_RESTRINGIDO, "efecto_procesos",
    )
    assert (general.sql_file, general.target_schema, general.target_table) == (
        RUTA_GENERAL.name, dom.ESQUEMA_GENERAL, "efecto_procesos",
    )


def test_f176_r8_detras_de_la_cartera_y_delante_de_f140() -> None:
    """`03` → `03b` → `03c`, tras `02` (la general guardada desde `raw`) y antes
    de `04`: un fallo de F-140 no deja un historial de otra noche."""
    ficheros = [s.sql_file for s in _sub_pasos()]
    i = ficheros.index("02_efectos_general.sql")
    assert ficheros[i : i + 5] == [
        "02_efectos_general.sql",
        "03_efectos_restringidos_mes.sql",
        "03b_efecto_procesos_completo.sql",
        "03c_efecto_procesos_general.sql",
        "04_plazos_forma_pago.sql",
    ]
    assert ficheros.index("01_efectos_completo.sql") < ficheros.index(RUTA_COMPLETO.name)


def test_f176_r17_los_ficheros_del_directorio_casan_en_orden_alfabetico() -> None:
    ficheros = [s.sql_file for s in _sub_pasos() if s.sql_file is not None]
    assert sorted(p.name for p in DIR_TESORERIA.glob("*.sql")) == ficheros


def test_f176_r17_sin_dependencias_nuevas() -> None:
    from types import SimpleNamespace

    from etl_sigrid.application.steps.build_tesoreria_step import BuildTesoreriaStep

    assert BuildTesoreriaStep(SimpleNamespace()).depends_on == ["ingest_raw"]


def test_f176_r17_el_docstring_del_paso_los_cita() -> None:
    from etl_sigrid.application.steps import build_tesoreria_step

    doc = build_tesoreria_step.__doc__
    assert RUTA_COMPLETO.name in doc and RUTA_GENERAL.name in doc
