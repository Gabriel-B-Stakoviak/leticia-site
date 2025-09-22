from django.db import models
from django.contrib.auth.models import User
from PIL import Image

class Empresa(models.Model):
    nome = models.CharField(max_length=200, verbose_name='Nome da Empresa')
    cnpj = models.CharField(max_length=18, verbose_name='CNPJ')
    logo = models.ImageField(upload_to='logos/', blank=True, null=True, verbose_name='Logo')
    endereco = models.TextField(blank=True, verbose_name='Endereço')
    telefone = models.CharField(max_length=20, blank=True, verbose_name='Telefone')
    email = models.EmailField(blank=True, verbose_name='Email')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.logo:
            img = Image.open(self.logo.path)
            if img.height > 300 or img.width > 300:
                output_size = (300, 300)
                img.thumbnail(output_size)
                img.save(self.logo.path)


class ConfiguracaoFiscal(models.Model):
    """
    Configurações fiscais da empresa para emissão de NF-e
    """
    empresa = models.OneToOneField(Empresa, on_delete=models.CASCADE, related_name='config_fiscal')
    
    # Configurações de ambiente
    ambiente_producao = models.BooleanField(default=False, verbose_name='Ambiente de Produção')
    
    # Dados fiscais da empresa
    inscricao_estadual = models.CharField(max_length=20, blank=True, verbose_name='Inscrição Estadual')
    inscricao_municipal = models.CharField(max_length=20, blank=True, verbose_name='Inscrição Municipal')
    regime_tributario = models.CharField(max_length=1, choices=[
        ('1', 'Simples Nacional'),
        ('2', 'Simples Nacional - excesso de sublimite de receita bruta'),
        ('3', 'Regime Normal')
    ], default='1', verbose_name='Regime Tributário')
    
    # Configurações da API de NF-e
    api_token = models.CharField(max_length=200, blank=True, verbose_name='Token da API')
    api_ambiente = models.CharField(max_length=20, choices=[
        ('sandbox', 'Sandbox/Homologação'),
        ('producao', 'Produção')
    ], default='sandbox', verbose_name='Ambiente da API')
    
    # Configurações de certificado digital
    certificado_arquivo = models.FileField(upload_to='certificados/', blank=True, null=True, verbose_name='Certificado Digital')
    certificado_senha = models.CharField(max_length=100, blank=True, verbose_name='Senha do Certificado')
    
    # Configurações de série e numeração
    serie_nfe = models.CharField(max_length=3, default='1', verbose_name='Série da NF-e')
    proximo_numero = models.IntegerField(default=1, verbose_name='Próximo Número')
    
    # Configurações de impostos padrão
    aliquota_icms_padrao = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='Alíquota ICMS Padrão (%)')
    aliquota_pis_padrao = models.DecimalField(max_digits=5, decimal_places=4, default=0, verbose_name='Alíquota PIS Padrão (%)')
    aliquota_cofins_padrao = models.DecimalField(max_digits=5, decimal_places=4, default=0, verbose_name='Alíquota COFINS Padrão (%)')
    
    ativa = models.BooleanField(default=True, verbose_name='Configuração Ativa')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Configuração Fiscal'
        verbose_name_plural = 'Configurações Fiscais'
    
    def __str__(self):
        return f'Config Fiscal - {self.empresa.nome} ({self.get_api_ambiente_display()})'
    
    def get_proximo_numero(self):
        """Retorna e incrementa o próximo número da NF-e"""
        numero_atual = self.proximo_numero
        self.proximo_numero += 1
        self.save()
        return numero_atual


# LogNotaFiscal será definido após NotaFiscal

