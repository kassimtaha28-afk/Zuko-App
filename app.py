import base64
import json
import os
import uuid
from PIL import Image
import streamlit as st
from google import genai
from google.genai import types

# --- 1. CONFIG & THREAD STORAGE ---
APP_NAME = "Zuko"
API_KEY = st.secrets["GEMINI_API_KEY"]
THREADS_FILE = "zuko_chats.json"

st.set_page_config(
    page_title=APP_NAME,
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

logo_b64 = get_logo_base64()
logo_path = "logo.png" if os.path.exists("logo.png") else ("Zuko.jpeg" if os.path.exists("Zuko.jpeg") else "🦦")

def load_threads():
    if os.path.exists(THREADS_FILE):
        with open(THREADS_FILE, "r") as f:
            data = json.load(f)
            if data.get("threads"):
                return data
    first_id = str(uuid.uuid4())[:8]
    return {
        "active": first_id,
        "threads": {first_id: {"title": "New chat", "messages": []}},
    }

def save_threads():
    with open(THREADS_FILE, "w") as f:
        json.dump(
            {"active": st.session_state.active, "threads": st.session_state.threads},
            f,
            indent=2,
        )

if "threads" not in st.session_state:
    saved = load_threads()
    st.session_state.active = saved["active"]
    st.session_state.threads = saved["threads"]

# --- 2. CLEAN CHATGPT-STYLE UI WITH ZUKO OTTER PALETTE ---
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

#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stStatusWidget"], [data-testid="stToolbarActions"] {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* Deep Forest-Slate Background */
.stApp {
    background: #0b1312 !important;
    color: #ececec !important;
}

.block-container {
    max-width: 760px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 110px !important;
}

/* Left Sidebar */
section[data-testid="stSidebar"] {
    background: #070d0c !important;
    border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
}
section[data-testid="stSidebar"] > div:first-child {
    padding: 1rem 0.75rem !important;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 2px !important;
}
section[data-testid="stSidebar"] .stButton > button {
    width: 100% !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 10px !important;
    padding: 8px 12px !important;
    min-height: 36px !important;
    display: flex !important;
    justify-content: flex-start !important;
    text-align: left !important;
    color: #d1d5db !important;
    font-size: 13.5px !important;
    font-weight: 400 !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255, 255, 255, 0.06) !important;
    color: #ffffff !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: rgba(255, 255, 255, 0.10) !important;
    color: #ffffff !important;
    font-weight: 500 !important;
}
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

/* Borderless Search Input */
section[data-testid="stSidebar"] [data-baseweb="input"],
section[data-testid="stSidebar"] [data-baseweb="base-input"],
section[data-testid="stSidebar"] [data-baseweb="input"] > div {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    border-radius: 10px !important;
}
section[data-testid="stSidebar"] [data-baseweb="input"]:hover,
section[data-testid="stSidebar"] [data-baseweb="input"]:focus-within {
    background: rgba(255, 255, 255, 0.06) !important;
}
section[data-testid="stSidebar"] input {
    background: transparent !important;
    border: none !important;
    color: #d1d5db !important;
    font-size: 13.5px !important;
    padding: 8px 12px !important;
}

.sb-label {
    font-size: 11.5px;
    font-weight: 600;
    color: #6b7280;
    padding: 16px 12px 4px 12px;
}

/* Chat Bubbles */
div[data-testid="stChatMessage"] {
    background: transparent !important;
    border: none !important;
    padding: 12px 4px !important;
    font-size: 15.5px !important;
    line-height: 1.65 !important;
}
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: #162220 !important;
    border: 1px solid rgba(255, 255, 255, 0.07) !important;
    border-radius: 20px !important;
    padding: 12px 18px !important;
    margin-left: 16% !important;
}

