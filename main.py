import argparse
import importlib

from src.core.eps_contratos import (
    CONTRATOS_MODULOS,
    construir_paquete_salida,
    ejecutar_con_medicion,
    exportar_salida_json,
    leer_entrada_json_eps,
    verificar_estado_integracion,
)


def _cargar_datos_entrada(ruta_dataset):
    """Usa el cargador de Data & QA si ya esta integrado; si no, lee el JSON EPS basico."""
    try:
        mod_ing = importlib.import_module("src.core.data_loader")
        if hasattr(mod_ing, "cargar_dataset_urbano"):
            return mod_ing.cargar_dataset_urbano(ruta_dataset)
    except ImportError:
        pass
    return leer_entrada_json_eps(ruta_dataset)


def _obtener_modulo(clave):
    spec = CONTRATOS_MODULOS[clave]
    try:
        return importlib.import_module(spec["modulo_python"]), None
    except ImportError:
        return None, f"Modulo pendiente de integracion via PR ({spec['responsable']})"


def ejecutar_flujo_modulo(clave, datos):
    """Orquesta Entrada -> Proceso -> Salida para uno de los 4 modulos definidos."""
    mod, err = _obtener_modulo(clave)
    if err:
        return construir_paquete_salida(
            clave,
            "pendiente",
            {"dataset_nodos": len(datos.get("nodos", []))},
            {"estado": "PENDIENTE_PR", "detalle": err},
            0.0,
        )

    if clave == "modulo_1":
        catalogo = datos.get("catalogo_calles", [])
        trie = mod.construir_trie(catalogo)
        res_trie, t_trie = ejecutar_con_medicion(mod.autocompletar_trie, trie, "Zar", 5)
        log_txt = datos.get("traffic_log_sample", "")
        patron = datos.get("patron_anomalo", "RRVAR")
        res_kmp, t_kmp = ejecutar_con_medicion(mod.buscar_patron_kmp, log_txt, patron)
        return construir_paquete_salida(
            "modulo_1",
            "Trie + KMP",
            {"catalogo": len(catalogo), "log_len": len(log_txt)},
            {"autocompletado": res_trie, "kmp": res_kmp},
            round(t_trie + t_kmp, 3),
        )
    
    if clave == "modulo_2":
            nodos = datos.get("nodos", [])
            calles = datos.get("calles", [])
            ori = nodos[0]["id"] if nodos else 1
            dst = nodos[-1]["id"] if nodos else 1
    
            if isinstance(nodos, list):
                nodos_dict = {
                    n["id"]: {k: v for k, v in n.items() if k != "id"}
                    for n in nodos
                    if isinstance(n, dict) and "id" in n
                }
            else:
                nodos_dict = nodos or {}
    
            calles_normalizadas = []
            for c in calles:
                if isinstance(c, dict):
                    u = c.get("origen", c.get("origen_id", c.get("u")))
                    v = c.get("destino", c.get("destino_id", c.get("v")))
                    w = float(c.get("peso", c.get("distancia", c.get("distancia_metros", 0))))
                    un_sentido = c.get("es_un_sentido", c.get("sentido", c.get("one_way", False)))
                    if isinstance(un_sentido, str):
                        un_sentido = un_sentido.strip().lower() in ("true", "1", "si", "sí", "yes", "verdadero")
                    calles_normalizadas.append((u, v, w, bool(un_sentido)))
                elif isinstance(c, (list, tuple)) and len(c) >= 3:
                    u, v, w = c[0], c[1], float(c[2])
                    resto = c[3] if len(c) > 3 else False
                    if isinstance(resto, str):
                        resto = resto.strip().lower() in ("true", "1", "si", "sí", "yes", "verdadero")
                    calles_normalizadas.append((u, v, w, bool(resto)))
    
            grafo, t_grafo = ejecutar_con_medicion(mod.construir_grafo, calles_normalizadas, nodos_dict)
            res_dij, t_dij = ejecutar_con_medicion(mod.dijkstra, grafo, ori, dst)
            obras = datos.get("obras", {})
            dependencias = datos.get("dependencias", [])
            res_dag, t_dag = ejecutar_con_medicion(mod.ruteo_dag, obras, dependencias)
            return construir_paquete_salida(
                "modulo_2",
                "Dijkstra + DAG",
                {"origen": ori, "destino": dst, "nodos": len(nodos_dict), "calles": len(calles_normalizadas)},
                {"dijkstra": res_dij, "dag": res_dag},
                round(t_grafo + t_dij + t_dag, 3),
            )

    if clave == "modulo_3":
        nodos = datos.get("nodos", [])
        calles = datos.get("calles", [])
        ori = nodos[0]["id"] if nodos else 1
        dst = nodos[-1]["id"] if nodos else 1
        res_mst, t_mst = ejecutar_con_medicion(mod.kruskal_mst, nodos, calles)
        res_flow, t_flow = ejecutar_con_medicion(mod.flujo_maximo, nodos, calles, ori, dst)
        return construir_paquete_salida(
            "modulo_3",
            "Kruskal + Flujo Maximo",
            {"nodos": len(nodos), "aristas": len(calles)},
            {"mst": res_mst, "flujo_maximo": res_flow},
            round(t_mst + t_flow, 3),
        )

    if clave == "modulo_4":
        suministros = datos.get("suministros", [])
        capacidad = datos.get("capacidad_camion", 30)
        nodos_tsp = datos.get("nodos_tsp", [])
        res_knap, t_knap = ejecutar_con_medicion(mod.mochila_dp, suministros, capacidad)
        res_tsp, t_tsp = ejecutar_con_medicion(mod.tsp_branch_and_bound, datos.get("nodos", []), nodos_tsp)
        return construir_paquete_salida(
            "modulo_4",
            "Mochila 0/1 + TSP Branch & Bound",
            {"suministros": len(suministros), "nodos_tsp": len(nodos_tsp)},
            {"mochila": res_knap, "tsp": res_tsp},
            round(t_knap + t_tsp, 3),
        )

    raise ValueError(f"Modulo desconocido: {clave}")


