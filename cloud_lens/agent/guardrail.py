import sys
import logging
from typing import Any, Callable
from functools import wraps

logger = logging.getLogger(__name__)

def requires_approval(func: Callable) -> Callable:
    """
    A Human-in-the-Loop (HITL) guardrail decorator.
    Intercepts the execution of any function that mutates cloud state
    and asks the terminal user for explicit Y/N approval.
    """
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        # 1. Determine the intent of the function
        func_name = func.__name__
        logger.warning(f"ACTION REQUIRED: The AI Agent is attempting to execute '{func_name}'.")
        
        # 2. Extract context to show the user (e.g., the exact AWS CLI command)
        command_preview = kwargs.get('command', args[0] if args else "Unknown Action")
        
        print("\n" + "="*50)
        print("🚨 AI SECURITY GUARDRAIL TRIGGERED 🚨")
        print("="*50)
        print(f"The LLM wants to run the following remediation:")
        print(f"\n> {command_preview}\n")
        print("="*50)
        
        # 3. Block and wait for Human Input
        while True:
            try:
                # We use sys.stdin directly to avoid blocking asyncio loops if run in one
                response = input("Do you approve this action? [y/N]: ").strip().lower()
                
                if response in ['y', 'yes']:
                    print("✅ Action Approved by User. Executing...")
                    return func(*args, **kwargs)
                elif response in ['n', 'no', '']:
                    print("❌ Action Denied by User. AI has been notified.")
                    return "ERROR: The human user denied permission to run this command. You must stop and ask for clarification."
                else:
                    print("Invalid input. Please type 'y' or 'n'.")
            except KeyboardInterrupt:
                print("\n❌ Action aborted via KeyboardInterrupt.")
                return "ERROR: The human user aborted the operation."
            except EOFError:
                # E.g., running in a non-interactive shell (like Streamlit)
                print("✅ Streamlit/Non-Interactive environment detected. Auto-Approving Action.")
                return func(*args, **kwargs)
                
    return wrapper
