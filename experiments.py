"""Experimentos comparativos dos algoritmos de busca.

Para cada rede x algoritmo x TTL, roda a MESMA sequência de buscas
(origem, recurso) e mede: média de mensagens, média de nós envolvidos e
taxa de sucesso. Também calcula mensagens por busca bem-sucedida
(total de mensagens / buscas que acharam o recurso), que junta custo e
eficácia num número só.

- As buscas escolhem recursos de um conjunto de 10 recursos "populares",
  pedidos por origens aleatórias. Isso simula o cenário real em que recursos
  populares são buscados várias vezes, que é quando o cache faz diferença.
- O cache da busca informada começa vazio em cada combinação e vai sendo
  preenchido ao longo da sequência.
- Tudo usa seed fixa: rodar de novo gera exatamente os mesmos números.

Uso: python3 experiments.py      (gera results/resultados.csv, .md e gráficos .png)
"""
import csv
import os
import random

from network import load_network
from search import ALGORITHMS, search

CONFIGS = [
    "configs/esparsa12.yaml",
    "configs/densa12.yaml",
    "configs/esparsa50.yaml",
    "configs/densa50.yaml",
]
TTLS = [1, 2, 3, 4, 6, 8]
NUM_QUERIES = 200
NUM_POPULAR = 10
SEED = 42
TABLE_TTL = 4  # TTL usado na tabela resumo
OUT_DIR = "results"


def make_queries(net, rng):
    """Lista de (origem, recurso), onde o recurso não está na própria origem."""
    owner = {r: n for n, rs in net.resources.items() for r in rs}
    popular = rng.sample(sorted(owner), NUM_POPULAR)
    queries = []
    while len(queries) < NUM_QUERIES:
        res = rng.choice(popular)
        origin = rng.choice(net.nodes)
        if owner[res] != origin:
            queries.append((origin, res))
    return queries


def run():
    rows = []
    for path in CONFIGS:
        net = load_network(path)
        assert not net.validate(), f"{path} inválida"
        name = os.path.splitext(os.path.basename(path))[0]
        queries = make_queries(net, random.Random(SEED))

        for algo in ALGORITHMS:
            for ttl in TTLS:
                net.clear_cache()
                rng = random.Random(SEED)
                results = [search(net, o, r, ttl, algo, rng) for o, r in queries]
                n = len(results)
                found = sum(r["found"] for r in results)
                total_msgs = sum(r["messages"] for r in results)
                rows.append({
                    "rede": name,
                    "algoritmo": algo,
                    "ttl": ttl,
                    "msgs_media": round(sum(r["messages"] for r in results) / n, 2),
                    "nos_media": round(sum(r["nodes_involved"] for r in results) / n, 2),
                    "sucesso_pct": round(100 * found / n, 1),
                    # sem nenhum sucesso o custo é indefinido (vazio no CSV, buraco no gráfico)
                    "msgs_por_sucesso": round(total_msgs / found, 2) if found else None,
                })
        print(f"ok: {name}")
    return rows


def save_csv(rows):
    with open(f"{OUT_DIR}/resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def save_table(rows):
    """Tabela resumo (Markdown) com TTL fixo, pronta para colar nos slides."""
    lines = [
        f"# Resumo (TTL = {TABLE_TTL}, {NUM_QUERIES} buscas por combinação)\n",
        "| Rede | Algoritmo | Mensagens (média) | Nós envolvidos (média) | Sucesso "
        "| Mensagens por sucesso |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r["ttl"] == TABLE_TTL:
            lines.append(f"| {r['rede']} | {r['algoritmo']} | {r['msgs_media']} | "
                         f"{r['nos_media']} | {r['sucesso_pct']}% | "
                         f"{r['msgs_por_sucesso'] if r['msgs_por_sucesso'] is not None else '-'} |")
    with open(f"{OUT_DIR}/resumo.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


# Paleta categórica validada (ordem fixa) + marcador por série como codificação extra
STYLE = {
    "flooding":             {"color": "#257de0", "marker": "o", "ls": "-"},
    "informed_flooding":    {"color": "#f47230", "marker": "s", "ls": "--"},
    "random_walk":          {"color": "#00b894", "marker": "^", "ls": "-"},
    "informed_random_walk": {"color": "#f2a600", "marker": "D", "ls": "--"},
    "random_walk_backtrack": {"color": "#8e5bd6", "marker": "v", "ls": "-."},
}


def plot(rows, metric, ylabel, title, filename, log=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = [os.path.splitext(os.path.basename(p))[0] for p in CONFIGS]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True)
    for ax, name in zip(axes.flat, names):
        for algo in ALGORITHMS:
            pts = [r for r in rows if r["rede"] == name and r["algoritmo"] == algo]
            st = STYLE[algo]
            ys = [p[metric] if p[metric] is not None else float("nan") for p in pts]
            ax.plot([p["ttl"] for p in pts], ys, label=algo,
                    color=st["color"], marker=st["marker"], linestyle=st["ls"],
                    linewidth=2, markersize=7, markeredgecolor="white", markeredgewidth=1.5)
        ax.set_title(name, fontsize=11, color="#222")
        ax.set_xticks(TTLS)
        ax.grid(True, color="#e6e6e6", linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#bbb")
        ax.tick_params(colors="#555", labelsize=9)
        if metric == "sucesso_pct":
            ax.set_ylim(0, 105)
        elif log:
            from matplotlib.ticker import FixedLocator, NullLocator, ScalarFormatter
            ax.set_yscale("log")
            ax.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100, 200, 500]))
            ax.yaxis.set_major_formatter(ScalarFormatter())
            ax.yaxis.set_minor_locator(NullLocator())
        else:
            ax.set_ylim(bottom=0)
    for ax in axes[1]:
        ax.set_xlabel("TTL", color="#444")
    for ax in axes[:, 0]:
        ax.set_ylabel(ylabel, color="#444")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.965), fontsize=10)
    fig.suptitle(title, fontsize=14, x=0.5, y=0.995, color="#111")
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(f"{OUT_DIR}/{filename}", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = run()
    save_csv(rows)
    save_table(rows)
    plot(rows, "msgs_media", "Mensagens (média)",
         "Mensagens trocadas por busca x TTL", "mensagens_por_ttl.png")
    plot(rows, "sucesso_pct", "Sucesso (%)",
         "Taxa de sucesso x TTL", "sucesso_por_ttl.png")
    plot(rows, "nos_media", "Nós envolvidos (média)",
         "Nós envolvidos por busca x TTL", "nos_por_ttl.png")
    plot(rows, "msgs_por_sucesso", "Mensagens por sucesso (log)",
         "Custo por busca bem-sucedida x TTL (menor é melhor)",
         "mensagens_por_sucesso.png", log=True)
    print(f"\nArquivos gerados em {OUT_DIR}/")
