"""
Facebook Marketplace Sales Agent — Streamlit chat UI.
Simulates a seller assistant: answers questions, negotiation, pickup times, conversation state.
"""

import sys
from pathlib import Path

# Ensure project root is on path (works when run from app/ or project root)
_project_root = Path(__file__).resolve().parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

# Load .env so OPENAI_API_KEY is set (optional)
try:
    from dotenv import load_dotenv
    load_dotenv(_project_root / ".env")
except ImportError:
    pass

import streamlit as st
from app.agent.responder import respond
from app.agent.memory import (
    get_session_messages,
    append_message,
    get_session_state,
    set_session_state,
)
from app.utils.storage import load_items

st.set_page_config(page_title="Marketplace Sales Agent", page_icon="🛒", layout="centered")

# Session ID for conversation state (Streamlit session state)
if "session_id" not in st.session_state:
    import uuid
    st.session_state.session_id = str(uuid.uuid4())

session_id = st.session_state.session_id

# Sidebar: item selector
items = load_items()
item_options = ["(First listing)"] + [f"{i.get('title', 'Item')} (${i.get('price', 0)})" for i in items]
item_ids = [None] + [i.get("id") for i in items]

with st.sidebar:
    st.header("Listings")
    idx = st.selectbox(
        "Which item is this chat about?",
        range(len(item_options)),
        format_func=lambda i: item_options[i],
    )
    current_item_id = item_ids[idx] if idx < len(item_ids) else None

st.title("🛒 Marketplace Sales Agent")
st.caption("Simulated seller assistant. Ask about items, price, or pickup.")

# Load history into session state for display
if "messages" not in st.session_state:
    st.session_state.messages = get_session_messages(session_id)

# Show chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("source"):
            label = "ChatGPT" if msg["source"] == "llm" else "Template"
            st.caption(f"Reply source: **{label}**")

# Input
if prompt := st.chat_input("Type your message..."):
    # User message
    st.session_state.messages.append({"role": "user", "content": prompt})
    append_message(session_id, "user", prompt)

    with st.chat_message("user"):
        st.markdown(prompt)

    # Agent reply
    state = get_session_state(session_id)
    last_offer = state.get("last_offer")
    reply, state_updates, reply_source = respond(prompt, session_id, item_id=current_item_id, last_offer=last_offer)

    for key, value in state_updates.items():
        set_session_state(session_id, key, value)

    st.session_state.messages.append({"role": "assistant", "content": reply, "source": reply_source})
    append_message(session_id, "assistant", reply)

    with st.chat_message("assistant"):
        st.markdown(reply)
        label = "ChatGPT" if reply_source == "llm" else "Template"
        st.caption(f"Reply source: **{label}**")
