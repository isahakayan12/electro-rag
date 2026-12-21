"""
app.py
=============================================================================
Streamlit Interactive Dashboard - "Explain My Dashboard"
-----------------------------------------------------------------------------
Indian DISCOM Smart Grid & Transformer Load Analytics:
- Live Grid Monitoring with Transformer Status Badges & 1-click Resets
- 📅 Dedicated 30-Day Day-by-Day Historical Deep-Dive Sub-Dashboard
- 🇮🇳 Public Indian National Grid (Grid-India / POSOCO) Live Telemetry Feeds
- AI Natural-Language Query Assistant (Text-to-SQL + ChromaDB RAG)
=============================================================================
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os

from database import get_db_connection
from overload_detector import get_transformer_status, reset_transformer
from indian_grid_live import (
    get_live_national_grid_metrics,
    get_available_dates,
    get_daily_historical_summary
)

# Page configuration
st.set_page_config(
    page_title="ElectroRAG Engine | Indian DISCOM Grid Monitor",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border-left: 5px solid #00E5FF;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 15px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .badge-normal {
        background-color: #E8F5E9;
        color: #2E7D32;
        padding: 4px 10px;
        border-radius: 12px;
        font-weight: bold;
        font-size: 0.85rem;
    }
    .badge-warning {
        background-color: #FFF8E1;
        color: #F57F17;
        padding: 4px 10px;
        border-radius: 12px;
        font-weight: bold;
        font-size: 0.85rem;
    }
    .badge-tripped {
        background-color: #FFEBEE;
        color: #C62828;
        padding: 4px 10px;
        border-radius: 12px;
        font-weight: bold;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)


# Data Fetchers
def fetch_transformers():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM transformers ORDER BY transformer_id ASC;", conn)
    conn.close()
    return df


def fetch_readings(transformer_id, start_date=None, end_date=None):
    conn = get_db_connection()
    query = "SELECT * FROM hourly_readings WHERE transformer_id = ?"
    params = [transformer_id]

    if start_date and end_date:
        query += " AND timestamp >= ? AND timestamp <= ?"
        params.extend([f"{start_date} 00:00:00", f"{end_date} 23:59:59"])

    query += " ORDER BY timestamp ASC;"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    if not df.empty:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def fetch_all_events():
    conn = get_db_connection()
    query = """
    SELECT 
        e.event_id,
        e.timestamp,
        t.name as transformer_name,
        t.line_id,
        e.event_type,
        e.threshold_pct,
        e.actual_kva,
        e.notes
    FROM events e
    JOIN transformers t ON e.transformer_id = t.transformer_id
    ORDER BY e.timestamp DESC;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


# =============================================================================
# AUTHENTICATION & LOGIN GATE
# =============================================================================
DEMO_USERS = {
    "admin": {
        "password": "grid@admin2026",
        "name": "Rajesh Sharma",
        "role": "Chief Grid Dispatcher & SCADA Admin",
        "badge": "Level-4 Clearance"
    },
    "operator": {
        "password": "powergrid123",
        "name": "Priya Venkatesh",
        "role": "Substation Control Room Engineer",
        "badge": "Level-2 Operator"
    }
}

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
    st.session_state["user_profile"] = None

if not st.session_state["authenticated"]:
    st.title("⚡ DISCOM SCADA Control Portal")
    st.markdown("**Indian Electrical Grid & Transformer Load Analytics** (Restricted Operator Access)")
    
    col_l1, col_l2, col_l3 = st.columns([1, 2, 1])
    with col_l2:
        st.info("🔒 **Demo Access**: Credentials are pre-filled below for instant 1-click access.")
        
        profile_choice = st.radio(
            "⚡ Quick Auto-Fill Profile:",
            ["👑 Admin (Rajesh Sharma - Chief Dispatcher)", "👷 Operator (Priya Venkatesh - Control Engineer)"],
            horizontal=True
        )
        
        default_user = "admin" if "Admin" in profile_choice else "operator"
        default_pwd = DEMO_USERS[default_user]["password"]

        with st.form("login_form"):
            uname = st.text_input("Username / Operator ID", value=default_user)
            pwd = st.text_input("Security Access Key / Password", value=default_pwd, type="password")
            submitted = st.form_submit_button("⚡ Authenticate & Enter Grid SCADA", use_container_width=True)

            if submitted:
                matched = DEMO_USERS.get(uname.strip())
                if matched and matched["password"] == pwd.strip():
                    st.session_state["authenticated"] = True
                    st.session_state["user_profile"] = matched
                    st.success(f"Welcome, {matched['name']}! Access authorized.")
                    st.rerun()
                else:
                    st.error("Invalid SCADA credentials. Please check username or password.")
    st.stop()

