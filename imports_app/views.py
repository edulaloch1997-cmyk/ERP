from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect, render
from django.views import View
from openpyxl import load_workbook
from catalog.models import Supplier, Product, Unit, Category, AssetType
from warehouses.models import Warehouse, Storage, Location
from fixed_assets.models import FixedAsset
from inventory.models import Lot
from quality.models import LotQualityRecord
from maintenance.models import MaintenancePlan, MaintenanceWorkOrder
from recipes.models import Recipe
from sales.models import Customer
from users.models import User
from .forms import UploadFileForm


class SuperuserRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser


class ImportHubView(SuperuserRequiredMixin, View):
    template_name = 'imports/hub.html'
    def get(self, request):
        return render(request, self.template_name)


class BaseImportView(SuperuserRequiredMixin, View):
    template_name = 'imports/upload.html'
    title = 'Carga masiva'
    template_file = None  # nombre del archivo xlsx descargable

    def get(self, request):
        return render(request, self.template_name, {
            'form': UploadFileForm(),
            'title': self.title,
            'template_file': self.template_file,
        })

    def process_rows(self, ws):
        raise NotImplementedError

    def post(self, request):
        form = UploadFileForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, self.template_name, {
                'form': form, 'title': self.title, 'template_file': self.template_file
            })
        wb = load_workbook(form.cleaned_data['excel_file'])
        ws = wb.active
        count, errors = self.process_rows(ws)
        for err in errors[:10]:
            messages.warning(request, err)
        if count:
            messages.success(request, f'{count} registros procesados correctamente.')
        elif not errors:
            messages.info(request, 'No se encontraron filas para procesar.')
        return redirect('imports:hub')


# ─── Catálogo ──────────────────────────────────────────────────────────────

