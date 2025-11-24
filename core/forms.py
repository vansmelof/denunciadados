from django import forms
from django.core.exceptions import ValidationError
from .models import Denuncia, Empresa, Consentimento


class LGPDDenunciaForm(forms.ModelForm):
    aceitou_termos = forms.BooleanField(
        required=True,
        error_messages={'required': 'Você deve aceitar os termos de uso e política de privacidade'}
    )
    consentimento_comunicacao = forms.BooleanField(
        required=False,
        label='Aceito receber comunicações sobre o andamento desta denúncia'
    )

    class Meta:
        model = Denuncia
        fields = [
            'titulo', 'descricao', 'tipo_incidente', 'gravidade',
            'empresa', 'arquivo_evidencia', 'link_evidencia',
            'aceitou_termos', 'consentimento_comunicacao'
        ]
        widgets = {
            'descricao': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Descreva detalhadamente o incidente...',
                'maxlength': '5000'
            }),
            'titulo': forms.TextInput(attrs={
                'placeholder': 'Título resumido da denúncia',
                'maxlength': '200'
            }),
        }
        labels = {
            'arquivo_evidencia': 'Evidência (PDF, JPG, PNG ou TXT - máximo 5MB)',
        }

    def clean_arquivo_evidencia(self):
        arquivo = self.cleaned_data.get('arquivo_evidencia')
        if arquivo:
            # Verifica tamanho máximo (5MB)
            if arquivo.size > 5 * 1024 * 1024:
                raise ValidationError('O arquivo deve ter no máximo 5MB')

            # Verifica tipo de arquivo
            extensoes_permitidas = ['.pdf', '.jpg', '.jpeg', '.png', '.txt']
            if not any(arquivo.name.lower().endswith(ext) for ext in extensoes_permitidas):
                raise ValidationError('Tipo de arquivo não permitido. Use PDF, JPG, PNG ou TXT.')

        return arquivo

    def clean_descricao(self):
        descricao = self.cleaned_data.get('descricao')
        if descricao:
            # Remove possíveis dados pessoais acidentais
            palavras_sensiveis = ['cpf', 'cnpj', 'rg', 'telefone', 'endereço']
            for palavra in palavras_sensiveis:
                if palavra in descricao.lower():
                    raise ValidationError(
                        f'Por favor, não inclua {palavra.upper()} na descrição. '
                        'Use a funcionalidade específica para dados sensíveis.'
                    )
        return descricao


class EmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['nome', 'cnpj', 'segmento']

    def clean_cnpj(self):
        cnpj = self.cleaned_data.get('cnpj')
        # Validação básica de CNPJ
        cnpj = ''.join(filter(str.isdigit, cnpj))
        if len(cnpj) != 14:
            raise ValidationError('CNPJ deve ter 14 dígitos')
        return cnpj


class ConsentimentoForm(forms.ModelForm):
    class Meta:
        model = Consentimento
        fields = ['cookies_aceitos', 'marketing_aceito']