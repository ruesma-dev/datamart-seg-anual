# tests/test_f054_carga.py
"""
F-054 · Carga del glosario de negocio (R1-R2).

`config/diccionario/glosario.yaml` vive junto a los ficheros de esquema pero NO
es uno de ellos: no declara `esquema`, no trae fichas y no puede entrar por el
bucle que las carga (lo rechazaría con «el fichero declara esquema: »). Sí entra
en el `hash_fuente`, como cualquier YAML del directorio: si cambia el glosario,
lo publicado deja de ser lo del árbol y `check-diccionario` tiene que verlo.

Todo con directorios temporales: ningún test depende del contenido real del
glosario, que es de Control de Costes y cambia con cada versión de su PDF.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from etl_sigrid.infrastructure.diccionario.cargador_yaml import (
    FICHERO_GLOSARIO,
    DiccionarioIlegible,
    cargar_diccionario,
)

GLOBAL_MINIMO = "version: 1\nbase: sigrid_dm\npendientes: []\n"

GLOSARIO_VALIDO = """\
version: 1
dueno: Control de Costes
fuente: docs/referencia/09_glosario_terminos_ruesma.md (10/12/2026)
terminos:
  incurrido:
    numero: 13
    termino: Incurrido / coste incurrido
    sinonimos_texto: Coste real, coste incurrido.
    nombres: [incurrido, coste real]
    significado: Es el coste registrado e imputado.
    cuando: En cada cierre mensual.
    trampas:
      - No es lo facturado.
    definicion: negocio
    fuente: Control de Costes, termino 13
    contraste: difiere
    discrepancias:
      - negocio: Sin los proporcionales.
        datamart: Con ellos en importe_mes.
        resuelve: NEGOCIO
    notas: []
    donde:
      - objeto: mart.fact_seguimiento_mensual
        columnas: [categoria]
        valores:
          categoria: [CD]
    consulta_ejemplo: SELECT 1 FROM mart.fact_seguimiento_mensual WHERE obra_codigo = :obra
    relacionados: [coste_real]
    orden: 13
