"""
Custom tools for the Travel Planner agent.

Each tool is a plain Python function that ADK wraps as a FunctionTool.
These use mock data so the project runs without external API keys
(beyond Groq). In production, you'd call real APIs here.

IMPORTANT — Groq Compatibility:
  All parameters are typed as `str` because Groq models sometimes send
  integers as strings and null as the string "null". We parse/coerce
  inside each function to avoid tool_use_failed errors.

ADK Feature Demonstrated:
  - FunctionTool: any Python function with type hints becomes a tool
  - The agent reads the docstring + param annotations to decide when to call each tool
"""

import json
from datetime import datetime
from typing import List, Optional


def _safe_int(value: str, default: int = 3) -> int:
    """Safely convert a string to int, handling Groq's quirks."""
    if value is None:
        return default
    try:
        return int(str(value).strip())
    except (ValueError, TypeError):
        return default


def _safe_str(value: str, default: str = "") -> str:
    """Clean a string value, handling Groq sending 'null' as a string."""
    if value is None:
        return default
    s = str(value).strip()
    if s.lower() in ("null", "none", ""):
        return default
    return s


# ---------------------------------------------------------------------------
# Tool 0: Current Date (so the agent always knows "today")
# ---------------------------------------------------------------------------
def get_current_date() -> dict:
    """Get the current date and time. Use this to know today's date when
    planning trips, checking seasonal recommendations, or understanding
    how far in advance a trip is being planned.

    Returns:
        A dict with current date, day of week, month, season, etc.
    """
    now = datetime.now()
    month = now.month

    if month in (3, 4, 5):
        season = "spring"
    elif month in (6, 7, 8):
        season = "summer"
    elif month in (9, 10, 11):
        season = "autumn"
    else:
        season = "winter"

    return {
        "date": now.strftime("%Y-%m-%d"),
        "day_of_week": now.strftime("%A"),
        "month_name": now.strftime("%B"),
        "year": now.year,
        "season_northern_hemisphere": season,
        "iso_format": now.isoformat(),
        "note": "Use this date to recommend appropriate seasons, check if travel dates are realistic, and give time-aware advice.",
    }


