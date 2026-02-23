import streamlit as st
import os
import uuid
from langchain_core.messages import HumanMessage
from pymongo import MongoClient
import boto3

# Because we are outside of the package root in some run contexts, ensure path is good
from cloud_lens.agent.graph import cloud_agent

st.set_page_config(page_title="Cloud-Lens Dashboard", layout="wide")

st.title("☁️ Cloud-Lens Observability Dashboard")

# Initialize Session State
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "seen_ids" not in st.session_state:
    st.session_state.seen_ids = set()

# Sidebar for Semantic Vault & AWS Config
with st.sidebar:
    st.header("🗄️ Semantic Vault")
    uri = os.environ.get("MONGODB_URI")
    if uri:
        try:
            client = MongoClient(uri)
            db = client["cloud_lens_db"]
            col = db["cloud_memory"]
            count = col.count_documents({})
            st.success(f"Connected to Atlas! {count} chunks stored.")
        except Exception as e:
            st.error("Failed to connect to Vault.")
    else:
        st.warning("Running in Mock Mode. No MongoDB connection.")
        
    st.header("⚙️ AWS Status")
    try:
        session = boto3.Session()
        caller = session.client('sts').get_caller_identity()
        st.success(f"Connected to AWS Account: `{caller.get('Account')}`")
    except Exception as e:
        st.error("AWS Credentials not found.")

# Display Chat History from Session State
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.chat_message("user").write(msg["content"])
    elif msg["role"] == "assistant":
        st.chat_message("assistant").write(msg["content"])
    elif msg["role"] == "thought":
        with st.expander("🤖 Agent Reasoning & Tool Execution", expanded=False):
            st.write(msg["content"])

# Chat Input
if prompt := st.chat_input("Ask about your AWS architecture or unblended costs..."):
    # Render user prompt locally
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)
    
    with st.spinner("Agent is reasoning..."):
        thread_config = {"configurable": {"thread_id": st.session_state.session_id}}
        
        # Stream the LangGraph execution
        events = cloud_agent.stream(
            {"messages": [HumanMessage(content=prompt)]},
            config=thread_config,
            stream_mode="values"
        )
        
        for event in events:
            if "messages" in event:
                last_message = event["messages"][-1]
                msg_id = getattr(last_message, "id", None) or str(uuid.uuid4())
                
                # Deduplicate messages in 'values' stream
                if last_message.__class__.__name__ == "AIMessage" and msg_id not in st.session_state.seen_ids:
                    st.session_state.seen_ids.add(msg_id)
                    
                    # Thought Trace: 3B Model Tool Logic
                    if getattr(last_message, "tool_calls", None):
                        for tool in last_message.tool_calls:
                            thought = f"**Tool selected:** `{tool['name']}`\n\n**Arguments:** `{tool['args']}`"
                            st.session_state.messages.append({"role": "thought", "content": thought})
                            with st.expander("🤖 Agent Reasoning & Tool Execution", expanded=True):
                                st.write(thought)
                    
                    # Final Response
                    elif last_message.content:
                        st.session_state.messages.append({"role": "assistant", "content": last_message.content})
                        st.chat_message("assistant").write(last_message.content)
