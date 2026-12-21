import base64
import json
import os
import uuid
from datetime import datetime
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

# --- 1. CONFIG & PERSISTENT THREAD MEMORY ---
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

def new_thread_data(title="New Chat"):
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
                return data
    first_id = str(uuid.uuid4())[:8]
    return {
        "active_thread": first_id,
        "threads": {first_id: new_thread_data("New Chat")},
        "spending_log": [],
        "tasks": [],
        "mood": "Drifting in the Lagoon",
    }

def save_memory():
    data = {
        "active_thread": st.session_state.active_thread,
        "threads": st.session_state.threads,
        "spending_log": st.session_state.spending_log,
        "tasks": st.session_state.tasks,
        "mood": st.session_state.mood,
    }
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=2)

if "initialized" not in st.session_state:
    saved = load_memory()
    for k, v in saved.items():
        st.session_state[k] = v
    st.session_state.initialized = True

# --- 2. PROFESSIONAL SIDEBAR + RIVER ATMOSPHERE (CSS) ---
st.markdown("""
<style>
@import url('https://googleapis.com');

/* Global ChatGPT/Claude Clean Sans-Serif Font */
html, body, [class*="css"], .stApp, button, input, textarea {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}
code, pre {
    font-family: 'JetBrains Mono', monospace !important;
}

/* Hide Streamlit Top-Right Toolbar & Footer */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* Main River Lagoon Background + Top Sunbeams */
.stApp {
    background:
        radial-gradient(ellipse 70% 45% at 55% -5%, rgba(45, 212, 191, 0.20) 0%, transparent 70%),
        radial-gradient(circle at 15% 20%, #114345 0%, #072224 55%, #041315 100%) !important;
    color: #f4efe8 !important;
}

/* Ambient Floating Water Bubbles */
.water-bg {
    position: fixed;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
    z-index: 0;
}
.bubble {
    position: absolute;
    bottom: -40px;
    background: rgba(94, 234, 212, 0.09);
    border: 1px solid rgba(94, 234, 212, 0.20);
    border-radius: 50%;
    animation: rise 14s infinite ease-in;
}
.bubble:nth-child(1) { width: 14px; height: 14px; left: 18%; animation-duration: 12s; }
.bubble:nth-child(2) { width: 22px; height: 22px; left: 45%; animation-duration: 16s; animation-delay: 2s; }
.bubble:nth-child(3) { width: 10px; height: 10px; left: 72%; animation-duration: 10s; animation-delay: 4s; }
.bubble:nth-child(4) { width: 18px; height: 18px; left: 88%; animation-duration: 15s; animation-delay: 1s; }

@keyframes rise {
    0% { transform: translateY(0) scale(1); opacity: 0; }
    30% { opacity: 0.65; }
    100% { transform: translateY(-100vh) scale(1.15); opacity: 0; }
}

/* Seamless Transparent Bottom Chat Dock */
[data-testid="stBottom"], [data-testid="stBottom"] > div {
    background: linear-gradient(to top, rgba(4, 19, 21, 0.96) 55%, rgba(4, 19, 21, 0) 100%) !important;
    border-top: none !important;
}
[data-testid="stChatInput"] {
    max-width: 760px !important;
    margin: 0 auto !important;
    background: rgba(13, 49, 52, 0.85) !important;
    backdrop-filter: blur(16px) !important;
    border: 1px solid rgba(94, 234, 212, 0.28) !important;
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

/* --- SLEEK BORDERLESS CHATGPT/CLAUDE SIDEBAR --- */
section[data-testid="stSidebar"] {
    background: #041518 !important;
    border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.35rem !important;
}

/* Primary "+ New Chat" Button (Subtle, Clean Pill) */
section[data-testid="stSidebar"] button[kind="primary"] {
    background: rgba(255, 255, 255, 0.06) !important;
    color: #f4efe8 !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 10px !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    padding: 8px 12px !important;
    justify-content: flex-start !important;
    margin-bottom: 8px !important;
    transition: background 0.15s ease !important;
}
section[data-testid="stSidebar"] button[kind="primary"]:hover {
    background: rgba(255, 255, 255, 0.11) !important;
    border-color: rgba(255, 255, 255, 0.2) !important;
}

/* Secondary Thread Items (Borderless, Left-Aligned Rows) */
section[data-testid="stSidebar"] button[kind="secondary"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: #cbd5e1 !important;
    border-radius: 8px !important;
    font-size: 13.5px !important;
    font-weight: 400 !important;
    padding: 6px 10px !important;
    min-height: 34px !important;
    justify-content: flex-start !important;
    text-align: left !important;
    transition: background 0.14s ease, color 0.14s ease !important;
}
section[data-testid="stSidebar"] button[kind="secondary"]:hover {
    background: rgba(255, 255, 255, 0.07) !important;
    color: #ffffff !important;
    transform: none !important;
}

/* Borderless Sidebar Expanders (Spending & Task Logs) */
section[data-testid="stSidebar"] details {
    background: transparent !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0 !important;
}
section[data-testid="stSidebar"] summary {
    padding: 7px 10px !important;
    border-radius: 8px !important;
    color: #cbd5e1 !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    transition: background 0.14s ease !important;
}
section[data-testid="stSidebar"] summary:hover {
    background: rgba(255, 255, 255, 0.07) !important;
    color: #ffffff !important;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.08) !important;
    margin: 10px 0 !important;
}

/* Minimal Log Entries Inside Drawers */
.log-row {
    padding: 6px 10px;
    border-left: 2px solid #c4743b;
    margin: 4px 0 6px 8px;
    font-size: 12.5px;
    color: #e2e8f0;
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

/* Top Compact Banner (Active Chat) */
.zuko-banner {
    max-width: 760px;
    margin: 0 auto 20px auto;
    background: rgba(13, 52, 55, 0.62);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(94, 234, 212, 0.20);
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
    border: 1px solid rgba(196, 116, 59, 0.50);
    color: #f7d9b9;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 999px;
}

/* Centered Welcome Hero (New Empty Chat) */
.welcome-hero {
    text-align: center;
    max-width: 560px;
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

/* Main Area Starter Prompt Cards */
.block-container {
    max-width: 780px !important;
    padding-top: 1.2rem !important;
}
section.main div.stButton > button {
    background: rgba(15, 58, 60, 0.55) !important;
    border: 1px solid rgba(94, 234, 212, 0.20) !important;
    border-radius: 14px !important;
    color: #f4efe8 !important;
    padding: 12px 14px !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    transition: all 0.18s ease !important;
}
section.main div.stButton > button:hover {
    background: rgba(196, 116, 59, 0.25) !important;
    border-color: #c4743b !important;
    transform: translateY(-1px);
}

/* Chat Message Bubbles */
div[data-testid="stChatMessage"] {
    background: rgba(13, 49, 52, 0.52) !important;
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

<div class="water-bg">
    <div class="bubble"></div><div class="bubble"></div>
    <div class="bubble"></div><div class="bubble"></div>
</div>
""", unsafe_allow_html=True)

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