# ---------------------------------------------------------------------------
# Tool 1: Destination Search
# ---------------------------------------------------------------------------
def search_destinations(query: str, interests: str = "general") -> dict:
    """Search for travel destinations based on a query and interests.

    Args:
        query: The search query, e.g. 'beach vacation in Asia' or 'Japan'.
        interests: Comma-separated interests like 'food,temples,hiking'. Use 'general' if unknown.

    Returns:
        A dict with a list of matching destinations and their highlights.
    """
    interests = _safe_str(interests, "general")

    # Mock destination database
    destinations_db = {
        "japan": {
            "name": "Japan",
            "highlights": ["Ancient temples in Kyoto", "Street food in Osaka", "Cherry blossoms in Tokyo", "Mount Fuji hiking"],
            "best_months": ["March", "April", "October", "November"],
            "avg_daily_cost_usd": 150,
            "tags": ["culture", "food", "temples", "nature", "technology"],
        },
        "italy": {
            "name": "Italy",
            "highlights": ["Colosseum in Rome", "Canals of Venice", "Tuscan wine country", "Amalfi Coast beaches"],
            "best_months": ["April", "May", "September", "October"],
            "avg_daily_cost_usd": 130,
            "tags": ["food", "history", "art", "beaches", "wine"],
        },
        "thailand": {
            "name": "Thailand",
            "highlights": ["Temples of Bangkok", "Beaches of Phuket", "Night markets of Chiang Mai", "Elephant sanctuaries"],
            "best_months": ["November", "December", "January", "February"],
            "avg_daily_cost_usd": 50,
            "tags": ["beaches", "food", "temples", "budget", "nature"],
        },
        "france": {
            "name": "France",
            "highlights": ["Eiffel Tower in Paris", "Lavender fields of Provence", "French Riviera", "Loire Valley castles"],
            "best_months": ["May", "June", "September", "October"],
            "avg_daily_cost_usd": 160,
            "tags": ["food", "art", "history", "wine", "romance"],
        },
        "peru": {
            "name": "Peru",
            "highlights": ["Machu Picchu", "Amazon rainforest", "Cusco's colonial architecture", "Peruvian gastronomy"],
            "best_months": ["May", "June", "July", "August"],
            "avg_daily_cost_usd": 60,
            "tags": ["adventure", "history", "nature", "food", "hiking"],
        },
        "iceland": {
            "name": "Iceland",
            "highlights": ["Northern Lights", "Blue Lagoon", "Golden Circle", "Glacier hiking"],
            "best_months": ["June", "July", "August", "September"],
            "avg_daily_cost_usd": 200,
            "tags": ["nature", "adventure", "hiking", "photography"],
        },
        "india": {
            "name": "India",
            "highlights": ["Taj Mahal in Agra", "Gir National Park in Gujarat", "Beaches of Goa", "Rajasthan forts and palaces", "Kerala backwaters", "Junagadh's Uparkot Fort & Girnar temples"],
            "best_months": ["October", "November", "December", "January", "February", "March"],
            "avg_daily_cost_usd": 40,
            "tags": ["culture", "temples", "food", "history", "nature", "budget", "wildlife", "adventure"],
        },
        "spain": {
            "name": "Spain",
            "highlights": ["Sagrada Familia in Barcelona", "Flamenco in Seville", "Beaches of Costa Brava", "Tapas food tours"],
            "best_months": ["April", "May", "September", "October"],
            "avg_daily_cost_usd": 120,
            "tags": ["food", "beaches", "culture", "art", "nightlife"],
        },
        "morocco": {
            "name": "Morocco",
            "highlights": ["Marrakech souks", "Sahara Desert camping", "Blue city of Chefchaouen", "Atlas Mountains trekking"],
            "best_months": ["March", "April", "May", "October", "November"],
            "avg_daily_cost_usd": 50,
            "tags": ["adventure", "culture", "food", "photography", "budget"],
        },
        "new zealand": {
            "name": "New Zealand",
            "highlights": ["Milford Sound fjords", "Hobbiton movie set", "Bungee jumping in Queenstown", "Tongariro Alpine Crossing"],
            "best_months": ["December", "January", "February", "March"],
            "avg_daily_cost_usd": 160,
            "tags": ["adventure", "nature", "hiking", "photography"],
        },
    }

    query_lower = query.lower()
    interest_list = [i.strip().lower() for i in interests.split(",") if i.strip().lower() not in ("general", "null", "none", "")]

    results = []
    for key, dest in destinations_db.items():
        # Match by name or tag overlap
        name_match = key in query_lower or dest["name"].lower() in query_lower
        # Also check if query words appear in highlights
        highlight_match = any(query_lower in h.lower() for h in dest["highlights"])
        tag_overlap = set(interest_list) & set(dest["tags"])

        if name_match or highlight_match or tag_overlap:
            score = len(tag_overlap) + (3 if name_match else 0) + (1 if highlight_match else 0)
            results.append({**dest, "relevance_score": score})

    # If no direct matches, try matching query words against tags
    if not results:
        query_words = set(query_lower.split())
        for key, dest in destinations_db.items():
            tag_overlap = query_words & set(dest["tags"])
            if tag_overlap:
                results.append({**dest, "relevance_score": len(tag_overlap)})

    # If still nothing, return a helpful message and all destinations
    if not results:
        results = [
            {**dest, "relevance_score": 0} for dest in destinations_db.values()
        ]
        return {
            "destinations": results[:5],
            "total_found": len(results),
            "note": f"No exact match found for '{query}'. Showing popular destinations. For specific cities not in our database, the agent should use its own knowledge to help the user.",
        }

    results.sort(key=lambda x: x["relevance_score"], reverse=True)
    return {"destinations": results[:5], "total_found": len(results)}


