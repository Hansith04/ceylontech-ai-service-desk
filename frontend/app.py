
"""CeylonTech AI HelpDesk - Streamlit frontend.

Run from repository root:
    python -m streamlit run frontend/app.py
"""

import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from textwrap import dedent

import streamlit as st


# ==================================================
# CONFIGURATION
# ==================================================

API_URL = os.getenv("CEYLONTECH_API_URL", "http://127.0.0.1:8000")
STYLES = Path(__file__).with_name("styles.css")

st.set_page_config(
    page_title="CeylonTech | AI HelpDesk",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

if STYLES.exists():
    st.html(f"<style>{STYLES.read_text(encoding='utf-8')}</style>")


# ==================================================
# SVG VISIBILITY FALLBACK
# ==================================================

st.html("""
<style>
.ct-category-icon .ct-icon {
    display: block;
    overflow: visible;
    stroke: #66dfff;
    stroke-width: 2.2;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.ct-icon-vpn .vpn-shadow {
    fill: rgba(14, 47, 91, 0.65);
    stroke: #318edb;
}
.ct-icon-vpn .vpn-shield {
    fill: #164a80;
    stroke: #75dfff;
}
.ct-icon-vpn .vpn-highlight {
    fill: none;
    stroke: #b9f4ff;
    stroke-width: 2;
}
.ct-icon-vpn .vpn-lock {
    fill: #8ceaff;
    stroke: #d9faff;
}
.ct-icon-vpn .vpn-lock-shackle {
    fill: none;
    stroke: #d9faff;
    stroke-width: 2.5;
}
.ct-icon-vpn .vpn-keyhole {
    fill: #145184;
    stroke: #145184;
}

.ct-icon-network .network-line {
    fill: none;
    stroke: #55cfff;
    stroke-width: 2.5;
}
.ct-icon-network .network-line-glow {
    fill: none;
    stroke: #b5f5ff;
    stroke-width: 1;
    opacity: 0.65;
}
.ct-icon-network .network-node {
    fill: #174c80;
    stroke: #8ceaff;
    stroke-width: 2.5;
}
.ct-icon-network .network-core {
    fill: #d7fbff;
    stroke: #d7fbff;
}

.ct-icon-email .email-back {
    fill: #174b7c;
    stroke: #68dfff;
}
.ct-icon-email .email-paper {
    fill: #d9f5ff;
    stroke: #a9eaff;
}
.ct-icon-email .email-paper-lines {
    fill: none;
    stroke: #438bb9;
    stroke-width: 1.5;
}
.ct-icon-email .email-envelope {
    fill: #246eaa;
    stroke: #9beaff;
    stroke-width: 2.5;
}
.ct-icon-email .email-plane {
    fill: #8cecff;
    stroke: #d8fbff;
    stroke-width: 1.5;
}
.ct-icon-email .email-plane-fold {
    fill: none;
    stroke: #277eae;
    stroke-width: 1.5;
}

.ct-icon-printer .printer-paper-top,
.ct-icon-printer .printer-paper {
    fill: #d9f5ff;
    stroke: #8ceaff;
}
.ct-icon-printer .printer-body {
    fill: #205b8d;
    stroke: #80e5ff;
}
.ct-icon-printer .printer-paper-lines {
    fill: none;
    stroke: #438bb9;
    stroke-width: 1.5;
}
.ct-icon-printer .printer-light {
    fill: #76f5d5;
    stroke: #c1fff0;
}

.ct-icon-browser .browser-window {
    fill: #164674;
    stroke: #7cddff;
}
.ct-icon-browser .browser-toolbar {
    fill: none;
    stroke: #8ceaff;
}
.ct-icon-browser .browser-dot {
    fill: #a9edff;
    stroke: none;
}
.ct-icon-browser .browser-content {
    fill: none;
    stroke: #b6edff;
    stroke-width: 1.7;
}
.ct-icon-browser .browser-scan {
    fill: none;
    stroke: #64f0e2;
    stroke-width: 2;
}

.ct-icon-office .office-page-shadow {
    fill: #16416d;
    stroke: #367eb0;
}
.ct-icon-office .office-page {
    fill: #d9f5ff;
    stroke: #8ceaff;
}
.ct-icon-office .office-fold {
    fill: #8acde9;
    stroke: #438bb9;
}
.ct-icon-office .office-lines {
    fill: none;
    stroke: #438bb9;
    stroke-width: 1.7;
}
.ct-icon-office .office-highlight {
    fill: none;
    stroke: #48bce9;
    stroke-width: 2.5;
}
</style>
""")


# ==================================================
# SVG CATEGORY ICONS
# ==================================================

def svg_icon(name: str, size: int = 48) -> str:
    """Return a distinct SVG icon for a support category."""

    icons = {
        "vpn": """
            <path class="vpn-shadow" d="M24 5 40 11v11c0 10-6.8 17.5-16 21C14.8 39.5 8 32 8 22V11L24 5Z"/>
            <path class="vpn-shield" d="M24 7 37 12v10c0 8.5-5.5 14.8-13 18-7.5-3.2-13-9.5-13-18V12L24 7Z"/>
            <path class="vpn-highlight" d="M16 14 24 11l8 3"/>
            <rect class="vpn-lock" x="17" y="21" width="14" height="12" rx="3"/>
            <path class="vpn-lock-shackle" d="M20 21v-3.5a4 4 0 0 1 8 0V21"/>
            <circle class="vpn-keyhole" cx="24" cy="26" r="1.5"/>
            <path class="vpn-keyhole" d="M24 27.5v2"/>
        """,
        "network": """
            <path class="network-line" d="M24 12 10 36M24 12l14 24M10 36h28"/>
            <path class="network-line network-line-glow" d="M24 12 10 36M24 12l14 24M10 36h28"/>
            <circle class="network-node node-top" cx="24" cy="10" r="7"/>
            <circle class="network-node node-left" cx="9" cy="37" r="7"/>
            <circle class="network-node node-right" cx="39" cy="37" r="7"/>
            <circle class="network-core" cx="24" cy="10" r="2.3"/>
            <circle class="network-core" cx="9" cy="37" r="2.3"/>
            <circle class="network-core" cx="39" cy="37" r="2.3"/>
        """,
        "email": """
            <path class="email-back" d="M8 15a4 4 0 0 1 4-4h24a4 4 0 0 1 4 4v20a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V15Z"/>
            <path class="email-paper" d="M14 8h18v19H14z"/>
            <path class="email-paper-lines" d="M18 14h10M18 19h10"/>
            <path class="email-envelope" d="m9 16 15 12 15-12"/>
            <path class="email-plane" d="m25 8 19-5-8 19-4-8-7-6Z"/>
            <path class="email-plane-fold" d="m32 14 12-11"/>
        """,
        "printer": """
            <path class="printer-paper-top" d="M14 18V6h20v12"/>
            <path class="printer-paper-lines" d="M19 11h10M19 14h8"/>
            <rect class="printer-body" x="6" y="17" width="36" height="21" rx="5"/>
            <path class="printer-paper" d="M13 29h22v15H13z"/>
            <path class="printer-paper-lines" d="M18 34h12M18 38h9"/>
            <circle class="printer-light" cx="35" cy="23" r="2.2"/>
        """,
        "browser": """
            <rect class="browser-window" x="5" y="6" width="38" height="36" rx="6"/>
            <path class="browser-toolbar" d="M5 16h38"/>
            <circle class="browser-dot" cx="12" cy="11" r="1.7"/>
            <circle class="browser-dot" cx="18" cy="11" r="1.7"/>
            <circle class="browser-dot" cx="24" cy="11" r="1.7"/>
            <path class="browser-content" d="M12 24h24M12 30h15M12 36h20"/>
            <path class="browser-scan" d="M10 22h28"/>
        """,
        "office": """
            <path class="office-page-shadow" d="M12 5h19l9 9v29H12z"/>
            <path class="office-page" d="M10 5h19l9 9v29H10z"/>
            <path class="office-fold" d="M29 5v10h9"/>
            <path class="office-lines" d="M17 23h14M17 29h14M17 35h10"/>
            <path class="office-highlight" d="M17 18h8"/>
        """,
        "robot": """
            <rect x="7" y="10" width="34" height="29" rx="13"/>
            <path d="M24 4v6M4 20v12M44 20v12"/>
            <circle cx="17" cy="23" r="2"/>
            <circle cx="31" cy="23" r="2"/>
            <path d="M17 31q7 6 14 0"/>
        """,
        "shield": """
            <path d="M24 4 40 10v12c0 11-7 18-16 22C15 40 8 33 8 22V10L24 4Z"/>
            <path d="m17 24 5 5 10-11"/>
        """,
        "spark": """
            <path d="m24 3 5 15 15 6-15 5-5 15-5-15-15-5 15-6 5-15Z"/>
        """,
    }

    content = icons.get(name, icons["robot"])

    return (
        f'<svg class="ct-icon ct-icon-{name}" '
        f'width="{size}" height="{size}" '
        f'viewBox="0 0 48 48" '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'fill="none" stroke="#66dfff" stroke-width="2.2" '
        f'stroke-linecap="round" stroke-linejoin="round" '
        f'role="img" aria-hidden="true">'
        f'{content}</svg>'
    )


# ==================================================
# HELPERS
# ==================================================

def esc(value):
    return html.escape(str(value), quote=True)


def safe_url(url):
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        return url
    return None


# ==================================================
# SESSION STATE
# ==================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ==================================================
# BACKEND CONNECTION
# ==================================================

@st.cache_data(ttl=30, show_spinner=False)
def backend_online():
    """Check whether the FastAPI health endpoint is reachable."""

    try:
        request = urllib.request.Request(
            f"{API_URL}/health",
            method="GET",
        )

        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

        return data.get("status") == "ok"

    except Exception:
        return False


def ask_backend(question, history):
    """Send a question and previous conversation history to FastAPI."""

    payload = {
        "question": question,
        "history": history,
    }

    request = urllib.request.Request(
        f"{API_URL}/ask",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read().decode("utf-8"))
            message = detail.get("detail", str(error))
        except Exception:
            message = str(error)

        raise RuntimeError(f"Backend error: {message}") from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Could not connect to the AI service. "
            "Please check whether the backend is running."
        ) from error