class ImportUnitsView(BaseImportView):
    title = 'Carga masiva de unidades'
    template_file = 'plantilla_unidades.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                Unit.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={'name': str(row[1] or '').strip()}
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportCategoriesView(BaseImportView):
    title = 'Carga masiva de categorías'
    template_file = 'plantilla_categorias.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                Category.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={'name': str(row[1] or '').strip()}
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportSuppliersView(BaseImportView):
    title = 'Carga masiva de proveedores'
    template_file = 'plantilla_proveedores.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                Supplier.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={
                        'tax_id':        str(row[1] or '').strip(),
                        'name':          str(row[2] or '').strip(),
                        'short_name':    str(row[3] or '').strip(),
                        'supplier_type': str(row[4] or 'NAC').strip() or 'NAC',
                        'country':       str(row[5] or '').strip(),
                        'email':         str(row[6] or '').strip(),
                        'phone':         str(row[7] or '').strip(),
                        'active':        bool(row[8]) if row[8] is not None else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportProductsView(BaseImportView):
    title = 'Carga masiva de productos'
    template_file = 'plantilla_productos.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                unit = Unit.objects.get(code=str(row[3]).strip())
                category = Category.objects.get(code=str(row[2]).strip())
                Product.objects.update_or_create(
                    internal_code=str(row[0]).strip(),
                    defaults={
                        'barcode':       str(row[1] or '').strip() or None,
                        'name':          str(row[4]).strip(),
                        'category':      category,
                        'unit':          unit,
                        'product_type':  str(row[5] or 'MP').strip(),
                        'controls_lot':  bool(row[6]) if row[6] is not None else True,
                        'controls_expiry': bool(row[7]) if row[7] is not None else True,
                        'shelf_life_days': int(row[8] or 0),
                        'standard_cost': float(row[9] or 0),
                        'active':        bool(row[10]) if row[10] is not None else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Bodegas ───────────────────────────────────────────────────────────────

class ImportWarehousesView(BaseImportView):
    title = 'Carga masiva de bodegas'
    template_file = 'plantilla_bodegas.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                Warehouse.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={
                        'name':            str(row[1]).strip(),
                        'management_type': str(row[2] or 'IM').strip(),
                        'active':          bool(row[3]) if row[3] is not None else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportStoragesView(BaseImportView):
    title = 'Carga masiva de almacenes'
    template_file = 'plantilla_almacenes.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                wh = Warehouse.objects.get(code=str(row[0]).strip())
                Storage.objects.update_or_create(
                    warehouse=wh, code=str(row[1]).strip(),
                    defaults={
                        'name':          str(row[2] or '').strip(),
                        'is_production': str(row[3]).strip().lower() == 'true' if row[3] else False,
                        'is_reception':  str(row[4]).strip().lower() == 'true' if row[4] else False,
                        'is_dispatch':   str(row[5]).strip().lower() == 'true' if row[5] else False,
                        'is_quarantine': str(row[6]).strip().lower() == 'true' if row[6] else False,
                        'active':        str(row[7]).strip().lower() != 'false' if row[7] else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportLocationsView(BaseImportView):
    title = 'Carga masiva de ubicaciones'
    template_file = 'plantilla_ubicaciones.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                wh = Warehouse.objects.get(code=str(row[0]).strip())
                st = Storage.objects.get(warehouse=wh, code=str(row[1]).strip())
                Location.objects.update_or_create(
                    storage=st, code=str(row[2]).strip(),
                    defaults={
                        'aisle':      str(row[3] or '').strip(),
                        'level':      str(row[4] or '').strip(),
                        'position':   str(row[5] or '').strip(),
                        'is_generic': str(row[6]).strip().lower() == 'true' if row[6] else False,
                        'active':     str(row[7]).strip().lower() != 'false' if row[7] else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Activos ───────────────────────────────────────────────────────────────

class ImportAssetTypesView(BaseImportView):
    title = 'Carga masiva de tipos de activo'
    template_file = 'plantilla_tipos_activo.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                AssetType.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={
                        'name':           str(row[1]).strip(),
                        'requires_plate': str(row[2]).strip().lower() == 'true' if row[2] else False,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportFixedAssetsView(BaseImportView):
    title = 'Carga masiva de activos fijos'
    template_file = 'plantilla_activos_fijos.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                asset_type = AssetType.objects.get(code=str(row[2]).strip())
                defaults = {
                    'asset_type':    asset_type,
                    'name':          str(row[1] or '').strip(),
                    'serial_number': str(row[7] or '').strip(),
                    'plate':         str(row[8] or '').strip(),
                    'active':        str(row[11]).strip().lower() != 'false' if row[11] else True,
                }
                if row[3]:
                    try:
                        defaults['supplier'] = Supplier.objects.get(code=str(row[3]).strip())
                    except Supplier.DoesNotExist:
                        pass
                FixedAsset.objects.update_or_create(code=str(row[0]).strip(), defaults=defaults)
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Inventario ────────────────────────────────────────────────────────────

class ImportLotsView(BaseImportView):
    title = 'Carga masiva de lotes'
    template_file = 'plantilla_lotes.xlsx'

    def process_rows(self, ws):
        from datetime import date
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                product = Product.objects.get(internal_code=str(row[0]).strip())
                defaults = {
                    'status': str(row[5] or 'AVAILABLE').strip(),
                    'notes':  str(row[6] or '').strip(),
                }
                if row[2]:
                    try:
                        defaults['supplier'] = Supplier.objects.get(code=str(row[2]).strip())
                    except Supplier.DoesNotExist:
                        pass
                if row[3]:
                    defaults['production_date'] = row[3] if isinstance(row[3], date) else str(row[3])
                if row[4]:
                    defaults['expiry_date'] = row[4] if isinstance(row[4], date) else str(row[4])
                Lot.objects.update_or_create(
                    product=product,
                    lot_number=str(row[1]).strip(),
                    defaults=defaults,
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Calidad ───────────────────────────────────────────────────────────────

class ImportQualityRecordsView(BaseImportView):
    title = 'Carga masiva de registros de calidad'
    template_file = 'plantilla_registros_calidad.xlsx'

    def process_rows(self, ws):
        from datetime import date
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                product = Product.objects.get(internal_code=str(row[0]).strip())
                lot = Lot.objects.get(product=product, lot_number=str(row[1]).strip())
                insp_date = row[2] if isinstance(row[2], date) else str(row[2])
                LotQualityRecord.objects.create(
                    lot=lot,
                    inspection_date=insp_date,
                    status=str(row[3] or 'REL').strip(),
                    result=str(row[4] or '').strip(),
                    observations=str(row[5] or '').strip(),
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Mantención ────────────────────────────────────────────────────────────

class ImportMaintenancePlansView(BaseImportView):
    title = 'Carga masiva de planes de mantención'
    template_file = 'plantilla_planes_mantencion.xlsx'

    def process_rows(self, ws):
        from datetime import date
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                asset = FixedAsset.objects.get(code=str(row[0]).strip())
                planned = row[3] if isinstance(row[3], date) else str(row[3])
                MaintenancePlan.objects.create(
                    asset=asset,
                    name=str(row[1]).strip(),
                    frequency=str(row[2] or 'ANUAL').strip(),
                    start_date=planned,
                    annual_budget=float(row[4] or 0),
                    checklist_required=str(row[5]).strip().lower() != 'false' if row[5] else True,
                    active=str(row[6]).strip().lower() != 'false' if row[6] else True,
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


class ImportWorkOrdersView(BaseImportView):
    title = 'Carga masiva de órdenes de trabajo'
    template_file = 'plantilla_ordenes_trabajo.xlsx'

    def process_rows(self, ws):
        from datetime import date
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                asset = FixedAsset.objects.get(code=str(row[0]).strip())
                plan = None
                if row[1]:
                    plan = MaintenancePlan.objects.filter(
                        asset=asset, name__icontains=str(row[1]).strip()
                    ).first()
                sched = row[3] if isinstance(row[3], date) else (str(row[3]) if row[3] else None)
                exec_d = row[4] if isinstance(row[4], date) else (str(row[4]) if row[4] else None)
                MaintenanceWorkOrder.objects.update_or_create(
                    code=str(row[2]).strip(),
                    defaults={
                        'asset':           asset,
                        'plan':            plan,
                        'scheduled_date':  sched,
                        'executed_date':   exec_d,
                        'status':          str(row[5] or 'OPEN').strip(),
                        'estimated_cost':  float(row[6] or 0),
                        'real_cost':       float(row[7] or 0),
                        'description':     str(row[8] or '').strip(),
                        'checklist_text':  str(row[9] or '').strip(),
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Ventas ────────────────────────────────────────────────────────────────

class ImportCustomersView(BaseImportView):
    title = 'Carga masiva de clientes'
    template_file = 'plantilla_clientes.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                Customer.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={
                        'tax_id':     str(row[1] or '').strip(),
                        'name':       str(row[2] or '').strip(),
                        'short_name': str(row[3] or '').strip(),
                        'email':      str(row[4] or '').strip(),
                        'phone':      str(row[5] or '').strip(),
                        'address':    str(row[6] or '').strip(),
                        'active':     str(row[7]).strip().lower() != 'false' if row[7] else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Recetas ───────────────────────────────────────────────────────────────

class ImportRecipesView(BaseImportView):
    title = 'Carga masiva de recetas'
    template_file = 'plantilla_recetas.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                product = Product.objects.get(internal_code=str(row[1]).strip())
                Recipe.objects.update_or_create(
                    code=str(row[0]).strip(),
                    defaults={
                        'product': product,
                        'version': str(row[2] or '1').strip(),
                        'active':  str(row[3]).strip().lower() != 'false' if row[3] else True,
                    }
                )
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors


# ─── Usuarios ──────────────────────────────────────────────────────────────

class ImportUsersView(BaseImportView):
    title = 'Carga masiva de usuarios'
    template_file = 'plantilla_usuarios.xlsx'

    def process_rows(self, ws):
        count, errors = 0, []
        for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row[0]:
                continue
            try:
                user, created = User.objects.get_or_create(username=str(row[0]).strip())
                user.email      = str(row[1] or '').strip()
                user.first_name = str(row[2] or '').strip()
                user.last_name  = str(row[3] or '').strip()
                if row[4]:
                    user.employee_code = str(row[4]).strip()
                if created and row[5]:
                    user.set_password(str(row[5]).strip())
                user.save()
                count += 1
            except Exception as e:
                errors.append(f'Fila {i}: {e}')
        return count, errors
