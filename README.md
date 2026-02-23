# ☁️ Cloud-Lens
Cloud-Lens is an intelligent, agentic AWS infrastructure discovery engine designed for autonomous querying, cost analysis, and security remediation. 

Powered by **LangGraph**, **Ollama**, and **boto3**, it dynamically discovers EC2 instances, VPC maps, and S3 security perimeters without hallucinating data.

### The Agentic Chat Interface
![Cloud-Lens AI Chat Interface](docs/images/chat_ui.png)

### The Interactive Architecture Graph
![Cloud-Lens Force Directed Architecture Graph](docs/images/graph_ui.png)

## Features
cloud-lensShort Description: > A self-healing, AI-native AWS infrastructure auditor. Uses Multi-threaded Discovery, Semantic RAG (MongoDB), and ReAct Agents to bridge the gap between complex cloud architecture and natural language reasoning.

Cloud-Lens is a professional-grade Python library designed to transform messy AWS infrastructure data into actionable, AI-ready context. Unlike standard cloud scanners, Cloud-Lens acts as an Agentic Bridge, allowing developers to query, audit, and remediate their cloud environments using local LLMs (via Ollama) or Cloud AI (GPT-4o).

Built for reliability and cost-efficiency, it implements high-performance engineering patterns like Bulk-Fetching, Semantic Caching, and Human-in-the-Loop safety guardrails.

Key Technical Features
🚀 High-Performance Discovery: Multi-threaded AWS scanning using boto3 and concurrent.futures to bypass the N+1 API query problem and minimize latency.

🧠 Semantic Vault (RAG): Implements Hierarchical Semantic Chunking to store infrastructure maps in MongoDB Atlas Vector Search, ensuring the AI maintains network context (VPC/Subnet/Instance) during retrieval.

🤖 ReAct Agentic Logic: Powered by LangGraph, the agent utilizes a "Reason-Act" loop to dynamically decide when to perform fresh scans vs. querying historical memory.

🛡️ Safety-First Guardrails: A custom @requires_approval decorator that halts autonomous execution, requiring manual human verification before any AWS remediation commands are run.

## Getting Started

### Prerequisites
To run Cloud-Lens natively, you need to configure your local environment for AI inference and AWS authenticated access.

1. **Install Ollama** (Local LLM Engine)
   - Download [Ollama](https://ollama.ai/).
   - Pull the required 3B parameter model and Embedding vector space:
   ```bash
   ollama pull llama3.2
   ollama pull nomic-embed-text
   ```
2. **Configure AWS CLI**
   - Ensure you are authenticated to your AWS account. The LangGraph agent inherits your local Boto3 session.
   ```bash
   aws configure
   ```

### Installation
Clone the repository and install the dependencies. (Python 3.12+ recommended).

```bash
git clone https://github.com/nishant42/Cloudgen.git
cd Cloudgen
pip install -e .
```

## Running the Dashboard
You can run the web-based Streamlit UI via:
```bash
streamlit run app.py
```

💸 Cost-Aware Intelligence: Integrates with AWS Cost Explorer to cross-reference resource usage with actual billing data, providing "Sticker vs. Net" cost analysis.

The Tech Stack
Core: Python 3.12, Boto3, Pydantic v2

AI/Orchestration: LangGraph, Ollama (Llama 3.2 / Nomic-Embed), FastMCP

Database: MongoDB Atlas (Vector Search)

UI/Observability: Streamlit
