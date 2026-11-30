from chamando_logging  import logging
import pandas as pd

#Leitura do CSV
nome_arquivo = "multas_transito_bronze.csv"

logging.info("=-=-=-=-Iniciando Pipeline-=-=-=-=")

#Fazendo Leitura e filtrando dados que vou tratar
try:
    logging.info("Iniciando Etapa: Leitura CSV - Bronze")
    df_multas = pd.read_csv(nome_arquivo, sep=";", dtype=str, encoding="utf-8")
    df_multas = df_multas[['id_multa','placa_veiculo','modelo_veiculo','ano_veiculo','tipo_veiculo','cpf_proprietario','data_multa','status_pagamento','hora_multa','data_pagamento','motivo_multa','valor_multa','gravidade',
    'orgao_autuador','estado']]
    df_multas.to_csv("multas_transito_bronze_2.csv",index=False)
    logging.info("Etapa Leitura CSV Finalizada com Sucesso!")
except Exception as error:
    logging.exception(f"Erro na Etapa: leitura do CSV - {error}")
    raise