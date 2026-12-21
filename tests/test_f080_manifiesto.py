# tests/test_f080_manifiesto.py
"""F-080 · Qué es un test del arnés: manifiesto, hash normalizado y guarda.

R6-R9, R14 y R23. Un fichero solo cuenta como test del arnés si su ruta está
en el manifiesto que escribe el instalador, su contenido es el de esa versión
y no importa el paquete de ningún fichero mutado. El error posible es siempre
correr de más, nunca dejar fuera un test del proyecto.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from harness.manifiesto import (
    MOTIVO_APAGADA,
    MOTIVO_ILEGIBLE,
    MOTIVO_NINGUNO,
    MOTIVO_SIN_MANIFIESTO,
    MOTIVO_TOCA_EL_ARNES,
    MOTIVO_VERSION,
    NO_EXCLUIDO_AUSENTE,
    NO_EXCLUIDO_CONTENIDO,
    NO_EXCLUIDO_ILEGIBLE,
    NO_EXCLUIDO_IMPORTA,
    NO_EXCLUIDO_NO_ES_TEST,
    RUTA_MANIFIESTO,
    VERSION_MANIFIESTO,
    Exclusion,
    Manifiesto,
    argumentos_ignore,
    calcular_exclusion,
    es_modulo_de_tests,
    hash_normalizado,
    leer_manifiesto,
    modulo_de_primer_nivel,
    modulos_importados,
)

PAYLOAD = Path(__file__).resolve().parents[1]
POLITICA = PAYLOAD.parent / "politica_ficheros.json"

es_el_taller = pytest.mark.skipif(
    not POLITICA.is_file(), reason="la política del instalador es del taller, no del proyecto"
)

TEST_DEL_ARNES = "from harness import alcance\n\n\ndef test_x():\n    assert alcance\n"


def _escribir(raiz: Path, ruta: str, texto: str, crlf: bool = False) -> bytes:
    datos = texto.replace("\n", "\r\n" if crlf else "\n").encode("utf-8")
    destino = raiz / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    return datos


def _manifiesto(raiz: Path, ficheros: dict[str, str], version: object = 1,
                textos: dict[str, str] | None = None) -> None:
    """Manifiesto con el hash del texto dado (o del que hay en disco)."""
    entradas = {}
    for ruta, categoria in ficheros.items():
        if textos and ruta in textos:
            sha = hash_normalizado(textos[ruta].encode("utf-8"))
        else:
            sha = hash_normalizado((raiz / ruta).read_bytes())
        entradas[ruta] = {"categoria": categoria, "sha256": sha}
    datos = {"$doc": "Lo escribe instalar_arnes.ps1.", "version_manifiesto": version,
             "version_arnes": "1.11.0", "ficheros": entradas}
    destino = raiz / RUTA_MANIFIESTO
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(datos), encoding="utf-8")


# --- R4 · hash normalizado -----------------------------------------------------


def test_f080_r4_hash_normalizado_es_sha256_con_crlf_a_lf() -> None:
    lf = b"linea uno\nlinea dos\n"
    crlf = b"linea uno\r\nlinea dos\r\n"

    assert hash_normalizado(lf) == hashlib.sha256(lf).hexdigest()
    assert hash_normalizado(crlf) == hash_normalizado(lf)
    assert hash_normalizado(lf) == hash_normalizado(lf).lower()
    assert len(hash_normalizado(lf)) == 64


def test_f080_r4_un_cr_suelto_no_se_toca() -> None:
    assert hash_normalizado(b"a\rb") == hashlib.sha256(b"a\rb").hexdigest()
    assert hash_normalizado(b"a\rb") != hash_normalizado(b"a\nb")


# --- R14 · sin manifiesto, ilegible o versión desconocida ----------------------


def test_f080_r14_sin_manifiesto_da_el_motivo(tmp_path: Path) -> None:
    assert leer_manifiesto(tmp_path) == MOTIVO_SIN_MANIFIESTO
    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ()
    assert exclusion.motivo == MOTIVO_SIN_MANIFIESTO
    assert exclusion.version_arnes is None


@pytest.mark.parametrize(
    "contenido",
    ["{no es json", "[]", '{"version_manifiesto": 1, "ficheros": []}',
     '{"version_manifiesto": 1, "ficheros": {"tests/test_a.py": "x"}}',
     '{"version_manifiesto": 1, "ficheros": {"tests/test_a.py": {"categoria": "arnes_puro"}}}'],
)
def test_f080_r14_manifiesto_ilegible(tmp_path: Path, contenido: str) -> None:
    (tmp_path / "harness").mkdir()
    (tmp_path / RUTA_MANIFIESTO).write_text(contenido, encoding="utf-8")

    motivo = leer_manifiesto(tmp_path)
    assert isinstance(motivo, str) and motivo.startswith(MOTIVO_ILEGIBLE.split("{")[0])
    assert calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False).excluidos == ()


@pytest.mark.parametrize("version", [2, 0, "1", True, None])
def test_f080_r14_version_desconocida_no_se_adivina(tmp_path: Path, version: object) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"}, version=version)

    motivo = leer_manifiesto(tmp_path)
    assert motivo == MOTIVO_VERSION.format(version=repr(version))
    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)
    assert exclusion.excluidos == () and exclusion.motivo == motivo


def test_f080_r14_el_manifiesto_con_bom_se_lee(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})
    ruta = tmp_path / RUTA_MANIFIESTO
    ruta.write_bytes(b"\xef\xbb\xbf" + ruta.read_bytes())

    leido = leer_manifiesto(tmp_path)
    assert isinstance(leido, Manifiesto)
    assert leido.version_arnes == "1.11.0"
    assert leido.ficheros["tests/test_a.py"][0] == "arnes_puro"
    assert VERSION_MANIFIESTO == 1


def test_f080_r14_el_manifiesto_leido_no_se_puede_reasignar(tmp_path: Path) -> None:
    """Superviviente de T10 (`frozen=True` -> `False`): se lee una vez y se
    comparte entre serie, workers e informe; nadie puede cambiárselo."""
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})
    leido = leer_manifiesto(tmp_path)
    assert isinstance(leido, Manifiesto)

    with pytest.raises(dataclasses.FrozenInstanceError):
        leido.version_arnes = "otra"  # type: ignore[misc]


# --- R7 · las cuatro condiciones ----------------------------------------------


def test_f080_r7_test_del_arnes_igual_al_manifiesto_se_excluye(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/b_test.py", TEST_DEL_ARNES, crlf=True)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro", "tests/b_test.py": "arnes_puro"},
                textos={"tests/b_test.py": TEST_DEL_ARNES})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ("tests/b_test.py", "tests/test_a.py"), "CRLF no es contenido"
    assert exclusion.motivo is None
    assert exclusion.version_arnes == "1.11.0"
    assert exclusion.no_excluidos == {}


def test_f080_r7_a_fuera_de_tests_o_con_otro_nombre_no_se_excluye(tmp_path: Path) -> None:
    _escribir(tmp_path, "otros/test_a.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/ayuda.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"otros/test_a.py": "arnes_puro", "tests/ayuda.py": "arnes_puro",
                           "tests/test_a.py": "arnes_puro"})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ("tests/test_a.py",)
    assert exclusion.no_excluidos == {"tests/ayuda.py": NO_EXCLUIDO_NO_ES_TEST}


def test_f080_r7_b_un_test_que_no_esta_en_el_manifiesto_no_se_excluye(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/test_propio.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})

    assert calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False).excluidos == (
        "tests/test_a.py",
    )


def test_f080_r7_d_un_test_que_importa_el_alcance_no_se_excluye(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/test_importa.py", "import pkg.mod\n\n\ndef test_x():\n    pass\n")
    _escribir(tmp_path, "tests/test_desde.py",
              "from facturas.dominio import x\n\n\ndef test_x():\n    pass\n")
    _manifiesto(tmp_path, {r: "arnes_puro" for r in
                           ("tests/test_a.py", "tests/test_importa.py", "tests/test_desde.py")})

    exclusion = calcular_exclusion(
        tmp_path, ["pkg/mod.py", "facturas/dominio/x.py"], apagada=False
    )

    assert exclusion.excluidos == ("tests/test_a.py",)
    assert exclusion.no_excluidos == {
        "tests/test_importa.py": NO_EXCLUIDO_IMPORTA.format(modulo="pkg"),
        "tests/test_desde.py": NO_EXCLUIDO_IMPORTA.format(modulo="facturas"),
    }


def test_f080_r7_d_la_guarda_es_por_ast_y_no_por_texto(tmp_path: Path) -> None:
    texto = ('"""Habla de pkg y de import pkg en un docstring."""\n'
             "# import pkg\nTEXTO = 'from pkg import mod'\n\n\ndef test_x():\n    pass\n")
    _escribir(tmp_path, "tests/test_a.py", texto)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})

    assert calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False).excluidos == (
        "tests/test_a.py",
    )


def test_f080_r7_d_importacion_dentro_de_una_funcion_tambien_cuenta(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", "def test_x():\n    import main\n")
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})

    exclusion = calcular_exclusion(tmp_path, ["main.py"], apagada=False)
    assert exclusion.excluidos == ()
    assert exclusion.no_excluidos == {"tests/test_a.py": NO_EXCLUIDO_IMPORTA.format(modulo="main")}


def test_f080_r7_modulos_importados_de_primer_nivel() -> None:
    fuente = (
        "import os, a.b.c\nfrom d.e import f\nfrom . import g\nfrom .h import i\n"
        "import j as k\n\ndef t():\n    from l import m\n"
    )
    assert modulos_importados(fuente) == {"os", "a", "d", "j", "l"}


@pytest.mark.parametrize(
    ("fichero", "modulo"),
    [("facturas/domain/x.py", "facturas"), ("main.py", "main"), ("pkg/mod.py", "pkg")],
)
def test_f080_r7_modulo_de_primer_nivel(fichero: str, modulo: str) -> None:
    assert modulo_de_primer_nivel(fichero) == modulo


@pytest.mark.parametrize(
    ("ruta", "es"),
    [("tests/test_a.py", True), ("tests/a_test.py", True), ("tests/sub/test_b.py", True),
     ("tests/conftest.py", False), ("tests/__init__.py", False), ("tests/ayuda.py", False),
     ("test_a.py", False), ("otros/tests/test_a.py", False), ("tests/test_a.json", False)],
)
def test_f080_r7_a_es_modulo_de_tests(ruta: str, es: bool) -> None:
    assert es_modulo_de_tests(ruta) is es


# --- R8 · conftest e __init__ nunca ---------------------------------------------


def test_f080_r8_conftest_e_init_no_se_excluyen_aunque_esten(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/conftest.py", "import pytest\n")
    _escribir(tmp_path, "tests/__init__.py", "")
    _escribir(tmp_path, "tests/datos.json", "{}")
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {r: "arnes_puro" for r in
                           ("tests/conftest.py", "tests/__init__.py", "tests/datos.json",
                            "tests/test_a.py")})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ("tests/test_a.py",)
    assert exclusion.no_excluidos == {
        "tests/conftest.py": NO_EXCLUIDO_NO_ES_TEST,
        "tests/__init__.py": NO_EXCLUIDO_NO_ES_TEST,
    }, "lo que no es .py ni se lista"


# --- R9 · el homónimo y la copia retocada ---------------------------------------


def test_f080_r9_homonimo_propio_no_se_excluye_y_se_cuenta(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", "def test_propio():\n    assert 1\n")
    _escribir(tmp_path, "tests/test_b.py", TEST_DEL_ARNES + "\n# retocado\n")
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro", "tests/test_b.py": "arnes_puro"},
                textos={"tests/test_a.py": TEST_DEL_ARNES, "tests/test_b.py": TEST_DEL_ARNES})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ()
    assert exclusion.no_excluidos == {
        "tests/test_a.py": NO_EXCLUIDO_CONTENIDO,
        "tests/test_b.py": NO_EXCLUIDO_CONTENIDO,
    }
    assert exclusion.motivo == MOTIVO_NINGUNO


def test_f080_r9_el_motivo_de_contenido_es_el_de_la_spec() -> None:
    assert NO_EXCLUIDO_CONTENIDO == "contenido distinto del manifiesto"
    assert NO_EXCLUIDO_IMPORTA.format(modulo="pkg") == "importa `pkg` del alcance"


def test_f080_r9_un_test_del_manifiesto_borrado_o_roto(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_roto.py", "def test_x(:\n")
    _manifiesto(tmp_path, {"tests/test_roto.py": "arnes_puro",
                           "tests/test_borrado.py": "arnes_puro"},
                textos={"tests/test_borrado.py": TEST_DEL_ARNES})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ()
    assert exclusion.no_excluidos["tests/test_borrado.py"] == NO_EXCLUIDO_AUSENTE
    assert exclusion.no_excluidos["tests/test_roto.py"].startswith(
        NO_EXCLUIDO_ILEGIBLE.split("{")[0]
    )


def test_f080_r9_un_test_que_no_se_puede_leer_no_aborta(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O4 del review: un `OSError` al leerlo (permisos, bloqueo) no tumba la
    campaña; el test queda sin excluir, con el motivo, y los demás siguen."""
    _escribir(tmp_path, "tests/test_bloqueado.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/test_bueno.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_bloqueado.py": "arnes_puro",
                           "tests/test_bueno.py": "arnes_puro"})
    leer = Path.read_bytes

    def _read_bytes(ruta: Path) -> bytes:
        if ruta.name == "test_bloqueado.py":
            raise PermissionError(13, "Permiso denegado", str(ruta))
        return leer(ruta)

    monkeypatch.setattr(Path, "read_bytes", _read_bytes)

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=False)

    assert exclusion.excluidos == ("tests/test_bueno.py",)
    motivo = exclusion.no_excluidos["tests/test_bloqueado.py"]
    assert motivo.startswith(NO_EXCLUIDO_ILEGIBLE.split("{")[0])
    assert "Permiso denegado" in motivo


