import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from pydantic import BaseModel, Field

from app.db.session import get_db
from app.schemas.sql_runner import  SQLRunResponse
from app.schemas.sql_scrits import consulta_lancamento_nota_financeiro_totvs, consulta_lancamento_nota_financeiro_totvs_lote

router = APIRouter(prefix="/v1/sql", tags=["FINANCEIRO_TOTVS"])

class NotaMODAItem(BaseModel):
    cnpj: str
    numero_nota: int
    
class NotaMODALoteRequest(BaseModel):
    notas: list[NotaMODAItem] = Field(min_length=1)


@router.post(
    "/sge_nota_financeiro_lote",
    response_model=SQLRunResponse
)
def dados_sge_nota_financeiro_lote(
    payload: NotaMODALoteRequest,
    db: Session = Depends(get_db)
):
    try:
        notas = [
            {
                "cnpj": nota.cnpj,
                "numero_nota": nota.numero_nota
            }
            for nota in payload.notas
        ]

        # SQL Server possui limite de parâmetros.
        # Fazemos lotes de 500 notas.
        TAMANHO_LOTE = 500

        rows = []

        for inicio in range(0, len(notas), TAMANHO_LOTE):

            lote = notas[inicio:inicio + TAMANHO_LOTE]

            sql, params = consulta_lancamento_nota_financeiro_totvs_lote(
                lote
            )

            result = db.execute(
                text(sql),
                params
            )

            rows.extend(
                dict(row)
                for row in result.mappings().all()
            )

        return SQLRunResponse(
            rowcount=len(rows),
            rows=rows
        )

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e)
        ) from e

    except Exception as e:
        print(
            f"Erro consulta MODA lote: "
            f"{type(e).__name__}: {e}"
        )

        raise HTTPException(
            status_code=400,
            detail=f"Falha ao executar SQL: {type(e).__name__}"
        ) from e


@router.post("/totvs_nota_financeiro", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        sql = consulta_lancamento_nota_financeiro_totvs(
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

@router.post("/totvs_nota_financeiro_lote", response_model=SQLRunResponse)
async def dados_dre(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        notas = payload.get("notas", [])
        sql = consulta_lancamento_nota_financeiro_totvs_lote(
            notas=notas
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