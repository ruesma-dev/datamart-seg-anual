# tests/test_f081_campania.py
"""F-081 · pasada de campaña: tests que matan supervivientes de la mutación.

Cada `test_f081_mN` cierra un superviviente de `progress/mutacion_F-081.md`:
una línea de producción que ningún test comprobaba. Las huellas se guardan en
el estado (`progress/mutacion_F-XXX.json`) y una campaña posterior las compara
con las que calcula de nuevo: su formato es un contrato entre versiones, y en
un código escrito en español casi cualquier línea trae tildes o eñes.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from harness import mutacion
from harness.alcance import Alcance
from harness.mutacion import MUERTO, PYTEST_OK, SUPERVIVIENTE, ResultadoSuite


def _sha(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def test_f081_m1_la_huella_guarda_el_texto_no_ascii_sin_escapar() -> None:
    """`mutacion.py:658`: la huella es SHA-256 del JSON en UTF-8, sin `\\u00f1`.

    Un estado escrito por esta versión guarda esa huella; si el cálculo pasara
    a escapar lo no ASCII, la siguiente campaña no reconocería a ningún mutante
    de una línea con tildes y perdería sus pistas.
    """
    huella = mutacion.huella_de("app/año.py", "  x = 'ñ'  ", 4, "cadena", "ñ", "n", 0)

    assert huella == _sha('["app/año.py", "x = \'ñ\'", 4, "cadena", "ñ", "n", 0]')


def test_f081_m2_el_ordinal_cuenta_las_lineas_repetidas_desde_cero() -> None:
    """`mutacion.py:676`: la n-ésima línea repetida lleva ordinal n-1 (R3).

    Que las huellas salgan distintas no basta: el estado guarda la de cada
    copia y la siguiente campaña la recalcula con `huella_de(..., ordinal)`.
    """
    texto = "x = a + b\nx = a + b\nx = a + b\n"
    mutantes = mutacion.generar_mutantes(texto, {1, 2, 3}, "app/rep.py")
    suma = sorted((m for m in mutantes if m.operador == "aritmetico"), key=lambda m: m.linea)

    assert [m.linea for m in suma] == [1, 2, 3]
    assert [m.huella for m in suma] == [
        mutacion.huella_de("app/rep.py", "x = a + b", m.col, m.operador, m.original,
                           m.mutado, ordinal)
        for ordinal, m in enumerate(suma)
    ]


def test_f081_m3_la_huella_de_un_doble_tampoco_escapa_lo_no_ascii() -> None:
    """`mutacion.py:708`: un `Mutante` sin huella deriva la suya igual que R3.

    Con datos no ASCII, la huella derivada decide su prioridad en el sorteo y
    es la que guarda el estado: escapar las tildes cambiaría las dos.
    """
    doble = mutacion.Mutante("app/año.py", 3, 5, "ñ", "n", "cadena")

    assert doble.huella == ""
    assert mutacion.huella_efectiva(doble) == _sha('["app/año.py", 3, 5, "cadena", "ñ", "n"]')


class _SinSubconjuntos:
    """Juez que sabe la suite entera y, a lo sumo, UNO de los dos métodos de subconjunto."""

    def __init__(self, raiz: Path) -> None:
        self.raiz = str(raiz)
        self.ultimo_juicio: ResultadoSuite | None = None

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return ResultadoSuite(codigo=PYTEST_OK)

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        self.ultimo_juicio = ResultadoSuite(0, "1 passed\n")
        return (SUPERVIVIENTE, "0")


class _SoloJuzgaSubconjunto(_SinSubconjuntos):
    def juzgar_subconjunto(self, ids: tuple[str, ...], timeout_s: int) -> tuple[str, str]:
        return (MUERTO, "1")


class _SoloValidaSubconjunto(_SinSubconjuntos):
    def subconjunto_verde(self, ids: tuple[str, ...], timeout_s: int) -> bool:
        return True


@pytest.mark.parametrize("juez", [_SoloJuzgaSubconjunto, _SoloValidaSubconjunto])
def test_f081_m4_sin_los_dos_metodos_de_subconjunto_la_pista_no_cuenta(
    tmp_path: Path, juez: type[_SinSubconjuntos]
) -> None:
    """`mutacion.py:2879`: la pista exige `juzgar_subconjunto` Y `subconjunto_verde` (R15).

    Con uno solo, el juez no puede validar la pista sin mutar y luego correrla
    con el mutante: se juzga con la suite entera y no cuenta como «con pista».
    """
    fichero, fuente = "app/mod.py", "a = x + y\n"
    (tmp_path / "app").mkdir()
    (tmp_path / fichero).write_text(fuente, encoding="utf-8", newline="")
    huellas = {m.huella for m in mutacion.generar_mutantes(fuente, {1}, fichero)}
    alcance = Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                      lineas={fichero: {1}})

    informe = mutacion.ejecutar_campania(
        alcance, juez(tmp_path), raiz=str(tmp_path), comprobar_arbol=False,
        pistas={h: ("tests/test_mod.py::test_uno",) for h in huellas},
    )

    assert informe.mutantes_evaluados
    assert informe.con_pista == 0
    assert len(informe.supervivientes) == len(informe.mutantes_evaluados)
    assert set(informe.como.values()) == {mutacion.COMO_SUITE}


def test_f081_m5_el_estado_guarda_los_segundos_al_milisegundo(tmp_path: Path) -> None:
    """`mutacion.py:4139`: `segundos` va al milisegundo en el estado v2 (R9).

    La fila «Tiempo ahorrado por la verificación» los imprime con un decimal:
    el milisegundo sobra para ella, y el JSON versionado no arrastra el ruido
    de la coma flotante.
    """
    fichero = "app/mod.py"
    mutante = mutacion.generar_mutantes("a = x + y\n", {1}, fichero)[0]
    alcance = Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                      lineas={fichero: {1}})
    informe = mutacion.InformeMutacion(feature="F-981", alcance=alcance, sha_head="abc")
    informe.mutantes_evaluados.append(mutante)
    informe.supervivientes.append(mutante)
    informe.segundos_de[mutacion.clave_de_orden(mutante)] = 12.34567
    ruta = tmp_path / "estado.json"

    assert mutacion.escribir_estado(informe, ruta) is True

    entrada = json.loads(ruta.read_text(encoding="utf-8"))["evaluados"][0]
    assert entrada["segundos"] == 12.346
