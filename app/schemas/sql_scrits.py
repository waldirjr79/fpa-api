import re
from typing import Any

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
                {pool}            AS P_CD_POOL,
                {empresa}         AS P_CD_EMPRESA,
                {plano}           AS P_NR_PLANO,
                {exercicio}       AS P_NR_EXERCICIO,
                1                 AS P_CD_SALDO,
                DATE '{dt_ini}'   AS P_DT_INI,
                DATE '{dt_fim}'   AS P_DT_FIM_EXCL,      
                DATE '2024-12-31' AS P_DT_SALDO_REF,    
                '{grupos}'        AS P_GRUPOS 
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
            ON I.CD_POOL         = C.CD_POOL
            AND I.NR_EXERCICIO   = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO  = C.NR_LANCAMENTO
            JOIN PARAMS P
            ON P.P_CD_POOL       = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO     = (SELECT P_CD_SALDO FROM PARAMS)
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
                ON P.P_CD_POOL       = S.CD_POOL
                AND P.P_CD_EMPRESA   = S.CD_EMPRESA
                AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
                AND P.P_NR_PLANO     = S.NR_PLANO
            WHERE S.CD_SALDO         = (SELECT P_CD_SALDO FROM PARAMS)
                AND S.DT_SALDO       = (SELECT P_DT_SALDO_REF FROM PARAMS)
            GROUP BY
                S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
        ),

        KEYS AS (
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
            UNION
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
        )

        SELECT
            T.CD_CONTA             AS CONTA,
            T.NR_REDUZIDO          AS REDUZIDO,
            T.DS_CONTA             AS DESCRICAO,
            K.CD_EMPRESA           AS EMPRESA,
            K.CD_CCUSTO            AS C_CUSTO,
            NVL(S.SALDO_INICIAL,0) AS SALDO_INICIAL,
            NVL(M.DEBITO,0)        AS DEBITO,
            NVL(M.CREDITO,0)       AS CREDITO,
            NVL(S.SALDO_INICIAL,0) + NVL(M.DEBITO,0) - NVL(M.CREDITO,0) AS SALDO_FINAL
        FROM KEYS K
        LEFT JOIN SALDO_INICIAL S
            ON S.NR_PLANO    = K.NR_PLANO
            AND S.NR_SEQCTA  = K.NR_SEQCTA
            AND S.CD_EMPRESA = K.CD_EMPRESA
            AND S.CD_CCUSTO  = K.CD_CCUSTO
        LEFT JOIN MOV_SEM M
            ON M.NR_PLANO    = K.NR_PLANO
            AND M.NR_SEQCTA  = K.NR_SEQCTA
            AND M.CD_EMPRESA = K.CD_EMPRESA
            AND M.CD_CCUSTO  = K.CD_CCUSTO
        JOIN UBANDVEST.CTP_PLANCTA T
            ON T.NR_PLANO    = K.NR_PLANO
            AND T.NR_SEQCTA  = K.NR_SEQCTA
            AND T.TP_GRUPO   = 'R'
        ORDER BY
            T.CD_CONTA, 
            T.NR_REDUZIDO, 
            K.CD_EMPRESA, 
            K.CD_CCUSTO
        """
    return sql

def sql_balanco_cts(empresa: str, exercicio: int, dt_ini: str, dt_fim: str, grupos: str = 'A', pool: int = 7, plano: int = 7):
    ###funcao monta o sql para analise das contas do ativo do balanco
    #
    #empresa = empresa #"6, 7"
    #grupos = grupos #'A, P'
    #exercicio = exercicio
    #dt_ini = dt_ini #'2025-12-1'
    #dt_fim = dt_fim #'2025-12-31'
    # o filtro 99 e para que seja filtrado toda as empresa
    # ou colocar o cod da empresa ou a combinação de empresa 

    if empresa != str(99) and pool != 1:
        filtro1 = f"{empresa}  AS P_CD_EMPRESA,"
        filtro2 = f"AND I.CD_EMPRESA = P.P_CD_EMPRESA"
        filtro3 = f"AND P.P_CD_EMPRESA = S.CD_EMPRESA"
    else:
        filtro1 = ""
        filtro2 = ""
        filtro3 = ""

    sql = f"""
    WITH PARAMS AS (
    SELECT
        {pool}      AS P_CD_POOL,
        {filtro1}
        {plano}     AS P_NR_PLANO,
        {exercicio} AS P_NR_EXERCICIO,
        1    AS P_CD_SALDO,
        DATE '{dt_ini}' AS P_DT_INI,
        DATE '{dt_fim}' AS P_DT_FIM_EXCL,      
        DATE '2024-12-31' AS P_DT_SALDO_REF
    FROM dual
),
MOV_SEM AS (
    SELECT
        I.NR_PLANO, I.NR_SEQCTA, I.CD_EMPRESA, I.CD_CCUSTO,
        SUM(CASE WHEN I.TP_SINAL = 'D' THEN I.VL_LANCAMENTO ELSE 0 END) AS DEBITO,
        SUM(CASE WHEN I.TP_SINAL = 'C' THEN I.VL_LANCAMENTO ELSE 0 END) AS CREDITO
    FROM UBANDVEST.CTP_LCTOC C
    JOIN UBANDVEST.CTP_LCTOI I ON I.CD_POOL = C.CD_POOL AND I.NR_EXERCICIO = C.NR_EXERCICIO AND I.NR_LANCAMENTO = C.NR_LANCAMENTO
    JOIN PARAMS P ON P.P_CD_POOL = C.CD_POOL 
                 AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
                 {filtro2}
                 AND I.NR_PLANO = P.P_NR_PLANO
    WHERE C.CD_SALDO = (SELECT P_CD_SALDO FROM PARAMS)
      AND C.TP_ORIGEM <> 2                     
      AND C.TP_SITUACAO = 4                
      AND C.DT_LANCAMENTO BETWEEN (SELECT P_DT_INI FROM PARAMS) AND (SELECT P_DT_FIM_EXCL FROM PARAMS)
    GROUP BY I.NR_PLANO, I.NR_SEQCTA, I.CD_EMPRESA, I.CD_CCUSTO
),
SALDO_INICIAL AS (
    SELECT
        S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO,
        SUM(CASE WHEN S.TP_SINAL = 'D' THEN S.VL_SALDO ELSE -S.VL_SALDO END) AS SALDO_INICIAL
    FROM UBANDVEST.CTP_CTASALDO S
    JOIN PARAMS P ON P.P_CD_POOL = S.CD_POOL 
                 {filtro3} 
                 AND P.P_NR_EXERCICIO = S.NR_EXERCICIO 
                 AND P.P_NR_PLANO = S.NR_PLANO
    WHERE S.CD_SALDO = P.P_CD_SALDO
      AND S.DT_SALDO = P.P_DT_SALDO_REF
    GROUP BY S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
),
KEYS AS (
    SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
    UNION
    SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
)
SELECT
    T.CD_CONTA, T.NR_REDUZIDO, T.DS_CONTA, K.CD_EMPRESA, K.CD_CCUSTO,
    NVL(S.SALDO_INICIAL, 0) AS SALDO_INICIAL,
    NVL(M.DEBITO, 0) AS DEBITO,
    NVL(M.CREDITO, 0) AS CREDITO,
    (NVL(S.SALDO_INICIAL, 0) + NVL(M.DEBITO, 0) - NVL(M.CREDITO, 0)) AS SALDO_FINAL
