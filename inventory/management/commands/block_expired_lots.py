from django.core.management.base import BaseCommand
from inventory.services import block_expired_lots


class Command(BaseCommand):
    help = 'Bloquea automáticamente los lotes con fecha de vencimiento pasada.'

    def handle(self, *args, **options):
        block_expired_lots()
        self.stdout.write(self.style.SUCCESS('Lotes vencidos bloqueados correctamente.'))
