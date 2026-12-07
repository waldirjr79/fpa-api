import httpx
import time
from urllib.parse import urlparse, parse_qs
import os
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

class NotasArquivei:
    """
    Class para criar comunicação api do arquivei para pegar as notas
    NFE e NFSE
    """
    
    def __init__(self):

        self.X_API_ID       = "8412d049be133c007c5f82f7d0a3efe8c65d265e"#os.getenv("X_API_ID")#"8412d049be133c007c5f82f7d0a3efe8c65d265e"
        self.X_API_KEY      = "a3d93c7f7b77cb5c4151c074d758a767e9d21bdf"#os.getenv("X_API_KEY")#"a3d93c7f7b77cb5c4151c074d758a767e9d21bdf"
        self.url_principal  = "https://api.arquivei.com.br/v1/nfe/received"
        self.urls_nfse      = "https://api.arquivei.com.br/v1/nfse/received" 
        self.url_events     = "https://api.arquivei.com.br/v1/events/nfe"
        self.url_pdf_nfse   = "https://api.arquivei.com.br/v1/nfse/danfse"
        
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
        
    def get_events(self, event_types: list[int] | None = None, limit: int = 5, cursor: int = 0):
        
        if event_types is None:
            event_types = [110111]
        
        headers = {
            "X-API-ID": self.X_API_ID,
            "X-API-KEY": self.X_API_KEY,
            "Content-Type": "application/json"
        }
        
        params = []
        for event_type in event_types:
            params.append(("type[]", str(event_type)))
        params += [
            ("limit", str(limit)),
            ("cursor", str(cursor))
        ]
        
        with httpx.Client(timeout=60) as session:
            response = session.get(
                self.url_events,
                headers=headers,
                params=params
            )
            
        response.raise_for_status()
        
        resultado = response.json()
        
        eventos = []
        
        for evento in resultado.get("data", []):
            eventos.append({
                "access_key": evento.get("access_key"),
                "type": evento.get("type"),
                "xml": evento.get("xml")  
            })
    
        page = resultado.get("page") or {}

        return {
            "events": eventos,
            "count": resultado.get("count", len(eventos)),
            "next_cursor": self._extract_cursor(page.get("next")),
            "previous_cursor": self._extract_cursor(page.get("previous"))
        }
        
    def get_nfse_raw(
        self,
        data_ini: str,
        data_fim: str,
        limit: int = 5,
        cursor: str | int = 0,
        *,
        id_nfse: str | None = None,
        xml_format: str | None = None,
    ):
        """Consulta NFS-e e retorna a resposta bruta da Qive."""
        headers = {
            "X-API-ID": self.X_API_ID,
            "X-API-KEY": self.X_API_KEY,
            "Accept": "application/json",
        }

        params = {
            "created_at[from]": data_ini,
            "created_at[to]": data_fim,
            "limit": limit,
            "cursor": cursor,
        }

        if id_nfse:
            params["id[]"] = id_nfse

        if xml_format:
            params["xml_format"] = xml_format

        with httpx.Client(timeout=60) as session:
            response = session.get(
                self.urls_nfse,
                headers=headers,
                params=params,
            )
            
            query_qive = response.request.url.params

            print(
                "[Qive nfse_raw] "
                f"id[]={query_qive.get_list('id[]')} "
                f"xml_format={query_qive.get('xml_format')!r} "
                f"status={response.status_code}",
                flush=True,
            )
            
            
            response.raise_for_status()
            return response.json()
            
    def _extract_cursor(self, url: str | None):
        if not url:
            return None

        query = parse_qs(urlparse(url).query)

        return query.get("cursor", [None])[0]
    
    def pdf_nfse(self, id_nfse):
        "Busca o pdf da NFSE e retona base664"
        
        headers = {
            "X-API-ID": self.X_API_ID,
            "X-API-KEY": self.X_API_KEY,
            "Accept": "application/json",
        }
        
        with httpx.Client(timeout=60) as session:
            try:
                response = session.get(
                    self.url_pdf_nfse,
                    headers=headers,
                    params={"id": id_nfse}
                )
                
                response.raise_for_status()
                
                
                if response.content:
                    return response.content
                    
                else:
                    return {
                        "status": "ERRO",
                        "message": "Retorno sem PDF"
                    }
                
            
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
                print(f"Ocorreu erro inesperado: {exc}")
                return {
                    "status": "ERRO",
                    "message": exc
                }


    
if __name__ == "__main__":

    arquivei = NotasArquivei()

    resultado = arquivei.pdf_nfse("274f4280309eb9942d82aa2f61af5e74fb22573c")
    print(resultado)