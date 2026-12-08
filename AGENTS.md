# AGENTS.md

## Layout
- Django 5.2 project; real code lives under `Proyecto/` (run commands from there or point `manage.py`).
- `Proyecto/manage.py` (`DJANGO_SETTINGS_MODULE=Proyecto.settings`); project package `Proyecto/Proyecto/`; single app `Proyecto/app/`.
- Templates: `Proyecto/app/templates/{app,estudiante,profesor,curso,eval,calificacion}/`. Static: `Proyecto/app/static/`. Uploads go to `Proyecto/media/`.

## Commands (verified)
- Run dev server: `cd Proyecto && ../.venv/bin/python manage.py runserver 127.0.0.1:8000` (or activate `.venv` at repo root).
- Django checks: `cd Proyecto && ../.venv/bin/python manage.py check`
- Tests: `cd Proyecto && ../.venv/bin/python manage.py test app` (single test: student self-registration posts to `app:Estudiante_login` with `registro-` prefixed fields).
- Migrations: `cd Proyecto && ../.venv/bin/python manage.py migrate` / `makemigrations`. Migration graph is non-linear (two `0004_*` + merge `0006`); inspect before adding migrations.

## Repo-specific notes
- `requirements.txt` is present; there is no `pyproject`/CI/lint config. Python venv is `.venv/` (Python 3.15). `Dockerfile` at repo root is a placeholder, not runnable for this app.
- DB config is env-driven: `Proyecto/Proyecto/settings.py` loads `Proyecto/.env` (git-ignored; see `Proyecto/.env.example`) and uses Postgres if `DATABASE_URL` (or `DB_ENGINE=postgres` + `DB_*`) is set, otherwise falls back to SQLite (`Proyecto/db.sqlite3`, tracked). The old committed Supabase project (`qizpqqmfhzkcrlkfuxon`) no longer exists; use a new/restored Supabase connection string. `db.sqlite3.bak` may be present.
- Auth is custom (not Django `auth.User`). Admin (`Login1`/`Administrador`) and profesor (`Login2`/`LoginProfesor`) passwords are stored as Django hashes; `app/utils/security.py` verifies them and transparently upgrades any legacy plaintext value on successful login. Migration `0014_hash_passwords` hashed existing rows. Student login (`Login3`) uses the same hashed verification. Access is enforced by `app/utils/access.py` decorators using session key `role` (`admin`/`professor`/`student`); login views call `session.flush()` first.
- Student self-registration creates `Estudiantes_pendientes` (PENDIENTE); admin approval (`aceptar_pendiente`) creates `LoginEstudiante` + `Estudiante`. Student session keys: `estudiante_id`, `estudiante_email`.
- URL names/paths are mixed Spanish/English (see `Proyecto/app/urls.py`); some paths are quirky (e.g. `aceptar//<int:id>/`). Match existing names when linking from templates/views.
- When touching student/profesor/admin flows, update both the view and its paired template under `Proyecto/app/templates/`.
