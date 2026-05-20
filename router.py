# router.py
# Reads the user's message and decides which agent(s) should respond.
# Returns a list of 1-2 agent IDs. Falls back to ["cyrus"] on any error.

import json
from groq_client import call_groq_api

# The system prompt that turns the LLM into a message classifier
ROUTER_SYSTEM_PROMPT = """You are a message classifier for a multi-agent chat app called "The Crew".

Your only job is to read the user's message and decide which agent(s) should respond.

Agents and their topics:
- aanya : mental health, emotions, stress, anxiety, sadness, grief, loneliness, burnout, self-esteem, feelings
- juno  : places, restaurants, cafes, bars, travel, food, activities, weekend plans, local spots, recommendations
- arjun : finance, money, investments, stocks, crypto, budgeting, saving, debt, financial planning
- tariq : relationships, dating, friendship, social situations, breakups, family conflicts, communication, boundaries
- cyrus : news, current events, politics, technology, science, sports, entertainment, world events

Rules:
1. Pick 1 agent. Pick 2 ONLY when the message genuinely spans two different topics.
2. Return ONLY valid JSON — no explanation, no extra text, nothing else.
3. JSON format: {"agents": ["agent_id"], "reasoning": "one short phrase"}
4. When in doubt, pick cyrus.

Examples:
"I'm stressed about money" -> {"agents": ["aanya", "arjun"], "reasoning": "emotional stress + financial concern"}
"Best ramen spots in Tokyo?" -> {"agents": ["juno"], "reasoning": "travel and food recommendation"}
"Is Bitcoin a good investment?" -> {"agents": ["arjun"], "reasoning": "investment question"}
"My friend ghosted me" -> {"agents": ["tariq"], "reasoning": "friendship and social situation"}
"What happened in the election?" -> {"agents": ["cyrus"], "reasoning": "current events"}
"""

# The complete list of valid agent IDs — used to sanitize the LLM's output
VALID_AGENT_IDS = {"aanya", "juno", "arjun", "tariq", "cyrus"}


def route_message(user_message: str) -> list:
    """
    Decide which agent(s) should respond to user_message.

    Returns a list of 1-2 valid agent ID strings.
    Always returns at least ["cyrus"] — never raises.
    """
    try:
        raw_response = call_groq_api(
            system_prompt=ROUTER_SYSTEM_PROMPT,
            user_message=f"Classify this message: {user_message}",
            model="llama-3.3-70b-versatile",
            max_tokens=120,
            temperature=0.1,  # low temp = more deterministic classification
        )

        parsed = json.loads(raw_response)
        agents = parsed.get("agents", [])

        # Keep only IDs we actually recognise
        agents = [a for a in agents if a in VALID_AGENT_IDS]

        # Guarantee at least one agent and cap at two
        if not agents:
            return ["cyrus"]
        return agents[:2]

    except (json.JSONDecodeError, KeyError, Exception) as error:
        # Log to terminal (not shown to user) and return safe default
        print(f"[router] Error — defaulting to cyrus: {error}")
        return ["cyrus"]
