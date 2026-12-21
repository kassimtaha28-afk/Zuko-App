import base64
import json
import os
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

# --- 1. CONFIG & PERSISTENT MEMORY ---
COMPANION_NAME = "Zuko"
API_KEY = st.secrets["GEMINI_API_KEY"]
MEMORY_FILE = "zuko_memory.json"

st.set_page_config(page_title=f"{COMPANION_NAME} · Daily Dive", page_icon="logo.png", layout="centered")

def get_logo_base64():
    for fname in ["logo.png", "Zuko.jpeg", "zuko.png"]:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode()
    return ""

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {
        "budget_limit": 20.0,
        "spent_today": 0.0,
        "tasks": ["Plan today's goals"],
        "mood": "Drifting in the Lagoon",
        "messages": [
            {"role": "assistant", "content": f"Welcome to the river! I'm {COMPANION_NAME} 🦦 Tell me what you're working on today, log anything you spend, or tap a quick action below!"}
        ]
    }

def save_memory():
    data = {
        "budget_limit": st.session_state.budget_limit,
        "spent_today": st.session_state.spent_today,
        "tasks": st.session_state.tasks,
        "mood": st.session_state.mood,
        "messages": st.session_state.messages
    }
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=2)

if "initialized" not in st.session_state:
    saved = load_memory()
    for k, v in saved.items():
        st.session_state[k] = v
    st.session_state.initialized = True

