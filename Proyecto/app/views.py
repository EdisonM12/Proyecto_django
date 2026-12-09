from django.contrib import messages
from django.core import signing
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from .models import Estudiante,Evaluaciones, Profesor, Curso, Calificacion, Materia, LoginProfesor, Estudiantes_pendientes, LoginEstudiante
from .forms import Login1, EstudianteForm, EvaluacionesForm, ProfesorForm, CursoForm, CalificacionForm, MateriaForm, Login2, Login3, PendientesForm, PerfilEstudianteForm
from django.contrib.auth import logout
from django.contrib.auth.hashers import make_password
from .utils.decorador import encrypt, decrypt
from django.core.signing import BadSignature, Signer
from .utils.access import admin_required, academic_staff_required, professor_required, student_required

def validar_correo(request):
    email = (request.GET.get('email') or '').strip()
    if not email:
        return JsonResponse({'existe': False})
    existe = (
        LoginEstudiante.objects.filter(email=email).exists()
        or Estudiantes_pendientes.objects.filter(email=email).exists()
    )
    return JsonResponse({'existe': existe})


def login_estudiante(request):

    if request.method == "POST":
        form_type = request.POST.get('form_type', 'login')

        if form_type == 'registro':

            form_registro = PendientesForm(request.POST, prefix='registro')
            form_login = Login3(prefix='login')

            if form_registro.is_valid():
                pendiente = form_registro.save(commit=False)
                pendiente.estado = 'PENDIENTE'
                pendiente.password = make_password(form_registro.cleaned_data['password'])
                pendiente.save()
                messages.success(request, 'Solicitud enviada. Un administrador debe aprobar tu registro antes de iniciar sesión.')
                return redirect('app:Estudiante_login')
            else:
                messages.error(request, "Corrige los campos marcados en el formulario de registro.")
                return render(request, 'estudiante/estudiante_index.html', {
                    'form_login': form_login,
                    'form_registro': form_registro,
                    'active_tab': 'registro'
                })

        else:

            form_login = Login3(request.POST, prefix='login')
            form_registro = PendientesForm(prefix='registro')
            if form_login.is_valid():
                email = form_login.cleaned_data['email']
                password = form_login.cleaned_data['password']

                try:
                    usuario = LoginEstudiante.objects.get(email=email)
                    if usuario.check_password(password):
                        estudiante = Estudiante.objects.filter(contraseñas=usuario).first()
                        if not estudiante:
                            form_login.add_error('email', 'La cuenta todavía no está asociada a un estudiante')
                        else:
                            request.session.flush()
                            request.session['role'] = 'student'
                            request.session['estudiante_id'] = estudiante.id
                            request.session['estudiante_email'] = email
                            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                                return JsonResponse({'ok': True, 'redirect': redirect('app:Estudiante_home').url})
                            return redirect('app:Estudiante_home')
                    else:
                        form_login.add_error('password', 'Contraseña incorrecta')
                except LoginEstudiante.DoesNotExist:
                    form_login.add_error('email', 'Usuario no encontrado')
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'ok': False,
                    'error': 'Correo o contraseña incorrectos. Revisa tus datos e inténtalo otra vez.'
                }, status=400)
            return render(request, 'estudiante/estudiante_index.html', {
                'form_login': form_login,
                'form_registro': form_registro,
                'active_tab': 'login'
            })

    form_login = Login3(prefix='login')
    form_registro = PendientesForm(prefix='registro')

    return render(request, 'estudiante/estudiante_index.html', {
        'form_login': form_login,
        'form_registro': form_registro,
        'active_tab': 'login'
    })
@student_required
def perfil_estudiante(request):
    estudiante_id = request.session.get("estudiante_id")

    if not estudiante_id:
        return redirect("app:Estudiante_login")

    estudiante = Estudiante.objects.get(id=estudiante_id)

    return render(request, "estudiante/perfil.html", {"estudiante": estudiante})


@student_required
def editar_perfil_estudiante(request):
    estudiante = get_object_or_404(Estudiante, id=request.session.get("estudiante_id"))
    form = PerfilEstudianteForm(request.POST or None, instance=estudiante)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tu perfil se actualizó correctamente.")
        return redirect("app:perfil")
    return render(request, "estudiante/editar_perfil.html", {"form": form})

@student_required
def views_notas(request):
    estudiante_id = request.session.get("estudiante_id")

    if not estudiante_id:
        return redirect("app:Estudiante_login")

    estudiante = Estudiante.objects.get(id=estudiante_id)

    calificaciones = estudiante.calificaciones.select_related(
        "evaluacion__materia"
    )

    return render(request, "estudiante/notas.html", {
        "calificaciones": calificaciones,
        "estudiante": estudiante
    })