# ---------------------------------------------------------------------------
# Tool 2: Weather Information
# ---------------------------------------------------------------------------
def get_weather(city: str, month: str) -> dict:
    """Get weather information for a city in a specific month.

    Args:
        city: The city name, e.g. 'Tokyo' or 'Paris'.
        month: The month name, e.g. 'April' or 'March'.

    Returns:
        A dict with temperature, rainfall, and packing suggestions.
    """
    city = _safe_str(city, "unknown")
    month = _safe_str(month, "January")

    # Mock weather data
    weather_data = {
        "tokyo": {
            "March": {"temp_high_c": 14, "temp_low_c": 5, "rainfall_mm": 100, "condition": "Cool with cherry blossoms beginning"},
            "April": {"temp_high_c": 19, "temp_low_c": 10, "rainfall_mm": 125, "condition": "Mild and pleasant, peak cherry blossom"},
            "October": {"temp_high_c": 22, "temp_low_c": 14, "rainfall_mm": 180, "condition": "Comfortable autumn weather"},
        },
        "paris": {
            "May": {"temp_high_c": 19, "temp_low_c": 10, "rainfall_mm": 60, "condition": "Warm spring, long days"},
            "June": {"temp_high_c": 23, "temp_low_c": 14, "rainfall_mm": 55, "condition": "Warm and sunny, ideal for sightseeing"},
            "September": {"temp_high_c": 22, "temp_low_c": 13, "rainfall_mm": 50, "condition": "Warm early autumn"},
        },
        "bangkok": {
            "November": {"temp_high_c": 32, "temp_low_c": 23, "rainfall_mm": 50, "condition": "Start of dry season, comfortable"},
            "December": {"temp_high_c": 31, "temp_low_c": 21, "rainfall_mm": 10, "condition": "Dry and pleasant"},
            "January": {"temp_high_c": 32, "temp_low_c": 22, "rainfall_mm": 10, "condition": "Cool and dry, best time"},
        },
        "rome": {
            "April": {"temp_high_c": 19, "temp_low_c": 9, "rainfall_mm": 65, "condition": "Mild spring, fewer tourists"},
            "September": {"temp_high_c": 28, "temp_low_c": 17, "rainfall_mm": 70, "condition": "Warm, crowds thinning"},
            "October": {"temp_high_c": 23, "temp_low_c": 13, "rainfall_mm": 95, "condition": "Comfortable autumn"},
        },
        "junagadh": {
            "March": {"temp_high_c": 35, "temp_low_c": 20, "rainfall_mm": 5, "condition": "Hot and dry, good for Girnar trek early morning"},
            "October": {"temp_high_c": 34, "temp_low_c": 23, "rainfall_mm": 30, "condition": "Post-monsoon, pleasant for sightseeing"},
            "November": {"temp_high_c": 32, "temp_low_c": 18, "rainfall_mm": 10, "condition": "Cool and dry, best time to visit"},
            "December": {"temp_high_c": 29, "temp_low_c": 14, "rainfall_mm": 5, "condition": "Cool and pleasant, ideal for Gir safari"},
            "January": {"temp_high_c": 28, "temp_low_c": 12, "rainfall_mm": 5, "condition": "Cool, best time for wildlife and trekking"},
        },
        "mumbai": {
            "November": {"temp_high_c": 34, "temp_low_c": 22, "rainfall_mm": 15, "condition": "Post-monsoon, pleasant"},
            "December": {"temp_high_c": 33, "temp_low_c": 19, "rainfall_mm": 5, "condition": "Cool and dry, peak season"},
            "January": {"temp_high_c": 32, "temp_low_c": 17, "rainfall_mm": 5, "condition": "Best weather of the year"},
        },
        "delhi": {
            "October": {"temp_high_c": 34, "temp_low_c": 20, "rainfall_mm": 15, "condition": "Post-monsoon, warm"},
            "November": {"temp_high_c": 28, "temp_low_c": 12, "rainfall_mm": 5, "condition": "Cool and pleasant"},
            "December": {"temp_high_c": 22, "temp_low_c": 7, "rainfall_mm": 10, "condition": "Cold, foggy mornings"},
            "February": {"temp_high_c": 24, "temp_low_c": 9, "rainfall_mm": 15, "condition": "Cool, pleasant for sightseeing"},
            "March": {"temp_high_c": 30, "temp_low_c": 14, "rainfall_mm": 10, "condition": "Warming up, Holi festival season"},
        },
    }

    city_lower = city.lower()
    month_title = month.strip().title()

    if city_lower in weather_data and month_title in weather_data[city_lower]:
        data = weather_data[city_lower][month_title]
        packing = []
        if data["temp_low_c"] < 10:
            packing.extend(["warm jacket", "layers", "scarf"])
        elif data["temp_low_c"] < 20:
            packing.extend(["light jacket", "layers"])
        else:
            packing.extend(["light clothing", "shorts"])

        if data["rainfall_mm"] > 100:
            packing.extend(["umbrella", "rain jacket", "waterproof shoes"])
        elif data["rainfall_mm"] > 50:
            packing.append("compact umbrella")

        packing.append("comfortable walking shoes")

        return {
            "city": city,
            "month": month_title,
            **data,
            "packing_suggestions": packing,
        }

    return {
        "city": city,
        "month": month_title,
        "temp_high_c": 25,
        "temp_low_c": 15,
        "rainfall_mm": 60,
        "condition": "Typical moderate weather (estimated)",
        "packing_suggestions": ["layers", "comfortable walking shoes", "compact umbrella"],
        "note": f"Exact weather data for {city} in {month_title} not in our database. The agent should use its own knowledge to give accurate advice.",
    }


