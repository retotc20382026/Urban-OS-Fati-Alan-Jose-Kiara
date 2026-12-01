"""Prueba de estrés QA: demuestra que autocomplete (caché) no crece con N, y el DFS sí.
Uso: python tests/stress_trie.py [N1 N2 ...]   (default: 1000 10000 50000 100000)"""
import csv
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.m1_strings.trie import Trie  # noqa: E402

SYL = ["za", "ra", "go", "re", "for", "ma", "al", "mo", "cen", "tro", "li", "ber", "tad", "hi", "dal", "san", "ta", "cru", "no", "rte", "sur", "pi"]
TIPO = ["Calle", "Avenida", "Boulevard", "Paseo", "Andador"]


def gen(n, rng):
    names = set()
    while len(names) < n:
        base = "".join(rng.choice(SYL) for _ in range(rng.randint(2, 4))).capitalize()
        names.add(f"{rng.choice(TIPO)} {base} {rng.randint(1, 9999)}")
    return list(names)


def main():
    sizes = [int(x) for x in sys.argv[1:]] or [1000, 10000, 50000, 100000]
    rng = random.Random(42)
    rows = []
    print(f"{'N':>8} {'build_s':>8} {'nodos':>9} {'query_us(cache)':>16} {'query_us(dfs)':>14}")
    for n in sizes:
        names = gen(n, rng)
        t = Trie(5)
        t0 = time.perf_counter()
        for s in names:
            t.insert(s, rng.randint(1, 50))
        t.build_index()
        build = time.perf_counter() - t0
        p = "calle za"
        t0 = time.perf_counter()
        for _ in range(2000):
            t.autocomplete(p, 5)
        q_c = (time.perf_counter() - t0) / 2000 * 1e6
        t0 = time.perf_counter()
        for _ in range(5):
            t.autocomplete_dfs(p, 5)
        q_d = (time.perf_counter() - t0) / 5 * 1e6
        rows.append([n, round(build, 3), t.count_nodes(), round(q_c, 2), round(q_d, 2)])
        print(f"{n:>8} {build:>8.2f} {rows[-1][2]:>9} {q_c:>16.2f} {q_d:>14.2f}")
    os.makedirs("output", exist_ok=True)
    with open("output/m1_trie_stress.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["N", "build_s", "nodos", "query_us_cache", "query_us_dfs"])
        w.writerows(rows)


if __name__ == "__main__":
    main()