@student_required
def ver_evaluaciones(request):
    estudiante_id = request.session.get("estudiante_id")

    if not estudiante_id:
        return redirect("app:Estudiante_login")

    estudiante = Estudiante.objects.select_related("curso").get(id=estudiante_id)


    evaluaciones = Evaluaciones.objects.filter(curso=estudiante.curso).select_related("materia")

    return render(request, "estudiante/ver_evaluaciones.html", {
        "estudiante": estudiante,
        "evaluaciones": evaluaciones
    })




@admin_required
def ver_pendientes(request):
    persona = Estudiantes_pendientes.objects.filter(estado="PENDIENTE")
    return render(request, 'estudiante/pendiente.html', {"pendiente":persona})


@admin_required
def rechazar_pendiente(request, id):
    if request.method != "POST":
        return redirect("app:ver_pendiente")
    pendiente = get_object_or_404(Estudiantes_pendientes, id=id, estado="PENDIENTE")
    pendiente.delete()
    messages.success(request, "La solicitud fue rechazada.")
    return redirect("app:ver_pendiente")


def registrar_pendiente(request):
    if request.method == "POST":



        Estudiantes_pendientes.objects.create(
            nombre=request.POST['nombre'],
            apellido=request.POST['apellido'],
            direccion=request.POST['direccion'],
            telefono=request.POST['telefono'],
            cedula = request.POST['cedula'],
            email = request.POST['email'],
            password= make_password(request.POST['password']),
            estado = "PENDIENTE"
        )
        messages.success(request, "Registro realizado")

        return redirect("app:Estudiante_login")

    return render(request, "estudiante/estudiante_index.html")



@admin_required
def aceptar_pendiente(request, id):
    pendiente = get_object_or_404(Estudiantes_pendientes, id=id)
    cursos = Curso.objects.all()

    if request.method == "POST":
        curso_id = request.POST.get('curso')
        curso = get_object_or_404(Curso, id=curso_id) if curso_id else None

        error = None
        if curso is None:
            error = "Selecciona un curso para asignar al estudiante."
        elif not pendiente.email:
            error = "El registro no tiene un correo válido; no se puede crear el acceso."
        elif Estudiante.objects.filter(cedula=pendiente.cedula).exists():
            error = "Ya existe un estudiante con esa cédula."
        elif pendiente.telefono and Estudiante.objects.filter(telefono=pendiente.telefono).exists():
            error = "Ya existe un estudiante con ese teléfono."

        if error:
            messages.error(request, error)
            return render(request, "estudiante/aceptar.html", {
                "pendiente": pendiente,
                "cursos": cursos,
            })

        try:
            with transaction.atomic():
                login, creado = LoginEstudiante.objects.get_or_create(
                    email=pendiente.email,
                    defaults={'password': pendiente.password}
                )

                Estudiante.objects.create(
                    nombre=pendiente.nombre,
                    apellido=pendiente.apellido,
                    direccion=pendiente.direccion,
                    telefono=pendiente.telefono,
                    cedula=pendiente.cedula,
                    curso=curso,
                    contraseñas=login
                )

                pendiente.delete()
        except IntegrityError:
            messages.error(request, "No se pudo aceptar el registro: los datos ya están en uso.")
            return render(request, "estudiante/aceptar.html", {
                "pendiente": pendiente,
                "cursos": cursos,
            })

        messages.success(request, "Registro aceptado correctamente.")
        return redirect("app:ver_pendiente")

    return render(request, "estudiante/aceptar.html", {
        "pendiente": pendiente,
        "cursos": cursos,
    })




@student_required
def home_estudiante(request):
    return render(request, 'estudiante/home_estudiante.html')

def cerrar_sesion(request):
    logout(request)
    return redirect('app:home')


def home(request):

    return render(request, "app/Inicio.html")

@professor_required
def pag_profesor(request):

    return render(request, "profesor/index_profesor.html")

def Login_Admin(request):
    form = Login1()
    if request.method == "POST":
        form = Login1(request.POST)
        if form.is_valid():
            request.session.flush()
            request.session['role'] = 'admin'
            return redirect("app:inicio")

    return render(request, "app/login.html", {"form" : form })

def Login_profesor(request):
    form = Login2()
    if request.method == "POST":
        form = Login2(request.POST)
        if form.is_valid():
            request.session.flush()
            request.session['role'] = 'professor'
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'ok': True, 'redirect': redirect('app:profesor').url})
            return redirect("app:profesor")
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'ok': False,
                'error': 'Correo o contraseña incorrectos. Revisa tus datos e inténtalo otra vez.'
            }, status=400)

    return render(request, "profesor/login_profesor.html", {"form" : form })


