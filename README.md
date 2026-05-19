# ERP Django — Sistema completo estilo SAP

## Instalación rápida

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

pip install -r requirements.txt

python manage.py makemigrations
python manage.py migrate
python manage.py seed_movement_types   # Carga tipos de mov. SAP (101,103,201,etc.)
python manage.py seed_uom              # Carga 29 unidades estándar + conversiones
python manage.py createsuperuser
python manage.py seed_demo_data        # Datos ficticios (bodegas, materiales, stock)
python manage.py runserver
```

## Equivalencias SAP

| T-Code SAP | Módulo | URL |
|-----------|--------|-----|
| MM01 | Crear material | /catalog/products/new/ |
| MM02 | Modificar material | /catalog/products/{pk}/edit/ |
| MM03 | Visualizar material | /catalog/products/{pk}/ |
| ME21N | Crear OC | /compras/new/ |
| ME23N | Ver OC | /compras/{pk}/ |
| MIGO | Entrada mercancías | /inventory/migo/ |
| MB51 | Lista movimientos | /reportes/movements/ |
| MB52 | Stock + tránsito | /reportes/stock/ |
| ME27 | Pedido traslado | /transfers/ |
| CS01 | Crear BOM | /produccion/bom/new/ |
| CS03 | Ver BOM | /produccion/bom/{pk}/ |
| COR1 | Crear OP | /produccion/orders/new/ |
| COR6N | Confirmar consumo | /produccion/orders/{pk}/confirm/ |
| CORT | Notificar PT | (desde detalle OP) |
| COOISPI | Lista órdenes | /produccion/orders/ |
| VA01 | Crear pedido venta | /ventas/orders/new/ |
| IW31 | Nueva OT | /maintenance/workorders/new/ |
| AS01 | Nuevo activo fijo | /assets/new/ |

## Módulos
- **MM** — Maestro materiales, proveedores, categorías, UoM con conversiones
- **WM/IM** — MIGO (OC y traslados), MB51, MB52 con stock en tránsito
- **PP** — BOM (CS01/CS03), Órdenes fabricación (COR1/COR6N/CORT/COOISPI)
- **SD** — Clientes, pedidos de venta
- **PM** — Planes y órdenes de mantención con checklist y adjuntos
- **QM** — Control calidad por lote + HACCP con PCC configurables
- **AA** — Activo fijo con tipos de activo
- **Reportes** — MB51, MB52 (con tránsito), vencimientos — todos exportables a Excel
- **API REST** — /api/v1/ con DRF
- **Cargas masivas** — Excel para todos los maestros