"""


def _directorio(tmp_path: Path, glosario: str | None = GLOSARIO_VALIDO) -> Path:
    (tmp_path / "00_global.yaml").write_text(GLOBAL_MINIMO, encoding="utf-8")
    if glosario is not None:
        (tmp_path / FICHERO_GLOSARIO).write_text(glosario, encoding="utf-8")
    return tmp_path


# ---------------------------------------------------------------------------
# R1 · Se lee aparte de los ficheros de esquema y entra en el hash
# ---------------------------------------------------------------------------


def test_f054_r1_el_fichero_se_llama_glosario_yaml() -> None:
    assert FICHERO_GLOSARIO == "glosario.yaml"


def test_f054_r1_el_glosario_se_carga_como_terminos_y_no_como_fichas(tmp_path) -> None:
    dicc, _ = cargar_diccionario(_directorio(tmp_path))

    assert dicc.fichas == ()
    assert [t.id for t in dicc.glosario] == ["incurrido"]
    termino = dicc.glosario[0]
    assert termino.numero == 13
    assert termino.termino == "Incurrido / coste incurrido"
    assert termino.nombres == ("incurrido", "coste real")
    assert termino.trampas == ("No es lo facturado.",)
    assert termino.contraste == "difiere"
    assert termino.discrepancias[0].resuelve == "NEGOCIO"
    assert termino.donde[0].objeto == "mart.fact_seguimiento_mensual"
    assert termino.donde[0].columnas == ("categoria",)
    assert termino.donde[0].valores == (("categoria", ("CD",)),)
    assert termino.relacionados == ("coste_real",)
    assert termino.orden == 13
    assert termino.fuente == "Control de Costes, termino 13"


def test_f054_r1_sin_glosario_el_diccionario_carga_igual(tmp_path) -> None:
    dicc, _ = cargar_diccionario(_directorio(tmp_path, glosario=None))

    assert dicc.glosario == ()


def test_f054_r1_el_glosario_entra_en_el_hash_fuente(tmp_path) -> None:
    directorio = _directorio(tmp_path)
    _, antes = cargar_diccionario(directorio)

    (directorio / FICHERO_GLOSARIO).write_text(
        GLOSARIO_VALIDO.replace("En cada cierre mensual.", "En cada cierre."),
        encoding="utf-8",
    )
    _, despues = cargar_diccionario(directorio)

    assert antes != despues


def test_f054_r1_sin_glosario_el_hash_es_otro(tmp_path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    _, con = cargar_diccionario(_directorio(tmp_path / "a"))
    _, sin = cargar_diccionario(_directorio(tmp_path / "b", glosario=None))

    assert con != sin


def test_f054_r1_un_termino_sin_orden_ni_opcionales_carga(tmp_path) -> None:
    minimo = (
        "version: 1\nterminos:\n  abc:\n    numero: 1\n    termino: ABC\n"
        "    nombres: [abc]\n    significado: La revision.\n"
        "    definicion: negocio\n    fuente: x\n    contraste: sin_dato\n"
    )
    dicc, _ = cargar_diccionario(_directorio(tmp_path, minimo))

    termino = dicc.glosario[0]
    assert termino.orden is None
    assert termino.sinonimos_texto is None and termino.cuando is None
    assert termino.consulta_ejemplo is None
    assert termino.trampas == () and termino.donde == () and termino.notas == ()


# ---------------------------------------------------------------------------
# R2 · Lo que no se puede representar sale como DiccionarioIlegible
# ---------------------------------------------------------------------------


def _ilegible(tmp_path: Path, glosario: str) -> DiccionarioIlegible:
    with pytest.raises(DiccionarioIlegible) as exc:
        cargar_diccionario(_directorio(tmp_path, glosario))
    return exc.value


def test_f054_r2_un_glosario_que_no_parsea_nombra_el_fichero(tmp_path) -> None:
    error = _ilegible(tmp_path, "terminos: [abc,\n")

    assert any(e.fichero == "glosario.yaml" for e in error.errores)
    assert "linea" in str(error).lower()


def test_f054_r2_la_raiz_tiene_que_ser_un_mapa(tmp_path) -> None:
    error = _ilegible(tmp_path, "- uno\n- dos\n")

    assert any(e.fichero == "glosario.yaml" for e in error.errores)


@pytest.mark.parametrize(
    ("original", "mal", "donde"),
    [
        ("dueno: Control de Costes", "duenio: Control de Costes", "duenio"),
        ("    termino: Incurrido / coste incurrido", "    terminon: Incurrido", "terminon"),
        ("        resuelve: NEGOCIO", "        resuelve: NEGOCIO\n        porque: x", "porque"),
        ("        columnas: [categoria]", "        columna: [categoria]", "columna"),
    ],
    ids=["raiz", "termino", "discrepancia", "donde"],
)
def test_f054_r2_una_clave_desconocida_es_ilegible(tmp_path, original, mal, donde) -> None:
    error = _ilegible(tmp_path, GLOSARIO_VALIDO.replace(original, mal))

    assert any(
        e.fichero == "glosario.yaml" and f"`{donde}`" in e.detalle for e in error.errores
    ), error.errores


def test_f054_r2_el_error_de_un_termino_nombra_el_termino(tmp_path) -> None:
    error = _ilegible(
        tmp_path, GLOSARIO_VALIDO.replace("    termino: Incurrido", "    terminon: Incurrido")
    )

    assert any(e.objeto == "incurrido" for e in error.errores)


def test_f054_r2_una_nota_tiene_que_ser_un_texto(tmp_path) -> None:
    error = _ilegible(tmp_path, GLOSARIO_VALIDO.replace("    notas: []", "    notas:\n      - texto: x"))

    assert any(e.objeto == "incurrido" and "nota" in e.detalle for e in error.errores)


def test_f054_r2_el_numero_tiene_que_ser_un_entero(tmp_path) -> None:
    error = _ilegible(tmp_path, GLOSARIO_VALIDO.replace("numero: 13", "numero: trece"))

    assert any(e.objeto == "incurrido" and "numero" in e.detalle for e in error.errores)


def test_f054_r2_terminos_tiene_que_ser_un_mapa(tmp_path) -> None:
    error = _ilegible(tmp_path, "version: 1\nterminos: [uno]\n")

    assert any("terminos" in e.detalle for e in error.errores)


def test_f054_r2_un_termino_sin_cuerpo_es_ilegible(tmp_path) -> None:
    error = _ilegible(tmp_path, "version: 1\nterminos:\n  abc: hola\n")

    assert any(e.objeto == "abc" for e in error.errores)


def test_f054_r2_publicar_con_glosario_ilegible_falla_sin_conexion(tmp_path) -> None:
    """El paso termina FAILED sin tocar la base, como con cualquier YAML roto."""
    from etl_sigrid.domain.entities import StepStatus
    from tests.test_f006_publicacion import _ClienteEspia, _paso

    directorio = _directorio(tmp_path, "terminos: [abc,\n")
    espia = _ClienteEspia()

    resultado = _paso(("build_mart",), espia, directorio=directorio).run()

    assert resultado.status is StepStatus.FAILED
    assert espia.llamadas == []
    assert "glosario.yaml" in resultado.error_message
