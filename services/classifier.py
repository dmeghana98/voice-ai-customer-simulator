"""Classify agent response: empathy, clarity, resolution_attempt. Returns structured JSON."""

import json
import re

from services.llm import llm_completion


CLASSIFIER_SYSTEM = """You rate the agent's last message on three dimensions (0.0 to 1.0).

Empathy:
- How warm, polite, patient, and validating the agent is toward the customer.
- If the agent sounds rude, impatient, dismissive, or ignores the concern, empathy should be near 0.0.
- If the agent actively listens, apologises where appropriate, and acknowledges feelings, empathy should be high.
- Did the agent acknowledge the customer's feelings?
- Did the agent show understanding or concern?

Clarity:
- How easy it is for the customer to understand what the agent is saying and what will happen next.
- Was it structured and easy to follow?
- If the agent is unclear, confusing, or uses technical jargon, clarity should be near 0.0.
- Did the agent explain the steps to solve the problem?


Resolution_attempt:
- Did the agent check the systems to find the problem?
- Did the agent offer options to solve the problem?

IMPORTANT RULES:
- Score each dimension between 0 and 1.
- Be realistic and critical.
- Do not be overly generous.
- Return ONLY valid JSON.
- No explanations.
- No extra text."""


def classify_agent_response(agent_text: str) -> dict:
    """Return dict with empathy, clarity, resolution_attempt floats."""
    if not agent_text.strip():
        return {"empathy": 0.0, "clarity": 0.0, "resolution_attempt": 0.0}
    user = (
        "Agent's last message:\n"
        f"{agent_text}\n\n"
        "Rate empathy, clarity, and resolution_attempt as floats in the range 0.0-1.0.\n"
        "Respond with JSON only, no explanations."
    )
    response = llm_completion(CLASSIFIER_SYSTEM, user, json_mode=True)
    text = response.strip()
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if match:
            text = match.group(1).strip()
    try:
        data = json.loads(text)
        return {
            "empathy": float(data.get("empathy", 0)),
            "clarity": float(data.get("clarity", 0)),
            "resolution_attempt": float(data.get("resolution_attempt", 0)),
        }
    except (json.JSONDecodeError, TypeError, ValueError):
        return {"empathy": 0.0, "clarity": 0.0, "resolution_attempt": 0.0}
