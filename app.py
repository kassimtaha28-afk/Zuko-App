import base64
import csv
import hashlib
import io
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

try:
    import pypdf
except ImportError:
    pypdf = None


# ============================================================
# ZUKO — PERSONAL AI ASSISTANT
# ============================================================

st.set_page_config(
    page_title="Zuko",
    page_icon="🦦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

LOGO = Path("logo.png")
DATA_DIR = Path("user_data")
DATA_DIR.mkdir(exist_ok=True)

LONDON = ZoneInfo("Europe/London")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_UPLOAD_MB = 10

PLANS = {
    "Free": {"price": "£0", "limit": 15},
    "Zuko Go": {"price": "£5", "limit": 100},
    "Zuko Plus": {"price": "£15", "limit": None},
    "Zuko Pro": {"price": "£49", "limit": None},
}

UPLOAD_TYPES = ["png", "jpg", "jpeg", "webp", "pdf", "csv", "txt"]


# ============================================================
# GENERAL HELPERS AND STORAGE
# ============================================================

def setting(name, default=""):
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = os.getenv(name, default)
    return str(value).strip()


def now():
    return datetime.now(LONDON)


def today():
    return now().date().isoformat()


def blank_data():
    return {
        "threads": {},
        "memory": "",
        "plan": "Free",
        "day": today(),
        "used": 0,
        "transactions": [],
        "tasks": [],
        "settings": {"currency": "GBP"},
    }


def user_path(email):
    digest = hashlib.sha256(email.lower().encode()).hexdigest()
    return DATA_DIR / f"{digest}.json"


def load_data(email):
    if not email:
        return blank_data()

    path = user_path(email)
    if path.exists():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            data = blank_data()
            data.update(saved)
            return data
        except Exception:
            pass
    return blank_data()


def save_data():
    email = st.session_state.get("user_email")
    if not email:
        return

    path = user_path(email)
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(st.session_state.data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(temp, path)


# ============================================================
# LOGO
# ============================================================

@st.cache_data
def logo_base64():
    if not LOGO.exists():
        return ""
    try:
        image = Image.open(LOGO).convert("RGBA")
        image.thumbnail((420, 420))
        output = io.BytesIO()
        image.save(output, format="PNG")
        return base64.b64encode(output.getvalue()).decode("ascii")
    except Exception:
        return ""


LOGO_B64 = logo_base64()
LOGO_HTML = (
    f'<img src="data:image/png;base64,{LOGO_B64}" class="zuko-logo" alt="Zuko otter">'
    if LOGO_B64
    else '<span class="logo-fallback">🦦</span>'
)


# ============================================================
# DESIGN — CLEAN CHATGPT-STYLE LAYOUT
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;600&family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --bg: #0b1917;
        --sidebar: #091513;
        --surface: #142724;
        --surface2: #19332f;
        --border: #28544c;
        --teal: #2dd4bf;
        --teal-soft: #5eead4;
        --text: #edf5f1;
        --muted: #91aaa3;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        color: var(--text);
        background:
            radial-gradient(ellipse at 50% 0%, rgba(45,212,191,.055), transparent 48%),
            linear-gradient(180deg, #0b1917 0%, #0c1d1a 100%);
    }

    header[data-testid="stHeader"] {
        background: rgba(11,25,23,.82);
    }

    [data-testid="stToolbar"] {
        right: 1rem;
    }

    .block-container {
        max-width: 900px;
        padding: 1.4rem 1.35rem 7rem;
        position: relative;
        z-index: 1;
    }

    /* Restrained water detail at the bottom */
    .stApp::after {
        content: "";
        position: fixed;
        left: 0;
        right: 0;
        bottom: 0;
        height: 90px;
        pointer-events: none;
        z-index: 0;
        opacity: .25;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 100' preserveAspectRatio='none'%3E%3Cpath fill='%232dd4bf' fill-opacity='.13' d='M0 48 Q150 20 300 48 T600 48 T900 48 T1200 48 V100 H0Z'/%3E%3C/svg%3E");
        background-size: 100% 100%;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: var(--sidebar);
        border-right: 1px solid rgba(45,212,191,.13);
        min-width: 270px;
        max-width: 290px;
    }

    section[data-testid="stSidebar"] > div {
        padding-top: .8rem;
    }

    .brand {
        display: flex;
        align-items: center;
        gap: 11px;
        padding: 5px 0 17px;
        color: var(--text);
        font-family: 'Fraunces', serif;
        font-size: 1.65rem;
        font-weight: 600;
    }

    .zuko-logo {
        width: 42px;
        height: 42px;
        object-fit: contain;
        border-radius: 12px;
        display: inline-block;
        vertical-align: middle;
    }

    .logo-fallback {
        font-size: 36px;
    }

    [data-testid="stSidebar"] .stButton button {
        min-height: 39px;
        border-radius: 10px;
        text-align: left;
        background: transparent;
        border: 1px solid transparent;
        color: #dce8e5;
        padding-left: 12px;
    }

    [data-testid="stSidebar"] .stButton button:hover {
        background: #142724;
        border-color: #28544c;
    }

    [data-testid="stSidebar"] .stButton button[kind="primary"] {
        background: #173a34;
        border-color: rgba(45,212,191,.35);
    }

    [data-testid="stSidebar"] hr {
        margin: .75rem 0;
        border-color: rgba(45,212,191,.14);
    }

    /* Main welcome */
    .welcome {
        text-align: center;
        margin: 15vh auto 2.2rem;
        max-width: 650px;
    }

    .welcome .zuko-logo {
        width: 58px;
        height: 58px;
        border-radius: 17px;
        margin-bottom: 13px;
    }

    .welcome h1 {
        font-family: 'Fraunces', serif !important;
        font-size: clamp(2.05rem, 5vw, 2.7rem);
        line-height: 1.15;
        letter-spacing: -.7px;
        color: var(--text) !important;
        margin: 0;
    }

    .welcome p {
        color: var(--muted);
        font-size: 1.02rem;
        margin: 12px 0 0;
    }

    h1, h2, h3 {
        font-family: 'Fraunces', serif !important;
        color: var(--text) !important;
    }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        background: transparent;
        border: 0;
        padding: .8rem .25rem;
    }

    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: rgba(23,49,46,.72);
        border: 1px solid rgba(45,212,191,.14);
        border-radius: 16px;
        padding: 12px 15px;
    }

    [data-testid="stChatInput"] {
        z-index: 5;
    }

    [data-testid="stChatInput"] > div {
        background: #142b27;
        border: 1px solid rgba(45,212,191,.42);
        border-radius: 23px;
        box-shadow: 0 8px 28px rgba(0,0,0,.12);
    }

    [data-testid="stChatInput"] > div:focus-within {
        border-color: var(--teal);
        box-shadow: 0 0 0 2px rgba(45,212,191,.10);
    }

    [data-testid="stChatInput"] textarea {
        color: var(--text) !important;
        font-size: 16px !important;
    }

    /* General controls and cards */
    [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] {
        background: var(--surface);
        border-color: var(--border);
        border-radius: 10px;
    }

    input, textarea {
        color: var(--text) !important;
    }

    .stButton button, .stFormSubmitButton button {
        border-radius: 10px;
        transition: border-color .15s ease, background .15s ease;
    }

    .stButton button:hover, .stFormSubmitButton button:hover {
        border-color: var(--teal);
    }

    .zuko-card {
        background: linear-gradient(145deg, #17332f, #10231f);
        border: 1px solid rgba(45,212,191,.20);
        border-radius: 15px;
        padding: 16px;
        margin: 7px 0;
    }

    .metric {
        color: var(--teal-soft);
        font-size: 1.55rem;
        font-weight: 700;
    }

    .muted {
        color: var(--muted);
        font-size: .86rem;
    }

    .price-card {
        background: #142b27;
        border: 1px solid #28544c;
        border-radius: 16px;
        padding: 18px;
        min-height: 300px;
    }

    .price-card.featured {
        border: 2px solid var(--teal);
        background: #173832;
    }

    .price {
        font-size: 1.9rem;
        font-weight: 700;
        margin: 12px 0;
    }

    .price-card ul {
        padding-left: 18px;
        line-height: 1.9;
    }

    @media (max-width: 640px) {
        .block-container {
            padding: .8rem .85rem 6rem;
        }

        .welcome {
            margin: 17vh auto 1.8rem;
        }

        .welcome .zuko-logo {
            width: 52px;
            height: 52px;
        }

        .welcome h1 {
            font-size: 2.15rem;
        }

        .welcome p {
            font-size: .98rem;
        }

        section[data-testid="stSidebar"] {
            min-width: min(82vw, 300px);
            max-width: min(82vw, 300px);
        }

        [data-testid="stChatInput"] textarea {
            font-size: 16px !important;
        }
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation: none !important;
            transition: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# SESSION STATE AND OPTIONAL GOOGLE LOGIN
# ============================================================

defaults = {
    "user_email": None,
    "data": blank_data(),
    "current_thread": None,
    "page": "Chat",
    "guest_used": 0,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

try:
    if st.user.is_logged_in:
        email = getattr(st.user, "email", None)
        if email:
            email = email.strip().lower()
            if st.session_state.user_email != email:
                st.session_state.user_email = email
                st.session_state.data = load_data(email)
except Exception:
    pass

D = st.session_state.data
D.setdefault("threads", {})
D.setdefault("memory", "")
D.setdefault("transactions", [])
D.setdefault("tasks", [])
D.setdefault("settings", {"currency": "GBP"})
D.setdefault("plan", "Free")
D.setdefault("used", 0)
D.setdefault("day", today())

if D["plan"] not in PLANS:
    D["plan"] = "Free"

if D["day"] != today():
    D["day"] = today()
    D["used"] = 0
    save_data()


# ============================================================
# GEMINI
# ============================================================

@st.cache_resource
def get_ai_client():
    api_key = setting("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception:
        return None


def current_limit():
    if not st.session_state.user_email:
        return 3
    return PLANS[D["plan"]]["limit"]


def can_chat():
    limit = current_limit()
    used = D["used"] if st.session_state.user_email else st.session_state.guest_used
    return limit is None or used < limit


def system_prompt():
    return f"""
You are Zuko, a capable personal AI assistant.

Help with learning, writing, planning, organisation, research,
and understanding personal finances. Be natural, clear,
practical, friendly, and honest about uncertainty.

Never claim to have performed an action you did not perform.
Do not claim to access bank accounts or external services unless
a real integration is configured.

User-provided memory:
{D.get("memory", "")[:8000]}
"""


def ask_zuko(prompt, uploaded_parts=None):
    client = get_ai_client()
    if not client:
        raise RuntimeError(
            "Gemini is not configured. Check that GEMINI_API_KEY "
            "is saved in your Streamlit app Secrets."
        )

    thread_id = st.session_state.current_thread
    if not thread_id or thread_id not in D["threads"]:
        thread_id = str(uuid.uuid4())
        st.session_state.current_thread = thread_id
        D["threads"][thread_id] = {
            "title": prompt[:45] or "New conversation",
            "messages": [],
            "created": now().isoformat(),
        }

    thread = D["threads"][thread_id]
    contents = []

    for message in thread["messages"][-20:]:
        contents.append(
            types.Content(
                role=message["role"],
                parts=[types.Part(text=message["content"])],
            )
        )

    parts = [types.Part(text=prompt or "Please analyse the attached file.")]
    if uploaded_parts:
        parts.extend(uploaded_parts)

    contents.append(types.Content(role="user", parts=parts))

    response = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt(),
            temperature=0.7,
            max_output_tokens=4096,
        ),
    )

    answer = response.text
    if not answer:
        raise RuntimeError("Zuko could not generate a response.")

    thread["messages"].append({
        "role": "user",
        "content": prompt or "Please analyse the attached file.",
        "time": now().isoformat(),
    })
    thread["messages"].append({
        "role": "model",
        "content": answer,
        "time": now().isoformat(),
    })

    if st.session_state.user_email:
        D["used"] += 1
        save_data()
    else:
        st.session_state.guest_used += 1

    return answer


# ============================================================
# FILE HANDLING
# ============================================================

def process_upload(upload):
    raw = upload.getvalue()
    if len(raw) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(f"Files must be {MAX_UPLOAD_MB} MB or smaller.")

    name = upload.name.lower()

    if name.endswith((".png", ".jpg", ".jpeg", ".webp")):
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        image.thumbnail((1600, 1600))
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=85)
        return [
            types.Part.from_bytes(
                data=output.getvalue(),
                mime_type="image/jpeg",
            )
        ]

    if name.endswith(".pdf"):
        if not pypdf:
            raise ValueError("PDF support is unavailable. Install pypdf.")
        reader = pypdf.PdfReader(io.BytesIO(raw))
        text = "\n".join(page.extract_text() or "" for page in reader.pages[:40])
        if not text.strip():
            raise ValueError("No readable text was found in this PDF.")
        return [types.Part(text="PDF contents:\n" + text[:50000])]

    if name.endswith(".csv"):
        text = raw.decode("utf-8-sig", errors="replace")
        return [types.Part(text="CSV contents:\n" + text[:40000])]

    if name.endswith(".txt"):
        text = raw.decode("utf-8", errors="replace")
        return [types.Part(text=text[:40000])]

    raise ValueError("Unsupported file type.")


# ============================================================
# SIDEBAR
# ============================================================

def sidebar():
    with st.sidebar:
        st.markdown(
            f'<div class="brand">{LOGO_HTML}<span>Zuko</span></div>',
            unsafe_allow_html=True,
        )

        if st.button("＋  New chat", use_container_width=True, key="new_chat"):
            st.session_state.current_thread = None
            st.session_state.page = "Chat"
            st.rerun()

        search = st.text_input(
            "Search chats",
            placeholder="Search chats...",
            label_visibility="collapsed",
            key="chat_search",
        )

        st.markdown("**RECENT CHATS**")
        recent = sorted(
            D["threads"].items(),
            key=lambda item: item[1].get("created", ""),
            reverse=True,
        )

        shown = 0
        for thread_id, thread in recent:
            title = thread.get("title", "Conversation")
            if search.lower() not in title.lower():
                continue
            if st.button(
                "▢  " + title[:29],
                key="thread_" + thread_id,
                use_container_width=True,
                type="primary" if st.session_state.current_thread == thread_id else "secondary",
            ):
                st.session_state.current_thread = thread_id
                st.session_state.page = "Chat"
                st.rerun()
            shown += 1
            if shown >= 12:
                break

        if shown == 0:
            st.caption("Your conversations will appear here.")

        st.divider()
        st.markdown("**WORKSPACE**")

        navigation = [
            ("Chat", "💬"),
            ("Spending", "◈"),
            ("Planner", "▦"),
            ("Memory", "✧"),
            ("Settings", "⚙"),
        ]

        for page_name, icon in navigation:
            if st.button(
                f"{icon}  {page_name}",
                key="nav_" + page_name,
                use_container_width=True,
                type="primary" if st.session_state.page == page_name else "secondary",
            ):
                st.session_state.page = page_name
                st.rerun()

        st.divider()
        if st.button("♛  Upgrade plan", use_container_width=True, key="upgrade"):
            st.session_state.page = "Subscriptions"
            st.rerun()

        limit = current_limit()
        used = D["used"] if st.session_state.user_email else st.session_state.guest_used
        usage = "Unlimited" if limit is None else f"{used} / {limit}"

        st.markdown(
            f"""
            <div class="zuko-card">
                <div class="muted">YOUR PLAN</div>
                <b>{D['plan']}</b>
                <div class="metric">{usage}</div>
                <div class="muted">Daily AI messages</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.user_email:
            st.caption(st.session_state.user_email)
            if st.button("Sign out", use_container_width=True, key="sign_out"):
                try:
                    st.logout()
                except Exception:
                    st.session_state.user_email = None
                    st.session_state.data = blank_data()
                st.rerun()
        else:
            st.caption("Guest mode")


sidebar()


# ============================================================
# CHAT PAGE
# ============================================================

def chat_page():
    thread_id = st.session_state.current_thread
    thread = D["threads"].get(thread_id) if thread_id else None

    if thread:
        st.markdown(
            f"### {thread.get('title', 'Conversation')}"
        )
        for message in thread.get("messages", []):
            role = "user" if message["role"] == "user" else "assistant"
            with st.chat_message(role):
                st.markdown(message["content"])
    else:
        st.markdown(
            f"""
            <div class="welcome">
                {LOGO_HTML}
                <h1>Hey, Zuko.</h1>
                <p>How can I help you today?</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Streamlit 1.42+ supports attachments directly inside chat_input.
    # This replaces the separate, oversized upload panel.
    try:
        submitted = st.chat_input(
            "Message Zuko...",
            accept_file=True,
            file_type=UPLOAD_TYPES,
            key="zuko_chat_input",
        )
    except TypeError:
        # Compatibility fallback for an older Streamlit installation.
        st.caption("Attach a file below, then send your message.")
        fallback_upload = st.file_uploader(
            "Attach a file",
            type=UPLOAD_TYPES,
            key="fallback_chat_upload",
            label_visibility="collapsed",
        )
        text_prompt = st.chat_input("Message Zuko...")
        submitted = None
        if text_prompt:
            class FallbackSubmission:
                text = text_prompt
                files = [fallback_upload] if fallback_upload else []
            submitted = FallbackSubmission()

    if submitted:
        prompt_text = getattr(submitted, "text", "") or ""
        uploads = getattr(submitted, "files", []) or []

        if not prompt_text.strip() and not uploads:
            return

        if not can_chat():
            st.warning(
                "You've reached your current daily message limit. "
                "You can review the available plans under Upgrade."
            )
            return

        file_parts = []
        try:
            for upload in uploads:
                file_parts.extend(process_upload(upload))
        except Exception as exc:
            st.error(str(exc))
            return

        with st.spinner("Zuko is thinking..."):
            try:
                ask_zuko(prompt_text.strip(), file_parts or None)
            except Exception as exc:
                st.error(f"Something went wrong: {exc}")
                return

        st.rerun()


# ============================================================
# SPENDING PAGE
# ============================================================

def spending_page():
    st.title("Spending")
    st.caption("Keep track of your money in one place.")

    transactions = D["transactions"]
    income = sum(float(x.get("amount", 0)) for x in transactions if x.get("kind") == "Income")
    expenses = sum(float(x.get("amount", 0)) for x in transactions if x.get("kind") == "Expense")

    col1, col2, col3 = st.columns(3)
    col1.metric("Income", f"£{income:.2f}")
    col2.metric("Expenses", f"£{expenses:.2f}")
    col3.metric("Difference", f"£{income - expenses:.2f}")

    st.divider()
    st.subheader("Add transaction")
    with st.form("transaction_form"):
        description = st.text_input("Description")
        amount = st.number_input("Amount (£)", min_value=0.01, step=1.0)
        kind = st.selectbox("Type", ["Expense", "Income"])
        category = st.selectbox(
            "Category",
            ["Food", "Transport", "Shopping", "Entertainment", "Bills", "Education", "Other"],
        )
        submitted = st.form_submit_button("Add transaction", use_container_width=True)

    if submitted:
        if description.strip():
            D["transactions"].append({
                "id": str(uuid.uuid4()),
                "description": description.strip(),
                "amount": float(amount),
                "kind": kind,
                "category": category,
                "date": today(),
            })
            save_data()
            st.success("Transaction added.")
            st.rerun()
        else:
            st.warning("Enter a description.")

    st.divider()
    st.subheader("Recent transactions")
    if not transactions:
        st.info("Your transactions will appear here.")
        return

    for item in reversed(transactions[-20:]):
        sign = "+" if item.get("kind") == "Income" else "−"
        st.markdown(
            f"""
            <div class="zuko-card">
                <b>{item.get('description', 'Transaction')}</b>
                <span style="float:right">{sign}£{float(item.get('amount', 0)):.2f}</span>
                <div class="muted">{item.get('category', 'Other')} · {item.get('date', '')}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    output = io.StringIO()
    fields = ["description", "amount", "kind", "category", "date"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for item in transactions:
        writer.writerow({key: item.get(key, "") for key in fields})

    st.download_button(
        "Download transactions as CSV",
        output.getvalue(),
        file_name="zuko_transactions.csv",
        mime="text/csv",
    )


# ============================================================
# PLANNER PAGE
# ============================================================

def planner_page():
    st.title("Your planner")
    st.caption("Organise your day and keep track of tasks.")

    with st.form("task_form"):
        task_text = st.text_input("What do you need to do?")
        due = st.date_input("Date")
        priority = st.selectbox("Priority", ["Normal", "Important", "High"])
        submitted = st.form_submit_button("Add task", use_container_width=True)

    if submitted:
        if task_text.strip():
            D["tasks"].append({
                "id": str(uuid.uuid4()),
                "task": task_text.strip(),
                "date": due.isoformat(),
                "priority": priority,
                "done": False,
            })
            save_data()
            st.rerun()
        else:
            st.warning("Enter a task.")

    st.divider()
    st.subheader("Your tasks")
    if not D["tasks"]:
        st.info("You haven't added any tasks yet.")
        return

    for item in D["tasks"]:
        left, right = st.columns([5, 1])
        with left:
            checked = st.checkbox(
                f"{item['task']} · {item['date']} · {item['priority']}",
                value=bool(item.get("done", False)),
                key="task_" + item["id"],
            )
        if checked != bool(item.get("done", False)):
            item["done"] = checked
            save_data()
            st.rerun()
        with right:
            if st.button("✕", key="delete_" + item["id"]):
                D["tasks"] = [x for x in D["tasks"] if x["id"] != item["id"]]
                save_data()
                st.rerun()


# ============================================================
# MEMORY PAGE
# ============================================================

def memory_page():
    st.title("Zuko's memory")
    st.caption("Save information you'd like Zuko to use in future conversations.")

    memory_text = st.text_area(
        "Your saved information",
        value=D.get("memory", ""),
        height=220,
        placeholder="For example: I prefer short, clear explanations...",
    )
    if st.button("Save memory", type="primary"):
        D["memory"] = memory_text
        save_data()
        st.success("Your memory has been saved.")


# ============================================================
# SUBSCRIPTIONS PAGE — PREVIEW ONLY
# ============================================================

def subscriptions_page():
    st.title("Choose your Zuko plan")
    st.caption("Plan display preview. Payments are not connected yet.")

    plans = [
        ("Free", "£0", "A simple way to get started.", ["15 AI messages per day", "Core AI chat", "Basic personal memory"]),
        ("Zuko Go", "£5", "For everyday use.", ["100 AI messages per day", "File uploads", "Spending tracker", "Daily planner"]),
        ("Zuko Plus", "£15", "For people who use Zuko often.", ["Unlimited AI messages", "File analysis", "Personal memory", "Everyday organisation"]),
        ("Zuko Pro", "£49", "For power users.", ["Everything in Plus", "Advanced AI tools", "More personalisation", "Priority features"]),
    ]

    columns = st.columns(4)
    for column, (name, price, description, features) in zip(columns, plans):
        with column:
            featured = name == "Zuko Plus"
            feature_html = "".join(f"<li>{feature}</li>" for feature in features)
            css = "price-card featured" if featured else "price-card"
            st.markdown(
                f"""
                <div class="{css}">
                    <h3>{name}</h3>
                    <p class="muted">{description}</p>
                    <div class="price">{price}<small>/month</small></div>
                    <hr>
                    <ul>{feature_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if D["plan"] == name:
                st.button("Current plan", key="current_" + name, disabled=True, use_container_width=True)
            else:
                st.button("Choose plan", key="choose_" + name, disabled=True, use_container_width=True)

    st.info("Subscription checkout is not connected yet. These plans are currently a design preview.")


# ============================================================
# SETTINGS PAGE
# ============================================================

def settings_page():
    st.title("Settings")

    st.subheader("Account")
    if st.session_state.user_email:
        st.write("Signed in as:", st.session_state.user_email)
    else:
        st.write("You are currently using guest mode.")

    st.divider()
    st.subheader("Personalisation")
    currencies = ["GBP", "USD", "EUR"]
    current_currency = D["settings"].get("currency", "GBP")
    if current_currency not in currencies:
        current_currency = "GBP"

    currency = st.selectbox("Currency", currencies, index=currencies.index(current_currency))
    if st.button("Save settings"):
        D["settings"]["currency"] = currency
        save_data()
        st.success("Settings saved.")

    st.divider()
    st.subheader("Conversation data")
    if st.button("Delete all conversations"):
        D["threads"] = {}
        st.session_state.current_thread = None
        save_data()
        st.success("Conversations deleted.")
        st.rerun()


# ============================================================
# PAGE ROUTER
# ============================================================

page = st.session_state.page

if page == "Chat":
    chat_page()
elif page == "Spending":
    spending_page()
elif page == "Planner":
    planner_page()
elif page == "Memory":
    memory_page()
elif page == "Subscriptions":
    subscriptions_page()
elif page == "Settings":
    settings_page()
else:
    st.session_state.page = "Chat"
    st.rerun()
