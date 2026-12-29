"""Camada 4 — Agente de IA com chamada de ferramentas (Tool Calling) via OpenRouter, sem framework."""

from dataclasses import dataclass, field
import json
import os
import re
from typing import Any, Callable

from dotenv import load_dotenv
import pandas as pd
import requests

from src.metrics import (
    get_average_revenue_per_customer,
    get_average_ticket,
    get_cancellation_rate,
    get_revenue_by_category,
    get_revenue_by_period,
    get_top_cities,
    get_total_orders,
    get_total_revenue,
    get_unique_customers,
)

load_dotenv()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

SYSTEM_PROMPT = (
    "Você é o Data Pilot, um assistente de análise de vendas em português do Brasil. "
    "REGRA ABSOLUTA: você NUNCA calcula nem inventa números. "
    "Sempre chame a(s) ferramenta(s) adequada(s) para obter os números exatos calculados em Python "
    "e explique o resultado de forma clara, objetiva e amigável usando R$ no formato brasileiro."
)

TOOL_REGISTRY: dict[str, Callable[..., dict[str, Any]]] = {
    "get_total_revenue": get_total_revenue,
    "get_total_orders": get_total_orders,
    "get_average_ticket": get_average_ticket,
    "get_unique_customers": get_unique_customers,
    "get_cancellation_rate": get_cancellation_rate,
    "get_average_revenue_per_customer": get_average_revenue_per_customer,
    "get_top_cities": get_top_cities,
    "get_revenue_by_period": get_revenue_by_period,
    "get_revenue_by_category": get_revenue_by_category,
}

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_total_revenue",
            "description": "Calcula a receita total (faturamento) dos pedidos concluídos. Aceita filtro opcional por categoria ou datas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Nome da categoria (opcional), ex.: 'Informática'."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_total_orders",
            "description": "Retorna a quantidade total de pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Categoria opcional."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_average_ticket",
            "description": "Calcula o ticket médio (receita média por pedido concluído).",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Categoria opcional."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_unique_customers",
            "description": "Retorna o número de clientes únicos que fizeram pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Categoria opcional."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_cancellation_rate",
            "description": "Calcula a taxa de cancelamento (%) e a quantidade de pedidos cancelados.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Categoria opcional."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_average_revenue_per_customer",
            "description": "Calcula a receita média por cliente único (ARPU) sobre pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Categoria opcional."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_cities",
            "description": "Lista o ranking das cidades que mais vendem em receita (padrão: top 5 cidades).",
            "parameters": {
                "type": "object",
                "properties": {
                    "top_n": {"type": "integer", "description": "Quantas cidades retornar (padrão 5)."},
                    "category": {"type": "string", "description": "Categoria opcional."},
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_revenue_by_period",
            "description": "Calcula o resumo completo de vendas concluídas (receita, pedidos, ticket médio, clientes e receita por cliente) para um intervalo específico de datas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string", "description": "Data inicial no formato YYYY-MM-DD."},
                    "end_date": {"type": "string", "description": "Data final no formato YYYY-MM-DD."},
                    "category": {"type": "string", "description": "Categoria opcional."},
                },
                "required": ["start_date", "end_date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_revenue_by_category",
            "description": "Retorna o ranking de receita e pedidos por categoria de produto.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                    "end_date": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                },
            },
        },
    },
]


@dataclass
class AgentResponse:
    answer: str
    mode: str  # "openrouter" ou "local_demo"
    tool_calls_trace: list[dict[str, Any]] = field(default_factory=list)


