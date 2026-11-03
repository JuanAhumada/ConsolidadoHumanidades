# Manual técnico — Consolidado de Humanidades

Documento para quien mantiene o extiende la aplicación. Complementa el `README.md` (arranque rápido) y el [manual de usuario](MANUAL_USUARIO.md). Aquí están la arquitectura, el pipeline, las reglas de negocio, la persistencia y la interfaz.

**Versión de la aplicación:** 0.10-beta (`APP_VERSION` en `consolidado/version.py`; en pantalla, «beta 0.10»).
**Versión del esquema SQL:** 13 (`SCHEMA_VERSION` en `consolidado/storage/db.py`).
**Interfaz principal:** web FastAPI en `http://127.0.0.1:8765/`.

---

## 1. Propósito

La aplicación fusiona varios libros Excel de estudiantes (matriculados, becas, priorizados, alertas, repetidas, permanencia/ruta de grado y horarios) en un **consolidado por identificación**. Calcula un puntaje de prioridad, guarda un **corte versionado** en SQLite y sirve fichas, seguimiento, metas y gráficas.

No hay un maestro único de estudiante: cada generación es un snapshot `(identificacion, version_id)`. Las marcas globales (priorizado propio, alerta propia, contactado, descartes de alerta, estudiantes creados a mano) sí viven fuera de la versión.

---

## 2. Stack y requisitos

| Capa | Tecnología |
|------|------------|
| Lenguaje | Python 3.11+ (probado 3.12 / 3.13) |
| Tablas en memoria | Polars |
| Excel | fastexcel (lectura), openpyxl (escritura y hojas complejas) |
| Web | FastAPI + Jinja2 + CSS estático |
| Servidor | Uvicorn (`127.0.0.1:8765`) |
| Sesión | Starlette `SessionMiddleware`, cookie `humanidades_sesion`, 12 h |
| BD | SQLite `datos/consolidado.db` |
| GUI legado | CustomTkinter (`python main.py --gui`) |
| Empaque Windows | PyInstaller (`build_exe.bat` → `dist/ConsolidadoHumanidades/`) |
| Empaque Mac / Linux | ZIP con código + instalador (`python empaque/macos/armar_paquete.py`) |

Dependencias: `requirements.txt`. El `.exe` no requiere Python en el equipo destino; hay que copiar la carpeta completa (`_internal` incluida). `dist/` no se versiona. El ZIP de `release/` va con Git LFS.

---

## 3. Arquitectura

```mermaid
flowchart TB
  subgraph entradas [Entradas]
    XLSX[Excel en datos/entrada]
    CFG[config.json]
  end
  subgraph core [consolidado.core]
    PIPE[pipeline]
    FUS[fusion por ID]
    PRIO[prioridad]
    SEG[seguimiento]
  end
  subgraph persistencia [consolidado.storage]
    SQL[(consolidado.db)]
    EXL[salida/*.xlsx]
  end
  subgraph ui [Interfaces]
    WEB[web FastAPI]
    GUI[gui CustomTkinter]
    CLI[core.cli]
  end
  XLSX --> PIPE
  CFG --> PIPE
  PIPE --> FUS --> PRIO
  PRIO --> SQL
  PRIO --> EXL
  SQL --> WEB
  SQL --> SEG
  WEB --> PIPE
  GUI --> PIPE
  CLI --> PIPE
```

**Raíz de datos vs recursos empaquetados** (`consolidado/paths.py`):

- `PROJECT_ROOT`: en desarrollo, la carpeta del repo; en `.exe`, la carpeta del ejecutable (ahí viven `config.json`, `datos/` y `salida/`).
- `BUNDLE_DIR`: en `.exe` es `sys._MEIPASS` (plantillas y CSS embebidos).

---

## 4. Mapa del código