def conversation_history():
    """Return only previous successful user/assistant messages."""

    return [
        {
            "role": message["role"],
            "content": message["content"],
        }
        for message in st.session_state.messages
        if (
            message["role"] in ("user", "assistant")
            and not message.get("error")
        )
    ]


# ==================================================
# SUPPORT CATEGORIES
# ==================================================

CATEGORIES = [
    {
        "name": "VPN Access",
        "icon": "vpn",
        "description": "Connection, login and remote access issues.",
        "question": "I am having trouble connecting to the company VPN.",
    },
    {
        "name": "Network",
        "icon": "network",
        "description": "Wi-Fi, internet and network connectivity.",
        "question": "I am experiencing network connectivity issues.",
    },
    {
        "name": "Email",
        "icon": "email",
        "description": "Email access, sending and receiving problems.",
        "question": "I am having trouble with my company email.",
    },
    {
        "name": "Printer",
        "icon": "printer",
        "description": "Printing, scanning and printer configuration.",
        "question": "My office printer is not working.",
    },
    {
        "name": "Browser",
        "icon": "browser",
        "description": "Browser errors and website access.",
        "question": "I am experiencing browser or website access issues.",
    },
    {
        "name": "Office Apps",
        "icon": "office",
        "description": "Office applications and document problems.",
        "question": "I am having trouble with an Office application.",
    },
]


