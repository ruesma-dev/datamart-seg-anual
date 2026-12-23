# tests/test_f013_precios.py
"""F-013 · R10–R15: los precios son configuración, no código.

R10–R14 trabajan con un `consumo.json` de prueba en `tmp_path` (`cargar_precios`
acepta la raíz). R15 lee el `consumo.json`, el `settings.json` y el frontmatter
de los agentes reales del payload.
"""

from __future__ import annotations

import ast
import json
import re
from datetime import date
from pathlib import Path

import pytest

from harness import consumo

RAIZ = Path(__file__).resolve().parents[1]

PRECIOS_A = {"entrada": 5, "escritura_cache_5m": 6.25, "escritura_cache_1h": 10,
             "lectura_cache": 0.5, "salida": 25}


def _consumo_json(raiz: Path, modelos: dict, nombre: str = "consumo.json", **extra) -> Path:
    datos = {"moneda": "USD", "fecha_precios": "2026-12-06",
             "fuente": "https://ejemplo.invalid/precios", "modelos": modelos, **extra}
    ruta = raiz / "harness" / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


def _peticion(modelo: str = "modelo-a", *, entrada: int = 1_000_000, e5: int = 1_000_000,
              e1h: int = 1_000_000, lectura: int = 1_000_000, salida: int = 1_000_000,
              rol: str = "principal", estandar: bool = True) -> consumo.Peticion:
    return consumo.Peticion(sesion="s", rol=rol, feature="F-001", modelo=modelo,
                            fecha=date(2026, 12, 1), entrada=entrada, escritura_5m=e5,
                            escritura_1h=e1h, lectura=lectura, salida=salida,
                            estandar=estandar)


# --- R10: el coste sale de consumo.json, y el código no sabe de precios ----------


