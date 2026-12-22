import base64, hashlib, hmac, io, json, os, re, uuid
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image, ImageChops, ImageDraw

LOGO = "logo.png"
DATA = Path("user_data")
DATA.mkdir(exist_ok=True)
FILE_TYPES = ["png", "jpg", "jpeg", "webp", "pdf", "csv", "txt"]
# name: (price, daily credits or None for unlimited, description, badge)
PLANS = {
    "Free": ("£0", 15, "Chat, web search, file reading, voice and plugins", None),
    "Zuko Go": ("£5", 100, "Everything in Free, with more room every day", None),
    "Zuko Plus": ("£15", None, "Unlimited daily credits for everyday power users", "Popular"),
    "Zuko Pro": ("£49", None, "Unlimited, built for heavy professional use", None),
}

@st.cache_data
def load_logo():
    """Trim any white border from the logo and round its corners."""
    if not os.path.exists(LOGO):
        return None
    img = Image.open(LOGO).convert("RGBA")
    flat = Image.new("RGBA", img.size, "white")
    flat.alpha_composite(img)
    white = Image.new("RGB", img.size, "white")
    diff = ImageChops.difference(flat.convert("RGB"), white).convert("L")
    img = img.crop(diff.point(lambda v: 255 if v > 24 else 0).getbbox())
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), img.width // 5, fill=255)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    img.thumbnail((256, 256))
    return img

logo = load_logo()
icon = logo or "🦦"
src = ""
if logo:
    buf = io.BytesIO()
    logo.save(buf, "PNG")
    src = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
st.set_page_config("Zuko", page_icon=icon, layout="wide", initial_sidebar_state="auto")

# ---------- Style ----------
drops = "".join(
    f'<i style="left:{(i*37)%100}%;width:{4+i%4*2}px;height:{6+i%4*3}px;'
    f'animation-duration:{14+i%7*3}s;animation-delay:-{i*2.3}s"></i>' for i in range(18))

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --bg: #08100f;
  --surface: rgba(17, 29, 27, 0.72);
  --surface-hover: rgba(24, 41, 38, 0.9);
  --border: rgba(95, 208, 192, 0.14);
  --border-strong: rgba(95, 208, 192, 0.38);
  --accent: #5fd0c0;
  --accent-glow: rgba(95, 208, 192, 0.22);
  --text: #e8f1ef;
  --muted: #8ea8a4;
}

/* Base typography (avoid bare spans so Material icons stay intact) */
html, body, .stApp, p, li, h1, h2, h3, label, input, textarea, button {
  font-family: 'Inter', sans-serif !important;
}

/* App background with subtle ambient teal glow */
.stApp {
  background:
    radial-gradient(ellipse 65% 45% at 50% 0%, rgba(95, 208, 192, 0.10), transparent 70%),
    radial-gradient(circle at 85% 85%, rgba(45, 130, 120, 0.08), transparent 45%),
    var(--bg);
  color: var(--text);
}
[data-testid="stBottom"] > div {
  background: linear-gradient(to top, #08100f 65%, transparent) !important;
  padding-top: 1rem;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 960px; position: relative; z-index: 1; padding-bottom: 7.5rem; }

/* Kill Streamlit's default red accents everywhere */
[data-testid="stBaseButton-primary"],
button[kind="primary"],
[data-testid="stFormSubmitButton"] button {
  background: linear-gradient(135deg, #3fb8a8, #7ef0df) !important;
  border: 0 !important;
  color: #051311 !important;
  font-weight: 600 !important;
}
[data-testid="stBaseButton-primary"] p,
button[kind="primary"] p,
[data-testid="stFormSubmitButton"] button p {
  color: #051311 !important;
}
[data-baseweb="radio"] [aria-checked="true"] > div:first-child {
  border-color: var(--accent) !important;
  background-color: var(--accent) !important;
}
input:focus, textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 1px var(--accent) !important;
}

/* Custom thin scrollbars */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(95, 208, 192, 0.22); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: rgba(95, 208, 192, 0.4); }

/* Floating ambient droplets */
.drops { position: fixed; inset: 0; overflow: hidden; pointer-events: none; z-index: 0; }
.drops i {
  position: absolute; bottom: -20px;
  border-radius: 50% 50% 50% 50% / 62% 62% 40% 40%;
  background: radial-gradient(circle at 30% 30%, #9ff2e6, #49b3a5);
  opacity: .14; animation: rise linear infinite;
}
@keyframes rise {
  0% { transform: translateY(0) scale(0.9); opacity: 0; }
  15% { opacity: .16; }
  85% { opacity: .12; }
  100% { transform: translateY(-110vh) scale(1.1); opacity: 0; }
}
@media (prefers-reduced-motion: reduce) { .drops { display: none; } }

/* Sidebar */
[data-testid="stSidebar"] {
  background: rgba(6, 12, 11, 0.92);
  border-right: 1px solid var(--border);
  backdrop-filter: blur(12px);
}
[data-testid="stSidebar"] .stButton button {
  justify-content: flex-start; border: 1px solid transparent;
  background: transparent; color: var(--text); border-radius: 10px;
  transition: all 0.18s ease;
}
[data-testid="stSidebar"] .stButton button > div { justify-content: flex-start; }
[data-testid="stSidebar"] .st
