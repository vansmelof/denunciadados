from django.db import models
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from datetime import timedelta
import hashlib


class Empresa(models.Model):
    nome = models.CharField(max_length=200)
    cnpj = models.CharField(max_length=18, unique=True)
    segmento = models.CharField(max_length=100)
    data_criacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'

    def __str__(self):
        return self.nome


class Denuncia(models.Model):
    TIPO_INCIDENTE_CHOICES = [
        ('vazamento_dados', 'Vazamento de Dados'),
        ('seguranca_falha', 'Falha de Segurança'),
        ('acesso_nao_autorizado', 'Acesso Não Autorizado'),
        ('outro', 'Outro'),
    ]

    GRAVIDADE_CHOICES = [
        (1, 'Baixa'),
        (2, 'Média'),
        (3, 'Alta'),
        (4, 'Crítica'),
    ]

    STATUS_CHOICES = [
        ('pendente', 'Pendente'),
        ('em_analise', 'Em Análise'),
        ('investigando', 'Investigando'),
        ('resolvido', 'Resolvido'),
        ('arquivado', 'Arquivado'),
    ]

    # Dados da Denúncia (Dados não pessoais)
    titulo = models.CharField(max_length=200)
    descricao = models.TextField()
    tipo_incidente = models.CharField(max_length=50, choices=TIPO_INCIDENTE_CHOICES)
    gravidade = models.IntegerField(choices=GRAVIDADE_CHOICES, default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendente')

    # Empresa Envolvida
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='denuncias')

    # Dados do Denunciante (Pseudonimizados)
    hash_denunciante = models.CharField(max_length=64, blank=True, null=True)  # SHA256
    aceitou_termos = models.BooleanField(default=False)
    consentimento_comunicacao = models.BooleanField(default=False)

    # Evidências (com tratamento especial)
    arquivo_evidencia = models.FileField(
        upload_to='evidencias/%Y/%m/%d/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'png', 'txt'])]
    )
    link_evidencia = models.URLField(blank=True, null=True)

    # Metadados LGPD
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_atualizacao = models.DateTimeField(auto_now=True)
    data_expiracao = models.DateTimeField()  # Auto-cleanup
    base_legal = models.CharField(
        max_length=50,
        default='legitimate_interest',
        choices=[
            ('consent', 'Consentimento'),
            ('legitimate_interest', 'Interesse Legítimo'),
            ('legal_obligation', 'Obrigação Legal'),
        ]
    )

    class Meta:
        verbose_name = 'Denúncia'
        verbose_name_plural = 'Denúncias'
        ordering = ['-data_criacao']
        permissions = [
            ('view_anonymized_data', 'Pode visualizar dados anonimizados'),
            ('export_denuncia_data', 'Pode exportar dados de denúncias'),
        ]

    def __str__(self):
        return f"{self.titulo} - {self.empresa.nome}"

    def save(self, *args, **kwargs):
        # Define data de expiração (2 anos pela LGPD para processos)
        if not self.data_expiracao:
            self.data_expiracao = timezone.now() + timedelta(days=730)

        # Gera hash pseudônimo se não existir
        if not self.hash_denunciante:
            self.hash_denunciante = self._generate_denunciante_hash()

        super().save(*args, **kwargs)

    def _generate_denunciante_hash(self):
        """Gera hash pseudônimo para rastreabilidade limitada"""
        import secrets
        random_data = secrets.token_bytes(32)
        return hashlib.sha256(random_data).hexdigest()

    def delete_personal_data(self):
        """Remove dados pessoais para conformidade com direito ao esquecimento"""
        self.hash_denunciante = None
        self.arquivo_evidencia.delete(save=False)
        self.save()


class Consentimento(models.Model):
    """Registro de consentimentos para compliance LGPD"""
    denuncia = models.OneToOneField(Denuncia, on_delete=models.CASCADE)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    data_consentimento = models.DateTimeField(auto_now_add=True)
    versao_termos = models.CharField(max_length=20)
    cookies_aceitos = models.BooleanField(default=False)
    marketing_aceito = models.BooleanField(default=False)

    def __str__(self):
        return f"Consentimento - {self.denuncia.titulo}"


class LogAcesso(models.Model):
    """Registro de acessos para auditoria LGPD"""
    usuario = models.CharField(max_length=100)
    denuncia = models.ForeignKey(Denuncia, on_delete=models.CASCADE)
    acao = models.CharField(max_length=50)
    data_acesso = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField()
    motivo_acesso = models.TextField()

    class Meta:
        verbose_name = 'Log de Acesso'
        verbose_name_plural = 'Logs de Acesso'
        ordering = ['-data_acesso']