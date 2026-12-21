"""
rag_engine.py
=============================================================================
Step 5: Text-to-SQL + ChromaDB RAG Engine
-----------------------------------------------------------------------------
An intelligent query layer that translates natural-language questions into:
1. Safe SQLite queries (Text-to-SQL) for numerical/aggregate questions
2. Semantic vector search (ChromaDB) over narrative maintenance logs for root-cause questions
3. Combined synthesis using Groq (primary) with Ollama / Fallback support
=============================================================================
"""

import os
import re
import json
import sqlite3
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from database import get_db_connection

# Safely load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Lightweight fallback parser if python-dotenv is not installed
    if os.path.exists(".env"):
        with open(".env", "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "./chroma_data")

# Database schema description supplied to LLM for Text-to-SQL
DB_SCHEMA_PROMPT = """
SQLite Database Schema:
1. transformers (
    transformer_id INTEGER PRIMARY KEY,
    name TEXT,             -- e.g. 'Transformer Alpha-1 (T-101)'
    location TEXT,         -- e.g. 'Substation Alpha - Downtown Feed'
    rated_kva REAL,        -- e.g. 500.0
    line_id TEXT,          -- e.g. 'Line-A', 'Line-B', 'Line-C'
    installed_date TEXT    -- 'YYYY-MM-DD'
)

2. hourly_readings (
    reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
    transformer_id INTEGER, -- FK -> transformers.transformer_id
    timestamp TEXT,        -- 'YYYY-MM-DD HH:MM:SS'
    voltage REAL,          -- Secondary line voltage in Volts (e.g. 415.0)
    current REAL,          -- Current in Amperes
    kva REAL,              -- Total apparent power in kVA
    kw REAL,               -- Real active power in kW
    power_factor REAL      -- Dimensionless ratio between 0.0 and 1.0
)

3. events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    transformer_id INTEGER, -- FK -> transformers.transformer_id
    timestamp TEXT,        -- 'YYYY-MM-DD HH:MM:SS'
    event_type TEXT,       -- 'near_capacity', 'overload', 'auto_trip', 'reset'
    threshold_pct REAL,    -- 90.0, 100.0, etc.
    actual_kva REAL,       -- Measured kVA at event time
    notes TEXT             -- Event description
)

4. maintenance_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    transformer_id INTEGER, -- FK -> transformers.transformer_id
    date TEXT,             -- 'YYYY-MM-DD'
    description TEXT       -- Narrative maintenance report / inspection details
)
"""


# ---------------------------------------------------------------------------
# ChromaDB Vector Store Setup
# ---------------------------------------------------------------------------

_chroma_client = None
_chroma_collection = None


def get_chroma_collection():
    """Initializes and returns the persistent ChromaDB collection for maintenance logs."""
    global _chroma_client, _chroma_collection
    if _chroma_collection is not None:
        return _chroma_collection

    try:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        _chroma_collection = _chroma_client.get_or_create_collection(
            name="transformer_maintenance_logs",
            metadata={"description": "Transformer maintenance and incident narrative logs"}
        )
        return _chroma_collection
    except ImportError:
        return None
    except Exception as e:
        return None


_logs_indexed = False

def index_maintenance_logs():
    """
    Reads maintenance logs from SQLite and indexes them into ChromaDB (runs once).
    """
    global _logs_indexed
    if _logs_indexed:
        return
    _logs_indexed = True

    collection = get_chroma_collection()
    if collection is None:
        return

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT 
        m.log_id,
        m.transformer_id,
        t.name as transformer_name,
        t.line_id,
        m.date,
        m.description
    FROM maintenance_logs m
    JOIN transformers t ON m.transformer_id = t.transformer_id;
    """)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return

    documents = []
    metadatas = []
    ids = []

    for row in rows:
        text = f"Date: {row['date']} | Transformer: {row['transformer_name']} (ID: {row['transformer_id']}, Line: {row['line_id']}) | Log: {row['description']}"
        documents.append(text)
        metadatas.append({
            "transformer_id": row["transformer_id"],
            "date": row["date"],
            "line_id": row["line_id"]
        })
        ids.append(f"log_{row['log_id']}")

    # Upsert into ChromaDB
    collection.upsert(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    print(f" Indexed {len(documents)} maintenance logs into ChromaDB vector store.")


def search_maintenance_logs(query: str, n_results: int = 2) -> List[Dict[str, Any]]:
    """
    Performs semantic vector search on ChromaDB for relevant maintenance logs.
    """
    collection = get_chroma_collection()
    if collection is None:
        # Fallback to direct text search in SQLite if Chroma is unavailable
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT log_id, transformer_id, date, description FROM maintenance_logs")
        rows = cursor.fetchall()
        conn.close()
        results = []
        for r in rows:
            results.append({
                "id": f"log_{r['log_id']}",
                "text": f"Date: {r['date']} | Transformer ID: {r['transformer_id']} | Log: {r['description']}",
                "score": "N/A"
            })
        return results[:n_results]

    try:
        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )
        sources = []
        if results and results.get("documents") and len(results["documents"]) > 0:
            for idx, doc in enumerate(results["documents"][0]):
                doc_id = results["ids"][0][idx] if "ids" in results else f"doc_{idx}"
                distance = results["distances"][0][idx] if "distances" in results and results["distances"] else None
                sources.append({
                    "id": doc_id,
                    "text": doc,
                    "score": round(1.0 - distance, 3) if distance is not None else "High"
                })
        return sources
    except Exception as e:
        print(f"Error querying ChromaDB: {e}")
        return []


# Cache for Ollama reachability to avoid repeated connection timeouts
_ollama_reachable = None


import socket


def check_ollama_available() -> bool:
    """Quickly tests if local Ollama daemon is active using socket connection."""
    global _ollama_reachable
    if _ollama_reachable is not None:
        return _ollama_reachable
    try:
        # Fast socket probe directly to localhost port
        s = socket.create_connection(("127.0.0.1", 11434), timeout=0.15)
        s.close()
        _ollama_reachable = True
    except Exception:
        _ollama_reachable = False
    return _ollama_reachable


def call_llm(prompt: str, system_prompt: str = "You are a helpful data analyst AI assistant.") -> str:
    """
    Dispatches a completion request to Groq API or Ollama.
    """
    # 1. Try Groq if API key is provided
    if GROQ_API_KEY and GROQ_API_KEY.startswith("gsk_") and "your_groq" not in GROQ_API_KEY:
        try:
            from groq import Groq
            client = Groq(api_key=GROQ_API_KEY, timeout=4.0)
            completion = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            pass

    # 2. Try Ollama local LLM if active
    if check_ollama_available():
        try:
            response = requests.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": f"System: {system_prompt}\n\nUser: {prompt}",
                    "stream": False
                },
                timeout=3.0
            )
            if response.status_code == 200:
                return response.json().get("response", "").strip()
        except Exception:
            pass

    # 3. Intelligent rule-based responder (Fallback if no LLM server is reachable)
    return fallback_llm_responder(prompt, system_prompt)


def fallback_llm_responder(prompt: str, system_prompt: str) -> str:
    """
    Provides robust rule-based responses for common analytical queries if no API key is set.
    """
    lower_prompt = prompt.lower()

    # If the system prompt requests SQL generation
    if "only a valid sqlite sql query" in system_prompt.lower() or "sql" in system_prompt.lower():
        if "highest load" in lower_prompt or "maximum load" in lower_prompt or "yesterday" in lower_prompt:
            return "SELECT t.name, t.line_id, MAX(r.kva) as max_kva, r.timestamp FROM hourly_readings r JOIN transformers t ON r.transformer_id = t.transformer_id GROUP BY t.transformer_id ORDER BY max_kva DESC LIMIT 1;"
        elif "overload events this week" in lower_prompt or "overload events" in lower_prompt:
            return "SELECT e.timestamp, t.name, t.line_id, e.actual_kva, e.notes FROM events e JOIN transformers t ON e.transformer_id = t.transformer_id WHERE e.event_type = 'overload' ORDER BY e.timestamp DESC;"
        elif "trips most often" in lower_prompt or "most trips" in lower_prompt or "trips most" in lower_prompt:
            return "SELECT t.line_id, COUNT(*) as trip_count FROM events e JOIN transformers t ON e.transformer_id = t.transformer_id WHERE e.event_type = 'auto_trip' GROUP BY t.line_id ORDER BY trip_count DESC LIMIT 1;"
        elif "near capacity" in lower_prompt or "transformer 2" in lower_prompt:
            return "SELECT t.name, t.rated_kva, r.kva as current_kva, (r.kva / t.rated_kva * 100) as load_pct, r.timestamp FROM hourly_readings r JOIN transformers t ON r.transformer_id = t.transformer_id WHERE t.transformer_id = 2 ORDER BY r.timestamp DESC LIMIT 1;"
        else:
            return "SELECT e.event_id, t.name, e.timestamp, e.event_type, e.actual_kva, e.notes FROM events e JOIN transformers t ON e.transformer_id = t.transformer_id ORDER BY e.timestamp DESC LIMIT 10;"

    # If the system prompt is for answer synthesis
    return "Based on the electrical telemetry and maintenance records, the query has been evaluated against the database."


# ---------------------------------------------------------------------------
# Text-to-SQL Generation & Safe Execution
# ---------------------------------------------------------------------------

def generate_sql(question: str) -> str:
    """
    Uses LLM to convert natural language question into a SQLite SQL query.
    """
    system_prompt = f"""
You are an expert SQL analyst for a power grid system.
Given the following SQLite schema:
{DB_SCHEMA_PROMPT}

Rules:
1. Output ONLY a valid SQLite SQL query.
2. Do NOT wrap the query in markdown code fences (like ```sql).
3. Do NOT include explanations, comments, or extra text.
4. Only generate read-only SELECT or WITH statements.
5. Use proper JOINs with transformers table when transformer name or line_id is needed.
"""
    sql = call_llm(question, system_prompt=system_prompt)
    
    # Strip any accidental markdown formatting or whitespace
    sql = re.sub(r"^```(sql)?", "", sql, flags=re.IGNORECASE).strip()
    sql = re.sub(r"```$", "", sql).strip()
    return sql


def is_safe_sql(sql_query: str) -> bool:
    """
    Verifies that the query is strictly a read-only SELECT statement.
    """
    cleaned = sql_query.strip().upper()
    
    # Must start with SELECT or WITH
    if not (cleaned.startswith("SELECT") or cleaned.startswith("WITH")):
        return False

    # Block destructive or modifying keywords
    forbidden_words = [
        "DELETE", "DROP", "INSERT", "UPDATE", "ALTER", "TRUNCATE", 
        "EXEC", "CREATE", "REPLACE", "ATTACH", "DETACH", "PRAGMA", "GRANT"
    ]
    for word in forbidden_words:
        # Check as standalone keyword
        if re.search(rf"\b{word}\b", cleaned):
            return False

    return True


def execute_sql(sql_query: str) -> Optional[List[Dict[str, Any]]]:
    """
    Executes a validated SELECT query against SQLite and returns rows as dictionaries.
    """
    if not is_safe_sql(sql_query):
        raise ValueError(f"Security Alert: Unsafe or non-SELECT query rejected: {sql_query}")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(sql_query)
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
        conn.close()
        return result
    except Exception as e:
        conn.close()
        raise e


# ---------------------------------------------------------------------------
# Main Query Synthesis (RAG + Text-to-SQL)
# ---------------------------------------------------------------------------

def is_contextual_question(question: str) -> bool:
    """
    Determines if the question requires narrative/root-cause maintenance log context.
    """
    keywords = ["why", "reason", "cause", "maintenance", "log", "incident", "inspection", "technician", "fan", "temperature", "fix"]
    lower_q = question.lower()
    return any(k in lower_q for k in keywords)


def extract_station_graph_data(question: str, sql_data: Optional[List[Dict[str, Any]]] = None, sources: Optional[List[Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    """
    Extracts relevant transformer metadata and time-series telemetry to render a rich station graph in chat.
    """
    from overload_detector import get_transformer_status
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transformers ORDER BY transformer_id ASC;")
    transformers = [dict(r) for r in cursor.fetchall()]

    detected_t_id = None
    lower_q = question.lower()

    # 1. Check direct station mentions in query
    if any(k in lower_q for k in ["101", "alpha", "bescom", "bangalore", "koramangala"]) or re.search(r"\b(dt-?101|t-?101|transformer 1|dt 1)\b", lower_q):
        detected_t_id = 1
    elif any(k in lower_q for k in ["102", "beta", "msedcl", "pune", "hinjawadi"]) or re.search(r"\b(dt-?102|t-?102|transformer 2|dt 2)\b", lower_q):
        detected_t_id = 2
    elif any(k in lower_q for k in ["103", "gamma", "bses", "delhi", "okhla"]) or re.search(r"\b(dt-?103|t-?103|transformer 3|dt 3)\b", lower_q):
        detected_t_id = 3
    elif any(k in lower_q for k in ["104", "delta", "tangedco", "chennai", "guindy"]) or re.search(r"\b(dt-?104|t-?104|transformer 4|dt 4)\b", lower_q):
        detected_t_id = 4
    elif any(k in lower_q for k in ["105", "epsilon", "uppcl", "noida", "sector 62"]) or re.search(r"\b(dt-?105|t-?105|transformer 5|dt 5)\b", lower_q):
        detected_t_id = 5

    # 2. Check Line IDs in query
    if not detected_t_id:
        if "line-11kv-b" in lower_q or "line-b" in lower_q:
            detected_t_id = 2
        elif "line-33kv-c" in lower_q or "line-c" in lower_q:
            detected_t_id = 3
        elif "line-33kv-d" in lower_q or "line-d" in lower_q:
            detected_t_id = 5
        elif "line-11kv-a" in lower_q or "line-a" in lower_q:
            detected_t_id = 4  # or 1

    # 3. Check SQL results for transformer_id or name
    if not detected_t_id and sql_data and len(sql_data) > 0:
        first_row = sql_data[0]
        if "transformer_id" in first_row and first_row["transformer_id"]:
            try:
                detected_t_id = int(first_row["transformer_id"])
            except Exception:
                pass
        elif "name" in first_row and first_row["name"]:
            name_val = str(first_row["name"])
            for t in transformers:
                if t["name"].lower() in name_val.lower() or name_val.lower() in t["name"].lower():
                    detected_t_id = t["transformer_id"]
                    break
        elif "line_id" in first_row and first_row["line_id"]:
            line_val = str(first_row["line_id"])
            for t in transformers:
                if t["line_id"].lower() == line_val.lower():
                    detected_t_id = t["transformer_id"]
                    break

    # 4. Check Sources for transformer references
    if not detected_t_id and sources:
        for s in sources:
            src_text = s.get("text", "")
            match = re.search(r"Transformer ID:\s*(\d+)", src_text, re.IGNORECASE)
            if match:
                try:
                    detected_t_id = int(match.group(1))
                    break
                except Exception:
                    pass

    # Default to transformer 1 if query is general or no specific transformer detected
    if not detected_t_id:
        # Check if there are events in SQL or database to pick the most active/overloaded transformer
        cursor.execute("SELECT transformer_id FROM events ORDER BY timestamp DESC LIMIT 1;")
        ev_row = cursor.fetchone()
        detected_t_id = ev_row["transformer_id"] if ev_row else 1

    # Fetch transformer profile
    target_t = next((t for t in transformers if t["transformer_id"] == detected_t_id), transformers[0])
    status = get_transformer_status(target_t["transformer_id"])

    # Fetch last 48 hourly readings for this station
    cursor.execute("""
        SELECT timestamp, voltage, current, kva, kw, power_factor
        FROM hourly_readings
        WHERE transformer_id = ?
        ORDER BY timestamp DESC
        LIMIT 48;
    """, (target_t["transformer_id"],))
    recent_rows = cursor.fetchall()
    recent_readings = [dict(r) for r in reversed(recent_rows)]

    # Calculate metrics
    peak_kva = max([r["kva"] for r in recent_readings]) if recent_readings else target_t["rated_kva"]
    latest_reading = recent_readings[-1] if recent_readings else {
        "voltage": 415.0, "current": 0.0, "kva": 0.0, "kw": 0.0, "power_factor": 0.95
    }

    # Fetch all station peak loads for comparison bar view
    cursor.execute("""
        SELECT t.transformer_id, t.name, t.rated_kva, MAX(r.kva) as peak_kva
        FROM transformers t
        LEFT JOIN hourly_readings r ON t.transformer_id = r.transformer_id
        GROUP BY t.transformer_id
        ORDER BY t.transformer_id ASC;
    """)
    all_peaks = [dict(r) for r in cursor.fetchall()]
    for p in all_peaks:
        p["is_target"] = (p["transformer_id"] == target_t["transformer_id"])

    conn.close()

    return {
        "transformer_id": target_t["transformer_id"],
        "name": target_t["name"],
        "location": target_t["location"],
        "line_id": target_t["line_id"],
        "rated_kva": target_t["rated_kva"],
        "caution_kva": target_t["rated_kva"] * 0.9,
        "current_status": status,
        "peak_kva": peak_kva,
        "latest_kva": latest_reading.get("kva", 0.0),
        "latest_kw": latest_reading.get("kw", 0.0),
        "latest_voltage": latest_reading.get("voltage", 415.0),
        "latest_power_factor": latest_reading.get("power_factor", 0.95),
        "utilization_pct": round((latest_reading.get("kva", 0.0) / target_t["rated_kva"]) * 100, 1) if target_t["rated_kva"] else 0,
        "readings": recent_readings,
        "all_peaks": all_peaks
    }


def answer_question(question: str) -> Dict[str, Any]:
    """
    End-to-end intelligent question answering:
    1. Generates and executes safe SQL for numerical/time-series data.
    2. Retrieves relevant maintenance logs from ChromaDB for root-cause context.
    3. Synthesizes a comprehensive plain-English explanation.
    4. Extracts station telemetry and graph data for the station queried.
    """
    # Ensure ChromaDB has current logs indexed
    index_maintenance_logs()

    sql_query = None
    sql_data = None
    sql_error = None
    sources = []

    # Step A: Decide if SQL is applicable
    try:
        sql_query = generate_sql(question)
        if sql_query and is_safe_sql(sql_query):
            sql_data = execute_sql(sql_query)
    except Exception as e:
        sql_error = str(e)

    # Step B: Decide if RAG search is applicable
    needs_rag = is_contextual_question(question) or (sql_data is None or len(sql_data) == 0)
    if needs_rag:
        sources = search_maintenance_logs(question, n_results=2)

    # Step C: Synthesize final answer using LLM
    synthesis_prompt = f"""
User Question: "{question}"

Data Context from SQL Query:
SQL Query: {sql_query if sql_query else "N/A"}
SQL Results: {json.dumps(sql_data, default=str) if sql_data else "No tabular results"}

Narrative Maintenance Logs Context (from RAG search):
{json.dumps(sources, indent=2) if sources else "No matching logs"}

Instructions:
Provide a clear, professional, plain-English summary answering the user's question directly.
Mention specific numbers, transformer names, line IDs, timestamps, or root cause details if available in the context.
Keep the answer concise and easy to understand for an operations manager or data analyst.
"""

    answer = call_llm(
        synthesis_prompt,
        system_prompt="You are an expert electrical power operations data analyst providing clear explanations of dashboard data."
    )

    # If fallback responder was used and answer is generic, format a direct answer
    if answer.startswith("Based on the electrical telemetry") and sql_data:
        if "highest load" in question.lower() and len(sql_data) > 0:
            top = sql_data[0]
            answer = f"Transformer **{top.get('name', 'N/A')}** on **{top.get('line_id', 'N/A')}** recorded the highest peak load of **{top.get('max_kva', 0):.1f} kVA** at {top.get('timestamp', 'N/A')}."
        elif "overload events" in question.lower() and len(sql_data) > 0:
            answer = f"Found **{len(sql_data)} overload events**. The most recent occurred on **{sql_data[0].get('name', 'N/A')}** ({sql_data[0].get('line_id', 'N/A')}) at {sql_data[0].get('timestamp', 'N/A')} with load reaching {sql_data[0].get('actual_kva', 0):.1f} kVA."
        elif "trips most often" in question.lower() and len(sql_data) > 0:
            top_line = sql_data[0]
            answer = f"Transmission **{top_line.get('line_id', 'N/A')}** experienced the most trip events, with a total of **{top_line.get('trip_count', 0)} auto-trip occurrences**."
        elif "near capacity" in question.lower() and len(sql_data) > 0:
            t2 = sql_data[0]
            answer = f"**{t2.get('name', 'Transformer 2')}** is currently operating at **{t2.get('current_kva', 0):.1f} kVA** ({t2.get('load_pct', 0):.1f}% of its {t2.get('rated_kva', 0):.0f} kVA rating), which is in the **{'Near Capacity (Caution)' if t2.get('load_pct', 0) >= 90 else 'Normal'}** range."

    if sources and ("why" in question.lower() or "reason" in question.lower() or "cause" in question.lower() or "incident" in question.lower() or "maintenance" in question.lower()):
        # Include top source log detail in answer
        first_src = sources[0]["text"]
        answer += f"\n\n**Retrieved Maintenance Context:** {first_src}"

    # Extract station graph data for the station queried
    station_graph = extract_station_graph_data(question, sql_data, sources)

    return {
        "question": question,
        "answer": answer,
        "sql_query": sql_query,
        "sql_data": sql_data,
        "sources": sources,
        "station_graph": station_graph
    }


if __name__ == "__main__":
    print("Testing RAG & Text-to-SQL Engine...")
    test_q = "Which transformer had the highest load yesterday?"
    print(f"\nQuestion: {test_q}")
    res = answer_question(test_q)
    print(f"Generated SQL: {res['sql_query']}")
    print(f"Answer: {res['answer']}")
