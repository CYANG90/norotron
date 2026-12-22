# Neural Vault, Detailed Clean-Room Design

Pattern only. This is not a private implementation replica.

## Picture
Library vault: originals in locked stacks, summary cards in front,
date stamps on every card, old cards marked superseded, disputed cards
flagged, librarian cites stack location for every answer.

## Record model
- id, content hash, original evidence pointer
- recorded_at: when system learned it
- valid_from / valid_to: when fact was true in world
- state: active, superseded, disputed
- provenance: source, author, confidence
- supersedes / superseded_by links

## Write path
Append-only events, hash-chained log, replay and branch rollback.
Corrections create new records, old records stay as history.

## Read path
Hybrid RAG retrieval, temporal filter, provenance context pack,
answer with citations or abstain. See `rag-architecture.md`.

## Reference store
`src/memory/temporal_store.py` is a synthetic teaching implementation:
add, supersede, dispute, current-only query, keyword search.