```
main.py                      Entrada: web / --gui / CLI
consolidado/
  paths.py                   PROJECT_ROOT y BUNDLE_DIR
  config/settings.py         Defaults, aliases, fusión con JSON
  core/
    pipeline.py              Orquesta generar consolidado
    archivos.py              Lee cada libro (hoja + HORARIO)
    excel_io.py              Lectura con reintentos si el Excel está abierto
    columnas.py              Encabezados Excel → columnas de salida
    fusion.py                Une filas por identificación
    permanencia.py           Ruta de grado, metas, Activos/graduado
    prioridad.py             Pesos, nivel y color de fila Excel
    seguimiento.py           Listas web (nivel ≥ 1 y activos)
    alertas.py               Alertas de las bases fuente
    priorizado_enriquecido.py Adaptación y activación de ruta
    repetidas.py             Materias repetidas / EST_MATRICULA
    ficha_estudiante.py      Vista de ficha
    seguimiento.py           Listas web (activos, nivel ≥ 1)
    proyeccion_grado.py      Próximos a grado
    parcializado.py          Excel recortado por columnas y filtros
    colores_programa.py      Acento CSS por carrera
    export.py                Excel de salida (estilos)
    charts.py                Gráficas y export Power BI
    actualizacion.py         Instalables: consulta e instala una versión nueva
    cli.py                   python main.py --entrada …
  storage/
    db.py                    Schema, versiones, filas
    usuarios.py              Login PBKDF2, roles admin/consulta
    periodos.py              Backfill Periodo actual
    contactados.py           Check de Seguimiento y atenciones
    priorizados.py           Priorizado propio (global)
    alertas_propias.py       Alerta propia (global)
    alertas_fuente.py        Descartes persistentes de alerta
    notas.py                 Notas de seguimiento
    ediciones.py             Campos de ficha editados a mano
    graduacion.py            «¿Se gradúa este semestre?»
    metas.py                 Meta # y Meta % sin pisar el Excel
    estudiantes_manuales.py  Altas que se reinyectan al generar
    modificaciones.py        Bitácora (Historial)
    versiones.py             Semilla e importar Excel como versión
  web/
    app.py                   Rutas y middleware de roles
    services.py              Inventario de archivos y generar
    manual_usuario.py        Textos del «?» por pestaña
    avisos.py                Tarjetas si el .exe falla
    templates/  static/
  gui/                       Escritorio legado
docs/MANUAL_TECNICO.md       Este documento
empaque/                     Lanzador Windows (sin consola)
```

Punto de entrada (`main.py`):

| Comando | Efecto |
|---------|--------|
| `python main.py` / `--web` | Uvicorn + recarga; abre el navegador |
| `python main.py --gui` | CustomTkinter |
| `python main.py --entrada <carpeta>` | CLI: lee los `.xlsx` de esa carpeta |
| `.exe` | Igual que la web, **sin** `reload` (pasa el objeto `app`) |

En el `.exe`, `freeze_support()` evita fallos de multiprocessing del bootloader.

---

## 5. Flujo de generación

Función: `generar_dataframe_consolidado` → `ejecutar_consolidado` (`core/pipeline.py`).

1. Recorre `archivos_fuente` de `config.json` y toma los archivos presentes en `datos/entrada/` (o `datos/historico/` si es Datos antiguos).
2. Tipos **auxiliares** no entran al `concat` inicial; se aplican después: `bd_rep`, `bd_alertas_*`, `bd_prio_*`, `bd_permanencia`, `bd_graduacion`.
3. `bd2` (grupos priorizados) no crea filas nuevas: solo enriquece IDs ya existentes. Quienes sí entran al `concat` son `bd1`, `bd12` (si está) y `bd3`.
4. `preparar_archivo` lee listado + hoja `HORARIO` (solo `bd1` / `bd12` si existe).
5. `fusionar_por_id` une por identificación normalizada.
6. Documentos adicionales, permanencia/ruta, limpieza de becas de programas no permitidos.
7. Priorizado enriquecido, alertas fuente, descartes SQL, alertas propias, priorizados propios, repetidas.
8. `aplicar_prioridad`.
9. Se escribe Excel versionado y se inserta una **nueva** fila en `versiones` (nunca se pisa un corte previo).

