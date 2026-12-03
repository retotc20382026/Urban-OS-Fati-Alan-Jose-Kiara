"""Grafo ponderado dirigido con lista de adyacencia (Módulo 2).

Espacio: O(V + E). Una calle de doble sentido se guarda como 2 aristas dirigidas.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.data_loader import load_nodes, load_edges  # noqa: E402


class Graph:
    def __init__(self):
        self.adj = {}      # id -> [(vecino, peso), ...]
        self.nodes = {}    # id -> {'lat','lon','nombre'}
        self.n_edges = 0   # calles lógicas añadidas

    def add_node(self, u, info=None):
        self.adj.setdefault(u, [])
        if info is not None:
            self.nodes[u] = info

    def add_edge(self, u, v, w, one_way=False):
        if w < 0:
            raise ValueError("Dijkstra requiere pesos no negativos")
        self.adj.setdefault(u, []).append((v, w))
        self.adj.setdefault(v, [])
        if not one_way:
            self.adj[v].append((u, w))
        self.n_edges += 1

    def has_node(self, u):
        return u in self.adj

    def name(self, u):
        return self.nodes.get(u, {}).get("nombre", "")

    def __len__(self):
        return len(self.adj)


def load_graph(nodos_path, calles_path):
    g = Graph()
    for u, info in load_nodes(nodos_path).items():
        g.add_node(u, info)
    for u, v, w, one_way in load_edges(calles_path):
        g.add_edge(u, v, w, one_way)
    return g