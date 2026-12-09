import pandas as pd
from chamando_logging import logging

#Leitura CSV
df_multas_sujas = pd.read_csv("multas_transito_bronze.csv")

#Criando Função Organização de formatos Etapa
def organizando_formatacao(df):
    df.columns = df.columns.str.lower().str.strip()
    colunas_formatar = ['modelo_veiculo','tipo_veiculo','status_pagamento','motivo_multa','gravidade','orgao_autuador']
    df['estado'] = df['estado'].str.upper().str.strip()
    for coluna in colunas_formatar:
        df[coluna] = df[coluna].str.lower().str.strip() 
    return df


#Criando Função Definindo Tipo da coluna
def definicao_funcao(df):
    df = df.copy()
    colunas_numeric = ['ano_veiculo','valor_multa']
    colunas_date = ['data_multa','data_pagamento']
    df['valor_multa'] = df['valor_multa'].str.replace("-","",regex=False)
    df['valor_multa'] = df['valor_multa'].str.replace("BRL","",regex=False)
    df['valor_multa'] = df['valor_multa'].str.replace("R$","",regex=False)
    df['valor_multa'] = df['valor_multa'].str.replace(",",".",regex=False).str.strip()

    for coluna in colunas_numeric:
        df[coluna] = pd.to_numeric(df[coluna],errors='coerce')
    for colunas in colunas_date:
        df[colunas] = pd.to_datetime(df[colunas],format='mixed',errors='coerce')
    return df

#Padronizando colunas com .map
def padronização(df):
    mapa_status_pagamento_status = {'paga': 'pago','1': 'pago','liquidada': 'pago','pago': 'pago','quitada': 'pago','parcelada': 'pago','cancelado': 'cancelado'
                                    ,'anulada': 'cancelado','suspensa': 'cancelado','cancelada': 'cancelado','em aberto': 'pendente', 'pend.':'pendente','em atraso': 'pendente'
                                    ,'vencido':'pendente','vencida':'pendente','atrasada':'pendente','em recurso':'pendente','pendente':'pendente'}
    mapa_gravidade_status = {'gravissima': 'gravíssima','media':'média','gravíssma':'gravíssima','baixa':'leve','medio':'média','mediana':'média','grav':'grave','muito grave':'gravíssima',
                           'gravissíma':'gravíssima','lev':'leve','gravee':'grave','leve':'leve','grave':'grave','média':'média','alta':'grave','gravíssima':'gravíssima','gravisima':'gravíssima'}
    mapa_tipo_veiculo = {'veículo de passeio': 'automóvel','automovel': 'automóvel','carro':'automóvel','caminhonete':'caminhão','passeio':'automóvel','cam.':'caminhão',
                         'truck':'caminhão','utilitário':'automóvel','pickup':'picape','picape':'picape','camionete':'picape','automóvel':'automóvel','onibus':'ônibus',
                         'motoneta':'motocicleta','motocicleta':'motocicleta','motocicl.':'motocicleta','van':'van','caminhão':'caminhão','moto':'motocicleta','auto':'automóvel',
                         'pick-up':'picape','ônibus':'ônibus'}
    df['status_pagamento'] = df['status_pagamento'].map(mapa_status_pagamento_status)
    df['gravidade'] = df['gravidade'].map(mapa_gravidade_status)
    df['tipo_veiculo'] = df['tipo_veiculo'].map(mapa_tipo_veiculo)
    return df


#Definindo Função Principal de Etapas
def proxima_etapa(etapa,funcao,*args):
    logging.info(f"Iniciando Etapa: {etapa}")

    try:
        resultado = funcao(*args)
        logging.info(f"Etapa: {etapa} Concluída!")
        return resultado

    except Exception as erro:
        logging.exception(f"Erro na etapa: {funcao} - {erro}")
        raise

#Declarando Parametros para funções
df_multas_sujas = proxima_etapa('Formatação de colunas',organizando_formatacao,df_multas_sujas)
df_multas_sujas = proxima_etapa('Definindo Type Colunas', definicao_funcao, df_multas_sujas)
df_multas_sujas = proxima_etapa('Padronização De Colunas', padronização,df_multas_sujas)

#Filtrando Colunas Validas e Invalidas
try:
    logging.info("Iniciando Etapa: Filtrando colunas")
    tratamento = (
    df_multas_sujas['id_multa'].isnull() |
    df_multas_sujas['id_multa'].duplicated() |
    df_multas_sujas['placa_veiculo'].isnull() |
    df_multas_sujas['tipo_veiculo'].isnull() |
    df_multas_sujas['cpf_proprietario'].isnull() |
    df_multas_sujas['data_multa'].isnull() |
    df_multas_sujas['status_pagamento'].isnull() |
    df_multas_sujas['hora_multa'].isnull() |
    df_multas_sujas['motivo_multa'].isnull() |
    df_multas_sujas['valor_multa'].isnull() |
    df_multas_sujas['gravidade'].isnull() |
    df_multas_sujas['orgao_autuador'].isnull() |
    df_multas_sujas['estado'].isnull()  |
    (df_multas_sujas['cpf_proprietario'].str.len() != 14) |
    (df_multas_sujas['valor_multa'] > 20000) |
    (df_multas_sujas['valor_multa'] < 1) |
    (df_multas_sujas['ano_veiculo'] > 2027) |
    (df_multas_sujas['data_multa'] > '2026-12-09') |
    (df_multas_sujas['data_pagamento'] < df_multas_sujas['data_multa']) |
    ((df_multas_sujas['status_pagamento'] == 'pago') & (df_multas_sujas['data_pagamento'].isnull())) |
    ((df_multas_sujas['status_pagamento'] == 'cancelado') & (df_multas_sujas['data_pagamento'].notna())) |
    ((df_multas_sujas['status_pagamento'] == 'pendente') & (df_multas_sujas['data_pagamento'].notna())) |
    (df_multas_sujas['placa_veiculo'].str.len() > 7)
    )


    #Variavel pra guardar DF valido & invalido
    df_multas_valido = df_multas_sujas[~tratamento].copy()
    df_multas_invalido = df_multas_sujas[tratamento].copy()
    logging.info("Etapa: Filtrando Colunas Concluída")
except Exception as error:
    logging.exception("Erro na etapa: Filtrando colunas válidas e inválidas")
    raise

#Mostrando status da filtragem
qtd_registros = len(df_multas_sujas)
qtd_df_validos = len(df_multas_valido)
qtd_df_invalidos = len(df_multas_invalido)
taxa_dados = (qtd_df_invalidos / qtd_registros) * 100

logging.info(f"Registros inicial: {qtd_registros}")
logging.info(f"Registros Válidos: {qtd_df_validos}")
logging.info(f"Registros Inválidos: {qtd_df_invalidos}")

#Verificação de Taxa de Rejeição
if taxa_dados > 15:
    logging.warning("Taxa de rejeição acima da média esperada!")
    logging.warning(f"Taxa de rejeição: {taxa_dados}")
    df_multas_invalido.to_csv("multas_invalidas_analytics.csv",index=False)
    logging.warning("CSV multas inválidas baixado para revisão!")
else:
    logging.info("Taxa de rejeição aceita!")
    logging.info(f'Taxa de rejeição: {taxa_dados}')


df_multas_valido.to_csv('multas_validas_silver.csv',index=False)

