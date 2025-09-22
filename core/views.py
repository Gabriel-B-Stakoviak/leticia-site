from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db import models
from .models import Empresa, Cliente, Produto, Fornecedor, PerfilUsuario, Funcionario, Categoria, MateriaPrima, FornecedorMateriaPrima, Receita, ItemReceita, OrdemProducao, MovimentacaoEstoque, Orcamento, ItemOrcamento, ReservaEstoque, ConfiguracaoFiscal, NotaFiscal
from .forms import EmpresaForm, PerfilUsuarioForm, ClienteForm, FornecedorForm, ProdutoForm, FuncionarioForm, ConfiguracaoFiscalForm
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from io import BytesIO
from datetime import datetime
import json

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Verificar se é o admin especial
        if username == 'admin1' and password == 'admin1':
            # Redirecionar para página de cadastro de admin
            return redirect('cadastro_admin')
        
        # Verificar se o usuário existe
        try:
            user_exists = User.objects.get(username=username)
            if not user_exists.is_active:
                messages.error(request, 'Conta desativada. Entre em contato com o administrador.')
                return render(request, 'core/login.html')
        except User.DoesNotExist:
            messages.error(request, 'Usuário não encontrado.')
            return render(request, 'core/login.html')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Usuário ou senha inválidos.')
    
    return render(request, 'core/login.html')

def cadastro_admin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        
        # Validações
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Nome de usuário já existe.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'E-mail já está em uso.')
        elif password1 != password2:
            messages.error(request, 'As senhas não coincidem.')
        elif len(password1) < 6:
            messages.error(request, 'A senha deve ter pelo menos 6 caracteres.')
        else:
            user = User.objects.create_user(
                username=username,
                password=password1,
                first_name=first_name,
                last_name=last_name,
                email=email,
                is_staff=True,
                is_superuser=True
            )
            
            # Criar perfil do usuário com cargo admin por padrão (cadastrado pelo admin1)
            PerfilUsuario.objects.create(
                usuario=user,
                cargo='admin'
            )
            
            messages.success(request, 'Conta de administrador criada com sucesso!')
            return redirect('login')
    
    return render(request, 'core/cadastro_admin.html')

@login_required
def dashboard(request):
    from django.utils import timezone
    from django.db.models import Sum
    from collections import defaultdict
    import calendar
    
    # Estatísticas básicas
    total_clientes = Cliente.objects.count()
    total_fornecedores = Fornecedor.objects.count()
    total_produtos = Produto.objects.count()
    total_funcionarios = PerfilUsuario.objects.count()
    
    context = {
        'total_clientes': total_clientes,
        'total_fornecedores': total_fornecedores,
        'total_produtos': total_produtos,
        'total_funcionarios': total_funcionarios,
    }
    
    # Verificar se o usuário é admin ou gerente para mostrar balanços
    try:
        perfil_usuario = PerfilUsuario.objects.get(usuario=request.user)
        if perfil_usuario.cargo in ['admin', 'gerente']:
            # Calcular balanços mensais
            agora = timezone.now()
            ano_atual = agora.year
            ano_anterior = ano_atual - 1
            
            # Buscar orçamentos aprovados dos últimos 2 anos
            orcamentos_aprovados = Orcamento.objects.filter(
                status='aprovado',
                data_aprovacao__year__in=[ano_anterior, ano_atual]
            ).values('data_aprovacao__year', 'data_aprovacao__month', 'valor_total')
            
            # Organizar dados por mês/ano
            balanco_mensal = defaultdict(float)
            for orcamento in orcamentos_aprovados:
                ano = orcamento['data_aprovacao__year']
                mes = orcamento['data_aprovacao__month']
                chave = f"{mes:02d}/{ano}"
                balanco_mensal[chave] += float(orcamento['valor_total'])
            
            # Converter para lista ordenada (mês mais recente primeiro)
            balanco_lista = []
            for ano in [ano_atual, ano_anterior]:
                for mes in range(12, 0, -1):
                    chave = f"{mes:02d}/{ano}"
                    if chave in balanco_mensal:
                        nome_mes = calendar.month_name[mes]
                        balanco_lista.append({
                            'periodo': chave,
                            'nome_mes': nome_mes,
                            'ano': ano,
                            'valor': balanco_mensal[chave]
                        })
            
            # Calcular totais anuais
            total_ano_atual = sum(orcamento['valor_total'] for orcamento in orcamentos_aprovados 
                                if orcamento['data_aprovacao__year'] == ano_atual)
            total_ano_anterior = sum(orcamento['valor_total'] for orcamento in orcamentos_aprovados 
                                   if orcamento['data_aprovacao__year'] == ano_anterior)
            
            # Calcular percentual de crescimento
            percentual_crescimento = 0
            if total_ano_anterior > 0:
                percentual_crescimento = ((total_ano_atual - total_ano_anterior) / total_ano_anterior) * 100
            
            context.update({
                'mostrar_balanco': True,
                'balanco_mensal': balanco_lista,
                'total_ano_atual': total_ano_atual,
                'total_ano_anterior': total_ano_anterior,
                'ano_atual': ano_atual,
                'ano_anterior': ano_anterior,
                'percentual_crescimento': percentual_crescimento,
                'crescimento_positivo': percentual_crescimento >= 0
            })
    except PerfilUsuario.DoesNotExist:
        pass
    
    return render(request, 'core/dashboard.html', context)

@login_required
def estoque(request):
    produtos = Produto.objects.all().select_related('fornecedor')
    fornecedores = Fornecedor.objects.all()
    
    # Aplicar filtros se fornecidos
    filtro_fornecedor = request.GET.get('fornecedor')
    filtro_estoque = request.GET.get('estoque')
    
    if filtro_fornecedor:
        produtos = produtos.filter(fornecedor_id=filtro_fornecedor)
    
    if filtro_estoque == 'baixo':
        produtos = produtos.filter(quantidade_estoque__lt=10, quantidade_estoque__gt=0)
    elif filtro_estoque == 'zerado':
        produtos = produtos.filter(quantidade_estoque=0)
    
    context = {
        'produtos': produtos,
        'fornecedores': fornecedores,
        'filtro_fornecedor': filtro_fornecedor,
        'filtro_estoque': filtro_estoque,
    }
    
    return render(request, 'core/estoque.html', context)

