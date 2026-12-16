
import json
import urllib.error
import urllib.request

import streamlit as st


API_URL = "http://127.0.0.1:8000"


st.set_page_config(
    page_title="CeylonTech | AI HelpDesk",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #f5f7fb;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101d35 0%, #172c49 100%);
}

[data-testid="stSidebar"] * {
    color: #f1f5f9;
}

[data-testid="stSidebar"] [data-testid="stButton"] button {
    background: #243b5b;
    color: white;
    border: 1px solid #344d6c;
    border-radius: 10px;
}

[data-testid="stSidebar"] [data-testid="stButton"] button:hover {
    background: #315477;
    border-color: #55b8d5;
}

.main .block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1150px;
}

.hero {
    background: linear-gradient(115deg, #10243e 0%, #155879 65%, #168a91 100%);
    padding: 35px 38px;
    border-radius: 20px;
    color: white;
    margin-bottom: 30px;
    box-shadow: 0 10px 30px rgba(16, 36, 62, 0.13);
}

.hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 800;
    margin: 0 0 10px 0;
    letter-spacing: -1px;
}

.hero p {
    color: #dcecf5;
    font-size: 15px;
    margin-bottom: 5px;
}

.hero-tag {
    display: inline-block;
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.22);
    border-radius: 20px;
    padding: 6px 13px;
    font-size: 12px;
    margin-bottom: 16px;
}

.section-heading {
    color: #172b46;
    font-size: 21px;
    font-weight: 750;
    margin-bottom: 5px;
}

.section-subtitle {
    color: #718096;
    font-size: 13px;
    margin-bottom: 18px;
}

[data-testid="stChatMessage"] {
    background: white;
    border: 1px solid #e7edf5;
    border-radius: 16px;
    padding: 16px;
    box-shadow: 0 3px 12px rgba(15, 35, 60, 0.035);
}

[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: #edf5ff;
    border-color: #d9e9fc;
}

[data-testid="stChatInput"] {
    border-radius: 15px;
}

[data-testid="stChatInput"] textarea {
    border-radius: 15px;
}

.stButton > button {
    border-radius: 12px;
    border: 1px solid #dce5ef;
    background: white;
    color: #203750;
    font-weight: 600;
    min-height: 58px;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    border-color: #168aab;
    color: #126b88;
    background: #f0faff;
    transform: translateY(-2px);
}

div[data-testid="stExpander"] {
    background: white;
    border: 1px solid #e4ebf3;
    border-radius: 12px;
}

.small-note {
    color: #718096;
    font-size: 13px;
}

.sidebar-brand {
    font-size: 23px;
    font-weight: 800;
    letter-spacing: -0.5px;
}

.sidebar-subtitle {
    color: #b8c9dc;
    font-size: 12px;
    margin-top: -8px;
}

.status-online {
    background: #123f3b;
    border: 1px solid #237b6c;
    color: #8ef0c9;
    padding: 10px 12px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
}

.status-offline {
    background: #482d35;
    border: 1px solid #824b59;
    color: #ffc2c9;
    padding: 10px 12px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
}

.footer {
    color: #94a3b8;
    font-size: 12px;
    text-align: center;
    padding: 20px 0 5px 0;
}

#MainMenu, footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "backend_status" not in st.session_state:
    st.session_state.backend_status = None


# --------------------------------------------------
# BACKEND FUNCTIONS
# --------------------------------------------------

def check_backend():
    try:
        request = urllib.request.Request(
            f"{API_URL}/health",
            method="GET"
        )

        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

        return data.get("status") == "ok"

    except Exception:
        return False


