from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('cadastro-admin/', views.cadastro_admin, name='cadastro_admin'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('estoque/', views.estoque, name='estoque'),
    path('adicionar_produto/', views.adicionar_produto, name='adicionar_produto'),
    path('editar_produto/<int:produto_id>/', views.editar_produto, name='editar_produto'),
    path('excluir_produto/<int:produto_id>/', views.excluir_produto, name='excluir_produto'),
    path('fornecedores/', views.fornecedores, name='fornecedores'),
    path('adicionar_fornecedor/', views.adicionar_fornecedor, name='adicionar_fornecedor'),
    path('editar_fornecedor/<int:fornecedor_id>/', views.editar_fornecedor, name='editar_fornecedor'),
    path('excluir_fornecedor/<int:fornecedor_id>/', views.excluir_fornecedor, name='excluir_fornecedor'),
    path('detalhes_fornecedor/<int:fornecedor_id>/', views.detalhes_fornecedor, name='detalhes_fornecedor'),
    path('clientes/', views.clientes, name='clientes'),
    path('adicionar_cliente/', views.adicionar_cliente, name='adicionar_cliente'),
    path('editar_cliente/<int:cliente_id>/', views.editar_cliente, name='editar_cliente'),
    path('excluir_cliente/<int:cliente_id>/', views.excluir_cliente, name='excluir_cliente'),
    path('detalhes_cliente/<int:cliente_id>/', views.detalhes_cliente, name='detalhes_cliente'),
    path('orcamento/', views.orcamento, name='orcamento'),
    path('orcamento/<int:orcamento_id>/aprovar/', views.aprovar_orcamento, name='aprovar_orcamento'),
    path('orcamento/<int:orcamento_id>/rejeitar/', views.rejeitar_orcamento, name='rejeitar_orcamento'),
    path('orcamento/<int:orcamento_id>/cancelar/', views.cancelar_orcamento, name='cancelar_orcamento'),
    # path('orcamento/<int:orcamento_id>/enviar/', views.enviar_orcamento, name='enviar_orcamento'),  # Removido - aprovação direta
    path('orcamento/<int:orcamento_id>/detalhes/', views.detalhes_orcamento, name='detalhes_orcamento'),
    path('orcamento/<int:orcamento_id>/duplicar/', views.duplicar_orcamento, name='duplicar_orcamento'),
    path('orcamento/<int:orcamento_id>/editar/', views.editar_orcamento, name='editar_orcamento'),
    path('orcamento/<int:orcamento_id>/excluir/', views.excluir_orcamento, name='excluir_orcamento'),
    path('orcamento/<int:orcamento_id>/exportar-pdf/', views.exportar_orcamento_pdf, name='exportar_orcamento_pdf'),
    path('orcamento/<int:orcamento_id>/exportar-excel/', views.exportar_orcamento_excel, name='exportar_orcamento_excel'),
    path('orcamentos/exportar-excel/', views.exportar_todos_orcamentos_excel, name='exportar_todos_orcamentos_excel'),
    path('funcionarios/', views.funcionarios, name='funcionarios'),
    path('editar_funcionario/<int:funcionario_id>/', views.editar_funcionario, name='editar_funcionario'),
    path('adicionar_funcionario/', views.adicionar_funcionario, name='adicionar_funcionario'),
    path('exportar_funcionarios_pdf/', views.exportar_funcionarios_pdf, name='exportar_funcionarios_pdf'),
    path('exportar_funcionarios_excel/', views.exportar_funcionarios_excel, name='exportar_funcionarios_excel'),
    path('detalhes_funcionario/<int:funcionario_id>/', views.detalhes_funcionario, name='detalhes_funcionario'),
    path('desativar_funcionario/<int:funcionario_id>/', views.desativar_funcionario, name='desativar_funcionario'),
    path('configuracoes/', views.configuracoes, name='configuracoes'),
    
    # URLs para Matérias-Primas
    path('materias-primas/', views.materias_primas, name='materias_primas'),
    path('adicionar_materia_prima/', views.adicionar_materia_prima, name='adicionar_materia_prima'),
    path('editar_materia_prima/<int:materia_id>/', views.editar_materia_prima, name='editar_materia_prima'),
    path('excluir_materia_prima/<int:materia_id>/', views.excluir_materia_prima, name='excluir_materia_prima'),
    
    # URLs para Categorias
    path('categorias/', views.categorias, name='categorias'),
    path('adicionar_categoria/', views.adicionar_categoria, name='adicionar_categoria'),
    
    # URLs para Receitas/BOM
    path('receitas/', views.receitas, name='receitas'),
    path('detalhes_receita/<int:receita_id>/', views.detalhes_receita, name='detalhes_receita'),
    
    # URLs para Ordens de Produção
    path('ordens-producao/', views.ordens_producao, name='ordens_producao'),
    
    # URLs para Configuração Fiscal
    path('configuracao-fiscal/', views.configuracao_fiscal, name='configuracao_fiscal'),
    path('configuracao-fiscal/<int:config_id>/editar/', views.editar_configuracao_fiscal, name='editar_configuracao_fiscal'),
    path('configuracao-fiscal/<int:config_id>/excluir/', views.excluir_configuracao_fiscal, name='excluir_configuracao_fiscal'),
    path('configuracao-fiscal/<int:config_id>/ativar/', views.ativar_configuracao_fiscal, name='ativar_configuracao_fiscal'),
    path('configuracao-fiscal/<int:config_id>/testar/', views.testar_configuracao_fiscal, name='testar_configuracao_fiscal'),
    
    # Notas Fiscais
    path('notas-fiscais/', views.notas_fiscais, name='notas_fiscais'),
    path('notas-fiscais/<int:nota_id>/', views.detalhes_nota_fiscal, name='detalhes_nota_fiscal'),
    path('notas-fiscais/<int:nota_id>/cancelar/', views.cancelar_nota_fiscal, name='cancelar_nota_fiscal'),
    path('notas-fiscais/<int:nota_id>/reemitir/', views.reemitir_nota_fiscal, name='reemitir_nota_fiscal'),
    path('notas-fiscais/sincronizar/', views.sincronizar_notas_fiscais, name='sincronizar_notas_fiscais'),
    
    # Configuração Fiscal - Teste
    path('configuracao-fiscal/<int:config_id>/testar/', views.testar_configuracao_fiscal, name='testar_configuracao_fiscal'),
]