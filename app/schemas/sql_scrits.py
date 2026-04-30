def sql_dre_resultado(empresa: str, exercicio: int, dt_ini: str, dt_fim: str, grupos: str = 'R', pool: int = 7, plano: int = 7):
    ###funcao monta o sql para analise do dre
    #
    #empresa = empresa #"6, 7"
    #grupos = grupos #'R'
    #exercicio = exercicio
    #dt_ini = dt_ini #'2025-12-1'
    #dt_fim = dt_fim #'2025-12-31'
    # o filtro 99 e para que seja filtrado toda as empresa
    # ou colocar o cod da empresa ou a combinação de empresa 


    if empresa != str(99) and pool != 1:
        filtro = f"AND I.CD_EMPRESA IN ({empresa})"
    else:
        filtro = ""

    sql = f"""
        WITH
        PARAMS AS (
            SELECT
                {pool}   AS P_CD_POOL,
                {empresa}   AS P_CD_EMPRESA,
                {plano}   AS P_NR_PLANO,
                {exercicio} AS P_NR_EXERCICIO,
                1   AS P_CD_SALDO,
                DATE '{dt_ini}' AS P_DT_INI,
                DATE '{dt_fim}' AS P_DT_FIM_EXCL,      
                DATE '2024-12-31' AS P_DT_SALDO_REF,    
                '{grupos}' AS P_GRUPOS 
            FROM dual
        ),


        MOV_SEM AS (
            SELECT
                I.NR_PLANO,
                I.NR_SEQCTA,
                I.CD_EMPRESA,
                I.CD_CCUSTO,
                SUM(CASE WHEN I.TP_SINAL = 'D' THEN I.VL_LANCAMENTO ELSE 0 END) AS DEBITO,
                SUM(CASE WHEN I.TP_SINAL = 'C' THEN I.VL_LANCAMENTO ELSE 0 END) AS CREDITO
            FROM UBANDVEST.CTP_LCTOC C
            JOIN UBANDVEST.CTP_LCTOI I
            ON I.CD_POOL       = C.CD_POOL
            AND I.NR_EXERCICIO  = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO = C.NR_LANCAMENTO
            JOIN PARAMS P
            ON P.P_CD_POOL      = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO = (SELECT P_CD_SALDO FROM PARAMS)
            AND C.TP_ORIGEM <> 2                     
            AND C.TP_SITUACAO = 4                
            AND C.DT_LANCAMENTO >= (SELECT P_DT_INI FROM PARAMS)
            AND C.DT_LANCAMENTO <=  (SELECT P_DT_FIM_EXCL FROM PARAMS)
            {filtro}
            AND I.NR_PLANO   = (SELECT P_NR_PLANO FROM PARAMS)
            GROUP BY
                I.NR_PLANO, I.NR_SEQCTA, I.CD_EMPRESA, I.CD_CCUSTO
        ),


        SALDO_INICIAL AS (
            SELECT
                S.NR_PLANO,
                S.NR_SEQCTA,
                S.CD_EMPRESA,
                S.CD_CCUSTO,
                SUM(CASE WHEN S.TP_SINAL = 'D' THEN S.VL_SALDO ELSE -S.VL_SALDO END) AS SALDO_INICIAL
            FROM UBANDVEST.CTP_CTASALDO S
            JOIN PARAMS P
            ON P.P_CD_POOL      = S.CD_POOL
            AND P.P_CD_EMPRESA   = S.CD_EMPRESA
            AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
            AND P.P_NR_PLANO     = S.NR_PLANO
            WHERE S.CD_SALDO  = (SELECT P_CD_SALDO FROM PARAMS)
            AND S.DT_SALDO  = (SELECT P_DT_SALDO_REF FROM PARAMS)
            GROUP BY
                S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
        ),


        KEYS AS (
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
            UNION
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
        )

        SELECT
            T.CD_CONTA    AS CONTA,
            T.NR_REDUZIDO AS REDUZIDO,
            T.DS_CONTA    AS DESCRICAO,
            K.CD_EMPRESA  AS EMPRESA,
            K.CD_CCUSTO   AS C_CUSTO,
            NVL(S.SALDO_INICIAL,0) AS SALDO_INICIAL,
            NVL(M.DEBITO,0)        AS DEBITO,
            NVL(M.CREDITO,0)       AS CREDITO,
            NVL(S.SALDO_INICIAL,0) + NVL(M.DEBITO,0) - NVL(M.CREDITO,0) AS SALDO_FINAL
        FROM KEYS K
        LEFT JOIN SALDO_INICIAL S
        ON S.NR_PLANO   = K.NR_PLANO
        AND S.NR_SEQCTA  = K.NR_SEQCTA
        AND S.CD_EMPRESA = K.CD_EMPRESA
        AND S.CD_CCUSTO  = K.CD_CCUSTO
        LEFT JOIN MOV_SEM M
        ON M.NR_PLANO   = K.NR_PLANO
        AND M.NR_SEQCTA  = K.NR_SEQCTA
        AND M.CD_EMPRESA = K.CD_EMPRESA
        AND M.CD_CCUSTO  = K.CD_CCUSTO
        JOIN UBANDVEST.CTP_PLANCTA T
        ON T.NR_PLANO  = K.NR_PLANO
        AND T.NR_SEQCTA = K.NR_SEQCTA
        AND T.TP_GRUPO = 'R'
        ORDER BY
            T.CD_CONTA, T.NR_REDUZIDO, K.CD_EMPRESA, K.CD_CCUSTO
        """
    return sql