Si el Excel destino del día ya existe, se añade sufijo de hora (`HHMMSS`).

**Datos antiguos:** `carpeta_fuentes=datos/historico/` y `persistir_config=False` para no pisar la config viva ni mezclar con `entrada/`.

---

## 6. Fuentes Excel

Definidas en `config.json` → `archivos_fuente`. Requeridos para generar: `bd1`, `bd2` y `bd3` (`ARCHIVOS_FUENTE_REQUERIDOS`). `bd12` trae `requerido: false`: no bloquea Generar y, si está cargado, sus filas entran al consolidado igual que las de `bd1`. Permanencia, repetidas y alertas son opcionales y no crean estudiantes.

| Id / tipo | Uso | Hoja típica |
|-----------|-----|-------------|
| `bd1` | Matriculados activos (programas distintos de entrenamiento) | `BASE` + `HORARIO` |
| `bd12` | Matriculados entrenamiento | hoja *Exportar…* (+ `HORARIO` si existe) |
| `bd2` | Grupos priorizados | `GRUPOS_PRIORIZADOS` |
| `bd_prio_psi` | Priorizado Psicología enriquecido | `PRIORIZADOS GENERAL` |
| `bd_prio_lic` | Priorizados Lic. / Comun. / Entrenamiento | `GRUPOS_PRIORIZADOS` |
| `bd3` | Becas y créditos | `BECAS Y CRÉDITOS` (config); fallback `ESTUDIANTES` |
| `bd_rep` | Asignaturas repetidas | `Hoja1` |
| `bd_permanencia` | Ruta de grado y metas | cohortes + base general; metas en hojas aparte |
| `bd_alertas_com` / `bd_alertas_psi` | Alertas por fase `inicial` / `final` | `Sheet` |

La hoja se puede fijar con `"hoja"` en el slot. Si el tipo no viene en config, `_tipo_libro_desde_nombre` lo infiere del nombre del archivo.

`bd1`/`bd3` filtran a **programas permitidos** al leer. `bd12` no se filtra así (el listado ya es de entrenamiento). Las hojas `SQL` y `PIVOT` se ignoran como datos.

Fechas de nacimiento: `bd12` se interpreta MDY; el resto DMY (`_orden_fecha_por_tipo_libro`).

---

## 7. Identificación, fusión y programas

**Clave:** `normalizar_id` quita espacios y decimales típicos de Excel.

**Fusión** (`fusion.py`):

- Nombre: un solo valor (el más largo entre equivalentes).
- Programa: variantes con/sin tilde se unifican (se prefiere la forma con tildes y un programa permitido). Concatenar `A \| B` rompía el filtro de becas.
- Contacto: prioriza `bd1`, luego `bd3`; si falta, combina el resto (incluye `bd12`).
- Teléfonos: se normalizan y se combinan.
- Periodo actual: el más reciente (`periodo_mas_reciente`), no se concatena.
- Total beca: suma de montos; funcionario de beca se combina con regla propia.
- Horario: left join por ID; no crea estudiantes nuevos.
- Filtros finales: programa no excluido, teléfono presente, nombre válido; deduplica por nombre.

**Programas** (`config.json`):

- `programas_permitidos`: Comunicación, Psicología, Licenciatura, Técnico profesional en entrenamiento deportivo.
- `programas_excluidos`: p. ej. Psicología Villavicencio (coincidencia por texto normalizado).
- `programa_es_permitido` acepta varias partes separadas por `\|`.

Tras fusionar, `_limpiar_becas_programa_no_permitido` borra tipo/total/funcionario de beca si el programa de la fila no está permitido.

**Periodos (no mezclar):**

