import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import get_db_my
from app.schemas.sql_runner import SQLRunResponse
from app.schemas.sql_scrits import (
    sql_db_frota_get_veiculos,
    sql_db_frota_get_telemetria_veiculo,
    sql_telemtria_top_5,
    sql_telemetria_periodo
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/sql", tags=["FROTA DB"])

@router.post("/veiculos_db", response_model=SQLRunResponse)
def get_veiculos_db(payload: dict, db: Session = Depends(get_db_my)):
    try:
        sql = sql_db_frota_get_veiculos(
            payload["veiculo"],
            campo=payload["campo"]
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

@router.post("/veiculo_telemetria", response_model=SQLRunResponse)
def get_veiculo_telemetria(payload: dict, db: Session = Depends(get_db_my)):
    try:
        sql = sql_db_frota_get_telemetria_veiculo(
            payload["id_veiculo"],
            payload["mes"],
            payload["ano"]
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
        logger.exception("Erro SQL no endpoint /veiculo_telemetria")
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao executar SQL: {type(e).__name__} - {str(e)}"
        ) from e

    except Exception as e:
        logger.exception("Erro inesperado no endpoint /veiculo_telemetria")
        raise HTTPException(
            status_code=500,
            detail=f"Erro inesperado: {type(e).__name__} - {str(e)}"
        ) from e
             
@router.post("/estatistica_telemetria", response_model=SQLRunResponse)
def get_veiculo_telemetria(payload: dict, db: Session = Depends(get_db_my)):
    ###Passar data inicial e data final para consulta###
    ###Tipo TOP 5 maiores, DOWN 5 menores###
    try:
        sql = sql_telemtria_top_5(
            tipo=payload["tipo"],
            data_ini=payload["dt_ini"],
            data_fim=payload["dt_fim"]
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
        logger.exception("Erro SQL no endpoint /veiculo_telemetria")
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao executar SQL: {type(e).__name__} - {str(e)}"
        ) from e

    except Exception as e:
        logger.exception("Erro inesperado no endpoint /veiculo_telemetria")
        raise HTTPException(
            status_code=500,
            detail=f"Erro inesperado: {type(e).__name__} - {str(e)}"
        ) from e
              
@router.post("/telemetria_periodo", response_model=SQLRunResponse)
def get_veiculo_telemetria(payload: dict, db: Session = Depends(get_db_my)):

    try:
        sql = sql_telemetria_periodo(
            placa=payload["placa"],
            dt_ini=payload["dt_ini"],
            dt_fim=payload["dt_fim"]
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
        logger.exception("Erro SQL no endpoint /telemetria_periodo")
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao executar SQL: {type(e).__name__} - {str(e)}"
        ) from e

    except Exception as e:
        logger.exception("Erro inesperado no endpoint /telemetria_periodo")
        raise HTTPException(
            status_code=500,
            detail=f"Erro inesperado: {type(e).__name__} - {str(e)}"
        ) from e
        
             