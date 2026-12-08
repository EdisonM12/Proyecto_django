from functools import wraps

from django.shortcuts import redirect


def require_role(role, login_url):
    """Restrict a view to a session authenticated for the given role."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.session.get("role") != role:
                return redirect(login_url)
            if role == "student" and not request.session.get("estudiante_id"):
                return redirect(login_url)
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


admin_required = require_role("admin", "app:opciones")
professor_required = require_role("professor", "app:Login_profesor")
student_required = require_role("student", "app:Estudiante_login")


def academic_staff_required(view):
    """Allow academic management views to be used by admins and teachers."""
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        role = request.session.get("role")
        if role in ("admin", "professor"):
            return view(request, *args, **kwargs)
        return redirect("app:Login_profesor")
    return wrapped
