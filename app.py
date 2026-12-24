
import base64
import csv
import hashlib
import io
import json
import os
import uuid
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image, ImageChops, ImageDraw

try:
    from supabase import create_client
except ImportError:
    create_client = None

try:
    import pypdf
except ImportError:
    pypdf = None


# ============================================================
# ZUKO - PERSONAL AI ASSISTANT
# Original otter branding and teal identity preserved.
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

MODEL = "gemini-2.5-flash"

FREE_LIMIT = 15
MAX_UPLOAD_MB = 10

PLANS = {
    "Free": ("£0", 15),
    "Zuko Go": ("£5", 100),
    "Zuko Plus": ("£15", None),
    "Zuko Pro": ("£49", None),
}

# ============================================================
# BRANDING
# ============================================================

@st.cache_data
def load_logo():
    if not LOGO.exists():
        return None

    img = Image.open(LOGO).convert("RGBA")

    flat = Image.new("RGBA", img.size, "white")
    flat.alpha_composite(img)

    rgb = flat.convert("RGB")
    white = Image.new("RGB", img.size, "white")

    diff = ImageChops.difference(rgb, white).convert("L")
    bbox = diff.point(
        lambda v: 255 if v > 55 else 0
    ).getbbox()

    if bbox:
        x0, y0, x1, y1 = bbox
        img = img.crop((x0, y0, x1, y1))

    side = min(img.width, img.height)
    left = (img.width - side) // 2
    top = (img.height - side) // 2

    img = img.crop(
        (left, top, left + side, top + side)
    )

    mask = Image.new("L", img.size, 0)

    ImageDraw.Draw(mask).rounded_rectangle(
        (1, 1, img.width - 2, img.height - 2),
        radius=int(img.width * 0.26),
        fill=255
    )

    img.putalpha(
        ImageChops.multiply(
            img.getchannel("A"), mask
        )
    )

    img.thumbnail((256, 256))
    return img


logo = load_logo()

logo_html = ""

if logo:
    buffer = io.BytesIO()
    logo.save(buffer, format="PNG")

    encoded = base64.b64encode(
        buffer.getvalue()
    ).decode()

    logo_html = (
        f'<img src="data:image/png;base64,{encoded}" '
        'class="zuko-logo">'
    )


# ============================================================
# ORIGINAL TEAL DESIGN
# ============================================================

waves = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' "
    "viewBox='0 0 1200 160' preserveAspectRatio='none'%3E"
    "%3Cpath fill='%232dd4bf' fill-opacity='.07' "
    "d='M0 80Q150 30 300 80T600 80T900 80T1200 80V160H0Z'/%3E"
    "%3Cpath fill='%232dd4bf' fill-opacity='.05' "
    "d='M0 115Q150 70 300 115T600 115T900 115T1200 115V160H0Z'/%3E"
    "%3C/svg%3E"
)

