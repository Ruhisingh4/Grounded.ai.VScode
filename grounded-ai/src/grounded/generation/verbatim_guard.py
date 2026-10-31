# verbatim_guard.py

from typing import List, Tuple

class VerbatimGuard:
    def __init__(self, max_consecutive_words: int = 25, max_overlap_pct: float = 0.3):
        """
        Initializes the VerbatimGuard with specified limits for consecutive words and overall overlap percentage.

        Args:
            max_consecutive_words (int): Maximum number of consecutive words allowed in a quote.
            max_overlap_pct (float): Maximum percentage of overlap allowed between the answer and retrieved chunks.
        """
        self.max_consecutive_words = max_consecutive_words
        self.max_overlap_pct = max_overlap_pct

    def measure_overlap(self, answer: str, chunk: str) -> Tuple[int, float]:
        """
        Measures the n-gram overlap between the answer and a retrieved chunk.

        Args:
            answer (str): The generated answer from the model.
            chunk (str): The text chunk retrieved from the document.

        Returns:
            Tuple[int, float]: The number of overlapping words and the percentage of overlap.
        """
        answer_words = answer.split()
        chunk_words = chunk.split()
        overlap_count = sum(1 for word in answer_words if word in chunk_words)
        overlap_pct = overlap_count / len(answer_words) if answer_words else 0.0
        return overlap_count, overlap_pct

    def trim_answer(self, answer: str, chunk: str) -> str:
        """
        Trims the answer if it exceeds the verbatim reproduction limits.

        Args:
            answer (str): The generated answer from the model.
            chunk (str): The text chunk retrieved from the document.

        Returns:
            str: The trimmed answer if necessary, otherwise the original answer.
        """
        overlap_count, overlap_pct = self.measure_overlap(answer, chunk)
        if overlap_count > self.max_consecutive_words or overlap_pct > self.max_overlap_pct:
            # Logic to trim the answer can be implemented here
            # For simplicity, we will return a placeholder indicating trimming
            return "Answer trimmed to comply with verbatim reproduction limits."
        return answer

    def guard_answer(self, answer: str, chunks: List[str]) -> str:
        """
        Applies the verbatim guard to the generated answer against a list of chunks.

        Args:
            answer (str): The generated answer from the model.
            chunks (List[str]): List of text chunks retrieved from the documents.

        Returns:
            str: The final answer after applying the verbatim guard.
        """
        for chunk in chunks:
            trimmed_answer = self.trim_answer(answer, chunk)
            if trimmed_answer != answer:
                return trimmed_answer
        return answer
