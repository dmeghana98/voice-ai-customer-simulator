"""End-of-call evaluation. Returns structured result from LLM."""

import json
import re

from services.llm import llm_completion


EVALUATION_SYSTEM = """You are a senior call quality auditor evaluating a customer service conversation.

Analyze the ENTIRE transcript carefully and score the agent across the following dimensions:

1. Empathy & Emotional Intelligence (0–10)
   - Did the agent acknowledge customer feelings?
   - Did they validate frustration?
   - Did they adapt tone appropriately?

2. Clarity & Communication (0–10)
   - Was communication clear and structured?
   - Did the agent avoid confusion?
   - Were responses concise and understandable?

3. Problem Diagnosis (0–10)
   - Did the agent identify the root issue?
   - Did they ask relevant clarifying questions?
   - Did they demonstrate logical reasoning?

4. Resolution Effectiveness (0–10)
   - Did the agent offer concrete solutions?
   - Did they provide actionable next steps?
   - Did they take ownership of the issue?

5. Professionalism & Tone (0–10)
   - Was the agent respectful and composed?
   - Did they avoid defensiveness?
   - Did they maintain professionalism throughout?

6. Conversation Management (0–10)
   - Did the agent reduce customer frustration over time?
   - Did they keep the conversation focused?
   - Did they close the conversation appropriately?

Be realistic and critical.
Do not inflate scores.
Base scores only on evidence from transcript.

Return ONLY valid JSON in this format:

{
  "dimension_scores": {
    "empathy": number,
    "clarity": number,
    "problem_diagnosis": number,
    "resolution_effectiveness": number,
    "professionalism": number,
    "conversation_management": number
  },
  "weighted_total_score": number (0-100),
  "performance_level": "Poor | Needs Improvement | Satisfactory | Good | Excellent",
  "key_strengths": ["bullet 1", "bullet 2"],
  "critical_improvement_areas": ["bullet 1", "bullet 2"],
  "detailed_feedback": "Concise but insightful paragraph explaining overall performance"
}"""


DIMENSION_LABELS = {
    "empathy": "Empathy & Emotional Intelligence",
    "clarity": "Clarity & Communication",
    "problem_diagnosis": "Problem Diagnosis",
    "resolution_effectiveness": "Resolution Effectiveness",
    "professionalism": "Professionalism & Tone",
    "conversation_management": "Conversation Management",
}


def build_evaluation_prompt(transcript: str, scenario_name: str) -> str:
    return f"""Scenario: {scenario_name}

CONVERSATION TRANSCRIPT:
{transcript}

Evaluate the agent using the required JSON format. Return only the JSON object."""


def _extract_json(text: str) -> str:
    text = text.strip()
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if match:
            return match.group(1).strip()
    return text


def _parse_dimension_scores(data: dict) -> dict:
    ds = data.get("dimension_scores") or {}
    return {
        "empathy": min(10, max(0, float(ds.get("empathy", 0)))),
        "clarity": min(10, max(0, float(ds.get("clarity", 0)))),
        "problem_diagnosis": min(10, max(0, float(ds.get("problem_diagnosis", 0)))),
        "resolution_effectiveness": min(10, max(0, float(ds.get("resolution_effectiveness", 0)))),
        "professionalism": min(10, max(0, float(ds.get("professionalism", 0)))),
        "conversation_management": min(10, max(0, float(ds.get("conversation_management", 0)))),
    }


def parse_evaluation_response(text: str) -> dict:
    """Parse LLM response into evaluation dict. Supports new detailed format and legacy format."""
    raw = _extract_json(text)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "dimension_scores": {},
            "weighted_total_score": 0,
            "performance_level": "N/A",
            "key_strengths": [],
            "critical_improvement_areas": [],
            "detailed_feedback": "Could not parse evaluation.",
            "overall_score": 0,
            "strengths": "",
            "areas_for_improvement": "",
        }

    # New format
    if "dimension_scores" in data:
        return {
            "dimension_scores": _parse_dimension_scores(data),
            "weighted_total_score": min(100, max(0, float(data.get("weighted_total_score", 0)))),
            "performance_level": str(data.get("performance_level", "N/A")).strip(),
            "key_strengths": data.get("key_strengths") if isinstance(data.get("key_strengths"), list) else [],
            "critical_improvement_areas": data.get("critical_improvement_areas") if isinstance(data.get("critical_improvement_areas"), list) else [],
            "detailed_feedback": str(data.get("detailed_feedback", "")),
            "overall_score": min(100, max(0, int(float(data.get("weighted_total_score", 0))))),
            "strengths": ", ".join(data.get("key_strengths", [])) if isinstance(data.get("key_strengths"), list) else str(data.get("key_strengths", "")),
            "areas_for_improvement": ", ".join(data.get("critical_improvement_areas", [])) if isinstance(data.get("critical_improvement_areas"), list) else str(data.get("areas_for_improvement", "")),
        }

    # Legacy format
    return {
        "dimension_scores": {},
        "weighted_total_score": int(data.get("overall_score", 0)),
        "performance_level": "N/A",
        "key_strengths": [],
        "critical_improvement_areas": [],
        "detailed_feedback": "",
        "overall_score": int(data.get("overall_score", 0)),
        "strengths": str(data.get("strengths", "")),
        "areas_for_improvement": str(data.get("areas_for_improvement", "N/A")),
    }


def run_evaluation(transcript: str, scenario_name: str) -> dict:
    """Call LLM and return parsed evaluation result."""
    prompt = build_evaluation_prompt(transcript, scenario_name)
    response = llm_completion(EVALUATION_SYSTEM, prompt, json_mode=True)
    return parse_evaluation_response(response)
