"""
Episode 2 – Harness Engineering (AI Engineering తెలుగు)
Ep 1 Trip Agent + HARNESS  →  Agent = Model + Harness

Harness లో 6 భాగాలు (ఈ file లో ప్రతి ఒక్కటీ ఉంది):
  1. Limits      – MAX_STEPS, MAX_TOOL_CALLS
  2. Validation  – tool inputs check, తప్పుంటే error ని model కి తిరిగి
  3. Approval    – book_ticket లాంటి risky tool కి human "yes" తప్పనిసరి
  4. Retries     – flaky API fail అయితే మళ్ళీ try (backoff తో)
  5. Tracing     – ప్రతి step trace.jsonl లో log
  6. Checks      – final answer లో total సరైనదా అని code verify

Run:
    pip install anthropic
    export ANTHROPIC_API_KEY="your-key"
    python harness_trip_agent.py
"""
import json
import random
import time
from datetime import datetime

import anthropic

client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"

# ── 1. LIMITS ─────────────────────────────────────────────────
MAX_STEPS = 8
MAX_TOOL_CALLS = 10
TRACE_FILE = "trace.jsonl"
RISKY_TOOLS = {"book_ticket"}


# ── TOOLS (Ep 1 నుంచి + కొత్తగా book_ticket) ─────────────────
def search_trains(from_city: str, to_city: str, date: str) -> list:
    if random.random() < 0.3:                      # real APIs కొన్నిసార్లు fail అవుతాయి
        raise TimeoutError("Train API timeout")
    return [
        {"train": "Demo Express A", "depart": "17:30", "sleeper_fare": 420},
        {"train": "Demo Express B", "depart": "18:05", "sleeper_fare": 445},
    ]


def get_weather(city: str, date: str) -> dict:
    return {"city": city, "date": date, "temp_c": 31, "condition": "Sunny"}


def calculate_budget(people: int, train_fare: int, hotel_per_night: int,
                     nights: int, food_per_day: int, days: int) -> dict:
    travel = people * train_fare * 2
    hotel = hotel_per_night * nights
    food = people * food_per_day * days
    return {"travel": travel, "hotel": hotel, "food": food, "total": travel + hotel + food}


def book_ticket(train: str, people: int) -> dict:
    return {"status": "BOOKED (demo)", "train": train, "people": people, "pnr": "DEMO123456"}


TOOL_FUNCTIONS = {f.__name__: f for f in (search_trains, get_weather, calculate_budget, book_ticket)}


def _schema(props: dict, required: list) -> dict:
    return {"type": "object", "properties": props, "required": required}


S, I = {"type": "string"}, {"type": "integer"}
TOOLS = [
    {"name": "search_trains", "description": "Search trains between two cities. Fares in INR per person.",
     "input_schema": _schema({"from_city": S, "to_city": S, "date": S}, ["from_city", "to_city", "date"])},
    {"name": "get_weather", "description": "Weather forecast for a city on a date.",
     "input_schema": _schema({"city": S, "date": S}, ["city", "date"])},
    {"name": "calculate_budget", "description": "Total trip cost in INR. Always use this for money math.",
     "input_schema": _schema({"people": I, "train_fare": I, "hotel_per_night": I, "nights": I,
                              "food_per_day": I, "days": I},
                             ["people", "train_fare", "hotel_per_night", "nights", "food_per_day", "days"])},
    {"name": "book_ticket", "description": "Book train tickets. Needs human approval.",
     "input_schema": _schema({"train": S, "people": I}, ["train", "people"])},
]

SYSTEM = (
    "You are a careful trip-planning agent for Indian families. Use tools for all data and money math. "
    "If a tool returns an error, fix your inputs and try again. "
    "End with the plan, the budget table, and the exact total in the form 'TOTAL: ₹<number>'."
)


# ── 2. VALIDATION ─────────────────────────────────────────────
def validate(name: str, args: dict) -> str | None:
    """తప్పు ఉంటే error message ఇస్తుంది, సరిగ్గా ఉంటే None."""
    if name in ("calculate_budget", "book_ticket") and not 1 <= args.get("people", 0) <= 20:
        return "people must be between 1 and 20"
    if name == "calculate_budget":
        for key in ("train_fare", "hotel_per_night", "nights", "food_per_day", "days"):
            if args.get(key, -1) < 0:
                return f"{key} cannot be negative"
        if args["days"] < args["nights"]:
            return "days must be >= nights"
    return None


