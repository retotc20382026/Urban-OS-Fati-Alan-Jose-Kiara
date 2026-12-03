"""Modulo 4 - Logistica Operativa (Programacion Dinamica y Poda).

mochila_dp: Mochila 0/1 para cargar el camion de rescate (cada suministro va completo o no va).
    Tiempo  O(n * W)   n suministros, W capacidad
    Espacio O(n * W)   la tabla completa, para poder reconstruir la seleccion

tsp_branch_and_bound: Agente Viajero con Ramificacion y Poda sobre distancias Haversine (lat/lon).
    Tiempo  O(n!) en el peor caso; la poda recorta la mayoria de las ramas en la practica
    Espacio O(n^2)     matriz de distancias + la ruta actual
"""
from math import asin, cos, inf, radians, sin, sqrt


def mochila_dp(suministros, capacidad):
    n = len(suministros)
    capacidad = max(capacidad, 0)
    # dp[i][w] = mejor valor con los primeros i suministros y w kg
    dp = [[0] * (capacidad + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        peso = suministros[i - 1]["peso"]
        valor = suministros[i - 1]["valor"]
        for w in range(capacidad + 1):
            dp[i][w] = dp[i - 1][w]  # no llevarlo
            if peso <= w:
                # llevarlo y llenar lo que sobra solo con los anteriores
                dp[i][w] = max(dp[i][w], valor + dp[i - 1][w - peso])

    # regresar por la tabla para saber cuales se llevaron
    elegidos = []
    w = capacidad
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            elegidos.append(suministros[i - 1])
            w -= suministros[i - 1]["peso"]
    elegidos.reverse()

    return {
        "seleccion": [s["id"] for s in elegidos],
        "valor_total": dp[n][capacidad],
        "peso_total": sum(s["peso"] for s in elegidos),
    }


def haversine(a, b):
    # distancia en metros entre dos puntos (lat, lon)
    R = 6371000
    lat1, lat2 = radians(a["lat"]), radians(b["lat"])
    dlat = lat2 - lat1
    dlon = radians(b["lon"] - a["lon"])
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * R * asin(sqrt(h))


def cota_inferior(dist, actual, faltan):
    # si ya no falta nadie, solo queda regresar al inicio
    if not faltan:
        return dist[actual][0]
    # de la actual hay que salir hacia alguna que falta
    total = min(dist[actual][j] for j in faltan)
    # de cada una que falta hay que salir hacia otra que falta o al inicio
    for u in faltan:
        total += min(dist[u][j] for j in faltan + [0] if j != u)
    return total


def explorar(dist, ruta, costo, estado):
    actual = ruta[-1]
    faltan = [j for j in range(len(dist)) if j not in ruta]

    if not faltan:
        total = costo + dist[actual][0]
        if total < estado["mejor"]:
            estado["mejor"] = total
            estado["ruta"] = ruta[:]
        return

    # poda: aunque todo saliera perfecto, no le gana a la mejor
    if costo + cota_inferior(dist, actual, faltan) >= estado["mejor"]:
        estado["podadas"] += 1
        return

    # probar primero las mas cercanas para encontrar pronto una buena ruta
    for j in sorted(faltan, key=lambda j: dist[actual][j]):
        ruta.append(j)
        explorar(dist, ruta, costo + dist[actual][j], estado)
        ruta.pop()


def tsp_branch_and_bound(nodos, nodos_tsp):
    por_id = {n["id"]: n for n in nodos}
    ids = [i for i in nodos_tsp if i in por_id]

    if len(ids) <= 1:
        return {"ruta": ids + ids, "distancia_total": 0.0, "ramas_podadas": 0}

    # matriz de distancias en metros
    dist = [[haversine(por_id[a], por_id[b]) for b in ids] for a in ids]

    estado = {"mejor": inf, "ruta": [], "podadas": 0}
    explorar(dist, [0], 0.0, estado)

    ruta = [ids[k] for k in estado["ruta"]] + [ids[0]]  # regresa al inicio
    return {
        "ruta": ruta,
        "distancia_total": round(estado["mejor"], 2),
        "ramas_podadas": estado["podadas"],
    }
