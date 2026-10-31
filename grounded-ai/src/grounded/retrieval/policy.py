# src/grounded/retrieval/policy.py

from typing import List, Dict

class JurisdictionPolicy:
    def __init__(self, jurisdiction: str):
        self.jurisdiction = jurisdiction

    def is_license_allowed(self, license: str) -> bool:
        """
        Determines if a given license is allowed based on the jurisdiction.
        """
        if self.jurisdiction == "US":
            return True  # All licenses are allowed in US jurisdiction
        elif self.jurisdiction == "IN":
            return license not in ["unknown"]  # Exclude unknown licenses in India
        return False

    def get_quote_limit(self) -> int:
        """
        Returns the maximum allowed quote length based on jurisdiction.
        """
        if self.jurisdiction == "US":
            return 25  # Max quote length for US
        elif self.jurisdiction == "IN":
            return 15  # Max quote length for India
        return 0

def filter_chunks_by_policy(chunks: List[Dict], policy: JurisdictionPolicy) -> List[Dict]:
    """
    Filters chunks based on the jurisdiction policy.
    
    Args:
        chunks: A list of chunks to filter.
        policy: An instance of JurisdictionPolicy to apply.

    Returns:
        A list of chunks that are allowed by the policy.
    """
    filtered_chunks = []
    for chunk in chunks:
        if policy.is_license_allowed(chunk['license']):
            filtered_chunks.append(chunk)
    return filtered_chunks