"""
api.py
=============================================================================
Step 4: FastAPI Backend Service
-----------------------------------------------------------------------------
Provides RESTful API endpoints for the transformer load monitoring system:
- GET  /transformers               : List all transformers with live status
- GET  /readings/{transformer_id}  : Return hourly readings (optional date range)
- GET  /events                     : Return all flagged events (optional filters)
- POST /events/reset/{transformer_id} : Reset a tripped transformer
- POST /query                      : Natural-language query interface (RAG + Text-to-SQL)
=============================================================================
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import sqlite3
import os

from database import get_db_connection
from overload_detector import get_transformer_status, reset_transformer

# Initialize FastAPI application
app = FastAPI(
    title="ElectroRAG Engine API",
    description="Backend API & Web Dashboard for Transformer Load Monitoring & Natural Language Query System",
    version="1.0.0"
)

# Enable CORS for cross-origin frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files & presentation assets directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
if os.path.exists(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

DEMO_USERS = {
    "admin": {
        "password": "grid@admin2026",
        "name": "Rajesh Sharma",
        "role": "Chief Grid Dispatcher & SCADA Admin",
        "discom": "National Power Control Centre (NPCC)",
        "badge": "LEVEL-4 CLEARANCE"
    },
    "operator": {
        "password": "powergrid123",
        "name": "Priya Venkatesh",
        "role": "Substation Control Room Engineer",
        "discom": "BESCOM / MSEDCL Central Operations",
        "badge": "OPERATOR LEVEL-2"
    }
}


# Pydantic models for request / response validation
class ResetRequest(BaseModel):
    notes: Optional[str] = "Manual operator reset via API"


class QueryRequest(BaseModel):
    question: str


class LoginRequest(BaseModel):
    username: str = ""
    password: str = ""


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/")
def serve_home():
    """Serves the interactive web application dashboard."""
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {
        "message": "Welcome to ElectroRAG Engine API",
        "docs_url": "/docs",
        "status": "online"
    }


@app.get("/presentation")
@app.get("/presentation.html")
def serve_presentation():
    """Serves the HTML presentation slide deck."""
    pres_file = os.path.join(STATIC_DIR, "presentation.html")
    if os.path.exists(pres_file):
        return FileResponse(pres_file)
    raise HTTPException(status_code=404, detail="Presentation not found.")


@app.get("/ElectroRAG_Engine_Presentation.pptx")
def download_presentation():
    """Serves the downloadable PowerPoint deck."""
    pptx_file = os.path.join(BASE_DIR, "ElectroRAG_Engine_Presentation.pptx")
    if os.path.exists(pptx_file):
        return FileResponse(
            pptx_file,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            filename="ElectroRAG_Engine_Presentation.pptx"
        )
    raise HTTPException(status_code=404, detail="Presentation file not found.")


@app.get("/api/auth/demo")
def get_demo_users():
    """Returns demo user profiles for quick login prefill."""
    demo_list = [
        {
            "username": uname,
            "password": uinfo["password"],
            "name": uinfo["name"],
            "role": uinfo["role"],
            "discom": uinfo["discom"],
            "badge": uinfo["badge"]
        }
        for uname, uinfo in DEMO_USERS.items()
    ]
    return {"users": demo_list, "default_user": demo_list[0]}


@app.post("/api/auth/login")
def post_login(req: LoginRequest):
    """Authenticates demo SCADA dashboard credentials."""
    username = req.username.strip()
    password = req.password.strip()

    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required.")

    user = DEMO_USERS.get(username)
    if user and user["password"] == password:
        token = f"scada_token_{username}_{int(datetime.now().timestamp())}"
        return {
            "success": True,
            "token": token,
            "user": {
                "username": username,
                "name": user["name"],
                "role": user["role"],
                "discom": user["discom"],
                "badge": user["badge"]
            }
        }
    raise HTTPException(status_code=401, detail="Invalid SCADA credentials. Please check username or password.")


@app.get("/transformers")
def get_transformers():
    """
    Returns a list of all transformers, their specifications, and current operating status.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transformers ORDER BY transformer_id ASC;")
    rows = cursor.fetchall()
    conn.close()

    result = []
    for row in rows:
        t_id = row["transformer_id"]
        status = get_transformer_status(t_id)
        result.append({
            "transformer_id": t_id,
            "name": row["name"],
            "location": row["location"],
            "rated_kva": row["rated_kva"],
            "line_id": row["line_id"],
            "installed_date": row["installed_date"],
            "current_status": status
        })
    return {"transformers": result}


