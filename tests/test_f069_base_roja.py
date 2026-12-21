# tests/test_f069_base_roja.py
"""F-069 · La base roja deja traza, y sus caídos tienen un reintento (serie).

Dos campañas oficiales de F-019 (2,6 h y 4,8 h) se perdieron por una base de
cierre roja de la que solo quedó el NOMBRE del test: la línea base corre con
`--tb=no` y el worktree se borra al salir (`progress/diagnostico_F-019_base_de_
cierre.md` del taller). Desde F-069, cuando una base sale roja, el motor
reejecuta SOLO los caídos con `-rA --tb=long` en el mismo sitio y con el mismo
entorno, y esa reejecución es el único reintento (D1, D2):

- todos pasan: la campaña sigue y el informe los declara frágiles;
- alguno vuelve a caer: NO VÁLIDA, como hasta ahora;
- sin nodeid (error de recogida): no se reintenta (D4).

La salida va a `<informe>_base_roja.md`, junto al informe, y la citan el aviso
«CAMPAÑA NO VÁLIDA» y el mensaje de la salida 3. Con la base verde no se
reejecuta nada ni se escribe nada. Aquí, con dobles y `tmp_path`: ninguna suite
de verdad (esa prueba está en `test_f069_pytest_real.py`).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from harness import mutacion
from harness.alcance import Alcance
from harness.mutacion import (
    BASE_ROTA,
    INDETERMINADO,
    MUERTO,
    PYTEST_FALLOS,
    PYTEST_OK,
    BaseRota,
    ResultadoSuite,
    ejecutar_campania,
    escribir_informe,
)

FUENTE = "# app.py\ndef bandera():\n    return True\n"

#: Nodeids de la salida corta: uno parametrizado con espacio y un mensaje con
#: corchetes y guion detrás, el caso que un `\S+` cortaba.
PARAMETRIZADO = "tests/test_app.py::test_a[x y]"
SIMPLE = "tests/test_app.py::test_b"
SALIDA_ROJA = (
    "F.F                                                [100%]\r\n"
    "=========================== short test summary info ===========================\r\n"
    f"FAILED {PARAMETRIZADO} - AssertionError: falla [1] - y\r\n"
    f"FAILED {SIMPLE}\r\n"
    "2 failed, 1 passed in 0.10s\r\n"
)
ROJA = ResultadoSuite(codigo=PYTEST_FALLOS, salida=SALIDA_ROJA)
VERDE = ResultadoSuite(codigo=PYTEST_OK, salida="3 passed in 0.10s\n")
TRAZA_LARGA = (
    "________________________ test_a[x y] ________________________\n"
    "    def test_a(x):\n"
    ">       assert x == 'ok', 'falla [1] - y'\n"
    "E       AssertionError: TRAZA-LARGA-DEL-REINTENTO\n"
    f"FAILED {PARAMETRIZADO} - AssertionError\n"
    "1 failed, 1 passed in 0.20s\n"
)
REINTENTO_VERDE = ResultadoSuite(
    codigo=PYTEST_OK, salida=f"PASSED {PARAMETRIZADO}\nPASSED {SIMPLE}\n2 passed\n"
)
REINTENTO_ROJO = ResultadoSuite(codigo=PYTEST_FALLOS, salida=TRAZA_LARGA)
RECOGIDA = ResultadoSuite(
    codigo=2,
    salida=(
        "==================================== ERRORS ====================================\n"
        "_____________________ ERROR collecting tests/test_app.py ______________________\n"
        "ImportError: SALIDA-COMPLETA-DE-LA-RECOGIDA\n"
        "ERROR tests/test_app.py\n"
        "!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!\n"
    ),
)


class Doble:
    """Ejecutor con guion: bases y reintentos en orden, y lo que se le pidió."""

    def __init__(
        self,
        bases: list[ResultadoSuite] | None = None,
        reintentos: list[ResultadoSuite] | None = None,
        raiz: str = ".",
    ) -> None:
        self.raiz = raiz
        self.bases = list(bases or [])
        self.reintentos = list(reintentos or [])
        self.pedidos: list[tuple[tuple[str, ...], int]] = []
        self.timeouts_base: list[int] = []

    def identidad(self) -> tuple[str, str]:
        return (self.raiz, "doble")

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        self.timeouts_base.append(timeout_s)
        return self.bases.pop(0) if self.bases else VERDE

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        return (MUERTO, "1")

    def reejecutar_caidos(self, ids: tuple[str, ...], timeout_s: int) -> ResultadoSuite:
        self.pedidos.append((tuple(ids), timeout_s))
        return self.reintentos.pop(0) if self.reintentos else REINTENTO_VERDE


class DobleDeAntes:
    """Un doble de antes de F-069: sin `reejecutar_caidos`."""

    def __init__(self, bases: list[ResultadoSuite]) -> None:
        self.raiz = "."
        self.bases = list(bases)

    def identidad(self) -> tuple[str, str]:
        return (self.raiz, "de antes")

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        return self.bases.pop(0) if self.bases else VERDE

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        return (MUERTO, "1")


@pytest.fixture
def arbol(tmp_path: Path) -> Path:
    """Repositorio git de un solo fichero, commiteado y limpio."""
    raiz = tmp_path / "repo"
    raiz.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "dev", str(raiz)], check=True)
    subprocess.run(["git", "-C", str(raiz), "config", "user.email", "arnes@ruesma.es"], check=True)
    subprocess.run(["git", "-C", str(raiz), "config", "user.name", "Arnes"], check=True)
    (raiz / "app.py").write_text(FUENTE, encoding="utf-8", newline="")
    subprocess.run(["git", "-C", str(raiz), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(raiz), "commit", "-q", "-m", "inicial"], check=True)
    return raiz


def _alcance() -> Alcance:
    return Alcance(
        feature="F-999", origen="rama", ref_diff=("dev", "feature/F-999-prueba"),
        lineas={"app.py": {3}},
    )


def _main(
    arbol: Path, destino: Path, doble: object, monkeypatch: pytest.MonkeyPatch
) -> int:
    monkeypatch.setattr("harness.mutacion.alcance_de_feature", lambda *_a, **_k: _alcance())
    return mutacion.main(
        [
            "--feature", "F-999", "--raiz", str(arbol), "--workers", "1",
            "--sin-seleccion", "--timeout", "7", "--salida", str(destino),
        ],
        ejecutor=doble,
    )


def _traza(destino: Path) -> Path:
    return destino.with_name(f"{destino.stem}_base_roja.md")


# --- A1 · Solo los caídos, con el reloj de la base que falló ----------------


def test_f069_r1_apertura_roja_reejecuta_solo_los_caidos_con_su_timeout(arbol: Path) -> None:
    doble = Doble(bases=[ROJA], reintentos=[REINTENTO_ROJO])

    with pytest.raises(BaseRota):
        ejecutar_campania(_alcance(), doble, raiz=str(arbol), timeout_base_s=321)

    assert doble.pedidos == [((PARAMETRIZADO, SIMPLE), 321)], (
        "solo los nodeids caídos, intactos (corchetes y espacio), y con el reloj de la base"
    )


def test_f069_r1_cierre_roja_reejecuta_solo_los_caidos_con_su_timeout(arbol: Path) -> None:
    doble = Doble(bases=[VERDE, ROJA], reintentos=[REINTENTO_ROJO])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol), timeout_base_s=321)

    assert len(doble.timeouts_base) == 2
    assert doble.pedidos == [((PARAMETRIZADO, SIMPLE), doble.timeouts_base[1])]
    assert informe.fiable is False


# --- A3 · Un reintento: frágil sigue, persistente invalida ------------------


def test_f069_r3_apertura_fragil_la_campania_sigue(arbol: Path) -> None:
    doble = Doble(bases=[ROJA, VERDE], reintentos=[REINTENTO_VERDE])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert informe.fiable is True
    assert informe.muertos == 1, "la campaña juzgó al mutante tras el reintento"
    assert len(doble.pedidos) == 1


def test_f069_r3_cierre_fragil_la_campania_es_valida(arbol: Path) -> None:
    doble = Doble(bases=[VERDE, ROJA], reintentos=[REINTENTO_VERDE])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert informe.fiable is True
    assert informe.aviso_base is None


def test_f069_r3_apertura_que_vuelve_a_caer_aborta_como_hoy(arbol: Path) -> None:
    doble = Doble(bases=[ROJA], reintentos=[REINTENTO_ROJO])

    with pytest.raises(BaseRota) as caido:
        ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert PARAMETRIZADO in str(caido.value)
    assert "volvió a caer" in str(caido.value)


def test_f069_r3_un_indeterminado_con_base_fragil_sigue_indeterminado(arbol: Path) -> None:
    """`_resolver_indeterminado` también corre una base: frágil no es base rota."""

    class Indeterminado(Doble):
        def juzgar(self, timeout_s: int) -> tuple[str, str]:
            return (INDETERMINADO, "2")

    doble = Indeterminado(bases=[VERDE, ROJA, VERDE], reintentos=[REINTENTO_VERDE])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert len(informe.indeterminados) == 1 and not informe.base_rota
    assert informe.fiable is True


def test_f069_r3_un_indeterminado_con_base_persistente_es_base_rota(arbol: Path) -> None:
    class Indeterminado(Doble):
        def juzgar(self, timeout_s: int) -> tuple[str, str]:
            return (INDETERMINADO, "2")

    doble = Indeterminado(bases=[VERDE, ROJA, VERDE], reintentos=[REINTENTO_ROJO])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert [m.linea for m in informe.base_rota] == [3]
    assert informe.fiable is False
    assert mutacion._resolver_indeterminado(DobleDeAntes([ROJA]), 5) == BASE_ROTA


def test_f069_r3_un_doble_sin_el_metodo_nuevo_sigue_como_hoy(arbol: Path) -> None:
    with pytest.raises(BaseRota):
        ejecutar_campania(_alcance(), DobleDeAntes([ROJA]), raiz=str(arbol))

    informe = ejecutar_campania(_alcance(), DobleDeAntes([VERDE, ROJA]), raiz=str(arbol))
    assert informe.fiable is False
    assert "ROJA al terminar" in (informe.aviso_base or "")


# --- A4 · Sin nodeid no hay reintento ---------------------------------------


def test_f069_r4_error_de_recogida_no_se_reintenta(arbol: Path) -> None:
    doble = Doble(bases=[RECOGIDA])

    with pytest.raises(BaseRota) as caido:
        ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert doble.pedidos == [], "un error de recogida no tiene nodeid que reintentar"
    assert "código 2" in str(caido.value)


def test_f069_r4_codigo_1_sin_nombres_tampoco_se_reintenta(arbol: Path) -> None:
    doble = Doble(bases=[VERDE, ResultadoSuite(codigo=PYTEST_FALLOS, salida="nada\n")])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert doble.pedidos == []
    assert informe.fiable is False


# --- A2 · La traza, junto al informe y citada (por `main`) ------------------


def test_f069_r2_salida_3_de_apertura_cita_la_traza_con_la_salida_larga(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    destino = tmp_path / "progress" / "mutacion_F-999.md"
    doble = Doble(bases=[ROJA], reintentos=[REINTENTO_ROJO])

    assert _main(arbol, destino, doble, monkeypatch) == 3

    traza = _traza(destino)
    err = capsys.readouterr().err
    assert not destino.exists(), "la apertura roja sigue sin escribir informe"
    assert traza.is_file()
    assert traza.as_posix() in err, "el mensaje de la salida 3 cita la traza"
    texto = traza.read_text(encoding="utf-8")
    assert "TRAZA-LARGA-DEL-REINTENTO" in texto
    assert "-rA --tb=long" in texto
    assert PARAMETRIZADO in texto and "apertura" in texto
    assert "volvió a caer" in texto


def test_f069_r2_cierre_persistente_no_valida_cita_la_traza(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    destino = tmp_path / "mutacion_F-999.md"
    doble = Doble(bases=[VERDE, ROJA], reintentos=[REINTENTO_ROJO])

    assert _main(arbol, destino, doble, monkeypatch) == 3

    traza = _traza(destino)
    informe = destino.read_text(encoding="utf-8")
    err = capsys.readouterr().err
    assert "CAMPAÑA NO VÁLIDA" in informe
    bloque = informe[informe.index("CAMPAÑA NO VÁLIDA"):informe.index("## Alcance")]
    assert traza.as_posix() in bloque, "el aviso «CAMPAÑA NO VÁLIDA» cita la traza"
    assert "CAMPAÑA NO VÁLIDA" in err and traza.as_posix() in err
    assert "TRAZA-LARGA-DEL-REINTENTO" in traza.read_text(encoding="utf-8")
    assert "cierre" in traza.read_text(encoding="utf-8")


def test_f069_r3_fragil_el_informe_lo_declara_en_una_fila_con_la_traza(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    destino = tmp_path / "mutacion_F-999.md"
    doble = Doble(bases=[ROJA, VERDE], reintentos=[REINTENTO_VERDE])

    assert _main(arbol, destino, doble, monkeypatch) == 0

    informe = destino.read_text(encoding="utf-8")
    filas = [linea for linea in informe.splitlines() if linea.startswith("| Tests frágiles")]
    assert len(filas) == 1, "una fila"
    assert PARAMETRIZADO in filas[0] and SIMPLE in filas[0]
    assert "apertura" in filas[0]
    assert _traza(destino).as_posix() in filas[0]
    assert "CAMPAÑA NO VÁLIDA" not in informe
    assert "pasaron al reintento" in _traza(destino).read_text(encoding="utf-8")


def test_f069_r4_recogida_la_traza_guarda_la_salida_completa(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    destino = tmp_path / "mutacion_F-999.md"
    doble = Doble(bases=[RECOGIDA])

    assert _main(arbol, destino, doble, monkeypatch) == 3

    texto = _traza(destino).read_text(encoding="utf-8")
    assert "SALIDA-COMPLETA-DE-LA-RECOGIDA" in texto
    assert "Interrupted: 1 error during collection" in texto
    assert "no se reintenta" in texto
    assert _traza(destino).as_posix() in capsys.readouterr().err


# --- A5 · Con la base verde, nada ---------------------------------------------


def test_f069_r5_base_verde_no_reejecuta_ni_escribe_traza(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    destino = tmp_path / "mutacion_F-999.md"
    doble = Doble(bases=[VERDE, VERDE])

    assert _main(arbol, destino, doble, monkeypatch) == 0

    assert doble.pedidos == []
    assert not _traza(destino).exists()
    assert list(tmp_path.glob("*base_roja*")) == []
    informe = destino.read_text(encoding="utf-8")
    assert "frágil" not in informe and "base_roja" not in informe


def test_f069_r5_el_informe_sin_trazas_es_el_de_siempre(tmp_path: Path) -> None:
    """La fila de frágiles es la ÚNICA diferencia, línea a línea salvo la fecha (O3).

    Sin trazas no hay fila; con un frágil, el mismo informe sale con UNA línea
    más y ninguna otra cambiada. Que el de antes de F-069 coincida lo comprobó
    el reviewer aparte, con el motor de `dev`.
    """
    import re

    def escrito(nombre: str, trazas: list) -> list[str]:
        informe = mutacion.InformeMutacion(feature="F-999", alcance=_alcance(), generados=1)
        informe.trazas_base = trazas
        informe.ruta_traza_base = "progress/mutacion_F-999_base_roja.md" if trazas else None
        escribir_informe(informe, tmp_path / nombre)
        texto = (tmp_path / nombre).read_text(encoding="utf-8").replace(nombre, "INFORME")
        return re.sub(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?", "FECHA", texto).splitlines()

    sin = escrito("sin.md", [])
    fragil = mutacion.TrazaBase("apertura", ".", ROJA, REINTENTO_VERDE, VERDE)
    con = escrito("con.md", [fragil])

    assert not any("Tests frágiles" in linea for linea in sin)
    extra = [linea for linea in con if linea.startswith("| Tests frágiles")]
    assert len(extra) == 1
    assert [linea for linea in con if linea != extra[0]] == sin


# --- Adenda a D2 · La base entera confirma a los frágiles ---------------------
#
# Review de la pasada 1: el reintento aislado prueba que el caído pasa SOLO, no
# que la suite vuelva a estar verde. Un fallo que depende del orden (un test
# ensucia el estado y otro cae solo dentro de la suite) salía «frágil» y la
# campaña valía con muertos falsos. Desde la adenda (humano, 2026-11-30,
# opción (a)), si todos los caídos pasan sueltos se reejecuta UNA vez la base
# entera, con la misma orden y en el mismo sitio: verde, frágiles; roja, NO VÁLIDA.

#: La reejecución de la base entera vuelve a caer: el fallo es de la suite.
CONFIRMACION_ROJA = ResultadoSuite(
    codigo=PYTEST_FALLOS,
    salida=f"FAILED {SIMPLE} - AssertionError: CONFIRMACION-ROJA\n1 failed, 2 passed\n",
)
CONFIRMACION_EXPIRADA = ResultadoSuite(codigo=-1, salida="", expirado=True)


def test_f069_r3b_apertura_confirmada_en_verde_son_fragiles() -> None:
    doble = Doble(bases=[ROJA, VERDE, VERDE], reintentos=[REINTENTO_VERDE])
    trazas: list = []

    mutacion.comprobar_linea_base([("serie", doble)], 321, trazas=trazas)

    assert doble.timeouts_base == [321, 321], "la base entera, otra vez y con su reloj"
    assert trazas[0].confirmacion is VERDE
    assert trazas[0].fragil is True
    assert "base entera" in mutacion.que_dijo_el_reintento(trazas[0])


def test_f069_r3b_apertura_con_confirmacion_roja_aborta(arbol: Path) -> None:
    doble = Doble(bases=[ROJA, CONFIRMACION_ROJA], reintentos=[REINTENTO_VERDE])

    with pytest.raises(BaseRota) as caido:
        ejecutar_campania(_alcance(), doble, raiz=str(arbol), timeout_base_s=321)

    traza = caido.value.trazas[0]
    assert traza.reintento is REINTENTO_VERDE, "los caídos pasaron sueltos"
    assert traza.confirmacion is CONFIRMACION_ROJA
    assert traza.fragil is False
    assert doble.timeouts_base == [321, 321]
    assert "base entera" in str(caido.value)


def test_f069_r3b_confirmacion_expirada_no_confirma(arbol: Path) -> None:
    doble = Doble(bases=[ROJA, CONFIRMACION_EXPIRADA], reintentos=[REINTENTO_VERDE])

    with pytest.raises(BaseRota) as caido:
        ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert caido.value.trazas[0].fragil is False
    assert "agotó el reloj" in mutacion.que_dijo_el_reintento(caido.value.trazas[0])


def test_f069_r3b_cierre_con_confirmacion_roja_no_vale(arbol: Path) -> None:
    doble = Doble(bases=[VERDE, ROJA, CONFIRMACION_ROJA], reintentos=[REINTENTO_VERDE])

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert informe.fiable is False
    assert "base entera" in (informe.aviso_base or "")
    assert not informe.fragiles and len(informe.trazas_base) == 1


def test_f069_r3b_indeterminado_con_confirmacion_roja_es_base_rota(arbol: Path) -> None:
    class Indeterminado(Doble):
        def juzgar(self, timeout_s: int) -> tuple[str, str]:
            return (INDETERMINADO, "2")

    doble = Indeterminado(
        bases=[VERDE, ROJA, CONFIRMACION_ROJA, VERDE], reintentos=[REINTENTO_VERDE]
    )

    informe = ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert [m.linea for m in informe.base_rota] == [3]
    assert informe.fiable is False


def test_f069_r3b_un_reintento_rojo_no_reejecuta_la_base(arbol: Path) -> None:
    """Solo se confirma lo que pasó suelto: si alguno vuelve a caer, ya no vale."""
    doble = Doble(bases=[ROJA], reintentos=[REINTENTO_ROJO])

    with pytest.raises(BaseRota) as caido:
        ejecutar_campania(_alcance(), doble, raiz=str(arbol))

    assert len(doble.timeouts_base) == 1, "una sola base: no hay nada que confirmar"
    assert caido.value.trazas[0].confirmacion is None


def test_f069_r2b_la_traza_trae_la_confirmacion(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    destino = tmp_path / "mutacion_F-999.md"
    doble = Doble(bases=[ROJA, CONFIRMACION_ROJA], reintentos=[REINTENTO_VERDE])

    assert _main(arbol, destino, doble, monkeypatch) == 3

    texto = _traza(destino).read_text(encoding="utf-8")
    assert "Confirmación con la base entera" in texto
    assert "CONFIRMACION-ROJA" in texto


# --- O1 · Por qué no se reintentó, en tres casos -------------------------------


def test_f069_o1_sin_reintento_distingue_los_tres_casos() -> None:
    recogida = mutacion.TrazaBase("apertura", ".", RECOGIDA)
    sin_nombres = mutacion.TrazaBase(
        "apertura", ".", ResultadoSuite(codigo=PYTEST_FALLOS, salida="nada\n")
    )
    sin_metodo = mutacion.TrazaBase("apertura", ".", ROJA)

    textos = [mutacion.que_dijo_el_reintento(t) for t in (recogida, sin_nombres, sin_metodo)]

    assert "código 2" in textos[0] and "recogida" in textos[0]
    assert "sin nombrar" in textos[1]
    assert "reejecutar_caidos" in textos[2] and "recogida" not in textos[2]
    assert len(set(textos)) == 3


# --- O7 · La confirmación roja no prueba la causa -----------------------------


def test_f069_o7_confirmacion_roja_no_afirma_la_causa() -> None:
    """Roja al confirmar: no se confirma que sean frágiles; el orden es causa posible, no segura.

    Bajo carga puede caer otro frágil distinto, o el mismo dos veces: el
    veredicto (NO VÁLIDA) no cambia, pero el texto no puede dar la causa por
    demostrada.
    """
    traza = mutacion.TrazaBase("apertura", ".", ROJA, REINTENTO_VERDE, CONFIRMACION_ROJA)

    texto = mutacion.que_dijo_el_reintento(traza)

    assert "no se confirma que sean frágiles" in texto
    assert "orden o estado compartido" in texto
    assert "no es fragilidad" not in texto
    assert "depende de la suite" not in texto


# --- Pasada de campaña · supervivientes de la mutación ------------------------
#
# Cada test nace de un superviviente de `progress/mutacion_F-069.md` (taller):
# una línea del diff que ningún test comprobaba de verdad.


def test_f069_m1_la_traza_de_una_base_no_se_puede_reasignar() -> None:
    """`TrazaBase` es inmutable: la comparten la campaña, `BaseRota.trazas`, el
    informe y la traza en disco, y nadie debe poder cambiarla por el camino."""
    import dataclasses

    traza = mutacion.TrazaBase("apertura", ".", ROJA, REINTENTO_VERDE, VERDE)

    with pytest.raises(dataclasses.FrozenInstanceError):
        traza.confirmacion = None  # type: ignore[misc]


def test_f069_m2_la_suite_que_expira_da_codigo_menos_uno_y_conserva_su_orden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Al agotar el reloj no hay código de pytest: el convenio es -1, el que
    lleva la traza de un reintento o una confirmación expirados, y la orden
    lanzada sigue ahí para copiarla desde esa traza."""

    def expira(orden: list[str], **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired(orden, 5)

    monkeypatch.setattr("harness.mutacion.subprocess.run", expira)

    resultado = mutacion.EjecutorPytest(raiz=str(tmp_path), ejecutable="py").correr(5)

    assert resultado == ResultadoSuite(codigo=-1, salida="", expirado=True)
    assert resultado.orden[:3] == ("py", "-m", "pytest")


def test_f069_m3_la_confirmacion_roja_nombra_sus_caidos() -> None:
    """Roja al confirmar: la frase dice QUÉ volvió a caer en la base entera, o
    que pytest no nombró ninguno."""
    nombrada = mutacion.TrazaBase("apertura", ".", ROJA, REINTENTO_VERDE, CONFIRMACION_ROJA)
    sin_nombres = mutacion.TrazaBase(
        "apertura", ".", ROJA, REINTENTO_VERDE,
        ResultadoSuite(codigo=PYTEST_FALLOS, salida="nada\n"),
    )

    assert f"(código 1: {SIMPLE})" in mutacion.que_dijo_el_reintento(nombrada)
    assert "(código 1: sin nombrar tests)" in mutacion.que_dijo_el_reintento(sin_nombres)


def test_f069_m4_el_bloque_alarga_la_valla_si_la_salida_ya_la_trae() -> None:
    """Una salida de pytest con ``` dentro (un docstring, un diff) no puede
    cerrar el bloque de la traza antes de tiempo: la valla crece hasta no
    aparecer en el texto."""
    salida = "antes\n```\nmedio\n````\ndespués"

    bloque = mutacion._bloque(salida)

    assert bloque[0] == bloque[2] == "`````"
    assert bloque[1] == salida


def test_f069_m5_la_traza_numera_desde_uno_y_nombra_los_caidos(tmp_path: Path) -> None:
    """Cada base roja es una sección numerada desde 1 y dice qué tests cayeron,
    o que pytest no nombró ninguno."""
    ruta = tmp_path / "mutacion_F-999_base_roja.md"
    trazas = [
        mutacion.TrazaBase("apertura", "wk_0", ROJA, REINTENTO_ROJO),
        mutacion.TrazaBase("cierre", "wk_1", ResultadoSuite(codigo=PYTEST_FALLOS, salida="nada\n")),
    ]

    mutacion.escribir_traza("F-999", trazas, ruta, None)

    texto = ruta.read_text(encoding="utf-8")
    assert "## 1. Base de apertura · `wk_0`" in texto
    assert "## 2. Base de cierre · `wk_1`" in texto
    assert f"- Tests caídos en la base: `{PARAMETRIZADO}`, `{SIMPLE}`." in texto
    assert "- Tests caídos en la base: ninguno con nodeid." in texto


def test_f069_m6_el_aviso_no_cita_la_traza_si_todas_las_bases_rojas_se_recuperaron(
    arbol: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Apertura frágil y cierre EXPIRADO: la campaña no vale, pero por el reloj.

    La traza solo cuenta una base que se recuperó, así que el aviso «CAMPAÑA NO
    VÁLIDA» no la cita: mandaría a buscar en ella una causa que no está ahí. La
    fila de frágiles del informe sí la cita, como siempre.
    """
    destino = tmp_path / "mutacion_F-999.md"
    expirada = ResultadoSuite(codigo=-1, salida="", expirado=True)
    doble = Doble(bases=[ROJA, VERDE, expirada], reintentos=[REINTENTO_VERDE])

    assert _main(arbol, destino, doble, monkeypatch) == 3

    traza = _traza(destino).as_posix()
    informe = destino.read_text(encoding="utf-8")
    bloque = informe[informe.index("CAMPAÑA NO VÁLIDA"):informe.index("## Alcance")]
    assert "EXPIRÓ" in bloque and traza not in bloque
    no_valida = [linea for linea in capsys.readouterr().err.splitlines() if "CAMPAÑA NO VÁLIDA" in linea]
    assert len(no_valida) == 1 and traza not in no_valida[0]
    assert any(linea.startswith("| Tests frágiles") and traza in linea for linea in informe.splitlines())
