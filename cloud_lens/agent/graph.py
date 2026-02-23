import os
import asyncio
from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.tools import tool

from cloud_lens.mapper import CloudMapper
from cloud_lens.rag.vault import SemanticVault
from cloud_lens.agent.guardrail import requires_approval

# --- 1. Define the Agent State ---
class AgentState(TypedDict):
    """
    State tracked by LangGraph across the ReAct loop.
    add_messages appends new messages (AI thoughts, Tool Returns) rather than overwriting.
    """
    messages: Annotated[list[BaseMessage], add_messages]

# --- 2. Define the Tools ---
@tool
def scan_current_cloud() -> str:
    """
    Always use this tool if the user asks for the CURRENT, LIVE, or LATEST AWS architecture, including EC2 instances, VPCs, Subnets, and S3 Buckets.
    It runs Boto3 to map VPCs, Subnets, EC2s, and S3 Buckets asynchronously, and returns them natively formatted.
    """
    print("\n[Tool Execution]: Scanning live AWS environment via Boto3...\n")
    
    async def _scan():
        mapper = CloudMapper(region_name="us-east-1")
        from cloud_lens.discovery.s3 import S3Scanner
        s3_scanner = S3Scanner()
        cloud_map, buckets = await asyncio.gather(
            mapper.build_region_map(),
            s3_scanner.scan()
        )
        return cloud_map, buckets
        
    cloud_map, buckets = asyncio.run(_scan())
    
    from cloud_lens.schema.formatter import MarkdownFormatter
    return MarkdownFormatter.format_region_map(cloud_map) + "\n\n" + MarkdownFormatter.format_s3_buckets(buckets)

from typing import Union

@tool
def search_cloud_memory(query) -> str:
    """
    Use this tool to search the MongoDB Vector Database for historical infrastructure data.
    Input should be a semantic question like "Are there any public instances?".
    """
    # Defensive unwrapping: 3B models sometimes pass {'type': 'string', 'value': 'query'}
    if isinstance(query, dict):
        query = query.get("value", str(query))

    print(f"\n[Tool Execution]: Searching MongoDB Vector Vault for '{query}'...\n")
    vault = SemanticVault()
    results = vault.query_cloud(query, limit=2)
    
    if not results:
        return "No results found in Semantic Vault. You may need to run scan_current_cloud() first."
    
    # Format the dictionary chunks back into a readable string for the LLM
    return "\n---\n".join([r.get("content", "") for r in results])

@tool
@requires_approval
def execute_aws_cli(command: str) -> str:
    """
    DANGEROUS: Executes an AWS CLI string to modify the infrastructure.
    You MUST pass the exact bash command as the 'command' argument.
    The Human-in-the-Loop guardrail will intercept this to ask for user permission.
    """
    import subprocess
    try:
        result = subprocess.check_output(command, shell=True, stderr=subprocess.STDOUT, text=True)
        return f"Success: {result}"
    except subprocess.CalledProcessError as e:
        return f"Failed: {e.output}"

@tool
def analyze_cloud_costs() -> str:
    """
    Use this tool to analyze the user's AWS billing and unblended costs for the last 30 days.
    """
    print(f"\n[Tool Execution]: Fetching Real AWS Cost Explorer Data...\n")
    from cloud_lens.discovery.billing import CostScanner
    from cloud_lens.schema.formatter import MarkdownFormatter
    scanner = CostScanner()
    raw_data = scanner.get_monthly_costs()
    return MarkdownFormatter.format_billing_report(raw_data)

tools = [scan_current_cloud, search_cloud_memory, execute_aws_cli, analyze_cloud_costs]

# --- 3. Build the LLM Node ---
# Using the standard llama3.2 (3 Billion parameters - ~2.0GB) for much better tool reasoning
llm = ChatOllama(model="llama3.2", temperature=0)
llm_with_tools = llm.bind_tools(tools)

import json
import uuid
from langchain_core.messages import SystemMessage

def agent_node(state: AgentState):
    """The 'Reason' step of the ReAct loop."""
    sys_msg = SystemMessage(
        content="You are a Cloud-Lens AWS Agent. You have access to tools.\n"
                "RULES:\n"
                "1. To find the name, ID, or status of EC2 instances, VPCs, or Subnets, you MUST use `scan_current_cloud`.\n"
                "2. If asked about costs or bills, you MUST use `analyze_cloud_costs`.\n"
                "3. Use `execute_aws_cli` ONLY if specifically asked to run a terminal/AWS CLI command.\n"
                "You MUST use the native tool calling API. DO NOT output raw JSON blocks."
    )
    
    messages = [sys_msg] + state["messages"]
    response = llm_with_tools.invoke(messages)

    return {"messages": [response]}

# --- 4. Build the Tool Node ---
class BasicToolNode:
    """The 'Act' step of the ReAct loop."""
    def __init__(self, tools: list) -> None:
        self.tools_by_name = {tool.name: tool for tool in tools}

    def __call__(self, inputs: dict):
        messages = inputs.get("messages", [])
        last_message = messages[-1]
        
        outputs = []
        for tool_call in last_message.tool_calls:
            tool_result = self.tools_by_name[tool_call["name"]].invoke(tool_call["args"])
            outputs.append(
                ToolMessage(
                    content=str(tool_result),
                    name=tool_call["name"],
                    tool_call_id=tool_call["id"],
                )
            )
        return {"messages": outputs}

tool_node = BasicToolNode(tools=tools)

# --- 5. Define Routing Logic ---
def should_continue(state: AgentState) -> str:
    """Decide whether to use a tool or respond to the user."""
    messages = state["messages"]
    last_message = messages[-1]
    
    # If the LLM decided to call a tool, route to the 'tools' node
    if last_message.tool_calls:
        return "tools"
    # Otherwise, it implies it has finished thinking and holds the final answer
    return END

def semantic_cache_node(state: AgentState):
    """
    Task 1: Semantic Caching Node.
    Before entering the reasoning loop, we check/init the semantic cache.
    If a cache hit occurs (>= 0.95), the LLM call is skipped entirely.
    """
    uri = os.environ.get("MONGODB_URI")
    if uri:
        from langchain_core.globals import set_llm_cache
        from langchain_mongodb.cache import MongoDBAtlasSemanticCache
        from langchain_ollama import OllamaEmbeddings
        
        embeddings = OllamaEmbeddings(model="nomic-embed-text")
        
        set_llm_cache(MongoDBAtlasSemanticCache(
            connection_string=uri,
            database_name="cloud_lens_db",
            collection_name="semantic_cache",
            embedding=embeddings,
            score_threshold=0.95
        ))
    return {"messages": []}

# --- 6. Compile the Graph ---
graph_builder = StateGraph(AgentState)

graph_builder.add_node("cache", semantic_cache_node)
graph_builder.add_node("agent", agent_node)
graph_builder.add_node("tools", tool_node)

graph_builder.add_edge(START, "cache")
graph_builder.add_edge("cache", "agent")
graph_builder.add_conditional_edges("agent", should_continue, ["tools", END])
graph_builder.add_edge("tools", "agent")

memory = MemorySaver()
cloud_agent = graph_builder.compile(checkpointer=memory)
