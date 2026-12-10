import requests

def obtener_tasa(moneda_destino):
    # CLP como base
    url = f"https://open.er-api.com/v6/latest/CLP"
    response = requests.get(url)
    data = response.json()
    return data['rates'].get(moneda_destino, 1)