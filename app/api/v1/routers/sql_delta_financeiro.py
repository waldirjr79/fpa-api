import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from pydantic import BaseModel, Field

from app.db.session import get_db_sql_server
from app.schemas.sql_runner import  SQLRunResponse
from app.schemas.sql_scrits import (
    consulta_lancamento_nota_financeiro_sge_lote,
    consulta_lancamento_nota_financeiro_sge
)

router = APIRouter(prefix="/v1/sql", tags=["FINANCEIRO_SGE"])


class NotaSGEItem(BaseModel):
    cnpj: str
    numero_nota: int


class NotaSGELoteRequest(BaseModel):
    notas: list[NotaSGEItem] = Field(min_length=1)


@router.post(
    "/sge_nota_financeiro_lote",
    response_model=SQLRunResponse
)
def dados_sge_nota_financeiro_lote(
    payload: NotaSGELoteRequest,
    db: Session = Depends(
        get_db_sql_server
    )
):
    try:

        # ====================================================
        # ORDEM GLOBAL
        # ====================================================

        notas = [
            {
                "ordem": indice,
                "cnpj": nota.cnpj,
                "numero_nota": nota.numero_nota,
            }
            for indice, nota
            in enumerate(payload.notas)
        ]

        # 500 notas × 3 parâmetros = 1500 parâmetros.
        TAMANHO_LOTE = 500

        rows = []

        for inicio in range(
            0,
            len(notas),
            TAMANHO_LOTE
        ):

            lote = notas[
                inicio:
                inicio + TAMANHO_LOTE
            ]

            # ================================================
            # A FUNÇÃO DEVE RETORNAR EXATAMENTE:
            #
            # (sql, params)
            # ================================================

            retorno_sql = (
                consulta_lancamento_nota_financeiro_sge_lote(
                    lote
                )
            )

            if (
                not isinstance(retorno_sql, tuple)
                or len(retorno_sql) != 2
            ):
                raise ValueError(
                    "consulta_lancamento_nota_financeiro_sge_lote "
                    "deve retornar exatamente (sql, params). "
                    f"Recebido: "
                    f"{type(retorno_sql).__name__}"
                )

            sql, params = retorno_sql

            result = db.execute(
                text(sql),
                params
            )

            rows.extend(
                dict(row)
                for row
                in result.mappings().all()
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
            "Erro consulta SGE lote: "
            f"{type(e).__name__}: {e}"
        )

        raise HTTPException(
            status_code=400,
            detail=(
                "Falha ao executar SQL: "
                f"{type(e).__name__}: {e}"
            )
        ) from e

@router.post(
    "/sge_nota_financeiro", 
    response_model=SQLRunResponse
)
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