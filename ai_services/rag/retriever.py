"""Separate, attributed RAG knowledge sources backed by ChromaDB."""

from __future__ import annotations

import hashlib
import math
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

KnowledgeSource = Literal["texitech", "tshop"]


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    source_url: str
    retrieved_at: str
    knowledge_source: KnowledgeSource
    title: str | None = None
    document_type: str = "other"
    content_hash: str = ""
    score: float = 0.0
    stale: bool = False


class LocalHashEmbedding:
    """Deterministic local fallback embedding that requires no model download."""

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    def __call__(self, input: list[str]) -> list[list[float]]:
        return [self.embed(text) for text in input]

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9]+", text.casefold())
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[bucket] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector


class RagRetriever:
    COLLECTIONS: dict[KnowledgeSource, str] = {
        "texitech": "texitech_company_knowledge",
        "tshop": "tshop_product_catalogue",
    }

    def __init__(
        self,
        persist_directory: str | os.PathLike[str] = "data/chroma",
        top_k: int = 5,
        minimum_score: float = 0.12,
        max_age: timedelta = timedelta(hours=24),
        embedding: LocalHashEmbedding | None = None,
    ) -> None:
        self.persist_directory = Path(persist_directory)
        self.top_k = top_k
        self.minimum_score = minimum_score
        self.max_age = max_age
        self.embedding = embedding or LocalHashEmbedding()
        self._client: object | None = None

    def _get_client(self) -> object:
        if self._client is None:
            try:
                import chromadb
                from chromadb.config import Settings
            except ImportError as exc:
                raise RuntimeError(
                    "ChromaDB is required for RAG retrieval"
                ) from exc

            self.persist_directory.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(
                path=str(self.persist_directory),
                settings=Settings(anonymized_telemetry=False),
            )
        return self._client

    def _collection(self, source: KnowledgeSource) -> object:
        client = self._get_client()
        return client.get_or_create_collection(
            name=self.COLLECTIONS[source],
            metadata={"hnsw:space": "cosine"},
        )

    @staticmethod
    def chunk_text(
        text: str,
        target_chars: int = 2800,
        overlap_chars: int = 400,
    ) -> list[str]:
        cleaned = re.sub(r"\s+", " ", text).strip()
        if not cleaned:
            return []
        if len(cleaned) <= target_chars:
            return [cleaned]

        chunks: list[str] = []
        start = 0
        while start < len(cleaned):
            end = min(start + target_chars, len(cleaned))
            if end < len(cleaned):
                sentence_break = cleaned.rfind(". ", start, end)
                if sentence_break > start:
                    end = sentence_break + 1
            chunk = cleaned[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end >= len(cleaned):
                break
            start = max(start + 1, end - overlap_chars)
        return chunks

    def index_document(
        self,
        source_url: str,
        content: str,
        knowledge_source: KnowledgeSource,
        *,
        title: str | None = None,
        document_type: str = "other",
        retrieved_at: datetime | str | None = None,
        content_hash: str | None = None,
    ) -> list[str]:
        """Chunk and atomically refresh one source URL in its own collection."""
        if knowledge_source not in self.COLLECTIONS:
            raise ValueError(f"Unknown knowledge source: {knowledge_source}")

        chunks = self.chunk_text(content)
        if not chunks:
            return []
        retrieved = self._parse_retrieved_at(retrieved_at)
        digest = content_hash or hashlib.sha256(content.encode("utf-8")).hexdigest()
        collection = self._collection(knowledge_source)

        existing = collection.get(
            where={"source_url": source_url},
            include=["metadatas"],
        )
        existing_ids = list(existing.get("ids", []))

        ids: list[str] = []
        documents: list[str] = []
        embeddings: list[list[float]] = []
        metadatas: list[dict[str, object]] = []
        for index, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{knowledge_source}|{source_url}|{digest}|{index}".encode()
            ).hexdigest()
            ids.append(chunk_id)
            documents.append(chunk)
            embeddings.append(self.embedding.embed(chunk))
            metadatas.append(
                {
                    "knowledge_source": knowledge_source,
                    "source_url": source_url,
                    "title": title or "",
                    "document_type": document_type,
                    "retrieved_at": retrieved.isoformat(),
                    "content_hash": digest,
                    "chunk_index": index,
                }
            )

        if existing_ids:
            stale_ids = [chunk_id for chunk_id in existing_ids if chunk_id not in ids]
            if stale_ids:
                collection.delete(ids=stale_ids)

        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return ids

    def refresh_document(self, **kwargs: object) -> list[str]:
        return self.index_document(**kwargs)  # type: ignore[arg-type]

    def index_texitech_document(
        self,
        *,
        source_url: str,
        content: str,
        title: str | None = None,
        retrieved_at: datetime | str | None = None,
        content_hash: str | None = None,
        document_type: str = "company",
    ) -> list[str]:
        return self.index_document(
            source_url=source_url,
            content=content,
            knowledge_source="texitech",
            title=title,
            document_type=document_type,
            retrieved_at=retrieved_at,
            content_hash=content_hash,
        )

    def index_tshop_product(
        self,
        *,
        product: object,
        retrieved_at: datetime | str | None = None,
    ) -> list[str]:
        """Index only descriptive catalogue facts; never vectorize prices."""
        name = str(getattr(product, "name", "")).strip()
        description = getattr(product, "description", None)
        brand = getattr(product, "brand", None)
        category = getattr(product, "category", None)
        specifications = getattr(product, "specifications", {}) or {}
        source_url = str(getattr(product, "source_url", "")).strip()
        content_hash = str(getattr(product, "content_hash", "")).strip()
        if not source_url:
            return []

        parts = [name]
        if brand:
            parts.append(f"Brand: {brand}")
        if category:
            parts.append(f"Category: {category}")
        if description:
            parts.append(str(description))
        for key, value in specifications.items():
            parts.append(f"{key}: {value}")
        return self.index_document(
            source_url=source_url,
            content="\n".join(part for part in parts if part),
            knowledge_source="tshop",
            title=name or None,
            document_type="product",
            retrieved_at=retrieved_at
            or getattr(product, "retrieved_at", None),
            content_hash=content_hash or None,
        )

    def remove_source(self, source_url: str, knowledge_source: KnowledgeSource) -> int:
        collection = self._collection(knowledge_source)
        existing = collection.get(
            where={"source_url": source_url},
            include=["metadatas"],
        )
        ids = list(existing.get("ids", []))
        if ids:
            collection.delete(ids=ids)
        return len(ids)

    def retrieve(
        self,
        query: str,
        limit: int | None = None,
        knowledge_source: KnowledgeSource | None = None,
        *,
        include_stale: bool = False,
    ) -> list[RetrievedChunk]:
        """Hybrid semantic and keyword search, restricted to one authority."""
        needle = query.strip()
        if not needle:
            return []
        result_limit = limit or self.top_k
        sources: Iterable[KnowledgeSource] = (
            (knowledge_source,)
            if knowledge_source is not None
            else ("texitech", "tshop")
        )

        combined: list[RetrievedChunk] = []
        for source in sources:
            collection = self._collection(source)
            candidate_count = min(max(result_limit * 3, 10), 50)
            candidates: list[RetrievedChunk] = []
            try:
                if collection.count() > 0:
                    semantic = collection.query(
                        query_embeddings=[self.embedding.embed(needle)],
                        n_results=min(
                            candidate_count,
                            collection.count(),
                        ),
                        include=["documents", "metadatas", "distances"],
                    )
                    candidates = self._semantic_results(semantic)
            except Exception as exc:
                import logging

                logging.getLogger(__name__).warning(
                    "Chroma semantic query failed; using keyword retrieval",
                    extra={"knowledge_source": source, "error": str(exc)},
                )
            candidates.extend(self._keyword_results(collection, needle))

            unique: dict[str, RetrievedChunk] = {}
            for candidate in candidates:
                key = f"{candidate.source_url}|{candidate.text}"
                current = unique.get(key)
                if current is None or candidate.score > current.score:
                    unique[key] = candidate

            ranked = sorted(
                unique.values(),
                key=lambda chunk: chunk.score,
                reverse=True,
            )
            for chunk in ranked:
                if chunk.stale and not include_stale:
                    continue
                if chunk.score >= self.minimum_score:
                    combined.append(chunk)

        combined.sort(
            key=lambda chunk: (chunk.score, chunk.retrieved_at),
            reverse=True,
        )
        return combined[:result_limit]

    def keyword_search(
        self,
        query: str,
        knowledge_source: KnowledgeSource,
        limit: int = 5,
    ) -> list[RetrievedChunk]:
        collection = self._collection(knowledge_source)
        results = self._keyword_results(collection, query)
        return sorted(results, key=lambda chunk: chunk.score, reverse=True)[:limit]

    def is_stale(
        self,
        retrieved_at: datetime | str,
        now: datetime | None = None,
    ) -> bool:
        parsed = self._parse_retrieved_at(retrieved_at)
        current = now or datetime.now(UTC)
        if current.tzinfo is None:
            current = current.replace(tzinfo=UTC)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return current - parsed > self.max_age

    def _semantic_results(
        self,
        response: dict[str, object],
    ) -> list[RetrievedChunk]:
        documents = (response.get("documents") or [[]])[0]
        metadatas = (response.get("metadatas") or [[]])[0]
        distances = (response.get("distances") or [[]])[0]
        results: list[RetrievedChunk] = []
        for text, metadata, distance in zip(
            documents,
            metadatas,
            distances,
            strict=False,
        ):
            if not isinstance(text, str) or not isinstance(metadata, dict):
                continue
            retrieved_at = str(metadata.get("retrieved_at", ""))
            score = 1.0 / (1.0 + max(float(distance), 0.0))
            source = str(metadata.get("knowledge_source", "texitech"))
            if source not in ("texitech", "tshop"):
                continue
            results.append(
                RetrievedChunk(
                    text=text,
                    source_url=str(metadata.get("source_url", "")),
                    retrieved_at=retrieved_at,
                    knowledge_source=source,
                    title=self._optional_metadata(metadata, "title"),
                    document_type=str(metadata.get("document_type", "other")),
                    content_hash=str(metadata.get("content_hash", "")),
                    score=score,
                    stale=self.is_stale(retrieved_at) if retrieved_at else False,
                )
            )
        return results

    def _keyword_results(
        self,
        collection: object,
        query: str,
    ) -> list[RetrievedChunk]:
        response = collection.get(include=["documents", "metadatas"])
        documents = list(response.get("documents", []))
        metadatas = list(response.get("metadatas", []))
        query_terms = set(re.findall(r"[a-z0-9]+", query.casefold()))
        if not query_terms:
            return []

        results: list[RetrievedChunk] = []
        for text, metadata in zip(documents, metadatas, strict=False):
            if not isinstance(text, str) or not isinstance(metadata, dict):
                continue
            text_terms = set(re.findall(r"[a-z0-9]+", text.casefold()))
            matches = len(query_terms & text_terms)
            if not matches:
                continue
            coverage = matches / len(query_terms)
            score = 0.35 + (0.65 * coverage)
            retrieved_at = str(metadata.get("retrieved_at", ""))
            source = str(metadata.get("knowledge_source", "texitech"))
            if source not in ("texitech", "tshop"):
                continue
            results.append(
                RetrievedChunk(
                    text=text,
                    source_url=str(metadata.get("source_url", "")),
                    retrieved_at=retrieved_at,
                    knowledge_source=source,
                    title=self._optional_metadata(metadata, "title"),
                    document_type=str(metadata.get("document_type", "other")),
                    content_hash=str(metadata.get("content_hash", "")),
                    score=score,
                    stale=self.is_stale(retrieved_at) if retrieved_at else False,
                )
            )
        return results

    @staticmethod
    def _optional_metadata(metadata: dict[str, object], key: str) -> str | None:
        value = metadata.get(key)
        return str(value) if value not in (None, "") else None

    @staticmethod
    def _parse_retrieved_at(value: datetime | str | None) -> datetime:
        if isinstance(value, datetime):
            parsed = value
        elif value:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        else:
            parsed = datetime.now(UTC)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed

