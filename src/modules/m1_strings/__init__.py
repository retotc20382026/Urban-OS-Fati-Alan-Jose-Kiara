"""Interfaz del Módulo 1 para el orquestador (nombres según CONTRATOS_MODULOS)."""
from .trie import Trie
from .kmp import kmp_search


def construir_trie(calles, k=5):
    """calles: lista de nombres, o dict/Counter {nombre: frecuencia}. Devuelve el Trie ya indexado."""
    trie = Trie(k)
    items = calles.items() if hasattr(calles, "items") else ((c, 1) for c in calles)
    for nombre, freq in items:
        trie.insert(nombre, freq)
    trie.build_index()
    return trie


def autocompletar_trie(trie, prefijo, k=5):
    """Top-k calles que empiezan con el prefijo: [{'calle':..., 'frecuencia':...}]"""
    return [{"calle": n, "frecuencia": f} for n, f in trie.autocomplete(prefijo, k)]


def buscar_patron_kmp(texto, patron, solo_primero=False):
    """Lista de índices donde aparece el patrón (O(n+m))."""
    return kmp_search(texto, patron, first_only=solo_primero)
