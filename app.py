# app.py
# Main Streamlit application for "The Crew".
# Renders the UI, handles user input, calls the router and agents,
# and displays responses styled with each agent's colour.
#
# Special behaviours:
#   Cyrus  — live BBC news headlines are fetched and injected as context
#   Juno   — user's location (auto-detected via browser or manually entered)
#            is injected so recommendations are relevant to where they are

import html
import requests
import streamlit as st
from streamlit_js_eval import get_geolocation

from agents import AGENTS, get_agent, DEFAULT_AGENT_ID
from router import route_message
from groq_client import generate_agent_response
from news_fetcher import fetch_top_headlines

# ── Page config (must be the very first Streamlit call) ───────
st.set_page_config(
    page_title="The Crew",
    page_icon="👥",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ── Base ── */
html, body, [data-testid="stAppViewContainer"], .stApp {
    background-color: #0D0D0F !important;
    font-family: 'Inter', system-ui, sans-serif;
}
.block-container {
    max-width: 430px !important;
    padding: 1rem 1rem 5rem 1rem !important;
    margin: 0 auto !important;
}

/* ── Title ── */
.crew-title {
    text-align: center;
    color: #FFFFFF;
    font-size: 1.55rem;
    font-weight: 700;
    margin: 0 0 0.15rem;
    letter-spacing: -0.4px;
}
.crew-sub {
    text-align: center;
    color: #6B7280;
    font-size: 0.75rem;
    margin: 0 0 1.1rem;
}

/* ── Agent pill strip ── */
.pill-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    justify-content: center;
    padding: 10px 12px;
    background: #13131A;
    border: 1px solid #1E1E2A;
    border-radius: 14px;
    margin-bottom: 1.25rem;
}
.pill {
    padding: 3px 9px;
    border-radius: 20px;
    font-size: 0.67rem;
    font-weight: 600;
    border: 1px solid;
    letter-spacing: 0.2px;
    user-select: none;
}

