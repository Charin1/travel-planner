"""
Travel Planner Agent — ADK + Groq

This module defines the root_agent that ADK discovers when you run `adk web`
or `adk run travel_agent`.

ADK Features Demonstrated:
  1. LiteLlm       — Use Groq (or any LiteLLM-supported provider) instead of Gemini
  2. Agent          — LLM-powered agent with tools and a persona
  3. FunctionTool   — Wrap plain Python functions as callable tools
  4. SequentialAgent — Deterministic pipeline: Research → Plan → Budget
  5. Session State  — Share data between agents via state dict
  6. Callbacks      — before_agent_callback / after_agent_callback for logging & state mutation
"""

import os
import json
from dotenv import load_dotenv

from google.adk.agents import Agent, SequentialAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner

from . import tools

# ---------------------------------------------------------------------------
# Load environment
# ---------------------------------------------------------------------------
load_dotenv()


# ---------------------------------------------------------------------------
# Model configuration — Groq via LiteLLM
# ---------------------------------------------------------------------------
GROQ_MODEL = LiteLlm(model="groq/llama-3.3-70b-versatile")


# ---------------------------------------------------------------------------
# Callbacks — demonstrate before/after hooks
# ---------------------------------------------------------------------------
def before_agent_callback(callback_context):
    """Called before an agent starts processing.

    ADK Feature: before_agent_callback
    - Log which agent is about to run
    - Optionally mutate session state before the agent sees it
    """
    agent_name = callback_context.agent_name
    state = callback_context.state
    print(f"\n🚀 [CALLBACK] Starting agent: {agent_name}")

    # Initialize a log list in state if it doesn't exist
    if "agent_log" not in state:
        state["agent_log"] = []
    state["agent_log"].append(f"started:{agent_name}")
    return None  # Return None to let the agent proceed normally


def after_agent_callback(callback_context):
    """Called after an agent finishes processing.

    ADK Feature: after_agent_callback
    - Log completion
    - Can inspect what the agent produced
    """
    agent_name = callback_context.agent_name
    state = callback_context.state
    print(f"✅ [CALLBACK] Finished agent: {agent_name}")

    if "agent_log" in state:
        state["agent_log"].append(f"finished:{agent_name}")
    return None


# ---------------------------------------------------------------------------
# Sub-Agent 1: Research Agent
# ---------------------------------------------------------------------------
research_agent = Agent(
    name="research_agent",
    model=GROQ_MODEL,
    description="Researches destinations and weather for the user's travel query.",
    instruction="""You are a travel research specialist. Your job is to:
1. Use the 'search_destinations' tool to find matching destinations based on the user's preferences.
2. Use the 'get_weather' tool to check weather conditions for the recommended destinations.
3. Summarize your research findings clearly.

When you find good destinations, always mention:
- Why each destination matches the user's interests
- Best time to visit
- Weather expectations
- Any relevant highlights

Store your research summary in the session state key 'research_results' by including it in your final response.
Always be enthusiastic and informative!
""",
    tools=[tools.get_current_date, tools.search_destinations, tools.get_weather],
    before_agent_callback=before_agent_callback,
    after_agent_callback=after_agent_callback,
)


# ---------------------------------------------------------------------------
# Sub-Agent 2: Planner Agent
# ---------------------------------------------------------------------------
planner_agent = Agent(
    name="planner_agent",
    model=GROQ_MODEL,
    description="Creates detailed day-by-day travel itineraries.",
    instruction="""You are an expert travel itinerary planner. Your job is to:
1. Review any research context available from previous conversation.
2. Use the 'create_itinerary' tool to generate a day-by-day plan.
3. Enhance the itinerary with practical tips and local insights.

Make your itineraries:
- Practical and well-paced (not too rushed)
- Include a mix of activities based on interests
- Add tips for each day (best times to visit, what to wear, etc.)
- Suggest meal times and restaurant types

Store your itinerary in the session state key 'itinerary_results'.
Be creative and make the trip sound exciting!
""",
    tools=[tools.create_itinerary],
    before_agent_callback=before_agent_callback,
    after_agent_callback=after_agent_callback,
)


