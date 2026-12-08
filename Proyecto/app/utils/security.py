"""Utilidades de contraseñas para los modelos de autenticación propios.

El proyecto no usa ``django.contrib.auth.User``; por eso centralizamos aquí la
verificación de contraseñas. Se aceptan contraseñas heredadas en texto plano:
si coinciden, se reemplazan por un hash seguro en ese mismo momento.
"""

from django.contrib.auth.hashers import check_password, identify_hasher, make_password


def is_hashed(value):
    """Devuelve True si ``value`` tiene el formato de un hash de Django."""
    if not value:
        return False
    try:
        identify_hasher(value)
    except (TypeError, ValueError):
        return False
    return True


def verify_password(instance, raw_password):
    """Verifica la contraseña de ``instance`` y migra texto plano a hash.

    - Si la contraseña guardada ya es un hash, se usa ``check_password``.
    - Si es texto plano (datos antiguos) y coincide, se guarda su hash.
    """
    stored = getattr(instance, "password", "") or ""
    if not raw_password or not stored:
        return False

    if is_hashed(stored):
        return check_password(raw_password, stored)

    if stored == raw_password:
        instance.password = make_password(raw_password)
        instance.save(update_fields=["password"])
        return True

    return False
