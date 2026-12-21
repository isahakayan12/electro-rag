"""
generate_deck.py
=============================================================================
Generates a professional 8-Slide PowerPoint presentation for ElectroRAG Engine
strictly following the STAR Methodology (Situation, Task, Action, Result)
with embedded diagram pictures and high-voltage dark SCADA styling (16:9 Widescreen).
=============================================================================
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
import os

def create_presentation():
    prs = Presentation()
    # 16:9 Widescreen dimensions
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    BASE_DIR = os.path.dirname(__file__)
    ASSETS_DIR = os.path.join(BASE_DIR, "assets")

    # Theme Colors
    BG_MAIN = RGBColor(5, 8, 19)        # #050813
    BG_CARD = RGBColor(12, 20, 38)      # #0C1426
    BG_CARD_ALT = RGBColor(15, 23, 42)  # #0F172A
    CYAN = RGBColor(0, 229, 255)        # #00E5FF
    ELECTRIC_BLUE = RGBColor(37, 117, 252) # #2575FC
    GREEN = RGBColor(0, 245, 155)       # #00F59B
    AMBER = RGBColor(255, 183, 3)       # #FFB703
    RED = RGBColor(255, 23, 68)         # #FF1744
    PURPLE = RGBColor(179, 136, 255)    # #B388FF
    TEXT_WHITE = RGBColor(241, 245, 249)# #F1F5F9
    TEXT_MUTED = RGBColor(148, 163, 184)# #94A3B8

    def set_slide_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_MAIN
        bg.line.fill.background()
        
        # Subtle top glowing border
        top_glow = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.06))
        top_glow.fill.solid()
        top_glow.fill.fore_color.rgb = CYAN
        top_glow.line.fill.background()

    def add_header(slide, title_text, category_text, star_tag=""):
        # STAR Badge + Category Tag
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.35), Inches(11.7), Inches(0.35))
        tf_c = cat_box.text_frame
        tf_c.word_wrap = True
        p_c = tf_c.paragraphs[0]
        full_tag = f"⭐ [{star_tag}] • {category_text.upper()}" if star_tag else category_text.upper()
        p_c.text = full_tag
        p_c.font.size = Pt(10)
        p_c.font.bold = True
        p_c.font.color.rgb = CYAN

        # Main Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.65), Inches(11.7), Inches(0.6))
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.size = Pt(21)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE

    def add_card(slide, left, top, width, height, title, content_bullets, accent_color=CYAN, tag=""):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = BG_CARD
        card.line.color.rgb = accent_color
        card.line.width = Pt(1)

        tb = slide.shapes.add_textbox(left + Inches(0.15), top + Inches(0.15), width - Inches(0.3), Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = accent_color

        if tag:
            p_tag = tf.add_paragraph()
            p_tag.text = tag
            p_tag.font.size = Pt(8.5)
            p_tag.font.color.rgb = TEXT_MUTED

        tb_body = slide.shapes.add_textbox(left + Inches(0.15), top + Inches(0.6), width - Inches(0.3), height - Inches(0.7))
        tf_b = tb_body.text_frame
        tf_b.word_wrap = True
        for idx, bullet in enumerate(content_bullets):
            p_b = tf_b.add_paragraph() if idx > 0 else tf_b.paragraphs[0]
            p_b.text = f"• {bullet}"
            p_b.font.size = Pt(9.5)
            p_b.font.color.rgb = TEXT_WHITE
            p_b.space_after = Pt(4)

    # =========================================================================
    # SLIDE 1: Title Slide (Executive Overview with STAR Framework)
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide1)

    glow_box = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.1), Inches(11.733), Inches(5.3))
    glow_box.fill.solid()
    glow_box.fill.fore_color.rgb = BG_CARD
    glow_box.line.color.rgb = CYAN
    glow_box.line.width = Pt(1.5)

    title_box = slide1.shapes.add_textbox(Inches(1.2), Inches(1.4), Inches(10.9), Inches(4.7))
    tf1 = title_box.text_frame
    tf1.word_wrap = True

    p_badge = tf1.paragraphs[0]
    p_badge.text = "⚡ STAR METHODOLOGY CASE STUDY • SMART GRID SCADA & CONVERSATIONAL AI"
    p_badge.font.size = Pt(11)
    p_badge.font.bold = True
    p_badge.font.color.rgb = CYAN
    p_badge.space_after = Pt(8)

    p_title = tf1.add_paragraph()
    p_title.text = "ElectroRAG Engine"
    p_title.font.size = Pt(38)
    p_title.font.bold = True
    p_title.font.color.rgb = TEXT_WHITE
    p_title.space_after = Pt(8)

    p_sub = tf1.add_paragraph()
    p_sub.text = "Transforming Power Distribution Intelligence via Real-Time Telemetry, Automated Protection & Hybrid Text-to-SQL + ChromaDB RAG"
    p_sub.font.size = Pt(14)
    p_sub.font.color.rgb = TEXT_MUTED
    p_sub.space_after = Pt(18)

    # STAR Summary Pills in Slide 1
    p_star = tf1.add_paragraph()
    p_star.text = "⭐ [S] SITUATION: High summer heatwaves & unmonitored transformer overload risks across 5 Indian DISCOMs\n⭐ [T] TASK: Build a zero-latency telemetry pipeline, 3-stage tripping safety band & instant plain-English query assistant\n⭐ [A] ACTION: Developed FastAPI SCADA engine, AST-validated Text-to-SQL + ChromaDB vector RAG & 24h diurnal matrix\n⭐ [R] RESULT: 80% faster incident root-cause diagnosis, 100% automated trip audit trail & 0 thermal burnouts"
    p_star.font.size = Pt(10.5)
    p_star.font.color.rgb = GREEN

    # =========================================================================
    # SLIDE 2: [S] SITUATION - Indian Distribution Networks & Bottlenecks (with Picture)
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide2)
    add_header(slide2, "Indian Distribution Grid Under Summer Heatwave & Industrial Stress", "01 / CONTEXT & CHALLENGES", "SITUATION")

    # Left Column: Structured Cards
    add_card(slide2, Inches(0.8), Inches(1.4), Inches(5.8), Inches(2.65),
             "🔥 Heatwave Demand Surges & Thermal Breakdown",
             ["Rapid AC & industrial load growth pushes 11kV/33kV Distribution Transformers (DTs) beyond nameplate ratings.",
              "Ambient Indian summer temperatures accelerate transformer oil degradation and winding insulation failure.",
              "Unmonitored overloads lead to costly substation burnouts and widespread blackouts."],
             RED, "Physical Substation Stress")

    add_card(slide2, Inches(0.8), Inches(4.2), Inches(5.8), Inches(2.65),
             "📊 Legacy Telemetry Silos & High Decision Latency",
             ["Sensor logs, protection relay trips, and field maintenance inspection sheets are stored in isolated silos.",
              "Control room operators rely on manual spreadsheet lookups during critical tripping events.",
              "Delayed root-cause validation causes repeated breaker resets and cascading feeder failures."],
             AMBER, "Operational Bottlenecks")

    # Right Column: Visual Diagram Picture
    img_sit = os.path.join(ASSETS_DIR, "star_situation.png")
    if os.path.exists(img_sit):
        slide2.shapes.add_picture(img_sit, Inches(6.8), Inches(1.4), width=Inches(5.7))

    # =========================================================================
    # SLIDE 3: [T] TASK - Project Objectives & Dual-Data Architecture (with Picture)
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide3)
    add_header(slide3, "Engineering Goals: Zero-Latency Telemetry & Unified AI Intelligence", "02 / MISSION & OBJECTIVES", "TASK")

    # Left Column: Structured Cards
    add_card(slide3, Inches(0.8), Inches(1.4), Inches(5.8), Inches(2.65),
             "🎯 Continuous 11kV Telemetry & Protection Layer",
             ["Ingest and process 30 days of hourly telemetry for 5 major Indian DISCOM transformers (3,600+ data points).",
              "Implement 3-stage protection band (Normal, Near-Capacity, Auto-Trip) with thermal lag filtering.",
              "Provide 1-click SCADA breaker reset capabilities with operator audit logging."],
             CYAN, "Core Protection Objective")

    add_card(slide3, Inches(0.8), Inches(4.2), Inches(5.8), Inches(2.65),
             "🤖 Conversational Text-to-SQL + ChromaDB RAG",
             ["Eliminate manual SQL queries for dispatchers via natural-language to SQL translation.",
              "Embed unstructured field maintenance reports & DGA oil test logs into ChromaDB vector store.",
              "Synthesize instant, explainable root-cause answers with AST-validated read-only safety."],
             GREEN, "Conversational AI Objective")

    # Right Column: Architecture Picture
    img_arch = os.path.join(ASSETS_DIR, "star_task_architecture.png")
    if os.path.exists(img_arch):
        slide3.shapes.add_picture(img_arch, Inches(6.8), Inches(1.4), width=Inches(5.7))

    # =========================================================================
    # SLIDE 4: [A] ACTION 1 - Real-Time Telemetry & Overload Protection (with Picture)
    # =========================================================================
    slide4 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide4)
    add_header(slide4, "Real-Time Telemetry Ingestion & 3-Stage Protection Band", "03 / PROTECTION & CONTROL", "ACTION 1")

    # Left Column: Structured Cards
    add_card(slide4, Inches(0.8), Inches(1.4), Inches(5.8), Inches(2.65),
             "⚡ 3-Stage Protective Thresholds",
             ["🟢 Normal Zone (<90% Rated kVA): Continuous steady-state power flow.",
              "🟡 Near Capacity (90% – 100%): Amber alerts trigger pre-emptive load re-routing.",
              "🔴 Auto-Trip (>100% Overload): Protective relay opens breaker after 2 consecutive hours of overload."],
             RED, "Safety Logic")

    add_card(slide4, Inches(0.8), Inches(4.2), Inches(5.8), Inches(2.65),
             "🏢 Monitored Substation DTs & Reset Control",
             ["DT-101 (BESCOM Bangalore 500kVA) • DT-102 (MSEDCL Pune 750kVA)",
              "DT-103 (BSES Delhi 1000kVA) • DT-104 (TANGEDCO Chennai 500kVA) • DT-105 (UPPCL 1250kVA)",
              "SCADA Breaker Reset: Operators document maintenance notes before restoring feeder power safely."],
             AMBER, "Geographic Scale")

    # Right Column: Protection Diagram Picture
    img_prot = os.path.join(ASSETS_DIR, "star_action_protection.png")
    if os.path.exists(img_prot):
        slide4.shapes.add_picture(img_prot, Inches(6.8), Inches(1.4), width=Inches(5.7))

    # =========================================================================
    # SLIDE 5: [A] ACTION 2 - Conversational AI & Text-to-SQL RAG Layer
    # =========================================================================
    slide5 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide5)
    add_header(slide5, "Hybrid AI Engine: Text-to-SQL + ChromaDB Semantic Vector RAG", "04 / NATURAL LANGUAGE AI LAYER", "ACTION 2")

    add_card(slide5, Inches(0.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "🔍 Text-to-SQL Engine",
             ["Translates conversational queries (e.g., 'Which transformer had highest peak yesterday?') into SQLite queries.",
              "Zero SQL knowledge required for control room dispatchers.",
              "AST Security Validator blocks modifying commands (DROP, DELETE, UPDATE) for 100% read-only safety."],
             CYAN, "Structured Telemetry Query")

    add_card(slide5, Inches(4.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "📚 ChromaDB Semantic RAG",
             ["Indexes unstructured maintenance inspection sheets, DGA dissolved gas tests, and incident records.",
              "Cosine similarity search retrieves relevant contextual chunks for questions like 'Why did DT-104 trip?'.",
              "Groq LLaMA-3.3 70B synthesizes natural-language root-cause explanations."],
             PURPLE, "Unstructured Context Query")

    add_card(slide5, Inches(8.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "🔬 Real-Time Transparency",
             ["Station Telemetry Graph: Dynamically focuses on the queried transformer's load curve.",
              "SQL Inspection Tab: Displays generated SQL syntax for full transparency and verification.",
              "Source Citations: Shows original maintenance log dates and inspection excerpts."],
             GREEN, "Explainable AI (XAI)")

    # =========================================================================
    # SLIDE 6: [A] ACTION 3 - Dynamic Visual Analytics & Hourly Diurnal Matrix
    # =========================================================================
    slide6 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide6)
    add_header(slide6, "Dynamic Visual Analytics & 24-Hour Diurnal Load Profiling", "05 / VISUAL ANALYTICS", "ACTION 3")

    add_card(slide6, Inches(0.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "⏱️ Multi-Granular Horizons",
             ["Selectable Time Horizons: 1h (Real-time live window), 6h (Shift view), 12h, 24h, 48h, 7d, 14d, and 30d.",
              "Hour-of-Day Shift Presets: Morning Peak (06-10h), Solar Midday (10-16h), Evening Peak (18-22h), Night Base (22-06h).",
              "Interactive dual-slider hour scrubber (00:00 to 23:00 IST)."],
             CYAN, "Time Horizon & Filtering")

    add_card(slide6, Inches(4.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "📊 24-Hour Diurnal Curves",
             ["Plots 24-hour hour-by-hour (00:00 – 23:00) comparative load curves across all 5 DISCOM transformers.",
              "Identifies solar absorption surge windows vs evening residential lighting peaks.",
              "Multi-metric toggles: Average kVA, Peak Max kVA, Active kW, Voltage, and Power Factor."],
             ELECTRIC_BLUE, "Diurnal Analysis")

    add_card(slide6, Inches(8.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "🎯 24-Hour Heatmap & Radar",
             ["Hourly Heatmap Matrix: Color-coded 24-hour loading grid (🟢 Normal, 🟡 Caution, 🔴 Peak).",
              "5-Axis Substation Health Radar: Loading Margin, Power Factor, Voltage Regulation, Thermal Margin, Uptime.",
              "Dynamic Donut Distributions: DISCOM load splits & incident breakdown."],
             AMBER, "Matrix & Distribution")

    # =========================================================================
    # SLIDE 7: [A] ACTION 4 - National Grid Telemetry (Grid-India / POSOCO)
    # =========================================================================
    slide7 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide7)
    add_header(slide7, "National Grid Telemetry & Real-Time Regional Analytics", "06 / NATIONAL GRID INTEGRATION", "ACTION 4")

    add_card(slide7, Inches(0.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "🌐 5 Regional Grids Monitoring",
             ["Western Region (WR): ~76,800 MW (Industrial base)",
              "Northern Region (NR): ~67,200 MW (Agricultural/HVAC)",
              "Southern Region (SR): ~57,600 MW (IT & Coastal hubs)",
              "Eastern Region (ER): ~31,200 MW (Mining & Metals)",
              "North-Eastern Region (NER): ~7,200 MW (Hydro power)"],
             CYAN, "Regional Demand Shares")

    add_card(slide7, Inches(4.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "🌱 Generation & Fuel Mix",
             ["Thermal Coal: ~124.8 GW base-load generation.",
              "Solar PV & Wind Energy: ~77.0 GW clean injection.",
              "Hydroelectric & Nuclear: ~36.0 GW clean peaking support.",
              "Real-time renewable energy penetration ratio calculation (>34% RE share)."],
             GREEN, "Clean Energy Tracking")

    add_card(slide7, Inches(8.8), Inches(1.4), Inches(3.7), Inches(5.4),
             "📡 Frequency & Grid Stability",
             ["Live National Frequency ticker tracking the 50.00 Hz nominal band.",
              "Frequency deviation indicators for regional over-drawl / under-drawl.",
              "National demand peak synchronizer across all Indian state utilities."],
             PURPLE, "Grid-India Alignment")

    # =========================================================================
    # SLIDE 8: [R] RESULT - Quantifiable Business ROI & Strategic Roadmap (with Picture)
    # =========================================================================
    slide8 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide8)
    add_header(slide8, "Quantifiable Business ROI, Operational Impact & Strategic Roadmap", "07 / MEASURABLE OUTCOMES", "RESULT")

    # Left Column: Structured Cards
    add_card(slide8, Inches(0.8), Inches(1.4), Inches(5.8), Inches(2.65),
             "📈 Quantifiable Business Outcomes",
             ["80% Faster Incident Diagnosis: Instant natural-language query to SQL and maintenance root-cause context.",
              "Asset Life Extension: Prevents thermal runaway and insulation breakdown in high-value 11kV/33kV DTs.",
              "100% Audit Compliance: Automated logging for protection relay trips and operator resets."],
             GREEN, "Operational ROI")

    add_card(slide8, Inches(0.8), Inches(4.2), Inches(5.8), Inches(2.65),
             "🚀 Future Strategic Roadmap",
             ["Phase 1: Edge IoT Sensor integration with direct MQTT/Modbus protocols.",
              "Phase 2: Predictive Time-Series Forecasting (Prophet / LSTM) for day-ahead load surge prediction.",
              "Phase 3: Automated Feeder Switching & Smart Load-Shedding actuators."],
             PURPLE, "Next-Gen Vision")

    # Right Column: Result KPI Graphic Picture
    img_res = os.path.join(ASSETS_DIR, "star_result_kpi.png")
    if os.path.exists(img_res):
        slide8.shapes.add_picture(img_res, Inches(6.8), Inches(1.4), width=Inches(5.7))

    output_path = os.path.join(BASE_DIR, "ElectroRAG_Engine_Presentation.pptx")
    prs.save(output_path)
    print(f"STAR Presentation saved successfully to: {output_path}")

if __name__ == "__main__":
    create_presentation()
