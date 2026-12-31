import os

import streamlit as st

from agent import run_agent

BRAND = "ShopEasy Support"
BOT_NAME = "Aria"
BOT_AVATAR = "🛍️"
USER_AVATAR = "🧑"

st.set_page_config(page_title=BRAND, page_icon=BOT_AVATAR, layout="centered")

# ---------- Custom styling (change the hex colours to re-theme) ----------
st.markdown(
    """
<style>
#MainMenu, footer, .stDeployButton {visibility: hidden;}
.block-container {padding-top: 2rem; max-width: 760px;}
.banner {
    background: linear-gradient(135deg, #0F766E 0%, #14B8A6 100%);
    padding: 22px 26px; border-radius: 16px; color: white; margin-bottom: 18px;
}
.banner h1 {margin: 0; font-size: 1.7rem; color: white; padding: 0;}
.banner p {margin: 4px 0 0; opacity: .92; font-size: .95rem;}
[data-testid="stChatMessage"] {
    background: white; border: 1px solid #E3EAF2; border-radius: 14px;
    padding: 12px 16px; margin-bottom: 10px;
}
div.stButton > button {
    border-radius: 999px; border: 1px solid #0F766E; color: #0F766E; background: white;
}
div.stButton > button:hover {background: #0F766E; color: white; border-color: #0F766E;}
</style>
<div class="banner">
  <h1>🛍️ ShopEasy Support</h1>
  <p>Order tracking · Returns & refunds · Shipping help — available 24/7</p>
</div>
""",
    unsafe_allow_html=True,
)

# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    user_key = st.text_input("Groq API Key (optional)", type="password")
    api_key = user_key or os.getenv("GROQ_API_KEY", "")
    model_name = st.text_input("Groq model", value="openai/gpt-oss-120b")
    show_tools = st.checkbox("Show tool calls", value=True)
    if st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.session_state.tools_log = {}
    st.divider()
    st.caption("Sample order IDs: ORD1001 – ORD1006")

if "messages" not in st.session_state:
    st.session_state.messages = []  # list of (role, text)
if "tools_log" not in st.session_state:
    st.session_state.tools_log = {}  # message index -> tools used


def set_pending(text):
    st.session_state.pending = text


# ---------- Welcome message + quick questions ----------
if not st.session_state.messages:
    with st.chat_message("assistant", avatar=BOT_AVATAR):
        st.markdown(
            f"Hi! I'm **{BOT_NAME}**, your ShopEasy assistant. "
            "I can track orders, explain our policies and connect you to a human agent. "
            "How can I help?"
        )
    c1, c2, c3 = st.columns(3)
    c1.button("📦 Track order ORD1001", on_click=set_pending, args=("Where is my order ORD1001?",))
    c2.button("↩️ Return policy", on_click=set_pending, args=("What is your return policy?",))
    c3.button("🚚 Shipping time", on_click=set_pending, args=("How long does shipping take?",))

# ---------- Chat history ----------
for i, (role, text) in enumerate(st.session_state.messages):
    with st.chat_message(role, avatar=BOT_AVATAR if role == "assistant" else USER_AVATAR):
        st.markdown(text)
        if show_tools and role == "assistant" and st.session_state.tools_log.get(i):
            with st.expander("🔧 Tools called"):
                for name, args in st.session_state.tools_log[i]:
                    st.code(f"{name}({args})")

# ---------- Input ----------
question = st.chat_input("Type your message here...") or st.session_state.pop("pending", None)
if question:
    if not api_key:
        st.warning("Enter your Groq API key in the sidebar (left).")
    else:
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(question)
        with st.chat_message("assistant", avatar=BOT_AVATAR):
            with st.spinner(f"{BOT_NAME} is typing..."):
                try:
                    answer, used = run_agent(st.session_state.messages, question, api_key, model_name)
                except Exception as e:
                    answer, used = f"Sorry, something went wrong: {e}", []
            st.markdown(answer)
            if show_tools and used:
                with st.expander("🔧 Tools called"):
                    for name, args in used:
                        st.code(f"{name}({args})")
        st.session_state.messages.append(("user", question))
        st.session_state.messages.append(("assistant", answer))
        st.session_state.tools_log[len(st.session_state.messages) - 1] = used