| Concepto | Origen | Ejemplo |
|----------|--------|---------|
| Periodo de la **versión** | `Periodo actual` más frecuente del corte (`periodo_de_consolidado`). Si nadie lo trae, la fecha: ene–jun → `YYYY-1`, jul–dic → `YYYY-2` | `2026-1` |
| **Periodo actual** del alumno | `COD_PERIODO` / `COD_PENSUM` (5 dígitos) | `20261` → `2026-1` |
| Proximidad de cohorte en el puntaje de ruta | Periodo de calendario de hoy (`_periodo_calendario`), no el de la versión | ene–jun del año en curso |

El horario de la ficha usa el periodo actual del alumno. Un empate de frecuencias se resuelve con el periodo más reciente.

**Activos / graduados:** si en permanencia la observación de seguimiento contiene «graduado», `Activos=False`, puntaje 0 y detalle «Graduado». No entran a Seguimiento.

---

## 8. Puntaje de prioridad

Única fuente de pesos: `consolidado/core/prioridad.py`.

```
Puntaje = Beca + Priorizado + Repitiendo + Reintegro + Propio + Activación + Ruta
```

| Componente | Regla | Máx. |
|------------|--------|------|
| Beca | Total &lt; 1 M → 1; &lt; 5 M → 2; ≥ 5 M → 3. Si el responsable es 0, NO o Call Center se divide entre 2 y se redondea al entero par: **1 → 0, 2 → 1, 3 → 2** | 3 |
| Priorizado | Discapacidad +3; cada otro grupo de la lista +1; ajuste razonable +2; recomendación +1. Se suman | suma |
| Repitiendo | 5 o más → 1; 1–2 → 2; 3–4 → 3 | 3 |
| Reintegro | 1 → 1; 2 o más → 3 | 3 |
| Propio | Marca de priorizado propio (`PESO_PRIORIZADO_PROPIO`) | **10** |
| Activación | Activación de ruta = Sí (`PESO_ACTIVACION_RUTA`) | 20 |
| Ruta | Créditos &gt;90 % → 1; &gt;70 % → 0,5. Opción de grado e inglés: Finalizado 1, Matriculado 0,5. Saber Pro: Finalizado 1, Pagado 0,5. Cohorte de graduación: este periodo o el siguiente → 1; dos periodos adelante → 0,5 | 5 |

Otros grupos de priorizado (cada uno +1, si el texto del motivo los contiene): minoría racial, LGTBI+, víctima de conflicto armado, zona de difícil acceso, N.A.

Un porcentaje de créditos guardado como fracción (0,91) se pasa a 91 antes de puntuar (`_pct_creditos_num`).

**Nivel** (`_nivel_desde_puntaje`):

| Nivel | Nombre | Condición |
|-------|--------|-----------|
| 5 | Crítico | Activación (20 pts), aunque el resto sume menos |
| 4 | Muy alto | Puntaje ≥ 10 (un priorizado propio, solo, ya entra aquí) |
| 3 | Alto | ≥ 7 |
| 2 | Medio | ≥ 4 |
| 1 | Bajo | ≥ 1 |
| 0 | Sin señal | &lt; 1 (un 0,5 de ruta, solo, **no** entra a Seguimiento) |

Quien en permanencia figura como graduado queda con `Activos` en falso, puntaje 0 y detalle «Graduado».

**Color de fila en Excel** (`color_excel_fila`):

1. Rojo si hay activación, o si dos o más componentes valen 3 o más.
2. Si no, el componente más alto: morado (priorizado o propio), naranja (beca), azul reintegro, azul repitiendo, esmeralda (ruta).
3. Empate en 2 → amarillo. Empate en 1 → verde.
4. Gris solo cuando la única señal es una beca ya dividida (responsable 0, NO o Call Center).

El tono es más intenso cuanto más alto es ese componente. Los hex viven en `config.json` → `colores_prioridad`.

**Color de acento en la web** (no es el del Excel): `colores_programa.py` — Psicología `#7A1212`, Comunicación `#1B3A8C`, Licenciatura `#1E5A38`, Entrenamiento `#B3942E`.

