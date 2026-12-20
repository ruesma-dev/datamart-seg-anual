# tests/test_f013_informe.py
"""F-013 · R16–R21 (y las salidas de R11, R13 y R14): el informe de `python -m harness.consumo`.

Cada test monta una carpeta de transcripts sintética en `tmp_path` y la pasa con
`--carpeta`; los precios salen de un `consumo.json` de prueba (se apunta la raíz
del arnés a `tmp_path`). Nada lee `~/.claude` ni el git del anfitrión.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from harness import consumo

MARCA_CONTENIDO = "MARCA-CONTENIDO-PRIVADO"
MARCA_CWD = "MARCA-CWD-PRIVADO"
MARCA_DESCRIPCION = "MARCA-DESCRIPCION-PRIVADA"
CARPETA = "C--MARCA-CARPETA-proyecto"
SESION_A = "aaaaaaaa-1111-2222-3333-444444444444"
SESION_B = "bbbbbbbb-5555-6666-7777-888888888888"
PRECIOS = {"entrada": 5, "escritura_cache_5m": 6.25, "escritura_cache_1h": 10,
           "lectura_cache": 0.5, "salida": 25}


def _linea(req: str, *, ts: str, rama: str = "dev", modelo: str = "modelo-a",
           lectura: int = 1_000_000, salida: int = 1000) -> str:
    return json.dumps({
        "type": "assistant", "requestId": req, "timestamp": ts, "gitBranch": rama,
        "cwd": MARCA_CWD,
        "message": {"id": "m-" + req, "model": modelo,
                    "content": [{"type": "text", "text": MARCA_CONTENIDO}],
                    "usage": {"input_tokens": 100, "cache_creation_input_tokens": 1000,
                              "cache_read_input_tokens": lectura, "output_tokens": salida,
                              "cache_creation": {"ephemeral_5m_input_tokens": 0,
                                                 "ephemeral_1h_input_tokens": 1000}}}})


def _escribir(ruta: Path, lineas: list[str]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def _subagente(carpeta: Path, sesion: str, nombre: str, tipo: str, descripcion: str,
               lineas: list[str]) -> None:
    sub = carpeta / sesion / "subagents"
    _escribir(sub / f"agent-{nombre}.jsonl", lineas)
    (sub / f"agent-{nombre}.meta.json").write_text(
        json.dumps({"agentType": tipo, "description": descripcion}), encoding="utf-8")


@pytest.fixture
def carpeta(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Dos sesiones: la A con un implementer de F-013, la B con un reviewer de F-041."""
    raiz_arnes = tmp_path / "arnes"
    (raiz_arnes / "harness").mkdir(parents=True)
    (raiz_arnes / "harness" / "consumo.json").write_text(json.dumps({
        "moneda": "USD", "fecha_precios": "2026-12-06",
        "fuente": "https://ejemplo.invalid/precios", "modelos": {"modelo-a": PRECIOS}}),
        encoding="utf-8")
    monkeypatch.setattr(consumo, "_RAIZ_DEL_ARNES", raiz_arnes)
    carpeta = tmp_path / CARPETA
    _escribir(carpeta / f"{SESION_A}.jsonl", [
        _linea("a1", ts="2026-12-01T09:00:00Z", rama="feature/F-013-consumo"),
        _linea("a2", ts="2026-12-01T09:05:00Z", rama="feature/F-013-consumo"),
        _linea("a3", ts="2026-12-02T09:00:00Z"),
    ])
    _subagente(carpeta, SESION_A, "imp", "implementer",
               f"Implementa F-013 {MARCA_DESCRIPCION}", [
                   _linea("i1", ts="2026-12-02T10:00:00Z", lectura=5_000_000),
                   _linea("i2", ts="2026-12-02T11:00:00Z", lectura=5_000_000)])
    _escribir(carpeta / f"{SESION_B}.jsonl", [_linea("b1", ts="2026-12-03T09:00:00Z")])
    _subagente(carpeta, SESION_B, "rev", "reviewer", f"Revisa F-041 {MARCA_DESCRIPCION}",
               [_linea("r1", ts="2026-12-03T10:00:00Z")])
    return carpeta


def _ejecutar(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    codigo = consumo.main(list(argv))
    salida = capsys.readouterr()
    return codigo, salida.out, salida.err


def _json(capsys: pytest.CaptureFixture[str], carpeta: Path, *argv: str) -> dict:
    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), "--json", *argv)
    assert codigo == 0
    return json.loads(salida)


# --- R16: cabecera, total y tablas ------------------------------------------------


def test_f013_r16_cabecera_con_rango_sesiones_peticiones_y_fecha_de_precios(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta))
    cabecera = salida.splitlines()[0]

    assert codigo == 0
    assert "rango 2026-12-01 → 2026-12-03 (UTC)" in cabecera
    assert "2 sesiones" in cabecera and "7 peticiones" in cabecera
    assert "precios USD de 2026-12-06" in cabecera
    assert "precio de lista" in cabecera


