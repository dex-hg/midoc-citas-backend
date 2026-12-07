PERFILES_POR_ROL = {
    "ADMINISTRADOR": (
        "ADMINISTRADOR",
        "PROMOTOR_BCP",
        "RECEPCION",
        "CLIENTE",
    ),
    "PROMOTOR_BCP": (
        "PROMOTOR_BCP",
        "CLIENTE",
    ),
    "RECEPCION": (
        "RECEPCION",
        "CLIENTE",
    ),
    "DOCTOR": (
        "DOCTOR",
        "CLIENTE",
    ),
    "CLIENTE": (
        "CLIENTE",
    ),
}


def obtener_perfiles(rol):
    return list(PERFILES_POR_ROL.get(rol, ()))


def tiene_permiso(rol, perfil):
    return perfil in PERFILES_POR_ROL.get(rol, ())