---

## 9. Seguimiento

`listar_seguimiento`: última versión SQL, estudiantes **activos** y **nivel ≥ 1**.

Pestañas (`CATEGORIAS_SEGUIMIENTO`): General (puntaje total), Beca, Priorizado, Repitiendo, Reintegro, Activación, Ruta y Notas. En una pestaña de componente se muestra ese puntaje, no el total. Notas ordena por cantidad de anotaciones.

«Propio» no es pestaña: `categoria_seguimiento("propio")` abre Priorizado, y el motivo «Propio» se puede marcar en el filtro de esa vista. La ruta antigua `/alertas` cae en General; `/priorizados` redirige a Seguimiento.

El check «contactado» es **global** (`priorizados_contactados`). Cada marca también deja una fila en `seguimiento_atenciones` (fecha y pestaña) para Estadísticas. Las notas viven en `seguimiento_notas` y se pueden exportar a Excel.

---

## 10. Persistencia SQLite

Archivo: `datos/consolidado.db`. `inicializar_db` crea tablas y migra hasta `SCHEMA_VERSION`. Si cambia el esquema: **incrementar la constante y añadir la migración** en `inicializar_db`.

### Por versión (se borran en cascada con `versiones`)

| Tabla | Contenido |
|-------|-----------|
| `versiones` | Periodo, fecha, conteos, `columnas_json`, ruta Excel, notas |
| `estudiantes_base` | Identidad, contactos, periodos, puntaje, `fila_json` |
| `estudiantes_priorizado` | Priorizado, adaptación, activación |
| `estudiantes_rendimiento` | Beca, funcionario, repitiendo |
| `estudiantes_alertas` | Alertas de ese corte |

Clave: `(identificacion, version_id)`. `fila_json` reconstruye la ficha; las columnas indexables son atajos de búsqueda.

### Globales (no van por corte)

| Tabla | Uso |
|-------|-----|
| `priorizados_propios` | Marca propia |
| `alertas_propias` | Alerta propia |
| `priorizados_contactados` | Check de Seguimiento |
| `seguimiento_atenciones` | Cada marca: identificación, pestaña y fecha (única por los tres) |
| `seguimiento_notas` | Observaciones de la ficha y de Seguimiento |
| `alertas_descartadas` | Tipos de alerta fuente quitados a mano |
| `estudiante_gradua_semestre` | Sí / No de «¿Se gradúa este semestre?» |
| `estudiante_ediciones` | Campos de ficha editados; se reaplican al generar |
| `estudiantes_manuales` | Alta a mano (admin); se reinyectan al generar si no vinieron en los Excel |
| `metas_grado_override` | Meta # y Meta % de graduación, por periodo y programa |
| `usuarios` | Login |
| `modificaciones` | Historial de acciones |
| `schema_meta` | Versión de esquema |

Claves de usuario: PBKDF2-HMAC-SHA256, 200 000 iteraciones, sal por usuario (`usuarios.hash_clave`). Nunca en texto plano. Si la tabla está vacía se crea `admin` / `admin`.

---

## 11. Proyección, metas, parcializado y notas

**Proyección** (`core/proyeccion_grado.py`, `/proyeccion`). Entran activos con cohorte o periodo de grado cercano, muchos créditos, u opción de grado / inglés / Saber Pro en curso. La marca Sí/No de «¿Se gradúa este semestre?» es global (`estudiante_gradua_semestre`) y parte la vista en «Aún no» y «Se gradúan». El orden es por cohorte o por porcentaje de créditos.

**Metas** (`core/permanencia.py` + `storage/metas.py`). Las gráficas leen el Excel de Permanencia en vivo. El administrador puede cambiar Meta # y Meta % en `metas_grado_override` (`POST /metas/guardar`) sin reescribir el libro. El tramo de proyección lo calcula `asignar_graficas_metas`.

