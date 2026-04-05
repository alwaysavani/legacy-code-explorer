# 🕵️‍♂️ Demo: Analyzing the `requests` Library

This demo walks you through using the **GraphRAG code explorer** to analyze the famous Python `requests` library. We'll use our GraphRAG engine to navigate its complex session management and adapter patterns.

## 🚀 Step 1: Ingesting the Codebase

To analyze `requests`, you first need to clone it and point our explorer at it.

1.  **Clone the Repo**:
    ```bash
    git clone https://github.com/psf/requests.git
    ```
2.  **Trigger Ingestion**:
    - Open the GraphRAG Explorer at `http://localhost:3000`.
    - Click **"Index Codebase"**.
    - *(Alternatively, if you're using the API directly, send a POST to `/api/ingest` with the absolute path to your cloned `requests` folder).*

---

## 🔍 Sample Queries & Insights

Once the indexing is complete, try asking these questions in the **Code Oracle** chat.

### Query 1: "How are HTTP Adapters used in the Session class?"
- **How it worked**:
    - **Vector Search**: Finds the `Session` class and the `mount` method in `sessions.py`.
    - **Graph Retrieval**: Identifies that `Session` *DEFINES* an `adapters` attribute and *CALLS* the `send` method of `HTTPAdapter`.
- **Sample Answer**:
    > "In the `requests` library, HTTP Adapters are managed via the `Session.mount()` method, which maps prefix URLs to specific adapters (stored in `self.adapters`). When a request is sent, the `Session.get_adapter()` method matches the URL to the most specific prefix and returns the corresponding adapter to handle the transport logic."

### Query 2: "What is the relationship between `PreparedRequest` and `Session.send`?"
- **How it worked**:
    - **Vector Search**: Retrieves the `PreparedRequest` structure and the `send` method logic.
    - **Graph Retrieval**: Shows that `Session.send` *DEPENDS* on a `PreparedRequest` instance as its primary argument.
- **Sample Answer**:
    > "`PreparedRequest` acts as the final state of a request before it is dispatched. The `Session.send` method accepts a `PreparedRequest` object, applies session-level settings (like cookies and hooks), and then passes it to the appropriate adapter."

---

## 🛠 How it Worked (Under the Hood)

When you clicked **"Index Codebase"**, the following high-speed pipeline was triggered:

1.  **AST Extraction (Tree-sitter)**: Our explorer parsed every `.py` file in `requests`. It identified that `Session` is a `Class` containing a `request` `Function`, which in turn calls `self.send`.
2.  **Knowledge Graph Creation (Neo4j)**: These relationships were stored as a graph.
    - `(File:sessions.py)-[:CONTAINS]->(Class:Session)-[:DEFINES]->(Function:request)`
    - `(Function:request)-[:CALLS]->(Function:send)`
3.  **Semantic Embedding (Qdrant)**: Every function's raw code was embedded into a 1536-dimensional vector using **text-embedding-004** and stored in-memory.
4.  **Agentic Reasoning (Gemini 1.5 Pro)**: When you asked a question, **Gemini 1.5 Pro** looked at the top semantic matches from Qdrant, traversed the Neo4j graph to see the surrounding context (the "topology"), and synthesized a perfect architectural answer.

---

## 🎓 Summary
By combining the **structural map** (Neo4j) with **semantic search** (Qdrant), the explorer understands not just what the code *says*, but how it **interacts** across the entire library.
