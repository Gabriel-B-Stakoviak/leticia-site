from django.db import migrations, models

def fix_duplicate_codigo_interno(apps, schema_editor):
    Produto = apps.get_model('core', 'Produto')
    
    # Encontrar produtos e gerar códigos únicos
    produtos = Produto.objects.all()
    
    for produto in produtos:
        # Gerar código único baseado no ID
        produto.codigo_interno = f"PROD{produto.id:04d}"
        produto.save()

def reverse_fix_codigo_interno(apps, schema_editor):
    # Não há necessidade de reverter esta operação
    pass

class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_perfilusuario_comprovante_residencia_and_more'),
    ]

    operations = [
        # Primeiro adicionar o campo codigo_interno sem unique
        migrations.AddField(
            model_name='produto',
            name='codigo_interno',
            field=models.CharField(max_length=50, null=True, blank=True),
        ),
        # Executar a função para corrigir códigos duplicados
        migrations.RunPython(fix_duplicate_codigo_interno, reverse_fix_codigo_interno),
        # Agora tornar o campo unique
        migrations.AlterField(
            model_name='produto',
            name='codigo_interno',
            field=models.CharField(max_length=50, unique=True),
        ),
    ]