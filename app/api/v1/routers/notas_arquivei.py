import logging

from fastapi import APIRouter, Body, HTTPException, Depends, Query
from app.componentes.arquivei import NotasArquivei
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.schemas.sql_runner import SQLRunResponse
from app.schemas.sql_scrits import consultar_nfe_periodo, consultar_nfse_periodo, consultar_notas_afiliados_shopee
from app.db.session import get_db_my

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/notas", tags=["arquivei"])

GET_NOTAS = NotasArquivei()

@router.get('/notas_periodo')
def get_notas_periodo(payload: dict):
    notas = GET_NOTAS.get_dados(
        data_ini=payload['data_ini'],
        data_fim=payload['data_fim'],
    )
    
    if notas['status'] == "OK":
        return notas['data']
    else:
        return notas['message']
    
@router.get('/nf_eventos')
def get_notas_periodo(
    event_types: list[int] = Query(default=[110111]),
    limit: int = 5,
    cursor: int | str = 0
):
    return GET_NOTAS.get_events(
        event_types=event_types,
        limit=limit,
        cursor=cursor
    )

@router.get("/nfse_raw")
def get_nfse_raw(
    data_ini: str,
    data_fim: str,
    limit: int = Query(default=5, ge=1, le=50),
    cursor: str = "0",
    id_nfse: str | None = None,
    xml_format: str | None = None,
):
    """
    Consulta NFS-e diretamente na Arquivei/Qive.

    Endpoint temporário/investigativo para analisar
    a estrutura real das NFS-e e identificar como
    cancelamentos são representados.
    """

    return GET_NOTAS.get_nfse_raw(
        data_ini=data_ini,
        data_fim=data_fim,
        limit=limit,
        cursor=cursor,
        id_nfse=id_nfse,
        xml_format=xml_format,
    )
    
@router.post("/pdf_nfse")
def pdf_nfse(payload: dict):
    "Rertorno do pdf da nota pelo id do arquivei"
    return GET_NOTAS.pdf_nfse(payload['id_nfse'])

@router.get("/notasse_periodo")
def get_notas_periodo(payload: dict = Body(...)):
    get_notas = NotasArquivei()

    notas = get_notas.buscar_nfse_qive_por_emissao(
        data_ini=payload["data_ini"],
        data_fim=payload["data_fim"],
    )

    if notas.get("status") == "OK":
        return notas.get("data", [])

    raise HTTPException(
        status_code=502,
        detail={
            "origem": "QIVE_NFSE",
            "message": notas.get("message"),
            "status_code": notas.get("status_code"),
            "debug": notas.get("debug"),
        },
    )

@router.get("/nfe_db",  response_model=SQLRunResponse)
def get_notas_nfe_db(payload: dict, db: Session = Depends(get_db_my)):
    try:
        sql = consultar_nfe_periodo(payload['data_ini'], payload['data_fim'])
        stmt = text(sql)
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]

        return SQLRunResponse(rowcount=len(rows), rows=rows)    
    
    except KeyError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Campo obrigatório ausente no payload: {str(e)}"
        ) from e

    except SQLAlchemyError as e:
        logger.exception("Erro SQL no endpoint /veiculos_db")
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao executar SQL: {type(e).__name__} - {str(e)}"
        ) from e

    except Exception as e:
        logger.exception("Erro inesperado no endpoint /veiculos_db")
        raise HTTPException(
            status_code=500,
            detail=f"Erro inesperado: {type(e).__name__} - {str(e)}"
        ) from e

@router.get("/nfse_db",  response_model=SQLRunResponse)
def get_notas_nfe_db(payload: dict, db: Session = Depends(get_db_my)):
    try:
        sql = consultar_nfse_periodo(payload['data_ini'], payload['data_fim'])
        stmt = text(sql)
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]

        return SQLRunResponse(rowcount=len(rows), rows=rows)    
    
    except KeyError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Campo obrigatório ausente no payload: {str(e)}"
        ) from e

    except SQLAlchemyError as e:
        logger.exception("Erro SQL no endpoint /nfse_db")
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao executar SQL: {type(e).__name__} - {str(e)}"
        ) from e

    except Exception as e:
        logger.exception("Erro inesperado no endpoint /nfse_db")
        raise HTTPException(
            status_code=500,
            detail=f"Erro inesperado: {type(e).__name__} - {str(e)}"
        ) from e

@router.post("/nfse_afiliados_shopee", response_model=SQLRunResponse)
def get_notas_afiliados_shopee(payload: dict, db: Session = Depends(get_db_my)):
    try:
        sql = consultar_notas_afiliados_shopee(
            payload['data_consulta'], 
            payload['cod_servicos'], 
            payload['cnpj_excluidos']
        )
        stmt = text(sql)
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]

        return SQLRunResponse(rowcount=len(rows), rows=rows)    
    
    except KeyError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Campo obrigatório ausente no payload: {str(e)}"
        ) from e

    except SQLAlchemyError as e:
        logger.exception("Erro SQL no endpoint /nfse_afiliados_shopee")
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao executar SQL: {type(e).__name__} - {str(e)}"
        ) from e

    except Exception as e:
        logger.exception("Erro inesperado no endpoint /nfse_afiliados_shopee")
        raise HTTPException(
            status_code=500,
            detail=f"Erro inesperado: {type(e).__name__} - {str(e)}"
        ) from e
 

