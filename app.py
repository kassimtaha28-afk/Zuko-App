import base64
import json
import os
import uuid
from datetime import datetime
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

# --- 1. CONFIG & PERSISTENT MEMORY ---
COMPANION_NAME = "Zuko"
API_KEY = st.secrets["GEMINI_API_KEY"]
MEMORY_FILE = "zuko_threads.json"

st.set_page_config(
    page_title=COMPANION_NAME,
    page_icon="logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

def get_logo_base64():
    for fname in ["logo.png", "Zuko.jpeg", "zuko.png"]:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode()
    return ""

def new_thread_data(title="New thread"):
    return {
        "title": title,
        "updated_at": datetime.now().strftime("%d %b, %H:%M"),
        "messages": [],
    }

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            data = json.load(f)
            if data.get("threads"):
                data.setdefault("budget_limit", 50.0)
                data.setdefault("view", "Chat")
                return data
    first_id = str(uuid.uuid4())[:8]
    return {
        "active_thread": first_id,
        "threads": {first_id: new_thread_data("New thread")},
        "spending_log": [],
        "budget_limit": 50.0,
        "tasks": [],
        "mood": "Drifting in the Lagoon",
        "view": "Chat",
    }

def save_memory():
    data = {
        "active_thread": st.session_state.active_thread,
        "threads": st.session_state.threads,
        "spending_log": st.session_state.spending_log,
        "budget_limit": st.session_state.budget_limit,
        "tasks": st.session_state.tasks,
        "mood": st.session_state.mood,
        "view": st.session_state.view,
    }
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=2)

if "initialized" not in st.session_state:
    saved = load_memory()
    for k, v in saved.items():
        st.session_state[k] = v
    st.session_state.initialized = True