def ejecutar_orquestacion_batch(ruta_dataset, ruta_salida="output/urban_os_eps_report.json"):
    """Flujo unificado EPS sobre los 4 modulos."""
    datos = _cargar_datos_entrada(ruta_dataset)
    reporte = {
        "dataset": ruta_dataset,
        "estado_integracion": verificar_estado_integracion(),
        "resultados": {},
    }
    for clave in ["modulo_1", "modulo_2", "modulo_3", "modulo_4"]:
        reporte["resultados"][clave] = ejecutar_flujo_modulo(clave, datos)

    exportar_salida_json(ruta_salida, reporte)
    return reporte


def mostrar_estado_integracion():
    estado = verificar_estado_integracion()
    print("\n=== ESTADO DE INTEGRACION (PRs) ===")
    ing = estado["ingesta"]
    marca_ing = "OK" if ing["disponible"] else "PENDIENTE"
    print(f"[Ingesta Data & QA] {marca_ing} | Faltantes: {ing['faltantes']}")
    for clave, info in estado["modulos"].items():
        marca = "OK" if info["disponible"] else "PENDIENTE"
        print(f"[{clave}] {info['nombre']} -> {marca} ({info['responsable']})")


def menu_cli(ruta_dataset):
    datos = _cargar_datos_entrada(ruta_dataset)
    while True:
        print("\n=== URBAN OS - ORQUESTADOR CLI (EPS) ===")
        print(f"Entrada activa: {ruta_dataset}")
        print("1. Ejecutar Modulo 1 (Cadenas)")
        print("2. Ejecutar Modulo 2 (Ruteo de Emergencias)")
        print("3. Ejecutar Modulo 3 (Infraestructura y Evacuacion)")
        print("4. Ejecutar Modulo 4 (Logistica Operativa)")
        print("5. Ejecutar flujo completo EPS y exportar a output/")
        print("6. Ver estado de integracion de ramas / PRs")
        print("7. Cambiar archivo de entrada")
        print("0. Salir")

        opcion = input("Selecciona una opcion: ").strip()
        if opcion == "0":
            break
        elif opcion in ("1", "2", "3", "4"):
            clave = f"modulo_{opcion}"
            res = ejecutar_flujo_modulo(clave, datos)
            exportar_salida_json(f"output/{clave}.json", res)
            print(res)
        elif opcion == "5":
            rep = ejecutar_orquestacion_batch(ruta_dataset)
            print("Flujo EPS exportado a output/urban_os_eps_report.json")
            for k, v in rep["resultados"].items():
                print(f"- {k}: {v['algoritmo']} ({v['tiempo_ms']} ms)")
        elif opcion == "6":
            mostrar_estado_integracion()
        elif opcion == "7":
            nueva = input("Ruta al nuevo dataset (.json/.csv): ").strip()
            if nueva:
                ruta_dataset = nueva
                datos = _cargar_datos_entrada(ruta_dataset)
        else:
            print("Opcion no valida.")


def main():
    parser = argparse.ArgumentParser(description="Urban OS - Orquestador de Arquitectura EPS")
    parser.add_argument("--dataset", default="data/sample_data.json", help="Ruta al dataset de entrada")
    parser.add_argument("--status", action="store_true", help="Muestra el estado de integracion de los 4 modulos")
    parser.add_argument("--batch", action="store_true", help="Ejecuta el flujo completo EPS y exporta JSON")
    args = parser.parse_args()

    if args.status:
        mostrar_estado_integracion()
    elif args.batch:
        rep = ejecutar_orquestacion_batch(args.dataset)
        print("Orquestacion EPS completada -> output/urban_os_eps_report.json")
        for k, v in rep["resultados"].items():
            print(f"  {k}: {v['algoritmo']} ({v['tiempo_ms']} ms)")
    else:
        menu_cli(args.dataset)


if __name__ == "__main__":
    main()
