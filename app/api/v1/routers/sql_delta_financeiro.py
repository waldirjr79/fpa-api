import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db_sql_server
from app.schemas.sql_runner import  SQLRunResponse
from app.schemas.sql_scrits import consulta_lancamento_nota_financeiro_sge

router = APIRouter(prefix="/v1/sql", tags=["FINANCEIRO_SGE"])

@router.post("/sge_nota_financeiro", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db_sql_server)):
    def _run_sync():
        sql = consulta_lancamento_nota_financeiro_sge(
            cnpj=payload.get('cnpj', {}),
            numero_nota=payload.get('numero_nota', {})
        )
        stmt = text(sql)
        res = db.execute(stmt)
        rows = [dict(r) for r in res.mappings().all()]
        return rows
    
    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        print(e)
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)