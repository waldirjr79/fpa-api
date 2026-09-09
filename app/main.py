from fastapi import FastAPI, Depends
from app.api.v1.routers.sql_runner import router as sql_router
from app.api.v1.routers.sql_dre import router as dre
from app.api.v1.routers.sql_despesas import router as despesa
from app.api.v1.routers.sql_razao_despesas import router as despesa_razao
from app.api.v1.routers.sql_frota import router as frota
from app.api.v1.routers.alltech_api import router as alltechapi
from app.api.v1.routers.alltech_api_V2 import router as alltech_apiv2
from app.api.v1.routers.frota_db import router as db_frota
from app.api.v1.routers.notas_arquivei import router as arquivei
from app.api.v1.routers.sql_delta_financeiro import router as sge_financeiro
from app.api.v1.routers.sql_moda_financeiro import router as totvs_financeiro
from app.api.v1.routers.sql_transf_produtos import router as transf_produtos

from sqlalchemy import text
from sqlalchemy.orm import Session
import anyio

from app.db.session import get_db

app = FastAPI()

app.include_router(sql_router)
app.include_router(dre)
app.include_router(despesa)
app.include_router(despesa_razao)
app.include_router(frota)
app.include_router(alltechapi)
app.include_router(alltech_apiv2)
app.include_router(db_frota)
app.include_router(arquivei)
app.include_router(sge_financeiro)
app.include_router(totvs_financeiro)
app.include_router(transf_produtos)


@app.get("/status")
async def status():
    return {"Status": "API Ativa"}

@app.get("/health/db")
async def health_db(db: Session = Depends(get_db)):
    def _run():
        return db.execute(text("SELECT 1 FROM dual")).scalar_one()

    v = await anyio.to_thread.run_sync(_run)
    return {"status": v}
