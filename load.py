import pandas as pd
from sqlalchemy import create_engine,text
import chamando_logging
from dotenv import load_dotenv
import os

load_dotenv()

#Guardando variavel do dotenv
senha = os.getenv('senha')
usuario = os.getenv('usuario')
port = os.getenv('porta')
host = os.getenv('host')
db = os.getenv('db')

engine = create_engine(f"postgresql+psycopg2://{usuario}:{senha}@{host}:{port}/{db}")

with engine.begin() as conect:
    variavel = conect.execute(text(
        """SELECT * FROM multas_transito_selecao"""
    )
    )
print(variavel.fetchall().head(5))

