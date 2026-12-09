from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from .models import Curso, Profesor, Administrador, Estudiante, Evaluaciones, Calificacion, Materia, LoginProfesor, LoginEstudiante, Estudiantes_pendientes

import re
from datetime import date

MAX_EVALUATION_FILE_SIZE = 10 * 1024 * 1024

class CursoForm(forms.ModelForm):
    class Meta:
        model = Curso
        fields = ["codigo","nombre","descripcion","materia"]

    def clean(self):
        cleaned = super().clean()
        codigo = cleaned.get("codigo")
        nombre = cleaned.get("nombre")

        if codigo and nombre:
            if codigo.lower() == nombre.lower():
                raise forms.ValidationError("El código no puede ser igual al nombre del curso.")

        return cleaned

    def clean_codigo(self):
        codigo = self.cleaned_data["codigo"].strip()
        if len(codigo) == 0:
            raise forms.ValidationError("Este campo no puede estar vacío")
        if len(codigo) < 3:
            raise forms.ValidationError("El código debe tener al menos 3 dígitos ")
        if len(codigo) > 8:
            raise forms.ValidationError("El código no puede tener más de 8 dígitos")
        if not re.match(r'^[A-Za-z0-9\-]+$', codigo):
            raise forms.ValidationError("El código solo puede contener letras, números y guiones.")
        qs = Curso.objects.filter(codigo__iexact=codigo)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Este código ya está registrado en otro curso.")

        return codigo


    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if len(nombre) == 0:
            raise forms.ValidationError("Este campo no puede estar vacío")
        if nombre.isdigit():
            raise forms.ValidationError("El nombre no puede ser solo números")
        return nombre

    def clean_descripcion(self):
        descripcion = self.cleaned_data["descripcion"].strip()
        if descripcion and len(descripcion) < 10:
            raise forms.ValidationError("La descripción debe ser más específica")
        return descripcion

class ProfesorForm(forms.ModelForm):
    fecha_nacimiento = forms.DateField(
        input_formats=['%d/%m/%Y'],  # día/mes/año
        widget=forms.DateInput(format='%d/%m/%Y')
    )
    class Meta:
        model = Profesor
        fields = ["nombre","apellido","cedula","correo","fecha_nacimiento"]
    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if len(nombre) == 0:
            raise forms.ValidationError("Este campo no puede estar vacío")
        if nombre.isdigit():
            raise forms.ValidationError("El nombre no puede ser solo números")
        return nombre
    def clean_apellido(self):
        apellido = self.cleaned_data["apellido"].strip()
        if len(apellido) == 0:
            raise forms.ValidationError("Este campo no puede estar vacío")
        if apellido.isdigit():
            raise forms.ValidationError("El nombre no puede ser solo números")
        return apellido

    def clean_cedula(self):
        cedula = (self.cleaned_data.get('cedula') or '').strip()


        if len(cedula) != 10:
            raise forms.ValidationError("La cédula debe tener exactamente 10 dígitos.")


        if not cedula.isdigit():
            raise forms.ValidationError("La cédula debe contener solo números.")


        coeficientes = [2, 1, 2, 1, 2, 1, 2, 1, 2]
        total = 0
        for i in range(9):
            val = int(cedula[i]) * coeficientes[i]
            if val >= 10:
                val -= 9
            total += val
        modulo = total % 10
        verificador = 0 if modulo == 0 else 10 - modulo
        if verificador != int(cedula[9]):
            raise forms.ValidationError("Cédula inválida.")


        qs = Profesor.objects.filter(cedula=cedula)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Esta cédula ya está registrada.")

        return cedula

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo or len(correo.strip()) == 0:
            raise forms.ValidationError("El correo no puede estar vacío")
        if "@" not in correo:
            raise forms.ValidationError("El correo debe contener '@'")
        if "." not in correo:
            raise forms.ValidationError("El correo debe contener un dominio válido (ejemplo: .com)")


        qs = self.Meta.model.objects.filter(correo=correo)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError("Este correo ya está registrado")

        return correo

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data.get('fecha_nacimiento')
        if not fecha:
            raise forms.ValidationError("Debes ingresar una fecha de nacimiento.")

        hoy = date.today()

        if fecha > hoy:
            raise forms.ValidationError("La fecha de nacimiento no puede ser futura.")


        edad = hoy.year - fecha.year - ((hoy.month, hoy.day) < (fecha.month, fecha.day))
        if edad < 18:
            raise forms.ValidationError("El profesor debe tener al menos 18 años.")
        if edad > 80:
            raise forms.ValidationError("Edad no válida.")

        return fecha

    def clean_materia(self):
        materia = self.cleaned_data.get('materia')
        if not materia:
            raise forms.ValidationError("El campo materia no puede estar vacío.")
        return materia

