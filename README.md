# 🚀 Data Pilot — Painel de Vendas & Agente Conversacional com Python

O **Data Pilot** é uma aplicação de análise de dados em Python construída em camadas (sem framework de agentes) que une um **painel interativo em Streamlit + Plotly** a um **chat em português com chamada de ferramentas (*Tool Calling*) via OpenRouter**.

> **Princípio arquitetural central:** **o Python calcula, a IA só explica.** O modelo de linguagem nunca inventa números — ele apenas escolhe qual função Python chamar, recebe o JSON exato calculado sobre a base limpa e explica o resultado em linguagem natural.

---

## 📸 Evidências do App em Funcionamento

### 1. Menu `📊 Painel de Vendas`
Cards de KPIs (Receita Total, Pedidos Concluídos, Ticket Médio, Clientes Únicos, Receita Média por Cliente e Taxa de Cancelamento), filtro por categoria na barra lateral, gráfico Plotly de **Receita Mensal** e gráfico Plotly com as **Top 5 Cidades por Receita**.

![Painel de Vendas do Data Pilot](images/painel_vendas.png)

### 2. Menu `💬 Conversa com os Dados`
Perguntas em português respondidas em tempo real pelas ferramentas Python — observe que a **Receita Total (`R$ 947.768,90`)** bate exatamente no centavo com o card do painel, e a ferramenta `get_revenue_by_period` filtra qualquer intervalo de datas solicitado (`2025-07-01` a `2025-09-30`), exibindo o rastreamento transparente do JSON calculado.

![Conversa com os Dados no Data Pilot](images/conversa_dados.png)

---

## 1. De Onde Vêm os Dados e Como Funciona a Preparação

- **Base bruta (`data/raw/sales.csv`):** contém **618 registros** de vendas de e-commerce ao longo de 2025 (5 categorias e 8 cidades brasileiras), com sujeiras reais incluídas propositalmente (`src/generate_raw_data.py`): datas misturando formato ISO (`YYYY-MM-DD`) e brasileiro (`DD/MM/YYYY`), variações de status (`Concluído`, `concluido`, `CONCLUÍDO`, `Cancelado`, `Pendente`), espaços extras e **18 duplicatas exatas**.
- **Camada de limpeza (`src/prepare_data.py`):**
  1. Converte datas separando `%Y-%m-%d` e `%d/%m/%Y` (evitando inversão de mês/dia);
  2. Padroniza textos e normaliza `status` (`concluido`, `cancelado`, `pendente`);
  3. Remove duplicatas exatas por `order_id` (restando **600 pedidos únicos**);
  4. Cria a coluna `receita = quantidade * preco_unitario`;
  5. Salva `data/processed/sales_clean.csv` com **`;` como separador e `,` como decimal** (`sep=";"`, `decimal=","`) e lê exatamente da mesma forma.

---

## 2. Ferramentas Disponíveis para o Agente (`src/agent.py`)

Todas as métricas de venda são calculadas sobre **pedidos concluídos** (exceto a taxa de cancelamento, calculada sobre o total de pedidos). O catálogo abaixo é enviado ao OpenRouter no formato JSON Schema (*Tool Calling*):

| Ferramenta (`name`) | Parâmetros opcionais / obrigatórios | O que calcula em Python (`src/metrics.py`) |
| :--- | :--- | :--- |
| `get_total_revenue` | `category`, `start_date`, `end_date` | Receita total de pedidos concluídos |
| `get_total_orders` | `category`, `start_date`, `end_date` | Quantidade de pedidos concluídos |
| `get_average_ticket` | `category`, `start_date`, `end_date` | Ticket médio dos pedidos concluídos |
| `get_unique_customers` | `category`, `start_date`, `end_date` | Total de clientes únicos com pedidos concluídos |
| `get_cancellation_rate` | `category`, `start_date`, `end_date` | Taxa de cancelamento (%) e pedidos cancelados |
| `get_average_revenue_per_customer` | `category`, `start_date`, `end_date` | **[Evolução]** Receita média por cliente único (ARPU) |
| `get_top_cities` | `top_n` (padrão `5`), `category`, `start_date`, `end_date` | **[Evolução]** Ranking das cidades que mais vendem |
| `get_revenue_by_period` | `start_date` *(obrig.)*, `end_date` *(obrig.)*, `category` | **[Evolução]** Resumo completo de vendas em um intervalo de datas |
| `get_revenue_by_category` | `start_date`, `end_date` | Ranking de receita e pedidos por categoria |