def sql_balanco_cts(empresa: str, exercicio: int, dt_ini: str, dt_fim: str, grupos: str = 'A', pool: int = 7, plano: int = 7):
    ###funcao monta o sql para analise das contas do ativo do balanco
    #
    #empresa = empresa #"6, 7"
    #grupos = grupos #'R'
    #exercicio = exercicio
    #dt_ini = dt_ini #'2025-12-1'
    #dt_fim = dt_fim #'2025-12-31'
    # o filtro 99 e para que seja filtrado toda as empresa
    # ou colocar o cod da empresa ou a combinação de empresa 


    if empresa != str(99) and pool != 1:
        filtro = f"AND I.CD_EMPRESA IN ({empresa})"
    else:
        filtro = ""

    sql = f"""
        WITH
        PARAMS AS (
            SELECT
                {pool}   AS P_CD_POOL,
                {empresa}   AS P_CD_EMPRESA,
                {plano}   AS P_NR_PLANO,
                {exercicio} AS P_NR_EXERCICIO,
                1   AS P_CD_SALDO,
                DATE '{dt_ini}' AS P_DT_INI,
                DATE '{dt_fim}' AS P_DT_FIM_EXCL,      
                DATE '2024-12-31' AS P_DT_SALDO_REF,    
                '{grupos}' AS P_GRUPOS 
            FROM dual
        ),


        MOV_SEM AS (
            SELECT
                I.NR_PLANO,
                I.NR_SEQCTA,
                I.CD_EMPRESA,
                I.CD_CCUSTO,
                SUM(CASE WHEN I.TP_SINAL = 'D' THEN I.VL_LANCAMENTO ELSE 0 END) AS DEBITO,
                SUM(CASE WHEN I.TP_SINAL = 'C' THEN I.VL_LANCAMENTO ELSE 0 END) AS CREDITO
            FROM UBANDVEST.CTP_LCTOC C
            JOIN UBANDVEST.CTP_LCTOI I
            ON I.CD_POOL       = C.CD_POOL
            AND I.NR_EXERCICIO  = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO = C.NR_LANCAMENTO
            JOIN PARAMS P
            ON P.P_CD_POOL      = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO = (SELECT P_CD_SALDO FROM PARAMS)
            AND C.TP_ORIGEM <> 2                     
            AND C.TP_SITUACAO = 4                
            AND C.DT_LANCAMENTO >= (SELECT P_DT_INI FROM PARAMS)
            AND C.DT_LANCAMENTO <=  (SELECT P_DT_FIM_EXCL FROM PARAMS)
            {filtro}
            AND I.NR_PLANO   = (SELECT P_NR_PLANO FROM PARAMS)
            GROUP BY
                I.NR_PLANO, I.NR_SEQCTA, I.CD_EMPRESA, I.CD_CCUSTO
        ),


        SALDO_INICIAL AS (
            SELECT
                S.NR_PLANO,
                S.NR_SEQCTA,
                S.CD_EMPRESA,
                S.CD_CCUSTO,
                SUM(CASE WHEN S.TP_SINAL = 'D' THEN S.VL_SALDO ELSE -S.VL_SALDO END) AS SALDO_INICIAL
            FROM UBANDVEST.CTP_CTASALDO S
            JOIN PARAMS P
            ON P.P_CD_POOL      = S.CD_POOL
            AND P.P_CD_EMPRESA   = S.CD_EMPRESA
            AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
            AND P.P_NR_PLANO     = S.NR_PLANO
            WHERE S.CD_SALDO  = (SELECT P_CD_SALDO FROM PARAMS)
            AND S.DT_SALDO  = (SELECT P_DT_SALDO_REF FROM PARAMS)
            GROUP BY
                S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
        ),


        KEYS AS (
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
            UNION
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
        )

        SELECT
            T.CD_CONTA    AS CONTA,
            T.NR_REDUZIDO AS REDUZIDO,
            T.DS_CONTA    AS DESCRICAO,
            K.CD_EMPRESA  AS EMPRESA,
            K.CD_CCUSTO   AS C_CUSTO,
            NVL(S.SALDO_INICIAL,0) AS SALDO_INICIAL,
            NVL(M.DEBITO,0)        AS DEBITO,
            NVL(M.CREDITO,0)       AS CREDITO,
            NVL(S.SALDO_INICIAL,0) + NVL(M.DEBITO,0) - NVL(M.CREDITO,0) AS SALDO_FINAL
        FROM KEYS K
        LEFT JOIN SALDO_INICIAL S
        ON S.NR_PLANO   = K.NR_PLANO
        AND S.NR_SEQCTA  = K.NR_SEQCTA
        AND S.CD_EMPRESA = K.CD_EMPRESA
        AND S.CD_CCUSTO  = K.CD_CCUSTO
        LEFT JOIN MOV_SEM M
        ON M.NR_PLANO   = K.NR_PLANO
        AND M.NR_SEQCTA  = K.NR_SEQCTA
        AND M.CD_EMPRESA = K.CD_EMPRESA
        AND M.CD_CCUSTO  = K.CD_CCUSTO
        JOIN UBANDVEST.CTP_PLANCTA T
        ON T.NR_PLANO  = K.NR_PLANO
        AND T.NR_SEQCTA = K.NR_SEQCTA
        AND T.TP_GRUPO IN ('A', 'P')
        ORDER BY
            T.CD_CONTA, T.NR_REDUZIDO, K.CD_EMPRESA, K.CD_CCUSTO
        """
    return sql