@login_required
def adicionar_produto(request):
    if request.method == 'POST':
        nome = request.POST.get('nome')
        descricao = request.POST.get('descricao', '')
        preco = request.POST.get('preco')
        quantidade_estoque = request.POST.get('quantidade_estoque')
        fornecedor_id = request.POST.get('fornecedor')
        
        try:
            # Validações
            if not nome or not preco or not quantidade_estoque:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            # Verificar se produto já existe
            if Produto.objects.filter(nome=nome).exists():
                return JsonResponse({'success': False, 'message': 'Produto com este nome já existe.'})
            
            # Criar produto
            produto = Produto.objects.create(
                nome=nome,
                descricao=descricao,
                preco=float(preco),
                quantidade_estoque=int(quantidade_estoque),
                fornecedor_id=fornecedor_id if fornecedor_id else None
            )
            
            return JsonResponse({
                'success': True, 
                'message': f'Produto "{nome}" adicionado com sucesso!',
                'produto_id': produto.id
            })
            
        except ValueError:
            return JsonResponse({'success': False, 'message': 'Valores inválidos fornecidos.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao adicionar produto: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def editar_produto(request, produto_id):
    produto = get_object_or_404(Produto, id=produto_id)
    
    if request.method == 'POST':
        nome = request.POST.get('nome')
        descricao = request.POST.get('descricao', '')
        preco = request.POST.get('preco')
        quantidade_estoque = request.POST.get('quantidade_estoque')
        fornecedor_id = request.POST.get('fornecedor')
        
        try:
            # Validações
            if not nome or not preco or quantidade_estoque is None:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            # Verificar se outro produto já tem este nome
            if Produto.objects.filter(nome=nome).exclude(id=produto_id).exists():
                return JsonResponse({'success': False, 'message': 'Outro produto já possui este nome.'})
            
            # Atualizar produto
            produto.nome = nome
            produto.descricao = descricao
            produto.preco = float(preco)
            produto.quantidade_estoque = int(quantidade_estoque)
            produto.fornecedor_id = fornecedor_id if fornecedor_id else None
            produto.save()
            
            return JsonResponse({
                'success': True, 
                'message': f'Produto "{nome}" atualizado com sucesso!'
            })
            
        except ValueError:
            return JsonResponse({'success': False, 'message': 'Valores inválidos fornecidos.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao atualizar produto: {str(e)}'})
    
    # GET request - retornar dados do produto
    fornecedores = Fornecedor.objects.all()
    context = {
        'produto': produto,
        'fornecedores': fornecedores
    }
    return JsonResponse({
        'success': True,
        'produto': {
            'id': produto.id,
            'nome': produto.nome,
            'descricao': produto.descricao,
            'preco': str(produto.preco),
            'quantidade_estoque': produto.quantidade_estoque,
            'fornecedor_id': produto.fornecedor.id if produto.fornecedor else None
        }
    })

@login_required
def excluir_produto(request, produto_id):
    if request.method == 'POST':
        try:
            produto = get_object_or_404(Produto, id=produto_id)
            nome_produto = produto.nome
            produto.delete()
            
            return JsonResponse({
                'success': True, 
                'message': f'Produto "{nome_produto}" excluído com sucesso!'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao excluir produto: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def fornecedores(request):
    fornecedores = Fornecedor.objects.all().order_by('-id')
    
    # Aplicar filtros se fornecidos
    filtro_nome = request.GET.get('nome')
    filtro_cnpj = request.GET.get('cnpj')
    
    if filtro_nome:
        fornecedores = fornecedores.filter(nome__icontains=filtro_nome)
    
    if filtro_cnpj:
        fornecedores = fornecedores.filter(cnpj__icontains=filtro_cnpj)
    
    context = {
        'fornecedores': fornecedores,
        'filtro_nome': filtro_nome,
        'filtro_cnpj': filtro_cnpj,
    }
    
    return render(request, 'core/fornecedores.html', context)

@login_required
def adicionar_fornecedor(request):
    if request.method == 'POST':
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        telefone = request.POST.get('telefone')
        endereco = request.POST.get('endereco', '')
        cnpj = request.POST.get('cnpj')
        
        try:
            # Validações
            if not nome or not email or not telefone or not cnpj:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            # Verificar se fornecedor já existe
            if Fornecedor.objects.filter(email=email).exists():
                return JsonResponse({'success': False, 'message': 'Fornecedor com este email já existe.'})
            
            if Fornecedor.objects.filter(cnpj=cnpj).exists():
                return JsonResponse({'success': False, 'message': 'Fornecedor com este CNPJ já existe.'})
            
            # Criar fornecedor
            fornecedor = Fornecedor.objects.create(
                nome=nome,
                email=email,
                telefone=telefone,
                endereco=endereco,
                cnpj=cnpj
            )
            
            return JsonResponse({
                'success': True, 
                'message': f'Fornecedor "{nome}" adicionado com sucesso!',
                'fornecedor_id': fornecedor.id
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao adicionar fornecedor: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def editar_fornecedor(request, fornecedor_id):
    fornecedor = get_object_or_404(Fornecedor, id=fornecedor_id)
    
    if request.method == 'POST':
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        telefone = request.POST.get('telefone')
        endereco = request.POST.get('endereco', '')
        cnpj = request.POST.get('cnpj')
        
        try:
            # Validações
            if not nome or not email or not telefone or not cnpj:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            # Verificar se outro fornecedor já tem este email
            if Fornecedor.objects.filter(email=email).exclude(id=fornecedor_id).exists():
                return JsonResponse({'success': False, 'message': 'Outro fornecedor já possui este email.'})
            
            # Verificar se outro fornecedor já tem este CNPJ
            if Fornecedor.objects.filter(cnpj=cnpj).exclude(id=fornecedor_id).exists():
                return JsonResponse({'success': False, 'message': 'Outro fornecedor já possui este CNPJ.'})
            
            # Atualizar fornecedor
            fornecedor.nome = nome
            fornecedor.email = email
            fornecedor.telefone = telefone
            fornecedor.endereco = endereco
            fornecedor.cnpj = cnpj
            fornecedor.save()
            
            return JsonResponse({
                'success': True, 
                'message': f'Fornecedor "{nome}" atualizado com sucesso!'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao atualizar fornecedor: {str(e)}'})
    
    # GET request - retornar dados do fornecedor
    return JsonResponse({
        'success': True,
        'fornecedor': {
            'id': fornecedor.id,
            'nome': fornecedor.nome,
            'email': fornecedor.email,
            'telefone': fornecedor.telefone,
            'endereco': fornecedor.endereco,
            'cnpj': fornecedor.cnpj
        }
    })

@login_required
def excluir_fornecedor(request, fornecedor_id):
    if request.method == 'POST':
        try:
            fornecedor = get_object_or_404(Fornecedor, id=fornecedor_id)
            nome_fornecedor = fornecedor.nome
            
            # Verificar se há produtos vinculados
            produtos_vinculados = Produto.objects.filter(fornecedor=fornecedor).count()
            if produtos_vinculados > 0:
                return JsonResponse({
                    'success': False, 
                    'message': f'Não é possível excluir o fornecedor. Há {produtos_vinculados} produto(s) vinculado(s) a ele.'
                })
            
            fornecedor.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'Fornecedor "{nome_fornecedor}" excluído com sucesso!'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao excluir fornecedor: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def detalhes_fornecedor(request, fornecedor_id):
    fornecedor = get_object_or_404(Fornecedor, id=fornecedor_id)
    
    # Buscar produtos vinculados ao fornecedor
    produtos_vinculados = Produto.objects.filter(fornecedor=fornecedor)
    
    # Buscar matérias-primas vinculadas ao fornecedor
    materias_primas_vinculadas = MateriaPrima.objects.filter(fornecedor_principal=fornecedor)
    
    context = {
        'fornecedor': fornecedor,
        'produtos_vinculados': produtos_vinculados,
        'materias_primas_vinculadas': materias_primas_vinculadas,
    }
    
    return render(request, 'core/detalhes_fornecedor.html', context)

@login_required
def clientes(request):
    clientes = Cliente.objects.all().order_by('-id')
    
    # Aplicar filtros se fornecidos
    filtro_nome = request.GET.get('nome')
    
    if filtro_nome:
        clientes = clientes.filter(nome__icontains=filtro_nome)
    
    context = {
        'clientes': clientes,
        'filtro_nome': filtro_nome,
    }
    
    return render(request, 'core/clientes.html', context)

@login_required
def adicionar_cliente(request):
    if request.method == 'POST':
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        telefone = request.POST.get('telefone')
        endereco = request.POST.get('endereco', '')
        cpf_cnpj = request.POST.get('documento')
        
        try:
            # Validações
            if not nome or not email or not telefone or not cpf_cnpj:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            # Verificar se cliente já existe
            if Cliente.objects.filter(email=email).exists():
                return JsonResponse({'success': False, 'message': 'Cliente com este email já existe.'})
            
            if Cliente.objects.filter(cpf_cnpj=cpf_cnpj).exists():
                return JsonResponse({'success': False, 'message': 'Cliente com este documento já existe.'})
            
            # Criar cliente
            cliente = Cliente.objects.create(
                nome=nome,
                email=email,
                telefone=telefone,
                endereco=endereco,
                cpf_cnpj=cpf_cnpj
            )
            
            return JsonResponse({
                'success': True, 
                'message': f'Cliente "{nome}" adicionado com sucesso!',
                'cliente_id': cliente.id
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao adicionar cliente: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def editar_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)
    
    if request.method == 'POST':
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        telefone = request.POST.get('telefone')
        endereco = request.POST.get('endereco', '')
        cpf_cnpj = request.POST.get('documento')
        
        try:
            # Validações
            if not nome or not email or not telefone or not cpf_cnpj:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            # Verificar se outro cliente já tem este email
            if Cliente.objects.filter(email=email).exclude(id=cliente_id).exists():
                return JsonResponse({'success': False, 'message': 'Outro cliente já possui este email.'})
            
            # Verificar se outro cliente já tem este documento
            if Cliente.objects.filter(cpf_cnpj=cpf_cnpj).exclude(id=cliente_id).exists():
                return JsonResponse({'success': False, 'message': 'Outro cliente já possui este documento.'})
            
            # Atualizar cliente
            cliente.nome = nome
            cliente.email = email
            cliente.telefone = telefone
            cliente.endereco = endereco
            cliente.cpf_cnpj = cpf_cnpj
            cliente.save()
            
            return JsonResponse({
                'success': True, 
                'message': f'Cliente "{nome}" atualizado com sucesso!'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao atualizar cliente: {str(e)}'})
    
    # GET request - retornar dados do cliente
    return JsonResponse({
        'success': True,
        'cliente': {
            'id': cliente.id,
            'nome': cliente.nome,
            'email': cliente.email,
            'telefone': cliente.telefone,
            'endereco': cliente.endereco,
            'cpf_cnpj': cliente.cpf_cnpj
        }
    })

@login_required
def excluir_cliente(request, cliente_id):
    if request.method == 'POST':
        try:
            cliente = get_object_or_404(Cliente, id=cliente_id)
            nome_cliente = cliente.nome
            cliente.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'Cliente "{nome_cliente}" excluído com sucesso!'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao excluir cliente: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def detalhes_cliente(request, cliente_id):
    """View para exibir detalhes completos de um cliente"""
    cliente = get_object_or_404(Cliente, id=cliente_id)
    
    context = {
        'cliente': cliente,
    }
    
    return render(request, 'core/detalhes_cliente.html', context)

@login_required
def orcamento(request):
    from django.utils import timezone
    from datetime import timedelta
    import json
    
    if request.method == 'POST':
        try:
            print(f"POST data received: {request.POST}")
            print(f"Content type: {request.content_type}")
            print(f"Headers: {dict(request.headers)}")
            
            # Criar novo orçamento
            cliente_id = request.POST.get('cliente')
            data_validade = request.POST.get('data_validade')
            from decimal import Decimal
            desconto = Decimal(request.POST.get('desconto', '0'))
            observacoes = request.POST.get('observacoes', '')
            
            # Itens do orçamento
            produtos_ids = request.POST.getlist('produto[]')
            quantidades = request.POST.getlist('quantidade[]')
            precos = request.POST.getlist('preco[]')
            
            print(f"Cliente ID: {cliente_id}")
            print(f"Data validade: {data_validade}")
            print(f"Desconto: {desconto}")
            print(f"Produtos IDs: {produtos_ids}")
            print(f"Quantidades: {quantidades}")
            print(f"Preços: {precos}")
            
            if not cliente_id or not produtos_ids:
                print("Erro: Cliente ou produtos não fornecidos")
                return JsonResponse({'success': False, 'message': 'Cliente e produtos são obrigatórios'})
            
            cliente = Cliente.objects.get(id=cliente_id)
            print(f"Cliente encontrado: {cliente.nome}")
            
            # Criar orçamento
            orcamento = Orcamento.objects.create(
                cliente=cliente,
                data_validade=data_validade,
                desconto_percentual=desconto,
                observacoes=observacoes,
                vendedor=request.user
            )
            print(f"Orçamento criado: {orcamento.numero}")
            
            # Criar itens do orçamento
            for i, produto_id in enumerate(produtos_ids):
                if produto_id:
                    produto = Produto.objects.get(id=produto_id)
                    quantidade = int(quantidades[i])
                    preco_unitario = Decimal(precos[i])
                    
                    item = ItemOrcamento.objects.create(
                        orcamento=orcamento,
                        produto=produto,
                        quantidade=quantidade,
                        preco_unitario=preco_unitario,
                        ordem=i
                    )
                    print(f"Item criado: {item.quantidade}x {produto.nome} - R$ {preco_unitario}")
            
            # Calcular totais
            orcamento.calcular_totais()
            print(f"Totais calculados - Subtotal: {orcamento.subtotal}, Total: {orcamento.valor_total}")
            
            return JsonResponse({
                'success': True, 
                'message': f'Orçamento {orcamento.numero} criado com sucesso!',
                'orcamento_id': orcamento.id
            })
            
        except Exception as e:
            print(f"Erro ao criar orçamento: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'success': False, 'message': str(e)})
    
    # Código de verificação de reservas removido (sistema descontinuado)
    
    # Buscar orçamentos
    orcamentos = Orcamento.objects.all().order_by('-criado_em')
    
    clientes = Cliente.objects.all().order_by('nome')
    produtos = Produto.objects.all().order_by('nome')
    
    # Estatísticas
    total_orcamentos = orcamentos.count()
    orcamentos_aprovados = orcamentos.filter(status='aprovado').count()
    orcamentos_pendentes = orcamentos.filter(status='enviado').count()
    
    # Calcular valor total dos orçamentos aprovados no mês/ano atual
    valor_total_aprovados = orcamentos.filter(
        status='aprovado',
        data_aprovacao__month=timezone.now().month,
        data_aprovacao__year=timezone.now().year
    ).aggregate(total=models.Sum('valor_total'))['total'] or 0
    
    # Verificar se há um cliente pré-selecionado
    cliente_selecionado = request.GET.get('cliente')
    
    context = {
        'orcamentos': orcamentos,
        'clientes': clientes,
        'produtos': produtos,
        'cliente_selecionado': cliente_selecionado,
        'total_orcamentos': total_orcamentos,
        'orcamentos_aprovados': orcamentos_aprovados,
        'orcamentos_pendentes': orcamentos_pendentes,
        'valor_total': valor_total_aprovados,
    }
    
    return render(request, 'core/orcamento.html', context)

@login_required
def aprovar_orcamento(request, orcamento_id):
    """Aprova um orçamento e retira estoque diretamente"""
    if request.method == 'POST':
        try:
            orcamento = Orcamento.objects.get(id=orcamento_id)
            
            # Verificar se o orçamento pode ser aprovado
            if orcamento.status not in ['rascunho', 'enviado']:
                return JsonResponse({
                    'success': False, 
                    'message': 'Apenas orçamentos em rascunho ou enviados podem ser aprovados'
                })
            
            # Verificar disponibilidade de estoque
            for item in orcamento.itens.all():
                if item.produto.quantidade_estoque < item.quantidade:
                    return JsonResponse({
                        'success': False,
                        'message': f'Estoque insuficiente para {item.produto.nome}. Disponível: {item.produto.quantidade_estoque}, Necessário: {item.quantidade}'
                    })
            
            # Aprovar orçamento
            orcamento.aprovar()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento {orcamento.numero} aprovado com sucesso! Estoque retirado diretamente.'
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    # GET request - renderizar template de edição
    clientes = Cliente.objects.all().order_by('nome')
    produtos = Produto.objects.all().order_by('nome')
    
    # Preparar dados dos produtos para JavaScript
    produtos_json = [
        {
            'id': produto.id,
            'nome': produto.nome,
            'preco': float(produto.preco),
            'estoque': produto.quantidade_estoque
        }
        for produto in produtos
    ]
    
    context = {
        'orcamento': orcamento,
        'clientes': clientes,
        'produtos': produtos,
        'produtos_json': produtos_json,
    }
    
    return render(request, 'core/editar_orcamento.html', context)

@login_required
def duplicar_orcamento(request, orcamento_id):
    """Duplica um orçamento existente"""
    if request.method == 'POST':
        try:
            orcamento_original = Orcamento.objects.get(id=orcamento_id)
            
            # Criar novo orçamento baseado no original
            novo_orcamento = Orcamento.objects.create(
                cliente=orcamento_original.cliente,
                data_validade=orcamento_original.data_validade,
                desconto_percentual=orcamento_original.desconto_percentual,
                observacoes=f"Duplicado do orçamento #{orcamento_original.numero}\n{orcamento_original.observacoes}",
                vendedor=request.user,
                status='rascunho'  # Sempre criar como rascunho
            )
            
            # Duplicar itens do orçamento
            for item_original in orcamento_original.itens.all():
                ItemOrcamento.objects.create(
                    orcamento=novo_orcamento,
                    produto=item_original.produto,
                    quantidade=item_original.quantidade,
                    preco_unitario=item_original.preco_unitario,
                    observacoes=item_original.observacoes,
                    ordem=item_original.ordem
                )
            
            # Calcular totais
            novo_orcamento.calcular_totais()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento duplicado com sucesso! Novo número: {novo_orcamento.numero}',
                'novo_orcamento_id': novo_orcamento.id
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido'})

@login_required
def editar_orcamento(request, orcamento_id):
    """Edita um orçamento existente"""
    orcamento = get_object_or_404(Orcamento, id=orcamento_id)
    
    # Verificar se o orçamento pode ser editado
    if orcamento.status not in ['rascunho', 'enviado']:
        messages.error(request, 'Apenas orçamentos em rascunho ou enviados podem ser editados')
        return redirect('orcamento')
    
    if request.method == 'POST':
        try:
            orcamento = Orcamento.objects.get(id=orcamento_id)
            
            # Verificar se o orçamento pode ser editado
            if orcamento.status not in ['rascunho', 'enviado']:
                return JsonResponse({
                    'success': False,
                    'message': 'Apenas orçamentos em rascunho ou enviados podem ser editados'
                })
            
            # Atualizar dados do orçamento
            cliente_id = request.POST.get('cliente')
            data_validade = request.POST.get('data_validade')
            from decimal import Decimal
            desconto = Decimal(request.POST.get('desconto', '0'))
            observacoes = request.POST.get('observacoes', '')
            
            if cliente_id:
                cliente = Cliente.objects.get(id=cliente_id)
                orcamento.cliente = cliente
            
            if data_validade:
                orcamento.data_validade = data_validade
            
            orcamento.desconto_percentual = desconto
            orcamento.observacoes = observacoes
            
            # Se estava enviado, voltar para rascunho após edição
            if orcamento.status == 'enviado':
                orcamento.status = 'rascunho'
            
            orcamento.save()
            
            # Atualizar itens do orçamento
            produtos_ids = request.POST.getlist('produto[]')
            quantidades = request.POST.getlist('quantidade[]')
            precos = request.POST.getlist('preco[]')
            
            if produtos_ids:
                # Remover itens existentes
                orcamento.itens.all().delete()
                
                # Criar novos itens
                for i, produto_id in enumerate(produtos_ids):
                    if produto_id:
                        produto = Produto.objects.get(id=produto_id)
                        quantidade = int(quantidades[i])
                        preco_unitario = Decimal(precos[i])
                        
                        ItemOrcamento.objects.create(
                            orcamento=orcamento,
                            produto=produto,
                            quantidade=quantidade,
                            preco_unitario=preco_unitario,
                            ordem=i
                        )
            
            # Calcular totais
            orcamento.calcular_totais()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento {orcamento.numero} editado com sucesso!',
                'orcamento_id': orcamento.id
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido'})

@login_required
def rejeitar_orcamento(request, orcamento_id):
    """Rejeita um orçamento"""
    if request.method == 'POST':
        try:
            orcamento = Orcamento.objects.get(id=orcamento_id)
            motivo = request.POST.get('motivo', '')
            
            # Verificação de estoque removida (sistema de reservas descontinuado)
            
            orcamento.status = 'rejeitado'
            orcamento.observacoes += f'\n\nRejeitado em {timezone.now().strftime("%d/%m/%Y %H:%M")}'
            if motivo:
                orcamento.observacoes += f'\nMotivo: {motivo}'
            orcamento.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento {orcamento.numero} rejeitado com sucesso!'
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido'})

@login_required
def cancelar_orcamento(request, orcamento_id):
    """Cancela um orçamento e reverte estoque se necessário"""
    if request.method == 'POST':
        try:
            orcamento = Orcamento.objects.get(id=orcamento_id)
            
            # Usar a nova função cancelar() do modelo
            orcamento.cancelar()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento {orcamento.numero} cancelado com sucesso!'
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido'})

@login_required
def enviar_orcamento(request, orcamento_id):
    """Envia um orçamento para aprovação"""
    if request.method == 'POST':
        try:
            orcamento = Orcamento.objects.get(id=orcamento_id)
            
            if orcamento.status != 'rascunho':
                return JsonResponse({
                    'success': False,
                    'message': 'Apenas orçamentos em rascunho podem ser enviados'
                })
            
            orcamento.status = 'enviado'
            orcamento.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento {orcamento.numero} enviado para aprovação!'
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido'})

@login_required
def detalhes_orcamento(request, orcamento_id):
    """Retorna detalhes de um orçamento em JSON"""
    try:
        orcamento = Orcamento.objects.get(id=orcamento_id)
        
        itens = []
        for item in orcamento.itens.all():
            itens.append({
                'produto_id': item.produto.id,
                'produto_nome': item.produto.nome,
                'quantidade': item.quantidade,
                'preco_unitario': float(item.preco_unitario),
                'subtotal': float(item.subtotal),
                'observacoes': item.observacoes
            })
        
        data = {
            'id': orcamento.id,
            'numero': orcamento.numero,
            'cliente_id': orcamento.cliente.id,
            'cliente_nome': orcamento.cliente.nome,
            'data_criacao': orcamento.data_criacao.strftime('%d/%m/%Y %H:%M'),
            'data_validade': orcamento.data_validade.strftime('%Y-%m-%d'),
            'status': orcamento.status,
            'status_display': orcamento.get_status_display(),
            'subtotal': float(orcamento.subtotal),
            'desconto_percentual': float(orcamento.desconto_percentual),
            'desconto_valor': float(orcamento.desconto_valor),
            'valor_total': float(orcamento.valor_total),
            'observacoes': orcamento.observacoes,
            'dias_para_vencimento': orcamento.dias_para_vencimento,
            'quantidade_itens': orcamento.quantidade_itens,
            'itens': itens
        }
        
        return JsonResponse({'success': True, 'orcamento': data})
        
    except Orcamento.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})



@login_required
def excluir_orcamento(request, orcamento_id):
    """Exclui um orçamento"""
    if request.method == 'POST':
        try:
            orcamento = Orcamento.objects.get(id=orcamento_id)
            numero_orcamento = orcamento.numero
            
            # Reverter estoque se o orçamento foi aprovado
            if orcamento.status == 'aprovado':
                orcamento.cancelar()
            
            # Excluir o orçamento
            orcamento.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'Orçamento {numero_orcamento} excluído com sucesso!'
            })
            
        except Orcamento.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Orçamento não encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido'})

@login_required
def funcionarios(request):
    # Verificar se o usuário tem permissão (gerente ou admin)
    try:
        perfil = PerfilUsuario.objects.get(usuario=request.user)
        if perfil.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para acessar esta página.')
            return redirect('dashboard')
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('dashboard')
    
    # Buscar todos os perfis de usuários (funcionários), excluindo admin1
    funcionarios = PerfilUsuario.objects.select_related('usuario').exclude(usuario__username='admin1')
    
    # Calcular estatísticas
    total_funcionarios = funcionarios.count()
    funcionarios_ativos = funcionarios.filter(usuario__is_active=True).count()
    
    # Calcular folha salarial total (apenas para admin/gerente)
    folha_salarial = 0
    if perfil.cargo in ['admin', 'gerente']:
        folha_salarial = funcionarios.aggregate(total=models.Sum('salario'))['total'] or 0
    
    context = {
        'funcionarios': funcionarios,
        'total_funcionarios': total_funcionarios,
        'funcionarios_ativos': funcionarios_ativos,
        'folha_salarial': folha_salarial,
        'pode_editar': perfil.cargo in ['admin', 'gerente'],
        'pode_ver_salario': perfil.cargo in ['admin', 'gerente'],
    }
    
    return render(request, 'core/funcionarios.html', context)

@login_required
def configuracoes(request):
    # Verificar se o usuário tem permissão (admin ou gerente)
    try:
        perfil_usuario = PerfilUsuario.objects.get(usuario=request.user)
        if perfil_usuario.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para acessar as configurações.')
            return redirect('dashboard')
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('dashboard')
    
    # Buscar ou criar empresa
    empresa, created = Empresa.objects.get_or_create(id=1)
    
    if request.method == 'POST':
        empresa_form = EmpresaForm(request.POST, request.FILES, instance=empresa)
        perfil_form = PerfilUsuarioForm(request.POST, request.FILES, instance=perfil_usuario)
        
        if empresa_form.is_valid() and perfil_form.is_valid():
            empresa_form.save()
            perfil_form.save()
            messages.success(request, 'Configurações salvas com sucesso!')
            return redirect('configuracoes')
    else:
        empresa_form = EmpresaForm(instance=empresa)
        perfil_form = PerfilUsuarioForm(instance=perfil_usuario)
    
    context = {
        'empresa_form': empresa_form,
        'perfil_form': perfil_form,
        'empresa': empresa,
        'perfil_usuario': perfil_usuario,
    }
    
    return render(request, 'core/configuracoes.html', context)

@login_required
def editar_funcionario(request, funcionario_id):
    # Verificar se o usuário tem permissão (gerente ou admin)
    try:
        perfil_editor = PerfilUsuario.objects.get(usuario=request.user)
        if perfil_editor.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para editar funcionários.')
            return redirect('funcionarios')
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('dashboard')
    
    # Buscar o funcionário a ser editado
    try:
        funcionario = PerfilUsuario.objects.get(id=funcionario_id)
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Funcionário não encontrado.')
        return redirect('funcionarios')
    
    if request.method == 'POST':
        # Verificar se está tentando alterar cargo
        novo_cargo = request.POST.get('cargo')
        if novo_cargo and novo_cargo != funcionario.cargo:
            # Verificar regras de permissão para alteração de cargo
            
            # Regra 1: Gerentes não podem alterar cargo de administradores
            if perfil_editor.cargo == 'gerente' and funcionario.cargo == 'admin':
                messages.error(request, 'Gerentes não podem alterar o cargo de administradores.')
                return redirect('editar_funcionario', funcionario_id=funcionario_id)
            
            # Regra 2: Apenas administradores podem promover outros para administrador
            if novo_cargo == 'admin' and perfil_editor.cargo != 'admin':
                messages.error(request, 'Apenas administradores podem promover outros para administrador.')
                return redirect('editar_funcionario', funcionario_id=funcionario_id)
            
            # Verificar senha admin1 para alteração de cargo
            senha_admin = request.POST.get('senha_admin')
            if not senha_admin:
                messages.error(request, 'Senha do admin1 é obrigatória para alterar cargo.')
                return redirect('editar_funcionario', funcionario_id=funcionario_id)
            
            # Verificar se a senha está correta
            from django.contrib.auth import authenticate
            admin_user = authenticate(username='admin1', password=senha_admin)
            if not admin_user:
                messages.error(request, 'Senha do admin1 incorreta.')
                return redirect('editar_funcionario', funcionario_id=funcionario_id)
        
        # Atualizar dados do funcionário
        funcionario.usuario.first_name = request.POST.get('first_name', '')
        funcionario.usuario.last_name = request.POST.get('last_name', '')
        funcionario.usuario.email = request.POST.get('email', '')
        funcionario.telefone = request.POST.get('telefone', '')
        funcionario.cpf = request.POST.get('cpf', '')
        funcionario.rg = request.POST.get('rg', '')
        funcionario.endereco = request.POST.get('endereco', '')
        funcionario.departamento = request.POST.get('departamento', '')
        funcionario.observacoes = request.POST.get('observacoes', '')
        
        # Campos de data
        data_nascimento = request.POST.get('data_nascimento')
        if data_nascimento:
            funcionario.data_nascimento = data_nascimento
        
        data_admissao = request.POST.get('data_admissao')
        if data_admissao:
            funcionario.data_admissao = data_admissao
        
        # Salário (apenas para admin e gerente)
        if perfil_editor.cargo in ['admin', 'gerente']:
            salario = request.POST.get('salario')
            if salario:
                funcionario.salario = salario
        
        # Estado civil
        estado_civil = request.POST.get('estado_civil')
        if estado_civil:
            funcionario.estado_civil = estado_civil
        
        # Cargo (com verificação de senha)
        if novo_cargo and novo_cargo != funcionario.cargo:
            funcionario.cargo = novo_cargo
        
        # Foto
        if 'foto' in request.FILES:
            funcionario.foto = request.FILES['foto']
        
        funcionario.usuario.save()
        funcionario.save()
        
        messages.success(request, 'Funcionário atualizado com sucesso!')
        return redirect('funcionarios')
    
    context = {
        'funcionario': funcionario,
        'pode_editar_salario': perfil_editor.cargo in ['admin', 'gerente'],
        'cargos_choices': PerfilUsuario.CARGOS_CHOICES,
        'estado_civil_choices': PerfilUsuario.ESTADO_CIVIL_CHOICES,
    }
    
    return render(request, 'core/editar_funcionario.html', context)

@login_required
def adicionar_funcionario(request):
    # Verificar se o usuário tem permissão (gerente ou admin)
    try:
        perfil = PerfilUsuario.objects.get(usuario=request.user)
        if perfil.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para adicionar funcionários.')
            return redirect('funcionarios')
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('funcionarios')
    
    if request.method == 'POST':
        # Criar usuário
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        cpf = request.POST.get('cpf')
        
        # Verificar se email já existe
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Já existe um usuário com este email.')
            return redirect('funcionarios')
        
        # Criar username baseado no email
        username = email.split('@')[0]
        counter = 1
        original_username = username
        while User.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1
        
        # Criar usuário
        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=nome.split()[0] if nome else '',
            last_name=' '.join(nome.split()[1:]) if len(nome.split()) > 1 else '',
            password='123456'  # Senha padrão
        )
        
        # Criar perfil do usuário
        perfil_funcionario = PerfilUsuario.objects.create(
            usuario=user,
            cpf=cpf,
            telefone=request.POST.get('telefone', ''),
            data_nascimento=request.POST.get('data_nascimento') or None,
            estado_civil=request.POST.get('estado_civil', ''),
            cargo='funcionario',  # Cargo padrão
            departamento=request.POST.get('departamento', ''),
            salario=request.POST.get('salario', 0),
            data_admissao=request.POST.get('data_admissao') or None,
            endereco=request.POST.get('endereco', ''),
            observacoes=request.POST.get('observacoes', '')
        )
        
        # Processar foto se enviada
        if 'foto' in request.FILES:
            perfil_funcionario.foto = request.FILES['foto']
            perfil_funcionario.save()
        
        messages.success(request, f'Funcionário {nome} adicionado com sucesso! Senha padrão: 123456')
        return redirect('funcionarios')
    
    return redirect('funcionarios')

@login_required
def exportar_funcionarios_pdf(request):
    from django.http import HttpResponse
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from io import BytesIO
    import datetime
    
    # Verificar permissões
    try:
        perfil = PerfilUsuario.objects.get(usuario=request.user)
        if perfil.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para exportar dados.')
            return redirect('funcionarios')
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('funcionarios')
    
    # Criar resposta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="funcionarios_{datetime.date.today()}.pdf"'
    
    # Criar documento PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    
    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1  # Center
    )
    
    # Título
    title = Paragraph("Relatório de Funcionários", title_style)
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Buscar funcionários
    funcionarios = PerfilUsuario.objects.select_related('usuario').exclude(usuario__username='admin1')
    
    # Dados da tabela
    data = [['Nome', 'Email', 'CPF', 'Cargo', 'Departamento', 'Salário', 'Status']]
    
    for funcionario in funcionarios:
        status = 'Ativo' if funcionario.usuario.is_active else 'Inativo'
        salario = f"R$ {funcionario.salario:,.2f}" if perfil.cargo in ['admin', 'gerente'] else 'Confidencial'
        
        data.append([
            funcionario.usuario.get_full_name() or funcionario.usuario.username,
            funcionario.usuario.email,
            funcionario.cpf or '-',
            funcionario.get_cargo_display(),
            funcionario.departamento or '-',
            salario,
            status
        ])
    
    # Criar tabela
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    elements.append(table)
    
    # Construir PDF
    doc.build(elements)
    
    # Retornar resposta
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response

@login_required
def exportar_todos_orcamentos_excel(request):
    """Exporta todos os orçamentos para Excel"""
    orcamentos = Orcamento.objects.all().order_by('-data_criacao')
    
    # Criar workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Lista de Orçamentos"
    
    # Estilos
    header_font = Font(bold=True, size=14)
    bold_font = Font(bold=True)
    center_alignment = Alignment(horizontal='center')
    
    # Título
    ws['A1'] = "Lista de Orçamentos"
    ws['A1'].font = header_font
    ws['A1'].alignment = center_alignment
    ws.merge_cells('A1:H1')
    
    # Cabeçalhos
    row = 3
    headers = ['Número', 'Cliente', 'Data Criação', 'Data Validade', 'Status', 'Subtotal', 'Desconto', 'Valor Total']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = bold_font
        cell.alignment = center_alignment
    
    # Dados dos orçamentos
    for orcamento in orcamentos:
        row += 1
        ws.cell(row=row, column=1, value=orcamento.numero)
        ws.cell(row=row, column=2, value=orcamento.cliente.nome)
        ws.cell(row=row, column=3, value=orcamento.data_criacao.strftime('%d/%m/%Y'))
        ws.cell(row=row, column=4, value=orcamento.data_validade.strftime('%d/%m/%Y'))
        ws.cell(row=row, column=5, value=orcamento.get_status_display())
        ws.cell(row=row, column=6, value=float(orcamento.subtotal))
        ws.cell(row=row, column=7, value=float(orcamento.desconto_valor))
        ws.cell(row=row, column=8, value=float(orcamento.valor_total))
    
    # Ajustar largura das colunas
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Salvar em buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    # Retornar resposta
    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="orcamentos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
    
    return response

@login_required
def exportar_funcionarios_excel(request):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from django.http import HttpResponse
    import datetime
    
    # Verificar permissões
    try:
        perfil = PerfilUsuario.objects.get(usuario=request.user)
        if perfil.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para exportar dados.')
            return redirect('funcionarios')
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('funcionarios')
    
    # Criar workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Funcionários"
    
    # Cabeçalhos
    headers = ['Nome', 'Email', 'CPF', 'Telefone', 'Cargo', 'Departamento', 'Salário', 'Data Admissão', 'Status']
    
    # Estilo do cabeçalho
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # Adicionar cabeçalhos
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    # Buscar funcionários
    funcionarios = PerfilUsuario.objects.select_related('usuario').exclude(usuario__username='admin1')
    
    # Adicionar dados
    for row, funcionario in enumerate(funcionarios, 2):
        status = 'Ativo' if funcionario.usuario.is_active else 'Inativo'
        salario = funcionario.salario if perfil.cargo in ['admin', 'gerente'] else 'Confidencial'
        
        ws.cell(row=row, column=1, value=funcionario.usuario.get_full_name() or funcionario.usuario.username)
        ws.cell(row=row, column=2, value=funcionario.usuario.email)
        ws.cell(row=row, column=3, value=funcionario.cpf or '-')
        ws.cell(row=row, column=4, value=funcionario.telefone or '-')
        ws.cell(row=row, column=5, value=funcionario.get_cargo_display())
        ws.cell(row=row, column=6, value=funcionario.departamento or '-')
        ws.cell(row=row, column=7, value=salario)
        ws.cell(row=row, column=8, value=funcionario.data_admissao.strftime('%d/%m/%Y') if funcionario.data_admissao else '-')
        ws.cell(row=row, column=9, value=status)
    
    # Ajustar largura das colunas
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Criar resposta HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="funcionarios_{datetime.date.today()}.xlsx"'
    
    # Salvar workbook na resposta
    wb.save(response)
    
    return response

@login_required
def detalhes_funcionario(request, funcionario_id):
    """View para exibir detalhes completos de um funcionário"""
    try:
        perfil_usuario = PerfilUsuario.objects.get(usuario=request.user)
        funcionario = get_object_or_404(PerfilUsuario, id=funcionario_id)
        
        # Verificar permissões
        if perfil_usuario.cargo not in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para visualizar detalhes de funcionários.')
            return redirect('funcionarios')
        
        # Gerentes só podem ver funcionários subordinados
        if perfil_usuario.cargo == 'gerente' and funcionario.cargo in ['admin', 'gerente']:
            messages.error(request, 'Você não tem permissão para visualizar este funcionário.')
            return redirect('funcionarios')
        
        context = {
            'funcionario': funcionario,
            'pode_editar': perfil_usuario.cargo == 'admin' or 
                          (perfil_usuario.cargo == 'gerente' and funcionario.cargo == 'funcionario'),
            'pode_desativar': perfil_usuario.cargo == 'admin' or 
                             (perfil_usuario.cargo == 'gerente' and funcionario.cargo == 'funcionario')
        }
        
        return render(request, 'core/detalhes_funcionario.html', context)
        
    except PerfilUsuario.DoesNotExist:
        messages.error(request, 'Perfil de usuário não encontrado.')
        return redirect('funcionarios')

@login_required
def desativar_funcionario(request, funcionario_id):
    """View para desativar/ativar funcionário baseado em hierarquia"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método não permitido'})
    
    try:
        perfil_usuario = PerfilUsuario.objects.get(usuario=request.user)
        funcionario = get_object_or_404(PerfilUsuario, id=funcionario_id)
        
        # Verificar permissões hierárquicas
        if perfil_usuario.cargo == 'funcionario':
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para desativar funcionários.'})
        
        # Gerente não pode desativar admin ou outro gerente
        if perfil_usuario.cargo == 'gerente' and funcionario.cargo in ['admin', 'gerente']:
            return JsonResponse({'success': False, 'message': 'Gerentes não podem desativar administradores ou outros gerentes.'})
        
        # Admin pode desativar qualquer um, exceto admin1
        if funcionario.usuario.username == 'admin1':
            return JsonResponse({'success': False, 'message': 'Não é possível desativar o administrador principal.'})
        
        # Não pode desativar a si mesmo
        if funcionario.usuario == request.user:
            return JsonResponse({'success': False, 'message': 'Você não pode desativar sua própria conta.'})
        
        # Alternar status
        funcionario.usuario.is_active = not funcionario.usuario.is_active
        funcionario.usuario.save()
        
        status = 'ativado' if funcionario.usuario.is_active else 'desativado'
        
        return JsonResponse({
            'success': True, 
            'message': f'Funcionário {status} com sucesso.',
            'is_active': funcionario.usuario.is_active
        })
        
    except PerfilUsuario.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Perfil de usuário não encontrado.'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro interno: {str(e)}'})

def logout_view(request):
    logout(request)
    return redirect('login')

# Views para Matérias-Primas
@login_required
def materias_primas(request):
    materias = MateriaPrima.objects.all().select_related('fornecedor_principal')
    fornecedores = Fornecedor.objects.all()
    
    # Aplicar filtros
    filtro_fornecedor = request.GET.get('fornecedor')
    filtro_estoque = request.GET.get('estoque')
    
    if filtro_fornecedor:
        materias = materias.filter(fornecedor_principal_id=filtro_fornecedor)
    
    if filtro_estoque == 'baixo':
        materias = materias.filter(quantidade_estoque__lte=models.F('estoque_minimo'))
    elif filtro_estoque == 'critico':
        materias = materias.filter(quantidade_estoque__lt=models.F('estoque_minimo') * 0.5)
    
    context = {
        'materias': materias,
        'fornecedores': fornecedores,
        'filtro_fornecedor': filtro_fornecedor,
        'filtro_estoque': filtro_estoque,
    }
    
    return render(request, 'core/materias_primas.html', context)

@login_required
def adicionar_materia_prima(request):
    if request.method == 'POST':
        nome = request.POST.get('nome')
        descricao = request.POST.get('descricao', '')
        unidade_medida = request.POST.get('unidade_medida')
        preco_unitario = request.POST.get('preco_unitario')
        quantidade_estoque = request.POST.get('quantidade_estoque')
        estoque_minimo = request.POST.get('estoque_minimo')
        estoque_maximo = request.POST.get('estoque_maximo')
        fornecedor_id = request.POST.get('fornecedor')
        
        try:
            if not nome or not unidade_medida or not preco_unitario:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            if MateriaPrima.objects.filter(nome=nome).exists():
                return JsonResponse({'success': False, 'message': 'Matéria-prima com este nome já existe.'})
            
            materia = MateriaPrima.objects.create(
                nome=nome,
                descricao=descricao,
                unidade_medida=unidade_medida,
                preco_unitario=float(preco_unitario),
                quantidade_estoque=float(quantidade_estoque) if quantidade_estoque else 0,
                estoque_minimo=float(estoque_minimo) if estoque_minimo else 0,
                estoque_maximo=float(estoque_maximo) if estoque_maximo else 0,
                fornecedor_principal_id=fornecedor_id if fornecedor_id else None
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Matéria-prima "{nome}" adicionada com sucesso!',
                'materia_id': materia.id
            })
            
        except ValueError:
            return JsonResponse({'success': False, 'message': 'Valores inválidos fornecidos.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao adicionar matéria-prima: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def editar_materia_prima(request, materia_id):
    materia = get_object_or_404(MateriaPrima, id=materia_id)
    
    if request.method == 'POST':
        nome = request.POST.get('nome')
        descricao = request.POST.get('descricao', '')
        unidade_medida = request.POST.get('unidade_medida')
        preco_unitario = request.POST.get('preco_unitario')
        quantidade_estoque = request.POST.get('quantidade_estoque')
        estoque_minimo = request.POST.get('estoque_minimo')
        estoque_maximo = request.POST.get('estoque_maximo')
        fornecedor_id = request.POST.get('fornecedor')
        
        try:
            if not nome or not unidade_medida or not preco_unitario:
                return JsonResponse({'success': False, 'message': 'Campos obrigatórios não preenchidos.'})
            
            if MateriaPrima.objects.filter(nome=nome).exclude(id=materia_id).exists():
                return JsonResponse({'success': False, 'message': 'Outra matéria-prima já possui este nome.'})
            
            materia.nome = nome
            materia.descricao = descricao
            materia.unidade_medida = unidade_medida
            materia.preco_unitario = float(preco_unitario)
            materia.quantidade_estoque = float(quantidade_estoque) if quantidade_estoque else 0
            materia.estoque_minimo = float(estoque_minimo) if estoque_minimo else 0
            materia.estoque_maximo = float(estoque_maximo) if estoque_maximo else 0
            materia.fornecedor_principal_id = fornecedor_id if fornecedor_id else None
            materia.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Matéria-prima "{nome}" atualizada com sucesso!'
            })
            
        except ValueError:
            return JsonResponse({'success': False, 'message': 'Valores inválidos fornecidos.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao atualizar matéria-prima: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

@login_required
def excluir_materia_prima(request, materia_id):
    if request.method == 'POST':
        try:
            materia = get_object_or_404(MateriaPrima, id=materia_id)
            nome = materia.nome
            materia.delete()
            return JsonResponse({
                'success': True,
                'message': f'Matéria-prima "{nome}" excluída com sucesso!'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao excluir matéria-prima: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

# Views para Categorias
@login_required
def categorias(request):
    categorias = Categoria.objects.all().order_by('tipo', 'nome')
    
    context = {
        'categorias': categorias,
    }
    
    return render(request, 'core/categorias.html', context)

@login_required
def adicionar_categoria(request):
    if request.method == 'POST':
        nome = request.POST.get('nome')
        tipo = request.POST.get('tipo')
        descricao = request.POST.get('descricao', '')
        
        try:
            if not nome or not tipo:
                return JsonResponse({'success': False, 'message': 'Nome e tipo são obrigatórios.'})
            
            if Categoria.objects.filter(nome=nome).exists():
                return JsonResponse({'success': False, 'message': 'Categoria com este nome já existe.'})
            
            categoria = Categoria.objects.create(
                nome=nome,
                tipo=tipo,
                descricao=descricao
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Categoria "{nome}" adicionada com sucesso!',
                'categoria_id': categoria.id
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao adicionar categoria: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Método não permitido.'})

# Views para Receitas/BOM
@login_required
def receitas(request):
    receitas = Receita.objects.all().select_related('produto').prefetch_related('itens__materia_prima')
    produtos = Produto.objects.all()
    
    context = {
        'receitas': receitas,
        'produtos': produtos,
    }
    
    return render(request, 'core/receitas.html', context)

@login_required
def detalhes_receita(request, receita_id):
    receita = get_object_or_404(Receita, id=receita_id)
    itens = receita.itens.all().select_related('materia_prima')
    
    context = {
        'receita': receita,
        'itens': itens,
        'custo_total': receita.calcular_custo_total(),
    }
    
    return render(request, 'core/detalhes_receita.html', context)

# Views para Ordens de Produção
@login_required
def ordens_producao(request):
    ordens = OrdemProducao.objects.all().select_related('produto', 'receita', 'responsavel')
    produtos = Produto.objects.all()
    
    context = {
        'ordens': ordens,
        'produtos': produtos,
    }
    
    return render(request, 'core/ordens_producao.html', context)

@login_required
def exportar_orcamento_pdf(request, orcamento_id):
    """Exporta orçamento para PDF"""
    orcamento = get_object_or_404(Orcamento, id=orcamento_id)
    
    # Criar buffer de memória
    buffer = BytesIO()
    
    # Criar documento PDF
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    story = []
    
    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1  # Centralizado
    )
    
    # Título
    story.append(Paragraph(f"Orçamento {orcamento.numero}", title_style))
    story.append(Spacer(1, 20))
    
    # Informações do cliente
    cliente_info = f"""
    <b>Cliente:</b> {orcamento.cliente.nome}<br/>
    <b>Email:</b> {orcamento.cliente.email}<br/>
    <b>Telefone:</b> {orcamento.cliente.telefone}<br/>
    <b>Data:</b> {orcamento.data_criacao.strftime('%d/%m/%Y')}<br/>
    <b>Validade:</b> {orcamento.data_validade.strftime('%d/%m/%Y')}
    """
    story.append(Paragraph(cliente_info, styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Tabela de itens
    data = [['Produto', 'Quantidade', 'Preço Unit.', 'Subtotal']]
    
    for item in orcamento.itens.all():
        data.append([
            item.produto.nome,
            str(item.quantidade),
            f"R$ {item.preco_unitario:.2f}".replace('.', ','),
            f"R$ {item.subtotal:.2f}".replace('.', ',')
        ])
    
    # Adicionar totais
    data.append(['', '', 'Subtotal:', f"R$ {orcamento.subtotal:.2f}".replace('.', ',')])
    if orcamento.desconto_valor > 0:
        data.append(['', '', 'Desconto:', f"R$ {orcamento.desconto_valor:.2f}".replace('.', ',')])
    data.append(['', '', 'Total:', f"R$ {orcamento.valor_total:.2f}".replace('.', ',')])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(table)
    
    # Observações
    if orcamento.observacoes:
        story.append(Spacer(1, 20))
        story.append(Paragraph(f"<b>Observações:</b><br/>{orcamento.observacoes}", styles['Normal']))
    
    # Construir PDF
    doc.build(story)
    
    # Retornar resposta
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="orcamento_{orcamento.numero}.pdf"'
    
    return response

@login_required
def exportar_orcamento_excel(request, orcamento_id):
    """Exporta orçamento para Excel"""
    orcamento = get_object_or_404(Orcamento, id=orcamento_id)
    
    # Criar workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"Orçamento {orcamento.numero}"
    
    # Estilos
    header_font = Font(bold=True, size=14)
    bold_font = Font(bold=True)
    center_alignment = Alignment(horizontal='center')
    
    # Título
    ws['A1'] = f"Orçamento {orcamento.numero}"
    ws['A1'].font = header_font
    ws['A1'].alignment = center_alignment
    ws.merge_cells('A1:D1')
    
    # Informações do cliente
    row = 3
    ws[f'A{row}'] = 'Cliente:'
    ws[f'A{row}'].font = bold_font
    ws[f'B{row}'] = orcamento.cliente.nome
    
    row += 1
    ws[f'A{row}'] = 'Email:'
    ws[f'A{row}'].font = bold_font
    ws[f'B{row}'] = orcamento.cliente.email
    
    row += 1
    ws[f'A{row}'] = 'Telefone:'
    ws[f'A{row}'].font = bold_font
    ws[f'B{row}'] = orcamento.cliente.telefone
    
    row += 1
    ws[f'A{row}'] = 'Data:'
    ws[f'A{row}'].font = bold_font
    ws[f'B{row}'] = orcamento.data_criacao.strftime('%d/%m/%Y')
    
    row += 1
    ws[f'A{row}'] = 'Validade:'
    ws[f'A{row}'].font = bold_font
    ws[f'B{row}'] = orcamento.data_validade.strftime('%d/%m/%Y')
    
    # Cabeçalho da tabela
    row += 3
    headers = ['Produto', 'Quantidade', 'Preço Unit.', 'Subtotal']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = bold_font
        cell.alignment = center_alignment
    
    # Itens
    for item in orcamento.itens.all():
        row += 1
        ws.cell(row=row, column=1, value=item.produto.nome)
        ws.cell(row=row, column=2, value=item.quantidade)
        ws.cell(row=row, column=3, value=float(item.preco_unitario))
        ws.cell(row=row, column=4, value=float(item.subtotal))
    
    # Totais
    row += 2
    ws.cell(row=row, column=3, value='Subtotal:').font = bold_font
    ws.cell(row=row, column=4, value=float(orcamento.subtotal))
    
    if orcamento.desconto_valor > 0:
        row += 1
        ws.cell(row=row, column=3, value='Desconto:').font = bold_font
        ws.cell(row=row, column=4, value=float(orcamento.desconto_valor))
    
    row += 1
    ws.cell(row=row, column=3, value='Total:').font = bold_font
    ws.cell(row=row, column=4, value=float(orcamento.valor_total))
    
    # Observações
    if orcamento.observacoes:
        row += 3
        ws.cell(row=row, column=1, value='Observações:').font = bold_font
        row += 1
        ws.cell(row=row, column=1, value=orcamento.observacoes)
    
    # Ajustar largura das colunas
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Salvar em buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    # Retornar resposta
    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="orcamento_{orcamento.numero}.xlsx"'
    
    return response

@login_required
def configuracao_fiscal(request):
    """View para gerenciar configurações fiscais"""
    configuracoes = ConfiguracaoFiscal.objects.all().order_by('-ativa', '-criado_em')
    
    if request.method == 'POST':
        form = ConfiguracaoFiscalForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Configuração fiscal salva com sucesso!')
            return redirect('configuracao_fiscal')
        else:
            messages.error(request, 'Erro ao salvar configuração fiscal. Verifique os dados.')
    else:
        form = ConfiguracaoFiscalForm()
    
    return render(request, 'core/configuracao_fiscal.html', {
        'form': form,
        'configuracoes': configuracoes
    })

@login_required
def editar_configuracao_fiscal(request, config_id):
    """View para editar configuração fiscal"""
    config = get_object_or_404(ConfiguracaoFiscal, id=config_id)
    
    if request.method == 'POST':
        form = ConfiguracaoFiscalForm(request.POST, request.FILES, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, 'Configuração fiscal atualizada com sucesso!')
            return redirect('configuracao_fiscal')
        else:
            messages.error(request, 'Erro ao atualizar configuração fiscal. Verifique os dados.')
    else:
        form = ConfiguracaoFiscalForm(instance=config)
    
    return render(request, 'core/editar_configuracao_fiscal.html', {
        'form': form,
        'config': config
    })

@login_required
def excluir_configuracao_fiscal(request, config_id):
    """View para excluir configuração fiscal"""
    if request.method == 'POST':
        try:
            config = ConfiguracaoFiscal.objects.get(id=config_id)
            
            # Verificar se há notas fiscais vinculadas
            if NotaFiscal.objects.filter(empresa=config.empresa).exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Não é possível excluir esta configuração pois existem notas fiscais vinculadas.'
                })
            
            config.delete()
            return JsonResponse({
                'success': True,
                'message': 'Configuração fiscal excluída com sucesso!'
            })
            
        except ConfiguracaoFiscal.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Configuração fiscal não encontrada.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao excluir configuração fiscal: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def sincronizar_notas_fiscais(request):
    """View para sincronizar notas fiscais existentes da API"""
    if request.method == 'POST':
        try:
            # Obter parâmetros opcionais
            data_inicio = request.POST.get('data_inicio')
            data_fim = request.POST.get('data_fim')
            
            # Importar e executar sincronização
            from .services import NFEService
            nfe_service = NFEService()
            
            resultado = nfe_service.sincronizar_notas_existentes(
                data_inicio=data_inicio,
                data_fim=data_fim
            )
            
            if resultado['sucesso']:
                message = f"Sincronização concluída! "
                message += f"Importadas: {resultado['notas_importadas']}, "
                message += f"Atualizadas: {resultado['notas_atualizadas']}, "
                message += f"Total processadas: {resultado['total_processadas']}"
                
                if resultado['erros']:
                    message += f"\n\nErros encontrados: {len(resultado['erros'])}"
                
                return JsonResponse({
                    'success': True,
                    'message': message,
                    'dados': resultado
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': f'Erro na sincronização: {resultado["erro"]}'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao sincronizar notas fiscais: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def ativar_configuracao_fiscal(request, config_id):
    """View para ativar/desativar configuração fiscal"""
    if request.method == 'POST':
        try:
            config = ConfiguracaoFiscal.objects.get(id=config_id)
            
            # Desativar todas as outras configurações
            ConfiguracaoFiscal.objects.filter(ativa=True).update(ativa=False)
            
            # Ativar a configuração selecionada
            config.ativa = True
            config.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Configuração fiscal ativada com sucesso! Ambiente: {config.get_api_ambiente_display()}'
            })
            
        except ConfiguracaoFiscal.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Configuração fiscal não encontrada.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao ativar configuração fiscal: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def testar_configuracao_fiscal(request, config_id):
    """View para testar configuração fiscal"""
    if request.method == 'POST':
        try:
            config = ConfiguracaoFiscal.objects.get(id=config_id)
            
            # Usar dados do formulário se fornecidos, senão usar da configuração
            api_token = request.POST.get('api_token', config.api_token)
            api_ambiente = request.POST.get('api_ambiente', config.api_ambiente)
            
            # Criar configuração temporária para teste
            temp_config = ConfiguracaoFiscal(
                api_token=api_token,
                api_ambiente=api_ambiente
            )
            
            from .services import NFEService
            service = NFEService(temp_config)
            resultado = service.testar_conexao()
            
            if resultado['sucesso']:
                return JsonResponse({
                    'success': True,
                    'message': f'Conexão testada com sucesso! {resultado["mensagem"]}'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': f'Erro na conexão: {resultado["mensagem"]}'
                })
                
        except ConfiguracaoFiscal.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Configuração fiscal não encontrada.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao testar configuração: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def notas_fiscais(request):
    """View para listar notas fiscais"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Count
    
    # Filtros
    status_filter = request.GET.get('status')
    ambiente_filter = request.GET.get('ambiente')
    data_inicio = request.GET.get('data_inicio')
    data_fim = request.GET.get('data_fim')
    
    # Query base
    notas = NotaFiscal.objects.select_related('orcamento__cliente', 'empresa').order_by('-criado_em')
    
    # Aplicar filtros
    if status_filter:
        notas = notas.filter(status=status_filter)
    
    if ambiente_filter:
        notas = notas.filter(ambiente=ambiente_filter)
    
    if data_inicio:
        notas = notas.filter(data_emissao__gte=data_inicio)
    
    if data_fim:
        notas = notas.filter(data_emissao__lte=data_fim)
    
    # Estatísticas
    stats = {
        'total': NotaFiscal.objects.count(),
        'emitidas': NotaFiscal.objects.filter(status='emitida').count(),
        'canceladas': NotaFiscal.objects.filter(status='cancelada').count(),
        'erros': NotaFiscal.objects.filter(status='erro').count(),
    }
    
    # Paginação
    paginator = Paginator(notas, 12)  # 12 notas por página
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'core/notas_fiscais.html', {
        'notas_fiscais': page_obj,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'stats': stats
    })

@login_required
def detalhes_nota_fiscal(request, nota_id):
    """View para visualizar detalhes da nota fiscal"""
    if request.method == 'GET':
        try:
            nota = NotaFiscal.objects.select_related(
                'orcamento__cliente', 
                'empresa'
            ).prefetch_related('itens').get(id=nota_id)
            
            # Renderizar template de detalhes
            html_content = render(request, 'core/detalhes_nota_fiscal_modal.html', {
                'nota': nota
            }).content.decode('utf-8')
            
            return JsonResponse({
                'success': True,
                'html': html_content
            })
            
        except NotaFiscal.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Nota fiscal não encontrada.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao carregar detalhes: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def cancelar_nota_fiscal(request, nota_id):
    """View para cancelar nota fiscal"""
    if request.method == 'POST':
        try:
            nota = NotaFiscal.objects.get(id=nota_id)
            motivo = request.POST.get('motivo', '').strip()
            
            if not motivo:
                return JsonResponse({
                    'success': False,
                    'message': 'Motivo do cancelamento é obrigatório.'
                })
            
            if nota.status != 'emitida':
                return JsonResponse({
                    'success': False,
                    'message': 'Apenas notas fiscais emitidas podem ser canceladas.'
                })
            
            # Cancelar via API
            from .services import NFEService
            # Buscar configuração fiscal ativa
            from .models import ConfiguracaoFiscal
            config_fiscal = ConfiguracaoFiscal.objects.filter(ativa=True).first()
            if not config_fiscal:
                return JsonResponse({
                    'success': False,
                    'message': 'Nenhuma configuração fiscal ativa encontrada.'
                })
            
            service = NFEService(config_fiscal)
            resultado = service.cancelar_nfe(nota.chave_acesso, motivo)
            
            if resultado['sucesso']:
                nota.status = 'cancelada'
                nota.mensagem_erro = f'Cancelada: {motivo}'
                nota.save()
                
                # Log da operação
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota,
                    operacao='cancelamento',
                    status='sucesso',
                    mensagem=f'NF-e cancelada com sucesso. Motivo: {motivo}'
                )
                
                return JsonResponse({
                    'success': True,
                    'message': 'Nota fiscal cancelada com sucesso!'
                })
            else:
                # Log do erro
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota,
                    operacao='cancelamento',
                    status='erro',
                    mensagem=f'Erro ao cancelar: {resultado["mensagem"]}'
                )
                
                return JsonResponse({
                    'success': False,
                    'message': f'Erro ao cancelar nota fiscal: {resultado["mensagem"]}'
                })
                
        except NotaFiscal.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Nota fiscal não encontrada.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao cancelar nota fiscal: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def reemitir_nota_fiscal(request, nota_id):
    """View para reemitir nota fiscal com erro"""
    if request.method == 'POST':
        try:
            nota = NotaFiscal.objects.get(id=nota_id)
            
            if nota.status != 'erro':
                return JsonResponse({
                    'success': False,
                    'message': 'Apenas notas fiscais com erro podem ser reemitidas.'
                })
            
            # Tentar reemitir
            from .services import NFEService
            from .models import ConfiguracaoFiscal
            config_fiscal = ConfiguracaoFiscal.objects.filter(ativa=True).first()
            if not config_fiscal:
                return JsonResponse({
                    'success': False,
                    'message': 'Nenhuma configuração fiscal ativa encontrada.'
                })
            
            service = NFEService(config_fiscal)
            
            # Recriar dados da NF-e
            dados_nfe = service.criar_dados_nfe(nota.orcamento)
            
            # Emitir novamente
            if nota.configuracao.api_ambiente == 'sandbox':
                resultado = service.simular_emissao_sandbox(dados_nfe)
            else:
                resultado = service.emitir_nfe(dados_nfe)
            
            if resultado['sucesso']:
                # Atualizar dados da nota
                nota.status = 'emitida'
                nota.chave_acesso = resultado.get('chave_acesso')
                nota.numero = resultado.get('numero')
                nota.serie = resultado.get('serie')
                nota.mensagem_erro = None
                
                # Salvar arquivos se disponíveis
                if 'xml_content' in resultado:
                    nota.salvar_xml(resultado['xml_content'])
                if 'pdf_content' in resultado:
                    nota.salvar_pdf(resultado['pdf_content'])
                
                nota.save()
                
                # Log da operação
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota,
                    operacao='reemissao',
                    status='sucesso',
                    mensagem='NF-e reemitida com sucesso'
                )
                
                return JsonResponse({
                    'success': True,
                    'message': 'Nota fiscal reemitida com sucesso!'
                })
            else:
                # Atualizar mensagem de erro
                nota.mensagem_erro = resultado['mensagem']
                nota.save()
                
                # Log do erro
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota,
                    operacao='reemissao',
                    status='erro',
                    mensagem=f'Erro na reemissão: {resultado["mensagem"]}'
                )
                
                return JsonResponse({
                    'success': False,
                    'message': f'Erro ao reemitir nota fiscal: {resultado["mensagem"]}'
                })
                
        except NotaFiscal.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Nota fiscal não encontrada.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao reemitir nota fiscal: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })

@login_required
def testar_configuracao_fiscal(request, config_id):
    """View para testar configuração fiscal"""
    if request.method == 'POST':
        try:
            config = get_object_or_404(ConfiguracaoFiscal, id=config_id)
            
            # Importar e testar o serviço
            from .services import NFEService
            nfe_service = NFEService()
            
            # Fazer um teste básico de conectividade
            resultado = nfe_service.testar_conexao(config)
            
            if resultado['sucesso']:
                return JsonResponse({
                    'success': True,
                    'message': 'Configuração testada com sucesso! Conexão com a API estabelecida.'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': f'Erro no teste: {resultado["erro"]}'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao testar configuração: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido.'
    })
