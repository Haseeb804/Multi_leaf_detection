from __future__ import annotations

import asyncio
import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from app.config import Settings
from app.rag.bm25 import rank_passages


def _strip_html(value: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(without_tags)).strip()


def _passage(
    *, kind: str, title: str, text: str, url: str, publisher: str, year: Any = None
) -> dict[str, Any]:
    return {
        "kind": kind,
        "title": _strip_html(title),
        "text": _strip_html(text),
        "url": url,
        "publisher": publisher,
        "year": int(year) if str(year or "").isdigit() else None,
    }


class LocalKnowledgeBase:
    def __init__(self, directory: Path):
        self.directory = Path(directory)

    def retrieve(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        if not self.directory.is_dir():
            return []
        passages: list[dict[str, Any]] = []
        for path in sorted((*self.directory.glob("*.md"), *self.directory.glob("*.txt"))):
            if path.name.lower() == "readme.md":
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                continue
            headers: dict[str, str] = {}
            while lines and ":" in lines[0]:
                key, value = lines[0].split(":", 1)
                key = key.strip().lower()
                if key not in {"title", "publisher", "url"}:
                    break
                headers[key] = value.strip()
                lines.pop(0)
            chunks = _chunk_text("\n".join(lines).strip(), 900)
            for index, chunk in enumerate(chunks):
                passages.append(
                    _passage(
                        kind="local",
                        title=headers.get("title", path.stem)
                        + (f" ({index + 1})" if len(chunks) > 1 else ""),
                        text=chunk,
                        url=headers.get("url", f"local://{quote(path.name)}"),
                        publisher=headers.get("publisher", "Local knowledge base"),
                    )
                )
        ranked = rank_passages(passages, query, max(top_k * 3, top_k))
        return [item for item in ranked if item["text"]][:top_k]


class ExternalRetrievers:
    def __init__(self, client: httpx.AsyncClient, settings: Settings):
        self.client = client
        self.settings = settings

    async def retrieve_all(self, query: str) -> list[dict[str, Any]]:
        calls = []
        if self.settings.enable_europepmc:
            calls.append(self.europe_pmc(query))
        if self.settings.enable_openalex:
            calls.append(self.openalex(query))
        if self.settings.enable_wikipedia:
            calls.append(self.wikipedia(query))
        results = await asyncio.gather(*calls, return_exceptions=True)
        return [
            passage
            for result in results
            if isinstance(result, list)
            for passage in result
        ]

    async def europe_pmc(self, query: str) -> list[dict[str, Any]]:
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
        params = {
            "query": query,
            "format": "json",
            "pageSize": 8,
            "resultType": "core",
        }
        try:
            response = await self.client.get(
                url, params=params, timeout=self.settings.retrieval_timeout_s
            )
            response.raise_for_status()
            items = response.json().get("resultList", {}).get("result", [])
            if not items and " AND " in query:
                params["query"] = query.replace(" AND ", " ")
                response = await self.client.get(
                    url, params=params, timeout=self.settings.retrieval_timeout_s
                )
                response.raise_for_status()
                items = response.json().get("resultList", {}).get("result", [])
            passages = []
            for item in items:
                doi = item.get("doi")
                article_id = item.get("id")
                article_url = (
                    f"https://doi.org/{doi}"
                    if doi
                    else f"https://europepmc.org/article/MED/{article_id}"
                )
                passages.append(
                    _passage(
                        kind="europepmc",
                        title=item.get("title", "Untitled article"),
                        text=item.get("abstractText", ""),
                        url=article_url,
                        publisher=item.get("journalTitle", "Europe PMC"),
                        year=item.get("pubYear"),
                    )
                )
            return passages
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return []

    async def openalex(self, query: str) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "search": query,
            "per-page": 8,
            "filter": "has_abstract:true",
        }
        if self.settings.contact_email:
            params["mailto"] = self.settings.contact_email
        try:
            response = await self.client.get(
                "https://api.openalex.org/works",
                params=params,
                timeout=self.settings.retrieval_timeout_s,
            )
            response.raise_for_status()
            passages = []
            for work in response.json().get("results", []):
                inverted = work.get("abstract_inverted_index") or {}
                max_index = max(
                    (max(indices) for indices in inverted.values() if indices),
                    default=-1,
                )
                words = [""] * (max_index + 1)
                for word, indices in inverted.items():
                    for index in indices:
                        words[index] = word
                publisher = (
                    work.get("primary_location", {})
                    .get("source", {})
                    .get("display_name")
                    or "OpenAlex"
                )
                passages.append(
                    _passage(
                        kind="openalex",
                        title=work.get("title", "Untitled work"),
                        text=" ".join(words),
                        url=work.get("doi") or work.get("id", ""),
                        publisher=publisher,
                        year=work.get("publication_year"),
                    )
                )
            return passages
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return []

    async def wikipedia(self, query: str) -> list[dict[str, Any]]:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 0,
            "gsrlimit": 6,
            "prop": "extracts|info",
            "exintro": 1,
            "explaintext": 1,
            "exchars": 1500,
            "inprop": "url",
            "format": "json",
            "redirects": 1,
        }
        try:
            response = await self.client.get(
                "https://en.wikipedia.org/w/api.php",
                params=params,
                timeout=self.settings.retrieval_timeout_s,
            )
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {}).values()
            return [
                _passage(
                    kind="wikipedia",
                    title=page.get("title", ""),
                    text=page.get("extract", ""),
                    url=page.get("fullurl", ""),
                    publisher="Wikipedia",
                )
                for page in pages
            ]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return []


def _chunk_text(text: str, limit: int) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        while len(paragraph) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(paragraph[:limit])
            paragraph = paragraph[limit:]
        if current and len(current) + len(paragraph) + 2 > limit:
            chunks.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}".strip()
    if current:
        chunks.append(current)
    return chunks