# ---------------------------------------------------------------------------
# Tool 3: Itinerary Creator
# ---------------------------------------------------------------------------
def create_itinerary(destination: str, days: str, interests: str) -> dict:
    """Create a day-by-day travel itinerary.

    Args:
        destination: The destination city or country, e.g. 'Japan' or 'Junagadh'.
        days: Number of days for the trip as a string, e.g. '5'.
        interests: Comma-separated interests like 'food,temples,hiking'.

    Returns:
        A dict with a day-by-day itinerary including activities and tips.
    """
    days_int = _safe_int(days, 3)
    interests = _safe_str(interests, "sightseeing")

    # Mock activity pools per destination
    activity_pools = {
        "japan": {
            "food": [
                "Tsukiji Outer Market sushi breakfast",
                "Ramen tasting in Shinjuku",
                "Osaka street food tour (takoyaki & okonomiyaki)",
                "Traditional kaiseki dinner",
                "Matcha & wagashi experience in Uji",
            ],
            "temples": [
                "Senso-ji Temple in Asakusa",
                "Fushimi Inari Shrine's 10,000 torii gates",
                "Kinkaku-ji (Golden Pavilion) in Kyoto",
                "Meiji Shrine in Harajuku",
                "Todai-ji Temple in Nara",
            ],
            "nature": [
                "Mount Fuji day trip",
                "Bamboo Grove in Arashiyama",
                "Nara deer park",
                "Hakone hot springs with volcano views",
                "Miyajima Island & floating torii gate",
            ],
            "culture": [
                "Akihabara electronics & anime district",
                "Geisha district walk in Gion",
                "Sumo wrestling tournament",
                "Samurai museum visit",
                "Traditional tea ceremony",
            ],
        },
        "junagadh": {
            "sightseeing": [
                "Uparkot Fort — explore the 2300-year-old fortress",
                "Girnar Hill trek — 10,000 steps to ancient Jain temples",
                "Mahabat Maqbara — stunning Indo-Islamic mausoleum",
                "Ashoka's Rock Edicts — ancient inscriptions from 250 BC",
                "Damodar Kund — sacred lake at the foot of Girnar",
            ],
            "nature": [
                "Gir National Park safari — spot Asiatic lions",
                "Girnar Wildlife Sanctuary trek",
                "Sakkarbaug Zoo — one of India's oldest zoos",
                "Willingdon Dam — sunset views",
                "Tulsi Shyam hot springs day trip",
            ],
            "food": [
                "Try local Gujarati thali at Sankalp or Jay Ambe",
                "Street food at Kalwa Chowk — dabeli, gathiya, fafda",
                "Fresh mango season treats (if visiting Apr-Jun)",
                "Traditional Kathiawadi cuisine dinner",
                "Chai and maska bun at a local chai tapri",
            ],
            "temples": [
                "Girnar Jain Temples — hilltop pilgrimage site",
                "Bhavnath Mahadev Temple at Girnar's base",
                "Narsinh Mehta's Choro — poet-saint memorial",
                "Swaminarayan Temple in town center",
                "Dattatreya Paduka at Girnar summit",
            ],
        },
        "india": {
            "sightseeing": [
                "Visit the iconic landmark of the city",
                "Heritage walking tour of the old quarter",
                "Local museum or gallery visit",
                "Sunset at a scenic viewpoint",
                "Day trip to a nearby historical site",
            ],
            "food": [
                "Local street food tour",
                "Traditional thali lunch",
                "Cooking class for regional cuisine",
                "Night market food exploration",
                "Sweet shop visit for local desserts",
            ],
            "temples": [
                "Visit the main temple or religious site",
                "Attend an aarti ceremony",
                "Explore a heritage step-well or mosque",
                "Meditation session at a peaceful temple",
                "Visit a nearby pilgrimage site",
            ],
            "nature": [
                "Nature trail or park visit",
                "Early morning bird watching",
                "Lake or river boat ride",
                "Wildlife sanctuary day trip",
                "Mountain or hill viewpoint trek",
            ],
        },
        "default": {
            "sightseeing": [
                "Visit the main historical landmark",
                "Walking tour of the old town",
                "Museum of local history & art",
                "Scenic viewpoint at sunset",
                "Day trip to nearby attraction",
            ],
            "food": [
                "Local market food tour",
                "Cooking class with local chef",
                "Fine dining at a top-rated restaurant",
                "Street food exploration",
                "Wine or beverage tasting",
            ],
            "adventure": [
                "Hiking trail in nearby nature",
                "Bike tour of the city",
                "Water sports / boat trip",
                "Local festival or event",
                "Sunrise excursion",
            ],
        },
    }

    dest_lower = destination.lower()
    interest_list = [i.strip().lower() for i in interests.split(",") if i.strip().lower() not in ("null", "none", "")]
    if not interest_list:
        interest_list = ["sightseeing"]

    # Pick activity pool — try exact match, then partial match, then default
    pool = None
    if dest_lower in activity_pools:
        pool = activity_pools[dest_lower]
    else:
        for key in activity_pools:
            if key in dest_lower or dest_lower in key:
                pool = activity_pools[key]
                break
    if pool is None:
        pool = activity_pools["default"]

    itinerary = []
    activity_idx = {}

    for day_num in range(1, min(days_int, 14) + 1):
        day_activities = []
        for interest in interest_list:
            category = interest if interest in pool else list(pool.keys())[0]
            idx = activity_idx.get(category, 0)
            activities = pool.get(category, list(pool.values())[0])
            if idx < len(activities):
                day_activities.append(activities[idx])
                activity_idx[category] = idx + 1

        itinerary.append({
            "day": day_num,
            "theme": f"Day {day_num}: {', '.join(interest_list[:2]).title()} Focus",
            "activities": day_activities if day_activities else ["Free exploration day — discover hidden gems!"],
            "tip": _get_day_tip(day_num, days_int),
        })

    return {
        "destination": destination,
        "total_days": days_int,
        "itinerary": itinerary,
    }


