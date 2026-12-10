# Padrões de Reuso de Software: Um Estudo Empírico da Rede de Dependências do Express.js

## Sobre a pesquisa

Este repositório reúne os artefatos de um estudo empírico de caso único sobre a rede de dependências de produção do Express.js. O estudo investiga quais componentes se destacam pelo grau de entrada e pela centralidade de intermediação (RQ1), como o reuso se concentra e se distribui por profundidade (RQ2) e como os componentes centrais e periféricos se comparam quanto ao tipo e à profundidade das dependências (RQ3).

## Estrutura do repositório

| Caminho | Finalidade |
| --- | --- |
| `artifacts/package.json` | Manifesto do Express.js com as dependências declaradas. |
| `artifacts/package-lock.json` | Arquivo de bloqueio com as versões resolvidas e os caminhos de instalação usados na extração. |
| `artifacts/extract_dependencies.py` | Constrói o grafo direcionado e exporta as tabelas de nós e arestas. |
| `artifacts/analyze_metrics.py` | Lê o grafo e imprime as métricas, os rankings e as contagens por grupo. |
| `artifacts/generate_lorenz.py` | Lê o grafo e gera a visualização da rede e a Curva de Lorenz. |
| `artifacts/metricas_saida.txt` | Saída textual de referência da análise. |
| `artifacts/output/` | Exportações CSV e GEXF e imagens PNG de referência. |
| `.gitignore` | Exclui a cópia local em `express/` do versionamento. |

## Ambiente computacional

O roteiro foi validado em Linux com Python **3.12.14**, NetworkX **3.7**, NumPy **2.5.5** e Matplotlib **3.11.2**. São necessários Git para clonar o repositório, Python com `venv` e `pip`, e acesso ao índice de pacotes Python para a instalação inicial.

A metodologia do artigo registra Python 3.14.3, NetworkX 3.7, Pandas 3.1.1, Node.js 24.14.0 e npm 11.9.0. Os scripts publicados usam NetworkX, NumPy e Matplotlib, além da biblioteca padrão. A execução com os arquivos fornecidos dispensa Pandas, Node.js e npm. O comando `npm ci --omit=dev` pertence à etapa de validação da árvore descrita no artigo.

## Configuração do ambiente

Em um terminal Bash, clone o repositório em uma cópia de trabalho dedicada à reprodução. Se já tiver uma cópia dedicada, comece na raiz dela pelo comando `python3 -m venv .venv`.

```bash
git clone https://github.com/Daniel145l/express-dependencies.git
cd express-dependencies
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "networkx==3.7" "numpy==2.5.5" "matplotlib==3.11.2"
```

## Fontes de dados

O artigo identifica o recorte como `express@5.3.0`, correspondente ao commit `43fca52d28a422c8be48fd489cbd4f2d6152bab6`, coletado em 8 de dezembro de 2026. [Commit no repositório oficial do Express.js](https://github.com/expressjs/express/tree/43fca52d28a422c8be48fd489cbd4f2d6152bab6)

O manifesto fornecido é idêntico ao do commit citado. A árvore desse commit não inclui o arquivo `package-lock.json`, e a origem do lockfile publicado não está documentada. Use os dois arquivos incluídos em `artifacts/` para reproduzir o recorte analisado. O repositório não inclui um registro da execução de `npm ci --omit=dev` nem da comparação com a árvore instalada.

## Reprodução dos resultados

Com o ambiente virtual ativo, execute os comandos abaixo em ordem, a partir da raiz da cópia de reprodução. Os scripts usam caminhos relativos e devem ser executados em `artifacts/`. A extração e a geração de imagens sobrescrevem os arquivos correspondentes em `artifacts/output/`. A análise imprime os resultados no terminal.

```bash
cd artifacts
python extract_dependencies.py
python analyze_metrics.py
MPLBACKEND=Agg python generate_lorenz.py
```

## Artefatos gerados

| Saída relativa a `artifacts/` | Conteúdo |
| --- | --- |
| `output/nodes.csv` | Identificador `nome@versão`, nome, versão, indicadores de raiz e dependência direta, grau de entrada e grau de saída. |
| `output/edges.csv` | Origem, destino e classificação direta ou transitiva de cada aresta. |
| `output/dependency_graph.gexf` | Grafo direcionado usado nas etapas subsequentes. |
| Terminal | Contagens estruturais, coeficientes de Gini, distribuição global por profundidade, rankings de centralidade e contagens da RQ3. A referência publicada está em `metricas_saida.txt`, em UTF-16. |
| `output/grafo_dependencias_limpo.png` | Visualização da rede de dependências de produção (Figura 2). |
| `output/curva_lorenz.png` | Curva de Lorenz do grau de entrada para as 64 dependências, excluída a raiz (Figura 3). |

## Validação dos resultados

Compare a saída do terminal com `metricas_saida.txt` e confira os resultados na Seção 5 do artigo.

| Verificação | Resultado esperado |
| --- | --- |
| Estrutura da rede (Tabela 3) | 65 nós, incluindo a raiz, e 124 arestas, sendo 28 diretas e 96 transitivas. Entre as 64 dependências, 28 são diretas e 36 são exclusivamente transitivas. |
| RQ1 (Tabelas 4 e 5) | `es-errors@1.3.0` e `debug@4.4.3` lideram em grau de entrada (8 e 5). `get-intrinsic@1.3.0` e `side-channel@1.1.1` lideram em centralidade de intermediação (0,0156 e 0,0119). |
| RQ2 (Figura 3) | Gini de 0,3437 com a raiz e de 0,3334 sem a raiz. A Figura 3 corresponde ao segundo recorte. A profundidade máxima é 6, com 28 nós no nível 1 e 18 no nível 2. |
| RQ3 (Tabela 6) | Com limiar de grau de entrada ≥ 2, incluindo empates, são 29 centrais (16 diretos e 13 transitivos) e 35 periféricos (12 diretos e 23 transitivos). |

O script de análise imprime a distribuição global por profundidade. Para conferir as linhas da Tabela 6 por grupo, execute também o bloco abaixo em `artifacts/`. Ele aplica ao GEXF a busca em largura a partir da raiz e o limiar da RQ3.

```bash
python - <<'PYTHON'
from collections import Counter

import networkx as nx

graph = nx.read_gexf("output/dependency_graph.gexf")
root = "express@5.3.0"
depth = nx.single_source_shortest_path_length(graph, root)
groups = {"Centrais": Counter(), "Periféricos": Counter()}

for node in graph:
    if node == root:
        continue
    group = "Centrais" if graph.in_degree(node) >= 2 else "Periféricos"
    groups[group][depth[node]] += 1

for group, counts in groups.items():
    print(group, [counts[level] for level in range(1, 7)])
PYTHON
```

Para os níveis 1 a 6, espere `[16, 4, 3, 2, 4, 0]` nos centrais e `[12, 14, 4, 0, 4, 1]` nos periféricos. Ao comparar os arquivos de saída, considere que o GEXF registra a data de exportação e que os CSVs podem ter finais de linha diferentes. Compare as figuras pelo conteúdo visual ou pelos pixels decodificados, pois metadados e codificação podem alterar os arquivos PNG.
