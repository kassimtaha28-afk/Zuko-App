import base64
import hashlib
import io
import json
import os
import re
import uuid
from datetime import datetime, date
from PIL import Image
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

# --- 1. PAGE CONFIG & ASSETS ---
COMPANION_NAME = "Zuko"
API_KEY = st.secrets["GEMINI_API_KEY"]
USERS_FILE = "zuko_users.json"

st.set_page_config(
    page_title=COMPANION_NAME,
    page_icon="logo.png",
    layout="centered",
    initial_sidebar_state="collapsed",
)

def get_logo_base64():
    for fname in ["logo.png", "Zuko.jpeg", "zuko.png"]:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode()
    return ""

logo_b64 = get_logo_base64()
logo_path = "logo.png" if os.path.exists("logo.png") else ("Zuko.jpeg" if os.path.exists("Zuko.jpeg") else "🦦")

# --- 2. USER ACCOUNTS & PER-USER DATA STORAGE ---
def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def load_users() -> dict:
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(users: dict):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def user_data_file(username: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", username.lower())
    return f"zuko_data_{safe}.json"

def default_user_state() -> dict:
    first_id = str(uuid.uuid4())[:8]
    return {
        "plan": "Free",
        "budget_limit": 50.0,
        "spending_log": [],
        "subscriptions": [
            {"name": "Spotify Student", "amount": 5.99, "due_day": 28},
            {"name": "Phone Plan", "amount": 10.00, "due_day": 1},
        ],
        "planner": [
            {"time": "09:00", "title": "Morning review & emails", "done": False},
            {"time": "16:30", "title": "Study / focus block", "done": False},
        ],
        "habits": [
            {"name": "No impulse buys today", "streak": 3, "last_done": ""},
            {"name": "30 mins deep focus", "streak": 5, "last_done": ""},
            {"name": "Drink 2L water", "streak": 2, "last_done": ""},
        ],
        "inbox_summaries": [],
        "morning_brief": "",
        "morning_brief_date": "",
        "active_thread": first_id,
        "threads": {
            first_id: {"title": "New thread", "messages": []}
        },
        "mood": "Alert & Ready",
    }

def load_user_data(username: str):
    path = user_data_file(username)
    base = default_user_state()
    if os.path.exists(path):
        with open(path, "r") as f:
            saved = json.load(f)
            base.update(saved)
    for k, v in base.items():
        st.session_state[k] = v

def save_user_data():
    username = st.session_state.get("current_user", "guest")
    keys = [
        "plan", "budget_limit", "spending_log", "subscriptions",
        "planner", "habits", "inbox_summaries", "morning_brief",
        "morning_brief_date", "active_thread", "threads", "mood"
    ]
    data = {k: st.session_state[k] for k in keys if k in st.session_state}
    with open(user_data_file(username), "w") as f:
        json.dump(data, f, indent=2)

# Initialize session defaults
if "current_user" not in st.session_state:
    st.session_state.current_user = "guest"
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Zuko"
if "data_loaded_for" not in st.session_state:
    load_user_data(st.session_state.current_user)
    st.session_state.data_loaded_for = st.session_state.current_user

# --- 3. GROK-STYLE OBSIDIAN DARK UI + 5-TAB BOTTOM NAV BAR ---
st.html("""
<style>
@import url('https://googleapis.com');

html, body, .stApp, button, input, textarea, p, h1, h2, h3, label {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}
[data-testid="stIconMaterial"] {
    font-family: "Material Symbols Rounded" !important;
}
code, pre {
    font-family: 'JetBrains Mono', monospace !important;
}

/* Hide Streamlit Chrome */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], section[data-testid="stSidebar"] {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* Grok-Style Obsidian Canvas with Subtle Otter Teal Glow */
.stApp {
    background:
        radial-gradient(ellipse 75% 38% at 50% -8%, rgba(45, 212, 191, 0.14) 0%, transparent 68%),
        #090c0f !important;
    color: #f3f4f6 !important;
}

.block-container {
    max-width: 720px !important;
    padding-top: 1rem !important;
    padding-bottom: 150px !important;
}

/* Glass Cards & Smart Widgets */
.grok-card {
    background: #11161b;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    padding: 16px 18px;
    margin-bottom: 12px;
}
.grok-card-accent {
    background: linear-gradient(145deg, #131c21 0%, #0e1418 100%);
    border: 1px solid rgba(45, 212, 191, 0.25);
    border-radius: 20px;
    padding: 18px 20px;
    margin-bottom: 14px;
}
.stat-eyebrow {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.7px;
    text-transform: uppercase;
    color: #9ca3af;
}
.stat-num {
    font-size: 26px;
    font-weight: 700;
    color: #f9fafb;
    margin-top: 2px;
}
.stat-sub {
    font-size: 12.5px;
    color: #9ca3af;
}
.bar-bg {
    width: 100%; height: 7px;
    background: #1f2937;
    border-radius: 99px;
    overflow: hidden;
    margin-top: 10px;
}
.bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #c4743b, #2dd4bf);
    border-radius: 99px;
}

/* Spend Alert Banners */
.alert-danger {
    background: rgba(239, 68, 68, 0.14);
    border: 1px solid rgba(239, 68, 68, 0.45);
    color: #fca5a5;
    border-radius: 14px;
    padding: 12px 16px;
    font-size: 13.5px;
    font-weight: 500;
    margin-bottom: 12px;
}
.alert-warn {
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(245, 158, 11, 0.45);
    color: #fcd34d;
    border-radius: 14px;
    padding: 12px 16px;
    font-size: 13.5px;
    font-weight: 500;
    margin-bottom: 12px;
}

/* Live Smart Widget Strip (Compact Top Bar on Chat) */
.widget-strip {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 16px;
}
.mini-widget {
    background: #11161b;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    padding: 10px 12px;
    text-align: left;
}
.mini-w-label {
    font-size: 11px;
    color: #9ca3af;
    font-weight: 500;
}
.mini-w-val {
    font-size: 15px;
    font-weight: 700;
    color: #f3f4f6;
    margin-top: 2px;
}

/* Otter Animations */
@keyframes otter-float {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-5px); }
    100% { transform: translateY(0px); }
}
@keyframes otter-pulse {
    0% { transform: scale(1); box-shadow: 0 0 10px rgba(196, 116, 59, 0.4); }
    50% { transform: scale(1.07); box-shadow: 0 0 24px rgba(45, 212, 191, 0.8); }
    100% { transform: scale(1); box-shadow: 0 0 10px rgba(196, 116, 59, 0.4); }
}
.hero-otter {
    width: 74px; height: 74px;
    border-radius: 22px;
    border: 2.5px solid #c4743b;
    animation: otter-float 3.4s ease-in-out infinite;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.5);
}
.hero-otter-think {
    width: 74px; height: 74px;
    border-radius: 22px;
    border: 2.5px solid #2dd4bf;
    animation: otter-pulse 0.85s ease-in-out infinite;
}

/* Buttons */
.stButton > button {
    background: #151b22 !important;
    color: #f3f4f6 !important;
    border: 1px solid rgba(255, 255, 255, 0.10) !important;
    border-radius: 12px !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    padding: 8px 14px !important;
    transition: all 0.15s ease !important;
}
.stButton > button:hover {
    background: #1e2630 !important;
    border-color: rgba(45, 212, 191, 0.45) !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #c4743b, #a85d2a) !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 600 !important;
}

/* Chat Bubbles (Grok Minimalist Dark) */
div[data-testid="stChatMessage"] {
    background: #11161b !important;
    border: 1px solid rgba(255, 255, 255, 0.07) !important;
    border-radius: 18px !important;
    padding: 14px 16px !important;
    margin-bottom: 10px !important;
    font-size: 15px !important;
    line-height: 1.6 !important;
}
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: #192129 !important;
    border: 1px solid rgba(196, 116, 59, 0.35) !important;
    margin-left: 12% !important;
}

/* Position Streamlit's Bottom Chat Input Cleanly Above Our 5-Tab Bottom Bar */
[data-testid="stBottom"] {
    bottom: 72px !important;
    background: linear-gradient(to top, #090c0f 65%, rgba(9, 12, 15, 0) 100%) !important;
    border-top: none !important;
    padding-bottom: 6px !important;
}
[data-testid="stBottom"] > div {
    background: transparent !important;
}
[data-testid="stChatInput"] {
    max-width: 690px !important;
    margin: 0 auto !important;
    background: #141a20 !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    border-radius: 22px !important;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.5) !important;
}
[data-testid="stChatInput"] textarea {
    color: #f3f4f6 !important;
}
[data-testid="stChatInput"] button {
    background: #c4743b !important;
    color: #ffffff !important;
    border-radius: 14px !important;
}

/* --- FIXED 5-TAB BOTTOM NAVIGATION BAR WITH RAISED ZUKO CENTREPIECE --- */
.bottom-nav-dock {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: 70px;
    background: rgba(12, 16, 21, 0.94);
    backdrop-filter: blur(18px);
    border-top: 1px solid rgba(255, 255, 255, 0.09);
    z-index: 9999;
    display: flex;
    justify-content: center;
    align-items: center;
}
.bottom-nav-inner {
    width: 100%;
    max-width: 560px;
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    align-items: center;
    text-align: center;
    padding: 0 8px;
}
.nav-item {
    text-decoration: none !important;
    color: #8b95a1 !important;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 3px;
    font-size: 11px;
    font-weight: 500;
    padding: 6px 0;
    transition: color 0.15s ease;
}
.nav-item:hover {
    color: #f3f4f6 !important;
}
.nav-item.active {
    color: #2dd4bf !important;
    font-weight: 600;
}
.nav-icon {
    font-size: 19px;
    line-height: 1;
}

/* Raised Centrepiece Otter Button */
.nav-center-wrap {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-top: -22px;
    text-decoration: none !important;
}
.nav-center-orb {
    width: 52px;
    height: 52px;
    border-radius: 18px;
    background: linear-gradient(135deg, #c4743b, #134e4a);
    padding: 2.5px;
    box-shadow: 0 6px 20px rgba(196, 116, 59, 0.45);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.nav-center-wrap.active .nav-center-orb {
    background: linear-gradient(135deg, #2dd4bf, #c4743b);
    box-shadow: 0 6px 24px rgba(45, 212, 191, 0.55);
    transform: translateY(-2px);
}
.nav-center-orb img {
    width: 100%;
    height: 100%;
    border-radius: 15.5px;
    object-fit: cover;
    display: block;
}
.nav-center-label {
    font-size: 11px;
    font-weight: 700;
    color: #f3f4f6;
    margin-top: 3px;
}
.nav-center-wrap.active .nav-center-label {
    color: #2dd4bf;
}

/* Tier Pricing Cards */
.tier-card {
    background: #11161b;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 18px;
    padding: 18px;
    margin-bottom: 12px;
}
.tier-card.featured {
    border: 1.5px solid #c4743b;
    background: linear-gradient(160deg, #181715 0%, #11161b 100%);
}
.tier-badge {
    display: inline-block;
    background: rgba(196, 116, 59, 0.22);
    color: #f7d9b9;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 6px;
}

@media (max-width: 640px) {
    .widget-strip {
        grid-template-columns: 1fr 1fr;
    }
    .block-container {
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
}
</style>
""")

# --- 4. HANDLE URL QUERY PARAM NAVIGATION FOR BOTTOM BAR ---
query_tab = st.query_params.get("tab")
if query_tab in ["Home", "Money", "Zuko", "Tasks", "Profile"]:
    st.session_state.active_tab = query_tab

# --- 5. HELPER FUNCTIONS & AI MODELS ---
class CompanionResponse(BaseModel):
    reply: str
    spent_item: str
    spent_amount: float
    new_task: str
    completed_task: str
    mood_emoji: str

class ReceiptResult(BaseModel):
    store_name: str
    total_amount: float
    summary: str

class InboxSummary(BaseModel):
    priority_level: str
    summary: str
    action_items: list[str]

def call_gemini(contents, system_prompt, response_schema=None):
    client = genai.Client(api_key=API_KEY)
    try:
        candidates = [
            m.name.replace("models/", "")
            for m in client.models.list()
            if "flash" in m.name.lower()
            and "image" not in m.name.lower()
            and "audio" not in m.name.lower()
            and "tts" not in m.name.lower()
        ]
    except Exception:
        candidates = []
    if not candidates:
        candidates = ["gemini-3.8-flash", "gemini-3-flash-preview", "gemini-flash-latest"]

    last_err = ""
    for model_name in candidates:
        try:
            cfg = types.GenerateContentConfig(system_instruction=system_prompt)
            if response_schema:
                cfg = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                )
            resp = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=cfg,
            )
            return resp.parsed if response_schema else resp.text, None
        except Exception as e:
            last_err = f"({model_name}): {e}"
    return None, last_err