# --- Authenticated Header & Sidebar Logout ---
curr_user = st.session_state.get("user_profile", DEMO_USERS["admin"])
with st.sidebar:
    st.markdown(f"### 👤 Logged in as:")
    st.markdown(f"**{curr_user['name']}**")
    st.caption(f"{curr_user['role']} • `{curr_user['badge']}`")
    if st.button("🚪 Log Out of SCADA", use_container_width=True):
        st.session_state["authenticated"] = False
        st.session_state["user_profile"] = None
        st.rerun()
    st.divider()

# --- Live Grid-India Ticker ---
live_nat = get_live_national_grid_metrics()
st.caption(f"🇮🇳 **GRID-INDIA LIVE TELEMETRY**: National Frequency: `{live_nat['national_frequency_hz']} Hz` | All-India Demand: `{live_nat['all_india_demand_mw']:,} MW` ({live_nat['all_india_demand_gw']} GW) | Green Energy Injection: `{live_nat['renewable_energy']['total_re_mw']:,} MW` ({live_nat['renewable_energy']['re_share_pct']}% Share)")

st.title("⚡ ElectroRAG Engine")
st.markdown(f"**Indian DISCOM Smart Grid & Transformer Load Analytics** • Session Operator: `{curr_user['name']}`")

# Main Navigation Tabs
tab_live, tab_dynamic, tab_history, tab_national = st.tabs([
    "⚡ Live Grid Monitoring",
    "📊 Dynamic Charts & Dashboards",
    "📅 30-Day Day-by-Day Explorer",
    "🇮🇳 All-India National Grid Feeds"
])

transformers_df = fetch_transformers()

