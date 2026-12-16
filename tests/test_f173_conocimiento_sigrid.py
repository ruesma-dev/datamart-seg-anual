# tests/test_f173_conocimiento_sigrid.py
"""
F-173: las reglas de Sigrid medidas por el datamart, en
`azure-apps/sigrid_conocimiento/datamart_*.yaml`, GENERADAS desde este
repositorio (`config/sigrid_conocimiento/` + `R-SIGRID-CON` del diccionario).

El test central es el de NO DIVERGENCIA: el fichero de azure-apps tiene que ser
exactamente lo que genera el repositorio, y si no, el fallo dice el comando
para regenerarlo.

Si azure-apps no está junto al repositorio (ni junto a un ancestro, que es como
lo encuentra un worktree de subagente), el test FALLA: en el puesto siempre
está, y un skip silencioso dejaría la comprobación muerta justo donde sirve. Se
puede apagar a propósito, y entonces se salta DICIENDO por qué, con
`SIGRID_CONOCIMIENTO_SIN_AZURE_APPS=1` (máquinas sin azure-apps: la imagen del
job no corre los tests).
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from etl_sigrid.domain import planif
from etl_sigrid.infrastructure.diccionario import conocimiento_sigrid as cs
from etl_sigrid.infrastructure.diccionario import derivacion_sql

RAIZ = Path(__file__).resolve().parents[1]
VARIABLE_SIN_AZURE_APPS = "SIGRID_CONOCIMIENTO_SIN_AZURE_APPS"


def _destino_obligatorio() -> Path:
    destino = cs.localizar_destino(RAIZ)
    if destino is not None:
        return destino
    if os.environ.get(VARIABLE_SIN_AZURE_APPS) == "1":
        pytest.skip(
            f"{VARIABLE_SIN_AZURE_APPS}=1: sin azure-apps en esta máquina, no se "
            f"comprueba la no divergencia (F-173)"
        )
    pytest.fail(
        "no encuentro azure-apps/sigrid_conocimiento junto a este repositorio ni "
        "a un ancestro. En el puesto tiene que estar; en una máquina sin él, "
        f"exporta {VARIABLE_SIN_AZURE_APPS}=1 para saltar esta comprobación a "
        "sabiendas"
    )


@lru_cache(maxsize=1)
def _generados() -> dict[str, str]:
    return cs.generar(destino=cs.localizar_destino(RAIZ))


def _reglas(texto: str) -> list[dict]:
    return yaml.safe_load(texto)["reglas"]


# ---------------------------------------------------------------------------
# La no divergencia con azure-apps
# ---------------------------------------------------------------------------


def test_f173_azure_apps_no_diverge_de_lo_generado() -> None:
    destino = _destino_obligatorio()
    difs = cs.comprobar(destino, _generados())
    assert difs == [], (
        "azure-apps/sigrid_conocimiento no coincide con lo que genera el "
        f"repositorio: {[(d.fichero, d.motivo) for d in difs]}. Regenera con "
        f"`{cs.COMANDO}` y haz el commit APARTE en azure-apps (pull --rebase "
        "antes; el push lo hace el humano)"
    )


def test_f173_comprobar_detecta_cada_tipo_de_divergencia(tmp_path: Path) -> None:
    """Control: el comparador muerde (falta, distinto y sobrante)."""
    generados = {"datamart_a.yaml": "a\n", "datamart_b.yaml": "b\n"}
    (tmp_path / "datamart_b.yaml").write_text("otro\n", encoding="utf-8")
    (tmp_path / "datamart_viejo.yaml").write_text("x\n", encoding="utf-8")
    (tmp_path / "modelo.yaml").write_text("de sigrid-api\n", encoding="utf-8")
    motivos = {d.fichero: d.motivo for d in cs.comprobar(tmp_path, generados)}
    assert set(motivos) == {"datamart_a.yaml", "datamart_b.yaml", "datamart_viejo.yaml"}

    cambiados = cs.escribir(tmp_path, generados)
    assert sorted(cambiados) == sorted(motivos)
    assert cs.comprobar(tmp_path, generados) == []
    assert (tmp_path / "modelo.yaml").read_text(encoding="utf-8") == "de sigrid-api\n", (
        "el generador nunca toca los ficheros de otro dueño"
    )


def test_f173_localiza_azure_apps_desde_un_worktree(tmp_path: Path) -> None:
    (tmp_path / "azure-apps" / "sigrid_conocimiento").mkdir(parents=True)
    worktree = tmp_path / "repo" / ".claude" / "worktrees" / "agente"
    worktree.mkdir(parents=True)
    assert cs.localizar_destino(worktree) == tmp_path / "azure-apps" / "sigrid_conocimiento"
    assert cs.localizar_destino(tmp_path / "repo") == tmp_path / "azure-apps" / "sigrid_conocimiento"


def _git(*args: str, cwd: Path) -> None:
    import subprocess

    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd, check=True, capture_output=True,
    )


def test_f173_localiza_azure_apps_desde_un_worktree_fuera_del_repo(tmp_path: Path) -> None:
    """Review F-173, H1: la campaña paralela crea sus worktrees en el temp del
    sistema, lejos de azure-apps; se busca junto al worktree PRINCIPAL."""
    principal = tmp_path / "puesto" / "repo"
    principal.mkdir(parents=True)
    _git("init", "-q", cwd=principal)
    (principal / "a.txt").write_text("a", encoding="utf-8")
    _git("add", "a.txt", cwd=principal)
    _git("commit", "-q", "-m", "a", cwd=principal)
    worktree = tmp_path / "temp" / "mutacion" / "wk_0"
    _git("worktree", "add", "-q", "--detach", str(worktree), "HEAD", cwd=principal)

    assert cs.localizar_destino(worktree) is None, "control: sin azure-apps no lo inventa"
    destino = tmp_path / "puesto" / "azure-apps" / "sigrid_conocimiento"
    destino.mkdir(parents=True)
    assert cs.localizar_destino(worktree) == destino
    assert cs.localizar_destino(tmp_path / "temp") is None, "fuera de git, None y sin error"


# ---------------------------------------------------------------------------
# Las cifras que comparte con el diccionario (review F-173, H2)
# ---------------------------------------------------------------------------

#: Una cifra de tres o más dígitos, con o sin separador de miles.
CIFRA = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d{3,}(?:,\d+)?")
#: Las reglas cuyo hecho medido es una ficha de `raw.yaml`, no una `R-*`.
FICHA_RAW = {"DM-APUNTE-OBRA-POR-CENTRO": "apu", "DM-INCIDENCIA-SIN-FILA": "rcp"}
#: Un informe de `progress/` citado en `medido`.
INFORME = re.compile(r"progress/[\w.-]+\.md")


def _texto_de_origen(regla: dict, fuente: dict) -> str | None:
    """El texto donde vive el hecho medido que la regla publica."""
    del_diccionario = fuente.get("parte_de") or (regla["codigo"] if fuente.get("desde_diccionario") else None)
    if del_diccionario:
        origen = cs._reglas_del_diccionario(cs.DIR_DICCIONARIO)[del_diccionario]
        return " ".join((origen.titulo, origen.resumen, origen.regla, origen.motivo))
    if regla["codigo"] in FICHA_RAW:
        raw = yaml.safe_load((RAIZ / "config" / "diccionario" / "raw.yaml").read_text(encoding="utf-8"))
        return yaml.safe_dump(raw["objetos"][FICHA_RAW[regla["codigo"]]], allow_unicode=True, width=10**6)
    informes = INFORME.findall(" ".join(str(regla["medido"]).split()))
    if informes:
        return " ".join((RAIZ / i).read_text(encoding="utf-8") for i in informes)
    return None


def _cifras_enteras(texto: str) -> set[str]:
    """Las cifras de un texto como números enteros, sin separador de miles.

    Review F-173, O7: comparar por subcadena dejaba pasar una cifra que solo es
    trozo de otra mayor (`158` dentro de `1580`)."""
    return {c.replace(".", "") for c in CIFRA.findall(texto)}


def _cifras_huerfanas(regla: dict, fuente: dict) -> list[str]:
    texto = " ".join(str(regla.get(c, "")) for c in ("resumen", "regla", "motivo"))
    cifras = sorted(set(CIFRA.findall(texto)))
    if not cifras:
        return []
    origen = _texto_de_origen(regla, fuente)
    if origen is None:
        return cifras
    del_origen = _cifras_enteras(origen)
    return [c for c in cifras if c.replace(".", "") not in del_origen]


def _fuentes() -> dict[str, dict]:
    fuentes = {}
    for f in sorted((RAIZ / "config" / "sigrid_conocimiento").glob("*.yaml")):
        for r in yaml.safe_load(f.read_text(encoding="utf-8"))["reglas"]:
            fuentes[r["codigo"]] = r
    return fuentes


def test_f173_toda_cifra_publicada_esta_en_su_origen() -> None:
    fuentes = _fuentes()
    huerfanas = {
        r["codigo"]: h
        for texto in _generados().values()
        for r in _reglas(texto)
        if (h := _cifras_huerfanas(r, fuentes[r["codigo"]]))
    }
    assert huerfanas == {}, (
        f"cifras que no están en la `R-*` de `parte_de`, en la ficha de raw.yaml "
        f"ni en el informe de progress/ que cita `medido`: {huerfanas}. Si se "
        f"volvió a medir, la cifra cambia en el origen, no solo aquí"
    )


def test_f173_control_una_cifra_plantada_no_pasa() -> None:
    fuentes = _fuentes()
    for codigo in ("DM-CODIGO-POR-EMPRESA", "DM-INCIDENCIA-SIN-FILA", "DM-SERIE-MAXIMO-ARRASTRA"):
        regla = next(
            r for t in _generados().values() for r in _reglas(t) if r["codigo"] == codigo
        )
        assert _cifras_huerfanas(regla, fuentes[codigo]) == []
        plantada = {**regla, "motivo": regla["motivo"] + " Son 98.765."}
        assert _cifras_huerfanas(plantada, fuentes[codigo]) == ["98.765"], codigo
    sin_origen = {"codigo": "DM-X", "medido": "datamart-seg-anual, 2026-12", "regla": "Son 123."}
    assert _cifras_huerfanas(sin_origen, {}) == ["123"]


def test_f173_control_un_trozo_de_otra_cifra_no_pasa() -> None:
    """Review F-173, O7: una cifra que en el origen solo existe como trozo de
    otra mayor no está en el origen."""
    fuentes = _fuentes()
    codigo = "DM-SERIE-MAXIMO-ARRASTRA"
    regla = next(r for t in _generados().values() for r in _reglas(t) if r["codigo"] == codigo)
    del_origen = _cifras_enteras(_texto_de_origen(regla, fuentes[codigo]))
    trozo = next(c[:3] for c in sorted(del_origen) if len(c) > 3 and c[:3] not in del_origen)
    plantada = {**regla, "motivo": regla["motivo"] + f" Son {trozo}."}
    assert _cifras_huerfanas(plantada, fuentes[codigo]) == [trozo]
    assert _cifras_enteras("1.580 y 1580,5") == {"1580", "1580,5"}


def test_f173_los_ver_de_otros_duenos_a_un_dm_existen() -> None:
    """Review F-173, O4: renombrar aquí un `DM-*` rompería sin aviso los `ver:`
    de `sigrid-api` que lo citan."""
    destino = _destino_obligatorio()
    nuestros = {r["codigo"] for t in _generados().values() for r in _reglas(t)}
    rotos = [
        (f.name, r["codigo"], v)
        for f in sorted(destino.glob("*.yaml"))
        if not f.name.startswith(cs.PREFIJO)
        for r in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("reglas") or []
        for v in r.get("ver") or []
        if str(v).startswith("DM-") and v not in nuestros
    ]
    assert rotos == [], f"`ver:` de otros dueños a un DM-* que ya no generamos: {rotos}"


# ---------------------------------------------------------------------------
# El formato del README y el contenido
# ---------------------------------------------------------------------------


def test_f173_cada_fichero_cumple_el_formato_del_readme() -> None:
    generados = _generados()
    assert set(generados) == {
        "datamart_modelo.yaml", "datamart_presupuesto.yaml", "datamart_compras.yaml",
    }
    for nombre, texto in generados.items():
        datos = yaml.safe_load(texto)
        assert texto.startswith(f"# sigrid_conocimiento/{nombre}\n")
        assert datos["dueno"] == "datamart-seg-anual"
        assert datos["area"] == nombre.removesuffix(".yaml")
        assert datos["version"] == 1
        for regla in datos["reglas"]:
            assert list(regla) == [c for c in cs.CAMPOS if c in regla], regla["codigo"]
            assert set(cs.OBLIGATORIOS) <= set(regla), regla["codigo"]


def test_f173_los_codigos_son_unicos_en_toda_la_carpeta() -> None:
    destino = _destino_obligatorio()
    todos = [r["codigo"] for t in _generados().values() for r in _reglas(t)]
    ajenos = cs.codigos_ajenos(destino)
    assert len(todos) == len(set(todos))
    assert not set(todos) & ajenos
    assert len(ajenos) > 20, "control: los ficheros de sigrid-api se leen"


def test_f173_todo_ver_generado_existe_en_la_carpeta() -> None:
    """Petición de `sigrid-api` (2026-12-02): `contexto_sigrid()` no encuentra
    un `ver:` a una `R-*` del diccionario. Lee también los YAML de sigrid-api."""
    destino = _destino_obligatorio()
    en_la_carpeta = set(cs.codigos_ajenos(destino))
    generados = _generados()
    for texto in generados.values():
        en_la_carpeta |= {r["codigo"] for r in _reglas(texto)}
    rotos = [
        (nombre, r["codigo"], v)
        for nombre, texto in generados.items()
        for r in _reglas(texto)
        for v in r.get("ver") or []
        if v not in en_la_carpeta
    ]
    assert rotos == [], f"`ver:` a códigos que no están en sigrid_conocimiento/: {rotos}"


def test_f173_ver_traduce_la_regla_del_diccionario_a_su_parte_de_sigrid() -> None:
    traduccion = {"R-CODIGO-POR-EMPRESA": "DM-CODIGO-POR-EMPRESA"}
    assert cs.traducir_ver(
        ["S-A", "R-CODIGO-POR-EMPRESA", "DM-CODIGO-POR-EMPRESA", "DM-X"], traduccion, "DM-X"
    ) == ["S-A", "DM-CODIGO-POR-EMPRESA"]
    origen = next(
        r for r in _reglas(_generados()["datamart_modelo.yaml"])
        if r["codigo"] == "DM-CODIGO-POR-EMPRESA"
    )
    assert "R-CODIGO-POR-EMPRESA" in origen["medido"], "el origen en el diccionario va en `medido`"


def test_f173_un_ver_a_una_r_que_la_carpeta_no_tiene_no_se_publica() -> None:
    regla = {"codigo": "DM-X", "ver": ["R-SALDO-CONTABLE", "S-NO-EXISTE"]}
    sin_carpeta = cs._errores_ver("x", regla, {"DM-X"}, exigir_ajenos=False)
    assert [e for e in sin_carpeta if "R-SALDO-CONTABLE" in e] and len(sin_carpeta) == 1
    con_carpeta = cs._errores_ver("x", regla, {"DM-X"}, exigir_ajenos=True)
    assert len(con_carpeta) == 2


@pytest.mark.parametrize(
    "texto, porque",
    [
        ("lee `raw` primero", "`raw`"),
        ("une raw.con", "`raw`"),
        ("como hace stg.obras", "`stg`"),
        ("lo hace el ETL", "ETL"),
        ("el CIF A12345674", "CIF"),
        ("NIF 12345678Z", "NIF"),
        ("en 10.0.0.1", "IP"),
        ("29,5 M€", "euros"),
    ],
)
def test_f173_el_validador_rechaza_lo_prohibido(texto: str, porque: str) -> None:
    """Control: cada patrón prohibido muerde."""
    regla = {
        "codigo": "DM-X", "titulo": "t", "severidad": "aviso", "tablas": ["con"],
        "aplica_a": ["leer"], "resumen": texto, "regla": "r", "motivo": "m",
        "medido": "datamart-seg-anual: x, 2026-12-02",
    }
    errores = cs.validar("datamart_x.yaml", [regla])
    assert any(porque in e for e in errores), errores


def test_f173_el_validador_exige_medido_con_repositorio_y_fecha() -> None:
    regla = {
        "codigo": "DM-X", "titulo": "t", "severidad": "aviso", "tablas": ["con"],
        "aplica_a": ["leer"], "resumen": "r", "regla": "r", "motivo": "m",
        "medido": "algún sitio",
    }
    assert any("medido" in e for e in cs.validar("x", [regla]))
    assert any("repetido" in e for e in cs.validar("x", [regla], frozenset({"DM-X"})))


def test_f173_el_texto_generado_usa_nombres_de_sigrid() -> None:
    """Contenido real: ni `raw`, ni `stg`, ni «el ETL», ni datos sensibles."""
    for nombre, texto in _generados().items():
        for regla in _reglas(texto):
            assert cs.validar(nombre, [regla]) == []


# ---------------------------------------------------------------------------
# Una sola fuente: R-SIGRID-CON y las constantes de planif
# ---------------------------------------------------------------------------


def test_f173_r_sigrid_con_sale_del_diccionario_sin_copia() -> None:
    from etl_sigrid.infrastructure.diccionario.cargador_yaml import cargar_diccionario

    dicc, _ = cargar_diccionario(RAIZ / "config" / "diccionario")
    origen = next(r for r in dicc.reglas if r.codigo == "R-SIGRID-CON")
    generada = next(
        r for r in _reglas(_generados()["datamart_modelo.yaml"]) if r["codigo"] == "R-SIGRID-CON"
    )
    for campo in ("titulo", "severidad", "resumen", "regla", "motivo"):
        assert generada[campo] == getattr(origen, campo).strip(), campo
    assert derivacion_sql.campos_declarados(generada["regla"]) == derivacion_sql.campos_propios_usados()
    fuente = (RAIZ / "config" / "sigrid_conocimiento" / "modelo.yaml").read_text(encoding="utf-8")
    assert "Propiedades de `con`" not in fuente, "el texto de la regla no se copia en la fuente"


def test_f173_el_generador_se_niega_si_la_lista_no_es_la_derivada(monkeypatch) -> None:
    monkeypatch.setattr(derivacion_sql, "campos_propios_usados", lambda: {"zzz": ("res",)})
    with pytest.raises(cs.ErrorConocimiento, match="punto 3"):
        cs.generar()


def test_f173_el_generador_se_niega_si_el_punto_4_no_avisa(monkeypatch) -> None:
    """Review F-173, O1: la rama de error del punto 4 no la cubría nadie."""
    monkeypatch.setattr(derivacion_sql, "tablas_sin_relacion_con_con", lambda dir_sql=None: ["zzz_suelta"])
    with pytest.raises(cs.ErrorConocimiento, match="punto 4"):
        cs.generar()


def test_f173_la_lectura_de_planif_lleva_las_constantes_del_codigo() -> None:
    regla = next(
        r for r in _reglas(_generados()["datamart_presupuesto.yaml"])
        if r["codigo"] == "DM-PLANIF-LECTURA"
    )
    assert f"`{planif._NUMERO.pattern}`" in regla["regla"]
    assert "a 6 decimales" in regla["regla"]
    assert "mayor que 2,5" in regla["regla"]
    assert "{planif." not in regla["regla"]


def test_f173_un_marcador_sin_valor_no_se_publica() -> None:
    with pytest.raises(cs.ErrorConocimiento, match="marcador"):
        cs._rellenar("vale {planif.inventado}")


def test_f173_el_texto_sobrevive_al_yaml_tal_cual() -> None:
    """Varios párrafos, líneas largas y comillas: lo cargado es lo compuesto."""
    regla = {
        "codigo": "DM-X", "titulo": "Un título: con dos puntos y 'comillas'",
        "severidad": "aviso", "tablas": ["con"], "aplica_a": ["leer"],
        "resumen": "uno\n\ndos párrafos", "regla": "a\nb\n\n\nc " + "x" * 120,
        "motivo": "m", "medido": "datamart-seg-anual: x, 2026-12-02", "ver": ["S-A"],
    }
    texto = cs.renderizar("datamart_x.yaml", {"area": "datamart_x", "version": 1}, [regla])
    assert _reglas(texto)[0] == regla


# ---------------------------------------------------------------------------
# El comando del CLI
# ---------------------------------------------------------------------------


def test_f173_el_comando_genera_y_comprueba(tmp_path: Path) -> None:
    import main

    runner = CliRunner()
    comprobado = runner.invoke(
        main.cli, ["generar-conocimiento-sigrid", "--destino", str(tmp_path), "--comprobar"]
    )
    assert comprobado.exit_code == 1, comprobado.output
    assert cs.COMANDO in comprobado.output

    escrito = runner.invoke(main.cli, ["generar-conocimiento-sigrid", "--destino", str(tmp_path)])
    assert escrito.exit_code == 0, escrito.output
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(_generados())

    otra = runner.invoke(
        main.cli, ["generar-conocimiento-sigrid", "--destino", str(tmp_path), "--comprobar"]
    )
    assert otra.exit_code == 0, otra.output


def test_f173_el_comando_sin_destino_dice_que_no_encuentra_azure_apps(monkeypatch) -> None:
    import main

    monkeypatch.setattr(cs, "localizar_destino", lambda *a, **k: None)
    resultado = CliRunner().invoke(main.cli, ["generar-conocimiento-sigrid"])
    assert resultado.exit_code == 2
    assert re.search(r"--destino", resultado.output)