st.markdown("""
<style>
@import url(
'https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500&family=Inter:wght@400;500;600&display=swap'
);

html, body, .stApp, p, li, input, textarea, button {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
        url("WAVES") 0 100% / 1200px 175px repeat-x fixed,
        url("WAVES") 400px 100% / 900px 120px repeat-x fixed,
        radial-gradient(ellipse at 50% 0, #14b8a62e, transparent 60%),
        #12201f;
    color: #eef3f1;
    animation: tide 28s linear infinite;
}

[data-testid="stSidebar"] {
    background:
        url("WAVES") 0 100% / 1200px 175px repeat-x fixed,
        url("WAVES") 400px 100% / 900px 120px repeat-x fixed,
        linear-gradient(180deg, #0b1615ee, #0e2421e6);
    border-right: 1px solid #2dd4bf1f;
}

@keyframes tide {
    to {
        background-position:
            1200px 100%, -500px 100%, 0 0;
    }
}

@media (prefers-reduced-motion: reduce) {
    .stApp {
        animation: none;
    }
}

.block-container {
    max-width: 950px;
    padding-bottom: 6rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.zuko-logo {
    width: 48px;
    height: 48px;
    object-fit: cover;
    border-radius: 14px;
    box-shadow: 0 5px 20px #0006,
                0 0 0 1px #2dd4bf44;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    font: 500 1.6rem 'Fraunces', serif;
    color: #eef3f1;
    padding: 12px 0;
}

.hero {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 15px;
    margin: 9vh 0 2rem;
}

.hero h1 {
    font: 500 clamp(2rem, 5vw, 3rem) 'Fraunces', serif;
    margin: 0;
}

.hero p {
    color: #8fb3ad;
    margin: 3px 0;
}

[data-baseweb="input"],
[data-baseweb="textarea"],
[data-baseweb="select"] {
    background: #142a28;
    border-color: #2dd4bf33;
    border-radius: 12px;
}

[data-testid="stChatInput"] > div {
    background: #17312e;
    border: 1px solid #2dd4bf55;
    border-radius: 25px;
}

[data-testid="stChatInput"] > div:focus-within {
    border-color: #5eead4;
    box-shadow: 0 0 0 2px #2dd4bf1f;
}

.stButton button,
.stFormSubmitButton button {
    border-radius: 12px;
    transition: .2s ease;
}

.stButton button:hover {
    border-color: #5eead4;
}

[data-testid="stSidebar"] .stButton button {
    background: transparent;
    border: 1px solid transparent;
    color: #dce8e5;
    text-align: left;
}

[data-testid="stSidebar"] .stButton button:hover {
    background: #17312e;
    border-color: #2dd4bf33;
}

[data-testid="stSidebar"] .stButton button[kind="primary"] {
    background: #1b3b37;
    border-color: #2dd4bf55;
}

.zuko-card {
    background: linear-gradient(180deg, #17312e, #102321);
    border: 1px solid #2dd4bf35;
    border-radius: 18px;
    padding: 18px;
    margin: 8px 0;
}

.zuko-card h3 {
    color: #5eead4;
    font-family: 'Fraunces', serif;
}

.metric {
    color: #5eead4;
    font-size: 1.7rem;
    font-weight: 600;
}

.muted {
    color: #8fb3ad;
    font-size: .85rem;
}

[data-testid="stChatMessage"] {
    background: transparent;
}

[data-testid="stChatMessage"]:has(
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="chatAvatarIcon-user"]
) {
    background: #17312e;
    border: 1px solid #2dd4bf33;
    border-radius: 20px;
    padding: 12px;
}

@media(max-width:640px) {
    .block-container {
        padding: 2.5rem .8rem 6rem;
    }

    .hero {
        margin: 5vh 0 1.5rem;
    }

    textarea, input {
        font-size: 16px !important;
    }
}
</style>
""".replace("WAVES", waves), unsafe_allow_html=True)


# ============================================================
# CONFIGURATION
# ============================================================

def setting(name, default=""):
    try:
        value = st.secrets.get(name, default)
        return str(value).strip()
    except Exception:
        return os.getenv(name, default).strip()


def london_now():
    return datetime.now(LONDON)


def today():
    return london_now().date().isoformat()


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
            "assistant_name": "Zuko",
            "currency": "GBP"
        }
    }


def user_path(email):
    digest = hashlib.sha256(
        email.lower().encode()
    ).hexdigest()

    return DATA_DIR / f"{digest}.json"


def get_supabase():
    if not create_client:
        return None

    url = setting("SUPABASE_URL")
    key = setting("SUPABASE_SERVICE_KEY")

    if not url or not key:
        return None

    try:
        return create_client(url, key)
    except Exception:
        return None


def load_data(email):
    sb = get_supabase()

    if sb:
        try:
            result = (
                sb.table("users")
                .select("data")
                .eq("email", email)
                .execute()
            )

            if result.data:
                return result.data[0]["data"]
        except Exception:
            pass

    path = user_path(email)

    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            pass

    return blank_data()


