# 🚦 Pipeline ETL de Multas de Trânsito

Pipeline de dados em Python que lê um CSV sujo de multas de trânsito, limpa, valida e separa os registros em **válidos** e **inválidos**, e carrega tudo em um Data Warehouse **PostgreSQL**, seguindo a arquitetura em camadas **Bronze → Silver**.

![Terminal com a execução do pipeline](Foto_terminal.png)

> Execução real: **20.000** registros lidos, **18.784** válidos, **1.216** inválidos (taxa de rejeição de **6,08%**).

---

## 📌 Sobre o projeto

O objetivo é simular um cenário real de Engenharia de Dados: dados que chegam com erros de formato, valores inconsistentes e registros contraditórios, e que precisam ser tratados antes de chegar ao banco.

O pipeline:

- Mantém uma cópia fiel dos dados brutos (Bronze).
- Padroniza e valida os dados (Silver).
- **Nunca descarta** um registro inválido: ele é guardado em uma tabela própria para revisão.
- Gera um alerta quando a taxa de rejeição passa de 15%.
- É **idempotente**: rodar duas vezes com os mesmos dados não duplica nem altera registros válidos.

> ℹ️ O CSV de entrada é **sintético**: foi gerado por IA, com dados propositalmente sujos, para ser limpo pelo pipeline. Todo o código do ETL foi desenvolvido por mim.

---

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A[multas_transito.csv<br/>dados sujos] --> B[extracao.py]
    B --> C[(Bronze<br/>multas_transito_bronze.csv)]
    C --> D[transform.py<br/>limpeza + validação]
    D --> E[(Silver<br/>multas_validas_silver.csv)]
    D --> F[(Inválidos<br/>multas_invalidas_analytics.csv)]
    E --> G[load.py]
    F --> G
    G --> H[(PostgreSQL<br/>multas_validas)]
    G --> I[(PostgreSQL<br/>multas_invalidas)]
