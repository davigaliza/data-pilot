"""Camada 1 — Limpeza e preparação dos dados de vendas (salva e lê com ';' e ',')."""

from pathlib import Path
import unicodedata
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw" / "sales.csv"
CLEAN_PATH = BASE_DIR / "data" / "processed" / "sales_clean.csv"


def _normalizar_status(valor: str) -> str:
    texto = str(valor).strip().lower()
    sem_acento = "".join(
        ch for ch in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(ch)
    )
    mapa = {
        "concluido": "concluido",
        "completed": "concluido",
        "finalizado": "concluido",
        "cancelado": "cancelado",
        "canceled": "cancelado",
        "pendente": "pendente",
        "pending": "pendente",
    }
    return mapa.get(sem_acento, sem_acento)


def clean_sales_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa datas, padroniza status/textos, remove duplicados e cria coluna receita."""
    df = df_raw.copy()

    # 1. Padronização de textos
    for col in ("order_id", "cliente_id", "categoria", "produto", "cidade"):
        df[col] = df[col].astype(str).str.strip()

    # 2. Conversão segura de datas (ISO YYYY-MM-DD primeiro, depois BR DD/MM/YYYY — evita troca mês/dia!)
    datas_iso = pd.to_datetime(df["data_pedido"], format="%Y-%m-%d", errors="coerce")
    datas_br = pd.to_datetime(df["data_pedido"], format="%d/%m/%Y", errors="coerce")
    df["data_pedido"] = datas_iso.fillna(datas_br)

    # 3. Padronização de status
    df["status"] = df["status"].map(_normalizar_status)

    # 4. Tipos numéricos seguros
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["preco_unitario"] = (
        df["preco_unitario"]
        .astype(str)
        .str.replace(",", ".", regex=False)
        .pipe(pd.to_numeric, errors="coerce")
    )

    # 5. Remoção de registros inválidos e duplicados
    df = df.dropna(subset=["order_id", "data_pedido", "quantidade", "preco_unitario"])
    df = df[df["quantidade"] > 0]
    df = df[df["preco_unitario"] > 0]
    df = df.drop_duplicates(subset=["order_id"], keep="first")

    # 6. Criação da coluna de receita e ordenação temporal
    df["quantidade"] = df["quantidade"].astype(int)
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    df = df.sort_values("data_pedido").reset_index(drop=True)
    return df


def prepare_sales_data(raw_path: Path = RAW_PATH, clean_path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Executa o pipeline de limpeza e salva com ';' como separador e ',' como decimal."""
    df_raw = pd.read_csv(raw_path, encoding="utf-8")
    df_clean = clean_sales_dataframe(df_raw)

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(
        clean_path,
        sep=";",
        decimal=",",
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d",
    )
    return df_clean


def load_clean_data(clean_path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Lê o arquivo limpo usando exatamente ';' como separador e ',' como decimal."""
    if not clean_path.exists():
        prepare_sales_data(clean_path=clean_path)

    return pd.read_csv(
        clean_path,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
        parse_dates=["data_pedido"],
    )


if __name__ == "__main__":
    df_limpo = prepare_sales_data()
    print(f"Base limpa salva em: {CLEAN_PATH} ({len(df_limpo)} pedidos válidos)")
