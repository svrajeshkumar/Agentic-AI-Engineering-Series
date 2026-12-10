"""
Ep 2 – Evals: harness పని చేస్తోందా అని automatic tests.
Run:  pip install pytest  &&  pytest -q test_harness.py
(Real API call లేదు – model ని fake చేస్తాం.)
"""
import os
import types

os.environ.setdefault("ANTHROPIC_API_KEY", "test")
import harness_trip_agent as h  # noqa: E402

B = lambda **k: types.SimpleNamespace(**k)  # noqa: E731
USAGE = B(input_tokens=100, output_tokens=50)


def fake_model(script):
    class M:
        def create(self, **_):
            return script.pop(0)
    return types.SimpleNamespace(messages=M())


def tool(name, args, i="t"):
    return B(stop_reason="tool_use", usage=USAGE, content=[B(type="tool_use", id=i, name=name, input=args)])


def final(text):
    return B(stop_reason="end_turn", usage=USAGE, content=[B(type="text", text=text)])


GOOD = {"people": 4, "train_fare": 420, "hotel_per_night": 2500, "nights": 2, "food_per_day": 400, "days": 3}


def test_budget_math():
    assert h.calculate_budget(**GOOD)["total"] == 13160


def test_validation_blocks_bad_input():
    assert h.validate("calculate_budget", {**GOOD, "people": 0}) == "people must be between 1 and 20"
    assert h.validate("calculate_budget", {**GOOD, "days": 1}) == "days must be >= nights"
    assert h.validate("calculate_budget", GOOD) is None


def test_risky_tool_needs_approval():
    out = h.execute_tool("book_ticket", {"train": "Demo Express A", "people": 4}, approve=lambda *_: False)
    assert out == {"error": "human denied this action"}


def test_retry_recovers_from_timeout(monkeypatch):
    calls = {"n": 0}

    def flaky(**_):
        calls["n"] += 1
        if calls["n"] < 3:
            raise TimeoutError("boom")
        return "ok"
    flaky.__name__ = "flaky"
    monkeypatch.setattr(h.time, "sleep", lambda _: None)
    assert h.run_with_retry(flaky, {}) == "ok" and calls["n"] == 3


def test_check_catches_wrong_total(monkeypatch):
    h.client = fake_model([tool("calculate_budget", GOOD), final("Plan ready. TOTAL: ₹12,000")])
    assert "does not match" in h.run_agent("trip", approve=lambda *_: True)


def test_correct_total_passes():
    h.client = fake_model([tool("calculate_budget", GOOD), final("Over budget. TOTAL: ₹13,160")])
    assert "Harness check" not in h.run_agent("trip", approve=lambda *_: True)


def test_step_limit_stops_loop(monkeypatch):
    monkeypatch.setattr(h, "MAX_STEPS", 3)
    h.client = fake_model([tool("get_weather", {"city": "Tirupati", "date": "d"}, str(i)) for i in range(5)])
    assert "Step limit" in h.run_agent("trip")
