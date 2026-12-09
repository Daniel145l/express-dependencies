import csv
from pathlib import Path
import networkx as nx
import numpy as np


def gini_coefficient(values: list[float]) -> float:
    arr = np.array(values, dtype=float)
    if arr.size == 0 or np.all(arr == 0):
        return 0.0
    if np.any(arr < 0):
        arr = arr - np.min(arr)
    sorted_arr = np.sort(arr)
    n = sorted_arr.size
    index = np.arange(1, n + 1)
    return float((np.sum((2 * index - n - 1) * sorted_arr)) / (n * np.sum(sorted_arr)))


def main(output_dir: Path = Path("./output")) -> None:
    graph = nx.read_gexf(output_dir / "dependency_graph.gexf")

    root_nodes = [n for n, d in graph.nodes(data=True) if str(d.get("is_root")).lower() == "true"]
    root_id = root_nodes[0]

    depths = nx.single_source_shortest_path_length(graph, root_id)
    betweenness = nx.betweenness_centrality(graph, normalized=True)

    in_deg_all = [graph.in_degree(n) for n in graph.nodes()]
    non_root_nodes = [n for n in graph.nodes() if n != root_id]
    in_deg_no_root = [graph.in_degree(n) for n in non_root_nodes]

    direct_edges = sum(1 for _, _, d in graph.edges(data=True) if d.get("relation_type") == "direct")
    transitive_edges = sum(1 for _, _, d in graph.edges(data=True) if d.get("relation_type") == "transitive")

    direct_target_nodes = {
        v for u, v, d in graph.edges(data=True) if u == root_id or d.get("relation_type") == "direct"
    }
    distinct_transitive_nodes = [n for n in non_root_nodes if n not in direct_target_nodes]

    print(f"Nós totais: {graph.number_of_nodes()} | Dependências (sem raiz): {len(non_root_nodes)}")
    print(f"Arestas totais: {graph.number_of_edges()} | Diretas: {direct_edges} | Arestas transitivas: {transitive_edges}")
    print(f"Dependências transitivas distintas (nós): {len(distinct_transitive_nodes)}")
    print(f"Gini (65 nós): {gini_coefficient(in_deg_all):.4f} | Gini (64 nós sem raiz): {gini_coefficient(in_deg_no_root):.4f}")

    # Profundidade por nível
    level_counts: dict[int, int] = {}
    for _, depth in depths.items():
        level_counts[depth] = level_counts.get(depth, 0) + 1
    print("Distribuição por profundidade (BFS):", dict(sorted(level_counts.items())))

    # Top In-Degree
    top_in = sorted(non_root_nodes, key=lambda n: (-graph.in_degree(n), -betweenness[n], n))[:10]
    print("\nTop 10 In-Degree:")
    for n in top_in:
        dep_type = "direct" if n in direct_target_nodes else "transitive"
        print(f"  {n}: in={graph.in_degree(n)}, out={graph.out_degree(n)}, btw={betweenness[n]:.4f}, depth={depths.get(n)}, type={dep_type}")

    # Top Betweenness
    top_btw = sorted(non_root_nodes, key=lambda n: (-betweenness[n], -graph.in_degree(n), n))[:10]
    print("\nTop 10 Betweenness:")
    for n in top_btw:
        dep_type = "direct" if n in direct_target_nodes else "transitive"
        print(f"  {n}: btw={betweenness[n]:.4f}, in={graph.in_degree(n)}, out={graph.out_degree(n)}, depth={depths.get(n)}, type={dep_type}")

    # RQ3: Quartil superior de In-Degree (com tratamento de empates no limiar)
    q75 = float(np.percentile([graph.in_degree(n) for n in non_root_nodes], 75))
    central_set = {n for n in non_root_nodes if graph.in_degree(n) >= q75}
    peripheral_set = [n for n in non_root_nodes if n not in central_set]

    central_direct = sum(1 for n in central_set if n in direct_target_nodes)
    central_trans = len(central_set) - central_direct
    periph_direct = sum(1 for n in peripheral_set if n in direct_target_nodes)
    periph_trans = len(peripheral_set) - periph_direct

    print(f"\nRQ3 (limiar In-Degree >= {q75}): centrais={len(central_set)} (dir={central_direct}, trans={central_trans}) | demais={len(peripheral_set)} (dir={periph_direct}, trans={periph_trans})")


if __name__ == "__main__":
    main()