def test_f013_r10_el_coste_sale_del_fichero_de_precios(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": PRECIOS_A})

    precios = consumo.cargar_precios(tmp_path)

    assert (precios.moneda, precios.fecha, precios.local) == ("USD", "2026-12-06", False)
    assert precios.fuente == "https://ejemplo.invalid/precios"
    assert consumo.coste(_peticion(), precios) == pytest.approx(5 + 6.25 + 10 + 0.5 + 25)
    assert consumo.coste(_peticion(entrada=2_000_000, e5=0, e1h=0, lectura=0, salida=0),
                         precios) == pytest.approx(10)


def test_f013_r10_cambiar_un_precio_cambia_el_coste_sin_tocar_el_codigo(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": {**PRECIOS_A, "salida": 75}})

    precios = consumo.cargar_precios(tmp_path)

    assert consumo.coste(_peticion(), precios) == pytest.approx(5 + 6.25 + 10 + 0.5 + 75)


def test_f013_r10_consumo_py_no_contiene_ids_de_modelo_ni_precios() -> None:
    arbol = ast.parse((RAIZ / "harness" / "consumo.py").read_text(encoding="utf-8"))
    constantes = [n.value for n in ast.walk(arbol) if isinstance(n, ast.Constant)]

    assert not [c for c in constantes if isinstance(c, float)]
    assert not [c for c in constantes if isinstance(c, str)
                and re.search(r"claude-|opus|sonnet|haiku", c, re.IGNORECASE)]


# --- R11: consumo.local.json pisa modelo a modelo ----------------------------------


def test_f013_r11_el_local_pisa_modelo_a_modelo_y_la_cabecera(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": PRECIOS_A, "modelo-b": PRECIOS_A})
    local = {"fuente": "contrato propio", "fecha_precios": "2026-12-07",
             "modelos": {"modelo-a": {"salida": 1}, "modelo-c": PRECIOS_A}}
    (tmp_path / "harness" / "consumo.local.json").write_text(json.dumps(local), "utf-8")

    precios = consumo.cargar_precios(tmp_path)

    assert precios.local is True
    assert (precios.moneda, precios.fecha, precios.fuente) == (
        "USD", "2026-12-07", "contrato propio")
    assert precios.modelos["modelo-a"]["salida"] == 1
    assert precios.modelos["modelo-a"]["entrada"] == 5
    assert precios.modelos["modelo-b"] == PRECIOS_A
    assert "modelo-c" in precios.modelos


# --- R12: tramo de contexto largo ---------------------------------------------------


@pytest.mark.parametrize("lectura, esperado", [
    (199_000, 199_000 * 0.5 / 1e6 + 1000 * 5 / 1e6),          # 200.000 justos: no supera
    (199_001, 199_001 * 1.0 / 1e6 + 1000 * 10 / 1e6),         # supera: todo a precio largo
])
def test_f013_r12_por_encima_del_umbral_se_valora_entera_a_precio_largo(
        tmp_path: Path, lectura: int, esperado: float) -> None:
    largo = {"umbral_tokens": 200_000, "entrada": 10, "escritura_cache_5m": 12.5,
             "escritura_cache_1h": 20, "lectura_cache": 1, "salida": 37.5}
    _consumo_json(tmp_path, {"modelo-a": {**PRECIOS_A, "contexto_largo": largo}})

    precios = consumo.cargar_precios(tmp_path)
    peticion = _peticion(entrada=1000, e5=0, e1h=0, lectura=lectura, salida=0)

    assert consumo.coste(peticion, precios) == pytest.approx(esperado)


# --- R13: lo que no tiene precio no se inventa ---------------------------------------


def test_f013_r13_modelo_sin_precio_da_tokens_y_total_parcial(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": PRECIOS_A})
    precios = consumo.cargar_precios(tmp_path)
    peticiones = [_peticion("modelo-a"), _peticion("modelo-x"), _peticion("modelo-x")]

    por_modelo = {f.clave: f for f in consumo.agregar(peticiones, precios, lambda p: p.modelo)}
    (total,) = consumo.agregar(peticiones, precios, lambda p: "total")

    assert consumo.coste(_peticion("modelo-x"), precios) is None
    assert por_modelo["modelo-x"].coste is None
    assert por_modelo["modelo-x"].peticiones == 2
    assert por_modelo["modelo-x"].salida == 2_000_000
    assert por_modelo["modelo-a"].coste == pytest.approx(46.75)
    assert total.coste == pytest.approx(46.75) and total.coste_parcial is True
    assert por_modelo["modelo-a"].coste_parcial is False


def test_f013_r13_agregar_ordena_por_coste_y_suma_las_cantidades(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": PRECIOS_A})
    precios = consumo.cargar_precios(tmp_path)
    peticiones = [_peticion(rol="reviewer", salida=10), _peticion(rol="implementer"),
                  _peticion(rol="implementer")]

    filas = consumo.agregar(peticiones, precios, lambda p: p.rol)

    assert [f.clave for f in filas] == ["implementer", "reviewer"]
    assert filas[0].escritura_cache_1h == 2_000_000 and filas[0].lectura_cache == 2_000_000
    assert [f.clave for f in consumo.agregar(peticiones, None, lambda p: p.rol)] == [
        "implementer", "reviewer"]
    assert all(f.coste is None for f in consumo.agregar(peticiones, None, lambda p: p.rol))


def test_f013_r13_speed_no_estandar_se_valora_a_precio_estandar_y_avisa(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": PRECIOS_A})
    linea = {"type": "assistant", "requestId": "r", "timestamp": "2026-12-01T10:00:00Z",
             "message": {"id": "m", "model": "modelo-a", "usage": {
                 "input_tokens": 1_000_000, "cache_creation_input_tokens": 0,
                 "cache_read_input_tokens": 0, "output_tokens": 0,
                 "cache_creation": {"ephemeral_5m_input_tokens": 0,
                                    "ephemeral_1h_input_tokens": 0},
                 "speed": "fast", "service_tier": "standard"}}}
    ruta = tmp_path / "s.jsonl"
    ruta.write_text(json.dumps(linea) + "\n", encoding="utf-8")
    avisos = consumo.Avisos()

    (peticion,) = consumo.leer_fichero(ruta, "s", "principal", set(), avisos)

    assert peticion.estandar is False
    assert consumo.coste(peticion, consumo.cargar_precios(tmp_path)) == pytest.approx(5)
    assert any(t.startswith("1 peticiones con speed o service_tier no estándar")
               for t in avisos.textos())


# --- R14: fichero ausente, roto o con un precio imposible ----------------------------


def test_f013_r14_sin_consumo_json_no_hay_precios(tmp_path: Path) -> None:
    assert consumo.cargar_precios(tmp_path) is None


@pytest.mark.parametrize("contenido, clave", [
    ("{no es json", "consumo.json"),
    ({"modelo-a": {**PRECIOS_A, "salida": -1}}, "modelos.modelo-a.salida"),
    ({"modelo-a": {**PRECIOS_A, "entrada": "5"}}, "modelos.modelo-a.entrada"),
    ({"modelo-a": {**PRECIOS_A, "entrada": True}}, "modelos.modelo-a.entrada"),
    ({"modelo-a": {k: v for k, v in PRECIOS_A.items() if k != "lectura_cache"}},
     "modelos.modelo-a.lectura_cache"),
    ({"modelo-a": {**PRECIOS_A, "contexto_largo": {"umbral_tokens": 0, **PRECIOS_A}}},
     "modelos.modelo-a.contexto_largo.umbral_tokens"),
])
def test_f013_r14_un_fichero_invalido_nombra_la_clave_culpable(
        tmp_path: Path, contenido: object, clave: str) -> None:
    ruta = _consumo_json(tmp_path, {})
    if isinstance(contenido, str):
        ruta.write_text(contenido, encoding="utf-8")
    else:
        _consumo_json(tmp_path, contenido)

    with pytest.raises(consumo.PreciosInvalidos, match=re.escape(clave)):
        consumo.cargar_precios(tmp_path)


def test_f013_r14_un_local_roto_tambien_nombra_su_fichero(tmp_path: Path) -> None:
    _consumo_json(tmp_path, {"modelo-a": PRECIOS_A})
    (tmp_path / "harness" / "consumo.local.json").write_text("[", encoding="utf-8")

    with pytest.raises(consumo.PreciosInvalidos, match=r"consumo\.local\.json"):
        consumo.cargar_precios(tmp_path)


def test_f013_o3_un_oserror_no_saca_la_ruta_por_el_error(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ruta = _consumo_json(tmp_path, {"modelo-a": PRECIOS_A})
    leer_original = Path.read_text

    def _denegado(self: Path, *args: object, **kwargs: object) -> str:
        if self == ruta:
            raise PermissionError(13, "Permission denied", str(ruta))
        return leer_original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", _denegado)

    with pytest.raises(consumo.PreciosInvalidos) as error:
        consumo.cargar_precios(tmp_path)

    mensaje = str(error.value)
    assert "Permission denied" in mensaje and "harness/consumo.json" in mensaje
    assert str(tmp_path) not in mensaje and tmp_path.name not in mensaje


# --- R15: el consumo.json publicado ---------------------------------------------------


def _modelos_que_fija_el_payload() -> set[str]:
    modelos = {json.loads((RAIZ / ".claude" / "settings.json").read_text("utf-8"))["model"]}
    for agente in (RAIZ / ".claude" / "agents").glob("*.md"):
        cabecera = agente.read_text(encoding="utf-8").split("---", 2)[1]
        casa = re.search(r"^model:\s*(\S+)\s*$", cabecera, re.MULTILINE)
        if casa:
            modelos.add(casa.group(1))
    return modelos


def test_f013_r15_el_consumo_json_publicado_trae_cada_modelo_del_payload() -> None:
    precios = consumo.cargar_precios(RAIZ)
    modelos = _modelos_que_fija_el_payload()

    assert precios is not None and modelos
    assert modelos <= set(precios.modelos), modelos - set(precios.modelos)
    assert precios.fuente.startswith("https://") and precios.fecha.strip()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", precios.fecha)
    assert precios.local is False
