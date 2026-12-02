"""Dense semantic index: TF-IDF + truncated SVD (Latent Semantic Analysis).

The corpus is projected into a low-rank latent space learned from term
co-occurrence, so passages can match a question that shares *related* words
rather than identical ones. It needs only numpy, which keeps the serverless
bundle small (no torch, sentence-transformers or vector database).

The same latent vectors are reduced to 3-D with PCA for the UI's "knowledge
galaxy", and a question is folded into that space with the same transform.
"""

import math
from collections import Counter

from grounded.index.tokenizer import tokenize

try:
    import numpy as np
except ImportError:  # pragma: no cover - numpy is a declared dependency
    np = None


def _unit_rows(matrix):
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.clip(norms, 1e-12, None)


class SemanticIndex:
    """Latent semantic vectors for every chunk, plus a 3-D projection of them."""

    def __init__(self, max_dims: int = 64, energy: float = 0.9):
        self.max_dims = max_dims
        self.energy = energy  # share of singular-value energy the latent space keeps
        self.ids: list[int] = []
        self._row: dict[int, int] = {}
        self.vocab: dict[str, int] = {}
        self.idf = None
        self.components = None  # (dims x vocab): term -> latent projection
        self.vectors = None  # (chunks x dims), L2-normalised
        self._pca_mean = None
        self._pca_axes = None
        self._pca_scale = 1.0
        self.coords = None  # (chunks x 3), roughly in [-1, 1]

    @property
    def available(self) -> bool:
        return np is not None and self.vectors is not None

    @property
    def dims(self) -> int:
        return 0 if self.vectors is None else int(self.vectors.shape[1])

    def __len__(self) -> int:
        return len(self.ids)

    # building -----------------------------------------------------------------

    def build(self, rows: list[tuple[int, str]]) -> None:
        self.ids = [chunk_id for chunk_id, _ in rows]
        self._row = {chunk_id: i for i, chunk_id in enumerate(self.ids)}
        self.vectors = self.coords = None
        if np is None or len(rows) < 2:
            return

        counts = [Counter(tokenize(text)) for _, text in rows]
        vocab: dict[str, int] = {}
        for c in counts:
            for term in c:
                vocab.setdefault(term, len(vocab))
        if not vocab:
            return

        n = len(rows)
        tfidf = np.zeros((n, len(vocab)))
        df = np.zeros(len(vocab))
        for i, c in enumerate(counts):
            for term, freq in c.items():
                j = vocab[term]
                tfidf[i, j] = 1.0 + math.log(freq)  # sublinear term frequency
                df[j] += 1
        idf = np.log((1 + n) / (1 + df)) + 1.0  # smoothed idf
        tfidf = _unit_rows(tfidf * idf)

        # Truncated SVD: keep the smallest rank that holds `energy` of the spectrum.
        _, singular, vt = np.linalg.svd(tfidf, full_matrices=False)
        energy = np.cumsum(singular**2) / max(float(np.sum(singular**2)), 1e-12)
        k = int(np.searchsorted(energy, self.energy) + 1)
        k = max(2, min(k, self.max_dims, len(singular)))
        components = vt[:k]

        self.vocab, self.idf, self.components = vocab, idf, components
        self.vectors = _unit_rows(tfidf @ components.T)
        self._fit_projection()

    def _fit_projection(self) -> None:
        """PCA of the latent vectors down to three axes, for visualisation."""
        mean = self.vectors.mean(axis=0)
        centred = self.vectors - mean
        _, _, axes = np.linalg.svd(centred, full_matrices=False)
        axes = axes[:3]
        if axes.shape[0] < 3:  # tiny corpora: pad with zero axes
            axes = np.vstack([axes, np.zeros((3 - axes.shape[0], axes.shape[1]))])
        coords = centred @ axes.T
        scale = float(np.abs(coords).max()) or 1.0
        self._pca_mean, self._pca_axes, self._pca_scale = mean, axes, scale
        self.coords = coords / scale

    # querying -----------------------------------------------------------------

    def embed(self, text: str):
        """Latent vector for arbitrary text, or None if it shares no vocabulary."""
        if not self.available:
            return None
        vec = np.zeros(len(self.vocab))
        for term, freq in Counter(tokenize(text)).items():
            j = self.vocab.get(term)
            if j is not None:
                vec[j] = 1.0 + math.log(freq)
        if not vec.any():
            return None
        latent = (vec * self.idf) @ self.components.T
        norm = np.linalg.norm(latent)
        return latent / norm if norm > 1e-12 else None

    def vector(self, chunk_id: int):
        row = self._row.get(chunk_id)
        return None if row is None or self.vectors is None else self.vectors[row]

    def search(self, query: str, top_k: int = 5) -> list[tuple[int, float]]:
        q = self.embed(query)
        if q is None:
            return []
        sims = self.vectors @ q
        order = np.argsort(-sims)[:top_k]
        return [(self.ids[i], float(sims[i])) for i in order if sims[i] > 0]

    def similarity(self, a: int, b: int) -> float:
        va, vb = self.vector(a), self.vector(b)
        return 0.0 if va is None or vb is None else float(va @ vb)

    def project(self, latent) -> list[float] | None:
        if latent is None or self._pca_axes is None:
            return None
        point = ((latent - self._pca_mean) @ self._pca_axes.T) / self._pca_scale
        return [round(float(v), 4) for v in point]

    def project_query(self, query: str) -> list[float] | None:
        return self.project(self.embed(query))

    def points(self) -> list[tuple[int, float, float, float]]:
        if self.coords is None:
            return []
        return [
            (chunk_id, *(round(float(v), 4) for v in self.coords[i])) for i, chunk_id in enumerate(self.ids)
        ]
