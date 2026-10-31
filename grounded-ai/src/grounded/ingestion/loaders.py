# loaders.py

from pathlib import Path
from typing import List, Tuple
import PyPDF2
import docx
import csv

def load_pdf(file_path: Path) -> str:
    """Load text from a PDF file."""
    text = ""
    with open(file_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

def load_docx(file_path: Path) -> str:
    """Load text from a DOCX file."""
    doc = docx.Document(file_path)
    text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    return text

def load_text_file(file_path: Path) -> str:
    """Load text from a plain text file."""
    with open(file_path, "r", encoding="utf-8") as file:
        return file.read()

def load_documents_from_folder(folder_path: Path) -> List[Tuple[str, str]]:
    """Load documents from a specified folder and return a list of tuples containing file names and their content."""
    documents = []
    for file_path in folder_path.glob("*"):
        if file_path.suffix == ".pdf":
            content = load_pdf(file_path)
        elif file_path.suffix == ".docx":
            content = load_docx(file_path)
        elif file_path.suffix in {".txt", ".md"}:
            content = load_text_file(file_path)
        else:
            continue
        documents.append((file_path.name, content))
    return documents

def load_licenses(license_file: Path) -> dict:
    """Load licenses from a CSV file and return a dictionary mapping document titles to their licenses."""
    licenses = {}
    with open(license_file, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            licenses[row['title']] = {
                'source_url': row['source_url'],
                'owner': row['owner'],
                'license': row['license'],
                'jurisdiction': row['jurisdiction']
            }
    return licenses