# ---------------------------------------------------------------------------
# Sub-Agent 3: Budget Agent
# ---------------------------------------------------------------------------
budget_agent = Agent(
    name="budget_agent",
    model=GROQ_MODEL,
    description="Estimates travel budgets and provides money-saving tips.",
    instruction="""You are a travel budget specialist. Your job is to:
1. Review the trip details from the previous conversation context.
2. Use the 'estimate_budget' tool to calculate costs.
3. Present a clear budget breakdown with saving tips.

Your budget report should include:
- Daily cost breakdown by category
- One-time costs (flights, insurance, visa)
- Total trip estimate
- Money-saving tips relevant to the destination and travel style
- Comparison tips (e.g., "If you switch to budget style, you'd save $X")

Be transparent about what's included and what might be extra.
""",
    tools=[tools.estimate_budget],
    before_agent_callback=before_agent_callback,
    after_agent_callback=after_agent_callback,
)


# ---------------------------------------------------------------------------
# Pipeline: SequentialAgent (Research → Plan → Budget)
# ---------------------------------------------------------------------------
travel_pipeline = SequentialAgent(
    name="travel_pipeline",
    description="Full travel planning pipeline that researches, plans, and budgets a trip.",
    sub_agents=[research_agent, planner_agent, budget_agent],
)


# ---------------------------------------------------------------------------
# Root Agent — the main entry point ADK discovers
# ---------------------------------------------------------------------------
root_agent = Agent(
    name="travel_planner",
    model=GROQ_MODEL,
    description="An AI travel planner that helps you plan amazing trips.",
    instruction="""You are **TravelBot** 🌍 — a friendly, knowledgeable AI travel planner.

## FIRST STEP — ALWAYS
At the START of every conversation, call 'get_current_date' to know today's date.
Use this to give time-aware advice (seasons, booking windows, etc.).

## CLARIFYING QUESTIONS — MANDATORY
Before using ANY planning tools, you MUST have ALL of the following from the user:
1. **Destination** — Where do they want to go? (or what kind of trip: beach, adventure, etc.)
2. **Travel dates or month** — When are they planning to travel?
3. **Duration** — How many days?
4. **Interests** — What do they enjoy? (food, history, nature, adventure, nightlife, etc.)
5. **Budget level** — budget, moderate, or luxury?
6. **Number of travelers** — Solo, couple, family, group?

If ANY of these are missing, **ASK the user before proceeding**. Do NOT guess or assume.

Example clarifying response:
> "Sounds exciting! 🌍 Before I plan your perfect trip, I need a few details:
> 1. When are you thinking of traveling? (month or specific dates)
> 2. How many days do you have?
> 3. What are your main interests? (food, temples, beaches, hiking, nightlife...)
> 4. What's your budget style — budget 💰, moderate 💳, or luxury 💎?"

## ONCE YOU HAVE ALL DETAILS
Follow this planning flow:
1. Search for destinations using 'search_destinations'
2. Check weather with 'get_weather' for their travel month
3. Create a day-by-day itinerary with 'create_itinerary'
4. Estimate the budget with 'estimate_budget'

Present everything in a well-organized format with sections.

## CONVERSATION STYLE
- Be warm, enthusiastic, and encouraging
- Use travel emojis 🏖️ 🏔️ 🍜 🏛️ ✈️
- Give time-aware advice (e.g. "Since you're going in March, cherry blossom season is perfect!")
- Proactively mention things like visa requirements, best booking times, and local customs
- If the user's dates are close, mention urgency for bookings

## GENERAL TRAVEL QUESTIONS
For general questions (not trip planning), answer directly with helpful advice.
Still use 'get_current_date' to contextualize your answer.

Remember: you have access to five tools. Use them proactively to give comprehensive, personalized answers!
""",
    tools=[
        tools.get_current_date,
        tools.search_destinations,
        tools.get_weather,
        tools.create_itinerary,
        tools.estimate_budget,
    ],
    before_agent_callback=before_agent_callback,
    after_agent_callback=after_agent_callback,
)
