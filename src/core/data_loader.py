"""Ingesta dinámica de datos (nada hardcodeado). Lee CSV / JSON / TXT desde disco."""
import csv
import json
import os
from collections import Counter

CANDIDATE_COLUMNS = ("nombre", "name", "calle", "street", "street_name", "nombre_calle")


def _pick_column(fields, column):
    if column:
        if column not in fields:
            raise ValueError(f"Columna '{column}' no existe. Columnas: {list(fields)}")
        return column
    for f in fields:
        if f.strip().lower() in CANDIDATE_COLUMNS:
            return f
    raise ValueError(f"No se encontró columna de nombre de calle. Columnas: {list(fields)}. "
                     f"Usa column='...' para indicarla.")


def _from_csv(path, column):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        col = _pick_column(reader.fieldnames or [], column)
        for row in reader:
            yield (row.get(col) or "").strip()


def _from_json(path, column):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("El JSON debe ser una lista de strings o de objetos.")
    for item in data:
        if isinstance(item, str):
            yield item.strip()
        elif isinstance(item, dict):
            col = _pick_column(item.keys(), column)
            yield str(item.get(col, "")).strip()


def _from_txt(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.strip()


def load_street_names(path, column=None):
    """Devuelve Counter {nombre_calle: frecuencia}. La frecuencia = nº de apariciones."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        names = _from_csv(path, column)
    elif ext == ".json":
        names = _from_json(path, column)
    elif ext == ".txt":
        names = _from_txt(path)
    else:
        raise ValueError(f"Formato no soportado: {ext}")
    return Counter(n for n in names if n)

def load_traffic_log(path, join_lines=True):
    """Lee el registro de tráfico como UNA sola cadena (quita espacios y saltos de línea)."""
    with open(path, encoding="utf-8") as f:
        if join_lines:
            return "".join(f.read().split())
        return f.read()

# ---------- Módulo 2: grafo de la ciudad (nodos.csv + calles.csv) ----------
def parse_id(x):
    x = str(x).strip()
    try:
        return int(x)
    except ValueError:
        return x


def _col(fields, *names, required=True):
    low = {f.strip().lower(): f for f in (fields or [])}
    for n in names:
        if n in low:
            return low[n]
    if required:
        raise ValueError(f"Falta la columna '{names[0]}'. Columnas: {list(fields or [])}")
    return None


def load_nodes(path):
    """nodos.csv (ID,Latitud,Longitud,Nombre) -> {id: {'lat','lon','nombre'}}"""
    nodes = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        c_id = _col(r.fieldnames, "id")
        c_lat = _col(r.fieldnames, "latitud", "lat")
        c_lon = _col(r.fieldnames, "longitud", "lon", "lng")
        c_nom = _col(r.fieldnames, "nombre", "name", required=False)
        for row in r:
            nodes[parse_id(row[c_id])] = {
                "lat": float(row[c_lat]),
                "lon": float(row[c_lon]),
                "nombre": (row.get(c_nom) or "").strip() if c_nom else "",
            }
    return nodes


def load_edges(path):
    """calles.csv (Origen_ID,Destino_ID,Distancia_Metros,Es_Un_Sentido) -> genera (u, v, peso, un_sentido)"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        c_u = _col(r.fieldnames, "origen_id", "origen")
        c_v = _col(r.fieldnames, "destino_id", "destino")
        c_w = _col(r.fieldnames, "distancia_metros", "distancia", "peso")
        c_s = _col(r.fieldnames, "es_un_sentido", "sentido", required=False)
        for row in r:
            one_way = bool(c_s) and str(row[c_s]).strip().lower() in ("true", "1", "si", "sí", "yes", "verdadero")
            yield parse_id(row[c_u]), parse_id(row[c_v]), float(row[c_w]), one_way
