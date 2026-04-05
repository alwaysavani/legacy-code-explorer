from typing import Annotated, TypedDict, List
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from app.core.config import settings
from app.db.clients import neo4j_client, vector_db_client

class State(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    context: List[str]
    entities: List[str]

class AgentWorkflow:
    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL, 
            google_api_key=settings.GOOGLE_API_KEY
        )
        self.embeddings = GoogleGenerativeAIEmbeddings(
            google_api_key=settings.GOOGLE_API_KEY, 
            model=settings.EMBEDDING_MODEL
        )
        self.qdrant = vector_db_client.get_client()
        self.workflow = self._create_workflow()

    def _create_workflow(self):
        workflow = StateGraph(State)

        # Define Nodes
        workflow.add_node("retrieve_vector", self.node_retrieve_vector)
        workflow.add_node("retrieve_graph", self.node_retrieve_graph)
        workflow.add_node("generate", self.node_generate)

        # Define Edges
        workflow.add_edge(START, "retrieve_vector")
        workflow.add_edge("retrieve_vector", "retrieve_graph")
        workflow.add_edge("retrieve_graph", "generate")
        workflow.add_edge("generate", END)

        return workflow.compile()

    def node_retrieve_vector(self, state: State):
        """Query Qdrant for semantic context."""
        query = state["messages"][-1].content
        vector = self.embeddings.embed_query(query)
        
        results = self.qdrant.search(
            collection_name="code_snippets",
            query_vector=vector,
            limit=5
        )
        
        context = [r.payload.get("text", "") for r in results]
        entities = [r.payload.get("name", "") for r in results if r.payload.get("name")]
        
        return {"context": context, "entities": list(set(entities))}

    def node_retrieve_graph(self, state: State):
        """Query Neo4j for structural context using names found in vector search."""
        entities = state["entities"]
        if not entities:
            return {"context": state["context"]}
        
        # Simple graph query: Find neighbors of the entities
        graph_context = []
        for name in entities:
            query = (
                "MATCH (n {name: $name}) "
                "OPTIONAL MATCH (n)-[r]-(m) "
                "RETURN n.name as node, type(r) as rel, m.name as neighbor, labels(m) as labels"
            )
            records = neo4j_client.execute_query(query, {"name": name})
            for rec in records:
                if rec["rel"] and rec["neighbor"]:
                    graph_context.append(f"Entity '{rec['node']}' is {rec['rel']} '{rec['neighbor']}' (Type: {rec['labels']})")

        return {"context": state["context"] + list(set(graph_context))}

    def node_generate(self, state: State):
        """Synthesize answer from context."""
        context_str = "\n\n".join(state["context"])
        system_msg = SystemMessage(content=(
            "You are an expert code analyst assistant. "
            "Use the provided code context and graph relationships to answer the user's question accurately. "
            "If the context is insufficient, explain what's missing. "
            f"--- CODE CONTEXT ---\n{context_str}"
        ))
        
        messages = [system_msg] + state["messages"]
        response = self.llm.invoke(messages)
        return {"messages": [response]}

    def get_graph(self):
        return self.workflow

agent_app = AgentWorkflow().get_graph()

if __name__ == "__main__":
    # Test session
    inputs = {"messages": [HumanMessage(content="Explain how the IngestionService works.")]}
    for output in agent_app.stream(inputs):
        for key, value in output.items():
            print(f"Node '{key}':")
            if "messages" in value:
                print(value["messages"][-1].content)
            else:
                print(value)