# ==================================================
# BRAND AND ROBOT
# ==================================================

def render_brand():
    st.html("""
        <div class="ct-brand">
            <div class="ct-mini-bot" aria-hidden="true">
                <span class="ct-mini-bot-face"><i></i><b></b></span>
            </div>
            <div>
                CeylonTech
                <small>AI SERVICE DESK</small>
            </div>
        </div>
    """)


def render_robot():
    """Return robot HTML so it stays inside the hero container."""

    return """
        <div class="ct-robot-stage">
            <div class="ct-robot-glow"></div>

            <div class="ct-orbit ct-orbit-one"></div>
            <div class="ct-orbit ct-orbit-two"></div>

            <div class="ct-floating-chip chip-one">
                SYSTEM ACTIVE
            </div>

            <div class="ct-robot">
                <div class="ct-robot-antenna"><i></i></div>
                <div class="ct-robot-ear left"></div>
                <div class="ct-robot-ear right"></div>

                <div class="ct-robot-face">
                    <div class="ct-robot-eyes">
                        <i></i>
                        <i></i>
                    </div>

                    <div class="ct-robot-smile"></div>
                    <div class="ct-robot-cheek left"></div>
                    <div class="ct-robot-cheek right"></div>
                </div>
            </div>

            <div class="ct-robot-shadow"></div>

            <div class="ct-floating-chip chip-two">
                AI ASSISTANT
            </div>

            <div class="ct-robot-message">
                <strong>Hi there!</strong>
                <p>How can I help you today?</p>
            </div>
        </div>
    """