```

| Camada | Arquivo | O que contém |
|---|---|---|
| Bronze | `multas_transito_bronze.csv` | Dados como vieram, tudo em texto, só com as colunas necessárias |
| Silver | `multas_validas_silver.csv` | Dados limpos, tipados, padronizados e validados |
| Rejeitados | `multas_invalidas_analytics.csv` | Registros que falharam em alguma regra de validação |
| Warehouse | PostgreSQL | Tabelas `multas_validas` e `multas_invalidas` |

---

## 🔄 O que cada etapa faz

### 1. Extração (`extracao.py`)
- Lê o CSV original (separador `;`, UTF-8) com todas as colunas como texto (`dtype=str`), para não perder informação na leitura.
- Seleciona as 15 colunas de interesse e grava a camada Bronze.

### 2. Transformação (`transform.py`)
- **Formatação:** nomes de colunas em minúsculas, remoção de espaços, `estado` em maiúsculas.
- **Tipagem:** `valor_multa` limpo de `R$` e `BRL`, vírgula trocada por ponto e convertido para número; `ano_veiculo` numérico; datas convertidas com formatos mistos.
- **Padronização com `.map`:** `status_pagamento` (pago, cancelado, pendente), `gravidade` (leve, média, grave, gravíssima) e `tipo_veiculo` (automóvel, caminhão, picape, ônibus, motocicleta, van) agrupam dezenas de variações de escrita.
- **Validação:** separa válidos de inválidos pelas regras abaixo.
- **Controle de qualidade:** calcula a taxa de rejeição e emite `WARNING` se passar de 15%.

### 3. Carga (`load.py`)
- Converte `NaN` em `None` para o PostgreSQL receber `NULL`.
- Válidos: `INSERT ... ON CONFLICT (id_multa) DO UPDATE`, atualizando `status_pagamento` e `data_pagamento` **somente se mudaram** (`IS DISTINCT FROM`).
- Inválidos: inseridos em `multas_invalidas` para auditoria.
- Registra no log quantos registros foram inseridos ou atualizados.

---

## ✅ Regras de validação

Um registro vai para os **inválidos** se:

| Regra | Detalhe |
|---|---|
| Campos obrigatórios nulos | `id_multa`, `placa_veiculo`, `tipo_veiculo`, `cpf_proprietario`, `data_multa`, `status_pagamento`, `hora_multa`, `motivo_multa`, `valor_multa`, `gravidade`, `orgao_autuador`, `estado` |
| `id_multa` duplicado | Um mesmo ID só pode aparecer uma vez |
| CPF mal formatado | Diferente de 14 caracteres |
| Placa inválida | Mais de 7 caracteres |
| Valor fora da faixa | Menor que 1 ou maior que 20.000 |
| Ano do veículo impossível | Maior que 2027 |
| Data da multa no futuro | Posterior à data de hoje |
| Pagamento antes da multa | `data_pagamento` menor que `data_multa` |
| Status contraditório | `pago` sem data de pagamento, ou `cancelado`/`pendente` com data de pagamento |

> CPF repetido **não** é erro: uma pessoa pode ter várias multas.

---

## 🛠️ Tecnologias

- **Python 3**
- **Pandas**: leitura, limpeza e validação
- **SQLAlchemy + psycopg2**: conexão e carga no PostgreSQL
- **PostgreSQL**: Data Warehouse
- **python-dotenv**: credenciais fora do código
- **logging**: log de cada etapa, com horário e nível

---

## 📁 Estrutura do projeto

```
.
├── main.py                 # Ponto de entrada: executa as etapas em ordem
├── extracao.py             # Extração → Bronze
├── transform.py            # Transformação e validação → Silver / Inválidos
├── load.py                 # Carga no PostgreSQL
├── chamando_logging.py     # Configuração central do logging
├── multas_transito.csv     # Dados brutos (sintéticos)
├── Foto_terminal.png       # Print da execução
├── .env                    # Credenciais (não versionado)
└── .gitignore
```

---

## ▶️ Como executar

**1. Clone o repositório**
```bash
git clone https://github.com/PedroIAM/<nome-do-repositorio>.git
cd <nome-do-repositorio>
```

**2. Instale as dependências**
```bash
pip install pandas sqlalchemy psycopg2-binary python-dotenv
```

**3. Crie as tabelas no PostgreSQL**

O banco precisa das tabelas `multas_validas` (com `id_multa` como chave primária) e `multas_invalidas`, ambas com as 15 colunas do pipeline.

**4. Configure o arquivo `.env`**
```env
usuario=seu_usuario
senha=sua_senha
host=localhost
porta=5432
db=nome_do_banco
```

**5. Rode o pipeline**
```bash
python main.py
```

---

## 🔐 Boas práticas aplicadas

- Credenciais em `.env`, fora do versionamento.
- Camadas Bronze e Silver separadas.
- Dados inválidos preservados, nunca apagados.
- Carga idempotente com `ON CONFLICT` e `IS DISTINCT FROM`.
- SQL parametrizado (`:parametro`), sem concatenar valores na query.
- Log por etapa, com `logging.exception` para registrar o erro completo.
- Controle de qualidade com alerta de taxa de rejeição.

---

## 🚀 Próximos passos

- [ ] Refatorar `extracao.py`, `transform.py` e `load.py` em funções (`extrair()`, `transformar()`, `carregar()`) chamadas pelo `main.py`.
- [ ] Evitar duplicação na tabela `multas_invalidas` ao reexecutar o pipeline.
- [ ] Organizar os arquivos em pastas (`data/bronze`, `data/silver`).
- [ ] Containerizar o pipeline e o banco com Docker.
- [ ] Orquestrar a execução com Apache Airflow.

---

## 👤 Autor

**Pedro**, estudante de Ciência da Computação e futuro Engenheiro de Dados.

[![GitHub](https://img.shields.io/badge/GitHub-PedroIAM-181717?logo=github)](https://github.com/PedroIAM)