**Parcializado** (`core/parcializado.py`). Arma un Excel de cualquier versión, con carreras, beca, nivel, cohorte y pensum, y solo las columnas marcadas. Hojas: principal, Becas, Priorizados y Anotaciones. Consulta puede descargarlo; no genera un corte nuevo.

**Notas y ediciones.** `seguimiento_notas` guarda texto con fecha y usuario. `estudiante_ediciones` pisa campos de Priorizado y de ruta al volver a generar (`_aplicar_ediciones_ficha`), salvo en Datos antiguos. Las notas de facultad de la pantalla Información viven en `config.json` → `info_puntajes.notas`, no en SQL.

---

## 12. Interfaz web

`consolidado/web/app.py`. Plantillas en `web/templates/`, estilos en `web/static/app.css`.

Cada pestaña del menú tiene un **?** (`manual_usuario.py` + overlay `_ayuda.html`). El texto para quien usa la aplicación, pantalla por pantalla, está en [MANUAL_USUARIO.md](MANUAL_USUARIO.md). Los fallos de la web se muestran como tarjetas, no como consola.

Middleware: si no hay sesión → login (API: 401). Rutas admin sin rol admin → inicio con error.

**Rol `consulta`:** Inicio, Estudiante, Seguimiento, Proyección, Metas (lectura), Gráficas, Información, Versiones (listar y descargar) y Parcializado.

**Rol `admin`:** lo anterior más Data, Configuración, Usuarios, Datos antiguos, Historial, generar o importar, alta manual (`/estudiante/crear`) y guardar metas (`/metas/guardar`).

Prefijos solo admin (`_PREFIJOS_ADMIN`): `/config`, `/usuarios`, `/archivos`, `/upload`, `/datos-antiguos`, `/modificaciones`, `/generar`, `/api/documento`, `/api/fuente`. Rutas extra: `/versiones/importar`, `/versiones/generar`, `/estudiante/crear`, `/metas/guardar`.

| Ruta | Función |
|------|---------|
| `/` | Inicio: conteo de la última versión y acceso al Excel |
| `/estudiante`, `/estudiante/{id}` | Búsqueda y ficha |
| `/estudiante/crear` | Admin: alta manual |
| `/estudiante/editar`, `/estudiante/editar/restablecer` | Guardar o quitar ediciones de ficha |
| `/estudiante/gradua` | Marca de graduación del semestre |
| `/seguimiento` | Listas por categoría, carrera, beca y motivo |
| `/seguimiento/estadisticas` | Atenciones por día y por pestaña |
| `/seguimiento/marcar` | Check de contactado |
| `/proyeccion` | Próximos a grado (`orden=cohorte` o `pct`) |
| `/metas`, `/metas/guardar` | Gráficas de permanencia; el POST es admin |
| `/graficas`, `/api/grafica`, `/api/grafica/powerbi` | Tablero y export para Power BI |
| `/informacion`, `/colores` | Fórmula, niveles y colores (la segunda redirige a la primera) |
| `/versiones`, `/versiones/ultima/excel`, `/versiones/{id}/excel` | Historial de cortes y descarga |
| `/parcializado` | Excel recortado |
| `/notas/anadir`, `/notas/quitar`, `/notas/excel` | Anotaciones y su export |
| `/archivos`, `/upload/…`, `/generar` | Admin: fuentes y nuevo corte |
| `/datos-antiguos` | Admin: fuentes en `datos/historico/` |
| `/modificaciones` | Admin: bitácora |
| `/config`, `/usuarios` | Admin |
| `/api/buscar` | Autocompletar ficha |
| `/api/actualizacion`, `/api/actualizacion/aplicar` | Solo en el instalable |
| `/api/apagar` | Cierra el servidor local al cerrar la pestaña |

`/priorizados` y `/alertas` son rutas viejas: redirigen a Seguimiento.

---

## 13. Configuración

