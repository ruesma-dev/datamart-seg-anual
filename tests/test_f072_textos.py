# tests/test_f072_textos.py
"""F-072 · R1–R10, R20–R23 y R25: lo que dicen los agentes, la configuración y la guía.

Los textos se comparan aplanados (una frase puede partirse en dos líneas) y se
busca la regla, no una frase exacta. Los agentes son `arnes_puro`; `CLAUDE.md` y
`settings.json` son `adaptado`: fuera del taller, un proyecto que los conservó
salta sus tests con la instrucción de aceptar el diff (R24, D11). La guía y el
diff contra `dev` son del taller: fuera de él, esos tests se saltan.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
AGENTES = RAIZ / ".claude" / "agents"
LEADER = AGENTES / "leader.md"
IMPLEMENTER = AGENTES / "implementer.md"
REVIEWER = AGENTES / "reviewer.md"
SETTINGS = RAIZ / ".claude" / "settings.json"
CLAUDE_MD = RAIZ / "CLAUDE.md"
INIT_SH = RAIZ / "harness" / "init.sh"
TALLER = RAIZ.parent
ES_EL_TALLER = (TALLER / "politica_ficheros.json").is_file()
GUIA = TALLER / "GUIA_INSTALACION.md"

CORTA = "ARNES_SALIDA=corta bash harness/init.sh"
RETOMAR = "## Retomar subagentes"

es_el_taller = pytest.mark.skipif(
    not ES_EL_TALLER, reason="la guía y el diff contra dev son del taller, no del proyecto")


def _crudo(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _plano(texto: str) -> str:
    return " ".join(texto.split())


def _secciones(texto: str) -> dict[str, str]:
    """Cada sección `## ` (fuera de bloques de código) con su texto; «» es la cabecera."""
    secciones, titulo, lineas, en_codigo = {}, "", [], False
    for linea in texto.splitlines():
        if linea.startswith("```"):
            en_codigo = not en_codigo
        if not en_codigo and linea.startswith("## "):
            secciones[titulo] = "\n".join(lineas)
            titulo, lineas = linea, []
            continue
        lineas.append(linea)
    secciones[titulo] = "\n".join(lineas)
    return secciones


def _seccion(ruta: Path, titulo: str) -> str:
    return _plano(_secciones(_crudo(ruta))[titulo])


def _retomar() -> str:
    return _seccion(LEADER, RETOMAR)


# --- R1–R6 y R9: «Retomar subagentes» en leader.md -------------------------------


def test_f072_r1_retomar_con_sendmessage_mismo_rol_feature_y_sesion() -> None:
    texto = _retomar()

    assert "`SendMessage`" in texto and "en vez de lanzar uno nuevo" in texto
    for condicion in ("**mismo rol**", "**misma feature**", "**misma sesión**"):
        assert condicion in texto
    assert "todos los roles" in texto
    assert "spec-author cuando el humano pide cambios en la spec" in texto


def test_f072_r1_la_seccion_va_entre_modelo_y_antitelefono() -> None:
    titulos = list(_secciones(_crudo(LEADER)))

    indice = titulos.index(RETOMAR)
    assert titulos[indice - 1] == "## Modelo y esfuerzo"
    assert titulos[indice + 1].startswith("## Regla anti-teléfono-descompuesto")


def test_f072_r2_los_casos_de_agente_nuevo() -> None:
    texto = _retomar().split("**Agente nuevo**", 1)[1].split("**Tope", 1)[0]

    for caso in ("Rol distinto", "Feature distinta", "Otra sesión del líder",
                 "tope de 3 pasadas", "Reviewer principal en `critico`",
                 "La fase pide otro esfuerzo"):
        assert caso in texto, caso
    assert "no sobrevive a la sesión" in texto


def test_f072_r3_tope_de_tres_pasadas() -> None:
    texto = _retomar()

    assert "**Tope: 3 pasadas por agente**" in texto
    assert "el lanzamiento y dos retomas" in texto
    assert "La cuarta vez" in texto and "lanzas uno nuevo" in texto


def test_f072_r4_la_plantilla_del_mensaje_de_retomar() -> None:
    crudo = _secciones(_crudo(LEADER))[RETOMAR]
    plantilla = _plano(crudo.split("```text", 1)[1].split("```", 1)[0])

    assert "Retomo F-XXX · <fase> (pasada N de 3)" in plantilla
    for fichero in ("progress/review_F-XXX.md", "progress/mutacion_F-XXX.md",
                    "progress/e2e_F-XXX.md"):
        assert fichero in plantilla
    assert "relee `git diff <SHA>..HEAD` y cada fichero que toca" in plantilla
    assert "tu memoria" in plantilla and "no vale" in plantilla
    assert "Si tu contexto ya no contiene tu pasada anterior, trabaja como agente nuevo" \
        in plantilla
    assert "spec, diff desde <RAMA_BASE> y el fichero de progress/ completos" in plantilla
    assert "nombra los ficheros, no copia su contenido" in _retomar()


def test_f072_r5_retomar_conserva_el_esfuerzo() -> None:
    texto = _retomar().split("**Esfuerzo.**", 1)[1].split("**Mensaje", 1)[0]

    assert "conserva el esfuerzo con que se lanzó" in texto
    assert "«Modelo y esfuerzo»" in texto
    assert "solo retomas si la fase pide el mismo" in texto
    assert "reviewer de evidencias (`medium`) es un agente nuevo" in texto
    assert "salvo que el delta toque código de producción" in texto
    # O1: en `critico` el principal es siempre nuevo (D3), también en ese delta.
    assert "salvo en `critico`: agente nuevo, con el esfuerzo del principal" in texto
    # «Modelo y esfuerzo» ya lo decía: retomar conserva el `effort` del lanzamiento.
    assert "se conserva si el subagente se retoma" in _seccion(LEADER, "## Modelo y esfuerzo")


def test_f072_r6_sin_sendmessage_agente_nuevo_y_se_dice() -> None:
    texto = _retomar().split("**Sin `SendMessage`**", 1)[1].split("**Riesgos", 1)[0]

    assert "lanzas un agente nuevo, como hasta ahora" in texto
    assert "siguiente parada con el humano" in texto


def test_f072_r9_riesgos_de_retomar_y_su_defensa() -> None:
    riesgos = _secciones(_crudo(LEADER))[RETOMAR].split("**Riesgos de retomar", 1)[1]
    lineas = [linea for linea in riesgos.splitlines() if linea.startswith("- ")]

    assert len(lineas) == 4
    for riesgo, defensa in (("Anclaje del reviewer", "relee el delta entero"),
                            ("Memoria de ficheros", "releer cada fichero"),
                            ("Contexto compactado", "tope de 3 pasadas"),
                            ("Independencia en `critico`", "siempre nuevo")):
        linea = next((x for x in lineas if riesgo in x), "")
        assert defensa in linea, riesgo


# --- R7 y R8: la campaña la lanza el líder -----------------------------------------


def test_f072_r7_el_lider_lanza_la_campana_y_retoma() -> None:
    seccion = _seccion(LEADER, "## Orden de fases en `in_review`")
    punto_4 = seccion.split("4. **Pasada de campaña**", 1)[1].split(" 5. ", 1)[0]

    assert "la lanzas tú en segundo plano" in punto_4
    assert "retomas al implementer con la ruta de `progress/mutacion_F-XXX.md`" in punto_4
    # O3: «implementer», no «subagente»: el reviewer reejecuta campañas cortas (RM4).
    assert "Ningún implementer lanza una campaña y se queda esperándola" in punto_4
    assert "Ningún subagente" not in punto_4
    assert "`Campaña pedida: <comando>`" in punto_4


def test_f072_r5_el_punto_5_remite_a_la_regla_de_esfuerzo() -> None:
    seccion = _seccion(LEADER, "## Orden de fases en `in_review`")
    punto_5 = seccion.split("5. **reviewer de evidencias**", 1)[1].split(" - ", 1)[0]

    assert "«Retomar subagentes»" in punto_5 and "agente nuevo" in punto_5


def test_f072_r8_el_implementer_no_lanza_ni_espera_la_campana() -> None:
    texto = _plano(_crudo(IMPLEMENTER))

    assert "ni la lanzas ni la esperas" in texto
    assert "la lanza el líder en segundo plano" in texto and "te retoma" in texto
    assert "`Campaña pedida: <comando>`" in texto and "y entregas" in texto
    assert "lánzala igual en esa pasada" not in texto
    assert "y entonces lanzas la campaña" not in texto


# --- R10: lo que leader.md no toca, idéntico a dev ---------------------------------

TOCADAS = {"## Precondiciones", "## Orden de fases en `in_review`", RETOMAR}


@es_el_taller
def test_f072_r10_las_secciones_no_tocadas_son_las_de_dev() -> None:
    """Solo en la rama de F-072: después, otra feature puede cambiarlas con razón."""
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-072-"):
        pytest.skip(f"solo en la rama de F-072 (la actual es {rama or 'ninguna'})")
    proceso = subprocess.run(
        ["git", "-C", str(TALLER), "show", "dev:arnes-base/.claude/agents/leader.md"],
        capture_output=True, check=False,
    )
    if proceso.returncode != 0:
        pytest.skip("sin rama dev que comparar")
    de_dev = _secciones(proceso.stdout.decode("utf-8").replace("\r\n", "\n"))
    actual = _secciones(_crudo(LEADER))

    assert "## Plantillas de las paradas" in de_dev
    assert any(t.startswith("## Regla anti-teléfono") for t in de_dev)
    assert set(actual) - TOCADAS == set(de_dev) - TOCADAS
    for titulo in set(de_dev) - TOCADAS:
        assert actual[titulo] == de_dev[titulo], titulo


# --- R20: la lista de lo ocultable solo trae existencia y validez ------------------

PROHIBIDOS = ("PUERTA", "CAPA", "pytest", "servicio ", "tests")


def patrones_ocultables(texto: str) -> list[str]:
    """Los patrones del `case` de `ok()` en `init.sh`, sin comillas ni asterisco final."""
    funcion = re.search(r"^ok\(\) \{.*?^\}", texto, re.DOTALL | re.MULTILINE)
    assert funcion, "init.sh no define ok() con su lista"
    case = re.search(r'case "\$1" in(.*?)\)\s*\n', funcion.group(0), re.DOTALL)
    assert case, "ok() no tiene el case de la lista cerrada"
    crudos = case.group(1).replace("\\\n", "").split("|")
    return [p.strip().strip('"*').rstrip('"') for p in crudos if p.strip()]


def lista_valida(patrones: list[str]) -> bool:
    """Solo textos de existencia o validez, y ninguno de una puerta, capa o suite."""
    if not patrones:
        return False
    for patron in patrones:
        if patron.startswith(PROHIBIDOS):
            return False
        if not (patron.startswith(("Existe ", "Python: "))
                or any(p in patron for p in ("válido", "al día", "sin errores"))):
            return False
    return True


def test_f072_r20_la_lista_de_ok_solo_existencia_y_validez() -> None:
    patrones = patrones_ocultables(_crudo(INIT_SH))

    assert lista_valida(patrones), patrones
    # F-086 R15: el [OK] de «Modelos por rol» (validez del frontmatter) es el octavo.
    assert len(patrones) == 8, patrones


@pytest.mark.parametrize("intruso", ['"PUERTA "*', '"CAPA E2E"*', '"pytest en verde"*',
                                     '"servicio "*', '"tests en verde"*', '"Rama actual: "*'])
def test_f072_r20_una_puerta_en_la_lista_pone_la_suite_en_rojo(intruso: str) -> None:
    texto = _crudo(INIT_SH).replace('"Python: "*|', f'"Python: "*|{intruso}|', 1)

    assert not lista_valida(patrones_ocultables(texto))


# --- R21: settings.json ------------------------------------------------------------

_INSTRUCCION_SETTINGS = (
    ".claude/settings.json no trae la salida corta de F-072 (la línea de allow y el "
    "hook Stop con ARNES_SALIDA=corta): al actualizar el arnés, acepta esas líneas "
    "del diff de settings.json; mientras, la variante corta pide permiso cada vez"
)


def motivo_settings(texto: str, es_el_taller: bool) -> str | None:
    if es_el_taller:
        return None
    try:
        datos = json.loads(texto)
        tiene = f"Bash({CORTA})" in datos["permissions"]["allow"]
    except (ValueError, KeyError, TypeError):
        tiene = False
    return None if tiene else _INSTRUCCION_SETTINGS


_MOTIVO_SETTINGS = motivo_settings(_crudo(SETTINGS), ES_EL_TALLER)
settings_de_f072 = pytest.mark.skipif(_MOTIVO_SETTINGS is not None,
                                      reason=_MOTIVO_SETTINGS or "")


def _settings() -> dict:
    return json.loads(_crudo(SETTINGS))


@settings_de_f072
def test_f072_r21_allow_y_sin_variable_en_env() -> None:
    datos = _settings()

    assert f"Bash({CORTA})" in datos["permissions"]["allow"]
    assert "ARNES_SALIDA" not in datos.get("env", {})
    assert "definas `ARNES_SALIDA` en `env`" in datos["$adaptar"]


@settings_de_f072
def test_f072_r21_el_hook_stop_usa_la_corta_y_su_tail() -> None:
    comandos = [h["command"] for b in _settings()["hooks"]["Stop"] for h in b["hooks"]]

    assert len(comandos) == 1
    assert "ARNES_SALIDA=corta" in comandos[0] and "ARNES_SALTAR_SUITES=1" in comandos[0]
    assert "tail -20" in comandos[0]


def test_f072_r24_un_settings_conservado_se_salta_con_la_instruccion() -> None:
    viejo = json.dumps({"permissions": {"allow": ["Bash(bash harness/init.sh)"]}})

    motivo = motivo_settings(viejo, es_el_taller=False)

    assert motivo is not None and "acepta" in motivo and "settings.json" in motivo
    assert motivo_settings(viejo, es_el_taller=True) is None
    assert motivo_settings("{roto", es_el_taller=False) == _INSTRUCCION_SETTINGS


# --- R22: el reviewer, siempre la larga --------------------------------------------


def test_f072_r22_el_reviewer_usa_la_larga_y_bloquea_si_ve_la_corta() -> None:
    paso_1 = _seccion(REVIEWER, "## Protocolo").split(" 2. ", 1)[0]

    assert "`ARNES_SIN_CACHE=1 bash harness/init.sh`" in paso_1
    assert "nunca `ARNES_SALIDA=corta`" in paso_1
    assert "`SALIDA CORTA:`" in paso_1 and "`blocked -> progress/current.md`" in paso_1
    assert "el entorno define la variable" in paso_1


# --- R23: implementer, leader y CLAUDE.md mandan la corta ---------------------------


def test_f072_r23_implementer_y_leader_usan_la_corta() -> None:
    assert f"`{CORTA}`" in _seccion(LEADER, "## Precondiciones")
    assert f"`{CORTA}`" in _seccion(IMPLEMENTER, "## Precondiciones")
    assert f"`{CORTA}`" in _seccion(IMPLEMENTER, "## Protocolo")


_INSTRUCCION_CLAUDE_MD = (
    "CLAUDE.md no admite la salida corta de F-072 en la regla «tal cual»: al "
    "actualizar el arnés, acepta esa línea del diff de CLAUDE.md"
)


def motivo_claude_md(texto: str, es_el_taller: bool) -> str | None:
    if es_el_taller:
        return None
    return None if f"`{CORTA}`" in texto else _INSTRUCCION_CLAUDE_MD


@pytest.mark.skipif(motivo_claude_md(_crudo(CLAUDE_MD), ES_EL_TALLER) is not None,
                    reason=_INSTRUCCION_CLAUDE_MD)
def test_f072_r23_claude_md_admite_la_corta_en_la_regla_tal_cual() -> None:
    regla = next(p for p in _crudo(CLAUDE_MD).split("\n- ") if "tal cual" in p)

    assert "`bash harness/init.sh` tal cual" in regla
    assert "`ARNES_SIN_CACHE=1 bash harness/init.sh`" in regla
    assert f"`{CORTA}`" in _plano(regla) and "allowlist" in regla


def test_f072_r24_un_claude_md_conservado_se_salta() -> None:
    assert motivo_claude_md("sin la variante", es_el_taller=False) == _INSTRUCCION_CLAUDE_MD
    assert motivo_claude_md("sin la variante", es_el_taller=True) is None


# --- R25: la versión 1.16.0 y su entrada en la guía ---------------------------------

TITULO = "## Retomar agentes y salida corta de init.sh (1.16.0, "


def test_f072_r25_version_1_16_0() -> None:
    texto = _crudo(RAIZ / "harness" / "VERSION")

    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 16, 0)
    assert re.search(r"^ARNES_FECHA=\d{4}-\d{2}-\d{2}$", texto, re.MULTILINE)


def _entrada() -> str:
    texto = _crudo(GUIA)
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    return _plano(texto[inicio:siguiente if siguiente != -1 else None]).replace("**", "")


@es_el_taller
def test_f072_r25_una_entrada_con_su_fecha() -> None:
    texto = _crudo(GUIA)

    assert texto.count(TITULO) == 1
    assert f"{TITULO}2026-12-07)" in texto


@es_el_taller
def test_f072_r25_que_hacer_al_actualizar() -> None:
    seccion = _entrada().split("Qué hacer al actualizar", 1)[1]

    assert "harness/init.sh" in seccion and "ARNES_SALIDA" in seccion
    assert "allow" in seccion and "hook `Stop`" in seccion
    assert "CLAUDE.md" in seccion and "tal cual" in seccion
    assert "salida larga" in seccion
