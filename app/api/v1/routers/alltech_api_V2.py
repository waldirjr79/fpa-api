from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Any
import httpx
import os
import logging
import asyncio
import time
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/alltech/v2", tags=["API ALLTECH V2"])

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

class VeiculoAcumuladoRequest(BaseModel):
    veiculoid: str
    mesano: str


class AlltechAPI:
    def __init__(self) -> None:
        self.user = os.getenv("USER_API_ALLTECH")
        self.password = os.getenv("PWD_API_ALLTECH")
        self.appid = os.getenv("APPID_ALLTECH")

        self._validate_settings()

        self._token: str | None = None
        self._token_created_at: float = 0.0
        self._token_lock = asyncio.Lock()
        self._token_ttl_seconds = 1800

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
            username=str(self.user),
            password=str(self.password),
            appid=int(self.appid),
            expiration=self._token_ttl_seconds,
        )

    def _token_is_valid(self) -> bool:
        if not self._token:
            return False

        elapsed = time.time() - self._token_created_at
        return elapsed < self._token_ttl_seconds

    def _is_token_expired_response(self, data: dict | None) -> bool:
        if not isinstance(data, dict):
            return False

        status_value = str(data.get("status", "")).strip().upper()
        response_message = str(data.get("responseMessage", "")).strip().lower()
        mensagem = str(data.get("mensagem", "")).strip().lower()

        textos = f"{response_message} {mensagem}"

        return (
            status_value == "NAOPERMITIDO"
            and "token expirado" in textos
        )

    async def _request_new_token(self) -> str:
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
                    "mensagem": "Erro retornado pela API Alltech ao buscar token",
                    "resposta_api": exc.response.text
                }
            ) from exc

        except httpx.RequestError as exc:
            logger.exception("Erro de conexão ao buscar token Alltech")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "status": "ERRO",
                    "mensagem": f"Falha de comunicação com a API Alltech: {str(exc)}"
                }
            ) from exc

        try:
            data = response.json()
        except Exception as exc:
            logger.exception("Resposta inválida da API Alltech ao buscar token")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "A API Alltech retornou uma resposta não JSON ao buscar token"
                }
            ) from exc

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

        self._token = token
        self._token_created_at = time.time()

        logger.info("Novo token Alltech obtido com sucesso")
        return token

    async def get_valid_token(self, force_refresh: bool = False) -> str:
        if not force_refresh and self._token_is_valid():
            return self._token  # type: ignore[return-value]

        async with self._token_lock:
            if not force_refresh and self._token_is_valid():
                return self._token  # type: ignore[return-value]

            if force_refresh:
                self._token = None
                self._token_created_at = 0.0

            return await self._request_new_token()

    async def _post_with_auto_token(
        self,
        url: str,
        payload: dict | None = None,
        timeout_seconds: float = 60.0
    ) -> dict:
        timeout = httpx.Timeout(timeout_seconds, connect=10.0)

        async def do_request(token: str) -> httpx.Response:
            headers = {
                "Content-Type": "application/json",
                "token": token
            }

            async with httpx.AsyncClient(timeout=timeout) as client:
                if payload is None:
                    return await client.post(url=url, headers=headers)
                return await client.post(url=url, headers=headers, json=payload)

        try:
            token = await self.get_valid_token()
            response = await do_request(token)

            try:
                data = response.json()
            except Exception:
                data = None

            # Caso a Alltech informe token expirado no corpo da resposta
            if self._is_token_expired_response(data):
                logger.warning("Alltech informou token expirado. Renovando token e repetindo requisição.")
                token = await self.get_valid_token(force_refresh=True)
                response = await do_request(token)

                try:
                    data = response.json()
                except Exception:
                    data = None

            response.raise_for_status()

            try:
                final_data = data if data is not None else response.json()
            except Exception as exc:
                logger.exception("Resposta inválida da API Alltech")
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail={
                        "status": "ERRO",
                        "mensagem": "A API Alltech retornou uma resposta não JSON"
                    }
                ) from exc

            if self._is_token_expired_response(final_data):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail={
                        "status": "ERRO",
                        "mensagem": "A API Alltech informou token expirado mesmo após renovação",
                        "resposta_api": final_data
                    }
                )

            return final_data

        except httpx.HTTPStatusError as exc:
            logger.exception("Erro HTTP ao consumir endpoint Alltech")
            raise HTTPException(
                status_code=exc.response.status_code,
                detail={
                    "status": "ERRO",
                    "mensagem": "Erro retornado pela API Alltech",
                    "resposta_api": exc.response.text
                }
            ) from exc

        except httpx.RequestError as exc:
            logger.exception("Erro de conexão ao consumir endpoint Alltech")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "status": "ERRO",
                    "mensagem": f"Falha de comunicação com a API Alltech: {str(exc)}"
                }
            ) from exc

        except HTTPException:
            raise

        except Exception as exc:
            logger.exception("Erro interno ao consumir endpoint Alltech")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "status": "ERRO",
                    "mensagem": f"Erro interno no controle de token: {str(exc)}"
                }
            ) from exc

    async def get_token_info(self) -> TokenResponse:
        token = await self.get_valid_token()
        return TokenResponse(
            status="OK",
            token=token,
            mensagem="Token obtido com sucesso"
        )

    async def get_veiculos(self) -> ApiResponse:
        data = await self._post_with_auto_token(
            url=URL_BUSCAR_VEICULOS,
            payload=None,
            timeout_seconds=60.0
        )

        if "object" not in data:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "Campo 'object' não encontrado na resposta da API Alltech",
                    "resposta_api": data
                }
            )

        return ApiResponse(
            status="OK",
            object=data.get("object"),
            mensagem="Lista de veículos obtida com sucesso"
        )

    async def get_acumulado_veiculo(self, veiculoid: str, mesano: str) -> ApiResponse:
        payload = {
            "veiculoid": veiculoid,
            "mesAno": mesano
        }

        data = await self._post_with_auto_token(
            url=URL_ACUMULADO_VEICULO,
            payload=payload,
            timeout_seconds=90.0
        )

        if "object" not in data:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "status": "ERRO",
                    "mensagem": "Campo 'object' não encontrado na resposta da API Alltech",
                    "resposta_api": data
                }
            )

        return ApiResponse(
            status="OK",
            object=data.get("object"),
            mensagem="Acumulado do veículo obtido com sucesso"
        )

# instância única do serviço no módulo
alltech_api = AlltechAPI()


@router.get("/token", response_model=TokenResponse)
async def get_token():
    try:
        return await alltech_api.get_token_info()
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
async def get_veiculos():
    try:
        return await alltech_api.get_veiculos()
    except RuntimeError as exc:
        logger.exception("Erro de configuração da aplicação")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "ERRO",
                "mensagem": str(exc)
            }
        )


@router.post("/acumulado_veiculo", response_model=ApiResponse)
async def get_acumulado_veiculo(payload: VeiculoAcumuladoRequest):
    #print("payload", payload)
    try:
        return await alltech_api.get_acumulado_veiculo(
            veiculoid=payload.veiculoid,
            mesano=payload.mesano
        )
    except RuntimeError as exc:
        logger.exception("Erro de configuração da aplicação")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "ERRO",
                "mensagem": str(exc)
            }
        )