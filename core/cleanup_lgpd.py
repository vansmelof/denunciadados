from django.core.management.base import BaseCommand
from core.utils import LGDPUtils


class Command(BaseCommand):
    help = 'Limpa dados expirados conforme LGPD'

    def handle(self, *args, **options):
        LGDPUtils.verificar_expiracao_dados()
        self.stdout.write(
            self.style.SUCCESS('Limpeza de dados LGPD concluída com sucesso!')
        )