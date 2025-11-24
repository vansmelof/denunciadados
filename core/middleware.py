from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class LGPDAuditMiddleware(MiddlewareMixin):
    """Middleware para auditoria de acesso a dados pessoais"""

    def process_view(self, request, view_func, view_args, view_kwargs):
        # Log de acesso a views que manipulam dados pessoais
        if hasattr(view_func, 'view_class'):
            view_name = view_func.view_class.__name__
        else:
            view_name = view_func.__name__

        # Views que acessam dados sensíveis
        views_sensiveis = ['DetalheDenuncia', 'EditarDenuncia', 'APIDenunciaView']

        if any(sensivel in view_name for sensivel in views_sensiveis):
            logger.info(
                f"ACESSO_LGPD - Usuário: {request.user} - "
                f"View: {view_name} - IP: {self.get_client_ip(request)}"
            )

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Middleware para headers de segurança conformes LGPD"""

    def process_response(self, request, response):
        # Headers de segurança
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'

        # Headers de privacidade
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        return response