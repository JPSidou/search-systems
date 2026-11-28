# Texto dos slides

Cada seção abaixo é um slide. Em **[Imagem]** está o que colocar visualmente.
Em *Fala* está uma sugestão do que dizer (vai nas notas do apresentador).

---

## Slide 1: Capa

**Implementação de Algoritmos de Busca em Sistemas P2P**
Computação Distribuída, Prof. Nabor C. Mendonça

Equipe:
- Nome 1 (matrícula)
- Nome 2 (matrícula)
- Nome 3 (matrícula)
- Nome 4 (matrícula)

---

## Slide 2: O problema

- Redes P2P não estruturadas não têm servidor central nem índice: ninguém sabe
  onde está cada recurso.
- Para achar um recurso, a busca precisa "perguntar" aos vizinhos.
- Pergunta-chave do trabalho: **quantas mensagens cada estratégia gasta para
  encontrar um recurso?**

*Fala:* comparamos 4 estratégias de busca e medimos o custo em mensagens,
em diferentes tamanhos e densidades de rede.

---

## Slide 3: O programa

1. Lê a rede de um arquivo YAML (nós, recursos e arestas)
2. Valida a rede
3. Faz buscas interativas: `search <nó> <recurso> <ttl> <algoritmo>`
4. Informa: **mensagens trocadas** e **nós envolvidos**
5. Desenha a rede e anima as buscas
6. Roda experimentos automáticos e gera gráficos

Feito em Python: simulação em memória (rede = grafo em dicionário),
`networkx` + `matplotlib` só para os desenhos.

**[Imagem]** print do terminal com uma busca.

---

## Slide 4: Arquivo de entrada e validações

```yaml
num_nodes: 12
min_neighbors: 2
max_neighbors: 3
resources:
  n1: r1, r2
  n2: r3
edges:
  - n1, n2
  - n2, n3
```

Validações (todos os erros são listados de uma vez):
- Rede conexa (não particionada)
- Número de vizinhos entre `min_neighbors` e `max_neighbors`
- Nenhum nó sem recursos
- Nenhuma aresta de um nó para ele mesmo

**[Imagem]** saída do `configs/invalida.yaml` mostrando os 4 erros.

---

## Slide 5: Os 4 algoritmos

| Algoritmo | Como funciona |
|---|---|
| **flooding** | Envia a requisição a todos os vizinhos, que repassam aos seus |
| **random_walk** | Envia a um único vizinho aleatório, que repete o processo |
| **informed_flooding** | Flooding + cache local de localizações |
| **informed_random_walk** | Random walk + cache local de localizações |

- Todos usam **TTL**: decrementado a cada salto; em 0, a requisição para.
- **Busca informada:** cada nó guarda `recurso → dono`. Quando a resposta volta,
  todos os nós do caminho aprendem a localização. Na próxima busca, quem já sabe
  responde na hora.

**[Imagem]** `results/gifs/flooding.gif` ao lado de `results/gifs/random_walk.gif`.

---

## Slide 6: Como contamos mensagens

- Cada requisição enviada a um vizinho = **1 mensagem**
- A resposta volta pelo caminho reverso: **cada salto = 1 mensagem**
- Requisições duplicadas no flooding contam, mas não são repassadas
- Um nó não devolve a requisição para quem a enviou
- O flooding termina quando o recurso é encontrado (processamento nível a nível)
- **Nós envolvidos** = origem + nós que receberam alguma mensagem

*Fala:* essas regras valem para os 4 algoritmos, então a comparação é justa.

---

## Slide 7: Cenário dos testes

- **4 redes:**

| Rede | Nós | Arestas | Vizinhos por nó (média) |
|---|---|---|---|
| esparsa12 | 12 | 14 | 2,3 |
| densa12 | 12 | 30 | 5 |
| esparsa50 | 50 | 64 | 2,56 |
| densa50 | 50 | 107 | 4,28 |

- **TTL:** 1, 2, 3, 4, 6 e 8
- **200 buscas** por combinação, sempre a mesma sequência para todos os
  algoritmos
- Buscas por 10 recursos "populares" a partir de origens aleatórias, um cenário
  realista em que o cache faz diferença
