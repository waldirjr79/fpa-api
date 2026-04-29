# app/api/v1/routers/sql_runner.py
import re
import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db, get_db_my
from app.schemas.sql_runner import SQLRunRequest, SQLRunResponse

router = APIRouter(prefix="/v1/sql", tags=["SQL"])

_BANNED_TOKENS = re.compile(
    r"""
    (;)|(--|/\*)|            # multi-statement / comments
    \b(insert|update|delete|merge|drop|alter|truncate|create|grant|revoke)\b |
    \b(begin|declare|execute|call)\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

def _guard_sql(sql: str) -> None:
    s = sql.strip()

    # Só SELECT/CTE
    low = s.lower()
    if not (low.startswith("select") or low.startswith("with")):
        raise HTTPException(status_code=400, detail="Permitido somente SELECT ou WITH (CTE).")

    # Bloqueios de segurança
    if _BANNED_TOKENS.search(s):
        raise HTTPException(status_code=400, detail="SQL contém tokens/comandos não permitidos.")

    # Evita queries absurdamente longas
    if len(s) > 200_000:
        raise HTTPException(status_code=413, detail="SQL muito grande.")

@router.post("/run", response_model=SQLRunResponse)
async def run_sql(payload: SQLRunRequest, db: Session = Depends(get_db)):
    _guard_sql(payload.sql)

    def _run_sync():
        # Aplica timeout no driver (oracledb) via SQLAlchemy execution_options
        # e limita linhas no Oracle (12c+): FETCH FIRST
        limited_sql = f"""
        SELECT * FROM (
            {payload.sql}
        )
        FETCH FIRST :_limit ROWS ONLY
        """

        stmt = text(limited_sql).execution_options(timeout=payload.timeout_s)
        params = dict(payload.params)
        params["_limit"] = 10000000000000#payload.limit

        res = db.execute(stmt, params)
        rows = [dict(r) for r in res.mappings().all()]
        return rows

    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        # Você pode logar e retornar mensagem “limpa”
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)

@router.post("/run_mysql", response_model=SQLRunResponse)
async def run_sql(payload: SQLRunRequest, db: Session = Depends(get_db_my)):
    _guard_sql(payload.sql)

    def _run_sync():
        limited_sql = f"""
        SELECT * FROM (
            {payload.sql}
        ) as subq
        LIMIT :_limit
        """

        stmt = text(limited_sql).execution_options(timeout=payload.timeout_s)
        params = dict(payload.params)
        params["_limit"] = 10000000000000#payload.limit

        res = db.execute(stmt, params)
        rows = [dict(r) for r in res.mappings().all()]
        return rows

    try:
        rows = await anyio.to_thread.run_sync(_run_sync)
    except Exception as e:
        # Você pode logar e retornar mensagem “limpa”
        raise HTTPException(status_code=400, detail=f"Falha ao executar SQL: {type(e).__name__}") from e

    return SQLRunResponse(rowcount=len(rows), rows=rows)