# ==================================================
# CITATION AND SOURCE DISPLAY
# ==================================================

def render_sources(sources):
    """Display citation number and complete source metadata."""

    if isinstance(sources, dict):
        sources = sources.get("sources", [])

    if not isinstance(sources, list) or not sources:
        return

    st.markdown("**Knowledge sources**")

    for index, source in enumerate(sources, start=1):

        if not isinstance(source, dict):
            continue

        citation_number = source.get("n", index)
        document_id = source.get("document_id") or "Not available"
        chunk_id = source.get("chunk_id") or "Not available"
        title = source.get("title") or "Untitled source"
        section = source.get("section")
        page = source.get("page")
        url = safe_url(source.get("source_url"))

        metadata = [
            f"Document ID: `{esc(document_id)}`",
            f"Chunk ID: `{esc(chunk_id)}`",
        ]

        if section:
            metadata.append(f"Section: {esc(section)}")

        if page is not None:
            metadata.append(f"Page: {esc(page)}")

        metadata_html = " · ".join(metadata)
        title_html = esc(title)

        if url:
            title_html = (
                f'<a href="{esc(url)}" target="_blank" '
                f'rel="noopener noreferrer">{title_html}</a>'
            )

        st.markdown(
            f"""
            <div class="ct-source-chip">
                <div>
                    <strong>[{esc(citation_number)}] {title_html}</strong>
                    <div class="ct-source-metadata">
                        {metadata_html}
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ==================================================
# MESSAGE DISPLAY
# ==================================================

def render_message(message):
    """Render a chat message, including refusals and errors."""

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("error"):
            st.error(message["error"])

        if message.get("refused"):
            st.warning(
                "Grounded refusal: The assistant could not establish "
                "a sufficiently supported answer from the available "
                "knowledge-base evidence."
            )

        if message.get("sources"):
            render_sources(message["sources"])

        if message.get("latency_ms") is not None:
            st.caption(
                f"Response time: {message['latency_ms']} ms"
            )


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    render_brand()

    st.markdown("---")
    st.markdown("### System status")

    online = backend_online()

    if online:
        st.markdown(
            '<div class="ct-status">'
            '<span class="ct-status-dot"></span>'
            'Backend online</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="ct-status ct-status-offline">'
            '<span class="ct-status-dot"></span>'
            'Backend offline</div>',
            unsafe_allow_html=True,
        )

    if st.button("↻  Refresh connection", use_container_width=True):
        backend_online.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### Conversation")

    st.metric("Messages", len(st.session_state.messages))

    if st.button("＋  New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_question = None
        st.rerun()

    st.markdown("---")
    st.markdown("### Support shortcuts")

    for category in CATEGORIES:
        if st.button(
            category["name"],
            key=f"sidebar_{category['name']}",
            use_container_width=True,
        ):
            st.session_state.pending_question = category["question"]
            st.rerun()

    st.markdown("---")

    st.html("""
        <div class="ct-sidebar-note">
            <strong>Trusted AI assistance</strong>
            <p>
                Get IT support using the organisation's knowledge base
                and technical documentation.
            </p>
        </div>
    """)


# ==================================================
# TOP BAR
# ==================================================

online = backend_online()

status_text = "Backend online" if online else "Backend offline"
status_class = "" if online else "ct-status-offline"

st.html(f"""
    <div class="ct-topbar">
        <div class="ct-topbar-brand">
            <div class="ct-mini-bot" aria-hidden="true">
                <span class="ct-mini-bot-face"><i></i><b></b></span>
            </div>

            <div>
                <div class="ct-topbar-name">CeylonTech</div>
                <div class="ct-topbar-caption">AI HelpDesk Assistant</div>
            </div>
        </div>

        <div class="ct-status {status_class}">
            <span class="ct-status-dot"></span>
            {status_text}
        </div>
    </div>
""")


# ==================================================
# WELCOME SCREEN
# ==================================================

if not st.session_state.messages:

    st.html(f"""
        <div class="ct-hero">
            <div class="ct-hero-copy">

                <div class="ct-eyebrow">
                    CEYLONTECH SERVICE DESK
                </div>

                <div class="ct-hero-title">
                    AI-Powered IT<br>
                    <span>Service Desk Assistant</span>
                </div>

                <div class="ct-hero-description">
                    An intelligent IT support platform that helps employees
                    resolve technical issues through knowledge-grounded
                    answers and guided assistance.
                </div>

                <div class="ct-hero-benefits">
                    <span>Knowledge-grounded answers</span>
                    <span>Technical issue guidance</span>
                </div>

            </div>

            {render_robot()}

        </div>
    """)

    st.markdown(
        '<div class="ct-section-title">How can I help you?</div>'
        '<div class="ct-section-subtitle">'
        'Select a support category or describe your issue below.'
        '</div>',
        unsafe_allow_html=True,
    )


    columns = st.columns(3)

    for index, category in enumerate(CATEGORIES):

        with columns[index % 3]:

            card_html = (
                f'<div class="ct-glass-card">'
                f'<div class="ct-category-icon ct-category-{category["icon"]}">'
                f'{svg_icon(category["icon"], 52)}'
                f'</div>'
                f'<div class="ct-category-title">'
                f'{esc(category["name"])}'
                f'</div>'
                f'<div class="ct-category-description">'
                f'{esc(category["description"])}'
                f'</div>'
                f'</div>'
            )

            st.markdown(
                card_html,
                unsafe_allow_html=True,
            )

            if st.button(
                "Explore " + category["name"],
                key=f"category_{index}",
                use_container_width=True,
            ):
                st.session_state.pending_question = category["question"]
                st.rerun()


# ==================================================
# CHAT SCREEN
# ==================================================

else:

    st.html("""
        <div class="ct-chat-heading">
            <div class="ct-mini-bot" aria-hidden="true">
                <span class="ct-mini-bot-face"><i></i><b></b></span>
            </div>

            <div>
                <div class="ct-chat-name">CeylonTech AI Assistant</div>
                <div class="ct-chat-caption">
                    Here to help with your IT support requests
                </div>
            </div>
        </div>
    """)

    for message in st.session_state.messages:
        render_message(message)


# ==================================================
# CHAT INPUT AND PROCESSING
# ==================================================

prompt = st.chat_input("Describe your IT issue...")

if st.session_state.pending_question:
    prompt = st.session_state.pending_question
    st.session_state.pending_question = None


if prompt:

    question = prompt.strip()

    if question:

        # Capture previous history BEFORE appending the current question.
        history = conversation_history()

        # Store the current user question after capturing history.
        st.session_state.messages.append({
            "role": "user",
            "content": question,
        })

        with st.spinner("Your AI assistant is investigating..."):

            try:

                result = ask_backend(
                    question=question,
                    history=history,
                )

                answer = result.get("answer")

                if not isinstance(answer, str) or not answer.strip():
                    raise RuntimeError(
                        "The backend returned an empty or invalid answer."
                    )

                assistant_message = {
                    "role": "assistant",
                    "content": answer,
                    "refused": result.get("refused") is True,
                    "sources": result.get("sources", []),
                    "latency_ms": result.get("latency_ms"),
                }

            except Exception as error:

                assistant_message = {
                    "role": "assistant",
                    "content": (
                        "I'm sorry, I couldn't process your request. "
                        "Please check the service connection and try again."
                    ),
                    "error": str(error),
                }

        st.session_state.messages.append(assistant_message)
        st.rerun()


# ==================================================
# FOOTER
# ==================================================

st.html("""
    <div class="ct-footer">
        CeylonTech AI HelpDesk
        <span>|</span>
        AI-Powered IT Service Desk Assistant
    </div>
""")
