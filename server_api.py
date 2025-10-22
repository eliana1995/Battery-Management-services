import requests

BASE_URL = "http://127.0.0.1:5055"

def safe_json(response):
    if response.status_code == 200:
        try: return response.json()
        except: return {"warning": "Invalid JSON", "raw": response.text}
    return {"error": f"HTTP {response.status_code}", "raw": response.text}

def get_price_per_hour(): return safe_json(requests.get(f"{BASE_URL}/priceperhour"))
def get_baseload(): return safe_json(requests.get(f"{BASE_URL}/baseload"))
def get_battery_percent(): return safe_json(requests.get(f"{BASE_URL}/charge"))
def get_info(): return safe_json(requests.get(f"{BASE_URL}/info"))
def start_charging(): return safe_json(requests.post(f"{BASE_URL}/charge", json={"charging": "on"}))
def stop_charging(): return safe_json(requests.post(f"{BASE_URL}/charge", json={"charging": "off"}))
def discharge_battery(): return safe_json(requests.post(f"{BASE_URL}/discharge", json={"discharging": "on"}))
