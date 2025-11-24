import hashlib
import secrets
from datetime import datetime, timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


class LGDPUtils:
    """Utilitários para conformidade com LGPD"""

    @staticmethod
    def pseudonimizar_dados(texto):
        """Pseudonimiza dados sensíveis"""
        if not texto:
            return None
        salt = secrets.token_bytes(32)
        return hashlib.sha256(salt + texto.encode()).hexdigest()

    @staticmethod
    def verificar_expiracao_dados():
        """Verifica e remove dados expirados"""
        from .models import Denuncia
        data_limite = timezone.now() - timedelta(days=730)  # 2 anos

        denuncias_expiradas = Denuncia.objects.filter(
            data_expiracao__lt=timezone.now()
        )

        for denuncia in denuncias_expiradas:
            denuncia.delete_personal_data()
            denuncia.status = 'arquivado'
            denuncia.save()

    @staticmethod
    def gerar_relatorio_conformidade():
        """Gera relatório de conformidade LGPD"""
        from .models import Denuncia, LogAcesso

        total_denuncias = Denuncia.objects.count()
        denuncias_ativas = Denuncia.objects.filter(
            data_expiracao__gt=timezone.now()
        ).count()
        acessos_30_dias = LogAcesso.objects.filter(
            data_acesso__gte=timezone.now() - timedelta(days=30)
        ).count()

        return {
            'total_denuncias': total_denuncias,
            'denuncias_ativas': denuncias_ativas,
            'acessos_recentes': acessos_30_dias,
            'data_geracao': timezone.now().isoformat()
        }

    @staticmethod
    def notificar_encarregado_dados(assunto, mensagem):
        """Notifica o encarregado de dados (DPO)"""
        if hasattr(settings, 'DPO_EMAIL'):
            send_mail(
                assunto,
                mensagem,
                settings.DEFAULT_FROM_EMAIL,
                [settings.DPO_EMAIL],
                fail_silently=False,
            )


class DataSubjectRequest:
    """Classe para tratar solicitações dos titulares"""

    def __init__(self, hash_denunciante):
        self.hash_denunciante = hash_denunciante

    def access_request(self):
        """Direito de acesso aos dados"""
        from .models import Denuncia
        return Denuncia.objects.filter(hash_denunciante=self.hash_denunciante)

    def deletion_request(self):
        """Direito ao esquecimento"""
        from .models import Denuncia
        denuncias = Denuncia.objects.filter(hash_denunciante=self.hash_denunciante)

        for denuncia in denuncias:
            denuncia.delete_personal_data()

        return len(denuncias)