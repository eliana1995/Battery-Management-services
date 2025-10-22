import json
import time
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS

#jag använder Flask för att skapa ett
# API (en webserver) och hreads (tråd) för att simulera tiden i bakgrunden.

# --- Constants ---
energy_price = [85.28, 70.86, 68.01, 67.95, 68.01, 85.04, 87.86, 100.26,
                118.45, 116.61, 105.93, 91.95, 90.51, 90.34, 90.80,
                88.85, 90.39, 99.03, 87.11, 82.9, 80.45, 76.48, 32.00, 34.29]

max_power_residential_building = 11  # kW
base_load_residential_percent = [0.08, 0.07, 0.20, 0.18, 0.25, 0.35, 0.41, 0.34,
                                 0.35, 0.40, 0.43, 0.56, 0.42, 0.34, 0.32, 0.33,
                                 0.53, 1.00, 0.81, 0.55, 0.39, 0.24, 0.17, 0.09]
base_load_residential_kwh = [round(value * max_power_residential_building, 2) for value in base_load_residential_percent]

# --- Battery Parameters ---
ev_batt_max_capacity = 46.3  # kWh
charging_power = 7.4  # kW
#sätter jag startläge för batteriet innan simuleringen börjar.
# --- Simulation Variables ---
ev_batt_capacity_kWh = 20.0 / 100 * ev_batt_max_capacity  # start at 20%
ev_batt_capacity_percent = 20.0
ev_temperature = 25.0 # Starttemp
ev_soh = 100.0  # Batterihälsa
ev_battery_charge_start_stopp = False  # Inte laddar i början
base_current_load = base_load_residential_kwh[0]

# Time handling
sim_hour = 0
sim_min = 0
seconds_per_hour = 4

# Lock for thread safety
global_lock = threading.Lock()

app = Flask(__name__)
CORS(app)

def main_prg():
    global sim_hour, sim_min
    global ev_batt_capacity_kWh, ev_batt_capacity_percent
    global base_current_load, ev_temperature, ev_soh
    global ev_battery_charge_start_stopp

    while True:
        base_current_load = base_load_residential_kwh[sim_hour]
        for i in range(seconds_per_hour):
            if ev_battery_charge_start_stopp:
                if ev_batt_capacity_percent < 110.0:
                    ev_batt_capacity_kWh += charging_power / seconds_per_hour
                    ev_batt_capacity_KWh = round(ev_batt_capacity_KWh, 2)
                    ev_batt_capacity_percent = round(ev_batt_capacity_KWh / ev_batt_max_capacity * 100, 2)
                    base_current_load = round(base_current_load + charging_power / seconds_per_hour, 2)
                    ev_temperature += 0.2
                    if ev_temperature > 50: ev_temperature = 50
                    if ev_soh > 85: ev_soh = round(ev_soh - 0.01, 2)
            else:
                if ev_temperature > 25: ev_temperature -= 0.1
            sim_min = int(round((60 / seconds_per_hour * i) % 60, 0))
            time.sleep(1)
        sim_hour = (sim_hour + 1) % 24
        sim_min = 0

@app.route('/')
def home():
    return jsonify(ev_batt_capacity_kWh)

@app.route('/info', methods=['GET'])
def station_info():
    return jsonify({
        "sim_time_hour": sim_hour,
        "sim_time_min": sim_min,
        "base_current_load": base_current_load,
        "battery_capacity_kWh": ev_batt_capacity_kWh,
        "battery_capacity_percent": ev_batt_capacity_percent,
        "ev_battery_charge_start_stopp": ev_battery_charge_start_stopp,
        "temperature_celsius": ev_temperature,
        "state_of_health": ev_soh,
        "alarm": get_alarm_status()
    })

def get_alarm_status():
    if ev_temperature >= 45.0: return " WARNING: High Temperature"
    if ev_soh < 90.0: return " ALERT: Battery SOH Degrading"
    return " All Normal"

@app.route('/baseload', methods=['GET'])
def base_load_info():
    return jsonify(base_load_residential_kwh)

@app.route('/priceperhour', methods=['GET'])
def price_per_hour_info():
    return jsonify(energy_price)

@app.route('/charge', methods=['POST', 'GET'])
def charge_battery():
    global ev_battery_charge_start_stopp
    if request.method == 'POST':
        json_input = request.json
        cmd = json_input.get("charging", "off")
        with global_lock:
            ev_battery_charge_start_stopp = cmd == "on"
            return jsonify({"charging": "on" if cmd == "on" else "off"})
    return jsonify(ev_batt_capacity_percent)

@app.route('/discharge', methods=['POST', 'GET'])
def discharge_battery():
    global ev_batt_capacity_kWh, ev_batt_capacity_percent
    global ev_battery_charge_start_stopp, sim_hour, sim_min
    global ev_temperature, ev_soh
    if request.method == 'POST':
        json_input = request.json
        cmd = json_input.get("discharging", "off")
        if cmd == "on":
            ev_battery_charge_start_stopp = False
            sim_hour = 0
            sim_min = 0
            ev_batt_capacity_percent = 20.0
            ev_batt_capacity_kWh = round(0.2 * ev_batt_max_capacity, 2)
            ev_temperature = 25.0
            ev_soh = max(ev_soh, 90.0)
            return jsonify({"discharging": "done"})
    return jsonify({"message": "Send POST with {\"discharging\": \"on\"}"})

if __name__ == '__main__':
    threading.Thread(target=main_prg).start()
    app.run(debug=True, port=5055)
