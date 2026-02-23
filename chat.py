import sys
import warnings

# Suppress LangChain deprecation warnings for cleaner CLI
warnings.filterwarnings("ignore", category=DeprecationWarning)

from langchain_core.messages import HumanMessage
from cloud_lens.agent.graph import cloud_agent

def chat_loop():
    print("\n" + "="*50)
    print("🚀 CLOUD-LENS AI AGENT INITIALIZED (LangGraph ReAct) 🚀")
    print("="*50)
    print("Available Tools: [scan_current_cloud, search_cloud_memory, execute_aws_cli]")
    print("Guardrails: Enabled (HitL explicitly protects execute_aws_cli)")
    print("Type 'quit' or 'exit' to end the session.\n")
    
    import uuid
    session_id = str(uuid.uuid4())
    
    # Initialize Agent Memory
    thread_config = {"configurable": {"thread_id": session_id}}
    
    while True:
        try:
            user_input = input("\n[Engineer]> ")
            if user_input.lower() in ("quit", "exit", "q"):
                print("Disconnecting from Cloud-Lens. Goodbye!")
                break
                
            if not user_input.strip():
                continue
                
            # Feed the input into the LangGraph state machine
            events = cloud_agent.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=thread_config,
                stream_mode="values"
            )
            
            for event in events:
                # In values streaming, the event is the raw State dict
                if "messages" in event:
                    last_message = event["messages"][-1]
                    
                    # We only want to print messages from the AI (not our own human echo)
                    # And only print it once by keeping track of IDs or just checking if it has agent content
                    if last_message.__class__.__name__ == "AIMessage":
                        # If it has tool calls, it is 'Thinking'
                        if getattr(last_message, "tool_calls", None):
                            for tool in last_message.tool_calls:
                                print(f"\n[Agent Thought]: I need to use {tool['name']} with args {tool['args']}")
                        elif last_message.content:
                            # Otherwise it is a final response
                            print(f"\n[Agent]: {last_message.content}")
                        
        except KeyboardInterrupt:
            print("\nInterrupt received. Exiting...")
            break
        except Exception as e:
            print(f"\n[Agent Error]: {e}")

if __name__ == "__main__":
    chat_loop()