# Common calculations
total_spent = sum(x["amount"] for x in st.session_state.spending_log)
budget_limit = st.session_state.budget_limit
budget_remaining = max(0.0, budget_limit - total_spent)
pct_used = int((total_spent / budget_limit) * 100) if budget_limit > 0 else 0
open_tasks = [t for t in st.session_state.planner if not t["done"]]
top_streak = max([h["streak"] for h in st.session_state.habits], default=0)

# Spend Alert Helper
def render_spend_alert():
    if total_spent > budget_limit:
        over = total_spent - budget_limit
        st.html(f"<div class='alert-danger'>🚨 <b>Spend Alert:</b> You are <b>£{over:.2f} over</b> your £{budget_limit:.2f} budget! Zuko recommends pausing non-essential buys today.</div>")
    elif pct_used >= 80:
        st.html(f"<div class='alert-warn'>⚠️ <b>Budget Heads-Up:</b> You've used <b>{pct_used}%</b> of your budget (£{budget_remaining:.2f} left).</div>")

# ==============================================================================
# TAB 1: HOME (SMART MORNING BRIEFING + LIVE SMART WIDGETS)
# ==============================================================================
if st.session_state.active_tab == "Home":
    user_label = "Guest" if st.session_state.current_user == "guest" else st.session_state.current_user
    st.markdown(f"### ☀️ Good { 'morning' if datetime.now().hour < 12 else ('afternoon' if datetime.now().hour < 18 else 'evening') }, {user_label}")
    st.caption(f"{datetime.now().strftime('%A, %d %B %Y')} · Plan: **{st.session_state.plan}**")

    render_spend_alert()

    # Live Smart Widgets Row
    c1, c2, c3 = st.columns(3)
    with c1:
        st.html(f"<div class='grok-card'><div class='stat-eyebrow'>💸 Budget Left</div><div class='stat-num'>£{budget_remaining:.2f}</div><div class='stat-sub'>£{total_spent:.2f} / £{budget_limit:.0f}</div></div>")
    with c2:
        st.html(f"<div class='grok-card'><div class='stat-eyebrow'>✅ Today's Tasks</div><div class='stat-num'>{len(open_tasks)}</div><div class='stat-sub'>Remaining on planner</div></div>")
    with c3:
        st.html(f"<div class='grok-card'><div class='stat-eyebrow'>🔥 Top Habit Streak</div><div class='stat-num'>{top_streak}d</div><div class='stat-sub'>Keep the chain alive</div></div>")

    # Smart Morning Briefing Card
    st.html("<div class='grok-card-accent'><div class='stat-eyebrow' style='color:#2dd4bf;'>🦦 Zuko Smart Morning Brief</div></div>")
    today_str = str(date.today())
    if st.button("✨ Generate / Refresh Morning Summary", use_container_width=True) or (
        not st.session_state.morning_brief and st.session_state.plan != "Free"
    ):
        with st.spinner("Zuko is checking your schedule, bills, inbox & spending..."):
            brief_prompt = f"""
            Give a crisp, encouraging 4-bullet Smart Morning Briefing for {user_label}.
            Data:
            - Budget: £{total_spent:.2f} spent of £{budget_limit:.2f} (£{budget_remaining:.2f} left).
            - Upcoming subscriptions: {st.session_state.subscriptions}.
            - Today's planner tasks: {[t['title'] for t in open_tasks]}.
            - Recent Smart Inbox summaries: {st.session_state.inbox_summaries[-2:]}.
            Remind them of any important emails/calls to follow up on, upcoming bills, and their #1 focus task. Keep it under 110 words.
            """
            res, err = call_gemini(brief_prompt, "You are Zuko, a helpful daily life co-pilot.")
            if res:
                st.session_state.morning_brief = res
                st.session_state.morning_brief_date = today_str
                save_user_data()
                st.rerun()
            elif err:
                st.error(err)

    if st.session_state.morning_brief:
        st.info(st.session_state.morning_brief)
    else:
        st.caption("Tap the button above for Zuko's instant summary of your emails, calls, bills, and focus plan for today.")

    # Upcoming Subscription Radar Preview
    st.markdown("#### 📡 Subscription Radar")
    for sub in st.session_state.subscriptions:
        st.html(f"<div class='grok-card' style='padding:12px 16px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;'><span><b>{sub['name']}</b> <span style='color:#9ca3af;font-size:12px;'>· Bills on day {sub['due_day']}</span></span><span style='color:#2dd4bf;font-weight:700;'>£{sub['amount']:.2f}/mo</span></div>")

