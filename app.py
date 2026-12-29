"""Camada 3 — Aplicação Streamlit do Data Pilot (Painel de Vendas + Conversa com os Dados)."""

import os
import plotly.express as px
import streamlit as st

from src.agent import TOOLS, ask_data_pilot
from src.metrics import (
    get_average_revenue_per_customer,
    get_average_ticket,
    get_cancellation_rate,
    get_monthly_revenue,
    get_top_cities,
    get_total_orders,
    get_total_revenue,
    get_unique_customers,
)
from src.prepare_data import load_clean_data

st.set_page_config(page_title="Data Pilot — Painel & Agente de Vendas", page_icon="📊", layout="wide")


def format_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data
def carregar_base():
    return load_clean_data()


df = carregar_base()

# --- Barra Lateral: Navegação entre os 2 menus ---
st.sidebar.title("🚀 Data Pilot")
st.sidebar.caption("O Python calcula. A IA só explica.")

menu = st.sidebar.radio(
    "Navegação",
    options=["📊 Painel de Vendas", "💬 Conversa com os Dados"],
)

api_configurada = bool(
    os.getenv("OPENROUTER_API_KEY", "").strip()
    and os.getenv("OPENROUTER_API_KEY", "").strip() != "sua_chave_openrouter_aqui"
)
st.sidebar.divider()
if api_configurada:
    st.sidebar.success(f"OpenRouter ativo ({os.getenv('OPENROUTER_MODEL', 'openrouter/free')})")
else:
    st.sidebar.info("Sem chave OpenRouter no .env: chat operando em modo demonstração local com as mesmas ferramentas Python.")


# ==============================================================================
# MENU 1 — PAINEL DE VENDAS
# ==============================================================================
if menu == "📊 Painel de Vendas":
    st.title("📊 Painel de Vendas — Data Pilot")
    st.caption("Métricas calculadas exclusivamente sobre pedidos concluídos (exceto taxa de cancelamento).")

    categorias = ["Todas"] + sorted(df["categoria"].unique().tolist())
    categoria_selecionada = st.sidebar.selectbox("Filtrar por categoria", categorias)
    cat_arg = None if categoria_selecionada == "Todas" else categoria_selecionada

    receita = get_total_revenue(df, category=cat_arg)["valor"]
    pedidos = get_total_orders(df, category=cat_arg)["valor"]
    ticket = get_average_ticket(df, category=cat_arg)["valor"]
    clientes = get_unique_customers(df, category=cat_arg)["valor"]
    arpu = get_average_revenue_per_customer(df, category=cat_arg)["valor"]
    cancelamento = get_cancellation_rate(df, category=cat_arg)["valor"]

    # Linha 1 de KPIs (principais)
    c1, c2, c3 = st.columns(3)
    c1.metric("Receita Total", format_brl(receita))
    c2.metric("Pedidos Concluídos", f"{pedidos:,}".replace(",", "."))
    c3.metric("Ticket Médio", format_brl(ticket))

    # Linha 2 de KPIs (clientes, evolução ARPU e cancelamento)
    c4, c5, c6 = st.columns(3)
    c4.metric("Clientes Únicos", f"{clientes:,}".replace(",", "."))
    c5.metric("Receita Média / Cliente", format_brl(arpu))
    c6.metric("Taxa de Cancelamento", f"{cancelamento:.2f}%".replace(".", ","))

    st.divider()

    # Gráficos lado a lado (Receita Mensal + Evolução Top 5 Cidades)
    g1, g2 = st.columns(2)

    mensal = get_monthly_revenue(df, category=cat_arg)
    fig_mensal = px.line(
        mensal,
        x="mes",
        y="receita",
        markers=True,
        title=f"Receita Mensal ({categoria_selecionada})",
        labels={"mes": "Mês", "receita": "Receita (R$)"},
    )
    fig_mensal.update_traces(line=dict(width=3, color="#1a73e8"), marker=dict(size=8))
    fig_mensal.update_layout(template="plotly_white", yaxis_tickprefix="R$ ", hovermode="x unified")
    g1.plotly_chart(fig_mensal, use_container_width=True)

    top_cidades_res = get_top_cities(df, top_n=5, category=cat_arg)["cidades"]
    df_cidades = (
        load_clean_data().iloc[0:0]
        if not top_cidades_res
        else __import__("pandas").DataFrame(top_cidades_res).sort_values("receita", ascending=True)
    )
    fig_cidades = px.bar(
        df_cidades,
        x="receita",
        y="cidade",
        orientation="h",
        text_auto=".2s",
        title=f"Top 5 Cidades por Receita ({categoria_selecionada})",
        labels={"receita": "Receita (R$)", "cidade": "Cidade"},
        color_discrete_sequence=["#188038"],
    )
    fig_cidades.update_layout(template="plotly_white", xaxis_tickprefix="R$ ")
    g2.plotly_chart(fig_cidades, use_container_width=True)

    with st.expander("📄 Inspecionar base limpa (sales_clean.csv)"):
        visao = df if cat_arg is None else df[df["categoria"] == cat_arg]
        st.dataframe(visao, use_container_width=True)


# ==============================================================================
# MENU 2 — CONVERSA COM OS DADOS
# ==============================================================================
else:
    st.title("💬 Conversa com os Dados")
    st.caption(
        f"Faça perguntas em português — o agente escolhe entre **{len(TOOLS)} ferramentas Python** "
        "para calcular os números exatos sem inventar respostas."
    )

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    st.markdown("**Exemplos rápidos:**")
    exemplos = [
        "Qual foi a receita total de vendas?",
        "Quais são as 5 cidades que mais vendem?",
        "Qual é a receita média por cliente?",
        "Qual foi a receita entre 2025-07-01 e 2025-09-30?",
    ]
    cols_ex = st.columns(len(exemplos))
    pergunta_clicada = None
    for idx, texto_ex in enumerate(exemplos):
        if cols_ex[idx].button(texto_ex, use_container_width=True):
            pergunta_clicada = texto_ex

    # Renderiza histórico
    for msg in st.session_state.mensagens:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("trace"):
                with st.expander("🔍 Ferramenta Python executada"):
                    st.json(msg["trace"])

    pergunta = st.chat_input("Pergunte sobre receita, ticket médio, cidades, cancelamento ou períodos...")
    pergunta_final = pergunta_clicada or pergunta

    if pergunta_final:
        st.session_state.mensagens.append({"role": "user", "content": pergunta_final})
        with st.chat_message("user"):
            st.markdown(pergunta_final)

        with st.chat_message("assistant"):
            with st.spinner("Consultando ferramenta Python..."):
                resposta = ask_data_pilot(pergunta_final, df)
            st.markdown(resposta.answer)
            if resposta.tool_calls_trace:
                with st.expander("🔍 Ferramenta Python executada"):
                    st.json(resposta.tool_calls_trace)

        st.session_state.mensagens.append({
            "role": "assistant",
            "content": resposta.answer,
            "trace": resposta.tool_calls_trace,
        })
