"""Módulo 1 - Autocompletado de direcciones con Trie.

Complejidad (L = largo del prefijo, N = nº de calles, S = suma de longitudes, k = top-k):
  insert            O(len(nombre))
  build_index       O(nodos * k log k)   (una sola vez)
  autocomplete      O(L + k)             <- independiente de N (top-k cacheado por nodo)
  autocomplete_dfs  O(L + M log M)       M = nº de calles bajo el prefijo (para comparar)
  Espacio           O(S) nodos en el peor caso (sin prefijos compartidos) + O(nodos * k) del caché
"""
import argparse
import json
import os
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.data_loader import load_street_names  # noqa: E402


def normalize(text):
    """minúsculas + sin acentos, para que 'alamo' encuentre 'Álamo'."""
    t = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


class TrieNode:
    __slots__ = ("children", "display", "freq", "top")

    def __init__(self):
        self.children = {}
        self.display = None   # nombre original si una calle termina en este nodo
        self.freq = 0
        self.top = []         # top-k cacheado: [(freq, nombre), ...]


class Trie:
    def __init__(self, k=5):
        self.root = TrieNode()
        self.k = k
        self.size = 0          # calles distintas
        self._built = False

    def insert(self, name, freq=1):
        node = self.root
        for ch in normalize(name):
            nxt = node.children.get(ch)
            if nxt is None:
                nxt = node.children[ch] = TrieNode()
            node = nxt
        if node.display is None:
            node.display = name.strip()
            self.size += 1
        node.freq += freq
        self._built = False

    def build_index(self):
        """Post-orden iterativo: cada nodo guarda sus k mejores calles (mayor freq, luego alfabético)."""
        stack = [(self.root, False)]
        while stack:
            node, visited = stack.pop()
            if not visited:
                stack.append((node, True))
                stack.extend((c, False) for c in node.children.values())
            else:
                cand = [(node.freq, node.display)] if node.display is not None else []
                for c in node.children.values():
                    cand.extend(c.top)
                cand.sort(key=lambda x: (-x[0], x[1]))
                node.top = cand[: self.k]
        self._built = True

    def _find(self, prefix):
        node = self.root
        for ch in normalize(prefix):
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def autocomplete(self, prefix, k=None):
        """Top-k calles con ese prefijo en O(L + k)."""
        k = k or self.k
        if k > self.k:
            return self.autocomplete_dfs(prefix, k)
        if not self._built:
            self.build_index()
        node = self._find(prefix)
        return [] if node is None else [(n, f) for f, n in node.top[:k]]

    def autocomplete_dfs(self, prefix, k=None):
        """Versión sin caché (recorre todo el subárbol). Sirve de referencia en pruebas/estrés."""
        k = k or self.k
        node = self._find(prefix)
        if node is None:
            return []
        found, stack = [], [node]
        while stack:
            cur = stack.pop()
            if cur.display is not None:
                found.append((cur.freq, cur.display))
            stack.extend(cur.children.values())
        found.sort(key=lambda x: (-x[0], x[1]))
        return [(n, f) for f, n in found[:k]]

    def count_nodes(self):
        total, stack = 0, [self.root]
        while stack:
            cur = stack.pop()
            total += 1
            stack.extend(cur.children.values())
        return total


def run(path, prefix, k=5, column=None):
    """Contrato con el Integration Architect: devuelve {'result':..., 'time_ms':...}."""
    t0 = time.perf_counter()
    freqs = load_street_names(path, column)
    t1 = time.perf_counter()
    trie = Trie(k)
    for name, f in freqs.items():
        trie.insert(name, f)
    trie.build_index()
    t2 = time.perf_counter()
    res = trie.autocomplete(prefix, k)
    t3 = time.perf_counter()
    return {
        "module": "m1_trie_autocomplete",
        "prefix": prefix,
        "result": [{"calle": n, "frecuencia": f} for n, f in res],
        "streets_loaded": trie.size,
        "trie_nodes": trie.count_nodes(),
        "time_ms": {"load": (t1 - t0) * 1000, "build": (t2 - t1) * 1000, "query": (t3 - t2) * 1000},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Autocompletado con Trie")
    ap.add_argument("--file", required=True, help="CSV/JSON/TXT con nombres de calles")
    ap.add_argument("--prefix", required=True)
    ap.add_argument("-k", type=int, default=5)
    ap.add_argument("--column", default=None, help="columna con el nombre de la calle")
    ap.add_argument("--out", default="output/m1_trie_result.json")
    a = ap.parse_args()
    out = run(a.file, a.prefix, a.k, a.column)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))