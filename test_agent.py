import logging
from cloud_lens.agent.remediation import CloudRemediator

logging.basicConfig(level=logging.INFO)

def simulate_react_agent():
    """
    Simulates a LangGraph ReAct (Reason + Act) Agent loop without 
    requiring heavier dependencies like langchain/fastmcp that failed to install.
    """
    print("--- Simulating Cloud-Lens Agent (LangGraph ReAct Pattern) ---")
    
    # 1. User Prompt
    user_query = "My security audit says my bucket 'my-vulnerable-bucket' is exposed. Fix it."
    print(f"\n[User]: {user_query}")
    print("\n[Agent]: Thinking... I need to identify the exact AWS CLI command to secure an S3 bucket.")
    
    remediator = CloudRemediator()
    
    # 2. Agent Action (Drafting Remediation)
    print("\n[Agent]: Calling Tool 'generate_remediation'...")
    drafted_command = remediator.draft_aws_cli(user_query)
    
    # 3. Agent Action (Execution Blocked by Guardrail)
    print(f"\n[Agent]: Action Plan Designed. Attempting to execute: {drafted_command}")
    
    # Notice we pass 'command' as a kwarg so the @requires_approval decorator can parse it
    # We are using a safe echo command for the simulation to avoid actually mutating the user's AWS
    safe_simulation_command = f"echo 'Simulated Execution of: {drafted_command}'"
    
    print("\n" + "*"*40)
    print("NOTE: For this demonstration, we are passing a safe 'echo' command to the executor,")
    print("but the Guardrail UI will display the actual dangerous AWS CLI command.")
    print("*"*40)
    
    try:
        result = remediator.execute_remediation(command=safe_simulation_command)
        print(f"\n[Agent]: Final Result: {result}")
    except Exception as e:
        print(f"\n[Agent]: Execution failed or aborted: {e}")

if __name__ == "__main__":
    simulate_react_agent()
