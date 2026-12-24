
import base64
import csv
import hashlib
import io
import json
import os
import uuid
from datetime import datetime, timezone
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
    initial_sidebar_state="expanded"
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


# ============================================================
# SETTINGS
# ============================================================

def setting(name, default=""):
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return os.getenv(name, default).strip()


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
        "settings": {
            "currency": "GBP"
        }
    }


def user_path(email):
    digest = hashlib.sha256(
        email.lower().encode()
    ).hexdigest()
    return DATA_DIR / f"{digest}.json"


def load_data(email):
    if not email:
        return blank_data()

    path = user_path(email)

    if path.exists():
        try:
            data = json.loads(path.read_text())
            default = blank_data()
            default.update(data)
            return default
        except Exception:
            pass

    return blank_data()


def save_data():
    if not st.session_state.user_email:
        return

    path = user_path(st.session_state.user_email)
    temp = path.with_suffix(".tmp")

    temp.write_text(
        json.dumps(
            st.session_state.data,
            ensure_ascii=False,
            indent=2
        )
    )

    os.replace(temp, path)


# ============================================================
# LOGO
# ============================================================

@st.cache_data
def logo_base64():
    if not LOGO.exists():
        return ""

    image = Image.open(LOGO).convert("RGBA")
    image.thumbnail((400, 400))

    output = io.BytesIO()
    image.save(output, format="PNG")

    return base64.b64encode(
        output.getvalue()
    ).decode()


LOGO_B64 = logo_base64()

if LOGO_B64:
    LOGO_HTML = (
        f'<img src="data:image/png;base64,{LOGO_B64}" '
        'class="zuko-logo">'
    )
else:
    LOGO_HTML = '<span class="logo-fallback">🦦</span>'


# ============================================================
# NATURE-INSPIRED DESIGN
# ============================================================

