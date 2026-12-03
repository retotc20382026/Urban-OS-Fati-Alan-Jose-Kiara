"""Interfaz del Módulo 2 para el orquestador (nombres según CONTRATOS_MODULOS)."""
from .graph import Graph, load_graph
from .dijkstra import shortest_path
from .dag import critical_path


def construir_grafo(calles, nodos=None):
    """calles: iterable de (origen, destino, distancia, un_sentido). nodos: {id: {'nombre',...}} opcional."""
    g = Graph()
    nodos_dict = {}
    if isinstance(nodos, dict):
        nodos_dict = nodos
    elif isinstance(nodos, list):
        for item in nodos:
            if isinstance(item, dict):
                clave_nodo = item.get("id") or item.get("nodo") or item.get("nombre")
                if clave_nodo is not None:
                    nodos_dict[clave_nodo] = item
            elif item is not None:
                nodos_dict[item] = {}

    for u, info in nodos_dict.items():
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


def ruteo_dag(obras, dependencias=None):
    """obras: {id: {'nombre','duracion'}}; dependencias: [(predecesor, sucesor)]. Camino crítico: O(V+E)."""
    if isinstance(obras, Graph):
        obras = {
            u: {"nombre": obras.name(u) if hasattr(obras, "name") else str(u), "duracion": 1}
            for u in obras.adj
        }
        dependencias = []
    elif isinstance(obras, list):
        obras = {
            (item.get("id") or item.get("obra_id")): {
                "nombre": item.get("nombre", ""),
                "duracion": item.get("duracion", item.get("duracion_dias", 1)),
            }
            for item in obras
            if isinstance(item, dict)
        }

    deps = [tuple(d) for d in (dependencias or [])]
    r = critical_path(obras, deps)
    return {
        "duracion_total_dias": r["total"],
        "camino_critico": r["path"],
        "camino_critico_nombres": [obras[u].get("nombre", str(u)) for u in r["path"]],
        "obras_criticas": len(r["criticas"]),
        "orden_topologico": r["order"],
    }
