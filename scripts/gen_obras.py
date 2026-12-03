"""Genera un dataset sintético de obras públicas (DAG) para el ruteo en DAG / camino crítico.

Uso:  python scripts/gen_obras.py --n 1000 --seed 42 --outdir data
Crea: <outdir>/obras.csv (ID,Nombre,Duracion_Dias) y <outdir>/dependencias.csv (Predecesor_ID,Sucesor_ID)
Es acíclico por construcción: cada obra solo depende de obras 'anteriores' en un orden oculto
(los IDs se barajan, así que el archivo NO viene ya ordenado topológicamente).
"""
import argparse
import csv
import os
import random

TIPOS = ["Excavación", "Cimentación", "Drenaje", "Tubería", "Fibra óptica", "Pavimentación",
         "Señalización", "Alumbrado", "Banquetas", "Jardinería", "Cableado", "Topografía"]
ZONAS = ["Centro", "Norte", "Sur", "Oriente", "Poniente", "Industrial", "Universitaria", "Terminal"]


def generate(n, seed=42, window=50, max_pred=3):
    rng = random.Random(seed)
    ids = list(range(1, n + 1))
    rng.shuffle(ids)
    tasks = [(ids[i], f"{rng.choice(TIPOS)} {rng.choice(ZONAS)} #{ids[i]}", rng.randint(1, 30)) for i in range(n)]
    deps = set()
    for i in range(1, n):
        if rng.random() < 0.03:                      # algunas obras sin prerrequisitos (varias fuentes)
            continue
        lo = max(0, i - window)
        for j in rng.sample(range(lo, i), min(rng.randint(1, max_pred), i - lo)):
            deps.add((ids[j], ids[i]))
    deps = list(deps)
    rng.shuffle(deps)
    tasks.sort()
    return tasks, deps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", default="data")
    a = ap.parse_args()
    tasks, deps = generate(a.n, a.seed)
    os.makedirs(a.outdir, exist_ok=True)
    with open(os.path.join(a.outdir, "obras.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Nombre", "Duracion_Dias"])
        w.writerows(tasks)
    with open(os.path.join(a.outdir, "dependencias.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Predecesor_ID", "Sucesor_ID"])
        w.writerows(deps)
    print(f"{len(tasks)} obras y {len(deps)} dependencias en {a.outdir}/")


if __name__ == "__main__":
    main()