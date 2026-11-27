# tests/test_f171_perfil_administrativo.py
"""
F-171 · El perfil ADMINISTRATIVO del MCP: lo del restringido MÁS los partes, por permisos de
COLUMNA y sin tocar la estructura (decisión del humano del 2026-11-26).

Vocabulario de la spec: RESTRINGIDO = el perfil de F-141; ADMINISTRATIVO = el grupo NOLOGIN
`sigrid_dm_perfil_administrativo_ro` (lleva los permisos) y su login miembro
`mcp_sigrid_dm_administrativo`; LA LISTA = `COLUMNAS_ADMINISTRATIVO` (R2, con D2 b, D4 b y D6 b);
AJENOS = los esquemas del catálogo que no son del restringido (`personal` incluido).

R1-R14 con dobles del cliente: ningún test abre red ni BBDD. La prueba contra PostgreSQL real
(R17) está en `tests/test_f171_sandbox.py`.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

RAIZ = Path(__file__).resolve().parents[1]

ESTANDAR = "mcp_sigrid_dm_ro"
AUTORIZADO = "sigrid_dm_autorizado_ro"
TOTAL = "mcp_sigrid_dm_total"
GRUPO_R = "sigrid_dm_perfil_restringido_ro"
LOGIN_R = "mcp_sigrid_dm_restringido"
GRUPO_PV = "sigrid_dm_perfil_postventa_ro"
LOGIN_PV = "mcp_sigrid_dm_postventa"
GRUPO_A = "sigrid_dm_perfil_administrativo_ro"
LOGIN_A = "mcp_sigrid_dm_administrativo"
DUENO = "sigrid_dm_etl"

ESQUEMAS_R = ["mart", "cierre", "compras", "maestro", "retenciones", "descompuestos", "postventa",
              "stg", "aux", "_meta"]
ESQUEMAS_PV = [*ESQUEMAS_R, "postventa_restringida"]
CONSUMO = [*ESQUEMAS_R, "contabilidad", "tesoreria", "personal", "ventas"]
RESTRINGIDOS = ["contabilidad_restringida", "tesoreria_restringida", "compras_restringida",
                "postventa_restringida", "ventas_restringida"]
VETADOS = [*RESTRINGIDOS, "raw"]
EXCEPCIONES = ("compras.vencimientos", "compras.v_facturas_pago", "compras.v_control_forma_pago")
CATALOGO = [*CONSUMO, *VETADOS, "public", "pg_catalog", "information_schema", "pg_toast"]
#: lo que no es del restringido, sacado del catálogo: también lo ajeno del administrativo (R6)
AJENOS_A = sorted({"contabilidad", "tesoreria", "personal", "raw", "ventas", *RESTRINGIDOS})
#: lo que el administrativo NO lee de ningún modo: los ajenos menos `personal` (R8 a)
AJENOS_SIN_PERSONAL = [e for e in AJENOS_A if e != "personal"]
FILAS_HOY = [(v, "tesoreria.efectos") for v in EXCEPCIONES]

#: R2, literal de la spec (D2 b: clase, empresa y externo; D4 b: tipo de hora; D6 b: partida)
LISTA_R2 = (
    ("partes", ("parte_id", "codigo_parte", "fecha", "anio", "mes", "obra_cabecera_id",
                "centro_coste_cabecera_id", "estado_id", "estado", "activo", "fecha_baja",
                "fecha_modificacion", "num_lineas", "lineas_en_otra_obra", "_built_at")),
    ("partes_lineas", ("linea_id", "parte_id", "codigo_parte", "recurso_id", "obra_id",
                       "en_seguimiento", "partida_id", "fecha", "anio", "mes", "tipo_hora_id",
                       "tipo_hora", "unidad", "cantidad", "_built_at")),
    ("recursos", ("recurso_id", "nombre_recurso", "clase", "empresa_id", "es_externo",
                  "_built_at")),
    ("v_pbi_horas_obra_mes", ("obra_id", "codigo_obra", "nombre_obra", "anio", "mes",
                              "tipo_recurso", "es_externo", "recursos", "horas")),
)
LEGIBLES_R2 = [f"personal.{o}.{c}" for o, cols in LISTA_R2 for c in cols]
PROHIBIDAS = ("nif", "dni", "empleado_id", "nombre_pila", "apellidos", "precio", "importe",
              "cuenta_analitica_id", "texto_linea", "descripcion", "codigo_recurso",
              "clave_recurso")

CLAVES_A = ("login_administrativo", "verificacion_administrativo", "filtraciones_administrativo",
            "vigilados_administrativo", "pertenencias_administrativo", "acceso_administrativo",
            "excepciones_sobrantes_administrativo", "columnas_administrativo")


# ===========================================================================
# R1 · configuración
# ===========================================================================


def test_f171_r1_defectos_del_perfil_administrativo() -> None:
    from config.settings import (
        DEFAULT_PERFIL_ADMINISTRATIVO_GROUP,
        DEFAULT_PERFIL_ADMINISTRATIVO_LOGIN,
        PostgresSettings,
    )

    assert DEFAULT_PERFIL_ADMINISTRATIVO_GROUP == GRUPO_A
    assert DEFAULT_PERFIL_ADMINISTRATIVO_LOGIN == LOGIN_A
    pg = PostgresSettings(_env_file=None)
    assert (pg.perfil_administrativo_group, pg.perfil_administrativo_login) == (GRUPO_A, LOGIN_A)


def test_f171_r1_sin_variable_de_esquemas() -> None:
    """D9: sus esquemas son siempre los del restringido; una variable más solo podría mentir."""
    from config import settings as s

    campos = set(s.PostgresSettings.model_fields)
    assert {"perfil_administrativo_group", "perfil_administrativo_login"} <= campos
    assert not [c for c in campos if c.startswith("perfil_administrativo_")
                and c not in ("perfil_administrativo_group", "perfil_administrativo_login")]
    assert not hasattr(s, "DEFAULT_PERFIL_ADMINISTRATIVO_SCHEMAS")


def test_f171_r1_variables_de_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    from config.settings import PostgresSettings

    monkeypatch.setenv("PG_PERFIL_ADMINISTRATIVO_GROUP", "g_adm")
    monkeypatch.setenv("PG_PERFIL_ADMINISTRATIVO_LOGIN", "l_adm")
    pg = PostgresSettings(_env_file=None)
    assert (pg.perfil_administrativo_group, pg.perfil_administrativo_login) == ("g_adm", "l_adm")


def _env_example() -> dict[str, str]:
    texto = (RAIZ / ".env.example").read_text(encoding="utf-8")
    return dict(
        linea.split("=", 1) for linea in texto.splitlines()
        if linea and not linea.startswith("#") and "=" in linea
    )


def test_f171_r1_env_example_casa_con_settings() -> None:
    from config import settings as s

    env = _env_example()
    assert env["PG_PERFIL_ADMINISTRATIVO_GROUP"] == s.DEFAULT_PERFIL_ADMINISTRATIVO_GROUP
    assert env["PG_PERFIL_ADMINISTRATIVO_LOGIN"] == s.DEFAULT_PERFIL_ADMINISTRATIVO_LOGIN
    assert "PG_PERFIL_ADMINISTRATIVO_SCHEMAS" not in env
    texto = (RAIZ / ".env.example").read_text(encoding="utf-8")
    bloque = texto.split("PG_PERFIL_ADMINISTRATIVO_GROUP=")[0].rsplit("\n\n", 1)[-1]
    assert "F-171" in bloque and "ADMINISTRATIVO_PWD" in bloque, "su porqué, delante"


def test_f171_r1_el_job_no_necesita_variables_nuevas() -> None:
    for ruta in (RAIZ / "infra" / "env" / "dev.json", RAIZ / "infra" / "80_create_job.ps1"):
        texto = ruta.read_text(encoding="utf-8-sig")
        assert "PG_PERFIL_ADMINISTRATIVO" not in texto and "ADMINISTRATIVO_PWD" not in texto, ruta


# ===========================================================================
# R2, R3, R5 · la lista de columnas (grants.py)
# ===========================================================================


def test_f171_r2_la_lista_exacta() -> None:
    from etl_sigrid.infrastructure.postgres.grants import (
        COLUMNAS_ADMINISTRATIVO,
        ESQUEMA_COLUMNAS_ADMINISTRATIVO,
    )

    assert ESQUEMA_COLUMNAS_ADMINISTRATIVO == "personal"
    assert COLUMNAS_ADMINISTRATIVO == LISTA_R2


def test_f171_r2_la_lista_es_inmutable_y_sin_repetidos() -> None:
    from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

    assert isinstance(COLUMNAS_ADMINISTRATIVO, tuple)
    assert all(isinstance(cols, tuple) for _o, cols in COLUMNAS_ADMINISTRATIVO)
    objetos = [o for o, _c in COLUMNAS_ADMINISTRATIVO]
    assert len(objetos) == len(set(objetos))
    for _o, cols in COLUMNAS_ADMINISTRATIVO:
        assert len(cols) == len(set(cols))


def test_f171_r3_ninguna_columna_de_la_lista_casa_con_el_patron() -> None:
    from etl_sigrid.infrastructure.postgres.grants import (
        COLUMNAS_ADMINISTRATIVO,
        PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO,
    )

    casan = [f"{o}.{c}" for o, cols in COLUMNAS_ADMINISTRATIVO for c in cols
             if re.search(PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO, c, re.IGNORECASE)]
    assert casan == []


@pytest.mark.parametrize("columna", [*PROHIBIDAS, "NIF", "Importe_mes", "texto", "cuenta"])
def test_f171_r3_el_patron_caza_las_prohibidas(columna: str) -> None:
    from etl_sigrid.infrastructure.postgres.grants import PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO

    assert re.search(PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO, columna, re.IGNORECASE), columna


@pytest.mark.parametrize("columna", [c for _o, cols in LISTA_R2 for c in cols])
def test_f171_r3_el_patron_no_caza_las_de_la_lista(columna: str) -> None:
    from etl_sigrid.infrastructure.postgres.grants import PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO

    assert not re.search(PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO, columna, re.IGNORECASE)


def test_f171_r5_sin_conflicto_con_la_lista_de_hoy() -> None:
    from etl_sigrid.infrastructure.postgres.grants import (
        COLUMNAS_ADMINISTRATIVO,
        columnas_administrativo_en_conflicto,
    )

    assert columnas_administrativo_en_conflicto(COLUMNAS_ADMINISTRATIVO) == []


@pytest.mark.parametrize(
    ("columnas", "esperado"),
    [
        ((("recursos", ("recurso_id", "nif")),), ["personal.recursos.nif"]),
        ((("recursos", ("DNI", "nif", "nif")),), ["personal.recursos.DNI", "personal.recursos.nif"]),
        ((("partes_lineas", ("importe",)), ("partes", ("descripcion",))),
         ["personal.partes_lineas.importe", "personal.partes.descripcion"]),
        ((("tesoreria.efectos", ("efecto_id",)),), ["tesoreria.efectos.efecto_id"]),
        ((("personal.partes", ("parte_id",)),), []),
        ((("raw.res", ()),), ["raw.res"]),
    ],
)
def test_f171_r5_columnas_en_conflicto(columnas, esperado) -> None:
    from etl_sigrid.infrastructure.postgres.grants import columnas_administrativo_en_conflicto

    assert columnas_administrativo_en_conflicto(columnas) == esperado


def test_f171_r6_build_sentencias_de_columnas() -> None:
    from etl_sigrid.infrastructure.postgres.grants import build_columnas_administrativo_statements

    sentencias = build_columnas_administrativo_statements(
        GRUPO_A, (("partes", ("parte_id", "fecha")), ("vacio", ()), ("recursos", ("recurso_id",))))
    assert sentencias == [
        f'GRANT USAGE ON SCHEMA "personal" TO "{GRUPO_A}"',
        f'GRANT SELECT ("parte_id", "fecha") ON "personal"."partes" TO "{GRUPO_A}"',
        f'GRANT SELECT ("recurso_id") ON "personal"."recursos" TO "{GRUPO_A}"',
    ]


def test_f171_r6_build_cita_cada_identificador_y_sin_nada_no_concede_nada() -> None:
    from etl_sigrid.infrastructure.postgres.grants import build_columnas_administrativo_statements

    sentencias = build_columnas_administrativo_statements('g"x', (("o b", ('c"1',)),))
    assert sentencias[1] == 'GRANT SELECT ("c""1") ON "personal"."o b" TO "g""x"'
    assert build_columnas_administrativo_statements(GRUPO_A, ()) == []
    assert build_columnas_administrativo_statements(GRUPO_A, (("partes", ()),)) == []


def test_f171_r6_build_nunca_escribe_ni_concede_tabla_entera() -> None:
    from etl_sigrid.infrastructure.postgres.grants import (
        COLUMNAS_ADMINISTRATIVO,
        build_columnas_administrativo_statements,
    )

    for s in build_columnas_administrativo_statements(GRUPO_A, COLUMNAS_ADMINISTRATIVO):
        assert s.startswith("GRANT USAGE ON SCHEMA") or s.startswith("GRANT SELECT (")
        for verbo in ("INSERT", "UPDATE", "DELETE", "ALL", "ON ALL TABLES", "WITH GRANT"):
            assert verbo not in s


# ===========================================================================
# El cliente: con conexión simulada, sin BBDD (R6-R8, R12)
# ===========================================================================


class _Cursor:
    def __init__(self, registro: list, respuestas: dict) -> None:
        self._registro = registro
        self._respuestas = respuestas
        self._ultimo: list = []

    def execute(self, stmt: str, params: object = None) -> None:
        self._registro.append((stmt, params))
        clave = None
        if "has_column_privilege" in stmt:
            clave = "legibles"
        elif "pg_attribute" in stmt:
            clave = "existentes"
        elif "has_schema_privilege" in stmt:
            clave = "esquemas"
        elif "has_any_column_privilege" in stmt:
            clave = "tablas"
        self._ultimo = list(self._respuestas.get(clave, [])) if clave else []

    def fetchall(self) -> list:
        return self._ultimo

    def __enter__(self) -> _Cursor:
        return self

    def __exit__(self, *a: object) -> None:
        return None


class _Conn:
    def __init__(self, registro: list, respuestas: dict) -> None:
        self._registro = registro
        self._respuestas = respuestas

    def cursor(self) -> _Cursor:
        return _Cursor(self._registro, self._respuestas)

    def __enter__(self) -> _Conn:
        return self

    def __exit__(self, *a: object) -> None:
        return None


def _cliente(respuestas: dict | None = None, esquemas: list[str] | None = None):
    from etl_sigrid.infrastructure.postgres.postgres_client import PostgresClient

    registro: list = []
    cliente = PostgresClient.__new__(PostgresClient)
    cliente._target_db = "sigrid_dm"  # type: ignore[attr-defined]
    cliente.list_schemas = lambda: list(CATALOGO if esquemas is None else esquemas)  # type: ignore[method-assign]
    cliente.connection = lambda: _Conn(registro, respuestas or {})  # type: ignore[method-assign]
    return cliente, registro


def test_f171_r12_la_consulta_de_lecturas_cuenta_los_permisos_de_columna() -> None:
    from etl_sigrid.infrastructure.postgres.postgres_client import SQL_LECTURAS_TABLAS

    plano = re.sub(r"\s+", " ", SQL_LECTURAS_TABLAS)
    assert "has_any_column_privilege(%s, c.oid, 'SELECT')" in plano
    assert "has_table_privilege" not in plano
    assert "c.relkind IN ('r', 'v', 'm', 'p', 'f')" in plano


def test_f171_r12_lecturas_indebidas_con_permiso_de_columna() -> None:
    cliente, registro = _cliente({"esquemas": [], "tablas": [("tesoreria.efectos",)]})
    assert cliente.lecturas_indebidas(GRUPO_R, ["tesoreria"], []) == [  # type: ignore[attr-defined]
        "tesoreria.efectos (SELECT)"]
    assert "has_any_column_privilege" in registro[1][0]


def test_f171_r8_columnas_legibles_pregunta_al_catalogo() -> None:
    from etl_sigrid.infrastructure.postgres.postgres_client import SQL_COLUMNAS_LEGIBLES

    cliente, registro = _cliente({"legibles": [("personal.recursos.nif",), ("personal.partes.fecha",)]})
    assert cliente.columnas_legibles(LOGIN_A, "personal") == [  # type: ignore[attr-defined]
        "personal.recursos.nif", "personal.partes.fecha"]
    (consulta, params), = registro
    assert consulta == SQL_COLUMNAS_LEGIBLES and params == ("personal", LOGIN_A)
    plano = re.sub(r"\s+", " ", consulta)
    for trozo in ("pg_attribute", "n.nspname = %s", "a.attnum > 0", "NOT a.attisdropped",
                  "c.relkind IN ('r', 'v', 'm', 'p', 'f')",
                  "has_column_privilege(%s, c.oid, a.attnum, 'SELECT')", "ORDER BY 1"):
        assert trozo in plano, trozo
    assert plano.lstrip().upper().startswith("SELECT"), "solo catálogo"


def test_f171_r7_columnas_existentes_por_objeto() -> None:
    from etl_sigrid.infrastructure.postgres.postgres_client import SQL_COLUMNAS_EXISTENTES

    cliente, registro = _cliente({"existentes": [("partes", "parte_id"), ("partes", "fecha"),
                                                 ("recursos", "recurso_id")]})
    existentes = cliente.columnas_existentes("personal", ["partes", "recursos", "x"])  # type: ignore[attr-defined]
    assert existentes == {"partes": ["parte_id", "fecha"], "recursos": ["recurso_id"]}
    (consulta, params), = registro
    assert consulta == SQL_COLUMNAS_EXISTENTES and params == ("personal", ["partes", "recursos", "x"])
    plano = re.sub(r"\s+", " ", consulta)
    assert "has_column_privilege" not in plano and "NOT a.attisdropped" in plano
    assert "c.relname = ANY(%s)" in plano


def test_f171_r6_r7_apply_columnas_filtra_lo_que_no_existe_y_lo_devuelve() -> None:
    from etl_sigrid.infrastructure.postgres.grants import build_columnas_administrativo_statements

    cliente, registro = _cliente({"existentes": [("partes", "parte_id"), ("recursos", "recurso_id")]})
    columnas = (("partes", ("parte_id", "fecha")), ("recursos", ("recurso_id",)),
                ("v_pbi_horas_obra_mes", ("horas",)))
    sentencias, ausentes = cliente.apply_columnas_administrativo(GRUPO_A, columnas)  # type: ignore[attr-defined]
    assert sentencias == build_columnas_administrativo_statements(
        GRUPO_A, (("partes", ("parte_id",)), ("recursos", ("recurso_id",)), ("v_pbi_horas_obra_mes", ())))
    assert ausentes == ["personal.partes.fecha", "personal.v_pbi_horas_obra_mes"]
    assert [s for s, _p in registro[1:]] == sentencias, "ejecuta exactamente lo que devuelve"


def test_f171_r7_apply_columnas_sin_esquema_personal_no_conecta() -> None:
    cliente, registro = _cliente({}, esquemas=["mart"])
    sentencias, ausentes = cliente.apply_columnas_administrativo(  # type: ignore[attr-defined]
        GRUPO_A, (("partes", ("parte_id",)),))
    assert (sentencias, ausentes) == ([], ["personal.partes"])
    assert registro == []


def test_f171_r7_apply_columnas_sin_nada_que_conceder_no_ejecuta() -> None:
    cliente, registro = _cliente({"existentes": []})
    sentencias, ausentes = cliente.apply_columnas_administrativo(  # type: ignore[attr-defined]
        GRUPO_A, (("partes", ("parte_id",)),))
    assert (sentencias, ausentes) == ([], ["personal.partes"])
    assert len(registro) == 1, "solo la pregunta al catálogo"


# ===========================================================================
# El paso: dobles del cliente (R4-R11, R13, R14)
# ===========================================================================


class _ClienteFalso:
    def __init__(
        self,
        existen: tuple[str, ...] = (ESTANDAR, AUTORIZADO, TOTAL, GRUPO_R, LOGIN_R, GRUPO_PV,
                                    LOGIN_PV, GRUPO_A, LOGIN_A),
        indebidas: dict[str, list[str]] | None = None,
        pertenencias: dict[str, list[str]] | None = None,
        filas: list[tuple[str, str]] | None = None,
        legibles: dict[str, list[str]] | None = None,
        ausentes: list[str] | None = None,
        sin_usage: dict[str, list[str]] | None = None,
    ) -> None:
        self.existen = existen
        self.indebidas = indebidas or {}
        self.pert = ({LOGIN_R: [GRUPO_R], LOGIN_PV: [GRUPO_PV], LOGIN_A: [GRUPO_A]}
                     if pertenencias is None else pertenencias)
        self.filas = FILAS_HOY if filas is None else filas
        self.legibles = ({GRUPO_A: list(LEGIBLES_R2), LOGIN_A: list(LEGIBLES_R2)}
                         if legibles is None else legibles)
        self.ausentes = ausentes or []
        self.sin_usage = sin_usage or {}
        self.llamadas: list[tuple] = []

    def role_exists(self, role):
        self.llamadas.append(("role_exists", role))
        return role in self.existen

    def list_schemas(self):
        return list(CATALOGO)

    def apply_readonly_grants(self, readonly_role, owner_role, schemas, excluded_tables=(),
                              vetoed_schemas=()):
        self.llamadas.append(("general", readonly_role))
        return ["G"]

    def apply_restricted_grants(self, role, owner_role, schemas):
        self.llamadas.append(("autorizado", role, list(schemas)))
        return ["A"]

    def apply_veto(self, role, owner_role, schemas):
        self.llamadas.append(("veto", role, list(schemas)))
        return ["V"]

    def lecturas_indebidas(self, role, schemas, tables):
        self.llamadas.append(("verifica", role, list(schemas), list(tables)))
        return list(self.indebidas.get(role, []))

    def esquemas_sin_usage(self, role, schemas):
        self.llamadas.append(("usage", role, list(schemas)))
        return list(self.sin_usage.get(role, []))

    def vistas_que_filtran(self, schemas, foreign_schemas, tables):
        self.llamadas.append(("filtran", list(schemas), list(foreign_schemas)))
        return list(self.filas)

    def objetos_vigilados(self, schemas, pattern):
        return []

    def pertenencias(self, role):
        return list(self.pert.get(role, []))

    def apply_perfil_restringido(self, role, owner_role, schemas, revoked):
        self.llamadas.append(("perfil", role, list(schemas), list(revoked)))
        return ["P"]

    def apply_columnas_administrativo(self, role, columns):
        self.llamadas.append(("columnas", role, tuple(columns)))
        return ["C"], list(self.ausentes)

    def columnas_legibles(self, role, schema):
        self.llamadas.append(("legibles", role, schema))
        return list(self.legibles.get(role, []))


def _settings(**pg: object) -> SimpleNamespace:
    base: dict[str, object] = {
        "readonly_role": ESTANDAR,
        "set_role": DUENO,
        "consumption_schema_list": list(CONSUMO),
        "excluded_table_list": [],
        "vetoed_schema_list": list(VETADOS),
        "restricted_role": AUTORIZADO,
        "restricted_schema_list": list(RESTRINGIDOS),
        "total_role": TOTAL,
        "total_vetoed_schema_list": ["raw"],
        "perfil_restringido_group": GRUPO_R,
        "perfil_restringido_login": LOGIN_R,
        "perfil_restringido_schema_list": list(ESQUEMAS_R),
        "perfil_restringido_excluded_table_list": [],
        "perfil_postventa_group": GRUPO_PV,
        "perfil_postventa_login": LOGIN_PV,
        "perfil_postventa_schema_list": list(ESQUEMAS_PV),
        "perfil_administrativo_group": GRUPO_A,
        "perfil_administrativo_login": LOGIN_A,
    }
    base.update(pg)
    return SimpleNamespace(postgres=SimpleNamespace(**base))


def _paso(cliente: _ClienteFalso, **pg: object):
    from etl_sigrid.application.steps.apply_grants_step import ApplyGrantsStep

    return ApplyGrantsStep(_settings(**pg), client=cliente).run()


def _de(cliente: _ClienteFalso, tipo: str, rol: str) -> list[tuple]:
    return [c for c in cliente.llamadas if c[0] == tipo and c[1] == rol]


class _Log:
    def __init__(self) -> None:
        self.avisos: list[tuple[str, dict]] = []

    def info(self, *a: object, **k: object) -> None: ...

    def error(self, *a: object, **k: object) -> None: ...

    def warning(self, evento: str, **datos: object) -> None:
        self.avisos.append((evento, datos))


@pytest.fixture()
def log(monkeypatch: pytest.MonkeyPatch) -> _Log:
    from etl_sigrid.application.steps import apply_grants_step

    falso = _Log()
    monkeypatch.setattr(apply_grants_step, "logger", falso)
    return falso


def _para_en_seco(cliente: _ClienteFalso, resultado) -> str:
    assert resultado.status.name == "FAILED"
    assert cliente.llamadas == [], "ni una sentencia, ni una pregunta al servidor"
    mensaje = resultado.error_message or ""
    assert "no se ha ejecutado nada" in mensaje and "F-171" in mensaje
    return mensaje


def test_f171_r1_sin_grupo_no_se_mira() -> None:
    cliente = _ClienteFalso()
    resultado = _paso(cliente, perfil_administrativo_group="  ")
    assert resultado.status.name == "SUCCESS", resultado.error_message
    assert resultado.metadata["rol_administrativo"] == "(sin configurar)"
    assert all(resultado.metadata[c] == "no aplica" for c in CLAVES_A)
    assert ("role_exists", GRUPO_A) not in cliente.llamadas
    assert not [c for c in cliente.llamadas if c[0] in ("columnas", "legibles")]


def test_f171_r1_configuracion_anterior_sin_perfil_administrativo_no_se_mira() -> None:
    from etl_sigrid.application.steps.apply_grants_step import ApplyGrantsStep

    ajustes = _settings()
    for campo in ("perfil_administrativo_group", "perfil_administrativo_login"):
        delattr(ajustes.postgres, campo)
    resultado = ApplyGrantsStep(ajustes, client=_ClienteFalso()).run()
    assert resultado.status.name == "SUCCESS"
    assert resultado.metadata["rol_administrativo"] == "(sin configurar)"


@pytest.mark.parametrize("otro", [ESTANDAR, AUTORIZADO, TOTAL, DUENO, GRUPO_R, LOGIN_R, GRUPO_PV,
                                  LOGIN_PV])
@pytest.mark.parametrize("variable", ["perfil_administrativo_group", "perfil_administrativo_login"])
def test_f171_r4_grupo_o_login_igual_a_otro_rol_para_en_seco(variable: str, otro: str) -> None:
    cliente = _ClienteFalso()
    mensaje = _para_en_seco(cliente, _paso(cliente, **{variable: otro}))
    assert f"PG_{variable.upper()}" in mensaje and otro in mensaje


def test_f171_r4_login_igual_al_grupo_para_en_seco() -> None:
    cliente = _ClienteFalso()
    mensaje = _para_en_seco(cliente, _paso(cliente, perfil_administrativo_login=GRUPO_A))
    assert "PG_PERFIL_ADMINISTRATIVO_LOGIN" in mensaje and "PG_PERFIL_ADMINISTRATIVO_GROUP" in mensaje


def test_f171_r5_una_columna_prohibida_para_en_seco(monkeypatch: pytest.MonkeyPatch) -> None:
    from etl_sigrid.application.steps import apply_grants_step

    monkeypatch.setattr(apply_grants_step, "COLUMNAS_ADMINISTRATIVO",
                        (*LISTA_R2, ("recursos", ("nif", "dni"))))
    cliente = _ClienteFalso()
    mensaje = _para_en_seco(cliente, _paso(cliente))
    assert "personal.recursos.nif" in mensaje and "personal.recursos.dni" in mensaje


def test_f171_r5_un_objeto_de_otro_esquema_para_en_seco(monkeypatch: pytest.MonkeyPatch) -> None:
    from etl_sigrid.application.steps import apply_grants_step

    monkeypatch.setattr(apply_grants_step, "COLUMNAS_ADMINISTRATIVO",
                        (*LISTA_R2, ("tesoreria.efectos", ("efecto_id",))))
    cliente = _ClienteFalso()
    mensaje = _para_en_seco(cliente, _paso(cliente))
    assert "tesoreria.efectos.efecto_id" in mensaje


def test_f171_r5_sin_grupo_no_se_mira_la_lista(monkeypatch: pytest.MonkeyPatch) -> None:
    from etl_sigrid.application.steps import apply_grants_step

    monkeypatch.setattr(apply_grants_step, "COLUMNAS_ADMINISTRATIVO", (("recursos", ("nif",)),))
    resultado = _paso(_ClienteFalso(), perfil_administrativo_group="")
    assert resultado.status.name == "SUCCESS"


def test_f171_r4_sus_esquemas_se_vigilan_aunque_el_restringido_no_se_mire() -> None:
    """Sin grupo restringido su guarda no corre; la del administrativo mira la misma lista."""
    cliente = _ClienteFalso()
    resultado = _paso(cliente, perfil_restringido_group="", perfil_postventa_group="",
                      perfil_restringido_schema_list=[*ESQUEMAS_R, "raw"])
    mensaje = _para_en_seco(cliente, resultado)
    assert "raw" in mensaje and "PG_PERFIL_RESTRINGIDO_SCHEMAS" in mensaje


def test_f171_r4_sin_meta_para_en_seco() -> None:
    cliente = _ClienteFalso()
    resultado = _paso(cliente, perfil_restringido_group="", perfil_postventa_group="",
                      perfil_restringido_schema_list=[e for e in ESQUEMAS_R if e != "_meta"])
    mensaje = _para_en_seco(cliente, resultado)
    # campaña de mutación (apply_grants_step.py:350): el administrativo no tiene variable de
    # esquemas propia (D9), así que el mensaje nombra la del restringido, que es la que se arregla
    assert "PG_PERFIL_RESTRINGIDO_SCHEMAS no incluye _meta" in mensaje
    assert "PG_PERFIL_ADMINISTRATIVO_SCHEMAS" not in mensaje, "esa variable no existe"
    assert "perfil administrativo" in mensaje


def test_f171_r4_sin_meta_los_otros_perfiles_nombran_su_propia_variable() -> None:
    """La excepción de D9 es SOLO del administrativo: el postventa sigue nombrando la suya."""
    sin_meta = [e for e in ESQUEMAS_R if e != "_meta"]
    cliente = _ClienteFalso()
    resultado = _paso(cliente, perfil_restringido_group="", perfil_administrativo_group="",
                      perfil_restringido_schema_list=sin_meta,
                      perfil_postventa_schema_list=[*sin_meta, "postventa_restringida"])
    assert resultado.status.name == "FAILED" and cliente.llamadas == []
    mensaje = resultado.error_message or ""
    assert "PG_PERFIL_POSTVENTA_SCHEMAS no incluye _meta" in mensaje, mensaje
    assert "perfil postventa" in mensaje


def test_f171_r6_el_bloque_detras_del_postventa_y_en_orden() -> None:
    cliente = _ClienteFalso()
    resultado = _paso(cliente)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    perfiles = [c for c in cliente.llamadas if c[0] == "perfil"]
    assert [p[1] for p in perfiles] == [GRUPO_R, GRUPO_PV, GRUPO_A], "el administrativo, el último"
    assert perfiles[2][2] == ESQUEMAS_R, "lo del restringido, con sus mismas sentencias"
    assert perfiles[2][3] == perfiles[0][3], "y lo mismo revocado"
    indice = cliente.llamadas.index
    concede = indice(perfiles[2])
    (veto,) = _de(cliente, "veto", GRUPO_A)
    (columnas,) = _de(cliente, "columnas", GRUPO_A)
    assert concede < indice(veto) < indice(columnas), "el veto ANTES que las columnas"
    assert veto[2] == AJENOS_A and "personal" in veto[2], "todos los ajenos, personal incluido"
    from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

    assert columnas[2] == COLUMNAS_ADMINISTRATIVO
    md = resultado.metadata
    assert md["rol_administrativo"] == GRUPO_A and md["login_administrativo"] == LOGIN_A
    for clave in CLAVES_A[1:]:
        assert md[clave] == "ok", clave
    assert resultado.rows_processed == 1 + 1 + 1 + (2 + 2 + 3), "G, A, V(total) y los tres perfiles"


def test_f171_r8_la_verificacion_va_detras_de_conceder_las_columnas() -> None:
    """RM7 (review pasada 1, H1): R8 verifica lo que el bloque ACABA de conceder.

    Si la verificación corriera entre el veto y la concesión, nunca vería una columna de más
    concedida por el propio bloque: con un fallo en la concesión el login leería el NIF cada
    noche con `verificacion_administrativo = ok`.
    """
    cliente = _ClienteFalso()
    assert _paso(cliente).status.name == "SUCCESS"
    indice = cliente.llamadas.index
    (columnas,) = _de(cliente, "columnas", GRUPO_A)
    for quien in (GRUPO_A, LOGIN_A):
        (verifica,) = _de(cliente, "verifica", quien)
        (legibles,) = _de(cliente, "legibles", quien)
        assert indice(columnas) < indice(verifica), f"{quien}: lecturas_indebidas tras conceder"
        assert indice(columnas) < indice(legibles), f"{quien}: columnas_legibles tras conceder"


def test_f171_r6_una_vista_que_filtra_tambien_se_le_revoca() -> None:
    cliente = _ClienteFalso(filas=[*FILAS_HOY, ("mart.v_x", "personal.partes")])
    resultado = _paso(cliente)
    assert resultado.status.name == "FAILED"
    (perfil,) = _de(cliente, "perfil", GRUPO_A)
    assert "mart.v_x" in perfil[3]
    assert "perfil administrativo" in resultado.error_message
    assert resultado.metadata["filtraciones_administrativo"] == ["mart.v_x -> personal.partes"]


def test_f171_r7_columnas_ausentes_avisa_y_sigue(log: _Log) -> None:
    ausentes = ["personal.partes.fecha_baja", "personal.v_pbi_horas_obra_mes"]
    legibles = [c for c in LEGIBLES_R2 if c != "personal.partes.fecha_baja"
                and not c.startswith("personal.v_pbi_horas_obra_mes.")]
    cliente = _ClienteFalso(ausentes=ausentes, legibles={GRUPO_A: legibles, LOGIN_A: legibles})
    resultado = _paso(cliente)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    assert resultado.metadata["columnas_administrativo"] == ausentes
    assert resultado.metadata["acceso_administrativo"] == "ok", "lo ausente no es «falta acceso»"
    eventos = dict(log.avisos)
    assert eventos["apply_grants_administrativo_columnas_ausentes"]["ausentes"] == ausentes
    assert eventos["apply_grants_administrativo_columnas_ausentes"]["role"] == GRUPO_A


def test_f171_r8_pregunta_al_catalogo_por_los_ajenos_sin_personal_y_por_las_columnas() -> None:
    cliente = _ClienteFalso()
    _paso(cliente)
    for quien in (GRUPO_A, LOGIN_A):
        (verifica,) = _de(cliente, "verifica", quien)
        assert verifica[2] == AJENOS_SIN_PERSONAL
        assert _de(cliente, "legibles", quien) == [("legibles", quien, "personal")]


@pytest.mark.parametrize("quien", [GRUPO_A, LOGIN_A])
def test_f171_r8_una_columna_fuera_de_la_lista_falla_con_la_lista(quien: str) -> None:
    legibles = {GRUPO_A: list(LEGIBLES_R2), LOGIN_A: list(LEGIBLES_R2)}
    legibles[quien] = [*LEGIBLES_R2, "personal.recursos.nif", "personal.partes_lineas.importe"]
    resultado = _paso(_ClienteFalso(legibles=legibles))
    assert resultado.status.name == "FAILED"
    mensaje = resultado.error_message
    assert "personal.recursos.nif (SELECT)" in mensaje
    assert "personal.partes_lineas.importe (SELECT)" in mensaje
    assert f"perfil administrativo '{quien}'" in mensaje and "5 septies" in mensaje
    assert resultado.metadata["verificacion_administrativo"] == {
        quien: ["personal.recursos.nif (SELECT)", "personal.partes_lineas.importe (SELECT)"]}


def test_f171_r8_lo_ajeno_y_las_columnas_en_la_misma_lista() -> None:
    legibles = {GRUPO_A: list(LEGIBLES_R2), LOGIN_A: [*LEGIBLES_R2, "personal.recursos.dni"]}
    cliente = _ClienteFalso(indebidas={LOGIN_A: ["tesoreria (USAGE)"]}, legibles=legibles)
    resultado = _paso(cliente)
    assert resultado.metadata["verificacion_administrativo"] == {
        LOGIN_A: ["tesoreria (USAGE)", "personal.recursos.dni (SELECT)"]}


def test_f171_r8_falla_en_el_mismo_mensaje_que_el_resto_y_el_ultimo() -> None:
    cliente = _ClienteFalso(
        indebidas={ESTANDAR: ["raw"], LOGIN_PV: ["tesoreria"], LOGIN_A: ["compras_restringida"]})
    resultado = _paso(cliente)
    assert resultado.status.name == "FAILED"
    mensaje = resultado.error_message
    assert mensaje.index(ESTANDAR) < mensaje.index(LOGIN_PV) < mensaje.index(LOGIN_A)
    assert "perfil administrativo" in mensaje and "compras_restringida" in mensaje


def test_f171_r9_pertenencias_indebidas_fallan() -> None:
    cliente = _ClienteFalso(pertenencias={LOGIN_R: [GRUPO_R], LOGIN_PV: [GRUPO_PV],
                                          LOGIN_A: [GRUPO_A, AUTORIZADO], GRUPO_A: [ESTANDAR]})
    resultado = _paso(cliente)
    assert resultado.status.name == "FAILED"
    assert resultado.metadata["pertenencias_administrativo"] == [
        f"{LOGIN_A} -> {AUTORIZADO}", f"{GRUPO_A} -> {ESTANDAR}"]
    assert "pertenencias indebidas del perfil administrativo" in resultado.error_message
    assert "5 septies" in resultado.error_message


def test_f171_r10_le_falta_usage_en_personal_solo_avisa(log: _Log) -> None:
    cliente = _ClienteFalso(sin_usage={LOGIN_A: ["personal"]})
    resultado = _paso(cliente)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    (usage,) = _de(cliente, "usage", LOGIN_A)
    assert usage[2] == [*ESQUEMAS_R, "personal"]
    assert resultado.metadata["acceso_administrativo"] == ["personal"]
    assert any(e == "apply_grants_administrativo_incompleto" for e, _d in log.avisos)


def test_f171_r10_una_columna_de_la_lista_que_no_lee_solo_avisa(log: _Log) -> None:
    legibles = [c for c in LEGIBLES_R2 if c != "personal.partes.fecha"]
    cliente = _ClienteFalso(legibles={GRUPO_A: list(LEGIBLES_R2), LOGIN_A: legibles})
    resultado = _paso(cliente)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    assert resultado.metadata["acceso_administrativo"] == ["personal.partes.fecha"]
    assert resultado.metadata["verificacion_administrativo"] == "ok"


def test_f171_r11_grupo_inexistente_avisa_y_sigue(log: _Log) -> None:
    cliente = _ClienteFalso(existen=(ESTANDAR, AUTORIZADO, TOTAL, GRUPO_R, LOGIN_R, GRUPO_PV,
                                     LOGIN_PV))
    resultado = _paso(cliente)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    assert resultado.metadata["rol_administrativo"] == f"{GRUPO_A} (no existe)"
    assert all(resultado.metadata[c] == "no aplica" for c in CLAVES_A)
    assert not _de(cliente, "perfil", GRUPO_A) and not _de(cliente, "columnas", GRUPO_A)
    assert ("apply_grants_administrativo_inexistente",
            {"role": GRUPO_A, "detalle": "créalo con infra/sql/02_roles.sql"}) in log.avisos


def test_f171_r11_login_inexistente_mira_solo_el_grupo(log: _Log) -> None:
    cliente = _ClienteFalso(existen=(ESTANDAR, AUTORIZADO, TOTAL, GRUPO_R, LOGIN_R, GRUPO_PV,
                                     LOGIN_PV, GRUPO_A))
    resultado = _paso(cliente)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    assert resultado.metadata["login_administrativo"] == f"{LOGIN_A} (no existe)"
    assert _de(cliente, "verifica", GRUPO_A) and not _de(cliente, "verifica", LOGIN_A)
    assert not _de(cliente, "legibles", LOGIN_A)
    assert _de(cliente, "usage", GRUPO_A)


def test_f171_r13_los_otros_perfiles_no_cambian() -> None:
    """Con o sin el administrativo, lo de los demás es idéntico: llamadas y `metadata`."""
    con, sin = _ClienteFalso(), _ClienteFalso()
    r_con = _paso(con)
    r_sin = _paso(sin, perfil_administrativo_group="")
    otros = (ESTANDAR, AUTORIZADO, TOTAL, GRUPO_R, LOGIN_R, GRUPO_PV, LOGIN_PV)

    def ajenas(cliente: _ClienteFalso) -> list[tuple]:
        return [c for c in cliente.llamadas
                if len(c) > 1 and (c[1] in otros or (c[0] == "filtran" and c[1] != ESQUEMAS_R))]

    assert ajenas(con) == ajenas(sin)
    claves_a = {"rol_administrativo", *CLAVES_A}
    assert {k: v for k, v in r_con.metadata.items() if k not in claves_a} == {
        k: v for k, v in r_sin.metadata.items() if k not in claves_a}


def test_f171_r13_claves_y_rotulos() -> None:
    from etl_sigrid.application.steps.apply_grants_step import (
        CLAVES_ADMINISTRATIVO,
        CLAVES_POSTVENTA,
        CLAVES_RESTRINGIDO,
        ROTULOS_ADMINISTRATIVO,
    )

    assert CLAVES_ADMINISTRATIVO == CLAVES_A
    assert len(CLAVES_RESTRINGIDO) == len(CLAVES_POSTVENTA) == 7, "las de antes no cambian"
    r = ROTULOS_ADMINISTRATIVO
    assert (r.nombre, r.variable, r.feature, r.punto) == (
        "administrativo", "PG_PERFIL_ADMINISTRATIVO", "F-171", "5 septies")


def test_f171_r14_postventa_y_compras_restringida_son_ajenos_vigilados() -> None:
    cliente = _ClienteFalso()
    _paso(cliente)
    (veto,) = _de(cliente, "veto", GRUPO_A)
    for esquema in ("postventa_restringida", "compras_restringida"):
        assert esquema in veto[2]
        for quien in (GRUPO_A, LOGIN_A):
            assert esquema in _de(cliente, "verifica", quien)[0][2]
