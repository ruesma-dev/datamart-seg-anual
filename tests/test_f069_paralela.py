# tests/test_f069_paralela.py
"""F-069 · La base roja deja traza también en paralelo y en el repaso en serie (D3).

Cada worker corre su campaña dentro de su worktree, así que el reintento de una
base roja ocurre ahí, con el worktree VIVO: lo comprueban los dobles, que miran
si su directorio existe al reintentar. El repaso en serie de los timeouts mide
su propia apertura y su propio cierre, y entra igual: frágil sigue; si alguno
vuelve a caer, NO VÁLIDA. Repositorio git de juguete y ejecutores dobles.
"""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path

import pytest

from harness.alcance import Alcance
from harness.mutacion import (
    MUERTO,
    PYTEST_FALLOS,
    PYTEST_OK,
    TIMEOUT,
    BaseRota,
    InformeMutacion,
    Mutante,
    ResultadoSuite,
    TrazaBase,
    _leer,
)
from harness.mutacion_paralela import ejecutar_campania_paralela, reemplazar_timeouts
from harness.tiempos import escalar_timeout

FUENTE = """\
def a(x):
    y = x + 1
    return y * 3


def b(x):
    return x * 2


def c(x):
    return x - 3
"""

CAIDO = "tests/test_p.py::test_p[a b]"
ROJA = ResultadoSuite(codigo=PYTEST_FALLOS, salida=f"FAILED {CAIDO} - AssertionError\n")
VERDE = ResultadoSuite(codigo=PYTEST_OK)
REINTENTO_VERDE = ResultadoSuite(codigo=PYTEST_OK, salida=f"PASSED {CAIDO}\n")
REINTENTO_ROJO = ResultadoSuite(
    codigo=PYTEST_FALLOS, salida="E       AssertionError: TRAZA-LARGA-EN-PARALELO\n"
)


class Guion:
    """Bases y reintentos por worktree (`wk_0`, `wk_1`), y lo que se pidió."""

    def __init__(
        self,
        bases: dict[str, list[ResultadoSuite]] | None = None,
        reintentos: dict[str, list[ResultadoSuite]] | None = None,
        timeouts: set[int] | None = None,
    ) -> None:
        self.cerrojo = threading.Lock()
        self.bases = bases or {}
        self.reintentos = reintentos or {}
        self.timeouts_pendientes = set(timeouts or ())
        self.pedidos: list[tuple[str, tuple[str, ...], bool]] = []
        #: Con dos workers, que los dos lleguen a su apertura antes de que
        #: ninguno caiga: si no, el segundo puede no llegar a correrla.
        self.barrera: threading.Barrier | None = None
        self.vistos: set[str] = set()


class Doble:
    def __init__(self, raiz: str, guion: Guion) -> None:
        self.raiz = raiz
        self.ejecutable = "py"
        self.ruta = "tests"
        self.guion = guion

    @property
    def nombre(self) -> str:
        return Path(self.raiz).name

    def identidad(self) -> tuple[str, str]:
        return (self.raiz, "doble")

    def linea_base(self, timeout_s: int) -> ResultadoSuite:
        with self.guion.cerrojo:
            primera = self.nombre not in self.guion.vistos
            self.guion.vistos.add(self.nombre)
        if primera and self.guion.barrera is not None:
            self.guion.barrera.wait(timeout=escalar_timeout(60))
        with self.guion.cerrojo:
            pendientes = self.guion.bases.get(self.nombre, [])
            return pendientes.pop(0) if pendientes else VERDE

    def juzgar(self, timeout_s: int) -> tuple[str, str]:
        actual = _leer(Path(self.raiz) / "pkg" / "mod.py").splitlines()
        cambiada = next(
            (n for n, (a, b) in enumerate(zip(FUENTE.splitlines(), actual), 1) if a != b),
            None,
        )
        with self.guion.cerrojo:
            if cambiada in self.guion.timeouts_pendientes:
                self.guion.timeouts_pendientes.discard(cambiada)
                return (TIMEOUT, "timeout")
        return (MUERTO, "1")

    def reejecutar_caidos(self, ids: tuple[str, ...], timeout_s: int) -> ResultadoSuite:
        with self.guion.cerrojo:
            self.guion.pedidos.append((self.nombre, tuple(ids), Path(self.raiz).is_dir()))
            pendientes = self.guion.reintentos.get(self.nombre, [])
            return pendientes.pop(0) if pendientes else REINTENTO_VERDE