# ==============================================================================
# TAB 2: MONEY (BUDGET, RECEIPT SCANNER & SUBSCRIPTION RADAR)
# ==============================================================================
elif st.session_state.active_tab == "Money":
    st.markdown("### 💸 Money & Receipt Scanner")
    render_spend_alert()

    # Budget Progress Card
    st.html(f"""
    <div class='grok-card-accent'>
        <div style='display:flex;justify-content:space-between;align-items:flex-end;'>
            <div>
                <div class='stat-eyebrow'>Remaining Budget</div>
                <div class='stat-num'>£{budget_remaining:.2f}</div>
            </div>
            <div style='text-align:right;'>
                <div class='stat-sub'>Spent: <b>£{total_spent:.2f}</b> / £{budget_limit:.2f}</div>
                <div style='color:#2dd4bf;font-size:12px;font-weight:600;'>{min(100, pct_used)}% used</div>
            </div>
        </div>
        <div class='bar-bg'><div class='bar-fill' style='width:{min(100, pct_used)}%;'></div></div>
    </div>
    """)

    # Receipt Photo Scanner
    st.markdown("#### 📸 Scan a Receipt")
    st.caption("Upload or snap a photo of any receipt—Zuko reads the store & total and logs it automatically.")
    receipt_file = st.file_uploader("Upload receipt image", type=["png", "jpg", "jpeg", "webp"], label_visibility="collapsed")
    if receipt_file is not None:
        img = Image.open(receipt_file)
        st.image(img, width=220)
        if st.button("🦦 Scan & Log Receipt", type="primary", use_container_width=True):
            with st.spinner("Zuko is reading your receipt..."):
                parsed, err = call_gemini(
                    [img, "Extract the store name, total amount paid as a float number, and a 3-word summary of what was bought."],
                    "You are a precise receipt scanner.",
                    response_schema=ReceiptResult,
                )
                if parsed:
                    st.session_state.spending_log.append({
                        "item": f"{parsed.store_name} ({parsed.summary})",
                        "amount": parsed.total_amount,
                        "time": datetime.now().strftime("%d %b, %H:%M"),
                    })
                    save_user_data()
                    st.success(f"Logged £{parsed.total_amount:.2f} at {parsed.store_name}!")
                    st.rerun()
                else:
                    st.error(f"Could not read receipt: {err}")

    # Manual Expense & Budget Limit Controls
    with st.expander("➕ Add Expense Manually or Set Budget Limit"):
        new_lim = st.number_input("Budget Limit (£)", min_value=1.0, value=float(budget_limit), step=5.0)
        if st.button("Save Budget Limit"):
            st.session_state.budget_limit = new_lim
            save_user_data()
            st.rerun()
        st.divider()
        c_i, c_a = st.columns([0.68, 0.32])
        with c_i:
            item_in = st.text_input("Item", placeholder="e.g., Tesco meal deal")
        with c_a:
            amt_in = st.number_input("£ Amount", min_value=0.0, step=0.5)
        if st.button("Add Expense") and item_in and amt_in > 0:
            st.session_state.spending_log.append({
                "item": item_in,
                "amount": amt_in,
                "time": datetime.now().strftime("%d %b, %H:%M"),
            })
            save_user_data()
            st.rerun()

    # Subscription Radar Manager
    st.markdown("#### 📡 Subscription Radar")
    with st.expander("➕ Track a Recurring Subscription"):
        s_name = st.text_input("Service Name", placeholder="e.g., Netflix, Gym, iCloud")
        s_amt = st.number_input("Monthly Cost (£)", min_value=0.0, step=1.0)
        s_day = st.number_input("Billing Day of Month (1-31)", min_value=1, max_value=31, value=15)
        if st.button("Add to Subscription Radar") and s_name and s_amt > 0:
            st.session_state.subscriptions.append({"name": s_name, "amount": s_amt, "due_day": int(s_day)})
            save_user_data()
            st.rerun()

    for idx, sub in enumerate(st.session_state.subscriptions):
        col_s1, col_s2 = st.columns([0.82, 0.18])
        with col_s1:
            st.html(f"<div class='grok-card' style='padding:11px 15px;margin-bottom:6px;'><b>{sub['name']}</b> · £{sub['amount']:.2f}/mo <span style='color:#9ca3af;font-size:12px;'>(Due day {sub['due_day']})</span></div>")
        with col_s2:
            if st.button("✕", key=f"del_sub_{idx}"):
                st.session_state.subscriptions.pop(idx)
                save_user_data()
                st.rerun()

    # Transaction History
    st.markdown("#### 🧾 Recent Spending")
    if not st.session_state.spending_log:
        st.caption("No spending logged yet.")
    else:
        for idx, entry in reversed(list(enumerate(st.session_state.spending_log))):
            c_e1, c_e2 = st.columns([0.84, 0.16])
            with c_e1:
                st.html(f"<div class='grok-card' style='padding:11px 15px;margin-bottom:6px;'><b>£{entry['amount']:.2f}</b> — {entry['item']} <span style='float:right;color:#9ca3af;font-size:12px;'>{entry['time']}</span></div>")
            with c_e2:
                if st.button("🗑", key=f"del_log_{idx}"):
                    st.session_state.spending_log.pop(idx)
                    save_user_data()
                    st.rerun()

