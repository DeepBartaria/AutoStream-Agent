import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# We check if Google API Key is present
if not os.environ.get("GOOGLE_API_KEY"):
    print("Warning: GOOGLE_API_KEY not found in environment variables.")
    print("Please set it in .env file or run `export GOOGLE_API_KEY='your_key'`")
    # For robust local demonstration without key errors crashing immediately
    # We let it proceed, but the LLM calls will fail.

from langchain_core.messages import HumanMessage
from agent import graph

def main():
    print("AutoStream AI Agent initialized.")
    print("Type 'quit' or 'exit' to stop.\\n")
    
    # Initialize the state memory
    config = {"configurable": {"thread_id": "1"}}
    state = {"messages": [], "intent": None, "lead_info": {}}
    
    while True:
        try:
            user_input = input("You: ")
            if user_input.lower() in ['quit', 'exit']:
                print("Goodbye!")
                break
                
            if not user_input.strip():
                continue
            
            # Add human message to state
            state["messages"].append(HumanMessage(content=user_input))
            
            # Run the graph
            result = graph.invoke(state, config)
            
            # Store the updated state locally
            state = result
            
            # The last message is the AI's response
            ai_msg = result["messages"][-1]
            print(f"Agent: {ai_msg.content}")
            
        except KeyboardInterrupt:
            print("\\nGoodbye!")
            break
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
