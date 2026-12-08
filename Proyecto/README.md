# Sistema de gestión académica

Aplicación web Django para gestionar estudiantes, profesores, cursos, materias, evaluaciones y calificaciones. Incluye solicitudes de inscripción estudiantil que requieren aprobación administrativa y vistas para que el estudiante consulte notas y evaluaciones.

## Tecnologías

- Python 3.15
- Django 5.2
- SQLite para desarrollo local; PostgreSQL opcional mediante variables de entorno
- Plantillas Django y CSS para la interfaz

## Organización del código

```text
Proyecto/
├── manage.py
├── Proyecto/                 # Ajustes y configuración del proyecto Django
├── app/
│   ├── management/commands/   # Comandos de administración, incluida la carga demo
│   ├── migrations/            # Cambios versionados del esquema
│   ├── static/
│   │   ├── css/shared/        # Estilos compartidos y paneles
│   │   ├── css/profesor/      # Estilos específicos del módulo docente
│   │   └── img/               # Imágenes de la interfaz
│   ├── templates/             # Plantillas agrupadas por módulo
│   ├── templatetags/          # Etiquetas personalizadas de Django
│   ├── utils/                 # Acceso y utilidades de seguridad
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── media/pdfs/                # Archivos subidos por la aplicación
├── requirements.txt
└── README.md
```

## Preparación local

Desde este directorio, crea y activa un entorno virtual, instala las dependencias y aplica las migraciones:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test app
python manage.py runserver 127.0.0.1:8000
```

En Windows, activa el entorno con `.venv\Scripts\activate`.

## Configuración

Sin configuración adicional se utiliza `db.sqlite3`. Para PostgreSQL, copia `.env.example` a `.env` y define `DATABASE_URL` o las variables `DB_*`.

Antes de desplegar, configura `DJANGO_DEBUG=false`, `DJANGO_SECRET_KEY` con un valor aleatorio persistente y `DJANGO_ALLOWED_HOSTS` con los dominios válidos. No reutilices la clave local ni publiques el archivo `.env`. En producción se activan por defecto las cookies seguras, la redirección HTTPS y HSTS; si usas un proxy TLS, define `DJANGO_TRUST_PROXY_SSL=true` para respetar `X-Forwarded-Proto`.

## Módulos principales

- Inscripción, aprobación y consulta del perfil del estudiante.
- Administración de profesores, estudiantes, cursos y materias.
- Registro y consulta de evaluaciones y calificaciones.

## Datos de demostración

En una base local de desarrollo, ejecuta:

```bash
python manage.py seed_demo_data
```

El comando es idempotente, agrega registros con identificadores `demo` y no reemplaza los que ya existen. Solo se ejecuta con `DEBUG=true` y SQLite. Las cuentas locales usan la contraseña `DemoEducacion2026!`:

- `admin.demo@educacionbasica.test`
- `docente.demo@educacionbasica.test`
- `estudiante.demo@educacionbasica.test`

No uses estas cuentas ni esta contraseña en un entorno publicado. La cuenta administrativa se omite si la instalación no tiene creada la tabla externa `Administrador`.

## Estado y limitaciones conocidas

- La gestión de altas de cuentas administrativas y de profesores no está resuelta como un flujo completo de la interfaz. La tabla de administradores es externa al grafo de migraciones (`managed=False`); prepara esas cuentas mediante el procedimiento de la instalación existente.
- Las cuentas de profesor se validan contra `LoginProfesor`, pero el formulario de alta de profesor no crea credenciales.
- Las cargas de evaluación verifican extensión, firma inicial del PDF y un máximo de 10 MB. Aun así, la firma no sustituye el análisis antimalware ni el almacenamiento aislado que conviene configurar antes de producción.
- La suite de pruebas cubre el registro pendiente y controles básicos de acceso. No representa cobertura integral de todos los módulos ni valida una conexión PostgreSQL.
- Revisa las migraciones y realiza una copia de seguridad antes de migrar una base con datos existentes.
