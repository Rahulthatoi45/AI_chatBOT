import streamlit as st
import requests
import time
import json
from datetime import datetime

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SpiderAI chat Bot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

WEBHOOK_URL = "https://rahul-45.app.n8n.cloud/webhook/d7e596f3-feef-4110-beec-947d67e9b9fd"

QUICK_PROMPTS = [
    "👋 Say hello",
    "📋 Summarize something",
    "💡 Give me an idea",
    "🔍 Help me search",
    "📝 Write a draft",
    "🛠️ Troubleshoot an issue",
]

# ── Session state defaults ────────────────────────────────────────────────────
for key, val in {
    "messages": [],
    "dark_mode": True,
    "total_tokens": 0,
    "bot_name": "SpiderAI",
    "typing_speed": 0.01,
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Theme CSS ─────────────────────────────────────────────────────────────────
dark_css = """
<style>
body, .stApp { background: #0f1117; color: #e0e0e0; }
.chat-box { background: #1a1d27; border-radius: 16px; padding: 1rem; margin-bottom: 0.5rem; }
.user-bubble { background: linear-gradient(135deg,#6c63ff,#48cfad); color:#fff; border-radius:18px 18px 4px 18px; padding:10px 16px; display:inline-block; max-width:75%; }
.bot-bubble  { background: #2a2d3e; color:#e0e0e0; border-radius:18px 18px 18px 4px; padding:10px 16px; display:inline-block; max-width:75%; }
.timestamp   { font-size:0.7rem; color:#888; margin-top:2px; }
.quick-btn   { background:#1e2130; border:1px solid #6c63ff; border-radius:20px; padding:6px 14px; color:#a89fff; cursor:pointer; font-size:0.82rem; }
.stat-card   { background:#1a1d27; border-radius:12px; padding:12px; text-align:center; border:1px solid #2a2d3e; }
</style>
"""
light_css = """
<style>
body, .stApp { background: #f5f7fa; color: #1a1a2e; }
.chat-box { background: #ffffff; border-radius: 16px; padding: 1rem; margin-bottom: 0.5rem; box-shadow:0 2px 8px rgba(0,0,0,0.08); }
.user-bubble { background: linear-gradient(135deg,#6c63ff,#48cfad); color:#fff; border-radius:18px 18px 4px 18px; padding:10px 16px; display:inline-block; max-width:75%; }
.bot-bubble  { background: #eef0f8; color:#1a1a2e; border-radius:18px 18px 18px 4px; padding:10px 16px; display:inline-block; max-width:75%; }
.timestamp   { font-size:0.7rem; color:#aaa; margin-top:2px; }
.quick-btn   { background:#fff; border:1px solid #6c63ff; border-radius:20px; padding:6px 14px; color:#6c63ff; cursor:pointer; font-size:0.82rem; }
.stat-card   { background:#fff; border-radius:12px; padding:12px; text-align:center; border:1px solid #e0e0e0; }
</style>
"""
st.markdown(dark_css if st.session_state.dark_mode else light_css, unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    st.divider()

    st.session_state.bot_name = st.text_input("🤖 Bot Name", value=st.session_state.bot_name)

    st.session_state.dark_mode = st.toggle("🌙 Dark Mode", value=st.session_state.dark_mode)

    st.session_state.typing_speed = st.slider(
        "⚡ Typing Speed", min_value=0.0, max_value=0.05,
        value=st.session_state.typing_speed, step=0.005,
        help="Delay per character in streaming effect"
    )

    st.divider()
    st.markdown("### 📊 Stats")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f'<div class="stat-card"><b>{len(st.session_state.messages)}</b><br><small>Messages</small></div>', unsafe_allow_html=True)
    with col2:
        turns = len([m for m in st.session_state.messages if m["role"] == "user"])
        st.markdown(f'<div class="stat-card"><b>{turns}</b><br><small>Turns</small></div>', unsafe_allow_html=True)

    st.divider()

    # Export chat
    if st.session_state.messages:
        chat_export = json.dumps(st.session_state.messages, indent=2)
        st.download_button(
            "💾 Export Chat", data=chat_export,
            file_name=f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json", use_container_width=True
        )

    if st.button("🗑️ Clear Chat", use_container_width=True, type="secondary"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.markdown("### 🔗 Webhook")
    webhook_display = WEBHOOK_URL[:40] + "..."
    st.code(webhook_display, language=None)
    status_color = "🟢" if True else "🔴"
    st.caption(f"{status_color} Connected to n8n")

# ── Header ────────────────────────────────────────────────────────────────────
col_title, col_status = st.columns([4, 1])
with col_title:
    st.markdown(f"# 🤖 {st.session_state.bot_name}")
    st.caption("Powered by n8n workflows via webhook")
with col_status:
    st.markdown("<br>", unsafe_allow_html=True)
    st.success("● Online", icon=None)

st.divider()

# ── Quick Prompts ─────────────────────────────────────────────────────────────
st.markdown("**⚡ Quick Prompts**")
cols = st.columns(len(QUICK_PROMPTS))
quick_selected = None
for i, qp in enumerate(QUICK_PROMPTS):
    with cols[i]:
        if st.button(qp, key=f"qp_{i}", use_container_width=True):
            quick_selected = qp.split(" ", 1)[1]  # strip emoji

st.divider()

# ── Chat history ──────────────────────────────────────────────────────────────
chat_container = st.container()
with chat_container:
    if not st.session_state.messages:
        st.markdown(
            "<div style='text-align:center;padding:3rem;opacity:0.4;'>"
            "<h2>👋 Start a conversation!</h2>"
            "<p>Type a message below or pick a quick prompt above.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    for msg in st.session_state.messages:
        ts = msg.get("time", "")
        if msg["role"] == "user":
            st.markdown(
                f'<div style="text-align:right;margin:8px 0;">'
                f'<span class="user-bubble">🧑 {msg["content"]}</span>'
                f'<div class="timestamp">{ts}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div style="text-align:left;margin:8px 0;">'
                f'<span class="bot-bubble">🤖 {msg["content"]}</span>'
                f'<div class="timestamp">{ts}</div></div>',
                unsafe_allow_html=True,
            )

# ── Input & send ──────────────────────────────────────────────────────────────
prompt = st.chat_input(f"Message {st.session_state.bot_name}...") or quick_selected

if prompt:
    now = datetime.now().strftime("%H:%M")
    st.session_state.messages.append({"role": "user", "content": prompt, "time": now})

    # Typing indicator
    with st.spinner(f"🤖 {st.session_state.bot_name} is thinking..."):
        try:
            response = requests.post(WEBHOOK_URL, json={"message": prompt}, timeout=30)
            reply = response.json()[0]["output"]
        except requests.exceptions.Timeout:
            reply = "⏱️ Request timed out. Please try again."
        except Exception as e:
            reply = f"❌ Error: {e}"

    # Streaming effect
    reply_placeholder = st.empty()
    streamed = ""
    for char in reply:
        streamed += char
        reply_placeholder.markdown(
            f'<div style="text-align:left;margin:8px 0;">'
            f'<span class="bot-bubble">🤖 {streamed}▌</span></div>',
            unsafe_allow_html=True,
        )
        time.sleep(st.session_state.typing_speed)
    reply_placeholder.empty()

    st.session_state.messages.append({"role": "assistant", "content": reply, "time": now})
    st.rerun()
