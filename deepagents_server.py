"""
LangChain DeepAgents Server

This server demonstrates how to build an AI agent system using LangChain and LangGraph.
It includes:
- A FastAPI server with REST endpoints
- A ReAct-style agent with tools
- LangGraph for state management and orchestration
- Multiple tools for the agent to use
"""

import os
from typing import Annotated, Literal, TypedDict
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages


# ============================================================================
# Configuration
# ============================================================================

class Config:
    """Server configuration"""
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-api-key-here")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 8000))


# ============================================================================
# Tools Definition
# ============================================================================

@tool
def get_current_time() -> str:
    """Get the current date and time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@tool
def calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression.
    
    Args:
        expression: A mathematical expression to evaluate (e.g., "2 + 2 * 3")
    
    Returns:
        The result of the calculation as a string
    """
    try:
        # Safe evaluation of mathematical expressions
        allowed_chars = set("0123456789+-*/.() ")
        if not all(c in allowed_chars for c in expression):
            return "Error: Invalid characters in expression"
        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"Error: {str(e)}"


@tool
def get_weather(city: str) -> str:
    """
    Get the weather for a given city.
    
    Note: This is a mock implementation. In production, you would call a real weather API.
    
    Args:
        city: The name of the city
    
    Returns:
        Weather information as a string
    """
    # Mock weather data
    weather_data = {
        "beijing": "Sunny, 25°C",
        "shanghai": "Cloudy, 22°C",
        "guangzhou": "Rainy, 28°C",
        "shenzhen": "Partly Cloudy, 27°C",
        "new york": "Clear, 20°C",
        "london": "Overcast, 15°C",
        "tokyo": "Sunny, 23°C",
    }
    
    city_lower = city.lower()
    if city_lower in weather_data:
        return f"Weather in {city.title()}: {weather_data[city_lower]}"
    else:
        return f"Weather information not available for {city}. Showing default: Clear, 20°C"


@tool
def search_web(query: str) -> str:
    """
    Search the web for information.
    
    Note: This is a mock implementation. In production, you would use a real search API.
    
    Args:
        query: The search query
    
    Returns:
        Search results as a string
    """
    # Mock search results
    return f"Search results for '{query}':\n1. Example result 1 about {query}\n2. Example result 2 about {query}\n3. Example result 3 about {query}"


tools = [get_current_time, calculator, get_weather, search_web]


# ============================================================================
# Agent State
# ============================================================================

class AgentState(TypedDict):
    """Define the state structure for our agent"""
    messages: Annotated[list, add_messages]


# ============================================================================
# Agent Creation
# ============================================================================

def create_agent():
    """Create the ReAct agent with tools"""
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=Config.OPENAI_API_KEY
    )
    
    agent = create_react_agent(
        model=llm,
        tools=tools,
        state_schema=AgentState
    )
    
    return agent


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="LangChain DeepAgents Server",
    description="An AI agent server built with LangChain and LangGraph",
    version="1.0.0"
)

# Global agent instance
agent = None


@app.on_event("startup")
async def startup_event():
    """Initialize the agent on server startup"""
    global agent
    agent = create_agent()
    print("✓ Agent initialized successfully")


# ============================================================================
# Request/Response Models
# ============================================================================

class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    response: str
    conversation_id: str
    messages: list[dict]


class ToolRequest(BaseModel):
    """Request model for direct tool invocation"""
    tool_name: str
    arguments: dict


class ToolResponse(BaseModel):
    """Response model for tool invocation"""
    tool_name: str
    result: str


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    agent_ready: bool
    tools_available: list[str]


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check server health and agent status"""
    return HealthResponse(
        status="healthy",
        agent_ready=agent is not None,
        tools_available=[t.name for t in tools]
    )


@app.get("/tools", response_model=list[dict])
async def list_tools():
    """List all available tools"""
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "args": tool.args
        }
        for tool in tools
    ]


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message to the agent and get a response.
    
    The agent will automatically decide which tools to use based on your query.
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # Prepare input messages
        input_messages = [{"role": "user", "content": request.message}]
        
        # Run the agent
        config = {"configurable": {"thread_id": request.conversation_id or "default"}}
        response = await agent.ainvoke(
            {"messages": input_messages},
            config=config
        )
        
        # Extract the assistant's response
        messages = response.get("messages", [])
        assistant_message = ""
        
        for msg in reversed(messages):
            if hasattr(msg, 'type') and msg.type == 'ai':
                assistant_message = msg.content
                break
        
        if not assistant_message and messages:
            last_msg = messages[-1]
            assistant_message = getattr(last_msg, 'content', str(last_msg))
        
        return ChatResponse(
            response=assistant_message,
            conversation_id=config["configurable"]["thread_id"],
            messages=[{"role": m.type if hasattr(m, 'type') else 'unknown', "content": m.content} 
                     for m in messages if hasattr(m, 'content')]
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


@app.post("/tools/invoke", response_model=ToolResponse)
async def invoke_tool(request: ToolRequest):
    """
    Directly invoke a specific tool.
    
    Use this endpoint when you want to call a tool directly without going through the agent.
    """
    # Find the requested tool
    selected_tool = None
    for t in tools:
        if t.name == request.tool_name:
            selected_tool = t
            break
    
    if selected_tool is None:
        raise HTTPException(
            status_code=404,
            detail=f"Tool '{request.tool_name}' not found. Available tools: {[t.name for t in tools]}"
        )
    
    try:
        # Invoke the tool
        result = await selected_tool.ainvoke(request.arguments)
        return ToolResponse(
            tool_name=request.tool_name,
            result=str(result)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tool execution error: {str(e)}")


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Welcome to LangChain DeepAgents Server",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "tools": "/tools",
            "chat": "/chat (POST)",
            "invoke_tool": "/tools/invoke (POST)"
        },
        "documentation": "/docs"
    }


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("LangChain DeepAgents Server")
    print("=" * 60)
    print(f"Starting server on {Config.HOST}:{Config.PORT}")
    print(f"Available tools: {[t.name for t in tools]}")
    print(f"API Documentation: http://localhost:{Config.PORT}/docs")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host=Config.HOST,
        port=Config.PORT,
        log_level="info"
    )
