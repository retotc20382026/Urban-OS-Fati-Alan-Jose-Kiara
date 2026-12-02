"""Estrés QA Dijkstra. Uso: python tests/stress_dijkstra.py [V1 V2 ...]  (default 10000 100000 200000)"""
import csv
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from modules.m2_routing.graph import Graph  # noqa: E402
from modules.m2_routing.dijkstra import dijkstra  # noqa: E402

INF = float("inf")


def random_graph(n, rng):
    g = Graph()
    for i in range(2, n + 1):                      # árbol -> conectado
        g.add_edge(i, rng.randint(1, i - 1), rng.randint(10, 1000))
    for _ in range(2 * n):                         # aristas extra, 30% de un solo sentido
        g.add_edge(rng.randint(1, n), rng.randint(1, n), rng.randint(10, 1000), rng.random() < 0.3)
    return g


def naive_dijkstra(g, s):
    """O(V^2): busca el mínimo con un escaneo lineal (sin heap), solo para comparar."""
    dist = {u: INF for u in g.adj}
    dist[s] = 0.0
    done = set()
    while True:
        u = min((x for x in dist if x not in done), key=dist.get, default=None)
        if u is None or dist[u] == INF:
            break
        done.add(u)
        for v, w in g.adj[u]:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return dist


def main():
    sizes = [int(x) for x in sys.argv[1:]] or [10_000, 100_000, 200_000]
    rng = random.Random(42)
    rows = []
    print(f"{'V':>9} {'E':>9} {'build_s':>8} {'dijkstra_ms':>12} {'expandidos':>11}")
    for n in sizes:
        t0 = time.perf_counter()
        g = random_graph(n, rng)
        build = time.perf_counter() - t0
        t0 = time.perf_counter()
        dist, _, expanded = dijkstra(g, 1)         # sin destino: explora todo (peor caso)
        ms = (time.perf_counter() - t0) * 1000
        rows.append(["heap", n, g.n_edges, round(build, 2), round(ms, 1), expanded])
        print(f"{n:>9} {g.n_edges:>9} {build:>8.2f} {ms:>12.1f} {expanded:>11}")
    n = 3000
    g = random_graph(n, rng)
    t0 = time.perf_counter()
    d1, _, _ = dijkstra(g, 1)
    h_ms = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    d2 = naive_dijkstra(g, 1)
    n_ms = (time.perf_counter() - t0) * 1000
    assert all(d1.get(u, INF) == d2[u] for u in g.adj), "resultados distintos"
    print(f"\nV={n}: Dijkstra con heap {h_ms:.1f} ms | sin heap O(V^2) {n_ms:.1f} ms (mismos resultados)")
    rows.append(["heap_vs_naive", n, g.n_edges, "", round(h_ms, 1), round(n_ms, 1)])
    os.makedirs("output", exist_ok=True)
    with open("output/m2_dijkstra_stress.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["caso", "V", "E", "build_s", "dijkstra_ms", "extra"])
        w.writerows(rows)


if __name__ == "__main__":
    main()