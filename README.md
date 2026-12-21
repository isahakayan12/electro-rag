# ⚡ ElectroRAG Engine: Transformer Load Monitoring & Natural-Language Query System

> **Portfolio Project for Data Analysts**  
> An intelligent electrical grid monitoring platform featuring real-time telemetry visualization, automated overload and simulated trip detection, a FastAPI backend, and a natural-language query layer powered by **Text-to-SQL + ChromaDB RAG** customized for **Indian DISCOMs (BESCOM, MSEDCL, BSES, TANGEDCO, UPPCL)**.

---

## 📌 Project Overview

Electrical distribution networks across Indian DISCOMs face fluctuating loads, heatwave surges, and industrial demand spikes that can exceed distribution transformer (DT) nameplate ratings, risking insulation breakdown and unplanned outages.

**"ElectroRAG Engine"** monitors 11kV/33kV distribution transformers across major urban & industrial zones:
- **DT-101 (BESCOM Bangalore)**: 500 kVA (Koramangala 66/11kV Substation)
- **DT-102 (MSEDCL Pune)**: 750 kVA (Hinjawadi IT Park 33/11kV Substation)
- **DT-103 (BSES Delhi)**: 1000 kVA (Okhla Industrial Area Phase-III)
- **DT-104 (TANGEDCO Chennai)**: 500 kVA (Guindy Industrial Estate)
- **DT-105 (UPPCL Noida)**: 1250 kVA (Sector 62 Institutional Substation)

---

## 🛠️ Tech Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend / Dashboard** | Streamlit + Plotly | Interactive visual interface, threshold alerts, status badges, and reset controls |
| **Backend REST API** | FastAPI + Uvicorn | High-performance API serving readings, events, resets, and query endpoints |
| **Relational Database** | SQLite | Structured storage for transformer specs, 30-day hourly readings, and events |
| **Vector Store (RAG)** | ChromaDB | Semantic vector indexing of narrative maintenance and incident inspection logs |
| **LLM Inference** | Groq API (`llama-3.3-70b`) / Ollama | Dual engine for generating read-only SQL and synthesizing explanations |

---

## 📐 Database Schema

The SQLite database (`transformers.db`) contains four core tables:

1. **`transformers`**: Master table with `transformer_id`, `name`, `location`, `rated_kva`, `line_id`, and `installed_date`.
2. **`hourly_readings`**: Time-series telemetry containing `reading_id`, `transformer_id`, `timestamp`, `voltage`, `current`, `kva`, `kw`, and `power_factor`.
3. **`events`**: Logged system events containing `event_id`, `transformer_id`, `timestamp`, `event_type` (`near_capacity`, `overload`, `auto_trip`, `reset`), `threshold_pct`, `actual_kva`, and `notes`.
4. **`maintenance_logs`**: Text data for RAG containing `log_id`, `transformer_id`, `date`, and `description`.

---

## 🚀 Quickstart Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment (Optional for Groq/Ollama)
Copy `.env.example` to `.env` and enter your free [Groq API Key](https://console.groq.com/keys):
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```
*(Note: If no API key is provided, the system gracefully falls back to local Ollama or intelligent rule-based parsing so all features work out-of-the-box!)*

### 3. Generate Synthetic Data & Run Scanner
```bash
python generate_data.py
python overload_detector.py
```

### 4. Launch the Streamlit Dashboard
```bash
streamlit run app.py
```

### 5. (Optional) Run the FastAPI Backend
```bash
uvicorn api:app --reload --port 8000
```
Interactive Swagger API documentation will be available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

---

## 💡 How the AI Query Layer Works

```mermaid
flowchart TD
    UserQuery["User Natural Language Question"] --> Router{"Question Intent Router"}
    
    Router -->|"Numerical / Aggregations"| TextToSQL["Text-to-SQL Generator (LLM)"]
    Router -->|"Root Cause / Narrative"| ChromaRAG["ChromaDB Vector Similarity Search"]
    
    TextToSQL --> SafeValidator["Security Validator (Read-Only SELECT)"]
    SafeValidator --> SQLiteDB[("SQLite Database")]
    SQLiteDB --> SQLResults["Tabular Data Results"]
    
    ChromaRAG --> DocContext["Retrieved Maintenance Log Chunks"]
    
    SQLResults --> Synthesizer["LLM Explanation Synthesizer"]
    DocContext --> Synthesizer
    
    Synthesizer --> FinalAnswer["Plain-English Answer + SQL & Citations"]
```

---

## 🔍 Sample Questions to Test
- *"Which transformer had the highest load yesterday?"*
- *"Show me all overload events this week"*
- *"Which line trips most often?"*
- *"Is transformer 2 currently near capacity?"*
- *"Why did transformer 4 trip?"*
