from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from agent import graph
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="AutoStream Agent API")

# Setup CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    thread_id: str
    message: str

class ChatResponse(BaseModel):
    reply: str
    intent: str

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
        
    config = {"configurable": {"thread_id": request.thread_id}}
    
    # We must construct a state for continuous appending
    # With LangGraph add_messages and MemorySaver, we can just pass the latest message
    # The checkpointer will merge it into existing state for this thread.
    state_input = {"messages": [HumanMessage(content=request.message)]}
    
    try:
        result = graph.invoke(state_input, config)
        # The latest output message is at the end of the messages list
        latest_reply = result["messages"][-1].content
        current_intent = result.get("intent", "casual")
        return ChatResponse(reply=latest_reply, intent=current_intent)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