class PerfilUsuario(models.Model):
    CARGOS_CHOICES = [
        ('admin', 'Administrador'),
        ('gerente', 'Gerente'),
        ('funcionario', 'Funcionário'),
        ('vendedor', 'Vendedor'),
    ]
    
    ESTADO_CIVIL_CHOICES = [
        ('solteiro', 'Solteiro(a)'),
        ('casado', 'Casado(a)'),
        ('divorciado', 'Divorciado(a)'),
        ('viuvo', 'Viúvo(a)'),
    ]
    
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    cargo = models.CharField(max_length=20, choices=CARGOS_CHOICES, default='funcionario')
    telefone = models.CharField(max_length=20, blank=True)
    foto = models.ImageField(upload_to='perfis/', blank=True, null=True)
    
    # Informações pessoais
    cpf = models.CharField(max_length=14, blank=True, verbose_name='CPF')
    rg = models.CharField(max_length=20, blank=True, verbose_name='RG')
    data_nascimento = models.DateField(blank=True, null=True, verbose_name='Data de Nascimento')
    estado_civil = models.CharField(max_length=20, choices=ESTADO_CIVIL_CHOICES, blank=True, verbose_name='Estado Civil')
    endereco = models.TextField(blank=True, verbose_name='Endereço')
    
    # Informações profissionais
    data_admissao = models.DateField(blank=True, null=True, verbose_name='Data de Admissão')
    salario = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name='Salário')
    departamento = models.CharField(max_length=100, blank=True, verbose_name='Departamento')
    
    # Documentos
    documento_identidade = models.FileField(upload_to='documentos/identidade/', blank=True, null=True, verbose_name='Documento de Identidade')
    documento_cpf = models.FileField(upload_to='documentos/cpf/', blank=True, null=True, verbose_name='Documento CPF')
    comprovante_residencia = models.FileField(upload_to='documentos/residencia/', blank=True, null=True, verbose_name='Comprovante de Residência')
    
    # Observações
    observacoes = models.TextField(blank=True, verbose_name='Observações')
    
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Perfil do Usuário'
        verbose_name_plural = 'Perfis dos Usuários'

    def __str__(self):
        return f'{self.usuario.get_full_name() or self.usuario.username} - {self.get_cargo_display()}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.foto:
            img = Image.open(self.foto.path)
            if img.height > 300 or img.width > 300:
                output_size = (300, 300)
                img.thumbnail(output_size)
                img.save(self.foto.path)

