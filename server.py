"""
server.py
=============================================================================
Standalone Web Application Server (Zero External Dependencies)
-----------------------------------------------------------------------------
Runs the complete website and REST API using Python's built-in http.server.
You can run this immediately with:
    python server.py
Then open:
    http://localhost:8000
=============================================================================
"""

import http.server
import socketserver
import json
import os
import urllib.parse
from datetime import datetime

from database import get_db_connection
from generate_data import ensure_data_up_to_date
from overload_detector import get_transformer_status, reset_transformer
from rag_engine import answer_question
from indian_grid_live import (
    get_live_national_grid_metrics,
    get_available_dates,
    get_daily_historical_summary
)

PORT = 8000
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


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


class AppRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Handles both static website files and REST API endpoints."""

    def send_json(self, data, status=200):
        """Helper to send JSON response with proper CORS headers."""
        response_bytes = json.dumps(data, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        self.wfile.write(response_bytes)

    def do_OPTIONS(self):
        """Handle CORS pre-flight requests."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query_params = urllib.parse.parse_qs(parsed_url.query)

        # 1. Serve Home Page
        if path == "/" or path == "/index.html":
            index_path = os.path.join(STATIC_DIR, "index.html")
            if os.path.exists(index_path):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                with open(index_path, "rb") as f:
                    content = f.read()
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        # 1b. Serve Presentation Slides Deck
        if path == "/presentation" or path == "/presentation.html":
            pres_path = os.path.join(STATIC_DIR, "presentation.html")
            if os.path.exists(pres_path):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                with open(pres_path, "rb") as f:
                    content = f.read()
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        # 1c. Serve PPTX Download
        if path == "/ElectroRAG_Engine_Presentation.pptx":
            pptx_path = os.path.join(os.path.dirname(__file__), "ElectroRAG_Engine_Presentation.pptx")
            if os.path.exists(pptx_path):
                self.send_response(200)
                self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.presentationml.presentation")
                self.send_header("Content-Disposition", 'attachment; filename="ElectroRAG_Engine_Presentation.pptx"')
                with open(pptx_path, "rb") as f:
                    content = f.read()
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        # 2. Serve Static Assets (/static/styles.css, /static/app.js)
        if path.startswith("/static/"):
            rel_file = path.replace("/static/", "", 1)
            file_path = os.path.join(STATIC_DIR, rel_file)
            if os.path.exists(file_path):
                content_type = "text/plain"
                if file_path.endswith(".css"): content_type = "text/css"
                elif file_path.endswith(".js"): content_type = "application/javascript"
                elif file_path.endswith(".html"): content_type = "text/html"
                elif file_path.endswith(".png"): content_type = "image/png"

                self.send_response(200)
                self.send_header("Content-Type", content_type)
                with open(file_path, "rb") as f:
                    content = f.read()
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        # 2b. Serve Diagram Assets (/assets/...)
        if path.startswith("/assets/"):
            rel_file = path.replace("/assets/", "", 1)
            file_path = os.path.join(os.path.dirname(__file__), "assets", rel_file)
            if os.path.exists(file_path):
                content_type = "image/png" if file_path.endswith(".png") else "application/octet-stream"
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                with open(file_path, "rb") as f:
                    content = f.read()
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        # 3. API: GET /transformers
        if path == "/transformers":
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
            self.send_json({"transformers": result})
            return

        # 4. API: GET /readings/<id>
        if path.startswith("/readings/"):
            parts = path.strip("/").split("/")
            try:
                transformer_id = int(parts[1])
            except (IndexError, ValueError):
                self.send_json({"error": "Invalid transformer ID"}, status=400)
                return

            start_date = query_params.get("start_date", [None])[0]
            end_date = query_params.get("end_date", [None])[0]
            limit = int(query_params.get("limit", [1000])[0])

            conn = get_db_connection()
            cursor = conn.cursor()

            sql = "SELECT * FROM hourly_readings WHERE transformer_id = ?"
            params = [transformer_id]

            if start_date:
                sql += " AND timestamp >= ?"
                params.append(f"{start_date} 00:00:00")
            if end_date:
                sql += " AND timestamp <= ?"
                params.append(f"{end_date} 23:59:59")

            sql += " ORDER BY timestamp ASC LIMIT ?;"
            params.append(limit)

            cursor.execute(sql, params)
            readings = [dict(r) for r in cursor.fetchall()]
            conn.close()

            self.send_json({
                "transformer_id": transformer_id,
                "count": len(readings),
                "readings": readings
            })
            return

        # 5. API: GET /events
        if path == "/events":
            transformer_id = query_params.get("transformer_id", [None])[0]
            event_type = query_params.get("event_type", [None])[0]
            limit = int(query_params.get("limit", [100])[0])

            conn = get_db_connection()
            cursor = conn.cursor()

            sql = """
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

            if transformer_id:
                sql += " AND e.transformer_id = ?"
                params.append(int(transformer_id))

            if event_type:
                sql += " AND e.event_type = ?"
                params.append(event_type)

            sql += " ORDER BY e.timestamp DESC LIMIT ?;"
            params.append(limit)

            cursor.execute(sql, params)
            events = [dict(r) for r in cursor.fetchall()]
            conn.close()

            self.send_json({"count": len(events), "events": events})
            return

        # 6. API: GET /api/live-grid
        if path == "/api/live-grid":
            live_metrics = get_live_national_grid_metrics()
            self.send_json(live_metrics)
            return

        # 7. API: GET /api/history/dates
        if path == "/api/history/dates":
            ensure_data_up_to_date()
            dates = get_available_dates()
            self.send_json({"dates": dates, "count": len(dates)})
            return

        # 8. API: GET /api/history/daily
        if path == "/api/history/daily":
            target_date = query_params.get("date", [None])[0]
            if not target_date:
                # Default to the most recent date
                all_dates = get_available_dates()
                target_date = all_dates[-1] if all_dates else datetime.now().strftime("%Y-%m-%d")
            
            daily_summary = get_daily_historical_summary(target_date)
            self.send_json(daily_summary)
            return

        # 9. API: GET /api/analytics/multi-transformer (Supports days, hours, start_hour, end_hour filters)
        if path == "/api/analytics/multi-transformer":
            hours_param = query_params.get("hours", [None])[0]
            days_param = query_params.get("days", [7])[0]
            start_hour = query_params.get("start_hour", [None])[0]
            end_hour = query_params.get("end_hour", [None])[0]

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

            if hours_param is not None:
                hours_val = int(hours_param)
                query_sql += " AND r.timestamp >= datetime('now', '-' || ? || ' hours')"
                params.append(hours_val)
                horizon_info = {"type": "hours", "value": hours_val}
            else:
                days_val = int(days_param)
                query_sql += " AND r.timestamp >= datetime('now', '-' || ? || ' days')"
                params.append(days_val)
                horizon_info = {"type": "days", "value": days_val}

            if start_hour is not None and end_hour is not None:
                s_h = int(start_hour)
                e_h = int(end_hour)
                if s_h <= e_h:
                    query_sql += " AND CAST(strftime('%H', r.timestamp) AS INTEGER) BETWEEN ? AND ?"
                    params.extend([s_h, e_h])
                else:
                    # Overnight wrapping (e.g. 22:00 to 06:00)
                    query_sql += " AND (CAST(strftime('%H', r.timestamp) AS INTEGER) >= ? OR CAST(strftime('%H', r.timestamp) AS INTEGER) <= ?)"
                    params.extend([s_h, e_h])

            query_sql += " ORDER BY r.timestamp ASC;"
            cursor.execute(query_sql, params)
            all_readings = [dict(r) for r in cursor.fetchall()]

            # Fetch 24-hour diurnal load aggregation (00:00 to 23:00) for all transformers over the selected period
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
            WHERE r.timestamp >= datetime('now', '-30 days')
            GROUP BY hour_int, r.transformer_id
            ORDER BY hour_int ASC, r.transformer_id ASC;
            """)
            diurnal_rows = [dict(r) for r in cursor.fetchall()]

            # Fetch event breakdown
            cursor.execute("""
            SELECT event_type, COUNT(*) as count 
            FROM events 
            GROUP BY event_type;
            """)
            event_counts = {row["event_type"]: row["count"] for row in cursor.fetchall()}

            # Fetch transformer latest readings for load share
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

            self.send_json({
                "horizon": horizon_info,
                "days": int(days_param) if days_param else 7,
                "hours": int(hours_param) if hours_param else None,
                "transformers": latest_status,
                "readings": all_readings,
                "diurnal_stats": diurnal_rows,
                "event_distribution": event_counts
            })
            return

        # 10. API: GET /api/auth/demo (Returns list of demo users with prefill info)
        if path == "/api/auth/demo":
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
            self.send_json({"users": demo_list, "default_user": demo_list[0]})
            return

        # Fallback 404
        self.send_json({"error": "Endpoint not found"}, status=404)

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        # Read JSON body
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}

        # 1. API: POST /api/auth/login
        if path == "/api/auth/login":
            username = payload.get("username", "").strip()
            password = payload.get("password", "").strip()

            if not username or not password:
                self.send_json({"success": False, "error": "Username and password required."}, status=400)
                return

            user = DEMO_USERS.get(username)
            if user and user["password"] == password:
                token = f"scada_token_{username}_{int(datetime.now().timestamp())}"
                self.send_json({
                    "success": True,
                    "token": token,
                    "user": {
                        "username": username,
                        "name": user["name"],
                        "role": user["role"],
                        "discom": user["discom"],
                        "badge": user["badge"]
                    }
                })
            else:
                self.send_json({"success": False, "error": "Invalid SCADA credentials. Please check username or password."}, status=401)
            return

        # 2. API: POST /events/reset/<id>
        if path.startswith("/events/reset/"):
            parts = path.strip("/").split("/")
            try:
                transformer_id = int(parts[2])
            except (IndexError, ValueError):
                self.send_json({"error": "Invalid transformer ID"}, status=400)
                return

            notes = payload.get("notes", "Manual operator reset via Web UI")
            res = reset_transformer(transformer_id, operator_notes=notes)
            new_status = get_transformer_status(transformer_id)

            self.send_json({
                "message": f"Transformer {transformer_id} reset successfully.",
                "details": res,
                "new_status": new_status
            })
            return

        # 3. API: POST /query
        if path == "/query":
            question = payload.get("question", "").strip()
            if not question:
                self.send_json({"error": "Question cannot be empty"}, status=400)
                return

            try:
                result = answer_question(question)
                self.send_json(result)
            except Exception as e:
                self.send_json({"error": str(e)}, status=500)
            return

        self.send_json({"error": "Endpoint not found"}, status=404)


def run_server():
    print("=" * 80)
    print("STARTING ELECTRORAG ENGINE WEB SERVER")
    print("=" * 80)
    print(f"Web Application running at: http://localhost:{PORT}")
    print("Press Ctrl+C to stop the server.\n")

    ensure_data_up_to_date()

    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(("", PORT), AppRequestHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server...")


if __name__ == "__main__":
    run_server()
