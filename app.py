"""Voice-first AI Customer Simulation Bot — Streamlit UI."""

from pathlib import Path

import streamlit as st
from audiorecorder import audiorecorder

from config.settings import PROJECT_ROOT
from core.conversation_manager import customer_hangup, format_transcript_for_evaluation, initial_emotional_state_for_scenario
from core.emotional_state import update_emotional_state
from core.evaluation import DIMENSION_LABELS, run_evaluation
from core.scenario_loader import list_scenarios, load_scenario
from services.classifier import classify_agent_response
from services.llm import customer_reply
from services.stt import transcribe
from services.tts import text_to_speech
from storage.database import init_db, save_session

AGENT_INPUT_WAV = "agent_input.wav"
CUSTOMER_RESPONSE_WAV = "customer_response.wav"

st.set_page_config(page_title="Voice AI Simulator", layout="centered")

st.markdown("""
    <style>
    .main-title { font-size: 40px; font-weight: 700; margin-bottom: 10px; }
    .section-header { font-size: 22px; font-weight: 600; margin-top: 30px; margin-bottom: 10px; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🎙 Voice AI Customer Simulation Bot</div>', unsafe_allow_html=True)
st.write("Simulate realistic customer conversations using AI voice. Voice-only — no text input.")
st.divider()


def init_session():
    if "transcript" not in st.session_state:
        st.session_state.transcript = []
    if "turn_count" not in st.session_state:
        st.session_state.turn_count = 0
    if "emotional_state" not in st.session_state:
        st.session_state.emotional_state = {"frustration": 0.5, "trust": 0.5, "satisfaction": 0.4}
    if "scenario_name" not in st.session_state:
        st.session_state.scenario_name = ""
    if "scenario_data" not in st.session_state:
        st.session_state.scenario_data = None
    if "call_ended" not in st.session_state:
        st.session_state.call_ended = False
    if "evaluation_result" not in st.session_state:
        st.session_state.evaluation_result = None
    if "_opening_played" not in st.session_state:
        st.session_state._opening_played = False
    if "_last_transcription" not in st.session_state:
        st.session_state._last_transcription = None


def reset_session():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    for f in (AGENT_INPUT_WAV, CUSTOMER_RESPONSE_WAV):
        p = Path(f)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass
    st.rerun()


init_session()
init_db()

# ---------- Scenario ----------
st.markdown('<div class="section-header">🎭 Select Scenario</div>', unsafe_allow_html=True)
scenarios = list_scenarios()
if not scenarios:
    st.warning("No scenarios found in scenarios/ folder.")
    scenario_options = ["(No scenarios)"]
    scenario_paths = [None]
else:
    scenario_options = [name for name, _ in scenarios]
    scenario_paths = [path for _, path in scenarios]

idx = 0
if st.session_state.scenario_name and st.session_state.scenario_name in scenario_options:
    idx = scenario_options.index(st.session_state.scenario_name)

selected_name = st.selectbox(
    "Choose customer scenario:",
    options=scenario_options,
    index=idx,
)
selected_path = scenario_paths[scenario_options.index(selected_name)] if selected_name else None

if selected_path and (st.session_state.scenario_name != selected_name or st.session_state.scenario_data is None):
    # Changing scenario resets the current conversation and starts fresh.
    st.session_state.scenario_name = selected_name
    st.session_state.scenario_data = load_scenario(selected_path)
    st.session_state.transcript = []
    st.session_state.turn_count = 0
    st.session_state.emotional_state = initial_emotional_state_for_scenario(st.session_state.scenario_data)
    st.session_state.call_ended = False
    st.session_state.evaluation_result = None
    st.session_state._opening_played = False
    st.session_state._last_transcription = None
    for f in (AGENT_INPUT_WAV, CUSTOMER_RESPONSE_WAV):
        p = Path(f)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass

st.divider()

# ---------- Emotional state (live) ----------
st.markdown('<div class="section-header">📊 Customer Emotional State</div>', unsafe_allow_html=True)
state = st.session_state.emotional_state
c1, c2, c3 = st.columns(3)
with c1:
    st.metric("Frustration", f"{state['frustration'] * 100:.0f}%")
with c2:
    st.metric("Trust", f"{state['trust'] * 100:.0f}%")
with c3:
    st.metric("Satisfaction", f"{state['satisfaction'] * 100:.0f}%")
st.divider()

# ---------- Start call: play opening line ----------
scenario_data = st.session_state.scenario_data
if scenario_data and not st.session_state._opening_played and not st.session_state.call_ended:
    opening = scenario_data.get("opening_line", "Hello, I need help.")
    st.session_state.transcript = [{"role": "customer", "text": opening}]
    st.session_state._opening_played = True
    # TTS for opening
    out_path = PROJECT_ROOT / CUSTOMER_RESPONSE_WAV
    if text_to_speech(opening, out_path):
        st.audio(str(out_path))
    st.info("Customer (AI) said the opening line above. Now record your response as the agent.")
    st.divider()

# ---------- Recording ----------
st.markdown('<div class="section-header">🎧 Agent Input</div>', unsafe_allow_html=True)
st.write("Click record, speak clearly, and stop when finished.")

if st.session_state.call_ended:
    st.info("Call has ended. Use Reset Session to start a new call.")
else:
    audio = audiorecorder("🎤 Start Recording", "⏹ Recording... Click to Stop")

    if len(audio) > 0:
        audio.export(AGENT_INPUT_WAV, format="wav")

        with st.spinner("Processing your response…"):
            agent_text = transcribe(AGENT_INPUT_WAV)
        if not agent_text:
            st.warning("Could not transcribe audio. Check OPENAI_API_KEY and try again.")
            with st.expander("Your recording (optional)", expanded=False):
                st.audio(AGENT_INPUT_WAV)
        elif agent_text == st.session_state.get("_last_transcription"):
            pass  # Already processed this recording
        else:
            st.session_state._last_transcription = agent_text
            with st.spinner("Getting customer reply…"):
                scores = classify_agent_response(agent_text)
                st.session_state.emotional_state = update_emotional_state(
                    st.session_state.emotional_state,
                    scores["empathy"],
                    scores["clarity"],
                    scores["resolution_attempt"],
                )
                st.session_state.transcript.append({"role": "agent", "text": agent_text})
                st.session_state.turn_count += 1
                customer_text = customer_reply(
                    scenario_data or {},
                    st.session_state.emotional_state,
                    st.session_state.transcript,
                    agent_text,
                )
                st.session_state.transcript.append({"role": "customer", "text": customer_text})
                out_path = PROJECT_ROOT / CUSTOMER_RESPONSE_WAV
                tts_ok = text_to_speech(customer_text, out_path)

            st.success("Customer reply ready.")
            if tts_ok:
                st.audio(str(out_path))
                st.caption("Customer (AI) response — play above.")
            else:
                st.error("Customer TTS failed. Showing text instead.")
                st.write("**Customer (AI):** " + customer_text)

            # If the customer explicitly says they are ending the call, respect that.
            if customer_hangup(customer_text):
                st.session_state.call_ended = True
                transcript_str = format_transcript_for_evaluation(st.session_state.transcript)
                st.session_state.evaluation_result = run_evaluation(
                    transcript_str,
                    st.session_state.scenario_name or "Unknown",
                )
                save_session(
                    st.session_state.scenario_name,
                    st.session_state.transcript,
                    st.session_state.emotional_state,
                    st.session_state.evaluation_result,
                )
                st.info("Customer ended the call.")
                st.rerun()

st.divider()

# ---------- Transcript ----------
if st.session_state.transcript:
    st.markdown('<div class="section-header">📜 Transcript</div>', unsafe_allow_html=True)
    for entry in st.session_state.transcript:
        role = entry.get("role", "?")
        text = entry.get("text", "")
        label = "Customer" if role == "customer" else "Agent"
        st.markdown(f"**{label}:** {text}")
    st.divider()

# ---------- Debug Panel ----------
with st.expander("🔍 Debug panel (latest turn)", expanded=False):
    st.write("This section shows the latest raw texts and emotional state values for debugging.")
    if st.session_state.transcript:
        last_turns = st.session_state.transcript[-4:]
        for entry in last_turns:
            role = entry.get("role", "?")
            text = entry.get("text", "")
            label = "Customer" if role == "customer" else "Agent"
            st.write(f"**{label}:** {text}")
    state = st.session_state.emotional_state
    st.write(
        f"Emotional state: frustration={state['frustration']:.2f}, "
        f"trust={state['trust']:.2f}, satisfaction={state['satisfaction']:.2f}"
    )

# ---------- End Call / Evaluation ----------
st.caption("The call only ends when you click **End Call**. When the customer says they don't need anything else, close with pleasantries (e.g. \"Thank you for calling, have a nice day\") then click End Call.")
col1, col2 = st.columns(2)
with col1:
    if st.button("🔄 End Call"):
        if not st.session_state.call_ended and st.session_state.transcript:
            st.session_state.call_ended = True
            transcript_str = format_transcript_for_evaluation(st.session_state.transcript)
            st.session_state.evaluation_result = run_evaluation(
                transcript_str,
                st.session_state.scenario_name or "Unknown",
            )
            save_session(
                st.session_state.scenario_name,
                st.session_state.transcript,
                st.session_state.emotional_state,
                st.session_state.evaluation_result,
            )
            st.rerun()
        elif st.session_state.call_ended:
            st.warning("Call already ended.")
with col2:
    if st.button("🧹 Reset Session"):
        reset_session()

if st.session_state.call_ended and st.session_state.evaluation_result:
    st.markdown('<div class="section-header">📋 Evaluation</div>', unsafe_allow_html=True)
    ev = st.session_state.evaluation_result
    total = ev.get("weighted_total_score", ev.get("overall_score", 0))
    level = ev.get("performance_level", "N/A")
    st.metric("Overall Score", f"{total}/100")
    st.caption(f"Performance level: **{level}**")
    ds = ev.get("dimension_scores") or {}
    if ds:
        st.markdown("**Dimension scores (0–10)**")
        cols = st.columns(2)
        for i, (key, label) in enumerate(DIMENSION_LABELS.items()):
            score = ds.get(key, 0)
            with cols[i % 2]:
                st.metric(label, f"{score:.1f}/10")
    strengths = ev.get("key_strengths") or []
    if strengths:
        st.markdown("**Key strengths**")
        for s in strengths:
            st.markdown(f"- {s}")
    improvements = ev.get("critical_improvement_areas") or []
    if improvements:
        st.markdown("**Critical improvement areas**")
        for a in improvements:
            st.markdown(f"- {a}")
    feedback = ev.get("detailed_feedback", "")
    if feedback:
        st.markdown("**Detailed feedback**")
        st.write(feedback)
