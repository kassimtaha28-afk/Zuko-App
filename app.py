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

def new_thread_data(title="New Dive"):
    return {
        "title": title,
        "updated_at": datetime.now().strftime("%d %b, %H:%M"),
        "messages": [
            {
                "role": "assistant",
                "content": f"Hey! I'm {COMPANION_NAME} 🦦 Ask me anything, or tell me if you want to track spending or tasks today.",
            }
        ],
    }

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    first_id = str(uuid.uuid4())[:8]
    return {
        "active_thread": first_id,
        "threads": {first_id: new_thread_data("Welcome Chat")},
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

# --- 2. SLEEK RIVER-NATURE & SIDEBAR STYLING ---
st.markdown("""
<style>
@import url('https://googleapis.com');

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent !important; }

/* Main Deep Lagoon Canvas */
.stApp {
    background: radial-gradient(circle at 30% 0%, #114345 0%, #072224 55%, #041416 100%) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    color: #f5efe6 !important;
}

/* Left Sidebar Styling (ChatGPT-style Threads & Logs) */
section[data-testid="stSidebar"] {
    background: rgba(5, 25, 28, 0.94) !important;
    border-right: 1px solid rgba(94, 234, 212, 0.16) !important;
}
section[data-testid="stSidebar"] .stButton > button {
    background: rgba(19, 78, 74, 0.45) !important;
    color: #f5efe6 !important;
    border: 1px solid rgba(94, 234, 212, 0.2) !important;
    border-radius: 12px !important;
    text-align: left !important;
    justify-content: flex-start !important;
    font-weight: 500 !important;
    padding: 8px 12px !important;
    transition: all 0.18s ease !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(196, 116, 59, 0.35) !important;
    border-color: #c4743b !important;
}

/* Otter Hero Pill (Compact & Sleek) */
@keyframes otter-float {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-5px); }
    100% { transform: translateY(0px); }
}
@keyframes otter-dive {
    0% { transform: scale(1) rotate(0deg); box-shadow: 0 0 8px rgba(196, 116, 59, 0.4); }
    50% { transform: scale(1.1) rotate(5deg); box-shadow: 0 0 22px rgba(94, 234, 212, 0.85); }
    100% { transform: scale(1) rotate(0deg); box-shadow: 0 0 8px rgba(196, 116, 59, 0.4); }
}
.zuko-banner {
    max-width: 760px;
    margin: 0 auto 18px auto;
    background: linear-gradient(135deg, rgba(19, 78, 74, 0.72), rgba(8, 36, 38, 0.88));
    backdrop-filter: blur(12px);
    border: 1px solid rgba(94, 234, 212, 0.28);
    border-radius: 22px;
    padding: 14px 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.otter-idle {
    width: 52px; height: 52px;
    border-radius: 15px;
    border: 2px solid #c4743b;
    animation: otter-float 3.2s ease-in-out infinite;
    object-fit: cover;
}
.otter-thinking {
    width: 52px; height: 52px;
    border-radius: 15px;
    border: 2px solid #5eead4;
    animation: otter-dive 0.85s ease-in-out infinite;
    object-fit: cover;
}
.mood-pill {
    background: rgba(196, 116, 59, 0.22);
    border: 1px solid rgba(196, 116, 59, 0.65);
    color: #f7d9b9;
    font-size: 12px;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
}

/* Center Chat Feed Column */
.block-container {
    max-width: 820px !important;
    padding-top: 1.5rem !important;
}
div[data-testid="stChatMessage"] {
    background: rgba(13, 48, 50, 0.62) !important;
    border: 1px solid rgba(94, 234, 212, 0.14) !important;
    border-radius: 18px !important;
    padding: 12px 16px !important;
    margin-bottom: 10px !important;
}

/* Sidebar Log Cards */
.log-box {
    background: rgba(15, 58, 60, 0.5);
    border: 1px solid rgba(94, 234, 212, 0.16);
    border-radius: 12px;
    padding: 10px 12px;
    font-size: 13px;
    margin-bottom: 8px;
}
</style>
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

# --- 4. LEFT SIDEBAR: THREADS & LIFE LOGS ---
with st.sidebar:
    st.markdown("### 🦦 Zuko Threads")
    if st.button("＋ New Chat", use_container_width=True):
        tid = str(uuid.uuid4())[:8]
        st.session_state.threads[tid] = new_thread_data("New Chat")
        st.session_state.active_thread = tid
        save_memory()
        st.rerun()

    st.caption("RECENT CONVERSATIONS")
    for tid, tdata in reversed(list(st.session_state.threads.items())):
        is_current = tid == st.session_state.active_thread
        label = f"💬 {tdata['title']}" if not is_current else f"🟢 {tdata['title']}"
        if st.button(label, key=f"thread_{tid}", use_container_width=True):
            st.session_state.active_thread = tid
            save_memory()
            st.rerun()

    st.divider()
    st.markdown("### 📒 Activity & Logs")

    # Spending Log Drawer
    total_spent = sum(item["amount"] for item in st.session_state.spending_log)
    with st.expander(f"💸 Spending Log (£{total_spent:.2f})", expanded=False):
        if not st.session_state.spending_log:
            st.caption("No spending logged yet. Tell Zuko in chat whenever you buy something.")
        else:
            for entry in reversed(st.session_state.spending_log[-10:]):
                st.markdown(
                    f"<div class='log-box'><b>£{entry['amount']:.2f}</b> · {entry['item']}<br><span style='color:#94a3b8;font-size:11px;'>{entry['time']}</span></div>",
                    unsafe_allow_html=True,
                )
            if st.button("Clear Spending Log", key="clear_spend"):
                st.session_state.spending_log = []
                save_memory()
                st.rerun()

    # Task Log Drawer
    with st.expander(f"✅ Task Log ({len(st.session_state.tasks)})", expanded=False):
        if not st.session_state.tasks:
            st.caption("No tasks logged yet. Ask Zuko to remind you of anything.")
        else:
            for i, task in enumerate(st.session_state.tasks):
                if st.checkbox(task, key=f"side_task_{i}_{task}"):
                    st.session_state.tasks.pop(i)
                    save_memory()
                    st.rerun()

# --- 5. TOP FLOATING ZUKO BANNER ---
banner_placeholder = st.empty()
logo_b64 = get_logo_base64()

def render_banner(is_thinking=False):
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
                    <div style="font-family:'Nunito',sans-serif; font-weight:800; font-size:21px; color:#f5efe6;">{COMPANION_NAME}</div>
                    <div style="font-size:12px; color:#99d5cc;">Your personal river companion</div>
                </div>
            </div>
            <div class="mood-pill">{status_text}</div>
        </div>
        """, unsafe_allow_html=True)

render_banner(is_thinking=False)

# --- 6. ACTIVE THREAD CHAT FEED ---
current_thread = st.session_state.threads[st.session_state.active_thread]
logo_path = "logo.png" if os.path.exists("logo.png") else ("Zuko.jpeg" if os.path.exists("Zuko.jpeg") else "🦦")

for msg in current_thread["messages"]:
    with st.chat_message(msg["role"], avatar=logo_path if msg["role"] == "assistant" else "🧑"):
        st.write(msg["content"])

if user_input := st.chat_input(f"Ask {COMPANION_NAME} anything..."):
    current_thread["messages"].append({"role": "user", "content": user_input})
    current_thread["updated_at"] = datetime.now().strftime("%d %b, %H:%M")

    with st.chat_message("user", avatar="🧑"):
        st.write(user_input)

    render_banner(is_thinking=True)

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

    # Auto-title new chats based on what you talked about
    if current_thread["title"] in ["New Chat", "Welcome Chat"] and data.thread_title:
        current_thread["title"] = data.thread_title

    # Update sidebar logs only when you actually mention spending or tasks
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