def sql_balanco_passivo(empresa: str, exercicio: int, dt_ini: str, dt_fim: str, grupos: str = 'R', pool: int = 7, plano: int = 7):
    ###funcao monta o sql para analise das contas do passivo 
    #
    #empresa = empresa #"6, 7"
    #grupos = grupos #'R'
    #exercicio = exercicio
    #dt_ini = dt_ini #'2025-12-1'
    #dt_fim = dt_fim #'2025-12-31'
    # o filtro 99 e para que seja filtrado toda as empresa
    # ou colocar o cod da empresa ou a combinação de empresa 


    if empresa != str(99) and pool != 1:
        filtro = f"AND I.CD_EMPRESA IN ({empresa})"
    else:
        filtro = ""

    sql = f"""
        WITH
        PARAMS AS (
            SELECT
                {pool}   AS P_CD_POOL,
                {empresa}   AS P_CD_EMPRESA,
                {plano}   AS P_NR_PLANO,
                {exercicio} AS P_NR_EXERCICIO,
                1   AS P_CD_SALDO,
                DATE '{dt_ini}' AS P_DT_INI,
                DATE '{dt_fim}' AS P_DT_FIM_EXCL,      
                DATE '2024-12-31' AS P_DT_SALDO_REF,    
                '{grupos}' AS P_GRUPOS 
            FROM dual
        ),


        MOV_SEM AS (
            SELECT
                I.NR_PLANO,
                I.NR_SEQCTA,
                I.CD_EMPRESA,
                I.CD_CCUSTO,
                SUM(CASE WHEN I.TP_SINAL = 'D' THEN I.VL_LANCAMENTO ELSE 0 END) AS DEBITO,
                SUM(CASE WHEN I.TP_SINAL = 'C' THEN I.VL_LANCAMENTO ELSE 0 END) AS CREDITO
            FROM UBANDVEST.CTP_LCTOC C
            JOIN UBANDVEST.CTP_LCTOI I
            ON I.CD_POOL       = C.CD_POOL
            AND I.NR_EXERCICIO  = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO = C.NR_LANCAMENTO
            JOIN PARAMS P
            ON P.P_CD_POOL      = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO = (SELECT P_CD_SALDO FROM PARAMS)
            AND C.TP_ORIGEM <> 2                     
            AND C.TP_SITUACAO = 4                
            AND C.DT_LANCAMENTO >= (SELECT P_DT_INI FROM PARAMS)
            AND C.DT_LANCAMENTO <=  (SELECT P_DT_FIM_EXCL FROM PARAMS)
            {filtro}
            AND I.NR_PLANO   = (SELECT P_NR_PLANO FROM PARAMS)
            GROUP BY
                I.NR_PLANO, I.NR_SEQCTA, I.CD_EMPRESA, I.CD_CCUSTO
        ),


        SALDO_INICIAL AS (
            SELECT
                S.NR_PLANO,
                S.NR_SEQCTA,
                S.CD_EMPRESA,
                S.CD_CCUSTO,
                SUM(CASE WHEN S.TP_SINAL = 'D' THEN S.VL_SALDO ELSE -S.VL_SALDO END) AS SALDO_INICIAL
            FROM UBANDVEST.CTP_CTASALDO S
            JOIN PARAMS P
            ON P.P_CD_POOL      = S.CD_POOL
            AND P.P_CD_EMPRESA   = S.CD_EMPRESA
            AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
            AND P.P_NR_PLANO     = S.NR_PLANO
            WHERE S.CD_SALDO  = (SELECT P_CD_SALDO FROM PARAMS)
            AND S.DT_SALDO  = (SELECT P_DT_SALDO_REF FROM PARAMS)
            GROUP BY
                S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
        ),


        KEYS AS (
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
            UNION
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
        )

        SELECT
            T.CD_CONTA    AS CONTA,
            T.NR_REDUZIDO AS REDUZIDO,
            T.DS_CONTA    AS DESCRICAO,
            K.CD_EMPRESA  AS EMPRESA,
            K.CD_CCUSTO   AS C_CUSTO,
            NVL(S.SALDO_INICIAL,0) AS SALDO_INICIAL,
            NVL(M.DEBITO,0)        AS DEBITO,
            NVL(M.CREDITO,0)       AS CREDITO,
            NVL(S.SALDO_INICIAL,0) + NVL(M.DEBITO,0) - NVL(M.CREDITO,0) AS SALDO_FINAL
        FROM KEYS K
        LEFT JOIN SALDO_INICIAL S
        ON S.NR_PLANO   = K.NR_PLANO
        AND S.NR_SEQCTA  = K.NR_SEQCTA
        AND S.CD_EMPRESA = K.CD_EMPRESA
        AND S.CD_CCUSTO  = K.CD_CCUSTO
        LEFT JOIN MOV_SEM M
        ON M.NR_PLANO   = K.NR_PLANO
        AND M.NR_SEQCTA  = K.NR_SEQCTA
        AND M.CD_EMPRESA = K.CD_EMPRESA
        AND M.CD_CCUSTO  = K.CD_CCUSTO
        JOIN UBANDVEST.CTP_PLANCTA T
        ON T.NR_PLANO  = K.NR_PLANO
        AND T.NR_SEQCTA = K.NR_SEQCTA
        AND T.TP_GRUPO = 'P'
        ORDER BY
            T.CD_CONTA, T.NR_REDUZIDO, K.CD_EMPRESA, K.CD_CCUSTO
        """
    return sql

