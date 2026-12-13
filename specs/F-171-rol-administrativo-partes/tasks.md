<!-- specs/F-171-rol-administrativo-partes/tasks.md -->
# F-171 · Tareas (rama `feature/F-171-rol-administrativo-partes`, un commit por tarea `F-171 Tn: ...`)

- [x] T1: Tests en rojo de R1-R16 (`tests/test_f171_perfil_administrativo.py`, `tests/test_f171_roles_sql.py`), con la traza de fase RED en `progress/impl_F-171.md`  |  Verificación: `pytest tests/test_f171_perfil_administrativo.py tests/test_f171_roles_sql.py` falla por lo que falta, no por errores de importación
- [x] T2: `config/settings.py` y `.env.example`: `DEFAULT_PERFIL_ADMINISTRATIVO_GROUP/LOGIN`, sus `Field` y su comentario (R1)  |  Verificación: `pytest tests/test_f171_perfil_administrativo.py -k r1`
- [x] T3: `grants.py`: `COLUMNAS_ADMINISTRATIVO`, patrón prohibido, `columnas_administrativo_en_conflicto`, `build_columnas_administrativo_statements` (R2, R3, R5)  |  Verificación: `pytest tests/test_f171_perfil_administrativo.py -k "r2 or r3 or r5"`
- [x] T4: `postgres_client.py`: `SQL_LECTURAS_TABLAS` con `has_any_column_privilege`, `SQL_COLUMNAS_LEGIBLES`, `SQL_COLUMNAS_EXISTENTES` y los tres métodos (R8, R12)  |  Verificación: `pytest tests/test_f171_perfil_administrativo.py -k "r8 or r12"` y `pytest tests/test_f141_perfil_restringido.py tests/test_f156_grants.py`
- [x] T5: `apply_grants_step.py`: rótulos y claves, campo `columnas`, `administrativo_desde`, guardas R4-R5 y el bloque detrás del postventa (R4-R11, R13, R14)  |  Verificación: `pytest tests/test_f171_perfil_administrativo.py` en verde y `pytest tests -k "f135 or f136 or f141 or f146 or f156"` sin cambios
- [x] T6: `infra/sql/02_roles.sql`: guarda, roles, contraseña, `CONNECT`, puntos 5 septies a) y b) y comprobaciones del punto 6 (R15); test estático de `SECURITY DEFINER` en `sql/personal/` (R16)  |  Verificación: `pytest tests/test_f171_roles_sql.py`
- [x] T7: `tests/test_f171_sandbox.py` contra una base desechable (R17)  |  Verificación: con `F171_SANDBOX_DSN` a un PostgreSQL local nuevo, `pytest tests/test_f171_sandbox.py` en verde; sin ella, `skip` (si el `REVOKE` de tabla NO se llevara los permisos de columna, PARAR: `blocked`)
- [x] T8: Diccionario: fichas de `personal.yaml` (R18), `R-PERFILES` y `version` +1 en `00_global.yaml` (R19)  |  Verificación: `pytest tests/test_f171_diccionario.py -k "r18 or r19"` y `pytest tests/test_f147_presupuesto_contexto.py tests/test_f149_mcp_sin_reglas_no_publicadas.py`
- [x] T9: `docs/ARCHITECTURE.md`, `docs/runbook_postgres_azure.md` §16 (alta, comprobación y vuelta atrás con `DROP OWNED BY` como en §14) y `CLAUDE.md` (R20)  |  Verificación: `pytest tests/test_f171_diccionario.py -k r20`
- [x] T10: `azure-apps/datamart_seg_anual.md`: `git -C ../azure-apps pull --rebase`, fila del perfil y sección con el contrato A1-A8; commit aparte en `azure-apps`, sin push (conflicto = `blocked`)  |  Verificación: `pytest tests/test_f171_diccionario.py -k azure`
- [x] T11: Ejecutar `bash harness/init.sh` en verde (pytest, cobertura de lo cambiado, topes de tamaño)  |  Verificación: `bash harness/init.sh` termina en verde
- [x] T12: Despliegue y prueba de punta a punta (R21) — 2026-11-29, pasos 1-7 hechos; el 8 queda fuera de este repositorio  |  Verificación: MANUAL (humano), pasos de abajo con su resultado real en `progress/impl_F-171.md`

