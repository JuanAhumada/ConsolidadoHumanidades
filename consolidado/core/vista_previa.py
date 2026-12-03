"""Campos de cada tipo de Excel que la web deja editar en Data."""

from __future__ import annotations

_CAMPOS_LISTADO = [
    "identificacion",
    "nombre_estudiante",
    "fecha_nacimiento",
    "telefono_celular",
    "programa",
    "correo_institucional",
    "correo_personal",
    "periodo_ingreso",
    "periodo_actual",
    "periodo_ultima_matricula",
    "reintegros",
    "lugar_nacimiento",
    "lugar_residencia",
    "direccion_residencia",
]
_CAMPOS_BECAS = [
    "identificacion",
    "programa",
    "total_beca",
    "tipo_beca_credito",
    "funcionario_beca",
]
_CAMPOS_ID = ["identificacion"]

CAMPOS_POR_TIPO: dict[str, list[str]] = {
    "bd1": _CAMPOS_LISTADO,
    "bd12": _CAMPOS_LISTADO,
    "bd3": _CAMPOS_BECAS,
    "bd2": _CAMPOS_ID,
    "bd_rep": _CAMPOS_ID,
    "bd_alertas_com": _CAMPOS_ID,
    "bd_alertas_psi": _CAMPOS_ID,
    "bd_prio_psi": _CAMPOS_ID,
    "bd_prio_lic": _CAMPOS_ID,
    "bd_permanencia": _CAMPOS_ID,
    "bd_graduacion": _CAMPOS_ID,
}


def campos_editables_tipo(tipo: str) -> list[str]:
    return list(CAMPOS_POR_TIPO.get(tipo or "", _CAMPOS_ID))
