import logging

from fastapi import APIRouter, Body, HTTPException, Depends
from app.componentes.arquivei import NotasArquivei
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.schemas.sql_runner import SQLRunResponse
from app.schemas.sql_scrits import consultar_nfe_periodo, consultar_nfse_periodo
from app.db.session import get_db_my

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/notas", tags=["arquivei"])

@router.get('/notas_periodo')
def get_notas_periodo(payload: dict):
    get_notas = NotasArquivei()
    notas = get_notas.get_dados(
        data_ini=payload['data_ini'],
        data_fim=payload['data_fim'],
    )
    
    if notas['status'] == "OK":
        return notas['data']
    else:
        return notas['message']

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
