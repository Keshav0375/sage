# finadvisor: architecture diagram

> Part of [architecture](architecture.md) · deep-dive index: [deep-dive/README.md](deep-dive/README.md)

FinAdvisor v3 on AWS (D1-D39, ADR-040 to ADR-057; [decision-v3.1](../library/research/r5/decision-v3.1.md)). Every node ends with the deep-dive file number that holds its detail. Six diagrams: context, containers, chat flow, ingest flow, deployment, delivery workflows. The v2 GCP diagrams are superseded (history in git).

## 1. System context

```mermaid
flowchart LR
    ADV["Advisor and tenant admin<br/>(browser SPA)<br/>01"]
    SYS["FinAdvisor (AWS us-east-1, one cell use1-a)<br/>04"]
    OAI["OpenAI API<br/>(chat, embeddings)<br/>03"]
    OLL["Ollama<br/>(local development only)<br/>12"]
    LF["Langfuse Hobby<br/>09"]
    SRC["Public sources<br/>(eCFR, SEC, EUR-Lex, legislation.gov.uk)<br/>03"]
    GH["GitHub Actions<br/>(dispatch workflows)<br/>14"]
    COG0["Amazon Cognito<br/>(login, JWKS)<br/>08"]
    ADV -->|HTTPS SSE + REST| SYS
    SYS -->|"HTTPS, only via Kong"| OAI
    SYS -.->|"local only, via Kong"| OLL
    ADV -.->|PKCE login| COG0
    SYS -.->|JWKS verify| COG0
    SYS -->|HTTPS traces and scores| LF
    SYS -->|HTTPS read-only| SRC
    GH -->|OIDC, terraform, run-task| SYS
```

## 2. Containers and data stores

```mermaid
flowchart TB
    ADV["Browser SPA (React)<br/>11"]
    subgraph edge["Edge"]
        CF["CloudFront + WAF flag<br/>04"]
        SPA[("S3 SPA bucket (OAC)<br/>04")]
        ALB["ALB (prefix list + secret header)<br/>04"]
    end
    COG["Cognito one pool<br/>08"]
    subgraph task["ECS service app: one Fargate ARM task (1 vCPU / 2 GB)"]
        KONG["kong 3.9.5 DB-less<br/>(edge and /llm routes, langfuse-tracer)<br/>04"]
        API["api (FastAPI): auth, principal, guards, retrieval, llm_gateway<br/>12"]
        WORKER["worker (outbox relay, online judge)<br/>04-1"]
    end
    subgraph rt["ecs run-task (ingest, eval-probe)"]
        RUNTASK["job: api image<br/>(migrate and drills run without a sidecar)<br/>14"]
        KSC["kong sidecar<br/>04"]
    end
    OAI["OpenAI API<br/>03"]
    OLL["Ollama (docker compose only)<br/>12"]
    LF["Langfuse Hobby<br/>09"]
    subgraph vpc["VPC private subnets"]
        PG[("RDS PG17 + pgvector 0.8.1 (RLS FORCE)<br/>chunks, answer_cache, outbox, ledgers<br/>05")]
    end
    subgraph s3["S3"]
        BRZ[("bronze / silver / quarantine<br/>05")]
        BOOT[("bootstrap bucket: state, evals, spend ledger, caches<br/>14")]
    end
    ATH["Athena + Glue + dbt-athena (gold)<br/>05"]
    SSM["SSM SecureString<br/>08"]
    OBS["X-Ray, CloudWatch<br/>09"]
    ADV --> CF
    CF -->|static| SPA
    CF -->|HTTP| ALB
    ALB -->|HTTP| KONG
    KONG -->|localhost| API
    ADV -.->|PKCE login| COG
    API -.->|JWKS verify| COG
    API -->|asyncpg| PG
    WORKER -->|SKIP LOCKED| PG
    WORKER -->|"HTTP localhost /llm, online judge"| KONG
    RUNTASK --> BRZ
    RUNTASK --> PG
    WORKER --> BRZ
    BRZ --> ATH
    API -.-> SSM
    API -->|"OTLP SigV4"| OBS
    API -->|"SDK spans, scores"| LF
    API -->|"HTTP localhost /llm, key-auth"| KONG
    KONG -->|"HTTPS"| OAI
    KONG -.->|"HTTP, local only"| OLL
    KONG -->|"OTLP HTTP/JSON"| LF
    RUNTASK -->|"HTTP localhost /llm"| KSC
    KSC -->|"HTTPS"| OAI
    KSC -->|"OTLP HTTP/JSON"| LF
```

## 3. Key flow: chat request (retrieve-first RAG)

