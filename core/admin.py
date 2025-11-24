from django.contrib import admin
from django.contrib.auth.models import Group
from .models import Denuncia, Empresa, Consentimento, LogAcesso


@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'cnpj', 'segmento', 'data_criacao']
    search_fields = ['nome', 'cnpj']
    readonly_fields = ['data_criacao']


@admin.register(Denuncia)
class DenunciaAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'empresa', 'tipo_incidente', 'gravidade', 'status', 'data_criacao', 'data_expiracao']
    list_filter = ['tipo_incidente', 'gravidade', 'status', 'data_criacao', 'base_legal']
    search_fields = ['titulo', 'descricao', 'empresa__nome', 'hash_denunciante']
    readonly_fields = ['data_criacao', 'data_atualizacao', 'data_expiracao', 'hash_denunciante', 'base_legal']

    fieldsets = (
        ('Dados da Denúncia', {
            'fields': ('titulo', 'descricao', 'tipo_incidente', 'gravidade', 'status')
        }),
        ('Empresa Envolvida', {
            'fields': ('empresa',)
        }),
        ('Evidências', {
            'fields': ('arquivo_evidencia', 'link_evidencia')
        }),
        ('Metadados LGPD', {
            'fields': ('hash_denunciante', 'base_legal', 'aceitou_termos', 'consentimento_comunicacao'),
            'classes': ('collapse',)
        }),
        ('Datas', {
            'fields': ('data_criacao', 'data_atualizacao', 'data_expiracao'),
            'classes': ('collapse',)
        }),
    )

    actions = ['anonymize_data']

    def anonymize_data(self, request, queryset):
        """Ação para anonimizar dados selecionados"""
        for denuncia in queryset:
            denuncia.delete_personal_data()
        self.message_user(request, f"{queryset.count()} denúncias foram anonimizadas")

    anonymize_data.short_description = "Anonimizar dados selecionados"


@admin.register(Consentimento)
class ConsentimentoAdmin(admin.ModelAdmin):
    list_display = ['denuncia', 'data_consentimento', 'versao_termos', 'ip_address']
    readonly_fields = ['data_consentimento', 'ip_address', 'user_agent']


@admin.register(LogAcesso)
class LogAcessoAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'denuncia', 'acao', 'data_acesso', 'ip_address']
    list_filter = ['acao', 'data_acesso']
    readonly_fields = ['data_acesso', 'ip_address']
    search_fields = ['usuario', 'denuncia__titulo', 'motivo_acesso']


# Remove grupo padrão do admin para segurança
admin.site.unregister(Group)