class Login3(forms.Form):
    email = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ej: 202410230',
             'id':'login_es',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'input-group input',
                                          'placeholder': 'Contraseña',
                                          'id':'password'}),

    )



class Login1(forms.Form):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'input-group input', 'placeholder': 'Correo electrónico'})
    )

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'input-group input', 'placeholder': 'Contraseña'})
    )

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")

        if email and password:
            usuario = Administrador.objects.filter(email=email).first()
            if not usuario or not usuario.check_password(password):
                raise forms.ValidationError("Correo o contraseña incorrectos")

        return cleaned
class Login2(forms.Form):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'input-group input', 'placeholder': 'Correo electrónico'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'input-group input', 'placeholder': 'Contraseña'})
    )

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")

        if email and password:
            usuario = LoginProfesor.objects.filter(email=email).first()
            if not usuario or not usuario.check_password(password):
                raise forms.ValidationError("Correo o contraseña incorrectos")
        return cleaned





class PendientesForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Crea una contraseña segura'
        }),
        label="Contraseña"
    )

    class Meta:
        model = Estudiantes_pendientes
        fields = ['nombre', 'apellido', 'email', 'direccion', 'telefono', 'cedula']
        widgets = {
            'nombre': forms.TextInput(attrs={'placeholder': 'Tu nombre'}),
            'apellido': forms.TextInput(attrs={'placeholder': 'Tu apellido'}),
            'email': forms.EmailInput(attrs={'placeholder': 'correo@ejemplo.com', 'id': 'email'}),
            'direccion': forms.TextInput(attrs={'placeholder': 'Tu dirección'}),
            'cedula': forms.TextInput(attrs={'placeholder': 'Tu cedula'}),
            'telefono': forms.TextInput(attrs={'placeholder': '0999999999'}),
        }

    def _excluir_actual(self, qs):
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        return qs

    def clean_email(self):
        correo = (self.cleaned_data.get("email") or "").strip()
        if not correo:
            raise forms.ValidationError("El correo es obligatorio.")

        existe_login = LoginEstudiante.objects.filter(email__iexact=correo).exists()
        existe_pendiente = self._excluir_actual(
            Estudiantes_pendientes.objects.filter(email__iexact=correo)
        ).exists()

        if existe_login or existe_pendiente:
            raise forms.ValidationError("Correo o usuario ya existente")
        return correo

    def clean_cedula(self):
        cedula = (self.cleaned_data.get("cedula") or "").strip()
        if not cedula.isdigit():
            raise forms.ValidationError("La cédula debe contener solo números.")
        if len(cedula) != 10:
            raise forms.ValidationError("La cédula debe tener exactamente 10 dígitos.")

        existe_estudiante = Estudiante.objects.filter(cedula=cedula).exists()
        existe_pendiente = self._excluir_actual(
            Estudiantes_pendientes.objects.filter(cedula=cedula)
        ).exists()

        if existe_estudiante or existe_pendiente:
            raise forms.ValidationError("Esta cédula ya está registrada.")
        return cedula

    def clean_telefono(self):
        telefono = (self.cleaned_data.get("telefono") or "").strip()
        if not telefono.isdigit():
            raise forms.ValidationError("El teléfono debe tener solo números.")
        if len(telefono) != 10:
            raise forms.ValidationError("El teléfono debe tener exactamente 10 dígitos.")

        existe_estudiante = Estudiante.objects.filter(telefono=telefono).exists()
        existe_pendiente = self._excluir_actual(
            Estudiantes_pendientes.objects.filter(telefono=telefono)
        ).exists()

        if existe_estudiante or existe_pendiente:
            raise forms.ValidationError("Este teléfono ya está registrado.")
        return telefono


