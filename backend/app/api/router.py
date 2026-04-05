from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
import os

from app.ingestion.service import IngestionService
from app.agent.graph import agent_app
from app.db.clients import neo4j_client, vector_db_client
from langchain_core.messages import HumanMessage

router = APIRouter()

# Global status tracker (in-memory for simple demo)
ingestion_status = {"status": "idle", "last_repo": None}

class IngestRequest(BaseModel):
    repo_path: Optional[str] = None

class ChatRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []

def run_ingestion_background(repo_path: str):
    global ingestion_status
    ingestion_status["status"] = "processing"
    try:
        service = IngestionService(repo_path)
        service.run_full_ingestion()
        ingestion_status["status"] = "completed"
        ingestion_status["last_repo"] = repo_path
    except Exception as e:
        ingestion_status["status"] = f"error: {str(e)}"

@router.post("/ingest")
async def ingest_codebase(request: IngestRequest, background_tasks: BackgroundTasks):
    # If no path provided, use the root of ai-projects
    repo_path = request.repo_path or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    background_tasks.add_task(run_ingestion_background, repo_path)
    return {"status": "accepted", "message": f"Ingestion started in background for {repo_path}"}

@router.get("/ingest/status")
async def get_ingest_status():
    return ingestion_status

@router.post("/chat")
async def chat_with_agent(request: ChatRequest):
    try:
        inputs = {"messages": [HumanMessage(content=request.message)]}
        result = agent_app.invoke(inputs)
        response_msg = result["messages"][-1].content
        return {"response": response_msg}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/graph-data")
async def get_graph_data():
    """Fetch nodes and edges from Neo4j in React Flow format."""
    try:
        # Get all Nodes
        node_query = "MATCH (n) RETURN id(n) as id, labels(n) as labels, n"
        node_records = neo4j_client.execute_query(node_query)
        
        nodes = []
        for rec in node_records:
            labels = rec["labels"]
            name = rec["n"].get("name") or rec["n"].get("path") or "Unknown"
            nodes.append({
                "id": str(rec["id"]),
                "data": {"label": name, "type": labels[0]},
                "position": {"x": 0, "y": 0}, # Layout is handled in frontend
                "type": "custom"
            })

        # Get all Edges
        edge_query = "MATCH (n)-[r]->(m) RETURN id(n) as source, id(m) as target, type(r) as label"
        edge_records = neo4j_client.execute_query(edge_query)
        
        edges = []
        for rec in edge_records:
            edges.append({
                "id": f"e-{rec['source']}-{rec['target']}",
                "source": str(rec["source"]),
                "target": str(rec["target"]),
                "label": rec["label"]
            })

        return {"nodes": nodes, "edges": edges}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Neo4j Error: {str(e)}")

@router.post("/reset")
async def reset_data():
    """Clear all data from Neo4j and Qdrant."""
    try:
        # Clear Neo4j
        neo4j_client.execute_query("MATCH (n) DETACH DELETE n")
        
        # Clear Qdrant Collection
        qdrant = vector_db_client.get_client()
        collection_name = "code_snippets"
        try:
            qdrant.delete_collection(collection_name=collection_name)
        except Exception:
            pass # Collection might not exist
            
        global ingestion_status
        ingestion_status = {"status": "idle", "last_repo": None}
        
        return {"status": "success", "message": "All database data has been cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reset Error: {str(e)}")