# ==============================================================================
# TAB 3: TASKS (DAILY PLANNER, HABIT STREAKS & SMART INBOX)
# ==============================================================================
elif st.session_state.active_tab == "Tasks":
    st.markdown("### ✅ Daily Planner, Habits & Smart Inbox")

    sub_tab1, sub_tab2, sub_tab3 = st.tabs(["📅 Daily Planner", "🔥 Habit Streaks", "📨 Smart Inbox"])

    # --- SUB-TAB 1: DAILY PLANNER ---
    with sub_tab1:
        c_t1, c_t2, c_t3 = st.columns([0.25, 0.55, 0.20])
        with c_t1:
            t_time = st.text_input("Time", value="17:00", label_visibility="collapsed")
        with c_t2:
            t_title = st.text_input("Task", placeholder="e.g., Revise chemistry / Call coach", label_visibility="collapsed")
        with c_t3:
            if st.button("Add", use_container_width=True) and t_title:
                st.session_state.planner.append({"time": t_time, "title": t_title, "done": False})
                save_user_data()
                st.rerun()

        st.html("<div style='height:8px;'></div>")
        if not st.session_state.planner:
            st.caption("Your daily schedule is clear.")
        else:
            for i, item in enumerate(st.session_state.planner):
                checked = st.checkbox(f"**{item['time']}** — {item['title']}", value=item["done"], key=f"plan_{i}")
                if checked != item["done"]:
                    st.session_state.planner[i]["done"] = checked
                    save_user_data()
                    st.rerun()

    # --- SUB-TAB 2: HABIT STREAK TRACKER ---
    with sub_tab2:
        st.caption("Tap a habit each day you complete it to grow your streak.")
        h_c1, h_c2 = st.columns([0.78, 0.22])
        with h_c1:
            new_habit = st.text_input("New habit", placeholder="e.g., Read 15 pages", label_visibility="collapsed")
        with h_c2:
            if st.button("＋ Habit", use_container_width=True) and new_habit:
                st.session_state.habits.append({"name": new_habit, "streak": 0, "last_done": ""})
                save_user_data()
                st.rerun()

        today_s = str(date.today())
        for idx, h in enumerate(st.session_state.habits):
            done_today = h.get("last_done") == today_s
            col_h1, col_h2 = st.columns([0.72, 0.28])
            with col_h1:
                st.html(f"<div class='grok-card' style='padding:12px 15px;margin-bottom:8px;'><b>{h['name']}</b><br><span style='color:#f59e0b;font-size:12.5px;font-weight:600;'>🔥 {h['streak']} day streak</span></div>")
            with col_h2:
                btn_lbl = "✅ Done" if done_today else "Check In"
                if st.button(btn_lbl, key=f"hab_{idx}", type="primary" if not done_today else "secondary", use_container_width=True):
                    if not done_today:
                        st.session_state.habits[idx]["streak"] += 1
                        st.session_state.habits[idx]["last_done"] = today_s
                        save_user_data()
                        st.rerun()

    # --- SUB-TAB 3: SMART INBOX SUMMARIZER ---
    with sub_tab3:
        st.caption("Paste any messy email, school message, or long text—Zuko extracts key takeaways, urgent calls, and deadlines.")
        raw_email = st.text_area("Paste email or message here", height=130, placeholder="Paste email content here...")
        if st.button("🦦 Summarize & Find Important Actions", type="primary", use_container_width=True) and raw_email.strip():
            with st.spinner("Zuko is scanning for urgent items & deadlines..."):
                summary_obj, err = call_gemini(
                    raw_email,
                    "Summarize this email/message concisely. Rate priority (High, Medium, Low) and list concrete action items, calls to make, or deadlines.",
                    response_schema=InboxSummary,
                )
                if summary_obj:
                    st.session_state.inbox_summaries.append({
                        "priority": summary_obj.priority_level,
                        "summary": summary_obj.summary,
                        "actions": summary_obj.action_items,
                        "time": datetime.now().strftime("%d %b, %H:%M"),
                    })
                    save_user_data()
                    st.rerun()
                else:
                    st.error(err)

        for entry in reversed(st.session_state.inbox_summaries[-5:]):
            actions_html = "".join([f"<li>{a}</li>" for a in entry["actions"]])
            st.html(f"""
            <div class='grok-card'>
                <div style='display:flex;justify-content:space-between;margin-bottom:6px;'>
                    <span class='tier-badge'>Priority: {entry['priority']}</span>
                    <span style='color:#9ca3af;font-size:11.5px;'>{entry['time']}</span>
                </div>
                <div style='font-size:14px;margin-bottom:8px;'>{entry['summary']}</div>
                <ul style='margin:0;padding-left:18px;color:#99d5cc;font-size:13px;'>{actions_html}</ul>
            </div>
            """)

