import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from modules.m2_routing.graph import Graph, load_graph  # noqa: E402
from modules.m2_routing.dijkstra import dijkstra, shortest_path, run  # noqa: E402


def bellman_ford(edges, n, s):
    """Oráculo independiente para comparar (edges dirigidas)."""
    dist = {i: float("inf") for i in range(1, n + 1)}
    dist[s] = 0.0
    for _ in range(n - 1):
        for u, v, w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return dist


class TestDijkstra(unittest.TestCase):
    def setUp(self):
        self.g = Graph()
        for u, v, w in [(1, 2, 4), (1, 3, 1), (3, 2, 2), (2, 4, 1), (3, 4, 5)]:
            self.g.add_edge(u, v, w)

    def test_ruta_clasica(self):
        path, cost, _ = shortest_path(self.g, 1, 4)
        self.assertEqual(path, [1, 3, 2, 4])
        self.assertEqual(cost, 4)

    def test_mismo_origen_y_destino(self):
        self.assertEqual(shortest_path(self.g, 2, 2)[:2], ([2], 0.0))

    def test_un_sentido(self):
        g = Graph()
        g.add_edge(1, 2, 5, one_way=True)
        self.assertEqual(shortest_path(g, 1, 2)[0], [1, 2])
        path, cost, _ = shortest_path(g, 2, 1)
        self.assertEqual(path, [])
        self.assertEqual(cost, float("inf"))

    def test_inalcanzable(self):
        g = Graph()
        g.add_edge(1, 2, 1)
        g.add_node(3)
        self.assertEqual(shortest_path(g, 1, 3)[0], [])

    def test_nodo_inexistente_y_peso_negativo(self):
        with self.assertRaises(KeyError):
            shortest_path(self.g, 99, 1)
        with self.assertRaises(ValueError):
            self.g.add_edge(1, 2, -3)

    def test_contra_bellman_ford(self):
        rng = random.Random(3)
        for _ in range(100):
            n = rng.randint(2, 12)
            g, edges = Graph(), []
            for i in range(1, n + 1):
                g.add_node(i)
            for _ in range(rng.randint(1, 30)):
                u, v, w = rng.randint(1, n), rng.randint(1, n), rng.randint(0, 20)
                one = rng.random() < 0.4
                g.add_edge(u, v, w, one)
                edges.append((u, v, w))
                if not one:
                    edges.append((v, u, w))
            dist, _, _ = dijkstra(g, 1)
            bf = bellman_ford(edges, n, 1)
            for i in range(1, n + 1):
                self.assertEqual(dist.get(i, float("inf")), bf[i])


class TestRun(unittest.TestCase):
    def test_carga_csv_y_run(self):
        with tempfile.TemporaryDirectory() as d:
            n, c = os.path.join(d, "nodos.csv"), os.path.join(d, "calles.csv")
            with open(n, "w", encoding="utf-8") as f:
                f.write("ID,Latitud,Longitud,Nombre\n1,19.29,-99.65,Palacio\n2,19.30,-99.66,Catedral\n3,19.31,-99.67,Plaza\n")
            with open(c, "w", encoding="utf-8") as f:
                f.write("Origen_ID,Destino_ID,Distancia_Metros,Es_Un_Sentido\n1,2,250,False\n1,3,600,True\n2,3,100,True\n")
            g = load_graph(n, c)
            self.assertEqual(len(g), 3)
            self.assertEqual(g.n_edges, 3)
            out = run(n, c, 1, 3)
            self.assertEqual(out["ruta"], [1, 2, 3])
            self.assertEqual(out["costo_metros"], 350)
            self.assertEqual(out["ruta_nombres"], ["Palacio", "Catedral", "Plaza"])
            self.assertFalse(run(n, c, 3, 1)["alcanzable"])


if __name__ == "__main__":
    unittest.main()