"""Módulo 2 - Ruteo en DAG: orden topológico (Kahn) + relajación -> CAMINO CRÍTICO de obras.

Modelo: nodo = obra con duración; arista A->B = "B no puede empezar hasta que A termine".
Complejidad (V obras, E dependencias):
  Orden topológico (Kahn)      O(V + E)
  Pasada hacia adelante (ES)   O(V + E)   <- relajación de aristas en orden topológico
  Pasada hacia atrás (holgura) O(V + E)
  Total O(V + E) tiempo, O(V + E) espacio. Sin heap: el orden topológico reemplaza a la cola de prioridad.
Si el grafo tiene ciclos, Kahn no puede ordenar todas las obras y se lanza ValueError.
"""
import argparse
import csv
import json
import os
import sys
import time
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.data_loader import parse_id, _col  # noqa: E402  (agregados con el Módulo 2)


def _num(x):
    v = float(x)
    return int(v) if v == int(v) else v


def load_obras(path):
    """obras.csv (ID,Nombre,Duracion_Dias) -> {id: {'nombre','duracion'}}"""
    tasks = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        c_id = _col(r.fieldnames, "id")
        c_nom = _col(r.fieldnames, "nombre", "name", required=False)
        c_dur = _col(r.fieldnames, "duracion_dias", "duracion")
        for row in r:
            d = _num(row[c_dur])
            if d < 0:
                raise ValueError("La duración no puede ser negativa")
            tasks[parse_id(row[c_id])] = {"nombre": (row.get(c_nom) or "").strip() if c_nom else "", "duracion": d}
    return tasks


def load_dependencias(path):
    """dependencias.csv (Predecesor_ID,Sucesor_ID) -> lista de (pred, suc)"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        c_p = _col(r.fieldnames, "predecesor_id", "predecesor")
        c_s = _col(r.fieldnames, "sucesor_id", "sucesor")
        return [(parse_id(row[c_p]), parse_id(row[c_s])) for row in r]


def critical_path(tasks, deps):
    """Devuelve dict: order, es (inicio más temprano), slack (holgura), path, total, criticas."""
    succ = {u: [] for u in tasks}
    indeg = {u: 0 for u in tasks}
    for p, s in deps:
        if p not in tasks or s not in tasks:
            raise ValueError(f"Dependencia con obra inexistente: {p} -> {s}")
        succ[p].append(s)
        indeg[s] += 1
    dur = {u: t["duracion"] for u, t in tasks.items()}
    if not tasks:
        return {"order": [], "es": {}, "slack": {}, "path": [], "total": 0, "criticas": []}

    es = {u: 0 for u in tasks}
    prev = {}
    order = []
    queue = deque(u for u in tasks if indeg[u] == 0)
    while queue:                                   # Kahn + relajación hacia adelante
        u = queue.popleft()
        order.append(u)
        ef = es[u] + dur[u]
        for v in succ[u]:
            if ef > es[v]:
                es[v] = ef
                prev[v] = u
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    if len(order) != len(tasks):
        bloqueadas = [u for u in tasks if indeg[u] > 0][:10]
        raise ValueError(f"El grafo tiene ciclos (no es un DAG). Algunas obras bloqueadas: {bloqueadas}")

    ef_all = {u: es[u] + dur[u] for u in tasks}
    end = max(ef_all, key=ef_all.get)
    total = ef_all[end]
    path = [end]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    path.reverse()

    lf = {}                                        # pasada hacia atrás -> holgura
    for u in reversed(order):
        lf[u] = min((lf[v] - dur[v] for v in succ[u]), default=total)
    slack = {u: lf[u] - dur[u] - es[u] for u in tasks}
    criticas = [u for u in order if abs(slack[u]) < 1e-9]
    return {"order": order, "es": es, "slack": slack, "path": path, "total": total, "criticas": criticas}


def run(obras_path, deps_path):
    """Contrato con el Integration Architect: dict serializable a JSON."""
    t0 = time.perf_counter()
    tasks = load_obras(obras_path)
    deps = load_dependencias(deps_path)
    t1 = time.perf_counter()
    res = critical_path(tasks, deps)
    t2 = time.perf_counter()
    return {
        "module": "m2_dag_camino_critico",
        "obras": len(tasks),
        "dependencias": len(deps),
        "duracion_total_dias": res["total"],
        "camino_critico": res["path"],
        "camino_critico_nombres": [tasks[u]["nombre"] for u in res["path"]],
        "obras_criticas": len(res["criticas"]),
        "orden_topologico_primeras_20": res["order"][:20],
        "time_ms": {"load": (t1 - t0) * 1000, "dag": (t2 - t1) * 1000},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Camino crítico en un DAG de obras")
    ap.add_argument("--obras", required=True)
    ap.add_argument("--deps", required=True)
    ap.add_argument("--out", default="output/m2_dag_result.json")
    a = ap.parse_args()
    out = run(a.obras, a.deps)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))