def _git(raiz: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(raiz), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    raiz = tmp_path / "repo"
    (raiz / "pkg").mkdir(parents=True)
    (raiz / "pkg" / "mod.py").write_text(FUENTE, encoding="utf-8", newline="")
    subprocess.run(["git", "init", "-q", "-b", "dev", str(raiz)], check=True, capture_output=True)
    _git(raiz, "config", "user.email", "arnes@ruesma.es")
    _git(raiz, "config", "user.name", "Arnes")
    _git(raiz, "add", "-A")
    _git(raiz, "commit", "-q", "-m", "inicial")
    return raiz


def _alcance() -> Alcance:
    return Alcance(feature="F-069", origen="rama", ref_diff=("dev", "x"),
                   lineas={"pkg/mod.py": {2, 3, 7, 11}})


def _paralela(repo: Path, guion: Guion) -> InformeMutacion:
    return ejecutar_campania_paralela(
        _alcance(), [], timeout_s=5, raiz=str(repo), workers=2, timeout_base_s=99,
        fabrica=lambda fichero, raiz_worker: Doble(raiz_worker, guion),
    )


def test_f069_r1_paralela_apertura_roja_reintenta_en_su_worktree_vivo(repo: Path) -> None:
    guion = Guion(bases={"wk_1": [ROJA]}, reintentos={"wk_1": [REINTENTO_ROJO]})

    with pytest.raises(BaseRota) as caido:
        _paralela(repo, guion)

    assert guion.pedidos == [("wk_1", (CAIDO,), True)], (
        "solo el caído, en SU worktree, y con el worktree todavía en disco"
    )
    trazas = caido.value.trazas
    assert [Path(t.etiqueta).name for t in trazas] == ["wk_1"]
    assert "TRAZA-LARGA-EN-PARALELO" in trazas[0].reintento.salida
    assert not Path(trazas[0].etiqueta).exists(), "y después se retiró, como siempre"
    assert _leer(repo / "pkg" / "mod.py") == FUENTE


def test_f069_r1_paralela_dos_aperturas_rojas_llevan_las_dos_trazas(repo: Path) -> None:
    guion = Guion(
        bases={"wk_0": [ROJA], "wk_1": [ROJA]},
        reintentos={"wk_0": [REINTENTO_ROJO], "wk_1": [REINTENTO_ROJO]},
    )
    guion.barrera = threading.Barrier(2)

    with pytest.raises(BaseRota) as caido:
        _paralela(repo, guion)

    assert sorted(Path(t.etiqueta).name for t in caido.value.trazas) == ["wk_0", "wk_1"]


def test_f069_r3_paralela_cierre_fragil_la_campania_vale_y_lo_declara(repo: Path) -> None:
    guion = Guion(bases={"wk_0": [VERDE, ROJA]})

    informe = _paralela(repo, guion)

    assert informe.fiable is True
    assert [(t.momento, Path(t.etiqueta).name) for t in informe.fragiles] == [("cierre", "wk_0")]
    assert guion.pedidos == [("wk_0", (CAIDO,), True)]


def test_f069_r3_paralela_cierre_persistente_no_vale(repo: Path) -> None:
    guion = Guion(bases={"wk_1": [VERDE, ROJA]}, reintentos={"wk_1": [REINTENTO_ROJO]})

    informe = _paralela(repo, guion)

    assert informe.fiable is False
    assert len(informe.trazas_base) == 1 and not informe.fragiles


def test_f069_r3_repaso_apertura_fragil_sigue_y_lo_declara(repo: Path) -> None:
    # wk_0: apertura y cierre del worker, y después apertura del repaso (roja).
    guion = Guion(bases={"wk_0": [VERDE, VERDE, ROJA]}, timeouts={7})

    informe = _paralela(repo, guion)

    assert informe.timeouts_repasados == 1 and not informe.timeouts
    assert informe.fiable is True
    assert [t.momento for t in informe.fragiles] == ["repaso en serie, apertura"]


def test_f069_r3_repaso_apertura_persistente_invalida_la_campania(repo: Path) -> None:
    guion = Guion(
        bases={"wk_0": [VERDE, VERDE, ROJA]},
        reintentos={"wk_0": [REINTENTO_ROJO]},
        timeouts={7},
    )

    informe = _paralela(repo, guion)

    assert informe.fiable is False, "si alguno vuelve a caer, NO VÁLIDA (D2), también en el repaso"
    assert "repaso" in (informe.aviso_base or "")
    assert [t.momento for t in informe.trazas_base] == ["repaso en serie, apertura"]
    assert len(informe.timeouts) == 1, "la campaña se entrega con sus timeouts sin aclarar"


def test_f069_r3_repaso_cierre_persistente_invalida_la_campania(repo: Path) -> None:
    guion = Guion(
        bases={"wk_0": [VERDE, VERDE, VERDE, ROJA]},
        reintentos={"wk_0": [REINTENTO_ROJO]},
        timeouts={7},
    )

    informe = _paralela(repo, guion)

    assert informe.fiable is False
    assert [t.momento for t in informe.trazas_base] == ["repaso en serie, cierre"]
    assert informe.timeouts_repasados == 1


def test_f069_r5_paralela_con_bases_verdes_no_reintenta_nada(repo: Path) -> None:
    guion = Guion(timeouts={7})

    informe = _paralela(repo, guion)

    assert guion.pedidos == []
    assert informe.trazas_base == [] and informe.fiable is True


# --- Adenda a D2 · La base entera confirma, también en paralelo y en el repaso --

CONFIRMACION_ROJA = ResultadoSuite(
    codigo=PYTEST_FALLOS, salida=f"FAILED {CAIDO} - AssertionError: depende del orden\n"
)


def test_f069_r3b_paralela_apertura_confirmada_en_rojo_aborta(repo: Path) -> None:
    guion = Guion(bases={"wk_1": [ROJA, CONFIRMACION_ROJA]})

    with pytest.raises(BaseRota) as caido:
        _paralela(repo, guion)

    assert guion.pedidos == [("wk_1", (CAIDO,), True)], "los caídos pasaron sueltos"
    traza = caido.value.trazas[0]
    assert traza.confirmacion is CONFIRMACION_ROJA and traza.fragil is False


def test_f069_r3b_paralela_cierre_confirmado_en_rojo_no_vale(repo: Path) -> None:
    guion = Guion(bases={"wk_0": [VERDE, ROJA, CONFIRMACION_ROJA]})

    informe = _paralela(repo, guion)

    assert informe.fiable is False
    assert not informe.fragiles and len(informe.trazas_base) == 1


def test_f069_r3b_repaso_apertura_confirmada_en_rojo_invalida(repo: Path) -> None:
    guion = Guion(bases={"wk_0": [VERDE, VERDE, ROJA, CONFIRMACION_ROJA]}, timeouts={7})

    informe = _paralela(repo, guion)

    assert informe.fiable is False
    assert "repaso" in (informe.aviso_base or "")
    assert [t.momento for t in informe.trazas_base] == ["repaso en serie, apertura"]


def test_f069_r3b_repaso_cierre_confirmado_en_rojo_invalida(repo: Path) -> None:
    guion = Guion(
        bases={"wk_0": [VERDE, VERDE, VERDE, ROJA, CONFIRMACION_ROJA]}, timeouts={7}
    )

    informe = _paralela(repo, guion)

    assert informe.fiable is False
    assert [t.momento for t in informe.trazas_base] == ["repaso en serie, cierre"]


def test_f069_o4_el_aborto_paralelo_conserva_los_fragiles_de_los_demas(repo: Path) -> None:
    guion = Guion(bases={"wk_0": [ROJA, VERDE], "wk_1": [ROJA, CONFIRMACION_ROJA]})
    guion.barrera = threading.Barrier(2)

    with pytest.raises(BaseRota) as caido:
        _paralela(repo, guion)

    por_worker = {Path(t.etiqueta).name: t.fragil for t in caido.value.trazas}
    assert por_worker == {"wk_0": True, "wk_1": False}, (
        "la traza dice también qué worker salió frágil: es medio diagnóstico"
    )


# --- Pasada de campaña · supervivientes de la mutación ------------------------
#
# Cada test nace de un superviviente de `progress/mutacion_F-069.md` (taller).


def test_f069_m7_repaso_con_cierre_expirado_no_hereda_el_aviso() -> None:
    """F-069 solo hereda el aviso del repaso cuando una base salió ROJA y no se
    recuperó (D2, D3). Un cierre del repaso que EXPIRA sigue como antes de
    F-069: la campaña se entrega con su reparto, sin heredar ese aviso, haya o
    no frágiles en el repaso."""
    mutante = Mutante("pkg/mod.py", 7, 11, "x * 2", "x / 2", "aritmetico")
    fragil = TrazaBase(
        "repaso en serie, apertura", "wk_0", ROJA, REINTENTO_VERDE, VERDE
    )

    for trazas in ([], [fragil]):
        informe = InformeMutacion(feature="F-069", alcance=_alcance(), generados=1)
        informe.mutantes_evaluados = [mutante]
        informe.timeouts = [mutante]
        reintento = InformeMutacion(feature="F-069", alcance=_alcance(), generados=1)
        reintento.mutantes_evaluados = [mutante]
        reintento.muertos = 1
        reintento.trazas_base = list(trazas)
        reintento.aviso_base = "La línea base de cierre EXPIRÓ en wk_0: se agotaron los 99 s."

        corregido = reemplazar_timeouts(informe, reintento)

        assert corregido.aviso_base is None, f"con {len(trazas)} traza(s) frágil(es)"
        assert corregido.muertos == 1 and not corregido.timeouts


def test_f069_m8_repaso_abortado_dice_si_vale_y_el_aviso_nombra_el_caido(repo: Path) -> None:
    """Apertura del repaso roja y persistente: el eco lo dice («Y NO es
    válida») y el aviso nombra el test caído. Expirada, el eco no lo dice:
    la campaña se entrega tal cual, como siempre."""
    expirada = ResultadoSuite(codigo=-1, salida="", expirado=True)
    casos = {
        "persistente": Guion(
            bases={"wk_0": [VERDE, VERDE, ROJA]},
            reintentos={"wk_0": [REINTENTO_ROJO]},
            timeouts={7},
        ),
        "expirada": Guion(bases={"wk_0": [VERDE, VERDE, expirada]}, timeouts={7}),
    }
    abortos: dict[str, str] = {}
    informes: dict[str, InformeMutacion] = {}
    for nombre, guion in casos.items():
        mensajes: list[str] = []
        informes[nombre] = ejecutar_campania_paralela(
            _alcance(), [], timeout_s=5, raiz=str(repo), workers=2, timeout_base_s=99,
            eco=mensajes.append, fabrica=lambda fichero, raiz_worker, g=guion: Doble(raiz_worker, g),
        )
        [abortos[nombre]] = [m for m in mensajes if m.startswith("Repaso abortado")]

    assert "Y NO es válida" in abortos["persistente"]
    assert "Y NO es válida" not in abortos["expirada"]
    assert CAIDO in (informes["persistente"].aviso_base or "")
    assert informes["expirada"].aviso_base is None


def test_f069_m9_repaso_persistente_no_pisa_el_aviso_que_ya_tenia_la_campania(
    repo: Path,
) -> None:
    """La campaña ya no valía por su cierre rojo; el repaso, también rojo, no
    borra ese aviso: el primero en romperse es el que hay que arreglar."""
    guion = Guion(
        bases={"wk_0": [VERDE, ROJA, ROJA]},
        reintentos={"wk_0": [REINTENTO_ROJO, REINTENTO_ROJO]},
        timeouts={7},
    )

    informe = _paralela(repo, guion)

    assert informe.fiable is False
    assert "ROJA al terminar" in (informe.aviso_base or "")
    assert "del repaso" not in (informe.aviso_base or "")
    assert [t.momento for t in informe.trazas_base] == ["cierre", "repaso en serie, apertura"]
