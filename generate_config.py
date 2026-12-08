"""Gera uma rede P2P aleatória (e válida) no formato YAML do trabalho.

Uso: python3 generate_config.py <num_nodes> <min_neighbors> <max_neighbors> <saida.yaml> [seed]
Ex.: python3 generate_config.py 50 2 3 configs/aleatoria50.yaml 7

min/max definem o grau sorteado para cada nó e devem ficar dentro da
restrição do enunciado (2 a 3 vizinhos). Ex.: "3 3" gera uma rede em que todo
nó tem 3 vizinhos. O arquivo gerado usa sempre min_neighbors=2 e max_neighbors=3.
"""
import random
import sys

from network import MAX_NEIGHBORS, MIN_NEIGHBORS, load_network


def generate(num_nodes, min_nb, max_nb, rng):
    nodes = [f"n{i}" for i in range(1, num_nodes + 1)]
    nb = {n: set() for n in nodes}
    target = {n: rng.randint(min_nb, max_nb) for n in nodes}  # grau desejado de cada nó

    def connect(a, b):
        nb[a].add(b)
        nb[b].add(a)

    # 1) Árvore aleatória: garante que a rede é conexa
    order = nodes[:]
    rng.shuffle(order)
    for i, node in enumerate(order[1:], start=1):
        candidates = [p for p in order[:i] if len(nb[p]) < max_nb]
        connect(node, rng.choice(candidates))

    # 2) Arestas extras até cada nó chegar perto do seu grau desejado
    for _ in range(num_nodes * 20):
        a, b = rng.sample(nodes, 2)
        if b not in nb[a] and len(nb[a]) < target[a] and len(nb[b]) < target[b]:
            connect(a, b)

    # 3) Garante o mínimo de vizinhos
    for a in nodes:
        while len(nb[a]) < min_nb:
            options = [b for b in nodes if b != a and b not in nb[a] and len(nb[b]) < max_nb]
            if not options:
                sys.exit(f"não deu para dar {min_nb} vizinhos a {a} com essa seed (tente outra)")
            connect(a, rng.choice(options))

    # Recursos: 1 a 3 recursos únicos por nó (r1, r2, ...)
    resources, r = {}, 1
    for n in nodes:
        k = rng.randint(1, 3)
        resources[n] = [f"r{j}" for j in range(r, r + k)]
        r += k

    edges = sorted({tuple(sorted((a, b), key=lambda x: int(x[1:]))) for a in nodes for b in nb[a]},
                   key=lambda e: (int(e[0][1:]), int(e[1][1:])))
    return nodes, resources, edges


def to_yaml(num_nodes, min_nb, max_nb, nodes, resources, edges, seed):
    lines = [
        f"# Rede aleatória gerada por generate_config.py "
        f"(seed={seed}, grau sorteado entre {min_nb} e {max_nb})",
        f"num_nodes: {num_nodes}",
        f"min_neighbors: {MIN_NEIGHBORS}",
        f"max_neighbors: {MAX_NEIGHBORS}",
        "resources:",
    ]
    lines += [f"  {n}: {', '.join(resources[n])}" for n in nodes]
    lines.append("edges:")
    lines += [f"  - {a}, {b}" for a, b in edges]
    return "\n".join(lines) + "\n"


def main():
    if len(sys.argv) not in (5, 6):
        print(__doc__)
        sys.exit(1)
    num_nodes, min_nb, max_nb = map(int, sys.argv[1:4])
    out = sys.argv[4]
    if not MIN_NEIGHBORS <= min_nb <= max_nb <= MAX_NEIGHBORS:
        sys.exit(f"min/max devem respeitar {MIN_NEIGHBORS} <= min <= max <= {MAX_NEIGHBORS}")
    seed = int(sys.argv[5]) if len(sys.argv) == 6 else random.randrange(10**6)

    rng = random.Random(seed)
    nodes, resources, edges = generate(num_nodes, min_nb, max_nb, rng)
    with open(out, "w", encoding="utf-8") as f:
        f.write(to_yaml(num_nodes, min_nb, max_nb, nodes, resources, edges, seed))

    errors = load_network(out).validate()  # confere com o mesmo validador do programa
    if errors:
        print("Rede gerada é inválida (tente outra seed):\n  - " + "\n  - ".join(errors))
        sys.exit(1)
    print(f"{out}: {num_nodes} nós, {len(edges)} arestas, seed={seed} (válida)")


if __name__ == "__main__":
    main()
