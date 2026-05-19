from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0001_initial'),
        ('inventory', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='user',
            name='allowed_movement_types',
            field=models.ManyToManyField(
                blank=True, related_name='allowed_users', to='inventory.movementtype'),
        ),
    ]