@admin_required
def home_page(request):
    profesores = Profesor.objects.all()  # Trae todos los profesores
    return render(request, "app/Home_admin.html", {"profesores": profesores})



# CREAR ESTUDIANTE
@admin_required
def crear_estudiante(request):
    if request.method == "POST":
        form = EstudianteForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("app:listar_estudiantes")
    else:
        form = EstudianteForm()
    return render(request, "app/estudiante_form.html", {"form": form, "accion": "Crear"})


@academic_staff_required
def listar_estudiantes(request):
    estudiantes = Estudiante.objects.all()

    return render(request, "app/listar_estudiantes.html", {
        "estudiantes": estudiantes
    })



@admin_required
def editar_estudiantes(request):
    estudiantes = Estudiante.objects.all()
    return render(request, "app/editar_estudiantes.html", {
        "estudiantes": estudiantes
    })


@admin_required
def editar_estudiantes_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)

    estudiante = get_object_or_404(Estudiante, id=id_real)
    form = EstudianteForm(request.POST or None, instance=estudiante)

    if form.is_valid():
        form.save()
        return redirect("app:editar_estudiantes")

    return render(request, "app/editar_estudiantes_detalle.html", {
        "form": form,
        "estudiante": estudiante
    })



@admin_required
def eliminar_estudiantes(request):
    estudiantes = Estudiante.objects.all()
    return render(request, "app/eliminar_estudiantes.html", {
        "estudiantes": estudiantes
    })
@admin_required
def eliminar_estudiantes_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    estudiante = get_object_or_404(Estudiante, id=id_real)

    if request.method == "POST":
        estudiante.delete()
        return redirect("app:eliminar_estudiantes")

    return render(request, "app/eliminar_estudiantes_detalle.html", {
        "estudiante": estudiante
    })



@admin_required
def crear_curso(request):
    form = CursoForm()

    if request.method == "POST":
        form = CursoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('app:listar_cursos')

    return render(request, 'curso/crear_curso.html', {'form': form})

@academic_staff_required
def listar_cursos(request):
    curso = Curso.objects.all()
    return render(request, "curso/listar_cursos.html", {"curso": curso})

@admin_required
def editar_curso(request):
    curso = Curso.objects.all()
    return render(request, "curso/editar_cursos.html", {
        "curso": curso
    })


@admin_required
def editar_curso_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)

    curso = get_object_or_404(Curso, id=id_real)
    form = CursoForm(request.POST or None, instance=curso)

    if form.is_valid():
        form.save()
        return redirect("app:editar_curso")

    return render(request, "curso/editar_curso_detalle.html", {
        "form": form,
        "curso": curso
    })






@admin_required
def eliminar_curso(request):
    curso = Curso.objects.all()
    return render(request, "curso/eliminar_curso.html", {
        "curso": curso
    })
@admin_required
def eliminar_curso_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    curso = get_object_or_404(Curso, id=id_real)

    if request.method == "POST":
        try:
            curso.delete()
        except ProtectedError:
            messages.error(request, "No se puede eliminar el curso porque tiene estudiantes asignados.")
            return redirect("app:eliminar_curso")
        messages.success(request, "Curso eliminado correctamente.")
        return redirect("app:eliminar_curso")

    return render(request, "curso/eliminar_curso_detalle.html", {
        "curso": curso
    })




@admin_required
def listar_profesores(request):
    profesores = Profesor.objects.all()
    return render(request, "curso/listar_profesor.html", {"profesores": profesores})

@admin_required
def crear_profesor(request):
    form = ProfesorForm()
    if request.method == "POST":
        form = ProfesorForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("app:listar_profesores")
    return render(request, "curso/crear_profesor.html", {"form": form})


@admin_required
def editar_profesor(request):
    profesores = Profesor.objects.all()
    return render(request, "curso/editar_profesor.html", {"profesores": profesores})

@admin_required
def editar_profesor_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    profesor = get_object_or_404(Profesor, id=id_real)
    form = ProfesorForm(request.POST or None, instance=profesor)
    if form.is_valid():
        form.save()
        return redirect("app:editar_profesor")
    return render(request, "curso/editar_profesor_detalle.html", {"form": form, "profesor": profesor})


@admin_required
def eliminar_profesor(request):
    profesores = Profesor.objects.all()
    return render(request, "curso/eliminar_profesor.html", {"profesores": profesores})
@admin_required
def eliminar_profesor_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    profesor = get_object_or_404(Profesor, id=id_real)
    if request.method == "POST":
        profesor.delete()
        return redirect("app:eliminar_profesor")
    return render(request, "curso/eliminar_profesor_detalle.html", {"profesor": profesor})



