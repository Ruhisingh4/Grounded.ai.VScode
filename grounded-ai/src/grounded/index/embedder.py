# embedder.py

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

class Embedder:
    """Handles the embedding of text chunks into vector representations."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        """Initializes the Embedder with a specified model."""
        self.model = SentenceTransformer(model_name)

    def embed_chunks(self, chunks: List[str]) -> np.ndarray:
        """Embeds a list of text chunks into vector representations.

        Args:
            chunks (List[str]): A list of text chunks to embed.

        Returns:
            np.ndarray: An array of embedded vectors.
        """
        return self.model.encode(chunks, convert_to_numpy=True)