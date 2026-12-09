from pathlib import Path
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np


def gini_from_sorted(sorted_vals: np.ndarray) -> float:
    n = len(sorted_vals)
    if n == 0 or np.sum(sorted_vals) == 0:
        return 0.0
    idx = np.arange(1, n + 1)
    return float(np.sum((2 * idx - n - 1) * sorted_vals) / (n * np.sum(sorted_vals)))


def plot_clean_graph(graph: nx.DiGraph, root_id: str, out_path: Path) -> None:
    plt.figure(figsize=(14, 11), dpi=300)

    # Layout com maior espaçamento entre nós
    pos = nx.spring_layout(graph, k=2.2, iterations=300, seed=42)

    direct_edges = [(u, v) for u, v, d in graph.edges(data=True) if d.get("relation_type") == "direct"]
    trans_edges = [(u, v) for u, v, d in graph.edges(data=True) if d.get("relation_type") != "direct"]

    direct_nodes = {v for _, v in direct_edges}
    trans_nodes = [n for n in graph.nodes() if n != root_id and n not in direct_nodes]

    # Desenha arestas primeiro (transitivas discretas, diretas em destaque)
    nx.draw_networkx_edges(
        graph,
        pos,
        edgelist=trans_edges,
        edge_color="#94A3B8",
        alpha=0.45,
        arrows=True,
        arrowsize=9,
        width=0.9,
        connectionstyle="arc3,rad=0.06",
    )
    nx.draw_networkx_edges(
        graph,
        pos,
        edgelist=direct_edges,
        edge_color="#1D4ED8",
        alpha=0.75,
        arrows=True,
        arrowsize=11,
        width=1.2,
        connectionstyle="arc3,rad=0.04",
    )

    # Tamanhos proporcionais ao grau de entrada
    size_trans = [180 + 90 * graph.in_degree(n) for n in trans_nodes]
    size_direct = [220 + 90 * graph.in_degree(n) for n in direct_nodes]

    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=trans_nodes,
        node_color="#10B981",
        node_size=size_trans,
        edgecolors="#064E3B",
        linewidths=0.8,
    )
    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=list(direct_nodes),
        node_color="#3B82F6",
        node_size=size_direct,
        edgecolors="#1E3A8A",
        linewidths=0.9,
    )
    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=[root_id],
        node_color="#EF4444",
        node_size=650,
        edgecolors="#7F1D1D",
        linewidths=2.0,
    )

    # Rótulos com leve deslocamento vertical para reduzir sobreposição
    label_pos = {k: (v[0], v[1] + 0.025) for k, v in pos.items()}
    nx.draw_networkx_labels(
        graph,
        label_pos,
        font_size=7.5,
        font_color="#111827",
        bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.75),
    )

    # Legenda manual
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", label="Raiz (express@5.3.0)", markerfacecolor="#EF4444", markeredgecolor="#7F1D1D", markersize=11),
        plt.Line2D([0], [0], marker="o", color="w", label="Dependência direta (prof. 1)", markerfacecolor="#3B82F6", markeredgecolor="#1E3A8A", markersize=9),
        plt.Line2D([0], [0], marker="o", color="w", label="Dependência transitiva", markerfacecolor="#10B981", markeredgecolor="#064E3B", markersize=9),
        plt.Line2D([0], [0], color="#1D4ED8", lw=1.5, label="Aresta direta"),
        plt.Line2D([0], [0], color="#94A3B8", lw=1.5, label="Aresta transitiva"),
    ]
    plt.legend(handles=handles, loc="upper left", frameon=True, facecolor="white", fontsize=8.5)
    plt.title("Rede de Dependências de Produção do Express.js (65 nós, 124 arestas)", fontsize=12, fontweight="bold")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def plot_lorenz_curve(values: list[int], label_name: str, out_path: Path) -> None:
    sorted_vals = np.sort(np.array(values, dtype=float))
    gini = gini_from_sorted(sorted_vals)

    cum_pop = np.insert(np.arange(1, len(sorted_vals) + 1) / len(sorted_vals), 0, 0.0)
    cum_val = np.insert(np.cumsum(sorted_vals) / np.sum(sorted_vals), 0, 0.0)

    plt.figure(figsize=(6.5, 5.5), dpi=300)
    plt.plot(cum_pop, cum_val, marker="o", markersize=3, linewidth=2, color="#1D4ED8", label=f"Curva de Lorenz ({label_name}, Gini = {gini:.4f})")
    plt.plot([0, 1], [0, 1], linestyle="--", color="#6B7280", linewidth=1.2, label="Igualdade perfeita")

    plt.xlabel("Proporção acumulada dos componentes")
    plt.ylabel("Proporção acumulada do In-Degree")
    plt.title("Curva de Lorenz — Concentração do In-Degree")
    plt.legend(loc="upper left", fontsize=8.5)
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()


def main() -> None:
    out_dir = Path("output")
    graph = nx.read_gexf(out_dir / "dependency_graph.gexf")
    root_id = "express@5.3.0"

    plot_clean_graph(graph, root_id, out_dir / "grafo_dependencias_limpo.png")

    non_root = [n for n in graph.nodes() if n != root_id]
    in_deg_no_root = [graph.in_degree(n) for n in non_root]
    plot_lorenz_curve(in_deg_no_root, "64 dependências", out_dir / "curva_lorenz.png")
    print("Figuras geradas em ./output/")


if __name__ == "__main__":
    main()