@app.get("/readings/{transformer_id}")
def get_readings(
    transformer_id: int,
    start_date: Optional[str] = Query(None, description="Start date in YYYY-MM-DD format"),
    end_date: Optional[str] = Query(None, description="End date in YYYY-MM-DD format"),
    limit: Optional[int] = Query(1000, description="Max number of records to return")
):
    """
    Returns time-series hourly readings for a specific transformer.
    Optional query parameters: start_date, end_date, limit.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Validate transformer exists
    cursor.execute("SELECT name FROM transformers WHERE transformer_id = ?", (transformer_id,))
    t_row = cursor.fetchone()
    if not t_row:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Transformer with ID {transformer_id} not found.")

    query = "SELECT * FROM hourly_readings WHERE transformer_id = ?"
    params = [transformer_id]

    if start_date:
        query += " AND timestamp >= ?"
        params.append(f"{start_date} 00:00:00")
    if end_date:
        query += " AND timestamp <= ?"
        params.append(f"{end_date} 23:59:59")

    query += " ORDER BY timestamp ASC LIMIT ?;"
    params.append(limit)

    cursor.execute(query, params)
    readings = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {
        "transformer_id": transformer_id,
        "transformer_name": t_row["name"],
        "count": len(readings),
        "readings": readings
    }


@app.get("/events")
def get_events(
    transformer_id: Optional[int] = Query(None, description="Filter by transformer ID"),
    event_type: Optional[str] = Query(None, description="Filter by event type (overload, auto_trip, near_capacity, reset)"),
    limit: Optional[int] = Query(100, description="Max number of events to return")
):
    """
    Returns flagged overload, near-capacity, auto-trip, and reset events.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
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
    WHERE 1=1
    """
    params = []

    if transformer_id is not None:
        query += " AND e.transformer_id = ?"
        params.append(transformer_id)

    if event_type:
        query += " AND e.event_type = ?"
        params.append(event_type)

    query += " ORDER BY e.timestamp DESC LIMIT ?;"
    params.append(limit)

    cursor.execute(query, params)
    events = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {
        "count": len(events),
        "events": events
    }


@app.post("/events/reset/{transformer_id}")
def post_reset_transformer(transformer_id: int, req: ResetRequest = ResetRequest()):
    """
    Manually resets a tripped transformer and logs a 'reset' event.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM transformers WHERE transformer_id = ?", (transformer_id,))
    t_row = cursor.fetchone()
    conn.close()

    if not t_row:
        raise HTTPException(status_code=404, detail=f"Transformer with ID {transformer_id} not found.")

    res = reset_transformer(transformer_id, operator_notes=req.notes)
    new_status = get_transformer_status(transformer_id)

    return {
        "message": f"Transformer {transformer_id} ({t_row['name']}) reset successfully.",
        "details": res,
        "new_status": new_status
    }


