# File: /grounded-ai/src/grounded/ingestion/pipeline.py

from typing import List
from .loaders import load_document
from .chunker import chunk_document
from .provenance import store_provenance
from src.grounded.models.document import Document
from src.grounded.models.chunk import Chunk

def ingest_document(file_path: str, metadata: dict) -> List[Chunk]:
    """
    Ingest a document from the specified file path, chunk it, and store provenance information.

    Args:
        file_path (str): The path to the document file to be ingested.
        metadata (dict): Metadata associated with the document, including title, source_url, owner, and license.

    Returns:
        List[Chunk]: A list of chunks created from the document.
    """
    # Load the document
    document_content = load_document(file_path)
    
    # Create a Document object (to be saved in the database)
    document = Document(
        title=metadata['title'],
        source_url=metadata['source_url'],
        owner=metadata['owner'],
        license=metadata['license'],
        jurisdiction=metadata['jurisdiction'],
        ingested_at=metadata['ingested_at']
    )
    
    # Chunk the document content
    chunks = chunk_document(document_content)
    
    # Store provenance information
    store_provenance(document, chunks)
    
    return chunks

def process_ingestion(file_paths: List[str], metadata_list: List[dict]) -> None:
    """
    Process the ingestion of multiple documents.

    Args:
        file_paths (List[str]): A list of file paths to the documents to be ingested.
        metadata_list (List[dict]): A list of metadata dictionaries corresponding to each document.
    """
    for file_path, metadata in zip(file_paths, metadata_list):
        ingest_document(file_path, metadata)