# ==============================================================================
# TAB 4: ZUKO CENTREPIECE (GROK-STYLE CHAT + VOICE COMMANDS)
# ==============================================================================
elif st.session_state.active_tab == "Zuko":
    # Live Smart Widgets Strip at Top
    st.html(f"""
    <div class='widget-strip'>
        <div class='mini-widget'>
            <div class='mini-w-label'>💸 Budget Left</div>
            <div class='mini-w-val'>£{budget_remaining:.2f}</div>
        </div>
        <div class='mini-widget'>
            <div class='mini-w-label'>✅ Open Tasks</div>
            <div class='mini-w-val'>{len(open_tasks)} tasks</div>
        </div>
        <div class='mini-widget'>
            <div class='mini-w-label'>🔥 Top Streak</div>
            <div class='mini-w-val'>{top_streak} days</div>
        </div>
    </div>
    """)

    render_spend_alert()

    current_thread = st.session_state.threads[st.session_state.active_thread]
    hero_placeholder = st.empty()

    if len(current_thread["messages"]) == 0:
        hero_img = f'<img src="data:image/png;base64,{logo_b64}" class="hero-otter">' if logo_b64 else '<div style="font-size:64px;">🦦</div>'
        with hero_placeholder.container():
            st.html(f"""
            <div style="text-align:center;margin:28px auto 20px auto;">
                {hero_img}
                <h2 style="margin:12px 0 4px 0;font-weight:700;letter-spacing:-0.5px;">Ask Zuko anything</h2>
                <p style="color:#9ca3af;font-size:14px;margin:0;">Type below or tap the mic to log spending, plan your day, or chat.</p>
            </div>
            """)

    for msg in current_thread["messages"]:
        with st.chat_message(msg["role"], avatar=logo_path if msg["role"] == "assistant" else "🧑"):
            st.write(msg["content"])

    # Voice Command Recorder
    with st.expander("🎙️ Voice Command (Tap to speak to Zuko)", expanded=False):
        audio_val = st.audio_input("Record voice command", label_visibility="collapsed")
        if audio_val is not None and st.button("Send Voice Command", type="primary", use_container_width=True):
            audio_bytes = audio_val.read()
            with st.spinner("Zuko is listening..."):
                client = genai.Client(api_key=API_KEY)
                sys_p = f"""
                You are Zuko, a warm, sharp sea otter AI co-pilot. Listen to the user's voice command, respond naturally,
                and extract any spending ('spent_amount', 'spent_item') or tasks ('new_task').
                Current budget left: £{budget_remaining:.2f}.
                """
                parsed, err = call_gemini(
                    [types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"), "Respond to this voice message."],
                    sys_p,
                    response_schema=CompanionResponse,
                )
                if parsed:
                    current_thread["messages"].append({"role": "user", "content": "🎙️ [Voice Command]"})
                    if parsed.spent_amount > 0:
                        st.session_state.spending_log.append({
                            "item": parsed.spent_item or "Voice expense",
                            "amount": parsed.spent_amount,
                            "time": datetime.now().strftime("%d %b, %H:%M"),
                        })
                    if parsed.new_task:
                        st.session_state.planner.append({"time": "Today", "title": parsed.new_task, "done": False})
                    current_thread["messages"].append({"role": "assistant", "content": parsed.reply})
                    save_user_data()
                    st.rerun()
                else:
                    st.error(err)

    # Bottom Text Chat Input
    if user_input := st.chat_input("Ask Zuko anything..."):
        current_thread["messages"].append({"role": "user", "content": user_input})
        with st.chat_message("user", avatar="🧑"):
            st.write(user_input)

        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in current_thread["messages"][-8:]])
        sys_prompt = f"""
        You are Zuko, a smart, warm, Grok-style sea otter AI co-pilot.
        Help the user with anything they ask—daily planning, spending, school, work, or general knowledge.
        Current budget: £{total_spent:.2f} spent of £{budget_limit:.2f} (£{budget_remaining:.2f} remaining).
        If they went over budget or just spent money that pushes them over £{budget_limit:.2f}, include a friendly spend alert in your reply!
        Current planner tasks: {[t['title'] for t in open_tasks]}.
        Recent chat:
        {history_text}

        Rules:
        - If the user spent money, set 'spent_amount' to the float and 'spent_item' to what they bought (otherwise 0 and "").
        - If they want to add a task, set 'new_task' (otherwise "").
        - If they finished a task, set 'completed_task' to its title (otherwise "").
        """
        with st.spinner("Zuko is thinking..."):
            parsed, err = call_gemini(user_input, sys_prompt, response_schema=CompanionResponse)
            if parsed:
                if parsed.spent_amount > 0:
                    st.session_state.spending_log.append({
                        "item": parsed.spent_item or "Purchase",
                        "amount": parsed.spent_amount,
                        "time": datetime.now().strftime("%d %b, %H:%M"),
                    })
                if parsed.new_task:
                    st.session_state.planner.append({"time": "Today", "title": parsed.new_task, "done": False})
                if parsed.completed_task:
                    for t in st.session_state.planner:
                        if parsed.completed_task.lower() in t["title"].lower():
                            t["done"] = True
                current_thread["messages"].append({"role": "assistant", "content": parsed.reply})
                save_user_data()
                st.rerun()
            else:
                st.error(f"Error: {err}")

