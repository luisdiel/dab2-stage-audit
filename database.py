
"""
DAB2 Stage Scan Audit - Multi-User Web App
==========================================
Streamlit web application for collaborative container stage auditing.
Replaces the local HTML tool with a shared, synchronized version.

Run locally: streamlit run app.py
Deploy: Push to GitHub → connect to Streamlit Community Cloud
"""
import pytz
import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from datetime import time as dtime
from locations import LOC_AREA, ALL_LOCATIONS, AREAS, TT_BASE, PAIRS
from qr_map import load_qr_map, resolve_scan, learn_uuid
from database import get_database

# ─── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="DAB2 Stage Scan Audit",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS (dark theme similar to original) ─────────────────────────────
st.markdown("""
<style>
    /* ─── Base dark theme ─── */
    .stApp {
        background-color: #0f1a2b;
        color: #eaf0fa;
    }
    .stat-card {
        background: #1e2d47;
        border: 1px solid #2c3d5c;
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }
    .stat-number {
        font-size: 28px;
        font-weight: 800;
        font-family: 'SF Mono', Consolas, monospace;
    }
    .stat-label {
        font-size: 11px;
        color: #93a4c2;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .status-ok { color: #22c55e; }
    .status-empty { color: #64748b; }
    .status-mix { color: #f59e0b; }
    .status-pvm { color: #818cf8; }
    .status-lbl { color: #ec4899; }
    .status-qr { color: #f43f5e; }
    .claim-badge {
        background: #3b82f6;
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
    }
    .claimed-other {
        background: #ef4444;
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
    }
    
    /* ─── Sidebar dark theme ─── */
    section[data-testid="stSidebar"] {
        background-color: #17233a !important;
        border-right: 1px solid #2c3d5c;
    }
    section[data-testid="stSidebar"] * {
        color: #eaf0fa !important;
    }
    section[data-testid="stSidebar"] .stRadio label span {
        color: #93a4c2 !important;
    }
    section[data-testid="stSidebar"] .stSelectbox > div > div {
        background-color: #1e2d47 !important;
        border-color: #2c3d5c !important;
    }
    
    /* ─── Inputs dark ─── */
    input, .stTextInput input, .stSelectbox > div > div {
        background-color: #1e2d47 !important;
        border: 2px solid #2c3d5c !important;
        color: #eaf0fa !important;
        border-radius: 10px !important;
    }
    input:focus, .stTextInput input:focus {
        border-color: #3b82f6 !important;
    }
    
    /* ─── Metric cards ─── */
    div[data-testid="stMetric"] {
        background: #1e2d47;
        border: 1px solid #2c3d5c;
        border-radius: 12px;
        padding: 12px;
    }
    div[data-testid="stMetric"] label {
        color: #93a4c2 !important;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #eaf0fa !important;
        font-family: 'SF Mono', Consolas, monospace !important;
    }
    
    /* ─── Buttons ─── */
    .stButton > button[kind="primary"] {
        background: #22c55e !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 12px 16px !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #16a34a !important;
    }
    .stButton > button[kind="secondary"],
    .stButton > button:not([kind="primary"]) {
        background: #64748b !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 12px 16px !important;
    }
    .stButton > button[kind="secondary"]:hover,
    .stButton > button:not([kind="primary"]):hover {
        background: #475569 !important;
    }
    
    /* ─── Tabs ─── */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #17233a;
        border-radius: 10px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        color: #93a4c2 !important;
    }
    .stTabs [aria-selected="true"] {
        color: #3b82f6 !important;
    }
    
    /* ─── Progress bar ─── */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #22c55e, #3b82f6) !important;
    }
    
    /* ─── Header area ─── */
    header[data-testid="stHeader"] {
        background-color: #0f1a2b !important;
    }
    
    /* ─── Dataframe/tables ─── */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)

# ─── Initialize Database ─────────────────────────────────────────────────────
@st.cache_resource
def init_db():
    return get_database()

db = init_db()

# ─── Load QR Map ─────────────────────────────────────────────────────────────
if "qr_map" not in st.session_state:
    st.session_state.qr_map = load_qr_map()

# ─── Session State Initialization ────────────────────────────────────────────
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "auditor_name" not in st.session_state:
    st.session_state.auditor_name = ""
if "current_location" not in st.session_state:
    st.session_state.current_location = None
if "flags" not in st.session_state:
    st.session_state.flags = {"mix": False, "pvm": False, "lbl": False}
if "input_counter" not in st.session_state:
    st.session_state.input_counter = 0

# ─── Login Screen ────────────────────────────────────────────────────────────
if not st.session_state.logged_in:
    st.markdown("# 📦 DAB2 — Container Stage Scan Audit")
    st.markdown("### Multi-User Edition")
    st.markdown("---")
    st.markdown("Enter your name or badge to get started:")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        name = st.text_input("Your Name / Login", placeholder="e.g., Luis D. or badge ID", 
                            label_visibility="collapsed")
    with col2:
        if st.button("🚀 Start Auditing", type="primary", use_container_width=True):
            if name.strip():
                st.session_state.auditor_name = name.strip()
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Please enter your name or badge ID")
    
    st.markdown("---")
    st.info("💡 This is the shared version — all auditors see the same data in real-time. "
            "No more duplicate areas!")
    st.stop()

# ─── Sidebar: Session Config ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"### 👤 {st.session_state.auditor_name}")
    st.markdown("---")
    
    # Shift selection
    st.markdown("**Shift**")
    shift = st.radio("Shift", ["FHD", "FHN", "BHD", "BHN"], 
                     horizontal=True, label_visibility="collapsed")
    
    # Date
    audit_date = st.date_input("Audit Date", value=date.today())
    audit_date_str = audit_date.strftime("%Y-%m-%d")
    
    # Period (free selection - no schedule restrictions)
    st.markdown("**Period**")
    period = st.radio("Period", ["P1", "P2", "P3"], 
                      horizontal=True, label_visibility="collapsed",
                      key="period_radio")

    st.markdown("---")
    
    # Area claim system
    st.markdown("### 🔒 Claim an Area")
    st.markdown("*Prevents others from auditing the same zone*")
    
    claims = db.get_claims(shift, audit_date_str)
    
    selected_area = st.selectbox("Select Area to Claim", 
                                 ["(None)"] + AREAS)
    
    if selected_area != "(None)":
        if selected_area in claims:
            claimer = claims[selected_area]["auditor"]
            if claimer == st.session_state.auditor_name:
                st.success(f"✅ You have this area claimed")
                if st.button("Release Area"):
                    db.release_area(selected_area, shift, audit_date_str, 
                                   st.session_state.auditor_name)
                    st.rerun()
            else:
                st.error(f"⛔ Claimed by: {claimer}")
        else:
            if st.button("🔒 Claim Area", type="primary"):
                success = db.claim_area(selected_area, shift, audit_date_str,
                                       st.session_state.auditor_name)
                if success:
                    st.success("Area claimed!")
                    st.rerun()
                else:
                    st.error("Could not claim — someone else got it first")
    
    # Show active claims
    if claims:
        st.markdown("**Active Claims:**")
        for area, info in claims.items():
            emoji = "🟢" if info["auditor"] == st.session_state.auditor_name else "🔴"
            st.markdown(f"{emoji} **{area}** — {info['auditor']}")
    
    st.markdown("---")
    if st.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.session_state.auditor_name = ""
        st.rerun()

# ─── Load Audit Data ─────────────────────────────────────────────────────────
audits = db.get_audits(shift, audit_date_str)

# ─── Main Content ────────────────────────────────────────────────────────────
st.markdown("# 📦 DAB2 — Container Stage Scan Audit")
st.markdown(f"**{shift}** · {audit_date_str} · **{period}** · Auditor: **{st.session_state.auditor_name}**")

# ─── Progress Overview ────────────────────────────────────────────────────────
total_locations = len(ALL_LOCATIONS)
audited = len([k for k, v in audits.items() if v.get("status")])
occupied = len([k for k, v in audits.items() if v.get("status") == "Occupied"])
empty = len([k for k, v in audits.items() if v.get("status") == "Empty"])
mix_count = len([k for k, v in audits.items() if v.get("mix")])
pvm_count = len([k for k, v in audits.items() if v.get("pvm")])
lbl_count = len([k for k, v in audits.items() if v.get("lbl")])
qr_count = len([k for k, v in audits.items() if v.get("qr_issue")])

progress = audited / total_locations if total_locations > 0 else 0
st.progress(progress, text=f"Progress: {audited}/{total_locations} locations ({progress*100:.1f}%)")

col1, col2, col3, col4, col5, col6, col7 = st.columns(7)
col1.metric("Audited", audited)
col2.metric("Occupied", occupied)
col3.metric("Empty", empty)
col4.metric("Mix Match", mix_count)
col5.metric("PVM", pvm_count)
col6.metric("Label", lbl_count)
col7.metric("QR Fix", qr_count)

st.markdown("---")

# ─── Audit Input Section ──────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🔍 Scan & Audit", "📊 By Area", "📋 By Period", "⬇️ Export", "📅 History"])

with tab1:
    st.markdown("### Step 1 — Select or Type Location")
    
    col_loc, col_jump = st.columns([3, 1])
    
    with col_loc:
        # Location input - supports both STG-ID and QR UUID scan
        location_input = st.text_input(
            "Scan QR or type STG-ID",
            placeholder="Scan QR code or type STG-110-1...",
            key=f"loc_input_{st.session_state.input_counter}",
            help="Scan a location QR code (UUID will auto-resolve) or type a STG-ID directly"
        )
    
    with col_jump:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("⏭️ Next Un-audited", use_container_width=True):
            # Find next un-audited location
            for loc in ALL_LOCATIONS:
                if loc not in audits or not audits[loc].get("status"):
                    st.session_state.current_location = loc
                    st.rerun()
                    break
            else:
                st.success("🎉 All locations audited!")
    
    # Resolve the input (QR UUID or direct STG-ID)
    if location_input:
        resolved, source = resolve_scan(location_input, st.session_state.qr_map)
        
        if source == 'direct':
            # Direct STG-ID typed
            if resolved in LOC_AREA:
                st.session_state.current_location = resolved
            else:
                st.error(f"❌ '{resolved}' is not a recognized STG location")
                st.session_state.current_location = None
        elif source == 'qr_map':
            # UUID resolved from QR map
            st.session_state.current_location = resolved
            st.info(f"🔗 QR resolved → **{resolved}**")
        elif source == 'unknown':
            # Unknown UUID - offer to learn it
            st.warning(f"⚠️ Unknown QR UUID: `{location_input.strip().upper()}`")
            learn_stg = st.selectbox("Map this QR to which location?", [""] + ALL_LOCATIONS, key="learn_select")
            if learn_stg and st.button("💾 Save QR Mapping", type="primary"):
                st.session_state.qr_map = learn_uuid(location_input, learn_stg, st.session_state.qr_map)
                st.session_state.current_location = learn_stg
                st.toast(f"✅ Learned: QR → {learn_stg}")
                st.rerun()

    current_loc = st.session_state.current_location
    
    if current_loc and current_loc in LOC_AREA:
        area = LOC_AREA[current_loc]
        
        # Check if area is claimed by someone else
        area_claimed_by_other = False
        if area in claims and claims[area]["auditor"] != st.session_state.auditor_name:
            st.warning(f"⚠️ This area ({area}) is claimed by **{claims[area]['auditor']}**. "
                      "You can still audit but coordinate to avoid duplicates.")
            area_claimed_by_other = True
        
        # Show location info
        already_audited = current_loc in audits and audits[current_loc].get("status")
        status_text = f" — ⚠️ Already audited ({audits[current_loc]['status']})" if already_audited else ""
        
        st.success(f"📍 **{current_loc}** — {area}{status_text}")
        
        # Trouble Tool link for location
        tt_loc_url = TT_BASE + current_loc
        st.markdown(f"[🔎 Look up this location in Trouble Tool]({tt_loc_url})")
        
        # QR Issue flag
        qr_flagged = current_loc in audits and audits[current_loc].get("qr_issue")
        if st.checkbox("🏷️ Flag: Location QR Missing / Broken", value=qr_flagged, key="qr_flag"):
            if not qr_flagged:
                db.flag_qr_issue(current_loc, shift, audit_date_str, 
                               st.session_state.auditor_name)
                st.toast("QR flagged for replacement!")
        
        st.markdown("---")
        st.markdown("### Step 2 — Container & Flags")
        
        container_id = st.text_input("Scan / Type Container ID", 
                                     placeholder="Scan container barcode",
                                     key=f"container_input_{st.session_state.input_counter}")
        
        # Auto-open Trouble Tool when container is scanned
        if container_id:
            tt_url = TT_BASE + container_id
            # JavaScript auto-open in new tab
            st.components.v1.html(
                f"""
                <script>
                    window.open("{tt_url}", "_blank");
                </script>
                """,
                height=0
            )
            st.markdown(f"🔎 [Trouble Tool opened for **{container_id}**]({tt_url})")
        
        # Flag toggles
        st.markdown("**Flags:**")
        flag_cols = st.columns(3)
        with flag_cols[0]:
            mix_flag = st.checkbox("🔶 MIX MATCH", key=f"mix_flag_{st.session_state.input_counter}")
        with flag_cols[1]:
            pvm_flag = st.checkbox("🟣 PVM", key=f"pvm_flag_{st.session_state.input_counter}")
        with flag_cols[2]:
            lbl_flag = st.checkbox("🩷 LABEL PROBLEM", key=f"lbl_flag_{st.session_state.input_counter}")
        
        # Action buttons
        st.markdown("---")
        btn_cols = st.columns(2)
        
        with btn_cols[0]:
            if st.button("✅ Confirm & Next", type="primary", use_container_width=True):
                if not container_id:
                    st.error("Scan a container first!")
                else:
                    db.save_audit(
                        location=current_loc,
                        shift=shift,
                        audit_date=audit_date_str,
                        period=period,
                        status="Occupied",
                        container=container_id,
                        mix=mix_flag,
                        pvm=pvm_flag,
                        lbl=lbl_flag,
                        qr_issue=st.session_state.get("qr_flag", False),
                        auditor=st.session_state.auditor_name
                    )
                    flags_text = []
                    if mix_flag: flags_text.append("MIX")
                    if pvm_flag: flags_text.append("PVM")
                    if lbl_flag: flags_text.append("LABEL")
                    extra = f" [{'/'.join(flags_text)}]" if flags_text else ""
                    st.toast(f"✅ Saved {current_loc}{extra}")
                    st.session_state.current_location = None
                    st.session_state.input_counter += 1
                    st.rerun()
        
        with btn_cols[1]:
            if st.button("⬜ Mark Empty", use_container_width=True):
                db.save_audit(
                    location=current_loc,
                    shift=shift,
                    audit_date=audit_date_str,
                    period=period,
                    status="Empty",
                    container="",
                    mix=False,
                    pvm=False,
                    lbl=False,
                    qr_issue=st.session_state.get("qr_flag", False),
                    auditor=st.session_state.auditor_name
                )
                st.toast(f"✅ {current_loc} marked Empty")
                st.session_state.current_location = None
                st.session_state.input_counter += 1
                st.rerun()
    
    elif current_loc:
        st.error(f"❌ '{current_loc}' is not a recognized location")
    else:
        st.info("👆 Select a location above or click 'Next Un-audited' to start")

# ─── By Area Tab ──────────────────────────────────────────────────────────────
with tab2:
    st.markdown("### Progress by Area")
    
    area_data = []
    for area_name in AREAS:
        locs_in_area = [loc for loc in ALL_LOCATIONS if LOC_AREA[loc] == area_name]
        total = len(locs_in_area)
        aud = len([l for l in locs_in_area if l in audits and audits[l].get("status")])
        occ = len([l for l in locs_in_area if l in audits and audits[l].get("status") == "Occupied"])
        emp = len([l for l in locs_in_area if l in audits and audits[l].get("status") == "Empty"])
        mx = len([l for l in locs_in_area if l in audits and audits[l].get("mix")])
        pv = len([l for l in locs_in_area if l in audits and audits[l].get("pvm")])
        lb = len([l for l in locs_in_area if l in audits and audits[l].get("lbl")])
        qr = len([l for l in locs_in_area if l in audits and audits[l].get("qr_issue")])
        
        # Check claim
        claim_info = ""
        if area_name in claims:
            claim_info = claims[area_name]["auditor"]
        
        area_data.append({
            "Area": area_name,
            "Audited": f"{aud}/{total}",
            "Progress": f"{(aud/total*100):.0f}%",
            "Occupied": occ,
            "Empty": emp,
            "Mix": mx,
            "PVM": pv,
            "Label": lb,
            "QR Fix": qr,
            "Claimed By": claim_info
        })
    
    df_areas = pd.DataFrame(area_data)
    st.dataframe(df_areas, use_container_width=True, hide_index=True)

# ─── By Period Tab ────────────────────────────────────────────────────────────
with tab3:
    st.markdown("### Progress by Period")
    
    period_data = []
    for p in ["P1", "P2", "P3"]:
        p_audits = {k: v for k, v in audits.items() if v.get("period") == p}
        period_data.append({
            "Period": p,
            "Audited": len(p_audits),
            "Occupied": len([v for v in p_audits.values() if v.get("status") == "Occupied"]),
            "Empty": len([v for v in p_audits.values() if v.get("status") == "Empty"]),
            "Mix": len([v for v in p_audits.values() if v.get("mix")]),
            "PVM": len([v for v in p_audits.values() if v.get("pvm")]),
            "QR Fix": len([v for v in p_audits.values() if v.get("qr_issue")])
        })
    
    # Full shift total
    period_data.append({
        "Period": "FULL SHIFT",
        "Audited": audited,
        "Occupied": occupied,
        "Empty": empty,
        "Mix": mix_count,
        "PVM": pvm_count,
        "QR Fix": qr_count
    })
    
    df_period = pd.DataFrame(period_data)
    st.dataframe(df_period, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.markdown("### Recent Scans")
    
    # Show last 15 scans
    recent = sorted(
        [(k, v) for k, v in audits.items() if v.get("status")],
        key=lambda x: x[1].get("timestamp", ""),
        reverse=True
    )[:15]
    
    if recent:
        recent_data = []
        for loc, rec in recent:
            flags = []
            if rec.get("mix"): flags.append("🔶 MIX")
            if rec.get("pvm"): flags.append("🟣 PVM")
            if rec.get("lbl"): flags.append("🩷 LABEL")
            if rec.get("qr_issue"): flags.append("🔴 QR")
            
            recent_data.append({
                "Location": loc,
                "Status": rec.get("status", ""),
                "Container": rec.get("container", ""),
                "Flags": " ".join(flags),
                "Auditor": rec.get("auditor", ""),
                "Time": rec.get("timestamp", "")[:19]
            })
        
        df_recent = pd.DataFrame(recent_data)
        st.dataframe(df_recent, use_container_width=True, hide_index=True)
    else:
        st.info("No scans recorded yet.")

# ─── Export Tab ───────────────────────────────────────────────────────────────
with tab4:
    st.markdown("### Export Audit Data")
    
    if audits:
        # Build export dataframe
        export_rows = []
        for loc in ALL_LOCATIONS:
            rec = audits.get(loc, {})
            export_rows.append({
                "Location": loc,
                "Area": LOC_AREA[loc],
                "Shift": rec.get("shift", shift),
                "Audit_Date": rec.get("audit_date", audit_date_str),
                "Period": rec.get("period", ""),
                "Status": rec.get("status", ""),
                "Container_ID": rec.get("container", ""),
                "Mix_Match": "Y" if rec.get("mix") else "",
                "PVM": "Y" if rec.get("pvm") else "",
                "Label_Problem": "Y" if rec.get("lbl") else "",
                "QR_Needs_Replacement": "Y" if rec.get("qr_issue") else "",
                "Auditor": rec.get("auditor", ""),
                "Timestamp": rec.get("timestamp", ""),
                "TroubleTool_URL": TT_BASE + rec.get("container", "") if rec.get("container") else ""
            })
        
        df_export = pd.DataFrame(export_rows)
        
        # Preview
        st.dataframe(df_export[df_export["Status"] != ""].head(20), 
                    use_container_width=True, hide_index=True)
        
        # Download button
        csv = df_export.to_csv(index=False)
        filename = f"DAB2_stage_audit_{shift}_{audit_date_str}.csv"
        st.download_button(
            "⬇️ Download Full CSV",
            csv,
            filename,
            "text/csv",
            use_container_width=True
        )
        
        # Stats summary
        st.markdown("---")
        st.markdown(f"**Summary:** {audited} of {total_locations} locations audited "
                   f"({progress*100:.1f}%) | {occupied} occupied | {empty} empty")
    else:
        st.info("No audit data to export yet. Start scanning!")
    
    st.markdown("---")
    st.markdown("### 🗑️ Clear Data")
    st.warning("⚠️ This will clear ALL audit data for this shift/date. QR mappings are preserved.")
    if st.button("🗑️ Clear All Audit Data", type="secondary"):
        # For local DB, this clears the data
        if hasattr(db, 'data'):
            key = f"{audit_date_str}_{shift}"
            if key in db.data["audits"]:
                db.data["audits"][key] = {}
                db._save()
                st.toast("Audit data cleared!")
                st.rerun()

# ─── History Tab ──────────────────────────────────────────────────────────────
with tab5:
    st.markdown("### 📅 Audit History")
    st.markdown("Search and review past audit records across all shifts and dates.")
    
    # Filters
    hist_col1, hist_col2, hist_col3 = st.columns(3)
    
    with hist_col1:
        date_range = st.date_input(
            "Date Range",
            value=(date.today() - timedelta(days=7), date.today()),
            key="history_date_range"
        )
    
    with hist_col2:
        hist_shift = st.selectbox("Shift", ["All", "FHD", "FHN", "BHD", "BHN"], 
                                  key="history_shift")
    
    with hist_col3:
        # Get list of auditors
        try:
            auditors_list = db.get_auditors_list()
        except Exception:
            auditors_list = []
        hist_auditor = st.selectbox("Auditor", ["All"] + auditors_list, 
                                    key="history_auditor")
    
    # Search button
    if st.button("🔍 Search History", type="primary", use_container_width=True):
        # Handle date range
        if isinstance(date_range, tuple) and len(date_range) == 2:
            date_from = date_range[0].strftime("%Y-%m-%d")
            date_to = date_range[1].strftime("%Y-%m-%d")
        else:
            date_from = date_range.strftime("%Y-%m-%d") if hasattr(date_range, 'strftime') else str(date_range)
            date_to = date_from
        
        # Query history
        try:
            history_data = db.get_history(
                date_from=date_from,
                date_to=date_to,
                shift_filter=hist_shift,
                auditor_filter=hist_auditor
            )
            st.session_state.history_results = history_data
            st.session_state.history_date_from = date_from
            st.session_state.history_date_to = date_to
        except Exception as e:
            st.error(f"Error loading history: {str(e)}")
            st.session_state.history_results = []
    
    # Display results
    if "history_results" in st.session_state and st.session_state.history_results:
        history_data = st.session_state.history_results
        
        st.markdown("---")
        
        # Summary metrics
        st.markdown("#### Summary")
        sum_col1, sum_col2, sum_col3, sum_col4, sum_col5 = st.columns(5)
        
        total_records = len(history_data)
        total_occupied = len([r for r in history_data if r.get("status") == "Occupied"])
        total_empty = len([r for r in history_data if r.get("status") == "Empty"])
        total_mix = len([r for r in history_data if r.get("mix_match")])
        total_issues = total_mix + len([r for r in history_data if r.get("pvm")]) + \
                       len([r for r in history_data if r.get("label_problem")]) + \
                       len([r for r in history_data if r.get("qr_issue")])
        
        sum_col1.metric("Total Records", total_records)
        sum_col2.metric("Occupied", total_occupied)
        sum_col3.metric("Empty", total_empty)
        sum_col4.metric("Mix Match", total_mix)
        sum_col5.metric("Total Issues", total_issues)
        
        st.markdown("---")
        
        # Daily breakdown
        st.markdown("#### Daily Breakdown")
        
        # Group by date
        daily_summary = {}
        for record in history_data:
            d = record.get("audit_date", "Unknown")
            if d not in daily_summary:
                daily_summary[d] = {"date": d, "total": 0, "occupied": 0, 
                                    "empty": 0, "mix": 0, "pvm": 0, 
                                    "label": 0, "qr": 0, "auditors": set()}
            daily_summary[d]["total"] += 1
            if record.get("status") == "Occupied":
                daily_summary[d]["occupied"] += 1
            elif record.get("status") == "Empty":
                daily_summary[d]["empty"] += 1
            if record.get("mix_match"):
                daily_summary[d]["mix"] += 1
            if record.get("pvm"):
                daily_summary[d]["pvm"] += 1
            if record.get("label_problem"):
                daily_summary[d]["label"] += 1
            if record.get("qr_issue"):
                daily_summary[d]["qr"] += 1
            if record.get("auditor"):
                daily_summary[d]["auditors"].add(record["auditor"])
        
        daily_rows = []
        for d in sorted(daily_summary.keys(), reverse=True):
            info = daily_summary[d]
            daily_rows.append({
                "Date": info["date"],
                "Total Audited": info["total"],
                "Occupied": info["occupied"],
                "Empty": info["empty"],
                "Mix": info["mix"],
                "PVM": info["pvm"],
                "Label": info["label"],
                "QR Fix": info["qr"],
                "Auditors": ", ".join(sorted(info["auditors"]))
            })
        
        df_daily = pd.DataFrame(daily_rows)
        st.dataframe(df_daily, use_container_width=True, hide_index=True)
        
        st.markdown("---")
        
        # Detailed records (expandable)
        st.markdown("#### Detailed Records")
        
        detail_rows = []
        for record in history_data:
            flags = []
            if record.get("mix_match"): flags.append("🔶 MIX")
            if record.get("pvm"): flags.append("🟣 PVM")
            if record.get("label_problem"): flags.append("🩷 LABEL")
            if record.get("qr_issue"): flags.append("🔴 QR")
            
            detail_rows.append({
                "Date": record.get("audit_date", ""),
                "Shift": record.get("shift", ""),
                "Period": record.get("period", ""),
                "Location": record.get("location", ""),
                "Status": record.get("status", ""),
                "Container": record.get("container", ""),
                "Flags": " ".join(flags),
                "Auditor": record.get("auditor", ""),
                "Time": str(record.get("created_at", ""))[:19]
            })
        
        df_detail = pd.DataFrame(detail_rows)
        st.dataframe(df_detail, use_container_width=True, hide_index=True, 
                    height=400)
        
        # Export history
        st.markdown("---")
        csv_history = df_detail.to_csv(index=False)
        date_from = st.session_state.get("history_date_from", "")
        date_to = st.session_state.get("history_date_to", "")
        st.download_button(
            "⬇️ Download History CSV",
            csv_history,
            f"DAB2_audit_history_{date_from}_to_{date_to}.csv",
            "text/csv",
            use_container_width=True
        )
    
    elif "history_results" in st.session_state:
        st.info("No records found for the selected filters. Try a different date range.")
    else:
        st.info("👆 Select a date range and click 'Search History' to view past audits.")

