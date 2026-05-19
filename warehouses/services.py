from .models import Storage, Location

def create_default_layout(warehouse):
    defaults = [
        ('0001', 'Recepción', True, False, False, False),
        ('0002', 'Disponible', False, False, False, False),
        ('0003', 'Producción', False, True, False, False),
        ('0004', 'Cuarentena', False, False, False, True),
        ('0005', 'Despacho', False, False, True, False),
    ]
    for code, name, is_reception, is_production, is_dispatch, is_quarantine in defaults:
        st, _ = Storage.objects.get_or_create(
            warehouse=warehouse,
            code=code,
            defaults={
                'name': name,
                'is_reception': is_reception,
                'is_production': is_production,
                'is_dispatch': is_dispatch,
                'is_quarantine': is_quarantine,
            }
        )
        if warehouse.management_type == 'IM':
            Location.objects.get_or_create(storage=st, code=f'GEN-{code}', defaults={'is_generic': True})
        else:
            for aisle in ['A01','A02']:
                for level in ['01','02']:
                    for pos in ['01','02']:
                        code_loc = f'{aisle}-{level}-{pos}'
                        Location.objects.get_or_create(storage=st, code=code_loc, defaults={'aisle': aisle, 'level': level, 'position': pos})
