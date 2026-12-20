# tests/test_f082_declaracion.py
"""F-082 · R5–R8: `e2e_no_aplica` y la declaración del objeto raíz de `servicios.json`.

Un mono-proyecto declara su capa e2e en el objeto raíz, con `"servicios": []`,
y cualquier dueño de UI puede decir por escrito que no tiene navegador con
`e2e_no_aplica`. Sin red ni git: todo en `tmp_path`. Ningún test lee el
`servicios.json` del anfitrión (estos tests viajan a los proyectos).
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

import pytest

from harness import servicios
from harness.servicios import BloqueE2E, cargar_servicios

E2E_MINIMO = {"url_base": "http://localhost:8000", "rutas_ui": ["web/**"]}


def _declarar(raiz: Path, datos: dict) -> None:
    fichero = raiz / "harness" / "servicios.json"
    fichero.parent.mkdir(parents=True, exist_ok=True)
    fichero.write_text(json.dumps(datos), encoding="utf-8")


def _con_servicio(raiz: Path, **extra: object) -> list:
    (raiz / "svc").mkdir(exist_ok=True)
    _declarar(raiz, {"servicios": [
        {"nombre": "svc", "ruta": "svc", "lenguaje": "python", **extra}]})
    return cargar_servicios(raiz=str(raiz))


# --- R5: `e2e_no_aplica` en un servicio --------------------------------------


def test_f082_r5_servicio_con_e2e_no_aplica(tmp_path: Path) -> None:
    (servicio,) = _con_servicio(tmp_path, e2e_no_aplica="plantillas de correo")

    assert servicio.e2e_no_aplica == "plantillas de correo"
    assert servicio.e2e is None


def test_f082_r5_sin_la_clave_es_none(tmp_path: Path) -> None:
    (servicio,) = _con_servicio(tmp_path)

    assert servicio.e2e_no_aplica is None


@pytest.mark.parametrize("valor", ["", "   ", 3, None, ["x"], True],
                         ids=["vacio", "blancos", "entero", "null", "lista", "booleano"])
def test_f082_r5_motivo_vacio_o_no_texto_falla(tmp_path: Path, valor: object) -> None:
    with pytest.raises(ValueError, match="'svc'.*e2e_no_aplica"):
        _con_servicio(tmp_path, e2e_no_aplica=valor)


def test_f082_r5_e2e_y_e2e_no_aplica_a_la_vez_falla(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="'svc'.*e2e_no_aplica"):
        _con_servicio(tmp_path, e2e=E2E_MINIMO, e2e_no_aplica="no hay navegador")


# --- R6: el objeto raíz -------------------------------------------------------


def test_f082_r6_sin_fichero_la_raiz_no_declara_nada(tmp_path: Path) -> None:
    raiz = servicios.cargar_raiz(raiz=str(tmp_path))

    assert raiz == servicios.DeclaracionRaiz()
    assert raiz.e2e is None and raiz.e2e_no_aplica is None


def test_f082_r6_raiz_con_e2e(tmp_path: Path) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e": {**E2E_MINIMO, "rutas_ui": ["web\\**"]}})

    raiz = servicios.cargar_raiz(raiz=str(tmp_path))

    assert raiz.e2e == BloqueE2E(url_base="http://localhost:8000", rutas_ui=("web/**",))
    assert raiz.e2e_no_aplica is None


def test_f082_r6_raiz_con_e2e_no_aplica(tmp_path: Path) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e_no_aplica": "solo una API JSON"})

    raiz = servicios.cargar_raiz(raiz=str(tmp_path))

    assert raiz.e2e is None
    assert raiz.e2e_no_aplica == "solo una API JSON"


def test_f082_r6_raiz_con_las_dos_falla(tmp_path: Path) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e": E2E_MINIMO, "e2e_no_aplica": "x"})

    with pytest.raises(ValueError, match="e2e_no_aplica"):
        servicios.cargar_raiz(raiz=str(tmp_path))


@pytest.mark.parametrize("bloque", [
    {"rutas_ui": ["web/**"]},
    {"url_base": "http://localhost:8000", "rutas_ui": []},
    {**E2E_MINIMO, "clave_rara": 1},
    "no es un objeto",
], ids=["sin url_base", "rutas_ui vacia", "clave desconocida", "no objeto"])
def test_f082_r6_bloque_raiz_con_la_validacion_de_un_servicio(
    tmp_path: Path, bloque: object
) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e": bloque})

    with pytest.raises(ValueError, match="e2e"):
        servicios.cargar_raiz(raiz=str(tmp_path))


@pytest.mark.parametrize("valor", ["", 7], ids=["vacio", "no texto"])
def test_f082_r6_motivo_raiz_vacio_o_no_texto_falla(tmp_path: Path, valor: object) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e_no_aplica": valor})

    with pytest.raises(ValueError, match="e2e_no_aplica"):
        servicios.cargar_raiz(raiz=str(tmp_path))


# --- R7: `"servicios": []` sigue el camino del mono-proyecto -------------------


def test_f082_r7_lista_vacia_con_raiz_declarada(tmp_path: Path, capsys) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e": E2E_MINIMO})
    ruta = str(tmp_path / "harness" / "servicios.json")

    assert cargar_servicios(raiz=str(tmp_path)) == []
    assert servicios.main(["--shell", "--ruta", ruta, "--raiz", str(tmp_path)]) == 0
    assert capsys.readouterr().out == ""
    assert servicios.main(["--validar", "--ruta", ruta, "--raiz", str(tmp_path)]) == 0
    salida = capsys.readouterr().out
    assert "sin harness/servicios.json" not in salida
    assert "raíz" in salida and "e2e" in salida, salida


def test_f082_r7_validar_falla_con_la_raiz_rota(tmp_path: Path, capsys) -> None:
    _declarar(tmp_path, {"servicios": [], "e2e": E2E_MINIMO, "e2e_no_aplica": "x"})
    ruta = str(tmp_path / "harness" / "servicios.json")

    assert servicios.main(["--validar", "--ruta", ruta, "--raiz", str(tmp_path)]) == 1
    assert "e2e_no_aplica" in capsys.readouterr().err


# --- R8: el nombre `raiz` queda reservado -------------------------------------


def test_f082_r8_nombre_reservado_con_e2e_en_la_raiz(tmp_path: Path) -> None:
    (tmp_path / "svc").mkdir()
    _declarar(tmp_path, {"e2e": E2E_MINIMO, "servicios": [
        {"nombre": servicios.NOMBRE_RAIZ, "ruta": "svc", "lenguaje": "python"}]})

    with pytest.raises(ValueError, match="'raiz'.*reservado"):
        servicios.cargar_raiz(raiz=str(tmp_path))


def test_f082_r8_sin_e2e_en_la_raiz_el_nombre_raiz_vale(tmp_path: Path) -> None:
    (tmp_path / "svc").mkdir()
    _declarar(tmp_path, {"servicios": [
        {"nombre": "raiz", "ruta": "svc", "lenguaje": "python"}]})

    assert servicios.cargar_raiz(raiz=str(tmp_path)) == servicios.DeclaracionRaiz()
    assert [s.nombre for s in cargar_servicios(raiz=str(tmp_path))] == ["raiz"]


# --- R9: un arnés anterior ignora las claves nuevas ----------------------------


def test_f082_r9_e2e_no_aplica_no_se_parece_a_una_clave_vigilada() -> None:
    assert difflib.get_close_matches(
        "e2e_no_aplica", servicios.CLAVES_VIGILADAS, cutoff=0.8) == []


def test_f082_r9_sin_conocer_la_clave_se_ignora(tmp_path: Path, monkeypatch) -> None:
    """Un arnés 1.9–1.12 no tiene `e2e_no_aplica` en `CLAVES_DE_SERVICIO`."""
    anteriores = tuple(c for c in servicios.CLAVES_DE_SERVICIO if c != "e2e_no_aplica")
    monkeypatch.setattr(servicios, "CLAVES_DE_SERVICIO", anteriores)

    servicios._rechazar_clave_parecida(
        {"nombre": "svc", "e2e_no_aplica": "plantillas de correo"}, "svc")


# --- R17: el ejemplo documenta las dos formas nuevas -------------------------

EJEMPLO = Path(__file__).resolve().parents[1] / "harness" / "servicios.ejemplo.json"


def test_f082_r17_el_doc_del_ejemplo_explica_la_raiz_y_el_no_aplica() -> None:
    doc = json.loads(EJEMPLO.read_text(encoding="utf-8"))["$doc"]

    assert '"servicios": []' in doc and "mono-proyecto" in doc
    assert "e2e_no_aplica" in doc and "UI SIN DECLARAR" in doc
    assert "SOLO si este repositorio es un monorepo" not in doc


def test_f082_r17_el_ejemplo_carga_con_un_servicio_e2e_no_aplica(tmp_path: Path) -> None:
    datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    for entrada in datos["servicios"]:
        (tmp_path / entrada["ruta"]).mkdir(parents=True, exist_ok=True)
        for ruta in entrada.get("depende_de", []):
            (tmp_path / ruta).mkdir(parents=True, exist_ok=True)
        for ruta in entrada.get("ejecutar_siempre", []):
            fichero = tmp_path / entrada["ruta"] / ruta
            fichero.parent.mkdir(parents=True, exist_ok=True)
            fichero.write_text("", encoding="utf-8")
    _declarar(tmp_path, datos)

    cargados = cargar_servicios(raiz=str(tmp_path))

    assert [s.nombre for s in cargados if s.e2e_no_aplica] == ["email"]
    assert servicios.cargar_raiz(raiz=str(tmp_path)) == servicios.DeclaracionRaiz()
