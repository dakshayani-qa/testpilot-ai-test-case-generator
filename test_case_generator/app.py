"""
app.py — TestPilot AI web UI
--------------------------------
Professional browser front-end for the test case generation pipeline.

Run with:
    streamlit run app.py --server.address 0.0.0.0 --server.port 8501

Then:
    - On THIS machine, open:      http://localhost:8501
    - On OTHER devices on the SAME Wi-Fi/network, open:
                                   http://<this-machine's-IP>:8501
      (find your IP with `ipconfig` on Windows or `ifconfig`/`ip addr` on Mac/Linux)
"""

import os
import tempfile

import pandas as pd
import streamlit as st

from ingestion import ingest, SUPPORTED_EXTENSIONS
from analyzer import extract_scenarios
from generator import generate_test_cases
from validator import validate_and_tag
from export import export_to_excel

# --------------------------------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="TestPilot AI | Test Case Generator",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------
# STYLING — fonts, colors, cards
# --------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"]  {
    font-family: 'Inter', sans-serif;
}
h1, h2, h3, .hero-title {
    font-family: 'Poppins', sans-serif !important;
}

/* App background */
.stApp {
    background: linear-gradient(180deg, #F4F7FB 0%, #EEF2F8 100%);
}

/* Hero banner */
.hero-banner {
    background: linear-gradient(120deg, #0F2A47 0%, #123C63 60%, #0E7C7B 100%);
    padding: 2.2rem 2.5rem;
    border-radius: 16px;
    margin-bottom: 1.8rem;
    box-shadow: 0 8px 24px rgba(15, 42, 71, 0.25);
}
.hero-title {
    color: #FFFFFF;
    font-size: 2.1rem;
    font-weight: 700;
    margin: 0;
}
.hero-subtitle {
    color: #CFE8E7;
    font-size: 1.02rem;
    margin-top: 0.4rem;
    font-weight: 400;
}
.hero-badge {
    display: inline-block;
    background: rgba(255,255,255,0.15);
    color: #E9FBFA;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    margin-top: 0.9rem;
    border: 1px solid rgba(255,255,255,0.3);
}

/* Section cards */
.section-card {
    background: #FFFFFF;
    border-radius: 14px;
    padding: 1.6rem 1.8rem;
    box-shadow: 0 2px 10px rgba(20, 30, 60, 0.06);
    border: 1px solid #E7ECF3;
    margin-bottom: 1.4rem;
}
.section-heading {
    font-family: 'Poppins', sans-serif;
    font-weight: 600;
    font-size: 1.15rem;
    color: #0F2A47;
    margin-bottom: 0.6rem;
}

/* Step numbers */
.step-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 26px; height: 26px;
    background: #0E7C7B;
    color: white;
    border-radius: 50%;
    font-weight: 600;
    font-size: 0.85rem;
    margin-right: 8px;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border-radius: 12px;
    padding: 0.9rem 1rem;
    border: 1px solid #E7ECF3;
    box-shadow: 0 2px 8px rgba(20,30,60,0.05);
}

/* Buttons */
.stButton > button, .stDownloadButton > button {
    background: linear-gradient(120deg, #0E7C7B, #0F2A47);
    color: white;
    font-weight: 600;
    border-radius: 10px;
    border: none;
    padding: 0.6rem 1.4rem;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    opacity: 0.9;
    color: white;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0F2A47;
}
section[data-testid="stSidebar"] * {
    color: #E7EEF6 !important;
}
section[data-testid="stSidebar"] .stMarkdown code {
    color: #9FE8E4 !important;
    background: rgba(255,255,255,0.08);
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------------------------------
# HERO HEADER
# --------------------------------------------------------------------------
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">🧪 TestPilot AI</div>
    <div class="hero-subtitle">Turn requirement documents into structured test cases — positive, negative, edge &amp; regression — using local, private AI agents.</div>
    <div class="hero-badge">🔒 Runs 100% locally via Ollama — your documents never leave this machine</div>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------------------------------
# SIDEBAR — instructions
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📘 How to use TestPilot AI")
    st.markdown("""
**1. Upload** your requirement document using the panel on the right.

**2. Supported formats:**
- 📄 PDF (`.pdf`)
- 📝 Word (`.docx`)
- 📃 Text (`.txt`)
- 📊 Excel (`.xlsx`, `.xls`)
- 📋 CSV (`.csv`)

**3. Click "Generate Test Cases"** and wait — the AI agents will:
   - Read and chunk your document
   - Identify testable scenarios
   - Generate Positive / Negative / Edge cases
   - Tag Regression-suite candidates
   - Remove duplicates

**4. Download** your results as a ready-to-use Excel sheet.
""")
    st.divider()
    st.markdown("### ⚙️ Model in use")
    st.code("llama3.2 (via Ollama)", language="text")
    st.caption("Change this in `llm_client.py` if you're using a different local model.")
    st.divider()
    st.markdown("### 🌐 Share with other devices")
    st.caption(
        "Run with `streamlit run app.py --server.address 0.0.0.0 --server.port 8501`. "
        "Others on the same Wi-Fi can then open `http://<your-IP>:8501`."
    )

# --------------------------------------------------------------------------
# STEP 1 — UPLOAD
# --------------------------------------------------------------------------
st.markdown("""
<div class="section-card">
    <div class="section-heading"><span class="step-badge">1</span>Upload your requirement document</div>
</div>
""", unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Drag and drop a file here, or click to browse",
    type=["pdf", "docx", "txt", "xlsx", "xls", "csv"],
    help="Accepted formats: PDF, Word, Text, Excel, CSV",
)

if uploaded_file:
    size_kb = round(len(uploaded_file.getvalue()) / 1024, 1)
    st.success(f"📎 **{uploaded_file.name}** uploaded successfully ({size_kb} KB)")

generate_clicked = st.button("🚀 Generate Test Cases", type="primary", disabled=not uploaded_file)

# --------------------------------------------------------------------------
# STEP 2 — PIPELINE EXECUTION
# --------------------------------------------------------------------------
if uploaded_file and generate_clicked:
    suffix = os.path.splitext(uploaded_file.name)[1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    st.markdown("""
    <div class="section-card">
        <div class="section-heading"><span class="step-badge">2</span>AI agents at work</div>
    </div>
    """, unsafe_allow_html=True)

    try:
        with st.status("Running the agent pipeline...", expanded=True) as status:
            st.write("📥 Ingesting and chunking your document...")
            chunks = ingest(tmp_path)

            st.write(f"🔍 Analyzing {len(chunks)} chunk(s) for testable scenarios...")
            scenarios = extract_scenarios(chunks)
            st.write(f"✅ Found {len(scenarios)} distinct scenario(s).")

            st.write("✍️ Generating positive, negative, and edge test cases...")
            raw_cases = generate_test_cases(scenarios)

            st.write("🧹 Validating, de-duplicating, and tagging regression cases...")
            final_cases = validate_and_tag(raw_cases)

            output_path = os.path.join(tempfile.gettempdir(), "testpilot_test_cases.xlsx")
            export_to_excel(final_cases, output_path)

            status.update(label=f"✅ Done — {len(final_cases)} test cases generated", state="complete")

        if not final_cases:
            st.warning(
                "No valid test cases were generated. This can happen with very short documents "
                "or if the local model struggled with this content. Try a more detailed requirement "
                "document, or a larger model in `llm_client.py`."
            )
        else:
            # ------------------------------------------------------------
            # STEP 3 — RESULTS SUMMARY
            # ------------------------------------------------------------
            st.markdown("""
            <div class="section-card">
                <div class="section-heading"><span class="step-badge">3</span>Results summary</div>
            </div>
            """, unsafe_allow_html=True)

            df = pd.DataFrame(final_cases)
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Test Cases", len(df))
            col2.metric("Positive", int((df["type"] == "Positive").sum()))
            col3.metric("Negative", int((df["type"] == "Negative").sum()))
            col4.metric("Edge", int((df["type"] == "Edge").sum()))

            def highlight_type(row):
                colors = {"Positive": "#DFF5E1", "Negative": "#FBE1E1", "Edge": "#FFF4CC"}
                color = colors.get(row["type"], "")
                return [f"background-color: {color}"] * len(row)

            st.dataframe(
                df.style.apply(highlight_type, axis=1),
                use_container_width=True,
                height=420,
            )

            # ------------------------------------------------------------
            # STEP 4 — DOWNLOAD
            # ------------------------------------------------------------
            st.markdown("""
            <div class="section-card">
                <div class="section-heading"><span class="step-badge">4</span>Download your test cases</div>
                <p style="color:#4A5568; margin-top:-6px;">
                    Click the button below to download a formatted, color-coded Excel file
                    with all test cases, priorities, and regression tags — ready to import
                    into your test management tool or share with your QA team.
                </p>
            </div>
            """, unsafe_allow_html=True)

            with open(output_path, "rb") as f:
                st.download_button(
                    label="⬇️ Download Excel File",
                    data=f.read(),
                    file_name="testpilot_test_cases.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary",
                )

    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

# --------------------------------------------------------------------------
# FOOTER
# --------------------------------------------------------------------------
st.markdown("""
<div style="text-align:center; color:#8A94A6; font-size:0.85rem; margin-top:2rem;">
    TestPilot AI — built on free, open-source tools (Ollama + Streamlit). No cloud, no API cost, no data leaves your machine.
</div>
""", unsafe_allow_html=True)