def test_f013_r16_total_y_tablas_por_rol_feature_y_sesion_ordenadas_por_coste(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta))
    lineas = salida.splitlines()

    columnas = next(l for l in lineas if "peticiones" in l and "entrada" in l)
    for columna in ("escritura caché", "lectura caché", "salida", "coste", "% coste"):
        assert columna in columnas
    assert any(l.startswith("TOTAL") for l in lineas)
    for titulo in ("POR ROL", "POR FEATURE", "POR SESIÓN"):
        assert titulo in lineas
    assert "POR MODELO" not in lineas
    rol = lineas[lineas.index("POR ROL") + 1:lineas.index("POR FEATURE")]
    assert [l.split()[0] for l in rol] == ["implementer", "principal", "reviewer"]
    feature = lineas[lineas.index("POR FEATURE") + 1:lineas.index("POR SESIÓN")]
    assert [l.split()[0] for l in feature][:1] == ["F-013"]
    assert any(l.split()[0] == SESION_A[:8] for l in lineas)
    assert SESION_A not in salida


def test_f013_r16_sin_precios_ordena_por_tokens_y_avisa(
        carpeta: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path) -> None:
    monkeypatch.setattr(consumo, "_RAIZ_DEL_ARNES", tmp_path / "sin_precios")

    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta))
    datos = _json(capsys, carpeta)

    assert codigo == 0  # R14: sin consumo.json, tokens sin coste y salida 0
    assert "[AVISO] sin harness/consumo.json: tokens sin coste" in salida
    assert datos["total"]["coste"] is None and datos["precios"] is None
    assert [f["clave"] for f in datos["por_rol"]] == ["implementer", "principal", "reviewer"]


# --- R17: filtros y tablas a elegir -----------------------------------------------


def test_f013_r17_desde_hasta_y_feature_filtran(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    datos = _json(capsys, carpeta, "--desde", "2026-12-02", "--hasta", "2026-12-02")
    assert datos["peticiones"] == 3
    assert datos["rango"] == {"desde": "2026-12-02", "hasta": "2026-12-02"}
    assert datos["filtro"] == {"desde": "2026-12-02", "hasta": "2026-12-02", "feature": None}

    datos = _json(capsys, carpeta, "--feature", "F-013")
    assert datos["peticiones"] == 4
    assert {f["clave"] for f in datos["por_feature"]} == {"F-013"}


def test_f013_r17_por_elige_las_tablas(carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    datos = _json(capsys, carpeta, "--por", "modelo", "--por", "rol")

    assert [f["clave"] for f in datos["por_modelo"]] == ["modelo-a"]
    assert datos["por_rol"] and datos["por_feature"] == [] and datos["por_sesion"] == []

    _, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), "--por", "modelo")
    assert "POR MODELO" in salida.splitlines() and "POR ROL" not in salida.splitlines()


@pytest.mark.parametrize("argumentos", [
    ["--desde", "2026-13-01"], ["--hasta", "ayer"], ["--feature", "13"],
    ["--por", "proyecto"], ["--desconocido"],
])
def test_f013_r17_un_argumento_mal_formado_sale_con_2(
        carpeta: Path, capsys: pytest.CaptureFixture[str], argumentos: list[str]) -> None:
    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), *argumentos)

    assert codigo == 2 and salida == ""


# --- R18: --json -------------------------------------------------------------------


def test_f013_r18_json_con_las_claves_del_diseno(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    datos = _json(capsys, carpeta)

    assert set(datos) == {"rango", "filtro", "precios", "sesiones", "peticiones", "total",
                          "por_rol", "por_feature", "por_sesion", "por_modelo", "avisos"}
    assert datos["precios"] == {"moneda": "USD", "fecha": "2026-12-06",
                                "fuente": "https://ejemplo.invalid/precios", "local": False}
    assert set(datos["total"]) == {"clave", "peticiones", "entrada", "escritura_cache_5m",
                                   "escritura_cache_1h", "lectura_cache", "salida", "coste",
                                   "coste_parcial"}
    assert datos["total"]["escritura_cache_1h"] == 7000
    assert datos["total"]["escritura_cache_5m"] == 0
    assert datos["sesiones"] == 2 and datos["peticiones"] == 7
    assert datos["por_modelo"] == [] and datos["avisos"] == []
    assert datos["por_sesion"][0]["clave"] == SESION_A[:8]


# --- R19: --linea --------------------------------------------------------------------


def test_f013_r19_linea_de_cierre(carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), "--feature", "F-013",
                                  "--linea")

    assert codigo == 0
    assert salida.count("\n") == 1
    assert salida.startswith("Consumo F-013 · 2026-12-01→2026-12-02 · 4 peticiones · ")
    for trozo in ("lectura caché", "escritura", "salida", "entrada", " USD (precios 2026-12-06)",
                  "implementer ", "principal "):
        assert trozo in salida
    assert "reviewer" not in salida


