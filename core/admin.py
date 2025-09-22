from django.contrib import admin
from .models import (
    Empresa, PerfilUsuario, Cliente, Fornecedor, Produto, Funcionario,
    Categoria, MateriaPrima, FornecedorMateriaPrima, Receita, ItemReceita,
    OrdemProducao, MovimentacaoEstoque
)

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'cnpj', 'telefone', 'email', 'criado_em']
    search_fields = ['nome', 'cnpj']

@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'cargo', 'telefone', 'data_admissao']
    list_filter = ['cargo', 'estado_civil']
    search_fields = ['usuario__username', 'usuario__first_name', 'cpf']

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['nome', 'email', 'telefone', 'cpf_cnpj', 'criado_em']
    search_fields = ['nome', 'email', 'cpf_cnpj']
    list_filter = ['criado_em']

@admin.register(Fornecedor)
class FornecedorAdmin(admin.ModelAdmin):
    list_display = ['nome', 'email', 'telefone', 'cnpj', 'criado_em']
    search_fields = ['nome', 'email', 'cnpj']
    list_filter = ['criado_em']

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'tipo', 'criado_em']
    list_filter = ['tipo']
    search_fields = ['nome']

@admin.register(MateriaPrima)
class MateriaPrimaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'unidade_medida', 'preco_unitario', 'quantidade_estoque', 'estoque_minimo', 'fornecedor_principal', 'precisa_reposicao']
    list_filter = ['unidade_medida', 'fornecedor_principal', 'data_validade']
    search_fields = ['nome', 'codigo_interno', 'lote']
    readonly_fields = ['precisa_reposicao', 'estoque_critico']
    
    def precisa_reposicao(self, obj):
        return obj.precisa_reposicao
    precisa_reposicao.boolean = True
    precisa_reposicao.short_description = 'Precisa Reposição'

@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ['nome', 'categoria', 'preco', 'custo_producao', 'quantidade_estoque', 'estoque_minimo', 'fornecedor', 'precisa_reposicao']
    list_filter = ['categoria', 'fornecedor']
    search_fields = ['nome', 'codigo_interno']
    readonly_fields = ['precisa_reposicao', 'estoque_critico']
    
    def precisa_reposicao(self, obj):
        return obj.precisa_reposicao
    precisa_reposicao.boolean = True
    precisa_reposicao.short_description = 'Precisa Reposição'

@admin.register(FornecedorMateriaPrima)
class FornecedorMateriaPrimaAdmin(admin.ModelAdmin):
    list_display = ['fornecedor', 'materia_prima', 'preco_unitario', 'prazo_entrega', 'avaliacao', 'ativo']
    list_filter = ['ativo', 'avaliacao', 'fornecedor']
    search_fields = ['fornecedor__nome', 'materia_prima__nome']

class ItemReceitaInline(admin.TabularInline):
    model = ItemReceita
    extra = 1
    fields = ['materia_prima', 'quantidade', 'unidade_medida', 'observacoes', 'ordem']

@admin.register(Receita)
class ReceitaAdmin(admin.ModelAdmin):
    list_display = ['produto', 'nome', 'versao', 'rendimento', 'tempo_preparo', 'ativa']
    list_filter = ['ativa', 'produto__categoria']
    search_fields = ['nome', 'produto__nome']
    inlines = [ItemReceitaInline]
    readonly_fields = ['calcular_custo_total']
    
    def calcular_custo_total(self, obj):
        if obj.pk:
            return f"R$ {obj.calcular_custo_total():.2f}"
        return "Salve primeiro para calcular"
    calcular_custo_total.short_description = 'Custo Total'

@admin.register(ItemReceita)
class ItemReceitaAdmin(admin.ModelAdmin):
    list_display = ['receita', 'materia_prima', 'quantidade', 'unidade_medida', 'ordem']
    list_filter = ['receita__produto', 'materia_prima']
    search_fields = ['receita__nome', 'materia_prima__nome']

@admin.register(OrdemProducao)
class OrdemProducaoAdmin(admin.ModelAdmin):
    list_display = ['numero', 'produto', 'quantidade_planejada', 'quantidade_produzida', 'status', 'data_planejada', 'responsavel']
    list_filter = ['status', 'produto', 'data_planejada']
    search_fields = ['numero', 'produto__nome']
    readonly_fields = ['numero']
    date_hierarchy = 'data_planejada'

@admin.register(MovimentacaoEstoque)
class MovimentacaoEstoqueAdmin(admin.ModelAdmin):
    list_display = ['tipo', 'get_item', 'quantidade', 'motivo', 'usuario', 'data_movimentacao']
    list_filter = ['tipo', 'data_movimentacao']
    search_fields = ['motivo', 'materia_prima__nome', 'produto__nome']
    readonly_fields = ['data_movimentacao']
    date_hierarchy = 'data_movimentacao'
    
    def get_item(self, obj):
        return obj.materia_prima or obj.produto
    get_item.short_description = 'Item'

@admin.register(Funcionario)
class FuncionarioAdmin(admin.ModelAdmin):
    list_display = ['nome', 'email', 'cargo', 'salario', 'data_admissao', 'ativo']
    list_filter = ['cargo', 'ativo', 'data_admissao']
    search_fields = ['nome', 'email']
    date_hierarchy = 'data_admissao'
