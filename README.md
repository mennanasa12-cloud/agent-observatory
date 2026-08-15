# Agent Observatory

Agent Observatory — an observability playground for agentic AI workflows built with LangGraph and FastAPI. Visualize agent decisions, tool calls, and streaming execution in real time.

Repository: https://github.com/mennanasa12-cloud/agent-observatory

---

Features
- Live SSE-backed visualization of agent execution flows.
- Tool calling examples: weather, calculator, stocks, web search.
- FastAPI backend with a lightweight frontend UI.
- Notebook examples demonstrating LangGraph workflows.

Why this belongs on your CV
- Demonstrates full-stack ML engineering: model orchestration, tooling, and observability.
- Shows experience with LangGraph, LangChain, FastAPI, and frontend integration.
- Includes notebooks, reproducible environment, and a deployable local server.

Quickstart

1. Create and activate a Python venv (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Run the server locally:

```powershell
python main.py
# or
uvicorn main:app --reload
```

3. Open http://127.0.0.1:8000 to see the UI and test the chatbot.

Capture high-quality screenshots (automated)

Install Playwright and run the helper to capture screenshots used in this README:

```powershell
pip install playwright
playwright install
python scripts/capture_screenshots.py
```

Files you may find useful
- `main.py` — FastAPI server and SSE endpoints.
- `index.html` — Frontend UI for visualization and chat.
- `*.ipynb` — Notebooks demonstrating LangGraph usage.

Contributing
See `CONTRIBUTING.md` for guidelines to improve the repo.

License
This project is available under the MIT License — see `LICENSE`.