FROM KEYS K
LEFT JOIN SALDO_INICIAL S ON S.NR_PLANO = K.NR_PLANO AND S.NR_SEQCTA = K.NR_SEQCTA AND S.CD_EMPRESA = K.CD_EMPRESA AND S.CD_CCUSTO = K.CD_CCUSTO
LEFT JOIN MOV_SEM M ON M.NR_PLANO = K.NR_PLANO AND M.NR_SEQCTA = K.NR_SEQCTA AND M.CD_EMPRESA = K.CD_EMPRESA AND M.CD_CCUSTO = K.CD_CCUSTO
JOIN UBANDVEST.CTP_PLANCTA T ON T.NR_PLANO = K.NR_PLANO AND T.NR_SEQCTA = K.NR_SEQCTA
WHERE T.TP_GRUPO IN ('A', 'P', 'R')
ORDER BY T.CD_CONTA, K.CD_EMPRESA
"""
    sql = f"""
WITH PARAMS AS (
    SELECT
        {pool}      AS P_CD_POOL,
        {filtro1}
        {plano}     AS P_NR_PLANO,
        {exercicio} AS P_NR_EXERCICIO,
        1           AS P_CD_SALDO,
        DATE '{dt_ini}'     AS P_DT_INI,
        DATE '{dt_fim}' + 1 AS P_DT_FIM_EXCL,
        DATE '2024-12-31'   AS P_DT_SALDO_REF
    FROM dual
),

PLANO AS (
    SELECT
        T.NR_PLANO,
        T.NR_SEQCTA,
        TO_CHAR(T.CD_CONTA) AS CD_CONTA,
        T.NR_REDUZIDO,
        T.DS_CONTA,
        T.TP_GRUPO,
        T.TP_NATSALDO,
        LENGTH(TO_CHAR(T.CD_CONTA)) AS NIVEL
    FROM UBANDVEST.VR_CTP_PLANCTA T
    JOIN PARAMS P
      ON P.P_NR_PLANO = T.NR_PLANO
    WHERE T.TP_GRUPO IN ('A', 'P', 'R')
),

MOV_CC AS (
    SELECT
        I.NR_PLANO,
        I.NR_SEQCTA,
        I.CD_EMPRESA,
        NVL(I.CD_CCUSTO, 0) AS CD_CCUSTO,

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
     AND I.NR_PLANO       = P.P_NR_PLANO
     {filtro2}

    JOIN PLANO PL
      ON PL.NR_PLANO  = I.NR_PLANO
     AND PL.NR_SEQCTA = I.NR_SEQCTA

    WHERE C.CD_SALDO = P.P_CD_SALDO
      AND C.TP_ORIGEM <> 2
      AND C.TP_SITUACAO = 4
      AND C.DT_LANCAMENTO >= P.P_DT_INI
      AND C.DT_LANCAMENTO <  P.P_DT_FIM_EXCL

    GROUP BY
        I.NR_PLANO,
        I.NR_SEQCTA,
        I.CD_EMPRESA,
        NVL(I.CD_CCUSTO, 0)
),

SALDO_CC AS (
    SELECT
        S.NR_PLANO,
        S.NR_SEQCTA,
        S.CD_EMPRESA,
        NVL(S.CD_CCUSTO, 0) AS CD_CCUSTO,

        SUM(
            CASE
                WHEN S.TP_SINAL = 'D' THEN S.VL_SALDO
                ELSE -S.VL_SALDO
            END
        ) AS SALDO_INICIAL

    FROM UBANDVEST.CTP_CTASALDO S

    JOIN PARAMS P
      ON P.P_CD_POOL      = S.CD_POOL
     AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
     AND P.P_NR_PLANO     = S.NR_PLANO
     {filtro3}

    JOIN PLANO PL
      ON PL.NR_PLANO  = S.NR_PLANO
     AND PL.NR_SEQCTA = S.NR_SEQCTA

    WHERE S.CD_SALDO = P.P_CD_SALDO
      AND S.DT_SALDO = P.P_DT_SALDO_REF

    GROUP BY
        S.NR_PLANO,
        S.NR_SEQCTA,
        S.CD_EMPRESA,
        NVL(S.CD_CCUSTO, 0)
),

KEYS_CC AS (
    SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_CC
    UNION
    SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_CC
),

BASE_CC AS (
    SELECT
        K.NR_PLANO,
        K.NR_SEQCTA,
        K.CD_EMPRESA,
        K.CD_CCUSTO,

        NVL(S.SALDO_INICIAL, 0) AS SALDO_INICIAL,
        NVL(M.DEBITO, 0)        AS DEBITO,
        NVL(M.CREDITO, 0)       AS CREDITO,

        NVL(S.SALDO_INICIAL, 0)
        + NVL(M.DEBITO, 0)
        - NVL(M.CREDITO, 0) AS SALDO_FINAL

    FROM KEYS_CC K

    LEFT JOIN SALDO_CC S
      ON S.NR_PLANO   = K.NR_PLANO
     AND S.NR_SEQCTA  = K.NR_SEQCTA
     AND S.CD_EMPRESA = K.CD_EMPRESA
     AND S.CD_CCUSTO  = K.CD_CCUSTO

    LEFT JOIN MOV_CC M
      ON M.NR_PLANO   = K.NR_PLANO
     AND M.NR_SEQCTA  = K.NR_SEQCTA
     AND M.CD_EMPRESA = K.CD_EMPRESA
     AND M.CD_CCUSTO  = K.CD_CCUSTO
),

BASE_CONTA_EMPRESA AS (
    SELECT
        B.NR_PLANO,
        B.NR_SEQCTA,
        B.CD_EMPRESA,

        SUM(B.SALDO_INICIAL) AS SALDO_INICIAL,
        SUM(B.DEBITO)        AS DEBITO,
        SUM(B.CREDITO)       AS CREDITO,
        SUM(B.SALDO_FINAL)   AS SALDO_FINAL

    FROM BASE_CC B

    GROUP BY
        B.NR_PLANO,
        B.NR_SEQCTA,
        B.CD_EMPRESA
),

BASE_CONTABIL AS (
    SELECT
        P.NR_PLANO,
        P.NR_SEQCTA,
        P.CD_CONTA,
        P.NR_REDUZIDO,
        P.DS_CONTA,
        P.TP_GRUPO,
        P.TP_NATSALDO,
        P.NIVEL,
        B.CD_EMPRESA,
        B.SALDO_INICIAL,
        B.DEBITO,
        B.CREDITO,
        B.SALDO_FINAL

    FROM BASE_CONTA_EMPRESA B

    JOIN PLANO P
      ON P.NR_PLANO  = B.NR_PLANO
     AND P.NR_SEQCTA = B.NR_SEQCTA
),

LINHAS_ANALITICAS AS (
    SELECT
        CD_CONTA,
        NR_REDUZIDO,
        DS_CONTA,
        TP_GRUPO,
        TP_NATSALDO,
        CD_EMPRESA,
        SALDO_INICIAL,
        DEBITO,
        CREDITO,
        SALDO_FINAL,
        NIVEL
    FROM BASE_CONTABIL
    WHERE NIVEL = 19
),

