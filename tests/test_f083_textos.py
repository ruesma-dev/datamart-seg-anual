# tests/test_f083_textos.py
"""F-083 · los tres puntos nuevos de C4 en `CHECKPOINTS.md`, la 1.17.0 y su guía.

Los textos se comparan aplanados (una frase puede partirse en dos líneas) y se
busca la regla, no una frase exacta. `CHECKPOINTS.md` es `adaptado`: fuera del
taller, un proyecto que conservó el suyo salta los tests de C4 con la
instrucción de reconciliar el diff. La guía es del taller: fuera de él, sus
tests se saltan.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
CHECKPOINTS = RAIZ / "CHECKPOINTS.md"
TALLER = RAIZ.parent
ES_EL_TALLER = (TALLER / "politica_ficheros.json").is_file()
GUIA = TALLER / "GUIA_INSTALACION.md"

es_el_taller = pytest.mark.skipif(
    not ES_EL_TALLER, reason="la guía es del taller, no del proyecto")

# Arranque en negrita de cada punto: es lo que el test usa para situarlos.
REPETIBLES = "**Un argumento nuevo que convive con opciones repetibles se prueba con ellas"
AJENOS = "**Adaptar un test de otra feature que vigila «nada cambia salvo X» no lo"
MANUAL_EXISTENTE = "**Una verificación MANUAL sobre algo que ya existe se contrasta antes con"
MANUAL_HUMANO = "Las verificaciones `MANUAL (humano)` están listadas"
DOBLES = "**Los dobles de test se comparan con el original"

_INSTRUCCION = (
    "CHECKPOINTS.md no trae los puntos de C4 de F-083: al actualizar el arnés, "
    "acepta (o reconcilia con los tuyos) esos tres puntos del diff de C4"
)


def _plano(texto: str) -> str:
    return " ".join(texto.split())


def _c4() -> str:
    texto = _plano(CHECKPOINTS.read_text(encoding="utf-8"))
    return texto.split("## C4 — ", 1)[1].split("## C4 bis", 1)[0]


def motivo_checkpoints(texto: str, es_el_taller: bool) -> str | None:
    if es_el_taller:
        return None
    return None if REPETIBLES in _plano(texto) else _INSTRUCCION


saltar_si_conservado = pytest.mark.skipif(
    motivo_checkpoints(CHECKPOINTS.read_text(encoding="utf-8"), ES_EL_TALLER) is not None,
    reason=_INSTRUCCION)


def _punto(arranque: str) -> str:
    """El punto `- [ ]` de C4 que empieza por `arranque`, hasta el siguiente."""
    c4 = _c4()
    inicio = c4.index(arranque)
    fin = c4.find("- [ ]", inicio)
    return c4[inicio:fin if fin != -1 else None]


@saltar_si_conservado
def test_f083_los_tres_puntos_estan_en_c4_en_su_orden() -> None:
    c4 = _c4()

    posiciones = [c4.index(marca) for marca in
                  (MANUAL_HUMANO, REPETIBLES, AJENOS, MANUAL_EXISTENTE, DOBLES)]
    assert posiciones == sorted(posiciones)
    for marca in (REPETIBLES, AJENOS, MANUAL_EXISTENTE):
        assert c4.count(marca) == 1
        assert c4[c4.index(marca) - 6:c4.index(marca)] == "- [ ] "


@saltar_si_conservado
def test_f083_repetibles_con_test_que_las_pasa_y_su_origen() -> None:
    punto = _punto(REPETIBLES)

    assert '`action="append"`' in punto and "`argparse`" in punto
    assert "test" in punto and "presentes" in punto
    assert "Origen:" in punto and "un proyecto instalado" in punto
    assert "2026-12-08" in punto


@saltar_si_conservado
def test_f083_ajenos_acotados_nunca_al_arbol_de_trabajo() -> None:
    punto = _punto(AJENOS)

    assert "rango cerrado de commits" in punto
    assert "ficheros" in punto and "fuentes concretos" in punto
    assert "Nunca" in punto and "árbol de trabajo" in punto
    assert "para siempre" in punto and "verde" in punto
    assert "`test_f028`" in punto and "F-072" in punto
    assert "cuatro fuentes" in punto and "bastaba con dos" in punto
    # O2: el origen cita también el caso real de la forma abierta.
    origen = punto.split("Origen:", 1)[1]
    assert "un proyecto instalado" in origen and "2026-12-08" in origen
    assert "árbol de trabajo" in origen and "más ancha" in origen
    # No se refiere a los tests de versión: esos se adaptan con «≥».
    assert "tests de versión" in punto and "≥" in punto and "fecha fija" in punto


@saltar_si_conservado
def test_f083_manual_contrastada_con_el_estado_actual() -> None:
    punto = _punto(MANUAL_EXISTENTE)

    assert "entorno" in punto and "instalación" in punto and "datos" in punto
    assert "versión instalada" in punto and "requisitos previos" in punto
    assert "Origen:" in punto


@saltar_si_conservado
def test_f083_redactados_en_generico() -> None:
    puntos = " ".join(_punto(m) for m in (REPETIBLES, AJENOS, MANUAL_EXISTENTE))

    assert not re.search(r"\bobras?\b", puntos, re.IGNORECASE)
    assert "drawings" not in puntos.lower()


def test_f083_un_checkpoints_conservado_se_salta() -> None:
    assert motivo_checkpoints("sin los puntos", es_el_taller=False) == _INSTRUCCION
    assert motivo_checkpoints("sin los puntos", es_el_taller=True) is None


# --- La versión 1.17.0 y su entrada en la guía -------------------------------------

TITULO = "## Tres puntos nuevos en C4 de CHECKPOINTS.md (1.17.0, "


def test_f083_version_1_17_0() -> None:
    texto = (RAIZ / "harness" / "VERSION").read_text(encoding="utf-8")

    version = re.search(r"^ARNES_VERSION=(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)
    assert version and tuple(int(n) for n in version.groups()) >= (1, 17, 0)
    assert re.search(r"^ARNES_FECHA=\d{4}-\d{2}-\d{2}$", texto, re.MULTILINE)


@es_el_taller
def test_f083_una_entrada_con_su_fecha() -> None:
    texto = GUIA.read_text(encoding="utf-8")

    assert texto.count(TITULO) == 1
    assert f"{TITULO}2026-12-09)" in texto


@es_el_taller
def test_f083_que_hacer_al_actualizar() -> None:
    texto = GUIA.read_text(encoding="utf-8")
    inicio = texto.index(TITULO)
    siguiente = texto.find("\n## ", inicio + len(TITULO))
    entrada = _plano(texto[inicio:siguiente if siguiente != -1 else None]).replace("**", "")
    seccion = entrada.split("Qué hacer al actualizar", 1)[1]

    assert "CHECKPOINTS.md" in seccion and "adaptado" in seccion
    assert "actualizar" in seccion and "diff" in seccion and "C4" in seccion
    assert "reconcilia" in seccion