def _get_day_tip(day_num: int, total_days: int) -> str:
    """Return a contextual tip based on the day number."""
    if day_num == 1:
        return "Take it easy today — adjust to the time zone and explore the neighborhood."
    elif day_num == total_days:
        return "Leave time for last-minute souvenir shopping and getting to the airport."
    elif day_num == total_days // 2:
        return "Consider a rest day or spa visit to recharge for the second half of your trip."
    else:
        return "Start early to beat the crowds at popular attractions."


# ---------------------------------------------------------------------------
# Tool 4: Budget Estimator
# ---------------------------------------------------------------------------
def estimate_budget(destination: str, days: str, travel_style: str = "moderate") -> dict:
    """Estimate a travel budget breakdown.

    Args:
        destination: The destination city or country, e.g. 'Japan' or 'Junagadh'.
        days: Number of days for the trip as a string, e.g. '5'.
        travel_style: One of 'budget', 'moderate', or 'luxury'.

    Returns:
        A dict with itemized daily and total cost estimates in USD.
    """
    days_int = _safe_int(days, 3)
    travel_style = _safe_str(travel_style, "moderate")

    # Cost multipliers by style
    style_multipliers = {
        "budget": 0.6,
        "moderate": 1.0,
        "luxury": 2.2,
    }

    # Base daily costs (moderate style, USD)
    base_costs = {
        "japan": {"accommodation": 100, "food": 40, "transport": 20, "activities": 30, "misc": 15},
        "italy": {"accommodation": 90, "food": 45, "transport": 15, "activities": 25, "misc": 15},
        "france": {"accommodation": 110, "food": 50, "transport": 18, "activities": 28, "misc": 15},
        "thailand": {"accommodation": 30, "food": 15, "transport": 8, "activities": 12, "misc": 5},
        "peru": {"accommodation": 35, "food": 15, "transport": 10, "activities": 15, "misc": 5},
        "iceland": {"accommodation": 140, "food": 55, "transport": 30, "activities": 40, "misc": 20},
        "india": {"accommodation": 25, "food": 10, "transport": 8, "activities": 10, "misc": 5},
        "junagadh": {"accommodation": 20, "food": 8, "transport": 5, "activities": 8, "misc": 3},
        "spain": {"accommodation": 80, "food": 40, "transport": 12, "activities": 20, "misc": 10},
        "morocco": {"accommodation": 30, "food": 12, "transport": 8, "activities": 12, "misc": 5},
        "new zealand": {"accommodation": 110, "food": 45, "transport": 25, "activities": 35, "misc": 15},
    }

    dest_lower = destination.lower()
    style_lower = travel_style.lower()
    multiplier = style_multipliers.get(style_lower, 1.0)

    # Try exact match, then partial match, then default
    costs = None
    if dest_lower in base_costs:
        costs = base_costs[dest_lower]
    else:
        for key in base_costs:
            if key in dest_lower or dest_lower in key:
                costs = base_costs[key]
                break
    if costs is None:
        costs = {"accommodation": 80, "food": 35, "transport": 15, "activities": 20, "misc": 10}

    daily_breakdown = {}
    daily_total = 0
    for category, base_amount in costs.items():
        adjusted = round(base_amount * multiplier)
        daily_breakdown[category] = adjusted
        daily_total += adjusted

    # One-time costs
    one_time = {
        "international_flight_estimate": _estimate_flight(dest_lower, style_lower),
        "travel_insurance": round(days_int * 8 * multiplier),
        "visa_fees": _estimate_visa(dest_lower),
    }

    total = daily_total * days_int + sum(one_time.values())

    return {
        "destination": destination,
        "travel_style": style_lower,
        "days": days_int,
        "currency": "USD",
        "daily_breakdown": daily_breakdown,
        "daily_total": daily_total,
        "one_time_costs": one_time,
        "trip_total_estimate": total,
        "savings_tips": _get_savings_tips(style_lower),
    }


