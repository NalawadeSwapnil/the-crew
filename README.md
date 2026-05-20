# 👥 The Crew — Multi-Agent AI Chat

> A group chat interface where the right AI specialist automatically responds based on what you ask.
> No selecting agents. No switching tabs. Just talk — The Crew figures out who should answer.

![The Crew Screenshot](screenshot.png)

---

## The Agents

| Agent | Specialty | Color |
|-------|-----------|-------|
| 🌸 **Aanya** | Mental Health & Emotional Support | `#A78BFA` Purple |
| 🧭 **Juno** | Explorer — Places & Recommendations | `#FB923C` Orange |
| 📈 **Arjun** | Finance & Investments | `#34D399` Green |
| 🤝 **Tariq** | Relationships & Social Life | `#38BDF8` Blue |
| 📰 **Cyrus** | News & Current Events | `#FBBF24` Yellow |

Each agent has a distinct personality and always stays in their lane. Ask about stress and Aanya responds. Ask about stocks and Arjun jumps in. Ask about both and you get both.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| UI | [Streamlit](https://streamlit.io) |
| LLM | [Groq](https://groq.com) — `llama-3.3-70b-versatile` |
| Routing | Groq (LLM-based intent classification) |
| Language | Python 3.10+ |
| Config | python-dotenv |

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/the-crew.git
cd the-crew
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a free Groq API key

1. Go to [https://console.groq.com](https://console.groq.com)
2. Sign up for a free account
3. Navigate to **API Keys** in the left sidebar
4. Click **Create API Key** and copy it

### 5. Set up your environment

```bash
# Copy the example file
cp .env.example .env
```

Open `.env` and replace the placeholder with your real key:

```
GROQ_API_KEY=gsk_your_actual_key_here
```

### 6. Run the app

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

---

## How It Works

```
User types a message
        ↓
Router sends message to Groq with a classification prompt
        ↓
Groq returns JSON: {"agents": ["aanya"], "reasoning": "..."}
        ↓
Each selected agent's personality loaded as system prompt
        ↓
Groq called again → response displayed with agent name + colour
```

The router always returns 1-2 agents max, and defaults to Cyrus if classification fails.

---

## Project Structure

```
the-crew/
├── app.py           # Streamlit UI — renders chat, handles input, calls pipeline
├── agents.py        # Agent definitions — names, colours, system prompts
├── router.py        # Intent detection — classifies messages to agent IDs
├── groq_client.py   # Groq API wrappers — call_groq_api, generate_agent_response
├── requirements.txt # Python dependencies
├── .env.example     # Template for environment variables
└── .gitignore       # Keeps .env and venv out of git
```

---

## Example Conversations

| Message | Responds |
|---------|----------|
| "I've been feeling really overwhelmed lately" | 🌸 Aanya |
| "Best coffee shops in Lisbon?" | 🧭 Juno |
| "Should I put my savings in index funds?" | 📈 Arjun |
| "My best friend hasn't texted back in a week" | 🤝 Tariq |
| "What's happening with AI regulation?" | 📰 Cyrus |
| "I'm stressed about my debt" | 🌸 Aanya + 📈 Arjun |

---

## Future Improvements

- [ ] **Persistent memory** — agents remember past conversations (SQLite or Redis)
- [ ] **Voice input** — speak your message instead of typing
- [ ] **Agent avatars** — illustrated profile pictures per agent
- [ ] **Reaction system** — thumbs up/down on responses for feedback
- [ ] **More agents** — fitness coach, career advisor, legal basics
- [ ] **Mobile PWA** — installable on phone home screen
- [ ] **Conversation export** — download chat as PDF or markdown
- [ ] **Streaming responses** — token-by-token display instead of waiting

---

## License

MIT — do whatever you want with this. Build on it, fork it, ship it.

---

*Built with Python, Streamlit, and the Groq API.*
