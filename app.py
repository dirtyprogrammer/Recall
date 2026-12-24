
import streamlit as st
import textwrap
from recall_service import (
    chat_with_recall,
    get_saved_memories,
    delete_saved_memory,
    delete_all_memories,
)

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Recall | AI Study Buddy",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==========================================
# SESSION STATE
# ==========================================

if "page" not in st.session_state:
    st.session_state.page = "Chat"

if "messages" not in st.session_state:
    st.session_state.messages = []

if "suggested" not in st.session_state:
    st.session_state.suggested = ""

# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>

/* Remove default Streamlit header */
[data-testid="stHeader"] {
    display: none !important;
}

[data-testid="stToolbar"] {
    display: none !important;
}

#MainMenu, footer {
    display: none !important;
}

[data-testid="stSidebar"] {
    display: none !important;
}

/* Main background */
.stApp,
[data-testid="stAppViewContainer"] {
    background-color: #F4EBDD !important;
}

/* Main content width */
.block-container {
    max-width: 1250px !important;
    padding-top: 30px !important;
    padding-bottom: 40px !important;
}

/* Global font */
html, body, [class*="css"] {
    font-family: "Segoe UI", Arial, sans-serif !important;
}

/* Main text */
.stApp h1,
.stApp h2,
.stApp h3,
.stApp p,
.stApp label {
    color: #29243D;
}

/* Brand */
.brand {
    font-size: 32px;
    font-weight: 800;
    color: #29243D !important;
    letter-spacing: -1px;
}

.brand-caption {
    font-size: 11px;
    color: #766B83 !important;
    font-weight: 700;
    letter-spacing: 2px;
}

/* Navigation */
.stButton > button {
    background-color: #E5DCEF !important;
    color: #29243D !important;
    border: 1px solid #D8CBE8 !important;
    border-radius: 12px !important;
    min-height: 45px;
    font-size: 14px !important;
    font-weight: 600 !important;
}

.stButton > button p {
    color: #29243D !important;
}

.stButton > button:hover {
    background-color: #B9A8DB !important;
    border-color: #9B83C1 !important;
}

/* Welcome banner */
.hero {
    background: linear-gradient(120deg, #29243D, #51436C);
    border-radius: 20px;
    padding: 48px 42px;
    margin-top: 28px;
    margin-bottom: 35px;
}

.hero h1 {
    color: #FFF9F0 !important;
    font-size: 40px !important;
    font-weight: 800 !important;
    margin: 0 0 15px 0 !important;
}

.hero p {
    color: #F4EBDD !important;
    font-size: 17px !important;
    line-height: 1.7;
    margin: 0;
}

/* Descriptions */
.description {
    color: #665B78 !important;
    font-size: 16px;
    line-height: 1.7;
}

/* Cards */
.memory-card {
    background-color: #FFFCF7;
    border: 1px solid #E1D5E9;
    border-radius: 16px;
    padding: 23px;
    margin-bottom: 16px;
}

.memory-card h3 {
    color: #29243D !important;
}

.card-description {
    color: #665B78 !important;
    font-size: 14px;
}

/* Inputs */
.stTextInput input {
    background-color: #FFFCF7 !important;
    color: #29243D !important;
    border: 1px solid #B9A8DB !important;
    border-radius: 12px !important;
    min-height: 48px;
    font-size: 16px !important;
}

.stTextInput input::placeholder {
    color: #766B83 !important;
    opacity: 1 !important;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background-color: #FFFCF7 !important;
    border: 1px solid #E1D5E9 !important;
    border-radius: 14px !important;
    padding: 15px !important;
}

/* Chat form */
[data-testid="stForm"] {
    background-color: #FFFCF7 !important;
    border: 1px solid #D8CBE8 !important;
    border-radius: 15px !important;
    padding: 18px !important;
}

/* Send button */
.stFormSubmitButton > button {
    background-color: #51436C !important;
    color: #FFFFFF !important;
    border: none !important;
}

.stFormSubmitButton > button p {
    color: #FFFFFF !important;
}

/* Dividers */
hr {
    border-color: #D8CBE8 !important;
}

/* Progress */
.stProgress > div > div > div > div {
    background-color: #9B83C1 !important;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# TOP NAVIGATION
# ==========================================

logo, navigation = st.columns([1, 2.5])

with logo:
    st.markdown("""
    <div class="brand">🧠 Recall</div>
    <div class="brand-caption">YOUR AI STUDY BUDDY</div>
    """, unsafe_allow_html=True)

with navigation:
    st.write("")
    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button("💬 Chat", use_container_width=True):
            st.session_state.page = "Chat"
            st.rerun()

    with c2:
        if st.button("🧠 My Memory", use_container_width=True):
            st.session_state.page = "My Memory"
            st.rerun()

    with c3:
        if st.button("📊 Learning Progress", use_container_width=True):
            st.session_state.page = "Learning Progress"
            st.rerun()

st.divider()


# ==========================================
# CHAT PAGE
# ==========================================

if st.session_state.page == "Chat":

    st.markdown(textwrap.dedent("""
    <div class="hero">
    <h1>Welcome to Recall 👋</h1>
    <p>Your personal AI study buddy that remembers your learning journey across conversations.</p>
    </div>
    """), unsafe_allow_html=True)

    st.markdown("## Let's start learning!")

    st.markdown(
        '<p class="description">Ask questions, explore concepts and continue right where you left off.</p>',
        unsafe_allow_html=True
    )

    st.markdown("### Try asking")

    p1, p2, p3 = st.columns(3)

    with p1:
        if st.button("📚 Explain a topic", use_container_width=True):
            st.session_state.suggested = "Explain recursion in simple words."
            st.rerun()

    with p2:
        if st.button("✍️ Give me practice questions", use_container_width=True):
            st.session_state.suggested = "Give me practice questions."
            st.rerun()

    with p3:
        if st.button("🔄 Revise previous topics", use_container_width=True):
            st.session_state.suggested = "Help me revise previous topics."
            st.rerun()

    st.divider()

    # Display conversation
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    # Chat input
    with st.form("chat_form", clear_on_submit=True):

        prompt = st.text_input(
            "Message",
            value=st.session_state.suggested,
            placeholder="Ask your study buddy anything...",
            label_visibility="collapsed"
        )

        submitted = st.form_submit_button(
            "Send message ✨",
            use_container_width=True
        )

        
        if submitted and prompt.strip():

            st.session_state.messages.append({
                "role": "user",
                "content": prompt.strip()
            })

            with st.spinner("Recall is thinking..."):
                try:
                    answer = chat_with_recall(
                        prompt.strip(),
                        history=st.session_state.messages[:-1]
                    )
                except Exception as e:
                    answer = f"Something went wrong: {e}"

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer
            })

            st.session_state.suggested = ""
            st.rerun()