class Cliente(models.Model):
    nome = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    endereco = models.TextField(blank=True)
    cpf_cnpj = models.CharField(max_length=18, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def __str__(self):
        return self.nome

class Fornecedor(models.Model):
    nome = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    endereco = models.TextField(blank=True)
    cnpj = models.CharField(max_length=18, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Fornecedor'
        verbose_name_plural = 'Fornecedores'

    def __str__(self):
        return self.nome

class Categoria(models.Model):
    TIPO_CHOICES = [
        ('materia_prima', 'Matéria-Prima'),
        ('semi_acabado', 'Semi-Acabado'),
        ('produto_acabado', 'Produto Acabado'),
    ]
    
    nome = models.CharField(max_length=100)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    descricao = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Categoria'
        verbose_name_plural = 'Categorias'
    
    def __str__(self):
        return f"{self.nome} ({self.get_tipo_display()})"

class MateriaPrima(models.Model):
    nome = models.CharField(max_length=200)
    descricao = models.TextField(blank=True)
    unidade_medida = models.CharField(max_length=20, default='UN')  # UN, KG, L, M, etc.
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade_estoque = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    estoque_minimo = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    estoque_maximo = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    ponto_reposicao = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    fornecedor_principal = models.ForeignKey(Fornecedor, on_delete=models.SET_NULL, null=True, blank=True, related_name='materias_primas_principal')
    codigo_interno = models.CharField(max_length=50, unique=True, blank=True)
    data_validade = models.DateField(blank=True, null=True)
    lote = models.CharField(max_length=50, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Matéria-Prima'
        verbose_name_plural = 'Matérias-Primas'
    
    def __str__(self):
        return self.nome
    
    @property
    def precisa_reposicao(self):
        return self.quantidade_estoque <= self.ponto_reposicao
    
    @property
    def estoque_critico(self):
        return self.quantidade_estoque <= self.estoque_minimo

class Produto(models.Model):
    nome = models.CharField(max_length=200)
    descricao = models.TextField(blank=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, blank=True)
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    custo_producao = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    margem_lucro = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # Percentual
    quantidade_estoque = models.IntegerField(default=0)
    estoque_minimo = models.IntegerField(default=0)
    estoque_maximo = models.IntegerField(default=0)
    ponto_reposicao = models.IntegerField(default=0)
    fornecedor = models.ForeignKey(Fornecedor, on_delete=models.SET_NULL, null=True, blank=True)
    codigo_interno = models.CharField(max_length=50, unique=True, blank=True)
    tempo_producao = models.IntegerField(default=0, help_text='Tempo em horas')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Produto'
        verbose_name_plural = 'Produtos'

    def __str__(self):
        return self.nome
    
    @property
    def precisa_reposicao(self):
        return self.quantidade_estoque <= self.ponto_reposicao
    
    @property
    def estoque_critico(self):
        return self.quantidade_estoque <= self.estoque_minimo
    
    def calcular_preco_sugerido(self):
        if self.custo_producao and self.margem_lucro:
            return self.custo_producao * (1 + self.margem_lucro / 100)
        return self.preco

class FornecedorMateriaPrima(models.Model):
    """Relacionamento entre fornecedor e matéria-prima com preços específicos"""
    fornecedor = models.ForeignKey(Fornecedor, on_delete=models.CASCADE)
    materia_prima = models.ForeignKey(MateriaPrima, on_delete=models.CASCADE)
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    prazo_entrega = models.IntegerField(default=0, help_text='Prazo em dias')
    quantidade_minima = models.DecimalField(max_digits=10, decimal_places=3, default=1)
    ativo = models.BooleanField(default=True)
    avaliacao = models.IntegerField(default=5, choices=[(i, i) for i in range(1, 6)])
    observacoes = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Fornecedor de Matéria-Prima'
        verbose_name_plural = 'Fornecedores de Matérias-Primas'
        unique_together = ['fornecedor', 'materia_prima']
    
    def __str__(self):
        return f"{self.fornecedor.nome} - {self.materia_prima.nome}"

class Receita(models.Model):
    """Receita/BOM - Define quais matérias-primas são necessárias para produzir um produto"""
    produto = models.OneToOneField(Produto, on_delete=models.CASCADE, related_name='receita')
    nome = models.CharField(max_length=200)
    descricao = models.TextField(blank=True)
    rendimento = models.DecimalField(max_digits=10, decimal_places=3, default=1, help_text='Quantidade produzida')
    tempo_preparo = models.IntegerField(default=0, help_text='Tempo em minutos')
    instrucoes = models.TextField(blank=True)
    ativa = models.BooleanField(default=True)
    versao = models.CharField(max_length=10, default='1.0')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Receita'
        verbose_name_plural = 'Receitas'
    
    def __str__(self):
        return f"Receita: {self.produto.nome} v{self.versao}"
    
    def calcular_custo_total(self):
        """Calcula o custo total da receita baseado nos ingredientes"""
        custo_total = 0
        for item in self.itens.all():
            custo_total += item.calcular_custo()
        return custo_total
    
    def verificar_disponibilidade_estoque(self, quantidade_produzir=1):
        """Verifica se há estoque suficiente para produzir a quantidade desejada"""
        itens_insuficientes = []
        for item in self.itens.all():
            quantidade_necessaria = item.quantidade * quantidade_produzir
            if item.materia_prima.quantidade_estoque < quantidade_necessaria:
                itens_insuficientes.append({
                    'materia_prima': item.materia_prima,
                    'necessario': quantidade_necessaria,
                    'disponivel': item.materia_prima.quantidade_estoque,
                    'faltante': quantidade_necessaria - item.materia_prima.quantidade_estoque
                })
        return itens_insuficientes

class ItemReceita(models.Model):
    """Item individual de uma receita - matéria-prima e quantidade necessária"""
    receita = models.ForeignKey(Receita, on_delete=models.CASCADE, related_name='itens')
    materia_prima = models.ForeignKey(MateriaPrima, on_delete=models.CASCADE)
    quantidade = models.DecimalField(max_digits=10, decimal_places=3)
    unidade_medida = models.CharField(max_length=20, blank=True)
    observacoes = models.TextField(blank=True)
    ordem = models.IntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Item da Nota Fiscal'
        verbose_name_plural = 'Itens da Nota Fiscal'
        ordering = ['ordem', 'id']
    
    def __str__(self):
        return f'{self.produto.nome} - {self.quantidade} {self.unidade}'
    
    def save(self, *args, **kwargs):
        # Calcular valor total
        self.valor_total = self.quantidade * self.valor_unitario
        
        # Calcular impostos se não foram definidos
        if not self.valor_icms:
            self.valor_icms = (self.valor_total * self.aliquota_icms) / 100
        if not self.valor_pis:
            self.valor_pis = (self.valor_total * self.aliquota_pis) / 100
        if not self.valor_cofins:
            self.valor_cofins = (self.valor_total * self.aliquota_cofins) / 100
        
        super().save(*args, **kwargs)



        if not self.valor_icms:
            self.valor_icms = (self.valor_total * self.aliquota_icms) / 100
        if not self.valor_pis:
            self.valor_pis = (self.valor_total * self.aliquota_pis) / 100
        if not self.valor_cofins:
            self.valor_cofins = (self.valor_total * self.aliquota_cofins) / 100
        
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = 'Item da Nota Fiscal'
        verbose_name_plural = 'Itens da Nota Fiscal'
        ordering = ['ordem', 'id']


# LogNotaFiscal será definida após NotaFiscal para evitar problemas de dependência

    def save(self, *args, **kwargs):
        # Calcular valor total
        self.valor_total = self.quantidade * self.valor_unitario
        
        # Calcular impostos
        self.valor_icms = (self.valor_total * self.aliquota_icms) / 100
        self.valor_pis = (self.valor_total * self.aliquota_pis) / 100
        self.valor_cofins = (self.valor_total * self.aliquota_cofins) / 100
        
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'Item da Nota Fiscal'
        verbose_name_plural = 'Itens da Nota Fiscal'
        ordering = ['ordem', 'id']



# LogNotaFiscal será definida após NotaFiscal para resolver dependências

class OrdemProducao(models.Model):
    """Ordem de produção para controlar a fabricação de produtos"""
    STATUS_CHOICES = [
        ('planejada', 'Planejada'),
        ('em_producao', 'Em Produção'),
        ('concluida', 'Concluída'),
        ('cancelada', 'Cancelada'),
    ]
    
    numero = models.CharField(max_length=20, unique=True)
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE)
    receita = models.ForeignKey(Receita, on_delete=models.CASCADE)
    quantidade_planejada = models.IntegerField()
    quantidade_produzida = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planejada')
    data_planejada = models.DateTimeField()
    data_inicio = models.DateTimeField(blank=True, null=True)
    data_conclusao = models.DateTimeField(blank=True, null=True)
    responsavel = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    observacoes = models.TextField(blank=True)
    custo_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Ordem de Produção'
        verbose_name_plural = 'Ordens de Produção'
        ordering = ['-criado_em']
    
    def __str__(self):
        return f"OP {self.numero} - {self.produto.nome}"
    
    def save(self, *args, **kwargs):
        if not self.numero:
            # Gerar número automático
            ultimo_numero = OrdemProducao.objects.filter(
                numero__startswith='OP'
            ).order_by('-numero').first()
            
            if ultimo_numero:
                try:
                    ultimo_num = int(ultimo_numero.numero[2:])
                    novo_num = ultimo_num + 1
                except ValueError:
                    novo_num = 1
            else:
                novo_num = 1
            
            self.numero = f"OP{novo_num:06d}"
        
        super().save(*args, **kwargs)

class MovimentacaoEstoque(models.Model):
    """Registro de movimentações de estoque"""
    TIPO_CHOICES = [
        ('entrada', 'Entrada'),
        ('saida', 'Saída'),
        ('ajuste', 'Ajuste'),
        ('producao', 'Produção'),
        ('perda', 'Perda'),
    ]
    
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    materia_prima = models.ForeignKey(MateriaPrima, on_delete=models.CASCADE, null=True, blank=True)
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, null=True, blank=True)
    quantidade = models.DecimalField(max_digits=10, decimal_places=3)
    quantidade_anterior = models.DecimalField(max_digits=10, decimal_places=3)
    quantidade_atual = models.DecimalField(max_digits=10, decimal_places=3)
    motivo = models.CharField(max_length=200)
    observacoes = models.TextField(blank=True)
    ordem_producao = models.ForeignKey(OrdemProducao, on_delete=models.SET_NULL, null=True, blank=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    data_movimentacao = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Movimentação de Estoque'
        verbose_name_plural = 'Movimentações de Estoque'
        ordering = ['-data_movimentacao']
    
    def __str__(self):
        item = self.materia_prima or self.produto
        return f"{self.get_tipo_display()} - {item.nome} ({self.quantidade})"

class Orcamento(models.Model):
    """Modelo para orçamentos com controle de reserva de estoque"""
    STATUS_CHOICES = [
        ('rascunho', 'Rascunho'),
        ('enviado', 'Enviado'),
        ('aprovado', 'Aprovado'),
        ('rejeitado', 'Rejeitado'),
        ('expirado', 'Expirado'),
        ('cancelado', 'Cancelado'),
    ]
    
    numero = models.CharField(max_length=20, unique=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_validade = models.DateField()
    data_aprovacao = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='rascunho')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    desconto_percentual = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    desconto_valor = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valor_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    observacoes = models.TextField(blank=True)
    vendedor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Orçamento'
        verbose_name_plural = 'Orçamentos'
        ordering = ['-criado_em']
    
    def __str__(self):
        return f"Orçamento #{self.numero} - {self.cliente.nome}"
    
    def save(self, *args, **kwargs):
        if not self.numero:
            # Gerar número sequencial
            ultimo_orcamento = Orcamento.objects.filter(numero__startswith='ORC-').order_by('-id').first()
            if ultimo_orcamento:
                try:
                    ultimo_numero = int(ultimo_orcamento.numero.split('-')[-1])
                    self.numero = f"ORC-{ultimo_numero + 1:06d}"
                except (ValueError, IndexError):
                    # Se não conseguir extrair o número, usar o ID + 1
                    ultimo_id = Orcamento.objects.order_by('-id').first().id if Orcamento.objects.exists() else 0
                    self.numero = f"ORC-{ultimo_id + 1:06d}"
            else:
                self.numero = "ORC-000001"
        super().save(*args, **kwargs)
    
    def calcular_totais(self):
        """Calcula subtotal, desconto e valor total"""
        from decimal import Decimal
        
        self.subtotal = sum(item.subtotal for item in self.itens.all())
        
        if self.desconto_percentual > 0:
            self.desconto_valor = self.subtotal * (self.desconto_percentual / Decimal('100'))
        
        self.valor_total = self.subtotal - self.desconto_valor
        self.save()
    
    def aprovar(self):
        """Aprova o orçamento e retira estoque diretamente"""
        from django.utils import timezone
        
        if self.status not in ['rascunho', 'enviado']:
            raise ValueError("Apenas orçamentos em rascunho ou enviados podem ser aprovados")
        
        # Verificar disponibilidade de estoque
        for item in self.itens.all():
            if item.produto.quantidade_estoque < item.quantidade:
                raise ValueError(f"Estoque insuficiente para {item.produto.nome}")
        
        # Retirar estoque diretamente
        for item in self.itens.all():
            item.produto.quantidade_estoque -= item.quantidade
            item.produto.save()
            
            # Registrar movimentação
            MovimentacaoEstoque.objects.create(
                tipo='saida',
                produto=item.produto,
                quantidade=item.quantidade,
                quantidade_anterior=item.produto.quantidade_estoque + item.quantidade,
                quantidade_atual=item.produto.quantidade_estoque,
                motivo=f'Venda - orçamento #{self.numero}',
                observacoes=f'Orçamento aprovado - Cliente: {self.cliente.nome}',
                usuario=self.vendedor
            )
        
        self.status = 'aprovado'
        self.data_aprovacao = timezone.now()
        self.save()
        
        # Emitir nota fiscal automaticamente após aprovação
        try:
            from .services import NFEService
            nfe_service = NFEService()
            nota_fiscal = nfe_service.emitir_nfe(self)
            
            # Log da emissão
            LogNotaFiscal.objects.create(
                nota_fiscal=nota_fiscal,
                acao='emissao_automatica',
                detalhes=f'NF-e emitida automaticamente após aprovação do orçamento {self.numero}',
                usuario=self.vendedor
            )
        except Exception as e:
            # Log do erro mas não impede a aprovação do orçamento
            LogNotaFiscal.objects.create(
                orcamento=self,
                acao='erro_emissao',
                detalhes=f'Erro ao emitir NF-e automaticamente: {str(e)}',
                usuario=self.vendedor
            )
    
    def cancelar(self):
        """Cancela o orçamento e reverte estoque se já foi aprovado"""
        if self.status == 'aprovado':
            # Devolver estoque se o orçamento foi aprovado
            for item in self.itens.all():
                item.produto.quantidade_estoque += item.quantidade
                item.produto.save()
                
                # Registrar movimentação
                MovimentacaoEstoque.objects.create(
                    tipo='entrada',
                    produto=item.produto,
                    quantidade=item.quantidade,
                    quantidade_anterior=item.produto.quantidade_estoque - item.quantidade,
                    quantidade_atual=item.produto.quantidade_estoque,
                    motivo=f'Cancelamento de orçamento #{self.numero}',
                    observacoes=f'Orçamento cancelado - Cliente: {self.cliente.nome}',
                    usuario=self.vendedor
                )
        
        self.status = 'cancelado'
        self.save()
    
    @property
    def dias_para_vencimento(self):
        """Calcula dias restantes para vencimento"""
        from django.utils import timezone
        if self.data_validade:
            delta = self.data_validade - timezone.now().date()
            return delta.days
        return 0
    
    @property
    def quantidade_itens(self):
        """Retorna quantidade total de itens"""
        return sum(item.quantidade for item in self.itens.all())

class ItemOrcamento(models.Model):
    """Item individual de um orçamento"""
    orcamento = models.ForeignKey(Orcamento, on_delete=models.CASCADE, related_name='itens')
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE)
    quantidade = models.IntegerField()
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    observacoes = models.TextField(blank=True)
    ordem = models.IntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Item do Orçamento'
        verbose_name_plural = 'Itens do Orçamento'
        ordering = ['ordem', 'id']
    
    def __str__(self):
        return f"{self.quantidade}x {self.produto.nome}"
    
    def save(self, *args, **kwargs):
        # Calcular subtotal automaticamente
        self.subtotal = self.quantidade * self.preco_unitario
        super().save(*args, **kwargs)
        
        # Recalcular totais do orçamento
        self.orcamento.calcular_totais()

class ReservaEstoque(models.Model):
    """Controle de reservas de estoque"""
    STATUS_CHOICES = [
        ('ativa', 'Ativa'),
        ('expirada', 'Expirada'),
        ('liberada', 'Liberada'),
        ('consumida', 'Consumida'),
    ]
    
    orcamento = models.ForeignKey(Orcamento, on_delete=models.CASCADE, related_name='reservas')
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE)
    quantidade_reservada = models.IntegerField()
    data_reserva = models.DateTimeField(auto_now_add=True)
    data_expiracao = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ativa')
    observacoes = models.TextField(blank=True)
    
    class Meta:
        verbose_name = 'Reserva de Estoque'
        verbose_name_plural = 'Reservas de Estoque'
        ordering = ['-data_reserva']
    
    def __str__(self):
        return f"Reserva {self.quantidade_reservada}x {self.produto.nome} - {self.orcamento.numero}"