LINHAS_SINTETICAS AS (
    SELECT
        PAI.CD_CONTA,
        PAI.NR_REDUZIDO,
        PAI.DS_CONTA,
        PAI.TP_GRUPO,
        PAI.TP_NATSALDO,

        0 AS CD_EMPRESA,

        SUM(FILHO.SALDO_INICIAL) AS SALDO_INICIAL,
        SUM(FILHO.DEBITO)        AS DEBITO,
        SUM(FILHO.CREDITO)       AS CREDITO,
        SUM(FILHO.SALDO_FINAL)   AS SALDO_FINAL,

        PAI.NIVEL

    FROM PLANO PAI

    JOIN BASE_CONTABIL FILHO
      ON FILHO.NR_PLANO = PAI.NR_PLANO
     AND (
            FILHO.CD_CONTA = PAI.CD_CONTA
         OR FILHO.CD_CONTA LIKE PAI.CD_CONTA || '.%'
     )

    WHERE PAI.NIVEL < 19

    GROUP BY
        PAI.CD_CONTA,
        PAI.NR_REDUZIDO,
        PAI.DS_CONTA,
        PAI.TP_GRUPO,
        PAI.TP_NATSALDO,
        PAI.NIVEL
)

SELECT
    CD_CONTA    AS CONTA,
    NR_REDUZIDO AS REDUZIDO,
    DS_CONTA    AS DESCRICAO,
    TP_GRUPO,
    TP_NATSALDO,
    CD_EMPRESA  AS EMP,

    ROUND(SALDO_INICIAL, 2) AS SALDO_INICIAL,
    ROUND(DEBITO, 2)        AS DEBITO,
    ROUND(CREDITO, 2)       AS CREDITO,
    ROUND(SALDO_FINAL, 2)   AS SALDO_FINAL,

    NIVEL

FROM (
    SELECT * FROM LINHAS_SINTETICAS
    UNION ALL
    SELECT * FROM LINHAS_ANALITICAS
)

ORDER BY
    CD_CONTA,
    CASE WHEN CD_EMPRESA = 0 THEN 0 ELSE 1 END,
    CD_EMPRESA
    """
    

    return sql

def sql_plano_contas(plano: int = 7):
    sql = f"""
        SELECT DS_CONTA, CD_CONTA, CD_NIVEL, NR_REDUZIDO, TP_GRUPO, TP_NATSALDO
        FROM UBANDVEST.VR_CTP_PLANCTA vcp 
        WHERE vcp.NR_PLANO = {plano}
    """
    return sql

def sql_plano_contas_resultado(plano: int = 7) -> str:
    sql = f"""
        SELECT DS_CONTA, CD_CONTA, CD_NIVEL, NR_REDUZIDO, TP_GRUPO, TP_NATSALDO
        FROM UBANDVEST.VR_CTP_PLANCTA vcp 
        WHERE vcp.NR_PLANO = {plano}
        AND vcp.TP_GRUPO = 'R'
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
    
def sql_db_frota_get_telemetria_veiculo(id_veiculo: int, mes: int, ano: int) -> str:
    "Funcao para criar o sql da consulta no banco para pegar dados da telemitria do veiculo"
    "Arg: id_veiculo: _int_ numero do id do veiculo no banco de dados coluna(api_veciculo_id)"
    "Arg: mes: _int_ numero do mes referente a consulta no banco de dados"
    "Arg: ano: _int_ numero do ano referente a consulta no banco de dados"
    
    sql = f"""
    SELECT 
        data_ref,
        ano,
        mes,
        vel_picos,
        vel_distancia_km,
        vel_maxima_kmh,
        vel_tempo_seg,
        vel_media_kmh,
        par_qtd,
        par_media_kmh,
        par_total_seg,
        par_descanso_seg,
        tc_km_rodados,
        tc_inicio_viagem,
        tc_fim_viagem,
        tc_hora_conducao_diaria_seg,
        tc_hora_conducao_semanal_seg
        
    FROM frota_telemetria_diaria 
    WHERE  api_veiculo_id = {id_veiculo} AND ano = {ano} AND mes = {mes}
    """

    return sql
    
def sql_telemtria_top_5(data_ini, data_fim, tipo: str = "TOP") -> str:
    "Intervalo de datas para pesquisa, tipo TOP ou DOWN"
    
    sql = f"""
    SELECT
        ft.api_veiculo_id,
        fv.placa,
        fv.modelo,
        ROUND(SUM(ft.tc_km_rodados), 2)                                  AS total_km_rodado,
        SUM(CASE WHEN ft.tc_km_rodados > 0 THEN 1 ELSE 0 END)            AS dias_ativo,
        ROUND(AVG(CASE WHEN ft.tc_km_rodados > 0 THEN ft.tc_km_rodados END), 2)
                                                                         AS media_km_dias_ativos,
        ROUND(MAX(ft.tc_km_rodados), 2)                                  AS maior_km_dia
    FROM frota_telemetria_diaria as ft
    LEFT JOIN frota_veiculo as fv ON ft.api_veiculo_id = fv.api_veiculo_id
    WHERE ft.DATA_REF BETWEEN '{data_ini}' AND '{data_fim}'
    GROUP BY ft.api_veiculo_id
    ORDER BY total_km_rodado {'DESC' if tipo == 'TOP' else 'ASC'}
    """
    #LIMIT 5
    return sql

def total_km_rodado_periodo(data_ini, data_fim) -> str:
    "Retorna o total de KM rodado no periodo selecionado"
    sql = F"""
    SELECT
        ROUND(SUM(ft.tc_km_rodados), 2)                                  AS total_km_rodado,
        SUM(CASE WHEN ft.tc_km_rodados > 0 THEN 1 ELSE 0 END)            AS dias_ativo,
        ROUND(AVG(CASE WHEN ft.tc_km_rodados > 0 THEN ft.tc_km_rodados END), 2)
                                                                         AS media_km_dias_ativos,
        ROUND(MAX(ft.tc_km_rodados), 2)                                  AS maior_km_dia
    FROM frota_telemetria_diaria as ft
    LEFT JOIN frota_veiculo as fv ON ft.api_veiculo_id = fv.api_veiculo_id
    WHERE ft.DATA_REF BETWEEN '{data_ini}' AND '{data_fim}'
    GROUP BY ft.api_veiculo_id
    """

def sql_telemetria_periodo(placa, dt_ini, dt_fim) -> str:
    sql = f"""
    select * from frota_telemetria_diaria fd
    join frota_veiculo fv on fd.api_veiculo_id  = fv.api_veiculo_id 
    where fv.placa  = '{placa}' 
        and data_ref BETWEEN '{dt_ini}' and '{dt_fim}'
    """
    return sql
    
