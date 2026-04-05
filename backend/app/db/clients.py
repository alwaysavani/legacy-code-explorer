from neo4j import GraphDatabase
from qdrant_client import QdrantClient
from app.core.config import settings

class Neo4jClient:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Neo4jClient, cls).__new__(cls)
            cls._instance._driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
            )
        return cls._instance

    def execute_query(self, query, parameters=None):
        with self._driver.session() as session:
            return session.run(query, parameters)

    def close(self):
        self._driver.close()

class VectorDBClient:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorDBClient, cls).__new__(cls)
            # This creates a volatile, in-memory instance (Zero Infra)
            cls._instance._client = QdrantClient(":memory:")
        return cls._instance

    def get_client(self):
        return self._client

neo4j_client = Neo4jClient()
vector_db_client = VectorDBClient()
