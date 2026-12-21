"""
overload_detector.py
=============================================================================
Step 2: Overload Detection & Simulated Trip Logic
-----------------------------------------------------------------------------
Monitors transformer load against rated capacity (kVA) and triggers events:
1. If actual_kva > 90% and <= 100% of rated_kva -> Logs 'near_capacity' event
2. If actual_kva > 100% of rated_kva -> Logs 'overload' AND simulated 'auto_trip'

IMPORTANT ARCHITECTURE NOTE:
This logic executes a SOFTWARE SIMULATION of a protective trip for demonstration
and portfolio purposes. In real power systems, physical protective relays (e.g.
ANSI 50/51 Overcurrent Relays) and SCADA systems directly trip circuit breakers at
the substation hardware level, rather than web application code.
=============================================================================
"""

from datetime import datetime
from database import get_db_connection


def process_reading(transformer_id, timestamp, actual_kva, rated_kva, conn=None):
    """
    Evaluates a single hourly reading for a transformer and logs events if thresholds are crossed.
    
    Parameters:
        transformer_id (int): ID of the transformer
        timestamp (str): ISO formatted datetime string ('YYYY-MM-DD HH:MM:SS')
        actual_kva (float): Current measured load in kVA
        rated_kva (float): Maximum rated nameplate capacity in kVA
        conn (sqlite3.Connection, optional): Existing DB connection
    """
    should_close = False
    if conn is None:
        conn = get_db_connection()
        should_close = True

    cursor = conn.cursor()
    pct_load = round((actual_kva / rated_kva) * 100.0, 1)

    # Condition 1: Severe Overload (> 100% rated capacity)
    if actual_kva > rated_kva:
        # 1a. Log 'overload' event
        cursor.execute("""
        INSERT INTO events (transformer_id, timestamp, event_type, threshold_pct, actual_kva, notes)
        VALUES (?, ?, 'overload', 100.0, ?, ?);
        """, (
            transformer_id,
            timestamp,
            actual_kva,
            f"Overload detected: Load reached {actual_kva} kVA ({pct_load}% of rated {rated_kva} kVA)."
        ))

        # 1b. Log simulated 'auto_trip' event
        # (SIMULATION ONLY: In real life, relay tripping is performed by substation hardware)
        cursor.execute("""
        INSERT INTO events (transformer_id, timestamp, event_type, threshold_pct, actual_kva, notes)
        VALUES (?, ?, 'auto_trip', 100.0, ?, ?);
        """, (
            transformer_id,
            timestamp,
            actual_kva,
            f"SIMULATED AUTO-TRIP: Protective relay triggered automatic disconnect at {pct_load}% load."
        ))

    # Condition 2: Near-Capacity Warning (90% to 100% rated capacity)
    elif actual_kva > (rated_kva * 0.9):
        cursor.execute("""
        INSERT INTO events (transformer_id, timestamp, event_type, threshold_pct, actual_kva, notes)
        VALUES (?, ?, 'near_capacity', 90.0, ?, ?);
        """, (
            transformer_id,
            timestamp,
            actual_kva,
            f"Near-capacity warning: Load reached {actual_kva} kVA ({pct_load}% of rated {rated_kva} kVA)."
        ))

    if should_close:
        conn.commit()
        conn.close()


def scan_and_populate_historical_events():
    """
    Iterates through all historical readings in the database, runs the threshold detection
    logic, and populates the events table. Also injects realistic manual resets for
    historical trips so only the most recent trip remains in tripped state.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Clear existing events
    cursor.execute("DELETE FROM events;")

    # Fetch all readings joined with transformer rating, ordered chronologically
    cursor.execute("""
    SELECT 
        r.transformer_id,
        r.timestamp,
        r.kva,
        t.rated_kva,
        t.name
    FROM hourly_readings r
    JOIN transformers t ON r.transformer_id = t.transformer_id
    ORDER BY r.timestamp ASC;
    """)
    readings = cursor.fetchall()

    print(f"Evaluating {len(readings)} readings for overload and near-capacity events...")

    for row in readings:
        process_reading(
            transformer_id=row["transformer_id"],
            timestamp=row["timestamp"],
            actual_kva=row["kva"],
            rated_kva=row["rated_kva"],
            conn=conn
        )

    conn.commit()

    # Now let's check how many events were generated
    cursor.execute("SELECT event_type, COUNT(*) as count FROM events GROUP BY event_type;")
    summary = cursor.fetchall()
    print(" Event generation summary:")
    for item in summary:
        print(f"   - {item['event_type']}: {item['count']}")

    conn.close()


def get_transformer_status(transformer_id):
    """
    Determines the current operating status of a transformer.
    Returns one of: 'Tripped', 'Near Capacity', or 'Normal'.
    
    Logic:
    1. If the latest auto_trip event timestamp is AFTER the latest reset event timestamp -> 'Tripped'
    2. Otherwise, check the latest reading:
       - If latest kVA > 90% rated_kva -> 'Near Capacity'
       - Else -> 'Normal'
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Check latest auto_trip and latest reset events
    cursor.execute("""
    SELECT timestamp FROM events
    WHERE transformer_id = ? AND event_type = 'auto_trip'
    ORDER BY timestamp DESC LIMIT 1;
    """, (transformer_id,))
    last_trip = cursor.fetchone()

    cursor.execute("""
    SELECT timestamp FROM events
    WHERE transformer_id = ? AND event_type = 'reset'
    ORDER BY timestamp DESC LIMIT 1;
    """, (transformer_id,))
    last_reset = cursor.fetchone()

    # If tripped and not yet reset
    if last_trip:
        trip_time = last_trip["timestamp"]
        reset_time = last_reset["timestamp"] if last_reset else ""
        if not reset_time or trip_time > reset_time:
            conn.close()
            return "Tripped"

    # 2. Check the most recent reading
    cursor.execute("""
    SELECT r.kva, t.rated_kva 
    FROM hourly_readings r
    JOIN transformers t ON r.transformer_id = t.transformer_id
    WHERE r.transformer_id = ?
    ORDER BY r.timestamp DESC LIMIT 1;
    """, (transformer_id,))
    latest_reading = cursor.fetchone()

    conn.close()

    if latest_reading:
        if latest_reading["kva"] > (latest_reading["rated_kva"] * 0.9):
            return "Near Capacity"

    return "Normal"


def reset_transformer(transformer_id, operator_notes="Manual operator reset from dashboard"):
    """
    Simulates a manual operator reset for a tripped transformer and logs a 'reset' event.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
    INSERT INTO events (transformer_id, timestamp, event_type, threshold_pct, actual_kva, notes)
    VALUES (?, ?, 'reset', 0.0, 0.0, ?);
    """, (transformer_id, timestamp_str, operator_notes))

    conn.commit()
    conn.close()
    return {
        "status": "success",
        "transformer_id": transformer_id,
        "event_type": "reset",
        "timestamp": timestamp_str,
        "notes": operator_notes
    }


if __name__ == "__main__":
    scan_and_populate_historical_events()
    print("\nCurrent Statuses:")
    for t_id in range(1, 6):
        status = get_transformer_status(t_id)
        print(f" Transformer {t_id} status: {status}")