# --- 2. KRILLION-INSPIRED RIVER & NATURE UI (CSS) ---
st.markdown("""
<style>
@import url('https://googleapis.com');

/* Hide default Streamlit top header/footer clutter */
header[data-testid="stHeader"] { background: transparent !important; }
#MainMenu, footer { visibility: hidden; }

/* Deep Forest-Teal River Background */
.stApp {
    background: radial-gradient(circle at 20% 10%, #134e4a 0%, #092c2e 45%, #05191c 100%) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    color: #f5efe6 !important;
}

/* Floating Ambient Water Bubbles */
.water-bg {
    position: fixed;
    top: 0; left: 0; width: 100%; height: 100%;
    pointer-events: none;
    overflow: hidden;
    z-index: 0;
}
.bubble {
    position: absolute;
    bottom: -40px;
    background: rgba(94, 234, 212, 0.12);
    border: 1px solid rgba(94, 234, 212, 0.25);
    border-radius: 50%;
    animation: rise 12s infinite ease-in;
}
.bubble:nth-child(1) { width: 18px; height: 18px; left: 12%; animation-duration: 11s; }
.bubble:nth-child(2) { width: 28px; height: 28px; left: 32%; animation-duration: 15s; animation-delay: 2s; }
.bubble:nth-child(3) { width: 14px; height: 14px; left: 58%; animation-duration: 9s; animation-delay: 4s; }
.bubble:nth-child(4) { width: 24px; height: 24px; left: 82%; animation-duration: 14s; animation-delay: 1s; }

@keyframes rise {
    0% { transform: translateY(0) scale(1); opacity: 0; }
    30% { opacity: 0.7; }
    100% { transform: translateY(-100vh) scale(1.2); opacity: 0; }
}

/* Otter Animations */
@keyframes otter-float {
    0% { transform: translateY(0px) rotate(-1deg); }
    50% { transform: translateY(-7px) rotate(1.5deg); }
    100% { transform: translateY(0px) rotate(-1deg); }
}
@keyframes otter-dive {
    0% { transform: scale(1) rotate(0deg); box-shadow: 0 0 10px rgba(196, 116, 59, 0.4); }
    50% { transform: scale(1.1) rotate(6deg); box-shadow: 0 0 26px rgba(94, 234, 212, 0.85); }
    100% { transform: scale(1) rotate(0deg); box-shadow: 0 0 10px rgba(196, 116, 59, 0.4); }
}

/* Hero Zuko Nature Card */
.zuko-hero {
    background: linear-gradient(145deg, rgba(19, 78, 74, 0.85), rgba(8, 38, 40, 0.92));
    backdrop-filter: blur(14px);
    border: 1.5px solid rgba(94, 234, 212, 0.35);
    border-radius: 28px;
    padding: 22px 24px;
    margin-bottom: 16px;
    box-shadow: 0 14px 35px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.1);
}
.zuko-title {
    font-family: 'Nunito', sans-serif !important;
    font-weight: 800 !important;
    font-size: 28px !important;
    color: #f5efe6 !important;
    margin: 0 !important;
    letter-spacing: -0.5px;
}
.zuko-badge {
    display: inline-block;
    background: rgba(196, 116, 59, 0.25);
    border: 1px solid #c4743b;
    color: #f7d9b9;
    font-size: 13px;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
    margin-top: 6px;
}
.otter-avatar-idle {
    width: 76px; height: 76px;
    border-radius: 22px;
    border: 2.5px solid #c4743b;
    animation: otter-float 3.4s ease-in-out infinite;
    object-fit: cover;
}
.otter-avatar-thinking {
    width: 76px; height: 76px;
    border-radius: 22px;
    border: 2.5px solid #5eead4;
    animation: otter-dive 0.85s ease-in-out infinite;
    object-fit: cover;
}

/* Frosted River Pebble Stat Cards */
.pebble-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    margin-bottom: 16px;
}
.pebble-card {
    background: rgba(15, 58, 60, 0.65);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(94, 234, 212, 0.22);
    border-radius: 22px;
    padding: 16px 18px;
}
.pebble-label {
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #8ce0d4;
    font-weight: 700;
    margin-bottom: 4px;
}
.pebble-value {
    font-family: 'Nunito', sans-serif;
    font-size: 26px;
    font-weight: 800;
    color: #f5efe6;
}
.pebble-sub {
    font-size: 12px;
    color: #cbbba6;
    margin-top: 2px;
}
.progress-track {
    width: 100%;
    height: 7px;
    background: rgba(0, 0, 0, 0.35);
    border-radius: 99px;
    margin-top: 10px;
    overflow: hidden;
}
.progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #c4743b, #5eead4);
    border-radius: 99px;
    transition: width 0.4s ease;
}

/* Task Expander Styling */
div[data-testid="stExpander"] {
    background: rgba(15, 58, 60, 0.55) !important;
    border: 1px solid rgba(94, 234, 212, 0.22) !important;
    border-radius: 20px !important;
}

/* Chat Bubbles */
div[data-testid="stChatMessage"] {
    background: rgba(13, 48, 50, 0.72) !important;
    border: 1px solid rgba(94, 234, 212, 0.16) !important;
    border-radius: 20px !important;
    padding: 12px 16px !important;
    margin-bottom: 10px !important;
}

/* Quick Action Pill Buttons */
div.stButton > button {
    background: rgba(19, 78, 74, 0.8) !important;
    color: #f5efe6 !important;
    border: 1px solid rgba(94, 234, 212, 0.35) !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    padding: 6px 14px !important;
    transition: all 0.2s ease !important;
}
div.stButton > button:hover {
    background: #c4743b !important;
    border-color: #f5efe6 !important;
    color: #ffffff !important;
    transform: translateY(-1px);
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
    spent_today_to_add: float
    new_task: str
    completed_task: str
    mood_emoji: str

# --- 4. ANIMATED RIVER WIDGET HEADER ---
widget_placeholder = st.empty()
logo_b64 = get_logo_base64()

def render_widget(is_thinking=False):
    remaining = max(0.0, st.session_state.budget_limit - st.session_state.spent_today)
    pct_left = min(100, int((remaining / st.session_state.budget_limit) * 100)) if st.session_state.budget_limit > 0 else 0
    anim_class = "otter-avatar-thinking" if is_thinking else "otter-avatar-idle"
    status_text = "🌊 Diving for answers..." if is_thinking else f"🌿 {st.session_state.mood}"

    avatar_html = (
        f'<img src="data:image/png;base64,{logo_b64}" class="{anim_class}">'
        if logo_b64
        else '<div style="font-size:52px;">🦦</div>'
    )

    with widget_placeholder.container():
        st.markdown(f"""
        <div class="zuko-hero">
            <div style="display: flex; align-items: center; gap: 18px;">
                {avatar_html}
                <div>
                    <h1 class="zuko-title">{COMPANION_NAME}</h1>
                    <div class="zuko-badge">{status_text}</div>
                </div>
            </div>
        </div>

        <div class="pebble-grid">
            <div class="pebble-card">
                <div class="pebble-label">💸 Daily Stream Budget</div>
                <div class="pebble-value">£{remaining:.2f}</div>
                <div class="pebble-sub">£{st.session_state.spent_today:.2f} of £{st.session_state.budget_limit:.0f} used</div>
                <div class="progress-track">
                    <div class="progress-fill" style="width: {pct_left}%;"></div>
                </div>
            </div>
            <div class="pebble-card">
                <div class="pebble-label">🌿 Today's Current</div>
                <div class="pebble-value">{len(st.session_state.tasks)} Tasks</div>
                <div class="pebble-sub">Check off pebbles below</div>
                <div class="progress-track">
                    <div class="progress-fill" style="width: {100 if len(st.session_state.tasks) == 0 else max(15, 100 - len(st.session_state.tasks)*20)}%;"></div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

render_widget(is_thinking=False)

# Interactive Task Pebble Checklist
with st.expander("🪨 River Pebble Tasks (Tap to complete)", expanded=True):
    if not st.session_state.tasks:
        st.write("✨ Clear waters! All tasks completed today.")
    else:
        for i, task in enumerate(st.session_state.tasks):
            if st.checkbox(task, key=f"task_{i}_{task}"):
                st.session_state.tasks.pop(i)
                save_memory()
                st.rerun()

# --- 5. QUICK ACTION PILLS (KRILLION-STYLE DIVE PROMPTS) ---
q1, q2, q3 = st.columns(3)
quick_prompt = None
with q1:
    if st.button("💸 Log £5 Spend", use_container_width=True):
        quick_prompt = "I just spent £5 on food today"
with q2:
    if st.button("🌿 Daily Check-In", use_container_width=True):
        quick_prompt = "Give me a quick cozy check-in on my budget and tasks today!"
with q3:
    if st.button("✨ Surprise Fact", use_container_width=True):
        quick_prompt = "Tell me a rare, mind-blowing nature or ocean fact!"

# --- 6. CHAT INTERFACE ---
logo_path = "logo.png" if os.path.exists("logo.png") else ("Zuko.jpeg" if os.path.exists("Zuko.jpeg") else "🦦")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar=logo_path if msg["role"] == "assistant" else "🧑"):
        st.write(msg["content"])