def _estimate_flight(destination: str, style: str) -> int:
    """Estimate round-trip flight cost."""
    base_flights = {
        "japan": 900, "italy": 700, "france": 650, "thailand": 750,
        "peru": 500, "iceland": 550, "india": 0, "junagadh": 0,
        "spain": 600, "morocco": 500, "new zealand": 1100,
    }
    base = base_flights.get(destination, 800)
    if style == "budget":
        return round(base * 0.7)
    elif style == "luxury":
        return round(base * 2.5)
    return base


def _estimate_visa(destination: str) -> int:
    """Estimate visa fees."""
    visa_costs = {
        "japan": 0, "italy": 0, "france": 0, "thailand": 0,
        "peru": 0, "iceland": 0, "india": 0, "junagadh": 0,
        "spain": 0, "morocco": 0, "new zealand": 0,
    }
    return visa_costs.get(destination, 50)


def _get_savings_tips(style: str) -> List[str]:
    """Return savings tips based on travel style."""
    tips = {
        "budget": [
            "Book hostels or guesthouses instead of hotels",
            "Eat at local markets and street food stalls",
            "Use public transportation instead of taxis",
            "Visit free attractions and walking tours",
            "Travel during shoulder season for lower prices",
        ],
        "moderate": [
            "Mix mid-range hotels with occasional splurge stays",
            "Book activities in advance for early-bird discounts",
            "Use city passes for bundled attraction tickets",
            "Eat lunch at restaurants (cheaper than dinner) and cook some meals",
        ],
        "luxury": [
            "Book luxury hotels through rewards programs for upgrades",
            "Consider a travel agent for curated experiences",
            "Travel during shoulder season for availability without peak prices",
        ],
    }
    return tips.get(style, tips["moderate"])
