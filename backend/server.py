"""
FastAPI server that exposes the Travel Planner ADK agent as a REST API.

ADK Feature Demonstrated:
  - Runner (InMemoryRunner) — run agents programmatically outside `adk web`
  - InMemorySessionService — ephemeral sessions for stateful conversations
  - run_async() — async generator yielding agent events

Usage:
  python server.py
  # Then: curl -X POST http://localhost:8080/chat -H "Content-Type: application/json" \
  #       -d '{"message": "Plan a 5-day trip to Japan"}'
"""

import os
import asyncio
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from travel_agent.agent import root_agent

# ---------------------------------------------------------------------------
# Load environment
# ---------------------------------------------------------------------------
load_dotenv()

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Travel Planner API",
    description="AI Travel Planner powered by Google ADK + Groq",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# ADK Runner setup
# ---------------------------------------------------------------------------
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name="travel_planner",
    session_service=session_service,
)

# Store active session IDs per user (simple in-memory mapping)
user_sessions: dict[str, str] = {}

APP_NAME = "travel_planner"
DEFAULT_USER_ID = "default_user"

# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    user_id: str = DEFAULT_USER_ID


class ChatResponse(BaseModel):
    response: str
    session_id: str
    events_count: int


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "agent": root_agent.name, "model": "groq/llama-3.3-70b-versatile"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message to the travel planner agent and get a response.

    This demonstrates ADK's programmatic Runner usage:
    1. Create or reuse a session via InMemorySessionService
    2. Build a user message as a genai Content object
    3. Iterate over events from runner.run_async()
    4. Collect the final agent response
    """
    # Get or create session for this user
    if request.user_id not in user_sessions:
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=request.user_id,
        )
        user_sessions[request.user_id] = session.id
    
    session_id = user_sessions[request.user_id]

    # Build the user message
    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=request.message)],
    )

    # Run the agent and collect responses
    final_response = ""
    events_count = 0

    async for event in runner.run_async(
        user_id=request.user_id,
        session_id=session_id,
        new_message=user_message,
    ):
        events_count += 1
        # Collect text from the agent's final response
        if event.is_final_response():
            for part in event.content.parts:
                if part.text:
                    final_response += part.text

    return ChatResponse(
        response=final_response or "I'm thinking... please try again.",
        session_id=session_id,
        events_count=events_count,
    )


@app.post("/reset")
async def reset_session(user_id: str = DEFAULT_USER_ID):
    """Reset a user's session to start a fresh conversation."""
    if user_id in user_sessions:
        del user_sessions[user_id]
    return {"status": "session_reset", "user_id": user_id}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("🌍 Starting Travel Planner API server...")
    print("📖 API docs: http://localhost:8080/docs")
    uvicorn.run(app, host="0.0.0.0", port=8080)
