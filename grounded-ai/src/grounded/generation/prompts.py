# prompts.py

"""
This module defines prompt templates for generating queries to the language model.
"""

from typing import Dict

class PromptTemplates:
    """
    A class to hold various prompt templates used for generating queries to the language model.
    """

    @staticmethod
    def generate_answer_prompt(question: str, context: str) -> str:
        """
        Generates a prompt for the language model to answer a question based on the provided context.

        Args:
            question (str): The question to be answered.
            context (str): The context from which the answer should be derived.

        Returns:
            str: The formatted prompt for the language model.
        """
        return f"Based on the following context, answer the question:\n\nContext: {context}\n\nQuestion: {question}\n\nAnswer:"

    @staticmethod
    def generate_citation_prompt(citations: Dict[int, str]) -> str:
        """
        Generates a prompt for formatting citations.

        Args:
            citations (Dict[int, str]): A dictionary mapping citation numbers to their respective details.

        Returns:
            str: The formatted citation prompt.
        """
        citation_texts = [f"[{num}] {details}" for num, details in citations.items()]
        return "Citations:\n" + "\n".join(citation_texts)