@app.post("/query")
def post_query(req: QueryRequest):
    """
    Natural-language query endpoint (Text-to-SQL + ChromaDB RAG).
    Accepts a question string and returns an AI-synthesized answer with SQL and source documents.
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        from rag_engine import answer_question
        result = answer_question(req.question)
        return result
    except ImportError:
        return {
            "question": req.question,
            "answer": "RAG engine is initializing. Please complete Step 5 configuration.",
            "sql_query": None,
            "sources": []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error executing query: {str(e)}")


@app.get("/api/live-grid")
def get_live_grid():
    """Returns real-time national power grid telemetry (Grid-India / POSOCO open formats)."""
    from indian_grid_live import get_live_national_grid_metrics
    return get_live_national_grid_metrics()


@app.get("/api/history/dates")
def get_history_dates():
    """Returns list of all available 30-day timeline dates."""
    from indian_grid_live import get_available_dates
    dates = get_available_dates()
    return {"dates": dates, "count": len(dates)}


@app.get("/api/history/daily")
def get_history_daily(date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format")):
    """Returns comprehensive 24-hour hour-by-hour telemetry and events for a specific date."""
    from indian_grid_live import get_daily_historical_summary, get_available_dates
    from datetime import datetime
    if not date:
        all_dates = get_available_dates()
        date = all_dates[-1] if all_dates else datetime.now().strftime("%Y-%m-%d")
    return get_daily_historical_summary(date)


@app.get("/api/analytics/multi-transformer")
def get_multi_transformer_analytics(
    days: Optional[int] = Query(7, description="Number of historical days"),
    hours: Optional[int] = Query(None, description="Number of historical hours"),
    start_hour: Optional[int] = Query(None, description="Start hour of day (0-23)"),
    end_hour: Optional[int] = Query(None, description="End hour of day (0-23)")
):
    """Returns multi-transformer comparative analytics with hour and day horizons and diurnal statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM transformers ORDER BY transformer_id ASC;")
    transformers = [dict(r) for r in cursor.fetchall()]

    query_sql = """
    SELECT 
        r.transformer_id,
        t.name as transformer_name,
        t.line_id,
        t.rated_kva,
        r.timestamp,
        r.kva,
        r.kw,
        r.voltage,
        r.power_factor
    FROM hourly_readings r
    JOIN transformers t ON r.transformer_id = t.transformer_id
    WHERE 1=1
    """
    params = []

    if hours is not None:
        query_sql += " AND r.timestamp >= datetime((SELECT MAX(timestamp) FROM hourly_readings), '-' || ? || ' hours')"
        params.append(hours)
        horizon_info = {"type": "hours", "value": hours}
    else:
        query_sql += " AND r.timestamp >= datetime((SELECT MAX(timestamp) FROM hourly_readings), '-' || ? || ' days')"
        params.append(days if days else 7)
        horizon_info = {"type": "days", "value": days if days else 7}

    if start_hour is not None and end_hour is not None:
        if start_hour <= end_hour:
            query_sql += " AND CAST(strftime('%H', r.timestamp) AS INTEGER) BETWEEN ? AND ?"
            params.extend([start_hour, end_hour])
        else:
            query_sql += " AND (CAST(strftime('%H', r.timestamp) AS INTEGER) >= ? OR CAST(strftime('%H', r.timestamp) AS INTEGER) <= ?)"
            params.extend([start_hour, end_hour])

    query_sql += " ORDER BY r.timestamp ASC;"
    cursor.execute(query_sql, params)
    all_readings = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
    SELECT 
        CAST(strftime('%H', r.timestamp) AS INTEGER) as hour_int,
        r.transformer_id,
        t.name as transformer_name,
        ROUND(AVG(r.kva), 1) as avg_kva,
        ROUND(MAX(r.kva), 1) as max_kva,
        ROUND(AVG(r.kw), 1) as avg_kw,
        ROUND(AVG(r.voltage), 1) as avg_voltage,
        ROUND(AVG(r.power_factor), 2) as avg_pf
    FROM hourly_readings r
    JOIN transformers t ON r.transformer_id = t.transformer_id
    WHERE r.timestamp >= datetime((SELECT MAX(timestamp) FROM hourly_readings), '-30 days')
    GROUP BY hour_int, r.transformer_id
    ORDER BY hour_int ASC, r.transformer_id ASC;
    """)
    diurnal_rows = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT event_type, COUNT(*) as count FROM events GROUP BY event_type;")
    event_counts = {row["event_type"]: row["count"] for row in cursor.fetchall()}

    latest_status = []
    for t in transformers:
        cursor.execute("""
        SELECT kva, kw, voltage, power_factor, timestamp 
        FROM hourly_readings 
        WHERE transformer_id = ? 
        ORDER BY timestamp DESC LIMIT 1;
        """, (t["transformer_id"],))
        last_row = cursor.fetchone()
        status = get_transformer_status(t["transformer_id"])
        latest_status.append({
            "transformer_id": t["transformer_id"],
            "name": t["name"],
            "line_id": t["line_id"],
            "rated_kva": t["rated_kva"],
            "location": t["location"],
            "status": status,
            "latest_kva": round(last_row["kva"], 1) if last_row else 0.0,
            "latest_kw": round(last_row["kw"], 1) if last_row else 0.0,
            "voltage": round(last_row["voltage"], 1) if last_row else 415.0,
            "power_factor": round(last_row["power_factor"], 2) if last_row else 0.95,
            "load_pct": round((last_row["kva"] / t["rated_kva"]) * 100, 1) if last_row else 0.0
        })

    conn.close()

    return {
        "horizon": horizon_info,
        "days": days,
        "hours": hours,
        "transformers": latest_status,
        "readings": all_readings,
        "diurnal_stats": diurnal_rows,
        "event_distribution": event_counts
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
