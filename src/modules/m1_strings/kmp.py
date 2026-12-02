"""Módulo 1 - Detección de patrones anómalos con KMP (Knuth-Morris-Pratt).

Complejidad (n = largo del texto, m = largo del patrón):
  build_lps    O(m) tiempo, O(m) espacio
  kmp_search   O(n) tiempo (amortizado), O(1) extra + lista de resultados
  Total        O(n + m) tiempo, O(m + occ) espacio  (occ = nº de coincidencias)
Argumento clave: j solo sube 1 por iteración de i y cada retroceso (j = lps[j-1])
lo reduce, así que el total de retrocesos <= n.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.data_loader import load_traffic_log  # noqa: E402


def build_lps(pattern):
    """lps[i] = largo del prefijo propio más largo de pattern[:i+1] que también es sufijo."""
    m = len(pattern)
    lps = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pattern[i] != pattern[k]:
            k = lps[k - 1]
        if pattern[i] == pattern[k]:
            k += 1
        lps[i] = k
    return lps


def kmp_search(text, pattern, first_only=False, lps=None):
    """Devuelve la lista de índices (0-based) donde empieza el patrón; incluye traslapes."""
    if not pattern:
        raise ValueError("El patrón no puede estar vacío")
    n, m = len(text), len(pattern)
    if m > n:
        return []
    if lps is None:
        lps = build_lps(pattern)
    res = []
    j = 0
    for i, c in enumerate(text):
        while j > 0 and c != pattern[j]:
            j = lps[j - 1]
        if c == pattern[j]:
            j += 1
        if j == m:
            res.append(i - m + 1)
            if first_only:
                return res
            j = lps[j - 1]
    return res


def run(path, pattern, max_listed=100):
    """Contrato con el Integration Architect: devuelve un dict serializable a JSON."""
    t0 = time.perf_counter()
    text = load_traffic_log(path)
    t1 = time.perf_counter()
    lps = build_lps(pattern)
    t2 = time.perf_counter()
    idx = kmp_search(text, pattern, lps=lps)
    t3 = time.perf_counter()
    return {
        "module": "m1_kmp_pattern",
        "pattern": pattern,
        "text_length": len(text),
        "first_index": idx[0] if idx else -1,
        "occurrences": len(idx),
        "indices": idx[:max_listed],
        "time_ms": {"load": (t1 - t0) * 1000, "lps": (t2 - t1) * 1000, "search": (t3 - t2) * 1000},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Búsqueda de patrón anómalo con KMP")
    ap.add_argument("--file", required=True, help="traffic_logs.txt")
    ap.add_argument("--pattern", required=True, help="ej. RRVAR")
    ap.add_argument("--out", default="output/m1_kmp_result.json")
    a = ap.parse_args()
    out = run(a.file, a.pattern)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))