def ask_backend(question, history):
    payload = {
        "question": question,
        "history": history
    }

    request = urllib.request.Request(
        f"{API_URL}/ask",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        try:
            details = json.loads(error.read().decode("utf-8"))
            message = details.get("detail", "Request failed.")
        except Exception:
            message = "The backend returned an error."

        raise RuntimeError(
            f"HTTP {error.code}: {message}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot connect to the backend. Please check whether the server is running."
        ) from error


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        '<div class="sidebar-brand">💻 CeylonTech</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="sidebar-subtitle">AI-POWERED IT SERVICE DESK</div>',
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### System Status")

    if st.button("🔄 Check System Status", use_container_width=True):
        st.session_state.backend_status = check_backend()

    if st.session_state.backend_status is True:
        st.markdown(
            '<div class="status-online">● Backend Online</div>',
            unsafe_allow_html=True
        )
    elif st.session_state.backend_status is False:
        st.markdown(
            '<div class="status-offline">● Backend Unavailable</div>',
            unsafe_allow_html=True
        )
    else:
        st.caption("Click above to check the backend connection.")

    st.divider()

    st.markdown("### 💬 Conversation")

    st.metric(
        label="Total Messages",
        value=len(st.session_state.messages)
    )

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pop("api_error", None)
        st.rerun()

    st.divider()

    st.markdown("### About")

    st.caption("Checkpoint 1 | Group C")
    st.caption("AI-powered IT Service Desk Assistant")
    st.caption("CeylonTech Services")


# --------------------------------------------------
# MAIN HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="hero-tag">✦ INTELLIGENT IT SUPPORT</div>
    <h1>Welcome to CeylonTech AI HelpDesk</h1>
    <p>Your intelligent assistant for everyday IT support.</p>
    <p>
        Get guidance for VPN, email, networks, printers,
        browsers and office applications.
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# WELCOME SCREEN AND SUGGESTIONS
# --------------------------------------------------

if not st.session_state.messages:

    st.markdown(
        '<div class="section-heading">👋 How can we help you today?</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-subtitle">Choose a support category or describe your IT issue below.</div>',
        unsafe_allow_html=True
    )

    suggestions = [
        ("🔐 VPN Support", "My VPN is not connecting. How can I troubleshoot it?"),
        ("📧 Email Support", "I cannot send or receive emails. What should I check?"),
        ("🌐 Network Support", "How can I troubleshoot a DNS connectivity problem?"),
        ("🖨️ Printer Support", "My printer is not responding. How can I fix it?"),
        ("🌍 Browser Support", "My browser cannot access websites. What should I do?"),
        ("📄 Office Support", "How can I troubleshoot an office application issue?"),
    ]

    columns = st.columns(3)

    for index, (label, question) in enumerate(suggestions):

        with columns[index % 3]:

            if st.button(
                label,
                key=f"suggestion_{index}",
                use_container_width=True
            ):
                st.session_state.pending_question = question
                st.rerun()


# --------------------------------------------------
# CHAT INPUT
# --------------------------------------------------

prompt = st.chat_input("💬 Describe your IT problem here...")

if "pending_question" in st.session_state:
    prompt = st.session_state.pop("pending_question")


# --------------------------------------------------
# PROCESS USER QUESTION
# --------------------------------------------------

if prompt and prompt.strip():

    question = prompt.strip()

    previous_history = [
        {
            "role": message["role"],
            "content": message["content"]
        }
        for message in st.session_state.messages
    ]

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    st.session_state.pop("api_error", None)

    with st.spinner("🔍 Searching technical documents and preparing your answer..."):

        try:
            result = ask_backend(question, previous_history)

            st.session_state.messages.append({
                "role": "assistant",
                "content": result["answer"],
                "sources": result.get("sources", []),
                "refused": result.get("refused", False),
                "latency_ms": result.get("latency_ms")
            })

        except RuntimeError as error:
            st.session_state.api_error = str(error)

        except Exception:
            st.session_state.api_error = (
                "Something went wrong while processing your question."
            )

    st.rerun()


# --------------------------------------------------
# DISPLAY CHAT HISTORY
# --------------------------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            if message.get("refused"):
                st.warning(
                    "The assistant could not provide a sufficiently grounded answer."
                )

            sources = message.get("sources", [])

            if sources:

                with st.expander(f"📚 View Sources ({len(sources)})"):

                    for source in sources:

                        title = source.get("title", "Untitled document")
                        source_number = source.get("n", "?")

                        st.markdown(
                            f"**[{source_number}] {title}**"
                        )

                        document_id = source.get("document_id")

                        if document_id:
                            st.caption(f"Document ID: {document_id}")

                        locator = []

                        if source.get("page") is not None:
                            locator.append(f"Page {source['page']}")

                        if source.get("section"):
                            locator.append(f"Section: {source['section']}")

                        if locator:
                            st.caption(" | ".join(locator))

                        if source.get("source_url"):
                            st.markdown(
                                f"[🔗 Open original document]({source['source_url']})"
                            )

                        st.divider()

            if message.get("latency_ms") is not None:
                st.caption(
                    f"⏱️ Response time: {message['latency_ms']:.2f} ms"
                )


# --------------------------------------------------
# ERROR DISPLAY
# --------------------------------------------------

if "api_error" in st.session_state:
    st.error(st.session_state.pop("api_error"))


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("""
<div class="footer">
    CeylonTech AI HelpDesk · Group C · Checkpoint 1
    <br>
    Answers grounded in technical documentation
</div>
""", unsafe_allow_html=True)
