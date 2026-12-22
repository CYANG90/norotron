# Neural Vault Design

Design pattern only. No private implementation, data, or records ship here.

## Problem
Agent memory fails when summaries replace evidence, stale facts stay current,
and retrieval scores get quoted as answer quality.

## Principles
1. Original evidence preserved. Summary is a view, never a replacement.
2. Hash means integrity, not truth.
3. Every fact carries recorded date and valid date.
4. States: active, superseded, disputed. Superseded is never served current.
5. Provenance and confidence travel with every claim.
6. Contradictions stay visible until resolved, never silently merged.
7. Gates block and roll back: compression recall, dedup precision,
   cold-tier retrieval, cache staleness.
8. Local only by default. Nothing leaves, nothing comes in, unless the
   owner explicitly approves a named transfer.

## Synthetic example
See `examples/synthetic-memory/records.json`.

## Honesty
Synthetic and retrieval metrics are labeled as such. They do not prove
answering quality. Measure end-to-end on your own held-out questions.
