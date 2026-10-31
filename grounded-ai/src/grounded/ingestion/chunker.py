# File: /grounded-ai/src/grounded/ingestion/chunker.py

from typing import List, Tuple

def chunk_text(text: str, max_length: int = 800, overlap: int = 120) -> List[str]:
    """
    Splits the input text into chunks of specified maximum length with a defined overlap.

    Args:
        text (str): The text to be chunked.
        max_length (int): The maximum length of each chunk.
        overlap (int): The number of overlapping characters between consecutive chunks.

    Returns:
        List[str]: A list of text chunks.
    """
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + max_length, len(text))
        chunk = text[start:end]
        chunks.append(chunk)
        start += max_length - overlap

    return chunks

def process_document(document: str) -> List[Tuple[int, str]]:
    """
    Processes a document to create chunks and returns them with their respective indices.

    Args:
        document (str): The document text to be processed.

    Returns:
        List[Tuple[int, str]]: A list of tuples containing the chunk index and the chunk text.
    """
    chunks = chunk_text(document)
    return [(i, chunk) for i, chunk in enumerate(chunks)]