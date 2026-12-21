# tests/test_f013_campania.py
"""F-013 · pasada de campaña: tests que matan supervivientes de la mutación.

Cada `test_f013_mN` cierra un superviviente de `progress/mutacion_F-013.md`:
una línea de `harness/consumo.py` que ningún test comprobaba de verdad.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from harness import consumo

PRECIOS_A = {"entrada": 5, "escritura_cache_5m": 6.25, "escritura_cache_1h": 10,
             "lectura_cache": 0.5, "salida": 25}


def _consumo_json(raiz: Path, modelos: dict) -> None:
    ruta = raiz / "harness" / "consumo.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"moneda": "USD", "fecha_precios": "2026-12-06",
                                "fuente": "https://ejemplo.invalid/precios",
                                "modelos": modelos}), encoding="utf-8")


def _peticion(rol: str, *, entrada: int = 0, e1h: int = 0, lectura: int = 0,
              sesion: str = "s") -> consumo.Peticion:
    return consumo.Peticion(sesion=sesion, rol=rol, feature="F-001", modelo="modelo-a",
                            fecha=date(2026, 12, 1), entrada=entrada, escritura_5m=0,
                            escritura_1h=e1h, lectura=lectura, salida=0, estandar=True)


def test_f013_m1_un_umbral_de_contexto_largo_de_un_token_es_valido(tmp_path: Path) -> None:
    """`consumo.py:310`: el umbral es «un entero > 0»; 1 es el menor válido."""
    largo = {"umbral_tokens": 1, **PRECIOS_A}
    _consumo_json(tmp_path, {"modelo-a": {**PRECIOS_A, "contexto_largo": largo}})

    precios = consumo.cargar_precios(tmp_path)

    assert precios is not None
    assert precios.modelos["modelo-a"]["contexto_largo"]["umbral_tokens"] == 1


def test_f013_m2_la_escritura_de_cache_a_1h_cuenta_en_los_tokens_y_en_el_orden() -> None:
    """`consumo.py:392`: sin precios, las filas se ordenan por tokens, y la
    escritura de caché a 1 h suma (ningún test fijaba un total con ella)."""
    peticiones = [_peticion("lector", lectura=10), _peticion("escritor", e1h=1000)]

    filas = consumo.agregar(peticiones, None, lambda p: p.rol)

    assert [(f.clave, f.tokens) for f in filas] == [("escritor", 1000), ("lector", 10)]


def _texto_con_precios() -> list[str]:
    precios = consumo.Precios(moneda="USD", fecha="2026-12-06",
                              fuente="https://ejemplo.invalid/precios",
                              modelos={"modelo-a": PRECIOS_A})
    peticiones = [_peticion("implementer", entrada=3_000_000, sesion="s1"),
                  _peticion("reviewer", entrada=1_000_000, sesion="s2")]
    datos = consumo.informe(peticiones, precios, list(consumo.TABLAS), consumo.Avisos())
    return consumo.formatear_texto(datos).splitlines()


def test_f013_m3_el_porcentaje_del_coste_sale_en_el_texto() -> None:
    """`consumo.py:486`: la columna «% coste» (R16) se calcula sobre el total;
    ningún test leía su valor en la salida de texto."""
    lineas = _texto_con_precios()

    assert next(l for l in lineas if l.startswith("TOTAL")).endswith("100 %")
    rol = lineas[lineas.index("POR ROL") + 1:lineas.index("POR FEATURE")]
    assert [(l.split()[0], l[-4:]) for l in rol] == [("implementer", "75 %"),
                                                       ("reviewer", "25 %")]


def test_f013_m4_las_filas_de_la_tabla_quedan_alineadas_con_la_cabecera() -> None:
    """`consumo.py:490` y `:523`: R16 no fija anchos, pero la tabla es la salida
    legible; cabecera, TOTAL y filas tienen que medir lo mismo para que cada
    cifra caiga bajo su columna. No se congela ningún ancho concreto."""
    lineas = _texto_con_precios()
    titulos = set(consumo._TITULOS.values())
    tabla = [l for l in lineas[1:] if l not in titulos and not l.startswith("[AVISO]")]

    assert len(tabla) > 2
    assert {len(l) for l in tabla} == {len(tabla[0])}
