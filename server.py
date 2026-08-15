import json
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="LangGraph Behind-the-Scenes API")

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static frontend files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/chat")
async def chat_endpoint(request: Request):
    body = await request.json()
    user_message = body.get("message", "")

    async def event_generator():
        # 1. Agent Started
        yield f"data: {json.dumps({'type': 'agent_start', 'node': 'AGENT', 'label': 'Agent Started', 'description': 'Processing user request', 'explanation': 'LangGraph entry node initialized.'})}\n\n"
        await asyncio.sleep(0.8)

        # Simulating Tool Logic (Replace this block with your actual app.stream() or graph.astream_events())
        if "weather" in user_message.lower():
            yield f"data: {json.dumps({'type': 'decision', 'node': 'DECISION', 'label': 'Routing Decision', 'description': 'Decision: get_weather required', 'explanation': 'Conditional edge routed to weather tool.'})}\n\n"
            await asyncio.sleep(0.8)

            yield f"data: {json.dumps({'type': 'tool_call', 'node': 'TOOL', 'label': 'Tool Call: get_weather', 'args': {'city': 'Cairo'}, 'executionTime': '420 ms', 'explanation': 'Invoking tool schema.'})}\n\n"
            await asyncio.sleep(0.8)

            yield f"data: {json.dumps({'type': 'tool_result', 'node': 'TOOL', 'label': 'Tool Result', 'result': {'temperature': 32, 'condition': 'Sunny'}, 'explanation': 'Tool response returned to graph state.'})}\n\n"
            await asyncio.sleep(0.8)

            yield f"data: {json.dumps({'type': 'agent_start', 'node': 'AGENT', 'label': 'Agent Re-activation', 'description': 'Synthesizing output', 'explanation': 'Agent generates final response.'})}\n\n"
            await asyncio.sleep(0.8)

            response_text = "The weather in Cairo is 32°C and sunny."
        else:
            response_text = f"I processed your query: '{user_message}' successfully."

        # Final Response Output
        yield f"data: {json.dumps({'type': 'final_response', 'node': 'END', 'label': 'Completed', 'response': response_text, 'explanation': 'Workflow reached __END__ node.'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)