from .models import Empresa, PerfilUsuario

def empresa_context(request):
    """
    Context processor para disponibilizar informações da empresa e perfil do usuário
    em todos os templates.
    """
    context = {
        'empresa': None,
        'perfil_usuario': None,
    }
    
    # Buscar informações da empresa
    try:
        empresa = Empresa.objects.get(id=1)
        context['empresa'] = empresa
    except Empresa.DoesNotExist:
        # Criar empresa padrão se não existir
        empresa = Empresa.objects.create(
            id=1,
            nome="Sua Empresa",
            cnpj="00.000.000/0000-00"
        )
        context['empresa'] = empresa
    
    # Buscar perfil do usuário se estiver autenticado
    if request.user.is_authenticated:
        try:
            perfil_usuario = PerfilUsuario.objects.get(usuario=request.user)
            context['perfil_usuario'] = perfil_usuario
        except PerfilUsuario.DoesNotExist:
            # Criar perfil padrão se não existir
            perfil_usuario = PerfilUsuario.objects.create(
                usuario=request.user,
                cargo='funcionario'
            )
            context['perfil_usuario'] = perfil_usuario
    
    return context