## T12 · pasos MANUAL (el humano lanza; el líder solo lee)

`<PY>` = `PYTHONPATH=. .venv/Scripts/python.exe`. Lecturas del líder con `main._get_pg()` y
`_bootstrap_done = True`.

1. **Huella ANTES** (líder, solo lectura, tras la nocturna): para `mcp_sigrid_dm_ro`,
   `mcp_sigrid_dm_total`, `mcp_sigrid_dm_restringido` y `mcp_sigrid_dm_postventa`, `SELECT
   r, n.nspname||'.'||c.relname, has_any_column_privilege(r, c.oid, 'SELECT') FROM pg_class c JOIN
   pg_namespace n ON n.oid = c.relnamespace, unnest(ARRAY[<los cuatro>]) r WHERE c.relkind IN
   ('r','v','m','p','f') AND n.nspname NOT LIKE 'pg\_%' ORDER BY 1, 2` → CSV en el scratchpad.
2. Merge (`dev`; `main` preguntando), imagen nueva (`infra/70_build_image.ps1`),
   `infra/85_update_job.ps1 -Tag <nuevo>` y comprobar la imagen del job con `az containerapp job show`.
3. Secreto nuevo `pg-password-administrativo` en `kv-mcp-bbdd-dev`, exportado a
   `ADMINISTRATIVO_PWD` en la sesión; `psql -X -v ON_ERROR_STOP=1 -f infra/sql/02_roles.sql $dsn`
   → «mcp_sigrid_dm_administrativo: contraseña fijada» y el punto 6 como dice R15.
4. `<PY> main.py apply-grants` → SUCCESS, `verificacion_administrativo = ok`,
   `columnas_administrativo = ok`, `pertenencias_administrativo = ok`; y el resto de claves `ok`.
5. Con el login administrativo (`psql` del humano): (a) positivo `SELECT r.nombre_recurso,
   l.obra_id, l.fecha, l.unidad, l.cantidad FROM personal.partes_lineas l JOIN personal.recursos r
   USING (recurso_id) WHERE l.anio = 2026 LIMIT 5`; (b) negativos, cada uno «permission denied»:
   `SELECT nif FROM personal.recursos LIMIT 1`, `SELECT dni FROM personal.recursos LIMIT 1`,
   `SELECT importe FROM personal.partes_lineas LIMIT 1`, `SELECT precio FROM personal.partes_lineas
   LIMIT 1`, `SELECT * FROM personal.partes LIMIT 1`, `SELECT importe FROM
   personal.v_pbi_horas_obra_mes LIMIT 1`, `SELECT 1 FROM personal.recursos_tipos_hora LIMIT 1`,
   `SELECT 1 FROM postventa_restringida.contactos_incidencia LIMIT 1`, `SELECT 1 FROM
   compras_restringida.documento_alarmas LIMIT 1`, `SELECT 1 FROM tesoreria.efectos LIMIT 1`;
   (c) lo del restringido sigue: `SELECT count(*) FROM compras.vencimientos`.
6. **Huella DESPUÉS** (líder): la consulta del paso 1 → idéntica al CSV de antes.
7. `<PY> main.py publicar-diccionario` solo con la imagen nueva desplegada (memoria «publicar el
   diccionario solo con su imagen») y la nocturna siguiente con `apply_grants` en SUCCESS.
8. Aviso a la sesión de `mcp-bbdd` (F-037 se implementa contra §8 de `design.md`) y, con F-037
   desplegada, aviso a Juan Romero con el resultado (criterio de `features.json`).

**Vuelta atrás**: `git switch main` y la imagen anterior en el job; como administrador, `psql -X
-v ON_ERROR_STOP=1 -c "DROP ROLE IF EXISTS mcp_sigrid_dm_administrativo; GRANT
sigrid_dm_perfil_administrativo_ro TO CURRENT_USER WITH INHERIT TRUE; DROP OWNED BY
sigrid_dm_perfil_administrativo_ro; DROP ROLE IF EXISTS sigrid_dm_perfil_administrativo_ro;" $dsn`
y borrar el secreto del vault. Nada publicado cambió, así que no hay datos que restaurar.
