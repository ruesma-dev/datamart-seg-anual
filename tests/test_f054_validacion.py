# tests/test_f054_validacion.py
"""
F-054 · Validación del glosario (R3-R9), con diccionarios sintéticos.

Lo que se valida es lo validable: que cada término diga lo mínimo, que su
`contraste` case con lo que trae al lado (discrepancias o notas), que cada
discrepancia atada a una feature caduque con ella, que cada `donde` apunte a un
objeto, una columna y un valor que existen y que el MCP puede leer, que dos
términos no compartan un nombre sin citarse, que la consulta de ejemplo cite
objetos fichados y que nada de lo publicado cite una regla que no se publica ni
un correo o un teléfono. La prosa de Negocio no se valida: es suya (R21 la ata a
`docs/referencia/09`).
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from etl_sigrid.domain.glosario import (
    CONTRASTES,
    DEFINICIONES,
    ESQUEMAS_FUERA_MCP,
    Discrepancia,
    Termino,
    Ubicacion,
    normalizar_nombre,
    objetos_citados,
    validar_glosario,
)
from tests.test_f006_formato import PASOS_NOCTURNOS, _columna, _dicc, _ficha

RAIZ = Path(__file__).resolve().parents[1]

FICHA_MART = _ficha(
    columnas=(
        _columna("obra_codigo"),
        _columna("categoria", valores=("CD", "CI", "CP", "OTRO")),
        _columna("tipo_master", valores=("ABC", "Planif Inicial")),
    )
)
FICHA_STG = _ficha(esquema="stg", objeto="presupuesto", columnas=(_columna("fase_num"),))
FICHA_RAW = _ficha(esquema="raw", objeto="obr", capa="origen", columnas=(_columna("cod"),))
FICHAS = {f.nombre: f for f in (FICHA_MART, FICHA_STG, FICHA_RAW)}
ESQUEMAS_MCP = frozenset({"mart", "stg"})
REGLAS = frozenset({"R-IMPORTE-MES"})


def _termino(id: str = "incurrido", **kwargs) -> Termino:
    """Término válido de referencia (`coincide`). Cada test cambia solo lo que prueba."""
    datos: dict = {
        "id": id,
        "numero": 13,
        "termino": "Incurrido / coste incurrido",
        "nombres": (id.replace("_", " "),),
        "significado": "Es el coste registrado e imputado a una unidad de coste.",
        "definicion": "negocio",
        "contraste": "coincide",
        "fuente": "Control de Costes, termino 13",
        "donde": (Ubicacion("mart.fact_seguimiento_mensual", columnas=("categoria",)),),
    }
    datos.update(kwargs)
    return Termino(**datos)


def _validar(*terminos: Termino, features=None, fichas=None) -> list:
    return validar_glosario(
        terminos,
        fichas=FICHAS if fichas is None else fichas,
        esquemas_mcp=ESQUEMAS_MCP,
        reglas_publicables=REGLAS,
        features=features,
    )


def _reglas(errores) -> set[str]:
    return {e.regla for e in errores}


def _del_termino(errores, id: str) -> list:
    return [e for e in errores if e.objeto == id]


DISCREPANCIA = Discrepancia(
    negocio="El incurrido no lleva los proporcionales.",
    datamart="importe_mes de CP los lleva.",
    resuelve="NEGOCIO",
)


def test_f054_un_termino_completo_no_produce_errores() -> None:
    assert _validar(_termino()) == []


def test_f054_los_vocabularios_son_los_del_diseno() -> None:
    assert CONTRASTES == ("coincide", "con_nota", "difiere", "sin_dato")
    assert DEFINICIONES == ("negocio", "pendiente_negocio")
    assert ESQUEMAS_FUERA_MCP == ("raw",)


def test_f054_los_esquemas_fuera_del_mcp_son_los_vetados_al_total() -> None:
    """La constante del dominio no puede divergir de la de los permisos."""
    from config.settings import DEFAULT_TOTAL_VETOED_SCHEMAS

    vetados = tuple(e.strip() for e in DEFAULT_TOTAL_VETOED_SCHEMAS.split(",") if e.strip())
    assert ESQUEMAS_FUERA_MCP == vetados


# ---------------------------------------------------------------------------
# R3 · Lo mínimo de un término y sus vocabularios
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("campo", ["termino", "significado", "fuente", "definicion", "contraste"])
def test_f054_r3_un_campo_obligatorio_vacio_falla_con_el_id(campo: str) -> None:
    errores = _validar(_termino(**{campo: "  "}))

    assert _del_termino(errores, "incurrido"), errores
    assert "R3" in {e.regla.split()[-1] for e in errores}


def test_f054_r3_sin_nombres_falla() -> None:
    errores = _validar(_termino(nombres=()))

    assert any(e.objeto == "incurrido" and "nombres" in e.detalle for e in errores)


@pytest.mark.parametrize(("campo", "valor"), [("definicion", "de_negocio"), ("contraste", "parecido")])
def test_f054_r3_un_valor_fuera_de_vocabulario_falla(campo: str, valor: str) -> None:
    errores = _validar(_termino(**{campo: valor}))

    assert any(e.objeto == "incurrido" and valor in e.detalle for e in errores), errores


def test_f054_r3_dos_terminos_con_el_mismo_numero_fallan() -> None:
    errores = _validar(_termino("uno", numero=4), _termino("dos", numero=4))

    assert any("4" in e.detalle and "numero" in e.detalle for e in errores), errores


def test_f054_r3_sin_numero_hace_falta_orden() -> None:
    assert _validar(_termino(numero=None, orden=42)) == []
    errores = _validar(_termino(numero=None))

    assert any(e.objeto == "incurrido" and "orden" in e.detalle for e in errores)


# ---------------------------------------------------------------------------
# R4 · El contraste casa con lo que lleva al lado
# ---------------------------------------------------------------------------


def test_f054_r4_difiere_sin_discrepancia_falla() -> None:
    errores = _validar(_termino(contraste="difiere"))

    assert any(e.objeto == "incurrido" and "discrepancia" in e.detalle for e in errores)


@pytest.mark.parametrize("campo", ["negocio", "datamart"])
def test_f054_r4_una_discrepancia_con_un_lado_vacio_falla(campo: str) -> None:
    discrepancia = replace(DISCREPANCIA, **{campo: ""})
    errores = _validar(_termino(contraste="difiere", discrepancias=(discrepancia,)))

    assert any(e.objeto == "incurrido" and campo in e.detalle for e in errores), errores


def test_f054_r4_difiere_con_su_discrepancia_valida() -> None:
    assert _validar(_termino(contraste="difiere", discrepancias=(DISCREPANCIA,))) == []


def test_f054_r4_con_nota_sin_nota_falla() -> None:
    errores = _validar(_termino(contraste="con_nota"))

    assert any(e.objeto == "incurrido" and "nota" in e.detalle for e in errores)


def test_f054_r4_con_nota_con_discrepancia_falla() -> None:
    errores = _validar(
        _termino(contraste="con_nota", notas=("Sin objeto propio.",), discrepancias=(DISCREPANCIA,))
    )

    assert any(e.objeto == "incurrido" and "discrepancia" in e.detalle for e in errores)


def test_f054_r4_con_nota_con_su_nota_valida() -> None:
    assert _validar(_termino(contraste="con_nota", notas=("Sin objeto propio.",))) == []


def test_f054_r4_una_nota_en_blanco_no_cuenta() -> None:
    errores = _validar(_termino(contraste="con_nota", notas=("  ",)))

    assert _del_termino(errores, "incurrido")


@pytest.mark.parametrize(
    "extra",
    [{"notas": ("una nota",)}, {"discrepancias": (DISCREPANCIA,)}],
    ids=["nota", "discrepancia"],
)
def test_f054_r4_coincide_no_lleva_ni_notas_ni_discrepancias(extra) -> None:
    errores = _validar(_termino(**extra))

    assert _del_termino(errores, "incurrido"), errores


def test_f054_r4_sin_dato_no_lleva_donde() -> None:
    errores = _validar(_termino(contraste="sin_dato"))

    assert any(e.objeto == "incurrido" and "donde" in e.detalle for e in errores)


def test_f054_r4_sin_dato_sin_donde_valida() -> None:
    assert _validar(_termino(contraste="sin_dato", donde=())) == []


@pytest.mark.parametrize("resuelve", ["F-12", "f-165", "negocio", "", "F-0165"])
def test_f054_r4_resuelve_es_una_feature_o_negocio(resuelve: str) -> None:
    discrepancia = replace(DISCREPANCIA, resuelve=resuelve)
    errores = _validar(_termino(contraste="difiere", discrepancias=(discrepancia,)))

    assert any(e.objeto == "incurrido" and "resuelve" in e.detalle for e in errores), errores


# ---------------------------------------------------------------------------
# R5 · La discrepancia atada a una feature caduca con ella
# ---------------------------------------------------------------------------


def _con_feature(id_feature: str) -> Termino:
    return _termino(
        contraste="difiere", discrepancias=(replace(DISCREPANCIA, resuelve=id_feature),)
    )


def test_f054_r5_sin_features_no_se_comprueba() -> None:
    assert _validar(_con_feature("F-999")) == []


def test_f054_r5_una_feature_que_no_existe_falla() -> None:
    errores = _validar(_con_feature("F-999"), features={"F-165": "todo"})

    assert any(e.objeto == "incurrido" and "F-999" in e.detalle for e in errores)


def test_f054_r5_una_feature_viva_valida() -> None:
    assert _validar(_con_feature("F-165"), features={"F-165": "in_progress"}) == []


def test_f054_r5_cuando_la_feature_pasa_a_done_falla_pidiendo_revisar_el_contraste() -> None:
    errores = _validar(_con_feature("F-165"), features={"F-165": "done"})

    error = next(e for e in errores if e.objeto == "incurrido")
    assert "F-165" in error.detalle
    assert "contraste" in error.detalle


def test_f054_r5_negocio_no_caduca() -> None:
    assert _validar(_con_feature("NEGOCIO"), features={}) == []


def _features_reales() -> dict[str, str]:
    datos = json.loads((RAIZ / "harness" / "features.json").read_text(encoding="utf-8"))
    return {f["id"]: f["status"] for f in datos["features"]}


def test_f054_r5_el_glosario_real_no_apunta_a_features_cerradas_ni_inexistentes() -> None:
    """La puerta: cuando F-165 o F-177 pasen a `done`, esto se pone en rojo."""
    from etl_sigrid.infrastructure.diccionario.cargador_yaml import cargar_diccionario
    from tests.test_f149_mcp_sin_reglas_no_publicadas import esquemas_fuera_del_mcp

    dicc, _ = cargar_diccionario(RAIZ / "config" / "diccionario")
    from etl_sigrid.domain.diccionario import ESQUEMAS_DEL_DATAMART

    errores = validar_glosario(
        dicc.glosario,
        fichas=dicc.por_nombre,
        esquemas_mcp=frozenset(ESQUEMAS_DEL_DATAMART) - esquemas_fuera_del_mcp(),
        reglas_publicables=frozenset(r.codigo for r in dicc.reglas if r.publicable),
        features=_features_reales(),
    )

    assert dicc.glosario, "el glosario real no se ha cargado"
    assert errores == [], "\n".join(f"{e.objeto}: {e.detalle}" for e in errores)


# ---------------------------------------------------------------------------
# R6 · Cada `donde` apunta a lo que existe y el MCP puede leer
# ---------------------------------------------------------------------------


def test_f054_r6_un_objeto_sin_ficha_falla() -> None:
    errores = _validar(_termino(donde=(Ubicacion("mart.v_inventada"),)))

    assert any("mart.v_inventada" in e.detalle for e in _del_termino(errores, "incurrido"))


def test_f054_r6_un_objeto_mal_escrito_falla_sin_reventar() -> None:
    errores = _validar(_termino(donde=(Ubicacion("fact_seguimiento_mensual"),)))

    assert _del_termino(errores, "incurrido")


def test_f054_r6_un_objeto_de_raw_falla_aunque_tenga_ficha() -> None:
    errores = _validar(_termino(donde=(Ubicacion("raw.obr"),)))

    assert any("raw.obr" in e.detalle for e in _del_termino(errores, "incurrido"))


def test_f054_r6_un_esquema_que_no_lee_el_mcp_falla() -> None:
    errores = validar_glosario(
        (_termino(),),
        fichas=FICHAS,
        esquemas_mcp=frozenset({"stg"}),
        reglas_publicables=REGLAS,
    )

    assert _del_termino(errores, "incurrido")


def test_f054_r6_una_columna_que_la_ficha_no_tiene_falla() -> None:
    errores = _validar(
        _termino(donde=(Ubicacion("mart.fact_seguimiento_mensual", columnas=("escenario",)),))
    )

    assert any(
        "escenario" in e.detalle and "mart.fact_seguimiento_mensual" in e.detalle
        for e in _del_termino(errores, "incurrido")
    )


def test_f054_r6_un_valor_que_la_ficha_no_declara_falla() -> None:
    ubicacion = Ubicacion(
        "mart.fact_seguimiento_mensual", valores=(("categoria", ("CD", "XX")),)
    )
    errores = _validar(_termino(donde=(ubicacion,)))

    detalles = [e.detalle for e in _del_termino(errores, "incurrido")]
    assert any("XX" in d and "categoria" in d for d in detalles), detalles
    assert not any("`CD`" in d for d in detalles)


def test_f054_r6_valores_de_una_columna_inexistente_falla() -> None:
    ubicacion = Ubicacion("mart.fact_seguimiento_mensual", valores=(("escenario", ("Coste Real",)),))
    errores = _validar(_termino(donde=(ubicacion,)))

    assert any("escenario" in e.detalle for e in _del_termino(errores, "incurrido"))


def test_f054_r6_valores_declarados_validan() -> None:
    ubicacion = Ubicacion(
        "mart.fact_seguimiento_mensual",
        columnas=("categoria", "tipo_master"),
        valores=(("categoria", ("CD", "CP")), ("tipo_master", ("Planif Inicial",))),
    )
    assert _validar(_termino(donde=(ubicacion,))) == []


@pytest.mark.parametrize("contraste", ["coincide", "con_nota", "difiere"])
def test_f054_r6_salvo_sin_dato_hace_falta_un_donde(contraste: str) -> None:
    extra = {"con_nota": {"notas": ("x",)}, "difiere": {"discrepancias": (DISCREPANCIA,)}}
    errores = _validar(_termino(contraste=contraste, donde=(), **extra.get(contraste, {})))

    assert any("donde" in e.detalle for e in _del_termino(errores, "incurrido")), errores


# ---------------------------------------------------------------------------
# R7 · Nombres compartidos y relacionados
# ---------------------------------------------------------------------------


def test_f054_r7_normalizar_quita_mayusculas_acentos_y_espacios() -> None:
    assert normalizar_nombre("  Almacén   de  OBRA ") == "almacen de obra"


def test_f054_r7_un_nombre_compartido_sin_relacionados_falla() -> None:
    errores = _validar(
        _termino("cierre_mensual", numero=4, nombres=("Cierre",)),
        _termino("hoja_cierre", numero=39, nombres=("cierre",)),
    )

    assert any("cierre" in e.detalle and e.regla.endswith("R7") for e in errores), errores


def test_f054_r7_el_titulo_tambien_cuenta_como_nombre() -> None:
    errores = _validar(
        _termino("uno", numero=1, termino="Almacén", nombres=("acopio",)),
        _termino("dos", numero=2, termino="Otro", nombres=("almacen",)),
    )

    assert any(e.regla.endswith("R7") for e in errores), errores


def test_f054_r7_citarse_en_un_solo_sentido_no_basta() -> None:
    errores = _validar(
        _termino("cierre_mensual", numero=4, nombres=("cierre",), relacionados=("hoja_cierre",)),
        _termino("hoja_cierre", numero=39, nombres=("cierre",)),
    )

    assert any(e.regla.endswith("R7") for e in errores)


def test_f054_r7_citados_mutuamente_validan() -> None:
    assert (
        _validar(
            _termino("cierre_mensual", numero=4, nombres=("cierre",), relacionados=("hoja_cierre",)),
            _termino("hoja_cierre", numero=39, nombres=("Cierre",), relacionados=("cierre_mensual",)),
        )
        == []
    )


def test_f054_r7_un_relacionado_inexistente_falla() -> None:
    errores = _validar(_termino(relacionados=("no_existe",)))

    assert any("no_existe" in e.detalle for e in _del_termino(errores, "incurrido"))


def test_f054_r7_el_mismo_nombre_repetido_en_un_termino_no_es_compartido() -> None:
    assert _validar(_termino(termino="Incurrido", nombres=("incurrido", "Incurrido"))) == []


# ---------------------------------------------------------------------------
# R8 · La consulta de ejemplo cita objetos fichados
# ---------------------------------------------------------------------------


def test_f054_r8_objetos_citados_tras_from_y_join() -> None:
    sql = (
        "SELECT x FROM mart.fact_seguimiento_mensual f\n"
        "  join stg.presupuesto p ON p.a = f.a LEFT JOIN Compras.Albaranes a ON true"
    )
    assert objetos_citados(sql) == [
        "mart.fact_seguimiento_mensual",
        "stg.presupuesto",
        "compras.albaranes",
    ]


def test_f054_r8_una_consulta_con_objetos_fichados_valida() -> None:
    sql = (
        "SELECT sum(importe_mes) FROM mart.fact_seguimiento_mensual f "
        "JOIN stg.presupuesto p ON true WHERE obra_codigo = :obra"
    )
    assert _validar(_termino(consulta_ejemplo=sql)) == []


def test_f054_r8_una_consulta_que_cita_un_objeto_sin_ficha_falla() -> None:
    sql = "SELECT 1 FROM mart.fact_seguimiento_mensual f JOIN mart.v_inventada v ON true"
    errores = _validar(_termino(consulta_ejemplo=sql))

    assert any("mart.v_inventada" in e.detalle for e in _del_termino(errores, "incurrido"))


# ---------------------------------------------------------------------------
# R9 · Nada publicado cita reglas no publicadas, correos ni teléfonos
# ---------------------------------------------------------------------------


def test_f054_r9_una_regla_publicada_se_puede_citar() -> None:
    assert _validar(_termino(contraste="con_nota", notas=("Vale R-IMPORTE-MES.",))) == []


@pytest.mark.parametrize(
    "campo", ["significado", "cuando", "sinonimos_texto", "consulta_ejemplo"]
)
def test_f054_r9_una_regla_no_publicada_falla_en_cualquier_texto(campo: str) -> None:
    valor = "Mira R-SIGRID-CON antes." if campo != "consulta_ejemplo" else (
        "SELECT 1 FROM mart.fact_seguimiento_mensual -- R-SIGRID-CON"
    )
    errores = _validar(_termino(**{campo: valor}))

    assert any("R-SIGRID-CON" in e.detalle for e in _del_termino(errores, "incurrido"))


def test_f054_r9_tambien_en_trampas_notas_y_discrepancias() -> None:
    errores = _validar(
        _termino(
            contraste="difiere",
            trampas=("Ojo con R-UNA.",),
            discrepancias=(replace(DISCREPANCIA, datamart="Ver R-DOS."),),
        )
    )

    detalles = " ".join(e.detalle for e in _del_termino(errores, "incurrido"))
    assert "R-UNA" in detalles and "R-DOS" in detalles


@pytest.mark.parametrize(
    "texto",
    ["Escribe a juan.romero@ruesma.es", "Llama al 600 123 456", "Llama al +34 912345678"],
)
def test_f054_r9_ni_correos_ni_telefonos(texto: str) -> None:
    errores = _validar(_termino(cuando=texto))

    assert _del_termino(errores, "incurrido"), errores


@pytest.mark.parametrize(
    "texto",
    ["16/10 + 120 días → 16/02", "239,24 M€ de 291,35", "0719.CDQA12", "3.000 m² y 4.000 m²"],
)
def test_f054_r9_las_cifras_de_negocio_no_son_telefonos(texto: str) -> None:
    assert _validar(_termino(cuando=texto)) == []


# ---------------------------------------------------------------------------
# Integración con `validar` del diccionario
# ---------------------------------------------------------------------------


def test_f054_validar_del_diccionario_incluye_el_glosario() -> None:
    from etl_sigrid.domain.diccionario import validar

    dicc = _dicc(fichas=[FICHA_MART], glosario=(_termino(contraste="parecido"),))
    errores = validar(dicc, PASOS_NOCTURNOS)

    assert any(e.objeto == "incurrido" and e.fichero == "glosario.yaml" for e in errores)


def test_f054_validar_del_diccionario_pasa_las_features() -> None:
    from etl_sigrid.domain.diccionario import validar

    dicc = _dicc(fichas=[FICHA_MART], glosario=(_con_feature("F-165"),))
    assert not [e for e in validar(dicc, PASOS_NOCTURNOS) if e.objeto == "incurrido"]
    errores = validar(dicc, PASOS_NOCTURNOS, features={"F-165": "done"})

    assert any(e.objeto == "incurrido" and "F-165" in e.detalle for e in errores)


def test_f054_validar_del_diccionario_lee_las_fichas_y_las_reglas_del_diccionario() -> None:
    """Sin glosario sintético a medida: las fichas y reglas salen del propio `dicc`."""
    from etl_sigrid.domain.diccionario import validar

    dicc = _dicc(
        fichas=[FICHA_MART],
        glosario=(_termino(contraste="con_nota", notas=("Vale R-NO-PUBLICADA.",)),),
    )
    errores = [e for e in validar(dicc, PASOS_NOCTURNOS) if e.objeto == "incurrido"]

    assert any("R-NO-PUBLICADA" in e.detalle for e in errores)
