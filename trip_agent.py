"""
Episode 1 – Agentic AI సింపుల్ గా తెలుగులో
Tirupati Trip Planner Agent – from scratch (no framework)

Run:
    pip install anthropic
    export ANTHROPIC_API_KEY="your-key"
    python trip_agent.py
"""
import json
import anthropic

client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"
MAX_STEPS = 8  # guardrail: agent ఎప్పటికీ loop లో తిరగకుండా


# ---------------------------------------------------------------
# 1) TOOLS – agent కి ఇచ్చే "చేతులు" (demo కోసం mock data)
# ---------------------------------------------------------------
def get_weather(city: str, date: str) -> dict:
    data = {
        "tirupati": {"temp_c": 31, "condition": "Sunny", "rain_chance": "10%"},
        "hyderabad": {"temp_c": 27, "condition": "Partly cloudy", "rain_chance": "20%"},
    }
    return {"city": city, "date": date, **data.get(city.lower(), {"temp_c": 29, "condition": "Clear", "rain_chance": "15%"})}


def search_trains(from_city: str, to_city: str, date: str) -> list:
    return [
        # Demo data only – real app లో IRCTC / train API connect చేయాలి
        {"train": "Demo Express A", "depart": "17:30", "arrive": "05:10", "sleeper_fare": 420, "ac3_fare": 1120},
        {"train": "Demo Express B", "depart": "18:05", "arrive": "06:20", "sleeper_fare": 445, "ac3_fare": 1180},
    ]


def calculate_budget(people: int, train_fare: int, hotel_per_night: int, nights: int, food_per_day: int, days: int) -> dict:
    travel = people * train_fare * 2          # up + down
    hotel = hotel_per_night * nights
    food = people * food_per_day * days
    total = travel + hotel + food
    return {"travel": travel, "hotel": hotel, "food": food, "total": total}


TOOL_FUNCTIONS = {
    "get_weather": get_weather,
    "search_trains": search_trains,
    "calculate_budget": calculate_budget,
}

# ---------------------------------------------------------------
# 2) TOOL DESCRIPTIONS – LLM కి ఏ tool ఎప్పుడు వాడాలో చెప్పే menu
# ---------------------------------------------------------------
TOOLS = [
    {
        "name": "get_weather",
        "description": "Get the weather forecast for a city on a date.",
        "input_schema": {
            "type": "object",
            "properties": {"city": {"type": "string"}, "date": {"type": "string"}},
            "required": ["city", "date"],
        },
    },
    {
        "name": "search_trains",
        "description": "Search trains between two cities on a date. Returns fares in INR per person.",
        "input_schema": {
            "type": "object",
            "properties": {
                "from_city": {"type": "string"},
                "to_city": {"type": "string"},
                "date": {"type": "string"},
            },
            "required": ["from_city", "to_city", "date"],
        },
    },
    {
        "name": "calculate_budget",
        "description": "Calculate total trip cost in INR. Always use this for money math.",
        "input_schema": {
            "type": "object",
            "properties": {
                "people": {"type": "integer"},
                "train_fare": {"type": "integer", "description": "one-way fare per person"},
                "hotel_per_night": {"type": "integer"},
                "nights": {"type": "integer"},
                "food_per_day": {"type": "integer", "description": "per person"},
                "days": {"type": "integer"},
            },
            "required": ["people", "train_fare", "hotel_per_night", "nights", "food_per_day", "days"],
        },
    },
]

SYSTEM = (
    "You are a helpful trip-planning agent for Indian families. "
    "Use tools to get real data; never guess fares or do money math yourself. "
    "Finish with a short day-by-day plan and the budget table."
)


# ---------------------------------------------------------------
# 3) AGENT LOOP – Think → Act → Observe → Repeat
# ---------------------------------------------------------------
def run_agent(goal: str) -> str:
    messages = [{"role": "user", "content": goal}]

    for step in range(1, MAX_STEPS + 1):
        # THINK: LLM next step నిర్ణయిస్తుంది
        response = client.messages.create(
            model=MODEL, max_tokens=2000, system=SYSTEM, tools=TOOLS, messages=messages
        )
        messages.append({"role": "assistant", "content": response.content})

        # Goal పూర్తయితే – final answer
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")

        # ACT + OBSERVE: tool run చేసి result తిరిగి ఇవ్వడం
        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"🔧 Step {step}: {block.name}({json.dumps(block.input, ensure_ascii=False)})")
                output = TOOL_FUNCTIONS[block.name](**block.input)
                print(f"   ↳ {output}")
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(output)})
        messages.append({"role": "user", "content": results})

    return "⚠️ Step limit reached – goal పూర్తి కాలేదు."


if __name__ == "__main__":
    goal = (
        "Hyderabad నుంచి Tirupati కి 4 మంది family trip plan చెయ్యి. "
        "December 20 బయలుదేరి, 2 nights stay. Hotel ₹2,500/night, food ₹400/person/day. "
        "Sleeper class train. మొత్తం budget ₹10,000 లోపల వస్తుందా?"
    )
    print(run_agent(goal))