| Archivo | Rol |
|---------|-----|
| `config.json` | Config viva (slots, aliases, programas, colores, `info_puntajes.notas`) |
| `config_fabrica.json` | Restaurar de fábrica (la UI puede preservar interfaz/salida) |
| `consolidado/config/settings.py` | Defaults en código |

Al cargar, `_fusionar_con_default` **añade** claves y columnas nuevas del código al JSON existente (no hace falta reescribir a mano `Periodo actual`, etc.).

**Nueva columna de Excel:** alias en `ALIASES_DEFAULT` / `config.json` y expresión en `columnas.py`.  
**Nueva regla de puntaje:** solo `prioridad.py`.  
**Nueva pantalla:** ruta en `app.py` + plantilla; si es admin, `_PREFIJOS_ADMIN`.  
**Nuevo campo persistente:** `db.py` + `fila_json` y, si aplica, campos indexables.

---

## 14. Ejecutable Windows y paquetes Mac / Linux

```
build_exe.bat
python empaque/macos/armar_paquete.py
```

El `.exe` de PyInstaller va **sin consola** (`console=False`). Los avisos de fallo son tarjetas (Tk en Python, formulario en el lanzador). El log queda en `datos/servidor.log`.

**Windows:** doble clic en `ConsolidadoHumanidades.exe`. **Mac:** extraer `release/ConsolidadoHumanidades-macOS.zip` y abrir `Instalar en Mac.html` (el comando quita la cuarentena, instala Python 3.11+ si falta y llama a `Instalar.command`). **Linux:** extraer `release/ConsolidadoHumanidades-Linux.zip` y `./Instalar.sh`. Los ZIP de Mac y Linux se pueden armar en Windows; un binario nativo exige esa plataforma. Manual de cada pantalla: **?** en el menú (`consolidado/web/manual_usuario.py`).

El lanzador Windows está en `empaque/`. Si el paquete de `dist/` no es válido, extrae `release/ConsolidadoHumanidades-Windows.zip` a `%LOCALAPPDATA%\ConsolidadoHumanidades\app`.

No publique a git desde `build_exe.bat`.

**Actualización** (`core/actualizacion.py`). En el instalable, «Buscar actualización» compara `APP_VERSION` con la rama `Torre` y sustituye el paquete sin borrar `datos/`, `salida/` ni `config.json`. En el código de desarrollo el botón no aparece (`es_paquete_actualizable` es falso).

---

## 15. Convenciones y límites

- Los `.xlsx` de `datos/entrada/` y la `.db` **no** se versionan (datos personales).
- `ArchivosPrueba2026-1.zip` (Excels de prueba, ~19 MB) **sí** se versiona en git normal (< 100 MB).
- `release/ConsolidadoHumanidades-Windows.zip` va con Git LFS (el paquete PyInstaller supera 100 MB). `dist/` no se sube: se regenera con `build_exe.bat`.
- `release/ConsolidadoHumanidades-macOS.zip` y `release/ConsolidadoHumanidades-Linux.zip` son instaladores locales (código + scripts; no incluyen el runtime de Python).
- Identificación es la clave de cruce; un mismo nombre con dos IDs son dos personas; dos IDs con el mismo nombre pueden colapsar en `deduplicar_por_nombre`.
- `bd2` y permanencia **no crean** filas: solo completan IDs que ya salieron de matriculados/becas.
- Un estudiante de `bd12` que no esté en priorizados, alertas o permanencia quedará con esos campos vacíos (el cruce es por documento, no por programa).
- Generar con el Excel fuente abierto: `excel_io` reintenta; en web no abre diálogos Tk (`permitir_seleccionar_otro=False`).
- Host local únicamente; no hay despliegue multiusuario en red ni HTTPS en el diseño actual.

---

## 16. Arranque de desarrollo

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Usuario inicial: `admin` / `admin`. Cárguelo en **Usuarios** en cuanto exista un entorno real.

Para un corte nuevo: Data → subir libros → Generar (admin). Las consultas leen siempre la **última** versión en SQL.
