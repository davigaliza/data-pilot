"""Camada 2 — Funções puras de métricas de negócio (uma função por pergunta)."""

from typing import Any
import pandas as pd


def _filter_df(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    only_completed: bool = True,
) -> pd.DataFrame:
    filtrado = df.copy()
    if only_completed:
        filtrado = filtrado[filtrado["status"] == "concluido"]
    if category and category.lower() not in ("todas", "all"):
        filtrado = filtrado[filtrado["categoria"].str.lower() == category.strip().lower()]
    if start_date:
        filtrado = filtrado[filtrado["data_pedido"] >= pd.to_datetime(start_date)]
    if end_date:
        filtrado = filtrado[filtrado["data_pedido"] <= pd.to_datetime(end_date)]
    return filtrado


def get_total_revenue(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Calcula a receita total de pedidos concluídos (com filtros opcionais)."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    return {
        "metrica": "receita_total",
        "valor": round(float(base["receita"].sum()), 2),
        "moeda": "BRL",
        "categoria": category or "Todas",
        "periodo": {"inicio": start_date, "fim": end_date},
    }


def get_total_orders(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Conta o total de pedidos concluídos."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    return {
        "metrica": "pedidos_concluidos",
        "valor": int(len(base)),
        "categoria": category or "Todas",
        "periodo": {"inicio": start_date, "fim": end_date},
    }


def get_average_ticket(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Calcula o ticket médio sobre pedidos concluídos."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    ticket = float(base["receita"].mean()) if not base.empty else 0.0
    return {
        "metrica": "ticket_medio",
        "valor": round(ticket, 2),
        "moeda": "BRL",
        "categoria": category or "Todas",
        "periodo": {"inicio": start_date, "fim": end_date},
    }


def get_unique_customers(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Conta clientes únicos com pedidos concluídos."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    return {
        "metrica": "clientes_unicos",
        "valor": int(base["cliente_id"].nunique()),
        "categoria": category or "Todas",
        "periodo": {"inicio": start_date, "fim": end_date},
    }


def get_cancellation_rate(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Calcula a taxa de cancelamento (%) sobre o total de pedidos."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=False)
    total = len(base)
    cancelados = int((base["status"] == "cancelado").sum())
    taxa = (cancelados / total * 100.0) if total > 0 else 0.0
    return {
        "metrica": "taxa_cancelamento_pct",
        "valor": round(taxa, 2),
        "pedidos_cancelados": cancelados,
        "total_pedidos": total,
        "categoria": category or "Todas",
        "periodo": {"inicio": start_date, "fim": end_date},
    }


def get_average_revenue_per_customer(
    df: pd.DataFrame,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """[Evolução 1] Calcula a receita média por cliente único (ARPU) sobre pedidos concluídos."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    clientes = int(base["cliente_id"].nunique())
    receita = float(base["receita"].sum())
    arpu = (receita / clientes) if clientes > 0 else 0.0
    return {
        "metrica": "receita_media_por_cliente",
        "valor": round(arpu, 2),
        "moeda": "BRL",
        "receita_total": round(receita, 2),
        "clientes_unicos": clientes,
        "categoria": category or "Todas",
        "periodo": {"inicio": start_date, "fim": end_date},
    }


def get_top_cities(
    df: pd.DataFrame,
    top_n: int = 5,
    category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """[Evolução 2] Retorna as Top N cidades com maior receita em pedidos concluídos."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    agrupado = (
        base.groupby("cidade", as_index=False)
            .agg(receita=("receita", "sum"), pedidos=("order_id", "count"))
            .sort_values("receita", ascending=False)
            .head(int(top_n))
    )
    cidades = [
        {"cidade": row["cidade"], "receita": round(float(row["receita"]), 2), "pedidos": int(row["pedidos"])}
        for _, row in agrupado.iterrows()
    ]
    return {
        "metrica": "top_cidades",
        "top_n": int(top_n),
        "categoria": category or "Todas",
        "cidades": cidades,
    }


def get_revenue_by_period(
    df: pd.DataFrame,
    start_date: str,
    end_date: str,
    category: str | None = None,
) -> dict[str, Any]:
    """[Evolução 3] Retorna resumo completo de vendas concluídas em um intervalo de datas."""
    base = _filter_df(df, category=category, start_date=start_date, end_date=end_date, only_completed=True)
    receita = float(base["receita"].sum())
    pedidos = int(len(base))
    clientes = int(base["cliente_id"].nunique())
    ticket = (receita / pedidos) if pedidos > 0 else 0.0
    arpu = (receita / clientes) if clientes > 0 else 0.0
    return {
        "metrica": "resumo_por_periodo",
        "inicio": start_date,
        "fim": end_date,
        "categoria": category or "Todas",
        "receita_total": round(receita, 2),
        "pedidos_concluidos": pedidos,
        "ticket_medio": round(ticket, 2),
        "clientes_unicos": clientes,
        "receita_media_por_cliente": round(arpu, 2),
        "moeda": "BRL",
    }


def get_monthly_revenue(df: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    """Retorna DataFrame com receita mensal e pedidos concluídos (usado no gráfico Plotly)."""
    base = _filter_df(df, category=category, only_completed=True)
    if base.empty:
        return pd.DataFrame(columns=["mes", "receita", "pedidos"])
    base["mes"] = base["data_pedido"].dt.to_period("M").astype(str)
    resumo = (
        base.groupby("mes", as_index=False)
            .agg(receita=("receita", "sum"), pedidos=("order_id", "count"))
            .sort_values("mes")
    )
    resumo["receita"] = resumo["receita"].round(2)
    return resumo


def get_revenue_by_category(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Retorna o ranking de receita e pedidos por categoria (pedidos concluídos)."""
    base = _filter_df(df, start_date=start_date, end_date=end_date, only_completed=True)
    agrupado = (
        base.groupby("categoria", as_index=False)
            .agg(receita=("receita", "sum"), pedidos=("order_id", "count"))
            .sort_values("receita", ascending=False)
    )
    return {
        "metrica": "receita_por_categoria",
        "categorias": [
            {"categoria": row["categoria"], "receita": round(float(row["receita"]), 2), "pedidos": int(row["pedidos"])}
            for _, row in agrupado.iterrows()
        ],
    }
