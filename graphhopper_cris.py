import requests
import urllib.parse

# --- Configuración base de las APIs ---
GEOCODE_URL = "https://graphhopper.com/api/1/geocode?"
ROUTE_URL   = "https://graphhopper.com/api/1/route?"
API_KEY     = "d771c644-aaab-4a94-b127-58c97c40e92d"

# --- Utilidades de mapeo vehículo ---
VEHICULOS_API = {"car", "bike", "foot"}
MAPA_VEHICULO_ES = {
    "auto": "car", "coche": "car", "carro": "car", "vehiculo": "car", "vehículo": "car", "car": "car",
    "bicicleta": "bike", "bici": "bike", "bike": "bike",
    "a pie": "foot", "pie": "foot", "caminar": "foot", "foot": "foot"
}
ETIQUETAS_ES = {"car": "auto", "bike": "bicicleta", "foot": "a pie"}

def geocoding(location: str, key: str):
    """Devuelve valores y muestra la URL consultada.
       Se repite la solicitud si la ubicación está vacía. Mensajes en español."""
    while location == "":
        location = input("Ingresar la ubicación denuevo: ").strip()

    url = GEOCODE_URL + urllib.parse.urlencode({"q": location, "limit": "1", "key": key})
    reply = requests.get(url)
    data = reply.json()
    status = reply.status_code

    if status == 200 and len(data.get("hits", [])) != 0:
        hit = data["hits"][0]
        lat = hit["point"]["lat"]
        lng = hit["point"]["lng"]
        name = hit.get("name", location)
        value = hit.get("osm_value", "")
        country = hit.get("country", "")
        state = hit.get("state", "")
        if len(state) != 0 and len(country) != 0:
            new_loc = f"{name}, {state}, {country}"
        elif len(country) != 0:
            new_loc = f"{name}, {country}"
        else:
            new_loc = name
        print(f"URL de API de Geocodificación para {new_loc} (Tipo: {value})\n{url}")
        return status, lat, lng, new_loc
    else:
        # Error o sin resultados
        lat = "null"
        lng = "null"
        new_loc = location
        if status != 200:
            # Message de error 
            msg = data.get("message: ", "Se produjo un error en la solicitud de geocodificación")
            print(f"Estado API de Geocodificación: {status}\nMensaje de error: {msg}")
        else:
            print("No se encontraron resultados para la ubicación")
        return status, lat, lng, new_loc

def formatea_duracion_ms(ms: int):
    """Convierte milisegundos a hh:mm:ss con ceros a la izquierda."""
    seg = int((ms / 1000) % 60)
    minu = int((ms / 1000) / 60 % 60)
    hora = int((ms / 1000) / 60 / 60)
    return f"{hora:02d}:{minu:02d}:{seg:02d}"

def normaliza_vehiculo(entrada: str) -> str:
    """Convierte una entrada en español al perfil Graphhopper."""
    e = entrada.strip().lower()
    if e in {"s", "salir"}:
        return "SALIR"
    if e in MAPA_VEHICULO_ES:
        return MAPA_VEHICULO_ES[e]
    # Si ya se escribió un perfil API, se respeta
    if e in VEHICULOS_API:
        return e
    # Por defecto usara auto
    print("No se ingresó un perfil de vehículo válido. Se utilizará el perfil 'auto'")
    return "car"

def pide_ubicacion(mensaje: str):
    """Pide una ubicación y permite salir con 's' o 'salir'."""
    valor = input(mensaje).strip()
    if valor.lower() in {"s", "salir"}:
        return "SALIR"
    return valor

# ------------------- Programa principal -------------------
while True:
    print("\n+++++++++++++++++++++++++++++++++++++++++++++")
    print("Perfiles de vehículo disponibles en Graphhopper:")
    print("+++++++++++++++++++++++++++++++++++++++++++++")
    print("auto (car), bicicleta (bike), a pie (foot)")
    print("+++++++++++++++++++++++++++++++++++++++++++++")
    veh_in = input("Ingrese un perfil de vehículo de la lista (o 's'/'salir' para terminar): ").strip()
    veh = normaliza_vehiculo(veh_in)
    if veh == "SALIR":
        break

    loc1 = pide_ubicacion("Ubicación de origen (o 's'/'salir' para terminar): ")
    if loc1 == "SALIR":
        break
    orig = geocoding(loc1, API_KEY)

    loc2 = pide_ubicacion("Ubicación de destino (o 's'/'salir' para terminar): ")
    if loc2 == "SALIR":
        break
    dest = geocoding(loc2, API_KEY)

    print("=================================================")
    if orig[0] == 200 and dest[0] == 200 and orig[1] != "null" and dest[1] != "null":
        # Construcción de URL de routing (locale=es para instrucciones en español)
        op = "&point=" + str(orig[1]) + "%2C" + str(orig[2])
        dp = "&point=" + str(dest[1]) + "%2C" + str(dest[2])
        params = {"key": API_KEY, "vehicle": veh, "locale": "es"}  # <-- clave para narrativa en español
        paths_url = ROUTE_URL + urllib.parse.urlencode(params) + op + dp

        paths_resp = requests.get(paths_url)
        paths_status = paths_resp.status_code
        paths_data = paths_resp.json()

        print(f"Estado de la API de Routing: {paths_status}\nURL de la API de Routing:\n{paths_url}")
        print("=================================================")
        print(f"Indicaciones desde {orig[3]} hasta {dest[3]} en {ETIQUETAS_ES.get(veh, veh)}")
        print("=================================================")

        if paths_status == 200:
            distancia_m = paths_data["paths"][0]["distance"]
            tiempo_ms = paths_data["paths"][0]["time"]

            millas = distancia_m / 1000 / 1.61
            km = distancia_m / 1000
            print(f"Distancia recorrida: {millas:.2f} millas / {km:.2f} km")
            print(f"Duración del viaje: {formatea_duracion_ms(tiempo_ms)}")
            print("=================================================")

            # Narrativa paso a paso
            instrucciones = paths_data["paths"][0].get("instructions", [])
            for inst in instrucciones:
                texto = inst.get("text", "")
                dist = inst.get("distance", 0.0)
                print(f"{texto} ( {dist/1000:.2f} km / {dist/1000/1.61:.2f} millas )")
            print("=================================================")
        else:
            # Error de routing: muestra mensaje de la API si existe
            msg = paths_data.get("message", "No se pudo calcular una ruta entre las ubicaciones indicadas.")
            print(f"Mensaje de error: {msg}")
            print("*************************************************")
    else:
        print("No fue posible obtener coordenadas válidas para origen y/o destino. Intenta nuevamente.")