# Voice AI Customer Simulation Bot

A **voice-first** AI customer service simulator for training agents. You (the agent) talk to an AI customer via microphone; the customer responds with voice and reacts to your tone—empathetic responses calm them down, rude or unhelpful responses increase frustration. The call ends when you click **End Call** (or when the customer hangs up out of frustration), and you receive a detailed evaluation.

**Voice-only:** no text input. Designed to run locally and on [Replit](https://replit.com). Built with Python 3.12+, Streamlit, OpenAI (Whisper + GPT-4o-mini), and ElevenLabs TTS.

---

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Repository structure](#repository-structure)
- [How it works (end-to-end flow)](#how-it-works-end-to-end-flow)
- [Module reference](#module-reference)
- [Setup and run](#setup-and-run)
- [Configuration](#configuration)
- [Scenarios](#scenarios)
- [Evaluation](#evaluation)
- [Session and call behaviour](#session-and-call-behaviour)

---

## Features

- **Voice-only UI:** Record your reply; the customer responds with synthesized speech (ElevenLabs).
- **Turn-based conversation:** Customer speaks first (scenario opening line), then you and the AI customer take turns.
- **Emotional state:** Live metrics for **frustration**, **trust**, and **satisfaction** that update from how the agent’s last message is classified (empathy, clarity, resolution attempt).
- **Realistic customer behaviour:** Customer can get upset if you’re rude, calm down if you’re patient, accept reasonable solutions, or hang up if the call isn’t going anywhere.
- **Multiple scenarios:** e.g. Angry Telecom Customer, E-commerce Refund, Bank Fraud Complaint; switch scenario to start a fresh call.
- **Call end:** You end the call with **End Call**, or the customer can end it (e.g. “I’m ending this call”).
- **Detailed evaluation:** After the call, an LLM auditor scores the agent on six dimensions (0–10) plus overall score, performance level, strengths, improvement areas, and written feedback.
- **Persistence:** Transcript, emotional state, and evaluation are stored in SQLite for each call.

---

## Tech stack

| Layer        | Technology |
|-------------|------------|
| UI          | Streamlit, streamlit-audiorecorder (browser recording) |
| Speech-to-text | OpenAI Whisper |
| LLM         | OpenAI GPT-4o-mini (customer replies, classifier, evaluation) |
| Text-to-speech | ElevenLabs API |
| Storage     | SQLite (sessions table) |
| Config      | python-dotenv, `.env` |
| Python      | 3.12+ (synchronous only; no async) |

---

## Repository structure

```
voice_ai_simulator/
├── app.py                 # Streamlit entry point; UI, recording, and orchestration
├── config/
│   ├── __init__.py
│   └── settings.py        # Loads .env; paths, API keys, model names, limits
├── core/
│   ├── __init__.py
│   ├── conversation_manager.py   # Transcript formatting; customer hang-up detection
│   ├── emotional_state.py        # Emotional state model and update rules
│   ├── evaluation.py             # End-of-call evaluation prompt and JSON parsing
│   └── scenario_loader.py         # List/load scenario JSONs from scenarios/
├── services/
│   ├── __init__.py
│   ├── stt.py            # Whisper transcription
│   ├── llm.py            # OpenAI completion; customer reply generation
│   ├── tts.py            # ElevenLabs text-to-speech
│   └── classifier.py     # Agent message → empathy, clarity, resolution_attempt (LLM)
├── storage/
│   ├── __init__.py
│   └── database.py       # SQLite init, save_session (transcript, state, evaluation)
├── scenarios/
│   ├── telecom_angry.json
│   ├── ecommerce_refund.json
│   └── banking_fraud.json
├── .env.example          # Template for API keys and optional settings
├── .gitignore
├── requirements.txt
└── README.md             # This file
```

- **No circular imports:** Dependency direction is `app → config, core, services, storage`; `core` may use `config` and `services`; `services` use only `config`.
- **Temp files:** `agent_input.wav` and `customer_response.wav` are created in the project root (or cwd) during a call; they can be deleted on reset.

---

## How it works (end-to-end flow)

1. **Start:** You open the app; session state is initialised (empty transcript, turn count 0, default emotional state).
2. **Scenario:** You pick a scenario from the dropdown. If you change scenario, the current conversation is reset and the new scenario’s data is loaded.
3. **Opening:** For the selected scenario, the app plays the customer’s **opening line** via TTS and adds it to the transcript. Emotional state is the default (e.g. high frustration, low trust/satisfaction for an angry scenario).
4. **Your turn:** You record your reply (browser mic). The app exports the recording to `agent_input.wav`.
5. **Pipeline (per your turn):**
   - **STT:** Your audio is transcribed with Whisper → `agent_text`.
   - **Classifier:** An LLM scores `agent_text` → `empathy`, `clarity`, `resolution_attempt` (0–1).
   - **Emotional state:** `core.emotional_state.update_emotional_state()` updates frustration, trust, and satisfaction from those scores.
   - **Transcript:** Your message is appended as `{ role: "agent", text: agent_text }`.
   - **Customer reply:** An LLM generates the next customer line from scenario, emotional state, transcript, and your message (`services.llm.customer_reply`).
   - **Hang-up check:** If the customer’s text matches a “customer ended the call” phrase, the call is marked ended, evaluation runs, session is saved, and the UI shows the evaluation.
   - **TTS:** The customer’s reply is synthesized with ElevenLabs and played; the reply is appended to the transcript.
6. **Loop:** Steps 4–5 repeat until you click **End Call** or the customer ends the call.
7. **End Call (you):** You click **End Call** → evaluation runs (full transcript + scenario name), result is saved to SQLite and shown (dimension scores, overall score, performance level, strengths, improvement areas, detailed feedback).
8. **Reset:** **Reset Session** clears session state and removes temp WAV files so you can start a new call (same or different scenario).

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Scenario   │────▶│  Opening     │────▶│  Your       │
│  selected   │     │  line (TTS)  │     │  recording  │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                                │
                                                ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Customer   │◀────│  LLM       │◀────│  Emotional  │
│  reply TTS  │     │  customer  │     │  state      │
└──────┬──────┘     │  reply     │     │  updated    │
       │            └──────▲─────┘     └──────▲──────┘
       │                   │                  │
       │            ┌──────┴─────┐     ┌──────┴──────┐
       │            │  Classifier│     │  STT        │
       │            │  (empathy, │     │  (Whisper)  │
       │            │  clarity,  │     └─────────────┘
       │            │  resolution)│
       │            └────────────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐
│  End Call   │────▶│  Evaluation │────▶ SQLite + UI
│  or hang up │     │  (6 dims)   │
└─────────────┘     └─────────────┘
```

---

## Module reference

### `config/settings.py`

- Loads `.env` from the project root.
- Defines: `PROJECT_ROOT`, `SCENARIOS_DIR`, `DB_PATH`, `OPENAI_API_KEY`, `WHISPER_MODEL`, `LLM_MODEL`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `MAX_TURNS`, `SATISFACTION_THRESHOLD`.
- All other modules that need config import from here.

### `core/conversation_manager.py`

- **`format_transcript_for_evaluation(transcript)`**  
  Converts the list of `{role, text}` into a single string (e.g. `"AGENT: ...\nCUSTOMER: ..."`) for the evaluation prompt.
- **`customer_hangup(text)`**  
  Returns `True` if the customer’s last message clearly indicates they are ending the call (e.g. “I’m ending this call”, “I’m hanging up”). Used by `app.py` to auto-end and run evaluation.

### `core/emotional_state.py`

- **`create_initial_state(frustration, trust, satisfaction)`**  
  Returns the initial emotional state dict (defaults: 0.8, 0.2, 0.2); values clamped to [0, 1].
- **`update_emotional_state(state, empathy, clarity, resolution_attempt)`**  
  Updates state from classifier scores: e.g. high empathy lowers frustration and raises trust; low resolution attempt lowers satisfaction and raises frustration. Returns new state dict.

### `core/evaluation.py`

- **`run_evaluation(transcript, scenario_name)`**  
  Sends the full transcript and scenario name to the LLM with a fixed “senior call quality auditor” system prompt. Expects JSON with dimension scores (0–10), weighted total (0–100), performance level, key strengths, critical improvement areas, and detailed feedback.
- **`parse_evaluation_response(text)`**  
  Extracts JSON (including from markdown code blocks) and returns a normalised dict (handles both the new detailed format and a legacy overall_score/strengths/areas format).
- **`DIMENSION_LABELS`**  
  Map of dimension keys to display names (used in `app.py` for the evaluation section).

### `core/scenario_loader.py`

- **`list_scenarios()`**  
  Returns a list of `(display_name, file_path)` for every `.json` in `scenarios/` (name from JSON `name` or filename).
- **`load_scenario(path)`**  
  Loads a scenario JSON; if path is relative, it is resolved under `SCENARIOS_DIR`. Expects keys: `name`, `context`, `customer_profile`, `opening_line`.

### `services/stt.py`

- **`transcribe(audio_path)`**  
  Sends the audio file to OpenAI Whisper; returns the transcribed text or empty string on failure.

### `services/llm.py`

- **`llm_completion(system, user_message, json_mode=False, temperature=0.3)`**  
  Single OpenAI chat completion; returns the assistant message content.
- **`customer_reply(scenario, emotional_state, transcript_so_far, agent_text)`**  
  Builds system and user prompts from scenario, current emotional state, and conversation history; returns the next customer line (natural language). Prompt enforces in-character behaviour, reacting to agent tone and moving the conversation forward when the agent gives a reasonable solution.

### `services/classifier.py`

- **`classify_agent_response(agent_text)`**  
  Asks the LLM to rate the agent’s last message and return JSON: `empathy`, `clarity`, `resolution_attempt` (0–1). Used to update emotional state.

### `services/tts.py`

- **`text_to_speech(text, output_path)`**  
  Sends `text` to ElevenLabs and writes the audio to `output_path`. Returns `True` on success. Uses `ELEVENLABS_VOICE_ID` and optional voice_settings for more expressive output.

### `storage/database.py`

- **`init_db()`**  
  Creates the SQLite DB and `sessions` table if they do not exist.
- **`save_session(scenario_name, transcript, emotional_state, evaluation_result)`**  
  Inserts one row: scenario name, transcript JSON, emotional state JSON, evaluation JSON, and a timestamp. DB path comes from `config.settings.DB_PATH`.

### `app.py`

- Initialises session state (transcript, turn_count, emotional_state, scenario_name, scenario_data, call_ended, evaluation_result, _opening_played, _last_transcription).
- Renders scenario dropdown; on scenario change, resets conversation and loads new scenario.
- Shows emotional state metrics (frustration, trust, satisfaction).
- Plays opening line when a scenario is selected and opening not yet played.
- Recording block: on new recording, runs STT → classifier → emotional update → append agent → customer_reply → hang-up check (optional end + evaluation) → TTS → append customer → show audio.
- Renders transcript, debug expander, End Call / Reset buttons, and full evaluation (dimension scores, overall score, performance level, strengths, improvement areas, detailed feedback) when the call has ended.

---

## Setup and run

### 1. Clone and install

```bash
git clone <your-repo-url>
cd voice_ai_simulator
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment variables

Copy `.env.example` to `.env` and set your keys:

```bash
cp .env.example .env
```

Edit `.env`:

- **Required:** `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`
- **Optional:** `ELEVENLABS_VOICE_ID`, `WHISPER_MODEL`, `LLM_MODEL`, `DB_PATH`, `MAX_TURNS`, `SATISFACTION_THRESHOLD`

Do not commit `.env` (it is in `.gitignore`).

### 3. Run the app

```bash
streamlit run app.py
```

Then open the URL shown (e.g. `http://localhost:8501`). Use a browser that supports microphone access for the recorder.

### Replit

- Add **Secrets** (e.g. `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`) in the Replit Secrets panel.
- Run command: `streamlit run app.py`.
- No `.env` file is required if all needed variables are set in Secrets.

---

## Configuration

| Variable | Description | Default |
|----------|-------------|--------|
| `OPENAI_API_KEY` | OpenAI API key (Whisper + GPT-4o-mini) | — |
| `WHISPER_MODEL` | Whisper model id | `whisper-1` |
| `LLM_MODEL` | Chat model for customer/classifier/evaluation | `gpt-4o-mini` |
| `ELEVENLABS_API_KEY` | ElevenLabs API key | — |
| `ELEVENLABS_VOICE_ID` | Voice used for customer TTS | `21m00Tcm4TlvDq8ikWAM` |
| `DB_PATH` | SQLite database path | `voice_simulator.db` in project root |
| `MAX_TURNS` | (Reserved; not used for auto-end) | `8` |
| `SATISFACTION_THRESHOLD` | (Reserved; not used for auto-end) | `0.75` |

---

## Scenarios

Scenario files live in `scenarios/*.json`. Each file must have:

- **`name`** – Display name in the dropdown.
- **`context`** – Short context for the LLM (e.g. billing errors, refund).
- **`customer_profile`** – How the customer behaves (e.g. frustrated, wants credit).
- **`opening_line`** – First thing the customer says (played via TTS when the call starts).

Example:

```json
{
  "name": "Angry Telecom Customer",
  "context": "Customer has had repeated billing errors and dropped calls.",
  "customer_profile": "Frustrated, short-tempered. Wants a credit and assurance.",
  "opening_line": "I've had it! This is the third time I've been overcharged..."
}
```

Adding a new `.json` in `scenarios/` is enough; it will appear in the dropdown on the next load.

---

## Evaluation

When a call ends (you click **End Call** or the customer hangs up), the full transcript is sent to the LLM as a “senior call quality auditor”. The model returns JSON with:

- **Dimension scores (0–10):** Empathy & Emotional Intelligence, Clarity & Communication, Problem Diagnosis, Resolution Effectiveness, Professionalism & Tone, Conversation Management.
- **Weighted total score (0–100)** and **performance level** (Poor / Needs Improvement / Satisfactory / Good / Excellent).
- **key_strengths** and **critical_improvement_areas** (bullet lists).
- **detailed_feedback** (one paragraph).

The app displays all of these and stores the full evaluation in SQLite with the transcript and emotional state.

---

## Session and call behaviour

- **Session state** lives in Streamlit’s `st.session_state` (transcript, turn count, emotional state, scenario, call_ended, evaluation_result, and internal flags). It is cleared by **Reset Session** or by **changing scenario**.
- **Call end:** Only when you click **End Call** or when the customer explicitly says they are ending the call (detected by phrase matching). There is no automatic end after a fixed number of turns or satisfaction threshold.
- **Duplicate recording:** The same recording is not processed twice (tracked via `_last_transcription`).

---

## License and contributing

You can use this project for learning or internal training. If you extend it (e.g. new scenarios, new evaluation dimensions), documenting the changes in this README or in code comments will help others and future you.
