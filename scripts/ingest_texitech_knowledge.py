"""Ingest public Texitech pages into the existing RAG pipeline."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai_services.rag.retriever import RagRetriever  # noqa: E402
from crawlers.texitech.crawler import TexitechCrawler  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Crawl and index public Texitech company knowledge"
    )
    parser.add_argument("--max-pages", type=int, default=30)
    args = parser.parse_args()

    crawler = TexitechCrawler(max_pages=max(1, args.max_pages))
    report = crawler.crawl()
    retriever = RagRetriever()

    indexed_documents = 0
    indexed_chunks = 0
    for document in report.indexed:
        chunk_ids = retriever.index_texitech_document(
            source_url=document.source_url,
            content=document.content,
            title=document.title,
            document_type=document.document_type,
            retrieved_at=document.retrieved_at,
            content_hash=document.content_hash,
        )
        if chunk_ids:
            indexed_documents += 1
            indexed_chunks += len(chunk_ids)
            logger.info(
                "Indexed Texitech document",
                extra={
                    "source_url": document.source_url,
                    "chunks": len(chunk_ids),
                },
            )

    collection = retriever._collection("texitech")
    logger.info(
        "Texitech knowledge ingestion completed",
        extra={
            "sitemap_urls": report.sitemap_urls,
            "retrieved_pages": len(report.indexed),
            "indexed_documents": indexed_documents,
            "indexed_chunks": indexed_chunks,
            "total_collection_chunks": collection.count(),
            "inaccessible_pages": len(report.inaccessible),
        },
    )
    for item in report.inaccessible:
        logger.warning(
            "Texitech page inaccessible",
            extra={
                "source_url": item["source_url"],
                "reason": item["reason"],
            },
        )
    return 0 if indexed_documents else 1


if __name__ == "__main__":
    raise SystemExit(main())
