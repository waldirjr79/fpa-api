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
WHERE T.TP_GRUPO IN ('A', 'P')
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
    WHERE T.TP_GRUPO IN ('A', 'P')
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
    WHERE G.NR_NOTA_FISCAL = {numero_nota}
    AND REPLACE(
            REPLACE(
            REPLACE(
                REPLACE(CAST(F.CD_CGCCPF AS VARCHAR(30)), '.', ''),
            '/', ''),
            '-', ''),
        ' ', '') = '{cnpj}';
    """
    
    return sql
    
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
    