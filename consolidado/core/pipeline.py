"""
Pipeline: de los Excel fuente al consolidado (DataFrame + Excel + versión SQL).

Entradas típicas: generar_dataframe_consolidado (solo memoria) y
ejecutar_consolidado (guarda Excel y llama a guardar_version).
carpeta_fuentes aísla Datos antiguos (historico) de datos/entrada.
persistir_config=False en histórico para no pisar la config viva.
"""
from __future__ import annotations

from datetime import date, datetime
from consolidado.paths import PROJECT_ROOT
from pathlib import Path

import polars as pl

from consolidado.config.settings import (
    carpeta_excels,
    columnas_propias_documentos,
    construir_columnas_salida,
    guardar_config,
)
from consolidado.core.alertas import _aplicar_alertas, _cargar_alertas_cfg
from consolidado.core.alertas_propias import aplicar_alertas_propias
from consolidado.core.archivos import (
    _limpiar_becas_programa_no_permitido,
    _tipo_libro_desde_nombre,
    preparar_archivo,
    procesar_tabla_priorizados_con_recuperacion,
)
from consolidado.core.columnas import alinear_dataframe_salida, aliases_para_slot, usando_aliases
from consolidado.core.constants import (
    COLUMNAS_EXCLUIDAS_LISTADO,
    COLUMNAS_PUNTAJE_COMPONENTES,
    COL_REPITIENDO,
    _TIPOS_FUENTE_AUXILIARES,
    aplicar_config,
    columnas_materia_horario,
    es_columna_materia_horario,
    max_materias_en_dataframe,
)
from consolidado.core.documentos import _unir_documentos_adicionales
from consolidado.core.excel_io import abrir_archivo_en_sistema
from consolidado.core.export import guardar_excel_consolidado
from consolidado.core.fusion import asegurar_identificacion_unica, fusionar_por_id
from consolidado.core.priorizado_enriquecido import (
    _cargar_priorizado_enriquecido_cfg,
    aplicar_priorizado_enriquecido,
)
from consolidado.core.prioridad import aplicar_prioridad
from consolidado.core.priorizados import (
    aplicar_priorizados_propios,
    cargar_priorizados_internos_psi,
    _unificar_priorizados_propios,
)
from consolidado.core.repetidas import _cargar_materias_repetidas_cfg, _cargar_repitiendo_cfg, aplicar_repitiendo
from consolidado.core.normalizacion import normalizar_id
from consolidado.core.permanencia import aplicar_permanencia, completar_cohorte_por_ingreso
from consolidado.storage.alertas_fuente import aplicar_alertas_descartadas
from consolidado.storage.alertas_propias import cargar_alertas_propias
from consolidado.storage.ediciones import COLUMNAS_EDITABLES, aplicar_ediciones_columnas, cargar_ediciones
from consolidado.storage.estudiantes_manuales import aplicar_estudiantes_manuales
from consolidado.storage.db import (
    guardar_version,
    nombre_excel_version,
    periodo_desde_fecha,
)
from consolidado.storage.periodos import periodo_de_consolidado
from consolidado.storage.priorizados import cargar_priorizados_propios


def _carpeta_salida(cfg: dict, base: Path) -> Path:
    rel = cfg.get("salida", {}).get("ruta", "salida/estudiantes_consolidado.xlsx")
    ruta = Path(rel)
    if ruta.suffix.lower() in {".xlsx", ".xlsm", ".xls"}:
        carpeta = (base / ruta).parent if not ruta.is_absolute() else ruta.parent
    else:
        carpeta = base / ruta if not ruta.is_absolute() else ruta
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def _aplicar_ediciones_ficha(consolidado: pl.DataFrame, base: Path) -> pl.DataFrame:
    if consolidado.is_empty() or "Identificación" not in consolidado.columns:
        return consolidado
    ediciones = cargar_ediciones(base)
    if not ediciones:
        return consolidado
    idents = [normalizar_id(v) for v in consolidado["Identificación"].to_list()]
    presentes = {
        col: consolidado[col].to_list()
        for col in COLUMNAS_EDITABLES
        if col in consolidado.columns
    }
    cambios = aplicar_ediciones_columnas(idents, presentes, ediciones)
    if not cambios:
        return consolidado
    exprs = []
    for col, vals in cambios.items():
        textos = []
        for v in vals:
            if v is None:
                textos.append(None)
            elif isinstance(v, bool):
                textos.append("Sí" if v else "No")
            else:
                textos.append(str(v))
        exprs.append(pl.Series(col, textos, dtype=pl.Utf8).alias(col))
    return consolidado.with_columns(exprs)


