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