# ==========================================
# MY MEMORY PAGE
# ==========================================

elif st.session_state.page == "My Memory":

    st.markdown("## 🧠 My Memory")

    st.markdown(
        '<p class="description">Everything Recall remembers about your learning journey.</p>',
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### Your saved memories")

    try:
        memories = get_saved_memories()
    except Exception as e:
        st.error(f"Could not load memories: {e}")
        memories = None

    if memories == []:

        st.markdown(textwrap.dedent("""
        <div class="memory-card" style="text-align:center; padding:45px;">
        <div style="font-size:45px;">🧠</div>
        <h3>No memories yet</h3>
        <p class="card-description">As you chat with Recall, useful information about your learning will appear here.</p>
        </div>
        """), unsafe_allow_html=True)

    elif memories:

        for memory in memories:

            with st.container(border=True):
                st.write(memory["fact"])
                st.caption(
                    f"{memory['topic']} · updated {memory['last_updated'][:10]}"
                )

                if st.button("🗑️ Delete", key=f"delete_{memory['id']}"):
                    delete_saved_memory(memory["id"])
                    st.rerun()

        if st.checkbox("I want to erase all my memories", key="confirm_erase"):
            if st.button("🗑️ Delete all"):
                delete_all_memories()
                st.session_state.messages = []
                st.rerun()

    st.markdown("### What Recall can remember")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(textwrap.dedent("""
        <div class="memory-card">
        <h3>📚 Learning topics</h3>
        <p class="card-description">Subjects and concepts you study.</p>
        </div>
        """), unsafe_allow_html=True)

    with c2:
        st.markdown(textwrap.dedent("""
        <div class="memory-card">
        <h3>🎯 Weak areas</h3>
        <p class="card-description">Topics that need more practice.</p>
        </div>
        """), unsafe_allow_html=True)

    with c3:
        st.markdown(textwrap.dedent("""
        <div class="memory-card">
        <h3>⭐ Preferences</h3>
        <p class="card-description">Your preferred learning style.</p>
        </div>
        """), unsafe_allow_html=True)


# ==========================================
# LEARNING PROGRESS PAGE
# ==========================================

elif st.session_state.page == "Learning Progress":

    st.markdown("## 📊 Learning Progress")

    st.markdown(
        '<p class="description">Follow your progress and see how your knowledge grows.</p>',
        unsafe_allow_html=True
    )

    st.divider()

    try:
        memories = get_saved_memories()
    except Exception as e:
        st.error(f"Could not load progress: {e}")
        memories = []

    topics = {}
    for memory in memories:
        name = str(memory["topic"]).strip().title()
        topics.setdefault(name, []).append(memory)

    updated = sum(m["last_updated"] != m["created_at"] for m in memories)
    days = {
        m[key][:10] for m in memories for key in ("created_at", "last_updated")
    }

    c1, c2, c3 = st.columns(3)

    cards = [
        (c1, "📚", "Topics remembered", len(topics)),
        (c2, "⭐", "Memories updated", updated),
        (c3, "🗓️", "Active days", len(days))
    ]

    for col, icon, title, value in cards:
        with col:
            st.markdown(textwrap.dedent(f"""
            <div class="memory-card">
            <div style="font-size:28px;">{icon}</div>
            <p class="card-description">{title}</p>
            <h2>{value}</h2>
            </div>
            """), unsafe_allow_html=True)

    st.markdown("### Your learning journey")

    if not topics:
        st.info("Tell Recall what you are learning, and your topics will appear here.")

    for name, items in sorted(topics.items()):
        with st.expander(f"{name} ({len(items)})", expanded=True):
            for memory in items:
                st.write(memory["fact"])
                st.caption(f"Updated {memory['last_updated'][:10]}")


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown("""
<div style="text-align:center; padding:15px;">
<p style="color:#665B78 !important; font-size:14px;">
🧠 Recall | Smarter learning through memory.
</p>
</div>
""", unsafe_allow_html=True)
