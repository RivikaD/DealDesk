import streamlit as st
import datetime
import uuid
import re
import pandas as pd

st.set_page_config(
    page_title="DealDesk — AJ Financial",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Dark palette ──────────────────────────────────────────────────────────────
BG        = "#0D0D12"       # page background
SURFACE   = "#151519"       # card / panel surface
SURFACE2  = "#1C1C23"       # elevated surface
BORDER    = "#2A2A35"       # subtle border
BORDER2   = "#3A3A48"       # stronger border
TEXT      = "#E2E2E8"       # primary text
SUBTEXT   = "#8888A0"       # secondary text
MUTED     = "#55556A"       # muted / disabled
RED       = "#E8284A"       # danger / high priority
RED_BG    = "#2A0D14"       # red wash
AMBER     = "#E09040"       # warning / aging
AMBER_BG  = "#251A08"       # amber wash
GREEN     = "#3DBA7C"       # success / healthy
GREEN_BG  = "#0A1F14"       # green wash
BLUE      = "#5B8EF0"       # accent
SIDEBAR   = "#0A0A0E"       # sidebar bg
# ─────────────────────────────────────────────────────────────────────────────

STAGES = [
    {"id": "discussion_ongoing", "label": "Discussion Ongoing"},
    {"id": "closed",             "label": "Closed"},
    {"id": "not_interested",     "label": "Not Interested"},
]
STAGE_LABEL = {s["id"]: s["label"] for s in STAGES}

RELATIONSHIP_TYPES = ["Individual", "Business", "NRI"]
LEAD_SOURCES = ["Existing client", "Self leads", "Calling"]
OWNERS = ["Rivika Dsilva", "Achint Jain", "Drishti", "Samraddhi", "Achal", "Tarun Ghore", "Unassigned"]
PRODUCTS = [
    "MF SIP", "MF LUMPSUM", "INSURANCE - TERM", "INSURANCE - TRADITIONAL",
    "INSURANCE - ULIP", "HEALTH INSURANCE", "SIF", "AIF", "PMS", "Others",
]
NEXT_ACTIONS = [
    "Initial Call", "Schedule Meeting", "Follow-up", "Share Proposal",
    "Awaiting Response", "Decision Pending",
]

DOCUMENT_TEMPLATES = {
    "Individual":          ["PAN Card","Aadhaar Card","Address Proof","Bank Statement","Photograph","Risk Profile Form"],
    "Family":              ["PAN Cards (all members)","Aadhaar Cards","Address Proof","Family Declaration","Bank Statements"],
    "HUF":                 ["HUF PAN Card","HUF Deed","Karta Identity Proof","Bank Statement","Coparcener Details"],
    "Business":            ["Business PAN","Registration Certificate","Proprietorship / Partnership Proof","Bank Statement","Authorised Signatory ID"],
    "Private Limited":     ["Certificate of Incorporation","Company PAN","MOA & AOA","Board Resolution","Director KYC","Bank Statement"],
    "NRI":                 ["Passport Copy","Visa / Residence Permit","Overseas Address Proof","PIS Permission (if applicable)","NRE/NRO Bank Statement"],
    "Corporate":           ["Company PAN","Registration Certificate","Authorised Signatory List","Bank Statement"],
    "Professional Referral":[],
    "Other":               ["PAN Card","Address Proof"],
}

# ── CSS injection ─────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=Inter:wght@400;500;600;700&display=swap');

/* ── Reset / Base ── */
*, *::before, *::after { box-sizing: border-box; }

html, body, [data-testid="stAppViewContainer"],
[data-testid="stMain"], .main, .block-container {
    background-color: #0D0D12 !important;
    color: #E2E2E8 !important;
    font-family: 'Inter', sans-serif !important;
}

.block-container { padding: 2rem 2.5rem !important; max-width: 100% !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background-color: #0A0A0E !important;
    border-right: 1px solid #2A2A35 !important;
}
[data-testid="stSidebar"] * { color: #E2E2E8 !important; }
[data-testid="stSidebar"] .stRadio label {
    color: #8888A0 !important;
    font-size: 0.88rem !important;
    padding: 7px 12px !important;
    border-radius: 6px !important;
    transition: all 0.15s !important;
}
[data-testid="stSidebar"] .stRadio label:hover { background: #1C1C23 !important; color: #E2E2E8 !important; }
[data-testid="stSidebar"] [data-baseweb="radio"] [aria-checked="true"] + div { color: #FFFFFF !important; }

/* ── Headings ── */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Fraunces', serif !important;
    color: #E2E2E8 !important;
    font-weight: 500 !important;
}

/* ── Metrics ── */
[data-testid="stMetricValue"] {
    font-family: 'Fraunces', serif !important;
    font-size: 2rem !important;
    font-weight: 600 !important;
    color: #E2E2E8 !important;
}
[data-testid="stMetricLabel"] { color: #8888A0 !important; font-size: 0.78rem !important; }
[data-testid="metric-container"] {
    background: #151519 !important;
    border: 1px solid #2A2A35 !important;
    border-radius: 10px !important;
    padding: 14px 16px !important;
}

/* ── Buttons ── */
.stButton > button {
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    transition: all 0.15s !important;
}
.stButton > button[kind="primary"] {
    background: #E8284A !important;
    border-color: #E8284A !important;
    color: #fff !important;
}
.stButton > button[kind="primary"]:hover {
    background: #c41f3b !important;
    border-color: #c41f3b !important;
}
.stButton > button[kind="secondary"] {
    background: #1C1C23 !important;
    border-color: #2A2A35 !important;
    color: #E2E2E8 !important;
}
.stButton > button[kind="secondary"]:hover { border-color: #5B8EF0 !important; }

/* ── Inputs / Selects ── */
.stTextInput input, .stSelectbox select,
.stTextArea textarea, .stNumberInput input,
[data-baseweb="input"] input, [data-baseweb="select"] div,
[data-baseweb="textarea"] textarea {
    background-color: #1C1C23 !important;
    border-color: #2A2A35 !important;
    color: #E2E2E8 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
}
[data-baseweb="select"] svg { color: #8888A0 !important; }
[data-testid="stSelectbox"] label,
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label,
[data-testid="stNumberInput"] label { color: #8888A0 !important; font-size: 0.82rem !important; }

/* ── DataFrames ── */
[data-testid="stDataFrame"] {
    border: 1px solid #2A2A35 !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}

/* ── Progress ── */
.stProgress > div > div > div { background-color: #3DBA7C !important; }
.stProgress > div > div { background-color: #1C1C23 !important; border-radius: 99px !important; }

/* ── Dividers ── */
hr { border: none !important; border-top: 1px solid #2A2A35 !important; margin: 1.5rem 0 !important; }

/* ── Custom classes ── */
.dd-card {
    background: #151519;
    border: 1px solid #2A2A35;
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 12px;
    transition: border-color 0.15s, box-shadow 0.15s;
}
.dd-card:hover { border-color: #3A3A48; box-shadow: 0 4px 20px rgba(0,0,0,0.35); }

.dd-list-item {
    background: #151519;
    border: 1px solid #2A2A35;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
}

.dd-badge {
    display: inline-flex;
    align-items: center;
    padding: 3px 9px;
    border-radius: 5px;
    font-size: 0.7rem;
    font-weight: 700;
    font-family: 'Inter', sans-serif;
    letter-spacing: 0.02em;
}

.dd-empty {
    text-align: center;
    padding: 32px 20px;
    border: 1px dashed #2A2A35;
    border-radius: 10px;
    background: #0F0F14;
}

.dd-section-sub {
    color: #8888A0;
    font-size: 0.88rem;
    margin-top: -10px;
    margin-bottom: 1.4rem;
}

.dd-pipeline-header {
    background: #151519;
    border: 1px solid #2A2A35;
    border-radius: 8px;
    padding: 8px 10px;
    margin-bottom: 10px;
}

.dd-timeline-item {
    border-left: 2px solid #2A2A35;
    padding-left: 12px;
    margin-bottom: 12px;
}

.dd-next-action {
    background: #1C1C23;
    border: 1px solid #2A2A35;
    border-left: 3px solid #5B8EF0;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 20px;
}

[data-testid="stContainer"] {
    background: #151519 !important;
    border-color: #2A2A35 !important;
}
</style>
""", unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
def iso(offset_days=0):
    return (datetime.date.today() + datetime.timedelta(days=offset_days)).isoformat()

def days_between(date_str):
    return (datetime.date.today() - datetime.datetime.strptime(date_str, "%Y-%m-%d").date()).days

def stage_age_status(days):
    if days <= 4:  return {"label": "Fresh",  "tone": "fresh"}
    if days <= 10: return {"label": "Aging",  "tone": "aging"}
    return             {"label": "Stale",  "tone": "stale"}

def tone_color(tone): return RED if tone=="stale" else AMBER if tone=="aging" else SUBTEXT
def tone_bg(tone):    return RED_BG if tone=="stale" else AMBER_BG if tone=="aging" else SURFACE2

def format_value(v):
    if not v: return None
    if v >= 10_000_000:
        cr = v / 10_000_000
        return "\u20b9" + (str(int(cr)) if cr == int(cr) else str(round(cr,2))) + " Cr"
    if v >= 100_000:
        lk = v / 100_000
        return "\u20b9" + (str(int(lk)) if lk == int(lk) else str(round(lk,1))) + " L"
    return "\u20b9{:,}".format(int(v))

def build_docs(rel_type, pending_count=0):
    tpl = DOCUMENT_TEMPLATES.get(rel_type, [])
    return [{"name": n, "status": "Pending" if i >= len(tpl)-pending_count else "Received"}
            for i, n in enumerate(tpl)]

def compute_health(rel):
    if rel["stage"] == "not_interested": return "At Risk"
    d = days_between(rel["lastActivity"])
    if d <= 14: return "Healthy"
    if d <= 30: return "Attention"
    return "At Risk"

def compute_priority(rel):
    score, reasons = 0, []
    lad = days_between(rel["lastActivity"])
    v = rel.get("opportunityValue") or 0
    if v >= 10_000_000: score += 30; reasons.append("high estimated value")
    elif v >= 2_500_000: score += 18; reasons.append("meaningful estimated value")
    elif v > 0: score += 8
    if rel["stage"] == "discussion_ongoing": score += 12; reasons.append("discussion in progress")
    if rel["stage"] == "closed": score = max(0, score - 10)
    if lad >= 11: score += 25; reasons.append("{} days since last activity".format(lad))
    elif lad >= 5: score += 12; reasons.append("{} days since last activity".format(lad))
    ov = [t for t in rel.get("tasks",[]) if t["status"]!="Done" and t["dueDate"]<iso()]
    if ov: score += 20; n=len(ov); reasons.append("{} overdue follow-up{}".format(n,"s" if n>1 else ""))
    if rel.get("reviewStatus")=="Overdue": score += 18; reasons.append("review overdue")
    if rel.get("isReferralSource"): score += 4
    if compute_health(rel)=="At Risk" and rel["stage"] not in ["closed","not_interested"]: score += 6
    return {"score": score, "reasons": reasons[:3]}

def priority_tier(score):
    return "High Priority" if score>=55 else "Attention" if score>=30 else "Normal"

# ── HTML component builders ───────────────────────────────────────────────────
def badge(text, color, bg):
    return '<span class="dd-badge" style="color:{c};background:{b};">{t}</span>'.format(c=color, b=bg, t=text)

def age_badge(days):
    s = stage_age_status(days)
    return badge("{} · {}d".format(s["label"], days), tone_color(s["tone"]), tone_bg(s["tone"]))

def pri_badge(score):
    tier = priority_tier(score)
    c = RED if tier=="High Priority" else AMBER if tier=="Attention" else SUBTEXT
    b = RED_BG if tier=="High Priority" else AMBER_BG if tier=="Attention" else SURFACE2
    return badge("{} · {}".format(tier, score), c, b)

def health_dot(health):
    c = GREEN if health=="Healthy" else AMBER if health=="Attention" else RED
    return '<span style="color:{c};">&#9679;</span> <span style="color:{s};font-size:0.78rem;">{h}</span>'.format(c=c, s=SUBTEXT, h=health)

def priority_card(rel):
    p   = compute_priority(rel)
    sd  = days_between(rel["stageEnteredDate"])
    vb  = badge("{} potential".format(format_value(rel["opportunityValue"])), TEXT, SURFACE2) if rel.get("opportunityValue") else ""
    reasons = ", ".join(p["reasons"])
    why = '<p style="font-size:0.73rem;color:{s};margin:8px 0 2px;">&#128308; <strong style="color:{t};">Why: </strong>{r}</p>'.format(
        s=SUBTEXT, t=TEXT, r=reasons) if reasons else ""
    task = next((t["text"] for t in rel.get("tasks",[]) if t["status"]!="Done"), "Review relationship")
    return """
<div class="dd-card">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
    <div>
      <div style="font-weight:700;color:{TEXT};font-size:0.95rem;margin-bottom:2px;">{name}</div>
      <div style="font-size:0.74rem;color:{SUB};">{typ} &middot; {stage} &middot; {own}</div>
    </div>
    {pb}
  </div>
  <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;">{vb} {ab}</div>
  {why}
  <div style="font-size:0.75rem;color:{BLUE};margin-top:8px;font-weight:600;">&#8594; {task}</div>
</div>""".format(
        TEXT=TEXT, SUB=SUBTEXT, BLUE=BLUE,
        name=rel["name"], typ=rel["type"], stage=STAGE_LABEL[rel["stage"]], own=rel["owner"],
        pb=pri_badge(p["score"]), vb=vb, ab=age_badge(sd), why=why, task=task)

def empty_state(text, sub=""):
    sub_html = '<p style="font-size:0.78rem;color:{s};margin-top:4px;">{x}</p>'.format(s=SUBTEXT, x=sub) if sub else ""
    return """
<div class="dd-empty">
  <div style="font-size:1.6rem;margin-bottom:6px;">&#10003;</div>
  <p style="font-size:0.9rem;font-weight:600;color:{TEXT};margin:0;">{text}</p>
  {sub}
</div>""".format(TEXT=TEXT, text=text, sub=sub_html)

def list_item(title, sub=""):
    sub_html = '<div style="font-size:0.73rem;color:{s};margin-top:2px;">{x}</div>'.format(s=SUBTEXT, x=sub) if sub else ""
    return """
<div class="dd-list-item">
  <div style="font-weight:600;color:{t};font-size:0.88rem;">{title}</div>
  {sub}
</div>""".format(t=TEXT, title=title, sub=sub_html)

# ── Data ──────────────────────────────────────────────────────────────────────
def make_sample_data():
    """Start with a clean CRM; no demo relationships are preloaded."""
    return []

# ── State ─────────────────────────────────────────────────────────────────────
def init_state():
    if "relationships" not in st.session_state:
        st.session_state.relationships = make_sample_data()
    for k, v in [("active_view","Today"),("selected_profile",None),("show_add",False)]:
        if k not in st.session_state:
            st.session_state[k] = v

def get_rel(rid):
    return next((r for r in st.session_state.relationships if r["id"]==rid), None)

def update_rel(rid, updates):
    for r in st.session_state.relationships:
        if r["id"]==rid: r.update(updates); break

# ═══════════════════════════════════════════════════════════════════════════════
# VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

def render_today():
    hour = datetime.datetime.now().hour
    greeting = "Good morning" if hour<12 else "Good afternoon" if hour<17 else "Good evening"
    st.markdown("<h2 style='font-family:Fraunces,serif;margin-bottom:2px;'>{}</h2>".format(greeting), unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Here\'s where AJ Financial\'s business stands today.</p>', unsafe_allow_html=True)

    rels = st.session_state.relationships
    active = [r for r in rels if r["stage"]!="not_interested"]
    enriched = sorted([{"r":r,"p":compute_priority(r)} for r in active], key=lambda x:x["p"]["score"], reverse=True)
    attention = [e for e in enriched if e["p"]["score"]>=30]
    total_val = sum(r.get("opportunityValue") or 0 for r in rels)
    overdue_tasks = [{"t":t,"rel":r} for r in rels for t in r["tasks"] if t["status"]!="Done" and t["dueDate"]<iso()]
    proposals   = [r for r in rels if r.get("proposalStatus")=="Awaiting Decision"]
    stale_count = len([r for r in active if days_between(r["stageEnteredDate"])>10])
    reviews_due = [r for r in rels if r.get("reviewStatus")=="Overdue"]
    doc_blockers= [r for r in rels if r["stage"]=="closed" and any(d["status"]=="Pending" for d in r["documents"])]

    cols = st.columns(6, gap="small")
    kpis = [
        ("Need attention", len(attention)),
        ("Potential opportunity", format_value(total_val) or "\u20b90"),
        ("Overdue follow-ups", len(overdue_tasks)),
        ("Proposals pending", len(proposals)),
        ("Stale opportunities", stale_count),
        ("Reviews overdue", len(reviews_due)),
    ]
    for col, (label, value) in zip(cols, kpis):
        col.metric(label, value)

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("<h3 style='font-family:Fraunces,serif;'>Where should I focus today?</h3>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Ranked by what actually needs a human decision \u2014 not just recency.</p>', unsafe_allow_html=True)

    if not attention:
        st.markdown(empty_state("Nothing urgent right now.", "Every relationship is on track."), unsafe_allow_html=True)
    else:
        left, right = st.columns(2, gap="medium")
        for i, item in enumerate(attention[:8]):
            col = left if i%2==0 else right
            with col:
                st.markdown(priority_card(item["r"]), unsafe_allow_html=True)
                if st.button("Open profile \u2197", key="today_open_{}".format(item["r"]["id"]), use_container_width=True):
                    st.session_state.selected_profile = item["r"]["id"]
                    st.rerun()

    st.markdown("<hr>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3, gap="medium")

    with col1:
        st.markdown('<h4 style="font-family:Fraunces,serif;color:{};margin-bottom:12px;">&#9203; Overdue follow-ups</h4>'.format(TEXT), unsafe_allow_html=True)
        if not overdue_tasks:
            st.markdown(empty_state("No overdue follow-ups."), unsafe_allow_html=True)
        else:
            for ot in overdue_tasks:
                st.markdown(list_item(ot["t"]["text"], "{} &middot; {}".format(ot["rel"]["name"], ot["t"]["owner"])), unsafe_allow_html=True)

    with col2:
        st.markdown('<h4 style="font-family:Fraunces,serif;color:{};margin-bottom:12px;">&#128337; Reviews due</h4>'.format(TEXT), unsafe_allow_html=True)
        if not reviews_due:
            st.markdown(empty_state("No reviews overdue.", "Your active clients are current."), unsafe_allow_html=True)
        else:
            for r in reviews_due:
                st.markdown(list_item(r["name"], "{} &middot; Owner: {}".format(r["type"], r["owner"])), unsafe_allow_html=True)

    with col3:
        st.markdown('<h4 style="font-family:Fraunces,serif;color:{};margin-bottom:12px;">&#128196; Documentation blockers</h4>'.format(TEXT), unsafe_allow_html=True)
        if not doc_blockers:
            st.markdown(empty_state("No pending documentation.", "Documentation is up to date."), unsafe_allow_html=True)
        else:
            for r in doc_blockers:
                p = sum(1 for d in r["documents"] if d["status"]=="Pending")
                st.markdown(list_item(r["name"], "{} doc{} pending".format(p,"s" if p>1 else "")), unsafe_allow_html=True)


def render_growth():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Growth</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">How AJ Financial is growing \u2014 and where it\'s getting stuck.</p>', unsafe_allow_html=True)

    rels   = st.session_state.relationships
    active = [r for r in rels if r["stage"]!="not_interested"]
    total_val = sum(r.get("opportunityValue") or 0 for r in active)
    high_pri  = [r for r in active if compute_priority(r)["score"]>=55]
    stale     = [r for r in active if days_between(r["stageEnteredDate"])>10]
    now       = datetime.date.today()
    new_month = [r for r in rels if datetime.datetime.strptime(r["createdDate"],"%Y-%m-%d").date().month==now.month]
    won       = [r for r in rels if r["stage"]=="closed"]

    cols = st.columns(6, gap="small")
    for col, (lbl, val) in zip(cols, [
        ("Total opportunity", format_value(total_val) or "\u20b90"),
        ("Active opportunities", len(active)),
        ("High priority", len(high_pri)),
        ("Stale", len(stale)),
        ("New this month", len(new_month)),
        ("Won / converted", len(won)),
    ]): col.metric(lbl, val)

    st.markdown("<hr>", unsafe_allow_html=True)
    sources = list({r["leadSource"] for r in rels})
    stats = sorted([{"Source":s,"Leads":len([r for r in rels if r["leadSource"]==s]),
                     "Qualified":len([r for r in rels if r["leadSource"]==s and r["stage"]=="closed"]),
                     "Converted":len([r for r in rels if r["leadSource"]==s and r["stage"]=="closed"]),
                     "Rate (%)":round(len([r for r in rels if r["leadSource"]==s and r["stage"]=="closed"])/
                                      max(len([r for r in rels if r["leadSource"]==s]),1)*100)}
                    for s in sources], key=lambda x:x["Leads"], reverse=True)

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Source performance</h4>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(stats), use_container_width=True, hide_index=True)
    with col2:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Referral engine</h4>', unsafe_allow_html=True)
        refs = [r for r in rels if r.get("isReferralSource")]
        if not refs:
            st.markdown(empty_state("No flagged referral sources yet."), unsafe_allow_html=True)
        else:
            for r in refs:
                st.markdown(list_item(r["name"], r["type"]), unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3, gap="medium")
    stalled   = sorted([r for r in active if days_between(r["stageEnteredDate"])>10 and r["stage"]=="discussion_ongoing"],
                       key=lambda r: days_between(r["stageEnteredDate"]), reverse=True)
    dormant   = [r for r in rels if r.get("isDormant") or r["stage"]=="not_interested"]
    expansion = [r for r in rels if r.get("isExpansionOpportunity")]

    with col1:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Stalled opportunities</h4>', unsafe_allow_html=True)
        if not stalled: st.markdown(empty_state("Nothing stalled.","Pipeline is moving."), unsafe_allow_html=True)
        else:
            for r in stalled:
                d = days_between(r["stageEnteredDate"])
                st.markdown(
                    '<div class="dd-list-item"><div style="display:flex;justify-content:space-between;align-items:center;">'
                    '<span style="font-weight:700;color:{t};font-size:0.88rem;">{n}</span>{ab}</div>'
                    '<div style="font-size:0.73rem;color:{s};margin-top:3px;">{stage}</div></div>'.format(
                        t=TEXT, s=SUBTEXT, n=r["name"], ab=age_badge(d), stage=STAGE_LABEL[r["stage"]]),
                    unsafe_allow_html=True)

    with col2:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Dormant opportunities</h4>', unsafe_allow_html=True)
        if not dormant: st.markdown(empty_state("No dormant prospects."), unsafe_allow_html=True)
        else:
            for r in dormant:
                st.markdown(list_item(r["name"], "Inactive {}d \u2014 reconsider".format(days_between(r["lastActivity"]))), unsafe_allow_html=True)

    with col3:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Expansion opportunities</h4>', unsafe_allow_html=True)
        if not expansion: st.markdown(empty_state("No expansion opportunities flagged."), unsafe_allow_html=True)
        else:
            for r in expansion:
                st.markdown(list_item(r["name"], "{} &middot; {}".format(r["type"], format_value(r.get("opportunityValue")) or "Value TBD")), unsafe_allow_html=True)


def render_pipeline():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Pipeline</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Use the dropdown on each card to move a relationship to the next stage.</p>', unsafe_allow_html=True)

    rels = st.session_state.relationships
    c1, c2, c3 = st.columns(3, gap="small")
    search  = c1.text_input("&#128269; Search", placeholder="Search relationships\u2026", label_visibility="collapsed", key="pipe_search")
    owner_f = c2.selectbox("Owner", ["All"]+OWNERS, key="pipe_owner", label_visibility="collapsed")
    type_f  = c3.selectbox("Type",  ["All"]+RELATIONSHIP_TYPES, key="pipe_type", label_visibility="collapsed")

    filtered = [r for r in rels
                if (not search or search.lower() in r["name"].lower())
                and (owner_f=="All" or r["owner"]==owner_f)
                and (type_f=="All"  or r["type"]==type_f)]

    cols = st.columns(len(STAGES), gap="small")
    for i, stage in enumerate(STAGES):
        cards = [r for r in filtered if r["stage"]==stage["id"]]
        stage_val = sum(r.get("opportunityValue") or 0 for r in cards)
        with cols[i]:
            st.markdown(
                '<div class="dd-pipeline-header">'
                '<div style="font-size:0.72rem;font-weight:700;color:{t};letter-spacing:0.03em;">{lbl}</div>'
                '<div style="font-size:0.68rem;color:{s};margin-top:2px;">{n} &middot; {val}</div>'
                '</div>'.format(t=TEXT, s=SUBTEXT, lbl=stage["label"], n=len(cards), val=format_value(stage_val) or "\u2014"),
                unsafe_allow_html=True)

            for r in cards:
                p = compute_priority(r)
                dot = '<span style="color:{};">\u25cf </span>'.format(RED) if p["score"]>=55 else ""
                val_str = format_value(r.get("opportunityValue")) or ""
                with st.container(border=True):
                    st.markdown(
                        '<div style="font-size:0.82rem;font-weight:700;color:{t};">{dot}{name}</div>'
                        '<div style="font-size:0.7rem;color:{s};">{typ}</div>'
                        '{val_row}{ab}'.format(
                            t=TEXT, s=SUBTEXT, dot=dot, name=r["name"], typ=r["type"],
                            val_row='<div style="font-size:0.75rem;font-weight:700;color:{};margin:3px 0;">{}</div>'.format(GREEN, val_str) if val_str else "",
                            ab=age_badge(days_between(r["stageEnteredDate"]))),
                        unsafe_allow_html=True)

                    stage_labels = [s["label"] for s in STAGES]
                    new_lbl = st.selectbox("Stage", stage_labels, index=i,
                                           key="move_{}_{}".format(r["id"], i),
                                           label_visibility="collapsed")
                    if new_lbl != stage["label"]:
                        nid = next(s["id"] for s in STAGES if s["label"]==new_lbl)
                        update_rel(r["id"], {"stage":nid, "stageEnteredDate":iso(),
                                             "timeline":r["timeline"]+[{"date":iso(),"type":"Stage change","text":"Moved to {}".format(new_lbl)}]})
                        st.rerun()

                    if st.button("Details \u2197", key="det_{}_{}".format(r["id"],i), use_container_width=True):
                        st.session_state.selected_profile = r["id"]
                        st.rerun()


def render_relationships():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Relationships</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Every relationship AJ Financial is tracking, one search away.</p>', unsafe_allow_html=True)

    _, btn_col = st.columns([8, 2])
    with btn_col:
        if st.button("+ Add relationship", type="primary", use_container_width=True):
            st.session_state.show_add = True
            st.rerun()

    data = [{"Name":r["name"],"Type":r["type"],"Stage":STAGE_LABEL[r["stage"]],"Owner":r["owner"],
              "Products discussed":", ".join(r.get("productsDiscussed", [])) or "—",
              "Next follow-up":r.get("nextFollowUpDate", "—"),
              "Value":format_value(r.get("opportunityValue")) or "\u2014",
              "Age (days)":days_between(r["stageEnteredDate"]),"Health":compute_health(r),"_id":r["id"]}
             for r in st.session_state.relationships]
    df = pd.DataFrame(data)
    event = st.dataframe(df.drop(columns=["_id"], errors="ignore"), use_container_width=True, hide_index=True,
                         selection_mode="single-row", on_select="rerun", key="rel_table")
    if event and event.selection and event.selection.rows:
        st.session_state.selected_profile = df.iloc[event.selection.rows[0]]["_id"]
        st.rerun()


def render_tasks():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Tasks</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Every follow-up, across every relationship, in one list.</p>', unsafe_allow_html=True)

    all_tasks = sorted([dict(t, rel_id=r["id"], rel_name=r["name"])
                        for r in st.session_state.relationships for t in r["tasks"]],
                       key=lambda x: x["dueDate"])
    open_tasks = [t for t in all_tasks if t["status"]!="Done"]
    done_tasks = [t for t in all_tasks if t["status"]=="Done"]

    st.markdown('<h4 style="font-family:Fraunces,serif;">Open ({})</h4>'.format(len(open_tasks)), unsafe_allow_html=True)
    if not open_tasks:
        st.markdown(empty_state("Nothing open. You're all caught up!"), unsafe_allow_html=True)
    else:
        for t in open_tasks:
            overdue = t["dueDate"] < iso()
            c1, c2, c3 = st.columns([0.6, 8, 2])
            with c1:
                if st.button("\u25cb", key="done_{}_{}".format(t["rel_id"],t["id"])):
                    rel = get_rel(t["rel_id"])
                    for tr in rel["tasks"]:
                        if tr["id"]==t["id"]: tr["status"]="Done"
                    st.rerun()
            with c2:
                st.markdown('<div style="font-weight:600;color:{t};font-size:0.9rem;">{txt}</div>'
                            '<div style="font-size:0.73rem;color:{s};">{rel} &middot; {own}</div>'.format(
                                t=TEXT, s=SUBTEXT, txt=t["text"], rel=t["rel_name"], own=t["owner"]),
                            unsafe_allow_html=True)
            with c3:
                st.markdown(badge("Overdue" if overdue else t["dueDate"],
                                  RED if overdue else SUBTEXT, RED_BG if overdue else SURFACE2), unsafe_allow_html=True)

    if done_tasks:
        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown('<h4 style="font-family:Fraunces,serif;">Completed ({})</h4>'.format(len(done_tasks)), unsafe_allow_html=True)
        for t in done_tasks:
            c1, c2, _ = st.columns([0.6, 8, 2])
            with c1:
                if st.button("\u2713", key="undone_{}_{}".format(t["rel_id"],t["id"])):
                    rel = get_rel(t["rel_id"])
                    for tr in rel["tasks"]:
                        if tr["id"]==t["id"]: tr["status"]="Open"
                    st.rerun()
            with c2:
                st.markdown('<div style="text-decoration:line-through;color:{s};">{txt}</div>'
                            '<div style="font-size:0.73rem;color:{s};">{rel}</div>'.format(
                                s=SUBTEXT, txt=t["text"], rel=t["rel_name"]), unsafe_allow_html=True)


def render_documents():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Documents</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Entity-specific document checklists for tracked relationships.</p>', unsafe_allow_html=True)

    for r in [r for r in st.session_state.relationships if r["documents"]]:
        received = sum(1 for d in r["documents"] if d["status"]=="Received")
        total    = len(r["documents"])
        pct      = int(received/total*100) if total else 0
        pending  = [d["name"] for d in r["documents"] if d["status"]=="Pending"]

        with st.container(border=True):
            c1, c2 = st.columns([8, 2])
            with c1:
                st.markdown('<div style="font-weight:700;font-size:1rem;color:{t};">{n}</div>'
                            '<div style="font-size:0.78rem;color:{s};">{typ} &middot; {stage}</div>'.format(
                                t=TEXT, s=SUBTEXT, n=r["name"], typ=r["type"], stage=STAGE_LABEL[r["stage"]]),
                            unsafe_allow_html=True)
            with c2:
                clr = GREEN if pct==100 else TEXT
                st.markdown('<div style="text-align:right;font-weight:700;font-size:1.2rem;color:{c};">{p}%</div>'
                            '<div style="text-align:right;font-size:0.75rem;color:{s};">{rem} pending</div>'.format(
                                c=clr, s=SUBTEXT, p=pct, rem=total-received), unsafe_allow_html=True)
            st.progress(pct/100)
            if pending:
                st.markdown('<div style="font-size:0.78rem;color:{s};margin-top:4px;">Pending: {n}</div>'.format(
                    s=SUBTEXT, n=", ".join(pending)), unsafe_allow_html=True)


def render_reports():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Reports</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">A founder\'s view of the whole business, in one screen.</p>', unsafe_allow_html=True)

    rels   = st.session_state.relationships
    active = [r for r in rels if r["stage"]!="not_interested"]
    by_src = {}
    for r in rels: by_src[r["leadSource"]] = by_src.get(r["leadSource"],0)+1
    fresh  = sum(1 for r in active if stage_age_status(days_between(r["stageEnteredDate"]))["tone"]=="fresh")
    aging  = sum(1 for r in active if stage_age_status(days_between(r["stageEnteredDate"]))["tone"]=="aging")
    stale  = sum(1 for r in active if stage_age_status(days_between(r["stageEnteredDate"]))["tone"]=="stale")

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Lead sources</h4>', unsafe_allow_html=True)
        for s, c in sorted(by_src.items(), key=lambda x:x[1], reverse=True):
            st.markdown('<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid {BORDER};">'
                        '<span style="color:{s};">{src}</span><span style="font-weight:700;color:{t};">{c}</span></div>'.format(
                            BORDER=BORDER, s=SUBTEXT, t=TEXT, src=s, c=c), unsafe_allow_html=True)
    with col2:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Pipeline health</h4>', unsafe_allow_html=True)
        for lbl, val, clr, bg in [("Fresh",fresh,SUBTEXT,SURFACE2),("Aging",aging,AMBER,AMBER_BG),("Stale",stale,RED,RED_BG)]:
            st.markdown('<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid {BORDER};">'
                        '<span style="color:{s};">{lbl}</span>{b}</div>'.format(
                            BORDER=BORDER, s=SUBTEXT, lbl=lbl, b=badge(str(val),clr,bg)), unsafe_allow_html=True)
    st.markdown("<hr>", unsafe_allow_html=True)
    blocked    = [r for r in rels if r["stage"]=="closed" and any(d["status"]=="Pending" for d in r["documents"])]
    reviews    = [r for r in rels if r.get("reviewStatus")=="Overdue"]
    high       = [r for r in active if compute_priority(r)["score"]>=55]
    expan      = [r for r in rels if r.get("isExpansionOpportunity") or r.get("isReferralSource")]
    col1,col2,col3 = st.columns(3,gap="medium")
    with col1:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Operations</h4>', unsafe_allow_html=True)
        st.markdown('<p style="color:{s};font-size:0.88rem;">{n} closed relationship{pl} with pending documentation.</p>'.format(
            s=SUBTEXT,n=len(blocked),pl="s" if len(blocked)!=1 else ""), unsafe_allow_html=True)
    with col2:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Relationships</h4>', unsafe_allow_html=True)
        st.markdown('<p style="color:{s};font-size:0.88rem;">{r} review{rs} overdue &middot; {h} high-priority</p>'.format(
            s=SUBTEXT,r=len(reviews),rs="s" if len(reviews)!=1 else "",h=len(high)), unsafe_allow_html=True)
    with col3:
        st.markdown('<h4 style="font-family:Fraunces,serif;">Growth opportunities</h4>', unsafe_allow_html=True)
        st.markdown('<p style="color:{s};font-size:0.88rem;">{n} referral/expansion opportunit{y} identified.</p>'.format(
            s=SUBTEXT,n=len(expan),y="ies" if len(expan)!=1 else "y"), unsafe_allow_html=True)


def render_add_form():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Add Relationship</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Complete all required fields before adding the relationship.</p>', unsafe_allow_html=True)
    if st.button("\u2190 Cancel"):
        st.session_state.show_add = False
        st.rerun()

    with st.form("add_rel_form"):
        name = st.text_input("Name *", placeholder="Full name / entity name")
        c1, c2 = st.columns(2)
        type_val = c1.selectbox("Relationship type *", RELATIONSHIP_TYPES)
        source   = c2.selectbox("Lead source *", LEAD_SOURCES)
        stage    = c1.selectbox("Stage *", [s["label"] for s in STAGES])
        c3, c4   = st.columns(2)
        phone    = c3.text_input("Phone *", placeholder="Contact number, including country code if applicable")
        email    = c4.text_input("Email *", placeholder="Email address")
        address  = st.text_area("Complete address *", placeholder="Flat / building, street, area, city, state, PIN code")
        val      = st.number_input("Estimated opportunity value (₹) *", min_value=0, step=100000, value=0)
        products_selected = st.multiselect("Product discussed *", PRODUCTS, placeholder="Select one or more products")
        other_product = ""
        if "Others" in products_selected:
            other_product = st.text_input("Please specify the other product *", placeholder="Enter product / service")
        fdate    = st.date_input("Next follow-up date *", value=datetime.date.today()+datetime.timedelta(days=3), min_value=datetime.date.today())
        notes    = st.text_area("Notes *", placeholder="Add the key discussion points and relevant context")
        submitted = st.form_submit_button("Add relationship", type="primary")

    if submitted:
        missing = []
        if not name.strip(): missing.append("Name")
        if not phone.strip():
            missing.append("Phone")
        elif not 7 <= len(re.sub(r"\D", "", phone)) <= 15:
            missing.append("Valid phone number (7–15 digits)")
        if not email.strip(): missing.append("Email")
        elif "@" not in email.strip() or "." not in email.strip().split("@")[-1]:
            missing.append("Valid email address")
        if not address.strip(): missing.append("Complete address")
        if not products_selected: missing.append("Product discussed")
        if "Others" in products_selected and not other_product.strip():
            missing.append("Please specify the other product")
        if not notes.strip(): missing.append("Notes")
        if val <= 0: missing.append("Estimated opportunity value")
        if fdate < datetime.date.today(): missing.append("Next follow-up date")
        if missing:
            st.error("Please complete all mandatory fields: {}.".format(", ".join(missing)))
        else:
            new_id   = "r{}-{}".format(len(st.session_state.relationships)+1, uuid.uuid4().hex[:6])
            stage_id = next(s["id"] for s in STAGES if s["label"]==stage)
            # Login integration will populate this session value from the authenticated user's profile.
            # Until authentication is implemented, new development records are clearly marked Unassigned.
            owner = st.session_state.get("logged_in_user_name") or "Unassigned"
            products = [p for p in products_selected if p != "Others"]
            if "Others" in products_selected:
                products.append("Others: {}".format(other_product.strip()))
            rel = {"id":new_id,"name":name.strip(),"type":type_val,"owner":owner,"leadSource":source,
                   "stage":stage_id,"stageEnteredDate":iso(),"lastActivity":iso(),"createdDate":iso(),
                   "opportunityValue":int(val),"opportunityType":"New Business","probability":None,
                   "phone":phone.strip(),"email":email.strip(),"location":"","address":address.strip(),
                   "productsDiscussed":products,"nextFollowUpDate":fdate.isoformat(),
                   "proposalStatus":None,"reviewStatus":None,
                   "isReferralSource":False,"isExpansionOpportunity":False,"isDormant":False,
                   "referredBy":None,"linkedTo":[],"financial":{},"planning":{"planStatus":"Not Started"},
                   "documents":build_docs(type_val,0),
                   "timeline":[{"date":iso(),"type":"Created","text":"Relationship created via {}".format(source)}],
                   "tasks":[],
                   "notes":notes.strip()}
            st.session_state.relationships.insert(0, rel)
            st.session_state.show_add   = False
            st.session_state.active_view = "Relationships"
            st.rerun()


def render_profile():
    rel = get_rel(st.session_state.selected_profile)
    if not rel:
        st.session_state.selected_profile = None; st.rerun()

    if st.button("\u2190 Back to {}".format(st.session_state.active_view)):
        st.session_state.selected_profile = None; st.rerun()

    p      = compute_priority(rel)
    health = compute_health(rel)

    st.markdown("<h2 style='font-family:Fraunces,serif;margin-bottom:2px;'>{}</h2>".format(rel["name"]), unsafe_allow_html=True)
    st.markdown('<p style="color:{s};margin-top:-10px;font-size:0.85rem;">{typ} &middot; Owner: {own} &middot; Source: {src}</p>'.format(
        s=SUBTEXT, typ=rel["type"], own=rel["owner"], src=rel["leadSource"]), unsafe_allow_html=True)
    st.markdown(
        '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;">{stage} {age} {pri} {h}</div>'.format(
            stage=badge(STAGE_LABEL[rel["stage"]], TEXT, SURFACE2),
            age=age_badge(days_between(rel["stageEnteredDate"])),
            pri=pri_badge(p["score"]),
            h=health_dot(health)),
        unsafe_allow_html=True)

    # Next action box
    next_t   = next((t for t in rel["tasks"] if t["status"]!="Done"), None)
    reasons  = ", ".join(p["reasons"])
    st.markdown(
        '<div class="dd-next-action">'
        '<div style="font-size:0.68rem;font-weight:700;color:{s};letter-spacing:0.08em;margin-bottom:4px;">NEXT ACTION</div>'
        '<div style="font-size:0.92rem;font-weight:700;color:{t};">&#8594; {action}</div>'
        '{why}</div>'.format(
            s=SUBTEXT, t=TEXT,
            action=next_t["text"] if next_t else "No open action",
            why='<div style="font-size:0.75rem;color:{};margin-top:6px;">Why now: {}</div>'.format(SUBTEXT,reasons) if reasons else ""),
        unsafe_allow_html=True)

    c1, c2 = st.columns([2, 1], gap="medium")

    with c1:
        # Opportunity
        st.markdown('<h4 style="font-family:Fraunces,serif;">Business Opportunity</h4>', unsafe_allow_html=True)
        with st.container(border=True):
            val_str = format_value(rel.get("opportunityValue")) or "No value entered"
            st.markdown(
                '<div style="font-size:1.3rem;font-weight:700;color:{t};margin-bottom:6px;">{v}</div>'
                '{ob}{ps}{rb}'.format(
                    t=TEXT, v=val_str,
                    ob=badge(rel["opportunityType"], BLUE, SURFACE2)+" ",
                    ps='<div style="font-size:0.8rem;color:{};margin-top:8px;">Proposal: {}</div>'.format(SUBTEXT,rel["proposalStatus"]) if rel.get("proposalStatus") else "",
                    rb='<div style="font-size:0.8rem;color:{};margin-top:4px;">Referred by: {}</div>'.format(SUBTEXT,rel["referredBy"]) if rel.get("referredBy") else ""),
                unsafe_allow_html=True)
            if rel.get("productsDiscussed"):
                st.markdown('<div style="font-size:0.8rem;color:{};margin-top:10px;"><strong>Products discussed:</strong> {}</div>'.format(SUBTEXT, ", ".join(rel["productsDiscussed"])), unsafe_allow_html=True)
            if rel.get("nextAction"):
                st.markdown('<div style="font-size:0.8rem;color:{};margin-top:4px;"><strong>Next action:</strong> {}</div>'.format(SUBTEXT, rel["nextAction"]), unsafe_allow_html=True)
            if rel.get("nextFollowUpDate"):
                st.markdown('<div style="font-size:0.8rem;color:{};margin-top:4px;"><strong>Next follow-up:</strong> {}</div>'.format(SUBTEXT, rel["nextFollowUpDate"]), unsafe_allow_html=True)
            if rel.get("notes"):
                st.markdown('<div style="font-size:0.8rem;color:{};margin-top:8px;"><strong>Notes:</strong> {}</div>'.format(SUBTEXT, rel["notes"]), unsafe_allow_html=True)

        # Tasks
        st.markdown('<h4 style="font-family:Fraunces,serif;margin-top:20px;">Tasks</h4>', unsafe_allow_html=True)
        for t in rel["tasks"]:
            ca, cb = st.columns([1, 10])
            with ca:
                if st.button("\u2713" if t["status"]=="Done" else "\u25cb", key="ptask_{}".format(t["id"])):
                    t["status"] = "Open" if t["status"]=="Done" else "Done"; st.rerun()
            with cb:
                strike = "line-through" if t["status"]=="Done" else "none"
                st.markdown(
                    '<span style="text-decoration:{dk};color:{t};">{txt}</span> '
                    '<span style="font-size:0.75rem;color:{s};">({due})</span>'.format(
                        dk=strike, t=SUBTEXT if t["status"]=="Done" else TEXT,
                        s=SUBTEXT, txt=t["text"], due=t["dueDate"]),
                    unsafe_allow_html=True)

        if not rel["tasks"]:
            st.markdown('<p style="font-size:0.82rem;color:{};">No tasks yet.</p>'.format(SUBTEXT), unsafe_allow_html=True)

        with st.form("add_task_{}".format(rel["id"])):
            new_t = st.text_input("Add a follow-up\u2026", label_visibility="collapsed", placeholder="Add a follow-up\u2026")
            if st.form_submit_button("Add task") and new_t.strip():
                rel["tasks"].append({"id":"{}-t{}".format(rel["id"],len(rel["tasks"])+1),
                                     "text":new_t.strip(),"owner":rel["owner"],"dueDate":iso(3),"priority":"Medium","status":"Open"})
                st.rerun()

        # Linked relationships
        linked = [{"lk":lk,"tgt":get_rel(lk["id"])} for lk in rel.get("linkedTo",[]) if get_rel(lk["id"])]
        if linked:
            st.markdown('<h4 style="font-family:Fraunces,serif;margin-top:20px;">Relationship Network</h4>', unsafe_allow_html=True)
            for item in linked:
                tgt, lk = item["tgt"], item["lk"]
                st.markdown(
                    '<div class="dd-list-item" style="display:flex;justify-content:space-between;">'
                    '<span style="font-weight:700;color:{t};">{n}</span>'
                    '<span style="color:{s};font-size:0.78rem;">{rel} &middot; {typ}</span></div>'.format(
                        t=TEXT, s=SUBTEXT, n=tgt["name"], rel=lk["relation"], typ=tgt["type"]),
                    unsafe_allow_html=True)
                if st.button("Open \u2197", key="open_linked_{}".format(tgt["id"])):
                    st.session_state.selected_profile = tgt["id"]; st.rerun()

    with c2:
        # Contact info
        st.markdown('<h4 style="font-family:Fraunces,serif;">Contact</h4>', unsafe_allow_html=True)
        for icon, val in [("\U0001f4de", rel.get("phone")), ("\u2709\ufe0f", rel.get("email")), ("\U0001f4cd", rel.get("address") or rel.get("location"))]:
            if val:
                st.markdown('<div style="font-size:0.88rem;color:{t};margin-bottom:8px;">{i} {v}</div>'.format(t=TEXT, i=icon, v=val), unsafe_allow_html=True)

        # Documents
        if rel["documents"]:
            st.markdown('<h4 style="font-family:Fraunces,serif;margin-top:20px;">Documents</h4>', unsafe_allow_html=True)
            doc_statuses = ["Required","Received","Pending","Needs Verification","Not Applicable","Expired / Renewal Required"]
            for i, d in enumerate(rel["documents"]):
                clr = GREEN if d["status"]=="Received" else RED if d["status"]=="Pending" else SUBTEXT
                st.markdown('<div style="font-size:0.8rem;font-weight:600;color:{t};margin-top:8px;">{n}</div>'.format(t=TEXT, n=d["name"]), unsafe_allow_html=True)
                idx = doc_statuses.index(d["status"]) if d["status"] in doc_statuses else 2
                ns  = st.selectbox("Status", doc_statuses, index=idx, key="doc_{}_{}".format(rel["id"],i), label_visibility="collapsed")
                if ns != d["status"]:
                    d["status"] = ns; st.rerun()

        # Timeline
        st.markdown('<h4 style="font-family:Fraunces,serif;margin-top:20px;">Timeline</h4>', unsafe_allow_html=True)
        for t in reversed(rel["timeline"]):
            st.markdown(
                '<div class="dd-timeline-item">'
                '<div style="font-size:0.78rem;font-weight:700;color:{t};">{typ}</div>'
                '<div style="font-size:0.73rem;color:{s};">{txt} \u2014 {date}</div>'
                '</div>'.format(t=TEXT, s=SUBTEXT, typ=t["type"], txt=t["text"], date=t["date"]),
                unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════
def main():
    inject_css()
    init_state()

    # Sidebar
    st.sidebar.markdown(
        '<div style="padding:8px 0 20px;">'
        '<div style="font-size:0.65rem;letter-spacing:2px;color:{s};font-weight:700;">AJ FINANCIAL</div>'
        '<div style="font-family:Fraunces,serif;font-size:1.7rem;color:#fff;font-weight:500;line-height:1.1;'
        'background:linear-gradient(135deg,#fff 0%,#bbb 100%);-webkit-background-clip:text;'
        '-webkit-text-fill-color:transparent;">DealDesk</div>'
        '</div>'.format(s=SUBTEXT),
        unsafe_allow_html=True)

    VIEWS = ["Today","Growth","Pipeline","Relationships","Tasks","Documents","Reports"]

    # Route: Add form
    if st.session_state.show_add:
        render_add_form(); return

    # Route: Profile
    if st.session_state.selected_profile:
        render_profile(); return

    chosen = st.sidebar.radio("Navigation", VIEWS,
                              index=VIEWS.index(st.session_state.active_view),
                              label_visibility="collapsed")
    st.session_state.active_view = chosen

    st.sidebar.markdown('<hr style="border-color:#1C1C23;margin:12px 0;">', unsafe_allow_html=True)
    if st.sidebar.button("+ Add relationship", type="primary", use_container_width=True):
        st.session_state.show_add = True; st.rerun()

    dispatch = {"Today":render_today,"Growth":render_growth,"Pipeline":render_pipeline,
                "Relationships":render_relationships,"Tasks":render_tasks,
                "Documents":render_documents,"Reports":render_reports}
    dispatch[chosen]()


if __name__ == "__main__":
    main()
