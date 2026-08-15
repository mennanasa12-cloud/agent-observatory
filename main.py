import asyncio
import json
from typing import AsyncGenerator, Dict, Any, List
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# LangGraph & LangChain imports
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

# ------------------------------------------------------------------
# 1. DEFINE TOOLS
# ------------------------------------------------------------------
@tool
def get_weather(city: str) -> Dict[str, Any]:
    """Get current weather for a city."""
    return {"city": city, "temperature": 32, "condition": "Sunny", "humidity": "45%"}

@tool
def calculator(expression: str) -> Dict[str, Any]:
    """Calculate math expressions."""
    try:
        # Basic safe eval
        allowed = set("0123456789+-*/(). ")
        if not all(c in allowed for c in expression):
            return {"error": "Invalid characters in expression"}
        result = eval(expression)
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"error": str(e)}

@tool
def get_stock_price(symbol: str) -> Dict[str, Any]:
    """Fetch stock ticker info."""
    return {"symbol": symbol.upper(), "price": 224.50, "currency": "USD", "change": "+1.85%"}

@tool
def search_web(query: str) -> Dict[str, Any]:
    """Search for recent news or information."""
    return {
        "query": query,
        "results": [
            "NASA announces new Artemis lunar mission timeline",
            "James Webb Telescope discovers high-redshift galaxy"
        ]
    }

tools = [get_weather, calculator, get_stock_price, search_web]
tools_by_name = {t.name: t for t in tools}

# ------------------------------------------------------------------
# 2. BUILD LANGGRAPH WORKFLOW
# ------------------------------------------------------------------
class AgentState(BaseModel):
    messages: List[Dict[str, Any]] = []

def agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Simplified Agent Router logic (simulated or LLM based)."""
    messages = state.get("messages", [])
    last_msg = messages[-1]["content"] if messages else ""
    lower = last_msg.lower()

    # Rule-based tool decision mapping (Replace with LLM bind_tools in production)
    if "weather" in lower or "cairo" in lower:
        return {"tool_call": {"name": "get_weather", "args": {"city": "Cairo"}}}
    elif any(op in lower for op in ["*", "+", "/", "-"]) or "calculate" in lower or "250" in lower:
        return {"tool_call": {"name": "calculator", "args": {"expression": "250 * 17"}}}
    elif "stock" in lower or "apple" in lower or "aapl" in lower:
        return {"tool_call": {"name": "get_stock_price", "args": {"symbol": "AAPL"}}}
    elif "nasa" in lower or "news" in lower or "search" in lower:
        return {"tool_call": {"name": "search_web", "args": {"query": last_msg}}}
    else:
        return {"final_response": f"I processed your request: '{last_msg}'."}

# Build StateGraph
workflow = StateGraph(Dict[str, Any])
workflow.add_node("agent", agent_node)
workflow.add_edge(START, "agent")
workflow.add_edge("agent", END)
graph = workflow.compile()

# ------------------------------------------------------------------
# 3. FASTAPI SERVER & SSE STREAMING
# ------------------------------------------------------------------
app = FastAPI(title="LangGraph Agent Observability API")

class ChatPayload(BaseModel):
    message: str

@app.post("/api/chat/stream")
async def chat_stream(payload: ChatPayload):
    """Streams execution events matching frontend schema via Server-Sent Events (SSE)."""
    
    async def event_generator() -> AsyncGenerator[str, None]:
        user_prompt = payload.message

        # Event 1: Agent Started
        yield format_sse("agent_start", {
            "node": "Agent",
            "title": "Agent Started",
            "desc": "Initializing LangGraph state & routing query.",
            "explanation": "State graph started. Inspecting user input messages.",
            "inputState": {"messages": [{"role": "user", "content": user_prompt}]},
            "outputState": {"status": "routing"},
            "duration": 400
        })
        await asyncio.sleep(0.4)

        # Execute Graph Node
        state = {"messages": [{"role": "user", "content": user_prompt}]}
        node_result = agent_node(state)

        # Check if tool call decision was made
        if "tool_call" in node_result:
            tool_info = node_result["tool_call"]
            tool_name = tool_info["name"]
            tool_args = tool_info["args"]

            # Event 2: Decision
            yield format_sse("decision", {
                "node": "Decision",
                "title": "Tool Needed Decision",
                "desc": f"Agent selected tool: '{tool_name}'",
                "explanation": f"Evaluation engine decided tool execution is required.",
                "inputState": {"user_prompt": user_prompt},
                "outputState": {"action": "call_tool", "tool": tool_name},
                "duration": 400
            })
            await asyncio.sleep(0.4)

            # Event 3: Tool Call
            yield format_sse("tool_call", {
                "node": tool_name,
                "title": f"Tool Call: {tool_name}",
                "args": tool_args,
                "explanation": f"Invoking tool {tool_name} with parameters.",
                "inputState": {"tool": tool_name, "args": tool_args},
                "outputState": {"status": "executing"},
                "duration": 800
            })
            await asyncio.sleep(0.8)

            # Execute actual python tool function
            tool_func = tools_by_name[tool_name]
            result_data = tool_func.invoke(tool_args)

            # Event 4: Tool Result
            yield format_sse("tool_result", {
                "node": tool_name,
                "title": f"Tool Result ({tool_name})",
                "result": result_data,
                "explanation": "Tool execution completed. Observations returned to graph.",
                "inputState": {"args": tool_args},
                "outputState": result_data,
                "duration": 500
            })
            await asyncio.sleep(0.5)

            # Event 5: Agent Continue
            yield format_sse("agent_continue", {
                "node": "Agent",
                "title": "Agent Processing Result",
                "desc": "Synthesizing tool output into final answer.",
                "explanation": "Agent formatting tool observation response.",
                "inputState": {"tool_result": result_data},
                "outputState": {"status": "generating_response"},
                "duration": 400
            })
            await asyncio.sleep(0.4)

            # Generate Final Output
            if tool_name == "get_weather":
                final_text = f"The current weather in {result_data['city']} is {result_data['temperature']}°C and {result_data['condition'].lower()}."
            elif tool_name == "calculator":
                final_text = f"The result of {tool_args['expression']} is {result_data['result']}."
            elif tool_name == "get_stock_price":
                final_text = f"{result_data['symbol']} stock is currently trading at ${result_data['price']} ({result_data['change']})."
            else:
                final_text = f"Search results for '{tool_args['query']}':\n- " + "\n- ".join(result_data["results"])

        else:
            final_text = node_result.get("final_response", "Request completed.")

        # Event 6: Final Response
        yield format_sse("final_response", {
            "node": "Final Response",
            "title": "Completed",
            "response": final_text,
            "explanation": "Agent complete. Final response sent to user.",
            "inputState": {"text": final_text},
            "outputState": {"status": "complete"},
            "duration": 200
        })

    return StreamingResponse(event_generator(), media_type="text/event-stream")

def format_sse(event_type: str, data: Dict[str, Any]) -> str:
    data["type"] = event_type
    return f"data: {json.dumps(data)}\n\n"

# Serve Frontend HTML
@app.get("/", response_class=HTMLResponse)
async def get_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)