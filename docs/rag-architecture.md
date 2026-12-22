# RAG Architecture (Clean-Room)

Design pattern only. No private data, indexes, prompts, thresholds, or
eval sets ship here.

```mermaid
flowchart LR
  A[Original evidence] --> B[Chunk + metadata]
  B --> C[Embeddings]
  B --> D[Keyword index]
  C --> E[Hybrid retrieval]
  D --> E
  E --> F[Rerank]
  F --> G[Temporal filter: active only]
  G --> H[Context pack + provenance]
  H --> I[Answer or abstain]
  I --> J[Eval gates]
```

## Ingest
1. Preserve original evidence unchanged, content-addressed by hash.
2. Chunk by meaning boundaries, keep source, recorded date, valid date,
   author, confidence, state: active, superseded, disputed.
3. Summaries are views linked to originals, never replacements.

## Retrieve
1. Hybrid search: vector similarity plus keyword exact match.
2. Rerank for relevance, recency, provenance quality.
3. Temporal filter: superseded facts are history, never current answers.
4. Contradictions surface as disputed, never silently merged.

## Answer
1. Context pack carries citations/provenance for every claim.
2. Abstain when evidence is weak, stale, or disputed.
3. Separate verified fact, inference, speculation in output.

## Eval gates
- Compression recall: summary must recover original key facts.
- Dedup precision: near-duplicates must not merge distinct facts.
- Cold-tier retrieval: old evidence must still be findable.
- Cache staleness: zero superseded facts served as current.
- End-to-end QA on held-out questions, labeled synthetic or real.
Retrieval scores alone never prove answer quality.

## Privacy
Local only by default. Embeddings, indexes, and memory stay on owner
hardware unless owner approves a named transfer.
