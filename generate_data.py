"""
generate_data.py
=============================================================================
Step 1: Synthetic Data Generator (Indian DISCOM & Power Grid Context)
-----------------------------------------------------------------------------
Generates realistic 30-day hourly load monitoring data for 5 Indian Distribution Transformers:
- BESCOM (Bangalore), MSEDCL (Pune), BSES (Delhi), TANGEDCO (Chennai), UPPCL (Noida)
- Realistic diurnal curves (morning ramp, afternoon heat peak, night load)
- Three-phase electrical calculations (Voltage, Current, kVA, kW, Power Factor)
- Injected overload & near-capacity events
- Realistic narrative maintenance logs for ChromaDB RAG search
=============================================================================
"""

import math
import random
from datetime import datetime, timedelta
from database import get_db_connection, create_tables


def generate_synthetic_dataset():
    """Generates and populates synthetic Indian power grid data into SQLite."""
    # Ensure fresh schema
    create_tables()
    conn = get_db_connection()
    cursor = conn.cursor()

    # Clear existing data
    cursor.execute("DELETE FROM events;")
    cursor.execute("DELETE FROM hourly_readings;")
    cursor.execute("DELETE FROM maintenance_logs;")
    cursor.execute("DELETE FROM transformers;")

    print("Populating 5 Indian Distribution Transformers (DISCOM Context)...")
    transformers_data = [
        (1, "DT-101 (BESCOM Bangalore)", "Koramangala 66/11kV Substation - Feeder 4", 500.0, "Line-11kV-A", "2020-03-15"),
        (2, "DT-102 (MSEDCL Pune)",     "Hinjawadi IT Park 33/11kV Substation",        750.0, "Line-11kV-B", "2019-07-20"),
        (3, "DT-103 (BSES Delhi)",       "Okhla Industrial Area Phase-III Substation",  1000.0, "Line-33kV-C", "2021-11-05"),
        (4, "DT-104 (TANGEDCO Chennai)", "Guindy Industrial Estate Substation",         500.0, "Line-11kV-A", "2018-05-12"),
        (5, "DT-105 (UPPCL Noida)",      "Sector 62 Institutional Substation",          1250.0, "Line-33kV-D", "2022-01-30"),
    ]

    cursor.executemany("""
    INSERT INTO transformers (transformer_id, name, location, rated_kva, line_id, installed_date)
    VALUES (?, ?, ?, ?, ?, ?);
    """, transformers_data)

    print("Generating 30 days of hourly readings (3,600 total records)...")
    
    # 30 full calendar days ending at end of today
    today = datetime.now().date()
    end_date = datetime.combine(today, datetime.min.time()).replace(hour=23, minute=0, second=0)
    start_date = datetime.combine(today - timedelta(days=29), datetime.min.time())

    # Map of transformer ID to rated capacity
    transformer_map = {t[0]: {"name": t[1], "rated_kva": t[3], "line_id": t[4]} for t in transformers_data}

    # Hourly loop
    current_time = start_date
    readings = []

    # Seed random for repeatable realism
    random.seed(42)

    while current_time <= end_date:
        timestamp_str = current_time.strftime("%Y-%m-%d %H:%M:%S")
        hour = current_time.hour
        day_index = (current_time - start_date).days

        for t_id, t_info in transformer_map.items():
            rated_kva = t_info["rated_kva"]

            # Diurnal curve: lowest at 04:00 (35-45%), peaks at 15:00-19:00 (70-85%)
            diurnal_factor = 0.55 - 0.25 * math.cos(2 * math.pi * (hour - 4) / 24)
            
            # Base load + small random fluctuation (+/- 5%)
            load_factor = diurnal_factor + random.uniform(-0.05, 0.05)

            # Injected deliberate overload and near-capacity scenarios:
            # 1. DT-104 TANGEDCO (500 kVA): Day 12 at 14:00 to 16:00 -> Overload spike (540 kVA = 108%)
            if t_id == 4 and day_index == 12 and 14 <= hour <= 16:
                load_factor = 1.08  # Overload!
            
            # 2. DT-102 MSEDCL (750 kVA): Day 25 at 15:00 to 18:00 -> Near capacity (705 kVA = 94%)
            elif t_id == 2 and day_index == 25 and 15 <= hour <= 18:
                load_factor = 0.94  # Near capacity!

            # 3. DT-103 BSES (1000 kVA): Day 28 at 17:00 -> Overload surge (1080 kVA = 108%)
            elif t_id == 3 and day_index == 28 and hour == 17:
                load_factor = 1.08  # Overload!

            # 4. DT-101 BESCOM (500 kVA): Day 20 at 16:00 -> Near capacity (460 kVA = 92%)
            elif t_id == 1 and day_index == 20 and hour == 16:
                load_factor = 0.92  # Near capacity!

            # Compute electrical parameters
            actual_kva = round(rated_kva * load_factor, 2)
            
            # Power factor typically between 0.88 and 0.98
            power_factor = round(random.uniform(0.89, 0.97), 2)
            
            # Active power: kW = kVA * PF
            kw = round(actual_kva * power_factor, 2)
            
            # Nominal Indian LT 3-phase line voltage: 415V nominal (fluctuates 405V - 425V)
            voltage = round(418.0 - (load_factor * 8.0) + random.uniform(-2.0, 2.0), 1)
            
            # 3-Phase Current: I = (kVA * 1000) / (sqrt(3) * Voltage)
            current_amps = round((actual_kva * 1000.0) / (math.sqrt(3) * voltage), 1)

            readings.append((
                t_id,
                timestamp_str,
                voltage,
                current_amps,
                actual_kva,
                kw,
                power_factor
            ))

        current_time += timedelta(hours=1)

    # Batch insert hourly readings
    cursor.executemany("""
    INSERT INTO hourly_readings (transformer_id, timestamp, voltage, current, kva, kw, power_factor)
    VALUES (?, ?, ?, ?, ?, ?, ?);
    """, readings)

    print(f"Inserted {len(readings)} hourly readings.")

    print("Populating Indian DISCOM maintenance logs for ChromaDB RAG...")
    # Dates relative to the 30-day window
    d12_str = (start_date + timedelta(days=12)).strftime("%Y-%m-%d")
    d20_str = (start_date + timedelta(days=20)).strftime("%Y-%m-%d")
    d25_str = (start_date + timedelta(days=25)).strftime("%Y-%m-%d")
    d28_str = (start_date + timedelta(days=28)).strftime("%Y-%m-%d")
    d5_str  = (start_date + timedelta(days=5)).strftime("%Y-%m-%d")

    maintenance_logs_data = [
        (4, d12_str, f"EMERGENCY TRIP INCIDENT REPORT: Distribution Transformer DT-104 (TANGEDCO Chennai, 500 kVA) tripped automatically at 15:30. Field dispatch confirmed auxiliary cooling fan bearing failure combined with coastal humidity, leading to transformer mineral oil temperature surging to 98 deg C during peak summer industrial demand. Crew replaced fan assembly, replenished mineral insulating oil, and reset the breaker after core temperature normalized to 45 deg C."),
        
        (2, d25_str, f"THERMAL INSPECTION & WARNING: DT-102 (MSEDCL Pune, 750 kVA) flagged a near-capacity threshold alert (operating at 94% rated kVA). Infrared thermography showed hot spot development on the 11kV low-voltage bushing terminals (78 deg C). Crew scheduled contact tightening and torque verification during the next scheduled DISCOM maintenance shutdown. No trip occurred."),
        
        (3, d28_str, f"LOAD SURGE & TRIP REPORT: DT-103 (BSES Delhi, 1000 kVA) suffered an automatic overload trip (1080 kVA vs 1000 kVA rating). Investigation confirmed an unscheduled startup of heavy manufacturing compressors in Okhla Phase-III. Feeder 33kV-C load-shedding switchgear was engaged before authorizing a manual reset at 18:45."),
        
        (1, d20_str, f"HIGH LOAD INVESTIGATION: DT-101 (BESCOM Bangalore, 500 kVA) touched 92% capacity (460 kVA). Verified oil level, silica gel breather status (blue color intact), and pressure relief valve. Elevated load caused by widespread commercial air-conditioning demand on Koramangala Feeder 4 during heatwave."),
        
        (5, d5_str, f"ROUTINE PREVENTATIVE MAINTENANCE: DT-105 (UPPCL Noida, 1250 kVA) completed quarterly diagnostic check. Dissolved Gas Analysis (DGA) and Breakdown Voltage (BDV) test recorded 55 kV, compliant with Central Electricity Authority (CEA) standards. On-load tap changer (OLTC) transition resistance measured within acceptable limits.")
    ]

    cursor.executemany("""
    INSERT INTO maintenance_logs (transformer_id, date, description)
    VALUES (?, ?, ?);
    """, maintenance_logs_data)

    print(f"Inserted {len(maintenance_logs_data)} maintenance log records.")

    conn.commit()
    conn.close()
    print("Database schema & Indian power grid dataset generated successfully!")


def ensure_data_up_to_date():
    """
    Checks if the database has complete readings up through today.
    If database is missing or latest date is not today, automatically regenerates the dataset.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(timestamp) FROM hourly_readings;")
        row = cursor.fetchone()
        conn.close()
        
        today_str = datetime.now().strftime("%Y-%m-%d")
        if not row or not row[0] or not row[0].startswith(today_str):
            print(f"Data is not up-to-date with today ({today_str}). Refreshing 30-day dataset...")
            generate_synthetic_dataset()
            from overload_detector import scan_and_populate_historical_events
            scan_and_populate_historical_events()
            print(f"Dataset successfully updated to today ({today_str}).")
    except Exception as e:
        print(f"Error checking/updating dataset: {e}")
        generate_synthetic_dataset()
        from overload_detector import scan_and_populate_historical_events
        scan_and_populate_historical_events()


if __name__ == "__main__":
    generate_synthetic_dataset()
    from overload_detector import scan_and_populate_historical_events
    scan_and_populate_historical_events()
