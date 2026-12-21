# tests/test_f013_lectura.py
"""F-013 · R1–R9: localizar, leer y atribuir las peticiones de los transcripts.

Todo trabaja sobre transcripts sintéticos en `tmp_path`, con la forma medida el
2026-12-06 (`design.md` §1). Ningún test lee `~/.claude` ni el git del anfitrión.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from harness import consumo

MARCA_CONTENIDO = "MARCA-CONTENIDO-PRIVADO"
MARCA_CWD = "MARCA-CWD-PRIVADO"


def _asistente(req: str | None = "req-1", mid: str = "msg-1", *, modelo: str = "modelo-a",
               entrada: int = 10, e5: int = 100, e1h: int = 0, lectura: int = 1000,
               salida: int = 50, ts: str = "2026-12-01T10:00:00.000Z", rama: str = "dev",
               desglose: bool = True, **usage_extra: object) -> dict:
    usage: dict = {
        "input_tokens": entrada,
        "cache_creation_input_tokens": e5 + e1h,
        "cache_read_input_tokens": lectura,
        "output_tokens": salida,
        "output_tokens_details": {"thinking_tokens": 7},
        "service_tier": "standard",
        "speed": "standard",
    }
    if desglose:
        usage["cache_creation"] = {"ephemeral_5m_input_tokens": e5,
                                   "ephemeral_1h_input_tokens": e1h}
    usage.update(usage_extra)
    linea = {"type": "assistant", "requestId": req, "timestamp": ts, "gitBranch": rama,
             "cwd": MARCA_CWD,
             "message": {"id": mid, "model": modelo, "usage": usage,
                         "content": [{"type": "text", "text": MARCA_CONTENIDO}]}}
    if req is None:
        del linea["requestId"]
    return linea


def _escribir(ruta: Path, lineas: list[dict | str]) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(l if isinstance(l, str) else json.dumps(l) for l in lineas)
                    + "\n", encoding="utf-8")
    return ruta


def _leer(ruta: Path, *, sesion: str = "s", rol: str = "principal",
          ids: set[str] | None = None) -> tuple[list[consumo.Peticion], consumo.Avisos]:
    avisos = consumo.Avisos()
    return consumo.leer_fichero(ruta, sesion, rol, ids or set(), avisos), avisos


# --- R1 y R2: dónde están los transcripts --------------------------------------


@pytest.mark.parametrize("ruta, esperado", [
    (r"C:\Users\ana\PycharmProjects\mi_proyecto", "C--Users-ana-PycharmProjects-mi-proyecto"),
    ("/home/ana/proyectos/mi.proyecto", "-home-ana-proyectos-mi-proyecto"),
    ("/srv/año 2026", "-srv-a-o-2026"),
])
def test_f013_r1_codifica_cada_caracter_no_alfanumerico(ruta: str, esperado: str) -> None:
    assert consumo.codificar_ruta(ruta) == esperado


def test_f013_r1_usa_claude_config_dir_si_esta_definida(tmp_path: Path) -> None:
    raiz = tmp_path / "proyecto"
    entorno = {"CLAUDE_CONFIG_DIR": str(tmp_path / "config")}

    carpeta = consumo.carpeta_de_transcripts(raiz, entorno)

    assert carpeta == tmp_path / "config" / "projects" / consumo.codificar_ruta(
        str(raiz.resolve()))


def test_f013_r1_sin_variable_usa_la_carpeta_claude_del_usuario(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(consumo.Path, "home", lambda: tmp_path / "casa")
    raiz = tmp_path / "proyecto"

    for entorno in ({}, {"CLAUDE_CONFIG_DIR": ""}):
        carpeta = consumo.carpeta_de_transcripts(raiz, entorno)
        assert carpeta == (tmp_path / "casa" / ".claude" / "projects"
                           / consumo.codificar_ruta(str(raiz.resolve())))


def test_f013_r2_carpeta_explicita_sustituye_a_la_calculada(tmp_path: Path) -> None:
    entorno = {"CLAUDE_CONFIG_DIR": str(tmp_path / "config")}
    otras = [tmp_path / "a", tmp_path / "b"]

    assert consumo.carpetas_a_leer(tmp_path, otras, entorno) == otras
    assert consumo.carpetas_a_leer(tmp_path / "otra_raiz", [], entorno) == [
        consumo.carpeta_de_transcripts(tmp_path / "otra_raiz", entorno)]


# --- R3, R4 y R8: qué ficheros, qué campos, qué rol y qué sesión ----------------


def _carpeta_con_subagente(tmp_path: Path, meta: dict | str | None) -> Path:
    carpeta = tmp_path / "transcripts"
    sesion = "11112222-aaaa-bbbb-cccc-000000000000"
    _escribir(carpeta / f"{sesion}.jsonl", [_asistente("p-1", "m-1")])
    sub = carpeta / sesion / "subagents"
    _escribir(sub / "agent-abc.jsonl", [_asistente("s-1", "n-1", rama="dev")])
    if isinstance(meta, dict):
        (sub / "agent-abc.meta.json").write_text(json.dumps(meta), encoding="utf-8")
    elif isinstance(meta, str):
        (sub / "agent-abc.meta.json").write_text(meta, encoding="utf-8")
    # Lo que no se lee: ni otros ficheros ni otras subcarpetas.
    _escribir(carpeta / sesion / "tool-results" / "agent-x.jsonl", [_asistente("x", "x")])
    _escribir(sub / "otro.jsonl", [_asistente("y", "y")])
    _escribir(carpeta / "notas.txt", [_asistente("z", "z")])
    return carpeta


def test_f013_r3_r8_lee_la_sesion_y_su_subagente_con_su_rol(tmp_path: Path) -> None:
    carpeta = _carpeta_con_subagente(
        tmp_path, {"agentType": "implementer", "description": "Implementa F-013"})
    avisos = consumo.Avisos()

    peticiones = consumo.leer_carpeta(carpeta, avisos)

    assert sorted((p.rol, p.sesion) for p in peticiones) == [
        ("implementer", "11112222-aaaa-bbbb-cccc-000000000000"),
        ("principal", "11112222-aaaa-bbbb-cccc-000000000000"),
    ]
    assert avisos.textos() == []


def test_f013_r8_sin_meta_el_rol_es_desconocido(tmp_path: Path) -> None:
    peticiones = consumo.leer_carpeta(_carpeta_con_subagente(tmp_path, None), consumo.Avisos())

    assert sorted(p.rol for p in peticiones) == ["desconocido", "principal"]


def test_f013_r4_solo_cuenta_lineas_assistant_con_usage(tmp_path: Path) -> None:
    usuario = _asistente("u-1", "u-1")
    usuario["type"] = "user"
    sin_usage = _asistente("v-1", "v-1")
    del sin_usage["message"]["usage"]
    texto_con_usage = {"type": "user", "message": {"content": '"usage" aparece en el texto'}}
    ruta = _escribir(tmp_path / "s.jsonl", [usuario, sin_usage, texto_con_usage,
                                            {"type": "cost-state", "modelUsage": {}},
                                            _asistente("ok", "ok")])

    peticiones, avisos = _leer(ruta)

    assert len(peticiones) == 1
    assert avisos.textos() == []


def test_f013_r4_la_peticion_lleva_modelo_y_fecha_utc(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente(modelo="modelo-b", ts="2026-12-01T23:30:00.000-02:00")])

    (peticion,), _ = _leer(ruta, sesion="ses", rol="principal")

    assert peticion.modelo == "modelo-b"
    assert peticion.fecha == date(2026, 12, 2)
    assert peticion.sesion == "ses" and peticion.rol == "principal"


# --- R5: una petición repartida en varias líneas cuenta una vez -----------------


def test_f013_r5_lineas_repetidas_cuentan_una_vez_con_la_salida_maxima(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente("r", "m", salida=5),
        _asistente("r", "m", salida=80),
        _asistente("r", "m", salida=40),
        _asistente("r", "otro-mensaje", salida=1),
    ])

    peticiones, _ = _leer(ruta)

    assert len(peticiones) == 2
    repetida = max(peticiones, key=lambda p: p.salida)
    assert (repetida.entrada, repetida.escritura_5m, repetida.lectura, repetida.salida) == (
        10, 100, 1000, 80)


def test_f013_r5_sin_request_id_la_clave_es_el_id_del_mensaje(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente(None, "m-1"), _asistente(None, "m-1"), _asistente(None, "m-2")])

    peticiones, _ = _leer(ruta)

    assert len(peticiones) == 2


def test_f013_r5_la_deduplicacion_es_por_fichero(tmp_path: Path) -> None:
    uno = _escribir(tmp_path / "a.jsonl", [_asistente("r", "m")])
    dos = _escribir(tmp_path / "b.jsonl", [_asistente("r", "m")])

    assert len(_leer(uno)[0]) + len(_leer(dos)[0]) == 2


# --- R6: cinco cantidades ---------------------------------------------------------


def test_f013_r6_separa_las_cinco_cantidades_sin_sumar_el_pensamiento(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente(entrada=3, e5=20, e1h=300, lectura=4000, salida=55)])

    (p,), avisos = _leer(ruta)

    assert (p.entrada, p.escritura_5m, p.escritura_1h, p.lectura, p.salida) == (
        3, 20, 300, 4000, 55)
    assert p.estandar is True
    assert avisos.textos() == []


def test_f013_r6_sin_desglose_la_escritura_va_a_5_min_y_avisa(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente("a", "a", e5=200, e1h=50, desglose=False),
        _asistente("a", "a", e5=200, e1h=50, desglose=False),
        _asistente("b", "b", e5=7, desglose=False),
        _asistente("c", "c"),
    ])

    peticiones, avisos = _leer(ruta)

    assert sorted((p.escritura_5m, p.escritura_1h) for p in peticiones) == [
        (7, 0), (100, 0), (250, 0)]
    assert any("2 peticiones sin desglose" in t for t in avisos.textos())


def test_f013_r6_una_peticion_a_cero_no_cuenta(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente("z", "z", modelo="<synthetic>", entrada=0, e5=0, lectura=0, salida=0),
        _asistente("a", "a"),
    ])

    peticiones, _ = _leer(ruta)

    assert [p.modelo for p in peticiones] == ["modelo-a"]


# --- R7: lo ilegible se salta, se cuenta y se avisa -------------------------------


def test_f013_r7_lineas_rotas_y_campos_que_faltan_se_saltan_con_aviso(tmp_path: Path) -> None:
    sin_salida = _asistente("x", "x")
    del sin_salida["message"]["usage"]["output_tokens"]
    texto_en_salida = _asistente("y", "y", salida="mucho")  # type: ignore[arg-type]
    ruta = _escribir(tmp_path / "s.jsonl", [
        '{"type": "assistant", "message": {"usage": {"input_tokens": 1',
        sin_salida, texto_en_salida, _asistente("ok", "ok")])

    peticiones, avisos = _leer(ruta)

    assert len(peticiones) == 1
    assert "3 líneas ilegibles ignoradas" in avisos.textos()


def test_f013_r7_un_meta_ilegible_se_salta_con_aviso(tmp_path: Path) -> None:
    carpeta = _carpeta_con_subagente(tmp_path, "{esto no es json")
    avisos = consumo.Avisos()

    peticiones = consumo.leer_carpeta(carpeta, avisos)

    assert sorted(p.rol for p in peticiones) == ["desconocido", "principal"]
    assert any("1 .meta.json ilegible" in t for t in avisos.textos())


# --- R9: a qué feature va cada petición -------------------------------------------


@pytest.mark.parametrize("rama, ids, esperado", [
    ("feature/F-013-consumo", set(), "F-013"),
    ("feature/F-013-consumo", {"F-072"}, "F-013"),
    ("dev", {"F-072"}, "F-072"),
    ("dev", {"F-072", "F-041"}, "sin feature"),
    (None, set(), "sin feature"),
    ("hotfix/F-013", set(), "sin feature"),
])
def test_f013_r9_feature_por_rama_y_si_no_por_description(
        rama: str | None, ids: set[str], esperado: str) -> None:
    assert consumo.feature_de(rama, ids) == esperado


@pytest.mark.parametrize("descripcion, esperado", [
    ("Implementa F-041 en su rama", "F-041"),
    ("Revisa F-041 y F-072", "sin feature"),
    ("Explora el árbol", "sin feature"),
])
def test_f013_r9_el_subagente_toma_el_id_unico_de_su_description(
        tmp_path: Path, descripcion: str, esperado: str) -> None:
    carpeta = _carpeta_con_subagente(
        tmp_path, {"agentType": "reviewer", "description": descripcion})

    peticiones = consumo.leer_carpeta(carpeta, consumo.Avisos())

    assert {p.rol: p.feature for p in peticiones} == {
        "reviewer": esperado, "principal": "sin feature"}


def test_f013_r9_se_decide_peticion_a_peticion(tmp_path: Path) -> None:
    ruta = _escribir(tmp_path / "s.jsonl", [
        _asistente("a", "a", rama="dev"),
        _asistente("b", "b", rama="feature/F-013-consumo"),
    ])

    peticiones, _ = _leer(ruta, ids={"F-072"})

    assert sorted(p.feature for p in peticiones) == ["F-013", "F-072"]


# --- O4: un .jsonl que no se abre no tumba la lectura ---------------------------------


def test_f013_o4_un_jsonl_que_no_se_abre_se_cuenta_y_sigue_con_los_demas(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    carpeta = tmp_path / "proyecto"
    _escribir(carpeta / "sesion-buena.jsonl", [_asistente()])
    cerrado = _escribir(carpeta / "sesion-cerrada.jsonl", [_asistente("req-2", "msg-2")])
    abrir_original = Path.open

    def _denegado(self: Path, *args: object, **kwargs: object):
        if self == cerrado:
            raise PermissionError(13, "Permission denied", str(cerrado))
        return abrir_original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", _denegado)
    avisos = consumo.Avisos()

    peticiones = consumo.leer_carpeta(carpeta, avisos)

    assert [p.sesion for p in peticiones] == ["sesion-buena"]
    textos = avisos.textos()
    assert "1 .jsonl ilegibles ignorados" in textos
    assert not any(str(tmp_path) in t or "sesion-cerrada" in t for t in textos)
