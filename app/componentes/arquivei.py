import httpx
import time


class NotasArquivei:
    """
    Class para criar comunicação api do arquivei para pegar as notas
    NFE e NFSE
    """
    
    def __init__(self):

        self.X_API_ID       = "8412d049be133c007c5f82f7d0a3efe8c65d265e"
        self.X_API_KEY      = "a3d93c7f7b77cb5c4151c074d758a767e9d21bdf"
        self.url_principal  = "https://api.arquivei.com.br/v1/nfe/received"
        self.urls_nfse      = "https://api.arquivei.com.br/v1/nfse/received" 
        
    def get_dados(self, data_ini, data_fim):
        """
        Busca todas as notas fiscais recebidas no período informado,
        percorrendo automaticamente a paginação da API do Arquivei.
        """
        url_atual = self.url_principal
        
        headers = {
            "X-API-ID": self.X_API_ID,
            "X-API-KEY": self.X_API_KEY,
            "Content-Type": "application/json"
        }
        
        payload = {
            "created_at[from]": data_ini,
            "created_at[to]": data_fim,
            "limit": 50
        }
        
        
        todas_notas = []
        
        with httpx.Client(timeout=60) as session:
            while url_atual:
                try:
                   
                    params_requisicao = payload if url_atual == self.url_principal else None
                    
                    response = session.get(
                        url_atual,
                        headers=headers,
                        params=params_requisicao                   
                    )
                    
                  
                    response.raise_for_status()
                    
                    data_raw = response.json()
                    notas_pagina = data_raw.get('data', [])
                    
                   
                    if not notas_pagina:
                        print("Nenhuma nota encontrada nesta página. Fim da paginação.")
                        break
                    
                    todas_notas.extend(notas_pagina)
                    print(f"Notas obtidas nesta página: {len(notas_pagina)}. Total acumulado: {len(todas_notas)}")
                    
                    prox_url = data_raw.get('page', {}).get('next')
                    
                
                    if prox_url == url_atual:
                        print("A API retornou a mesma URL de página. Fim da paginação por segurança.")
                        break
                    
                    url_atual = prox_url
                    
                 
                    time.sleep(0.5)
                    
                except httpx.HTTPStatusError as exc:
                    print(f"Erro de status da API: {exc.response.status_code}")
                    print(f"Detalhes do erro: {exc.response.text}")
                    return {
                        "status": "ERRO",
                        "message": exc.response.text
                    }
                    
                except httpx.RequestError as exc:
                    print(f"Erro de rede ou conexão ao tentar acessar {exc.request.url}")
                    return {
                        "status": "ERRO",
                        "message": exc.request.url
                    }
                    
                except Exception as exc:
                    print(f"Ocorreu um erro inesperado: {exc}")
                    return {
                        "status": "ERRO",
                        "message": exc
                            
                    }
                    
                
        return {
            "status": "OK",
            "data": todas_notas
        }
        
    def buscar_nfse_qive_por_emissao(self, data_ini, data_fim):
        url_atual = self.urls_nfse
        
        headers = {
            "X-API-ID": self.X_API_ID,
            "X-API-KEY": self.X_API_KEY,
            "Content-Type": "application/json"
        }
        
        payload = {
            "created_at[from]": data_ini,
            "created_at[to]": data_fim,
            "limit": 50
        }
        
        
        todas_notas = []
        
        with httpx.Client(timeout=60) as session:
            while url_atual:
                try:
                   
                    params_requisicao = payload if url_atual == self.urls_nfse else None
                    
                    response = session.get(
                        url_atual,
                        headers=headers,
                        params=params_requisicao                   
                    )
                    
                  
                    response.raise_for_status()
                    
                    data_raw = response.json()
                    notas_pagina = data_raw.get('data', [])
                    
                   
                    if not notas_pagina:
                        print("Nenhuma nota encontrada nesta página. Fim da paginação.")
                        break
                    
                    todas_notas.extend(notas_pagina)
                    print(f"Notas obtidas nesta página: {len(notas_pagina)}. Total acumulado: {len(todas_notas)}")
                    
                    prox_url = data_raw.get('page', {}).get('next')
                    
                
                    if prox_url == url_atual:
                        print("A API retornou a mesma URL de página. Fim da paginação por segurança.")
                        break
                    
                    url_atual = prox_url
                    
                 
                    time.sleep(0.5)
                    
                except httpx.HTTPStatusError as exc:
                    print(f"Erro de status da API: {exc.response.status_code}")
                    print(f"Detalhes do erro: {exc.response.text}")
                    return {
                        "status": "ERRO",
                        "message": exc.response.text
                    }
                    
                except httpx.RequestError as exc:
                    print(f"Erro de rede ou conexão ao tentar acessar {exc.request.url}")
                    return {
                        "status": "ERRO",
                        "message": exc.request.url
                    }
                    
                except Exception as exc:
                    print(f"Ocorreu um erro inesperado: {exc}")
                    return {
                        "status": "ERRO",
                        "message": exc
                            
                    }
                    
                
        return {
            "status": "OK",
            "data": todas_notas
        }