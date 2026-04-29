from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

usuario = "fin_custos"
senha = quote_plus("Fin@1520")
host = "192.168.3.201"
porta = 1433
banco = "delta"   # troque para o banco correto

engine = create_engine(
    f"mssql+pymssql://{usuario}:{senha}@{host}:{porta}/{banco}",
    connect_args={
        "tds_version": "7.0",
        "login_timeout": 10,
        "timeout": 30,
    },
    pool_pre_ping=True,
)




with engine.connect() as conn:
    resp = conn.execute(text("""
    SELECT 
        va.NR_DOCUMENTO, 
        va.CD_FORNEC, 
        vf.DN_FANTASIA, 
        va.DN_CONTA, 
        va.DN_CONTA_GER, 
        va.VL_LANCAMENTO, 
        va.DT_MOVIMENTO, 
        va.DE_COMPLEMENTO 
    FROM 
        delta.dbo.vx_apropriacoes va 
    LEFT JOIN 
         delta.dbo.vx_fornecedores vf ON va.CD_FORNEC = vf.CD_FORNECEDOR 
    WHERE 
        va.DT_MOVIMENTO >= '20260301'
        AND va.DT_MOVIMENTO <=  '20260316'"""))
    
    rows = [dict(r) for r in resp.mappings().all()]
    print(rows)