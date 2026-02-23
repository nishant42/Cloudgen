from langchain_core.messages import HumanMessage
from cloud_lens.agent.graph import cloud_agent

print("\n--- Running Automated LangGraph Node Trace ---")

events = cloud_agent.stream(
    {"messages": [HumanMessage(content="how many running ec2 instance is in this account")]},
    config={"configurable": {"thread_id": "debug_1B"}},
    stream_mode="values"
)

for e in events:
    if "messages" in e:
        last = e["messages"][-1]
        print(f"\n[Node Final Emission]: {type(last).__name__}")
        if type(last).__name__ == "AIMessage":
            print(f"Content: {last.content}")
            print(f"Tool Calls: {last.tool_calls}")
