import io
from datetime import date
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views import View
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from inventory.models import StockBalance, InventoryMovement, Lot, MovementType
from catalog.models import Product
from transfers.models import Transfer, TransferLine
from warehouses.models import Warehouse


def _header_row(ws, cols):
    fill = PatternFill("solid", fgColor="13263B")
    font = Font(bold=True, color="FFFFFF", size=11)
    for i, col in enumerate(cols, 1):
        c = ws.cell(row=1, column=i, value=col)
        c.fill = fill; c.font = font
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 20
    ws.freeze_panes = "A2"

def _auto_width(ws):
    for col in ws.columns:
        w = max((len(str(c.value or '')) for c in col), default=8)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(w + 4, 50)


class ReportHubView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'reports/hub.html')


# ── MB52 — Stock actual + tránsito ─────────────────────────────────────────
class StockReportView(LoginRequiredMixin, View):

    def get(self, request):
        wh_id = request.GET.get('warehouse', '')
        mat_q = request.GET.get('material', '')
        st_id = request.GET.get('storage', '')
        fmt   = request.GET.get('format', 'html')

        # Show filter screen first if no criteria given (SAP MB52 style)
        if not wh_id and not mat_q and fmt == 'html' and 'run' not in request.GET:
            return render(request, 'reports/stock_filter.html', {
                'warehouses': Warehouse.objects.filter(active=True).order_by('code'),
            })

        qs = StockBalance.objects.select_related(
            'product__unit', 'lot', 'warehouse', 'storage', 'location'
        ).filter(quantity__gt=0).order_by('warehouse__code', 'lot__status', 'product__internal_code')

        if wh_id:
            qs = qs.filter(warehouse_id=wh_id)
        if st_id:
            qs = qs.filter(storage_id=st_id)
        if mat_q:
            qs = qs.filter(
                Q(product__internal_code__icontains=mat_q) |
                Q(product__name__icontains=mat_q)
            )

        # Transit stock
        transit_lines = TransferLine.objects.select_related(
            'product__unit', 'lot',
            'transfer__warehouse_from', 'transfer__warehouse_to',
            'storage_to', 'location_to'
        ).filter(transfer__status__in=('DISPATCHED', 'PARTIAL'))
        if wh_id:
            transit_lines = transit_lines.filter(transfer__warehouse_to_id=wh_id)

        if fmt == 'xlsx':
            return self._export_xlsx(qs, transit_lines)

        # Storages for filter dropdown
        from warehouses.models import Storage
        storages = Storage.objects.filter(warehouse_id=wh_id) if wh_id else Storage.objects.none()

        return render(request, 'reports/stock_report.html', {
            'balances':      qs[:2000],
            'transit_lines': transit_lines[:500],
            'warehouses':    Warehouse.objects.filter(active=True).order_by('code'),
            'storages':      storages,
            'total_count':   qs.count(),
            'transit_count': transit_lines.count(),
            'warehouse_id':  wh_id,
            'storage_id':    st_id,
            'material_q':    mat_q,
        })

    def _export_xlsx(self, qs, transit_lines):
        wb = openpyxl.Workbook()
        ws1 = wb.active
        ws1.title = 'MB52 — Stock Actual'
        cols1 = ['Bodega','Almacén','Ubicación','Cód. Material','Descripción',
                 'Lote','Vencimiento','Estado lote','Cantidad','UoM','Costo unit.','Total']
        _header_row(ws1, cols1)
        red = PatternFill("solid", fgColor="FDECEA")
        yel = PatternFill("solid", fgColor="FFF9E6")
        for r, b in enumerate(qs, 2):
            days = (b.lot.expiry_date - date.today()).days if b.lot.expiry_date else 9999
            ws1.append([
                b.warehouse.code, b.storage.code, b.location.code,
                b.product.internal_code, b.product.name,
                b.lot.lot_number, b.lot.expiry_date,
                b.lot.get_status_display(),
                float(b.quantity), b.product.unit.code,
                float(b.unit_cost), float(b.quantity * b.unit_cost),
            ])
            if days < 0:
                for c in range(1, 13): ws1.cell(r, c).fill = red
            elif days <= 30:
                for c in range(1, 13): ws1.cell(r, c).fill = yel

        _auto_width(ws1)

        ws2 = wb.create_sheet('En Tránsito')
        cols2 = ['N° Traslado','Estado','Bodega Origen','Bodega Destino',
                 'Cód. Material','Descripción','Lote','Cant. Despachada',
                 'Cant. Recibida','Pendiente','UoM']
        _header_row(ws2, cols2)
        for tl in transit_lines:
            pending = float(tl.quantity_dispatched) - float(tl.quantity_received)
            ws2.append([
                tl.transfer.number, tl.transfer.get_status_display(),
                tl.transfer.warehouse_from.code, tl.transfer.warehouse_to.code,
                tl.product.internal_code, tl.product.name, tl.lot.lot_number,
                float(tl.quantity_dispatched), float(tl.quantity_received),
                pending, tl.product.unit.code,
            ])
        _auto_width(ws2)

        buf = io.BytesIO()
        wb.save(buf); buf.seek(0)
        resp = HttpResponse(buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="MB52_{date.today():%Y%m%d}.xlsx"'
        return resp


# ── MB51 — Movimientos ─────────────────────────────────────────────────────
class MovementReportView(LoginRequiredMixin, View):

    def get(self, request):
        fmt       = request.GET.get('format', 'html')
        date_from = request.GET.get('date_from', '')
        date_to   = request.GET.get('date_to', '')
        mv_code   = request.GET.get('mv_code', '')
        wh_id     = request.GET.get('warehouse', '')
        q         = request.GET.get('q', '')

        qs = InventoryMovement.objects.select_related(
            'movement_type', 'product__unit', 'lot',
            'warehouse_from', 'warehouse_to', 'created_by', 'supplier',
            'purchase_order', 'transfer_order', 'production_order',
        ).order_by('-posting_date', '-id')

        if date_from: qs = qs.filter(posting_date__gte=date_from)
        if date_to:   qs = qs.filter(posting_date__lte=date_to)
        if mv_code:   qs = qs.filter(movement_type__code=mv_code)
        if wh_id:
            qs = qs.filter(Q(warehouse_from_id=wh_id) | Q(warehouse_to_id=wh_id))
        if q:
            qs = qs.filter(
                Q(product__internal_code__icontains=q) | Q(product__name__icontains=q) |
                Q(lot__lot_number__icontains=q) | Q(material_document_number__icontains=q) |
                Q(reference__icontains=q) | Q(invoice_number__icontains=q)
            )

        if fmt == 'xlsx':
            return self._export_xlsx(qs)

        return render(request, 'reports/movement_report.html', {
            'movements':      qs[:500],
            'total_count':    qs.count(),
            'movement_types': MovementType.objects.filter(active=True).order_by('code'),
            'warehouses':     Warehouse.objects.filter(active=True).order_by('code'),
            'date_from': date_from, 'date_to': date_to,
            'mv_code': mv_code, 'wh_id': wh_id, 'q': q,
        })

    def _export_xlsx(self, qs):
        wb = openpyxl.Workbook()
        ws = wb.active; ws.title = 'MB51 — Movimientos'
        cols = ['N° Documento','Fecha contable','Clase Mov.','Descripción',
                'Cód. Material','Descripción Material','Lote','UoM',
                'Bodega Origen','Bodega Destino','Cantidad','Costo Unit.',
                'Costo Total','Orden / Pedido','Referencia','Proveedor','Creado por']
        _header_row(ws, cols)
        for m in qs:
            order_ref = (
                f'OC: {m.purchase_order.number}' if m.purchase_order else
                f'TR: {m.transfer_order.number}' if m.transfer_order else
                f'OP: {m.production_order.number}' if m.production_order else ''
            )
            ws.append([
                m.material_document_number, m.posting_date,
                m.movement_type.code, m.movement_type.name,
                m.product.internal_code, m.product.name,
                m.lot.lot_number, m.product.unit.code,
                m.warehouse_from.code if m.warehouse_from else '',
                m.warehouse_to.code   if m.warehouse_to   else '',
                float(m.quantity), float(m.unit_cost), float(m.total_cost),
                order_ref, m.reference,
                m.supplier.name if m.supplier else '',
                m.created_by.username,
            ])
        _auto_width(ws)
        buf = io.BytesIO(); wb.save(buf); buf.seek(0)
        resp = HttpResponse(buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="MB51_{date.today():%Y%m%d}.xlsx"'
        return resp


# ── Vencimientos ────────────────────────────────────────────────────────────
class ExpiryReportView(LoginRequiredMixin, View):

    def get(self, request):
        fmt    = request.GET.get('format', 'html')
        status = request.GET.get('status', '')
        today  = timezone.localdate()

        qs = Lot.objects.select_related('product__unit', 'supplier').order_by('expiry_date')
        if status:
            qs = qs.filter(status=status)
        else:
            qs = qs.filter(status__in=['AVAILABLE', 'BLOCKED', 'QUARANTINE', 'EXPIRED'])
        # Exclude EXPIRED lots with no remaining stock (ghost lots)
        # Use filter instead of union to avoid SQLite ORDER BY in subquery restriction
        from django.db.models import Sum
        expired_with_stock_ids = list(
            Lot.objects.filter(status='EXPIRED')
            .annotate(total_qty=Sum('stockbalance__quantity'))
            .filter(total_qty__gt=0)
            .values_list('id', flat=True)
        )
        qs = qs.exclude(status='EXPIRED') | Lot.objects.filter(id__in=expired_with_stock_ids).select_related('product__unit', 'supplier')
        qs = qs.order_by('expiry_date')

        if fmt == 'xlsx':
            return self._export_xlsx(qs, today)

        return render(request, 'reports/expiry_report.html', {
            'lots': qs[:500], 'total_count': qs.count(),
            'today': today, 'status_choices': Lot.STATUS_CHOICES,
            'status_filter': status,
        })

    def _export_xlsx(self, qs, today):
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Vencimientos'
        cols = ['Material','Cód. Material','N° Lote','Proveedor',
                'F. Elaboración','F. Vencimiento','Estado','Días restantes']
        _header_row(ws, cols)
        red = PatternFill("solid", fgColor="FDECEA")
        yel = PatternFill("solid", fgColor="FFF9E6")
        for r, lot in enumerate(qs, 2):
            days = (lot.expiry_date - today).days if lot.expiry_date else None
            ws.append([
                lot.product.name, lot.product.internal_code, lot.lot_number,
                lot.supplier.name if lot.supplier else '',
                lot.production_date, lot.expiry_date,
                lot.get_status_display(), days,
            ])
            if days is not None:
                fill = red if days < 0 else (yel if days <= 30 else None)
                if fill:
                    for c in range(1, 9): ws.cell(r, c).fill = fill
        _auto_width(ws)
        buf = io.BytesIO(); wb.save(buf); buf.seek(0)
        resp = HttpResponse(buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="vencimientos_{date.today():%Y%m%d}.xlsx"'
        return resp