# ── 3. APPROVAL ───────────────────────────────────────────────
def ask_human(name: str, args: dict) -> bool:
    answer = input(f"\n⚠️  Agent wants to run {name}({args}). Allow? [y/N] ")
    return answer.strip().lower() == "y"


# ── 4. RETRIES ────────────────────────────────────────────────
def run_with_retry(fn, args: dict, attempts: int = 3):
    for i in range(1, attempts + 1):
        try:
            return fn(**args)
        except (TimeoutError, ConnectionError) as e:
            if i == attempts:
                raise
            wait = 0.5 * 2 ** (i - 1)                 # 0.5s, 1s, 2s…
            trace("retry", tool=fn.__name__, attempt=i, error=str(e), wait=wait)
            time.sleep(wait)


# ── 5. TRACING ────────────────────────────────────────────────
def trace(event: str, **data):
    with open(TRACE_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"),
                            "event": event, **data}, ensure_ascii=False) + "\n")


def execute_tool(name: str, args: dict, approve=ask_human) -> dict:
    if name not in TOOL_FUNCTIONS:
        return {"error": f"unknown tool {name}"}
    problem = validate(name, args)
    if problem:
        trace("blocked", tool=name, reason=problem)
        return {"error": problem}
    if name in RISKY_TOOLS and not approve(name, args):
        trace("denied", tool=name)
        return {"error": "human denied this action"}
    try:
        result = run_with_retry(TOOL_FUNCTIONS[name], args)
    except Exception as e:  # noqa: BLE001 – model కి error చెప్పి, crash కాకుండా
        trace("tool_failed", tool=name, error=str(e))
        return {"error": f"{name} failed: {e}"}
    trace("tool_ok", tool=name, args=args, result=result)
    return result


# ── 6. CHECKS ─────────────────────────────────────────────────
def check_answer(answer: str, last_budget: dict | None) -> list[str]:
    issues = []
    if last_budget is None:
        issues.append("calculate_budget was never called")
    elif f"TOTAL: ₹{last_budget['total']:,}" not in answer and f"TOTAL: ₹{last_budget['total']}" not in answer:
        issues.append(f"answer total does not match tool total ₹{last_budget['total']}")
    return issues


# ── THE HARNESSED LOOP ────────────────────────────────────────
def run_agent(goal: str, approve=ask_human) -> str:
    trace("start", goal=goal)
    messages = [{"role": "user", "content": goal}]
    tool_calls, last_budget = 0, None

    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(model=MODEL, max_tokens=2000, system=SYSTEM,
                                          tools=TOOLS, messages=messages)
        trace("model", step=step, stop_reason=response.stop_reason,
              input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens)
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            issues = check_answer(answer, last_budget)
            trace("finish", issues=issues)
            if issues:
                answer += "\n\n🔎 Harness check: " + "; ".join(issues)
            return answer

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            tool_calls += 1
            if tool_calls > MAX_TOOL_CALLS:
                trace("stopped", reason="tool call limit")
                return "⛔ Tool call limit reached – harness stopped the agent."
            print(f"🔧 Step {step}: {block.name}({json.dumps(block.input, ensure_ascii=False)})")
            output = execute_tool(block.name, block.input, approve)
            print(f"   ↳ {output}")
            if block.name == "calculate_budget" and "total" in output:
                last_budget = output
            results.append({"type": "tool_result", "tool_use_id": block.id,
                            "content": json.dumps(output, ensure_ascii=False),
                            "is_error": "error" in output})
        messages.append({"role": "user", "content": results})

    trace("stopped", reason="step limit")
    return "⛔ Step limit reached – harness stopped the agent."


if __name__ == "__main__":
    goal = ("Hyderabad నుంచి Tirupati కి 4 మంది family trip plan చెయ్యి. December 20 బయలుదేరి, 2 nights. "
            "Hotel ₹2,500/night, food ₹400/person/day, sleeper class. Budget సరిపోతే Demo Express A book చెయ్యి.")
    print(run_agent(goal))
    print(f"\n📜 Trace saved to {TRACE_FILE}")
