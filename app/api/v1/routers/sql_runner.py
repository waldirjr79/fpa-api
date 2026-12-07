import logging
import re
from typing import Literal
from uuid import uuid4

import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, InvalidRequestError, StatementError
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError
from sqlalchemy.orm import Session

from app.db.session import (
    get_db,
    get_db_my,
    get_db_sql_server,
    get_db_sql_server_softdata,
)
from app.schemas.sql_runner import SQLRunRequest, SQLRunResponse


router = APIRouter(prefix="/v1/sql", tags=["SQL"])
logger = logging.getLogger(__name__)

Engine = Literal["oracle", "mysql", "sqlserver"]

_MAX_SQL_LENGTH = 200_000
# Mantém o volume atual para os consumidores que publicam datasets completos.
_EXISTING_ROW_LIMIT = 10_000_000_000_000

_SQL_START = re.compile(r"\A(?:select|with)\b", re.IGNORECASE)
_BANNED_TOKENS = re.compile(
    r"""
    ; | -- | /\*
    | \b(?:insert|update|delete|merge|drop|alter|truncate|create|grant|revoke)\b
    | \b(?:begin|declare|execute|call)\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_ORACLE_CODE = re.compile(r"(?:ORA|DPY|DPI)-[0-9]{4,5}")
_ODBC_STATE = re.compile(r"[A-Z0-9]{5}")
_ODBC_STATE_PREFIX = re.compile(r"^\[([A-Z0-9]{5})\]")
_ODBC_NATIVE_CODE = re.compile(
    r"\(([1-9][0-9]{0,7})\)(?:\s*\(SQL[A-Za-z0-9_]+\))?"
    r"(?=\s*(?:;\s*(?:\[[A-Z0-9]{5}\]|$)|$))",
    re.IGNORECASE,
)

_NATIVE_ERRORS = {
    "oracle": {
        "ORA-00900": "SQL_SYNTAX_ERROR",
        "ORA-00904": "INVALID_COLUMN",
        "ORA-00905": "SQL_SYNTAX_ERROR",
        "ORA-00906": "SQL_SYNTAX_ERROR",
        "ORA-00907": "SQL_SYNTAX_ERROR",
        "ORA-00908": "SQL_SYNTAX_ERROR",
        "ORA-00909": "SQL_SYNTAX_ERROR",
        "ORA-00911": "SQL_SYNTAX_ERROR",
        "ORA-00917": "SQL_SYNTAX_ERROR",
        "ORA-00920": "SQL_SYNTAX_ERROR",
        "ORA-00921": "SQL_SYNTAX_ERROR",
        "ORA-00923": "SQL_SYNTAX_ERROR",
        "ORA-00928": "SQL_SYNTAX_ERROR",
        "ORA-00933": "SQL_SYNTAX_ERROR",
        "ORA-00936": "SQL_SYNTAX_ERROR",
        "ORA-00942": "OBJECT_UNAVAILABLE",
        "ORA-01008": "SQL_BIND_ERROR",
        "ORA-01012": "DB_UNAVAILABLE",
        "ORA-01031": "DB_PERMISSION_DENIED",
        "ORA-01476": "DIVISION_BY_ZERO",
        "ORA-01722": "NUMERIC_CONVERSION_ERROR",
        "ORA-01843": "DATETIME_CONVERSION_ERROR",
        "ORA-01847": "DATETIME_CONVERSION_ERROR",
        "ORA-01858": "DATETIME_CONVERSION_ERROR",
        "ORA-01861": "DATETIME_CONVERSION_ERROR",
        "ORA-03113": "DB_UNAVAILABLE",
        "ORA-03114": "DB_UNAVAILABLE",
        "ORA-12170": "DB_TIMEOUT",
        "DPY-4011": "DB_UNAVAILABLE",
        "DPY-4024": "DB_TIMEOUT",
        "DPI-1067": "DB_TIMEOUT",
    },
    "mysql": {
        "1054": "INVALID_COLUMN",
        "1064": "SQL_SYNTAX_ERROR",
        "1142": "DB_PERMISSION_DENIED",
        "1143": "DB_PERMISSION_DENIED",
        "1146": "OBJECT_UNAVAILABLE",
        "2003": "DB_UNAVAILABLE",
        "2006": "DB_UNAVAILABLE",
        "2013": "DB_UNAVAILABLE",
        "3024": "DB_TIMEOUT",
    },
    "sqlserver": {
        "102": "SQL_SYNTAX_ERROR",
        "156": "SQL_SYNTAX_ERROR",
        "207": "INVALID_COLUMN",
        "208": "OBJECT_UNAVAILABLE",
        "229": "DB_PERMISSION_DENIED",
        "241": "DATETIME_CONVERSION_ERROR",
        "245": "NUMERIC_CONVERSION_ERROR",
        "8114": "NUMERIC_CONVERSION_ERROR",
        "8134": "DIVISION_BY_ZERO",
    },
}

_ODBC_ERRORS = {
    "07001": "SQL_BIND_ERROR",
    "07002": "SQL_BIND_ERROR",
    "22007": "DATETIME_CONVERSION_ERROR",
    "22012": "DIVISION_BY_ZERO",
    "22018": "TYPE_CONVERSION_ERROR",
    "42000": "SQL_SYNTAX_OR_ACCESS_ERROR",
    "42S02": "OBJECT_UNAVAILABLE",
    "42S22": "INVALID_COLUMN",
    "HYT00": "DB_TIMEOUT",
    "HYT01": "DB_TIMEOUT",
}

_ERROR_DETAILS = {
    "SQL_STATEMENT_NOT_ALLOWED": (
        400,
        "O endpoint aceita somente consultas iniciadas por SELECT ou WITH.",
        "Envie uma única consulta de leitura.",
    ),
    "SQL_TOKEN_NOT_ALLOWED": (
        400,
        "A consulta contém um comando ou separador bloqueado.",
        "Envie uma única consulta, sem comentários nem ponto e vírgula.",
    ),
    "SQL_TOO_LARGE": (
        413,
        "A consulta excede o tamanho máximo aceito pelo endpoint.",
        f"Reduza o SQL para até {_MAX_SQL_LENGTH:,} caracteres.".replace(",", "."),
    ),
    "INVALID_COLUMN": (
        422,
        "O banco não reconheceu uma coluna ou identificador da consulta.",
        "Confira os nomes das colunas e os aliases usados nesse trecho do SQL.",
    ),
    "OBJECT_UNAVAILABLE": (
        422,
        "A tabela ou view não está disponível para esta consulta.",
        "Confira o nome, o schema e a visibilidade do objeto para a conta da API.",
    ),
    "SQL_SYNTAX_ERROR": (
        422,
        "O banco rejeitou a sintaxe da consulta.",
        "Confira o dialeto e se a consulta é válida dentro da subconsulta criada pelo endpoint.",
    ),
    "SQL_STATEMENT_ERROR": (
        422,
        "O Oracle rejeitou a instrução durante a validação da consulta.",
        "Use o código Oracle retornado para revisar a instrução, os objetos ou as expressões.",
    ),
    "SQL_SYNTAX_OR_ACCESS_ERROR": (
        422,
        "O driver informou um erro de sintaxe ou de acesso no SQL Server.",
        "Confira a sintaxe da consulta e o acesso aos objetos referenciados.",
    ),
    "NUMERIC_CONVERSION_ERROR": (
        422,
        "O banco encontrou um valor inválido ao convertê-lo para número.",
        "Confira o formato numérico, os separadores decimais e os tipos comparados no SQL.",
    ),
    "DATETIME_CONVERSION_ERROR": (
        422,
        "O banco encontrou um valor ou formato inválido ao converter uma data ou hora.",
        "Confira a validade da data e use um parâmetro tipado ou um formato de conversão explícito.",
    ),
    "TYPE_CONVERSION_ERROR": (
        422,
        "O banco não conseguiu converter um valor para o tipo esperado pela consulta.",
        "Confira os tipos e valores usados em CAST, CONVERT, comparações e junções.",
    ),
    "DIVISION_BY_ZERO": (
        422,
        "A consulta tentou dividir por zero.",
        "Confira o denominador. Use NULLIF(denominador, 0) se NULL for adequado para o seu cálculo.",
    ),
    "SQL_BIND_ERROR": (
        422,
        "Há um problema nos parâmetros da consulta.",
        "Confira os parâmetros do SQL e as chaves enviadas em params.",
    ),
    "DB_PERMISSION_DENIED": (
        403,
        "A conta da API não tem permissão para executar esta consulta.",
        "Confirme se a conta tem acesso de leitura ao objeto consultado.",
    ),
    "DB_UNAVAILABLE": (
        503,
        "A conexão com o banco falhou ou foi interrompida.",
        "Informe a indisponibilidade da origem.",
    ),
    "DB_POOL_TIMEOUT": (
        503,
        "A API excedeu o tempo de espera por uma conexão do pool.",
        "Informe que o serviço está ocupado.",
    ),
    "DB_TIMEOUT": (
        504,
        "A operação com o banco excedeu o tempo limite.",
        "Se a falha ocorreu durante a consulta, considere um período menor ou filtros mais seletivos.",
    ),
    "DB_ERROR": (
        500,
        "O banco retornou um erro sem classificação específica.",
        "Informe o código do banco e o identificador do erro para diagnóstico.",
    ),
    "INTERNAL_ERROR": (
        500,
        "A API encontrou uma falha interna ao processar a consulta.",
        "Informe o identificador do erro para diagnóstico.",
    ),
}


def _http_error(
    code: str,
    *,
    endpoint: str,
    engine: Engine,
    db_code: str | None = None,
    sqlstate: str | None = None,
    exception_type: str | None = None,
) -> HTTPException:
    status, message, hint = _ERROR_DETAILS[code]
    error_id = uuid4().hex

    logger.log(
        logging.ERROR if status >= 500 else logging.INFO,
        "sql_runner error_id=%s endpoint=%s engine=%s status=%s code=%s "
        "db_code=%s sqlstate=%s exception=%s",
        error_id,
        endpoint,
        engine,
        status,
        code,
        db_code,
        sqlstate,
        exception_type,
    )

    return HTTPException(
        status_code=status,
        detail={
            "code": code,
            "message": message,
            "hint": hint,
            "endpoint": endpoint,
            "engine": engine,
            "db_code": db_code,
            "sqlstate": sqlstate,
            "error_id": error_id,
        },
    )


def _guard_sql(sql: str, *, endpoint: str, engine: Engine) -> None:
    if len(sql) > _MAX_SQL_LENGTH:
        raise _http_error("SQL_TOO_LARGE", endpoint=endpoint, engine=engine)

    if not _SQL_START.match(sql):
        raise _http_error(
            "SQL_STATEMENT_NOT_ALLOWED", endpoint=endpoint, engine=engine
        )

    if _BANNED_TOKENS.search(sql):
        raise _http_error("SQL_TOKEN_NOT_ALLOWED", endpoint=endpoint, engine=engine)


def _driver_codes(
    exc: DBAPIError, engine: Engine
) -> tuple[str | None, str | None]:
    args = getattr(exc.orig, "args", ())
    first = args[0] if args else None

    if engine == "oracle":
        code = getattr(first, "full_code", None)
        if isinstance(code, str) and _ORACLE_CODE.fullmatch(code):
            return code, None
        number = getattr(first, "code", None)
        if isinstance(number, int) and 1 <= number <= 99_999:
            return f"ORA-{number:05d}", None

    if engine == "mysql":
        number = getattr(exc.orig, "errno", None)
        if not isinstance(number, int):
            number = first
        sqlstate = getattr(exc.orig, "sqlstate", None)
        if not isinstance(sqlstate, str) or not _ODBC_STATE.fullmatch(sqlstate):
            sqlstate = None
        return (str(number) if isinstance(number, int) else None), sqlstate

    if engine == "sqlserver":
        return _sqlserver_driver_codes(args)

    return None, None


def _sqlserver_driver_codes(
    args: tuple,
) -> tuple[str | None, str | None]:
    if not args:
        return None, None

    first = args[0]
    if type(first) is int and first > 0:
        return str(first), None

    # pyodbc normalmente fornece o SQLSTATE separado da mensagem.
    # Também aceita o SQLSTATE como prefixo do próprio diagnóstico.
    sqlstate = None
    if isinstance(first, str):
        first = first.strip()
        if _ODBC_STATE.fullmatch(first):
            sqlstate = first

    db_code = None
    for arg in args:
        if not isinstance(arg, str):
            continue

        diagnostic = arg.strip()
        if sqlstate is None:
            prefix = _ODBC_STATE_PREFIX.match(diagnostic)
            if prefix:
                sqlstate = prefix.group(1)

        if db_code is None:
            # Lê o final do registro do driver, onde fica o número nativo.
            # A função ODBC e os registros adicionais são opcionais.
            native = _ODBC_NATIVE_CODE.search(diagnostic)
            if native:
                db_code = native.group(1)

        if db_code is not None and sqlstate is not None:
            break

    return db_code, sqlstate


def _execution_error(
    exc: Exception, *, endpoint: str, engine: Engine
) -> HTTPException:
    code = "INTERNAL_ERROR"
    db_code = sqlstate = None

    if isinstance(exc, SQLAlchemyTimeoutError):
        code = "DB_POOL_TIMEOUT"

    elif isinstance(exc, DBAPIError):
        db_code, sqlstate = _driver_codes(exc, engine)
        code = _NATIVE_ERRORS[engine].get(db_code)

        # Um código nativo específico tem prioridade sobre SQLSTATE genérico.
        if code is None and engine == "sqlserver":
            code = _ODBC_ERRORS.get(sqlstate)
        if code is None:
            if exc.connection_invalidated or (sqlstate and sqlstate.startswith("08")):
                code = "DB_UNAVAILABLE"
            elif engine == "oracle" and db_code and db_code.startswith("ORA-009"):
                # A faixa também contém erros de validação que não são de sintaxe.
                code = "SQL_STATEMENT_ERROR"
            else:
                code = "DB_ERROR"

    elif isinstance(exc, StatementError) and isinstance(exc.orig, InvalidRequestError):
        if str(exc.orig).startswith("A value is required for bind parameter"):
            code = "SQL_BIND_ERROR"

    return _http_error(
        code,
        endpoint=endpoint,
        engine=engine,
        db_code=db_code,
        sqlstate=sqlstate,
        exception_type=type(exc).__name__,
    )


def _fetch_rows(payload: SQLRunRequest, db: Session, sql: str, engine: Engine):
    params = dict(payload.params or {})

    if engine == "oracle":
        sql = f"SELECT * FROM (\n{sql}\n) FETCH FIRST :_limit ROWS ONLY"
        params["_limit"] = _EXISTING_ROW_LIMIT
    elif engine == "mysql":
        sql = f"SELECT * FROM (\n{sql}\n) AS subq LIMIT :_limit"
        params["_limit"] = _EXISTING_ROW_LIMIT
    else:
        sql = f"SELECT * FROM (\n{sql}\n) AS subq"

    # Preserva a opção que eventuais hooks do projeto já consumam.
    # O SQLAlchemy não aplica um timeout genérico de consulta por esta opção.
    statement = text(sql).execution_options(timeout=payload.timeout_s)
    result = db.execute(statement, params)
    try:
        return [dict(row) for row in result.mappings()]
    finally:
        result.close()


async def _run_query(
    payload: SQLRunRequest, db: Session, *, endpoint: str, engine: Engine
) -> SQLRunResponse:
    sql = payload.sql.strip()
    _guard_sql(sql, endpoint=endpoint, engine=engine)

    try:
        rows = await anyio.to_thread.run_sync(_fetch_rows, payload, db, sql, engine)
        return SQLRunResponse(rowcount=len(rows), rows=rows)
    except Exception as exc:
        raise _execution_error(exc, endpoint=endpoint, engine=engine) from None


@router.post("/run", response_model=SQLRunResponse)
async def run_sql(payload: SQLRunRequest, db: Session = Depends(get_db)):
    return await _run_query(payload, db, endpoint="/run", engine="oracle")


@router.post("/run_mysql", response_model=SQLRunResponse)
async def run_sql_mysql(payload: SQLRunRequest, db: Session = Depends(get_db_my)):
    return await _run_query(payload, db, endpoint="/run_mysql", engine="mysql")


@router.post("/run_delta", response_model=SQLRunResponse)
async def run_sql_delta(
    payload: SQLRunRequest, db: Session = Depends(get_db_sql_server)
):
    return await _run_query(payload, db, endpoint="/run_delta", engine="sqlserver")


@router.post("/run_softdata", response_model=SQLRunResponse)
async def run_sql_softdata(
    payload: SQLRunRequest, db: Session = Depends(get_db_sql_server_softdata)
):
    return await _run_query(payload, db, endpoint="/run_softdata", engine="sqlserver")

'''# app/api/v1/routers/sql_runner.py
import re
import anyio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db, get_db_my, get_db_sql_server, get_db_sql_server_softdata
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

@router.post("/run_delta", response_model=SQLRunResponse)
async def run_sql(payload: SQLRunRequest, db: Session = Depends(get_db_sql_server)):
    _guard_sql(payload.sql)

    def _run_sync():
        limited_sql = f"""
        SELECT * FROM (
            {payload.sql}
        ) as subq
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


@router.post("/run_softdata", response_model=SQLRunResponse)
async def run_sql(payload: SQLRunRequest, db: Session = Depends(get_db_sql_server_softdata)):
    _guard_sql(payload.sql)

    def _run_sync():
        limited_sql = f"""
        SELECT * FROM (
            {payload.sql}
        ) as subq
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

    return SQLRunResponse(rowcount=len(rows), rows=rows)'''