# ===========================================================================
# TAB 1: LIVE GRID MONITORING
# ===========================================================================
with tab_live:
    st.markdown("### 🔌 Active Substation Distribution Transformers (DTs)")
    status_cols = st.columns(len(transformers_df))

    for idx, (_, row) in enumerate(transformers_df.iterrows()):
        t_id = int(row["transformer_id"])
        t_status = get_transformer_status(t_id)

        badge_class = "badge-normal"
        icon = "🟢"
        if t_status == "Near Capacity":
            badge_class = "badge-warning"
            icon = "🟡"
        elif t_status == "Tripped":
            badge_class = "badge-tripped"
            icon = "🔴"

        with status_cols[idx]:
            st.markdown(f"""
            <div style="border: 1px solid #e0e0e0; border-radius: 8px; padding: 10px; text-align: center; background: white;">
                <strong>{row['name']}</strong><br/>
                <small style="color: #666;">{row['line_id']} • {row['rated_kva']} kVA</small><br/>
                <div style="margin-top: 6px;">
                    <span class="{badge_class}">{icon} {t_status}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            if t_status == "Tripped":
                if st.button(f"⚡ Reset T-{t_id}", key=f"reset_btn_{t_id}"):
                    reset_transformer(t_id, operator_notes=f"Manual reset by dashboard operator for {row['name']}")
                    st.success(f"Reset logged for {row['name']}!")
                    st.rerun()

    st.divider()

    # Filters
    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1:
        transformer_options = {f"{row['name']} ({row['line_id']})": row['transformer_id'] for _, row in transformers_df.iterrows()}
        selected_t_label = st.selectbox("Select Transformer", list(transformer_options.keys()))
        selected_t_id = transformer_options[selected_t_label]
        selected_t_info = transformers_df[transformers_df["transformer_id"] == selected_t_id].iloc[0]
        rated_kva = float(selected_t_info["rated_kva"])

    with f_col2:
        time_window = st.selectbox("Time Window", [7, 14, 30], index=2, format_func=lambda x: f"Last {x} Days")

    with f_col3:
        curr_status = get_transformer_status(selected_t_id)
        st.metric(label="Current Status", value=curr_status, delta=f"{rated_kva:.0f} kVA Rating")

    # Load Chart
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=time_window)
    readings_df = fetch_readings(selected_t_id, default_start, default_end)

    if not readings_df.empty:
        fig = go.Figure()
        y_90 = rated_kva * 0.9
        y_max = max(readings_df["kva"].max(), rated_kva * 1.15)

        fig.add_hrect(y0=y_90, y1=y_max, fillcolor="rgba(255, 0, 0, 0.08)", line_width=0, annotation_text="Caution Band (>90%)", annotation_position="top left")
        fig.add_hline(y=y_90, line_dash="dot", line_color="#FFA000", annotation_text=f"90% Caution ({y_90:.0f} kVA)")
        fig.add_hline(y=rated_kva, line_dash="dash", line_color="#D32F2F", line_width=2, annotation_text=f"100% Rated Capacity ({rated_kva:.0f} kVA)")

        fig.add_trace(go.Scatter(x=readings_df["timestamp"], y=readings_df["kva"], mode="lines", name="Actual Load (kVA)", line=dict(color="#1976D2", width=2.5)))
        fig.add_trace(go.Scatter(x=readings_df["timestamp"], y=readings_df["kw"], mode="lines", name="Active Power (kW)", line=dict(color="#43A047", width=1.5, dash="dot")))

        fig.update_layout(title=f"kVA & kW Load Curve: {selected_t_info['name']}", height=400, hovermode="x unified", margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)

    # Event Table
    st.markdown("### 📋 Event Log & Alert History")
    events_df = fetch_all_events()
    st.dataframe(events_df, use_container_width=True, hide_index=True)

    # AI Query Panel
    st.markdown("### 🤖 Ask Your Grid AI (Text-to-SQL + ChromaDB RAG)")
    sample_queries = [
        "Select a sample question...",
        "Which transformer had the highest load yesterday?",
        "Show me all overload events this week",
        "Which line trips most often?",
        "Is transformer 2 currently near capacity?",
        "Why did transformer 4 trip?"
    ]
    selected_sample = st.selectbox("💡 Choose a sample question:", sample_queries)
    user_query = st.text_input("Or type your question:", value="" if selected_sample == sample_queries[0] else selected_sample)

    if st.button("🚀 Ask AI", key="ask_ai_btn_st"):
        if user_query.strip():
            with st.spinner("Processing query via Text-to-SQL & ChromaDB RAG..."):
                try:
                    from rag_engine import answer_question
                    result = answer_question(user_query)
                    st.markdown("#### 💡 AI Answer:")
                    st.write(result.get("answer", "No answer generated."))

                    # Render Station Graph if available
                    sg = result.get("station_graph")
                    if sg and sg.get("readings"):
                        st.markdown(f"#### 📈 Station Telemetry Graph: **{sg['name']}** ({sg['line_id']})")
                        st.caption(f"📍 {sg['location']} • Rated: `{sg['rated_kva']} kVA` • Current Status: `{sg['current_status']}` • Peak Recorded: `{sg['peak_kva']:.1f} kVA`")

                        sg_df = pd.DataFrame(sg["readings"])
                        if not sg_df.empty:
                            sg_fig = go.Figure()
                            sg_rated = sg["rated_kva"]
                            sg_caution = sg.get("caution_kva", sg_rated * 0.9)

                            sg_fig.add_hline(y=sg_caution, line_dash="dot", line_color="#FFA000", annotation_text=f"90% Caution ({sg_caution:.0f} kVA)")
                            sg_fig.add_hline(y=sg_rated, line_dash="dash", line_color="#D32F2F", line_width=2, annotation_text=f"100% Rated Limit ({sg_rated:.0f} kVA)")

                            sg_fig.add_trace(go.Scatter(x=sg_df["timestamp"], y=sg_df["kva"], mode="lines", name="Actual Load (kVA)", line=dict(color="#00E5FF", width=2.5)))
                            sg_fig.add_trace(go.Scatter(x=sg_df["timestamp"], y=sg_df["kw"], mode="lines", name="Active Power (kW)", line=dict(color="#00E676", width=1.5, dash="dot")))

                            sg_fig.update_layout(height=360, hovermode="x unified", margin=dict(l=10, r=10, t=30, b=10))
                            st.plotly_chart(sg_fig, use_container_width=True)

                    with st.expander("🔍 View Generated SQL & Query Details"):
                        if result.get("sql_query"):
                            st.code(result["sql_query"], language="sql")
                        else:
                            st.write("No SQL query generated for this narrative question.")

                        if result.get("sources"):
                            st.markdown("**📄 Maintenance Log Context:**")
                            for src in result["sources"]:
                                st.info(f"{src['id']}: {src['text']}")

                except Exception as e:
                    st.error(f"Error: {e}")


# ===========================================================================
# TAB: DYNAMIC VISUAL ANALYTICS & DASHBOARDS
# ===========================================================================
with tab_dynamic:
    st.markdown("### 📊 Dynamic Visual Analytics & Multi-Grid Dashboards")
    st.caption("Interactive multi-metric visualizers, pie & doughnut distributions, radar health matrices & multi-station comparisons.")

    # Dynamic Control Toolbar
    c_ctrl1, c_ctrl2, c_ctrl3, c_ctrl4, c_ctrl5 = st.columns(5)
    with c_ctrl1:
        dyn_metric = st.selectbox(
            "Select Telemetry Metric",
            ["kva", "kw", "voltage", "power_factor"],
            format_func=lambda x: {"kva": "⚡ Load (kVA)", "kw": "💡 Active Power (kW)", "voltage": "🔌 Voltage (V)", "power_factor": "🎯 Power Factor"}[x],
            key="dyn_metric_sel"
        )
    with c_ctrl2:
        dyn_chart_type = st.selectbox(
            "Select Chart Visualization Type",
            ["Line Curve", "Bar Chart", "Filled Area", "Radar / Spider", "Donut / Pie"],
            index=0,
            key="dyn_chart_type_sel"
        )
    with c_ctrl3:
        dyn_horizon_mode = st.selectbox(
            "Time Horizon",
            ["1h", "6h", "12h", "24h", "48h", "7d", "14d", "30d"],
            index=5,
            format_func=lambda x: {
                "1h": "⏱️ Last 1 Hour",
                "6h": "⏱️ Last 6 Hours (Shift)",
                "12h": "⏱️ Last 12 Hours (Half-Day)",
                "24h": "⏱️ Last 24 Hours (Full Day)",
                "48h": "⏱️ Last 48 Hours",
                "7d": "📅 Past 7 Days",
                "14d": "📅 Past 14 Days",
                "30d": "📅 Past 30 Days"
            }[x],
            key="dyn_horizon_sel"
        )
    with c_ctrl4:
        dyn_hour_filter = st.selectbox(
            "Hour of Day Shift",
            ["all", "morning", "solar", "evening", "night", "custom"],
            format_func=lambda x: {
                "all": "🕒 All 24 Hours",
                "morning": "🌅 Morning Peak (06-10h)",
                "solar": "☀️ Solar Midday (10-16h)",
                "evening": "🌆 Evening Peak (18-22h)",
                "night": "🌙 Night Base (22-06h)",
                "custom": "🎛️ Custom Hour Range"
            }[x],
            key="dyn_hour_filter_sel"
        )
    with c_ctrl5:
        all_t_labels = [f"{row['name']} ({row['line_id']})" for _, row in transformers_df.iterrows()]
        selected_dyn_t = st.multiselect("Active Transformers", all_t_labels, default=all_t_labels, key="dyn_t_multi")

    # Custom Hour Range Slider if custom is chosen
    if dyn_hour_filter == "custom":
        custom_hours = st.slider("Select Custom Hour Window (IST)", 0, 23, (0, 23), key="dyn_custom_hour_slider")
        start_hour_f, end_hour_f = custom_hours
    elif dyn_hour_filter == "morning":
        start_hour_f, end_hour_f = 6, 10
    elif dyn_hour_filter == "solar":
        start_hour_f, end_hour_f = 10, 16
    elif dyn_hour_filter == "evening":
        start_hour_f, end_hour_f = 18, 22
    elif dyn_hour_filter == "night":
        start_hour_f, end_hour_f = 22, 6
    else:
        start_hour_f, end_hour_f = None, None

    # Calculate start and end date/timestamps
    now_dt = datetime.now()
    if dyn_horizon_mode.endswith("h"):
        h_val = int(dyn_horizon_mode[:-1])
        start_dt = now_dt - timedelta(hours=h_val)
        start_d = start_dt.date()
        end_d = now_dt.date()
    else:
        d_val = int(dyn_horizon_mode[:-1])
        start_d = (now_dt - timedelta(days=d_val)).date()
        end_d = now_dt.date()

    # Dynamic Master Chart
    st.markdown(f"#### 📈 Multi-Station Dynamic Visualizer ({dyn_chart_type})")
    
    t_id_map = {f"{row['name']} ({row['line_id']})": int(row['transformer_id']) for _, row in transformers_df.iterrows()}
    active_ids = [t_id_map[lbl] for lbl in selected_dyn_t if lbl in t_id_map]

    if active_ids:
        if dyn_chart_type in ["Line Curve", "Bar Chart", "Filled Area"]:
            fig_dyn = go.Figure()
            colors = ["#00E5FF", "#00E676", "#FFB300", "#FF1744", "#B388FF"]
            for idx, t_id in enumerate(active_ids):
                t_row = transformers_df[transformers_df["transformer_id"] == t_id].iloc[0]
                df_t = fetch_readings(t_id, start_d, end_d)
                if not df_t.empty:
                    # Apply hour filtering
                    if start_hour_f is not None and end_hour_f is not None:
                        df_t['hr'] = pd.to_datetime(df_t['timestamp']).dt.hour
                        if start_hour_f <= end_hour_f:
                            df_t = df_t[(df_t['hr'] >= start_hour_f) & (df_t['hr'] <= end_hour_f)]
                        else:
                            df_t = df_t[(df_t['hr'] >= start_hour_f) | (df_t['hr'] <= end_hour_f)]

                    if not df_t.empty:
                        color = colors[idx % len(colors)]
                        if dyn_chart_type == "Line Curve":
                            fig_dyn.add_trace(go.Scatter(x=df_t["timestamp"], y=df_t[dyn_metric], mode="lines", name=t_row["name"], line=dict(color=color, width=2.2)))
                        elif dyn_chart_type == "Filled Area":
                            fig_dyn.add_trace(go.Scatter(x=df_t["timestamp"], y=df_t[dyn_metric], mode="lines", fill="tonexty" if idx > 0 else "tozeroy", name=t_row["name"], line=dict(color=color, width=1.5)))
                        elif dyn_chart_type == "Bar Chart":
                            fig_dyn.add_trace(go.Bar(x=df_t["timestamp"], y=df_t[dyn_metric], name=t_row["name"], marker_color=color))
            fig_dyn.update_layout(height=420, hovermode="x unified", margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(fig_dyn, use_container_width=True)

        elif dyn_chart_type == "Radar / Spider":
            radar_categories = ['Reserve Margin (%)', 'Power Factor Score', 'Voltage Stability', 'Thermal Margin', 'Uptime Reliability']
            fig_radar = go.Figure()
            colors = ["#00E5FF", "#00E676", "#FFB300", "#FF1744", "#B388FF"]
            for idx, t_id in enumerate(active_ids):
                t_row = transformers_df[transformers_df["transformer_id"] == t_id].iloc[0]
                df_t = fetch_readings(t_id, start_d, end_d)
                if not df_t.empty:
                    last_r = df_t.iloc[-1]
                    load_pct = (last_r["kva"] / t_row["rated_kva"]) * 100
                    r_vals = [
                        max(0, 100 - load_pct),
                        (last_r["power_factor"] / 1.0) * 100,
                        max(0, 100 - abs(last_r["voltage"] - 415) * 4),
                        90 if get_transformer_status(t_id) == "Normal" else (50 if get_transformer_status(t_id) == "Near Capacity" else 20),
                        98 if get_transformer_status(t_id) != "Tripped" else 40
                    ]
                    fig_radar.add_trace(go.Scatterpolar(r=r_vals + [r_vals[0]], theta=radar_categories + [radar_categories[0]], fill='toself', name=t_row["name"], line=dict(color=colors[idx % len(colors)])))
            fig_radar.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])), height=420, margin=dict(l=20, r=20, t=30, b=20))
            st.plotly_chart(fig_radar, use_container_width=True)

        elif dyn_chart_type == "Donut / Pie":
            load_shares = []
            for t_id in active_ids:
                t_row = transformers_df[transformers_df["transformer_id"] == t_id].iloc[0]
                df_t = fetch_readings(t_id, start_d, end_d)
                if not df_t.empty:
                    load_shares.append({"Transformer": t_row["name"], "Load (kVA)": df_t.iloc[-1]["kva"]})
            if load_shares:
                pie_df = pd.DataFrame(load_shares)
                fig_pie = go.Figure(data=[go.Pie(labels=pie_df["Transformer"], values=pie_df["Load (kVA)"], hole=.4)])
                fig_pie.update_layout(height=420, margin=dict(l=10, r=10, t=30, b=10))
                st.plotly_chart(fig_pie, use_container_width=True)

    # 24-Hour Diurnal Hour-by-Hour Profile Comparison
    st.markdown("#### ⏱️ 24-Hour Diurnal Hourly Profile (00:00 – 23:00 IST)")
    st.caption("Aggregated hour-by-hour diurnal curves across all transformers showing diurnal solar and evening peak spikes.")
    fig_diurnal = go.Figure()
    colors = ["#00E5FF", "#00E676", "#FFB300", "#FF1744", "#B388FF"]
    for idx, t_id in enumerate(active_ids):
        t_row = transformers_df[transformers_df["transformer_id"] == t_id].iloc[0]
        df_t = fetch_readings(t_id, (now_dt - timedelta(days=30)).date(), now_dt.date())
        if not df_t.empty:
            df_t['hour'] = pd.to_datetime(df_t['timestamp']).dt.hour
            hourly_avg = df_t.groupby('hour')[dyn_metric].mean().reset_index()
            fig_diurnal.add_trace(go.Scatter(
                x=[f"{h:02d}:00" for h in hourly_avg['hour']],
                y=hourly_avg[dyn_metric],
                mode="lines+markers",
                name=f"{t_row['name']}",
                line=dict(color=colors[idx % len(colors)], width=2.5)
            ))
    fig_diurnal.update_layout(height=360, hovermode="x unified", margin=dict(l=10, r=10, t=20, b=10), xaxis_title="Hour of Day (IST)")
    st.plotly_chart(fig_diurnal, use_container_width=True)

    st.divider()

    # 4 Dynamic Pie / Donut Panels Showcase
    st.markdown("### 🥧 Dynamic Pie & Doughnut Distribution Grid")
    pie1, pie2, pie3, pie4 = st.columns(4)

    with pie1:
        st.markdown("##### 🥧 Regional Demand Share")
        reg_labels = ["Western", "Northern", "Southern", "Eastern", "North-East"]
        reg_vals = [
            live_nat['regions']['western_region_mw'],
            live_nat['regions']['northern_region_mw'],
            live_nat['regions']['southern_region_mw'],
            live_nat['regions']['eastern_region_mw'],
            live_nat['regions']['north_eastern_region_mw']
        ]
        fig_r_pie = go.Figure(data=[go.Pie(labels=reg_labels, values=reg_vals, hole=0.45, marker_colors=['#00E5FF', '#2575FC', '#00E676', '#FFB703', '#B388FF'])])
        fig_r_pie.update_layout(height=260, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_r_pie, use_container_width=True)

    with pie2:
        st.markdown("##### 🥧 Generation Fuel Mix")
        fuel = live_nat.get("generation_fuel_mix", {
            "thermal_coal_mw": 124800,
            "solar_mw": live_nat['renewable_energy']['solar_mw'],
            "wind_mw": live_nat['renewable_energy']['wind_mw'],
            "hydro_mw": 28800,
            "nuclear_mw": 7200,
            "gas_diesel_mw": 4800
        })
        fig_f_pie = go.Figure(data=[go.Pie(
            labels=["Coal Thermal", "Solar PV", "Wind Energy", "Hydro", "Nuclear", "Gas/Diesel"],
            values=[fuel["thermal_coal_mw"], fuel["solar_mw"], fuel["wind_mw"], fuel["hydro_mw"], fuel["nuclear_mw"], fuel["gas_diesel_mw"]],
            hole=0.45,
            marker_colors=['#475569', '#FFD600', '#00E5FF', '#00B4D8', '#B388FF', '#FF6D00']
        )])
        fig_f_pie.update_layout(height=260, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_f_pie, use_container_width=True)

    with pie3:
        st.markdown("##### 🥧 Protection Incidents")
        ev_df = fetch_all_events()
        if not ev_df.empty:
            ev_counts = ev_df["event_type"].value_counts()
            fig_ev_pie = go.Figure(data=[go.Pie(labels=ev_counts.index, values=ev_counts.values, hole=0.45, marker_colors=['#FF1744', '#D50000', '#FFB703', '#00E5FF'])])
            fig_ev_pie.update_layout(height=260, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_ev_pie, use_container_width=True)

    with pie4:
        st.markdown("##### 🥧 DISCOM Load Share")
        t_shares = []
        for _, t in transformers_df.iterrows():
            d = fetch_readings(int(t["transformer_id"]), start_d, end_d)
            if not d.empty:
                t_shares.append({"name": t["name"].split(" (")[0], "kva": d.iloc[-1]["kva"]})
        if t_shares:
            t_df = pd.DataFrame(t_shares)
            fig_t_pie = go.Figure(data=[go.Pie(labels=t_df["name"], values=t_df["kva"], hole=0.45, marker_colors=['#00E5FF', '#00E676', '#FFB703', '#FF1744', '#B388FF'])])
            fig_t_pie.update_layout(height=260, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_t_pie, use_container_width=True)


# ===========================================================================
# TAB 3: 30-DAY DAY-BY-DAY HISTORICAL EXPLORER
# ===========================================================================
with tab_history:
    st.markdown("### 📅 30-Day Day-by-Day Historical Deep-Dive")
    st.caption("Inspect any day in the past 30 days to review 24-hour diurnal curves, daily energy delivered, and maintenance events.")

    available_dates = get_available_dates()
    if available_dates:
        h_col1, h_col2 = st.columns([1, 2])
        with h_col1:
            selected_history_date = st.selectbox("Select Date to Inspect", available_dates, index=len(available_dates)-1)
        with h_col2:
            day_idx = available_dates.index(selected_history_date)
            slider_idx = st.slider("Timeline Slider (Day 1 to Day 30)", min_value=0, max_value=len(available_dates)-1, value=day_idx)
            selected_history_date = available_dates[slider_idx]

        # Fetch daily data
        daily_data = get_daily_historical_summary(selected_history_date)
        if daily_data.get("found"):
            s = daily_data["summary"]

            # Daily KPI Cards
            kpi1, kpi2, kpi3, kpi4 = st.columns(4)
            with kpi1:
                st.metric(label="Daily Energy Delivered", value=f"{s['total_energy_kwh']:,} kWh", delta=f"{s['total_energy_mwh']} MWh")
            with kpi2:
                peak_info = s.get("overall_peak_info", {})
                st.metric(label="Daily Peak Demand", value=f"{s['overall_peak_kva']:.1f} kVA", delta=peak_info.get("transformer_name", "").split(" (")[0])
            with kpi3:
                st.metric(label="Protection Events", value=f"{s['events_count']} Events", delta="Alert count")
            with kpi4:
                st.metric(label="Maintenance Logs", value=f"{s['logs_count']} Records", delta="Inspection entries")

            # 24-Hour Diurnal Chart
            c1, c2 = st.columns([1.6, 1])
            with c1:
                st.markdown(f"#### 📈 24-Hour Load Curve ({selected_history_date})")
                t_names = [t["name"] for t in daily_data["transformers"]]
                sel_t_name = st.selectbox("Select Transformer for 24h Curve", t_names, key="daily_t_sel")
                sel_t_obj = next((t for t in daily_data["transformers"] if t["name"] == sel_t_name), daily_data["transformers"][0])

                df_24 = pd.DataFrame(sel_t_obj["hourly_readings"])
                fig_24 = go.Figure()
                fig_24.add_hline(y=sel_t_obj["rated_kva"] * 0.9, line_dash="dot", line_color="#FFA000", annotation_text="90% Caution")
                fig_24.add_hline(y=sel_t_obj["rated_kva"], line_dash="dash", line_color="#D32F2F", annotation_text="100% Limit")
                fig_24.add_trace(go.Scatter(x=df_24["hour"], y=df_24["kva"], mode="lines+markers", name="kVA Load", line=dict(color="#00E5FF", width=2.5)))
                fig_24.add_trace(go.Scatter(x=df_24["hour"], y=df_24["kw"], mode="lines", name="Active kW", line=dict(color="#00E676", dash="dot")))
                fig_24.update_layout(height=350, margin=dict(l=10, r=10, t=30, b=10))
                st.plotly_chart(fig_24, use_container_width=True)

            with c2:
                st.markdown(f"#### 📊 5-Transformer Peak Comparison ({selected_history_date})")
                peak_df = pd.DataFrame([
                    {"Transformer": t["name"].split(" (")[0], "Peak kVA": t["peak_kva"], "Rated kVA": t["rated_kva"]}
                    for t in daily_data["transformers"]
                ])
                fig_bar = go.Figure()
                fig_bar.add_trace(go.Bar(x=peak_df["Transformer"], y=peak_df["Peak kVA"], name="Peak Load (kVA)", marker_color="#00E5FF"))
                fig_bar.add_trace(go.Bar(x=peak_df["Transformer"], y=peak_df["Rated kVA"], name="Rated Capacity", marker_color="rgba(150,150,150,0.3)"))
                fig_bar.update_layout(barmode="group", height=350, margin=dict(l=10, r=10, t=30, b=10))
                st.plotly_chart(fig_bar, use_container_width=True)

            # Day Incident Briefing
            st.markdown(f"#### 📝 Incident & Maintenance Briefing for {selected_history_date}")
            if daily_data["events"]:
                for ev in daily_data["events"]:
                    st.warning(f"🚨 **{ev['event_type'].upper()}**: {ev['transformer_name']} at {ev['timestamp']} ({ev['actual_kva']:.1f} kVA) — {ev['notes']}")
            if daily_data["maintenance_logs"]:
                for lg in daily_data["maintenance_logs"]:
                    st.info(f"📄 **Maintenance Log**: {lg['transformer_name']} — {lg['description']}")
            if not daily_data["events"] and not daily_data["maintenance_logs"]:
                st.success(f"🟢 **All Normal on {selected_history_date}**: No protection relay trips or abnormal events recorded.")


# ===========================================================================
# TAB 3: ALL-INDIA NATIONAL GRID FEEDS
# ===========================================================================
with tab_national:
    st.markdown("### 🇮🇳 Power System Operation Corporation (Grid-India) Live Feeds")
    st.caption("Real-time regional dispatch metrics across Western, Northern, Southern, Eastern, and North-Eastern Grids.")

    r_col1, r_col2, r_col3, r_col4, r_col5 = st.columns(5)
    with r_col1:
        st.metric(label="Western Region (WR)", value=f"{live_nat['regions']['western_region_mw']:,} MW", delta="MSEDCL / Maharashtra")
    with r_col2:
        st.metric(label="Northern Region (NR)", value=f"{live_nat['regions']['northern_region_mw']:,} MW", delta="BSES / UPPCL")
    with r_col3:
        st.metric(label="Southern Region (SR)", value=f"{live_nat['regions']['southern_region_mw']:,} MW", delta="BESCOM / TANGEDCO")
    with r_col4:
        st.metric(label="Eastern Region (ER)", value=f"{live_nat['regions']['eastern_region_mw']:,} MW", delta="WB / Odisha / Bihar")
    with r_col5:
        st.metric(label="North-Eastern (NER)", value=f"{live_nat['regions']['north_eastern_region_mw']:,} MW", delta="Assam / 7 Sisters")

    st.divider()
    g1, g2 = st.columns(2)
    with g1:
        st.metric(label="Total All-India Peak Demand", value=f"{live_nat['all_india_demand_mw']:,} MW", delta=f"{live_nat['all_india_demand_gw']} GW")
    with g2:
        st.metric(label="Green Energy Injection (Solar + Wind)", value=f"{live_nat['renewable_energy']['total_re_mw']:,} MW", delta=f"{live_nat['renewable_energy']['re_share_pct']}% Grid Share")

    st.markdown("### 🥧 All-India Regional & Clean Generation Visual Breakdown")
    np1, np2 = st.columns(2)
    with np1:
        st.markdown("##### 🥧 Regional Grid Demand Distribution (5 Sync Grids)")
        n_reg_labels = ["Western (WR)", "Northern (NR)", "Southern (SR)", "Eastern (ER)", "North-Eastern (NER)"]
        n_reg_vals = [
            live_nat['regions']['western_region_mw'],
            live_nat['regions']['northern_region_mw'],
            live_nat['regions']['southern_region_mw'],
            live_nat['regions']['eastern_region_mw'],
            live_nat['regions']['north_eastern_region_mw']
        ]
        fig_n_reg = go.Figure(data=[go.Pie(labels=n_reg_labels, values=n_reg_vals, hole=0.42, marker_colors=['#00E5FF', '#2575FC', '#00E676', '#FFB703', '#B388FF'])])
        fig_n_reg.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_n_reg, use_container_width=True)

    with np2:
        st.markdown("##### 🥧 National Generation Fuel & Renewable Mix")
        fuel = live_nat.get("generation_fuel_mix", {
            "thermal_coal_mw": 124800,
            "solar_mw": live_nat['renewable_energy']['solar_mw'],
            "wind_mw": live_nat['renewable_energy']['wind_mw'],
            "hydro_mw": 28800,
            "nuclear_mw": 7200,
            "gas_diesel_mw": 4800
        })
        fig_n_fuel = go.Figure(data=[go.Pie(
            labels=["Coal Thermal", "Solar PV", "Wind Energy", "Hydroelectric", "Nuclear", "Gas/Diesel"],
            values=[fuel["thermal_coal_mw"], fuel["solar_mw"], fuel["wind_mw"], fuel["hydro_mw"], fuel["nuclear_mw"], fuel["gas_diesel_mw"]],
            hole=0.42,
            marker_colors=['#475569', '#FFD600', '#00E5FF', '#00B4D8', '#B388FF', '#FF6D00']
        )])
        fig_n_fuel.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_n_fuel, use_container_width=True)

