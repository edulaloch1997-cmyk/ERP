"""
Datos de demostración para empresa de alimentos/producción de platos.

Orden de ejecución:
  python manage.py seed_movement_types
  python manage.py seed_uom
  python manage.py createsuperuser
  python manage.py seed_demo_data
  python manage.py sync_sequences
  python manage.py runserver
"""
from django.core.management.base import BaseCommand
from datetime import date, timedelta


class Command(BaseCommand):
    help = 'Carga datos de demostración.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('Cargando datos demo...'))

        from catalog.models import Unit, Category, Supplier, Product, AssetType
        from warehouses.models import Warehouse, Storage, Location
        from inventory.models import MovementType, Lot, StockBalance, NumberSequence
        from django.contrib.auth import get_user_model
        User = get_user_model()
        today = date.today()

        # ── Units ──────────────────────────────────────────────────────────
        units = {}
        for code, name in [('KG','Kilogramo'),('LT','Litro'),('UN','Unidad'),
                            ('GR','Gramo'),('ML','Mililitro'),('CJ','Caja'),
                            ('PO','Porción'),('KIT','Kit')]:
            u, _ = Unit.objects.get_or_create(code=code, defaults={'name': name})
            units[code] = u
        self.stdout.write('  ✓ Unidades de medida')

        # ── Categories ─────────────────────────────────────────────────────
        cats = {}
        for code, name in [('MP','Materia Prima'),('IN','Insumo'),
                            ('PT','Producto Terminado'),('ENV','Envases'),
                            ('LIM','Limpieza'),('REP','Repuestos')]:
            c, _ = Category.objects.get_or_create(code=code, defaults={'name': name})
            cats[code] = c
        self.stdout.write('  ✓ Categorías')

        # ── Suppliers ──────────────────────────────────────────────────────
        supps = {}
        for code, name, tid in [
            ('PRV001','Distribuidora Carnes Sur','76.111.111-1'),
            ('PRV002','Verduras del Valle SpA','76.222.222-2'),
            ('PRV003','Lácteos Andinos Ltda','76.333.333-3'),
            ('PRV004','Envases y Empaques SA','76.444.444-4'),
            ('PRV005','Insumos de Cocina Ltda','76.555.555-5'),
        ]:
            s, _ = Supplier.objects.get_or_create(code=code, defaults={
                'name': name, 'tax_id': tid, 'active': True,
                'supplier_type': 'NAC', 'country': 'Chile',
            })
            supps[code] = s
        self.stdout.write('  ✓ Proveedores')

        # ── Asset types ────────────────────────────────────────────────────
        for code, name in [('EQP','Equipo de cocina'),('VEH','Vehículo'),
                            ('MOB','Mobiliario'),('TEC','Tecnología')]:
            AssetType.objects.get_or_create(code=code, defaults={'name': name})

        # ── Warehouses ─────────────────────────────────────────────────────
        warehouses = {}
        for code, name in [('COCINA','Bodega Cocina'),
                            ('SECO','Bodega Seco'),
                            ('FRIO','Bodega Frío')]:
            wh, _ = Warehouse.objects.get_or_create(code=code, defaults={
                'name': name, 'management_type': 'IM', 'active': True
            })
            warehouses[code] = wh

        all_storages = {}
        all_locations = {}
        for wh_code, wh in warehouses.items():
            for st_code, st_name, is_rec, is_dis, is_qar in [
                ('0001','Recepción', True, False, False),
                ('0002','Disponible', False, False, False),
                ('0003','Cuarentena', False, False, True),
                ('0004','Despacho',   False, True,  False),
            ]:
                st, _ = Storage.objects.get_or_create(
                    warehouse=wh, code=st_code,
                    defaults={'name': st_name, 'is_reception': is_rec,
                              'is_dispatch': is_dis, 'is_quarantine': is_qar, 'active': True}
                )
                all_storages[f'{wh_code}/{st_code}'] = st
                loc, _ = Location.objects.get_or_create(
                    storage=st, code='GEN-001',
                    defaults={'is_generic': True, 'active': True}
                )
                all_locations[f'{wh_code}/{st_code}/GEN-001'] = loc
        self.stdout.write('  ✓ Bodegas, almacenes y ubicaciones')

        # ── Products — Materias primas ─────────────────────────────────────
        products = {}
        mps = [
            ('MP-0000001','Carne vacuno (kg)','MP','KG',2800),
            ('MP-0000002','Arroz grano largo','MP','KG',950),
            ('MP-0000003','Papas','MP','KG',450),
            ('MP-0000004','Aceite vegetal','MP','LT',1200),
            ('MP-0000005','Cebolla','MP','KG',380),
            ('MP-0000006','Zanahoria','MP','KG',420),
            ('MP-0000007','Tomate','MP','KG',680),
            ('MP-0000008','Ajo (kg)','MP','KG',3200),
            ('MP-0000009','Sal fina','IN','KG',95),
            ('MP-0000010','Condimentos mix','IN','KG',1850),
        ]
        for code, name, ptype, unit_code, cost in mps:
            p, _ = Product.objects.get_or_create(
                internal_code=code,
                defaults={
                    'name': name, 'category': cats['MP' if ptype == 'MP' else 'IN'],
                    'unit': units[unit_code], 'product_type': ptype,
                    'controls_lot': True, 'controls_expiry': True,
                    'shelf_life_days': 14, 'standard_cost': cost,
                    'moving_avg_price': cost, 'price_control': 'V',
                    'active': True, 'price_unit': 0, 'price_unit_qty': 1,
                }
            )
            products[code] = p

        # ── Products — HALB (preparaciones) ───────────────────────────────
        halbs = [
            ('HL-0000001','Preparación arroz blanco','HALB','KG',1100),
            ('HL-0000002','Carne al jugo (preparación)','HALB','KG',3500),
            ('HL-0000003','Puré de papas','HALB','KG',800),
            ('HL-0000004','Salsa de tomate base','HALB','KG',950),
        ]
        for code, name, ptype, unit_code, cost in halbs:
            p, _ = Product.objects.get_or_create(
                internal_code=code,
                defaults={
                    'name': name, 'category': cats['PT'], 'unit': units[unit_code],
                    'product_type': ptype, 'controls_lot': True,
                    'standard_cost': cost, 'moving_avg_price': cost,
                    'price_control': 'V', 'active': True,
                    'price_unit': 0, 'price_unit_qty': 1,
                }
            )
            products[code] = p

        # ── Products — PT (platos terminados a granel) ─────────────────────
        pts = [
            ('PT-0000001','Arroz con carne al jugo','PT','PO',2800),
            ('PT-0000002','Arroz con puré y carne','PT','PO',3100),
            ('PT-0000003','Cazuela de vacuno','PT','PO',3400),
        ]
        for code, name, ptype, unit_code, cost in pts:
            p, _ = Product.objects.get_or_create(
                internal_code=code,
                defaults={
                    'name': name, 'category': cats['PT'], 'unit': units[unit_code],
                    'product_type': ptype, 'controls_lot': True,
                    'shelf_life_days': 3, 'standard_cost': cost,
                    'moving_avg_price': cost, 'price_control': 'V',
                    'active': True, 'price_unit': 0, 'price_unit_qty': 1,
                }
            )
            products[code] = p

        self.stdout.write('  ✓ Materiales (MP, HALB, PT)')

        # ── Verify movement types ──────────────────────────────────────────
        if not MovementType.objects.exists():
            self.stdout.write(self.style.WARNING(
                '  ⚠ Sin clases de movimiento → ejecuta: python manage.py seed_movement_types'))

        # ── Lots ──────────────────────────────────────────────────────────
        lots = {}
        lot_data = [
            ('MP-0000001','L-CARNE-01', today-timedelta(3), today+timedelta(7),  'AVAILABLE','PRV001'),
            ('MP-0000001','L-CARNE-02', today-timedelta(1), today+timedelta(9),  'AVAILABLE','PRV001'),
            ('MP-0000002','L-ARROZ-01', today-timedelta(30),today+timedelta(335),'AVAILABLE', None),
            ('MP-0000003','L-PAPA-01',  today-timedelta(5), today+timedelta(10), 'AVAILABLE','PRV002'),
            ('MP-0000004','L-ACEIT-01', today-timedelta(10),today+timedelta(350),'AVAILABLE', None),
            ('MP-0000005','L-CEB-01',   today-timedelta(4), today+timedelta(12), 'AVAILABLE','PRV002'),
            ('MP-0000006','L-ZAN-01',   today-timedelta(2), today+timedelta(14), 'AVAILABLE','PRV002'),
            ('MP-0000007','L-TOM-01',   today-timedelta(1), today+timedelta(8),  'AVAILABLE','PRV002'),
            ('MP-0000009','L-SAL-01',   today-timedelta(60),today+timedelta(700),'AVAILABLE', None),
            ('MP-0000010','L-COND-01',  today-timedelta(20),today+timedelta(160),'AVAILABLE', None),
        ]
        for prod_code, lot_num, prod_dt, exp_dt, status, supp_code in lot_data:
            lot, _ = Lot.objects.get_or_create(
                product=products[prod_code], lot_number=lot_num,
                defaults={
                    'production_date': prod_dt, 'expiry_date': exp_dt,
                    'status': status,
                    'supplier': supps[supp_code] if supp_code else None,
                }
            )
            lots[lot_num] = lot
        self.stdout.write('  ✓ Lotes')

        # ── Stock ──────────────────────────────────────────────────────────
        stock_data = [
            ('MP-0000001','L-CARNE-01','SECO','0002','GEN-001', 35,  2800),
            ('MP-0000001','L-CARNE-02','SECO','0002','GEN-001', 20,  2850),
            ('MP-0000002','L-ARROZ-01','SECO','0002','GEN-001',150,  950),
            ('MP-0000003','L-PAPA-01', 'SECO','0002','GEN-001', 80,  450),
            ('MP-0000004','L-ACEIT-01','SECO','0002','GEN-001', 40, 1200),
            ('MP-0000005','L-CEB-01',  'SECO','0002','GEN-001', 60,  380),
            ('MP-0000006','L-ZAN-01',  'SECO','0002','GEN-001', 40,  420),
            ('MP-0000007','L-TOM-01',  'SECO','0002','GEN-001', 30,  680),
            ('MP-0000009','L-SAL-01',  'SECO','0002','GEN-001', 25,   95),
            ('MP-0000010','L-COND-01', 'SECO','0002','GEN-001', 10, 1850),
        ]
        for prod_code, lot_num, wh_code, st_code, loc_code, qty, cost in stock_data:
            loc = all_locations.get(f'{wh_code}/{st_code}/{loc_code}')
            st  = all_storages.get(f'{wh_code}/{st_code}')
            if not loc: continue
            StockBalance.objects.get_or_create(
                product=products[prod_code],
                lot=lots[lot_num],
                warehouse=warehouses[wh_code],
                storage=st,
                location=loc,
                defaults={'quantity': qty, 'unit_cost': cost}
            )
        self.stdout.write('  ✓ Stock inicial')

        # ── OC demo ────────────────────────────────────────────────────────
        try:
            from purchase_orders.models import PurchaseOrder, PurchaseOrderLine
            admin = User.objects.filter(is_superuser=True).first() or \
                    User.objects.filter(is_active=True).first()
            if admin:
                po, created = PurchaseOrder.objects.get_or_create(
                    number='OC-000001',
                    defaults={
                        'supplier': supps['PRV001'],
                        'warehouse': warehouses['SECO'],
                        'status': 'SENT', 'created_by': admin,
                    }
                )
                if created:
                    PurchaseOrderLine.objects.create(
                        order=po, product=products['MP-0000001'],
                        quantity_ordered=50, unit_price=2800)
                    PurchaseOrderLine.objects.create(
                        order=po, product=products['MP-0000002'],
                        quantity_ordered=100, unit_price=950)
                # Sync sequence
                from inventory.models import NumberSequence as NS
                import re
                max_n = max(
                    (int(m.group(1)) for o in PurchaseOrder.objects.all()
                     if (m := re.search(r'(\d+)$', o.number or ''))), default=0)
                if max_n:
                    seq, _ = NS.objects.get_or_create(key='purchase_order', defaults={'current_value':0})
                    if seq.current_value < max_n:
                        seq.current_value = max_n; seq.save(update_fields=['current_value'])
                self.stdout.write('  ✓ OC demo OC-000001')
        except Exception as e:
            self.stdout.write(f'  ⚠ OC demo: {e}')

        # ── BOM demos ──────────────────────────────────────────────────────
        try:
            from production.models import BOM, BOMLine

            # BOM para "Arroz con carne al jugo" (PT)
            st_seco_disp = all_storages.get('SECO/0002')  # Almacén disponible SECO

            bom1, created1 = BOM.objects.get_or_create(
                code='BOM-00001',
                defaults={
                    'product': products['PT-0000001'],
                    'warehouse': warehouses['COCINA'],
                    'base_qty': 100, 'base_unit': units['PO'],
                    'version': '1', 'yield_pct': 95, 'active': True,
                    'notes': '100 porciones de arroz con carne al jugo',
                }
            )
            if created1:
                for i, (comp_code, qty, unit_code, scrap) in enumerate([
                    ('HL-0000001', 15,  'KG', 2),
                    ('HL-0000002', 12,  'KG', 3),
                ], start=1):
                    BOMLine.objects.create(
                        bom=bom1, item_number=i*10,
                        component=products[comp_code],
                        quantity=qty, unit=units[unit_code], scrap_pct=scrap,
                        storage=st_seco_disp,
                    )

            # BOM para HALB: Preparación arroz
            bom_arroz, ca1 = BOM.objects.get_or_create(
                code='BOM-00002',
                defaults={
                    'product': products['HL-0000001'],
                    'warehouse': warehouses['COCINA'],
                    'base_qty': 15, 'base_unit': units['KG'],
                    'version': '1', 'yield_pct': 90, 'active': True,
                    'notes': 'Preparación arroz blanco (15 kg)',
                }
            )
            if ca1:
                for i, (comp_code, qty, unit_code, scrap) in enumerate([
                    ('MP-0000002', 10,  'KG', 5),
                    ('MP-0000009',  0.3, 'KG', 0),
                    ('MP-0000004',  0.5, 'LT', 0),
                ], start=1):
                    BOMLine.objects.create(
                        bom=bom_arroz, item_number=i*10,
                        component=products[comp_code],
                        quantity=qty, unit=units[unit_code], scrap_pct=scrap,
                        storage=st_seco_disp,
                    )

            # BOM para HALB: Carne al jugo
            bom_carne, ca2 = BOM.objects.get_or_create(
                code='BOM-00003',
                defaults={
                    'product': products['HL-0000002'],
                    'warehouse': warehouses['COCINA'],
                    'base_qty': 12, 'base_unit': units['KG'],
                    'version': '1', 'yield_pct': 85, 'active': True,
                    'notes': 'Carne al jugo (12 kg preparados)',
                }
            )
            if ca2:
                for i, (comp_code, qty, unit_code, scrap) in enumerate([
                    ('MP-0000001', 10,  'KG', 8),
                    ('MP-0000005',  2,  'KG', 5),
                    ('MP-0000007',  1.5,'KG', 5),
                    ('MP-0000008',  0.1,'KG', 0),
                    ('MP-0000010',  0.2,'KG', 0),
                ], start=1):
                    BOMLine.objects.create(
                        bom=bom_carne, item_number=i*10,
                        component=products[comp_code],
                        quantity=qty, unit=units[unit_code], scrap_pct=scrap,
                        storage=st_seco_disp,
                    )

            # Sync BOM sequence
            from inventory.models import NumberSequence as NS
            import re
            max_bom = max(
                (int(m.group(1)) for b in BOM.objects.all()
                 if (m := re.search(r'(\d+)$', b.code or ''))), default=0)
            if max_bom:
                seq, _ = NS.objects.get_or_create(key='bom', defaults={'current_value':0})
                if seq.current_value < max_bom:
                    seq.current_value = max_bom; seq.save(update_fields=['current_value'])

            self.stdout.write('  ✓ BOMs demo (PT + HALB multinivel)')

            # ── Production Order demo (ready to notify) ──────────────────
            from production.models import ProductionOrder
            from django.contrib.auth import get_user_model as _UG
            _admin = _UG().objects.filter(is_superuser=True).first() or _UG().objects.first()
            if bom1 and _admin:
                po, _cpo = ProductionOrder.objects.get_or_create(
                    number='OP-000001',
                    defaults={
                        'bom':        bom1,
                        'product':    products['PT-0000001'],
                        'target_qty': 100,
                        'unit':       units['PO'],
                        'warehouse':  warehouses['COCINA'],
                        'status':     'RELEASED',
                        'created_by': _admin,
                    }
                )
                # Add components so COR6N can consume
                from production.models import ProductionOrderComponent
                if _cpo and not po.components.exists():
                    for comp_code, qty, unit_code in [
                        ('HL-0000001', 15, 'KG'),
                        ('HL-0000002', 12, 'KG'),
                    ]:
                        ProductionOrderComponent.objects.get_or_create(
                            order=po, component=products[comp_code],
                            defaults={'qty_planned': qty, 'qty_issued': 0, 'unit': units[unit_code]}
                        )
                self.stdout.write('  ✓ OP-000001 lista para notificar (RELEASED)')
        except Exception as e:
            self.stdout.write(f'  ⚠ BOMs demo: {e}')

        # ── Fixed Assets ───────────────────────────────────────────────────
        try:
            from fixed_assets.models import FixedAsset
            at_eqp = AssetType.objects.filter(code='EQP').first()
            at_veh = AssetType.objects.filter(code='VEH').first()
            if at_eqp:
                FixedAsset.objects.get_or_create(code='EQP-00001', defaults={
                    'name': 'Cocina industrial 6 quemadores',
                    'asset_type': at_eqp, 'warehouse': warehouses['COCINA'],
                    'brand': 'Fagor', 'model': 'CI-6B',
                    'status': 'ACTIVE', 'active': True, 'purchase_value': 3500000,
                })
                FixedAsset.objects.get_or_create(code='EQP-00002', defaults={
                    'name': 'Horno convector 20 bandejas',
                    'asset_type': at_eqp, 'warehouse': warehouses['COCINA'],
                    'brand': 'Rational', 'model': 'SCC-201',
                    'status': 'ACTIVE', 'active': True, 'purchase_value': 8900000,
                })
            if at_veh:
                FixedAsset.objects.get_or_create(code='VEH-00001', defaults={
                    'name': 'Camión reparto refrigerado',
                    'asset_type': at_veh, 'warehouse': warehouses['COCINA'],
                    'brand': 'Mercedes-Benz', 'model': 'Atego 1218',
                    'plate': 'AB-CD-12', 'status': 'ACTIVE', 'active': True,
                    'purchase_value': 28000000,
                })
            self.stdout.write('  ✓ Activos fijos demo')

            # ── Maintenance plan demo ──────────────────────────────────────
            from maintenance.models import MaintenancePlan
            asset_cocina = FixedAsset.objects.filter(code='EQP-00001').first()
            if asset_cocina:
                MaintenancePlan.objects.get_or_create(
                    asset=asset_cocina, name='Mantención mensual cocina',
                    defaults={
                        'frequency': 'MEN', 'status': 'ACTIVE', 'active': True,
                        'start_date': date(today.year, 1, 1),
                        'checklist_template':
                            'Limpieza de quemadores\nRevisión válvulas gas\nLimpieza filtros\nVerificación termostato',
                    }
                )
            self.stdout.write('  ✓ Plan de mantención demo')
        except Exception as e:
            self.stdout.write(f'  ⚠ Activos/mantención: {e}')

        # ── Quality form types ──────────────────────────────────────────────
        try:
            from quality.models import QualityFormType, QualityFormField
            ft, created = QualityFormType.objects.get_or_create(
                code='REG-TEMP',
                defaults={
                    'name': 'Control de temperatura (refrigeración)',
                    'category': 'TEMP', 'frequency': 'DIARIO',
                    'requires_validation': True, 'active': True,
                    'description': 'Registro diario de temperatura de equipos de refrigeración',
                }
            )
            if created:
                for order, label, ftype, minv, maxv in [
                    (10, 'Cámara 1 (°C)',   'TEMP', -2, 4),
                    (20, 'Cámara 2 (°C)',   'TEMP', -2, 4),
                    (30, 'Bodega fría (°C)','TEMP',  0, 8),
                    (40, 'Hora registro',    'TIME', None, None),
                    (50, 'Responsable',      'TEXT', None, None),
                    (60, 'Observaciones',    'TEXT', None, None),
                ]:
                    QualityFormField.objects.create(
                        form_type=ft, order=order, label=label,
                        field_type=ftype, required=(ftype != 'TEXT'),
                        min_value=minv, max_value=maxv
                    )

            ft2, c2 = QualityFormType.objects.get_or_create(
                code='REG-HIG',
                defaults={
                    'name': 'Revisión higiene personal',
                    'category': 'HYGIENE', 'frequency': 'DIARIO',
                    'requires_validation': True, 'requires_employee': True, 'active': True,
                }
            )
            if c2:
                for order, label, opts in [
                    (10, 'Uniforme limpio',   'Cumple|No cumple'),
                    (20, 'Manos lavadas',     'Cumple|No cumple'),
                    (30, 'Sin joyas/anillos', 'Cumple|No cumple'),
                    (40, 'Cofia puesta',      'Cumple|No cumple'),
                ]:
                    QualityFormField.objects.create(
                        form_type=ft2, order=order, label=label,
                        field_type='SELECT', options=opts, required=True
                    )
            self.stdout.write('  ✓ Formularios de calidad demo')
        except Exception as e:
            self.stdout.write(f'  ⚠ Calidad: {e}')

        # ── Sales demo ──────────────────────────────────────────────────────
        try:
            from sales.models import Customer
            admin = User.objects.filter(is_superuser=True).first() or \
                    User.objects.filter(is_active=True).first()
            cust, _ = Customer.objects.get_or_create(
                code='CLI-000001-1',
                defaults={
                    'name': 'Casino Empresa Norte SpA',
                    'tax_id': '77.111.111-1',
                    'short_name': 'Casino Norte',
                    'email': 'compras@casinonorte.cl',
                    'phone': '+56 9 1234 5678',
                    'address': 'Av. Industrial 1234, Santiago',
                    'active': True,
                }
            )
            self.stdout.write('  ✓ Cliente demo')

            # ── Sales Order demo ─────────────────────────────────────────
            from sales.models import SalesOrder, SalesOrderLine
            _admin2 = User.objects.filter(is_superuser=True).first() or User.objects.filter(is_active=True).first()
            if cust and _admin2:
                so, _cso = SalesOrder.objects.get_or_create(
                    number='PV-000001',
                    defaults={
                        'customer':    cust,
                        'warehouse':   warehouses['SECO'],
                        'status':      'DRAFT',
                        'created_by':  _admin2,
                        'delivery_address': cust.address,
                    }
                )
                if _cso:
                    SalesOrderLine.objects.create(
                        order=so, product=products['PT-0000001'],
                        quantity_ordered=50, unit_price=4500,
                    )
                    SalesOrderLine.objects.create(
                        order=so, product=products['PT-0000002'],
                        quantity_ordered=30, unit_price=4800,
                    )
                self.stdout.write('  ✓ PV-000001 demo con 2 líneas')
        except Exception as e:
            self.stdout.write(f'  ⚠ Cliente demo: {e}')

        self.stdout.write(self.style.SUCCESS(
            '\n✅ Datos demo cargados correctamente.\n\n'
            'Próximos pasos:\n'
            '  python manage.py sync_sequences\n'
            '  python manage.py runserver\n\n'
            'Credenciales: las que creaste con createsuperuser\n'
            'URL: http://127.0.0.1:8000\n'
        ))