def sql_plano_contas(plano: int = 7):
    sql = f"""
        SELECT DS_CONTA, CD_CONTA, CD_NIVEL, NR_REDUZIDO, TP_GRUPO, TP_NATSALDO
        FROM UBANDVEST.VR_CTP_PLANCTA vcp 
        WHERE vcp.NR_PLANO = {plano}
    """
    return sql

def sql_despesas(
    empresa: str, 
    exercicio: int, 
    dt_ini: str, 
    dt_fim: str, 
    grupos: str = 'R',
    pool: int = 7, plano: int = 7
    ) -> str:
    ###funcao monta o sql para analise do dre
    #
    #empresa = empresa #"6, 7"
    #grupos = grupos #'R'
    #exercicio = exercicio
    #dt_ini = dt_ini #'2025-12-1'
    #dt_fim = dt_fim #'2025-12-31'
    # o filtro 99 e para que seja filtrado toda as empresa
    # ou colocar o cod da empresa ou a combinação de empresa 


    if empresa != str(99) and pool != 1:
        filtro = f"AND I.CD_EMPRESA IN ({empresa})"
    else:
        filtro = ""

    sql = f"""
        WITH
        PARAMS AS (
            SELECT
                {pool}   AS P_CD_POOL,
                {empresa}   AS P_CD_EMPRESA,
                {plano}   AS P_NR_PLANO,
                {exercicio} AS P_NR_EXERCICIO,
                1   AS P_CD_SALDO,
                DATE '{dt_ini}' AS P_DT_INI,
                DATE '{dt_fim}' AS P_DT_FIM_EXCL,      
                DATE '2024-12-31' AS P_DT_SALDO_REF,    
                '{grupos}' AS P_GRUPOS 
            FROM dual
        ),


        MOV_SEM AS (
            SELECT
                I.NR_PLANO,
                I.NR_SEQCTA,
                I.CD_EMPRESA,
                I.CD_CCUSTO,
                SUM(CASE WHEN I.TP_SINAL = 'D' THEN I.VL_LANCAMENTO ELSE 0 END) AS DEBITO,
                SUM(CASE WHEN I.TP_SINAL = 'C' THEN I.VL_LANCAMENTO ELSE 0 END) AS CREDITO
            FROM UBANDVEST.CTP_LCTOC C
            JOIN UBANDVEST.CTP_LCTOI I
            ON I.CD_POOL       = C.CD_POOL
            AND I.NR_EXERCICIO  = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO = C.NR_LANCAMENTO
            JOIN PARAMS P
            ON P.P_CD_POOL      = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO = (SELECT P_CD_SALDO FROM PARAMS)
            AND C.TP_ORIGEM <> 2                     
            AND C.TP_SITUACAO = 4                
            AND C.DT_LANCAMENTO >= (SELECT P_DT_INI FROM PARAMS)
            AND C.DT_LANCAMENTO <=  (SELECT P_DT_FIM_EXCL FROM PARAMS)
            {filtro}
            AND I.NR_PLANO   = (SELECT P_NR_PLANO FROM PARAMS)
            GROUP BY
                I.NR_PLANO, I.NR_SEQCTA, I.CD_EMPRESA, I.CD_CCUSTO
        ),


        SALDO_INICIAL AS (
            SELECT
                S.NR_PLANO,
                S.NR_SEQCTA,
                S.CD_EMPRESA,
                S.CD_CCUSTO,
                SUM(CASE WHEN S.TP_SINAL = 'D' THEN S.VL_SALDO ELSE -S.VL_SALDO END) AS SALDO_INICIAL
            FROM UBANDVEST.CTP_CTASALDO S
            JOIN PARAMS P
            ON P.P_CD_POOL      = S.CD_POOL
            AND P.P_CD_EMPRESA   = S.CD_EMPRESA
            AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
            AND P.P_NR_PLANO     = S.NR_PLANO
            WHERE S.CD_SALDO  = (SELECT P_CD_SALDO FROM PARAMS)
            AND S.DT_SALDO  = (SELECT P_DT_SALDO_REF FROM PARAMS)
            GROUP BY
                S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
        ),


        KEYS AS (
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
            UNION
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
        )

        SELECT
            T.CD_CONTA    AS CONTA,
            T.NR_REDUZIDO AS REDUZIDO,
            T.DS_CONTA    AS DESCRICAO,
            K.CD_EMPRESA  AS EMPRESA,
            K.CD_CCUSTO   AS C_CUSTO,
            NVL(S.SALDO_INICIAL,0) AS SALDO_INICIAL,
            NVL(M.DEBITO,0)        AS DEBITO,
            NVL(M.CREDITO,0)       AS CREDITO,
            NVL(S.SALDO_INICIAL,0) + NVL(M.DEBITO,0) - NVL(M.CREDITO,0) AS SALDO_FINAL
        FROM KEYS K
        LEFT JOIN SALDO_INICIAL S
        ON S.NR_PLANO   = K.NR_PLANO
        AND S.NR_SEQCTA  = K.NR_SEQCTA
        AND S.CD_EMPRESA = K.CD_EMPRESA
        AND S.CD_CCUSTO  = K.CD_CCUSTO
        LEFT JOIN MOV_SEM M
        ON M.NR_PLANO   = K.NR_PLANO
        AND M.NR_SEQCTA  = K.NR_SEQCTA
        AND M.CD_EMPRESA = K.CD_EMPRESA
        AND M.CD_CCUSTO  = K.CD_CCUSTO
        JOIN UBANDVEST.CTP_PLANCTA T
        ON T.NR_PLANO  = K.NR_PLANO
        AND T.NR_SEQCTA = K.NR_SEQCTA
        AND T.TP_GRUPO = 'R'
        ORDER BY
            T.CD_CONTA, T.NR_REDUZIDO, K.CD_EMPRESA, K.CD_CCUSTO
        """
    return sql

