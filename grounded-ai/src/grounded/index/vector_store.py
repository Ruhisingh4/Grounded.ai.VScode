from typing import List, Any
import chromadb
from chromadb.config import Settings

class VectorStore:
    def __init__(self, db_url: str):
        """
        Initializes the VectorStore with the given database URL.

        Args:
            db_url (str): The URL for the ChromaDB instance.
        """
        self.client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=db_url))
        self.collection = self.client.create_collection("document_vectors")

    def add_vectors(self, chunk_id: str, vectors: List[List[float]], metadata: List[dict]) -> None:
        """
        Adds vectors and their associated metadata to the vector store.

        Args:
            chunk_id (str): The unique identifier for the chunk.
            vectors (List[List[float]]): The list of vectors to be added.
            metadata (List[dict]): The list of metadata associated with each vector.
        """
        self.collection.add(vectors=vectors, metadatas=metadata, ids=[chunk_id] * len(vectors))

    def query_vectors(self, query_vector: List[float], top_k: int = 5) -> List[dict]:
        """
        Queries the vector store for the top_k most similar vectors to the given query vector.

        Args:
            query_vector (List[float]): The vector to query against.
            top_k (int): The number of top similar vectors to return.

        Returns:
            List[dict]: A list of metadata for the top_k similar vectors.
        """
        results = self.collection.query(query_embeddings=[query_vector], n_results=top_k)
        return results['metadatas']

    def delete_vectors(self, chunk_id: str) -> None:
        """
        Deletes vectors associated with the given chunk_id from the vector store.

        Args:
            chunk_id (str): The unique identifier for the chunk to be deleted.
        """
        self.collection.delete(ids=[chunk_id])