# tests/test_f081_sorteo.py
"""F-081 · R3–R7: sorteo estable por huella.

Con el sorteo `huella`, la prioridad de cada candidato depende solo de la
semilla y de su huella (fichero, operador, texto de la línea, columna relativa
a la sangría y ordinal), nunca del número de línea ni del orden de la lista:
insertar líneas por encima o dar de alta y de baja otros mutantes no cambia la
elección del resto. El sorteo de antes (`rng`) sigue disponible, intacto, para
reconstruir la muestra de un estado que lo declara.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import replace
from pathlib import Path

from harness import mutacion, mutacion_paralela
from harness.alcance import Alcance
from harness.mutacion import Mutante, clave_de_orden, generar_mutantes, seleccionar
from harness.rigor import ReglaMuestreo

FICHERO = "app/juguete.py"
SEMILLA = 20261030
REGLA = ReglaMuestreo(por_linea=True, fraccion=0.6, suelo=5, techo=300, origen="nivel")
FIJA = ReglaMuestreo(por_linea=True, fraccion=None, suelo=None, techo=8, origen="nivel")


def _fuente(lineas: int = 30, cabecera: int = 0) -> str:
    cuerpo = [f"# {FICHERO}"] + [f"# relleno {i}" for i in range(cabecera)]
    for i in range(1, lineas + 1):
        cuerpo.append(f"v{i} = ({i} + 2 - 3) * 4 if {i} == 2 or {i} < 5 else 0")
    return "\n".join(cuerpo) + "\n"


def _generados(lineas: int = 30, cabecera: int = 0) -> list[Mutante]:
    texto = _fuente(lineas, cabecera)
    return generar_mutantes(texto, set(range(1, len(texto.split("\n")) + 1)), FICHERO)


def _por_huella(mutantes: list[Mutante]) -> set[str]:
    return {m.huella for m in mutantes}


# --- R3: la huella ----------------------------------------------------------


def test_f081_r3_cada_mutante_generado_lleva_huella_sha256() -> None:
    mutantes = _generados()

    assert mutantes and all(len(m.huella) == 64 for m in mutantes)
    int(mutantes[0].huella, 16)
    assert len(_por_huella(mutantes)) == len(mutantes)


def test_f081_r3_la_huella_no_depende_del_numero_de_linea() -> None:
    antes = _generados()
    despues = _generados(cabecera=7)

    assert [m.linea + 7 for m in antes] == [m.linea for m in despues]
    assert [m.huella for m in antes] == [m.huella for m in despues]


def test_f081_r3_la_columna_cuenta_desde_la_sangria() -> None:
    plano = generar_mutantes("x = a + b\n", {1}, FICHERO)
    sangrado = generar_mutantes("if True:\n    x = a + b\n", {2}, FICHERO)
    suma = [m for m in sangrado if m.operador == plano[0].operador]

    assert suma[0].col == plano[0].col + 4
    assert suma[0].huella == plano[0].huella


def test_f081_r3_lineas_repetidas_se_distinguen_por_ordinal() -> None:
    texto = "x = a + b\ny = 1\nx = a + b\n"
    mutantes = [m for m in generar_mutantes(texto, {1, 2, 3}, FICHERO) if "+" in m.original]
    primero, segundo = (m for m in mutantes if m.linea in (1, 3))

    assert primero.huella != segundo.huella
    desplazado = generar_mutantes("z = 0\n" + texto, {2, 3, 4}, FICHERO)
    assert {m.huella for m in desplazado if m.linea in (2, 4)} == {primero.huella, segundo.huella}


def test_f081_r3_huella_de_cambia_con_cada_dato() -> None:
    base = ("a.py", "x = 1", 4, "entero", "x = 1", "x = 2", 0)
    referencia = mutacion.huella_de(*base)

    assert referencia == mutacion.huella_de(*base)
    assert mutacion.huella_de("a.py", "  x = 1  ", 4, "entero", "x = 1", "x = 2", 0) == referencia
    for indice, otro in enumerate(("b.py", "x = 3", 5, "otro", "x = 9", "x = 8", 1)):
        cambiado = list(base)
        cambiado[indice] = otro
        assert mutacion.huella_de(*cambiado) != referencia, indice


def test_f081_r3_la_huella_no_entra_en_la_igualdad() -> None:
    m = _generados()[0]
    otro = replace(m, huella="0" * 64)

    assert otro == m and hash(otro) == hash(m)
    assert Mutante("a.py", 1, 0, "x", "y", "op") == Mutante("a.py", 1, 0, "x", "y", "op", huella="z")


# --- R4: prioridad y selección -----------------------------------------------


def test_f081_r4_prioridad_son_los_ocho_primeros_bytes_de_sha256() -> None:
    esperado = int.from_bytes(hashlib.sha256(b"sal:huella").digest()[:8], "big")

    assert mutacion.prioridad("sal", "huella") == esperado


def test_f081_r4_el_resultado_no_depende_del_orden_de_entrada() -> None:
    mutantes = _generados()
    barajados = list(mutantes)
    random.Random(7).shuffle(barajados)

    elegidos, candidatos, tope = seleccionar(mutantes, REGLA, SEMILLA)

    assert seleccionar(barajados, REGLA, SEMILLA) == (elegidos, candidatos, tope)
    assert elegidos == sorted(elegidos, key=clave_de_orden)
    assert len(elegidos) == tope == 18 and candidatos == 30


def test_f081_r4_uno_por_linea_es_el_de_menor_prioridad() -> None:
    mutantes = _generados()
    sal = str(SEMILLA)
    sin_tope = ReglaMuestreo(por_linea=True, fraccion=None, suelo=None, techo=None,
                             origen="nivel")

    elegidos, candidatos, _ = seleccionar(mutantes, sin_tope, SEMILLA)

    assert candidatos == 30
    for elegido in elegidos:
        de_su_linea = [m for m in mutantes if m.linea == elegido.linea]
        assert elegido == min(de_su_linea, key=lambda m: mutacion.prioridad(sal, m.huella))


def test_f081_r4_con_tope_se_quedan_los_de_menor_prioridad() -> None:
    mutantes = _generados()
    sal = str(SEMILLA)
    sin_tope = ReglaMuestreo(por_linea=True, fraccion=None, suelo=None, techo=None,
                             origen="nivel")
    todos, _, _ = seleccionar(mutantes, sin_tope, SEMILLA)

    elegidos, _, tope = seleccionar(mutantes, FIJA, SEMILLA)

    esperados = sorted(todos, key=lambda m: mutacion.prioridad(sal, m.huella))[:tope]
    assert elegidos == sorted(esperados, key=clave_de_orden)


# --- R5: estabilidad -----------------------------------------------------------


def _desplazados(antes: list[Mutante], despues: list[Mutante], regla: ReglaMuestreo) -> int:
    elegidos_antes = _por_huella(seleccionar(antes, regla, SEMILLA)[0])
    elegidos_despues = _por_huella(seleccionar(despues, regla, SEMILLA)[0])
    siguen = elegidos_antes & _por_huella(despues)
    return len(siguen - elegidos_despues)


def test_f081_r5_insertar_lineas_por_encima_no_cambia_la_eleccion() -> None:
    antes = seleccionar(_generados(), REGLA, SEMILLA)[0]
    despues = seleccionar(_generados(cabecera=11), REGLA, SEMILLA)[0]

    assert [m.huella for m in antes] == [m.huella for m in despues]


def test_f081_r5_las_altas_desplazan_como_mucho_tantas_como_altas() -> None:
    antes = _generados(30)
    despues = _generados(34)                     # 4 líneas nuevas al final
    altas = len({(m.linea) for m in despues} - {m.linea for m in antes})

    assert altas == 4
    assert _desplazados(antes, despues, FIJA) <= altas


def test_f081_r5_las_bajas_no_cambian_la_eleccion_del_resto() -> None:
    antes = _generados(30)
    elegidos = seleccionar(antes, FIJA, SEMILLA)[0]
    baja = elegidos[0]
    despues = [m for m in antes if m.linea != baja.linea]

    nuevos = seleccionar(despues, FIJA, SEMILLA)[0]

    assert _por_huella(elegidos) - {baja.huella} <= _por_huella(nuevos)


def test_f081_r5_con_tope_menor_salen_como_mucho_lo_que_baja() -> None:
    mutantes = _generados(30)
    menor = replace(FIJA, techo=5)

    assert _desplazados(mutantes, mutantes, menor) == 0
    elegidos_8 = _por_huella(seleccionar(mutantes, FIJA, SEMILLA)[0])
    elegidos_5 = _por_huella(seleccionar(mutantes, menor, SEMILLA)[0])
    assert elegidos_5 <= elegidos_8 and len(elegidos_8 - elegidos_5) == 8 - 5


# --- R6: por defecto `huella`; `rng` intacto -----------------------------------


def _rng_de_antes(mutantes: list[Mutante], regla: ReglaMuestreo, semilla: int):
    """El sorteo de F-058 tal cual, escrito aquí para fijarlo."""
    rng = random.Random(semilla)
    grupos: dict[tuple[str, int], list[Mutante]] = {}
    for m in mutantes:
        grupos.setdefault((m.fichero, m.linea), []).append(m)
    candidatos = [rng.choice(g) for g in grupos.values()] if regla.por_linea else list(mutantes)
    limite = regla.tope(len(candidatos))
    if limite is None or len(candidatos) <= limite:
        return (candidatos, len(candidatos), limite)
    return (sorted(rng.sample(candidatos, limite), key=clave_de_orden), len(candidatos), limite)


def test_f081_r6_el_sorteo_por_defecto_es_huella() -> None:
    mutantes = _generados()

    assert mutacion.SORTEO_HUELLA == "huella" and mutacion.SORTEO_RNG == "rng"
    assert seleccionar(mutantes, REGLA, SEMILLA) == seleccionar(
        mutantes, REGLA, SEMILLA, sorteo=mutacion.SORTEO_HUELLA
    )
    assert seleccionar(mutantes, REGLA, SEMILLA) != _rng_de_antes(mutantes, REGLA, SEMILLA)


def test_f081_r6_rng_reproduce_el_sorteo_de_antes() -> None:
    mutantes = _generados()

    assert seleccionar(mutantes, REGLA, SEMILLA, sorteo="rng") == _rng_de_antes(
        mutantes, REGLA, SEMILLA
    )


def test_f081_r6_serie_y_paralelo_eligen_lo_mismo(tmp_path: Path) -> None:
    (tmp_path / "app").mkdir()
    (tmp_path / FICHERO).write_text(_fuente(), encoding="utf-8", newline="")
    texto = _fuente()
    alcance = Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                      lineas={FICHERO: set(range(1, len(texto.split("\n")) + 1))})

    elegidos, generados, candidatos, tope = mutacion_paralela.generar_y_seleccionar(
        alcance, str(tmp_path), REGLA, SEMILLA
    )

    assert (elegidos, candidatos, tope) == seleccionar(_generados(), REGLA, SEMILLA)
    assert generados == len(_generados())


class _Juez:
    """Doble mínimo: base verde y todo muere."""

    def identidad(self) -> tuple[str, str]:
        return ("juez", "juez")

    def linea_base(self, timeout_s: int) -> mutacion.ResultadoSuite:
        return mutacion.ResultadoSuite(codigo=mutacion.PYTEST_OK)

    def ejecutar(self, timeout_s: int) -> str:
        return mutacion.MUERTO


def test_f081_r6_la_campania_en_serie_sortea_por_huella(tmp_path: Path) -> None:
    (tmp_path / "app").mkdir()
    (tmp_path / FICHERO).write_text(_fuente(), encoding="utf-8", newline="")
    texto = _fuente()
    alcance = Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                      lineas={FICHERO: set(range(1, len(texto.split("\n")) + 1))})

    informe = mutacion.ejecutar_campania(alcance, _Juez(), raiz=str(tmp_path), semilla=SEMILLA,
                                         regla=REGLA, comprobar_arbol=False)

    assert informe.mutantes_evaluados == seleccionar(_generados(), REGLA, SEMILLA)[0]
    assert informe.sorteo == mutacion.SORTEO_HUELLA


def test_f081_r6_sin_regla_el_muestreo_de_siempre_no_cambia(tmp_path: Path) -> None:
    (tmp_path / "app").mkdir()
    (tmp_path / FICHERO).write_text(_fuente(), encoding="utf-8", newline="")
    texto = _fuente()
    alcance = Alcance(feature="F-981", origen="ficheros", ref_diff=("", ""),
                      lineas={FICHERO: set(range(1, len(texto.split("\n")) + 1))})
    generados = _generados()

    informe = mutacion.ejecutar_campania(alcance, _Juez(), raiz=str(tmp_path), semilla=SEMILLA,
                                         max_mutantes=6, comprobar_arbol=False)

    esperados = sorted(random.Random(SEMILLA).sample(generados, 6), key=clave_de_orden)
    assert informe.mutantes_evaluados == esperados


# --- R7: sin semilla, sal aleatoria ----------------------------------------------


def test_f081_r7_sin_semilla_la_muestra_no_es_reproducible(monkeypatch) -> None:
    mutantes = _generados(200)
    sales = iter(["sal-a", "sal-b"])
    pedidas: list[int] = []

    def token_hex(n: int) -> str:
        pedidas.append(n)
        return next(sales)

    monkeypatch.setattr(mutacion.secrets, "token_hex", token_hex)

    primera = seleccionar(mutantes, FIJA, None)[0]
    segunda = seleccionar(mutantes, FIJA, None)[0]

    assert pedidas == [8, 8]
    assert primera != segunda
    por_linea: dict[int, Mutante] = {}
    for m in mutantes:
        actual = por_linea.get(m.linea)
        if actual is None or mutacion.prioridad("sal-a", m.huella) < mutacion.prioridad(
            "sal-a", actual.huella
        ):
            por_linea[m.linea] = m
    sal_a = sorted(por_linea.values(), key=lambda m: mutacion.prioridad("sal-a", m.huella))
    assert primera == sorted(sal_a[:8], key=clave_de_orden)