def sql_dre_resultado_cmv(empresa: str, exercicio: int, dt_ini: str, dt_fim: str, grupos: str = 'R', pool: int = 7, plano: int = 7) -> str:
    ###funcao monta o sql para analise do dre blodo do CMV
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
                {pool}            AS P_CD_POOL,
                {empresa}         AS P_CD_EMPRESA,
                {plano}           AS P_NR_PLANO,
                {exercicio}       AS P_NR_EXERCICIO,
                1                 AS P_CD_SALDO,
                DATE '{dt_ini}'   AS P_DT_INI,
                DATE '{dt_fim}'   AS P_DT_FIM_EXCL,      
                DATE '2024-12-31' AS P_DT_SALDO_REF,    
                '{grupos}'        AS P_GRUPOS 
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
            ON I.CD_POOL         = C.CD_POOL
            AND I.NR_EXERCICIO   = C.NR_EXERCICIO
            AND I.NR_LANCAMENTO  = C.NR_LANCAMENTO
            JOIN PARAMS P
            ON P.P_CD_POOL       = C.CD_POOL
            AND P.P_NR_EXERCICIO = C.NR_EXERCICIO
            WHERE C.CD_SALDO     = (SELECT P_CD_SALDO FROM PARAMS)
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
                ON P.P_CD_POOL       = S.CD_POOL
                AND P.P_CD_EMPRESA   = S.CD_EMPRESA
                AND P.P_NR_EXERCICIO = S.NR_EXERCICIO
                AND P.P_NR_PLANO     = S.NR_PLANO
            WHERE S.CD_SALDO         = (SELECT P_CD_SALDO FROM PARAMS)
                AND S.DT_SALDO       = (SELECT P_DT_SALDO_REF FROM PARAMS)
            GROUP BY
                S.NR_PLANO, S.NR_SEQCTA, S.CD_EMPRESA, S.CD_CCUSTO
        ),

        KEYS AS (
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM MOV_SEM
            UNION
            SELECT NR_PLANO, NR_SEQCTA, CD_EMPRESA, CD_CCUSTO FROM SALDO_INICIAL
        )

        SELECT
            T.CD_CONTA             AS CONTA,
            T.NR_REDUZIDO          AS REDUZIDO,
            T.DS_CONTA             AS DESCRICAO,
            K.CD_EMPRESA           AS EMPRESA,
            K.CD_CCUSTO            AS C_CUSTO,
            NVL(S.SALDO_INICIAL,0) AS SALDO_INICIAL,
            NVL(M.DEBITO,0)        AS DEBITO,
            NVL(M.CREDITO,0)       AS CREDITO,
            NVL(S.SALDO_INICIAL,0) + NVL(M.DEBITO,0) - NVL(M.CREDITO,0) AS SALDO_FINAL
        FROM KEYS K
        LEFT JOIN SALDO_INICIAL S
            ON S.NR_PLANO    = K.NR_PLANO
            AND S.NR_SEQCTA  = K.NR_SEQCTA
            AND S.CD_EMPRESA = K.CD_EMPRESA
            AND S.CD_CCUSTO  = K.CD_CCUSTO
        LEFT JOIN MOV_SEM M
            ON M.NR_PLANO    = K.NR_PLANO
            AND M.NR_SEQCTA  = K.NR_SEQCTA
            AND M.CD_EMPRESA = K.CD_EMPRESA
            AND M.CD_CCUSTO  = K.CD_CCUSTO
        JOIN UBANDVEST.CTP_PLANCTA T
            ON T.NR_PLANO    = K.NR_PLANO
            AND T.NR_SEQCTA  = K.NR_SEQCTA
            AND T.TP_GRUPO   = 'R'
        WHERE
            (
                TRIM(T.CD_CONTA) = '4.1.01'
                OR TRIM(T.CD_CONTA) LIKE '4.1.01.%'
                OR TRIM(T.CD_CONTA) = '4.1.02'
                OR TRIM(T.CD_CONTA) LIKE '4.1.02.%'
            )

        ORDER BY
            T.CD_CONTA, 
            T.NR_REDUZIDO, 
            K.CD_EMPRESA, 
            K.CD_CCUSTO
    """

    return sql     
    
def consultar_nfe_periodo(data_ini, data_fim) -> str:
    sql = f"""
    SELECT * FROM nfe_documentos WHERE DATE(DH_EMISSAO) BETWEEN '{data_ini}' AND '{data_fim}'
    """
    
    return sql

def consultar_nfse_periodo(data_ini, data_fim) -> str:
    sql = f"""
    SELECT * FROM nfse_documentos WHERE DATE(DATA_EMISSAO) BETWEEN '{data_ini}' AND '{data_fim}'
    """
    
    return sql

def consulta_lancamento_nota_financeiro_sge(cnpj: str, numero_nota: int) -> str:
    """
    Funcao monta o sql para conulta no banco de dados delta
    args:
        cnpj: str
        numero_nota: int
    """
    
    sql = f"""
SELECT
    G.CD_FILIAL,
    G.CD_FORNECEDOR,
    F.DN_RAZAO AS FORNECEDOR,
    F.DN_FANTASIA,
    F.CD_CGCCPF AS CNPJ_CPF,

    G.NR_NOTA_FISCAL,
    G.CD_SERIE_NF,

    G.CD_TP_TITULO,
    G.NR_TITULO,
    G.CD_SERIE AS PARCELA,

    G.DT_EMISSAO,
    G.DT_VENCIMENTO,

    G.VL_ORIG_TITULO,
    G.VL_TITULO,
    G.VL_PAGO,

    G.RECNUM

FROM [softdata].[dbo].[GE054] AS G

INNER JOIN [DELTA].[dbo].[vx_fornecedores] AS F
    ON F.CD_FILIAL = G.CD_FILIAL
   AND F.CD_FORNECEDOR = G.CD_FORNECEDOR

WHERE
(
    G.NR_NOTA_FISCAL = {numero_nota}

    OR

    (
        ISNULL(G.NR_NOTA_FISCAL, 0) = 0
        AND G.NR_TITULO = {numero_nota}
    )
)

