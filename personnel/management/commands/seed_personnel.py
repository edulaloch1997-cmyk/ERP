"""
Datos de demostración para el módulo de Personal (PA).

Ejecutar DESPUÉS de seed_demo_data (necesita bodegas ya creadas):
  python manage.py seed_personnel
"""
from django.core.management.base import BaseCommand
from datetime import date


class Command(BaseCommand):
    help = 'Carga datos de demostración para el módulo de Personal.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('Cargando datos de Personal...'))

        from personnel.models import Department, JobPosition, Employee
        from warehouses.models import Warehouse
        from django.contrib.auth import get_user_model
        User = get_user_model()

        # ── Warehouses (already exist from seed_demo_data) ──────────────────
        wh = {wh.code: wh for wh in Warehouse.objects.filter(active=True)}
        cocina = wh.get('COCINA')
        seco   = wh.get('SECO')
        frio   = wh.get('FRIO')

        # ── Departments ──────────────────────────────────────────────────────
        depts = {}
        for code, name in [
            ('COCINA',  'Cocina y Producción'),
            ('BODEGA',  'Bodega y Logística'),
            ('CALIDAD', 'Calidad y HACCP'),
            ('MANT',    'Mantención'),
            ('ADMIN',   'Administración'),
        ]:
            d, _ = Department.objects.get_or_create(code=code, defaults={'name': name, 'active': True})
            depts[code] = d
        self.stdout.write('  ✓ Departamentos')

        # ── Job Positions ────────────────────────────────────────────────────
        positions = {}
        for code, name in [
            ('CHEF',      'Chef de cocina'),
            ('COCINERO',  'Cocinero/a'),
            ('AUXILIAR',  'Auxiliar de cocina'),
            ('BODEGUERO', 'Bodeguero/a'),
            ('CALIDAD',   'Encargado/a de calidad'),
            ('MANT',      'Técnico de mantención'),
            ('ADMIN',     'Administrativo/a'),
            ('SUPERVISOR','Supervisor/a'),
            ('GERENTE',   'Gerente de operaciones'),
        ]:
            p, _ = JobPosition.objects.get_or_create(code=code, defaults={'name': name, 'active': True})
            positions[code] = p
        self.stdout.write('  ✓ Cargos')

        # ── Employees ────────────────────────────────────────────────────────
        emp_data = [
            # (code, first, last, rut, dept, position, wh, contract, hire_date, salary, status)
            ('EMP-00001','Carlos',  'Mendoza Ríos',  '12.111.111-1', 'COCINA',  'CHEF',      cocina, 'INDEFINIDO', date(2019,3,1),  1_850_000, 'ACTIVE'),
            ('EMP-00002','María',   'González Pino',  '13.222.222-2', 'COCINA',  'COCINERO',  cocina, 'INDEFINIDO', date(2020,6,15), 980_000,  'ACTIVE'),
            ('EMP-00003','Pedro',   'Álvarez Lagos',  '14.333.333-3', 'COCINA',  'COCINERO',  cocina, 'INDEFINIDO', date(2021,1,10), 980_000,  'ACTIVE'),
            ('EMP-00004','Ana',     'Torres Muñoz',   '15.444.444-4', 'COCINA',  'AUXILIAR',  cocina, 'PLAZO',      date(2023,8,1),  650_000,  'ACTIVE'),
            ('EMP-00005','Diego',   'Ramírez Soto',   '16.555.555-5', 'BODEGA',  'SUPERVISOR',seco,   'INDEFINIDO', date(2018,5,20), 1_200_000,'ACTIVE'),
            ('EMP-00006','Claudia', 'Herrera Vega',   '17.666.666-6', 'BODEGA',  'BODEGUERO', seco,   'INDEFINIDO', date(2022,2,1),  750_000,  'ACTIVE'),
            ('EMP-00007','Rodrigo', 'Castillo Paz',   '18.777.777-7', 'BODEGA',  'BODEGUERO', frio,   'INDEFINIDO', date(2021,9,15), 750_000,  'ACTIVE'),
            ('EMP-00008','Valentina','Morales Cruz',  '19.888.888-8', 'CALIDAD', 'CALIDAD',   cocina, 'INDEFINIDO', date(2020,3,1),  1_100_000,'ACTIVE'),
            ('EMP-00009','Felipe',  'Rojas Ibáñez',   '20.999.999-9', 'MANT',    'MANT',      cocina, 'INDEFINIDO', date(2019,11,1), 980_000,  'ACTIVE'),
            ('EMP-00010','Sandra',  'Fuentes Ortiz',  '11.100.100-K', 'ADMIN',   'ADMIN',     cocina, 'INDEFINIDO', date(2017,1,15), 900_000,  'ACTIVE'),
            # Inactivo (ejemplo de desvinculado)
            ('EMP-00011','Roberto', 'Peña Navarro',   '10.200.200-1', 'COCINA',  'AUXILIAR',  cocina, 'PLAZO',      date(2022,1,1),  650_000,  'TERMINATED'),
        ]

        # Get or create supervisor (Carlos Mendoza es chef/supervisor de cocina)
        supervisors = {}
        emps = {}

        # First pass: create without supervisor
        for code, first, last, rut, dept_code, pos_code, wh_obj, contract, hire, salary, status in emp_data:
            emp, created = Employee.objects.get_or_create(
                employee_code=code,
                defaults={
                    'first_name':    first,
                    'last_name':     last,
                    'tax_id':        rut,
                    'department':    depts.get(dept_code),
                    'position':      positions.get(pos_code),
                    'warehouse':     wh_obj,
                    'contract_type': contract,
                    'hire_date':     hire,
                    'base_salary':   salary,
                    'status':        status,
                    'active':        status != 'TERMINATED',
                    'termination_date': date(2024, 6, 30) if status == 'TERMINATED' else None,
                    'email':         f'{first.lower().split()[0]}.{last.lower().split()[0]}@empresa.cl',
                    'phone':         f'+56 9 {hash(rut) % 90000000 + 10000000}',
                    'emergency_contact': 'Familiar directo',
                    'emergency_phone': '+56 9 8765 4321',
                }
            )
            emps[code] = emp

        # Second pass: set supervisors
        # Diego (EMP-00005) supervises bodegueros
        # Carlos (EMP-00001) supervises cocineros
        supervisor_map = {
            'EMP-00002': 'EMP-00001',  # María → Carlos
            'EMP-00003': 'EMP-00001',  # Pedro → Carlos
            'EMP-00004': 'EMP-00001',  # Ana → Carlos
            'EMP-00006': 'EMP-00005',  # Claudia → Diego
            'EMP-00007': 'EMP-00005',  # Rodrigo → Diego
            'EMP-00011': 'EMP-00001',  # Roberto → Carlos
        }
        for emp_code, sup_code in supervisor_map.items():
            if emp_code in emps and sup_code in emps:
                emp = emps[emp_code]
                if emp.supervisor != emps[sup_code]:
                    emp.supervisor = emps[sup_code]
                    emp.save(update_fields=['supervisor'])

        self.stdout.write(f'  ✓ {len(emps)} empleados')

        # ── Sync sequence ────────────────────────────────────────────────────
        from inventory.models import NumberSequence
        import re
        max_n = max(
            (int(m.group(1)) for e in Employee.objects.all()
             if (m := re.search(r'(\d+)$', e.employee_code or ''))), default=0
        )
        if max_n:
            seq, _ = NumberSequence.objects.get_or_create(
                key='employee', defaults={'current_value': 0})
            if seq.current_value < max_n:
                seq.current_value = max_n
                seq.save(update_fields=['current_value'])

        # ── Link Valentina (QM) to system user if admin exists ───────────────
        admin = User.objects.filter(is_superuser=True).first()
        valentina = emps.get('EMP-00008')
        if valentina and admin and not valentina.user:
            valentina.user = admin
            valentina.save(update_fields=['user'])

        self.stdout.write(self.style.SUCCESS(
            '\n✅ Datos de Personal cargados:\n'
            '  - 5 departamentos\n'
            '  - 9 cargos\n'
            '  - 11 empleados (10 activos, 1 desvinculado)\n'
            '  - Jerarquía de supervisores configurada\n\n'
            'Ve a /personal/ para ver los empleados.\n'
        ))
