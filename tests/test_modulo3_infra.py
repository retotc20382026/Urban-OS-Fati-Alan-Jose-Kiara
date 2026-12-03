import itertools
import json
import random
import unittest

from src.modules.modulo3_infra import flujo_maximo, kruskal_mst


def nodos_de(ids):
    return [{"id": i} for i in ids]


def calle(u, v, d, un_sentido=False, capacidad=0):
    return {"origen": u, "destino": v, "distancia": d, "un_sentido": un_sentido, "capacidad": capacidad}


def mst_fuerza_bruta(ids, calles):
    """Oraculo: prueba todas las combinaciones de n-1 calles y se queda con el arbol mas barato."""
    mejor = None
    for combo in itertools.combinations(calles, len(ids) - 1):
        padre = {i: i for i in ids}

        def raiz(x):
            while padre[x] != x:
                x = padre[x]
            return x

        es_arbol = True
        for c in combo:
            a, b = raiz(c["origen"]), raiz(c["destino"])
            if a == b:
                es_arbol = False
                break
            padre[a] = b
        if es_arbol:
            costo = sum(c["distancia"] for c in combo)
            if mejor is None or costo < mejor:
                mejor = costo
    return mejor


class TestKruskal(unittest.TestCase):
    def test_sample_data(self):
        with open("data/sample_data.json", encoding="utf-8") as f:
            datos = json.load(f)
        res = kruskal_mst(datos["nodos"], datos["calles"])
        self.assertEqual(res["costo_total"], 1600)
        self.assertEqual(len(res["aristas"]), 3)
        self.assertTrue(res["conexo"])

    def test_descarta_ciclo(self):
        calles = [calle(1, 2, 1), calle(2, 3, 1), calle(1, 3, 5)]
        res = kruskal_mst(nodos_de([1, 2, 3]), calles)
        self.assertEqual(res["costo_total"], 2)
        pares = [(a["origen"], a["destino"]) for a in res["aristas"]]
        self.assertNotIn((1, 3), pares)

    def test_un_sentido_no_importa(self):
        res = kruskal_mst(nodos_de([1, 2]), [calle(2, 1, 7, un_sentido=True)])
        self.assertEqual(res["costo_total"], 7)
        self.assertTrue(res["conexo"])

    def test_grafo_no_conexo(self):
        res = kruskal_mst(nodos_de([1, 2, 3, 4, 5]), [calle(1, 2, 3), calle(3, 4, 2)])
        self.assertFalse(res["conexo"])
        self.assertEqual(res["costo_total"], 5)

    def test_casos_vacios(self):
        self.assertEqual(kruskal_mst([], [])["aristas"], [])
        un_nodo = kruskal_mst(nodos_de([7]), [])
        self.assertTrue(un_nodo["conexo"])
        self.assertEqual(un_nodo["costo_total"], 0)

    def test_ids_grandes(self):
        res = kruskal_mst(nodos_de([3456789, 98765]), [calle(3456789, 98765, 40)])
        self.assertEqual(res["costo_total"], 40)

    def test_contra_fuerza_bruta(self):
        rng = random.Random(7)
        for _ in range(60):
            n = rng.randint(2, 6)
            ids = list(range(1, n + 1))
            calles = [calle(u, v, rng.randint(1, 20)) for u, v in itertools.combinations(ids, 2) if rng.random() < 0.7]
            res = kruskal_mst(nodos_de(ids), calles)
            esperado = mst_fuerza_bruta(ids, calles)
            if esperado is None:
                self.assertFalse(res["conexo"])
            else:
                self.assertTrue(res["conexo"])
                self.assertEqual(res["costo_total"], esperado)

    def test_estres(self):
        rng = random.Random(1)
        n = 5000
        calles = [calle(i, i + 1, rng.randint(1, 100)) for i in range(1, n)]
        calles += [calle(rng.randint(1, n), rng.randint(1, n), rng.randint(1, 100)) for _ in range(20000)]
        res = kruskal_mst(nodos_de(range(1, n + 1)), calles)
        self.assertTrue(res["conexo"])
        self.assertEqual(len(res["aristas"]), n - 1)


