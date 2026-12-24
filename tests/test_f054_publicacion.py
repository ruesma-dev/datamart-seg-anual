# tests/test_f054_publicacion.py
"""
F-054 · Publicación de `_meta.glosario` y su comprobación (R10-R13).

La tabla nace en el mismo DDL idempotente que el resto de `_meta` del
diccionario, se reemplaza con `DELETE` + `INSERT` en la MISMA transacción que
las otras cuatro (el MCP ve el glosario de ayer entero o el de hoy entero) y
`check-diccionario` la compara campo a campo con el árbol y pasa un `EXPLAIN`
de solo lectura por cada consulta de ejemplo.

Sin red ni base: el cliente es el doble de `tests/test_f006_publicacion.py` y
el glosario, sintético (no depende del contenido de Control de Costes).
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from etl_sigrid.domain.glosario import Discrepancia, Termino, Ubicacion
from etl_sigrid.infrastructure.postgres.diccionario_sql import (
    SQL_BORRAR_GLOSARIO,
    SQL_INSERT_GLOSARIO,
    SQL_LEER_GLOSARIO,
    comparar_glosario,
    filas_glosario,
    sustituir_parametros,
)

RAIZ = Path(__file__).resolve().parents[1]
DDL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql" / "ddl" / "01_diccionario.sql"

#: El contrato de columnas de design §3.2, en su orden.
COLUMNAS = (
    ("termino_id", "TEXT"),
    ("numero", "INTEGER"),
    ("termino", "TEXT"),
    ("nombres", "TEXT"),
    ("significado", "TEXT"),
    ("sinonimos_texto", "TEXT"),
    ("cuando", "TEXT"),
    ("trampas", "TEXT[]"),
    ("definicion", "TEXT"),
    ("fuente", "TEXT"),
    ("contraste", "TEXT"),
    ("discrepancias", "JSONB"),
    ("notas", "JSONB"),
    ("donde", "JSONB"),
    ("consulta_ejemplo", "TEXT"),
    ("relacionados", "TEXT[]"),
    ("orden", "INTEGER"),
)


def _sin_comentarios(texto: str) -> str:
    return "\n".join(linea.split("--", 1)[0] for linea in texto.splitlines())


def _create_glosario() -> str:
    texto = _sin_comentarios(DDL.read_text(encoding="utf-8"))
    inicio = texto.index("CREATE TABLE IF NOT EXISTS _meta.glosario")
    return texto[inicio : texto.index(");", inicio)]


# ---------------------------------------------------------------------------
# R10 · El DDL
# ---------------------------------------------------------------------------


def test_f054_r10_ddl_crea_la_tabla_de_forma_idempotente() -> None:
    assert "CREATE TABLE IF NOT EXISTS _meta.glosario" in DDL.read_text(encoding="utf-8")


def test_f054_r10_ddl_las_columnas_son_las_del_diseno_y_en_su_orden() -> None:
    cuerpo = _create_glosario()
    declaradas = re.findall(r"^\s{4}([a-z_]+)\s+([A-Z]+(?:\[\])?)", cuerpo, re.MULTILINE)

    assert tuple(declaradas) == COLUMNAS


def test_f054_r10_ddl_termino_id_es_la_clave_primaria() -> None:
    assert re.search(r"termino_id\s+TEXT\s+PRIMARY KEY", _create_glosario())


@pytest.mark.parametrize(
    ("columna", "valores"),
    [
        ("contraste", ("coincide", "con_nota", "difiere", "sin_dato")),
        ("definicion", ("negocio", "pendiente_negocio")),
    ],
)
def test_f054_r10_ddl_los_check_van_en_el_create(columna: str, valores: tuple) -> None:
    cuerpo = " ".join(_create_glosario().split())
    lista = ", ".join(f"'{v}'" for v in valores)

    assert f"CHECK ({columna} IN ({lista}))" in cuerpo


@pytest.mark.parametrize(
    "columna", ["termino", "nombres", "significado", "definicion", "fuente", "contraste", "orden"]
)
def test_f054_r10_ddl_lo_obligatorio_es_not_null(columna: str) -> None:
    linea = next(
        ln for ln in _create_glosario().splitlines() if ln.strip().startswith(f"{columna} ")
    )
    assert "NOT NULL" in linea


def test_f054_r10_ddl_no_hay_drop_ni_truncate_del_glosario() -> None:
    texto = _sin_comentarios(DDL.read_text(encoding="utf-8")).upper()

    assert "DROP TABLE" not in texto and "TRUNCATE" not in texto


def test_f054_r10_ddl_la_tabla_lleva_su_comment() -> None:
    assert "COMMENT ON TABLE _meta.glosario IS" in DDL.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# R12 · Las filas
# ---------------------------------------------------------------------------


def _termino(id: str, numero: int | None, **kwargs) -> Termino:
    datos: dict = {
        "id": id,
        "numero": numero,
        "termino": f"Termino {id}",
        "nombres": (id, f"{id} bis"),
        "significado": f"Que es {id}.",
        "definicion": "negocio",
        "contraste": "coincide",
        "fuente": "Control de Costes",
        "donde": (
            Ubicacion(
                "mart.fact_seguimiento_mensual",
                columnas=("tipo_master", "categoria"),
                valores=(("tipo_master", ("ABC",)), ("categoria", ("CP", "CD"))),
            ),
        ),
    }
    datos.update(kwargs)
    return Termino(**datos)


GLOSARIO = (
    _termino("zeta", 2),
    _termino(
        "alfa",
        13,
        contraste="difiere",
        sinonimos_texto="Coste real.",
        cuando="En cada cierre.",
        trampas=("No es lo facturado.", "Manda la factura."),
        discrepancias=(Discrepancia("negocio dice", "datamart hace", "F-165"),),
        consulta_ejemplo="SELECT 1 FROM mart.fact_seguimiento_mensual WHERE obra_codigo = :obra",
        relacionados=("zeta",),
    ),
    _termino("humano", None, orden=42, definicion="pendiente_negocio", contraste="con_nota", notas=("una",)),
    _termino("beta", 2),
)


def _dicc_con_glosario():
    from tests.test_f006_publicacion import _diccionario_real

    dicc, hash_fuente = _diccionario_real()
    return replace(dicc, glosario=GLOSARIO), hash_fuente


def test_f054_r12_una_fila_por_termino_en_orden_de_orden_y_id() -> None:
    dicc, _ = _dicc_con_glosario()

    assert [f[0] for f in filas_glosario(dicc)] == ["beta", "zeta", "alfa", "humano"]


def test_f054_r12_la_fila_tiene_las_columnas_del_insert() -> None:
    dicc, _ = _dicc_con_glosario()
    columnas = re.search(r"\(([^)]*)\)", SQL_INSERT_GLOSARIO).group(1)

    assert [c.strip() for c in columnas.split(",")] == [c for c, _ in COLUMNAS]
    assert SQL_INSERT_GLOSARIO.count("%s") == len(COLUMNAS)
    assert all(len(fila) == len(COLUMNAS) for fila in filas_glosario(dicc))


def test_f054_r12_los_campos_de_una_fila_completa() -> None:
    dicc, _ = _dicc_con_glosario()
    fila = next(f for f in filas_glosario(dicc) if f[0] == "alfa")
    campos = dict(zip((c for c, _ in COLUMNAS), fila, strict=True))

    assert campos["numero"] == 13
    assert campos["nombres"] == "alfa | alfa bis"
    assert campos["sinonimos_texto"] == "Coste real."
    assert campos["cuando"] == "En cada cierre."
    assert campos["trampas"] == ["No es lo facturado.", "Manda la factura."]
    assert json.loads(campos["discrepancias"]) == [
        {"datamart": "datamart hace", "negocio": "negocio dice", "resuelve": "F-165"}
    ]
    assert json.loads(campos["notas"]) == []
    assert json.loads(campos["donde"]) == [
        {
            "columnas": ["tipo_master", "categoria"],
            "objeto": "mart.fact_seguimiento_mensual",
            "valores": {"categoria": ["CP", "CD"], "tipo_master": ["ABC"]},
        }
    ]
    assert campos["relacionados"] == ["zeta"]
    assert campos["orden"] == 13
    assert campos["consulta_ejemplo"].startswith("SELECT 1")


def test_f054_r12_los_opcionales_vacios_van_a_nulo_y_el_orden_por_defecto_es_el_numero() -> None:
    dicc, _ = _dicc_con_glosario()
    fila = dict(zip((c for c, _ in COLUMNAS), next(f for f in filas_glosario(dicc) if f[0] == "zeta"), strict=True))

    assert fila["sinonimos_texto"] is None and fila["cuando"] is None
    assert fila["consulta_ejemplo"] is None
    assert fila["trampas"] == [] and fila["relacionados"] == []
    assert fila["orden"] == 2


def test_f054_r12_un_donde_sin_columnas_ni_valores_no_arrastra_claves_vacias() -> None:
    dicc, _ = _dicc_con_glosario()
    dicc = replace(dicc, glosario=(_termino("x", 1, donde=(Ubicacion("stg.presupuesto"),)),))

    assert json.loads(filas_glosario(dicc)[0][13]) == [{"objeto": "stg.presupuesto"}]


def test_f054_r12_el_json_es_estable_byte_a_byte() -> None:
    dicc, _ = _dicc_con_glosario()
    invertido = replace(dicc, glosario=tuple(reversed(GLOSARIO)))

    assert filas_glosario(dicc) == filas_glosario(invertido)
    donde = next(f for f in filas_glosario(dicc) if f[0] == "alfa")[13]
    assert donde == json.dumps(json.loads(donde), sort_keys=True, ensure_ascii=False)


# ---------------------------------------------------------------------------
# R11 · La publicación, en la misma transacción
# ---------------------------------------------------------------------------


def _publicar():
    from tests.test_f006_publicacion import _cliente_falso, _informe_real

    dicc, hash_fuente = _dicc_con_glosario()
    diario: list = []
    cliente = _cliente_falso(diario)
    escritas = cliente.publicar_diccionario(
        dicc,
        hash_fuente=hash_fuente,
        informe=_informe_real(),
        batch_id="20261224T021500Z-abcdef",
        ahora=datetime(2026, 12, 24, 2, 15, 0),
    )
    return dicc, escritas, diario, cliente


def test_f054_r11_publicar_vacia_y_reescribe_el_glosario() -> None:
    dicc, _, diario, _ = _publicar()

    sentencias = [d[1] for d in diario if d[0] in ("execute", "executemany")]
    assert SQL_BORRAR_GLOSARIO == "DELETE FROM _meta.glosario"
    assert "DELETE FROM _meta.glosario" in sentencias
    lote = next(d[2] for d in diario if d[0] == "executemany" and "INSERT INTO _meta.glosario" in d[1])
    assert lote == filas_glosario(dicc)


def test_f054_r11_el_glosario_va_en_la_misma_transaccion_y_borra_antes_de_insertar() -> None:
    _, _, diario, cliente = _publicar()

    assert cliente._conexion_falsa.transacciones == 1
    sentencias = [d[1] for d in diario if d[1]]
    borrado = sentencias.index("DELETE FROM _meta.glosario")
    insercion = next(i for i, s in enumerate(sentencias) if "INSERT INTO _meta.glosario" in s)
    assert borrado < insercion
    assert diario[0][0] == "abrir_transaccion" and diario[-1][0] == "cerrar_transaccion"


def test_f054_r11_las_filas_del_glosario_cuentan_en_las_escritas() -> None:
    from etl_sigrid.infrastructure.postgres.diccionario_sql import (
        filas_contexto,
        filas_diccionario,
        filas_reglas,
    )

    dicc, escritas, _, _ = _publicar()

    assert escritas == (
        len(filas_diccionario(dicc))
        + len(filas_reglas(dicc))
        + len(filas_contexto(dicc))
        + 1
        + len(GLOSARIO)
    )


def test_f054_r11_sin_glosario_no_se_inserta_nada_pero_se_vacia() -> None:
    from tests.test_f006_publicacion import _cliente_falso, _informe_real

    dicc, hash_fuente = _dicc_con_glosario()
    diario: list = []
    _cliente_falso(diario).publicar_diccionario(
        replace(dicc, glosario=()),
        hash_fuente=hash_fuente,
        informe=_informe_real(),
    )

    sentencias = [d[1] for d in diario if d[1]]
    assert "DELETE FROM _meta.glosario" in sentencias
    assert not any("INSERT INTO _meta.glosario" in s for s in sentencias)


# ---------------------------------------------------------------------------
# R13 · check-diccionario: filas publicadas = árbol, y EXPLAIN de las consultas
# ---------------------------------------------------------------------------


def _como_las_devuelve_la_base(filas: list[tuple]) -> list[tuple]:
    """psycopg devuelve el JSONB ya decodificado y los arrays como listas."""
    return [
        tuple(json.loads(v) if i in (11, 12, 13) else v for i, v in enumerate(fila))
        for fila in filas
    ]


def test_f054_r13_leer_el_glosario_va_en_el_orden_de_las_filas() -> None:
    normal = " ".join(SQL_LEER_GLOSARIO.split())

    assert normal.startswith("SELECT termino_id, numero, termino,")
    assert normal.endswith("FROM _meta.glosario ORDER BY orden, termino_id")


def test_f054_r13_comparar_iguales_no_da_diferencias() -> None:
    dicc, _ = _dicc_con_glosario()
    esperadas = filas_glosario(dicc)

    assert comparar_glosario(_como_las_devuelve_la_base(esperadas), esperadas) == []


def test_f054_r13_comparar_nombra_el_termino_y_el_campo_que_difiere() -> None:
    dicc, _ = _dicc_con_glosario()
    esperadas = filas_glosario(dicc)
    publicadas = _como_las_devuelve_la_base(esperadas)
    publicadas[0] = (publicadas[0][0], publicadas[0][1], "Otro titulo", *publicadas[0][3:])

    diferencias = comparar_glosario(publicadas, esperadas)

    assert len(diferencias) == 1
    assert "beta" in diferencias[0] and "termino" in diferencias[0]


def test_f054_r13_comparar_ve_terminos_que_sobran_o_faltan() -> None:
    dicc, _ = _dicc_con_glosario()
    esperadas = filas_glosario(dicc)
    publicadas = _como_las_devuelve_la_base(esperadas)[1:]
    publicadas.append(("fantasma", *publicadas[0][1:]))

    diferencias = " ".join(comparar_glosario(publicadas, esperadas))

    assert "beta" in diferencias and "fantasma" in diferencias


def test_f054_r13_comparar_tambien_ve_el_json_distinto() -> None:
    dicc, _ = _dicc_con_glosario()
    esperadas = filas_glosario(dicc)
    publicadas = _como_las_devuelve_la_base(esperadas)
    fila = list(publicadas[2])
    fila[13] = [{"objeto": "stg.presupuesto"}]
    publicadas[2] = tuple(fila)

    diferencias = comparar_glosario(publicadas, esperadas)

    assert any("alfa" in d and "donde" in d for d in diferencias)


@pytest.mark.parametrize(
    ("sql", "esperado"),
    [
        ("WHERE obra_codigo = :obra", "WHERE obra_codigo = NULL"),
        ("WHERE a = :obra AND b = :mes_desde", "WHERE a = NULL AND b = NULL"),
        ("WHERE f = :mes::date", "WHERE f = NULL::date"),
        ("SELECT x::text, '12:00' FROM t", "SELECT x::text, '12:00' FROM t"),
        ("make_date(:anio, 6, 1)", "make_date(NULL, 6, 1)"),
    ],
)
def test_f054_r13_los_parametros_se_sustituyen_por_null(sql: str, esperado: str) -> None:
    assert sustituir_parametros(sql) == esperado


class _CursorExplain:
    def __init__(self, diario, falla_con=None):
        self.diario = diario
        self.falla_con = falla_con

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, sql, params=None):
        self.diario.append(" ".join(str(sql).split()))
        if self.falla_con and str(sql).startswith("EXPLAIN"):
            raise self.falla_con

    def fetchall(self):
        return [("Seq Scan",)]


class _ConexionExplain:
    def __init__(self, diario, falla_con=None):
        self.diario = diario
        self.falla_con = falla_con

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self):
        return _CursorExplain(self.diario, self.falla_con)

    def rollback(self):
        self.diario.append("ROLLBACK")

    def commit(self):  # pragma: no cover - no debe llamarse
        self.diario.append("COMMIT")


def _cliente_explain(falla_con=None):
    from etl_sigrid.infrastructure.postgres.postgres_client import PostgresClient

    diario: list = []
    cliente = object.__new__(PostgresClient)
    cliente.connection = lambda: _ConexionExplain(diario, falla_con)  # type: ignore[method-assign]
    return cliente, diario


def test_f054_r13_explain_va_en_solo_lectura_con_30_s_y_sin_analyze() -> None:
    cliente, diario = _cliente_explain()

    error = cliente.explain_solo_lectura("SELECT 1 FROM mart.fact_seguimiento_mensual")

    assert error is None
    assert "SET LOCAL transaction_read_only = on" in diario
    assert "SET LOCAL statement_timeout = '30s'" in diario
    explain = next(s for s in diario if s.startswith("EXPLAIN"))
    assert explain == "EXPLAIN SELECT 1 FROM mart.fact_seguimiento_mensual"
    assert "ANALYZE" not in explain.upper()
    assert diario[-1] == "ROLLBACK" and "COMMIT" not in diario


def test_f054_r13_explain_que_falla_devuelve_el_motivo_y_deshace() -> None:
    import psycopg

    cliente, diario = _cliente_explain(psycopg.errors.UndefinedTable('relation "mart.x" does not exist'))

    error = cliente.explain_solo_lectura("SELECT 1 FROM mart.x")

    assert error is not None and "mart.x" in error
    assert diario[-1] == "ROLLBACK"


def test_f054_r13_fetch_glosario_publicado_lee_la_tabla() -> None:
    from tests.test_f006_publicacion import _cliente_falso

    diario: list = []
    cliente = _cliente_falso(diario, filas_catalogo=[("abc",)])

    assert cliente.fetch_glosario_publicado() == [("abc",)]
    assert any(d[1] and "FROM _meta.glosario" in d[1] for d in diario)


# ---------------------------------------------------------------------------
# R13 · El comando, con un doble del cliente
# ---------------------------------------------------------------------------


class _PgGlosario:
    """Catálogo y hash al día; el glosario y los EXPLAIN, lo que se le diga."""

    def __init__(self, glosario, explain_falla=None):
        from tests.test_f006_comandos import _catalogo_de_las_fichas, _diccionario_real

        self.catalogo = _catalogo_de_las_fichas()
        self.hash = _diccionario_real()[1]
        self.glosario = glosario
        self.explain_falla = explain_falla or {}
        self.explicadas: list[str] = []

    def list_objetos_catalogo(self, schemas):
        return self.catalogo

    def fetch_hash_publicado(self):
        return ("94", self.hash)

    def fetch_glosario_publicado(self):
        return self.glosario

    def explain_solo_lectura(self, sql_text, timeout_s=30):
        self.explicadas.append(sql_text)
        return next((m for frag, m in self.explain_falla.items() if frag in sql_text), None)


def _filas_del_arbol():
    from tests.test_f006_comandos import _diccionario_real

    return filas_glosario(_diccionario_real()[0])


def _invocar(monkeypatch, pg):
    """Con la configuración falsa de F-006: el comando no depende del `.env`."""
    import main
    from tests.test_f006_publicacion import _cli_runner

    return _cli_runner(monkeypatch, pg).invoke(main.cli, ["check-diccionario"])


def _con_consultas():
    from tests.test_f006_comandos import _diccionario_real

    return [t for t in _diccionario_real()[0].glosario if t.consulta_ejemplo]


def test_f054_r13_cli_glosario_al_dia_y_consultas_que_explican(monkeypatch) -> None:
    pg = _PgGlosario(_como_las_devuelve_la_base(_filas_del_arbol()))

    resultado = _invocar(monkeypatch, pg)

    assert resultado.exit_code == 0, resultado.output
    assert "OK   el glosario publicado ES el del arbol" in resultado.output
    assert len(pg.explicadas) == len(_con_consultas())
    assert all(":" not in re.sub(r"::|'[^']*'", "", sql) for sql in pg.explicadas)


def test_f054_r13_cli_glosario_distinto_sale_con_uno(monkeypatch) -> None:
    from tests.test_f006_comandos import _diccionario_real

    sobrante = filas_glosario(replace(_diccionario_real()[0], glosario=(_termino("fantasma", 99),)))
    filas = _como_las_devuelve_la_base(_filas_del_arbol() + sobrante)
    resultado = _invocar(monkeypatch, _PgGlosario(filas))

    assert resultado.exit_code == 1
    assert "KO   EL GLOSARIO PUBLICADO NO ES EL DEL ARBOL" in resultado.output
    assert "`fantasma` esta publicado y ya no esta en el arbol" in resultado.output


def test_f054_r13_cli_sin_tabla_publicada_sale_con_uno(monkeypatch) -> None:
    resultado = _invocar(monkeypatch, _PgGlosario(None))

    assert resultado.exit_code == 1
    assert "_meta.glosario" in resultado.output


def test_f054_r13_cli_una_consulta_que_no_explica_se_lista_y_sale_con_uno(monkeypatch) -> None:
    consultas = _con_consultas()
    assert consultas, "el glosario real no trae ninguna consulta de ejemplo"
    victima = consultas[0]
    fragmento = sustituir_parametros(victima.consulta_ejemplo)[:40]
    pg = _PgGlosario(
        _como_las_devuelve_la_base(_filas_del_arbol()),
        explain_falla={fragmento: 'relation "x" does not exist'},
    )

    resultado = _invocar(monkeypatch, pg)

    assert resultado.exit_code == 1
    assert f"KO   consulta_ejemplo de `{victima.id}`" in resultado.output
    assert 'relation "x" does not exist' in resultado.output
