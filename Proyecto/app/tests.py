from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from app.models import Estudiantes_pendientes
from django.contrib.auth.hashers import identify_hasher
from unittest.mock import patch
from app.forms import EvaluacionesForm, MAX_EVALUATION_FILE_SIZE


class RegistrarEstudianteTest(TestCase):

    def test_registrar_estudiante(self):
        data = {
            'form_type': 'registro',
            'registro-nombre': 'Edison',
            'registro-apellido': 'Matute',
            'registro-direccion': 'Guayaquil',
            'registro-telefono': '0987654321',
            'registro-cedula': '1234567890',
            'registro-email': 'edison@test.com',
            'registro-password': '12345',
        }

        response = self.client.post(reverse('app:Estudiante_login'), data)

        self.assertEqual(Estudiantes_pendientes.objects.count(), 1)

        estudiante = Estudiantes_pendientes.objects.first()
        self.assertEqual(estudiante.nombre, 'Edison')
        identify_hasher(estudiante.password)

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("app:Estudiante_login"))


class AccessControlTest(TestCase):
    @patch("app.views.Login1")
    def test_admin_login_starts_admin_session(self, login_form):
        login_form.return_value.is_valid.return_value = True
        login_form.return_value.cleaned_data = {"email": "admin@example.com", "password": "secret"}

        response = self.client.post(reverse("app:opciones"), {})

        self.assertRedirects(response, reverse("app:inicio"))
        self.assertEqual(self.client.session["role"], "admin")

    @patch("app.views.Login2")
    def test_professor_login_starts_professor_session(self, login_form):
        login_form.return_value.is_valid.return_value = True
        login_form.return_value.cleaned_data = {"email": "teacher@example.com", "password": "secret"}

        response = self.client.post(reverse("app:Login_profesor"), {})

        self.assertRedirects(response, reverse("app:profesor"))
        self.assertEqual(self.client.session["role"], "professor")

    def test_admin_area_redirects_anonymous_visitors_to_admin_login(self):
        response = self.client.get(reverse("app:listar_estudiantes"))
        self.assertRedirects(response, reverse("app:opciones"))

    def test_admin_area_rejects_student_session(self):
        session = self.client.session
        session["role"] = "student"
        session["estudiante_id"] = 999
        session.save()

        response = self.client.get(reverse("app:listar_estudiantes"))
        self.assertRedirects(response, reverse("app:opciones"))

    def test_student_home_requires_student_session(self):
        response = self.client.get(reverse("app:Estudiante_home"))
        self.assertRedirects(response, reverse("app:Estudiante_login"))

    def test_professor_home_requires_professor_session(self):
        response = self.client.get(reverse("app:profesor"))
        self.assertRedirects(response, reverse("app:Login_profesor"))


class EvaluationUploadValidationTest(SimpleTestCase):
    def clean_uploaded_file(self, uploaded_file):
        form = EvaluacionesForm()
        form.cleaned_data = {"archivo": uploaded_file}
        return form.clean_archivo()

    def test_rejects_file_with_non_pdf_extension(self):
        uploaded = SimpleUploadedFile("exam.txt", b"%PDF-1.7")
        with self.assertRaises(ValidationError):
            self.clean_uploaded_file(uploaded)

    def test_rejects_pdf_extension_when_content_is_not_pdf(self):
        uploaded = SimpleUploadedFile("exam.pdf", b"not a PDF")
        with self.assertRaises(ValidationError):
            self.clean_uploaded_file(uploaded)

    def test_rejects_pdf_larger_than_ten_megabytes(self):
        uploaded = SimpleUploadedFile(
            "large.pdf", b"%PDF-" + b"0" * MAX_EVALUATION_FILE_SIZE
        )
        with self.assertRaises(ValidationError):
            self.clean_uploaded_file(uploaded)

    def test_accepts_pdf_signature(self):
        uploaded = SimpleUploadedFile("exam.pdf", b"%PDF-1.7 sample")
        self.assertEqual(self.clean_uploaded_file(uploaded), uploaded)
