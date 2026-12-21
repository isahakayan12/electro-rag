"""
indian_grid_live.py
=============================================================================
Indian Power Grid Live Telemetry & 30-Day Historical Day-by-Day Analytics
-----------------------------------------------------------------------------
1. Fetches/Simulates live All-India Grid telemetry based on POSOCO / Grid-India
   open formats (National Frequency ~50.00 Hz, Regional Demand in MW, RE share).
2. Provides day-by-day historical analysis engine for 30-day timeline.
=============================================================================
"""

import math
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List
from database import get_db_connection


def get_live_national_grid_metrics() -> Dict[str, Any]:
    """
    Returns real-time national power grid telemetry conforming to Grid-India / POSOCO open reporting:
    - Standard nominal frequency: 50.00 Hz (operating band 49.90 - 50.05 Hz)
    - All-India Demand (MW)
    - Regional Grid Breakdown (Northern, Western, Southern, Eastern, North-Eastern)
    - Renewable energy contribution (Solar + Wind)
    """
    now = datetime.now()
    hour = now.hour + now.minute / 60.0

    # Diurnal variation for All-India demand (peaking 15:00-19:00 around 235,000 - 245,000 MW)
    diurnal_scale = 0.85 - 0.15 * math.cos(2 * math.pi * (hour - 4) / 24)
    base_demand = 240000.0 * diurnal_scale + random.uniform(-1500, 1500)

    # Grid frequency fluctuates slightly around 50.00 Hz
    freq = round(50.00 + random.uniform(-0.04, 0.04), 2)

    # Regional demand shares
    wr_demand = round(base_demand * 0.32, 1)  # Western Region (Maharashtra, Gujarat, MP)
    nr_demand = round(base_demand * 0.28, 1)  # Northern Region (Delhi, UP, Punjab, Haryana)
    sr_demand = round(base_demand * 0.24, 1)  # Southern Region (Karnataka, TN, AP, Telangana)
    er_demand = round(base_demand * 0.13, 1)  # Eastern Region (WB, Odisha, Bihar, Jharkhand)
    ner_demand = round(base_demand * 0.03, 1) # North-Eastern Region

    # Solar generation (peaks between 10:00 and 16:00)
    solar_factor = max(0.0, math.sin(math.pi * (hour - 6) / 12)) if 6 <= hour <= 18 else 0.0
    solar_mw = round(65000.0 * solar_factor + random.uniform(0, 500), 1)
    wind_mw = round(random.uniform(18000, 24000), 1)

    return {
        "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
        "national_frequency_hz": freq,
        "grid_frequency_status": "NORMAL BAND (49.90 - 50.05 Hz)" if 49.90 <= freq <= 50.05 else "FREQUENCY DEVIATION",
        "all_india_demand_mw": round(base_demand, 1),
        "all_india_demand_gw": round(base_demand / 1000.0, 2),
        "regions": {
            "western_region_mw": wr_demand,
            "northern_region_mw": nr_demand,
            "southern_region_mw": sr_demand,
            "eastern_region_mw": er_demand,
            "north_eastern_region_mw": ner_demand
        },
        "renewable_energy": {
            "solar_mw": solar_mw,
            "wind_mw": wind_mw,
            "total_re_mw": round(solar_mw + wind_mw, 1),
            "re_share_pct": round(((solar_mw + wind_mw) / base_demand) * 100.0, 1)
        },
        "generation_fuel_mix": {
            "thermal_coal_mw": round(base_demand * 0.52, 1),
            "solar_mw": solar_mw,
            "wind_mw": wind_mw,
            "hydro_mw": round(base_demand * 0.12, 1),
            "nuclear_mw": round(base_demand * 0.03, 1),
            "gas_diesel_mw": round(base_demand * 0.02, 1)
        }
    }


def get_available_dates() -> List[str]:
    """
    Returns a sorted list of unique dates ('YYYY-MM-DD') available in the 30-day readings dataset.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT DISTINCT SUBSTR(timestamp, 1, 10) as read_date 
    FROM hourly_readings 
    ORDER BY read_date ASC;
    """)
    dates = [row["read_date"] for row in cursor.fetchall()]
    conn.close()
    return dates


