import os
import uuid
import time
from typing import List, Dict, Any
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client.http.models import PointStruct, VectorParams, Distance

from app.core.config import settings
from app.db.clients import neo4j_client, vector_db_client
from app.ingestion.parser import CodeParser
from app.ingestion.git_history import GitHistoryExtractor

class IngestionService:
    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        self.parser = CodeParser()
        self.git_extractor = GitHistoryExtractor(repo_path)
        self.embeddings = GoogleGenerativeAIEmbeddings(
            google_api_key=settings.GOOGLE_API_KEY, 
            model=settings.EMBEDDING_MODEL
        )
        self.qdrant = vector_db_client.get_client()
        self.batch_buffer = []
        self.BATCH_SIZE = 15  # Stay within Free Tier RPM limits

    def run_full_ingestion(self):
        """Orchestrate the parsing, embedding, and storage logic."""
        # 1. Initialize DBs
        self._initialize_databases()

        # 2. Extract and Process Files
        for root, _, files in os.walk(self.repo_path):
            if any(p in root for p in [".venv", "node_modules", ".git", "__pycache__"]):
                continue
            
            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(file_path, self.repo_path)
                    print(f"Processing: {rel_path}...")
                    self._process_file(file_path, rel_path)

        # 3. Flush remaining buffer
        self._flush_batch()
        print("Ingestion Complete.")

    def _initialize_databases(self):
        # Create Neo4j constraints
        neo4j_client.execute_query("CREATE CONSTRAINT IF NOT EXISTS FOR (f:File) REQUIRE f.path IS UNIQUE")
        neo4j_client.execute_query("CREATE CONSTRAINT IF NOT EXISTS FOR (c:Class) REQUIRE c.id IS UNIQUE")
        neo4j_client.execute_query("CREATE CONSTRAINT IF NOT EXISTS FOR (fn:Function) REQUIRE fn.id IS UNIQUE")

        # Initialize Qdrant Collection
        collection_name = "code_snippets"
        collections = self.qdrant.get_collections().collections
        if not any(c.name == collection_name for c in collections):
            self.qdrant.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
            )

    def _process_file(self, file_path: str, rel_path: str):
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()

        # 1. Parse Structure
        structure = self.parser.parse_code(code)
        
        # 2. Get Git Meta
        git_meta = self.git_extractor.get_last_commit(rel_path)

        # 3. Store File Node in Neo4j
        neo4j_client.execute_query(
            "MERGE (f:File {path: $path}) "
            "SET f.last_commit = $commit, f.author = $author, f.date = $date",
            {"path": rel_path, "commit": git_meta.get("hash"), "author": git_meta.get("author"), "date": git_meta.get("date")}
        )

        # 4. Handle Classes
        for cls in structure["classes"]:
            cls_id = f"{rel_path}::{cls['name']}"
            neo4j_client.execute_query(
                "MATCH (f:File {path: $path}) "
                "MERGE (c:Class {id: $id}) "
                "SET c.name = $name, c.start_line = $start, c.end_line = $end "
                "MERGE (f)-[:CONTAINS]->(c)",
                {"path": rel_path, "id": cls_id, "name": cls["name"], "start": cls["start_line"], "end": cls["end_line"]}
            )
            self._add_to_batch(cls_id, cls["code"], {"type": "class", "name": cls["name"], "file": rel_path})

            # Handle Methods
            for method in cls["methods"]:
                method_id = f"{cls_id}/{method['name']}"
                self._process_function(method, method_id, rel_path, container_id=cls_id, is_method=True)

        # 5. Handle Top-level Functions
        for fn in structure["functions"]:
            fn_id = f"{rel_path}::{fn['name']}"
            self._process_function(fn, fn_id, rel_path, container_id=rel_path, is_method=False)

    def _process_function(self, fn: Dict, fn_id: str, rel_path: str, container_id: str, is_method: bool):
        # Store in Neo4j
        label = "[:CONTAINS]" if not is_method else "[:DEFINES]"
        query = (
            f"MATCH (parent {{id: $parent_id}}) " if is_method else f"MATCH (parent:File {{path: $parent_id}}) "
        )
        query += (
            "MERGE (fn:Function {id: $id}) "
            "SET fn.name = $name, fn.start_line = $start, fn.end_line = $end "
            f"MERGE (parent){label}->(fn)"
        )
        neo4j_client.execute_query(query, {"parent_id": container_id, "id": fn_id, "name": fn["name"], "start": fn["start_line"], "end": fn["end_line"]})

        # Store in Qdrant
        self._add_to_batch(fn_id, fn["code"], {"type": "function", "name": fn["name"], "file": rel_path})

        # Track external calls (simplified for first version - just function name)
        for call_name in fn["calls"]:
            neo4j_client.execute_query(
                "MATCH (fn:Function {id: $fn_id}) "
                "MERGE (target:Function {name: $call_name}) "  # Lazy create target if not already seen
                "MERGE (fn)-[:CALLS]->(target)",
                {"fn_id": fn_id, "call_name": call_name}
            )

    def _add_to_batch(self, id: str, text: str, metadata: Dict):
        self.batch_buffer.append({"id": id, "text": text, "metadata": metadata})
        if len(self.batch_buffer) >= self.BATCH_SIZE:
            self._flush_batch()

    def _flush_batch(self):
        if not self.batch_buffer:
            return

        print(f"Flushing batch of {len(self.batch_buffer)} snippets to Gemini API...")
        texts = [item["text"] for item in self.batch_buffer]
        
        try:
            # Generate embeddings in batch
            vectors = self.embeddings.embed_documents(texts)
            
            points = []
            for item, vector in zip(self.batch_buffer, vectors):
                point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, item["id"]))
                points.append(
                    PointStruct(
                        id=point_id,
                        vector=vector,
                        payload={**item["metadata"], "text": item["text"]}
                    )
                )

            self.qdrant.upsert(
                collection_name="code_snippets",
                points=points
            )
            print(f"Successfully upserted {len(points)} points to Qdrant.")
            
            # Rate limiting for Free Tier (15 RPM)
            # 15 batches per minute = 1 batch every 4 seconds
            time.sleep(4) 
            
        except Exception as e:
            print(f"Error during batch processing: {str(e)}")
        
        self.batch_buffer = []

if __name__ == "__main__":
    # Test on the current project's backend
    root_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    service = IngestionService(root_path)
    service.run_full_ingestion()
