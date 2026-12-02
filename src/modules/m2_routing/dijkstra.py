"""Módulo 2 - Ruta óptima de emergencia con Dijkstra + Min-Heap (heapq).

Complejidad (V nodos, E aristas dirigidas):
  Tiempo   O((V + E) log V)   cada arista puede insertar a lo más 1 entrada en el heap (log E = O(log V))
  Espacio  O(V + E)           grafo + dist/prev/done + heap
Requiere pesos >= 0. Se detiene en cuanto el destino sale del heap (parada anticipada).
"""
import argparse
import heapq
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.data_loader import parse_id  # noqa: E402
from modules.m2_routing.graph import load_graph  # noqa: E402

INF = float("inf")


def dijkstra(graph, source, target=None):
    """Devuelve (dist, prev, expandidos). Si target es None explora todo lo alcanzable."""
    dist = {source: 0.0}
    prev = {}
    done = set()
    heap = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if u in done:          # entrada obsoleta (lazy deletion)
            continue
        done.add(u)
        if u == target:
            break
        for v, w in graph.adj[u]:
            nd = d + w
            if nd < dist.get(v, INF):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev, len(done)


def shortest_path(graph, source, target):
    """Devuelve (ruta, costo, expandidos). Si no hay camino: ([], inf, expandidos)."""
    if not graph.has_node(source):
        raise KeyError(f"Nodo origen {source} no existe")
    if not graph.has_node(target):
        raise KeyError(f"Nodo destino {target} no existe")
    dist, prev, expanded = dijkstra(graph, source, target)
    if target not in dist:
        return [], INF, expanded
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return path, dist[target], expanded


def run(nodos_path, calles_path, origen, destino):
    """Contrato con el Integration Architect: dict serializable a JSON."""
    t0 = time.perf_counter()
    g = load_graph(nodos_path, calles_path)
    t1 = time.perf_counter()
    path, cost, expanded = shortest_path(g, origen, destino)
    t2 = time.perf_counter()
    ok = bool(path)
    return {
        "module": "m2_dijkstra",
        "origen": origen,
        "destino": destino,
        "alcanzable": ok,
        "ruta": path,
        "ruta_nombres": [g.name(u) for u in path],
        "costo_metros": cost if ok else None,
        "nodos": len(g),
        "calles": g.n_edges,
        "nodos_expandidos": expanded,
        "time_ms": {"load": (t1 - t0) * 1000, "dijkstra": (t2 - t1) * 1000},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ruta más corta con Dijkstra")
    ap.add_argument("--nodos", required=True)
    ap.add_argument("--calles", required=True)
    ap.add_argument("--origen", required=True)
    ap.add_argument("--destino", required=True)
    ap.add_argument("--out", default="output/m2_dijkstra_result.json")
    a = ap.parse_args()
    out = run(a.nodos, a.calles, parse_id(a.origen), parse_id(a.destino))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))