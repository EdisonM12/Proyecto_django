from django.contrib.auth.hashers import identify_hasher, make_password
from django.db import migrations


def _es_hash(value):
    if not value:
        return False
    try:
        identify_hasher(value)
    except (TypeError, ValueError):
        return False
    return True


def hashear_passwords(apps, schema_editor):
    """Reemplaza contraseñas en texto plano por hashes seguros.

    Se revisan los cuatro modelos que guardan credenciales. La tabla del
    administrador es ``managed = False``, por eso se comprueba primero que
    exista antes de consultarla.
    """
    tablas = set(schema_editor.connection.introspection.table_names())

    for model_name in (
        "Administrador",
        "LoginProfesor",
        "LoginEstudiante",
        "Estudiantes_pendientes",
    ):
        Modelo = apps.get_model("app", model_name)
        tabla = Modelo._meta.db_table
        if tabla not in tablas:
            continue

        for obj in Modelo.objects.all().iterator():
            password = getattr(obj, "password", None)
            if password and not _es_hash(password):
                obj.password = make_password(password)
                obj.save(update_fields=["password"])


def sin_operacion(apps, schema_editor):
    # No se puede revertir un hash a texto plano de forma segura.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0013_profesor_fecha_nacimiento"),
    ]

    operations = [
        migrations.RunPython(hashear_passwords, sin_operacion),
    ]
