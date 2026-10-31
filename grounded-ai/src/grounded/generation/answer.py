# answer.py

from typing import List, Dict, Any

class Answer:
    """
    Class to construct the final answer for user queries, including citations and compliance information.
    """

    def __init__(self, answer_text: str, citations: List[Dict[str, Any]], compliance_info: Dict[str, Any]):
        """
        Initializes the Answer object.

        Args:
            answer_text (str): The generated answer text.
            citations (List[Dict[str, Any]]): List of citations associated with the answer.
            compliance_info (Dict[str, Any]): Compliance information related to the answer.
        """
        self.answer_text = answer_text
        self.citations = citations
        self.compliance_info = compliance_info

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts the Answer object to a dictionary representation.

        Returns:
            Dict[str, Any]: Dictionary containing answer text, citations, and compliance information.
        """
        return {
            "answer": self.answer_text,
            "citations": self.citations,
            "compliance": self.compliance_info
        }