def save_data():
    if not st.session_state.user_email:
        return

    email = st.session_state.user_email
    data = st.session_state.data

    sb = get_supabase()

    if sb:
        try:
            sb.table("users").upsert({
                "email": email,
                "data": data,
                "updated_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }).execute()

            return
        except Exception as exc:
            st.error(
                "Cloud saving failed. Your changes "
                "may not be synced."
            )
            return

    # Local fallback: suitable for development only.
    path = user_path(email)
    temp = path.with_suffix(".tmp")

    temp.write_text(
        json.dumps(data, ensure_ascii=False)
    )

    os.replace(temp, path)


# ============================================================
# SESSION AND ACCOUNT
# ============================================================

defaults = {
    "user_email": None,
    "data": blank_data(),
    "current_thread": None,
    "page": "Chat",
    "guest_used": 0,
    "pending_file": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


if getattr(st.user, "is_logged_in", False):
    email = st.user.email

    if email:
        email = email.strip().lower()

        if st.session_state.user_email != email:
            st.session_state.user_email = email
            st.session_state.data = load_data(email)


D = st.session_state.data

if D.get("day") != today():
    D["day"] = today()
    D["used"] = 0
    save_data()

D.setdefault("threads", {})
D.setdefault("memory", "")
D.setdefault("transactions", [])
D.setdefault("tasks", [])
D.setdefault("settings", {})
D.setdefault("plan", "Free")
D.setdefault("used", 0)

if D["plan"] not in PLANS:
    D["plan"] = "Free"


def current_limit():
    if not st.session_state.user_email:
        return 3

    return PLANS[D["plan"]][1]


def can_chat():
    limit = current_limit()

    return limit is None or D["used"] < limit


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


def system_prompt():
    memory = D.get("memory", "")

    return f"""
You are Zuko, a capable personal AI assistant.

Your identity:
- Your name is Zuko.
- You are helpful, intelligent and practical.
- You communicate naturally and clearly.
- You help with everyday tasks, organisation,
  learning, planning and understanding money.
- You do not invent facts or claim actions
  you have not completed.

User's saved preferences and memory:
{memory[:8000]}

Important:
- Be honest about uncertainty.
- Explain complicated things simply.
- Do not pretend to access external accounts
  or complete actions without the necessary tools.
- Never claim to have changed a bank balance,
  sent a payment or created an external reminder.
"""


def ask_zuko(prompt, uploaded=None):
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
            "created": london_now().isoformat()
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

    if uploaded:
        parts.extend(uploaded)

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
        raise RuntimeError(
            "Zuko could not produce a response. Please try again."
        )

    thread["messages"].append({
        "role": "user",
        "content": prompt,
        "time": london_now().isoformat()
    })

    thread["messages"].append({
        "role": "model",
        "content": answer,
        "time": london_now().isoformat()
    })

    D["used"] += 1
    save_data()

    return answer


# ============================================================
# FILE PROCESSING
# ============================================================

def process_upload(upload):
    raw = upload.getvalue()

    if len(raw) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError("Files must be 10 MB or smaller.")

    name = upload.name.lower()
    mime = upload.type or ""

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
            raise ValueError(
                "Install pypdf to read PDF documents."
            )

        reader = pypdf.PdfReader(io.BytesIO(raw))

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages[:40]
        )

        if not text.strip():
            raise ValueError(
                "No readable text found in this PDF."
            )

        return [
            types.Part(
                text="Document contents:\n" + text[:50000]
            )
        ]

    if name.endswith(".csv"):
        text = raw.decode("utf-8-sig", errors="replace")
        return [
            types.Part(
                text="CSV file contents:\n" + text[:40000]
            )
        ]

    if name.endswith(".txt"):
        text = raw.decode("utf-8", errors="replace")
        return [
            types.Part(text=text[:40000])
        ]

    raise ValueError("Unsupported file format.")


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        f'<div class="brand">{logo_html}<span>Zuko</span></div>',
        unsafe_allow_html=True
    )

    st.caption("YOUR PERSONAL AI ASSISTANT")

    if st.button(
        "＋  New chat",
        key="new_chat",
        use_container_width=True
    ):
        tid = str(uuid.uuid4())

        D["threads"][tid] = {
            "title": "New conversation",
            "messages": [],
            "created": london_now().isoformat()
        }

        st.session_state.current_thread = tid
        st.session_state.page = "Chat"
        st.rerun()

    st.divider()

    pages = [
        ("Chat", "💬"),
        ("Dashboard", "🏡"),
        ("Spending", "💳"),
        ("Planner", "📅"),
        ("Memory", "🧠"),
        ("Settings", "⚙️")
    ]

    for page, icon in pages:
        if st.button(
            f"{icon}  {page}",
            key=f"nav_{page}",
            use_container_width=True,
            type=(
                "primary"
                if st.session_state.page == page
                else "secondary"
            )
        ):
            st.session_state.page = page
            st.rerun()

    st.divider()

    st.markdown("**RECENT CHATS**")

    search = st.text_input(
        "Search conversations",
        placeholder="Search chats...",
        label_visibility="collapsed"
    )

    threads = sorted(
        D["threads"].items(),
        key=lambda item: item[1].get("created", ""),
        reverse=True
    )

    for tid, thread in threads[:30]:
        title = thread.get("title", "Conversation")

        if search.lower() not in title.lower():
            continue

        if st.button(
            title[:35],
            key=f"thread_{tid}",
            use_container_width=True
        ):
            st.session_state.current_thread = tid
            st.session_state.page = "Chat"
            st.rerun()

    st.divider()

    st.markdown("**YOUR PLAN**")

    limit = current_limit()

    if limit is None:
        usage = "Unlimited"
    else:
        usage = f"{D['used']} / {limit}"

    st.markdown(
        f"""
        <div class="zuko-card">
            <b>{D['plan']}</b>
            <div class="metric">{usage}</div>
            <div class="muted">Daily AI messages used</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.session_state.user_email:
        st.caption(st.session_state.user_email)

        if st.button("Sign out", use_container_width=True):
            st.logout()
    else:
        st.caption("Guest mode · Your data is temporary")

        st.info(
            "Sign-in can be enabled through Streamlit "
            "authentication configuration."
        )


# ============================================================
# CHAT PAGE
# ============================================================

def chat_page():

    tid = st.session_state.current_thread

    if not tid or tid not in D["threads"]:
        st.markdown(
            f"""
            <div class="hero">
                {logo_html}
                <div>
                    <h1>Hey, I'm Zuko.</h1>
                    <p>Your AI. Your money. Your everyday life.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(
            "### What can I help you with today?"
        )

        cols = st.columns(2)

        starters = [
            "Help me organise my day",
            "Analyse my spending",
            "Explain something complicated",
            "Help me plan my week"
        ]

        for i, starter in enumerate(starters):
            if cols[i % 2].button(
                starter,
                use_container_width=True
            ):
                st.session_state.quick_prompt = starter
                st.rerun()

    else:
        thread = D["threads"][tid]

        st.markdown(
            f"### {thread.get('title', 'Conversation')}"
        )

        for message in thread["messages"]:
            role = (
                "user"
                if message["role"] == "user"
                else "assistant"
            )

            with st.chat_message(role):
                st.markdown(message["content"])

    uploaded = st.file_uploader(
        "Attach a file",
        type=["png", "jpg", "jpeg", "webp", "pdf", "csv", "txt"],
        key="chat_upload"
    )

    prompt = st.chat_input(
        "Message Zuko..."
    )

    quick = st.session_state.pop(
        "quick_prompt", None
    )

    if prompt or quick:

        prompt = prompt or quick

        if not can_chat():
            st.warning(
                "You've reached your current daily message limit."
            )
            return

        file_parts = None

        if uploaded:
            try:
                file_parts = process_upload(uploaded)
            except Exception as exc:
                st.error(str(exc))
                return

        if not st.session_state.current_thread:
            tid = str(uuid.uuid4())

            D["threads"][tid] = {
                "title": prompt[:45],
                "messages": [],
                "created": london_now().isoformat()
            }

            st.session_state.current_thread = tid

        with st.chat_message("user"):
            st.markdown(prompt)

            if uploaded:
                st.caption(f"Attached: {uploaded.name}")

        with st.chat_message("assistant"):
            with st.spinner("Zuko is thinking..."):
                try:
                    answer = ask_zuko(
                        prompt,
                        file_parts
                    )
                    st.markdown(answer)

                except Exception as exc:
                    st.error(
                        f"Zuko couldn't respond: {exc}"
                    )

        st.rerun()


# ============================================================
# DASHBOARD
# ============================================================

def dashboard_page():

    st.title("Your dashboard")
    st.caption("A little overview of your day.")

    total = sum(
        float(t["amount"])
        for t in D["transactions"]
        if t["type"] == "Expense"
        and t["date"] == today()
    )

    completed = sum(
        1 for task in D["tasks"]
        if task["done"]
    )

    pending = sum(
        1 for task in D["tasks"]
        if not task["done"]
    )

    a, b, c = st.columns(3)

    a.metric("Today's spending", f"£{total:.2f}")
    b.metric("Completed tasks", completed)
    c.metric("Pending tasks", pending)

    st.markdown("### Your upcoming tasks")

    upcoming = [
        task for task in D["tasks"]
        if not task["done"]
    ]

    if not upcoming:
        st.info("Nothing pending. Add something in your planner.")
    else:
        for task in upcoming[:5]:
            st.markdown(
                f"""
                <div class="zuko-card">
                    <b>{task['title']}</b>
                    <div class="muted">{task['date']}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("### Recent activity")

    for item in D["transactions"][-5:][::-1]:
        st.write(
            f"{item['date']} · {item['category']} · "
            f"£{item['amount']:.2f}"
        )


# ============================================================
# SPENDING MANAGER
# ============================================================

def spending_page():

    st.title("Spending manager")
    st.caption("Understand where your money goes.")

    with st.form("add_transaction"):

        st.subheader("Add a transaction")

        kind = st.selectbox(
            "Transaction type",
            ["Expense", "Income"]
        )

        amount = st.number_input(
            "Amount (£)",
            min_value=0.01,
            max_value=1000000.0,
            value=10.0,
            step=1.0
        )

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

        description = st.text_input(
            "Description (optional)"
        )

        submitted = st.form_submit_button(
            "Save transaction",
            use_container_width=True
        )

        if submitted:
            D["transactions"].append({
                "id": str(uuid.uuid4()),
                "type": kind,
                "amount": round(amount, 2),
                "category": category,
                "description": description,
                "date": today()
            })

            save_data()
            st.success("Transaction saved.")
            st.rerun()

    st.divider()

    expenses = [
        item for item in D["transactions"]
        if item["type"] == "Expense"
    ]

    income = [
        item for item in D["transactions"]
        if item["type"] == "Income"
    ]

    total_expenses = sum(
        item["amount"] for item in expenses
    )

    total_income = sum(
        item["amount"] for item in income
    )

    a, b, c = st.columns(3)

    a.metric("Total expenses", f"£{total_expenses:.2f}")
    b.metric("Total income", f"£{total_income:.2f}")
    c.metric(
        "Difference",
        f"£{total_income - total_expenses:.2f}"
    )

    st.subheader("Your transactions")

    if expenses or income:
        for item in D["transactions"][::-1]:
            sign = (
                "+"
                if item["type"] == "Income"
                else "-"
            )

            st.write(
                f"{item['date']} | {item['category']} | "
                f"{sign}£{item['amount']:.2f}"
            )

            if item.get("description"):
                st.caption(item["description"])

    else:
        st.info("Your transactions will appear here.")

    if D["transactions"]:
        csv_buffer = io.StringIO()

        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=[
                "date", "type", "amount",
                "category", "description"
            ]
        )

        writer.writeheader()

        for item in D["transactions"]:
            writer.writerow(item)

        st.download_button(
            "Download transactions CSV",
            data=csv_buffer.getvalue(),
            file_name="zuko_transactions.csv",
            mime="text/csv"
        )


# ============================================================
# DAILY PLANNER
# ============================================================

def planner_page():

    st.title("Daily planner")
    st.caption("Keep your day organised.")

    with st.form("new_task"):

        title = st.text_input(
            "What do you need to do?",
            placeholder="Finish homework..."
        )

        due = st.date_input(
            "Due date",
            value=london_now().date()
        )

        submitted = st.form_submit_button(
            "Add task",
            use_container_width=True
        )

        if submitted:

            if not title.strip():
                st.warning("Enter a task first.")
            else:
                D["tasks"].append({
                    "id": str(uuid.uuid4()),
                    "title": title.strip(),
                    "date": due.isoformat(),
                    "done": False
                })

                save_data()
                st.success("Task added.")
                st.rerun()

    st.divider()

    st.subheader("Your tasks")

    if not D["tasks"]:
        st.info("You haven't added any tasks yet.")
        return

    for task in D["tasks"]:

        col1, col2 = st.columns([5, 1])

        with col1:
            checked = st.checkbox(
                f"{task['title']} · {task['date']}",
                value=task["done"],
                key=f"task_{task['id']}"
            )

            if checked != task["done"]:
                task["done"] = checked
                save_data()
                st.rerun()

        with col2:
            if st.button(
                "🗑️",
                key=f"delete_task_{task['id']}"
            ):
                D["tasks"].remove(task)
                save_data()
                st.rerun()


# ============================================================
# PERSONAL MEMORY
# ============================================================

def memory_page():

    st.title("Zuko memory")

    st.caption(
        "Manage the information Zuko can use "
        "to personalise your conversations."
    )

    memory = st.text_area(
        "Your saved memory",
        value=D.get("memory", ""),
        height=250,
        max_chars=8000,
        help="Only add information you are comfortable storing."
    )

    if st.button(
        "Save memory",
        use_container_width=True
    ):
        D["memory"] = memory.strip()
        save_data()
        st.success("Memory updated.")

    st.info(
        "Memory is included in future AI prompts. "
        "It is not a complete automatic learning system."
    )


# ============================================================
# SETTINGS
# ============================================================

def settings_page():

    st.title("Settings")

    st.subheader("Your account")

    if st.session_state.user_email:
        st.write(st.session_state.user_email)
    else:
        st.info("You are currently using guest mode.")

    st.subheader("Your subscription")

    st.write(f"Current plan: **{D['plan']}**")

    for name, details in PLANS.items():
        price, credits = details

        st.markdown(
            f"""
            <div class="zuko-card">
                <b>{name}</b>
                <div class="metric">{price}</div>
                <div class="muted">
                    {"Unlimited daily messages"
                     if credits is None
                     else str(credits) + " daily messages"}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.caption(
        "Paid plan checkout is not enabled in this "
        "replacement version."
    )

    st.divider()

    st.subheader("Data")

    if st.button(
        "Delete all conversations",
        use_container_width=True
    ):
        D["threads"] = {}
        st.session_state.current_thread = None
        save_data()
        st.success("Conversations deleted.")
        st.rerun()

    st.warning(
        "Deleting your account and all cloud data "
        "requires a separate verified account-deletion workflow."
    )


# ============================================================
# MAIN ROUTER
# ============================================================

page = st.session_state.page

if page == "Chat":
    chat_page()

elif page == "Dashboard":
    dashboard_page()

elif page == "Spending":
    spending_page()

elif page == "Planner":
    planner_page()

elif page == "Memory":
    memory_page()

elif page == "Settings":
    settings_page()

# ============================================================
# END OF ZUKO
# ============================================================