AND REPLACE(
        REPLACE(
            REPLACE(
                REPLACE(
                    LTRIM(RTRIM(CAST(F.CD_CGCCPF AS VARCHAR(30)))),
                    '.', ''
                ),
                '/', ''
            ),
            '-', ''
        ),
        ' ', ''
    ) = CAST({cnpj} AS VARCHAR(30));
    """
    
    return sql

def consulta_lancamento_nota_financeiro_sge_lote(
    notas: list[dict[str, Any]]
) -> tuple[str, dict]:

    if not notas:
        raise ValueError(
            "A lista de notas não pode estar vazia."
        )

    selects = []
    params = {}

    # ========================================================
    # MONTA A LISTA DE NOTAS PARA A CTE
    # ========================================================

    for i, nota in enumerate(notas):

        # ----------------------------------------------------
        # ORDEM
        # ----------------------------------------------------

        try:
            ordem = int(nota["ordem"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(
                f"Ordem inválida no item {i}: "
                f"{nota.get('ordem')}"
            )

        # ----------------------------------------------------
        # NORMALIZA CNPJ
        #
        # Exemplo:
        # 06.019.730/0001-10
        # ->
        # 06019730000110
        #
        # O valor continua sendo STRING para preservar
        # zeros à esquerda.
        # ----------------------------------------------------

        cnpj = re.sub(
            r"\D",
            "",
            str(nota.get("cnpj", ""))
        )

        if len(cnpj) != 14:
            raise ValueError(
                f"CNPJ inválido na ordem {ordem}: "
                f"{nota.get('cnpj')}"
            )

        # ----------------------------------------------------
        # NORMALIZA NÚMERO DA NOTA
        #
        # IMPORTANTE:
        # No SGE o número informado será pesquisado
        # EXCLUSIVAMENTE no campo GE054.NR_TITULO.
        # ----------------------------------------------------

        try:
            numero_nota = int(
                str(
                    nota["numero_nota"]
                ).strip()
            )
        except (KeyError, TypeError, ValueError):
            raise ValueError(
                f"Número da nota inválido na ordem {ordem}: "
                f"{nota.get('numero_nota')}"
            )

        if numero_nota < 0:
            raise ValueError(
                f"Número da nota inválido na ordem {ordem}: "
                f"{nota.get('numero_nota')}"
            )

        # ----------------------------------------------------
        # SELECT INDIVIDUAL DA CTE
        #
        # RIGHT + zeros garante 14 posições mesmo se,
        # por algum motivo, o parâmetro chegar ao SQL
        # sem o zero inicial.
        #
        # Exemplo:
        # 6019730000110
        # ->
        # 06019730000110
        # ----------------------------------------------------

        selects.append(
            f"""
            SELECT
                :ordem_{i} AS ORDEM,

                RIGHT(
                    '00000000000000' +
                    LTRIM(
                        RTRIM(
                            CAST(
                                :cnpj_{i}
                                AS VARCHAR(30)
                            )
                        )
                    ),
                    14
                ) AS CNPJ,

                :numero_nota_{i} AS NUMERO_NOTA
            """
        )

        # ----------------------------------------------------
        # PARÂMETROS
        # ----------------------------------------------------

        params[f"ordem_{i}"] = ordem

        # Mantém explicitamente como string
        # para preservar zero à esquerda.
        params[f"cnpj_{i}"] = str(cnpj)

        params[f"numero_nota_{i}"] = numero_nota

    # ========================================================
    # UNE TODOS OS SELECTS DA CTE
    # ========================================================

    notas_sql = "\nUNION ALL\n".join(
        selects
    )

    # ========================================================
    # SQL PRINCIPAL
    # ========================================================

    sql = f"""
    WITH NOTAS_CONSULTA AS (

        {notas_sql}

    ),

    FORNECEDORES AS (

        SELECT
            F.CD_FILIAL,
            F.CD_FORNECEDOR,
            F.DN_RAZAO,
            F.DN_FANTASIA,
            F.CD_CGCCPF,

            -- ===============================================
            -- NORMALIZA CNPJ DO CADASTRO DO SGE
            --
            -- Exemplo:
            -- 06.019.730/0001-10
            -- ->
            -- 06019730000110
            --
            -- RIGHT garante sempre 14 posições.
            -- ===============================================

            RIGHT(
                '00000000000000' +

                REPLACE(
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                LTRIM(
                                    RTRIM(
                                        CAST(
                                            F.CD_CGCCPF
                                            AS VARCHAR(30)
                                        )
                                    )
                                ),
                                '.',
                                ''
                            ),
                            '/',
                            ''
                        ),
                        '-',
                        ''
                    ),
                    ' ',
                    ''
                ),

                14
            ) AS CNPJ_NORMALIZADO

        FROM [DELTA].[dbo].[vx_fornecedores] AS F
    )

    SELECT

        -- ===================================================
        -- IDENTIFICAÇÃO DA SOLICITAÇÃO
        -- ===================================================

        N.ORDEM,

        N.CNPJ
            AS CNPJ_CONSULTA,

        N.NUMERO_NOTA
            AS NUMERO_NOTA_CONSULTA,

        -- ===================================================
        -- STATUS
        -- ===================================================

        CASE
            WHEN G.RECNUM IS NULL
                THEN 0
            ELSE 1
        END AS ENCONTRADO,

        -- ===================================================
        -- FILIAL / FORNECEDOR
        -- ===================================================

        G.CD_FILIAL,

        G.CD_FORNECEDOR,

        F.DN_RAZAO
            AS FORNECEDOR,

        F.DN_FANTASIA,

        F.CD_CGCCPF
            AS CNPJ_CPF,

        -- ===================================================
        -- DOCUMENTO LOCALIZADO
        --
        -- REGRA DEFINIDA PARA O SGE:
        --
        -- O número recebido como numero_nota é pesquisado
        -- EXCLUSIVAMENTE em GE054.NR_TITULO.
        -- ===================================================

        G.NR_TITULO
            AS NR_DOCUMENTO,

        -- ===================================================
        -- CAMPOS ORIGINAIS DO SGE
        --
        -- NR_NOTA_FISCAL é apenas informativo.
        -- NÃO participa da pesquisa.
        -- ===================================================

        G.NR_NOTA_FISCAL,

        G.NR_TITULO,

        CASE
            WHEN G.RECNUM IS NULL
                THEN NULL
            ELSE 'NR_TITULO'
        END AS CAMPO_LOCALIZADO,

        -- ===================================================
        -- DEMAIS INFORMAÇÕES
        -- ===================================================

        G.CD_SERIE_NF,

        G.CD_TP_TITULO,

        G.CD_SERIE
            AS PARCELA,

        G.DT_EMISSAO,

        G.DT_VENCIMENTO,

        G.VL_ORIG_TITULO,

        G.VL_TITULO,

        G.VL_PAGO,

        G.RECNUM

    FROM NOTAS_CONSULTA AS N

    -- =======================================================
    -- LOCALIZA FORNECEDOR PELO CNPJ
    --
    -- Tanto N.CNPJ quanto F.CNPJ_NORMALIZADO possuem
    -- exatamente 14 posições.
    --
    -- Isso protege CNPJs iniciados por zero.
    -- =======================================================

    LEFT JOIN FORNECEDORES AS F
        ON F.CNPJ_NORMALIZADO = N.CNPJ

    -- =======================================================
    -- LOCALIZA LANÇAMENTO FINANCEIRO
    --
    -- IMPORTANTE:
    --
    -- Pesquisa SOMENTE:
    --
    --     GE054.NR_TITULO = número informado
    --
    -- NR_NOTA_FISCAL NÃO participa da condição.
    -- =======================================================

    LEFT JOIN [softdata].[dbo].[GE054] AS G
        ON G.CD_FILIAL = F.CD_FILIAL
       AND G.CD_FORNECEDOR = F.CD_FORNECEDOR
       AND G.NR_TITULO = N.NUMERO_NOTA

    ORDER BY
        N.ORDEM,
        G.CD_FILIAL,
        G.NR_TITULO,
        G.CD_SERIE;
    """

    # ========================================================
    # RETORNO
    # ========================================================

    return sql, params
    
def consulta_lancamento_nota_financeiro_totvs(cnpj: str, numero_nota: int) -> str:
    "Consulta no oracle/totvs se existe registro da nota no financeiro"
    sql = f"""
    SELECT DISTINCT
        F.CD_EMPRESA,
        F.CD_PESSOA AS CD_FORNECEDOR,
        P.NM_PESSOA AS RAZAO_SOCIAL,
        TRIM(PJ.NR_CNPJ) AS CNPJ,

        F.NR_NF,
        F.CD_SERIE,
        F.DT_EMISSAO,

        F.CD_EMPFAT,
        F.NR_FATURA,
        F.DT_FATURA

    FROM UBANDVEST.V_FIS_ITEMIMP F

    INNER JOIN UBANDVEST.PES_PESSOA P
        ON P.CD_PESSOA = F.CD_PESSOA

    INNER JOIN UBANDVEST.PES_PESJURIDICA PJ
        ON PJ.CD_PESSOA = F.CD_PESSOA

    WHERE F.CD_EMPRESA IN (1,2,3,4,5,6,7,8)
    AND F.NR_NF = {numero_nota}
    AND TRIM(PJ.NR_CNPJ) = '{cnpj}'

    ORDER BY F.CD_EMPRESA,
            F.NR_FATURA
    """
        
    return sql

def consulta_lancamento_nota_financeiro_totvs_lote(notas: list[dict]) -> str:
    """
    Consulta no Oracle/TOTVS várias notas de uma única vez.

    Entrada esperada:
    [
        {"cnpj": "12345678000190", "numero_nota": 12345},
        {"cnpj": "98765432000110", "numero_nota": 67890},
    ]
    """

    if not notas:
        raise ValueError("A lista de notas não pode estar vazia.")

    consultas = []

    for nota in notas:
        cnpj = str(nota["cnpj"]).strip()
        numero_nota = int(nota["numero_nota"])

        consultas.append(
            f"""
            SELECT
                '{cnpj}' AS CNPJ,
                {numero_nota} AS NR_NF
            FROM DUAL
            """
        )

    lote_sql = "\nUNION ALL\n".join(consultas)

    sql = f"""
    WITH NOTAS_CONSULTA AS (
        {lote_sql}
    )

    SELECT DISTINCT
        F.CD_EMPRESA,
        F.CD_PESSOA AS CD_FORNECEDOR,
        P.NM_PESSOA AS RAZAO_SOCIAL,
        TRIM(PJ.NR_CNPJ) AS CNPJ,

        F.NR_NF,
        F.CD_SERIE,
        F.DT_EMISSAO,

        F.CD_EMPFAT,
        F.NR_FATURA,
        F.DT_FATURA

    FROM UBANDVEST.V_FIS_ITEMIMP F

    INNER JOIN UBANDVEST.PES_PESSOA P
        ON P.CD_PESSOA = F.CD_PESSOA

    INNER JOIN UBANDVEST.PES_PESJURIDICA PJ
        ON PJ.CD_PESSOA = F.CD_PESSOA

    INNER JOIN NOTAS_CONSULTA N
        ON N.NR_NF = F.NR_NF
       AND N.CNPJ = TRIM(PJ.NR_CNPJ)

    WHERE F.CD_EMPRESA IN (1,2,3,4,5,6,7,8)

    ORDER BY
        F.CD_EMPRESA,
        F.NR_NF,
        F.NR_FATURA
    """

    return sql   

def consulta_estrutura_dre(id_: int = 1) -> str:
    return f"""
    SELECT
        cc.classificacao_id,
        cc.conta_erp_id,
        cc.versao,
        cc.vigencia_inicio,
        cc.vigencia_fim,
        cc.status,

        cd.dre_estrutura_id,
        cd.dre_linha_id

    FROM ger_classificacao_conta cc

    JOIN ger_classificacao_dre cd
        ON cd.classificacao_id = cc.classificacao_id

    WHERE
        cd.dre_estrutura_id = {id_}
        AND cc.status = 'ATIVA'
    """

def consulta_estrutura_dre_linhas(id_) -> str:
    sql = f"""
    SELECT
        dre_linha_id,
        dre_linha_pai_id,
        codigo,
        nome,
        nivel,
        ordem_exibicao,
        tipo_linha,
        aceita_classificacao
    FROM ger_dre_linha
    WHERE
        dre_estrutura_id = {id_}
        AND ativo = 1
    ORDER BY ordem_exibicao
    """
    return sql

def consulta_transferencias_recebidas(exercicio, dt_ini, dt_fim) -> str:
  
    sql = f"""
    WITH CONTABIL_RAW AS
    (
        SELECT
            C.CD_EMPRESA,
            TRUNC(C.DT_LANCAMENTO) AS DT_LANCAMENTO,
            C.NR_LANCAMENTO,
            C.NR_ITEM,
            C.VL_LANCAMENTO,
            C.DS_COMPLEMENTO,

            TO_NUMBER(
                REGEXP_SUBSTR(
                    C.DS_COMPLEMENTO,
                    'NF[[:space:]]+([0-9]+)',
                    1,
                    1,
                    NULL,
                    1
                )
            ) AS NR_NF

        FROM UBANDVEST.V_CTP_LCTOICONV C

        WHERE C.NR_EXERCICIO = {exercicio}
        AND C.NR_PLANO = 7
        AND C.NR_REDUZIDO = 600567
        AND C.CD_EMPRESA IN (6,7)

        AND C.CD_SALDO = 1
        AND NVL(C.IN_ENCERRAMENTO, 'F') = 'F'

        AND C.TP_SITUACAO = 4
        AND C.TP_ORIGEM = 3

        AND C.DT_LANCAMENTO >= DATE '{dt_ini}'
        AND C.DT_LANCAMENTO <  DATE '{dt_fim}'

        AND REGEXP_LIKE(
            C.DS_COMPLEMENTO,
            'NF[[:space:]]+[0-9]+'
        )
    ),

    CONTABIL_NF AS
    (
        SELECT
            CD_EMPRESA,
            DT_LANCAMENTO,
            NR_NF,

            COUNT(*) AS QT_LANCAMENTOS,

            SUM(VL_LANCAMENTO) AS VL_600567_NF

        FROM CONTABIL_RAW

        GROUP BY
            CD_EMPRESA,
            DT_LANCAMENTO,
            NR_NF
    ),

    FISCAL_RAW AS
    (
        SELECT
            I.CD_EMPRESA,

            TRUNC(I.DT_MOVIMENTO) AS DT_MOVIMENTO,

            I.NR_NF,
            I.CD_SERIE,
            I.NR_ITEM,

            I.CD_PESSOA,
            I.CD_OPERACAO,
            I.CD_CFOP,

            I.CD_PRODUTO,
            I.CD_PRODUTONF,
            I.DS_PRODUTONF,

            I.QT_FATURADO,

            I.VL_TOTALLIQUIDO AS VL_BASE_RATEIO,

            ROW_NUMBER() OVER
            (
                PARTITION BY
                    I.CD_EMPRESA,
                    I.CD_PESSOA,
                    I.NR_NF,
                    NVL(TRIM(I.CD_SERIE), '#'),
                    I.NR_ITEM,
                    TRUNC(I.DT_MOVIMENTO)

                ORDER BY
                    I.CD_PRODUTO
            ) AS RN

        FROM UBANDVEST.V_FIS_ITEMIMP I

        WHERE I.CD_EMPRESA IN (6,7)

        AND I.TP_OPERACAO = 'E'

        AND I.CD_CFOP IN
        (
            1152,
            2152
        )

        AND I.DT_MOVIMENTO >= DATE '{dt_ini}'
        AND I.DT_MOVIMENTO <  DATE '{dt_fim}'
    ),

    ITENS AS
    (
        SELECT
            CD_EMPRESA,
            DT_MOVIMENTO,

            NR_NF,
            CD_SERIE,
            NR_ITEM,

            CD_PESSOA,
            CD_OPERACAO,
            CD_CFOP,

            CD_PRODUTO,
            CD_PRODUTONF,
            DS_PRODUTONF,

            QT_FATURADO,
            VL_BASE_RATEIO

        FROM FISCAL_RAW

        WHERE RN = 1
    ),

    MOVIMENTOS AS
    (
        SELECT
            C.CD_EMPRESA,
            C.DT_LANCAMENTO,
            C.NR_NF,

            C.QT_LANCAMENTOS,
            C.VL_600567_NF,

            I.CD_PESSOA AS CD_PESSOA_ORIGEM,

            I.CD_SERIE,
            I.NR_ITEM,

            I.CD_OPERACAO,
            I.CD_CFOP,

            I.CD_PRODUTO,
            I.CD_PRODUTONF,
            I.DS_PRODUTONF,

            I.QT_FATURADO,
            I.VL_BASE_RATEIO,

            SUM(I.VL_BASE_RATEIO) OVER
            (
                PARTITION BY
                    C.CD_EMPRESA,
                    C.DT_LANCAMENTO,
                    C.NR_NF
            ) AS VL_TOTAL_BASE_NF

        FROM CONTABIL_NF C

        INNER JOIN ITENS I
            ON I.CD_EMPRESA = C.CD_EMPRESA
        AND I.NR_NF = C.NR_NF
        AND I.DT_MOVIMENTO = C.DT_LANCAMENTO
    ),

    RATEIO AS
    (
        SELECT
            M.*,

            CASE
                WHEN NVL(M.VL_TOTAL_BASE_NF, 0) <> 0
                THEN
                    M.VL_600567_NF
                    * M.VL_BASE_RATEIO
                    / M.VL_TOTAL_BASE_NF

                ELSE 0
            END AS VL_PRODUTO_600567

        FROM MOVIMENTOS M
    ),

    CLASSIFICADO AS
    (
        SELECT
            R.*,

            CASE

                WHEN R.CD_OPERACAO IN
                (
                    306,
                    307
                )
                THEN 'COLOMBO'

                WHEN R.CD_OPERACAO IN
                (
                    498,
                    499,
                    708,
                    709
                )
                THEN 'CONTORNO'

                WHEN R.CD_OPERACAO = 536
                THEN 'BF CASA'

                WHEN R.CD_OPERACAO IN
                (
                    511,
                    560,
                    561,
                    702,
                    703,
                    721
                )
                THEN 'BANDFASHION'

                WHEN R.CD_OPERACAO IN
                (
                    707,
                    719
                )
                THEN 'ECOM SP'

                WHEN R.CD_OPERACAO = 717
                THEN 'ECOM PR'

                ELSE 'NAO IDENTIFICADA'

            END AS EMPRESA_ORIGEM,

            CASE

                WHEN R.CD_OPERACAO IN
                (
                    498,
                    499,
                    708,
                    709
                )
                THEN 5

                WHEN R.CD_OPERACAO = 717
                THEN 6

                WHEN R.CD_OPERACAO IN
                (
                    707,
                    719
                )
                THEN 7

                ELSE NULL

            END AS CD_EMPRESA_ORIGEM

        FROM RATEIO R
    ),

    PRODUTOS AS
    (
        SELECT
            CD_EMPRESA,

            CD_EMPRESA_ORIGEM,
            EMPRESA_ORIGEM,

            CD_PESSOA_ORIGEM,

            CD_PRODUTO,

            MAX(DS_PRODUTONF) AS DS_PRODUTO,

            SUM(QT_FATURADO) AS QT_RECEBIDA,

            /*
            Valor fiscal total utilizado como base de rateio.
            */
            SUM(VL_BASE_RATEIO) AS VL_BASE_FISCAL_RATEIO,

            /*
            Valor unitário médio fiscal do produto.
            */
            CASE
                WHEN NVL(SUM(QT_FATURADO), 0) <> 0
                THEN
                    SUM(VL_BASE_RATEIO)
                    / SUM(QT_FATURADO)
                ELSE 0
            END AS VL_UNITARIO_BASE_FISCAL,

            /*
            Valor total atribuído à conta 600567.
            */
            SUM(VL_PRODUTO_600567) AS VL_600567,

            /*
            Valor unitário médio contábil do produto.
            */
            CASE
                WHEN NVL(SUM(QT_FATURADO), 0) <> 0
                THEN
                    SUM(VL_PRODUTO_600567)
                    / SUM(QT_FATURADO)
                ELSE 0
            END AS VL_UNITARIO_600567,

            MIN(DT_LANCAMENTO) AS PRIMEIRO_RECEBIMENTO,

            MAX(DT_LANCAMENTO) AS ULTIMO_RECEBIMENTO

        FROM CLASSIFICADO

        GROUP BY
            CD_EMPRESA,
            CD_EMPRESA_ORIGEM,
            EMPRESA_ORIGEM,
            CD_PESSOA_ORIGEM,
            CD_PRODUTO
    )

    SELECT
        P.CD_EMPRESA AS EMPRESA_DESTINO,

        P.CD_EMPRESA_ORIGEM,
        P.EMPRESA_ORIGEM,

        P.CD_PESSOA_ORIGEM,

        P.CD_PRODUTO,
        P.DS_PRODUTO,

        P.QT_RECEBIDA,

        /*
        Valor fiscal total do produto no período.
        */
        P.VL_BASE_FISCAL_RATEIO,

        /*
        Valor fiscal médio por unidade.
        */
        P.VL_UNITARIO_BASE_FISCAL,

        /*
        Valor contábil total atribuído à conta 600567.
        */
        P.VL_600567,

        /*
        Valor contábil médio por unidade.
        */
        P.VL_UNITARIO_600567,

        /*
        Total da conta 600567 por empresa destino.
        */
        SUM(P.VL_600567) OVER
        (
            PARTITION BY
                P.CD_EMPRESA
        ) AS TOTAL_600567_EMPRESA,

        /*
        Total da conta 600567 por origem
        dentro da empresa destino.
        */
        SUM(P.VL_600567) OVER
        (
            PARTITION BY
                P.CD_EMPRESA,
                P.EMPRESA_ORIGEM
        ) AS TOTAL_600567_ORIGEM,

        /*
        Total geral da conta 600567.
        */
        SUM(P.VL_600567) OVER
        (
        ) AS TOTAL_600567_GERAL,

        P.PRIMEIRO_RECEBIMENTO,
        P.ULTIMO_RECEBIMENTO

    FROM PRODUTOS P

    ORDER BY
        P.CD_EMPRESA,
        P.EMPRESA_ORIGEM,
        P.VL_600567 DESC
            """
    return sql

def consultar_de_para_cod_produto_totvs_sge() -> str:
    return """
        SELECT
            CD_PRODUTO_MODA,
            DS_PRODUTO_MODA,
            CD_PRODUTO_SGE,
            DT_CADASTRO_DEPARA
        FROM
        (
            SELECT
                pc.CD_PRODUTO AS CD_PRODUTO_MODA,
                p.DS_PRODUTO AS DS_PRODUTO_MODA,
                TRIM(pc.DS_CAMPO) AS CD_PRODUTO_SGE,
                pc.DT_CADASTRO AS DT_CADASTRO_DEPARA,

                ROW_NUMBER() OVER (
                    PARTITION BY pc.CD_PRODUTO
                    ORDER BY pc.DT_CADASTRO DESC
                ) AS RN

            FROM UBANDVEST.PRD_PRDCAMPO pc

            JOIN UBANDVEST.PRD_PRODUTO p
                ON p.CD_PRODUTO = pc.CD_PRODUTO

            WHERE pc.CD_TIPOCAMPO = 50

            AND pc.CD_PRODUTO IN :codigos

            AND pc.DS_CAMPO IS NOT NULL
        )

        WHERE RN = 1
    """
 
def criar_tabela_virtual() -> str:
    sql = """
    
    CREATE TABLE #SOLICITACAO_CUSTO
    (
        ID_SOLICITACAO INT,
        EMPRESA VARCHAR(10),
        CODIGO_PRODUTO VARCHAR(50),
        ANO INT,
        MES INT
    )
    """
    return sql

def insert_lista_produtos_cpv_bf():
    return """
        INSERT INTO #SOLICITACAO_CUSTO (
            ID_SOLICITACAO,
            CODIGO_PRODUTO_ORIGINAL,
            EMPRESA,
            CODIGO_PRODUTO,
            ANO,
            MES
        )
        VALUES (
            :id_solicitacao,
            :codigo_original,
            'BF',
            :codigo_sge,
            :ano,
            :mes
        )
    """
    
def consulta_valores_cpv_bf() -> str:
    return """
        SELECT
            S.ID_SOLICITACAO,

            -- Código originalmente recebido pela API
            S.CODIGO_PRODUTO_ORIGINAL AS cd_produto,

            -- Código convertido MODA -> SGE
            S.CODIGO_PRODUTO AS cd_produto_sge,

            S.EMPRESA,

            S.ANO AS ANO_SOLICITADO,
            S.MES AS MES_SOLICITADO,

            CAST(S.ANO AS VARCHAR(4))
                + '/'
                + CAST(S.MES AS VARCHAR(2))
                AS CUSTO_REF_SOLICITADO,

            C.ID AS FP_PRECO_ID,
            C.TIPO_PRECO_ID,

            C.CUSTO_REF AS CUSTO_REF_UTILIZADO,

            C.VALOR_BASE,
            C.PRECO_FINAL,
            C.TOTAL_LIQUIDO AS CPV,
            C.PRECO_MINIMO_VENDA,

            --------------------------------------------------
            -- DE/PARA
            --------------------------------------------------
            CASE
                WHEN S.CODIGO_PRODUTO IS NULL THEN 0
                ELSE 1
            END AS DEPARA_LOCALIZADO,

            --------------------------------------------------
            -- CUSTO LOCALIZADO
            --------------------------------------------------
            CASE
                WHEN C.ID IS NULL THEN 0
                ELSE 1
            END AS CUSTO_LOCALIZADO,

            --------------------------------------------------
            -- INDICA SE UTILIZOU MÊS ANTERIOR
            --------------------------------------------------
            CASE
                WHEN C.ID IS NULL THEN NULL

                WHEN
                    C.ANO_CUSTO = S.ANO
                    AND C.MES_CUSTO = S.MES
                    THEN 0

                ELSE 1
            END AS USOU_CUSTO_ANTERIOR,

            --------------------------------------------------
            -- QUANTOS MESES VOLTOU
            --------------------------------------------------
            CASE
                WHEN C.ID IS NULL THEN NULL

                ELSE
                    (
                        (S.ANO * 12 + S.MES)
                        -
                        (C.ANO_CUSTO * 12 + C.MES_CUSTO)
                    )
            END AS MESES_FALLBACK,

            --------------------------------------------------
            -- STATUS
            --------------------------------------------------
            CASE
                WHEN S.CODIGO_PRODUTO IS NULL
                    THEN 'DE/PARA NAO LOCALIZADO'

                WHEN C.ID IS NULL
                    THEN 'CUSTO NAO LOCALIZADO'

                WHEN
                    C.ANO_CUSTO = S.ANO
                    AND C.MES_CUSTO = S.MES
                    THEN 'CUSTO DA COMPETENCIA'

                ELSE
                    'FALLBACK PARA ULTIMO CUSTO VALIDO'

            END AS STATUS_CUSTO

        FROM #SOLICITACAO_CUSTO S

        OUTER APPLY
        (
            SELECT TOP 1
                P.ID,
                P.TIPO_PRECO_ID,
                P.CUSTO_REF,
                P.VALOR_BASE,
                P.PRECO_FINAL,
                P.TOTAL_LIQUIDO,
                P.PRECO_MINIMO_VENDA,

                --------------------------------------------------
                -- EXTRAI ANO DO CUSTO_REF
                -- Ex: 2026/8 -> 2026
                --------------------------------------------------
                CAST(
                    LEFT(
                        P.CUSTO_REF,
                        CHARINDEX('/', P.CUSTO_REF) - 1
                    )
                    AS INT
                ) AS ANO_CUSTO,

                --------------------------------------------------
                -- EXTRAI MÊS DO CUSTO_REF
                -- Ex: 2026/8 -> 8
                --------------------------------------------------
                CAST(
                    SUBSTRING(
                        P.CUSTO_REF,
                        CHARINDEX('/', P.CUSTO_REF) + 1,
                        LEN(P.CUSTO_REF)
                    )
                    AS INT
                ) AS MES_CUSTO

            FROM DELTA.dbo.FP_PRECO P

            WHERE
                P.EMPRESA = S.EMPRESA

                AND RTRIM(LTRIM(P.CODIGO_PRODUTO))
                    = RTRIM(LTRIM(S.CODIGO_PRODUTO))

                --------------------------------------------------
                -- SOMENTE CUSTOS VÁLIDOS
                --------------------------------------------------
                AND ISNULL(P.VALOR_BASE, 0) > 0

                --------------------------------------------------
                -- SOMENTE COMPETÊNCIA SOLICITADA OU ANTERIOR
                --------------------------------------------------
                AND
                (
                    CAST(
                        LEFT(
                            P.CUSTO_REF,
                            CHARINDEX('/', P.CUSTO_REF) - 1
                        )
                        AS INT
                    ) * 100

                    +

                    CAST(
                        SUBSTRING(
                            P.CUSTO_REF,
                            CHARINDEX('/', P.CUSTO_REF) + 1,
                            LEN(P.CUSTO_REF)
                        )
                        AS INT
                    )
                )
                <=
                (
                    S.ANO * 100 + S.MES
                )

            --------------------------------------------------
            -- MAIS RECENTE PRIMEIRO
            --------------------------------------------------
            ORDER BY
                CAST(
                    LEFT(
                        P.CUSTO_REF,
                        CHARINDEX('/', P.CUSTO_REF) - 1
                    )
                    AS INT
                ) DESC,

                CAST(
                    SUBSTRING(
                        P.CUSTO_REF,
                        CHARINDEX('/', P.CUSTO_REF) + 1,
                        LEN(P.CUSTO_REF)
                    )
                    AS INT
                ) DESC,

                P.ID DESC

        ) C

        ORDER BY
            S.ID_SOLICITACAO;
    """

def consultar_notas_afiliados_shopee(data_consulta, cod_servicos, cnpj_excluidos):
    lista_servico_formatado = ", ".join(str(item) for item in cod_servicos)
    lista_cnpj_excluidos_formatado = ", ".join(item for item in cnpj_excluidos)
    
    return f"""
        select 
        nd.identificador_nfse,
        nd.codigo_verificacao,
        nd.numero_nfse,
        date(nd.data_emissao) as data_emissao,
        nd.cnpj_tomador,
        nd.nome_prestador,
        nd.cnpj_prestador,
        nd.valor_servicos,
        nd.valor_base_calculo,
        nd.aliquota_iss,
        nd.valor_iss,
        nd.iss_retido,
        nd.valor_pis,
        nd.valor_cofins,
        nd.valor_inss,
        nd.valor_ir,
        nd.valor_csll,
        nd.valor_liquido_nfse,
        nd.descricao_servico
    from nfse_documentos nd 
    where  nd.cnpj_tomador = 79124079000465 and nd.item_lista_servico in ({lista_servico_formatado}) 
    and  date(nd.data_emissao) = '{data_consulta}'
    and nd.cnpj_prestador not in ({lista_cnpj_excluidos_formatado})
    ORDER by data_emissao 
    """
    
def consulta_calculo_irpj_filiais(dt_ini: str, dt_fim: str, pool: int = 7, plano: int = 7):
    return """
    SELECT 

"""