st.markdown("""
<style>
@import url(
'https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;600&family=Inter:wght@400;500;600;700&display=swap'
);

:root {
    --background: #0b1917;
    --sidebar: #0a1514;
    --surface: #142724;
    --surface-light: #19332f;
    --border: #28544c;
    --teal: #2dd4bf;
    --teal-light: #5eead4;
    --text: #edf5f1;
    --muted: #91aaa3;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
        radial-gradient(
            ellipse at 50% 0%,
            rgba(45, 212, 191, .07),
            transparent 55%
        ),
        linear-gradient(
            180deg,
            #0b1917 0%,
            #0c1d1a 100%
        );
    color: var(--text);
}

/* Subtle water waves — intentionally static */

.stApp::after {
    content: "";
    position: fixed;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 150px;
    pointer-events: none;
    z-index: 0;
    opacity: .55;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 160' preserveAspectRatio='none'%3E%3Cpath fill='%232dd4bf' fill-opacity='.07' d='M0 80 Q150 25 300 80 T600 80 T900 80 T1200 80 V160 H0Z'/%3E%3Cpath fill='%232dd4bf' fill-opacity='.06' d='M0 115 Q150 70 300 115 T600 115 T900 115 T1200 115 V160 H0Z'/%3E%3C/svg%3E");
    background-size: 100% 100%;
}

.block-container {
    max-width: 1100px;
    padding-top: 2rem;
    padding-bottom: 7rem;
    position: relative;
    z-index: 1;
}

header[data-testid="stHeader"] {
    background: transparent;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: var(--sidebar);
    border-right: 1px solid rgba(45,212,191,.15);
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.2rem;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 0 22px;
    font-family: 'Fraunces', serif;
    font-size: 1.8rem;
    color: var(--text);
}

.zuko-logo {
    width: 45px;
    height: 45px;
    object-fit: contain;
    border-radius: 13px;
}

.logo-fallback {
    font-size: 36px;
}

[data-testid="stSidebar"] .stButton button {
    background: transparent;
    border: 1px solid transparent;
    color: #dce8e5;
    border-radius: 11px;
    text-align: left;
    min-height: 42px;
}

[data-testid="stSidebar"] .stButton button:hover {
    background: var(--surface);
    border-color: var(--border);
}

[data-testid="stSidebar"] .stButton button[kind="primary"] {
    background: #173a34;
    border-color: rgba(45,212,191,.4);
}

[data-testid="stSidebar"] hr {
    border-color: rgba(45,212,191,.15);
}

/* Typography */

h1, h2, h3 {
    font-family: 'Fraunces', serif !important;
    color: var(--text) !important;
}

.hero {
    text-align: center;
    margin: 11vh auto 3rem;
    position: relative;
}

.hero img {
    width: 76px;
    height: 76px;
    object-fit: contain;
    border-radius: 22px;
    margin-bottom: 15px;
}

.hero h1 {
    font-size: clamp(2.3rem, 5vw, 3.2rem);
    margin: 0;
}

.hero p {
    color: var(--muted);
    font-size: 1.15rem;
    margin-top: 8px;
}

/* Chat */

[data-testid="stChatInput"] > div {
    background: #142b27;
    border: 1px solid #2dd4bf55;
    border-radius: 22px;
}

[data-testid="stChatInput"] > div:focus-within {
    border-color: var(--teal);
    box-shadow: 0 0 0 2px rgba(45,212,191,.1);
}

[data-testid="stChatMessage"] {
    background: transparent;
}

[data-testid="stChatMessage"]:has(
    [data-testid="chatAvatarIcon-user"]
) {
    background: #17312e;
    border: 1px solid rgba(45,212,191,.2);
    border-radius: 17px;
    padding: 12px;
}

/* Inputs */

[data-baseweb="input"],
[data-baseweb="textarea"],
[data-baseweb="select"] {
    background: var(--surface);
    border-color: var(--border);
    border-radius: 11px;
}

input, textarea {
    color: var(--text) !important;
}

.stButton button,
.stFormSubmitButton button {
    border-radius: 11px;
    transition: .15s ease;
}

.stButton button:hover {
    border-color: var(--teal);
}

/* Cards */

.zuko-card {
    background: linear-gradient(
        145deg,
        #17332f,
        #10231f
    );
    border: 1px solid rgba(45,212,191,.25);
    border-radius: 17px;
    padding: 20px;
    margin: 8px 0;
}

.zuko-card h3 {
    color: var(--teal-light) !important;
}

.metric {
    color: var(--teal-light);
    font-size: 1.8rem;
    font-weight: 700;
}

.muted {
    color: var(--muted);
    font-size: .88rem;
}

/* Pricing */

.price-card {
    background: #142b27;
    border: 1px solid #28544c;
    border-radius: 18px;
    padding: 23px;
    height: 100%;
}

.price-card.featured {
    border: 2px solid var(--teal);
    background: #173832;
}

.price {
    font-size: 2.1rem;
    font-weight: 700;
    margin: 15px 0;
}

.price-card ul {
    padding-left: 20px;
    line-height: 2;
}

/* Mobile */

@media(max-width: 640px) {
    .block-container {
        padding: 1rem .8rem 6rem;
    }

    .hero {
        margin: 7vh auto 2rem;
    }

    .hero img {
        width: 64px;
        height: 64px;
    }

    .hero p {
        font-size: 1rem;
    }

    textarea, input {
        font-size: 16px !important;
    }
}

@media(prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# SESSION STATE
# ============================================================

defaults = {
    "user_email": None,
    "data": blank_data(),
    "current_thread": None,
    "page": "Chat",
    "guest_used": 0,
    "login_mode": "Sign In"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# Optional Streamlit OIDC login.
try:
    if st.user.is_logged_in:
        email = st.user.email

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
D.setdefault("settings", {})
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
# GEMINI AI
# ============================================================

@st.cache_resource
def get_ai_client():
    key = setting("GEMINI_API_KEY")

    if not key:
        return None

    try:
        return genai.Client(api_key=key)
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

Your job is to provide excellent answers and help users
with learning, writing, planning, organisation, research
and understanding their finances.

Your personality:
- Natural, intelligent and friendly.
- Clear and practical.
- Confident without pretending to know everything.
- Honest about uncertainty.
- Never claim to have performed an action you did not perform.

You can help users think through budgets and plans,
but you cannot access their bank accounts unless a
proper integration is configured.

User-provided memory:
{D.get("memory", "")[:8000]}
"""


def ask_zuko(prompt, uploaded_parts=None):
    client = get_ai_client()

    if not client:
        raise RuntimeError(
            "Gemini is not configured. Add GEMINI_API_KEY "
            "to your Streamlit secrets."
        )

    tid = st.session_state.current_thread

    if not tid or tid not in D["threads"]:
        tid = str(uuid.uuid4())
        st.session_state.current_thread = tid

        D["threads"][tid] = {
            "title": prompt[:45],
            "messages": [],
            "created": now().isoformat()
        }

    thread = D["threads"][tid]

    contents = []

    for message in thread["messages"][-20:]:
        contents.append(
            types.Content(
                role=message["role"],
                parts=[types.Part(text=message["content"])]
            )
        )

    parts = [types.Part(text=prompt)]

    if uploaded_parts:
        parts.extend(uploaded_parts)

    contents.append(
        types.Content(role="user", parts=parts)
    )

    response = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt(),
            temperature=0.7,
            max_output_tokens=4096
        )
    )

    answer = response.text

    if not answer:
        raise RuntimeError("Zuko could not generate a response.")

    thread["messages"].append({
        "role": "user",
        "content": prompt,
        "time": now().isoformat()
    })

    thread["messages"].append({
        "role": "model",
        "content": answer,
        "time": now().isoformat()
    })

    if st.session_state.user_email:
        D["used"] += 1
        save_data()
    else:
        st.session_state.guest_used += 1

    return answer


