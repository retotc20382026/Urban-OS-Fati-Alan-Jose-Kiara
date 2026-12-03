"""Modulo 3 - Infraestructura y Evacuacion (Arboles y Flujo).

kruskal_mst: red de fibra optica de menor costo (usa 'distancia', ignora 'un_sentido').
    Tiempo  O(E log E)  por ordenar las calles
    Espacio O(V + E)

flujo_maximo: Edmonds-Karp (Ford-Fulkerson con BFS) usando 'capacidad' y 'un_sentido'.
    Tiempo  O(V * E^2)
    Espacio O(V + E)
    Tambien regresa el corte minimo (cuello de botella de la evacuacion).
"""
from collections import deque


def find(padre, x):
    # subir hasta la raiz
    raiz = x
    while padre[raiz] != raiz:
        raiz = padre[raiz]
    # que todos apunten directo a la raiz
    while padre[x] != raiz:
        siguiente = padre[x]
        padre[x] = raiz
        x = siguiente
    return raiz


def kruskal_mst(nodos, calles):
    # al inicio cada nodo es su propio grupo
    padre = {n["id"]: n["id"] for n in nodos}

    elegidas = []
    costo_total = 0
    # de la calle mas barata a la mas cara
    for calle in sorted(calles, key=lambda c: c["distancia"]):
        u = calle["origen"]
        v = calle["destino"]
        raiz_u = find(padre, u)
        raiz_v = find(padre, v)
        if raiz_u == raiz_v:
            continue  # ya estaban conectados, seria un ciclo
        padre[raiz_u] = raiz_v  # juntar los dos grupos
        elegidas.append({"origen": u, "destino": v, "distancia": calle["distancia"]})
        costo_total += calle["distancia"]

    return {
        "aristas": elegidas,
        "costo_total": costo_total,
        # un arbol de n nodos tiene n-1 aristas
        "conexo": len(elegidas) == max(len(nodos) - 1, 0),
    }


def bfs_camino(residual, fuente, sumidero):
    # guarda de donde llegue a cada nodo
    padre = {fuente: None}
    cola = deque([fuente])
    while cola:
        u = cola.popleft()
        for v, cap in residual.get(u, {}).items():
            if cap > 0 and v not in padre:
                padre[v] = u
                if v == sumidero:
                    return padre
                cola.append(v)
    return padre  # si no trae al sumidero, ya no hay camino


def flujo_maximo(nodos, calles, fuente, sumidero):
    # grafo residual: residual[u][v] = lo que todavia cabe de u a v
    residual = {n["id"]: {} for n in nodos}
    for calle in calles:
        u = calle["origen"]
        v = calle["destino"]
        cap = calle["capacidad"]
        residual.setdefault(u, {})
        residual.setdefault(v, {})
        residual[u][v] = residual[u].get(v, 0) + cap
        # la de regreso siempre existe, aunque empiece en 0
        residual[v][u] = residual[v].get(u, 0)
        if not calle.get("un_sentido", False):
            residual[v][u] += cap

    if fuente == sumidero:
        return {"flujo_maximo": 0, "cuello_de_botella": []}

    total = 0
    while True:
        padre = bfs_camino(residual, fuente, sumidero)
        if sumidero not in padre:
            break

        # lo que cabe es la calle mas angosta del camino
        cabe = float("inf")
        v = sumidero
        while v != fuente:
            u = padre[v]
            cabe = min(cabe, residual[u][v])
            v = u

        # mandar el flujo y abrir la arista de regreso
        v = sumidero
        while v != fuente:
            u = padre[v]
            residual[u][v] -= cabe
            residual[v][u] += cabe
            v = u
        total += cabe

    # el ultimo bfs se quedo del lado de la fuente
    alcanzables = set(padre)
    cuello = []
    for calle in calles:
        u = calle["origen"]
        v = calle["destino"]
        if u in alcanzables and v not in alcanzables:
            cuello.append({"origen": u, "destino": v, "capacidad": calle["capacidad"]})
        elif not calle.get("un_sentido", False) and v in alcanzables and u not in alcanzables:
            cuello.append({"origen": v, "destino": u, "capacidad": calle["capacidad"]})

    return {"flujo_maximo": total, "cuello_de_botella": cuello}