class Funcionario(models.Model):
    nome = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    cargo = models.CharField(max_length=100)
    foto = models.ImageField(upload_to='funcionarios/', blank=True, null=True, verbose_name='Foto')
    salario = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    data_admissao = models.DateField()
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Funcionário'
        verbose_name_plural = 'Funcionários'

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.foto:
            img = Image.open(self.foto.path)
            if img.height > 300 or img.width > 300:
                output_size = (300, 300)
                img.thumbnail(output_size)
                img.save(self.foto.path)


class NotaFiscal(models.Model):
    """
    Modelo para Notas Fiscais Eletrônicas
    """
    STATUS_CHOICES = [
        ('rascunho', 'Rascunho'),
        ('processando', 'Processando'),
        ('autorizada', 'Autorizada'),
        ('cancelada', 'Cancelada'),
        ('rejeitada', 'Rejeitada'),
        ('erro', 'Erro'),
    ]
    
    TIPO_CHOICES = [
        ('entrada', 'Entrada'),
        ('saida', 'Saída'),
    ]
    
    # Relacionamentos
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='notas_fiscais')
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='notas_fiscais')
    orcamento = models.OneToOneField(Orcamento, on_delete=models.CASCADE, related_name='nota_fiscal')
    
    # Dados da NF-e
    numero = models.CharField(max_length=20, verbose_name='Número')
    serie = models.CharField(max_length=3, verbose_name='Série')
    chave_acesso = models.CharField(max_length=44, blank=True, verbose_name='Chave de Acesso')
    protocolo_autorizacao = models.CharField(max_length=20, blank=True, verbose_name='Protocolo de Autorização')
    
    # Status e controle
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='rascunho')
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, default='saida')
    ambiente = models.CharField(max_length=20, choices=[
        ('sandbox', 'Sandbox/Homologação'),
        ('producao', 'Produção')
    ], default='sandbox')
    
    # Datas
    data_emissao = models.DateTimeField(auto_now_add=True)
    data_autorizacao = models.DateTimeField(blank=True, null=True)
    data_cancelamento = models.DateTimeField(blank=True, null=True)
    
    # Valores
    valor_total = models.DecimalField(max_digits=10, decimal_places=2)
    valor_icms = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valor_pis = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valor_cofins = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Arquivos
    xml_nfe = models.FileField(upload_to='nfe/xml/', blank=True, null=True, verbose_name='XML da NF-e')
    pdf_danfe = models.FileField(upload_to='nfe/pdf/', blank=True, null=True, verbose_name='PDF da DANFE')
    
    # Logs e observações
    log_processamento = models.TextField(blank=True, verbose_name='Log de Processamento')
    observacoes = models.TextField(blank=True, verbose_name='Observações')
    
    # Controle
    tentativas_envio = models.IntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Nota Fiscal'
        verbose_name_plural = 'Notas Fiscais'
        ordering = ['-criado_em']
        unique_together = ['numero', 'serie', 'empresa']
    
    def __str__(self):
        return f'NF-e {self.numero}/{self.serie} - {self.cliente.nome}'
    
    @property
    def numero_formatado(self):
        return f'{self.numero:0>9}'
    
    @property
    def pode_cancelar(self):
        return self.status == 'autorizada' and not self.data_cancelamento
    
    def gerar_chave_acesso(self):
        """Gera a chave de acesso da NF-e (44 dígitos)"""
        import datetime
        from django.utils import timezone
        
        # Formato: AAMMDDCNPJMMMSSSNNNNNNNNDV
        # AA = Ano, MM = Mês, DD = Dia
        # CNPJ = CNPJ do emitente (14 dígitos)
        # MMM = Modelo (55 para NF-e)
        # SSS = Série
        # NNNNNNNNN = Número sequencial
        # DV = Dígito verificador
        
        data = self.data_emissao or timezone.now()
        cnpj_numeros = ''.join(filter(str.isdigit, self.empresa.cnpj))
        
        chave_sem_dv = (
            f'{data.strftime("%y%m%d")}'
            f'{cnpj_numeros:0>14}'
            f'55'
            f'{self.serie:0>3}'
            f'{self.numero:0>9}'
        )
        
        # Calcular dígito verificador (algoritmo módulo 11)
        def calcular_dv(chave):
            sequencia = '4329876543298765432987654329876543298765432'
            soma = sum(int(chave[i]) * int(sequencia[i]) for i in range(43))
            resto = soma % 11
            return '0' if resto < 2 else str(11 - resto)
        
        dv = calcular_dv(chave_sem_dv)
        self.chave_acesso = chave_sem_dv + dv
        return self.chave_acesso