def sql_despesas_detalhamento_reduzido_fornecedor(
    pool: int = 7,
    empresa: str = "1",
    plano: int = 7,
    exercicio: int = 2026,
    dt_ini: str = '2026-01-01',
    dt_fim: str = '2026-01-31',
    reduzido: int = 600613
):
    """Funcao para retornar o razao da contas do DRE###
       com os lancamentos e fornecedores"""
      
    if empresa != str(99) and pool != 1:
        filtro = f"AND I.CD_EMPRESA IN ({empresa})"
    else:
        filtro = ""
          
    sql = f"""
        WITH PARAMS AS (
            SELECT
                {pool}          AS P_CD_POOL,
                {empresa}       AS P_CD_EMPRESA,
                {plano}         AS P_NR_PLANO,
                {exercicio}     AS P_NR_EXERCICIO,
                1               AS P_CD_SALDO,
                DATE '{dt_ini}' AS P_DT_INI,
                DATE '{dt_fim}' AS P_DT_FIM,
                {reduzido} AS P_NR_REDUZIDO
            FROM dual
        ),
        BASE AS (
            SELECT
                C.DT_LANCAMENTO,
                C.NR_LANCAMENTO,
                C.CD_SALDO,
                C.TP_ORIGEM,
                C.TP_SITUACAO,

                I.CD_EMPRESA,
                I.CD_CCUSTO,
                I.NR_PLANO,
                I.NR_SEQCTA,
                I.CD_HISTORICO,
                I.DS_COMPLEMENTO,
                I.TP_SINAL,
                I.VL_LANCAMENTO,

                T.CD_CONTA,
                T.NR_REDUZIDO,
                T.DS_CONTA,

                CASE
                    WHEN REGEXP_LIKE(I.DS_COMPLEMENTO, '[0-9]+$')
                    THEN TO_NUMBER(REGEXP_SUBSTR(I.DS_COMPLEMENTO, '[0-9]+$'))
                    ELSE NULL
                END AS CD_FORNECEDOR_EXTRAIDO
            FROM UBANDVEST.CTP_LCTOC C
            JOIN UBANDVEST.CTP_LCTOI I
                ON I.CD_POOL       = C.CD_POOL
            AND I.NR_EXERCICIO  = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO = C.NR_LANCAMENTO
            JOIN UBANDVEST.CTP_PLANCTA T
                ON T.NR_PLANO  = I.NR_PLANO
            AND T.NR_SEQCTA = I.NR_SEQCTA
            JOIN PARAMS P
                ON P.P_CD_POOL      = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO = P.P_CD_SALDO
            AND C.TP_ORIGEM <> 2
            AND C.TP_SITUACAO = 4
            AND C.DT_LANCAMENTO >= P.P_DT_INI
            AND C.DT_LANCAMENTO <= P.P_DT_FIM
            AND I.NR_PLANO = P.P_NR_PLANO
            {filtro}           
            AND T.NR_REDUZIDO = P.P_NR_REDUZIDO
        )
        SELECT
            B.DT_LANCAMENTO,
            B.NR_LANCAMENTO,
            B.CD_SALDO,
            B.TP_ORIGEM,
            B.TP_SITUACAO,
            B.CD_EMPRESA,
            B.CD_CCUSTO,
            B.NR_PLANO,
            B.NR_SEQCTA,
            B.CD_CONTA,
            B.NR_REDUZIDO,
            B.DS_CONTA,
            B.TP_SINAL,
            B.VL_LANCAMENTO,
            CASE WHEN B.TP_SINAL = 'D' THEN B.VL_LANCAMENTO ELSE 0 END AS DEBITO,
            CASE WHEN B.TP_SINAL = 'C' THEN B.VL_LANCAMENTO ELSE 0 END AS CREDITO,
            B.CD_HISTORICO,
            B.DS_COMPLEMENTO,
            B.CD_FORNECEDOR_EXTRAIDO,
            F.NM_FORNECEDOR
        FROM BASE B
        LEFT JOIN UBANDVEST.VR_PES_FORNECEDOR F
            ON F.CD_FORNECEDOR = B.CD_FORNECEDOR_EXTRAIDO
        ORDER BY
            B.DT_LANCAMENTO,
            B.NR_LANCAMENTO,
            B.TP_SINAL
    """
    
    return sql

