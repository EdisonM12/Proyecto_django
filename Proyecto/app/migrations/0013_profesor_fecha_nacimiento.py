from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0012_align_schema'),
    ]

    operations = [
        migrations.AddField(
            model_name='profesor',
            name='fecha_nacimiento',
            field=models.DateField(blank=True, null=True),
        ),
    ]
