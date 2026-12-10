# AI Engineering తెలుగు 🤖

Code for the **AI Engineering తెలుగు** YouTube series by **CodeAndAgentsLab**: hands-on AI engineering in simple Telugu, one real project per episode.

📺 **YouTube playlist:** [[PLAYLIST LINK]](https://www.youtube.com/@CodeAndAgentsLab)

---

## Episodes

| # | Topic | What you build | Folder | Video |
|---|-------|----------------|--------|-------|
| 1 | Agentic AI సింపుల్ గా | Tirupati Trip Planner Agent, from scratch (no framework) | [`ep01-agentic-ai`](ep01-agentic-ai/) | [EP1 LINK] |
| 2 | Harness Engineering | The Ep 1 agent, made production-ready: limits, validation, approval, retries, tracing, checks + tests | [`ep02-harness-engineering`](ep02-harness-engineering/) | [EP2 LINK] |
| 3 | Python for AI Engineers | Monthly Expense Analyzer + AI saving tips | [`ep03-python-for-ai`](ep03-python-for-ai/) | [EP3 LINK] |
| 4 | RAG — మీ Document తో Chat | Health insurance policy Q&A bot with source citations | [`ep04-rag`](ep04-rag/) | [EP4 LINK] |

More episodes are coming: MCP, context engineering, multi-agent systems, evals, local LLMs and more.

---

## Quick start

You need **Python 3.10 or newer** and an **Anthropic API key**.

```bash
# 1. Clone the repo
git clone https://github.com/<your-username>/ai-engineering-telugu.git
cd ai-engineering-telugu

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install everything
pip install -r requirements.txt

# 4. Set your API key (never put it in code!)
export ANTHROPIC_API_KEY="your-key"     # Windows (cmd): set ANTHROPIC_API_KEY=your-key
                                         # Windows (PowerShell): $env:ANTHROPIC_API_KEY="your-key"

# 5. Run an episode
cd ep01-agentic-ai
python trip_agent.py
```

Each episode folder has its own README with the exact steps and the output you should see.

> 💡 Ep 3 and Ep 4 also run **without** an API key: they skip the AI step and show the rest.

## Run the tests

```bash
cd ep02-harness-engineering && pytest -q    # 7 passed
cd ../ep04-rag && pytest -q                 # 6 passed
```

The tests use a fake model, so they cost nothing and give the same result every time.

---

## Repo structure

```
ai-engineering-telugu/
├── ep01-agentic-ai/           trip_agent.py
├── ep02-harness-engineering/  harness_trip_agent.py, test_harness.py
├── ep03-python-for-ai/        expense_analyzer.py, expenses.csv
├── ep04-rag/                  rag_policy_bot.py, policy.txt, test_rag.py
├── requirements.txt
├── .env.example
└── .gitignore
```

## Notes

- The model name is set as `MODEL = "claude-sonnet-5-5"` (or inline in `messages.create`). Change it if you want a different Claude model.
- Train data, weather and the insurance policy are **demo data**, not real IRCTC, weather or insurer data.
- AI answers change a little on every run; that's normal.

## Contributing

Found a bug or have an idea for the next episode? Open an issue or comment on the video 🙏

## License

MIT. Use it, learn from it, build on it. (Add a `LICENSE` file if you publish this.)

---

🔔 **Subscribe to https://www.youtube.com/@CodeAndAgentsLab for AI engineering in Telugu.**
