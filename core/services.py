import requests
import json
import logging
from datetime import datetime
from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from .models import NotaFiscal, ItemNotaFiscal, LogNotaFiscal, ConfiguracaoFiscal

logger = logging.getLogger(__name__)

class NFEService:
    """
    Serviço para integração com API de NF-e
    Utilizando Focus NFe como provedor padrão
    """
    
    def __init__(self, config_fiscal=None):
        self.config_fiscal = config_fiscal
        self.base_url = self._get_base_url()
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Token {self._get_api_token()}'
        }
    
    def _get_base_url(self):
        """Retorna a URL base da API baseada no ambiente"""
        if self.config_fiscal and self.config_fiscal.api_ambiente == 'producao':
            return 'https://api.focusnfe.com.br/v2/nfe'
        return 'https://homologacao.focusnfe.com.br/v2/nfe'
    
    def _get_api_token(self):
        """Retorna o token da API"""
        if self.config_fiscal and self.config_fiscal.api_token:
            return self.config_fiscal.api_token
        # Token de teste para sandbox
        return 'SUA_CHAVE_DE_TESTE_AQUI'
    
    def criar_nfe_dados(self, orcamento):
        """Cria os dados da NF-e no formato da API"""
        try:
            # Buscar configuração fiscal
            config_fiscal = ConfiguracaoFiscal.objects.filter(
                empresa=orcamento.cliente.empresa if hasattr(orcamento.cliente, 'empresa') else None,
                ativa=True
            ).first()
            
            if not config_fiscal:
                raise Exception("Configuração fiscal não encontrada")
            
            # Dados do emitente (empresa)
            emitente = {
                "cnpj": ''.join(filter(str.isdigit, config_fiscal.empresa.cnpj)),
                "inscricao_estadual": config_fiscal.inscricao_estadual,
                "nome": config_fiscal.empresa.nome,
                "endereco": {
                    "logradouro": "Rua Exemplo",  # Extrair do endereço da empresa
                    "numero": "123",
                    "bairro": "Centro",
                    "municipio": "São Paulo",
                    "uf": "SP",
                    "cep": "01000000"
                },
                "regime_tributario": config_fiscal.regime_tributario
            }
            
            # Dados do destinatário (cliente)
            destinatario = {
                "nome": orcamento.cliente.nome,
                "endereco": {
                    "logradouro": "Rua Cliente",  # Extrair do endereço do cliente
                    "numero": "456",
                    "bairro": "Centro",
                    "municipio": "São Paulo",
                    "uf": "SP",
                    "cep": "01000000"
                }
            }
            
            # Verificar se é CPF ou CNPJ
            cpf_cnpj = ''.join(filter(str.isdigit, orcamento.cliente.cpf_cnpj))
            if len(cpf_cnpj) == 11:
                destinatario["cpf"] = cpf_cnpj
            else:
                destinatario["cnpj"] = cpf_cnpj
                destinatario["inscricao_estadual"] = "ISENTO"
            
            # Itens da nota
            itens = []
            for i, item_orcamento in enumerate(orcamento.itens.all(), 1):
                item_nfe = {
                    "numero_item": i,
                    "codigo_produto": item_orcamento.produto.codigo_interno or str(item_orcamento.produto.id),
                    "descricao": item_orcamento.produto.nome,
                    "cfop": "5102",  # Venda de mercadoria adquirida ou recebida de terceiros
                    "unidade_comercial": "UN",
                    "quantidade_comercial": float(item_orcamento.quantidade),
                    "valor_unitario_comercial": float(item_orcamento.preco_unitario),
                    "valor_bruto": float(item_orcamento.subtotal),
                    "unidade_tributavel": "UN",
                    "quantidade_tributavel": float(item_orcamento.quantidade),
                    "valor_unitario_tributavel": float(item_orcamento.preco_unitario),
                    "origem": 0,  # Nacional
                    "ncm": "12345678",  # Código NCM do produto
                    "incluir_no_total": True,
                    "imposto": {
                        "icms": {
                            "situacao_tributaria": "102",  # Tributada sem cobrança do ICMS
                            "aliquota": 0
                        },
                        "pis": {
                            "situacao_tributaria": "07",  # Operação isenta da contribuição
                            "aliquota": 0
                        },
                        "cofins": {
                            "situacao_tributaria": "07",  # Operação isenta da contribuição
                            "aliquota": 0
                        }
                    }
                }
                itens.append(item_nfe)
            
            # Dados da NF-e
            nfe_data = {
                "natureza_operacao": "Venda",
                "serie": config_fiscal.serie_nfe,
                "numero": config_fiscal.get_proximo_numero(),
                "data_emissao": datetime.now().strftime("%Y-%m-%dT%H:%M:%S-03:00"),
                "tipo_documento": 1,  # NF-e
                "finalidade_emissao": 1,  # Normal
                "consumidor_final": 1,  # Consumidor final
                "presenca_comprador": 9,  # Operação não presencial
                "emitente": emitente,
                "destinatario": destinatario,
                "itens": itens,
                "forma_pagamento": [
                    {
                        "forma_pagamento": "15",  # Boleto bancário
                        "valor_pagamento": float(orcamento.valor_total)
                    }
                ]
            }
            
            return nfe_data
            
        except Exception as e:
            logger.error(f"Erro ao criar dados da NF-e: {str(e)}")
            raise
    
    def emitir_nfe(self, orcamento):
        """Emite uma NF-e para o orçamento aprovado"""
        try:
            # Verificar se já existe nota fiscal para este orçamento
            if hasattr(orcamento, 'nota_fiscal'):
                return orcamento.nota_fiscal
            
            # Buscar configuração fiscal
            config_fiscal = ConfiguracaoFiscal.objects.filter(ativa=True).first()
            if not config_fiscal:
                raise Exception("Configuração fiscal não encontrada")
            
            # Criar registro da nota fiscal
            nota_fiscal = NotaFiscal.objects.create(
                orcamento=orcamento,
                empresa=config_fiscal.empresa,
                cliente=orcamento.cliente,
                numero=str(config_fiscal.get_proximo_numero()),
                serie=config_fiscal.serie_nfe,
                valor_total=orcamento.valor_total,
                ambiente=config_fiscal.api_ambiente,
                status='processando'
            )
            
            # Gerar chave de acesso
            nota_fiscal.gerar_chave_acesso()
            nota_fiscal.save()
            
            # Criar itens da nota fiscal
            for item_orcamento in orcamento.itens.all():
                ItemNotaFiscal.objects.create(
                    nota_fiscal=nota_fiscal,
                    produto=item_orcamento.produto,
                    codigo=item_orcamento.produto.codigo_interno or str(item_orcamento.produto.id),
                    descricao=item_orcamento.produto.nome,
                    quantidade=item_orcamento.quantidade,
                    valor_unitario=item_orcamento.preco_unitario,
                    valor_total=item_orcamento.subtotal,
                    aliquota_icms=config_fiscal.aliquota_icms_padrao,
                    aliquota_pis=config_fiscal.aliquota_pis_padrao,
                    aliquota_cofins=config_fiscal.aliquota_cofins_padrao
                )
            
            # Log de criação
            LogNotaFiscal.objects.create(
                nota_fiscal=nota_fiscal,
                acao='criacao',
                descricao='Nota fiscal criada automaticamente após aprovação do orçamento'
            )
            
            # Se estiver em modo sandbox, simular sucesso
            if config_fiscal.api_ambiente == 'sandbox':
                return self._simular_emissao_sandbox(nota_fiscal)
            
            # Preparar dados para API
            nfe_data = self.criar_nfe_dados(orcamento)
            
            # Enviar para API
            response = requests.post(
                f"{self.base_url}",
                headers=self.headers,
                json=nfe_data,
                timeout=30
            )
            
            nota_fiscal.tentativas_envio += 1
            
            if response.status_code == 200:
                response_data = response.json()
                
                # Atualizar nota fiscal com dados da resposta
                nota_fiscal.protocolo_autorizacao = response_data.get('protocolo')
                nota_fiscal.status = 'autorizada'
                nota_fiscal.data_autorizacao = timezone.now()
                nota_fiscal.log_processamento = json.dumps(response_data, indent=2)
                
                # Salvar XML e PDF se disponíveis
                if 'xml' in response_data:
                    xml_content = ContentFile(response_data['xml'].encode('utf-8'))
                    nota_fiscal.xml_nfe.save(f'nfe_{nota_fiscal.numero}.xml', xml_content)
                
                if 'pdf' in response_data:
                    import base64
                    pdf_content = ContentFile(base64.b64decode(response_data['pdf']))
                    nota_fiscal.pdf_danfe.save(f'danfe_{nota_fiscal.numero}.pdf', pdf_content)
                
                nota_fiscal.save()
                
                # Log de sucesso
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota_fiscal,
                    acao='autorizacao',
                    descricao='Nota fiscal autorizada com sucesso',
                    detalhes_tecnicos=json.dumps(response_data)
                )
                
                return nota_fiscal
            
            else:
                # Erro na API
                error_data = response.json() if response.content else {'erro': 'Resposta vazia'}
                nota_fiscal.status = 'erro'
                nota_fiscal.log_processamento = json.dumps(error_data, indent=2)
                nota_fiscal.save()
                
                # Log de erro
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota_fiscal,
                    acao='erro',
                    descricao=f'Erro na emissão: {response.status_code}',
                    detalhes_tecnicos=json.dumps(error_data)
                )
                
                raise Exception(f"Erro na API: {error_data}")
        
        except Exception as e:
            logger.error(f"Erro ao emitir NF-e: {str(e)}")
            
            if 'nota_fiscal' in locals():
                nota_fiscal.status = 'erro'
                nota_fiscal.log_processamento = str(e)
                nota_fiscal.save()
                
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota_fiscal,
                    acao='erro',
                    descricao=f'Erro na emissão: {str(e)}'
                )
            
            raise
    
    def _simular_emissao_sandbox(self, nota_fiscal):
        """Simula a emissão de NF-e em ambiente sandbox"""
        import time
        import random
        
        # Simular processamento
        time.sleep(2)
        
        # Simular sucesso (90% de chance)
        if random.random() < 0.9:
            nota_fiscal.status = 'autorizada'
            nota_fiscal.protocolo_autorizacao = f'135{random.randint(100000000000, 999999999999)}'
            nota_fiscal.data_autorizacao = timezone.now()
            nota_fiscal.log_processamento = json.dumps({
                'status': 'autorizada',
                'protocolo': nota_fiscal.protocolo_autorizacao,
                'data_autorizacao': nota_fiscal.data_autorizacao.isoformat(),
                'ambiente': 'sandbox'
            }, indent=2)
            
            # Criar XML simulado
            xml_simulado = f'''<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe">
  <NFe>
    <infNFe Id="NFe{nota_fiscal.chave_acesso}">
      <ide>
        <cUF>35</cUF>
        <cNF>{random.randint(10000000, 99999999)}</cNF>
        <natOp>Venda</natOp>
        <mod>55</mod>
        <serie>{nota_fiscal.serie}</serie>
        <nNF>{nota_fiscal.numero}</nNF>
        <dhEmi>{timezone.now().isoformat()}</dhEmi>
        <tpNF>1</tpNF>
        <idDest>1</idDest>
        <cMunFG>3550308</cMunFG>
        <tpImp>1</tpImp>
        <tpEmis>1</tpEmis>
        <cDV>{nota_fiscal.chave_acesso[-1]}</cDV>
        <tpAmb>2</tpAmb>
        <finNFe>1</finNFe>
        <indFinal>1</indFinal>
        <indPres>9</indPres>
      </ide>
    </infNFe>
  </NFe>
  <protNFe>
    <infProt>
      <tpAmb>2</tpAmb>
      <verAplic>SP_NFE_PL_008i2</verAplic>
      <chNFe>{nota_fiscal.chave_acesso}</chNFe>
      <dhRecbto>{timezone.now().isoformat()}</dhRecbto>
      <nProt>{nota_fiscal.protocolo_autorizacao}</nProt>
      <digVal>SIMULADO</digVal>
      <cStat>100</cStat>
      <xMotivo>Autorizado o uso da NF-e</xMotivo>
    </infProt>
  </protNFe>
</nfeProc>'''
            
            xml_content = ContentFile(xml_simulado.encode('utf-8'))
            nota_fiscal.xml_nfe.save(f'nfe_{nota_fiscal.numero}_sandbox.xml', xml_content)
            
            LogNotaFiscal.objects.create(
                nota_fiscal=nota_fiscal,
                acao='autorizacao',
                descricao='Nota fiscal autorizada com sucesso (SANDBOX)',
                detalhes_tecnicos='Emissão simulada em ambiente de homologação'
            )
        else:
            # Simular erro
            nota_fiscal.status = 'rejeitada'
            nota_fiscal.log_processamento = json.dumps({
                'status': 'rejeitada',
                'codigo_erro': '999',
                'mensagem': 'Erro simulado para teste (SANDBOX)',
                'ambiente': 'sandbox'
            }, indent=2)
            
            LogNotaFiscal.objects.create(
                nota_fiscal=nota_fiscal,
                acao='erro',
                descricao='Erro simulado para teste (SANDBOX)',
                detalhes_tecnicos='Rejeição simulada em ambiente de homologação'
            )
        
        nota_fiscal.save()
        return nota_fiscal
    
    def cancelar_nfe(self, nota_fiscal, justificativa):
        """Cancela uma NF-e autorizada"""
        try:
            if not nota_fiscal.pode_cancelar:
                raise Exception("Nota fiscal não pode ser cancelada")
            
            if self.config_fiscal.api_ambiente == 'sandbox':
                # Simular cancelamento em sandbox
                nota_fiscal.status = 'cancelada'
                nota_fiscal.data_cancelamento = timezone.now()
                nota_fiscal.observacoes = f"Cancelada: {justificativa}"
                nota_fiscal.save()
                
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota_fiscal,
                    acao='cancelamento',
                    descricao=f'Nota fiscal cancelada (SANDBOX): {justificativa}'
                )
                
                return True
            
            # Cancelamento real via API
            cancel_data = {
                "justificativa": justificativa
            }
            
            response = requests.delete(
                f"{self.base_url}/{nota_fiscal.chave_acesso}",
                headers=self.headers,
                json=cancel_data,
                timeout=30
            )
            
            if response.status_code == 200:
                nota_fiscal.status = 'cancelada'
                nota_fiscal.data_cancelamento = timezone.now()
                nota_fiscal.observacoes = f"Cancelada: {justificativa}"
                nota_fiscal.save()
                
                LogNotaFiscal.objects.create(
                    nota_fiscal=nota_fiscal,
                    acao='cancelamento',
                    descricao=f'Nota fiscal cancelada: {justificativa}',
                    detalhes_tecnicos=response.text
                )
                
                return True
            else:
                raise Exception(f"Erro ao cancelar: {response.text}")
        
        except Exception as e:
            logger.error(f"Erro ao cancelar NF-e: {str(e)}")
            
            LogNotaFiscal.objects.create(
                nota_fiscal=nota_fiscal,
                acao='erro',
                descricao=f'Erro ao cancelar: {str(e)}'
            )
            
            raise
    
    def consultar_status_nfe(self, nota_fiscal):
        """Consulta o status atual de uma NF-e"""
        try:
            if self.config_fiscal.api_ambiente == 'sandbox':
                # Em sandbox, retornar status atual
                return {
                    'status': nota_fiscal.status,
                    'protocolo': nota_fiscal.protocolo_autorizacao,
                    'ambiente': 'sandbox'
                }
            
            response = requests.get(
                f"{self.base_url}/{nota_fiscal.chave_acesso}",
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"Erro na consulta: {response.text}")
        
        except Exception as e:
            logger.error(f"Erro ao consultar NF-e: {str(e)}")
            raise
    
    def testar_conexao(self, config_fiscal=None):
        """
        Testa a conexão com a API de NF-e
        """
        try:
            if not config_fiscal:
                config_fiscal = ConfiguracaoFiscal.objects.filter(ativa=True).first()
                if not config_fiscal:
                    return {
                        'sucesso': False,
                        'erro': 'Nenhuma configuração fiscal ativa encontrada'
                    }
            
            # Fazer uma requisição simples para testar a conectividade
            headers = {
                'Authorization': f'Basic {config_fiscal.api_token}',
                'Content-Type': 'application/json'
            }
            
            # Endpoint para consultar informações da empresa (teste básico)
            base_url = "https://api.focusnfe.com.br" if config_fiscal.api_ambiente == 'producao' else "https://homologacao.focusnfe.com.br"
            url = f"{base_url}/v2/empresas"
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                return {
                    'sucesso': True,
                    'mensagem': 'Conexão estabelecida com sucesso',
                    'ambiente': config_fiscal.get_api_ambiente_display()
                }
            else:
                return {
                    'sucesso': False,
                    'erro': f'Erro na API: {response.status_code} - {response.text}'
                }
                
        except requests.exceptions.Timeout:
            return {
                'sucesso': False,
                'erro': 'Timeout na conexão com a API'
            }
        except requests.exceptions.ConnectionError:
            return {
                'sucesso': False,
                'erro': 'Erro de conexão com a API. Verifique a URL e conectividade.'
            }
        except Exception as e:
            return {
                'sucesso': False,
                'erro': f'Erro inesperado: {str(e)}'
            }
    
    def sincronizar_notas_existentes(self, config_fiscal=None, data_inicio=None, data_fim=None):
        """
        Sincroniza notas fiscais já existentes na API Focus NFe
        """
        try:
            if not config_fiscal:
                config_fiscal = ConfiguracaoFiscal.objects.filter(ativa=True).first()
                if not config_fiscal:
                    return {
                        'sucesso': False,
                        'erro': 'Nenhuma configuração fiscal ativa encontrada'
                    }
            
            # Headers para autenticação
            headers = {
                'Authorization': f'Token {config_fiscal.api_token}',
                'Content-Type': 'application/json'
            }
            
            # URL base da API
            base_url = "https://api.focusnfe.com.br" if config_fiscal.api_ambiente == 'producao' else "https://homologacao.focusnfe.com.br"
            
            # Parâmetros de consulta
            params = {}
            if data_inicio:
                params['data_inicio'] = data_inicio
            if data_fim:
                params['data_fim'] = data_fim
            
            # Consultar notas fiscais na API
            url = f"{base_url}/v2/nfe"
            response = requests.get(url, headers=headers, params=params, timeout=30)
            
            if response.status_code != 200:
                return {
                    'sucesso': False,
                    'erro': f'Erro na API: {response.status_code} - {response.text}'
                }
            
            notas_api = response.json()
            notas_importadas = 0
            notas_atualizadas = 0
            erros = []
            
            for nota_data in notas_api:
                try:
                    chave_acesso = nota_data.get('chave_acesso')
                    if not chave_acesso:
                        continue
                    
                    # Verificar se a nota já existe
                    nota_existente = NotaFiscal.objects.filter(chave_acesso=chave_acesso).first()
                    
                    if nota_existente:
                        # Atualizar dados se necessário
                        if nota_existente.status != nota_data.get('status'):
                            nota_existente.status = nota_data.get('status', 'processando')
                            nota_existente.protocolo_autorizacao = nota_data.get('protocolo')
                            nota_existente.save()
                            notas_atualizadas += 1
                    else:
                        # Criar nova nota fiscal
                        nota_fiscal = NotaFiscal.objects.create(
                            empresa=config_fiscal.empresa,
                            numero=nota_data.get('numero', ''),
                            serie=nota_data.get('serie', config_fiscal.serie_nfe),
                            chave_acesso=chave_acesso,
                            status=nota_data.get('status', 'processando'),
                            protocolo_autorizacao=nota_data.get('protocolo'),
                            valor_total=nota_data.get('valor_total', 0),
                            ambiente=config_fiscal.api_ambiente,
                            data_emissao=nota_data.get('data_emissao'),
                            log_processamento=json.dumps(nota_data, indent=2)
                        )
                        
                        # Baixar XML e PDF se disponíveis
                        self._baixar_arquivos_nota(nota_fiscal, nota_data, headers, base_url)
                        
                        notas_importadas += 1
                        
                        # Log da importação
                        LogNotaFiscal.objects.create(
                            nota_fiscal=nota_fiscal,
                            acao='importacao',
                            descricao='Nota fiscal importada da API Focus NFe',
                            detalhes_tecnicos=json.dumps(nota_data)
                        )
                        
                except Exception as e:
                    erros.append(f'Erro ao processar nota {chave_acesso}: {str(e)}')
                    continue
            
            return {
                'sucesso': True,
                'notas_importadas': notas_importadas,
                'notas_atualizadas': notas_atualizadas,
                'total_processadas': len(notas_api),
                'erros': erros
            }
            
        except Exception as e:
            logger.error(f"Erro ao sincronizar notas existentes: {str(e)}")
            return {
                'sucesso': False,
                'erro': f'Erro na sincronização: {str(e)}'
            }
    
    def _baixar_arquivos_nota(self, nota_fiscal, nota_data, headers, base_url):
        """
        Baixa XML e PDF da nota fiscal da API
        """
        try:
            chave_acesso = nota_fiscal.chave_acesso
            
            # Baixar XML
            xml_url = f"{base_url}/v2/nfe/{chave_acesso}/xml"
            xml_response = requests.get(xml_url, headers=headers, timeout=30)
            if xml_response.status_code == 200:
                xml_content = ContentFile(xml_response.content)
                nota_fiscal.xml_nfe.save(f'nfe_{nota_fiscal.numero}.xml', xml_content)
            
            # Baixar PDF
            pdf_url = f"{base_url}/v2/nfe/{chave_acesso}/pdf"
            pdf_response = requests.get(pdf_url, headers=headers, timeout=30)
            if pdf_response.status_code == 200:
                pdf_content = ContentFile(pdf_response.content)
                nota_fiscal.pdf_danfe.save(f'danfe_{nota_fiscal.numero}.pdf', pdf_content)
            
            nota_fiscal.save()
            
        except Exception as e:
            logger.error(f"Erro ao baixar arquivos da nota {nota_fiscal.chave_acesso}: {str(e)}")
            # Não falha a importação por causa dos arquivos