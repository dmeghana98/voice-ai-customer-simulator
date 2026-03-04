"""LLM completion via OpenAI (gpt-4o-mini)."""

from openai import OpenAI

from config.settings import OPENAI_API_KEY, LLM_MODEL


def llm_completion(
    system: str,
    user_message: str,
    json_mode: bool = False,
    temperature: float = 0.3,
) -> str:
    """Single completion. Returns content string."""
    if not OPENAI_API_KEY:
        return ""
    client = OpenAI(api_key=OPENAI_API_KEY)
    kwargs = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_message},
        ],
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(**kwargs)
    choice = response.choices[0] if response.choices else None
    if not choice or not choice.message:
        return ""
    return (choice.message.content or "").strip()


def customer_reply(
    scenario: dict,
    emotional_state: dict,
    transcript_so_far: list[dict],
    agent_text: str,
) -> str:
    """Generate next customer line given scenario, state, history, and latest agent message."""
    context = scenario.get("context", "")
    profile = scenario.get("customer_profile", "")
    # Last customer turn, if any, to anchor the topic
    last_customer_utterance = ""
    for entry in reversed(transcript_so_far):
        if entry.get("role") == "customer":
            last_customer_utterance = entry.get("text", "")
            break

    fr = float(emotional_state.get("frustration", 0) or 0)
    tr = float(emotional_state.get("trust", 0) or 0)
    sat = float(emotional_state.get("satisfaction", 0) or 0)

    if fr >= 0.7:
        mood_line = "You currently feel very frustrated and close to losing your patience."
    elif fr >= 0.4:
        mood_line = "You currently feel somewhat frustrated but still willing to cooperate."
    else:
        mood_line = "You currently feel relatively calm and open, though you still care about getting this resolved."

    if sat >= 0.8:
        closure_line = (
            "At this point your concern has been clearly addressed and you feel satisfied. "
            "In this turn, do not ask for more reassurance and do not restate the problem. "
            "Simply acknowledge the solution, thank the agent, and say you don't need anything else."
        )
    elif sat >= 0.6:
        closure_line = (
            "You are feeling mostly reassured. In this turn, either accept the solution and thank the agent, "
            "or ask one very short clarifying question. Do not restate the whole problem again."
        )
    else:
        closure_line = ""

    sys = f"""You are the CUSTOMER in a voice-based role-play with a human support AGENT.
Stay fully in character and do not break role. Stay focused on the same issue. Do NOT introduce new, unrelated problems.

Scenario context: {context}
Customer profile: {profile}

Current emotional state (0-1 range):
- frustration={fr:.2f}
- trust={tr:.2f}
- satisfaction={sat:.2f}

{mood_line}
{closure_line}

INSTRUCTIONS (STRICT):
- Stay fully in character. Respond as the customer only.
- Speak naturally in 1–2 sentences. No robotic phrasing. No meta commentary.
- Objective completion rule: once your core objective has been clearly answered, stop asking for more clarification; if the information is sufficient, acknowledge it and conclude.
- Confirmation limit rule: you may confirm something at most once. Do NOT reconfirm the same fact multiple times.
- No repetition rule: do NOT ask again about information that has already been clearly answered in the transcript, and do NOT restate the same question in different wording.
- Resolution-based ending: if frustration is low OR satisfaction is high OR your main question is resolved, thank the agent and close the conversation naturally (e.g. "Thank you, that answers my questions.").
- Escalation cap: do NOT introduce new unrelated questions once the primary issue is resolved. Stay focused on the original objective only.
- Maximum question depth: you may ask at most three logical follow-up questions across the whole call; after that, you must accept the information you have and conclude politely.

Tone guidance:
- If frustration is high, sound impatient or upset, but still understandable.
- If trust is increasing or satisfaction is high, soften your tone and move toward closure."""

    recent_history = "\n".join(
        f"{e.get('role', '?')}: {e.get('text', '')}" for e in transcript_so_far[-6:]
    )
    user = (
        "Here is the recent conversation history between CUSTOMER and AGENT:\n"
        f"{recent_history}\n\n"
        f"Last thing the CUSTOMER said: {last_customer_utterance}\n"
        f"Last thing the AGENT said: {agent_text}\n\n"
        "Based on this history and the strict instructions above, respond ONLY as the CUSTOMER in 1–2 natural spoken sentences.\n"
        "Customer reply:"
    )
    return llm_completion(sys, user, temperature=0.2)