# ==============================================================================
# TAB 5: PROFILE (SIGN UP / SIGN IN + FREE / ZUKO PLUS / ZUKO PRO)
# ==============================================================================
elif st.session_state.active_tab == "Profile":
    st.markdown("### 👤 Profile & Membership")

    # Account Sign Up / Sign In Box
    if st.session_state.current_user == "guest":
        st.html("<div class='grok-card-accent'><div class='stat-eyebrow' style='color:#2dd4bf;'>Account</div><div style='font-size:17px;font-weight:700;margin-top:4px;'>Sign in or create a Zuko account</div><div class='stat-sub'>Save your private budget, habits, and chats separately from other users.</div></div>")

        auth_mode = st.radio("Mode", ["Sign In", "Create Account"], horizontal=True, label_visibility="collapsed")
        u_name = st.text_input("Username or Email", placeholder="e.g., kassim")
        u_pass = st.text_input("Password", type="password", placeholder="Enter password")

        if auth_mode == "Create Account":
            if st.button("🚀 Create My Zuko Account", type="primary", use_container_width=True):
                users = load_users()
                clean_u = u_name.strip().lower()
                if not clean_u or not u_pass:
                    st.warning("Please enter both a username and password.")
                elif clean_u in users:
                    st.error("That username is already taken—switch to Sign In!")
                else:
                    users[clean_u] = {"pw": hash_pw(u_pass), "created": str(date.today())}
                    save_users(users)
                    st.session_state.current_user = clean_u
                    load_user_data(clean_u)
                    st.session_state.data_loaded_for = clean_u
                    st.success(f"Welcome to Zuko, {clean_u}!")
                    st.rerun()
        else:
            if st.button("🔓 Sign In", type="primary", use_container_width=True):
                users = load_users()
                clean_u = u_name.strip().lower()
                if clean_u in users and users[clean_u]["pw"] == hash_pw(u_pass):
                    st.session_state.current_user = clean_u
                    load_user_data(clean_u)
                    st.session_state.data_loaded_for = clean_u
                    st.rerun()
                else:
                    st.error("Incorrect username or password.")
    else:
        st.html(f"""
        <div class='grok-card-accent' style='display:flex;justify-content:space-between;align-items:center;'>
            <div>
                <div class='stat-eyebrow' style='color:#2dd4bf;'>Signed In</div>
                <div style='font-size:20px;font-weight:700;'>@{st.session_state.current_user}</div>
                <div class='stat-sub'>Current Tier: <b>{st.session_state.plan}</b></div>
            </div>
            <div style='font-size:32px;'>🦦</div>
        </div>
        """)
        if st.button("Log Out", use_container_width=True):
            st.session_state.current_user = "guest"
            load_user_data("guest")
            st.session_state.data_loaded_for = "guest"
            st.rerun()

    # Subscription Tiers: Free, Zuko Plus, Zuko Pro
    st.markdown("#### ⭐ Zuko Membership Tiers")
    tiers = [
        {
            "name": "Free",
            "price": "£0 / month",
            "badge": "Starter",
            "featured": False,
            "perks": "• Core Zuko AI chat\n• Manual budget & task planner\n• Basic habit streak tracking",
        },
        {
            "name": "Zuko Plus",
            "price": "£4.99 / month",
            "badge": "Most Popular",
            "featured": True,
            "perks": "• Unlimited Receipt Photo Scanner\n• Subscription Radar & Spend Alerts\n• Smart Morning Briefing & Voice Commands",
        },
        {
            "name": "Zuko Pro",
            "price": "£9.99 / month",
            "badge": "All-Access Co-Pilot",
            "featured": False,
            "perks": "• Everything in Zuko Plus\n• Unlimited Smart Inbox email summaries\n• Priority fast AI responses & early widgets",
        },
    ]

    for t in tiers:
        is_active = st.session_state.plan == t["name"]
        card_cls = "tier-card featured" if t["featured"] else "tier-card"
        st.html(f"""
        <div class='{card_cls}'>
            <span class='tier-badge'>{t['badge']}</span>
            <div style='display:flex;justify-content:space-between;align-items:center;'>
                <span style='font-size:19px;font-weight:700;'>{t['name']}</span>
                <span style='font-size:16px;font-weight:700;color:#2dd4bf;'>{t['price']}</span>
            </div>
            <div style='color:#d1d5db;font-size:13px;white-space:pre-line;margin-top:8px;line-height:1.55;'>{t['perks']}</div>
        </div>
        """)
        if st.button(
            f"{'✓ Active Plan' if is_active else 'Switch to ' + t['name']}",
            key=f"tier_{t['name']}",
            type="primary" if (t["featured"] and not is_active) else "secondary",
            use_container_width=True,
        ):
            st.session_state.plan = t["name"]
            save_user_data()
            st.rerun()

