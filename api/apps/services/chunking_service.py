#
#  Custom Chunking Service — decoupled from embedding.
#  This file is a custom addition for standalone chunking API.
#  It does NOT modify any upstream files, keeping the repo syncable.
#
import logging

from common.misc_utils import thread_pool_exec
from rag.app import naive


async def chunk_only(filename: str, binary: bytes, parser_config: dict = None, lang: str = "Chinese") -> dict:
    """
    Parse a document and return chunk texts without embedding.

    Reuses the same `naive.chunk()` function that task_executor uses,
    so chunking behavior is identical to the standard pipeline.

    Args:
        filename: Original filename (used for parser dispatch by extension).
        binary: Raw file bytes.
        parser_config: Optional parser configuration dict. Supported keys:
            - chunk_token_num (int, default 512)
            - delimiter (str, default "\\n!?。；！？")
            - layout_recognize (str, default "DeepDOC")
            - children_delimiter (str)
            - overlapped_percent (float)
            - table_context_size (int)
            - image_context_size (int)
        lang: Language hint, "Chinese" or "English". Default "Chinese".

    Returns:
        dict with keys:
            - chunks: list of chunk dicts, each with "index", "text", "doc_type", "image"
            - total: total number of chunks
    """
    if parser_config is None:
        parser_config = {}

    cks = await thread_pool_exec(
        naive.chunk,
        filename,
        binary=binary,
        lang=lang,
        callback=lambda _prog, _msg: None,
        parser_config=parser_config,
    )

    if not cks:
        return {"chunks": [], "total": 0}

    results = []
    for i, c in enumerate(cks):
        # Determine doc_type from chunk metadata
        doc_type = "text"
        if c.get("image"):
            doc_type = "image"
        if c.get("doc_type_kwd"):
            doc_type = c["doc_type_kwd"]

        results.append({
            "index": i,
            "text": c.get("content_with_weight", ""),
            "doc_type": doc_type,
            "image": c.get("image", ""),
        })

    return {"chunks": results, "total": len(results)}
