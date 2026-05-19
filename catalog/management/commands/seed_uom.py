"""
Carga unidades de medida estándar y sus conversiones.
python manage.py seed_uom
"""
from django.core.management.base import BaseCommand
from catalog.models import Unit, UnitConversion

UNITS = [
    # (code, name)
    ('UN',  'Unidad'),
    ('KG',  'Kilogramo'),
    ('GR',  'Gramo'),
    ('MG',  'Miligramo'),
    ('LT',  'Litro'),
    ('ML',  'Mililitro'),
    ('MT',  'Metro'),
    ('CM',  'Centímetro'),
    ('MM',  'Milímetro'),
    ('MT2', 'Metro cuadrado'),
    ('MT3', 'Metro cúbico'),
    ('CJ',  'Caja'),
    ('PK',  'Pack / Paquete'),
    ('BL',  'Bolsa'),
    ('SC',  'Saco'),
    ('TB',  'Tambor / Barril'),
    ('GL',  'Galón'),
    ('OZ',  'Onza'),
    ('LB',  'Libra'),
    ('TN',  'Tonelada'),
    ('HR',  'Hora'),
    ('MIN', 'Minuto'),
    ('SV',  'Servicio'),
    ('JG',  'Juego'),
    ('PR',  'Par'),
    ('RL',  'Rollo'),
    ('PL',  'Plancha / Placa'),
    ('AM',  'Ampolla'),
    ('CAP', 'Cápsula'),
    ('TAB', 'Tableta'),
    ('DOS', 'Dosis'),
]

CONVERSIONS = [
    # (from_code, to_code, factor) — 1 from = factor × to
    ('KG',  'GR',   1000),
    ('KG',  'MG',   1000000),
    ('GR',  'MG',   1000),
    ('LT',  'ML',   1000),
    ('MT',  'CM',   100),
    ('MT',  'MM',   1000),
    ('CM',  'MM',   10),
    ('TN',  'KG',   1000),
    ('GL',  'LT',   '3.78541'),
    ('LB',  'KG',   '0.453592'),
    ('OZ',  'GR',   '28.3495'),
]


class Command(BaseCommand):
    help = 'Carga unidades de medida estándar y sus conversiones.'

    def handle(self, *args, **options):
        created_u = 0
        for code, name in UNITS:
            _, c = Unit.objects.get_or_create(code=code, defaults={'name': name})
            if c: created_u += 1

        created_c = 0
        for from_code, to_code, factor in CONVERSIONS:
            try:
                fu = Unit.objects.get(code=from_code)
                tu = Unit.objects.get(code=to_code)
                _, c = UnitConversion.objects.get_or_create(
                    from_unit=fu, to_unit=tu, defaults={'factor': factor}
                )
                if c: created_c += 1
            except Unit.DoesNotExist:
                pass

        self.stdout.write(self.style.SUCCESS(
            f'✓ {created_u} unidades nuevas, {created_c} conversiones nuevas creadas.'
        ))
