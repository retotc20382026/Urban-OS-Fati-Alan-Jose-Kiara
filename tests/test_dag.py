import os
import random
import sys
import tempfile
import unittest
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from modules.m2_routing.dag import critical_path, run  # noqa: E402
from gen_obras import generate  # noqa: E402


def T(*durs):
    return {i + 1: {"nombre": f"obra{i + 1}", "duracion": d} for i, d in enumerate(durs)}


def oraculo(tasks, deps):
    """Duración total por DFS con memoización (independiente de Kahn)."""
    succ = {u: [] for u in tasks}
    for p, s in deps:
        succ[p].append(s)

    @lru_cache(maxsize=None)
    def f(u):
        return tasks[u]["duracion"] + max((f(v) for v in succ[u]), default=0)

    return max(f(u) for u in tasks)


class TestDag(unittest.TestCase):
    def test_ejemplo_clasico(self):
        # 1(3) -> 2(2), 1 -> 3(4), 2 -> 4(1), 3 -> 4
        r = critical_path(T(3, 2, 4, 1), [(1, 2), (1, 3), (2, 4), (3, 4)])
        self.assertEqual(r["total"], 8)
        self.assertEqual(r["path"], [1, 3, 4])
        self.assertEqual(r["slack"][2], 2)
        self.assertNotIn(2, r["criticas"])

    def test_una_obra(self):
        r = critical_path(T(5), [])
        self.assertEqual((r["total"], r["path"]), (5, [1]))

    def test_vacio(self):
        self.assertEqual(critical_path({}, [])["total"], 0)

    def test_ciclo(self):
        with self.assertRaises(ValueError):
            critical_path(T(1, 1, 1), [(1, 2), (2, 3), (3, 1)])
        with self.assertRaises(ValueError):
            critical_path(T(1), [(1, 1)])

    def test_dependencia_inexistente(self):
        with self.assertRaises(ValueError):
            critical_path(T(1, 1), [(1, 9)])

    def test_orden_topologico_valido_y_oraculo(self):
        for seed in range(30):
            tasks_l, deps = generate(60, seed, window=10)
            tasks = {i: {"nombre": n, "duracion": d} for i, n, d in tasks_l}
            r = critical_path(tasks, deps)
            pos = {u: i for i, u in enumerate(r["order"])}
            self.assertEqual(len(pos), 60)
            self.assertTrue(all(pos[p] < pos[s] for p, s in deps))
            self.assertEqual(r["total"], oraculo(tasks, deps))
            self.assertEqual(sum(tasks[u]["duracion"] for u in r["path"]), r["total"])


class TestRun(unittest.TestCase):
    def test_run_csv(self):
        with tempfile.TemporaryDirectory() as d:
            o, p = os.path.join(d, "obras.csv"), os.path.join(d, "dependencias.csv")
            with open(o, "w", encoding="utf-8") as f:
                f.write("ID,Nombre,Duracion_Dias\n1,Excavación,3\n2,Tubería,2\n3,Cableado,4\n4,Pavimentación,1\n")
            with open(p, "w", encoding="utf-8") as f:
                f.write("Predecesor_ID,Sucesor_ID\n1,2\n1,3\n2,4\n3,4\n")
            out = run(o, p)
            self.assertEqual(out["duracion_total_dias"], 8)
            self.assertEqual(out["camino_critico"], [1, 3, 4])
            self.assertEqual(out["camino_critico_nombres"], ["Excavación", "Cableado", "Pavimentación"])


if __name__ == "__main__":
    unittest.main()