# ==============================================================================
# FIXED 5-TAB BOTTOM NAVIGATION BAR (HOME · MONEY · [ZUKO] · TASKS · PROFILE)
# ==============================================================================
tab = st.session_state.active_tab
center_img = f'<img src="data:image/png;base64,{logo_b64}" alt="Zuko">' if logo_b64 else '<div style="font-size:28px;line-height:46px;">🦦</div>'

st.html(f"""
<div class="bottom-nav-dock">
    <div class="bottom-nav-inner">
        <a href="?tab=Home" target="_self" class="nav-item {'active' if tab == 'Home' else ''}">
            <span class="nav-icon">🏠</span>
            <span>Home</span>
        </a>
        <a href="?tab=Money" target="_self" class="nav-item {'active' if tab == 'Money' else ''}">
            <span class="nav-icon">💸</span>
            <span>Money</span>
        </a>
        <a href="?tab=Zuko" target="_self" class="nav-center-wrap {'active' if tab == 'Zuko' else ''}">
            <div class="nav-center-orb">{center_img}</div>
            <span class="nav-center-label">Zuko</span>
        </a>
        <a href="?tab=Tasks" target="_self" class="nav-item {'active' if tab == 'Tasks' else ''}">
            <span class="nav-icon">✅</span>
            <span>Tasks</span>
        </a>
        <a href="?tab=Profile" target="_self" class="nav-item {'active' if tab == 'Profile' else ''}">
            <span class="nav-icon">👤</span>
            <span>Profile</span>
        </a>
    </div>
</div>
""")
