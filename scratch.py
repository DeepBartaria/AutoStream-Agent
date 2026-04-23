from agent import graph
from langchain_core.messages import HumanMessage
config = {"configurable": {"thread_id": "test_thread"}}
state_input = {"messages": [HumanMessage(content="hi")]}
try:
    result = graph.invoke(state_input, config)
    print(result)
except Exception as e:
    import traceback
    traceback.print_exc()