class ItemNotaFiscal(models.Model):
    """
    Itens da nota fiscal
    """
    nota_fiscal = models.ForeignKey(NotaFiscal, on_delete=models.CASCADE, related_name='itens')
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE)
    
    # Dados do item
    codigo = models.CharField(max_length=50, verbose_name='Código do Produto')
    descricao = models.CharField(max_length=200, verbose_name='Descrição')
    ncm = models.CharField(max_length=8, blank=True, verbose_name='NCM')
    cfop = models.CharField(max_length=4, default='5102', verbose_name='CFOP')
    unidade = models.CharField(max_length=6, default='UN', verbose_name='Unidade')
    
    # Quantidades e valores
    quantidade = models.DecimalField(max_digits=10, decimal_places=4)
    valor_unitario = models.DecimalField(max_digits=10, decimal_places=4)
    valor_total = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Impostos
    aliquota_icms = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    valor_icms = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    aliquota_pis = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    valor_pis = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    aliquota_cofins = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    valor_cofins = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    ordem = models.IntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Item da Nota Fiscal'
        verbose_name_plural = 'Itens da Nota Fiscal'
        ordering = ['ordem', 'id']

    def __str__(self):
        return f"{self.codigo} - {self.descricao}"

    def save(self, *args, **kwargs):
        # Calcular impostos automaticamente
        if self.quantidade and self.valor_unitario:
            self.valor_total = self.quantidade * self.valor_unitario
            
            # Calcular ICMS
            if self.aliquota_icms:
                self.valor_icms = (self.valor_total * self.aliquota_icms) / 100
            
            # Calcular PIS
            if self.aliquota_pis:
                self.valor_pis = (self.valor_total * self.aliquota_pis) / 100
            
            # Calcular COFINS
            if self.aliquota_cofins:
                self.valor_cofins = (self.valor_total * self.aliquota_cofins) / 100
        
        super().save(*args, **kwargs)


class LogNotaFiscal(models.Model):
    """
    Modelo para registrar logs de ações realizadas nas notas fiscais
    """
    ACAO_CHOICES = [
        ('criacao', 'Criação'),
        ('edicao', 'Edição'),
        ('envio', 'Envio'),
        ('autorizacao', 'Autorização'),
        ('cancelamento', 'Cancelamento'),
        ('rejeicao', 'Rejeição'),
        ('erro', 'Erro'),
        ('reenvio', 'Reenvio'),
    ]

    nota_fiscal = models.ForeignKey(NotaFiscal, on_delete=models.CASCADE, related_name='logs')
    acao = models.CharField(max_length=20, choices=ACAO_CHOICES)
    descricao = models.TextField(blank=True)
    detalhes = models.TextField(blank=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Log da Nota Fiscal'
        verbose_name_plural = 'Logs das Notas Fiscais'
        ordering = ['-data_hora']

    def __str__(self):
        return f"{self.nota_fiscal.numero_formatado} - {self.get_acao_display()} - {self.data_hora.strftime('%d/%m/%Y %H:%M')}"
