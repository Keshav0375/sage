# Research plan: step rag (RAG designs on AWS)

Budget: 3 usd / 60 min; 1 coordinator, 4 workers in total (3 readers + 1 writer), 1 skeptic.
Stop when each question has a sourced answer, or the budget is spent.

1. Which 5-7 distinct RAG designs on AWS exist in official references and production systems?
2. For each: request path, ingest path, compute, vector store, tenant isolation, streaming, scaling limit, fixed monthly cost at low load, operations, good fit.
3. How do multi-tenant or financial RAG systems isolate tenants, cite sources, refuse weak answers?
4. Against FinAdvisor: as good or better, weaker, and 3-5 changes the evidence supports (with cost)?

Readers: A = AWS docs (limits, prices); B = reference architectures; C = production and financial systems.
Q4 is reasoning by the scope from A-C and the binding arch. r2 (multi-tenant KB, pgvector, secure RAG) and r5 are reused.
