# GraphRAG code explorer

An AI-driven code analysis tool that uses Graph-based Retrieval-Augmented Generation (GraphRAG) to understand, navigate, and query complex codebases.

## 🔥 Latest Features: Zero Infra & High Context
Following the latest updates, this project has been optimized for a **Zero Infrastructure** and **High Context** experience:
- **LLM Engine**: Powered by **Google Gemini 1.5 Pro** for massive context and superior reasoning.
- **Vector DB**: Uses- **Qdrant In-Memory**: Configured `QdrantClient(":memory:")` in `clients.py`, removing the need for a separate Qdrant Docker container. Vectors are now managed entirely in RAM.
- **Neo4j AuraDB**: Using cloud-hosted Neo4j to remove the need for a local Docker container for knowledge graph persistence.**Neo4j AuraDB** (Cloud-based).

## Tool Stack

### Backend
- **Framework**: FastAPI
- **LLM Orchestration**: LangChain & LangGraph
- **Models**: Google Gemini 1.5 Pro (`gemini-1.5-pro`)
- **Embeddings**: Google Generative AI (`text-embedding-004`)
- **Knowledge Graph**: Neo4j AuraDB
- **Vector Database**: Qdrant (In-Memory)
- **Code Parsing**: Tree-sitter (Python)

### Frontend
- **Framework**: Next.js 16
- **UI Library**: React 19
- **Styling**: Tailwind CSS 4

## Quick Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- Google AI API Key ([Get one here](https://aistudio.google.com/))
- Neo4j AuraDB [Cloud Instance](https://neo4j.com/cloud/aura/)

### 1. Setup Backend
1. Navigate to the `backend` directory: `cd backend`
2. Create and activate a virtual environment: `python -m venv .venv && source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Configure environment:
   - Create a `.env` file from the provided template.
   - Fill in `GOOGLE_API_KEY`, `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_PASSWORD`.
5. Run the server: `python main.py`

### 2. Setup Frontend
1. Navigate to the `frontend` directory: `cd frontend`
2. Install dependencies: `npm install`
3. Run the development server: `npm run dev`

## Simple Demo
1. Start both servers.
2. Visit `http://localhost:3000`.
3. Click **"Index Codebase"** to analyze the current repository structure.
4. Once indexing is complete, ask the agent questions like: `"Explain the relationships between the parser and the service classes."`
