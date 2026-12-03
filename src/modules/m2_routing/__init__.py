"""Interfaz del Módulo 2 para el orquestador (nombres según CONTRATOS_MODULOS)."""
from .graph import Graph, load_graph
from .dijkstra import shortest_path
from .dag import critical_path


def construir_grafo(calles, nodos=None):
    """calles: iterable de (origen, destino, distancia, un_sentido). nodos: {id: {'nombre',...}} opcional."""
    g = Graph()
    for u, info in (nodos or {}).items():
        g.add_node(u, info)
    for u, v, w, *resto in calles:
        g.add_edge(u, v, w, bool(resto[0]) if resto else False)
    return g


def dijkstra(grafo, origen, destino):
    """grafo: Graph (construir_grafo o load_graph). Ruta más corta con min-heap: O((V+E) log V)."""
    ruta, costo, expandidos = shortest_path(grafo, origen, destino)
    ok = bool(ruta)
    return {"alcanzable": ok, "ruta": ruta, "ruta_nombres": [grafo.name(u) for u in ruta],
            "costo_metros": costo if ok else None, "nodos_expandidos": expandidos}


def ruteo_dag(obras, dependencias):
    """obras: {id: {'nombre','duracion'}}; dependencias: [(predecesor, sucesor)]. Camino crítico: O(V+E)."""
    r = critical_path(obras, dependencias)
    return {"duracion_total_dias": r["total"], "camino_critico": r["path"],
            "camino_critico_nombres": [obras[u]["nombre"] for u in r["path"]],
            "obras_criticas": len(r["criticas"]), "orden_topologico": r["order"]}
