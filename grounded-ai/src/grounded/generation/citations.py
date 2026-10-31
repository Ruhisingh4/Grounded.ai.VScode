# citations.py

from typing import List, Dict

def format_citation(title: str, owner: str, licence: str, page: int) -> str:
    """
    Formats a citation string for a given document.

    Args:
        title (str): The title of the document.
        owner (str): The owner of the document.
        licence (str): The license type of the document.
        page (int): The page number from which the information is sourced.

    Returns:
        str: A formatted citation string.
    """
    return f"{title} (p. {page}) by {owner}, licensed under {licence}"

def map_citations(citations: List[Dict[str, str]]) -> List[str]:
    """
    Maps a list of citation dictionaries to formatted citation strings.

    Args:
        citations (List[Dict[str, str]]): A list of dictionaries containing citation information.

    Returns:
        List[str]: A list of formatted citation strings.
    """
    return [format_citation(citation['title'], citation['owner'], citation['licence'], citation['page']) for citation in citations]