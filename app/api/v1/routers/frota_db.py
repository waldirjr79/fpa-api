import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db_my
from app.schemas.sql_runner import  SQLRunResponse
from app.schemas.sql_scrits import sql_db_frota_get_veiculos

router = APIRouter(prefix="/v1/sql", tags=["FROTA DB"])

@router.post("/veiculos_db", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db_my)):
    def _run_sync():
        
        sql = sql_db_frota_get_veiculos(payload['veiculo'], campo=payload['campo'])
        
        stmt = text(sql)
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)