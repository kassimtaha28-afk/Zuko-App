import base64
import hashlib
import json
import os
import re
import uuid
from datetime import date
from PIL import Image
import streamlit as st
from google import genai
from google.genai import types

# --- 1. CONFIG & PER-USER STORAGE ---
APP_NAME = "Zuko"
API_KEY = st.secrets["GEMINI_API_KEY"]
USERS_FILE = "zuko_users.json"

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

def user_file(username: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", username.lower())
    return f"zuko_chats_{safe}.json"

def load_user_state(username: str):
    path = user_file(username)
    if os.path.exists(path):
        with open(path, "r") as f:
            data = json.load(f)
            if data.get("threads"):
                st.session_state.active = data["active"]
                st.session_state.threads = data["threads"]
                st.session_state.plan = data.get("plan", "Free")
                return
    first_id = str(uuid.uuid4())[:8]
    st.session_state.active = first_id
    st.session_state.threads = {first_id: {"title": "New chat", "messages": []}}
    st.session_state.plan = "Free"

def save_user_state():
    username = st.session_state.get("current_user", "guest")
    with open(user_file(username), "w") as f:
        json.dump(
            {
                "active": st.session_state.active,
                "threads": st.session_state.threads,
                "plan": st.session_state.plan,
            },
            f,
            indent=2,
        )

if "current_user" not in st.session_state:
    st.session_state.current_user = "guest"
if "page" not in st.session_state:
    st.session_state.page = "Chat"
if "threads" not in st.session_state:
    load_user_state(st.session_state.current_user)

# --- 2. EXACT CHATGPT LAYOUT + ZUKO RIVER ATMOSPHERE & WATER DROPS ---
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

/* Deep Forest-Lagoon Background */
.stApp {
    background:
        radial-gradient(ellipse 70% 45% at 55% -5%, rgba(45, 212, 191, 0.14) 0%, transparent 70%),
        #0b1312 !important;
    color: #ececec !important;
}

/* Ambient Rising Water Drops */
.water-bg {
    position: fixed;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
    z-index: 0;
}
.drop {
    position: absolute;
    bottom: -40px;
    background: rgba(94, 234, 212, 0.11);
    border: 1px solid rgba(94, 234, 212, 0.24);
    border-radius: 50%;
    animation: rise 13s infinite ease-in;
}
.drop:nth-child(1) { width: 12px; height: 12px; left: 22%; animation-duration: 11s; }
.drop:nth-child(2) { width: 20px; height: 20px; left: 42%; animation-duration: 15s; animation-delay: 2s; }
.drop:nth-child(3) { width: 9px; height: 9px; left: 64%; animation-duration: 9.5s; animation-delay: 4s; }
.drop:nth-child(4) { width: 16px; height: 16px; left: 80%; animation-duration: 14s; animation-delay: 1s; }
.drop:nth-child(5) { width: 14px; height: 14px; left: 91%; animation-duration: 12s; animation-delay: 3s; }

@keyframes rise {
    0% { transform: translateY(0) scale(1); opacity: 0; }
    25% { opacity: 0.7; }
    100% { transform: translateY(-100vh) scale(1.15); opacity: 0; }
}

@keyframes otter-float {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-6px); }
    100% { transform: translateY(0px); }
}

.block-container {
    max-width: 760px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 110px !important;
}

/* --- CHATGPT-STYLE LEFT SIDEBAR --- */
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
    background: rgba(255, 255, 255, 0.11) !important;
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
    background-color: transparent !important;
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

/* Borderless Sidebar Expander (Attach Image / Receipt) */
section[data-testid="stSidebar"] details {
    background: transparent !important;
    border: none !important;
}
section[data-testid="stSidebar"] summary {
    padding: 8px 12px !important;
    border-radius: 10px !important;
    color: #d1d5db !important;
    font-size: 13.5px !important;
    font-weight: 400 !important;
}
section[data-testid="stSidebar"] summary:hover {
    background: rgba(255, 255, 255, 0.06) !important;
    color: #ffffff !important;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.08) !important;
    margin: 10px 0 !important;
}