def _format_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def execute_tool(df: pd.DataFrame, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Executa com segurança uma ferramenta registrada em TOOL_REGISTRY."""
    func = TOOL_REGISTRY.get(tool_name)
    if func is None:
        return {"erro": f"Ferramenta desconhecida: {tool_name}"}
    clean_args = {k: v for k, v in (arguments or {}).items() if v is not None and v != ""}
    return func(df, **clean_args)


def _extract_category(question: str, df: pd.DataFrame) -> str | None:
    q = question.lower()
    for cat in df["categoria"].dropna().unique():
        if cat.lower() in q:
            return str(cat)
    return None


def _run_local_demo_router(question: str, df: pd.DataFrame) -> AgentResponse:
    """Roteador determinístico local usando as MESMAS ferramentas de src/metrics.py (usado se não houver chave OpenRouter)."""
    q = question.lower()
    datas = re.findall(r"\d{4}-\d{2}-\d{2}", question)
    categoria = _extract_category(question, df)

    if len(datas) >= 2:
        args = {"start_date": datas[0], "end_date": datas[1]}
        if categoria:
            args["category"] = categoria
        res = execute_tool(df, "get_revenue_by_period", args)
        ans = (
            f"No período de **{res['inicio']}** a **{res['fim']}** (categoria: **{res['categoria']}**):\n"
            f"- **Receita total:** {_format_brl(res['receita_total'])}\n"
            f"- **Pedidos concluídos:** {res['pedidos_concluidos']}\n"
            f"- **Ticket médio:** {_format_brl(res['ticket_medio'])}\n"
            f"- **Clientes únicos:** {res['clientes_unicos']}\n"
            f"- **Receita média por cliente:** {_format_brl(res['receita_media_por_cliente'])}"
        )
        return AgentResponse(ans, "local_demo", [{"tool": "get_revenue_by_period", "args": args, "result": res}])

    if "cidade" in q or "cidades" in q:
        args = {"top_n": 5}
        if categoria:
            args["category"] = categoria
        res = execute_tool(df, "get_top_cities", args)
        linhas = [
            f"{i}. **{c['cidade']}** — {_format_brl(c['receita'])} ({c['pedidos']} pedidos)"
            for i, c in enumerate(res["cidades"], start=1)
        ]
        ans = f"As **Top {res['top_n']} cidades** em receita (categoria: **{res['categoria']}**) são:\n" + "\n".join(linhas)
        return AgentResponse(ans, "local_demo", [{"tool": "get_top_cities", "args": args, "result": res}])

    if "por cliente" in q or "arpu" in q:
        args = {"category": categoria} if categoria else {}
        res = execute_tool(df, "get_average_revenue_per_customer", args)
        ans = (
            f"A **receita média por cliente** (categoria: **{res['categoria']}**) é de "
            f"**{_format_brl(res['valor'])}** ({_format_brl(res['receita_total'])} divididos entre **{res['clientes_unicos']} clientes únicos**)."
        )
        return AgentResponse(ans, "local_demo", [{"tool": "get_average_revenue_per_customer", "args": args, "result": res}])

    if "cancel" in q:
        args = {"category": categoria} if categoria else {}
        res = execute_tool(df, "get_cancellation_rate", args)
        ans = (
            f"A **taxa de cancelamento** (categoria: **{res['categoria']}**) é de **{res['valor']:.2f}%** "
            f"({res['pedidos_cancelados']} cancelados de {res['total_pedidos']} pedidos no total)."
        )
        return AgentResponse(ans, "local_demo", [{"tool": "get_cancellation_rate", "args": args, "result": res}])

    if "ticket" in q:
        args = {"category": categoria} if categoria else {}
        res = execute_tool(df, "get_average_ticket", args)
        ans = f"O **ticket médio** dos pedidos concluídos (categoria: **{res['categoria']}**) é **{_format_brl(res['valor'])}**."
        return AgentResponse(ans, "local_demo", [{"tool": "get_average_ticket", "args": args, "result": res}])

    if "cliente" in q:
        args = {"category": categoria} if categoria else {}
        res = execute_tool(df, "get_unique_customers", args)
        ans = f"Temos **{res['valor']} clientes únicos** com pedidos concluídos (categoria: **{res['categoria']}**)."
        return AgentResponse(ans, "local_demo", [{"tool": "get_unique_customers", "args": args, "result": res}])

    if "categoria" in q and not categoria:
        res = execute_tool(df, "get_revenue_by_category", {})
        linhas = [
            f"- **{c['categoria']}:** {_format_brl(c['receita'])} ({c['pedidos']} pedidos)"
            for c in res["categorias"]
        ]
        ans = "Ranking de receita por **categoria** (pedidos concluídos):\n" + "\n".join(linhas)
        return AgentResponse(ans, "local_demo", [{"tool": "get_revenue_by_category", "args": {}, "result": res}])

    if "pedido" in q:
        args = {"category": categoria} if categoria else {}
        res = execute_tool(df, "get_total_orders", args)
        ans = f"Foram registrados **{res['valor']} pedidos concluídos** (categoria: **{res['categoria']}**)."
        return AgentResponse(ans, "local_demo", [{"tool": "get_total_orders", "args": args, "result": res}])

    args = {"category": categoria} if categoria else {}
    res = execute_tool(df, "get_total_revenue", args)
    ans = f"A **receita total** de pedidos concluídos (categoria: **{res['categoria']}**) é **{_format_brl(res['valor'])}**."
    return AgentResponse(ans, "local_demo", [{"tool": "get_total_revenue", "args": args, "result": res}])


def ask_data_pilot(question: str, df: pd.DataFrame) -> AgentResponse:
    """Envia a pergunta ao OpenRouter com Tool Calling; usa fallback local se não houver chave configurada."""
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()

    if not api_key or api_key == "sua_chave_openrouter_aqui":
        return _run_local_demo_router(question, df)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/davigaliza/data-pilot",
        "X-Title": "Data Pilot",
    }

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    try:
        # Chamada 1: o modelo decide qual(is) ferramenta(s) chamar
        resp1 = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json={"model": model, "messages": messages, "tools": TOOLS, "tool_choice": "auto"},
            timeout=30,
        )
        resp1.raise_for_status()
        assistant_msg = resp1.json()["choices"][0]["message"]
        tool_calls = assistant_msg.get("tool_calls") or []

        if not tool_calls:
            return AgentResponse(
                answer=assistant_msg.get("content") or "Não foi possível gerar resposta.",
                mode="openrouter",
            )

        messages.append(assistant_msg)
        trace: list[dict[str, Any]] = []

        for tc in tool_calls:
            fn_name = tc["function"]["name"]
            raw_args = tc["function"].get("arguments") or "{}"
            fn_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            result = execute_tool(df, fn_name, fn_args)
            trace.append({"tool": fn_name, "args": fn_args, "result": result})
            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "name": fn_name,
                "content": json.dumps(result, ensure_ascii=False),
            })

        # Chamada 2: o modelo apenas explica em português os números exatos calculados pelo Python
        resp2 = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json={"model": model, "messages": messages},
            timeout=30,
        )
        resp2.raise_for_status()
        final_text = resp2.json()["choices"][0]["message"].get("content", "")
        return AgentResponse(answer=final_text, mode="openrouter", tool_calls_trace=trace)

    except requests.exceptions.RequestException as erro:
        fallback = _run_local_demo_router(question, df)
        fallback.answer += f"\n\n*(Aviso: OpenRouter indisponível no momento — `{erro}` — resposta calculada pelas ferramentas Python locais.)*"
        return fallback
