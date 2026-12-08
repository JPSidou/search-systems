"""Carrega e valida a rede P2P a partir de um arquivo YAML.

Também implementa a entrada (join) e a saída (leave) de nós, mantendo as
regras da rede: conexa e com 2 a 3 vizinhos por nó.
"""
import re
from collections import deque

import yaml

# Restrição do enunciado: todo nó tem no mínimo 2 e no máximo 3 vizinhos.
MIN_NEIGHBORS = 2
MAX_NEIGHBORS = 3


class Network:
    def __init__(self, num_nodes, resources, edges,
                 min_neighbors=MIN_NEIGHBORS, max_neighbors=MAX_NEIGHBORS):
        self.num_nodes = num_nodes
        self.min_neighbors = min_neighbors
        self.max_neighbors = max_neighbors
        self.resources = resources          # nó -> set de recursos
        self.neighbors = {n: set() for n in resources}
        for a, b in edges:
            self.neighbors.setdefault(a, set()).add(b)
            self.neighbors.setdefault(b, set()).add(a)
        self.clear_cache()

    def clear_cache(self):
        """Cache da busca informada: nó -> {recurso: nó dono}."""
        self.cache = {n: {} for n in self.neighbors}

    @property
    def nodes(self):
        return sorted(self.neighbors, key=_natural_key)

    @property
    def edges(self):
        """Lista de arestas (a, b), cada uma uma única vez."""
        return sorted({tuple(sorted((a, b), key=_natural_key))
                       for a, nbs in self.neighbors.items() for b in nbs},
                      key=lambda e: (_natural_key(e[0]), _natural_key(e[1])))

    def degree(self, node):
        return len(self.neighbors[node] - {node})

    def validate(self):
        """Retorna a lista de erros encontrados (vazia se a rede for válida)."""
        errors = []

        if (self.min_neighbors, self.max_neighbors) != (MIN_NEIGHBORS, MAX_NEIGHBORS):
            errors.append(
                f"min_neighbors/max_neighbors = {self.min_neighbors}/{self.max_neighbors}, "
                f"mas o enunciado exige {MIN_NEIGHBORS}/{MAX_NEIGHBORS}"
            )

        if len(self.neighbors) != self.num_nodes:
            errors.append(f"num_nodes={self.num_nodes}, mas a rede tem {len(self.neighbors)} nós")

        for node in self.nodes:
            if node in self.neighbors[node]:
                errors.append(f"aresta de um nó para ele mesmo: {node}")

        owners = {}
        for node in self.nodes:
            for res in self.resources.get(node, ()):
                owners.setdefault(res, []).append(node)
        for res, nodes in sorted(owners.items(), key=lambda kv: _natural_key(kv[0])):
            if len(nodes) > 1:
                errors.append(f"recurso {res} aparece em mais de um nó: {', '.join(nodes)}")

        for node in self.nodes:
            if not self.resources.get(node):
                errors.append(f"nó sem recursos: {node}")
            degree = self.degree(node)
            if not MIN_NEIGHBORS <= degree <= MAX_NEIGHBORS:
                errors.append(
                    f"{node} tem {degree} vizinhos (permitido: {MIN_NEIGHBORS}..{MAX_NEIGHBORS})"
                )

        if not self._is_connected():
            errors.append("a rede está particionada (não é conexa)")

        return errors

    def _is_connected(self):
        if not self.neighbors:
            return False
        start = next(iter(self.neighbors))
        seen = {start}
        queue = deque([start])
        while queue:
            for nb in self.neighbors[queue.popleft()]:
                if nb not in seen:
                    seen.add(nb)
                    queue.append(nb)
        return len(seen) == len(self.neighbors)

    def _components(self):
        comps, seen = [], set()
        for start in self.nodes:
            if start in seen:
                continue
            comp, queue = [], deque([start])
            seen.add(start)
            while queue:
                node = queue.popleft()
                comp.append(node)
                for nb in sorted(self.neighbors[node], key=_natural_key):
                    if nb not in seen:
                        seen.add(nb)
                        queue.append(nb)
            comps.append(comp)
        return comps

    # ------------------------------------------------------------------
    # Entrada e saída de nós. Cada passo do protocolo vira uma linha em `log`,
    # para o prompt mostrar as mensagens trocadas.
    # ------------------------------------------------------------------
    def _connect(self, a, b, log):
        self.neighbors[a].add(b)
        self.neighbors[b].add(a)
        log.append(f"{a} <-> {b}: viram vizinhos")

    def _disconnect(self, a, b, log):
        self.neighbors[a].discard(b)
        self.neighbors[b].discard(a)
        log.append(f"{a} -x- {b}: deixam de ser vizinhos")

    def _has_slot(self, node):
        return self.degree(node) < MAX_NEIGHBORS

    def join(self, new, known, resources):
        """Novo nó `new` entra na rede conhecendo só o nó `known`.

        1. `new` manda JOIN para `known`, que responde com a lista dos seus vizinhos.
        2. Se `known` e algum vizinho X dele têm vaga (< 3 vizinhos), `new` se liga
           aos dois e fica com 2 vizinhos.
        3. Senão, `new` se coloca "no meio" da aresta known–X: a aresta known–X
           some e entram new–known e new–X. Assim known e X continuam com o mesmo
           número de vizinhos, `new` fica com 2 e a rede continua conexa.
        Retorna a lista de mensagens/ações (log).
        """
        if new in self.neighbors:
            raise ValueError(f"já existe um nó com id {new}")
        if known not in self.neighbors:
            raise ValueError(f"nó conhecido inexistente: {known}")
        resources = set(resources)
        if not resources:
            raise ValueError("o novo nó precisa ter pelo menos 1 recurso")
        taken = {r: n for n, rs in self.resources.items() for r in rs}
        repeated = sorted(r for r in resources if r in taken)
        if repeated:
            raise ValueError("recurso já existe na rede (ids devem ser únicos): "
                             + ", ".join(f"{r} (em {taken[r]})" for r in repeated))

        nbs = sorted(self.neighbors[known], key=_natural_key)
        log = [f"{new} -> {known}: JOIN",
               f"{known} -> {new}: meus vizinhos são [{', '.join(nbs)}]"]
        self.neighbors[new] = set()
        self.resources[new] = resources
        self.cache[new] = {}
        self.num_nodes += 1

        free = [x for x in nbs if self._has_slot(x)]
        if self._has_slot(known) and free:
            log.append(f"{new}: {known} e {free[0]} têm vaga, me ligo aos dois")
            self._connect(new, known, log)
            self._connect(new, free[0], log)
        else:
            # Prefere um vizinho com vaga (se houver); senão, qualquer um.
            other = (free or nbs)[0]
            log.append(f"{new}: sem vagas suficientes, entro no meio da aresta {known}–{other}")
            self._disconnect(known, other, log)
            self._connect(new, known, log)
            self._connect(new, other, log)
        return log

    def leave(self, node):
        """Nó `node` sai da rede avisando os vizinhos.

        1. `node` manda LEAVE para cada vizinho, junto com a lista dos seus
           vizinhos (assim os que ficam sabem com quem podem se religar).
        2. `node` sai: some da rede, junto com seus recursos e entradas de cache
           que apontavam para ele.
        3. Reparo da rede pelos antigos vizinhos:
           a) se a rede ficou partida, liga os pedaços (cada pedaço tem pelo
              menos um antigo vizinho, que perdeu uma ligação e tem vaga);
           b) quem ficou com menos de 2 vizinhos procura, a partir dos vizinhos,
              o nó mais próximo com vaga e se liga a ele; se não houver vaga,
              entra no meio de uma aresta próxima.
        Retorna a lista de mensagens/ações (log).
        """
        if node not in self.neighbors:
            raise ValueError(f"nó inexistente: {node}")
        if len(self.neighbors) - 1 <= MIN_NEIGHBORS:
            raise ValueError(f"a rede ficaria com {len(self.neighbors) - 1} nós; não dá "
                             f"para cada nó ter {MIN_NEIGHBORS} vizinhos")

        old = sorted(self.neighbors[node] - {node}, key=_natural_key)
        log = [f"{node} -> {nb}: LEAVE (meus vizinhos eram [{', '.join(old)}])" for nb in old]
        for nb in old:
            self.neighbors[nb].discard(node)
        del self.neighbors[node]
        self.resources.pop(node, None)
        self.cache.pop(node, None)
        for c in self.cache.values():
            for res in [r for r, owner in c.items() if owner == node]:
                del c[res]
        self.num_nodes -= 1
        log.append(f"{node} saiu da rede")

        def pick(comp):
            """Nó com vaga do pedaço: antigos vizinhos primeiro, depois menor grau."""
            options = [n for n in comp if self._has_slot(n)]
            if not options:
                return None
            return min(options, key=lambda n: (n not in old, self.degree(n), _natural_key(n)))

        # a) religa os pedaços da rede
        comps = self._components()
        while len(comps) > 1:
            a, b = pick(comps[0]), pick(comps[1])
            if a is None or b is None:
                log.append("AVISO: não foi possível religar a rede (sem vagas)")
                break
            log.append(f"{a}: a rede partiu, me ligo a {b}")
            self._connect(a, b, log)
            comps = self._components()

        # b) garante o mínimo de vizinhos
        for v in old:
            while self.degree(v) < MIN_NEIGHBORS:
                w = self._nearest_with_slot(v)
                if w is not None:
                    log.append(f"{v}: fiquei com {self.degree(v)} vizinho(s), me ligo a {w}")
                    self._connect(v, w, log)
                    continue
                edge = self._nearest_edge(v)
                if edge is None:
                    log.append(f"AVISO: {v} continua com {self.degree(v)} vizinho(s)")
                    break
                x, y = edge
                log.append(f"{v}: sem vagas por perto, entro no meio da aresta {x}–{y}")
                self._disconnect(x, y, log)
                self._connect(v, x, log)
                self._connect(v, y, log)
        return log

    def _bfs_from(self, start):
        """Nós em ordem de distância a partir de `start` (sem incluir `start`)."""
        seen, order, queue = {start}, [], deque([start])
        while queue:
            for nb in sorted(self.neighbors[queue.popleft()], key=_natural_key):
                if nb not in seen:
                    seen.add(nb)
                    order.append(nb)
                    queue.append(nb)
        return order

    def _nearest_with_slot(self, v):
        for w in self._bfs_from(v):
            if w not in self.neighbors[v] and self._has_slot(w):
                return w
        return None

    def _nearest_edge(self, v):
        """Aresta x–y mais próxima de v, com x e y ainda não vizinhos de v.
        Só serve se v puder ganhar 2 vizinhos sem passar do máximo."""
        if self.degree(v) + 2 > MAX_NEIGHBORS:
            return None
        for x in self._bfs_from(v):
            if x in self.neighbors[v]:
                continue
            for y in sorted(self.neighbors[x], key=_natural_key):
                if y != v and y not in self.neighbors[v]:
                    return x, y
        return None

    def summary(self):
        lines = [f"Rede com {len(self.neighbors)} nós e {len(self.edges)} arestas"]
        for node in self.nodes:
            nbs = ", ".join(sorted(self.neighbors[node], key=_natural_key))
            res = ", ".join(sorted(self.resources.get(node, ()), key=_natural_key))
            lines.append(f"  {node}: vizinhos=[{nbs}] recursos=[{res}]")
        return "\n".join(lines)


