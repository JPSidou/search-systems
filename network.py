"""Carrega e valida a rede P2P a partir de um arquivo YAML."""
import re
from collections import deque

import yaml


class Network:
    def __init__(self, num_nodes, min_neighbors, max_neighbors, resources, edges):
        self.num_nodes = num_nodes
        self.min_neighbors = min_neighbors
        self.max_neighbors = max_neighbors
        self.resources = resources          # nó -> set de recursos
        self.edges = edges                  # lista de (a, b)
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

    def validate(self):
        """Retorna a lista de erros encontrados (vazia se a rede for válida)."""
        errors = []

        if len(self.neighbors) != self.num_nodes:
            errors.append(f"num_nodes={self.num_nodes}, mas a rede tem {len(self.neighbors)} nós")

        for a, b in self.edges:
            if a == b:
                errors.append(f"aresta de um nó para ele mesmo: {a}")

        for node in self.nodes:
            if not self.resources.get(node):
                errors.append(f"nó sem recursos: {node}")
            degree = len(self.neighbors[node] - {node})
            if not self.min_neighbors <= degree <= self.max_neighbors:
                errors.append(
                    f"{node} tem {degree} vizinhos (permitido: "
                    f"{self.min_neighbors}..{self.max_neighbors})"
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
        raise ConfigError(f"'{path}' deve conter os campos num_nodes, min_neighbors, "
                          "max_neighbors, resources e edges")

    params = {}
    for key in ("num_nodes", "min_neighbors", "max_neighbors"):
        if key not in cfg:
            raise ConfigError(f"campo obrigatório ausente: {key}")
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
