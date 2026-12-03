"""Estrés QA para KMP. Uso: python tests/stress_kmp.py [N1 N2 ...]  (default 100000 1000000 10000000)"""
import csv
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from modules.m1_strings.kmp import kmp_search  # noqa: E402


def naive(text, pat):
    n, m = len(text), len(pat)
    res = []
    for i in range(n - m + 1):
        j = 0
        while j < m and text[i + j] == pat[j]:
            j += 1
        if j == m:
            res.append(i)
    return res


def main():
    sizes = [int(x) for x in sys.argv[1:]] or [100_000, 1_000_000, 10_000_000]
    rng = random.Random(42)
    rows = []
    print("== Escalamiento (texto aleatorio V/R/A/B, patrón RRVAR) ==")
    print(f"{'n':>12} {'kmp_ms':>10} {'ocurrencias':>12}")
    for n in sizes:
        text = "".join(rng.choices("VRAB", k=n))
        t0 = time.perf_counter()
        occ = len(kmp_search(text, "RRVAR"))
        ms = (time.perf_counter() - t0) * 1000
        rows.append(["aleatorio", n, 5, round(ms, 1), "", occ])
        print(f"{n:>12} {ms:>10.1f} {occ:>12}")
    print("\n== Peor caso para fuerza bruta: texto 'AAAA..', patrón 'AAA..B' ==")
    n, m = 100_000, 100
    text, pat = "A" * n, "A" * (m - 1) + "B"
    t0 = time.perf_counter()
    kmp_search(text, pat)
    k_ms = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    naive(text, pat)
    b_ms = (time.perf_counter() - t0) * 1000
    print(f"n={n}, m={m}: KMP {k_ms:.1f} ms | fuerza bruta {b_ms:.1f} ms")
    rows.append(["peor_caso", n, m, round(k_ms, 1), round(b_ms, 1), 0])
    os.makedirs("output", exist_ok=True)
    with open("output/m1_kmp_stress.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["caso", "n", "m", "kmp_ms", "bruta_ms", "ocurrencias"])
        w.writerows(rows)


if __name__ == "__main__":
    main()