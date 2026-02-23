import json

# The exact output string the user received in their terminal
raw_ai_output = """{"name": "execute_aws_cli", "parameters": [{"command": "describe_instances --query 'Reservations[0].Instances[*].InstanceId' -n 1"}]}"""

print(f"Raw String: {raw_ai_output}")

try:
    json_str = raw_ai_output[raw_ai_output.find('{'):raw_ai_output.rfind('}')+1]
    print(f"Extracted JSON String: {json_str}")
    data = json.loads(json_str)
    print(f"Successfully Parsed Dict: {data}")
    
    tool_name = data.get("name") or data.get("function")
    args = data.get("parameters") or data.get("arguments") or {}
    
    if isinstance(args, list) and len(args) > 0:
        args = args[0]
    elif isinstance(args, str):
        try:
            args = json.loads(args)
        except:
            args = {}
            
    print(f"Extracted Tool: {tool_name}")
    print(f"Extracted Args: {args}")
except Exception as e:
    print(f"ERROR PARSING: {e}")

