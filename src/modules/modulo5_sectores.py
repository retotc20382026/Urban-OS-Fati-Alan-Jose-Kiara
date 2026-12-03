"""Modulo 5 - Sectorizacion (Geometria y Arboles Optimos).

voronoi_sectores: Voronoi discreto; cada nodo se asigna a su estacion mas cercana (Haversine).
    Tiempo  O(N * K)   N nodos, K estaciones
    Espacio O(N)

abb_optimo: ABB optimo de Gilbert y Moore con programacion dinamica.
    Tiempo  O(n^3)
    Espacio O(n^2)     tablas costo y raiz
"""
from math import asin, cos, inf, radians, sin, sqrt


def haversine(a, b):
    # distancia en metros entre dos puntos (lat, lon)
    R = 6371000
    lat1, lat2 = radians(a["lat"]), radians(b["lat"])
    dlat = lat2 - lat1
    dlon = radians(b["lon"] - a["lon"])
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * R * asin(sqrt(h))


def voronoi_sectores(nodos, estaciones):
    por_id = {n["id"]: n for n in nodos}
    estaciones = [e for e in estaciones if e in por_id]
    sectores = {e: [] for e in estaciones}

    if estaciones:
        for nodo in nodos:
            mas_cercana = None
            menor = inf
            for e in estaciones:
                d = haversine(nodo, por_id[e])
                # con < estricto, en empate se queda la primera de la lista
                if d < menor:
                    mas_cercana = e
                    menor = d
            sectores[mas_cercana].append(nodo["id"])

    return {"sectores": [{"estacion": e, "nodos": sectores[e]} for e in estaciones]}


def armar_arbol(claves, raiz, i, j):
    # rango vacio
    if i > j:
        return None
    r = raiz[i][j]
    return {
        "clave": claves[r - 1],
        "izq": armar_arbol(claves, raiz, i, r - 1),
        "der": armar_arbol(claves, raiz, r + 1, j),
    }


def abb_optimo(claves, frecuencias):
    n = len(claves)
    if n == 0:
        return {"arbol": None, "costo_esperado": 0}

    # un ABB necesita las claves ordenadas
    pares = sorted(zip(claves, frecuencias))
    claves = [c for c, _ in pares]
    f = [x for _, x in pares]

    # costo[i][j] = mejor costo con las claves i..j (contando desde 1)
    # costo[i][i-1] = 0 es el rango vacio
    costo = [[0] * (n + 1) for _ in range(n + 2)]
    raiz = [[0] * (n + 1) for _ in range(n + 2)]

    # primero los rangos de 1 clave, luego de 2, ...
    for largo in range(1, n + 1):
        for i in range(1, n - largo + 2):
            j = i + largo - 1
            suma = sum(f[i - 1:j])  # todas bajan un nivel
            costo[i][j] = inf
            for r in range(i, j + 1):
                c = costo[i][r - 1] + costo[r + 1][j] + suma
                if c < costo[i][j]:
                    costo[i][j] = c
                    raiz[i][j] = r

    return {
        "arbol": armar_arbol(claves, raiz, 1, n),
        "costo_esperado": costo[1][n],
    }
