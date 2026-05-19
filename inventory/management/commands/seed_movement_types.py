from django.core.management.base import BaseCommand
from inventory.models import MovementType

MOVEMENTS = [
    ('101', 'Ingreso de inventario', 'IN', True, '102', 'Ingreso manual o regularización de inventario.', False, True, False, False),
    ('102', 'Anulación ingreso de inventario', 'OUT', True, None, 'Reversa del movimiento 101.', False, False, False, False),
    ('103', 'Ingreso por compra', 'IN', True, '104', 'Ingreso por compra. Requiere proveedor, costo y número de factura.', True, True, True, False),
    ('104', 'Anulación ingreso por compra', 'OUT', True, None, 'Reversa del movimiento 103.', False, False, False, False),
    ('105', 'Ingreso desde producción', 'IN', True, '106', 'Ingreso de producto terminado o semiterminado desde producción.', False, True, False, False),
    ('106', 'Anulación ingreso desde producción', 'OUT', True, None, 'Reversa del movimiento 105.', False, False, False, False),
    ('107', 'Recepción traslado entre bodegas', 'IN', True, '108', 'Recepción del traslado enviado desde otra bodega.', False, False, False, True),
    ('108', 'Anulación recepción traslado', 'OUT', True, None, 'Reversa del movimiento 107.', False, False, False, False),
    ('201', 'Salida general', 'OUT', True, '202', 'Salida general de inventario.', False, False, False, False),
    ('601', 'Salida por entrega a cliente', 'OUT', True, '602', 'Salida por pedido de venta.', False, False, False, False),
    ('602', 'Anulación salida a cliente', 'IN', True, '601', 'Reversa de entrega a cliente.', False, False, False, False),
    ('202', 'Anulación salida general', 'IN', True, None, 'Reversa del movimiento 201.', False, False, False, False),
    ('221', 'Consumo interno', 'OUT', True, '222', 'Consumo interno del almacén.', False, False, False, False),
    ('222', 'Anulación consumo interno', 'IN', True, None, 'Reversa del movimiento 221.', False, False, False, False),
    ('261', 'Consumo a producción', 'OUT', True, '262', 'Consumo de materiales para una orden o preparación de producción.', False, False, False, False),
    ('262', 'Anulación consumo a producción', 'IN', True, None, 'Reversa del movimiento 261.', False, False, False, False),
    ('311', 'Cambio de ubicación / traslado interno', 'INT', True, '312', 'Cambio interno entre almacenes o ubicaciones de la misma bodega.', False, False, False, False),
    ('312', 'Anulación cambio de ubicación', 'INT', True, None, 'Reversa del movimiento 311.', False, False, False, False),
    ('313', 'Traslado a zona de preparación', 'INT', True, '314', 'Traslado interno a zona o almacén de preparación / producción.', False, False, False, False),
    ('314', 'Anulación traslado a preparación', 'INT', True, None, 'Reversa del movimiento 313.', False, False, False, False),
    ('641', 'Despacho traslado entre bodegas', 'OUT', True, '642', 'Despacho a otra bodega. Requiere número de guía de despacho.', False, False, False, True),
    ('642', 'Anulación despacho traslado', 'IN', True, None, 'Reversa del movimiento 641.', False, False, False, False),
    ('701', 'Diferencia inventario positiva', 'IN', True, '702', 'Contabilización de diferencia positiva desde documento de inventario.', False, False, False, False),
    ('702', 'Anulación diferencia inventario positiva', 'OUT', True, None, 'Reversa del movimiento 701.', False, False, False, False),
    ('711', 'Diferencia inventario negativa', 'OUT', True, '712', 'Contabilización de diferencia negativa desde documento de inventario.', False, False, False, False),
    ('712', 'Anulación diferencia inventario negativa', 'IN', True, None, 'Reversa del movimiento 711.', False, False, False, False),
    ('Y03', 'Merma', 'OUT', True, 'Y04', 'Salida por merma.', False, False, False, False),
    ('Y04', 'Anulación merma', 'IN', True, None, 'Reversa del movimiento Y03.', False, False, False, False),
    ('Y05', 'Baja por vencimiento', 'OUT', True, 'Y06', 'Salida por vencimiento.', False, False, False, False),
    ('Y06', 'Anulación baja por vencimiento', 'IN', True, None, 'Reversa del movimiento Y05.', False, False, False, False),
    ('901', 'Bloqueo de lote', 'CTRL', False, '902', 'Bloquea el lote para movimientos operativos.', False, False, False, False),
    ('902', 'Desbloqueo de lote', 'CTRL', False, None, 'Desbloquea el lote.', False, False, False, False),
]


class Command(BaseCommand):
    help = 'Carga o actualiza las clases de movimiento base tipo SAP.'

    def handle(self, *args, **options):
        created = {}
        for code, name, nature, affects_stock, reverse, legend, req_supplier, req_cost, req_invoice, req_delivery in MOVEMENTS:
            mt, _ = MovementType.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'nature': nature,
                    'affects_stock': affects_stock,
                    'legend': legend,
                    'requires_supplier': req_supplier,
                    'requires_unit_cost': req_cost,
                    'requires_invoice_number': req_invoice,
                    'requires_delivery_note_number': req_delivery,
                },
            )
            mt.name = name
            mt.nature = nature
            mt.affects_stock = affects_stock
            mt.legend = legend
            mt.requires_supplier = req_supplier
            mt.requires_unit_cost = req_cost
            mt.requires_invoice_number = req_invoice
            mt.requires_delivery_note_number = req_delivery
            mt.save()
            created[code] = mt
        for movement in MOVEMENTS:
            code = movement[0]
            reverse = movement[4]
            if reverse:
                created[code].reverse_type = created.get(reverse)
                created[code].save(update_fields=['reverse_type'])
        self.stdout.write(self.style.SUCCESS('Tipos de movimiento cargados.'))
