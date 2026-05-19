from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('production', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='bomline',
            name='line_role',
            field=models.CharField(
                choices=[
                    ('MP',   'Materia prima / Insumo'),
                    ('HALB', 'Subproducto (HALB) — preparación intermedia'),
                    ('CO',   'Coproducto'),
                ],
                default='MP', max_length=5,
                verbose_name='Rol en receta',
            ),
        ),
    ]
