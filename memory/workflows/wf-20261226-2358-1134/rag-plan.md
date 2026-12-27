# rag plan (step rag, attempt 1)
Out dir: /Users/keshav/Projects/sage/context/finadvisor/library/research/r6/
| step | worker | output | done-when | state |
|---|---|---|---|---|
| A | researcher:docs-reader sonnet low | rag-evidence-aws-docs.md | A1-A7 answered or NOT FOUND; URL+date+quote per fact | running |
| B | researcher:reference-scout sonnet low | rag-evidence-references.md | B1-B7 + tenant isolation answered or NOT FOUND; same evidence rule | running |
| C | researcher:reference-scout sonnet low | rag-evidence-production.md | C1-C3 answered or NOT FOUND; same evidence rule | running |
Check: coordinator reads files against done-when (brief: no skeptic). Max one send-back per worker, missing question only.
