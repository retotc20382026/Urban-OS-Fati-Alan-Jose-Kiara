import json
import random
import unittest

from src.modules.modulo5_sectores import abb_optimo, haversine, voronoi_sectores


def nodo(id_, lat, lon):
    return {"id": id_, "lat": lat, "lon": lon, "nombre": str(id_)}


def sector_de(res):
    """Convierte la salida a {nodo: estacion} para revisar facil."""
    return {n: s["estacion"] for s in res["sectores"] for n in s["nodos"]}


class TestVoronoi(unittest.TestCase):
    def test_sample_data(self):
        with open("data/sample_data.json", encoding="utf-8") as f:
            datos = json.load(f)
        nodos = datos["nodos"]
        res = voronoi_sectores(nodos, [1, 4])
        asignado = sector_de(res)
        por_id = {n["id"]: n for n in nodos}
        for n in nodos:
            d1, d4 = haversine(n, por_id[1]), haversine(n, por_id[4])
            self.assertEqual(asignado[n["id"]], 1 if d1 <= d4 else 4)

    def test_cada_estacion_se_atiende_a_si_misma(self):
        nodos = [nodo(1, 19.0, -99.0), nodo(2, 19.1, -99.0), nodo(3, 19.2, -99.0)]
        asignado = sector_de(voronoi_sectores(nodos, [1, 3]))
        self.assertEqual(asignado[1], 1)
        self.assertEqual(asignado[3], 3)

    def test_empate_gana_la_primera(self):
        # el nodo 2 queda justo en medio (misma latitud, longitudes simetricas)
        nodos = [nodo(1, 19.0, -99.1), nodo(2, 19.0, -99.0), nodo(3, 19.0, -98.9)]
        self.assertEqual(sector_de(voronoi_sectores(nodos, [3, 1]))[2], 3)
        self.assertEqual(sector_de(voronoi_sectores(nodos, [1, 3]))[2], 1)

    def test_todos_los_nodos_quedan_asignados_una_vez(self):
        rng = random.Random(2)
        nodos = [nodo(i, 19.2 + rng.random() * 0.2, -99.7 + rng.random() * 0.2) for i in range(1, 300)]
        res = voronoi_sectores(nodos, [5, 50, 120, 250])
        todos = [n for s in res["sectores"] for n in s["nodos"]]
        self.assertEqual(sorted(todos), [n["id"] for n in nodos])

    def test_sin_estaciones_validas(self):
        nodos = [nodo(1, 19.0, -99.0)]
        self.assertEqual(voronoi_sectores(nodos, [])["sectores"], [])
        self.assertEqual(voronoi_sectores(nodos, [99])["sectores"], [])

    def test_estres(self):
        rng = random.Random(8)
        nodos = [nodo(i, 19.2 + rng.random() * 0.2, -99.7 + rng.random() * 0.2) for i in range(5000)]
        res = voronoi_sectores(nodos, list(range(0, 5000, 250)))
        self.assertEqual(sum(len(s["nodos"]) for s in res["sectores"]), 5000)


def costo_de(arbol, profundidad, frec):
    if arbol is None:
        return 0
    return (frec[arbol["clave"]] * (profundidad + 1)
            + costo_de(arbol["izq"], profundidad + 1, frec)
            + costo_de(arbol["der"], profundidad + 1, frec))


def en_orden(arbol):
    if arbol is None:
        return []
    return en_orden(arbol["izq"]) + [arbol["clave"]] + en_orden(arbol["der"])


def abb_fuerza_bruta(f):
    """Oraculo: prueba todas las raices posibles de forma recursiva (exponencial)."""
    if not f:
        return 0
    return sum(f) + min(abb_fuerza_bruta(f[:r]) + abb_fuerza_bruta(f[r + 1:]) for r in range(len(f)))


class TestABBOptimo(unittest.TestCase):
    def test_gana_al_balanceado(self):
        res = abb_optimo(["k1", "k2", "k3"], [8, 1, 1])
        self.assertEqual(res["costo_esperado"], 13)
        self.assertEqual(res["arbol"]["clave"], "k1")

    def test_gana_al_voraz(self):
        res = abb_optimo(["k1", "k2", "k3"], [34, 33, 33])
        self.assertEqual(res["costo_esperado"], 167)
        self.assertEqual(res["arbol"]["clave"], "k2")

    def test_ordena_las_claves(self):
        res = abb_optimo(["Sur", "Centro", "Norte"], [5, 10, 2])
        self.assertEqual(en_orden(res["arbol"]), ["Centro", "Norte", "Sur"])

    def test_casos_chicos(self):
        self.assertIsNone(abb_optimo([], [])["arbol"])
        uno = abb_optimo(["A"], [7])
        self.assertEqual(uno["costo_esperado"], 7)
        self.assertEqual(uno["arbol"], {"clave": "A", "izq": None, "der": None})

    def test_contra_fuerza_bruta(self):
        rng = random.Random(6)
        for _ in range(100):
            n = rng.randint(1, 8)
            claves = list(range(n))
            f = [rng.randint(1, 50) for _ in range(n)]
            res = abb_optimo(claves, f)
            self.assertEqual(res["costo_esperado"], abb_fuerza_bruta(f))
            # el arbol armado cuesta lo que dice y es un ABB valido
            self.assertEqual(costo_de(res["arbol"], 0, dict(zip(claves, f))), res["costo_esperado"])
            self.assertEqual(en_orden(res["arbol"]), claves)

    def test_estres(self):
        rng = random.Random(1)
        claves = [f"sector_{k:03d}" for k in range(120)]
        f = [rng.randint(1, 1000) for _ in claves]
        res = abb_optimo(claves, f)
        self.assertEqual(en_orden(res["arbol"]), sorted(claves))


if __name__ == "__main__":
    unittest.main()
