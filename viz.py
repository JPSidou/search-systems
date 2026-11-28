"""Visualização da rede P2P e animação das buscas (networkx + matplotlib)."""
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.animation import FuncAnimation, PillowWriter

# Cores dos nós
IDLE = "#d9d9d9"      # não participou
ORIGIN = "#00b894"    # nó que iniciou a busca
INVOLVED = "#f2a600"  # recebeu a requisição
FOUND = "#e8453c"     # dono do recurso / respondeu
# Cores das mensagens
QUERY = "#257de0"
REPLY = "#f47230"


def _graph(net):
    g = nx.Graph()
    g.add_nodes_from(net.nodes)
    g.add_edges_from(net.edges)
    return g


def _layout(net, g):
    """Posição fixa dos nós (mesma rede = mesmo desenho)."""
    if not hasattr(net, "_pos"):
        net._pos = nx.spring_layout(g, seed=7, k=1.5 / len(g) ** 0.5, iterations=200)
    return net._pos


def _draw_base(net, ax, node_colors=None):
    g = _graph(net)
    pos = _layout(net, g)
    colors = [node_colors.get(n, IDLE) if node_colors else "#9dc8f7" for n in g.nodes]
    nx.draw_networkx_edges(g, pos, ax=ax, edge_color="#c8c8c8", width=1.2)
    nx.draw_networkx_nodes(g, pos, ax=ax, node_color=colors, node_size=520,
                           edgecolors="white", linewidths=2)
    nx.draw_networkx_labels(g, pos, ax=ax, font_size=8)
    ax.set_axis_off()
    return g, pos


def show_network(net):
    """Desenha a rede: nós, arestas e recursos de cada nó."""
    fig, ax = plt.subplots(figsize=(9, 7))
    g, pos = _draw_base(net, ax)
    if len(net.nodes) <= 15:  # mostra os recursos só em redes pequenas (senão polui)
        for n, (x, y) in pos.items():
            res = ",".join(sorted(net.resources.get(n, ())))
            ax.text(x, y - 0.09, res, ha="center", va="top", fontsize=7, color="#555")
    ax.set_title(f"Rede P2P: {len(net.nodes)} nós, {len(net.edges)} arestas")
    fig.tight_layout()
    plt.show()


def animate_search(net, result, origin, resource, algo, ttl, save_path=None, interval=600):
    """Anima as mensagens da busca, uma por quadro. Salva em GIF se save_path for dado."""
    events = result["events"]
    fig, ax = plt.subplots(figsize=(9, 7))

    def frame(i):
        ax.clear()
        colors = {origin: ORIGIN}
        for kind, a, b in events[:i]:
            if kind == "query" and b not in colors:
                colors[b] = INVOLVED
        done = i >= len(events)
        if done and result["found"]:
            replier = result["path"][-1]
            colors[replier] = FOUND
            colors[origin] = ORIGIN
        g, pos = _draw_base(net, ax, colors)

        # mensagens já enviadas (fracas) + mensagem atual (forte)
        sent = [(a, b) for kind, a, b in events[:i] if kind == "query"]
        nx.draw_networkx_edges(g, pos, edgelist=sent, ax=ax, edge_color=QUERY,
                               width=1.5, alpha=0.35)
        replies = [(a, b) for kind, a, b in events[:i] if kind == "reply"]
        nx.draw_networkx_edges(g, pos, edgelist=replies, ax=ax, edge_color=REPLY, width=3.5)
        if 0 < i <= len(events):
            kind, a, b = events[i - 1]
            nx.draw_networkx_edges(nx.DiGraph([(a, b)]), pos, ax=ax, arrows=True,
                                   arrowsize=22, width=3, node_size=520,
                                   edge_color=QUERY if kind == "query" else REPLY)

        msg_count = min(i, len(events))
        status = ""
        if done:
            status = (f"  |  ENCONTRADO em {result['found_at']}" if result["found"]
                      else "  |  NÃO ENCONTRADO")
        ax.set_title(f"{algo}: {origin} busca {resource} (TTL={ttl})\n"
                     f"mensagens: {msg_count}/{result['messages']}  |  "
                     f"nós envolvidos: {len(colors)}{status}", fontsize=11)
        _legend(ax)

    # +3 quadros parados no final para dar tempo de ler o resultado
    anim = FuncAnimation(fig, frame, frames=len(events) + 4, interval=interval, repeat=False)
    if save_path:
        anim.save(save_path, writer=PillowWriter(fps=max(1, 1000 // interval)))
        plt.close(fig)
        print(f"  animação salva em {save_path}")
    else:
        plt.show()


def _legend(ax):
    from matplotlib.lines import Line2D
    items = [
        Line2D([], [], marker="o", ls="", color=ORIGIN, markersize=10, label="origem"),
        Line2D([], [], marker="o", ls="", color=INVOLVED, markersize=10, label="recebeu a busca"),
        Line2D([], [], marker="o", ls="", color=FOUND, markersize=10, label="respondeu"),
        Line2D([], [], color=QUERY, lw=3, label="requisição"),
        Line2D([], [], color=REPLY, lw=3, label="resposta"),
    ]
    ax.legend(handles=items, loc="lower left", fontsize=8, frameon=False)
