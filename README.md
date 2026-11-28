# Busca em Sistemas P2P Não Estruturados

Trabalho 7 de Computação Distribuída: simulador de rede P2P não estruturada
com 4 algoritmos de busca: `flooding`, `informed_flooding`, `random_walk` e
`informed_random_walk`.

## Instalação

Requer Python 3.10+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Uso rápido

```bash
.venv/bin/python main.py configs/esparsa12.yaml
```

```
p2p> search n1 r12 4 flooding
  ENCONTRADO: r12 está em n8
  caminho da resposta: n8 -> n7 -> n1
  mensagens trocadas: 9
  nós envolvidos:     8
p2p> help
```

### Comandos

| Comando | Descrição |
|---|---|
| `search <nó> <recurso> <ttl> <algo>` | Faz uma busca e mostra mensagens trocadas e nós envolvidos |
| `animar <nó> <recurso> <ttl> <algo> [arquivo.gif]` | Faz a busca e anima as mensagens (ou salva GIF) |
| `desenhar` | Desenha a rede |
| `rede` | Lista nós, vizinhos e recursos |
| `cache [nó...]` | Mostra o cache da busca informada |
| `limpar` | Apaga o cache de todos os nós |
| `seed <n>` | Fixa a semente do random walk (resultado reprodutível) |
| `help` / `sair` | Ajuda / encerra |

## Arquivo de configuração

```yaml
num_nodes: 12
min_neighbors: 2
max_neighbors: 4
resources:
  n1: r1, r2, r3
  n2: r4, r5
  # ...
edges:
  - n1, n2
  - n1, n3
  # ...
```

As arestas também podem ser escritas exatamente como no enunciado, uma por
linha sem hífen (`n1, n2`), ou o arquivo inteiro em JSON. Arquivo inexistente,
mal formatado ou com campo faltando gera uma mensagem de erro clara.

Ao carregar, o programa verifica e lista todos os erros encontrados:

1. A rede não pode estar particionada (tem que ser conexa).
2. Cada nó deve ter entre `min_neighbors` e `max_neighbors` vizinhos.
3. Não pode haver nós sem recursos.
4. Não pode haver arestas de um nó para ele mesmo.
5. O número de nós deve ser igual a `num_nodes`.

### Redes prontas (`configs/`)

| Arquivo | Nós | Arestas | Vizinhos (mín / médio / máx) |
|---|---|---|---|
| `esparsa12.yaml` | 12 | 14 | 2 / 2,3 / 3 |
| `densa12.yaml` | 12 | 30 | 5 / 5 / 5 |
| `esparsa50.yaml` | 50 | 64 | 2 / 2,56 / 3 |
| `densa50.yaml` | 50 | 107 | 3 / 4,28 / 6 |
| `invalida.yaml` | 6 | 5 | Viola as 4 regras (para demonstração) |

### Gerar novas redes

```bash
.venv/bin/python generate_config.py <num_nodes> <min> <max> <saida.yaml> [seed]
.venv/bin/python generate_config.py 50 3 6 configs/densa50.yaml 7
```

## Regras de contagem

- Cada requisição enviada de um nó a um vizinho conta **1 mensagem**.
- Quando o recurso é encontrado, a resposta volta pelo caminho reverso até a
  origem, e **cada salto da resposta também conta 1 mensagem**.
- **Nós envolvidos** = origem + todo nó que recebeu pelo menos uma mensagem.
- O TTL é decrementado a cada salto; com TTL 0 a requisição não é repassada.

### Algoritmos

- **flooding**: envia a todos os vizinhos, exceto a quem enviou. Requisições
  duplicadas contam como mensagem, mas são descartadas. A busca avança nível
  a nível (BFS) e termina no primeiro nó que tiver o recurso.
- **random_walk**: envia a um único vizinho aleatório, evitando voltar ao nó
  anterior quando houver outra opção. A resposta volta pelo caminho sem ciclos.
- **informed_\***: cada nó mantém um cache `{recurso: dono}`. Se um nó já
  conhece a localização, responde direto. Quando a resposta volta, todos os nós
  do caminho atualizam seu cache. O cache **persiste entre buscas** (`limpar`
  apaga).

## Experimentos

```bash
.venv/bin/python experiments.py
```

Para cada rede × algoritmo × TTL (1, 2, 3, 4, 6, 8), roda as mesmas 200 buscas
(origens aleatórias pedindo 10 recursos "populares"), com seed fixa. Gera em
`results/`:

- `resultados.csv`: todos os números
- `resumo.md`: tabela resumo com TTL = 4
- `mensagens_por_ttl.png`, `sucesso_por_ttl.png`, `nos_por_ttl.png`: gráficos

Os GIFs de exemplo das animações estão em `results/gifs/`.

## Estrutura

```
network.py          leitura e validação da rede
search.py           algoritmos de busca
main.py             prompt interativo
generate_config.py  gerador de redes aleatórias válidas
experiments.py      testes comparativos + gráficos
viz.py              desenho e animação da rede
configs/            redes de teste
results/            saída dos experimentos
```
