import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('catalog', '0001_initial'),
    ]
    operations = [
        migrations.CreateModel(
            name='UnitConversion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('factor', models.DecimalField(decimal_places=6, max_digits=14, verbose_name='Factor conversión')),
                ('from_unit', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='conversions_from', to='catalog.unit', verbose_name='Unidad origen')),
                ('to_unit', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='conversions_to', to='catalog.unit', verbose_name='Unidad destino')),
            ],
            options={'verbose_name': 'conversión de unidad', 'verbose_name_plural': 'conversiones de unidades', 'unique_together': {('from_unit', 'to_unit')}},
        ),
        migrations.CreateModel(
            name='MaterialSubstitute',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('factor', models.DecimalField(decimal_places=4, default=1, max_digits=8, verbose_name='Factor uso')),
                ('priority', models.IntegerField(choices=[(1, '1 — Principal'), (2, '2 — Alternativo'), (3, '3 — Emergencia')], default=2, verbose_name='Prioridad')),
                ('notes', models.CharField(blank=True, max_length=200, verbose_name='Notas')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='substitutes', to='catalog.product', verbose_name='Material principal')),
                ('substitute', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='substitute_for', to='catalog.product', verbose_name='Material sustituto')),
            ],
            options={'verbose_name': 'material sustituto', 'verbose_name_plural': 'materiales sustitutos', 'unique_together': {('product', 'substitute')}},
        ),
    ]
