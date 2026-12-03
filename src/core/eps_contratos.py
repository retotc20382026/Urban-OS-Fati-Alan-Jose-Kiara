import importlib
import json
import os
import time


# Contrato oficial de los 4 modulos seleccionados y sus funciones esperadas
CONTRATOS_MODULOS = {
    "modulo_1": {
        "nombre": "Analisis de Trafico y Busqueda (Cadenas)",
        "modulo_python": "src.modules.m1_strings",
        "responsable": "Lead Algorithm Engineer (Core 2)",
        "funciones": ["construir_trie", "autocompletar_trie", "buscar_patron_kmp"],
    },
    "modulo_2": {
        "nombre": "Ruteo de Emergencias (Caminos Minimos)",
        "modulo_python": "src.modules.m2_routing",
        "responsable": "Lead Algorithm Engineer (Core 1)",
        "funciones": ["construir_grafo", "dijkstra", "ruteo_dag"],
    },
    "modulo_3": {
        "nombre": "Infraestructura y Evacuacion (Arboles y Flujo)",
        "modulo_python": "src.modules.modulo3_infra",
        "responsable": "Lead Algorithm Engineer (Core 1)",
        "funciones": ["kruskal_mst", "flujo_maximo"],
    },
    "modulo_4": {
        "nombre": "Logistica Operativa (DP y Poda)",
        "modulo_python": "src.modules.modulo4_logistica",
        "responsable": "Lead Algorithm Engineer (Core 2)",
        "funciones": ["mochila_dp", "tsp_branch_and_bound"],
    },
}

CONTRATO_INGESTA = {
    "modulo_python": "src.core.data_loader",
    "responsable": "Data & QA Engineer",
    "funciones": ["cargar_dataset_urbano"],
}


def verificar_estado_integracion():
    """Revisa que modulos e ingesta ya fueron integrados via PR y cuales siguen pendientes."""
    estado = {"ingesta": {}, "modulos": {}}

    try:
        mod_ing = importlib.import_module(CONTRATO_INGESTA["modulo_python"])
        faltantes = [fn for fn in CONTRATO_INGESTA["funciones"] if not hasattr(mod_ing, fn)]
        estado["ingesta"] = {
            "disponible": len(faltantes) == 0,
            "responsable": CONTRATO_INGESTA["responsable"],
            "faltantes": faltantes,
        }
    except ImportError:
        estado["ingesta"] = {
            "disponible": False,
            "responsable": CONTRATO_INGESTA["responsable"],
            "faltantes": CONTRATO_INGESTA["funciones"],
        }

    for clave, spec in CONTRATOS_MODULOS.items():
        try:
            mod = importlib.import_module(spec["modulo_python"])
            faltantes = [fn for fn in spec["funciones"] if not hasattr(mod, fn)]
            estado["modulos"][clave] = {
                "nombre": spec["nombre"],
                "disponible": len(faltantes) == 0,
                "responsable": spec["responsable"],
                "faltantes": faltantes,
            }
        except ImportError:
            estado["modulos"][clave] = {
                "nombre": spec["nombre"],
                "disponible": False,
                "responsable": spec["responsable"],
                "faltantes": spec["funciones"],
            }

    return estado


def leer_entrada_json_eps(ruta_json):
    """Lectura minima de validacion JSON segun el esquema EPS."""
    if not os.path.exists(ruta_json):
        raise FileNotFoundError(f"No existe el archivo de entrada: {ruta_json}")
    with open(ruta_json, mode="r", encoding="utf-8") as f:
        data = json.load(f)

    claves_esperadas = ["nodos", "calles", "suministros"]
    faltantes = [k for k in claves_esperadas if k not in data]
    if faltantes:
        raise ValueError(f"El JSON no cumple el esquema EPS; faltan claves: {faltantes}")
    return data


def ejecutar_con_medicion(fn, *args, **kwargs):
    """Wrapper EPS para medir tiempo de ejecucion (ms) en la capa de Proceso."""
    t0 = time.perf_counter()
    salida = fn(*args, **kwargs)
    tiempo_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return salida, tiempo_ms


def construir_paquete_salida(modulo, algoritmo, entrada_resumen, resultado, tiempo_ms):
    """Formato estandarizado de Salida (S) de la arquitectura EPS."""
    return {
        "modulo": modulo,
        "algoritmo": algoritmo,
        "entrada": entrada_resumen,
        "tiempo_ms": tiempo_ms,
        "resultado": resultado,
    }


def exportar_salida_json(ruta_salida, payload):
    """Guarda el paquete de salida EPS en disco."""
    carpeta = os.path.dirname(ruta_salida)
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)
    with open(ruta_salida, mode="w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
