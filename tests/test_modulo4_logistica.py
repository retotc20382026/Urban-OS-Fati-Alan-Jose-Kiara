import itertools
import json
import random
import unittest

from src.modules.modulo4_logistica import haversine, mochila_dp, tsp_branch_and_bound


def sumin(id_, peso, valor):
    return {"id": id_, "nombre": id_, "peso": peso, "valor": valor}


def mochila_fuerza_bruta(suministros, capacidad):
    """Oraculo: prueba todos los subconjuntos posibles."""
    mejor = 0
    for r in range(len(suministros) + 1):
        for combo in itertools.combinations(suministros, r):
            if sum(s["peso"] for s in combo) <= capacidad:
                mejor = max(mejor, sum(s["valor"] for s in combo))
    return mejor


class TestMochila(unittest.TestCase):
    def test_sample_data(self):
        with open("data/sample_data.json", encoding="utf-8") as f:
            datos = json.load(f)
        res = mochila_dp(datos["suministros"], datos["capacidad_camion"])
        self.assertEqual(res["valor_total"], 140)
        self.assertEqual(res["seleccion"], ["S1", "S3"])
        self.assertEqual(res["peso_total"], 30)

    def test_voraz_por_razon_falla(self):
        # por valor/kg tomaria A y B (105); lo optimo es A y C (140)
        items = [sumin("A", 10, 60), sumin("B", 5, 45), sumin("C", 20, 80)]
        self.assertEqual(mochila_dp(items, 30)["valor_total"], 140)

    def test_cada_uno_solo_una_vez(self):
        res = mochila_dp([sumin("R", 5, 45)], 30)
        self.assertEqual(res["valor_total"], 45)
        self.assertEqual(res["seleccion"], ["R"])

    def test_nada_cabe(self):
        res = mochila_dp([sumin("X", 50, 100)], 30)
        self.assertEqual(res["valor_total"], 0)
        self.assertEqual(res["seleccion"], [])

    def test_casos_vacios(self):
        self.assertEqual(mochila_dp([], 30)["valor_total"], 0)
        self.assertEqual(mochila_dp([sumin("A", 1, 10)], 0)["seleccion"], [])

    def test_contra_fuerza_bruta(self):
        rng = random.Random(4)
        for _ in range(150):
            items = [sumin(f"S{k}", rng.randint(1, 15), rng.randint(1, 50)) for k in range(rng.randint(1, 9))]
            cap = rng.randint(0, 40)
            res = mochila_dp(items, cap)
            self.assertEqual(res["valor_total"], mochila_fuerza_bruta(items, cap))
            # la seleccion tiene que cuadrar con lo reportado
            elegidos = [s for s in items if s["id"] in res["seleccion"]]
            self.assertLessEqual(res["peso_total"], cap)
            self.assertEqual(sum(s["valor"] for s in elegidos), res["valor_total"])

    def test_estres(self):
        rng = random.Random(9)
        items = [sumin(f"S{k}", rng.randint(1, 100), rng.randint(1, 500)) for k in range(300)]
        res = mochila_dp(items, 2000)
        self.assertLessEqual(res["peso_total"], 2000)


def nodo(id_, lat, lon):
    return {"id": id_, "lat": lat, "lon": lon, "nombre": str(id_)}


def largo_ruta(ruta, por_id):
    return sum(haversine(por_id[a], por_id[b]) for a, b in zip(ruta, ruta[1:]))


def tsp_fuerza_bruta(nodos, ids):
    """Oraculo: prueba todas las permutaciones fijando el inicio."""
    por_id = {n["id"]: n for n in nodos}
    mejor = float("inf")
    for perm in itertools.permutations(ids[1:]):
        mejor = min(mejor, largo_ruta([ids[0], *perm, ids[0]], por_id))
    return mejor


class TestTSP(unittest.TestCase):
    def test_haversine_un_grado_de_latitud(self):
        d = haversine(nodo(1, 19.0, -99.0), nodo(2, 20.0, -99.0))
        self.assertAlmostEqual(d, 111195, delta=5)

    def test_sample_data(self):
        with open("data/sample_data.json", encoding="utf-8") as f:
            datos = json.load(f)
        res = tsp_branch_and_bound(datos["nodos"], datos["nodos_tsp"])
        ruta = res["ruta"]
        self.assertEqual(ruta[0], ruta[-1])
        self.assertEqual(sorted(ruta[:-1]), sorted(datos["nodos_tsp"]))
        esperado = tsp_fuerza_bruta(datos["nodos"], datos["nodos_tsp"])
        self.assertAlmostEqual(res["distancia_total"], esperado, places=1)

    def test_casos_chicos(self):
        nodos = [nodo(1, 19.0, -99.0), nodo(2, 19.01, -99.0)]
        self.assertEqual(tsp_branch_and_bound(nodos, [])["ruta"], [])
        self.assertEqual(tsp_branch_and_bound(nodos, [1])["ruta"], [1, 1])
        dos = tsp_branch_and_bound(nodos, [1, 2])
        self.assertEqual(dos["ruta"], [1, 2, 1])
        self.assertAlmostEqual(dos["distancia_total"], 2 * haversine(nodos[0], nodos[1]), places=1)

    def test_ignora_ids_que_no_existen(self):
        nodos = [nodo(1, 19.0, -99.0), nodo(2, 19.01, -99.0)]
        self.assertEqual(tsp_branch_and_bound(nodos, [1, 99, 2])["ruta"], [1, 2, 1])

    def test_contra_fuerza_bruta(self):
        rng = random.Random(21)
        for _ in range(60):
            n = rng.randint(3, 8)
            nodos = [nodo(i, 19.25 + rng.random() * 0.1, -99.70 + rng.random() * 0.1) for i in range(1, n + 1)]
            ids = [x["id"] for x in nodos]
            res = tsp_branch_and_bound(nodos, ids)
            self.assertAlmostEqual(res["distancia_total"], tsp_fuerza_bruta(nodos, ids), places=1)

    def test_estres_la_poda_trabaja(self):
        rng = random.Random(3)
        nodos = [nodo(i, 19.25 + rng.random() * 0.1, -99.70 + rng.random() * 0.1) for i in range(1, 12)]
        res = tsp_branch_and_bound(nodos, [x["id"] for x in nodos])
        self.assertEqual(len(res["ruta"]), 12)
        self.assertGreater(res["ramas_podadas"], 0)


if __name__ == "__main__":
    unittest.main()