# ============================================================
# FILE UPLOADS
# ============================================================

def process_upload(upload):
    raw = upload.getvalue()

    if len(raw) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError("Files must be 10 MB or smaller.")

    name = upload.name.lower()

    if name.endswith((".png", ".jpg", ".jpeg", ".webp")):
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        image.thumbnail((1600, 1600))

        output = io.BytesIO()
        image.save(output, format="JPEG", quality=85)

        return [
            types.Part.from_bytes(
                data=output.getvalue(),
                mime_type="image/jpeg"
            )
        ]

    if name.endswith(".pdf"):
        if not pypdf:
            raise ValueError("Install pypdf to read PDF files.")

        reader = pypdf.PdfReader(io.BytesIO(raw))

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages[:40]
        )

        if not text.strip():
            raise ValueError("No readable text found in this PDF.")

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
            unsafe_allow_html=True
        )

        if st.button("＋  New chat", use_container_width=True):
            st.session_state.current_thread = None
            st.session_state.page = "Chat"
            st.rerun()

        st.divider()

        search = st.text_input(
            "Search chats",
            placeholder="Search chats...",
            label_visibility="collapsed"
        )

        st.markdown("**RECENT CHATS**")

        threads = sorted(
            D["threads"].items(),
            key=lambda item: item[1].get("created", ""),
            reverse=True
        )

        for tid, thread in threads[:40]:
            title = thread.get("title", "Conversation")

            if search.lower() not in title.lower():
                continue

            if st.button(
                "▢  " + title[:30],
                key="thread_" + tid,
                use_container_width=True
            ):
                st.session_state.current_thread = tid
                st.session_state.page = "Chat"
                st.rerun()

        st.divider()

        navigation = [
            ("Chat", "💬"),
            ("Spending", "◈"),
            ("Planner", "▦"),
            ("Memory", "✧"),
            ("Settings", "⚙")
        ]

        for page, icon in navigation:
            if st.button(
                f"{icon}  {page}",
                key="nav_" + page,
                use_container_width=True,
                type="primary" if st.session_state.page == page else "secondary"
            ):
                st.session_state.page = page
                st.rerun()

        st.divider()

        if st.button("♛  Upgrade", use_container_width=True):
            st.session_state.page = "Subscriptions"
            st.rerun()

        st.caption("YOUR PLAN")

        limit = current_limit()

        if limit is None:
            usage = "Unlimited"
        else:
            used = D["used"] if st.session_state.user_email else st.session_state.guest_used
            usage = f"{used} / {limit}"

        st.markdown(
            f"""
            <div class="zuko-card">
                <b>{D['plan']}</b>
                <div class="metric">{usage}</div>
                <div class="muted">Daily AI messages</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.session_state.user_email:
            st.caption(st.session_state.user_email)

            if st.button("Sign out", use_container_width=True):
                try:
                    st.logout()
                except Exception:
                    st.session_state.user_email = None
                    st.session_state.data = blank_data()

                st.rerun()
        else:
            st.caption("Guest account")


sidebar()


# ============================================================
# CHAT PAGE
# ============================================================

def chat_page():
    tid = st.session_state.current_thread

    if tid and tid in D["threads"]:
        thread = D["threads"][tid]

        st.markdown(
            f"### {thread.get('title', 'Conversation')}"
        )

        for message in thread["messages"]:
            role = "user" if message["role"] == "user" else "assistant"

            with st.chat_message(role):
                st.markdown(message["content"])

    else:
        if LOGO_B64:
            hero_logo = LOGO_HTML
        else:
            hero_logo = "🦦"

        st.markdown(
            f"""
            <div class="hero">
                {hero_logo}
                <h1>Hey, Zuko.</h1>
                <p>How can I help you today?</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    uploaded = st.file_uploader(
        "Attach a file",
        type=["png", "jpg", "jpeg", "webp", "pdf", "csv", "txt"],
        key="chat_upload",
        label_visibility="collapsed"
    )

    prompt = st.chat_input("Message Zuko...")

    if prompt:
        if not can_chat():
            st.warning(
                "You've reached your daily message limit. "
                "You can upgrade your plan to get more messages."
            )
            return

        file_parts = None

        if uploaded:
            try:
                file_parts = process_upload(uploaded)
            except Exception as exc:
                st.error(str(exc))
                return

        with st.spinner("Zuko is thinking..."):
            try:
                answer = ask_zuko(prompt, file_parts)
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

    total = sum(
        float(item.get("amount", 0))
        for item in transactions
    )

    income = sum(
        float(item.get("amount", 0))
        for item in transactions
        if item.get("kind") == "Income"
    )

    expenses = sum(
        float(item.get("amount", 0))
        for item in transactions
        if item.get("kind") == "Expense"
    )

    a, b, c = st.columns(3)

    a.metric("Income", f"£{income:.2f}")
    b.metric("Expenses", f"£{expenses:.2f}")
    c.metric("Difference", f"£{income - expenses:.2f}")

    st.divider()
    st.subheader("Add transaction")

    with st.form("transaction_form"):
        description = st.text_input("Description")
        amount = st.number_input(
            "Amount (£)",
            min_value=0.01,
            step=1.0
        )
        kind = st.selectbox("Type", ["Expense", "Income"])
        category = st.selectbox(
            "Category",
            [
                "Food",
                "Transport",
                "Shopping",
                "Entertainment",
                "Bills",
                "Education",
                "Other"
            ]
        )

        submitted = st.form_submit_button(
            "Add transaction",
            use_container_width=True
        )

        if submitted:
            if description.strip():
                D["transactions"].append({
                    "id": str(uuid.uuid4()),
                    "description": description.strip(),
                    "amount": float(amount),
                    "kind": kind,
                    "category": category,
                    "date": today()
                })
                save_data()
                st.success("Transaction added.")
                st.rerun()
            else:
                st.warning("Enter a description.")

    st.divider()
    st.subheader("Recent transactions")

    if transactions:
        for item in reversed(transactions[-20:]):
            symbol = "+" if item["kind"] == "Income" else "−"

            st.markdown(
                f"""
                <div class="zuko-card">
                    <b>{item['description']}</b>
                    <span style="float:right">{symbol}£{item['amount']:.2f}</span>
                    <div class="muted">
                        {item['category']} · {item['date']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "description",
                "amount",
                "kind",
                "category",
                "date"
            ]
        )
        writer.writeheader()

        for item in transactions:
            writer.writerow({
                key: item.get(key, "")
                for key in writer.fieldnames
            })

        st.download_button(
            "Download transactions as CSV",
            output.getvalue(),
            file_name="zuko_transactions.csv",
            mime="text/csv"
        )
    else:
        st.info("Your transactions will appear here.")


# ============================================================
# PLANNER PAGE
# ============================================================

def planner_page():
    st.title("Your planner")
    st.caption("Organise your day and keep track of tasks.")

    with st.form("task_form"):
        task = st.text_input("What do you need to do?")
        due = st.date_input("Date")
        priority = st.selectbox(
            "Priority",
            ["Normal", "Important", "High"]
        )

        submitted = st.form_submit_button(
            "Add task",
            use_container_width=True
        )

        if submitted:
            if task.strip():
                D["tasks"].append({
                    "id": str(uuid.uuid4()),
                    "task": task.strip(),
                    "date": due.isoformat(),
                    "priority": priority,
                    "done": False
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
                f"{item['task']}  ·  {item['date']}  ·  {item['priority']}",
                value=item["done"],
                key="task_" + item["id"]
            )

        if checked != item["done"]:
            item["done"] = checked
            save_data()
            st.rerun()

        with right:
            if st.button("✕", key="delete_" + item["id"]):
                D["tasks"] = [
                    task for task in D["tasks"]
                    if task["id"] != item["id"]
                ]
                save_data()
                st.rerun()


# ============================================================
# MEMORY PAGE
# ============================================================

def memory_page():
    st.title("Zuko's memory")
    st.caption(
        "Save information you'd like Zuko to use in future conversations."
    )

    memory = st.text_area(
        "Your saved information",
        value=D.get("memory", ""),
        height=250,
        placeholder="For example: I prefer short explanations..."
    )

    if st.button("Save memory", type="primary"):
        D["memory"] = memory
        save_data()
        st.success("Your memory has been saved.")


# ============================================================
# SUBSCRIPTIONS PAGE
# ============================================================

def subscriptions_page():
    st.title("Choose your Zuko plan")
    st.caption("Get more from your personal AI assistant.")

    plans = [
        {
            "name": "Free",
            "price": "£0",
            "description": "A simple way to get started.",
            "features": [
                "15 AI messages per day",
                "Core AI chat",
                "Basic personal memory"
            ]
        },
        {
            "name": "Zuko Go",
            "price": "£5",
            "description": "For everyday use.",
            "features": [
                "100 AI messages per day",
                "File uploads",
                "Spending tracker",
                "Daily planner"
            ]
        },
        {
            "name": "Zuko Plus",
            "price": "£15",
            "description": "For people who use Zuko often.",
            "features": [
                "Unlimited AI messages",
                "File analysis",
                "Personal memory",
                "Everyday organisation"
            ]
        },
        {
            "name": "Zuko Pro",
            "price": "£49",
            "description": "For power users.",
            "features": [
                "Everything in Plus",
                "Advanced AI tools",
                "More personalisation",
                "Priority features"
            ]
        }
    ]

    columns = st.columns(4)

    for column, plan in zip(columns, plans):
        with column:
            featured = plan["name"] == "Zuko Plus"

            css_class = "price-card featured" if featured else "price-card"

            features = "".join(
                f"<li>{feature}</li>"
                for feature in plan["features"]
            )

            st.markdown(
                f"""
                <div class="{css_class}">
                    <h3>{plan['name']}</h3>
                    <p class="muted">{plan['description']}</p>
                    <div class="price">{plan['price']}<small>/month</small></div>
                    <hr>
                    <ul>{features}</ul>
                </div>
                """,
                unsafe_allow_html=True
            )

            if D["plan"] == plan["name"]:
                st.button(
                    "Current plan",
                    key="plan_current_" + plan["name"],
                    disabled=True,
                    use_container_width=True
                )
            else:
                st.button(
                    "Choose plan",
                    key="plan_" + plan["name"],
                    use_container_width=True,
                    disabled=True
                )

    st.info(
        "Subscription checkout is not connected yet. "
        "Plan selection is currently a design preview."
    )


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

    currency = st.selectbox(
        "Currency",
        ["GBP", "USD", "EUR"],
        index=["GBP", "USD", "EUR"].index(
            D["settings"].get("currency", "GBP")
        )
    )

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
# LOGIN PAGE
# ============================================================

def login_page():
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] {
            display: none;
        }

        .login-brand {
            text-align: center;
            margin-top: 8vh;
        }

        .login-brand img {
            width: 115px;
            height: 115px;
            object-fit: contain;
            border-radius: 25px;
        }

        .login-brand h1 {
            font-size: 3.5rem;
            margin-top: 12px;
        }

        .login-brand p {
            color: #91aaa3;
        }

        .login-box {
            background: #142b27;
            border: 1px solid #28544c;
            border-radius: 20px;
            padding: 28px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    left, right = st.columns([1, 1.15], gap="large")

    with left:
        st.markdown(
            f"""
            <div class="login-brand">
                {LOGO_HTML}
                <h1>Zuko</h1>
                <p>Your personal AI assistant.</p>
                <p>Chat. Organise. Improve.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with right:
        st.markdown("## Welcome to Zuko")
        st.caption("Sign in to continue.")

        st.session_state.login_mode = st.radio(
            "Choose an option",
            ["Sign In", "Sign Up"],
            horizontal=True,
            label_visibility="collapsed"
        )

        st.markdown('<div class="login-box">', unsafe_allow_html=True)

        st.info(
            "Account sign-in is provided through Google authentication "
            "when configured by the app owner."
        )

        try:
            if setting("GOOGLE_OIDC_ENABLED", "false").lower() == "true":
                if st.button(
                    "Continue with Google",
                    type="primary",
                    use_container_width=True
                ):
                    st.login("google")
            else:
                st.caption(
                    "Google sign-in has not been configured yet."
                )
        except Exception:
            st.warning("Authentication configuration is required.")

        if st.button("Continue as guest", use_container_width=True):
            st.session_state.page = "Chat"
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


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

elif page == "Login":
    login_page()

else:
    st.session_state.page = "Chat"
    st.rerun()
