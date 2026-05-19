import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('inventory', '0001_initial'),
    ]
    operations = [
        migrations.CreateModel(
            name='LotQualityRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('inspection_date', models.DateField()),
                ('status', models.CharField(choices=[('REL', 'Liberado'), ('BLK', 'Bloqueado'), ('QTN', 'Cuarentena'), ('REJ', 'Rechazado')], default='REL', max_length=3)),
                ('result', models.CharField(blank=True, max_length=120)),
                ('observations', models.TextField(blank=True)),
                ('lot', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='quality_records', to='inventory.lot')),
            ],
        ),
        migrations.CreateModel(
            name='QualityControlPoint',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('name', models.CharField(max_length=120)),
                ('execution_date', models.DateField()),
                ('result', models.CharField(blank=True, max_length=120)),
                ('observations', models.TextField(blank=True)),
                ('quality_record', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='control_points', to='quality.lotqualityrecord')),
            ],
        ),
        migrations.CreateModel(
            name='QualityAttachment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('file', models.FileField(upload_to='quality/')),
                ('name', models.CharField(max_length=150)),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('quality_record', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='quality.lotqualityrecord')),
                ('control_point', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='quality.qualitycontrolpoint')),
            ],
        ),
    ]