def corte_minimo_fuerza_bruta(ids, calles, s, t):
    """Oraculo: prueba todas las formas de partir los nodos en lado-s / lado-t."""
    otros = [i for i in ids if i not in (s, t)]
    mejor = None
    for r in range(len(otros) + 1):
        for extra in itertools.combinations(otros, r):
            lado_s = {s, *extra}
            corte = 0
            for c in calles:
                u, v = c["origen"], c["destino"]
                if u in lado_s and v not in lado_s:
                    corte += c["capacidad"]
                elif not c["un_sentido"] and v in lado_s and u not in lado_s:
                    corte += c["capacidad"]
            if mejor is None or corte < mejor:
                mejor = corte
    return mejor


def suma_corte(res):
    return sum(c["capacidad"] for c in res["cuello_de_botella"])


class TestFlujoMaximo(unittest.TestCase):
    def test_sample_data(self):
        with open("data/sample_data.json", encoding="utf-8") as f:
            datos = json.load(f)
        res = flujo_maximo(datos["nodos"], datos["calles"], 1, 4)
        self.assertEqual(res["flujo_maximo"], 1450)
        pares = {(c["origen"], c["destino"]) for c in res["cuello_de_botella"]}
        self.assertEqual(pares, {(2, 4), (3, 4)})

    def test_necesita_arista_de_regreso(self):
        # si toma S-A-B-T primero, solo sale bien con la arista de regreso B->A
        s, a, b, t = 1, 2, 3, 4
        calles = [calle(s, a, 0, True, 1), calle(s, b, 0, True, 1), calle(a, b, 0, True, 1),
                  calle(a, t, 0, True, 1), calle(b, t, 0, True, 1)]
        res = flujo_maximo(nodos_de([s, a, b, t]), calles, s, t)
        self.assertEqual(res["flujo_maximo"], 2)

    def test_un_sentido_bloquea(self):
        calles = [calle(1, 2, 0, True, 500)]
        self.assertEqual(flujo_maximo(nodos_de([1, 2]), calles, 1, 2)["flujo_maximo"], 500)
        self.assertEqual(flujo_maximo(nodos_de([1, 2]), calles, 2, 1)["flujo_maximo"], 0)

    def test_doble_sentido_no_se_divide(self):
        calles = [calle(1, 2, 0, False, 900)]
        self.assertEqual(flujo_maximo(nodos_de([1, 2]), calles, 2, 1)["flujo_maximo"], 900)

    def test_calles_paralelas_se_suman(self):
        calles = [calle(1, 2, 0, True, 300), calle(1, 2, 0, True, 200)]
        self.assertEqual(flujo_maximo(nodos_de([1, 2]), calles, 1, 2)["flujo_maximo"], 500)

    def test_sin_camino_y_misma_fuente(self):
        res = flujo_maximo(nodos_de([1, 2, 3]), [calle(1, 2, 0, False, 10)], 1, 3)
        self.assertEqual(res["flujo_maximo"], 0)
        self.assertEqual(res["cuello_de_botella"], [])
        self.assertEqual(flujo_maximo(nodos_de([1]), [], 1, 1)["flujo_maximo"], 0)

    def test_contra_corte_minimo(self):
        rng = random.Random(11)
        for _ in range(80):
            n = rng.randint(2, 7)
            ids = list(range(1, n + 1))
            calles = [calle(u, v, 0, rng.random() < 0.5, rng.randint(1, 30))
                      for u, v in itertools.permutations(ids, 2) if rng.random() < 0.35]
            s, t = rng.sample(ids, 2)
            res = flujo_maximo(nodos_de(ids), calles, s, t)
            self.assertEqual(res["flujo_maximo"], corte_minimo_fuerza_bruta(ids, calles, s, t))
            self.assertEqual(res["flujo_maximo"], suma_corte(res))

    def test_estres(self):
        rng = random.Random(5)
        n = 300
        calles = [calle(rng.randint(1, n), rng.randint(1, n), 0, rng.random() < 0.5, rng.randint(1, 1000))
                  for _ in range(2000)]
        res = flujo_maximo(nodos_de(range(1, n + 1)), calles, 1, n)
        self.assertEqual(res["flujo_maximo"], suma_corte(res))


if __name__ == "__main__":
    unittest.main()
