from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib.auth.decorators import permission_required, login_required
from django.views.decorators.http import require_http_methods
from .models import Denuncia, Empresa, Consentimento, LogAcesso
from .forms import LGPDDenunciaForm, EmpresaForm
from .utils import LGDPUtils, DataSubjectRequest
import logging

logger = logging.getLogger(__name__)


# CRUD para Denúncias - Conforme LGPD

@require_http_methods(["GET"])
def lista_denuncias(request):
    """Lista denúncias com dados anonimizados"""
    if not request.user.has_perm('core.view_anonymized_data'):
        return HttpResponseForbidden("Sem permissão para acessar este recurso")

    denuncias = Denuncia.objects.all()

    # Log de acesso
    LogAcesso.objects.create(
        usuario=request.user.username if request.user.is_authenticated else 'Anônimo',
        acao='LISTA_DENUNCIAS',
        motivo_acesso='Consulta geral de denúncias',
        ip_address=get_client_ip(request)
    )

    return render(request, 'lista_denuncias.html', {'denuncias': denuncias})


@require_http_methods(["GET"])
@permission_required('core.view_anonymized_data')
def detalhe_denuncia(request, id):
    """Detalhes de denúncia com controle de acesso"""
    denuncia = get_object_or_404(Denuncia, id=id)

    # Log de acesso detalhado
    LogAcesso.objects.create(
        usuario=request.user.username,
        denuncia=denuncia,
        acao='DETALHE_DENUNCIA',
        motivo_acesso=f'Acesso aos detalhes da denúncia {id}',
        ip_address=get_client_ip(request)
    )

    return render(request, 'detalhe_denuncia.html', {'denuncia': denuncia})


@require_http_methods(["GET", "POST"])
def nova_denuncia(request):
    """Cria nova denúncia com consentimento LGPD"""
    if request.method == 'POST':
        form = LGPDDenunciaForm(request.POST, request.FILES)
        if form.is_valid():
            denuncia = form.save(commit=False)

            # Base legal para tratamento
            denuncia.base_legal = 'legitimate_interest'

            # Salva a denúncia
            denuncia.save()

            # Registra consentimento
            Consentimento.objects.create(
                denuncia=denuncia,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                versao_termos='1.0',
                cookies_aceitos=request.COOKIES.get('cookies_aceitos', False),
                marketing_aceito=form.cleaned_data.get('consentimento_comunicacao', False)
            )

            # Log do sistema
            logger.info(f"NOVA_DENUNCIA_LGPD - ID: {denuncia.id} - Hash: {denuncia.hash_denunciante}")

            messages.success(request,
                             'Denúncia registrada com sucesso! ' +
                             'Seu número de protocolo é: ' + denuncia.hash_denunciante[:16].upper()
                             )
            return redirect('politica_privacidade')
    else:
        form = LGPDDenunciaForm()

    return render(request, 'nova_denuncia.html', {
        'form': form,
        'show_consent': True
    })


@require_http_methods(["GET", "POST"])
@permission_required('core.change_denuncia')
def editar_denuncia(request, id):
    """Edita denúncia existente com auditoria"""
    denuncia = get_object_or_404(Denuncia, id=id)

    if request.method == 'POST':
        form = LGPDDenunciaForm(request.POST, request.FILES, instance=denuncia)
        if form.is_valid():
            form.save()

            # Log de alteração
            LogAcesso.objects.create(
                usuario=request.user.username,
                denuncia=denuncia,
                acao='EDITAR_DENUNCIA',
                motivo_acesso=f'Edição da denúncia {id}',
                ip_address=get_client_ip(request)
            )

            messages.success(request, 'Denúncia atualizada com sucesso!')
            return redirect('detalhe_denuncia', id=denuncia.id)
    else:
        form = LGPDDenunciaForm(instance=denuncia)

    return render(request, 'editar_denuncia.html', {'form': form, 'denuncia': denuncia})


# API Views para integração

@method_decorator(csrf_exempt, name='dispatch')
class APILGDPDenunciaView(View):
    """API para denúncias com compliance LGPD"""

    def post(self, request):
        form = LGPDDenunciaForm(request.POST, request.FILES)
        if form.is_valid():
            denuncia = form.save(commit=False)
            denuncia.base_legal = 'consent'
            denuncia.save()

            # Registra consentimento via API
            Consentimento.objects.create(
                denuncia=denuncia,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                versao_termos='1.0',
                cookies_aceitos=True,
                marketing_aceito=form.cleaned_data.get('consentimento_comunicacao', False)
            )

            return JsonResponse({
                'success': True,
                'message': 'Denúncia registrada com sucesso',
                'protocolo': denuncia.hash_denunciante[:16].upper(),
                'data_expiracao': denuncia.data_expiracao.isoformat()
            })
        else:
            return JsonResponse({
                'success': False,
                'errors': form.errors
            }, status=400)


# Views para Direitos do Titular

@require_http_methods(["GET", "POST"])
def direito_acesso(request):
    """Permite que titulares acessem seus dados"""
    if request.method == 'POST':
        protocolo = request.POST.get('protocolo', '').strip().lower()
        if protocolo:
            dsr = DataSubjectRequest(protocolo)
            denuncias = dsr.access_request()
            return render(request, 'acesso_titular.html', {'denuncias': denuncias})

    return render(request, 'solicitar_acesso.html')


@require_http_methods(["POST"])
@csrf_exempt
def direito_esquecimento(request):
    """Implementa direito ao esquecimento"""
    protocolo = request.POST.get('protocolo', '').strip().lower()
    if protocolo:
        dsr = DataSubjectRequest(protocolo)
        quantidade = dsr.deletion_request()

        logger.info(f"DIREITO_ESQUECIMENTO - Protocolo: {protocolo} - Itens afetados: {quantidade}")

        return JsonResponse({
            'success': True,
            'message': f'{quantidade} registro(s) foram anonimizados',
            'protocolo': protocolo
        })

    return JsonResponse({'success': False, 'error': 'Protocolo inválido'}, status=400)


# Views de Transparência

def politica_privacidade(request):
    """Exibe política de privacidade"""
    return render(request, 'politica_privacidade.html')


def termo_consentimento(request):
    """Exibe termos de consentimento"""
    return render(request, 'termo_consentimento.html')


def relatorio_conformidade(request):
    """Relatório de conformidade LGPD (acesso restrito)"""
    if not request.user.is_staff:
        return HttpResponseForbidden("Acesso restrito")

    relatorio = LGDPUtils.gerar_relatorio_conformidade()
    return render(request, 'relatorio_conformidade.html', {'relatorio': relatorio})


# Utilitário para IP
def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')