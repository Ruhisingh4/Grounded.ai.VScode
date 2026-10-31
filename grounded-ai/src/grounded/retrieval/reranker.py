# reranker.py

from typing import List, Dict

def rerank_chunks(chunks: List[Dict], query_embedding: List[float], scoring_function) -> List[Dict]:
    """
    Rerank the retrieved chunks based on their relevance to the query.

    Args:
        chunks (List[Dict]): A list of chunks to be reranked, where each chunk is represented as a dictionary.
        query_embedding (List[float]): The embedding of the user's query.
        scoring_function: A function that takes a chunk and a query embedding and returns a relevance score.

    Returns:
        List[Dict]: The reranked list of chunks, sorted by relevance score in descending order.
    """
    for chunk in chunks:
        chunk['score'] = scoring_function(chunk['embedding'], query_embedding)

    return sorted(chunks, key=lambda x: x['score'], reverse=True)