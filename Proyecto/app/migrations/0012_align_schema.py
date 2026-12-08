from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0011_alter_estudiantes_pendientes_email'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='estudiante',
            name='datos',
        ),
        migrations.AlterField(
            model_name='estudiante',
            name='cedula',
            field=models.CharField(max_length=100, unique=True),
        ),
        migrations.AlterField(
            model_name='estudiantes_pendientes',
            name='cedula',
            field=models.CharField(max_length=100, unique=True),
        ),
        migrations.AlterField(
            model_name='evaluaciones',
            name='materia',
            field=models.ForeignKey(
                max_length=255,
                on_delete=django.db.models.deletion.CASCADE,
                to='app.materia',
            ),
        ),
    ]
