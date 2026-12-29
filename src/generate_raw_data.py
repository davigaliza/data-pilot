"""Gera uma base realista de vendas (data/raw/sales.csv) com sujeiras propositais para testar o pipeline de limpeza."""

from datetime import date, timedelta
from pathlib import Path
import random
import pandas as pd


def generate_raw_sales(output_path: Path, seed: int = 42, n_rows: int = 600) -> Path:
    rng = random.Random(seed)

    catalogo = {
        "Eletrônicos": [
            ("Smart TV 50\"", 2299.90),
            ("Fone Bluetooth ANC", 449.90),
            ("Caixa de Som Portátil", 329.50),
        ],
        "Informática": [
            ("Notebook Ultrafino", 3899.00),
            ("Monitor 27\" QHD", 1599.90),
            ("SSD NVMe 1TB", 489.90),
        ],
        "Casa e Escritório": [
            ("Cadeira Ergonômica", 1199.00),
            ("Mesa Regulável", 1450.00),
            ("Luminária LED Mesa", 189.90),
        ],
        "Acessórios": [
            ("Mouse Sem Fio Pro", 219.90),
            ("Teclado Mecânico", 389.90),
            ("Hub USB-C 7 em 1", 169.90),
        ],
        "Games": [
            ("Console Next-Gen", 3499.00),
            ("Controle Sem Fio", 399.90),
            ("Headset Gamer", 349.90),
        ],
    }

    cidades = [
        ("São Paulo", 0.28),
        ("Rio de Janeiro", 0.17),
        ("Belo Horizonte", 0.13),
        ("Curitiba", 0.11),
        ("Porto Alegre", 0.10),
        ("Brasília", 0.08),
        ("Salvador", 0.07),
        ("Recife", 0.06),
    ]
    nomes_cidades = [c[0] for c in cidades]
    pesos_cidades = [c[1] for c in cidades]

    # Variações propositais de status para exercitar a padronização
    status_concluido_variacoes = ["Concluído", "concluido", "CONCLUÍDO", " Concluído "]
    status_cancelado_variacoes = ["Cancelado", "cancelado", "CANCELADO "]
    status_pendente_variacoes = ["Pendente", "pendente"]

    inicio = date(2025, 1, 1)
    linhas = []

    for idx in range(1, n_rows + 1):
        # Sazonalidade leve (mais vendas no 2º semestre / Nov-Dez)
        dia_offset = rng.randint(0, 364)
        if rng.random() < 0.22:
            dia_offset = rng.randint(300, 364)
        dt = inicio + timedelta(days=dia_offset)

        # Mistura proposital de formatos de data (ISO e BR)
        data_str = dt.strftime("%Y-%m-%d") if idx % 3 != 0 else dt.strftime("%d/%m/%Y")

        categoria = rng.choices(
            list(catalogo.keys()),
            weights=[0.24, 0.26, 0.16, 0.20, 0.14],
            k=1,
        )[0]
        produto, preco = rng.choice(catalogo[categoria])
        quantidade = rng.choices([1, 2, 3, 4], weights=[0.62, 0.24, 0.10, 0.04], k=1)[0]
        cidade = rng.choices(nomes_cidades, weights=pesos_cidades, k=1)[0]
        cliente_id = f"CLI-{rng.randint(1, 210):04d}"

        sorteio_status = rng.random()
        if sorteio_status < 0.84:
            status = rng.choice(status_concluido_variacoes)
        elif sorteio_status < 0.94:
            status = rng.choice(status_cancelado_variacoes)
        else:
            status = rng.choice(status_pendente_variacoes)

        # Pequenas sujeiras de espaço em texto
        cat_suja = f" {categoria} " if idx % 11 == 0 else categoria
        cid_suja = f" {cidade}" if idx % 9 == 0 else cidade

        linhas.append({
            "order_id": f"PED-{idx:05d}",
            "data_pedido": data_str,
            "cliente_id": cliente_id,
            "categoria": cat_suja,
            "produto": produto,
            "cidade": cid_suja,
            "quantidade": quantidade,
            "preco_unitario": preco,
            "status": status,
        })

    # Adiciona 18 duplicatas exatas propositais para validar a deduplicação
    duplicatas = rng.sample(linhas, k=18)
    linhas.extend(duplicatas)

    df_raw = pd.DataFrame(linhas)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_raw.to_csv(output_path, index=False, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    destino = generate_raw_sales(base_dir / "data" / "raw" / "sales.csv")
    print(f"Base bruta gerada em: {destino}")
