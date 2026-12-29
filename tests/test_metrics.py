"""Testes unitários e de consistência garantindo que limpeza, métricas e ferramentas do chat batam 100%."""

import pandas as pd
import pytest

from src.agent import TOOL_REGISTRY, TOOLS, execute_tool
from src.metrics import (
    get_average_revenue_per_customer,
    get_average_ticket,
    get_cancellation_rate,
    get_revenue_by_period,
    get_top_cities,
    get_total_orders,
    get_total_revenue,
    get_unique_customers,
)
from src.prepare_data import clean_sales_dataframe, load_clean_data, prepare_sales_data


@pytest.fixture
def sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame([
        # Concluído normal (ISO)
        {"order_id": "P1", "data_pedido": "2025-01-10", "cliente_id": "C1", "categoria": " Informática ", "produto": "Mouse", "cidade": "São Paulo", "quantidade": 2, "preco_unitario": 100.0, "status": "Concluído"},
        # Duplicata exata de P1 (deve ser removida!)
        {"order_id": "P1", "data_pedido": "2025-01-10", "cliente_id": "C1", "categoria": " Informática ", "produto": "Mouse", "cidade": "São Paulo", "quantidade": 2, "preco_unitario": 100.0, "status": "Concluído"},
        # Concluído mesmo cliente C1 (formato data BR + status sem acento)
        {"order_id": "P2", "data_pedido": "15/02/2025", "cliente_id": "C1", "categoria": "Games", "produto": "Controle", "cidade": "Rio de Janeiro", "quantidade": 1, "preco_unitario": 300.0, "status": "concluido"},
        # Concluído cliente C2
        {"order_id": "P3", "data_pedido": "2025-03-20", "cliente_id": "C2", "categoria": "Informática", "produto": "Monitor", "cidade": "São Paulo", "quantidade": 1, "preco_unitario": 500.0, "status": "CONCLUÍDO"},
        # Cancelado (entra apenas na taxa de cancelamento!)
        {"order_id": "P4", "data_pedido": "2025-03-25", "cliente_id": "C3", "categoria": "Games", "produto": "Console", "cidade": "Curitiba", "quantidade": 1, "preco_unitario": 3000.0, "status": "Cancelado"},
    ])


def test_clean_sales_removes_duplicates_and_calculates_revenue(sample_raw_df):
    clean = clean_sales_dataframe(sample_raw_df)
    assert len(clean) == 4
    assert set(clean["status"]) == {"concluido", "cancelado"}
    assert clean.loc[clean["order_id"] == "P1", "receita"].iloc[0] == pytest.approx(200.0)


def test_save_and_load_with_semicolon_and_comma(sample_raw_df, tmp_path):
    raw_file = tmp_path / "sales.csv"
    clean_file = tmp_path / "sales_clean.csv"
    sample_raw_df.to_csv(raw_file, index=False)

    prepare_sales_data(raw_path=raw_file, clean_path=clean_file)
    texto_salvo = clean_file.read_text(encoding="utf-8-sig")
    assert ";" in texto_salvo
    assert "200,0" in texto_salvo

    recarregado = load_clean_data(clean_path=clean_file)
    assert len(recarregado) == 4
    assert recarregado["receita"].sum() == pytest.approx(4000.0)


def test_business_metrics_and_evolutions(sample_raw_df):
    df = clean_sales_dataframe(sample_raw_df)
    # Concluídos: P1 (200), P2 (300), P3 (500) -> Total 1000 | 3 pedidos | 2 clientes (C1, C2)
    assert get_total_revenue(df)["valor"] == pytest.approx(1000.0)
    assert get_total_orders(df)["valor"] == 3
    assert get_average_ticket(df)["valor"] == pytest.approx(333.33)
    assert get_unique_customers(df)["valor"] == 2
    assert get_cancellation_rate(df)["valor"] == pytest.approx(25.0)  # 1 cancelado de 4
    assert get_average_revenue_per_customer(df)["valor"] == pytest.approx(500.0)  # 1000 / 2 clientes

    top = get_top_cities(df, top_n=2)["cidades"]
    assert top[0]["cidade"] == "São Paulo"
    assert top[0]["receita"] == pytest.approx(700.0)

    periodo = get_revenue_by_period(df, "2025-01-01", "2025-02-28")
    assert periodo["receita_total"] == pytest.approx(500.0)
    assert periodo["pedidos_concluidos"] == 2


def test_every_declared_tool_exists_in_registry_and_matches_metrics(sample_raw_df):
    df = clean_sales_dataframe(sample_raw_df)
    declared_names = {t["function"]["name"] for t in TOOLS}
    assert declared_names == set(TOOL_REGISTRY.keys())

    # Prova de consistência: ferramenta executada pelo chat == função do painel
    assert execute_tool(df, "get_total_revenue", {})["valor"] == get_total_revenue(df)["valor"]
    assert execute_tool(df, "get_average_revenue_per_customer", {})["valor"] == get_average_revenue_per_customer(df)["valor"]
