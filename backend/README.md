# 🌍 Travel Planner — ADK + Groq

An AI-powered travel planner backend built with **Google ADK** (Agent Development Kit) and **Groq** (via LiteLLM). Designed to explore and demonstrate ADK's core features.

## ADK Features Explored

| # | Feature | Where |
|---|---|---|
| 1 | **Custom Tools** (`FunctionTool`) | `travel_agent/tools.py` |
| 2 | **LLM Agent** with persona & instructions | `travel_agent/agent.py` |
| 3 | **LiteLLM + Groq** integration | `travel_agent/agent.py` |
| 4 | **Multi-Agent** (`SequentialAgent` pipeline) | `travel_agent/agent.py` |
| 5 | **Session State** sharing between agents | `travel_agent/agent.py` |
| 6 | **Callbacks** (`before/after_agent_callback`) | `travel_agent/agent.py` |
| 7 | **`adk web`** built-in dev UI | CLI |
| 8 | **Programmatic `Runner`** | `server.py` |

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  root_agent                      │
│          (TravelBot 🌍 — LLM Agent)             │
│                                                  │
│  Tools: search_destinations, get_weather,        │
│         create_itinerary, estimate_budget         │
└─────────────────────────────────────────────────┘

┌─────────────── SequentialAgent ──────────────────┐
│                                                  │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐     │
│  │ Research  │──▶│ Planner  │──▶│  Budget  │     │
│  │  Agent   │   │  Agent   │   │  Agent   │     │
│  └──────────┘   └──────────┘   └──────────┘     │
│                                                  │
│  Uses shared session state to pass data along    │
└─────────────────────────────────────────────────┘
```

## Quick Start

### 1. Prerequisites

- Python 3.10+
- A [Groq API key](https://console.groq.com) (free tier available)

### 2. Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and paste your GROQ_API_KEY
```

### 3. Run with ADK Web UI

```bash
adk web
```

Open http://localhost:8000 → select **travel_agent** → start chatting!

### 4. Run with FastAPI Server

```bash
python server.py
```

API docs at http://localhost:8080/docs

**Test with curl:**
```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Plan a 5-day trip to Japan for a food lover"}'
```

## Project Structure

```
backend/
├── .env.example          # Environment template
├── .env                  # Your secrets (git-ignored)
├── .gitignore
├── requirements.txt
├── server.py             # FastAPI wrapper (programmatic Runner)
├── README.md
└── travel_agent/         # ADK agent package
    ├── __init__.py
    ├── agent.py          # Agent definitions & callbacks
    └── tools.py          # Custom tool functions
```

## Example Prompts

- *"Plan a 5-day trip to Japan for someone who loves food and temples"*
- *"What's the weather like in Paris in June?"*
- *"I have $2000 for a week-long beach vacation — where should I go?"*
- *"Create a budget itinerary for Thailand"*
- *"Compare the cost of a luxury vs budget trip to Iceland"*
