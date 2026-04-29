from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Any
import httpx
import os
import logging
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/alltech", tags=["API ALLTECH"])

URL_TOKEN = "http://apiv1.multiportal.com.br:9870/seguranca/logon"
URL_BUSCAR_VEICULOS = "http://apiv1.multiportal.com.br:9870/veiculos"
URL_ACUMULADO_VEICULO = "http://apiv1.multiportal.com.br:9870/acumulados/"


class TokenResponse(BaseModel):
    status: str
    token: str | None = None
    mensagem: str | None = None

class ApiResponse(BaseModel):
    status: str
    object: Any 
    mensagem: str

class AlltechAuthPayload(BaseModel):
    username: str
    password: str
    appid: int
    expiration: int = Field(default=1800, ge=1)

class AlltechAPI:
    def __init__(self) -> None:
        self.user = os.getenv("USER_API_ALLTECH")
        self.password = os.getenv("PWD_API_ALLTECH")
        self.appid = os.getenv("APPID_ALLTECH")

        self._validate_settings()

    def _validate_settings(self) -> None:
        missing = []

        if not self.user:
            missing.append("USER_API_ALLTECH")
        if not self.password:
            missing.append("PWD_API_ALLTECH")
        if not self.appid:
            missing.append("APPID_ALLTECH")

        if missing:
            raise RuntimeError(
                f"Variáveis de ambiente ausentes: {', '.join(missing)}"
            )

    def _build_auth_payload(self) -> AlltechAuthPayload:
        return AlltechAuthPayload(
            username=self.user,
            password=self.password,
            appid=self.appid,
            expiration=1800
        )

    async def get_token(self) -> TokenResponse:
        payload = self._build_auth_payload()

        headers = {
            "Content-Type": "application/json"
        }

        timeout = httpx.Timeout(60.0, connect=10.0)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    url=URL_TOKEN,
                    headers=headers,
                    json=payload.model_dump()
                )

            response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            logger.exception("Erro HTTP ao buscar token Alltech")
            raise HTTPException(
                status_code=exc.response.status_code,
                detail={
                    "status": "ERRO",
                    "mensagem": "Erro retornado pela API Alltech",
                    "resposta_api": exc.response.text
                }
            )

        except httpx.RequestError as exc:
            logger.exception("Erro de conexão ao buscar token Alltech")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "status": "ERRO",
                    "mensagem": f"Falha de comunicação com a API Alltech: {str(exc)}"
                }
            )

        try:
            data = response.json()
        except Exception:
            logger.exception("Resposta inválida da API Alltech")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "A API Alltech retornou uma resposta não JSON"
                }
            )

        api_object = data.get("object") or {}
        token = api_object.get("token")

        if not token:
            logger.warning("Token não encontrado na resposta da API Alltech")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "Token não encontrado na resposta da API Alltech",
                    "resposta_api": data
                }
            )

        return TokenResponse(
            status="OK",
            token=token,
            mensagem="Token obtido com sucesso"
        )
        
    async def get_acumulado_veiculo(self, token: str, veiculoid: str, mesano: str):
        headers = {
            "Content-Type": "application/json",
            "token": token
        }
        
        payload = {
            'veiculoid': veiculoid,
            'mesAno': mesano
        }

        timeout = httpx.Timeout(90.0, connect=10.0)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    url=URL_ACUMULADO_VEICULO,
                    headers=headers,
                    json=payload
                )

            response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            logger.exception("Erro HTTP ao buscar token Alltech")
            raise HTTPException(
                status_code=exc.response.status_code,
                detail={
                    "status": "ERRO",
                    "mensagem": "Erro retornado pela API Alltech",
                    "resposta_api": exc.response.text
                }
            )

        except httpx.RequestError as exc:
            logger.exception("Erro de conexão ao buscar token Alltech")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "status": "ERRO",
                    "mensagem": f"Falha de comunicação com a API Alltech: {str(exc)}"
                }
            )

        try:
            data = response.json()
        except Exception:
            logger.exception("Resposta inválida da API Alltech")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "A API Alltech retornou uma resposta não JSON"
                }
            )

        object = data.get("object") or {}

        if not object:
            logger.warning("Token não encontrado na resposta da API Alltech")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "Token não encontrado na resposta da API Alltech",
                    "resposta_api": data
                }
            )

        return ApiResponse(
            status="OK",
            object=object,
            mensagem="lista de veiculos obtido com sucesso"
        )
        
    async def get_veiculos(self, token: str):
        
        headers = {
            "Content-Type": "application/json",
            "token": token
        }

        timeout = httpx.Timeout(60.0, connect=10.0)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    url=URL_BUSCAR_VEICULOS,
                    headers=headers,
                )

            response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            logger.exception("Erro HTTP ao buscar token Alltech")
            raise HTTPException(
                status_code=exc.response.status_code,
                detail={
                    "status": "ERRO",
                    "mensagem": "Erro retornado pela API Alltech",
                    "resposta_api": exc.response.text
                }
            )

        except httpx.RequestError as exc:
            logger.exception("Erro de conexão ao buscar token Alltech")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "status": "ERRO",
                    "mensagem": f"Falha de comunicação com a API Alltech: {str(exc)}"
                }
            )

        try:
            data = response.json()
        except Exception:
            logger.exception("Resposta inválida da API Alltech")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "A API Alltech retornou uma resposta não JSON"
                }
            )

        object = data.get("object") or {}

        if not object:
            logger.warning("Token não encontrado na resposta da API Alltech")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "Token não encontrado na resposta da API Alltech",
                    "resposta_api": data
                }
            )

        return ApiResponse(
            status="OK",
            object=object,
            mensagem="lista de veiculos obtido com sucesso"
        )
        
@router.post("/token", response_model=TokenResponse)
async def get_token():
    try:
        api = AlltechAPI()
        return await api.get_token()
    except RuntimeError as exc:
        logger.exception("Erro de configuração da aplicação")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "ERRO",
                "mensagem": str(exc)
            }
        )

@router.post("/veiculos", response_model=ApiResponse)
async def get_veiculos(payload: dict):
    if not payload.get('token'):
        raise HTTPException(
            status_code=400,
            detail={
                "status": "ERRO",
                "mensagem": "token vazio ou não enviado"
            }
        )
    try:
        api = AlltechAPI()
        return  await api.get_veiculos(token=payload.get('token'))
    except RuntimeError as exc:
        logger.exception("Erro de conficuração da aplicação")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "ERRO",
                "mensagem": str(exc)
            }
        )

@router.post("/acumulado_veiculo", response_model=ApiResponse)
async def get_veiculos(payload: dict):
    if not payload.get('token'):
        raise HTTPException(
            status_code=400,
            detail={
                "status": "ERRO",
                "mensagem": "token vazio ou não enviado"
            }
        )
    try:
        api = AlltechAPI()
        return  await api.get_acumulado_veiculo(
            token=payload.get('token'),
            veiculoid=payload.get('veiculoid'),
            mesano=payload.get('mesano')
        )
    except RuntimeError as exc:
        logger.exception("Erro de conficuração da aplicação")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "ERRO",
                "mensagem": str(exc)
            }
        )
        