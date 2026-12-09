import csv
import json
from pathlib import Path
import networkx as nx


def resolve_package_name(pkg_path: str, pkg_info: dict) -> str:
    """Extrai o nome do pacote a partir do campo 'name' ou do caminho em node_modules."""
    if pkg_info.get("name"):
        return pkg_info["name"]
    if pkg_path == "":
        return "root"
    # Ex.: "node_modules/debug" -> "debug"
    # Ex.: "node_modules/@types/node" -> "@types/node"
    # Ex.: "node_modules/a/node_modules/b" -> "b"
    parts = pkg_path.split("node_modules/")
    return parts[-1].strip("/")


def resolve_target_version(
    dep_name: str,
    current_pkg_path: str,
    packages_map: dict,
    lock_version: int,
) -> str:
    """Localiza a versão resolvida percorrendo do escopo mais aninhado até a raiz."""
    if lock_version >= 2 and packages_map:
        candidates: list[str] = []

        if current_pkg_path:
            # Ex.: "node_modules/a/node_modules/b" -> ["node_modules", "a", "node_modules", "b"]
            parts = current_pkg_path.split("/")
            # Percorre de trás para frente parando nos prefixos que terminam em "node_modules"
            # ou representam um diretório de pacote válido
            for i in range(len(parts), 0, -1):
                prefix = "/".join(parts[:i])
                if prefix.endswith("node_modules"):
                    candidates.append(f"{prefix}/{dep_name}")
                elif i < len(parts) and parts[i] == "node_modules":
                    candidates.append(f"{prefix}/node_modules/{dep_name}")

        # Por fim, verifica o diretório raiz node_modules/<dep_name>
        candidates.append(f"node_modules/{dep_name}")

        # Remove duplicatas preservando a ordem de precedência
        seen: set[str] = set()
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            info = packages_map.get(candidate)
            if info and info.get("version"):
                return info["version"]

    return "unresolved"


def build_from_lockfile_v2_v3(package_json: dict, lock_data: dict) -> nx.DiGraph:
    """Constrói o grafo direcionado para lockfileVersion 2 ou 3."""
    graph = nx.DiGraph()
    packages_map = lock_data.get("packages", {})
    lock_version = lock_data.get("lockfileVersion", 2)

    root_info = packages_map.get("", {})
    root_name = root_info.get("name") or package_json.get("name") or "express-root"
    root_version = root_info.get("version") or package_json.get("version") or "unknown"
    root_node_id = f"{root_name}@{root_version}"

    direct_prod_deps = set((package_json.get("dependencies") or {}).keys())

    graph.add_node(
        root_node_id,
        name=root_name,
        version=root_version,
        is_root=True,
        is_direct=False,
    )

    # Mapeia cada entrada do lockfile para seu node_id (nome@versão)
    path_to_node_id = {"": root_node_id}

    for pkg_path, pkg_info in packages_map.items():
        if pkg_path == "":
            continue
        # Ignora pacotes marcados explicitamente como dev
        if pkg_info.get("dev") is True:
            continue

        pkg_name = resolve_package_name(pkg_path, pkg_info)
        pkg_version = pkg_info.get("version") or "unresolved"
        node_id = f"{pkg_name}@{pkg_version}"
        path_to_node_id[pkg_path] = node_id

        if node_id not in graph:
            graph.add_node(
                node_id,
                name=pkg_name,
                version=pkg_version,
                is_root=False,
                is_direct=(pkg_name in direct_prod_deps),
            )

    # Cria arestas de produção (apenas 'dependencies', ignorando 'devDependencies')
    for pkg_path, pkg_info in packages_map.items():
        if pkg_path != "" and pkg_info.get("dev") is True:
            continue

        source_id = path_to_node_id.get(pkg_path)
        if not source_id:
            continue

        deps = pkg_info.get("dependencies") or {}
        for dep_name in deps.keys():
            # Se for o nó raiz, considera apenas dependências de produção declaradas no package.json
            if pkg_path == "" and dep_name not in direct_prod_deps:
                continue

            target_version = resolve_target_version(dep_name, pkg_path, packages_map, lock_version)
            target_id = f"{dep_name}@{target_version}"

            if target_id not in graph:
                graph.add_node(
                    target_id,
                    name=dep_name,
                    version=target_version,
                    is_root=False,
                    is_direct=(pkg_path == "" and dep_name in direct_prod_deps),
                )

            rel_type = "direct" if pkg_path == "" else "transitive"
            graph.add_edge(source_id, target_id, relation_type=rel_type)

    return graph