def resolver_destino_versionado(
    cfg: dict,
    base: Path,
    *,
    fecha_version: date | None = None,
    salida_explicita: Path | None = None,
    periodo: str | None = None,
) -> tuple[Path, str, date]:
    """
    Destino Excel con periodo académico (el de los estudiantes) y fecha de corte.
    Si no hay periodo en los datos, usa ene–jun → YYYY-1 / jul–dic → YYYY-2.
    """
    fecha_version = fecha_version or date.today()
    periodo = (periodo or "").strip() or periodo_desde_fecha(fecha_version)
    if salida_explicita is not None:
        destino = Path(salida_explicita)
        if destino.suffix.lower() not in {".xlsx", ".xlsm", ".xls"}:
            destino = destino / nombre_excel_version(periodo, fecha_version)
        destino.parent.mkdir(parents=True, exist_ok=True)
        return destino, periodo, fecha_version

    carpeta = _carpeta_salida(cfg, base)
    nombre = nombre_excel_version(periodo, fecha_version)
    destino = carpeta / nombre
    if destino.exists():
        hora = datetime.now().strftime("%H%M%S")
        destino = carpeta / nombre_excel_version(periodo, fecha_version, sufijo_hora=hora)
    return destino, periodo, fecha_version


def generar_dataframe_consolidado(
    cfg: dict | None = None,
    *,
    base: Path | None = None,
    archivos: list[Path] | None = None,
    carpeta_fuentes: Path | None = None,
    dialogo_recuperacion: bool = False,
) -> tuple[pl.DataFrame, int]:
    """Arma el consolidado en memoria (sin guardar Excel).

    dialogo_recuperacion abre Tk solo en el escritorio. En la web y en
    Mac/Linux sin pantalla un fallo de lectura se informa, no abre un diálogo.
    """
    base = base or PROJECT_ROOT
    cfg = aplicar_config(cfg, base)

    carpeta = Path(carpeta_fuentes) if carpeta_fuentes else carpeta_excels(cfg, base)
    if archivos is None:
        archivos_por_slot: list[tuple[dict, Path]] = []
        for slot in cfg.get("archivos_fuente", []):
            p = carpeta / slot.get("nombre_guardado", "")
            if p.is_file():
                archivos_por_slot.append((slot, p))
        if not any(
            slot.get("tipo") not in _TIPOS_FUENTE_AUXILIARES and slot.get("tipo") != "bd2"
            for slot, _ in archivos_por_slot
        ):
            raise ValueError(
                "No hay archivos cargados. Use «Cargar Excels» en la interfaz "
                f"o copie los libros en {carpeta}."
            )
    else:
        archivos_por_slot = []
        for indice, p in enumerate(archivos):
            slot = (
                cfg["archivos_fuente"][indice]
                if indice < len(cfg.get("archivos_fuente", []))
                else {"tipo": _tipo_libro_desde_nombre(p), "titulo": p.name}
            )
            archivos_por_slot.append((slot, p))

    partes: list[pl.DataFrame] = []
    tipos_partes: list[str] = []
    horarios_partes: list[pl.DataFrame] = []
    priorizados: pl.DataFrame | None = None
    max_materias = 1

    for slot, p in archivos_por_slot:
        etiqueta = slot.get("titulo", p.name)
        tipo = slot.get("tipo") or _tipo_libro_desde_nombre(p)
        hoja = slot.get("hoja")
        with usando_aliases(aliases_para_slot(slot)):
            if tipo in _TIPOS_FUENTE_AUXILIARES:
                continue
            if tipo == "bd2":
                priorizados, _ = procesar_tabla_priorizados_con_recuperacion(
                    p,
                    etiqueta,
                    tipo=tipo,
                    hoja=hoja,
                    permitir_seleccionar_otro=dialogo_recuperacion,
                )
                continue
            df_listado, df_horarios, _ = preparar_archivo(
                p,
                etiqueta,
                tipo=tipo,
                hoja=hoja,
                permitir_seleccionar_otro=dialogo_recuperacion,
            )
            max_materias = max(max_materias, max_materias_en_dataframe(df_horarios))
            partes.append(df_listado)
            tipos_partes.append(tipo)
            if df_horarios.height > 0:
                horarios_partes.append(df_horarios)

    columnas_listado = construir_columnas_salida(cfg, 1)
    extras_doc = columnas_propias_documentos(cfg)
    columnas_listado = [
        c
        for c in columnas_listado
        if c not in extras_doc
        and not es_columna_materia_horario(c)
        and c not in COLUMNAS_EXCLUIDAS_LISTADO
        and c not in COLUMNAS_PUNTAJE_COMPONENTES
        and c not in ("Puntaje prioridad", "Nivel prioridad", "Detalle prioridad")
        and c != COL_REPITIENDO
    ]
    columnas_materias = columnas_materia_horario(max_materias)
    partes = [alinear_dataframe_salida(df, columnas_listado) for df in partes]

    consolidado = fusionar_por_id(
        partes,
        horarios_partes,
        priorizados=priorizados,
        columnas_listado=columnas_listado,
        columnas_materias=columnas_materias,
        tipos_partes=tipos_partes,
    )
    # Documentos, permanencia y priorizados no crean filas: solo completan
    # identificaciones que ya salieron de matriculados. La prioridad va al final.
    # Datos antiguos (carpeta_fuentes) no mezcla marcas globales ni altas manuales.
    consolidado = _unir_documentos_adicionales(consolidado, cfg, base, carpeta=carpeta)
    consolidado = aplicar_permanencia(consolidado, cfg, base, carpeta=carpeta)
    consolidado = completar_cohorte_por_ingreso(consolidado)
    consolidado = _limpiar_becas_programa_no_permitido(consolidado)
    consolidado = aplicar_priorizado_enriquecido(
        consolidado, _cargar_priorizado_enriquecido_cfg(cfg, base, carpeta=carpeta)
    )
    consolidado = _aplicar_alertas(consolidado, _cargar_alertas_cfg(cfg, base, carpeta=carpeta))
    if carpeta_fuentes is None:
        consolidado = aplicar_alertas_descartadas(consolidado, base)
        consolidado = aplicar_alertas_propias(consolidado, cargar_alertas_propias(base))
        propios_sql = cargar_priorizados_propios(base)
    else:
        propios_sql = []

    propios = _unificar_priorizados_propios(
        propios_sql,
        cargar_priorizados_internos_psi(cfg, base, carpeta=carpeta),
    )
    consolidado = aplicar_priorizados_propios(consolidado, propios)
    consolidado = asegurar_identificacion_unica(consolidado)
    consolidado = aplicar_repitiendo(
        consolidado, _cargar_repitiendo_cfg(cfg, base, carpeta=carpeta)
    )
    ids_propios = {
        normalizar_id(p.get("identificacion", ""))
        for p in propios
        if normalizar_id(p.get("identificacion", ""))
    }
    consolidado = aplicar_prioridad(consolidado, ids_propios)
    if carpeta_fuentes is None:
        consolidado = aplicar_estudiantes_manuales(consolidado, base)
        consolidado = _aplicar_ediciones_ficha(consolidado, base)
    return consolidado, max_materias