/* ── Welcome card ── */
.welcome {
    background: #13131A;
    border: 1px solid #1E1E2A;
    border-radius: 14px;
    padding: 1.1rem;
    text-align: center;
    margin-bottom: 1.25rem;
}
.welcome h4 { color: #E2E8F0; font-size: 0.95rem; margin: 0 0 0.4rem; }
.welcome p  { color: #6B7280; font-size: 0.78rem; margin: 0; line-height: 1.5; }

/* ── Chat bubbles ── */
.user-row {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 0.8rem;
}
.user-bub {
    background: #1C1C28;
    color: #DDE1EA;
    padding: 9px 13px;
    border-radius: 16px 16px 3px 16px;
    max-width: 82%;
    font-size: 0.85rem;
    line-height: 1.55;
    border: 1px solid #28283A;
    word-wrap: break-word;
}
.agent-row {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    margin-bottom: 0.8rem;
}
.agent-label {
    font-size: 0.65rem;
    font-weight: 700;
    margin-bottom: 3px;
    padding-left: 4px;
    letter-spacing: 0.8px;
    text-transform: uppercase;
}
.agent-bub {
    padding: 9px 13px;
    border-radius: 3px 16px 16px 16px;
    max-width: 88%;
    font-size: 0.85rem;
    line-height: 1.6;
    color: #0D0D0F;
    word-wrap: break-word;
}
.err-bub {
    background: #2D1B1B;
    color: #FCA5A5;
    padding: 8px 12px;
    border-radius: 10px;
    font-size: 0.8rem;
    border: 1px solid #5C1F1F;
    margin-bottom: 0.8rem;
}

/* ── Chat input override ── */
[data-testid="stChatInput"] textarea {
    background: #13131A !important;
    color: #DDE1EA !important;
    border: 1px solid #1E1E2A !important;
    border-radius: 12px !important;
}
[data-testid="stChatInput"] textarea::placeholder { color: #4B5563 !important; }
[data-testid="stChatInput"] button { background: #1E1E2A !important; }
[data-testid="stChatInput"] button svg { fill: #DDE1EA !important; }

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
</style>
""",
    unsafe_allow_html=True,
)

# ── Session state init ────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

if "user_location" not in st.session_state:
    st.session_state.user_location = ""

if "location_locked" not in st.session_state:
    # Once we auto-detect, we stop asking the browser every rerun
    st.session_state.location_locked = False


# ── Location helpers ──────────────────────────────────────────

def reverse_geocode(lat: float, lon: float) -> str:
    """Convert lat/lon to a human-readable city name using OpenStreetMap Nominatim."""
    try:
        url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
        resp = requests.get(url, headers={"User-Agent": "TheCrew/1.0"}, timeout=5)
        data = resp.json()
        addr = data.get("address", {})
        city = (
            addr.get("city")
            or addr.get("town")
            or addr.get("village")
            or addr.get("county")
            or ""
        )
        country = addr.get("country", "")
        return f"{city}, {country}".strip(", ")
    except Exception:
        return ""


# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 👥 The Crew")

    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")

    # ── Location widget ───────────────────────────────────────
    st.markdown("**📍 Your Location**")
    st.caption("Used by Juno for nearby recommendations.")

    # Try browser geolocation — only until we have a location
    if not st.session_state.location_locked:
        geo = get_geolocation()
        if geo and "coords" in geo:
            lat = geo["coords"].get("latitude")
            lon = geo["coords"].get("longitude")
            if lat and lon:
                detected = reverse_geocode(lat, lon)
                if detected:
                    st.session_state.user_location = detected
                    st.session_state.location_locked = True

    # Editable text field — user can always override
    location_input = st.text_input(
        label="Location",
        value=st.session_state.user_location,
        placeholder="e.g. London, UK  or  Mumbai, India",
        label_visibility="collapsed",
        key="location_text_input",
    )

    # Sync manual edits back to session state
    if location_input != st.session_state.user_location:
        st.session_state.user_location = location_input
        st.session_state.location_locked = True  # user typed it — stop auto-detecting

    if st.session_state.user_location:
        st.success(f"📍 {st.session_state.user_location}", icon=None)
    else:
        st.info("Waiting for browser permission…")

    st.markdown("---")

    # ── Agent list ────────────────────────────────────────────
    for ag in AGENTS.values():
        st.markdown(
            f"<span style='color:{ag['color']}'>{ag['emoji']} **{ag['name']}**</span>  \n"
            f"<span style='color:#6B7280;font-size:0.8rem'>{ag['specialty']}</span>",
            unsafe_allow_html=True,
        )
        st.markdown("")


# ── Header ────────────────────────────────────────────────────
st.markdown('<p class="crew-title">👥 The Crew</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="crew-sub">Your personal squad of AI specialists</p>',
    unsafe_allow_html=True,
)

# ── Agent pill badges ─────────────────────────────────────────
pill_html = '<div class="pill-strip">'
for ag in AGENTS.values():
    c = ag["color"]
    pill_html += (
        f'<span class="pill" style="color:{c};border-color:{c}40;background:{c}18;">'
        f'{ag["emoji"]} {ag["name"]}</span>'
    )
pill_html += "</div>"
st.markdown(pill_html, unsafe_allow_html=True)

# ── Welcome card (shown when the chat is empty) ───────────────
if not st.session_state.messages:
    st.markdown(
        """
        <div class="welcome">
            <h4>Hey! The Crew is here 👋</h4>
            <p>Ask anything — the right specialist automatically jumps in.<br>
            Money, places, feelings, news, or relationships — we've got you.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Render existing chat history ──────────────────────────────
for msg in st.session_state.messages:
    role = msg.get("role")

    if role == "user":
        safe_text = html.escape(msg["content"]).replace("\n", "<br>")
        st.markdown(
            f'<div class="user-row"><div class="user-bub">{safe_text}</div></div>',
            unsafe_allow_html=True,
        )

    elif role == "assistant":
        ag = get_agent(msg.get("agent_id", DEFAULT_AGENT_ID))
        c = ag["color"]
        safe_text = html.escape(msg["content"]).replace("\n", "<br>")
        st.markdown(
            f'<div class="agent-row">'
            f'<div class="agent-label" style="color:{c};">{ag["emoji"]} {ag["name"]}</div>'
            f'<div class="agent-bub" style="background:{c};">{safe_text}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    elif role == "error":
        safe_text = html.escape(msg["content"])
        st.markdown(
            f'<div class="err-bub">⚠️ {safe_text}</div>',
            unsafe_allow_html=True,
        )

# ── Chat input (fixed at bottom by Streamlit) ────────────────
prompt = st.chat_input("Ask The Crew anything…")

if prompt:
    # 1. Save the user's message immediately
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 2. Route → generate → save, all wrapped in a spinner
    with st.spinner("The Crew is thinking…"):
        try:
            agent_ids = route_message(prompt)

            for agent_id in agent_ids:
                agent = get_agent(agent_id)
                history = st.session_state.messages[:-1]

                # Build extra context depending on which agent is responding
                extra_context = ""

                if agent_id == "cyrus":
                    # Inject live news headlines so Cyrus talks about real current events
                    headlines = fetch_top_headlines()
                    if headlines:
                        extra_context = headlines

                elif agent_id == "juno":
                    # Inject the user's location so Juno gives relevant local recs
                    location = st.session_state.user_location.strip()
                    if location:
                        extra_context = (
                            f"The user's current location is: {location}.\n"
                            "Tailor all recommendations to this location. "
                            "Suggest specific places, neighbourhoods, or districts "
                            "that are actually in or near this city."
                        )
                    else:
                        extra_context = (
                            "The user's location is unknown. "
                            "Ask them which city or neighbourhood they're in "
                            "before giving recommendations."
                        )

                response = generate_agent_response(
                    agent, prompt, history, extra_context=extra_context
                )
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "agent_id": agent_id,
                        "content": response,
                    }
                )

        except ValueError as exc:
            st.session_state.messages.append(
                {"role": "error", "content": str(exc)}
            )
        except Exception as exc:
            st.session_state.messages.append(
                {
                    "role": "error",
                    "content": (
                        f"Something went wrong connecting to the AI. "
                        f"Please try again. ({type(exc).__name__})"
                    ),
                }
            )

    # 3. Rerun so the new messages render with proper styling
    st.rerun()