def walk_v1_dependencies(
    graph: nx.DiGraph,
    parent_id: str,
    deps_dict: dict,
    direct_prod_deps: set,
    is_root_level: bool,
):
    """Percorre recursivamente a estrutura 'dependencies' do lockfileVersion 1."""
    if not deps_dict:
        return

    for dep_name, dep_info in deps_dict.items():
        if is_root_level and dep_name not in direct_prod_deps:
            continue
        if dep_info.get("dev") is True:
            continue

        dep_version = dep_info.get("version") or "unresolved"
        child_id = f"{dep_name}@{dep_version}"

        if child_id not in graph:
            graph.add_node(
                child_id,
                name=dep_name,
                version=dep_version,
                is_root=False,
                is_direct=(is_root_level and dep_name in direct_prod_deps),
            )

        rel_type = "direct" if is_root_level else "transitive"
        graph.add_edge(parent_id, child_id, relation_type=rel_type)

        sub_deps = dep_info.get("dependencies") or {}
        walk_v1_dependencies(graph, child_id, sub_deps, direct_prod_deps, is_root_level=False)


def build_dependency_graph(repo_dir: Path) -> nx.DiGraph:
    pkg_json_path = repo_dir / "package.json"
    lock_json_path = repo_dir / "package-lock.json"

    if not pkg_json_path.exists() or not lock_json_path.exists():
        raise FileNotFoundError("package.json ou package-lock.json não encontrado no diretório informado.")

    with pkg_json_path.open("r", encoding="utf-8") as f:
        package_json = json.load(f)

    with lock_json_path.open("r", encoding="utf-8") as f:
        lock_data = json.load(f)

    lock_version = lock_data.get("lockfileVersion", 1)
    if lock_version >= 2 and "packages" in lock_data:
        return build_from_lockfile_v2_v3(package_json, lock_data)

    # Fallback para lockfileVersion 1
    graph = nx.DiGraph()
    root_name = lock_data.get("name") or package_json.get("name") or "express-root"
    root_version = lock_data.get("version") or package_json.get("version") or "unknown"
    root_id = f"{root_name}@{root_version}"
    direct_prod_deps = set((package_json.get("dependencies") or {}).keys())

    graph.add_node(root_id, name=root_name, version=root_version, is_root=True, is_direct=False)
    walk_v1_dependencies(
        graph=graph,
        parent_id=root_id,
        deps_dict=lock_data.get("dependencies") or {},
        direct_prod_deps=direct_prod_deps,
        is_root_level=True,
    )
    return graph


def export_outputs(graph: nx.DiGraph, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    nodes_path = output_dir / "nodes.csv"
    with nodes_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["node_id", "name", "version", "is_root", "is_direct", "in_degree", "out_degree"])
        for node_id, attrs in graph.nodes(data=True):
            writer.writerow([
                node_id,
                attrs.get("name", ""),
                attrs.get("version", ""),
                attrs.get("is_root", False),
                attrs.get("is_direct", False),
                graph.in_degree(node_id),
                graph.out_degree(node_id),
            ])

    edges_path = output_dir / "edges.csv"
    with edges_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "target", "relation_type"])
        for src, dst, attrs in graph.edges(data=True):
            writer.writerow([src, dst, attrs.get("relation_type", "transitive")])

    gexf_path = output_dir / "dependency_graph.gexf"
    nx.write_gexf(graph, gexf_path)


def main():
    # Ajuste o caminho para a pasta onde está o repositório clonado
    repo_path = Path(".")
    output_path = Path("./output")

    graph = build_dependency_graph(repo_path)
    export_outputs(graph, output_path)

    direct_edges = sum(1 for _, _, d in graph.edges(data=True) if d.get("relation_type") == "direct")
    transitive_edges = sum(1 for _, _, d in graph.edges(data=True) if d.get("relation_type") == "transitive")

    print(f"Total de nós (pacotes): {graph.number_of_nodes()}")
    print(f"Total de arestas de produção: {graph.number_of_edges()}")
    print(f"  - Diretas: {direct_edges}")
    print(f"  - Transitivas: {transitive_edges}")
    print(f"Arquivos gerados em: {output_path.resolve()}")


if __name__ == "__main__":
    main()
