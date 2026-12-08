from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from app.models import (
    Administrador,
    Calificacion,
    Curso,
    Estudiante,
    Estudiantes_pendientes,
    Evaluaciones,
    LoginEstudiante,
    LoginProfesor,
    Materia,
    Profesor,
)


DEMO_PASSWORD = "DemoEducacion2026!"


class Command(BaseCommand):
    help = "Crea registros demostrativos sin reemplazar registros existentes. Solo para desarrollo local."

    def handle(self, *args, **options):
        if not settings.DEBUG or connection.vendor != "sqlite":
            raise CommandError(
                "La carga de datos demo solo se permite en SQLite con DEBUG=True."
            )

        admin_available = Administrador._meta.db_table in connection.introspection.table_names()
        admin_created = False

        with transaction.atomic():
            if admin_available:
                _, admin_created = Administrador.objects.get_or_create(
                    email="admin.demo@educacionbasica.test",
                    defaults={"password": make_password(DEMO_PASSWORD)},
                )

            professor_login, professor_login_created = LoginProfesor.objects.get_or_create(
                email="docente.demo@educacionbasica.test",
                defaults={"password": make_password(DEMO_PASSWORD)},
            )
            professor, professor_created = Profesor.objects.get_or_create(
                correo=professor_login.email,
                defaults={
                    "nombre": "María",
                    "apellido": "Vega Demo",
                    "cedula": "0912345675",
                    "fecha_nacimiento": "1985-06-15",
                },
            )
            if professor.login_id not in (None, professor_login.id):
                raise CommandError("El docente de demostración ya tiene otra cuenta asociada.")
            if professor.login_id is None:
                professor.login = professor_login
                professor.save(update_fields=["login"])

            course, course_created = Curso.objects.get_or_create(
                codigo="EB-DEMO5A",
                defaults={
                    "nombre": "Quinto de Básica A",
                    "descripcion": "Curso de demostración para Educación Básica.",
                },
            )

            subjects = []
            for subject_name in ("Matemáticas", "Lengua y Literatura", "Ciencias Naturales"):
                subject, _ = Materia.objects.get_or_create(
                    nombre=subject_name,
                    profesor=professor,
                )
                subjects.append(subject)
            course.materia.add(*subjects)

            student_login, student_login_created = LoginEstudiante.objects.get_or_create(
                email="estudiante.demo@educacionbasica.test",
                defaults={"password": make_password(DEMO_PASSWORD)},
            )
            student, student_created = Estudiante.objects.get_or_create(
                contraseñas=student_login,
                defaults={
                    "nombre": "Alex",
                    "apellido": "Estudiante Demo",
                    "direccion": "Dirección de demostración",
                    "telefono": "0990000001",
                    "cedula": "0923456784",
                    "curso": course,
                },
            )
            if student.curso_id is None:
                student.curso = course
                student.save(update_fields=["curso"])

            grades = ("18.50", "17.00", "19.25")
            evaluations_created = 0
            grades_created = 0
            for subject, grade in zip(subjects, grades):
                evaluation, created = Evaluaciones.objects.get_or_create(
                    materia=subject,
                    curso=course,
                    periodo="2025-2026 · Parcial 1",
                    defaults={"pendiente": False},
                )
                evaluations_created += int(created)
                _, created = Calificacion.objects.get_or_create(
                    estudiante=student,
                    evaluacion=evaluation,
                    defaults={"nota": grade},
                )
                grades_created += int(created)

            _, pending_created = Estudiantes_pendientes.objects.get_or_create(
                email="solicitud.demo@educacionbasica.test",
                defaults={
                    "nombre": "Sam",
                    "apellido": "Solicitud Demo",
                    "direccion": "Dirección de demostración",
                    "telefono": "0990000002",
                    "cedula": "0934567892",
                    "estado": "PENDIENTE",
                    "password": make_password(DEMO_PASSWORD),
                },
            )

        self.stdout.write(self.style.SUCCESS("Datos de demostración listos."))
        if admin_available:
            self.stdout.write("Cuenta administrativa: admin.demo@educacionbasica.test")
        else:
            self.stdout.write(self.style.WARNING(
                "No existe la tabla Administrador en esta base; se omitió la cuenta administrativa."
            ))
        self.stdout.write("Cuentas: docente.demo@educacionbasica.test, estudiante.demo@educacionbasica.test")
        self.stdout.write(f"Contraseña local de demostración: {DEMO_PASSWORD}")
        self.stdout.write(
            "Nuevos registros: "
            f"admin={admin_created}, acceso_docente={professor_login_created}, docente={professor_created}, "
            f"curso={course_created}, acceso_estudiante={student_login_created}, estudiante={student_created}, "
            f"evaluaciones={evaluations_created}, calificaciones={grades_created}, solicitud_pendiente={pending_created}"
        )
