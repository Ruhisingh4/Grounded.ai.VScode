# Ingest documents from a specified folder into the Grounded.ai system.

import os
import sys
from pathlib import Path
from src.grounded.ingestion.loaders import load_document
from src.grounded.ingestion.provenance import store_provenance
from src.grounded.models.db import Session
from src.grounded.models.document import Document
from src.grounded.models.chunk import Chunk

def ingest_folder(folder_path: str):
    """Ingest all documents from the specified folder."""
    folder = Path(folder_path)
    if not folder.is_dir():
        print(f"Error: {folder_path} is not a valid directory.")
        sys.exit(1)

    session = Session()
    for file_path in folder.glob('*'):
        if file_path.is_file():
            print(f"Ingesting {file_path.name}...")
            document = load_document(file_path)
            if document:
                # Store document in the database
                session.add(document)
                session.commit()

                # Store provenance information
                store_provenance(document)

                # Create chunks and store them
                for chunk in document.chunks:
                    session.add(Chunk(text=chunk.text, document_id=document.id))
                session.commit()
            else:
                print(f"Failed to load document: {file_path.name}")

    session.close()
    print("Ingestion complete.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python ingest_folder.py <folder_path>")
        sys.exit(1)

    ingest_folder(sys.argv[1])