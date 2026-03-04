"""Emotional state model and update logic."""


def create_initial_state(frustration: float = 0.8, trust: float = 0.2, satisfaction: float = 0.2):
    """Return initial emotional state dict. Clamp to [0, 1]."""
    return {
        "frustration": max(0.0, min(1.0, frustration)),
        "trust": max(0.0, min(1.0, trust)),
        "satisfaction": max(0.0, min(1.0, satisfaction)),
    }


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def update_emotional_state(
    state: dict,
    empathy: float,
    clarity: float,
    resolution_attempt: float,
) -> dict:
    """
    Update state from classifier scores.
    - Frustration decreases with empathy / good resolution.
    - Frustration increases when empathy and clarity are low.
    - Trust increases with empathy, drops when empathy is very low.
    - Satisfaction increases with resolution_attempt, drops if there is no attempt.
    """
    frustration = state["frustration"]
    trust = state["trust"]
    satisfaction = state["satisfaction"]

    # Empathy: very low empathy makes people more upset, high empathy calms them down.
    if empathy >= 0.7:
        frustration -= 0.18 * empathy
        trust += 0.18 * empathy
    elif empathy <= 0.3:
        frustration += 0.15 * (1.0 - empathy)
        trust -= 0.12 * (1.0 - empathy)

    # Clarity: if the agent is unclear, frustration creeps up.
    if clarity <= 0.4:
        frustration += 0.08 * (1.0 - clarity)

    # Resolution attempt: strong attempts raise satisfaction and ease frustration,
    # lack of attempt keeps people stuck and annoyed.
    if resolution_attempt >= 0.6:
        satisfaction += 0.2 * resolution_attempt
        frustration -= 0.1 * resolution_attempt
    elif resolution_attempt <= 0.3:
        satisfaction -= 0.1 * (1.0 - resolution_attempt)
        frustration += 0.06 * (1.0 - resolution_attempt)

    return {
        "frustration": clamp(frustration),
        "trust": clamp(trust),
        "satisfaction": clamp(satisfaction),
    }
