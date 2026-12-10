import pandas as pd
from sqlalchemy import create_engine,text
from chamando_logging import logging
from transform import taxa_dados
from dotenv import load_dotenv
import os


load_dotenv()

#Guardando variavel do dotenv
senha = os.getenv('senha')
usuario = os.getenv('usuario')
port = os.getenv('porta')
host = os.getenv('host')
db = os.getenv('db')

#Iniciando processo de Carregamento no Dataware House
multas_validas = pd.read_csv("multas_validas_silver.csv")

# NaN > None 
multas_validas = multas_validas.astype(object).where(multas_validas.notna(), None)


engine = create_engine(f"postgresql+psycopg2://{usuario}:{senha}@{host}:{port}/{db}")

registros_validos = multas_validas.to_dict(orient='records')



def subindo_dados_validos():
    with engine.begin() as conect:
        registros_modificados = conect.execute(text("""INSERT INTO multas_validas(id_multa,placa_veiculo,modelo_veiculo,ano_veiculo,tipo_veiculo,cpf_proprietario,data_multa,status_pagamento,hora_multa,
        data_pagamento,motivo_multa,valor_multa,gravidade,orgao_autuador,estado)
        VALUES(:id_multa,:placa_veiculo,:modelo_veiculo,:ano_veiculo,:tipo_veiculo,:cpf_proprietario,:data_multa,:status_pagamento,:hora_multa,
        :data_pagamento,:motivo_multa,:valor_multa,:gravidade,:orgao_autuador,:estado)
        ON CONFLICT (id_multa)
        DO UPDATE SET
        status_pagamento = EXCLUDED.status_pagamento,
        data_pagamento = EXCLUDED.data_pagamento
        WHERE
        multas_validas.status_pagamento IS DISTINCT FROM EXCLUDED.status_pagamento OR
        multas_validas.data_pagamento IS DISTINCT FROM EXCLUDED.data_pagamento

        """),
        registros_validos)
        return registros_modificados.rowcount


def subindo_dados_invalidos():
        with engine.begin() as conect:
                     conect.execute(text(f"""INSERT INTO multas_invalidas(id_multa,placa_veiculo,modelo_veiculo,ano_veiculo,tipo_veiculo,cpf_proprietario,data_multa,status_pagamento,hora_multa,
        data_pagamento,motivo_multa,valor_multa,gravidade,orgao_autuador,estado)
        VALUES(:id_multa,:placa_veiculo,:modelo_veiculo,:ano_veiculo,:tipo_veiculo,:cpf_proprietario,:data_multa,:status_pagamento,:hora_multa,
        :data_pagamento,:motivo_multa,:valor_multa,:gravidade,:orgao_autuador,:estado)
        """),
        registros_invalidos)


def proxima_etapa(nome,funcao):
    logging.info(f"Iniciando Etapa: {nome}")
    try:
        resultado = funcao()
        logging.info(f"Etapa {nome} Concluída com Sucesso!")
        return resultado
    except Exception as erro:
        logging.exception(f"Erro na etapa: {nome} - {erro}")
        raise

qtd_modificados = proxima_etapa("Subindo dados válidos para DataWareHouse",subindo_dados_validos)
logging.info(f"Registros inseridos/atualizados: {qtd_modificados}")


if taxa_dados > 15:
    multas_invalidas = pd.read_csv("multas_invalidas_analytics.csv")
    multas_invalidas = multas_invalidas.astype(object).where(multas_invalidas.notna(), None)
    registros_invalidos = multas_invalidas.to_dict(orient='records')
    carregando_dados_invalidos = proxima_etapa("Subindo dados inválidos para Revisão",subindo_dados_invalidos)
else:
      logging.info("Taxa de rejeição Aceita, dados inválidos não serão carregados")