class EstudianteForm(forms.ModelForm):
    class Meta:
        model = Estudiante
        fields = ['nombre', 'apellido', 'direccion', 'telefono', 'cedula' ]

    def clean_cedula(self):
        cedula = (self.cleaned_data.get('cedula') or '').strip()


        if len(cedula) != 10:
            raise forms.ValidationError("La cédula debe tener exactamente 10 dígitos.")


        if not cedula.isdigit():
            raise forms.ValidationError("La cédula debe contener solo números.")


        coeficientes = [2, 1, 2, 1, 2, 1, 2, 1, 2]
        total = 0
        for i in range(9):
            val = int(cedula[i]) * coeficientes[i]
            if val >= 10:
                val -= 9
            total += val
        modulo = total % 10
        verificador = 0 if modulo == 0 else 10 - modulo
        if verificador != int(cedula[9]):
            raise forms.ValidationError("Cédula inválida.")

        qs = Estudiante.objects.filter(cedula=cedula)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Esta cédula ya está registrada.")

        return cedula

    def clean_telefono(self):
        telefono = str(self.cleaned_data.get("telefono"))

        if not telefono.isdigit():
            raise forms.ValidationError("El teléfono debe tener solo números.")
        if len(telefono) != 10:
            raise forms.ValidationError("El teléfono debe tener exactamente 10 dígitos.")

        qs = Estudiante.objects.filter(telefono=telefono)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Este teléfono ya está registrado.")

        return telefono

class EvaluacionesForm(forms.ModelForm):
    class Meta:
        model = Evaluaciones
        fields = ['materia', 'periodo', 'pendiente', 'archivo', 'curso']

    def clean_materia(self):
        materia = self.cleaned_data.get("materia")
        if not materia:
            raise forms.ValidationError("Debe seleccionar una materia.")
        return materia

    def clean_periodo(self):
        periodo = self.cleaned_data.get("periodo")

        if not periodo or periodo.strip() == "":
            raise forms.ValidationError("El periodo no puede estar vacío.")

        return periodo

    def clean_archivo(self):
        archivo = self.cleaned_data.get("archivo")

        if not archivo or not isinstance(archivo, UploadedFile):
            return archivo

        if not archivo.name.lower().endswith(".pdf"):
            raise forms.ValidationError("Solo se permiten archivos PDF.")

        if archivo.size > MAX_EVALUATION_FILE_SIZE:
            raise forms.ValidationError("El archivo PDF no puede superar los 10 MB.")

        header = archivo.read(5)
        archivo.seek(0)
        if header != b"%PDF-":
            raise forms.ValidationError("El contenido del archivo no parece ser un PDF válido.")

        return archivo

class CalificacionForm(forms.ModelForm):
    class Meta:
        model = Calificacion
        fields = ['estudiante', 'evaluacion', 'nota']

    def clean_nota(self):
        nota = self.cleaned_data.get("nota")

        if nota is None:
            raise forms.ValidationError("La nota es obligatoria.")

        if nota < 0 or nota > 20:
            raise forms.ValidationError("La nota debe estar entre 0 y 20.")

        return nota

    def clean(self):
        cleaned_data = super().clean()
        estudiante = cleaned_data.get("estudiante")
        evaluacion = cleaned_data.get("evaluacion")

        if estudiante and evaluacion:
            qs = Calificacion.objects.filter(estudiante=estudiante, evaluacion=evaluacion)


            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)

            if qs.exists():
                raise forms.ValidationError(
                    "Este estudiante ya tiene una calificación para esta evaluación."
                )

        return cleaned_data

class MateriaForm(forms.ModelForm):
    class Meta:
        model = Materia
        fields = ['nombre', 'profesor']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'profesor': forms.Select(attrs={'class': 'form-control'}),
        }


class PerfilEstudianteForm(forms.ModelForm):
    class Meta:
        model = Estudiante
        fields = ['nombre', 'apellido', 'direccion', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_telefono(self):
        return self.cleaned_data.get('telefono') or None