def sql_frota(
    dt_ini: str,
    dt_fim: str
) -> str:

    sql = f"""
    SELECT 
        va.NR_DOCUMENTO, 
        va.CD_FORNEC, 
        vf.DN_FANTASIA, 
        va.DN_CONTA, 
        va.DN_CONTA_GER, 
        va.VL_LANCAMENTO, 
        va.DT_MOVIMENTO,
        YEAR(va.DT_MOVIMENTO)  AS ANO,
        MONTH(va.DT_MOVIMENTO) AS MES,
        va.DE_COMPLEMENTO 
    FROM 
        delta.dbo.vx_apropriacoes va 
    LEFT JOIN 
        delta.dbo.vx_fornecedores vf 
        ON va.CD_FORNEC = vf.CD_FORNECEDOR 
    WHERE 
        va.DT_MOVIMENTO >= CONVERT(DATETIME, REPLACE({dt_ini}, '-', ''), 112)
        AND va.DT_MOVIMENTO < DATEADD(DAY, 1, CONVERT(DATETIME, REPLACE({dt_fim}, '-', ''), 112))
    """
    
    return sql

def sql_db_frota_get_veiculos(veiculo: str = "ALL", campo: str = None) -> str:
    if veiculo == "ALL" and campo == None:
        sql="""
        SELECT *
        FROM dbfincontabil.frota_veiculo
        WHERE ativo_api = 1
        """
        return sql
    elif veiculo != "ALL" and campo == None:
        sql=f"""
        SELECT *
        FROM dbfincontabil.frota_veiculo
        WHERE ativo_api = 1 and api_veiculo_id = {veiculo}
        """
        return sql
    elif veiculo == "ALL" and campo != None:
        sql=f"""
        SELECT {campo}
        FROM dbfincontabil.frota_veiculo
        WHERE ativo_api = 1 
        """
        return sql
    elif veiculo != "ALL" and campo != None:
        sql=f"""
        SELECT {campo}
        FROM dbfincontabil.frota_veiculo
        WHERE ativo_api = 1 and api_veiculo_id = {veiculo}
        """
        return sql
    
    
        
    
