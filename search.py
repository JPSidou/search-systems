"""Algoritmos de busca em rede P2P não estruturada.

Regras de contagem (iguais para todos os algoritmos):
  - Cada envio de requisição de um nó para um vizinho conta 1 mensagem.
  - Ao encontrar o recurso, a resposta volta pelo caminho reverso até a origem;
    cada salto da resposta também conta 1 mensagem.
  - "Nós envolvidos" = origem + todo nó que recebeu pelo menos uma mensagem.
  - TTL é decrementado a cada salto; com TTL 0 a requisição não é repassada.

Toda mensagem diz quem está pedindo (origem), o que está sendo pedido
(recurso) e o TTL que ainda resta depois deste salto (ver `Message`).

Random walk com backtracking: o passeio só anda para vizinhos ainda não
visitados. Se o nó atual não tem mais nenhum, a requisição volta para o nó
de onde veio (backtrack) e tenta outro vizinho dali. Cada volta também é uma
mensagem e também gasta 1 de TTL.

Busca informada: cada nó tem um cache {recurso: dono}. Se um nó que recebe a
requisição já sabe onde está o recurso, ele responde direto. Quando uma resposta
volta à origem, todos os nós do caminho guardam a localização no cache.
"""
import random
from collections import deque
from typing import NamedTuple

ALGORITHMS = ("flooding", "informed_flooding", "random_walk", "informed_random_walk",
              "random_walk_backtrack")


class Message(NamedTuple):
    """Uma mensagem trocada entre dois vizinhos.

    kind: "query" (requisição), "backtrack" (requisição voltando no random walk
    com backtracking) ou "reply" (resposta voltando para a origem).
    """
    kind: str
    sender: str
    receiver: str
    origin: str      # nó que pediu o recurso
    resource: str
    ttl: int | None  # TTL restante depois deste salto (None na resposta)
    found_at: str | None = None  # só na resposta: quem tem o recurso

    def describe(self):
        if self.kind == "reply":
            return (f"RESPOSTA  {self.sender} -> {self.receiver}  "
                    f"({self.resource} está em {self.found_at}; para {self.origin})")
        label = "BUSCA    " if self.kind == "query" else "BACKTRACK"
        return (f"{label} {self.sender} -> {self.receiver}  "
                f"(origem={self.origin}, recurso={self.resource}, ttl={self.ttl})")


def search(net, node_id, resource_id, ttl, algo, rng=None):
    if node_id not in net.neighbors:
        raise ValueError(f"nó inexistente: {node_id}")
    if algo not in ALGORITHMS:
        raise ValueError(f"algoritmo inválido: {algo} (use: {', '.join(ALGORITHMS)})")
    if ttl < 0:
        raise ValueError("ttl deve ser >= 0")

    informed = algo.startswith("informed_")
    if "flooding" in algo:
        return _flooding(net, node_id, resource_id, ttl, informed)
    if algo == "random_walk_backtrack":
        return _random_walk_backtrack(net, node_id, resource_id, ttl, rng or random.Random())
    return _random_walk(net, node_id, resource_id, ttl, informed, rng or random.Random())


def _lookup(net, node, resource, informed):
    """Retorna o dono do recurso se `node` o possui (ou conhece, via cache)."""
    if resource in net.resources.get(node, ()):
        return node
    if informed:
        return net.cache[node].get(resource)
    return None


def _result(net, found_at, path, messages, involved, resource, informed, events):
    """Finaliza a busca: conta a resposta e atualiza caches."""
    if found_at is not None:
        reply_hops = len(path) - 1
        messages += reply_hops
        for a, b in zip(reversed(path), list(reversed(path))[1:]):
            events.append(Message("reply", a, b, path[0], resource, None, found_at))
        if informed:
            for node in path:
                if node != found_at:
                    net.cache[node][resource] = found_at
    return {
        "found": found_at is not None,
        "found_at": found_at,
        "path": path,
        "messages": messages,
        "nodes_involved": len(involved),
        "involved": involved,
        "events": events,  # sequência de mensagens, útil para visualização
    }


def _flooding(net, origin, resource, ttl, informed):
    owner = _lookup(net, origin, resource, informed)
    if owner:
        return _result(net, owner, [origin], 0, {origin}, resource, informed, [])

    messages, seen, involved, events = 0, {origin}, {origin}, []
    queue = deque([(origin, ttl, [origin])])

    while queue:  # BFS: processa a rede "nível por nível" (hop a hop)
        node, node_ttl, path = queue.popleft()
        if node_ttl == 0:
            continue
        sender = path[-2] if len(path) > 1 else None
        for nb in sorted(net.neighbors[node]):
            if nb == sender:  # não devolve a requisição para quem a enviou
                continue
            messages += 1
            involved.add(nb)
            events.append(Message("query", node, nb, origin, resource, node_ttl - 1))
            if nb in seen:  # requisição duplicada: descartada
                continue
            seen.add(nb)
            new_path = path + [nb]
            owner = _lookup(net, nb, resource, informed)
            if owner:
                return _result(net, owner, new_path, messages, involved, resource, informed, events)
            queue.append((nb, node_ttl - 1, new_path))

    return _result(net, None, [origin], messages, involved, resource, informed, events)


def _random_walk(net, origin, resource, ttl, informed, rng):
    owner = _lookup(net, origin, resource, informed)
    if owner:
        return _result(net, owner, [origin], 0, {origin}, resource, informed, [])

    messages, involved, events = 0, {origin}, []
    walk, prev, node = [origin], None, origin

    while ttl > 0:
        options = net.neighbors[node] - {prev} or net.neighbors[node]  # evita voltar, se der
        nxt = rng.choice(sorted(options))
        messages += 1
        involved.add(nxt)
        events.append(Message("query", node, nxt, origin, resource, ttl - 1))
        walk.append(nxt)
        prev, node, ttl = node, nxt, ttl - 1
        owner = _lookup(net, node, resource, informed)
        if owner:
            return _result(net, owner, _without_loops(walk), messages, involved,
                           resource, informed, events)

    return _result(net, None, [origin], messages, involved, resource, informed, events)


def _random_walk_backtrack(net, origin, resource, ttl, rng):
    owner = _lookup(net, origin, resource, False)
    if owner:
        return _result(net, owner, [origin], 0, {origin}, resource, False, [])

    messages, involved, events = 0, {origin}, []
    visited, stack = {origin}, [origin]  # stack = caminho atual, da origem até aqui

    while ttl > 0:
        node = stack[-1]
        unvisited = sorted(net.neighbors[node] - visited)
        if unvisited:
            nxt = rng.choice(unvisited)
            kind = "query"
            visited.add(nxt)
            stack.append(nxt)
        elif len(stack) > 1:
            stack.pop()  # beco sem saída: volta para quem mandou
            nxt = stack[-1]
            kind = "backtrack"
        else:
            break  # voltou à origem sem nada para explorar: percorreu tudo
        ttl -= 1
        messages += 1
        involved.add(nxt)
        events.append(Message(kind, node, nxt, origin, resource, ttl))
        if kind == "query" and _lookup(net, nxt, resource, False):
            # a resposta volta pelo caminho atual, que não tem ciclos
            return _result(net, nxt, list(stack), messages, involved, resource, False, events)

    return _result(net, None, [origin], messages, involved, resource, False, events)


def _without_loops(walk):
    """Caminho de volta sem ciclos (cada nó lembra de quem recebeu a busca primeiro)."""
    path = []
    for node in walk:
        if node in path:
            path = path[: path.index(node) + 1]
        else:
            path.append(node)
    return path
