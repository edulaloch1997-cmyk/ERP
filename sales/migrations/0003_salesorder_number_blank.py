from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('sales', '0002_customer_code_blank')]
    operations = [
        migrations.AlterField(
            model_name='salesorder', name='number',
            field=models.CharField(blank=True, max_length=30, unique=True),
        ),
    ]
