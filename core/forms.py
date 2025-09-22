from django import forms
from django.contrib.auth.models import User
from .models import Empresa, PerfilUsuario, Cliente, Fornecedor, Produto, Funcionario, ConfiguracaoFiscal

class EmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['nome', 'cnpj', 'logo', 'endereco', 'telefone', 'email']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'cnpj': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '00.000.000/0000-00'}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'endereco': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(00) 00000-0000'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

class PerfilUsuarioForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, label='Nome')
    last_name = forms.CharField(max_length=30, label='Sobrenome')
    email = forms.EmailField(label='Email')
    
    class Meta:
        model = PerfilUsuario
        fields = ['cargo', 'telefone', 'foto']
        widgets = {
            'cargo': forms.Select(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '(00) 00000-0000'}),
            'foto': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.usuario:
            self.fields['first_name'].initial = self.instance.usuario.first_name
            self.fields['last_name'].initial = self.instance.usuario.last_name
            self.fields['email'].initial = self.instance.usuario.email
    
    def save(self, commit=True):
        perfil = super().save(commit=False)
        if commit:
            # Atualizar dados do usuário
            user = perfil.usuario
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            user.email = self.cleaned_data['email']
            user.save()
            perfil.save()
        return perfil

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nome', 'email', 'telefone', 'endereco', 'cpf_cnpj']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'endereco': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'cpf_cnpj': forms.TextInput(attrs={'class': 'form-control'}),
        }

class FornecedorForm(forms.ModelForm):
    class Meta:
        model = Fornecedor
        fields = ['nome', 'email', 'telefone', 'endereco', 'cnpj']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'endereco': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'cnpj': forms.TextInput(attrs={'class': 'form-control'}),
        }

class ProdutoForm(forms.ModelForm):
    class Meta:
        model = Produto
        fields = ['nome', 'descricao', 'preco', 'quantidade_estoque', 'fornecedor']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'preco': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'quantidade_estoque': forms.NumberInput(attrs={'class': 'form-control'}),
            'fornecedor': forms.Select(attrs={'class': 'form-control'}),
        }

class FuncionarioForm(forms.ModelForm):
    class Meta:
        model = Funcionario
        fields = ['nome', 'email', 'telefone', 'cargo', 'foto', 'salario', 'data_admissao', 'ativo']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'cargo': forms.TextInput(attrs={'class': 'form-control'}),
            'foto': forms.FileInput(attrs={'class': 'form-control'}),
            'salario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'data_admissao': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class ConfiguracaoFiscalForm(forms.ModelForm):
    """
    Formulário para configuração fiscal
    """
    class Meta:
        model = ConfiguracaoFiscal
        fields = [
            'empresa', 'api_ambiente', 'api_token',
            'serie_nfe', 'proximo_numero', 'certificado_arquivo',
            'certificado_senha', 'ativa'
        ]
        widgets = {
            'empresa': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'api_ambiente': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'api_token': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Token da API (ex: Focus NFe)',
                'required': True
            }),

            'serie_nfe': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '001',
                'maxlength': '3',
                'required': True
            }),
            'proximo_numero': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'required': True
            }),
            'certificado_arquivo': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pfx,.p12'
            }),
            'certificado_senha': forms.PasswordInput(attrs={
                'class': 'form-control',
                'placeholder': 'Senha do certificado digital'
            }),
            'ativa': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'empresa': 'Empresa',
            'api_ambiente': 'Ambiente da API',
            'api_token': 'Token da API',
            'serie_nfe': 'Série da NF-e',
            'proximo_numero': 'Próximo Número',
            'certificado_arquivo': 'Certificado Digital (.pfx)',
            'certificado_senha': 'Senha do Certificado',
            'ativa': 'Configuração Ativa'
        }
        help_texts = {
            'api_ambiente': 'Sandbox para testes, Produção para emissão real',
            'api_token': 'Token fornecido pelo provedor da API de NF-e',
            'serie_nfe': 'Série da nota fiscal (geralmente 001)',
            'proximo_numero': 'Próximo número sequencial da NF-e',
            'certificado_arquivo': 'Arquivo .pfx do certificado digital A1',
            'ativa': 'Marque para ativar esta configuração'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar campo empresa
        self.fields['empresa'].queryset = Empresa.objects.all()
        
        # Valores padrão para novos registros
        if not self.instance.pk:
            self.fields['serie_nfe'].initial = '001'
            self.fields['proximo_numero'].initial = 1
            self.fields['api_ambiente'].initial = 'sandbox'

    def clean(self):
        cleaned_data = super().clean()
        ativa = cleaned_data.get('ativa')
        
        # Se esta configuração está sendo marcada como ativa,
        # verificar se já existe uma ativa
        if ativa:
            config_ativa = ConfiguracaoFiscal.objects.filter(ativa=True)
            if self.instance.pk:
                config_ativa = config_ativa.exclude(pk=self.instance.pk)
            
            if config_ativa.exists():
                self.add_error('ativa', 
                    'Já existe uma configuração fiscal ativa. '
                    'Desative a configuração atual antes de ativar esta.'
                )
        
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Se esta configuração está sendo ativada, desativar todas as outras
        if instance.ativa:
            ConfiguracaoFiscal.objects.filter(ativa=True).update(ativa=False)
        
        if commit:
            instance.save()
        
        return instance