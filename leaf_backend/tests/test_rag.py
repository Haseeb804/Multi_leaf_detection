from __future__ import annotations

from app.rag.bm25 import BM25
from app.rag.service import _parse_json, _sanitize_text


def test_bm25_ranks_relevant_document_first() -> None:
    ranker = BM25(["onion purple blotch management", "mango irrigation schedule"])
    assert ranker.rank("onion purple blotch", 2)[0][0] == 0


def test_json_fence_and_surrounding_text_are_parsed() -> None:
    assert _parse_json('```json\n{"summary":"ok"}\n```') == {"summary": "ok"}
    assert _parse_json('Here is the result: {"summary":"ok"}') == {"summary": "ok"}


def test_invalid_citation_numbers_are_removed() -> None:
    assert _sanitize_text("Use this [1], ignore [9] and [0].", 1) == "Use this [1], ignore  and ."