@academic_staff_required
def listar_evaluacion(request):
    evalua = Evaluaciones.objects.all()
    return render(request, "eval/listar_evaluacion.html", {"evaluaciones": evalua})

@academic_staff_required
def crear_evaluacion(request):
    if request.method == "POST":
        form = EvaluacionesForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("app:crear_evaluacion")
    else:
        form = EvaluacionesForm()
    return render(request, "eval/crear_evaluacion.html", {"form": form, "accion": "Crear"})

@academic_staff_required
def editar_evaluacion(request):
    evaluacion = Evaluaciones.objects.all()
    return render(request, "eval/editar_evaluacion.html", {"evaluacion": evaluacion})

@academic_staff_required
def editar_evaluacion_detalle(request, token):

    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    evaluacion = get_object_or_404(Evaluaciones, id=id_real)
    form = EvaluacionesForm(request.POST or None, instance=evaluacion)
    if form.is_valid():
        form.save()
        return redirect("app:editar_evaluacion")
    return render(request, "eval/editar_evaluacion_detalle.html", {"form": form, "evaluacion": evaluacion})
@academic_staff_required
def eliminar_evaluacion(request):
    evaluacion = Evaluaciones.objects.all()
    return render(request, "eval/eliminar_evaluacion.html", {"evaluacion": evaluacion})
@academic_staff_required
def eliminar_evaluacion_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    evaluacion = get_object_or_404(Evaluaciones, id=id_real)
    if request.method == "POST":
        evaluacion.delete()
        return redirect("app:eliminar_evaluacion")
    return render(request, "eval/eliminar_evaluacion_detalle.html", {"evaluacion": evaluacion})




@academic_staff_required
def listar_calificacion(request):
    calificacion = Calificacion.objects.all()
    return render(request, "calificacion/listar_calificacion.html", {"calificacion": calificacion})

@academic_staff_required
def crear_calificacion(request):
    if request.method == "POST":
        form = CalificacionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("app:listar_calificacion")
    else:
        form = CalificacionForm()
    return render(request, "calificacion/crear_calificacion.html", {"form": form, "accion": "Crear"})

@academic_staff_required
def editar_calificacion(request):
    calificacion = Calificacion.objects.all()
    return render(request, "calificacion/editar_calificacion.html", {"calificacion": calificacion})


@academic_staff_required
def eliminar_calificacion(request):

    calificacion = Calificacion.objects.all()
    return render(request, "calificacion/eliminar_calificacion.html", {"calificacion": calificacion})
@academic_staff_required
def editar_calificacion_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    calificacion = get_object_or_404(Calificacion, id=id_real)
    form = CalificacionForm(request.POST or None, instance=calificacion)

    if form.is_valid():
        form.save()
        return redirect("app:editar_calificacion")  # vuelve a la lista de edición

    return render(
        request,
        "calificacion/editar_calificacion_detalle.html",
        {
            "form": form,
            "calificacion": calificacion
        }
    )
@academic_staff_required
def eliminar_calificacion_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    calificacion = get_object_or_404(Calificacion, id=id_real)
    if request.method == "POST":
        calificacion.delete()
        return redirect("app:eliminar_calificacion")  # vuelve a la lista de eliminar
    return render(request, "calificacion/eliminar_calificacion_detalle.html", {"calificacion": calificacion})





@admin_required
def listar_materia(request):
    materias = Materia.objects.all()
    return render(request, 'app/listar_materia.html', {'materias': materias})

@admin_required
def crear_materia(request):
    if request.method == "POST":
        form = MateriaForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("app:crear_materia")
    else:
        form = MateriaForm()
    return render(request, "app/crear_materia.html", {"form": form, "accion": "Crear"})

@admin_required
def editar_materia(request):
    materia = Materia.objects.all()
    return render(request, "app/editar_materia.html", {"materia": materia})


@admin_required
def eliminar_materia(request):

    materia = Materia.objects.all()
    return render(request, "app/eliminar_materia.html", {"materia": materia})
@admin_required
def editar_materia_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    materia = get_object_or_404(Materia, id=id_real)
    form = MateriaForm(request.POST or None, instance=materia)

    if form.is_valid():
        form.save()
        return redirect("app:editar_materia")

    return render(
        request,
        "app/editar_materia_detalle.html",
        {
            "form": form,
            "materia": materia
        }
    )
@admin_required
def eliminar_materia_detalle(request, token):
    try:
        id_real = signing.loads(token)
    except signing.BadSignature:
        return HttpResponse("Token inválido", status=400)
    materia = get_object_or_404(Materia, id=id_real)
    if request.method == "POST":
        materia.delete()
        return redirect("app:eliminar_materia")
    return render(request, "app/eliminar_materia_detalle.html", {"materia": materia})