typed_input = st.chat_input(f"Message {COMPANION_NAME} (log spending, add tasks, or ask anything)...")
user_input = typed_input or quick_prompt

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑"):
        st.write(user_input)

    render_widget(is_thinking=True)

    remaining = st.session_state.budget_limit - st.session_state.spent_today
    client = genai.Client(api_key=API_KEY)
    system_prompt = f"""
    You are {COMPANION_NAME}, a warm, clever, cuddly sea otter AI companion living in a peaceful river lagoon.
    Help the user with work, school, spending, and any question they ask.
    Current stats: Budget remaining £{remaining:.2f}, Current tasks: {st.session_state.tasks}.
    If the user mentions spending money, set 'spent_today_to_add' to that amount (otherwise 0).
    If they mention a new task/homework/errand, put it in 'new_task' (otherwise "").
    If they finished a task, put its exact name from the list in 'completed_task' (otherwise "").
    Pick a short 2-3 word nature/otter mood for 'mood_emoji' (e.g., 'Super Focused', 'Smart Saver', 'Smooth Sailing').
    Keep your 'reply' friendly, cozy, and genuinely helpful!
    """

    with st.status("Zuko is diving for your answer...", expanded=False) as status:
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
            last_error = f"Could not list models: {e}"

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
                status.update(label="Zuko surfaced!", state="complete", expanded=False)
                break
            except Exception as e:
                last_error = f"({model_name}): {e}"

        if data is None:
            status.update(label="Connection failed", state="error", expanded=True)
            st.error(f"Error details: {last_error}")
            st.stop()

    if data.spent_today_to_add > 0:
        st.session_state.spent_today += data.spent_today_to_add
    if data.new_task:
        st.session_state.tasks.append(data.new_task)
    if data.completed_task and data.completed_task in st.session_state.tasks:
        st.session_state.tasks.remove(data.completed_task)
    if data.mood_emoji:
        st.session_state.mood = data.mood_emoji

    st.session_state.messages.append({"role": "assistant", "content": data.reply})
    save_memory()
    st.rerun()
