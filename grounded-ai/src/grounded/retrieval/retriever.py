# File: /grounded-ai/src/grounded/retrieval/retriever.py

from typing import List, Dict
from src.grounded.index.vector_store import VectorStore
from src.grounded.models.chunk import Chunk
from src.grounded.models.document import Document

class Retriever:
    """Class for retrieving relevant chunks based on user queries."""

    def __init__(self, vector_store: VectorStore):
        """
        Initializes the Retriever with a vector store.

        Args:
            vector_store (VectorStore): The vector store instance for retrieving chunks.
        """
        self.vector_store = vector_store

    def retrieve(self, query: str, top_k: int = 5) -> List[Chunk]:
        """
        Retrieves the top_k relevant chunks for a given query.

        Args:
            query (str): The user query to retrieve chunks for.
            top_k (int): The number of top relevant chunks to retrieve.

        Returns:
            List[Chunk]: A list of the top_k relevant chunks.
        """
        # Get the vector representation of the query
        query_vector = self.vector_store.embed_query(query)

        # Retrieve the top_k chunk IDs based on similarity to the query vector
        chunk_ids = self.vector_store.get_top_k_similar(query_vector, top_k)

        # Fetch the corresponding Chunk objects from the database
        chunks = [self.vector_store.get_chunk_by_id(chunk_id) for chunk_id in chunk_ids]

        return chunks

    def filter_chunks_by_policy(self, chunks: List[Chunk], jurisdiction: str) -> List[Chunk]:
        """
        Filters chunks based on jurisdiction policy.

        Args:
            chunks (List[Chunk]): The list of chunks to filter.
            jurisdiction (str): The jurisdiction to apply for filtering.

        Returns:
            List[Chunk]: The filtered list of chunks.
        """
        # Implement filtering logic based on jurisdiction
        filtered_chunks = []
        for chunk in chunks:
            if self._is_chunk_allowed(chunk, jurisdiction):
                filtered_chunks.append(chunk)
        return filtered_chunks

    def _is_chunk_allowed(self, chunk: Chunk, jurisdiction: str) -> bool:
        """
        Determines if a chunk is allowed based on jurisdiction.

        Args:
            chunk (Chunk): The chunk to check.
            jurisdiction (str): The jurisdiction to apply.

        Returns:
            bool: True if the chunk is allowed, False otherwise.
        """
        # Placeholder for actual policy logic
        if jurisdiction == "US":
            return True  # Looser policy
        elif jurisdiction == "IN":
            return chunk.license != "unknown"  # Stricter policy
        return False