# --- 4. SLEEK BORDERLESS SIDEBAR ---
with st.sidebar:
    brand_img = f'<img src="data:image/png;base64,{logo_b64}" style="width:28px;height:28px;border-radius:8px;border:1.5px solid #c4743b;">' if logo_b64 else '🦦'
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:10px;padding:2px 4px 12px 4px;">
            {brand_img}
            <span style="font-weight:700;font-size:17px;letter-spacing:-0.4px;color:#f4efe8;">Zuko</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("＋  New chat", type="primary", use_container_width=True):
        tid = str(uuid.uuid4())[:8]
        st.session_state.threads[tid] = new_thread_data("New Chat")
        st.session_state.active_thread = tid
        save_memory()
        st.rerun()

    st.markdown("<div style='font-size:11px;font-weight:600;letter-spacing:0.6px;color:#64748b;padding:8px 10px 2px 10px;'>Recent</div>", unsafe_allow_html=True)

    thread_items = list(reversed(list(st.session_state.threads.items())))
    for tid, tdata in thread_items:
        is_current = tid == st.session_state.active_thread
        if len(st.session_state.threads) > 1:
            c_title, c_del = st.columns([0.84, 0.16])
            with c_title:
                label = f"●  {tdata['title']}" if is_current else tdata["title"]
                if st.button(label, key=f"sel_{tid}", use_container_width=True):
                    st.session_state.active_thread = tid
                    save_memory()
                    st.rerun()
            with c_del:
                if st.button("×", key=f"del_{tid}", help="Delete chat"):
                    del st.session_state.threads[tid]
                    if st.session_state.active_thread == tid:
                        st.session_state.active_thread = list(st.session_state.threads.keys())[-1]
                    save_memory()
                    st.rerun()
        else:
            label = f"●  {tdata['title']}" if is_current else tdata["title"]
            if st.button(label, key=f"sel_{tid}", use_container_width=True):
                st.session_state.active_thread = tid
                save_memory()
                st.rerun()

    st.divider()
    st.markdown("<div style='font-size:11px;font-weight:600;letter-spacing:0.6px;color:#64748b;padding:2px 10px 4px 10px;'>Logs</div>", unsafe_allow_html=True)

    # Borderless Spending Log Drawer
    total_spent = sum(item["amount"] for item in st.session_state.spending_log)
    with st.expander(f"💸  Spending · £{total_spent:.2f}", expanded=False):
        if not st.session_state.spending_log:
            st.caption("No spending logged yet.")
        else:
            for entry in reversed(st.session_state.spending_log[-10:]):
                st.markdown(
                    f"<div class='log-row'><b>£{entry['amount']:.2f}</b> · {entry['item']}<br><span style='color:#64748b;font-size:11px;'>{entry['time']}</span></div>",
                    unsafe_allow_html=True,
                )
            if st.button("Clear spending", key="clear_spend"):
                st.session_state.spending_log = []
                save_memory()
                st.rerun()

    # Borderless Task Log Drawer
    with st.expander(f"✅  Tasks · {len(st.session_state.tasks)}", expanded=False):
        if not st.session_state.tasks:
            st.caption("No tasks logged yet.")
        else:
            for i, task in enumerate(st.session_state.tasks):
                if st.checkbox(task, key=f"side_task_{i}_{task}"):
                    st.session_state.tasks.pop(i)
                    save_memory()
                    st.rerun()

# --- 5. TOP BANNER OR CENTERED WELCOME SCREEN ---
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
        st.markdown(f"""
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
        """, unsafe_allow_html=True)

if len(current_thread["messages"]) == 0:
    hero_img = f'<img src="data:image/png;base64,{logo_b64}" class="welcome-otter">' if logo_b64 else '<div style="font-size:64px;">🦦</div>'
    with banner_placeholder.container():
        st.markdown(f"""
        <div class="welcome-hero">
            {hero_img}
            <div class="welcome-title">Hey, I'm {COMPANION_NAME}</div>
            <div class="welcome-sub">Ask me anything, log what you spend, or keep track of your daily tasks in one calm space.</div>
        </div>
        """, unsafe_allow_html=True)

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

# --- 6. ACTIVE THREAD CHAT MESSAGES ---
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
    Current tasks in log: {st.session_state.tasks}.
    Recent conversation:
    {history_text}

    Rules:
    - Give a short, clean 2-3 word 'thread_title' summarizing this chat topic.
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

    if current_thread["title"] in ["New Chat", "Welcome Chat"] and data.thread_title:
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
