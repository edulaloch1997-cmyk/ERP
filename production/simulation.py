"""
PP — Simulador de disponibilidad de stock para producción.

Dado un plan de producción (lista de PT + cantidades), calcula:
- Qué componentes se necesitan (expandiendo BOMs recursivamente, incluye HALB)
- Cuánto stock hay disponible
- Qué alcanza y qué falta
- Cuántas raciones/unidades se pueden producir con el stock actual
"""
from decimal import Decimal
from collections import defaultdict
from inventory.models import StockBalance


def _expand_bom(product, qty_needed, depth=0, max_depth=5):
    """
    Recursively expand a product's active BOM into raw material requirements.
    HALB lines are expanded further into their own components.
    Returns: {product_id: {'product': p, 'qty': Decimal, 'unit': u, 'via': [path]}}
    """
    if depth > max_depth:
        return {}

    from production.models import BOM
    bom = (BOM.objects
               .filter(product=product, active=True)
               .order_by('-version')
               .first())

    if bom is None:
        # No BOM — treat as raw material leaf
        return {product.pk: {
            'product': product,
            'qty':     qty_needed,
            'unit':    product.unit,
            'via':     [product.internal_code],
        }}

    factor  = qty_needed / bom.base_qty
    reqs    = {}

    for line in bom.lines.select_related('component__unit').all():
        comp     = line.component
        qty_line = line.qty_with_scrap * factor

        if line.line_role == 'HALB':
            # Expand this sub-assembly recursively
            sub = _expand_bom(comp, qty_line, depth + 1, max_depth)
            for pid, data in sub.items():
                if pid in reqs:
                    reqs[pid]['qty'] += data['qty']
                else:
                    reqs[pid] = dict(data)
        else:
            # Raw material / insumo
            if comp.pk in reqs:
                reqs[comp.pk]['qty'] += qty_line
            else:
                reqs[comp.pk] = {
                    'product': comp,
                    'qty':     qty_line,
                    'unit':    line.unit,
                    'via':     [product.internal_code, comp.internal_code],
                }

    return reqs


def simulate_production(plan, warehouse_id=None):
    """
    plan: list of {'product': Product, 'qty': Decimal}
    Returns simulation result dict.
    """
    # Step 1: Aggregate all raw material requirements
    total_reqs = {}  # product_pk → {product, qty, unit, via}

    for item in plan:
        product  = item['product']
        qty      = Decimal(str(item['qty']))
        expanded = _expand_bom(product, qty)

        for pid, data in expanded.items():
            if pid in total_reqs:
                total_reqs[pid]['qty'] += data['qty']
            else:
                total_reqs[pid] = dict(data)

    # Step 2: Check available stock for each requirement
    results = []
    all_ok  = True

    for pid, req in total_reqs.items():
        available = (
            StockBalance.objects
            .filter(product_id=pid, lot__status='AVAILABLE', quantity__gt=0)
            .aggregate(total=__import__('django.db.models', fromlist=['Sum']).Sum('quantity'))
        )['total'] or Decimal('0')

        needed  = req['qty']
        ok      = available >= needed
        missing = max(Decimal('0'), needed - available)
        cover_pct = min(100, int(available / needed * 100)) if needed > 0 else 100

        if not ok:
            all_ok = False

        results.append({
            'product':     req['product'],
            'unit':        req['unit'],
            'qty_needed':  needed,
            'qty_available': available,
            'missing':     missing,
            'ok':          ok,
            'cover_pct':   cover_pct,
            'via':         req.get('via', []),
        })

    # Sort: missing first, then by product code
    results.sort(key=lambda r: (r['ok'], r['product'].internal_code))

    # Step 3: How many units of each PT can we actually make?
    pt_feasibility = []
    for item in plan:
        product  = item['product']
        qty_plan = Decimal(str(item['qty']))
        expanded = _expand_bom(product, qty_plan)

        # Find limiting factor
        max_factor = Decimal('999999')
        for pid, req in expanded.items():
            avail = (
                StockBalance.objects
                .filter(product_id=pid, lot__status='AVAILABLE', quantity__gt=0)
                .aggregate(total=__import__('django.db.models', fromlist=['Sum']).Sum('quantity'))
            )['total'] or Decimal('0')
            if req['qty'] > 0:
                factor = avail / req['qty']
                if factor < max_factor:
                    max_factor = factor

        max_producible = qty_plan * min(max_factor, Decimal('1'))
        pt_feasibility.append({
            'product':        product,
            'qty_planned':    qty_plan,
            'qty_possible':   max_producible.quantize(Decimal('0.001')),
            'feasible':       max_factor >= Decimal('1'),
            'cover_pct':      min(100, int(max_factor * 100)),
        })

    return {
        'components':    results,
        'pt_feasibility': pt_feasibility,
        'all_ok':        all_ok,
        'total_items':   len(results),
        'missing_count': sum(1 for r in results if not r['ok']),
    }
