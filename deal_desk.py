import streamlit as st
import re
import datetime
import uuid
import pandas as pd
import json
import copy
import io
from supabase import create_client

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
    {"id": "new_call_opened",   "label": "New Call Opened"},
    {"id": "discussion_ongoing", "label": "Discussion Ongoing"},
    {"id": "closed",             "label": "Closed (Onboarded)"},
    {"id": "not_interested",     "label": "Not Interested"},
]
OPEN_STAGES = ("new_call_opened", "discussion_ongoing")
STAGE_LABEL = {s["id"]: s["label"] for s in STAGES}

RELATIONSHIP_TYPES = ["Individual", "Business", "NRI"]
LEAD_SOURCES = ["Existing client", "Self leads", "Calling", "AJF Lead"]
OWNERS = ["Rivika Dsilva", "Achint Jain", "Drishti", "Samraddhi", "Achal", "Tarun Ghore", "Unassigned"]
PRODUCTS = [
    "MF SIP", "MF LUMPSUM", "INSURANCE - TERM", "INSURANCE - TRADITIONAL",
    "INSURANCE - ULIP", "HEALTH INSURANCE", "SIF", "AIF", "PMS", "Others",
]

DOCUMENT_TEMPLATES = {
    "Individual":          ["PAN Card","Aadhaar Card","Address Proof","Bank Statement","Photograph","Risk Profiling"],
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
    if days <= 1:  return {"label": "Fresh",  "tone": "fresh"}
    if days <= 2: return {"label": "Aging",  "tone": "aging"}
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
    raw = [
        {"id":"r1","name":"Rajesh Mehta","type":"Individual","owner":"Rivika Shah","leadSource":"Existing Client Referral",
         "stage":"plan_presented","stageAgo":8,"lastActivityAgo":8,"opportunityValue":7500000,
         "phone":"+91 98200 11234","email":"rajesh.mehta@example.com","location":"Mumbai",
         "proposalStatus":"Awaiting Decision","nextAction":"Follow up on plan decision"},
        {"id":"r2","name":"ABC Private Limited","type":"Private Limited","owner":"Anjali Rao","leadSource":"CA / Professional Referral",
         "stage":"financial_assessment","stageAgo":12,"lastActivityAgo":12,"opportunityValue":15000000,
         "phone":"+91 98330 22345","email":"finance@abcpl.example.com","location":"Pune",
         "pendingDocs":3,"nextAction":"Schedule follow-up discovery call"},
        {"id":"r3","name":"Mehta HUF","type":"HUF","owner":"Rivika Shah","leadSource":"Existing Client Referral",
         "stage":"onboarding","stageAgo":6,"lastActivityAgo":6,"opportunityValue":4000000,
         "pendingDocs":3,"linkedTo":[{"id":"r1","relation":"HUF of"}],"nextAction":"Complete pending documentation"},
        {"id":"r4","name":"Priya Malhotra","type":"Family","owner":"Neha Bhatt","leadSource":"Friend / Family",
         "stage":"new_lead","stageAgo":2,"lastActivityAgo":2,"opportunityValue":3000000,
         "linkedTo":[{"id":"r5","relation":"Spouse of"}],"nextAction":"Initial call"},
        {"id":"r5","name":"Rajeev Malhotra","type":"Individual","owner":"Neha Bhatt","leadSource":"Website",
         "stage":"active","stageAgo":410,"lastActivityAgo":45,"opportunityValue":None,
         "reviewStatus":"Overdue","linkedTo":[{"id":"r4","relation":"Spouse"},{"id":"r6","relation":"HUF"},{"id":"r7","relation":"Business"}],
         "nextAction":"Schedule overdue annual review"},
        {"id":"r6","name":"Malhotra HUF","type":"HUF","owner":"Neha Bhatt","leadSource":"Existing Client Referral",
         "stage":"active","stageAgo":300,"lastActivityAgo":100,"opportunityValue":None,
         "reviewStatus":"Overdue","linkedTo":[{"id":"r5","relation":"HUF of"}],"nextAction":"Schedule review"},
        {"id":"r7","name":"Malhotra Textiles Pvt Ltd","type":"Private Limited","owner":"Neha Bhatt","leadSource":"Existing Client Referral",
         "stage":"new_lead","stageAgo":1,"lastActivityAgo":1,"opportunityValue":20000000,
         "isExpansionOpportunity":True,"linkedTo":[{"id":"r5","relation":"Owned by"}],"nextAction":"Introduce business advisory offering"},
        {"id":"r8","name":"Suresh Verma","type":"Individual","owner":"Karan Deshpande","leadSource":"Existing Client Referral",
         "stage":"contacted","stageAgo":3,"lastActivityAgo":3,"opportunityValue":5000000,
         "referredBy":"Iyer Family","nextAction":"Initial discovery call"},
        {"id":"r9","name":"Iyer Family","type":"Family","owner":"Karan Deshpande","leadSource":"Existing Client Referral",
         "stage":"active","stageAgo":200,"lastActivityAgo":10,"opportunityValue":None,
         "isReferralSource":True,"nextAction":"Thank for the Verma referral"},
        {"id":"r10","name":"Sharma Family HUF","type":"HUF","owner":"Rivika Shah","leadSource":"Website",
         "stage":"active","stageAgo":260,"lastActivityAgo":40,"opportunityValue":None,
         "reviewStatus":"Overdue","nextAction":"Schedule overdue annual review"},
        {"id":"r11","name":"Kapoor Pvt Ltd","type":"Private Limited","owner":"Anjali Rao","leadSource":"CA / Professional Referral",
         "stage":"onboarding","stageAgo":9,"lastActivityAgo":9,"opportunityValue":9500000,
         "pendingDocs":3,"nextAction":"Nudge company secretary for Board Resolution"},
        {"id":"r12","name":"Neeta Bose","type":"NRI","owner":"Karan Deshpande","leadSource":"Website",
         "stage":"plan_in_progress","stageAgo":4,"lastActivityAgo":4,"opportunityValue":12000000,
         "nextAction":"Complete financial plan draft"},
        {"id":"r13","name":"Arvind Nair","type":"NRI","owner":"Founder Desk","leadSource":"Event",
         "stage":"decision_pending","stageAgo":15,"lastActivityAgo":15,"opportunityValue":30000000,
         "proposalStatus":"Awaiting Decision","nextAction":"Priority follow-up \u2014 largest open proposal"},
        {"id":"r14","name":"Deepak Joshi","type":"Individual","owner":"Anjali Rao","leadSource":"Event",
         "stage":"lost","stageAgo":220,"lastActivityAgo":220,"opportunityValue":4500000,
         "isDormant":True,"nextAction":"Reconsider \u2014 reactivation candidate"},
        {"id":"r15","name":"Meera Iyer & Associates (CA)","type":"Professional Referral","owner":"Founder Desk","leadSource":"CA / Professional Referral",
         "stage":"active","stageAgo":500,"lastActivityAgo":20,"opportunityValue":None,
         "isReferralSource":True,"nextAction":"Quarterly relationship check-in"},
        {"id":"r16","name":"Sanjay Gupta","type":"Business","owner":"Neha Bhatt","leadSource":"LinkedIn",
         "stage":"financial_assessment","stageAgo":13,"lastActivityAgo":13,"opportunityValue":9000000,
         "nextAction":"Resume discovery \u2014 has gone quiet"},
        {"id":"r17","name":"Kavita Reddy","type":"Individual","owner":"Karan Deshpande","leadSource":"Website",
         "stage":"new_lead","stageAgo":0,"lastActivityAgo":0,"opportunityValue":2000000,
         "nextAction":"Initial call"},
        {"id":"r18","name":"Rohan Kapoor","type":"Individual","owner":"Rivika Shah","leadSource":"Direct Enquiry",
         "stage":"contacted","stageAgo":6,"lastActivityAgo":6,"opportunityValue":3500000,
         "nextAction":"Book discovery meeting"},
        {"id":"r19","name":"Ashok Textiles","type":"Business","owner":"Anjali Rao","leadSource":"CA / Professional Referral",
         "stage":"new_lead","stageAgo":5,"lastActivityAgo":5,"opportunityValue":11000000,
         "isExpansionOpportunity":True,"linkedTo":[{"id":"r20","relation":"Owned by"}],"nextAction":"Initial call"},
        {"id":"r20","name":"Vikram Deshmukh","type":"Individual","owner":"Anjali Rao","leadSource":"Existing Client Referral",
         "stage":"active","stageAgo":180,"lastActivityAgo":5,"opportunityValue":None,
         "isReferralSource":True,"linkedTo":[{"id":"r19","relation":"Owns"}],"nextAction":"Discuss Ashok Textiles opportunity"},
        {"id":"r21","name":"Sunita Rao HUF","type":"HUF","owner":"Karan Deshpande","leadSource":"Existing Client Referral",
         "stage":"onboarding","stageAgo":14,"lastActivityAgo":14,"opportunityValue":5500000,
         "pendingDocs":3,"nextAction":"Escalate \u2014 documentation stalled two weeks"},
    ]
    out = []
    for r in raw:
        docs = build_docs(r["type"], r.get("pendingDocs",0))
        tasks = []
        if r.get("nextAction"):
            tasks.append({"id":r["id"]+"-t1","text":r["nextAction"],"owner":r["owner"],
                          "dueDate":iso(-1 if r["lastActivityAgo"]>=8 else 2),
                          "priority":"High" if r["lastActivityAgo"]>=8 else "Medium","status":"Open"})
        out.append({
            "id":r["id"],"name":r["name"],"type":r["type"],"owner":r["owner"],"leadSource":r["leadSource"],
            "stage":r["stage"],"stageEnteredDate":iso(-r["stageAgo"]),"lastActivity":iso(-r["lastActivityAgo"]),
            "createdDate":iso(-r["stageAgo"]-2),"opportunityValue":r.get("opportunityValue"),
            "opportunityType":"Relationship Expansion" if r.get("isExpansionOpportunity") else "Referral" if r.get("referredBy") else "New Business",
            "phone":r.get("phone",""),"email":r.get("email",""),"location":r.get("location",""),
            "proposalStatus":r.get("proposalStatus"),"reviewStatus":r.get("reviewStatus","Up to date" if r["stage"]=="active" else None),
            "isReferralSource":bool(r.get("isReferralSource")),"isExpansionOpportunity":bool(r.get("isExpansionOpportunity")),
            "isDormant":bool(r.get("isDormant")),"referredBy":r.get("referredBy"),"linkedTo":r.get("linkedTo",[]),
            "financial":{},"planning":{"planStatus":"In Progress" if r["stage"] in ["plan_in_progress","plan_presented","decision_pending","onboarding","active"] else "Not Started"},
            "documents":docs,"timeline":[
                {"date":iso(-r["stageAgo"]-2),"type":"Created","text":"Relationship created via {}".format(r["leadSource"])},
                {"date":iso(-r["lastActivityAgo"]),"type":"Interaction","text":"Last logged interaction \u2014 {}".format(STAGE_LABEL.get(r["stage"], r["stage"]))},
            ],"tasks":tasks,"notes":"",
        })
    return out

# ── Supabase authentication and persistent storage ────────────────────────────
def make_supabase_client():
    """Create a per-session Supabase client using Streamlit secrets."""
    url = st.secrets["supabase"]["url"]
    key = st.secrets["supabase"]["publishable_key"]
    return create_client(url, key)


def clear_auth_state():
    for key in list(st.session_state.keys()):
        if key.startswith(("dd_saved_widget_", "move_", "doc_", "risk_", "docs_risk_", "dd_navigation")):
            st.session_state.pop(key, None)
    for key in ("supabase_client", "relationships", "relationships_baseline", "dd_password_pending", "dd_export_bytes", "selected_profile", "show_add"):
        st.session_state.pop(key, None)
    for key in ("dd_access_token", "dd_refresh_token", "dd_user_id", "dd_email", "dd_role", "dd_display_name"):
        st.session_state.pop(key, None)


def get_password_reset_redirect_url():
    """Production URL used for Supabase password-recovery emails."""
    return "https://deal-desk.streamlit.app"


def render_password_recovery():
    """Verify a Supabase recovery token and let the user choose a new password."""
    st.markdown("<div style='max-width:460px;margin:7vh auto 0;'>", unsafe_allow_html=True)
    st.markdown("<div style='font-size:0.68rem;letter-spacing:2px;color:{};font-weight:700;'>AJ FINANCIAL</div>".format(SUBTEXT), unsafe_allow_html=True)
    st.markdown("<h1 style='font-family:Fraunces,serif;margin-top:4px;'>Set a new password</h1>", unsafe_allow_html=True)

    if not st.session_state.get("dd_recovery_verified"):
        token_hash = st.query_params.get("token_hash")
        recovery_type = st.query_params.get("type")
        if not token_hash or recovery_type not in ("recovery", "invite"):
            st.error("This password-reset link is incomplete or has expired. Return to sign in and request a new link.")
            if st.button("Back to sign in", use_container_width=True):
                st.query_params.clear()
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
            return
        try:
            client = make_supabase_client()
            verified = client.auth.verify_otp({"token_hash": token_hash, "type": recovery_type})
            session = getattr(verified, "session", None)
            if not session:
                st.error("We couldn't verify this reset link. Please request a new one.")
                st.markdown("</div>", unsafe_allow_html=True)
                return
            st.session_state["dd_recovery_verified"] = True
            st.session_state["dd_recovery_access_token"] = session.access_token
            st.session_state["dd_recovery_refresh_token"] = session.refresh_token
            st.query_params.clear()
            st.rerun()
        except Exception:
            st.error("This password-reset link is invalid or has expired. Please request a new one.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

    with st.form("dealdesk_set_new_password"):
        new_password = st.text_input("New password", type="password")
        confirm_password = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password", type="primary", use_container_width=True)
    if submitted:
        if len(new_password) < 8:
            st.error("Use a password with at least 8 characters.")
        elif new_password != confirm_password:
            st.error("The passwords do not match.")
        else:
            try:
                client = make_supabase_client()
                client.auth.set_session(
                    st.session_state["dd_recovery_access_token"],
                    st.session_state["dd_recovery_refresh_token"],
                )
                client.auth.update_user({"password": new_password})
                for key in ("dd_recovery_verified", "dd_recovery_access_token", "dd_recovery_refresh_token"):
                    st.session_state.pop(key, None)
                clear_auth_state()
                st.session_state.pop("relationships", None)
                st.session_state.pop("relationships_baseline", None)
                st.session_state.pop("dd_export_bytes", None)
                st.session_state["dd_password_updated"] = True
                st.rerun()
            except Exception:
                st.error("We couldn't update your password. Please request a new reset link and try again.")
    st.markdown("</div>", unsafe_allow_html=True)


def render_login():
    if st.session_state.pop("dd_password_updated", False):
        st.success("Password updated. Please sign in with your new password.")
    st.markdown("<div style='max-width:460px;margin:7vh auto 0;'>", unsafe_allow_html=True)
    st.markdown("<div style='font-size:0.68rem;letter-spacing:2px;color:{};font-weight:700;'>AJ FINANCIAL</div>".format(SUBTEXT), unsafe_allow_html=True)
    st.markdown("<h1 style='font-family:Fraunces,serif;margin-top:4px;'>DealDesk</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color:{};'>Sign in to your workspace</p>".format(SUBTEXT), unsafe_allow_html=True)
    with st.form("dealdesk_login"):
        email = st.text_input("Email address", key="login_email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
    if submitted:
        if not email.strip() or not password:
            st.error("Enter your email address and password.")
        else:
            try:
                client = make_supabase_client()
                response = client.auth.sign_in_with_password({"email": email.strip(), "password": password})
                session = response.session
                if not session:
                    st.error("Sign-in did not return a session. Check your credentials and try again.")
                else:
                    st.session_state["dd_access_token"] = session.access_token
                    st.session_state["dd_refresh_token"] = session.refresh_token
                    st.session_state["dd_user_id"] = session.user.id
                    st.session_state["dd_email"] = session.user.email or email.strip()
                    st.session_state["supabase_client"] = client
                    st.rerun()
            except Exception as exc:
                st.error("Unable to sign in. Check your email and password. Details: {}".format(exc))

    recovery_email = st.session_state.get("login_email", "").strip()
    if st.button("Forgot password?", use_container_width=True):
        if not recovery_email:
            st.warning("Enter your email address above first, then select Forgot password.")
        else:
            try:
                client = make_supabase_client()
                client.auth.reset_password_for_email(
                    recovery_email,
                    {"redirect_to": get_password_reset_redirect_url()},
                )
                st.success("If an account exists for that email, Supabase will send a password reset link. Check your inbox and spam folder.")
            except Exception as exc:
                st.error("We couldn't send the password reset email. Please try again or contact your Admin. Details: {}".format(exc))
    st.markdown("</div>", unsafe_allow_html=True)


def get_authenticated_client():
    """Restore the signed-in user's session and confirm their assigned role."""
    if not st.session_state.get("dd_access_token") or not st.session_state.get("dd_refresh_token"):
        return None
    try:
        client = st.session_state.get("supabase_client") or make_supabase_client()
        # Reuse the authenticated session when it is still valid. Supabase
        # user and role verification below remain mandatory on every run.
        session = client.auth.get_session()
        if (not session or not session.user
                or str(session.user.id) != str(st.session_state.get("dd_user_id"))
                or not session.expires_at
                or session.expires_at <= datetime.datetime.now(datetime.timezone.utc).timestamp() + 60):
            response = client.auth.set_session(
                st.session_state["dd_access_token"],
                st.session_state["dd_refresh_token"],
            )
            session = response.session
        if session:
            st.session_state["dd_access_token"] = session.access_token
            st.session_state["dd_refresh_token"] = session.refresh_token
        user_response = client.auth.get_user()
        user = user_response.user
        if not user:
            clear_auth_state()
            return None
        role_response = (
            client.table("user_roles")
            .select("role,display_name")
            .eq("user_id", user.id)
            .execute()
        )
        roles = role_response.data or []
        if not roles or roles[0].get("role") not in ("admin", "team"):
            client.auth.sign_out()
            clear_auth_state()
            st.error("Your account is authenticated but has not been assigned a DealDesk role. Ask the Master Admin to grant access.")
            return None
        st.session_state["dd_user_id"] = user.id
        st.session_state["dd_email"] = user.email or st.session_state.get("dd_email", "")
        if st.session_state.get("dd_role") != roles[0]["role"]:
            for key in ("relationships", "relationships_baseline", "dd_export_bytes", "selected_profile", "show_add"):
                st.session_state.pop(key, None)
        st.session_state["dd_role"] = roles[0]["role"]
        st.session_state["dd_display_name"] = roles[0].get("display_name") or user.email or "Team Member"
        st.session_state["supabase_client"] = client
        st.session_state["dd_password_pending"] = bool((user.app_metadata or {}).get("dealdesk_password_pending"))
        return client
    except Exception as exc:
        clear_auth_state()
        st.error("Your session could not be restored. Please sign in again. Details: {}".format(exc))
        return None


def normalize_record(record):
    record = copy.deepcopy(record)
    old = record.get("stage")
    mapping = {"new_lead":"discussion_ongoing", "contacted":"discussion_ongoing", "discovery":"discussion_ongoing", "financial_assessment":"discussion_ongoing", "plan_in_progress":"discussion_ongoing", "plan_presented":"discussion_ongoing", "decision_pending":"discussion_ongoing", "onboarding":"discussion_ongoing", "active":"closed", "lost":"not_interested"}
    if old in mapping:
        record.setdefault("legacyStage", old)
        record["stage"] = mapping[old]
    return record


def load_relationships_from_supabase(client):
    """Load only rows permitted by Supabase RLS and retain their owner UUID."""
    response = (
        client.table("relationships")
        .select("id,data,owner_id")
        .order("updated_at", desc=True)
        .execute()
    )
    relationships = []
    for row in response.data or []:
        record = row.get("data")
        if isinstance(record, dict) and record.get("id"):
            record = normalize_record(record)
            record["_owner_id"] = row.get("owner_id")
            relationships.append(record)
    return relationships


def save_relationships_to_supabase(client, relationships):
    """Save CRM JSON plus its separately secured owner UUID; RLS validates ownership."""
    if not relationships:
        return
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    rows = []
    for record in relationships:
        if not record.get("id"):
            continue
        data = {key: value for key, value in record.items() if key != "_owner_id"}
        rows.append({
            "id": str(record["id"]),
            "data": data,
            "owner_id": record.get("_owner_id"),
            "updated_at": now,
        })
    # Keep requests comfortably sized as the CRM grows.
    for offset in range(0, len(rows), 100):
        client.table("relationships").upsert(rows[offset:offset + 100], on_conflict="id").execute()



def get_server_admin_client():
    """Create a server-side Supabase admin client. Never expose this key to the browser."""
    secret = st.secrets.get("supabase", {}).get("service_role_key", "")
    if not secret:
        return None
    return create_client(st.secrets["supabase"]["url"], secret)


def _excel_value(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    if value is None:
        return ""
    return value


def build_crm_excel(records):
    """Build a readable multi-sheet workbook from the latest Supabase records."""
    relationships, opportunities, tasks, timeline, documents, links = [], [], [], [], [], []
    for r in records:
        rid = r.get("id", "")
        common = {
            "Relationship ID": rid,
            "Name": r.get("name", ""),
            "Relationship Type": r.get("type", ""),
            "Phone": r.get("phone", ""),
            "Email": r.get("email", ""),
            "Address / Location": r.get("address") or r.get("location", ""),
            "Owner": r.get("owner", ""),
            "Stage": STAGE_LABEL.get(r.get("stage"), r.get("stage", "")),
            "Lead Source": r.get("leadSource", ""),
            "Created Date": r.get("createdDate", ""),
            "Last Activity": r.get("lastActivity", ""),
            "Notes": r.get("notes", ""),
        }
        relationships.append(common | {
            "Next Follow-up": followup_date(r),
            "Risk Profiling": r.get("riskProfiling", ""),
            "Referred By": r.get("referredBy", ""),
            "Dormant": r.get("isDormant", False),
            "Referral Source": r.get("isReferralSource", False),
            "Linked Relationships": "; ".join(
                str(x.get("id", "")) + (" (" + str(x.get("relation", "")) + ")" if x.get("relation") else "")
                for x in (r.get("linkedTo") or []) if isinstance(x, dict)
            ),
        })
        opportunities.append({
            "Relationship ID": rid, "Name": r.get("name", ""), "Owner": r.get("owner", ""),
            "Opportunity Type": r.get("opportunityType", ""),
            "Opportunity Value (INR)": r.get("opportunityValue", ""),
            "Probability (%)": r.get("probability", ""),
            "Stage": STAGE_LABEL.get(r.get("stage"), r.get("stage", "")),
            "Proposal Status": r.get("proposalStatus", ""),
            "Review Status": r.get("reviewStatus", ""),
            "Products Discussed": "; ".join(map(str, r.get("productsDiscussed", r.get("products", [])) or []))
                if isinstance(r.get("productsDiscussed", r.get("products", [])), list)
                else _excel_value(r.get("productsDiscussed", r.get("products", ""))),
            "Financial Details": _excel_value(r.get("financial", {})),
            "Planning Details": _excel_value(r.get("planning", {})),
        })
        for t in r.get("tasks", []) or []:
            tasks.append({"Relationship ID": rid, "Relationship Name": r.get("name", ""),
                          "Task ID": t.get("id", ""), "Task": t.get("text", ""),
                          "Owner": t.get("owner", r.get("owner", "")), "Due Date": t.get("dueDate", ""),
                          "Priority": t.get("priority", ""), "Status": t.get("status", "")})
        for item in r.get("timeline", []) or []:
            timeline.append({"Relationship ID": rid, "Relationship Name": r.get("name", ""),
                             "Date": item.get("date", ""), "Activity Type": item.get("type", ""),
                             "Activity": item.get("text", "")})
        for d in r.get("documents", []) or []:
            documents.append({"Relationship ID": rid, "Relationship Name": r.get("name", ""),
                              "Document": "Risk Profiling" if d.get("name") == "Risk Profile Form" else d.get("name", ""), "Status": d.get("status", "")})
        for link in r.get("linkedTo", []) or []:
            links.append({"Relationship ID": rid, "Relationship Name": r.get("name", ""),
                          "Linked Relationship ID": link.get("id", ""),
                          "Relationship": link.get("relation", "")})

    sheets = {
        "Relationships": relationships,
        "Opportunities": opportunities,
        "Tasks & Follow-ups": tasks,
        "Activity Timeline": timeline,
        "Documents": documents,
        "Relationship Links": links,
    }
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, rows in sheets.items():
            frame = pd.DataFrame(rows)
            if frame.empty:
                frame = pd.DataFrame(columns={
                    "Relationships": ["Relationship ID", "Name", "Relationship Type", "Phone", "Email", "Owner", "Stage"],
                    "Opportunities": ["Relationship ID", "Name", "Opportunity Value (INR)", "Stage"],
                    "Tasks & Follow-ups": ["Relationship ID", "Relationship Name", "Task", "Due Date", "Status"],
                    "Activity Timeline": ["Relationship ID", "Relationship Name", "Date", "Activity Type", "Activity"],
                    "Documents": ["Relationship ID", "Relationship Name", "Document", "Status"],
                    "Relationship Links": ["Relationship ID", "Relationship Name", "Linked Relationship ID", "Relationship"],
                }[sheet_name])
            frame.to_excel(writer, sheet_name=sheet_name, index=False)
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            from openpyxl.styles import Font, PatternFill, Alignment
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="252A36")
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            ws.row_dimensions[1].height = 28
            for col in ws.columns:
                letter = col[0].column_letter
                max_len = max((len(str(c.value)) if c.value is not None else 0) for c in col[:200])
                ws.column_dimensions[letter].width = min(max(max_len + 2, 13), 42)
    output.seek(0)
    return output.getvalue()


def render_admin():
    """Admin-only exports and account invitations."""
    if st.session_state.get("dd_role") != "admin":
        st.error("You do not have permission to access Admin tools.")
        return

    st.markdown("<h2 style='font-family:Fraunces,serif;'>Admin</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Manage access and export the complete CRM database.</p>', unsafe_allow_html=True)

    st.markdown("<h4 style='font-family:Fraunces,serif;'>CRM data export</h4>", unsafe_allow_html=True)
    st.write("Download the latest records saved in Supabase as a structured Excel workbook.")
    if st.button("Prepare latest CRM export", type="primary", key="prepare_crm_export"):
        try:
            client = st.session_state.get("supabase_client")
            if client is None:
                st.error("Database connection is unavailable. Sign in again.")
            else:
                # This query runs with the signed-in Admin session; Supabase RLS remains authoritative.
                response = (client.table("relationships")
                            .select("id,data,owner_id,updated_at")
                            .order("updated_at", desc=True).execute())
                records = []
                for row in response.data or []:
                    data = row.get("data")
                    if isinstance(data, dict):
                        records.append(normalize_record(data))
                st.session_state["dd_export_bytes"] = build_crm_excel(records)
                st.session_state["dd_export_count"] = len(records)
                st.session_state["dd_export_time"] = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
        except Exception as exc:
            st.error("Could not prepare the export. Details: {}".format(exc))

    if st.session_state.get("dd_export_bytes"):
        st.success("Prepared {} relationship records. Generated {}.".format(
            st.session_state.get("dd_export_count", 0), st.session_state.get("dd_export_time", "")))
        st.download_button(
            "Download Excel workbook (.xlsx)",
            data=st.session_state["dd_export_bytes"],
            file_name="AJ_Financial_DealDesk_CRM_{}.xlsx".format(datetime.date.today().isoformat()),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
        )

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("<h4 style='font-family:Fraunces,serif;'>Login credentials & access</h4>", unsafe_allow_html=True)
    st.write("Create accounts directly. Share temporary passwords securely; no email is sent.")
    admin_client = get_server_admin_client()
    if admin_client is None:
        st.warning("Account management requires the server-side Supabase secret key.")
        return
    with st.form("admin_create_user", clear_on_submit=True):
        email = st.text_input("Employee email address")
        name = st.text_input("Employee display name")
        password = st.text_input("Temporary password", type="password")
        role = st.selectbox("Access level", ["team", "admin"])
        submitted = st.form_submit_button("Create employee account")
    if submitted:
        if "@" not in email or not name.strip() or len(password) < 12:
            st.error("Enter a valid email, name and password of at least 12 characters.")
        else:
            uid = None
            try:
                result = admin_client.auth.admin.create_user({"email": email.strip(), "password": password, "email_confirm": True, "app_metadata": {"dealdesk_password_pending": True}})
                uid = result.user.id
                admin_client.table("user_roles").insert({"user_id": uid, "role": role, "display_name": name.strip()}).execute()
                st.success("Account created. Share the temporary password securely.")
            except Exception:
                if uid:
                    try:
                        admin_client.auth.admin.delete_user(uid)
                    except Exception:
                        st.warning("Account cleanup failed. Check Supabase Auth before retrying.")
                st.error("Account creation failed. Check whether the email already exists and verify Supabase configuration.")

    try:
        role_rows = (admin_client.table("user_roles")
                     .select("user_id,role,display_name,created_at")
                     .order("created_at", desc=False).execute().data or [])
        st.markdown("<h4 style='font-family:Fraunces,serif;margin-top:20px;'>Assigned DealDesk accounts</h4>", unsafe_allow_html=True)
        if role_rows:
            st.dataframe(pd.DataFrame([{
                "Display Name": row.get("display_name", ""),
                "Role": "Admin" if row.get("role") == "admin" else "Team Member",
                "User ID": row.get("user_id", ""),
                "Created": row.get("created_at", ""),
            } for row in role_rows]), use_container_width=True, hide_index=True)
        else:
            st.info("No role assignments were found in user_roles.")
    except Exception as exc:
        st.warning("Could not load account assignments. Details: {}".format(exc))

    if locals().get('role_rows'):
        choices = {str(r["user_id"]): r.get("display_name", "") + " — " + str(r["user_id"]) for r in role_rows if str(r["user_id"]) != str(st.session_state.get("dd_user_id"))}
        if choices:
            with st.form("admin_reset_password", clear_on_submit=True):
                target = st.selectbox("Employee to reset", list(choices), format_func=lambda x: choices[x])
                temp = st.text_input("New temporary password", type="password")
                reset = st.form_submit_button("Reset employee password")
            if reset:
                if len(temp) < 12:
                    st.error("Use at least 12 characters.")
                else:
                    try:
                        admin_client.auth.admin.update_user_by_id(target, {"password": temp, "app_metadata": {"dealdesk_password_pending": True}})
                        st.success("Password reset. Share the new temporary password securely.")
                    except Exception:
                        st.error("Password reset failed.")


def render_change_password(client, required=False):
    st.subheader("Set your new password" if required else "Change password")
    with st.form("dd_change_password", clear_on_submit=True):
        current = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        submit = st.form_submit_button("Update password")
    if submit:
        if len(new) < 12 or new != confirm or new == current:
            st.error("Use a different password of at least 12 characters and confirm it correctly.")
            return
        try:
            check = make_supabase_client()
            check.auth.sign_in_with_password({"email": st.session_state["dd_email"], "password": current})
            check.auth.update_user({"password": new})
            if required:
                server = get_server_admin_client()
                if server is None:
                    raise RuntimeError("Missing server key")
                server.auth.admin.update_user_by_id(st.session_state["dd_user_id"], {"app_metadata": {"dealdesk_password_pending": False}})
            check.auth.sign_out()
            clear_auth_state()
            for key in ("relationships", "relationships_baseline", "dd_export_bytes", "supabase_client", "dd_change_password_open"):
                st.session_state.pop(key, None)
            st.session_state["dd_password_updated"] = True
            st.rerun()
        except Exception:
            st.error("Password update could not be completed. If your old password no longer works, try the new password or contact your Admin.")


def persist_and_rerun(force_refresh=False):
    """Save only changed records and detect edits made by another user."""
    try:
        client = st.session_state.get("supabase_client")
        if client is None:
            st.error("Database connection is unavailable. Please sign in again.")
            return

        baseline_records = st.session_state.get("relationships_baseline", [])
        baseline = {str(record["id"]): record for record in baseline_records if record.get("id")}
        current = {str(record["id"]): record for record in st.session_state.relationships if record.get("id")}

        if current == baseline:
            if force_refresh:
                refreshed = load_relationships_from_supabase(client)
                st.session_state.relationships = refreshed
                st.session_state.relationships_baseline = copy.deepcopy(refreshed)
            st.rerun()
            return

        latest_response = client.table("relationships").select("id,data,owner_id").execute()
        latest = {
            str(row["id"]): {"data": row.get("data"), "owner_id": row.get("owner_id")}
            for row in (latest_response.data or [])
        }

        changed = []
        for record_id, record in current.items():
            previous = baseline.get(record_id)
            if record != previous:
                # Avoid silently overwriting another user's newer edit.
                if previous is not None and normalize_record(latest.get(record_id, {}).get("data") or {}) != {k: v for k, v in previous.items() if k != "_owner_id"}:
                    st.session_state.relationships = load_relationships_from_supabase(client)
                    st.session_state.relationships_baseline = copy.deepcopy(st.session_state.relationships)
                    st.error("This record was updated by another user while you were viewing it. The latest version has been reloaded; please review your change and try again.")
                    return
                if previous is None and record_id in latest:
                    st.session_state.relationships = load_relationships_from_supabase(client)
                    st.session_state.relationships_baseline = copy.deepcopy(st.session_state.relationships)
                    st.error("A record with this ID already exists. The latest CRM data has been reloaded.")
                    return
                changed.append(record)

        if changed:
            save_relationships_to_supabase(client, changed)

        refreshed = load_relationships_from_supabase(client)
        st.session_state.relationships = refreshed
        st.session_state.relationships_baseline = copy.deepcopy(refreshed)
        st.rerun()
    except Exception as exc:
        st.error("Your change could not be saved to Supabase. Details: {}".format(exc))


# ── State ─────────────────────────────────────────────────────────────────────
def init_state(client):
    if "relationships" not in st.session_state:
        try:
            stored = load_relationships_from_supabase(client)
            # Never insert demo/sample records automatically into a live CRM.
            st.session_state.relationships = stored
            st.session_state.relationships_baseline = copy.deepcopy(st.session_state.relationships)
        except Exception as exc:
            st.error("Supabase could not load the CRM records. Check your project URL, publishable key and database policies. Details: {}".format(exc))
            st.stop()
    if "relationships_baseline" not in st.session_state:
        st.session_state.relationships_baseline = copy.deepcopy(st.session_state.relationships)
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

def followup_date(r):
    return r.get("nextFollowUpDate", r.get("followUpDate")) or ""


def dashboard_groups(rels):
    opened = [r for r in rels if r["stage"] in OPEN_STAGES]
    closed = [r for r in rels if r["stage"] == "closed"]
    lost = [r for r in rels if r["stage"] == "not_interested"]
    pending = [r for r in rels if r["stage"] != "not_interested" and followup_date(r)]
    return [opened, closed, lost,
            [r for r in opened if r["stage"] == "new_call_opened"],
            [r for r in opened if r["stage"] == "discussion_ongoing"], closed + lost,
            [r for r in pending if followup_date(r) == iso()],
            [r for r in pending if followup_date(r) < iso()],
            [r for r in opened if days_between(r["stageEnteredDate"]) >= 3]]


def saved_selectbox(label, options, current, key, **kwargs):
    """Keep widget identity stable while syncing changes from persisted data."""
    current = current if current in options else options[0]
    sync_key = "dd_saved_widget_" + key
    if key not in st.session_state or st.session_state.get(sync_key) != current:
        st.session_state[key] = current
        st.session_state[sync_key] = current
    return st.selectbox(label, options, key=key, **kwargs)


def render_today():
    st.header("Business Dashboard")
    if st.button("Refresh dashboard"):
        persist_and_rerun(force_refresh=True)
    rels = st.session_state.relationships
    if st.session_state.get("dd_role") == "admin":
        owners = sorted({r["owner"] for r in rels})
        owner = st.selectbox("Employee", ["All employees"] + owners)
        if owner != "All employees":
            rels = [r for r in rels if r["owner"] == owner]
    if st.checkbox("Filter by original entry date"):
        dates = st.date_input("Entry date range", value=(datetime.date.today().replace(day=1), datetime.date.today()))
        if len(dates) == 2:
            rels = [r for r in rels if dates[0].isoformat() <= r.get("createdDate", "") <= dates[1].isoformat()]
    groups = dashboard_groups(rels)
    labels = ["Potential Opportunity", "Deals Converted", "Not Interested", "New Calls Opened", "Discussion Ongoing", "Conversion Rate", "Today's Follow-ups", "Overdue Follow-ups", "Stale Opportunities"]
    for row in range(3):
        for col, i in zip(st.columns(3), range(row*3, row*3+3)):
            g = groups[i]
            value = (format_value(sum(r.get("opportunityValue") or 0 for r in g)) or "₹0") if i < 3 else (f"{100*len(groups[1])/len(g):.1f}%" if g else "—") if i == 5 else len(g)
            with col:
                st.metric(labels[i], value)
                if i < 3: st.caption(f"{len(g)} relationships · recorded opportunity value")
                if st.button("View " + labels[i], key=f"dashboard_kpi_{i}", use_container_width=True):
                    st.session_state["dashboard_selection"] = i
    i = st.session_state.get("dashboard_selection", 7)
    st.subheader(labels[i])
    if not groups[i]: st.info("No matching relationships.")
    for r in groups[i]:
        with st.container(border=True):
            st.write(r["name"], "·", r["owner"], "·", STAGE_LABEL[r["stage"]])
            st.caption(f"{format_value(r.get('opportunityValue')) or '₹0'} | Follow-up: {followup_date(r) or 'Not scheduled'} | Entered: {r.get('createdDate', '')}")
            if st.button("Open profile", key="dash_profile_"+r["id"]):
                st.session_state.selected_profile = r["id"]
                st.rerun()
    st.subheader("Upcoming follow-ups · next 7 days")
    for r in sorted(rels, key=followup_date):
        if r["stage"] != "not_interested" and iso() < followup_date(r) <= iso(7):
            st.write(r["name"], "·", r["owner"], "·", followup_date(r))
            if st.button("Open profile", key="upcoming_"+r["id"]):
                st.session_state.selected_profile = r["id"]
                st.rerun()


def render_growth():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Growth</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">How AJ Financial is growing \u2014 and where it\'s getting stuck.</p>', unsafe_allow_html=True)

    rels   = st.session_state.relationships
    active = [r for r in rels if r["stage"] in OPEN_STAGES]
    total_val = sum(r.get("opportunityValue") or 0 for r in active)
    high_pri  = [r for r in active if compute_priority(r)["score"]>=55]
    stale     = [r for r in active if days_between(r["stageEnteredDate"])>=3]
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
    stalled   = sorted([r for r in active if days_between(r["stageEnteredDate"])>=3 and r["stage"]=="discussion_ongoing"],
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
    owner_f = c2.selectbox("Owner", ["All"]+sorted({r["owner"] for r in rels}), key="pipe_owner", label_visibility="collapsed")
    type_f  = c3.selectbox("Type",  ["All"]+sorted(set(RELATIONSHIP_TYPES) | {r["type"] for r in rels}), key="pipe_type", label_visibility="collapsed")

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

                    st.caption(f"Owner: {r['owner']} | Entered: {r.get('createdDate', 'Not recorded')}")
                    st.caption("Follow-up: " + (followup_date(r) or "Not scheduled"))
                    stage_labels = [s["label"] for s in STAGES]
                    new_lbl = saved_selectbox("Stage", stage_labels, stage["label"],
                                           key="move_{}_{}".format(r["id"], i),
                                           label_visibility="collapsed")
                    if new_lbl != stage["label"]:
                        nid = next(s["id"] for s in STAGES if s["label"]==new_lbl)
                        update_rel(r["id"], {"stage":nid, "stageEnteredDate":iso(),
                                             "timeline":r["timeline"]+[{"date":iso(),"type":"Stage change","text":"Moved to {}".format(new_lbl)}]})
                        persist_and_rerun()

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
              "Value":format_value(r.get("opportunityValue")) or "\u2014",
              "Age (days)":days_between(r["stageEnteredDate"]),"Health":compute_health(r),"_id":r["id"]}
             for r in st.session_state.relationships]
    if not data:
        st.info("No relationships found.")
        return
    df = pd.DataFrame(data)
    event = st.dataframe(df.drop(columns=["_id"]), use_container_width=True, hide_index=True,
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
                    persist_and_rerun()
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
                    persist_and_rerun()
            with c2:
                st.markdown('<div style="text-decoration:line-through;color:{s};">{txt}</div>'
                            '<div style="font-size:0.73rem;color:{s};">{rel}</div>'.format(
                                s=SUBTEXT, txt=t["text"], rel=t["rel_name"]), unsafe_allow_html=True)


def render_documents():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Documents</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">Entity-specific checklists and what\'s blocking onboarding.</p>', unsafe_allow_html=True)

    for r in [r for r in st.session_state.relationships if r["documents"]]:
        received = sum(1 for d in r["documents"] if d["status"]=="Received")
        total    = len(r["documents"])
        pct      = int(received/total*100) if total else 0
        pending  = ["Risk Profiling" if d["name"] == "Risk Profile Form" else d["name"] for d in r["documents"] if d["status"]=="Pending"]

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
            opts = ["Not recorded", "Growth", "Balance", "Conservative"]
            current = r.get("riskProfiling", "Not recorded")
            risk = saved_selectbox("Risk Profiling", opts, current, key="docs_risk_"+r["id"])
            if risk != current:
                r["riskProfiling"] = risk
                persist_and_rerun()
            if pending:
                st.markdown('<div style="font-size:0.78rem;color:{s};margin-top:4px;">Pending: {n}</div>'.format(
                    s=SUBTEXT, n=", ".join(pending)), unsafe_allow_html=True)


def render_reports():
    st.markdown("<h2 style='font-family:Fraunces,serif;'>Reports</h2>", unsafe_allow_html=True)
    st.markdown('<p class="dd-section-sub">A founder\'s view of the whole business, in one screen.</p>', unsafe_allow_html=True)

    rels   = st.session_state.relationships
    active = [r for r in rels if r["stage"] in OPEN_STAGES]
    by_src = {}
    for r in rels: by_src[r["leadSource"]] = by_src.get(r["leadSource"],0)+1
    fresh  = sum(1 for r in active if stage_age_status(days_between(r["stageEnteredDate"]))["tone"]=="fresh")
    aging  = sum(1 for r in active if stage_age_status(days_between(r["stageEnteredDate"]))["tone"]=="aging")
    stale  = sum(1 for r in active if stage_age_status(days_between(r["stageEnteredDate"]))["tone"]=="stale")
    by_own = [{"owner":o,"count":len([r for r in rels if r["owner"]==o]),
               "overdue":sum(1 for r in rels if r["owner"]==o for t in r["tasks"] if t["status"]!="Done" and t["dueDate"]<iso())}
              for o in OWNERS]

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
        st.markdown('<p style="color:{s};font-size:0.88rem;">{n} onboarding{pl} blocked on documentation.</p>'.format(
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

    with st.container():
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
        fdate = None
        if stage in ("New Call Opened", "Discussion Ongoing") or (stage == "Closed (Onboarded)" and st.checkbox("Schedule follow-up")):
            fdate = st.date_input("Next follow-up date", value=datetime.date.today()+datetime.timedelta(days=3), min_value=datetime.date.today())
        notes    = st.text_area("Notes *", placeholder="Add the key discussion points and relevant context")
        submitted = st.button("Add relationship", type="primary")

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
        if stage in ("New Call Opened", "Discussion Ongoing") and (fdate is None or fdate < datetime.date.today()): missing.append("Next follow-up date")
        if missing:
            st.error("Please complete all mandatory fields: {}.".format(", ".join(missing)))
        else:
            new_id   = "r{}-{}".format(len(st.session_state.relationships)+1, uuid.uuid4().hex[:6])
            stage_id = next(s["id"] for s in STAGES if s["label"]==stage)
            # Login integration will populate this session value from the authenticated user's profile.
            # Until authentication is implemented, new development records are clearly marked Unassigned.
            owner = st.session_state.get("dd_display_name") or st.session_state.get("dd_email")
            owner_id = st.session_state.get("dd_user_id")
            if not owner_id:
                st.error("Sign in again before adding a relationship.")
                return
            products = [p for p in products_selected if p != "Others"]
            if "Others" in products_selected:
                products.append("Others: {}".format(other_product.strip()))
            rel = {"id":new_id,"name":name.strip(),"type":type_val,"owner":owner,"_owner_id":owner_id,"leadSource":source,
                   "stage":stage_id,"stageEnteredDate":iso(),"lastActivity":iso(),"createdDate":iso(),
                   "opportunityValue":int(val),"opportunityType":"New Business","probability":None,
                   "phone":phone.strip(),"email":email.strip(),"location":"","address":address.strip(),
                   "productsDiscussed":products,"nextFollowUpDate":fdate.isoformat() if fdate else None,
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
            persist_and_rerun()


def render_relationship_delete(rel):
    """Delete one relationship using the signed-in admin's RLS-protected session."""
    if st.session_state.get("dd_role") != "admin":
        return
    rid = str(rel["id"])
    with st.expander("Delete relationship"):
        st.warning("This permanently deletes this relationship and its associated CRM tasks, documents and activity history stored in the record. This cannot be undone.")
        st.write("Relationship:", rel.get("name", rid))
        confirmed = st.checkbox("I confirm that I want to permanently delete this relationship.", key="delete_confirm_" + rid)
        if not st.button("Permanently delete relationship", key="delete_rel_" + rid, disabled=not confirmed):
            return
        client = st.session_state.get("supabase_client")
        if client is None:
            st.error("Database connection is unavailable. Please sign in again.")
            return
        try:
            rows = (client.table("relationships").select("id,data,owner_id,updated_at")
                    .eq("id", rid).execute()).data or []
            if len(rows) != 1:
                st.error("Relationship not found or access denied. Sign in again to refresh your records.")
                return
            row = rows[0]
            expected = {k: v for k, v in rel.items() if k != "_owner_id"}
            if normalize_record(row.get("data") or {}) != expected or row.get("owner_id") != rel.get("_owner_id"):
                st.error("This relationship has changed. Sign in again to review its latest details before deleting.")
                return
            query = client.table("relationships").delete().eq("id", rid)
            if row.get("updated_at") is None:
                query = query.is_("updated_at", "null")
            else:
                query = query.eq("updated_at", row["updated_at"])
            deleted = query.execute().data or []
            if not any(str(item.get("id")) == rid for item in deleted):
                st.error("Deletion was not confirmed. The record may have changed or database permissions may prevent deletion.")
                return
        except Exception as exc:
            st.error("Deletion could not be confirmed. Refresh your records before retrying. Details: {}".format(exc))
            return
        # Clear stale records and prepared exports; do not upsert the deleted row.
        st.session_state.pop("relationships", None)
        st.session_state.pop("relationships_baseline", None)
        for key in ("dd_export_bytes", "dd_export_count", "dd_export_time"):
            st.session_state.pop(key, None)
        st.session_state.selected_profile = None
        st.session_state.active_view = "Today"
        st.session_state["dd_delete_notice"] = "Relationship deleted successfully."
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

    render_relationship_delete(rel)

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

        st.write("Address:", rel.get("address") or rel.get("location") or "Not recorded")
        st.write("Products discussed:", ", ".join(rel.get("productsDiscussed") or []))
        with st.form("edit_opportunity_"+rel["id"]):
            amount = st.number_input("Estimated opportunity value (₹)", min_value=0, value=int(rel.get("opportunityValue") or 0), step=100000)
            if st.form_submit_button("Save opportunity value"):
                rel["opportunityValue"] = amount
                persist_and_rerun()
        st.write("Next follow-up:", followup_date(rel) or "Not scheduled")
        if rel["stage"] != "not_interested":
            with st.form("edit_followup_"+rel["id"]):
                old_date = followup_date(rel)
                date = st.date_input("Reschedule / schedule follow-up", value=datetime.date.fromisoformat(old_date) if old_date else datetime.date.today())
                if st.form_submit_button("Save follow-up date"):
                    rel["nextFollowUpDate"] = date.isoformat()
                    rel["timeline"].append({"date":iso(), "type":"Follow-up", "text":"Follow-up scheduled for " + date.isoformat()})
                    persist_and_rerun()
            if old_date and st.button("Complete follow-up", key="complete_followup_"+rel["id"]):
                rel["nextFollowUpDate"] = None
                rel["timeline"].append({"date":iso(), "type":"Follow-up", "text":"Follow-up completed (scheduled " + old_date + ")"})
                persist_and_rerun()

        # Tasks
        st.markdown('<h4 style="font-family:Fraunces,serif;margin-top:20px;">Tasks</h4>', unsafe_allow_html=True)
        for t in rel["tasks"]:
            ca, cb = st.columns([1, 10])
            with ca:
                if st.button("\u2713" if t["status"]=="Done" else "\u25cb", key="ptask_{}".format(t["id"])):
                    t["status"] = "Open" if t["status"]=="Done" else "Done"; persist_and_rerun()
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
                persist_and_rerun()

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
        for icon, val in [("\U0001f4de", rel.get("phone")), ("\u2709\ufe0f", rel.get("email")), ("\U0001f4cd", rel.get("location"))]:
            if val:
                st.markdown('<div style="font-size:0.88rem;color:{t};margin-bottom:8px;">{i} {v}</div>'.format(t=TEXT, i=icon, v=val), unsafe_allow_html=True)

        # Documents
        risk_options = ["Not recorded", "Growth", "Balance", "Conservative"]
        current_risk = rel.get("riskProfiling", "Not recorded")
        risk = saved_selectbox("Risk Profiling", risk_options, current_risk, key="risk_"+rel["id"])
        if risk != current_risk:
            rel["riskProfiling"] = risk
            persist_and_rerun()
        if rel["documents"]:
            st.markdown('<h4 style="font-family:Fraunces,serif;margin-top:20px;">Documents</h4>', unsafe_allow_html=True)
            doc_statuses = ["Required","Received","Pending","Needs Verification","Not Applicable","Expired / Renewal Required"]
            for i, d in enumerate(rel["documents"]):
                clr = GREEN if d["status"]=="Received" else RED if d["status"]=="Pending" else SUBTEXT
                st.markdown('<div style="font-size:0.8rem;font-weight:600;color:{t};margin-top:8px;">{n}</div>'.format(t=TEXT, n="Risk Profiling" if d["name"] == "Risk Profile Form" else d["name"]), unsafe_allow_html=True)
                idx = doc_statuses.index(d["status"]) if d["status"] in doc_statuses else 2
                ns  = saved_selectbox("Status", doc_statuses, doc_statuses[idx], key="doc_{}_{}".format(rel["id"],i), label_visibility="collapsed")
                if ns != d["status"]:
                    d["status"] = ns; persist_and_rerun()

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
    if st.query_params.get("type") in ("recovery", "invite") or st.session_state.get("dd_recovery_verified"):
        render_password_recovery()
        return
    client = get_authenticated_client()
    if client is None:
        render_login()
        return
    if st.session_state.get("dd_password_pending"):
        render_change_password(client, required=True)
        return
    init_state(client)
    if st.session_state.get("dd_delete_notice"):
        st.success(st.session_state.pop("dd_delete_notice"))

    # Sidebar
    st.sidebar.markdown(
        '<div style="padding:8px 0 20px;">'
        '<div style="font-size:0.65rem;letter-spacing:2px;color:{s};font-weight:700;">AJ FINANCIAL</div>'
        '<div style="font-family:Fraunces,serif;font-size:1.7rem;color:#fff;font-weight:500;line-height:1.1;'
        'background:linear-gradient(135deg,#fff 0%,#bbb 100%);-webkit-background-clip:text;'
        '-webkit-text-fill-color:transparent;">DealDesk</div>'
        '</div>'.format(s=SUBTEXT),
        unsafe_allow_html=True)

    st.sidebar.markdown("<div style='color:{};font-size:0.75rem;margin:4px 0 10px;'>Signed in: {}<br>Role: {}</div>".format(
        SUBTEXT,
        st.session_state.get("dd_email", ""),
        st.session_state.get("dd_role", "").title(),
    ), unsafe_allow_html=True)
    if st.sidebar.button("Sign out", use_container_width=True):
        try:
            client.auth.sign_out()
        finally:
            clear_auth_state()
            st.session_state.pop("relationships", None)
            st.session_state.pop("relationships_baseline", None)
            st.session_state.pop("dd_export_bytes", None)
            st.session_state.pop("supabase_client", None)
            st.rerun()

    if st.sidebar.button("Change password"):
        st.session_state["dd_change_password_open"] = True
    if st.session_state.get("dd_change_password_open"):
        if st.button("Cancel password change"):
            st.session_state.pop("dd_change_password_open", None)
            st.rerun()
        render_change_password(client)
        return

    VIEWS = ["Today","Growth","Pipeline","Relationships","Tasks","Documents","Reports"]
    if st.session_state.get("dd_role") == "admin":
        VIEWS.append("Admin")
    if st.session_state.get("active_view") not in VIEWS:
        st.session_state.active_view = "Today"

    # Route: Add form
    if st.session_state.show_add:
        render_add_form(); return

    # Route: Profile
    if st.session_state.selected_profile:
        render_profile(); return

    if ("dd_navigation" not in st.session_state
            or st.session_state.get("dd_navigation_synced") != st.session_state.active_view
            or st.session_state.get("dd_navigation") not in VIEWS):
        st.session_state["dd_navigation"] = st.session_state.active_view
    chosen = st.sidebar.radio("Navigation", VIEWS, key="dd_navigation",
                              label_visibility="collapsed")
    st.session_state.active_view = chosen
    st.session_state["dd_navigation_synced"] = chosen

    st.sidebar.markdown('<hr style="border-color:#1C1C23;margin:12px 0;">', unsafe_allow_html=True)
    if st.sidebar.button("+ Add relationship", type="primary", use_container_width=True):
        st.session_state.show_add = True; st.rerun()

    dispatch = {"Today":render_today,"Growth":render_growth,"Pipeline":render_pipeline,
                "Relationships":render_relationships,"Tasks":render_tasks,
                "Documents":render_documents,"Reports":render_reports,
                "Admin":render_admin}
    dispatch[chosen]()


if __name__ == "__main__":
    main()
