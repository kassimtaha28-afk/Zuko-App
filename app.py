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

st.set_page_config(page_title=COMPANION_NAME, page_icon="logo.png", layout="centered")

def get_logo_base64():
    if os.path.exists("logo.png"):
        with open("logo.png", "rb") as f:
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
        "mood": "Floating & Ready",
        "messages": [
            {"role": "assistant", "content": f"Hey! I'm {COMPANION_NAME} 🦦 Tell me what you're working on, log your spending, or ask me anything!"}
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

# --- 2. CUSTOM WIDGET ANIMATIONS (CSS) ---
st.markdown("""
<style>
@keyframes float {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-6px); }
    100% { transform: translateY(0px); }
}
@keyframes pulse-think {
    0% { transform: scale(1) rotate(0deg); filter: drop-shadow(0 0 6px #2dd4bf); }
    50% { transform: scale(1.12) rotate(5deg); filter: drop-shadow(0 0 18px #14b8a6); }
    100% { transform: scale(1) rotate(0deg); filter: drop-shadow(0 0 6px #2dd4bf); }
}
.zuko-widget-card {
    background: linear-gradient(135deg, #134e4a 0%, #0f172a 100%);
    border: 1px solid #2dd4bf;
    border-radius: 22px;
    padding: 20px;
    margin-bottom: 18px;
    color: white;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
}
.otter-idle {
    width: 68px;
    height: 68px;
    border-radius: 16px;
    animation: float 3s ease-in-out infinite;
}
.otter-thinking {
    width: 68px;
    height: 68px;
    border-radius: 16px;
    animation: pulse-think 0.9s ease-in-out infinite;
}
</style>
""", unsafe_allow_html=True)

# --- 3. STRUCTURED AI OUTPUT ---
class CompanionResponse(BaseModel):
    reply: str
    spent_today_to_add: float
    new_task: str
    completed_task: str
    mood_emoji: str

# --- 4. ANIMATED WIDGET CONTAINER ---
widget_placeholder = st.empty()
logo_b64 = get_logo_base64()

def render_widget(is_thinking=False):
    remaining = st.session_state.budget_limit - st.session_state.spent_today
    anim_class = "otter-thinking" if is_thinking else "otter-idle"
    status_text = "Zuko is thinking..." if is_thinking else st.session_state.mood
    avatar_html = f'<img src="data:image/png;base64,{logo_b64}" class="{anim_class}">' if logo_b64 else f'<div style="font-size:48px;">🦦</div>'

    with widget_placeholder.container():
        st.markdown(f"""
        <div class="zuko-widget-card">
            <div style="display: flex; align-items: center; gap: 16px;">
                {avatar_html}
                <div>
                    <h2 style="margin: 0; font-size: 24px;">{COMPANION_NAME}</h2>
                    <p style="margin: 2px 0 0 0; color: #5eead4; font-weight: 600;">{status_text}</p>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.metric("💸 Daily Budget Left", f"£{remaining:.2f}", f"-£{st.session_state.spent_today:.2f} spent", delta_color="inverse")
        with col2:
            st.metric("✅ Active Tasks", f"{len(st.session_state.tasks)} left")

render_widget(is_thinking=False)

with st.expander("📋 Live Task Widget (Check off to complete)", expanded=True):
    if not st.session_state.tasks:
        st.write("All tasks done! Zuko is proud of you 🎉")
    else:
        for i, task in enumerate(st.session_state.tasks):
            if st.checkbox(task, key=f"task_{i}_{task}"):
                st.session_state.tasks.pop(i)
                save_memory()
                st.rerun()

st.divider()

# --- 5. CHAT INTERFACE ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="logo.png" if (msg["role"] == "assistant" and os.path.exists("logo.png")) else "🧑"):
        st.write(msg["content"])

if user_input := st.chat_input(f"Ask {COMPANION_NAME} anything or log spending/tasks..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑"):
        st.write(user_input)

    render_widget(is_thinking=True)

    remaining = st.session_state.budget_limit - st.session_state.spent_today
    client = genai.Client(api_key=API_KEY)
    system_prompt = f"""
    You are {COMPANION_NAME}, a warm, clever, cuddly sea otter AI companion.
    Help the user with work, school, spending, and any question they ask.
    Current stats: Budget remaining £{remaining:.2f}, Current tasks: {st.session_state.tasks}.
    If the user mentions spending money, set 'spent_today_to_add' to that amount (otherwise 0).
    If they mention a new task/homework/errand, put it in 'new_task' (otherwise "").
    If they finished a task, put its exact name from the list in 'completed_task' (otherwise "").
    Pick a short 2-3 word mood with an emoji for 'mood_emoji' (e.g., '🦦 Super Focused', '💸 Smart Saver', '✨ Hyped to Help').
    Keep your 'reply' friendly, natural, and genuinely helpful!
    """

    with st.status("Zuko is connecting to Gemini...", expanded=True) as status:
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
            last_error = f"Could not list models (check API key): {e}"

        if not candidates:
            candidates = ["gemini-3.8-flash", "gemini-3-flash-preview", "gemini-flash-latest"]

        for model_name in candidates:
            st.write(f"Trying `{model_name}`...")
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
                status.update(label="Zuko replied!", state="complete", expanded=False)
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

