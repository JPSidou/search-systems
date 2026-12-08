# Busca em Sistemas P2P Não Estruturados

Trabalho 7 de Computação Distribuída: simulador de rede P2P não estruturada
com 5 algoritmos de busca: `flooding`, `informed_flooding`, `random_walk`,
`informed_random_walk` e `random_walk_backtrack`. Nós podem entrar (`join`) e
sair (`leave`) da rede durante a simulação.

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
    BUSCA     n1 -> n12  (origem=n1, recurso=r12, ttl=3)
    BUSCA     n1 -> n2  (origem=n1, recurso=r12, ttl=3)
    ...
    RESPOSTA  n8 -> n7  (r12 está em n8; para n1)
    RESPOSTA  n7 -> n1  (r12 está em n8; para n1)
  ENCONTRADO: r12 está em n8
  caminho da resposta: n8 -> n7 -> n1
  mensagens trocadas: 9
  nós envolvidos:     8
p2p> help
```

### Comandos

| Comando | Descrição |
|---|---|
| `search <nó> <recurso> <ttl> <algo>` | Faz uma busca e mostra cada mensagem, o total de mensagens e os nós envolvidos |
| `trace` | Mostra todas as mensagens da última busca (o `search` mostra no máximo 25) |
| `join <novo> <conhecido> <r1,r2,...>` | Um novo nó entra na rede conhecendo só um nó |
| `leave <nó>` | O nó avisa os vizinhos e sai da rede |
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
min_neighbors: 2   # opcional; se aparecer, tem que ser 2
max_neighbors: 3   # opcional; se aparecer, tem que ser 3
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
2. Cada nó deve ter **no mínimo 2 e no máximo 3 vizinhos** (regra fixa do
   enunciado; `min_neighbors`/`max_neighbors` diferentes disso viram erro).
3. Não pode haver nós sem recursos.
4. Não pode haver arestas de um nó para ele mesmo.
5. O número de nós deve ser igual a `num_nodes`.
6. Os IDs de recurso são únicos: um recurso não pode estar em dois nós.

As arestas são bidirecionais: `n1, n2` faz n1 vizinho de n2 e n2 vizinho de n1.

### Redes prontas (`configs/`)

| Arquivo | Nós | Arestas | Vizinhos (mín / médio / máx) |
|---|---|---|---|
| `esparsa12.yaml` | 12 | 14 | 2 / 2,3 / 3 |
| `densa12.yaml` | 12 | 18 | 3 / 3 / 3 |
| `esparsa50.yaml` | 50 | 64 | 2 / 2,56 / 3 |
| `densa50.yaml` | 50 | 75 | 3 / 3 / 3 |
| `invalida.yaml` | 6 | 5 | Viola várias regras (para demonstração) |

Com o limite de 3 vizinhos, "densa" quer dizer que todo nó tem o máximo
permitido (3) e "esparsa" que a maioria tem o mínimo (2).

### Gerar novas redes

```bash
.venv/bin/python generate_config.py <num_nodes> <min> <max> <saida.yaml> [seed]
.venv/bin/python generate_config.py 50 3 3 configs/densa50.yaml 7
```

`min` e `max` são o grau sorteado para cada nó e devem ficar entre 2 e 3.

## Entrada e saída de nós

Cada passo do protocolo aparece no prompt como uma mensagem. Depois de cada
operação a rede é validada de novo.

**`join <novo> <conhecido> <recursos>`**: o novo nó só precisa conhecer um nó
da rede (e usar o mesmo software).

1. `novo -> conhecido: JOIN`. O conhecido responde com a lista dos seus vizinhos.
2. Se o conhecido e algum vizinho X dele têm vaga (menos de 3 vizinhos), o novo
   nó se liga aos dois e fica com 2 vizinhos.
3. Senão, o novo nó entra "no meio" da aresta conhecido–X: ela é removida e
   entram novo–conhecido e novo–X. Ninguém passa de 3 vizinhos e a rede
   continua conexa.

Os recursos do novo nó não podem repetir IDs que já existem na rede.

**`leave <nó>`**:

1. O nó manda `LEAVE` para cada vizinho, junto com a lista dos seus vizinhos.
2. Ele sai da rede com seus recursos; entradas de cache que apontavam para ele
   são apagadas.
3. Os antigos vizinhos reparam a rede:
   - se ela partiu, ligam os pedaços entre si (cada pedaço tem um antigo
     vizinho, que perdeu uma ligação e por isso tem vaga);
   - quem ficou com menos de 2 vizinhos se liga ao nó mais próximo com vaga ou,
     se não houver, entra no meio de uma aresta próxima.

Não é possível sair se a rede ficar com 2 nós ou menos (aí não dá para todos
terem 2 vizinhos).

```
p2p> leave n7
    n7 -> n1: LEAVE (meus vizinhos eram [n1, n6, n8])
    n7 -> n6: LEAVE (meus vizinhos eram [n1, n6, n8])
    n7 -> n8: LEAVE (meus vizinhos eram [n1, n6, n8])
    n7 saiu da rede
    n6: fiquei com 1 vizinho(s), me ligo a n9
    n6 <-> n9: viram vizinhos
    ...
  rede válida: 11 nós, 13 arestas.
```

## Mensagens e regras de contagem

Toda mensagem de busca diz **quem está pedindo** (a origem), **o que** está
sendo pedido e o **TTL restante**; a resposta diz onde o recurso está e para
quem ela vai. Isso aparece no `search`/`trace` e na animação.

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
- **random_walk_backtrack**: random walk que só anda para vizinhos ainda não
  visitados. Se o nó atual não tem nenhum, a requisição **volta** ao nó de onde
  veio (backtrack, em roxo na animação) e tenta outro vizinho de lá, como uma
  busca em profundidade aleatória. Cada volta conta 1 mensagem e gasta 1 de TTL.
  A resposta volta pelo caminho atual da origem até o dono. Se ele voltar à
  origem sem nada para explorar, a rede inteira foi percorrida.
- Os random walks são **não determinísticos**: cada execução pode seguir um
  caminho diferente (o comando `seed` fixa a sequência para repetir um exemplo).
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
- `mensagens_por_sucesso.png`: custo por busca bem-sucedida (total de
  mensagens ÷ buscas que acharam o recurso), que junta custo e taxa de sucesso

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