- Seed fixa: resultados reprodutíveis
- Redes de 50 nós geradas automaticamente (`generate_config.py`) e validadas

---

## Slide 8: Resultado: mensagens

**[Imagem]** `results/mensagens_por_ttl.png`

- **Flooding** é o mais caro e cresce rápido com o TTL: até ~35 mensagens por
  busca na rede densa de 50 nós.
- **Random walk** custa no máximo 1 mensagem por salto (≈ TTL).
- **Busca informada** fica quase constante: o cache corta a busca cedo.

---

## Slide 9: Resultado: taxa de sucesso

**[Imagem]** `results/sucesso_por_ttl.png`

- **Flooding** encontra quase sempre, se o TTL for suficiente.
- **Random walk** encontra pouco em redes grandes: apenas 15,5% (esparsa50)
  e 14% (densa50) com TTL 8.
- **O cache aumenta o sucesso com o mesmo TTL**: com TTL 2 na densa50, o
  flooding acha 39% e o informed_flooding acha 86,5%.

---

## Slide 10: Tabela resumo (TTL = 4)

| Rede | Algoritmo | Mensagens | Nós envolvidos | Sucesso |
|---|---|---|---|---|
| esparsa12 | flooding | 8,27 | 6,96 | 100% |
| esparsa12 | informed_flooding | 1,39 | 1,93 | 100% |
| esparsa12 | random_walk | 4,31 | 4,33 | 41,5% |
| esparsa12 | informed_random_walk | 1,51 | 2,02 | 86,5% |
| densa12 | flooding | 9,32 | 6,95 | 100% |
| densa12 | informed_flooding | 1,68 | 2,08 | 100% |
| densa12 | random_walk | 4,38 | 4,37 | 35% |
| densa12 | informed_random_walk | 1,64 | 2,08 | 85% |
| esparsa50 | flooding | 19,98 | 18,43 | 49,5% |
| esparsa50 | informed_flooding | 6,80 | 6,31 | 93% |
| esparsa50 | random_walk | 4,00 | 4,88 | 5,5% |
| esparsa50 | informed_random_walk | 3,95 | 4,61 | 18% |
| densa50 | flooding | 35,24 | 24,25 | 100% |
| densa50 | informed_flooding | 5,93 | 5,30 | 100% |
| densa50 | random_walk | 4,10 | 4,83 | 7,5% |
| densa50 | informed_random_walk | 3,84 | 4,29 | 29,5% |

*Dica:* se a tabela ficar grande demais, mostrar só as linhas de esparsa50 e
densa50.

---

## Slide 11: Conclusões

- **Flooding:** alta taxa de sucesso, alto custo. Fica pior em redes densas
  (mais caminhos = mais mensagens duplicadas).
- **Random walk:** barato, mas pouco confiável em redes grandes com TTL baixo.
- **Busca informada:** melhor equilíbrio quando recursos são buscados
  repetidamente. Na densa50, mesmo sucesso do flooding (100%) com
  **~6x menos mensagens** (5,9 vs 35,2).
- **TTL** controla o equilíbrio: maior TTL = mais sucesso e mais mensagens.
- **Limitação:** o cache não expira; numa rede real, com nós entrando e saindo,
  ele pode ficar desatualizado.

---

## Slide 12: Demonstração ao vivo

Roteiro (rede `esparsa12`):

1. `main.py configs/invalida.yaml`: validação rejeita a rede
2. `main.py configs/esparsa12.yaml` → `desenhar`
3. `animar n1 r12 4 flooding`
4. `seed 3` → `animar n1 r12 10 random_walk`
5. `search n1 r12 4 flooding` → 9 mensagens
6. `limpar` → `search n1 r12 4 informed_flooding` (9 mensagens, cache preenchido)
7. `search n1 r12 4 informed_flooding` → **0 mensagens**
8. `cache n1 n7`: mostra o que os nós aprenderam
9. `animar n6 r12 1 informed_flooding`: com TTL 1, o vizinho `n7` responde
   pelo cache

*Plano B:* se algo falhar, mostrar os GIFs de `results/gifs/`.
