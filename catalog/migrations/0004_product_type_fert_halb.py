from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('catalog', '0003_product_internal_code_blank'),
    ]
    operations = [
        migrations.AlterField(
            model_name='product',
            name='product_type',
            field=models.CharField(
                choices=[
                    ('MP','Materia Prima'), ('IN','Insumo'),
                    ('PT','Producto Terminado (a granel)'),
                    ('FERT','Producto Terminado Envasado (FERT)'),
                    ('HALB','Semiterminado / Subproducto (HALB)'),
                    ('SF','Semiterminado genérico'),
                    ('EN','Envase / Embalaje'), ('SV','Servicio'), ('RE','Repuesto'),
                ],
                default='MP', max_length=4, verbose_name='Tipo material'
            ),
        ),
    ]