# --- R20: nada que medir ------------------------------------------------------------


def test_f013_r20_sin_carpeta_lo_dice_y_sale_con_0(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    no_existe = tmp_path / "no_existe"

    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(no_existe))
    assert codigo == 0 and "[AVISO] sin transcripts de este proyecto" in salida

    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(no_existe), "--linea")
    assert codigo == 0 and salida.count("\n") == 1
    assert "sin transcripts de este proyecto" in salida


def test_f013_r20_la_raiz_sin_transcripts_lo_dice_y_sale_con_0(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))

    codigo, salida, _ = _ejecutar(capsys, "--raiz", str(tmp_path / "proyecto"), "--json")

    assert codigo == 0
    assert "sin transcripts de este proyecto" in json.loads(salida)["avisos"]


def test_f013_r20_filtro_vacio_lo_dice_y_sale_con_0(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), "--feature", "F-999")
    assert codigo == 0 and "[AVISO] sin peticiones en el filtro" in salida

    codigo, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), "--feature", "F-999",
                                  "--linea")
    assert codigo == 0 and "sin peticiones en el filtro" in salida


# --- Salidas de R11, R13 y R14 ------------------------------------------------------


def test_f013_r11_el_informe_dice_que_se_aplica_el_local(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (consumo._RAIZ_DEL_ARNES / "harness" / "consumo.local.json").write_text(
        json.dumps({"modelos": {"modelo-a": {"salida": 1}}}), encoding="utf-8")

    _, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta))

    assert "con harness/consumo.local.json" in salida.splitlines()[0]
    assert _json(capsys, carpeta)["precios"]["local"] is True


def test_f013_r13_modelo_sin_precio_avisa_y_marca_el_total_parcial(
        carpeta: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _escribir(carpeta / "cccccccc.jsonl",
              [_linea("x1", ts="2026-12-03T12:00:00Z", modelo="modelo-x")])

    datos = _json(capsys, carpeta, "--por", "modelo")
    _, salida, _ = _ejecutar(capsys, "--carpeta", str(carpeta), "--por", "modelo")

    assert datos["total"]["coste_parcial"] is True
    assert {f["clave"]: f["coste"] for f in datos["por_modelo"]}["modelo-x"] is None
    assert any("modelo-x" in a and "parcial" in a for a in datos["avisos"])
    assert "sin precio" in salida and "parcial" in salida


@pytest.mark.parametrize("contenido, clave", [
    ("{roto", "consumo.json"),
    (json.dumps({"moneda": "USD", "fecha_precios": "2026-12-06", "fuente": "x",
                 "modelos": {"modelo-a": {**PRECIOS, "salida": -2}}}),
     "modelos.modelo-a.salida"),
])
def test_f013_r14_precios_invalidos_salen_con_2_y_la_clave(
        carpeta: Path, capsys: pytest.CaptureFixture[str], contenido: str, clave: str) -> None:
    (consumo._RAIZ_DEL_ARNES / "harness" / "consumo.json").write_text(contenido, "utf-8")

    codigo, salida, error = _ejecutar(capsys, "--carpeta", str(carpeta))

    assert codigo == 2 and salida == "" and clave in error


# --- R21: privacidad y solo lectura --------------------------------------------------


def _foto(raiz: Path) -> dict[str, int]:
    return {str(r.relative_to(raiz)): os.stat(r).st_mtime_ns for r in raiz.rglob("*")}


def test_f013_r21_ninguna_salida_lleva_rutas_ni_contenido(
        carpeta: Path, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    with (carpeta / f"{SESION_B}.jsonl").open("a", encoding="utf-8") as fichero:
        fichero.write('{"type": "assistant", "usage": roto\n')
    antes = _foto(tmp_path)
    salidas = []
    for modo in ([], ["--json"], ["--linea"], ["--por", "modelo"]):
        codigo, salida, error = _ejecutar(capsys, "--carpeta", str(carpeta), *modo)
        assert codigo == 0
        salidas.append(salida + error)

    assert _foto(tmp_path) == antes
    todo = "\n".join(salidas)
    assert "1 líneas ilegibles ignoradas" in todo
    for prohibido in (MARCA_CONTENIDO, MARCA_CWD, MARCA_DESCRIPCION, "MARCA-CARPETA",
                      str(tmp_path), tmp_path.as_posix(), "Implementa", "Revisa"):
        assert prohibido not in todo, prohibido