```mermaid
sequenceDiagram
    participant U as Advisor (SPA)
    participant K as kong (edge and /llm, 04)
    participant A as api (12)
    participant P as Postgres (05)
    participant G as llm_gateway (12)
    participant O as OpenAI
    participant L as Langfuse (09)
    U->>K: POST /v1/chat (Bearer Cognito token)
    K->>A: strip ids, rate limit, size limit, corr-id
    A->>A: JWT verify (cached JWKS), principal, 421 on cell mismatch
    A->>A: guard_in (Presidio, injection heuristics, as_of)
    par cache and embed
        A->>P: answer_cache lookup (exact key)
        A->>K: embed query (/llm/embeddings)
        K->>O: text-embedding-3-small
    end
    A->>P: hybrid SQL under RLS (HNSW + FTS, RRF k=60, top 30)
    A->>K: rerank 30 candidates (/llm/aux)
    K->>O: gpt-6-luna scores
    O-->>K: scores
    K-->>A: scores, keep top 6 (700 ms, else RRF order)
    A->>A: confidence gate (fail: refusal NO_FIRM_DOCUMENTATION, no answer call)
    A->>G: GatewayRequest (budget guard, slot, breaker)
    G->>K: /llm/answer stream, strict JSON schema
    K->>O: gpt-6.1-terra
    O-->>K: JSON deltas and usage
    K-->>G: stream
    K-)L: langfuse-tracer generation per /llm call (log phase)
    G-->>A: events (complete sentences)
    A->>A: sentence verifiers (citation, quote, numeric, PII-out)
    A-->>U: SSE meta, status, delta, citation, done (: ping every 15 s)
    A->>P: turn event + outbox rows (same transaction)
```

## 4. Key flow: ingest (document to index)

```mermaid
sequenceDiagram
    participant R as ecs run-task ingest (api image, 14)
    participant S as Public source (eCFR, SEC, EUR-Lex)
    participant B as S3 bronze / quarantine / silver (05)
    participant P as Postgres (05)
    participant W as worker (outbox relay, 04)
    participant K as kong sidecar (04)
    participant O as OpenAI
    participant L as Langfuse (09)
    participant A as Athena + dbt-athena (05)
    R->>S: list, diff, fetch (Connector Protocol)
    R->>B: put bronze/ by sha256 (immutable)
    R->>R: ingest scan (injection, PII), failures to quarantine/
    R->>R: Presidio, chunk <= 512 tokens with section path
    R->>B: Parquet to silver/
    R->>K: context line per chunk, arm A3 (/llm/aux)
    K->>O: gpt-6-luna
    R->>K: embed misses only, embedding cache (/llm/embeddings)
    K->>O: text-embedding-3-small
    K-)L: langfuse-tracer generation per call
    R->>P: insert chunks under embedding_generations, flip active pointer, ingest_jobs + outbox rows (one transaction)
    W->>P: SKIP LOCKED relay of outbox rows (no embedding, no indexing)
    A->>B: dbt gold: corpus_stats, eval_results, llm_usage
```

## 5. Deployment (one environment, built and destroyed on dispatch)

```mermaid
flowchart TB
    GH["GitHub Actions: bootstrap, infra, ingest+index, backend, frontend, evals, report, env-down, sweep<br/>14"]
    subgraph boot["Bootstrap stack (persists, < $1/month)"]
        BS3[("S3: tf state + lockfile, evals, ledger, caches<br/>14")]
        ECR["ECR (arm64 images: api, Kong with langfuse-tracer)<br/>14"]
        OIDC["GitHub OIDC roles<br/>14"]
        BUD["Budgets x2 + alarm topic<br/>09"]
        LAM["TTL reaper Lambda (conditional on spike)<br/>14"]
    end
    subgraph env["Env stack (us-east-1, no NAT, TTL default 10 h)"]
        CFD["CloudFront + WAF<br/>04"]
        ALB2["ALB<br/>04"]
        subgraph pub["Public subnets x2"]
            ECS["ECS cluster, service app (kong, api, worker)<br/>04"]
        end
        subgraph priv["Private subnets x2"]
            RDS[("RDS PG17 db.t4g.micro single-AZ<br/>05")]
        end
        S3E[("env S3 buckets + S3 gateway endpoint<br/>05")]
        RT2["ecs run-task ingest, eval-probe<br/>(job + kong sidecar)<br/>14"]
        COG2["Cognito pool<br/>08"]
        GL["Glue + Athena workgroup<br/>05"]
    end
    GH -->|OIDC| OIDC
    GH -->|"build and push images"| ECR
    GH -->|terraform apply / destroy| env
    ECR --> ECS
    CFD --> ALB2 --> ECS --> RDS
    ECS --> S3E
    ECS -->|"HTTPS via kong"| OAI2["OpenAI API<br/>03"]
    RT2 -->|"HTTPS via kong sidecar"| OAI2
    RT2 --> RDS
    LAM -.->|delete ECS, ALB, RDS at TTL+2h| env
    BS3 -.->|ledger export at env-down| GH
```

## 6. Delivery workflows (manual dispatch, in order)

```mermaid
flowchart LR
    BOOT["bootstrap<br/>14"] --> INFRA["infra (terraform apply)<br/>14"]
    INFRA --> ING["ingest + index<br/>14"]
    ING --> BE["backend (deploy app)<br/>14"]
    BE --> FE["frontend (SPA to S3)<br/>14"]
    FE --> EV["evals (target env)<br/>13"]
    EV --> REP["report<br/>13"]
    REP --> DOWN["env-down (terraform destroy)<br/>14"]
    DOWN --> SW["sweep (tagging, Resource Explorer, aws-nuke dry-run)<br/>14"]
    INFRA -.->|failure and not keep_on_fail| DOWN
    ING -.->|failure| DOWN
    BE -.->|failure| DOWN
    TTL["TTL reaper: GitHub cron, then Lambda at TTL+2h<br/>14"] -.-> DOWN
```
