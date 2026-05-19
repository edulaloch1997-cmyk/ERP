import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('warehouses', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='Department',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=20, unique=True, verbose_name='Código')),
                ('name', models.CharField(max_length=100, verbose_name='Nombre')),
                ('active', models.BooleanField(default=True)),
            ],
            options={'verbose_name': 'Departamento', 'verbose_name_plural': 'Departamentos', 'ordering': ['name']},
        ),
        migrations.CreateModel(
            name='JobPosition',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=20, unique=True, verbose_name='Código')),
                ('name', models.CharField(max_length=100, verbose_name='Cargo')),
                ('active', models.BooleanField(default=True)),
            ],
            options={'verbose_name': 'Cargo', 'verbose_name_plural': 'Cargos', 'ordering': ['name']},
        ),
        migrations.CreateModel(
            name='Employee',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('employee_code', models.CharField(blank=True, max_length=20, unique=True, verbose_name='Código empleado')),
                ('first_name', models.CharField(max_length=80, verbose_name='Nombres')),
                ('last_name', models.CharField(max_length=80, verbose_name='Apellidos')),
                ('tax_id', models.CharField(help_text='Ej: 12.345.678-9', max_length=12, unique=True, verbose_name='RUT')),
                ('birth_date', models.DateField(blank=True, null=True, verbose_name='Fecha nacimiento')),
                ('photo', models.ImageField(blank=True, null=True, upload_to='personnel/photos/', verbose_name='Foto')),
                ('contract_type', models.CharField(choices=[('INDEFINIDO','Contrato indefinido'),('PLAZO','Contrato a plazo fijo'),('HONORARIOS','Honorarios'),('PRACTICA','Práctica')], default='INDEFINIDO', max_length=20, verbose_name='Tipo contrato')),
                ('hire_date', models.DateField(verbose_name='Fecha ingreso')),
                ('termination_date', models.DateField(blank=True, null=True, verbose_name='Fecha desvinculación')),
                ('base_salary', models.DecimalField(decimal_places=2, default=0, max_digits=14, verbose_name='Sueldo base')),
                ('status', models.CharField(choices=[('ACTIVE','Activo'),('VACATION','Vacaciones'),('LEAVE','Licencia médica'),('SUSPENDED','Suspendido'),('TERMINATED','Desvinculado')], default='ACTIVE', max_length=15, verbose_name='Estado')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
                ('email', models.EmailField(blank=True, verbose_name='Email')),
                ('phone', models.CharField(blank=True, max_length=20, verbose_name='Teléfono')),
                ('address', models.CharField(blank=True, max_length=200, verbose_name='Dirección')),
                ('emergency_contact', models.CharField(blank=True, max_length=100, verbose_name='Contacto emergencia')),
                ('emergency_phone', models.CharField(blank=True, max_length=20, verbose_name='Teléfono emergencia')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('department', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='personnel.department', verbose_name='Departamento')),
                ('position', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='personnel.jobposition', verbose_name='Cargo')),
                ('warehouse', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='warehouses.warehouse', verbose_name='Bodega / Centro de trabajo')),
                ('supervisor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='subordinates', to='personnel.employee', verbose_name='Supervisor directo')),
                ('user', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='employee_profile', to=settings.AUTH_USER_MODEL, verbose_name='Usuario del sistema')),
            ],
            options={'verbose_name': 'Empleado', 'verbose_name_plural': 'Empleados', 'ordering': ['last_name', 'first_name']},
        ),
        migrations.CreateModel(
            name='EmployeeDocument',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('doc_type', models.CharField(choices=[('CONTRATO','Contrato de trabajo'),('FINIQUITO','Finiquito'),('LIQUIDACION','Liquidación de sueldo'),('EPP','Entrega de EPP'),('REGLAMENTO','Reglamento interno'),('CAPACITACION','Certificado capacitación'),('MEDICO','Documento médico'),('OTRO','Otro')], default='OTRO', max_length=20, verbose_name='Tipo documento')),
                ('title', models.CharField(max_length=200, verbose_name='Título / descripción')),
                ('file', models.FileField(upload_to='personnel/documents/%Y/%m/', verbose_name='Archivo')),
                ('date', models.DateField(verbose_name='Fecha documento')),
                ('notes', models.TextField(blank=True, verbose_name='Notas')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='documents', to='personnel.employee', verbose_name='Empleado')),
                ('uploaded_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='uploaded_employee_docs', to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'Documento empleado', 'verbose_name_plural': 'Documentos empleados', 'ordering': ['-date']},
        ),
        migrations.CreateModel(
            name='EPPDelivery',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('delivery_date', models.DateField(verbose_name='Fecha entrega')),
                ('items', models.TextField(verbose_name='Ítems entregados')),
                ('signed', models.BooleanField(default=False, verbose_name='Firmado por empleado')),
                ('document', models.FileField(blank=True, null=True, upload_to='personnel/epp/', verbose_name='Documento firmado')),
                ('notes', models.TextField(blank=True, verbose_name='Notas')),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='epp_deliveries', to='personnel.employee', verbose_name='Empleado')),
                ('delivered_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='epp_deliveries_made', to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'Entrega EPP', 'verbose_name_plural': 'Entregas EPP', 'ordering': ['-delivery_date']},
        ),
    ]