# --- 2. CLEAN PROFESSIONAL CSS (PRESERVING MATERIAL ICONS) ---
st.html("""
<style>
@import url('https://googleapis.com');

/* Apply Inter ONLY to text elements so Material Symbols icons never break */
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

/* Hide Streamlit Top-Right Chrome & Keep Sidebar Open */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}
section[data-testid="stSidebar"] {
    background: #06171a !important;
    border-right: 1px solid rgba(255, 255, 255, 0.06) !important;
    min-width: 265px !important;
    max-width: 265px !important;
    transform: none !important;
    visibility: visible !important;
}

/* Main Deep Lagoon Canvas */
.stApp {
    background:
        radial-gradient(ellipse 65% 45% at 55% -5%, rgba(45, 212, 191, 0.16) 0%, transparent 70%),
        radial-gradient(circle at 15% 20%, #0f3b3d 0%, #061d1f 55%, #031012 100%) !important;
    color: #f4efe8 !important;
}

/* Seamless Transparent Bottom Chat Dock */
[data-testid="stBottom"], [data-testid="stBottom"] > div {
    background: linear-gradient(to top, rgba(3, 16, 18, 0.96) 55%, rgba(3, 16, 18, 0) 100%) !important;
    border-top: none !important;
}
[data-testid="stChatInput"] {
    max-width: 740px !important;
    margin: 0 auto !important;
    background: rgba(13, 47, 50, 0.85) !important;
    backdrop-filter: blur(16px) !important;
    border: 1px solid rgba(94, 234, 212, 0.22) !important;
    border-radius: 22px !important;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35) !important;
}
[data-testid="stChatInput"] textarea {
    color: #f4efe8 !important;
    font-size: 15px !important;
}
[data-testid="stChatInput"] button {
    background: #c4743b !important;
    color: #ffffff !important;
    border-radius: 14px !important;
}

/* --- SIDEBAR LAYOUT (MATCHES REFERENCE SCREENSHOT) --- */
section[data-testid="stSidebar"] > div:first-child {
    padding: 1.25rem 0.75rem !important;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 2px !important;
}

/* Borderless Left-Aligned Menu Rows */
section[data-testid="stSidebar"] .stButton > button {
    width: 100% !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 10px !important;
    padding: 9px 12px !important;
    min-height: 38px !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    color: #d6e0e4 !important;
    font-size: 14px !important;
    font-weight: 400 !important;
    transition: background 0.14s ease, color 0.14s ease !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255, 255, 255, 0.06) !important;
    color: #ffffff !important;
}

/* Rounded Active Highlight Pill */
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: rgba(255, 255, 255, 0.12) !important;
    color: #ffffff !important;
    font-weight: 500 !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    background: rgba(255, 255, 255, 0.16) !important;
}

/* Force Text Inside Buttons to Snap Left */
section[data-testid="stSidebar"] .stButton > button div,
section[data-testid="stSidebar"] .stButton > button p {
    width: 100% !important;
    text-align: left !important;
    justify-content: flex-start !important;
    margin: 0 !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}

/* Completely Flat Borderless Search Threads Input (No Brown Background) */
section[data-testid="stSidebar"] [data-testid="stTextInput"] {
    margin-top: 2px !important;
}
section[data-testid="stSidebar"] [data-baseweb="input"],
section[data-testid="stSidebar"] [data-baseweb="base-input"],
section[data-testid="stSidebar"] [data-baseweb="input"] > div {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    border-radius: 10px !important;
}
section[data-testid="stSidebar"] [data-baseweb="input"]:hover,
section[data-testid="stSidebar"] [data-baseweb="input"]:focus-within {
    background: rgba(255, 255, 255, 0.06) !important;
    background-color: rgba(255, 255, 255, 0.06) !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
}
section[data-testid="stSidebar"] input {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    color: #d6e0e4 !important;
    font-size: 14px !important;
    padding: 9px 12px !important;
    caret-color: #5eead4 !important;
}
section[data-testid="stSidebar"] input::placeholder {
    color: #d6e0e4 !important;
    opacity: 0.85 !important;
}

/* Section Labels ("Workspace", "Recent") */
.sb-section {
    font-size: 12px;
    font-weight: 500;
    color: #7d939a;
    padding: 18px 12px 6px 12px;
    letter-spacing: 0.2px;
}

/* Otter Animations */
@keyframes otter-float {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-6px); }
    100% { transform: translateY(0px); }
}
@keyframes otter-dive {
    0% { transform: scale(1) rotate(0deg); box-shadow: 0 0 10px rgba(196, 116, 59, 0.45); }
    50% { transform: scale(1.08) rotate(5deg); box-shadow: 0 0 24px rgba(94, 234, 212, 0.9); }
    100% { transform: scale(1) rotate(0deg); box-shadow: 0 0 10px rgba(196, 116, 59, 0.45); }
}

/* Top Banner & Dashboard Cards */
.zuko-banner {
    max-width: 740px;
    margin: 0 auto 20px auto;
    background: rgba(13, 52, 55, 0.58);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(94, 234, 212, 0.18);
    border-radius: 18px;
    padding: 11px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.otter-idle {
    width: 44px; height: 44px;
    border-radius: 13px;
    border: 2px solid #c4743b;
    animation: otter-float 3.2s ease-in-out infinite;
    object-fit: cover;
}
.otter-thinking {
    width: 44px; height: 44px;
    border-radius: 13px;
    border: 2px solid #5eead4;
    animation: otter-dive 0.85s ease-in-out infinite;
    object-fit: cover;
}
.mood-pill {
    background: rgba(196, 116, 59, 0.20);
    border: 1px solid rgba(196, 116, 59, 0.45);
    color: #f7d9b9;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 999px;
}

.dash-card {
    background: rgba(13, 52, 55, 0.58);
    border: 1px solid rgba(94, 234, 212, 0.16);
    border-radius: 18px;
    padding: 18px 20px;
    margin-bottom: 14px;
}
.dash-stat-label {
    font-size: 11.5px;
    color: #8ce0d4;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.6px;
}
.dash-stat-val {
    font-size: 28px;
    font-weight: 700;
    color: #f4efe8;
    margin: 4px 0;
}
.bar-bg {
    width: 100%; height: 8px;
    background: rgba(0, 0, 0, 0.35);
    border-radius: 99px;
    overflow: hidden;
    margin-top: 8px;
}
.bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #c4743b, #5eead4);
    border-radius: 99px;
}

/* Welcome Screen */
.welcome-hero {
    text-align: center;
    max-width: 540px;
    margin: 48px auto 26px auto;
}
.welcome-otter {
    width: 82px; height: 82px;
    border-radius: 22px;
    border: 2.5px solid #c4743b;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
    animation: otter-float 3.4s ease-in-out infinite;
    margin-bottom: 16px;
}
.welcome-title {
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.6px;
    color: #f4efe8;
    margin-bottom: 6px;
}
.welcome-sub {
    font-size: 15px;
    color: #99d5cc;
    line-height: 1.5;
}

.block-container {
    max-width: 760px !important;
    padding-top: 1.2rem !important;
}
section.main .stButton > button {
    background: rgba(15, 58, 60, 0.55) !important;
    border: 1px solid rgba(94, 234, 212, 0.18) !important;
    border-radius: 14px !important;
    color: #f4efe8 !important;
    padding: 12px 14px !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    transition: all 0.18s ease !important;
}
section.main .stButton > button:hover {
    background: rgba(196, 116, 59, 0.25) !important;
    border-color: #c4743b !important;
}

/* Chat Bubbles */
div[data-testid="stChatMessage"] {
    background: rgba(13, 49, 52, 0.50) !important;
    border: 1px solid rgba(94, 234, 212, 0.12) !important;
    border-radius: 18px !important;
    padding: 14px 18px !important;
    margin-bottom: 12px !important;
    font-size: 15px !important;
    line-height: 1.6 !important;
}
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: linear-gradient(135deg, rgba(196, 116, 59, 0.28), rgba(154, 86, 40, 0.22)) !important;
    border: 1px solid rgba(196, 116, 59, 0.42) !important;
    margin-left: 14% !important;
}
</style>
""")

