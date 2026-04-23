import os
from typing import TypedDict, Annotated, Literal, Optional
from pydantic import BaseModel, Field

from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages
from langchain_google_genai import ChatGoogleGenerativeAI

from tools import search_knowledge_base, mock_lead_capture

# Define our State
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    intent: Optional[str]
    lead_info: dict

# Define the structure for intent classification
class IntentClassification(BaseModel):
    intent: Literal["casual", "inquiry", "high_intent"] = Field(
        description="Classify the user's intent. "
                    "'casual' for greetings or small talk. "
                    "'inquiry' for questions about pricing, features, or policies. "
                    "'high_intent' if they want to sign up, buy, or use the product."
    )
    name: Optional[str] = Field(description="The user's extracted name, if provided.")
    email: Optional[str] = Field(description="The user's extracted email, if provided.")
    platform: Optional[str] = Field(description="The user's extracted creator platform (e.g. YouTube, Instagram), if provided.")

def get_llm():
    # Use Gemini flash model. Using tiktoken/OpenAI may be an option, but we align with gemini requirements
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

# Nodes
def classifier_node(state: AgentState):
    llm = get_llm()
    # We use `.with_structured_output` to force the LLM to output our exact classification format
    structured_llm = llm.with_structured_output(IntentClassification)
    
    # We only need the recent context
    system_prompt = SystemMessage(content="You are an intent classifier for AutoStream, an automated video editing SaaS. Analyze the user's latest interactions.")
    
    messages = [system_prompt] + state["messages"]
    
    result: IntentClassification = structured_llm.invoke(messages)
    
    # Update lead info with newly extracted values without overwriting existing ones with None
    current_lead_info = state.get("lead_info", {})
    if result.name: current_lead_info["name"] = result.name
    if result.email: current_lead_info["email"] = result.email
    if result.platform: current_lead_info["platform"] = result.platform
    
    return {
        "intent": result.intent,
        "lead_info": current_lead_info
    }

def casual_node(state: AgentState):
    llm = get_llm()
    system_prompt = SystemMessage(content="You are a friendly AI assistant for AutoStream. Respond warmly to the casual greeting or small talk.")
    response = llm.invoke([system_prompt] + state["messages"])
    return {"messages": [response]}

def inquiry_node(state: AgentState):
    # Bind the RAG tool to the LLM
    llm = get_llm()
    
    # For a simple inquiry node, we'll manually invoke the tool if needed, 
    # or just use a standard tool calling loop. 
    # Since we want to ensure tool usage, we can bind it.
    llm_with_tools = llm.bind_tools([search_knowledge_base])
    
    system_prompt = SystemMessage(content="""You are the AutoStream Support Agent. 
You MUST use the `search_knowledge_base` tool to find accurate information about pricing, features, and policies. 
Answer the user's question clearly based ONLY on the tool's output. Do not hallucinate.""")
    
    messages = [system_prompt] + state["messages"]
    response = llm_with_tools.invoke(messages)
    
    # If the LLM decided to call the tool
    if response.tool_calls:
        # We manually execute the tool to keep this node simple without a full ReAct subgraph
        tool_call = response.tool_calls[0]
        query = tool_call["args"].get("query")
        
        # Execute tool
        tool_output = search_knowledge_base.invoke({"query": query})
        
        # Add tool context and get final answer
        tool_msg = AIMessage(content="", tool_calls=[tool_call])
        tool_response_msg = {
            "role": "tool",
            "name": tool_call["name"],
            "content": tool_output,
            "tool_call_id": tool_call["id"]
        }
        
        final_response = llm.invoke([system_prompt] + state["messages"] + [response, tool_response_msg])
        return {"messages": [final_response]}
    
    return {"messages": [response]}

def lead_capture_node(state: AgentState):
    llm = get_llm()
    lead_info = state.get("lead_info", {})
    
    missing_fields = []
    for field in ["name", "email", "platform"]:
        if not lead_info.get(field):
            missing_fields.append(field)
            
    if missing_fields:
        # We need to ask for the missing fields
        fields_str = ", ".join(missing_fields)
        system_prompt = SystemMessage(content=f"The user wants to try or buy AutoStream. You need to collect their: {fields_str}. Ask them politely for this missing information.")
        response = llm.invoke([system_prompt] + state["messages"])
        return {"messages": [response]}
    else:
        # We have all details! Trigger the tool.
        tool_response = mock_lead_capture.invoke({
            "name": lead_info["name"],
            "email": lead_info["email"],
            "platform": lead_info["platform"]
        })
        
        # Let the user know
        msg = AIMessage(content=f"Awesome! I've successfully collected your info and our team will prepare your trial. {tool_response}")
        # Clear lead info so we don't keep firing if the conversation continues, or keep it.
        return {"messages": [msg], "lead_info": {}}

# Routing function
def route_intent(state: AgentState):
    intent = state.get("intent", "casual")
    if intent == "casual":
        return "casual"
    elif intent == "inquiry":
        return "inquiry"
    elif intent == "high_intent":
        return "lead_capture"
    return "casual"

# Build Graph
builder = StateGraph(AgentState)
builder.add_node("classifier_node", classifier_node)
builder.add_node("casual_node", casual_node)
builder.add_node("inquiry_node", inquiry_node)
builder.add_node("lead_capture_node", lead_capture_node)

builder.add_edge(START, "classifier_node")
builder.add_conditional_edges(
    "classifier_node",
    route_intent,
    {
        "casual": "casual_node",
        "inquiry": "inquiry_node",
        "lead_capture": "lead_capture_node"
    }
)

builder.add_edge("casual_node", END)
builder.add_edge("inquiry_node", END)
builder.add_edge("lead_capture_node", END)

from langgraph.checkpoint.memory import MemorySaver

memory = MemorySaver()
graph = builder.compile(checkpointer=memory)
