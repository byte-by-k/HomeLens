"""Citation construction that never relies on model-generated filenames."""

from rag.models import Citation, RetrievedChunk


def citations_from_evidence(
    evidence_ids: list[str], chunks: list[RetrievedChunk]
) -> list[Citation]:
    by_id = {chunk.evidence_id: chunk for chunk in chunks}
    citations: list[Citation] = []
    seen: set[tuple[str, int]] = set()
    for evidence_id in evidence_ids:
        chunk = by_id.get(evidence_id)
        if not chunk:
            continue
        key = (chunk.source, chunk.page)
        if key not in seen:
            citations.append(Citation(source=chunk.source, page=chunk.page))
            seen.add(key)
    return citations
