"""
cloud.py — WinCC/SCADA → Firebase uploader
MINIMAL CHANGES APPLIED:
• Column name mapping fixed
• PLC folder path support added
• RecipeID read aligned with VB log
"""

import os
import time
import csv
import random
import firebase_admin
from firebase_admin import credentials, db


# =========================================
# 1. USER CONFIGURATION
# =========================================

MODE = "CSV"

DATABASE_URL = "https://scada-plc-default-rtdb.asia-southeast1.firebasedatabase.app/"

KEY_PATH = r"C:\Users\Admin\Desktop\Compax Backup\COMPAX MC BACKUP\Project1\scada-plc-firebase-adminsdk-fbsvc-c3a91c9b0d.json"

CSV_FOLDER = r"C:\Users\Admin\Desktop\Compax Backup\COMPAX MC BACKUP\Project1"

CSV_PREFIX = "Production_Log_"
CSV_EXT = ".csv"

POLL_SECONDS = 5  # Reduced to check multiple PLCs faster

# List of PLCs to monitor
PLCS = ["PLC1", "PLC2", "PLC3", "PLC4"]

FIREBASE_NODE = "Production"


# =========================================
# 2. FIREBASE INITIALIZATION
# =========================================

def init_firebase():
    try:
        firebase_admin.get_app()
    except ValueError:
        cred = credentials.Certificate(KEY_PATH)
        firebase_admin.initialize_app(cred, {
            "databaseURL": DATABASE_URL
        })


# =========================================
# 3. UTILITIES
# =========================================

def get_csv_path(plc_id):
    d = time.strftime("%Y_%m_%d")
    return os.path.join(
        CSV_FOLDER,
        plc_id,
        f"{CSV_PREFIX}{plc_id}_{d}{CSV_EXT}"
    )

def get_cursor_file(plc_id):
    return os.path.join(CSV_FOLDER, plc_id, "_last_pos.txt")

def get_recipe_file(plc_id):
    return os.path.join(CSV_FOLDER, plc_id, "_last_recipe.txt")


def read_cursor(plc_id):
    path = get_cursor_file(plc_id)
    if os.path.exists(path):
        with open(path, "r") as f:
            try: return int(f.read().strip())
            except: return 0
    return 0

def write_cursor(plc_id, pos):
    path = get_cursor_file(plc_id)
    with open(path, "w") as f:
        f.write(str(pos))

def read_previous_recipe(plc_id):
    path = get_recipe_file(plc_id)
    if os.path.exists(path):
        with open(path, "r") as f:
            return f.read().strip()
    return None

def write_previous_recipe(plc_id, recipe):
    path = get_recipe_file(plc_id)
    with open(path, "w") as f:
        f.write(str(recipe))


# =========================================
# 4. ROW PARSER
# =========================================

def parse_row(row, plc_id):

    def clean_float(val):
        try: return float(val)
        except: return 0.0

    # VB Log uses 'PLC Name', 'Part Count', 'RecipeID', 'Cycle Time', 'Energy', 'Material', 'Temperature', 'Pressure', 'Date', 'Time'
    
    extracted_plc = row.get("PLC Name", plc_id)
    part_count = clean_float(row.get("Part Count"))
    cycle_time = clean_float(row.get("Cycle Time"))
    recipe_id = str(row.get("RecipeID", 0))

    # --- ADVANCED STATUS ANALYSIS ---
    reason = "Running"
    previous_recipe = read_previous_recipe(plc_id)

    if part_count == 0:
        # 1. TOOLING CHANGE: Recipe changed but no parts produced
        if previous_recipe and previous_recipe != recipe_id:
            reason = "Tooling Change"
        
        # 2. IDLE / POWER OFF: No parts and no movement (Cycle Time is 0)
        elif cycle_time == 0:
            reason = "Idle / Power Off"
            
        # 3. BREAKDOWN: Machine is on (Cycle Time exists) but not producing parts
        elif previous_recipe == recipe_id:
            reason = "Breakdown"
            
        # 4. MAINTENANCE: First reading or unknown state
        else:
            reason = "Maintenance / Setup"
    
    # Update recipe memory for next run
    write_previous_recipe(plc_id, recipe_id)

    return {
        "Date": row.get("Date"),
        "Time": row.get("Time"),
        "PLC_ID": extracted_plc,
        "PartCount": part_count,
        "CycleTime": cycle_time,
        "Temperature": clean_float(row.get("Temperature")),
        "Pressure": clean_float(row.get("Pressure")),
        "Energy_kWh": clean_float(row.get("Energy")),
        "Material_kg": clean_float(row.get("Material")),
        "Timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "RecipeID": recipe_id,
        "Status": reason
    }


# =========================================
# 5. MAIN LOOP
# =========================================

def main():
    init_firebase()
    ref = db.reference(FIREBASE_NODE)

    print("--- SCADA MULTI-PLC UPLOADER ---")
    print(f"Monitoring PLCs: {', '.join(PLCS)}")
    
    permission = input("Type START to begin: ")
    if permission.strip().upper() != "START":
        return

    while True:
        for plc in PLCS:
            csv_path = get_csv_path(plc)

            if not os.path.exists(csv_path):
                # Check for root level file as fallback if PLC folder is missing
                alt_path = os.path.join(CSV_FOLDER, f"{CSV_PREFIX}{plc}_{time.strftime('%Y_%m_%d')}{CSV_EXT}")
                if os.path.exists(alt_path):
                    csv_path = alt_path
                else:
                    continue

            last_pos = read_cursor(plc)
            file_size = os.path.getsize(csv_path)

            if file_size < last_pos:
                last_pos = 0

            try:
                with open(csv_path, "r", encoding="utf-8") as f:
                    # Read header
                    header_line = f.readline().strip()
                    if not header_line: continue
                    
                    fieldnames = [h.strip() for h in header_line.split(",")]

                    # Seek to last processed position
                    f.seek(last_pos if last_pos > 0 else 0)
                    if last_pos == 0:
                        f.readline() # Skip header if starting from 0

                    reader = csv.DictReader(f, fieldnames=fieldnames)
                    rows_processed = 0
                    
                    for row in reader:
                        if not any(row.values()): continue
                        
                        payload = parse_row(row, plc)
                        if payload:
                            ref.push(payload)
                            rows_processed += 1

                    current_pos = f.tell()
                    write_cursor(plc, current_pos)
                    
                    if rows_processed > 0:
                        print(f"[{plc}] Uploaded {rows_processed} new records.")

            except Exception as e:
                print(f"[{plc}] Error: {e}")

        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
