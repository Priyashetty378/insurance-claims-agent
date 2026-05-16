"""
app.py
======
Streamlit web interface for the Insurance Claims Processing Agent.

HOW TO RUN:
    streamlit run app.py

WHAT THIS FILE DOES:
  - Provides a browser-based UI for uploading FNOL documents
  - Displays extracted fields in a clean table
  - Shows missing fields with warnings
  - Highlights the recommended route with color-coded badges
  - Lets you download the output JSON
"""

import streamlit as st
import json
import os
import tempfile
import datetime

# Import our processing modules
from extractor import read_document, extract_fields, find_missing_fields
from router import route_claim

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Insurance Claims Agent",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
    /* Main background */
    .main { background-color: #f8f9fa; }

    /* Header */
    .header-box {
        background: linear-gradient(135deg, #1a3a5c 0%, #2563a8 100%);
        color: white;
        padding: 2rem 2.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
    }
    .header-box h1 { color: white; margin: 0; font-size: 2rem; }
    .header-box p  { color: #cce0ff; margin: 0.3rem 0 0; font-size: 1rem; }

    /* Route badges */
    .badge {
        display: inline-block;
        padding: 0.45rem 1.2rem;
        border-radius: 999px;
        font-weight: 700;
        font-size: 1rem;
        letter-spacing: 0.03em;
    }
    .badge-fast        { background:#d1fae5; color:#065f46; border:2px solid #34d399; }
    .badge-manual      { background:#fef3c7; color:#92400e; border:2px solid #fbbf24; }
    .badge-specialist  { background:#ede9fe; color:#4c1d95; border:2px solid #8b5cf6; }
    .badge-investigation { background:#fee2e2; color:#991b1b; border:2px solid #f87171; }

    /* Field cards */
    .field-card {
        background: white;
        border-radius: 10px;
        padding: 1rem 1.3rem;
        margin-bottom: 0.6rem;
        border-left: 4px solid #2563a8;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    .field-label { font-size:0.75rem; text-transform:uppercase; color:#6b7280; font-weight:600; }
    .field-value { font-size:0.97rem; color:#111827; margin-top:2px; }

    /* Missing fields */
    .missing-chip {
        display:inline-block;
        background:#fee2e2;
        color:#b91c1c;
        border-radius:6px;
        padding:3px 10px;
        font-size:0.82rem;
        font-weight:600;
        margin:3px 4px 3px 0;
    }

    /* Reasoning box */
    .reasoning-box {
        background:#f0f7ff;
        border-left:4px solid #2563a8;
        border-radius:8px;
        padding:1rem 1.3rem;
        font-size:0.95rem;
        color:#1e3a5f;
        line-height:1.6;
    }

    /* Section headers */
    .section-title {
        font-size:1rem;
        font-weight:700;
        color:#374151;
        text-transform:uppercase;
        letter-spacing:0.07em;
        margin:1.5rem 0 0.7rem;
        padding-bottom:0.3rem;
        border-bottom:2px solid #e5e7eb;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# HELPER: ROUTE → BADGE HTML
# ─────────────────────────────────────────────
def route_badge(route: str) -> str:
    mapping = {
        "Fast-track":         ("badge-fast",          "⚡ Fast-track"),
        "Manual Review":      ("badge-manual",         "📋 Manual Review"),
        "Specialist Queue":   ("badge-specialist",     "🏥 Specialist Queue"),
        "Investigation Flag": ("badge-investigation",  "🔍 Investigation Flag"),
    }
    cls, label = mapping.get(route, ("badge-manual", route))
    return f'<span class="badge {cls}">{label}</span>'


# ─────────────────────────────────────────────
# HELPER: FORMAT FIELD NAME
# ─────────────────────────────────────────────
def fmt_name(name: str) -> str:
    return name.replace("_", " ").title()


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/insurance.png", width=64)
    st.markdown("## 🛡️ Claims Agent")
    st.markdown("Upload a **TXT** or **PDF** FNOL document to process it instantly.")
    st.divider()
    st.markdown("**Routing Rules**")
    st.markdown("""
| Priority | Rule | Route |
|---|---|---|
| 1 | Fraud keywords | 🔍 Investigation |
| 2 | Missing fields | 📋 Manual Review |
| 3 | Injury claim | 🏥 Specialist |
| 4 | Damage < $25k | ⚡ Fast-track |
| 5 | Default | 📋 Manual Review |
""")
    st.divider()
    st.caption("Insurance Claims Processing Agent v1.0")

# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────
st.markdown("""
<div class="header-box">
  <h1>🛡️ Autonomous Insurance Claims Processing Agent</h1>
  <p>Upload a First Notice of Loss (FNOL) document to extract fields, detect gaps, and route the claim automatically.</p>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# FILE UPLOAD
# ─────────────────────────────────────────────
col_upload, col_demo = st.columns([3, 1])

with col_upload:
    uploaded_file = st.file_uploader(
        "Upload FNOL Document (.txt or .pdf)",
        type=["txt", "pdf"],
        help="Supports plain text (.txt) and PDF (.pdf) FNOL documents"
    )

with col_demo:
    st.markdown("<br>", unsafe_allow_html=True)
    demo_choice = st.selectbox(
        "Or load a sample:",
        ["— Select —", "sample1.txt (Fast-track)", "sample2.txt (Investigation)", "sample2.pdf (PDF/Investigation)", "sample3.txt (Manual Review)", "sample4.txt (Missing Fields)"]
    )
    load_demo = st.button("Load Sample", use_container_width=True)

# ─────────────────────────────────────────────
# RESOLVE FILE PATH
# ─────────────────────────────────────────────
file_path_to_process = None
temp_path = None

if uploaded_file:
    # Save uploaded file to a temp location
    suffix = ".pdf" if uploaded_file.name.endswith(".pdf") else ".txt"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.read())
        temp_path = tmp.name
    file_path_to_process = temp_path

elif load_demo and demo_choice != "— Select —":
    # Map display name to actual file
    demo_map = {
        "sample1.txt (Fast-track)":         "data/sample1.txt",
        "sample2.txt (Investigation)":       "data/sample2.txt",
        "sample2.pdf (PDF/Investigation)":   "data/sample2.pdf",
        "sample3.txt (Manual Review)":       "data/sample3.txt",
        "sample4.txt (Missing Fields)":      "data/sample4.txt",
    }
    file_path_to_process = demo_map.get(demo_choice)

# ─────────────────────────────────────────────
# PROCESS & DISPLAY
# ─────────────────────────────────────────────
if file_path_to_process:
    with st.spinner("Processing document…"):
        try:
            raw_text       = read_document(file_path_to_process)
            fields         = extract_fields(raw_text)
            missing        = find_missing_fields(fields)
            routing        = route_claim(fields, missing)
        except Exception as e:
            st.error(f"❌ Error processing document: {e}")
            st.stop()

    # ── ROUTE RESULT (top banner) ────────────────────────────────
    st.markdown("---")
    rcol1, rcol2 = st.columns([1, 2])

    with rcol1:
        st.markdown("**Recommended Route**")
        st.markdown(route_badge(routing["recommendedRoute"]), unsafe_allow_html=True)
        st.markdown(f"<small style='color:#6b7280'>Processed: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</small>", unsafe_allow_html=True)

    with rcol2:
        st.markdown("**Reasoning**")
        st.markdown(f'<div class="reasoning-box">{routing["reasoning"]}</div>', unsafe_allow_html=True)

    st.markdown("---")

    # ── MISSING FIELDS ALERT ─────────────────────────────────────
    if missing:
        chips = "".join(f'<span class="missing-chip">⚠ {fmt_name(f)}</span>' for f in missing)
        st.markdown(f'<div style="margin-bottom:1rem"><b>Missing / Incomplete Fields:</b><br>{chips}</div>', unsafe_allow_html=True)
    else:
        st.success("✅ All mandatory fields are present in this document.")

    # ── EXTRACTED FIELDS ─────────────────────────────────────────
    FIELD_GROUPS = {
        "📄 Policy Information": ["policy_number", "policyholder_name", "effective_dates"],
        "🗓️ Incident Information": ["incident_date", "incident_time", "incident_location", "incident_description"],
        "👥 Involved Parties": ["claimant", "third_party", "contact_details"],
        "🏠 Asset Details": ["asset_type", "asset_id", "estimated_damage"],
        "📋 Claim Details": ["claim_type", "attachments", "initial_estimate"],
    }

    num_groups = len(FIELD_GROUPS)
    group_items = list(FIELD_GROUPS.items())
    half = (num_groups + 1) // 2

    left_groups  = group_items[:half]
    right_groups = group_items[half:]

    col_l, col_r = st.columns(2)

    def render_group(group_title, field_keys, fields_dict, missing_list):
        st.markdown(f'<div class="section-title">{group_title}</div>', unsafe_allow_html=True)
        for key in field_keys:
            val = fields_dict.get(key)
            is_missing = key in missing_list

            if isinstance(val, float):
                display = f"${val:,.2f}"
            elif val:
                display = str(val)
            else:
                display = "—"

            border_color = "#ef4444" if is_missing else "#2563a8"
            label_color  = "#b91c1c" if is_missing else "#6b7280"

            st.markdown(f"""
<div class="field-card" style="border-left-color:{border_color}">
  <div class="field-label" style="color:{label_color}">{fmt_name(key)}</div>
  <div class="field-value">{display}</div>
</div>
""", unsafe_allow_html=True)

    with col_l:
        for title, keys in left_groups:
            render_group(title, keys, fields, missing)

    with col_r:
        for title, keys in right_groups:
            render_group(title, keys, fields, missing)

    # ── RAW TEXT EXPANDER ────────────────────────────────────────
    with st.expander("📄 View Raw Document Text"):
        st.text(raw_text)

    # ── JSON OUTPUT & DOWNLOAD ───────────────────────────────────
    st.markdown("---")
    output_dict = {
        "file_processed":   file_path_to_process,
        "processed_at":     datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "extractedFields":  fields,
        "missingFields":    missing,
        "recommendedRoute": routing["recommendedRoute"],
        "reasoning":        routing["reasoning"],
    }
    json_str = json.dumps(output_dict, indent=4, default=str)

    with st.expander("📦 View JSON Output"):
        st.code(json_str, language="json")

    st.download_button(
        label="⬇️ Download output.json",
        data=json_str,
        file_name="output.json",
        mime="application/json",
        use_container_width=True,
    )

    # Cleanup temp file
    if temp_path and os.path.exists(temp_path):
        os.unlink(temp_path)

else:
    # ── PLACEHOLDER WHEN NO FILE LOADED ─────────────────────────
    st.markdown("""
<div style="text-align:center; padding:3rem 1rem; color:#9ca3af;">
  <div style="font-size:4rem">📂</div>
  <div style="font-size:1.1rem; margin-top:0.5rem">Upload a FNOL document or load a sample to get started</div>
  <div style="font-size:0.9rem; margin-top:0.3rem">Supports <b>.txt</b> and <b>.pdf</b> formats</div>
</div>
""", unsafe_allow_html=True)
