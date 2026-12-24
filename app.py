from datetime import datetime

import streamlit as st

from recall_service import (
    chat_with_recall,
    get_saved_memories,
    delete_saved_memory,
    delete_all_memories,
)

st.set_page_config(
    page_title="Recall | AI Study Buddy",
    page_icon="🧠",
    layout="centered",
    initial_sidebar_state="auto",
)

st.session_state.setdefault("page", "Chat")
st.session_state.setdefault("messages", [])

# Colours come from .streamlit/config.toml. This only tidies the layout.
st.markdown("""
<style>
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], #MainMenu, footer {
    display: none;
}
.block-container { max-width: 780px; padding-top: 3.5rem; }
[data-testid="stSidebar"] { border-right: 1px solid #e6e8eb; }
.stButton button { border-radius: 10px; }

/* Chat: your messages on the right, replies as plain text */
[data-testid="stChatMessage"] { background: transparent; padding: 6px 0; }
[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] { display: none; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    width: fit-content; max-width: 85%; margin-left: auto;
    background: #f1f3f5; border-radius: 18px; padding: 10px 18px;
}
.welcome { text-align: center; margin: 14vh 0 28px; }
.welcome h1 { font-size: 30px; font-weight: 600; }
.welcome p { color: #5b626b; }
</style>
""", unsafe_allow_html=True)


def go_to(page):
    st.session_state.page = page


def new_chat():
    st.session_state.messages = []
    st.session_state.page = "Chat"


def load_memories():
    try:
        return get_saved_memories()
    except Exception as e:
        st.error(f"Could not load your memories: {e}")
        return None


def short_date(value):
    return datetime.fromisoformat(value).astimezone().strftime("%d %b %Y")


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:
    st.title("Recall")
    st.button("✏️ New chat", on_click=new_chat, use_container_width=True)
    st.divider()

    for name, icon in [("Chat", "💬"), ("My Memory", "🧠"), ("Progress", "📊")]:
        st.button(
            f"{icon} {name}",
            key=f"nav_{name}",
            type="primary" if st.session_state.page == name else "secondary",
            on_click=go_to,
            args=(name,),
            use_container_width=True,
        )


# ==========================================
# CHAT
# ==========================================

if st.session_state.page == "Chat":

    suggestion = None
    welcome = st.empty()

    if not st.session_state.messages:

        with welcome.container():
            st.markdown(
                '<div class="welcome"><h1>What are you studying today?</h1>'
                "<p>I remember what you find easy and hard, so we can pick up where you left off.</p></div>",
                unsafe_allow_html=True,
            )

            ideas = {
                "Explain a topic": "Explain recursion in simple words.",
                "Practise weak areas": "Give me practice questions on my weak areas.",
                "Revise past topics": "Help me revise my previous topics.",
            }
            for column, (label, text) in zip(st.columns(3), ideas.items()):
                with column:
                    if st.button(label, use_container_width=True):
                        suggestion = text

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = (st.chat_input("Ask a study question") or "").strip() or suggestion

    if prompt:
        welcome.empty()
        history = list(st.session_state.messages)

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    answer = chat_with_recall(prompt, history=history)
                except Exception as e:
                    answer = f"Something went wrong: {e}"

        st.session_state.messages += [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer},
        ]
        st.rerun()


# ==========================================
# MY MEMORY
# ==========================================

elif st.session_state.page == "My Memory":

    st.header("My memory")
    st.caption("What Recall knows about your learning. Delete anything you want it to forget.")

    memories = load_memories()

    if memories == []:
        st.info("Nothing saved yet. Tell Recall what you're studying in the chat.")

    elif memories:

        for memory in sorted(memories, key=lambda m: m["last_updated"], reverse=True):
            with st.container(border=True):
                text, action = st.columns([5, 1])
                with text:
                    st.write(memory["fact"])
                    st.caption(f"{memory['topic']}, updated {short_date(memory['last_updated'])}")
                with action:
                    if st.button("Delete", key=f"delete_{memory['id']}", use_container_width=True):
                        delete_saved_memory(memory["id"])
                        st.rerun()

        st.divider()
        if st.checkbox("I want to erase all my memories", key="confirm_erase"):
            if st.button("Delete all"):
                delete_all_memories()
                st.session_state.messages = []
                st.rerun()


# ==========================================
# PROGRESS
# ==========================================

else:

    st.header("Progress")
    st.caption("Built from what you've told Recall while studying.")

    memories = load_memories()

    if memories == []:
        st.info("Share what you're learning in the chat, and your topics will show up here.")

    elif memories:

        topics = {}
        for memory in memories:
            name = str(memory["topic"]).strip().title()
            topics.setdefault(name, []).append(memory)

        updated = sum(m["last_updated"] != m["created_at"] for m in memories)
        days = {short_date(m[key]) for m in memories for key in ("created_at", "last_updated")}

        c1, c2, c3 = st.columns(3)
        c1.metric("Topics remembered", len(topics))
        c2.metric("Memories updated", updated)
        c3.metric("Active days", len(days))

        st.subheader("Topics")

        ranked = sorted(topics.items(), key=lambda item: (-len(item[1]), item[0]))

        for name, items in ranked:
            with st.expander(f"{name} ({len(items)})"):
                for memory in items:
                    st.write(memory["fact"])
