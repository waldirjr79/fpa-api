import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text, bindparam
from pydantic import BaseModel, Field

from app.db.session import get_db, get_db_sql_server
from app.schemas.sql_runner import  SQLRunResponse
from app.schemas.sql_scrits import (
    consulta_transferencias_recebidas,
    criar_tabela_virtual,
    insert_lista_produtos_cpv_bf,
    consulta_valores_cpv_bf,
    consultar_de_para_cod_produto_totvs_sge
)

router = APIRouter(prefix="/v1/sql", tags=["TRANSF_PROD"])


class ConsultaCpvBfRequest(BaseModel):
    codigos: list[str] = Field(min_length=1)
    ano: int
    mes: int = Field(ge=1, le=12)


@router.post("/transferencias_recebidas", response_model=SQLRunResponse)
async def transferencia_recebidas(payload: dict, db: Session = Depends(get_db)):
    def _run_sync():
        
        sql = consulta_transferencias_recebidas(
            exercicio=payload['exercicio'],
            dt_ini=payload['dt_ini'],
            dt_fim=payload['dt_fim']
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


@router.post(
    "/consulta_cpv_bf",
    response_model=SQLRunResponse
)
async def consulta_cpv_bf(
    payload: ConsultaCpvBfRequest,
    db: Session = Depends(get_db_sql_server),
    db_: Session = Depends(get_db),
):

    def _run_sync():

        # =====================================================
        # 1. NORMALIZA CÓDIGOS RECEBIDOS
        # =====================================================

        codigos_recebidos = [
            str(codigo).strip()
            for codigo in payload.codigos
        ]

        # =====================================================
        # 2. CONSULTA DE/PARA MODA -> SGE
        # =====================================================

        stmt = text(
            consultar_de_para_cod_produto_totvs_sge()
        ).bindparams(
            bindparam(
                "codigos",
                value=codigos_recebidos,
                expanding=True
            )
        )

        rows_depara = [
            dict(r)
            for r in db_.execute(stmt).mappings()
        ]

        # =====================================================
        # 3. CRIA MAPA MODA -> SGE
        # =====================================================

        mapa_depara = {}

        for r in rows_depara:

            codigo_moda = str(
                r["cd_produto_moda"]
            ).strip()

            codigo_sge = r.get(
                "cd_produto_sge"
            )

            if codigo_sge is not None:
                codigo_sge = str(
                    codigo_sge
                ).strip()

            mapa_depara[codigo_moda] = codigo_sge

        # =====================================================
        # 4. DIAGNÓSTICO
        # =====================================================

        quantidade_recebida = len(
            codigos_recebidos
        )

        quantidade_depara = sum(
            1
            for codigo in codigos_recebidos
            if codigo in mapa_depara
        )

        quantidade_sem_depara = (
            quantidade_recebida
            - quantidade_depara
        )

        print(
            f"Produtos recebidos: "
            f"{quantidade_recebida}"
        )

        print(
            f"DE/PARA encontrados: "
            f"{quantidade_depara}"
        )

        print(
            f"Sem DE/PARA: "
            f"{quantidade_sem_depara}"
        )

        # =====================================================
        # 5. CRIA TABELA TEMPORÁRIA
        # =====================================================

        sql_tabela = """
            IF OBJECT_ID(
                'tempdb..#SOLICITACAO_CUSTO'
            ) IS NOT NULL
            BEGIN
                DROP TABLE #SOLICITACAO_CUSTO;
            END;

            CREATE TABLE #SOLICITACAO_CUSTO
            (
                ID_SOLICITACAO INT,
                CODIGO_PRODUTO_ORIGINAL VARCHAR(50),
                EMPRESA VARCHAR(10),
                CODIGO_PRODUTO VARCHAR(50),
                ANO INT,
                MES INT
            );
        """

        db.execute(
            text(sql_tabela)
        )

        # =====================================================
        # 6. MONTA TODOS OS PRODUTOS
        #
        # IMPORTANTE:
        # percorre payload.codigos
        # e NÃO rows_depara
        # =====================================================

        parametros = []

        for i, codigo_original in enumerate(
            codigos_recebidos,
            start=1
        ):

            codigo_sge = mapa_depara.get(
                codigo_original
            )

            parametros.append(
                {
                    "id_solicitacao": i,
                    "codigo_original": codigo_original,
                    "codigo_sge": codigo_sge,
                    "ano": payload.ano,
                    "mes": payload.mes,
                }
            )

        # =====================================================
        # 7. INSERE TODOS NA TEMP
        # =====================================================

        db.execute(
            text(
                insert_lista_produtos_cpv_bf()
            ),
            parametros,
        )

        # =====================================================
        # 8. CONSULTA CUSTOS
        # =====================================================

        rows = [
            dict(r)
            for r in db.execute(
                text(
                    consulta_valores_cpv_bf()
                )
            ).mappings()
        ]

        db.commit()

        # =====================================================
        # 9. GARANTIA / LOG
        # =====================================================

        print(
            f"Produtos recebidos: "
            f"{len(codigos_recebidos)}"
        )

        print(
            f"Produtos retornados: "
            f"{len(rows)}"
        )

        return rows

    try:

        rows = await anyio.to_thread.run_sync(
            _run_sync
        )

    except Exception as e:

        print(
            f"Erro consulta_cpv_bf: "
            f"{type(e).__name__}: {e}"
        )

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=(
                f"Falha ao executar SQL: "
                f"{type(e).__name__}: {str(e)}"
            ),
        ) from e

    return SQLRunResponse(
        rowcount=len(rows),
        rows=rows
    )