"""Simulador de busca em rede P2P não estruturada.

Uso: .venv/bin/python main.py configs/esparsa12.yaml
"""
import random
import sys

from network import ConfigError, load_network
from search import ALGORITHMS, search

HELP = f"""Comandos:
  search <node_id> <resource_id> <ttl> <algo>   faz uma busca
         algos: {', '.join(ALGORITHMS)}
  animar <node_id> <resource_id> <ttl> <algo> [arquivo.gif]
                       faz a busca e anima as mensagens (ou salva GIF)
  rede                 mostra nós, vizinhos e recursos
  desenhar             abre uma janela com o desenho da rede
  cache [node_id]      mostra o cache da busca informada
  limpar               apaga o cache de todos os nós
  seed <n>             fixa a semente do random walk (reprodutível)
  help                 mostra esta ajuda
  sair                 encerra"""


def run_search(net, rng, args):
    if len(args) != 4:
        print("uso: search <node_id> <resource_id> <ttl> <algo>")
        return None
    node_id, resource_id, ttl, algo = args
    if not ttl.isdigit():
        print("erro: ttl deve ser um inteiro >= 0")
        return None
    try:
        r = search(net, node_id, resource_id, int(ttl), algo, rng)
    except ValueError as e:
        print(f"erro: {e}")
        return None

    if r["found"]:
        print(f"  ENCONTRADO: {resource_id} está em {r['found_at']}")
        if len(r["path"]) > 1:
            print(f"  caminho da resposta: {' -> '.join(reversed(r['path']))}")
        else:
            print(f"  {node_id} já sabia a localização (recurso local ou no cache)")
    else:
        print(f"  NÃO ENCONTRADO: {resource_id} (TTL esgotado ou recurso inexistente)")
    print(f"  mensagens trocadas: {r['messages']}")
    print(f"  nós envolvidos:     {r['nodes_involved']}")
    return r


def run_animation(net, rng, args):
    if len(args) not in (4, 5):
        print("uso: animar <node_id> <resource_id> <ttl> <algo> [arquivo.gif]")
        return
    r = run_search(net, rng, args[:4])
    if r is not None:
        import viz
        node_id, resource_id, ttl, algo = args[:4]
        viz.animate_search(net, r, node_id, resource_id, algo, ttl,
                           save_path=args[4] if len(args) == 5 else None)


def show_cache(net, args):
    nodes = args or net.nodes
    for node in nodes:
        if node not in net.cache:
            print(f"nó inexistente: {node}")
            continue
        entries = ", ".join(f"{res}->{owner}" for res, owner in sorted(net.cache[node].items()))
        print(f"  {node}: {entries or '(vazio)'}")


def main():
    if len(sys.argv) != 2:
        print("uso: python3 main.py <arquivo_config.yaml>")
        sys.exit(1)

    try:
        net = load_network(sys.argv[1])
    except ConfigError as e:
        print(f"Erro na configuração: {e}")
        sys.exit(1)
    errors = net.validate()
    if errors:
        print("Configuração INVÁLIDA:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    print(f"Configuração válida: {net.num_nodes} nós, {len(net.edges)} arestas.")
    print("Digite 'help' para ver os comandos.\n")
    rng = random.Random()

    while True:
        try:
            line = input("p2p> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        cmd, *args = line.split()

        if cmd == "search":
            run_search(net, rng, args)
        elif cmd == "animar":
            run_animation(net, rng, args)
        elif cmd == "rede":
            print(net.summary())
        elif cmd == "desenhar":
            import viz
            viz.show_network(net)
        elif cmd == "cache":
            show_cache(net, args)
        elif cmd == "limpar":
            net.clear_cache()
            print("  cache apagado.")
        elif cmd == "seed" and len(args) == 1 and args[0].isdigit():
            rng.seed(int(args[0]))
            print(f"  semente = {args[0]}")
        elif cmd == "help":
            print(HELP)
        elif cmd in ("sair", "exit", "quit"):
            break
        else:
            print("comando desconhecido. Digite 'help'.")


if __name__ == "__main__":
    main()