class ConfigError(Exception):
    """Arquivo de configuração ausente ou mal formatado."""


def load_network(path):
    try:
        with open(path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
    except OSError as e:
        raise ConfigError(f"não foi possível abrir '{path}': {e.strerror}") from e
    except yaml.YAMLError as e:
        raise ConfigError(f"'{path}' não é um YAML/JSON válido:\n{e}") from e

    if not isinstance(cfg, dict):
        raise ConfigError(f"'{path}' deve conter os campos num_nodes, resources e edges "
                          "(min_neighbors e max_neighbors são opcionais)")

    params = {}
    for key in ("num_nodes", "min_neighbors", "max_neighbors"):
        if key not in cfg:
            if key == "num_nodes":
                raise ConfigError(f"campo obrigatório ausente: {key}")
            continue  # opcional: o padrão é a restrição do enunciado (2 a 3)
        try:
            params[key] = int(cfg[key])
        except (TypeError, ValueError):
            raise ConfigError(f"{key} deve ser um número inteiro (veio {cfg[key]!r})") from None

    raw_resources = cfg.get("resources") or {}
    if not isinstance(raw_resources, dict):
        raise ConfigError("resources deve ter o formato 'nó: recurso1, recurso2'")
    resources = {str(node): set(_split(items)) for node, items in raw_resources.items()}

    return Network(resources=resources, edges=_parse_edges(cfg.get("edges")), **params)


def _parse_edges(raw):
    """Aceita as arestas como lista (`- n1, n2` ou `[n1, n2]`) ou no formato do
    enunciado, uma por linha sem hífen (`n1, n2`). Nesse último caso o YAML junta
    as linhas num único texto ('n1, n2 n2, n3'), então separamos de 2 em 2 nomes."""
    if raw is None:
        return []
    if isinstance(raw, str):
        names = re.split(r"[\s,]+", raw.strip())
        if len(names) % 2:
            raise ConfigError(f"arestas mal formatadas (número ímpar de nós): {raw!r}")
        return list(zip(names[0::2], names[1::2]))
    if not isinstance(raw, list):
        raise ConfigError("edges deve ser uma lista de pares 'n1, n2'")

    edges = []
    for edge in raw:
        parts = _split(edge)
        if len(parts) != 2:
            raise ConfigError(f"aresta mal formatada: {edge!r} (esperado 'n1, n2')")
        edges.append((parts[0], parts[1]))
    return edges


def _split(value):
    """Aceita 'a, b' ou ['a', 'b'] e devolve ['a', 'b']."""
    if value is None:
        return []
    if isinstance(value, str):
        return [p.strip() for p in value.split(",") if p.strip()]
    return [str(v).strip() for v in value]


def _natural_key(name):
    """Ordena n2 antes de n10."""
    digits = "".join(c for c in name if c.isdigit())
    return (name.rstrip("0123456789"), int(digits) if digits else 0)


if __name__ == "__main__":
    import sys

    try:
        net = load_network(sys.argv[1])
    except ConfigError as e:
        sys.exit(f"Erro na configuração: {e}")
    errs = net.validate()
    print(net.summary())
    print("\nVálida!" if not errs else "\nErros:\n  - " + "\n  - ".join(errs))
