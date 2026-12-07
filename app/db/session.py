import os
import oracledb
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from urllib.parse import quote_plus
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())


###Banco TOTVS MODA ORACLE
oracledb.init_oracle_client(lib_dir="/opt/oracle/instantclient_21_13")

DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "1521")
DB_SERVICE = os.getenv("DB_SERVICE")

DATABASE_URL = (
    f"oracle+oracledb://{DB_USER}:{DB_PASS}"
    f"@{DB_HOST}:{DB_PORT}/?service_name={DB_SERVICE}"
)

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
    future=True,
)


SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

##Sql server (SGE)        
DB_HOST_SQL  = os.getenv("DB_HOST_SQL")
DB_USER_SQL  = os.getenv("DB_USER_SQL")
DB_PASS_SQL  = os.getenv("DB_PASS_SQL") 
DB_BANCO_SQL = os.getenv("DB_BANCO_SQL")
 
engine_sql = create_engine(
    f"mssql+pymssql://{DB_USER_SQL}:{quote_plus(DB_PASS_SQL)}@{DB_HOST_SQL}:1433/{DB_BANCO_SQL}",
    connect_args={
        "tds_version": "7.0",
        "login_timeout": 10,
        "timeout": 30,
    },
    pool_pre_ping=True,
)

SessionLocaoSQLSERVER = sessionmaker(bind=engine_sql, autocommit=False, autoflush=False)

def get_db_sql_server():
    db = SessionLocaoSQLSERVER()
    try: 
        yield db
    finally:
        db.close()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

##Sql server (SGE/softdata)        
DB_HOST_SQL  = os.getenv("DB_HOST_SQL")
DB_USER_SQL  = os.getenv("DB_USER_SQL")
DB_PASS_SQL  = os.getenv("DB_PASS_SQL") 
DB_BANCO_SQL_SOFTDATA = os.getenv("DB_BANCO_SQL_SOFTDATA")
 
engine_sql_softdata = create_engine(
    f"mssql+pymssql://{DB_USER_SQL}:{quote_plus(DB_PASS_SQL)}@{DB_HOST_SQL}:1433/{DB_BANCO_SQL_SOFTDATA}",
    connect_args={
        "tds_version": "7.0",
        "login_timeout": 10,
        "timeout": 30,
    },
    pool_pre_ping=True,
)

SessionLocaoSQLSERVERSOFT = sessionmaker(bind=engine_sql_softdata, autocommit=False, autoflush=False)

def get_db_sql_server_softdata():
    db = SessionLocaoSQLSERVERSOFT()
    try: 
        yield db
    finally:
        db.close()



###Mysql na nuvem
DB_USER_MY_CLOUD = os.getenv("DB_USER_MY_CLOUD")
DB_PASS_MY_CLOUD = os.getenv("DB_PASS_MY_CLOUD") 
DB_HOST_MY_CLOUD = os.getenv("DB_HOST_MY_CLOUD")
        
engine_my = create_engine(
     f"mysql+mysqlconnector://{DB_USER_MY_CLOUD}:{quote_plus(DB_PASS_MY_CLOUD)}@{DB_HOST_MY_CLOUD}:3306/dbfincontabil",
     pool_pre_ping=True,
     pool_recycle=1200,
     pool_size=5,
     max_overflow=10,
     pool_timeout=30
)

SessionLocaoMYCLOUD = sessionmaker(bind=engine_my, autocommit=False, autoflush=False)

def get_db_my():
    db = SessionLocaoMYCLOUD()
    try: 
        yield db
    finally:
        db.close()