def ejecutar_consolidado(
    cfg: dict | None = None,
    *,
    base: Path | None = None,
    archivos: list[Path] | None = None,
    carpeta_fuentes: Path | None = None,
    salida: Path | None = None,
    abrir: bool = True,
    preguntar_sobrescribir: bool = False,
    parent=None,
    fecha_version: date | None = None,
    guardar_en_db: bool = True,
    persistir_config: bool = True,
    notas: str | None = None,
) -> tuple[pl.DataFrame, Path]:
    """
    Procesa fuentes, guarda una nueva versión en SQL y genera el Excel
    con nombre ``estudiantes_consolidado_{periodo}_{fecha}.xlsx``.
    Cada generación es un registro nuevo; no se sobrescriben versiones previas.
    """
    del preguntar_sobrescribir  # compatibilidad API; el versionado ya no sobrescribe
    base = base or PROJECT_ROOT
    cfg = aplicar_config(cfg, base)
    consolidado, max_materias = generar_dataframe_consolidado(
        cfg,
        base=base,
        archivos=archivos,
        carpeta_fuentes=carpeta_fuentes,
        dialogo_recuperacion=parent is not None,
    )
    materias_repetidas = _cargar_materias_repetidas_cfg(
        cfg, base, carpeta=carpeta_fuentes
    )

    destino, periodo, fecha_v = resolver_destino_versionado(
        cfg,
        base,
        fecha_version=fecha_version,
        salida_explicita=salida,
        periodo=periodo_de_consolidado(consolidado),
    )
    destino = guardar_excel_consolidado(
        consolidado,
        destino,
        cfg=cfg,
        num_materias=max_materias,
        materias_repetidas=materias_repetidas,
    )

    if persistir_config and carpeta_fuentes is None:
        try:
            rel_carpeta = destino.parent.resolve().relative_to(base.resolve())
            cfg.setdefault("salida", {})["ruta"] = (rel_carpeta / "estudiantes_consolidado.xlsx").as_posix()
            guardar_config(cfg, base)
        except ValueError:
            pass

    if guardar_en_db:
        guardar_version(
            consolidado,
            base=base,
            fecha_version=fecha_v,
            periodo=periodo,
            num_materias=max_materias,
            ruta_excel=destino,
            notas=(notas or "").strip() or f"Consolidado generado · periodo {periodo}",
        )

    if abrir:
        abrir_archivo_en_sistema(destino, parent=parent)
    return consolidado, destino