.sb-label {
    font-size: 11.5px;
    font-weight: 600;
    color: #6b7280;
    padding: 14px 12px 4px 12px;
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

/* Subscription Cards */
.plan-card {
    background: #111b19;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 18px;
    padding: 18px 20px;
    margin-bottom: 12px;
}
.plan-card.plus {
    border: 1.5px solid #c4743b;
    background: linear-gradient(155deg, #1b1915 0%, #111b19 100%);
}
.plan-badge {
    display: inline-block;
    background: rgba(196, 116, 59, 0.22);
    color: #f7d9b9;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 6px;
}
</style>

<div class="water-bg">
    <div class="drop"></div><div class="drop"></div>
    <div class="drop"></div><div class="drop"></div>
    <div class="drop"></div>
</div>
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

# --- 4. CHATGPT-STYLE LEFT SIDEBAR ---
attached_img = None
with st.sidebar:
    brand_img = f'<img src="data:image/png;base64,{logo_b64}" style="width:26px;height:26px;border-radius:7px;border:1.5px solid #c4743b;">' if logo_b64 else '🦦'
    st.html(f"""
        <div style="display:flex;align-items:center;gap:10px;padding:2px 12px 14px 12px;">
            {brand_img}
            <span style="font-weight:700;font-size:19px;letter-spacing:-0.4px;color:#f3f4f6;">{APP_NAME}</span>
        </div>
    """)

    if st.button("✎   New chat", key="new_chat", type="secondary", use_container_width=True):
        st.session_state.page = "Chat"
        curr = st.session_state.threads[st.session_state.active]
        if len(curr["messages"]) > 0:
            tid = str(uuid.uuid4())[:8]
            st.session_state.threads[tid] = {"title": "New chat", "messages": []}
            st.session_state.active = tid
        save_user_state()
        st.rerun()

    search_q = st.text_input("Search", placeholder="🔍   Search chats", label_visibility="collapsed")

    # Attach Image / Receipt cleanly inside the sidebar
    with st.expander("📎   Attach image / receipt", expanded=False):
        img_file = st.file_uploader("Upload", type=["png", "jpg", "jpeg", "webp"], label_visibility="collapsed")
        if img_file is not None:
            attached_img = Image.open(img_file)
            st.image(attached_img, use_container_width=True)

    # Recent Threads
    st.html("<div class='sb-label'>Recent</div>")
    for tid, tdata in reversed(list(st.session_state.threads.items())):
        is_curr = (tid == st.session_state.active) and (st.session_state.page == "Chat")
        if len(tdata["messages"]) == 0 and tid != st.session_state.active:
            continue
        if search_q and search_q.lower() not in tdata["title"].lower():
            continue
        if st.button(tdata["title"], key=f"t_{tid}", type="primary" if is_curr else "secondary", use_container_width=True):
            st.session_state.active = tid
            st.session_state.page = "Chat"
            save_user_state()
            st.rerun()

    # Bottom Sidebar: Subscriptions & Sign Up / Log In
    st.divider()
    if st.button(
        f"⭐   Upgrade plan ({st.session_state.plan})",
        key="sb_plans",
        type="primary" if st.session_state.page == "Plans" else "secondary",
        use_container_width=True,
    ):
        st.session_state.page = "Plans"
        st.rerun()

    account_label = (
        "👤   Sign up / Log in"
        if st.session_state.current_user == "guest"
        else f"👤   @{st.session_state.current_user}"
    )
    if st.button(
        account_label,
        key="sb_auth",
        type="primary" if st.session_state.page == "Account" else "secondary",
        use_container_width=True,
    ):
        st.session_state.page = "Account"
        st.rerun()

# ==============================================================================
# VIEW A: SUBSCRIPTION PLANS (FREE · ZUKO PLUS · ZUKO PRO)
# ==============================================================================
if st.session_state.page == "Plans":
    st.markdown("## ⭐ Zuko Plans")
    st.caption("Choose the plan that fits how you use Zuko.")

    plans = [
        ("Free", "£0 / month", "Starter", "• Standard Zuko chat & memory\n• Basic receipt & image reading\n• Unlimited chat threads"),
        ("Zuko Plus", "£4.99 / month", "Most Popular", "• Faster responses & priority access\n• Unlimited receipt, homework & email scans\n• Custom budgeting & planner prompts"),
        ("Zuko Pro", "£9.99 / month", "Power User", "• Everything in Zuko Plus\n• Highest daily usage limits\n• Early access to new Zuko features"),
    ]
    for name, price, badge, perks in plans:
        is_act = st.session_state.plan == name
        cls = "plan-card plus" if name == "Zuko Plus" else "plan-card"
        st.html(f"""
        <div class='{cls}'>
            <span class='plan-badge'>{badge}</span>
            <div style='display:flex;justify-content:space-between;align-items:center;'>
                <span style='font-size:19px;font-weight:700;'>{name}</span>
                <span style='font-size:16px;font-weight:700;color:#2dd4bf;'>{price}</span>
            </div>
            <div style='color:#d1d5db;font-size:13.5px;white-space:pre-line;margin-top:8px;line-height:1.6;'>{perks}</div>
        </div>
        """)
        if st.button(
            f"{'✓ Current Plan' if is_act else 'Select ' + name}",
            key=f"sel_plan_{name}",
            use_container_width=True,
        ):
            st.session_state.plan = name
            save_user_state()
            st.rerun()

    if st.button("← Back to Chat"):
        st.session_state.page = "Chat"
        st.rerun()

# ==============================================================================
# VIEW B: SIGN UP / LOG IN ACCOUNT
# ==============================================================================
elif st.session_state.page == "Account":
    st.markdown("## 👤 Account")

    if st.session_state.current_user == "guest":
        st.caption("Sign up or log in so your Zuko chats and plan stay saved privately under your account.")
        mode = st.radio("Action", ["Log In", "Sign Up"], horizontal=True, label_visibility="collapsed")
        uname = st.text_input("Username or Email", placeholder="e.g., kassim")
        upass = st.text_input("Password", type="password", placeholder="Enter password")

        if mode == "Sign Up":
            if st.button("Create Account", type="primary", use_container_width=True):
                users = load_users()
                clean = uname.strip().lower()
                if not clean or not upass:
                    st.warning("Please enter both a username and password.")
                elif clean in users:
                    st.error("That username already exists—switch to Log In.")
                else:
                    users[clean] = {"pw": hash_pw(upass), "created": str(date.today())}
                    save_users(users)
                    st.session_state.current_user = clean
                    load_user_state(clean)
                    st.session_state.page = "Chat"
                    st.rerun()
        else:
            if st.button("Log In", type="primary", use_container_width=True):
                users = load_users()
                clean = uname.strip().lower()
                if clean in users and users[clean]["pw"] == hash_pw(upass):
                    st.session_state.current_user = clean
                    load_user_state(clean)
                    st.session_state.page = "Chat"
                    st.rerun()
                else:
                    st.error("Incorrect username or password.")
    else:
        st.html(f"""
        <div class='plan-card'>
            <div style='font-size:12px;color:#2dd4bf;font-weight:600;'>SIGNED IN AS</div>
            <div style='font-size:21px;font-weight:700;margin-top:2px;'>@{st.session_state.current_user}</div>
            <div style='font-size:13.5px;color:#9ca3af;margin-top:4px;'>Active Plan: <b>{st.session_state.plan}</b></div>
        </div>
        """)
        if st.button("Log Out", use_container_width=True):
            st.session_state.current_user = "guest"
            load_user_state("guest")
            st.session_state.page = "Chat"
            st.rerun()

    if st.button("← Back to Chat"):
        st.session_state.page = "Chat"
        st.rerun()

# ==============================================================================
# VIEW C: MAIN CLEAN CHATGPT-STYLE CHAT
# ==============================================================================
else:
    current = st.session_state.threads[st.session_state.active]

    if len(current["messages"]) == 0:
        hero_img = f'<img src="data:image/png;base64,{logo_b64}" style="width:74px;height:74px;border-radius:20px;border:2px solid #c4743b;margin-bottom:14px;animation:otter-float 3.4s ease-in-out infinite;">' if logo_b64 else '<div style="font-size:56px;">🦦</div>'
        st.html(f"""
            <div style="text-align:center;margin:110px auto 24px auto;max-width:480px;">
                {hero_img}
                <h2 style="margin:0;font-weight:600;font-size:26px;letter-spacing:-0.5px;color:#f3f4f6;">What can I help with?</h2>
            </div>
        """)

    for msg in current["messages"]:
        with st.chat_message(msg["role"], avatar=logo_path if msg["role"] == "assistant" else "🧑"):
            st.write(msg["content"])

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
                    save_user_state()
                    st.rerun()
                else:
                    st.error(f"Error: {err}")