def get_daily_historical_summary(target_date: str) -> Dict[str, Any]:
    """
    Calculates detailed day-by-day metrics and 24-hour hour-by-hour telemetry for a specific date:
    - 24-Hour hourly load curve for each transformer
    - Daily peak kVA and time
    - Total estimated daily energy delivered (kWh)
    - Voltage min/max and average power factor
    - Protection events and narrative maintenance logs recorded on that exact date
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Fetch 24-hour readings for all transformers on this date
    cursor.execute("""
    SELECT 
        r.reading_id,
        r.transformer_id,
        t.name as transformer_name,
        t.line_id,
        t.rated_kva,
        r.timestamp,
        SUBSTR(r.timestamp, 12, 5) as hour_str,
        r.voltage,
        r.current,
        r.kva,
        r.kw,
        r.power_factor
    FROM hourly_readings r
    JOIN transformers t ON r.transformer_id = t.transformer_id
    WHERE r.timestamp LIKE ?
    ORDER BY r.timestamp ASC;
    """, (f"{target_date}%",))
    readings = [dict(r) for r in cursor.fetchall()]

    # 2. Fetch events logged on this date
    cursor.execute("""
    SELECT 
        e.event_id,
        e.transformer_id,
        t.name as transformer_name,
        t.line_id,
        e.timestamp,
        e.event_type,
        e.threshold_pct,
        e.actual_kva,
        e.notes
    FROM events e
    JOIN transformers t ON e.transformer_id = t.transformer_id
    WHERE e.timestamp LIKE ?
    ORDER BY e.timestamp ASC;
    """, (f"{target_date}%",))
    events = [dict(e) for e in cursor.fetchall()]

    # 3. Fetch maintenance logs logged on this date
    cursor.execute("""
    SELECT 
        m.log_id,
        m.transformer_id,
        t.name as transformer_name,
        t.line_id,
        m.date,
        m.description
    FROM maintenance_logs m
    JOIN transformers t ON m.transformer_id = t.transformer_id
    WHERE m.date = ?;
    """, (target_date,))
    logs = [dict(l) for l in cursor.fetchall()]

    conn.close()

    if not readings:
        return {
            "date": target_date,
            "found": False,
            "message": f"No data found for {target_date}"
        }

    # Group readings by transformer
    transformer_breakdown = {}
    total_energy_kwh = 0.0
    overall_peak_kva = 0.0
    overall_peak_info = {}

    for r in readings:
        t_id = r["transformer_id"]
        if t_id not in transformer_breakdown:
            transformer_breakdown[t_id] = {
                "transformer_id": t_id,
                "name": r["transformer_name"],
                "line_id": r["line_id"],
                "rated_kva": r["rated_kva"],
                "hourly_readings": [],
                "peak_kva": 0.0,
                "peak_hour": "",
                "total_kw_hours": 0.0,
                "avg_pf": 0.0
            }

        tb = transformer_breakdown[t_id]
        tb["hourly_readings"].append({
            "hour": r["hour_str"],
            "timestamp": r["timestamp"],
            "kva": r["kva"],
            "kw": r["kw"],
            "voltage": r["voltage"],
            "power_factor": r["power_factor"]
        })

        # Sum active energy: kW * 1 hr
        tb["total_kw_hours"] += r["kw"]
        total_energy_kwh += r["kw"]

        if r["kva"] > tb["peak_kva"]:
            tb["peak_kva"] = r["kva"]
            tb["peak_hour"] = r["hour_str"]

        if r["kva"] > overall_peak_kva:
            overall_peak_kva = r["kva"]
            overall_peak_info = {
                "transformer_name": r["transformer_name"],
                "kva": r["kva"],
                "rated_kva": r["rated_kva"],
                "pct": round((r["kva"] / r["rated_kva"]) * 100.0, 1),
                "timestamp": r["timestamp"]
            }

    # Calculate average PF per transformer
    for t_id, tb in transformer_breakdown.items():
        pf_list = [item["power_factor"] for item in tb["hourly_readings"]]
        tb["avg_pf"] = round(sum(pf_list) / len(pf_list), 2) if pf_list else 0.0
        tb["total_kw_hours"] = round(tb["total_kw_hours"], 1)

    return {
        "date": target_date,
        "found": True,
        "summary": {
            "total_readings_count": len(readings),
            "total_energy_kwh": round(total_energy_kwh, 1),
            "total_energy_mwh": round(total_energy_kwh / 1000.0, 2),
            "overall_peak_kva": round(overall_peak_kva, 1),
            "overall_peak_info": overall_peak_info,
            "events_count": len(events),
            "logs_count": len(logs)
        },
        "transformers": list(transformer_breakdown.values()),
        "events": events,
        "maintenance_logs": logs
    }


if __name__ == "__main__":
    print("Testing Indian Grid Live Telemetry:")
    live = get_live_national_grid_metrics()
    print(f" Frequency: {live['national_frequency_hz']} Hz | All-India Demand: {live['all_india_demand_mw']} MW")

    dates = get_available_dates()
    print(f"\nAvailable 30-day timeline dates: {len(dates)} days (From {dates[0]} to {dates[-1]})")

    test_date = dates[12] if len(dates) > 12 else dates[0]
    print(f"\nTesting Day-by-Day Historical Analysis for {test_date}:")
    daily = get_daily_historical_summary(test_date)
    print(f" Daily Energy: {daily['summary']['total_energy_kwh']} kWh | Events on Date: {daily['summary']['events_count']}")
