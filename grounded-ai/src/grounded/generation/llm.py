# File: /grounded-ai/src/grounded/generation/llm.py

from typing import List, Dict, Any
import requests
from src.grounded.config import settings

class LLMClient:
    """Client for interacting with the Ollama language model."""

    def __init__(self, model_url: str = settings.MODEL_URL):
        self.model_url = model_url

    def generate_response(self, prompt: str) -> str:
        """Generate a response from the language model based on the given prompt."""
        response = requests.post(self.model_url, json={"prompt": prompt})
        response.raise_for_status()
        return response.json().get("response", "")

def create_prompt(chunks: List[str], question: str) -> str:
    """Create a prompt for the language model using the retrieved chunks and the user's question."""
    context = "\n".join(chunks)
    return f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"

def generate_answer(chunks: List[str], question: str) -> Dict[str, Any]:
    """Generate an answer based on the retrieved chunks and the user's question."""
    llm_client = LLMClient()
    prompt = create_prompt(chunks, question)
    answer = llm_client.generate_response(prompt)
    return {"answer": answer}