> **Nota sobre modelos gratuitos:** o arquivo `.env.example` vem configurado com `OPENROUTER_MODEL=openrouter/free`. Caso troque de modelo no OpenRouter, confirme se ele suporta **Tool Calling**. Se o app for iniciado sem chave no `.env` (ou em caso de indisponibilidade momentânea da API), o chat entra automaticamente em modo de demonstração local usando as **mesmas funções Python** de `src/metrics.py`.

---

## 3. Melhorias Implementadas

Foram implementados todos os quatro caminhos de evolução propostos no desafio:
1. **Nova métrica de negócio:** **Receita Média por Cliente (ARPU)** — exibida tanto nos cards do painel (`R$ 5.123,08`) quanto como ferramenta do agente (`get_average_revenue_per_customer`).
2. **Novo gráfico no painel:** **Top 5 Cidades por Receita** em barras horizontais no Plotly (além da ferramenta `get_top_cities` no chat).
3. **Nova intenção com parâmetros de data:** ferramenta `get_revenue_by_period(start_date, end_date)` permitindo consultar qualquer recorte temporal direto em linguagem natural.
4. **Portfólio e qualidade de engenharia:** documentação completa com prints reais do painel e da conversa, além de testes automatizados em `pytest` (`tests/test_metrics.py`) garantindo que limpeza (`;`/`,`), métricas e ferramentas do chat permaneçam 100% consistentes.

---

## 4. Como Instalar, Configurar o `.env` e Rodar

```bash
# 1. Clone o repositório
git clone https://github.com/davigaliza/data-pilot.git
cd data-pilot

# 2. Crie e ative o ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / Mac:
# source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente (copie o exemplo e coloque sua chave gratuita do OpenRouter)
cp .env.example .env
# Edite o .env com sua OPENROUTER_API_KEY (obtida em https://openrouter.ai/keys)

# 5. (Opcional) Execute o pipeline de limpeza e os testes automatizados
python src/prepare_data.py
pytest -v

# 6. Suba a aplicação com Streamlit (NÃO use python app.py!)
streamlit run app.py
```

---

## Estrutura do Repositório

```text
data-pilot/
├── app.py                        # Interface Streamlit (Painel + Conversa com os Dados)
├── src/
│   ├── __init__.py
│   ├── generate_raw_data.py      # Gerador reproduzível da base bruta sales.csv
│   ├── prepare_data.py           # Camada 1: limpeza, deduplicação e CSV com ';' e ','
│   ├── metrics.py                # Camada 2: funções puras de métricas de negócio
│   └── agent.py                  # Camada 4: OpenRouter Tool Calling sem framework
├── data/
│   ├── raw/sales.csv             # Base bruta de vendas (618 linhas com sujeiras reais)
│   └── processed/sales_clean.csv # Base limpa (600 pedidos válidos, sep=';' e decimal=',')
├── tests/
│   └── test_metrics.py           # Testes automatizados com pytest (4 testes passando)
├── images/
│   ├── painel_vendas.png         # Print real do Painel de Vendas
│   └── conversa_dados.png        # Print real da Conversa com os Dados
├── .env.example                  # Modelo de variáveis de ambiente (.env fica no .gitignore)
├── .gitignore
├── requirements.txt
└── README.md
```