# --- 3. STRUCTURED AI OUTPUT ---
class CompanionResponse(BaseModel):
    reply: str
    thread_title: str
    spent_item: str
    spent_amount: float
    new_task: str
    completed_task: str
    mood_emoji: str

logo_b64 = get_logo_base64()
logo_path = "logo.png" if os.path.exists("logo.png") else ("Zuko.jpeg" if os.path.exists("Zuko.jpeg") else "🦦")

# --- 4. CLEAN LEFT SIDEBAR ---
with st.sidebar:
    brand_img = f'<img src="data:image/png;base64,{logo_b64}" style="width:26px;height:26px;border-radius:7px;border:1.5px solid #c4743b;">' if logo_b64 else '🦦'
    st.html(f"""
        <div style="display:flex;align-items:center;gap:10px;padding:2px 12px 16px 12px;">
            {brand_img}
            <span style="font-weight:700;font-size:21px;letter-spacing:-0.5px;color:#f4efe8;">Zuko</span>
        </div>
    """)

    if st.button("✎   New thread", key="nav_new", type="secondary", use_container_width=True):
        st.session_state.view = "Chat"
        curr = st.session_state.threads[st.session_state.active_thread]
        if len(curr["messages"]) > 0:
            tid = str(uuid.uuid4())[:8]
            st.session_state.threads[tid] = new_thread_data("New thread")
            st.session_state.active_thread = tid
        save_memory()
        st.rerun()

    search_query = st.text_input(
        "Search threads",
        placeholder="🔍   Search threads",
        label_visibility="collapsed",
    )

    # Workspace Views
    st.html("<div class='sb-section'>Workspace</div>")
    total_spent = sum(item["amount"] for item in st.session_state.spending_log)

    if st.button(
        "💬   Chat with Zuko",
        key="nav_chat",
        type="primary" if st.session_state.view == "Chat" else "secondary",
        use_container_width=True,
    ):
        st.session_state.view = "Chat"
        save_memory()
        st.rerun()

    if st.button(
        f"💸   Expenses & Budget (£{total_spent:.2f})",
        key="nav_exp",
        type="primary" if st.session_state.view == "Expenses" else "secondary",
        use_container_width=True,
    ):
        st.session_state.view = "Expenses"
        save_memory()
        st.rerun()

    if st.button(
        f"✅   Tasks & Goals ({len(st.session_state.tasks)})",
        key="nav_tasks",
        type="primary" if st.session_state.view == "Tasks" else "secondary",
        use_container_width=True,
    ):
        st.session_state.view = "Tasks"
        save_memory()
        st.rerun()

    # Recent Threads
    st.html("<div class='sb-section'>Recent</div>")
    for tid, tdata in reversed(list(st.session_state.threads.items())):
        is_current = (tid == st.session_state.active_thread) and (st.session_state.view == "Chat")
        if len(tdata["messages"]) == 0 and tid != st.session_state.active_thread:
            continue
        if search_query and search_query.lower() not in tdata["title"].lower():
            continue
        if st.button(
            tdata["title"],
            key=f"sel_{tid}",
            type="primary" if is_current else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_thread = tid
            st.session_state.view = "Chat"
            save_memory()
            st.rerun()

    # Bottom Settings Row
    st.html("<div style='height: 32px;'></div>")
    if st.button(
        "⚙   Settings & Budget",
        key="nav_settings",
        type="secondary",
        use_container_width=True,
    ):
        st.session_state.view = "Expenses"
        save_memory()
        st.rerun()

# --- 5. VIEW 1: EXPENSES & BUDGET DASHBOARD ---
if st.session_state.view == "Expenses":
    st.markdown("## 💸 Expenses & Budget")
    st.caption("Track your spending manually here or just tell Zuko in chat whenever you buy something.")

    remaining = max(0.0, st.session_state.budget_limit - total_spent)
    pct_used = min(100, int((total_spent / st.session_state.budget_limit) * 100)) if st.session_state.budget_limit > 0 else 0

    c1, c2, c3 = st.columns(3)
    with c1:
        st.html(f"<div class='dash-card'><div class='dash-stat-label'>Total Spent</div><div class='dash-stat-val'>£{total_spent:.2f}</div></div>")
    with c2:
        st.html(f"<div class='dash-card'><div class='dash-stat-label'>Budget Remaining</div><div class='dash-stat-val'>£{remaining:.2f}</div></div>")
    with c3:
        st.html(f"<div class='dash-card'><div class='dash-stat-label'>Budget Limit</div><div class='dash-stat-val'>£{st.session_state.budget_limit:.2f}</div></div>")

    st.html(f"""
    <div class='dash-card'>
        <div style='display:flex;justify-content:space-between;font-size:13px;color:#99d5cc;'>
            <span>Budget Progress</span><span>{pct_used}% used</span>
        </div>
        <div class='bar-bg'><div class='bar-fill' style='width:{pct_used}%;'></div></div>
    </div>
    """)

    with st.expander("⚙️ Set Budget Limit or Add Expense Manually", expanded=False):
        new_limit = st.number_input("Set your budget (£)", min_value=1.0, value=float(st.session_state.budget_limit), step=5.0)
        if st.button("Update Budget Limit"):
            st.session_state.budget_limit = new_limit
            save_memory()
            st.rerun()

        st.divider()
        col_item, col_amt = st.columns([0.7, 0.3])
        with col_item:
            m_item = st.text_input("What did you buy?", placeholder="e.g., Meal deal, train ticket")
        with col_amt:
            m_amt = st.number_input("Amount (£)", min_value=0.0, step=0.50)
        if st.button("＋ Add Expense") and m_item and m_amt > 0:
            st.session_state.spending_log.append({
                "item": m_item,
                "amount": m_amt,
                "time": datetime.now().strftime("%d %b, %H:%M"),
            })
            save_memory()
            st.rerun()

    st.markdown("### Recent Transactions")
    if not st.session_state.spending_log:
        st.info("No expenses logged yet. Tell Zuko in chat (e.g. 'I spent £4.50 on lunch') or add one above!")
    else:
        for idx, entry in reversed(list(enumerate(st.session_state.spending_log))):
            col_a, col_b = st.columns([0.85, 0.15])
            with col_a:
                st.html(f"<div class='dash-card' style='padding:12px 16px;margin-bottom:8px;'><b>£{entry['amount']:.2f}</b> — {entry['item']} <span style='float:right;color:#8fa3aa;font-size:12px;'>{entry['time']}</span></div>")
            with col_b:
                if st.button("Delete", key=f"del_exp_{idx}"):
                    st.session_state.spending_log.pop(idx)
                    save_memory()
                    st.rerun()

# --- 6. VIEW 2: TASKS & GOALS DASHBOARD ---
elif st.session_state.view == "Tasks":
    st.markdown("## ✅ Tasks & Goals")
    st.caption("Check off finished tasks or ask Zuko in chat to add homework and reminders.")

    col_t, col_b = st.columns([0.8, 0.2])
    with col_t:
        new_t = st.text_input("Add a new task", placeholder="e.g., Finish biology revision", label_visibility="collapsed")
    with col_b:
        if st.button("＋ Add", use_container_width=True) and new_t:
            st.session_state.tasks.append(new_t)
            save_memory()
            st.rerun()

    st.html("<div style='height:12px;'></div>")
    if not st.session_state.tasks:
        st.info("You're all caught up! Ask Zuko to add tasks anytime.")
    else:
        for i, task in enumerate(st.session_state.tasks):
            if st.checkbox(task, key=f"full_task_{i}_{task}"):
                st.session_state.tasks.pop(i)
                save_memory()
                st.rerun()

# --- 7. VIEW 3: MAIN ZUKO CHAT ---
else:
    current_thread = st.session_state.threads[st.session_state.active_thread]
    banner_placeholder = st.empty()
    starter_prompt = None

    def render_top_ui(is_thinking=False):
        anim_class = "otter-thinking" if is_thinking else "otter-idle"
        status_text = "🌊 Diving for answers..." if is_thinking else f"🌿 {st.session_state.mood}"
        avatar_html = (
            f'<img src="data:image/png;base64,{logo_b64}" class="{anim_class}">'
            if logo_b64
            else '<div style="font-size:40px;">🦦</div>'
        )
        with banner_placeholder.container():
            st.html(f"""
            <div class="zuko-banner">
                <div style="display: flex; align-items: center; gap: 14px;">
                    {avatar_html}
                    <div>
                        <div style="font-weight:700; font-size:18px; letter-spacing:-0.3px; color:#f4efe8;">{COMPANION_NAME}</div>
                        <div style="font-size:12.5px; color:#99d5cc;">Your personal river companion</div>
                    </div>
                </div>
                <div class="mood-pill">{status_text}</div>
            </div>
            """)

    if len(current_thread["messages"]) == 0:
        hero_img = f'<img src="data:image/png;base64,{logo_b64}" class="welcome-otter">' if logo_b64 else '<div style="font-size:64px;">🦦</div>'
        with banner_placeholder.container():
            st.html(f"""
            <div class="welcome-hero">
                {hero_img}
                <div class="welcome-title">Hey, I'm {COMPANION_NAME}</div>
                <div class="welcome-sub">Ask me anything, log what you spend, or keep track of your daily tasks in one calm space.</div>
            </div>
            """)

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("💸  Track Spending", use_container_width=True):
                    starter_prompt = "I spent £4.50 on lunch today, log that for me!"
            with c2:
                if st.button("🌿  Plan My Tasks", use_container_width=True):
                    starter_prompt = "Help me plan my tasks for today and add 'Review notes' to my task log."
            with c3:
                if st.button("✨  Ask Anything", use_container_width=True):
                    starter_prompt = "Tell me something cool and useful I probably don't know yet!"
    else:
        render_top_ui(is_thinking=False)

    for msg in current_thread["messages"]:
        with st.chat_message(msg["role"], avatar=logo_path if msg["role"] == "assistant" else "🧑"):
            st.write(msg["content"])

    typed_input = st.chat_input(f"Message {COMPANION_NAME}...")
    user_input = typed_input or starter_prompt

    if user_input:
        current_thread["messages"].append({"role": "user", "content": user_input})
        current_thread["updated_at"] = datetime.now().strftime("%d %b, %H:%M")

        render_top_ui(is_thinking=True)
        with st.chat_message("user", avatar="🧑"):
            st.write(user_input)

        client = genai.Client(api_key=API_KEY)
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in current_thread["messages"][-8:]])
        system_prompt = f"""
        You are {COMPANION_NAME}, a warm, clever, cuddly sea otter AI companion.
        Help the user with anything they ask—school, work, ideas, or logging spending/tasks.
        Current budget limit: £{st.session_state.budget_limit:.2f}, Total spent: £{total_spent:.2f}, Current tasks: {st.session_state.tasks}.
        Recent conversation:
        {history_text}

        Rules:
        - Give a short, clean 2-4 word 'thread_title' summarizing this chat topic.
        - Only if the user mentions buying or spending money, set 'spent_amount' to the number and 'spent_item' to what they bought (otherwise 0 and "").
        - Only if they ask to add a task/reminder, put it in 'new_task' (otherwise "").
        - Only if they finished a task from the list, put its exact name in 'completed_task' (otherwise "").
        - Pick a short 2-3 word nature/otter vibe for 'mood_emoji' (e.g., 'Super Focused', 'Smooth Sailing', 'Cozy & Ready').
        """

        with st.status("Zuko is thinking...", expanded=False) as status:
            data = None
            last_error = ""
            try:
                candidates = [
                    m.name.replace("models/", "")
                    for m in client.models.list()
                    if "flash" in m.name.lower()
                    and "image" not in m.name.lower()
                    and "audio" not in m.name.lower()
                    and "tts" not in m.name.lower()
                ]
            except Exception as e:
                candidates = []
                last_error = str(e)

            if not candidates:
                candidates = ["gemini-3.8-flash", "gemini-3-flash-preview", "gemini-flash-latest"]

            for model_name in candidates:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=user_input,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            response_schema=CompanionResponse,
                        ),
                    )
                    data = response.parsed
                    status.update(label="Done!", state="complete", expanded=False)
                    break
                except Exception as e:
                    last_error = f"({model_name}): {e}"

            if data is None:
                status.update(label="Connection failed", state="error", expanded=True)
                st.error(f"Error details: {last_error}")
                st.stop()

        if current_thread["title"] in ["New thread", "New Chat", "Welcome Chat"] and data.thread_title:
            current_thread["title"] = data.thread_title

        if data.spent_amount > 0:
            st.session_state.spending_log.append({
                "item": data.spent_item or "Purchase",
                "amount": data.spent_amount,
                "time": datetime.now().strftime("%d %b, %H:%M"),
            })
        if data.new_task:
            st.session_state.tasks.append(data.new_task)
        if data.completed_task and data.completed_task in st.session_state.tasks:
            st.session_state.tasks.remove(data.completed_task)
        if data.mood_emoji:
            st.session_state.mood = data.mood_emoji

        current_thread["messages"].append({"role": "assistant", "content": data.reply})
        save_memory()
        st.rerun()
