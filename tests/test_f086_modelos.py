# tests/test_f086_modelos.py
"""F-086 · R3–R13: `harness/modelos.py`, el modelo configurado de cada rol.

Todo corre sobre árboles desechables en `tmp_path`: un `.claude/agents/` con
los cinco agentes mínimos y el `harness/consumo.json` del payload (D3: los
modelos válidos son los que tienen precio).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from harness import modelos
from harness.modelos import ConfigInvalida

RAIZ = Path(__file__).resolve().parents[1]
CONSUMO = RAIZ / "harness" / "consumo.json"

FABLE = "claude-fable-5-2"
OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
SERIE = {
    "leader": OPUS,
    "spec-author": FABLE,
    "implementer": OPUS,
    "reviewer": OPUS,
    "qa-e2e": OPUS,
}


def _agente(modelo: str | None, nombre: str = "x", eol: str = "\n",
            extra: str = "", cuerpo: str = "Cuerpo del agente.\n") -> str:
    lineas = ["---", f"name: {nombre}"]
    if modelo is not None:
        lineas.append(f"model: {modelo}")
    lineas.append("effort: high")
    if extra:
        lineas.extend(extra.splitlines())
    lineas.append("---")
    return eol.join(lineas) + eol + cuerpo.replace("\n", eol)


def _arbol(tmp_path: Path, agentes: dict[str, str] | None = None,
           local: object = None, consumo: bool = True) -> Path:
    """Proyecto desechable: agentes con el modelo dado y, si se pide, el fichero local."""
    carpeta = tmp_path / ".claude" / "agents"
    carpeta.mkdir(parents=True)
    for rol, modelo in (SERIE if agentes is None else agentes).items():
        (carpeta / f"{rol}.md").write_text(_agente(modelo, rol), encoding="utf-8", newline="")
    (tmp_path / "harness").mkdir()
    if consumo:
        shutil.copy(CONSUMO, tmp_path / "harness" / "consumo.json")
    if local is not None:
        texto = local if isinstance(local, str) else json.dumps(local)
        (tmp_path / "harness" / "modelos.local.json").write_text(texto, encoding="utf-8")
    return tmp_path


def _error(raiz: Path) -> str:
    with pytest.raises(ConfigInvalida) as error:
        modelos.cargar_config(raiz)
    return str(error.value)


# --- R3: los modelos de serie -----------------------------------------------------


def test_f086_r3_modelos_de_serie() -> None:
    assert modelos.MODELOS_DE_SERIE == SERIE


def test_f086_r3_los_de_serie_son_validos_con_el_consumo_del_payload() -> None:
    validos = modelos.modelos_validos(RAIZ)

    for rol, modelo in modelos.MODELOS_DE_SERIE.items():
        assert modelo in validos, rol


def test_f086_d3_los_validos_son_los_que_tienen_precio(tmp_path: Path) -> None:
    raiz = _arbol(tmp_path)
    (raiz / "harness" / "consumo.local.json").write_text(json.dumps({"modelos": {
        "global.anthropic.claude-fable-5-2": {
            "entrada": 8, "escritura_cache_5m": 10, "escritura_cache_1h": 16,
            "lectura_cache": 0.2, "salida": 40}}}), encoding="utf-8")

    validos = modelos.modelos_validos(raiz)

    assert set(validos) == {FABLE, OPUS, SONNET, "claude-haiku-5-5",
                            "global.anthropic.claude-fable-5-2"}


def test_f086_d3_sin_consumo_valen_los_de_serie(tmp_path: Path) -> None:
    raiz = _arbol(tmp_path, consumo=False)

    assert set(modelos.modelos_validos(raiz)) == set(SERIE.values())


def test_f086_d3_un_consumo_roto_es_configuracion_invalida(tmp_path: Path) -> None:
    raiz = _arbol(tmp_path, local={"modelos": {"reviewer": OPUS}})
    (raiz / "harness" / "consumo.local.json").write_text("{roto", encoding="utf-8")

    assert "harness/consumo.local.json" in _error(raiz)


# --- R4: el fichero local, encima de los de serie (D1) ------------------------------


def test_f086_r4_sin_fichero_rigen_los_de_serie(tmp_path: Path) -> None:
    assert modelos.cargar_config(_arbol(tmp_path)) == SERIE


def test_f086_r4_el_local_pisa_solo_los_roles_que_nombra(tmp_path: Path) -> None:
    raiz = _arbol(tmp_path, local={"$doc": "texto libre", "modelos": {"spec-author": OPUS}})

    assert modelos.cargar_config(raiz) == {**SERIE, "spec-author": OPUS}


def test_f086_r4_un_agente_propio_se_puede_configurar(tmp_path: Path) -> None:
    raiz = _arbol(tmp_path, agentes={**SERIE, "auditor": OPUS},
                  local={"modelos": {"auditor": SONNET}})

    assert modelos.cargar_config(raiz)["auditor"] == SONNET


def test_f086_r4_un_agente_de_serie_borrado_no_se_mira(tmp_path: Path) -> None:
    sin_qa = {rol: m for rol, m in SERIE.items() if rol != "qa-e2e"}
    raiz = _arbol(tmp_path, agentes=sin_qa)

    assert modelos.cargar_config(raiz) == sin_qa


# --- R5: el fichero local mal formado ---------------------------------------------


def test_f086_r5_json_roto(tmp_path: Path) -> None:
    mensaje = _error(_arbol(tmp_path, local="{roto"))

    assert "harness/modelos.local.json" in mensaje and "JSON" in mensaje


@pytest.mark.parametrize("contenido", ["[]", '"texto"', "3"])
def test_f086_r5_la_raiz_no_es_un_objeto(tmp_path: Path, contenido: str) -> None:
    mensaje = _error(_arbol(tmp_path, local=contenido))

    assert "harness/modelos.local.json" in mensaje and "objeto" in mensaje


def test_f086_r5_clave_desconocida(tmp_path: Path) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": {}, "esfuerzo": {}}))

    assert "harness/modelos.local.json" in mensaje and "esfuerzo" in mensaje


@pytest.mark.parametrize("valor", [[], "spec-author", None, 3])
def test_f086_r5_modelos_no_es_un_objeto(tmp_path: Path, valor: object) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": valor}))

    assert "harness/modelos.local.json" in mensaje and "modelos" in mensaje


@pytest.mark.parametrize("valor", [3, None, ["a"], {"id": OPUS}])
def test_f086_r5_el_valor_de_un_rol_no_es_texto(tmp_path: Path, valor: object) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": {"reviewer": valor}}))

    assert "harness/modelos.local.json" in mensaje and "modelos.reviewer" in mensaje


# --- R6: un rol sin agente ---------------------------------------------------------


def test_f086_r6_rol_sin_agente_nombra_el_rol_y_lista_los_existentes(tmp_path: Path) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": {"revisor": OPUS}}))

    assert "revisor" in mensaje
    assert ".claude/agents/revisor.md" in mensaje
    for rol in SERIE:
        assert rol in mensaje


# --- R7: un alias --------------------------------------------------------------------


@pytest.mark.parametrize("alias,sugerido", [
    ("fable", FABLE), ("opus", OPUS), ("sonnet", SONNET), ("haiku", "claude-haiku-5-5"),
    ("Opus", OPUS),
])
def test_f086_r7_alias_con_sugerencia(tmp_path: Path, alias: str, sugerido: str) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": {"spec-author": alias}}))

    assert "alias" in mensaje and "ID completo" in mensaje
    assert sugerido in mensaje
    assert "spec-author" in mensaje


@pytest.mark.parametrize("alias", ["inherit", "best", "opusplan", "default"])
def test_f086_r7_alias_sin_sugerencia(tmp_path: Path, alias: str) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": {"reviewer": alias}}))

    # Sin un ID que le corresponda, en vez de la sugerencia se listan los válidos.
    assert "alias" in mensaje and "ID completo" in mensaje
    assert "válidos:" in mensaje and OPUS in mensaje


def test_f086_r7_todos_los_alias_de_r2() -> None:
    assert set(modelos.ALIAS) == {"inherit", "opus", "sonnet", "haiku", "fable",
                                  "best", "opusplan", "default"}
    assert modelos.ALIAS["fable"] == FABLE
    assert modelos.ALIAS["inherit"] is None


# --- R8: un modelo fuera de la lista ---------------------------------------------------


def test_f086_r8_modelo_desconocido_lista_los_validos_y_como_anadir(tmp_path: Path) -> None:
    mensaje = _error(_arbol(tmp_path, local={"modelos": {"implementer": "claude-opus-9-9"}}))

    assert "claude-opus-9-9" in mensaje and "implementer" in mensaje
    for valido in (FABLE, OPUS, SONNET, "claude-haiku-5-5"):
        assert valido in mensaje
    assert "harness/consumo.local.json" in mensaje


# --- R9–R12: aplicar ------------------------------------------------------------------

DISALLOWED = "disallowedTools: Agent, WebFetch"
DESCONOCIDA = "clave-futura: {a: 1}"


def _leer(raiz: Path, rol: str) -> bytes:
    return (raiz / ".claude" / "agents" / f"{rol}.md").read_bytes()


def _main(raiz: Path, *argumentos: str, capsys: pytest.CaptureFixture) -> tuple[int, str]:
    codigo = modelos.main([*argumentos, "--raiz", str(raiz)])
    salida = capsys.readouterr()
    return codigo, salida.out + salida.err


def test_f086_r9_aplicar_escribe_el_modelo_y_dice_antes_y_despues(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path, agentes={**SERIE, "spec-author": OPUS})

    codigo, salida = _main(raiz, "--aplicar", capsys=capsys)

    assert codigo == 0
    assert f"spec-author: {OPUS} -> {FABLE}" in salida
    assert f"model: {FABLE}" in _leer(raiz, "spec-author").decode("utf-8")
    assert salida.count(" -> ") == 1


def test_f086_r9_aplicar_respeta_el_fichero_local(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path, local={"modelos": {"spec-author": OPUS, "reviewer": SONNET}})

    codigo, salida = _main(raiz, "--aplicar", capsys=capsys)

    assert codigo == 0
    assert f"spec-author: {FABLE} -> {OPUS}" in salida
    assert f"reviewer: {OPUS} -> {SONNET}" in salida
    assert modelos.desajustes(raiz) == []


@pytest.mark.parametrize("eol", ["\n", "\r\n"])
def test_f086_r10_solo_cambia_el_valor_de_la_linea_model(tmp_path: Path, eol: str) -> None:
    raiz = _arbol(tmp_path)
    cuerpo = "Texto.\nmodel: claude-opus-5-5\n---\nmodel: otro\n"
    original = _agente(OPUS, "spec-author", eol=eol, cuerpo=cuerpo,
                       extra=f"tools: Read, Grep\n{DISALLOWED}\n{DESCONOCIDA}")
    ruta = raiz / ".claude" / "agents" / "spec-author.md"
    ruta.write_bytes(original.encode("utf-8"))

    modelos.aplicar(raiz)

    esperado = original.replace(f"model: {OPUS}{eol}effort", f"model: {FABLE}{eol}effort", 1)
    assert esperado != original
    assert ruta.read_bytes() == esperado.encode("utf-8")


def test_f086_r10_reescribir_conserva_espacios_y_fin_de_linea() -> None:
    texto = "---\r\nname: x\r\nmodel:   claude-opus-5-5  \r\n---\r\nmodel: y\r\n"

    nuevo = modelos.reescribir_modelo(texto, FABLE)

    assert nuevo == "---\r\nname: x\r\nmodel:   claude-fable-5-2  \r\n---\r\nmodel: y\r\n"


@pytest.mark.parametrize("eol", ["\n", "\r\n"])
def test_f086_r10_model_vacio_queda_con_espacio_y_comprobar_da_0(
        tmp_path: Path, capsys: pytest.CaptureFixture, eol: str) -> None:
    """`model:` sin valor: lo reescrito es `model: <id>`, YAML válido (review F-086, hallazgo 1)."""
    raiz = _arbol(tmp_path)
    ruta = raiz / ".claude" / "agents" / "spec-author.md"
    original = _agente(OPUS, "spec-author", eol=eol).replace(f"model: {OPUS}", "model:", 1)
    ruta.write_bytes(original.encode("utf-8"))

    codigo, _ = _main(raiz, "--aplicar", capsys=capsys)

    assert codigo == 0
    assert ruta.read_bytes() == original.replace(
        f"model:{eol}", f"model: {FABLE}{eol}", 1).encode("utf-8")
    codigo, _ = _main(raiz, "--comprobar", capsys=capsys)
    assert codigo == 0


def test_f086_r10_reescribir_model_vacio_pone_el_espacio() -> None:
    assert modelos.reescribir_modelo("---\nname: x\nmodel:\neffort: high\n---\n", FABLE) == (
        f"---\nname: x\nmodel: {FABLE}\neffort: high\n---\n")


def test_f086_r10_model_pegado_al_valor_no_es_la_clave(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """`model:x` no es la clave `model` en YAML: no se lee como modelo y `--comprobar` da 2."""
    assert modelos.leer_modelo(f"---\nname: x\nmodel:{FABLE}\n---\n") is None
    raiz = _arbol(tmp_path)
    ruta = raiz / ".claude" / "agents" / "spec-author.md"
    ruta.write_text(_agente(FABLE, "spec-author").replace(f"model: {FABLE}", f"model:{FABLE}"),
                    encoding="utf-8", newline="")

    codigo, salida = _main(raiz, "--comprobar", capsys=capsys)

    assert codigo == 2
    assert "spec-author" in salida


def test_f086_r10_leer_modelo_solo_mira_el_frontmatter() -> None:
    assert modelos.leer_modelo("---\nname: x\nmodel: a-b\n---\nmodel: c\n") == "a-b"
    assert modelos.leer_modelo("---\nname: x\n---\nmodel: c\n") is None
    assert modelos.leer_modelo("sin frontmatter\nmodel: c\n") is None
    assert modelos.leer_modelo("---\nmodel: c\n") is None  # sin cierre: no es frontmatter


def test_f086_r11_sin_cambios_no_reescribe_nada(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path)
    rutas = list((raiz / ".claude" / "agents").glob("*.md"))
    antes = {ruta: ruta.stat().st_mtime_ns for ruta in rutas}
    for ruta in rutas:
        ruta.chmod(0o444)  # si intentara escribir, fallaría
    try:
        codigo, salida = _main(raiz, "--aplicar", capsys=capsys)
    finally:
        for ruta in rutas:
            ruta.chmod(0o644)

    assert codigo == 0
    assert "sin cambios" in salida and " -> " not in salida
    assert {ruta: ruta.stat().st_mtime_ns for ruta in rutas} == antes


@pytest.mark.parametrize("roto", ["sin_model", "sin_frontmatter"])
def test_f086_r12_un_agente_roto_no_deja_escribir_ninguno(
        tmp_path: Path, capsys: pytest.CaptureFixture, roto: str) -> None:
    raiz = _arbol(tmp_path, agentes={**SERIE, "spec-author": OPUS, "reviewer": SONNET})
    ruta = raiz / ".claude" / "agents" / "reviewer.md"
    ruta.write_text("Sin frontmatter.\n" if roto == "sin_frontmatter" else _agente(None, "reviewer"),
                    encoding="utf-8", newline="")
    antes = {r.name: r.read_bytes() for r in (raiz / ".claude" / "agents").glob("*.md")}

    codigo, salida = _main(raiz, "--aplicar", capsys=capsys)

    assert codigo == 2
    assert "reviewer" in salida
    assert {r.name: r.read_bytes() for r in (raiz / ".claude" / "agents").glob("*.md")} == antes


def test_f086_r12_configuracion_invalida_no_escribe_nada(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path, agentes={**SERIE, "spec-author": OPUS},
                  local={"modelos": {"reviewer": "fable"}})
    antes = _leer(raiz, "spec-author")

    codigo, salida = _main(raiz, "--aplicar", capsys=capsys)

    assert codigo == 2
    assert "alias" in salida and FABLE in salida
    assert _leer(raiz, "spec-author") == antes


# --- R13: comprobar --------------------------------------------------------------------


def test_f086_r13_comprobar_coinciden_sale_0(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    codigo, _ = _main(_arbol(tmp_path), "--comprobar", capsys=capsys)

    assert codigo == 0


def test_f086_r13_comprobar_desajuste_sale_1_con_detalle_motivo_y_orden(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path, agentes={**SERIE, "spec-author": OPUS},
                  local={"modelos": {"implementer": SONNET}})
    antes = _leer(raiz, "spec-author")

    codigo, salida = _main(raiz, "--comprobar", capsys=capsys)

    assert codigo == 1
    assert f"spec-author: frontmatter {OPUS}, configuración {FABLE}" in salida
    assert f"implementer: frontmatter {OPUS}, configuración {SONNET}" in salida
    assert "un `actualizar` del arnés restaura los de serie" in salida
    assert "python -m harness.modelos --aplicar" in salida
    assert _leer(raiz, "spec-author") == antes  # comprobar no escribe


def test_f086_r13_comprobar_configuracion_invalida_sale_2(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path, local={"modelos": {"revisor": OPUS}})

    codigo, salida = _main(raiz, "--comprobar", capsys=capsys)

    assert codigo == 2
    assert "harness/modelos.local.json" in salida and "revisor" in salida


def test_f086_r13_comprobar_agente_sin_model_sale_2(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    raiz = _arbol(tmp_path, agentes={**SERIE, "qa-e2e": None})

    codigo, salida = _main(raiz, "--comprobar", capsys=capsys)

    assert codigo == 2 and "qa-e2e" in salida


def test_f086_r13_sin_carpeta_de_agentes_sale_3(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    (tmp_path / "harness").mkdir()

    codigo, salida = _main(tmp_path, "--comprobar", capsys=capsys)

    assert codigo == 3 and ".claude/agents/" in salida


def test_f086_r13_aplicar_sin_carpeta_de_agentes_sale_3(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    codigo, salida = _main(tmp_path, "--aplicar", capsys=capsys)

    assert codigo == 3 and ".claude/agents/" in salida


def test_f086_r13_hace_falta_una_de_las_dos_ordenes(capsys: pytest.CaptureFixture) -> None:
    with pytest.raises(SystemExit) as salida:
        modelos.main([])

    assert salida.value.code == 2


def test_f086_r13_se_ejecuta_como_modulo(tmp_path: Path) -> None:
    import subprocess
    import sys

    raiz = _arbol(tmp_path)
    proceso = subprocess.run(
        [sys.executable, "-m", "harness.modelos", "--comprobar"], cwd=raiz,
        capture_output=True, text=True, check=False,
        env={**__import__("os").environ, "PYTHONPATH": str(RAIZ)},
    )

    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
