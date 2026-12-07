import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db, get_db_my
from app.schemas.sql_runner import  SQLRunResponse
from app.schemas.sql_scrits import (
    sql_dre_resultado, 
    sql_plano_contas,
    sql_balanco_cts,
    sql_dre_resultado_cmv,
    sql_plano_contas_resultado,
    consulta_estrutura_dre,
    consulta_estrutura_dre_linhas,
    consulta_calculo_irpj_filiais
)

router = APIRouter(prefix="/v1/sql", tags=["DRE"])

@router.post("/dre", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        
        if payload.get('tipo') == 'DRE':
            sql = sql_dre_resultado(
                pool=payload.get('pool', {}),
                plano=payload.get('plano', {}),
                empresa=payload.get('empresa', {}),
                exercicio=payload.get('exercicio', {}),
                dt_ini=payload.get('periodo', {}).get('dt_ini', {}),
                dt_fim=payload.get('periodo', {}).get('dt_fim', {})
            )
        elif payload.get('tipo') == "CTA":
            sql = sql_plano_contas(plano=payload.get('plano', {}))
        
        stmt = text(sql)
        #params = dict(payload['params'])
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)

@router.post("/bl_cts", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        
        if payload.get('tipo') == 'DRE':
            sql = sql_balanco_cts(
                pool=payload.get('pool', {}),
                plano=payload.get('plano', {}),
                empresa=payload.get('empresa', {}),
                exercicio=payload.get('exercicio', {}),
                dt_ini=payload.get('periodo', {}).get('dt_ini', {}),
                dt_fim=payload.get('periodo', {}).get('dt_fim', {})
            )
        elif payload.get('tipo') == "CTA":
            sql = sql_plano_contas(plano=payload.get('plano', {}))
        
        stmt = text(sql)
        #params = dict(payload['params'])
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)

@router.post("/cmv", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        
        sql = sql_dre_resultado_cmv(
            pool=payload.get('pool', {}),
            plano=payload.get('plano', {}),
            empresa=payload.get('empresa', {}),
            exercicio=payload.get('exercicio', {}),
            dt_ini=payload.get('periodo', {}).get('dt_ini', {}),
            dt_fim=payload.get('periodo', {}).get('dt_fim', {})
        )

        stmt = text(sql)
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)

@router.post("/plano_cts_resultado", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():

        sql = sql_plano_contas_resultado(plano=payload.get('plano', {}))
        
        stmt = text(sql)

        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)

@router.post("/estrutura_dre", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db_my)):

    def _run_sync():
        
        sql = consulta_estrutura_dre(id_=payload.get('id_', 1))
        
        stmt = text(sql)

        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)

@router.post("/estrutura_dre_linhas", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db_my)):
    def _run_sync():

        sql = consulta_estrutura_dre_linhas(id_=payload.get('id_', 1))
        
        stmt = text(sql)

        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)


@router.post("/calculo_irpj", response_description=SQLRunResponse)
async def calculo_irpj(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        sql = consulta_calculo_irpj_filiais(
            pool = payload.get('pool', {})
        )