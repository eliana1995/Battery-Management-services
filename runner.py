import time
import csv
from datetime import datetime
from server_api import get_price_per_hour, get_baseload, get_info, start_charging, stop_charging

# --- Inställningar ---
SECONDS_PER_HOUR = 0.2  # Snabb simulering: 0.2 sekunder = 1 timme
MAX_HOURS = 24
BATTERY_CAPACITY_KWH = 46.3
CHARGER_KW = 7.4
BASELOAD_START_THRESH = 10.8
BASELOAD_STOP_THRESH = 11.0
T_WARNING = 40.0
T_MAX = 45.0

#jag skriva simulation_log.txt "Hour 1 — charging started"
LOG_FILE = "simulation_log.txt"
#jag spara mätvärden per timme, t.ex. hour,battery percent,temp
CSV_FILE = "battery_log.csv"

# --- Hjälpfunktioner ---
def log(msg):
    print(msg)
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")

def init_csv():
    with open(CSV_FILE, "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Hour", "Load (kW)", "Price (öre)", "Battery (%)", "Charging", "Temp (°C)"])

def append_csv(hour, load, price, battery_percent, charging, temp):
    with open(CSV_FILE, "a", newline='') as f:
        writer = csv.writer(f)
        writer.writerow([hour, f"{load:.2f}", f"{price:.2f}", f"{battery_percent:.2f}", charging, f"{temp:.2f}"])

def get_temp_status(temp):
    if temp >= T_MAX: return "CRITICAL"
    elif temp >= T_WARNING: return "WARNING"
    return "NORMAL"

# --- Huvudprogram ---
def main():
    mode = input("Select mode (load/price): ").strip().lower()
    if mode not in ["load","price"]: mode="load"

    prices = get_price_per_hour()
    loads = get_baseload()
    cheapest_hours = sorted(range(MAX_HOURS), key=lambda h: prices[h])[:8] if mode=="price" else []

    init_csv()

    charging = False
    battery_percent = 20.0
    current_temp = 25.0

    for hour in range(MAX_HOURS):
        info = get_info()
        base_load = loads[hour]
        price = prices[hour]

        # --- Avgör om jag ska starta eller stoppa laddning ---
        should_charge = False
        if battery_percent < 80 and get_temp_status(current_temp) == "NORMAL":
            if mode == "load" and base_load + CHARGER_KW <= BASELOAD_START_THRESH:
                should_charge = True
            elif mode == "price" and hour in cheapest_hours and base_load + CHARGER_KW <= BASELOAD_START_THRESH:
                should_charge = True

        if should_charge and not charging:
            start_charging()
            charging = True
            log(f"Hour {hour}: Charging started")
        elif (not should_charge or base_load + CHARGER_KW > BASELOAD_STOP_THRESH) and charging:
            stop_charging()
            charging = False
            log(f"Hour {hour}: Charging stopped")

        # --- Uppdatera batteri ---
        if charging:
            battery_percent += (CHARGER_KW / BATTERY_CAPACITY_KWH * 100)
            if battery_percent > 100: battery_percent = 100

        current_temp += 0.1 * (CHARGER_KW if charging else 0)

        append_csv(hour, base_load, price, battery_percent, charging, current_temp)
        log(f"Hour {hour}: Load={base_load:.2f} kW, Price={price:.2f} öre, Battery={battery_percent:.2f}%, Charging={charging}, Temp={current_temp:.2f}°C ({get_temp_status(current_temp)})")

        time.sleep(SECONDS_PER_HOUR)

    log("Simulation completed.")
    #"kriver i loggfil att simuleringen är klar"

if __name__ == "__main__":
    main()