/* Bottom Prompt Box */
[data-testid="stBottom"], [data-testid="stBottom"] > div {
    background: linear-gradient(to top, #0b1312 65%, rgba(11, 19, 18, 0) 100%) !important;
    border-top: none !important;
}
[data-testid="stChatInput"] {
    max-width: 740px !important;
    margin: 0 auto !important;
    background: #14201e !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 24px !important;
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.35) !important;
}
[data-testid="stChatInput"] textarea {
    color: #f3f4f6 !important;
}
[data-testid="stChatInput"] button {
    background: #c4743b !important;
    color: #ffffff !important;
    border-radius: 50% !important;
}
</style>
""")

# --- 3. GEMINI HELPER ---
def ask_zuko(messages, uploaded_image=None):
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

    system_instruction = (
        "You are Zuko, a smart, helpful, friendly AI assistant with a warm sea otter mascot. "
        "Help the user with anything they ask—budgeting, daily planning, summarizing emails, coding, "
        "homework, or reading receipts and images. Give clear, direct, well-structured answers."
    )

    # Build conversation history
    contents = []
    for m in messages[:-1]:
        role = "user" if m["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=m["content"])]))

    last_msg = messages[-1]["content"]
    last_parts = [types.Part.from_text(text=last_msg)]
    if uploaded_image is not None:
        last_parts.append(uploaded_image)
    contents.append(types.Content(role="user", parts=last_parts))

    last_err = ""
    for model_name in candidates:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=system_instruction),
            )
            return resp.text, None
        except Exception as e:
            last_err = f"({model_name}): {e}"
    return None, last_err

# --- 4. LEFT SIDEBAR ---
with st.sidebar:
    brand_img = f'<img src="data:image/png;base64,{logo_b64}" style="width:26px;height:26px;border-radius:7px;border:1.5px solid #c4743b;">' if logo_b64 else '🦦'
    st.html(f"""
        <div style="display:flex;align-items:center;gap:10px;padding:2px 12px 14px 12px;">
            {brand_img}
            <span style="font-weight:700;font-size:19px;letter-spacing:-0.4px;color:#f3f4f6;">{APP_NAME}</span>
        </div>
    """)

    if st.button("✎   New chat", key="new_chat", type="secondary", use_container_width=True):
        curr = st.session_state.threads[st.session_state.active]
        if len(curr["messages"]) > 0:
            tid = str(uuid.uuid4())[:8]
            st.session_state.threads[tid] = {"title": "New chat", "messages": []}
            st.session_state.active = tid
            save_threads()
            st.rerun()

    search_q = st.text_input("Search", placeholder="🔍   Search chats", label_visibility="collapsed")

    st.html("<div class='sb-label'>Recent</div>")
    for tid, tdata in reversed(list(st.session_state.threads.items())):
        is_curr = tid == st.session_state.active
        if len(tdata["messages"]) == 0 and not is_curr:
            continue
        if search_q and search_q.lower() not in tdata["title"].lower():
            continue
        if st.button(tdata["title"], key=f"t_{tid}", type="primary" if is_curr else "secondary", use_container_width=True):
            st.session_state.active = tid
            save_threads()
            st.rerun()

# --- 5. MAIN CHAT AREA ---
current = st.session_state.threads[st.session_state.active]

if len(current["messages"]) == 0:
    hero_img = f'<img src="data:image/png;base64,{logo_b64}" style="width:72px;height:72px;border-radius:20px;border:2px solid #c4743b;margin-bottom:14px;">' if logo_b64 else '<div style="font-size:56px;">🦦</div>'
    st.html(f"""
        <div style="text-align:center;margin:90px auto 24px auto;max-width:480px;">
            {hero_img}
            <h2 style="margin:0;font-weight:600;font-size:26px;letter-spacing:-0.5px;color:#f3f4f6;">What can I help with?</h2>
        </div>
    """)

for msg in current["messages"]:
    with st.chat_message(msg["role"], avatar=logo_path if msg["role"] == "assistant" else "🧑"):
        st.write(msg["content"])

# Optional image/receipt attachment
attached_img = None
with st.popover("＋ Attach image or receipt", use_container_width=False):
    img_file = st.file_uploader("Upload image", type=["png", "jpg", "jpeg", "webp"], label_visibility="collapsed")
    if img_file is not None:
        attached_img = Image.open(img_file)
        st.image(attached_img, width=180)

if prompt := st.chat_input(f"Ask {APP_NAME} anything..."):
    current["messages"].append({"role": "user", "content": prompt})
    if current["title"] == "New chat":
        current["title"] = prompt[:32] + ("..." if len(prompt) > 32 else "")

    with st.chat_message("user", avatar="🧑"):
        st.write(prompt)
        if attached_img is not None:
            st.image(attached_img, width=200)

    with st.chat_message("assistant", avatar=logo_path):
        with st.spinner(""):
            reply, err = ask_zuko(current["messages"], uploaded_image=attached_img)
            if reply:
                st.write(reply)
                current["messages"].append({"role": "assistant", "content": reply})
                save_threads()
                st.rerun()
            else:
                st.error(f"Error: {err}")
