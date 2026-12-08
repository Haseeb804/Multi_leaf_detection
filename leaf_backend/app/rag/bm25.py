from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from typing import Any


TOKEN_PATTERN = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


class BM25:
    def __init__(self, documents: Sequence[str], k1: float = 1.5, b: float = 0.75):
        self.documents = [tokenize(document) for document in documents]
        self.k1 = k1
        self.b = b
        self.avg_length = (
            sum(map(len, self.documents)) / len(self.documents)
            if self.documents
            else 0.0
        )
        self.term_frequencies = [Counter(document) for document in self.documents]
        self.document_frequencies = Counter(
            token for document in self.documents for token in set(document)
        )

    def scores(self, query: str) -> list[float]:
        terms = tokenize(query)
        count = len(self.documents)
        scores: list[float] = []
        for document, frequencies in zip(self.documents, self.term_frequencies):
            score = 0.0
            length = len(document)
            for term in terms:
                frequency = frequencies.get(term, 0)
                if not frequency:
                    continue
                df = self.document_frequencies[term]
                inverse_frequency = math.log1p((count - df + 0.5) / (df + 0.5))
                denominator = frequency + self.k1 * (
                    1 - self.b + self.b * length / max(self.avg_length, 1.0)
                )
                score += inverse_frequency * frequency * (self.k1 + 1) / denominator
            scores.append(score)
        return scores

    def rank(self, query: str, top_k: int) -> list[tuple[int, float]]:
        return sorted(
            enumerate(self.scores(query)), key=lambda item: item[1], reverse=True
        )[:top_k]


def rank_passages(
    passages: list[dict[str, Any]], query: str, top_k: int
) -> list[dict[str, Any]]:
    ranked = BM25([str(item.get("text", "")) for item in passages]).rank(query, top_k)
    return [passages[index] for index, score in ranked if score > 0]