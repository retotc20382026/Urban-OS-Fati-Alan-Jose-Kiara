"""Estrés QA DAG. Uso: python tests/stress_dag.py [V1 V2 ...]  (default 10000 100000 300000)"""
import csv
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from modules.m2_routing.dag import critical_path  # noqa: E402
from gen_obras import generate  # noqa: E402


def main():
    sizes = [int(x) for x in sys.argv[1:]] or [10_000, 100_000, 300_000]
    rows = []
    print(f"{'V':>9} {'E':>9} {'dag_ms':>9} {'total_dias':>11} {'obras_criticas':>15} {'orden_ok':>9}")
    for n in sizes:
        tl, deps = generate(n, 42)
        tasks = {i: {"nombre": nm, "duracion": d} for i, nm, d in tl}
        t0 = time.perf_counter()
        r = critical_path(tasks, deps)
        ms = (time.perf_counter() - t0) * 1000
        pos = {u: i for i, u in enumerate(r["order"])}
        ok = all(pos[p] < pos[s] for p, s in deps)
        rows.append([n, len(deps), round(ms, 1), r["total"], len(r["criticas"]), ok])
        print(f"{n:>9} {len(deps):>9} {ms:>9.1f} {r['total']:>11} {len(r['criticas']):>15} {str(ok):>9}")
    os.makedirs("output", exist_ok=True)
    with open("output/m2_dag_stress.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["V", "E", "dag_ms", "total_dias", "obras_criticas", "orden_ok"])
        w.writerows(rows)


if __name__ == "__main__":
    main()