# --- R11 y R15 · cuándo no se excluye nada -----------------------------------------


@pytest.mark.parametrize(
    "mutado", ["harness/mutacion.py", "arnes-base/harness/mutacion.py", "tests/ayuda.py"]
)
def test_f080_r11_mutar_el_arnes_apaga_la_exclusion(tmp_path: Path, mutado: str) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _escribir(tmp_path, "tests/ayuda.py", "X = 1\n")
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro", "tests/ayuda.py": "arnes_puro"})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py", mutado], apagada=False)

    assert exclusion.excluidos == ()
    assert exclusion.motivo == MOTIVO_TOCA_EL_ARNES.format(fichero=mutado)


def test_f080_r11_un_directorio_que_empieza_por_harness_no_es_el_arnes(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})

    exclusion = calcular_exclusion(tmp_path, ["harness_propio/x.py"], apagada=False)
    assert exclusion.excluidos == ("tests/test_a.py",)


def test_f080_r15_apagada_no_excluye_nada_ni_lee_el_manifiesto(tmp_path: Path) -> None:
    _escribir(tmp_path, "tests/test_a.py", TEST_DEL_ARNES)
    _manifiesto(tmp_path, {"tests/test_a.py": "arnes_puro"})

    exclusion = calcular_exclusion(tmp_path, ["pkg/mod.py"], apagada=True)

    assert exclusion == Exclusion(excluidos=(), no_excluidos={}, motivo=MOTIVO_APAGADA,
                                  version_arnes=None)
    assert exclusion.apagada


def test_f080_argumentos_ignore() -> None:
    assert argumentos_ignore(()) == ()
    assert argumentos_ignore(("tests/test_a.py", "tests/test_b.py")) == (
        "--ignore=tests/test_a.py", "--ignore=tests/test_b.py",
    )


# --- R6 y R23 · el manifiesto no es del payload --------------------------------------


def test_f080_r6_la_ruta_del_manifiesto() -> None:
    assert RUTA_MANIFIESTO.as_posix() == "harness/ARNES_MANIFIESTO.json"


# En un proyecto, PAYLOAD es su raíz y allí el instalador SÍ escribe el
# manifiesto (R3): esta comprobación solo vale en el taller.
@es_el_taller
def test_f080_r6_el_payload_no_lleva_manifiesto() -> None:
    assert not (PAYLOAD / RUTA_MANIFIESTO).exists()


@es_el_taller
def test_f080_r23_la_politica_no_clasifica_el_manifiesto() -> None:
    texto = POLITICA.read_text(encoding="utf-8")
    assert "ARNES_MANIFIESTO" not in texto
    assert json.loads(texto)["version_politica"] == 1
