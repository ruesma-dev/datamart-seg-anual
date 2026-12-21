# tests/test_f041_textos.py
"""F-041 · R1–R8 y R19–R29 (R8 ya sin hook): lo que dicen los agentes, la versión y la guía.

Los agentes son `arnes_puro` y viajan con el payload. Los textos se comparan
aplanados (una frase puede partirse en dos líneas). La guía, los encargos y el
diff contra `dev` son del taller: fuera de él, esos tests se saltan.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from harness.modelos import MODELOS_DE_SERIE, modelos_validos

RAIZ = Path(__file__).resolve().parents[1]
AGENTES = RAIZ / ".claude" / "agents"
IMPLEMENTER = AGENTES / "implementer.md"
SPEC_AUTHOR = AGENTES / "spec-author.md"
TALLER = RAIZ.parent

es_el_taller = pytest.mark.skipif(
    not (TALLER / "politica_ficheros.json").is_file(),
    reason="la guía, los encargos y el diff contra dev son del taller, no del proyecto",
)

CABECERA = "| Requisito | Qué se hizo distinto | Por qué | Test que la fija | Aprobación |"
SECCION_DESVIACIONES = "## Sección «Desviaciones» del informe (obligatoria)"


def _crudo(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _plano(texto: str) -> str:
    return " ".join(texto.split())


def _seccion(texto: str, titulo: str) -> str:
    """Desde `titulo` hasta el siguiente encabezado `## ` fuera de un bloque de código."""
    resto = texto.split(titulo, 1)[1]
    lineas, en_codigo = [], False
    for linea in resto.splitlines()[1:]:
        if linea.startswith("```"):
            en_codigo = not en_codigo
        if not en_codigo and linea.startswith("## "):
            break
        lineas.append(linea)
    return "\n".join(lineas)


def _desviaciones() -> str:
    return _seccion(_crudo(IMPLEMENTER), SECCION_DESVIACIONES)


def _frontmatter(ruta: Path) -> str:
    return _crudo(ruta).split("---", 2)[1]


# --- R1–R7: la sección «Desviaciones» en implementer.md ---------------------


def test_f041_r1_seccion_nueva_entre_express_y_fase_red() -> None:
    texto = _crudo(IMPLEMENTER)

    assert texto.count(SECCION_DESVIACIONES) == 1
    express = texto.index("## Informe del carril `express`")
    fase_red = texto.index("## Fase RED")
    assert express < texto.index(SECCION_DESVIACIONES) < fase_red


def test_f041_r1_ninguna_o_tabla_con_la_cabecera_exacta() -> None:
    seccion = _desviaciones()

    assert CABECERA in seccion.splitlines()
    plano = _plano(seccion)
    assert "En todos los carriles" in plano
    assert "o la palabra «Ninguna»" in plano


def test_f041_r2_que_cuenta_como_desviacion() -> None:
    plano = _plano(_desviaciones())

    assert "**Qué cuenta como desviación:**" in plano
    assert "un fichero tocado que `design.md` no prevé, fuera del papeleo de la feature" in plano
    assert ("un requisito (o criterio `acceptance`) hecho de forma distinta a su letra"
            in plano)
    assert ("una tarea de `tasks.md` cambiada o añadida después de aprobar la spec"
            in plano)


def test_f041_r3_el_paso_4_ya_no_manda_las_desviaciones_a_current() -> None:
    protocolo = _plano(_seccion(_crudo(IMPLEMENTER), "## Protocolo"))
    paso_4 = protocolo.split(" 4. ", 1)[1].split(" 5. ", 1)[0]
    paso_5 = protocolo.split(" 5. ", 1)[1]

    assert "JUSTIFÍCALAS ahí" not in protocolo
    assert "sección «Desviaciones» de tu informe" in paso_4
    assert "«Desviaciones»" in paso_5 and "«Evidencias»" in paso_5


def test_f041_r4_test_que_la_fija_o_na_con_motivo() -> None:
    plano = _plano(_desviaciones())

    assert "**«Test que la fija»**" in plano
    assert "un test que falla con la otra lectura" in plano
    assert "`N/A: <motivo>`" in plano
    assert "no cambia ningún resultado observable" in plano


def test_f041_r5_critico_y_observable_es_blocked_antes() -> None:
    plano = _plano(_desviaciones())

    assert "**En `critico`**" in plano
    assert "cambia un resultado observable" in plano
    assert "responde `blocked` **antes**" in plano
    assert "las dos lecturas en `progress/current.md`" in plano


def test_f041_r6_la_plantilla_express_trae_desviaciones_y_cabe() -> None:
    bloque = _crudo(IMPLEMENTER).split("## Informe del carril `express`", 1)[1]
    plantilla = bloque.split("```")[1]

    assert "## Desviaciones" in plantilla
    assert len(plantilla.strip().splitlines()) <= 40


def test_f041_r7_retoque_tras_la_spec_primero_tasks() -> None:
    plano = _plano(_desviaciones())

    assert "**Retoques tras aprobar la spec**" in plano
    assert "verificación MANUAL" in plano
    assert "actualiza **primero** `tasks.md`" in plano
    assert "una `Tn` nueva, con su test y su verificación" in plano
    assert "y después el código" in plano
    assert "Si el retoque toca `requirements.md` o `design.md`, responde `blocked`" in plano


# --- R8 (fuera del alcance desde el 2026-12-07): ningún hook de cierre -----
# T9 mostró que el hook del frontmatter no se dispara; el humano lo quitó (D1
# revocada). Estos tests fijan que no quede ni el bloque ni quien lo nombre.


def test_f041_r8_ningun_agente_declara_hooks_en_el_frontmatter() -> None:
    for agente in ("implementer.md", "leader.md", "reviewer.md", "spec-author.md", "qa-e2e.md"):
        frontmatter = _frontmatter(AGENTES / agente)
        assert "hooks:" not in frontmatter, agente
        assert "cierre_implementer" not in frontmatter, agente


def test_f041_r8_el_frontmatter_del_implementer_sigue_entero() -> None:
    lineas = _frontmatter(IMPLEMENTER).strip().splitlines()

    # F-086: el modelo es el configurado (harness/modelos.local.json); el de serie, en el taller.
    assert lineas[0] == "name: implementer" and lineas[2] == "effort: medium"
    clave, _, modelo = lineas[1].partition(": ")
    assert clave == "model" and modelo in modelos_validos(RAIZ)
    if (TALLER / "politica_ficheros.json").is_file():
        assert modelo == MODELOS_DE_SERIE["implementer"]
    assert lineas[3].startswith("description: Implementa UNA feature")


def test_f041_r8_no_queda_el_modulo_ni_quien_lo_nombre() -> None:
    assert not (RAIZ / "harness" / "cierre_implementer.py").exists()
    for agente in AGENTES.glob("*.md"):
        texto = _crudo(agente)
        assert "cierre_implementer" not in texto, agente.name
        assert "hook de cierre" not in texto, agente.name


# --- R26: spec-author --------------------------------------------------------


def test_f041_r26_compactar_texto_aprobado_se_declara_en_el_commit() -> None:
    reglas = _plano(_seccion(_crudo(SPEC_AUTHOR), "## Reglas"))

    assert "compactas texto ya aprobado" in reglas
    assert "«solo reenvuelve, sin cambiar palabras»" in reglas
    assert "nombra los ficheros" in reglas


# --- R19–R22: reviewer -------------------------------------------------------

REVIEWER = AGENTES / "reviewer.md"
SECCION_REVIEWER = "## Desviaciones y specs compactadas"
ORDEN_PALABRAS = (
    "diff <(git show <antes>:<f> | tr -s '[:space:]' '\\n') "
    "<(git show <commit>:<f> | tr -s '[:space:]' '\\n')"
)


def _reviewer_nueva() -> str:
    return _plano(_seccion(_crudo(REVIEWER), SECCION_REVIEWER))


def test_f041_r19_seccion_nueva_tras_recorrido_por_carril() -> None:
    texto = _crudo(REVIEWER)

    assert texto.count(SECCION_REVIEWER) == 1
    recorrido = texto.index("## Recorrido por carril")
    siguiente = texto.index("## Validación contra el nivel de rigor")
    assert recorrido < texto.index(SECCION_REVIEWER) < siguiente


def test_f041_r19_el_paso_3_remite_a_la_seccion_nueva() -> None:
    protocolo = _plano(_seccion(_crudo(REVIEWER), "## Protocolo"))
    paso_3 = protocolo.split(" 3. ", 1)[1].split(" 4. ", 1)[0]

    assert "«Desviaciones y specs compactadas»" in paso_3


def test_f041_r19_cruza_el_diff_con_design() -> None:
    seccion = _reviewer_nueva()

    assert "`git diff --name-only <RAMA_BASE>...HEAD`" in seccion
    assert "los ficheros de `design.md` (o con los `acceptance`)" in seccion
    for papeleo in ("`progress/`", "`specs/F-XXX-slug/`", "`harness/features.json`",
                    "`BACKLOG.md`"):
        assert papeleo in seccion, papeleo
    assert "un requisito hecho de otra forma" in seccion
    assert "sin fila en «Desviaciones» → CHANGES_REQUESTED" in seccion


def test_f041_r20_fila_sin_test_o_na_sin_motivo() -> None:
    seccion = _reviewer_nueva()

    assert "«Test que la fija» vacío" in seccion
    assert "un N/A sin motivo" in seccion


def test_f041_r21_critico_aprobacion_con_fecha_y_otra_lectura_en_rojo() -> None:
    seccion = _reviewer_nueva()

    assert "**En `critico`**" in seccion
    assert "aprobación escrita del humano con fecha" in seccion
    assert "aplica la otra lectura en una copia de tu scratchpad (como RM4)" in seccion
    assert "exige rojo" in seccion
    assert "sin aprobación o sin rojo → CHANGES_REQUESTED" in seccion


def test_f041_r22_spec_compactada_se_compara_palabra_a_palabra() -> None:
    seccion = _reviewer_nueva()

    assert "solo reenvuelve o compacta texto aprobado" in seccion
    assert ORDEN_PALABRAS in seccion
    assert "«idéntica»" in seccion and "las palabras que cambian" in seccion
    assert "una palabra cambiada sin declarar → CHANGES_REQUESTED" in seccion


# --- R23–R25: leader ---------------------------------------------------------

LEADER = AGENTES / "leader.md"
SECCION_LEADER = "## Desviaciones y retoques"


def _plantilla_parada_2() -> str:
    texto = _crudo(LEADER)
    inicio = texto.index("# Resumen final · F-XXX (PARADA 2)")
    return texto[inicio:texto.index("```", inicio)]


def test_f041_r23_la_parada_2_lleva_desviaciones_tras_verificado() -> None:
    plantilla = _plantilla_parada_2()
    plano = _plano(plantilla)

    assert ("**Desviaciones de la spec:** copiadas de «Desviaciones» de "
            "progress/impl_F-XXX.md, sin reescribirlas, o «Ninguna».") in plano
    assert (plantilla.index("**Verificado (cifras reales):**")
            < plantilla.index("**Desviaciones de la spec:**")
            < plantilla.index("**Fuera de alcance:**"))


def test_f041_r23_la_parada_2_lleva_necesito_de_ti_antes_del_push() -> None:
    plantilla = _plantilla_parada_2()

    assert "**Necesito de ti:** decisiones pendientes, o «nada»." in _plano(plantilla)
    assert (plantilla.index("**Necesito de ti:**")
            < plantilla.index("**Listo para tu push:**"))


def test_f041_r23_conserva_las_lineas_de_f070_y_f013() -> None:
    plano = _plano(_plantilla_parada_2())

    for etiqueta in ("**Qué cambió:**", "**Verificado (cifras reales):**", "**Consumo:**",
                     "**Fuera de alcance:**", "**Falta para cerrar:**",
                     "**Documento del ecosistema:**", "**Listo para tu push:**"):
        assert etiqueta in plano, etiqueta
    assert plano.endswith(
        "Tu OK es el permiso para integrar y desplegar; el arnés nunca despliega.")


def test_f041_r24_seccion_nueva_entre_plantillas_y_carril() -> None:
    texto = _crudo(LEADER)

    assert texto.count(SECCION_LEADER) == 1
    assert (texto.index("## Plantillas de las paradas") < texto.index(SECCION_LEADER)
            < texto.index("## Carril de rigor"))


def test_f041_r24_critico_sin_aprobacion_va_al_humano_antes_del_reviewer() -> None:
    seccion = _plano(_seccion(_crudo(LEADER), SECCION_LEADER))

    assert "feature `critico`" in seccion
    assert "fila de «Desviaciones» sin aprobación" in seccion
    assert "llévala al humano **antes** de lanzar al reviewer" in seccion
    assert "(humano, AAAA-MM-DD)" in seccion
    assert "una fila nueva en «Decisiones» de `design.md` con «Decidido» relleno" in seccion
    assert "en el mismo commit" in seccion


def test_f041_r25_retoque_tras_la_spec_dice_que_tarea_cambia() -> None:
    seccion = _plano(_seccion(_crudo(LEADER), SECCION_LEADER))

    assert "retoque tras aprobar la spec" in seccion
    assert "qué tarea de `tasks.md` cambia o se añade" in seccion
    assert "lanza antes al spec-author" in seccion
    assert "toca `requirements.md` o `design.md`" in seccion


# --- R27: lo que no cambia frente a dev --------------------------------------


def _politica() -> dict:
    return json.loads(_crudo(TALLER / "politica_ficheros.json"))


@es_el_taller
def test_f041_r27_ningun_adaptado_ni_el_instalador_cambian_frente_a_dev() -> None:
    """Solo en la rama de F-041: después, otra feature puede cambiarlos con razón."""
    rama = subprocess.run(
        ["git", "-C", str(TALLER), "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if not rama.startswith("feature/F-041-"):
        pytest.skip(f"solo en la rama de F-041 (la actual es {rama or 'ninguna'})")
    no_cambian = ["politica_ficheros.json", "instalar_arnes.ps1",
                  *(f"arnes-base/{ruta}" for ruta in _politica()["adaptado"])]
    proceso = subprocess.run(
        ["git", "-C", str(TALLER), "diff", "--name-only", "dev", "--", *no_cambian],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        pytest.skip(f"sin rama dev que comparar: {proceso.stderr.strip()}")

    assert proceso.stdout.strip() == ""


# --- R28: la versión 1.15.0 y su entrada en la guía --------------------------

GUIA = TALLER / "GUIA_INSTALACION.md"
TITULO = "## El implementer entrega sus desviaciones (1.15.0, "


def _version() -> dict[str, str]:
    texto = _crudo(RAIZ / "harness" / "VERSION")
    return dict(linea.split("=", 1) for linea in texto.splitlines()
                if linea and not linea.startswith("#"))


def test_f041_r28_version_1_15_0() -> None:
    # F-072 publica la 1.16.0: la 1.15.0 deja de ser la vigente, no de existir.
    version = tuple(int(n) for n in _version()["ARNES_VERSION"].split("."))
    assert version >= (1, 15, 0)


def _entrada() -> str:
    texto = _crudo(GUIA)
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    return _plano(texto[inicio:siguiente if siguiente != -1 else None]).replace("**", "")


@es_el_taller
def test_f041_r28_una_entrada_con_la_fecha_de_version() -> None:
    texto = _crudo(GUIA)

    assert texto.count(TITULO) == 1
    # Fecha de publicación de la 1.15.0; desde F-072 `VERSION` lleva la de la 1.16.0.
    assert f"{TITULO}2026-12-07)" in texto


@es_el_taller
def test_f041_r28_la_entrada_dice_que_cambia_y_no_nombra_ningun_hook() -> None:
    entrada = _entrada()

    assert "### Qué cambia" in entrada
    for frase in ("sección «Desviaciones»", "Necesito de ti", "(F-041)"):
        assert frase in entrada, frase
    for frase in ("cierre_implementer", "hook", "Hook"):
        assert frase not in entrada, frase


@es_el_taller
def test_f041_r28_que_hacer_al_actualizar() -> None:
    seccion = _entrada().split("### Qué hacer al actualizar", 1)[1].split("###", 1)[0]

    assert "ningún fichero `adaptado` cambia" in seccion
    assert "arnes_puro" in seccion
    assert "copia de seguridad" in seccion


# --- R29: los tres encargos absorbidos ---------------------------------------

ENCARGOS = (
    "ENCARGO_pendiente_desviacion_de_spec_fijada_por_test.md",
    "ENCARGO_pendiente_reviewer_compactar_spec_sin_cambiar_palabras.md",
    "ENCARGO_pendiente_cambio_tras_spec_primero_tasks.md",
)


@es_el_taller
@pytest.mark.parametrize("encargo", ENCARGOS)
def test_f041_r29_el_encargo_dice_que_lo_absorbe_f041(encargo: str) -> None:
    lineas = _crudo(TALLER / encargo).splitlines()

    assert lineas[3].startswith("> **Absorbido por F-041, 2026-12-07:** ")
