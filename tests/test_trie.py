import json
import pytest
from modules.m1_strings.trie import Trie, normalize
from core.data_loader import load_street_names


def make(k=3):
    t = Trie(k)
    for n, f in [("Zaragoza", 10), ("Zaragoza Norte", 3), ("Zarco", 5), ("Reforma", 8), ("Álamo", 2)]:
        t.insert(n, f)
    t.build_index()
    return t


def test_ranking_por_frecuencia():
    assert [n for n, _ in make().autocomplete("zar")] == ["Zaragoza", "Zarco", "Zaragoza Norte"]


def test_ignora_mayusculas_y_acentos():
    t = make()
    assert t.autocomplete("ALAMO")[0][0] == "Álamo"
    assert normalize("  Árbol ") == "arbol"


def test_prefijo_inexistente():
    assert make().autocomplete("xyz") == []


def test_prefijo_vacio_da_top_global():
    assert [n for n, _ in make().autocomplete("")] == ["Zaragoza", "Reforma", "Zarco"]


def test_cache_igual_a_dfs():
    t = make()
    for p in ["", "z", "zar", "zaragoza", "r", "a"]:
        assert t.autocomplete(p) == t.autocomplete_dfs(p, 3)


def test_k_mayor_al_cache_usa_dfs():
    assert len(make(k=2).autocomplete("", k=5)) == 5


def test_duplicados_suman_frecuencia():
    t = Trie(2)
    t.insert("Zarco", 5)
    t.insert("Zarco", 5)
    assert t.size == 1 and t.autocomplete("zar") == [("Zarco", 10)]


def test_loader_csv_y_columna(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("id,calle\n1,Reforma\n2,Reforma\n3,Zapata\n", encoding="utf-8")
    assert load_street_names(str(p)) == {"Reforma": 2, "Zapata": 1}


def test_loader_json_y_error(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps(["A", "A", "B"]), encoding="utf-8")
    assert load_street_names(str(p))["A"] == 2
    q = tmp_path / "x.csv"
    q.write_text("id,otra\n1,a\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_street_names(str(q))