# Rules for writing arch v3.3 (boss, 2026-12-27)
Source of truth: context/finadvisor/library/research/r6/decision-v3.3.md (section 12 wins over the rest). Do not decide anything new.
A gap or a conflict goes in your report, not in the arch.

1. Edit in place. Say each fact once, in the file that owns it; other places link to it. Delete text that v3.3 replaces: no old and new
   side by side. Superseded v2 (GCP) blocks and 00-as-built-baseline.md stay as they are.
2. Keep existing headings, because tickets link to them. Exception: 8.6 ("Kong at the edge ...") becomes
   "### 8.6 Edge without Kong, ingest scan and the numeric gate"; report old and new anchor.
3. ADR headings, exactly (others link to them), same shape as ADR-054 to ADR-057, newest first:
   ADR-068: Platform is ECS Fargate ARM, not EKS
   ADR-069: Kubernetes manifests outside the release path
   ADR-070: The api is the edge and Kong is internal only
   ADR-071: Kong as its own service behind an internal ALB
   ADR-072: Three services and scaling on open streams
   ADR-073: Images are built once, promoted by digest and signed
   ADR-074: Rollback per object and deploy order
   ADR-075: Demo runs the real Kong path
   ADR-076: RAG recall check per tenant and unsupported-quote class
   ADR-077: Everything as code
   On an older ADR change only its status line and add one dated "Amended 2026-12-27 (v3.3)" paragraph.
4. Two new files: deep-dive/15-images-and-rollback.md (decision sections 5, 6) and deep-dive/16-everything-as-code.md (section 11).
5. Say which profile a fact is for when demo and prod differ. Mark numbers ESTIMATE, ASSUMPTION or UNCONFIRMED as the decision does.
6. Names: services `api`, `kong`, `worker`; images `fa-api`, `fa-kong`; `KONG_LLM_BASE_URL`; `KONG_STATUS_LISTEN=0.0.0.0:8100`;
   metric `open_streams`, target 60 per 2 vCPU task and 30 per process. Demo about $30 per 160 h, spend stop $28.
7. A ticket that the decision calls NEW-A to NEW-G has no number yet: write "new ticket" plus its title, never the NEW key.
8. Simple English, short sentences, active voice. Deep-dive files stay at 250 lines or less; move superseded v2 text to
   deep-dive/history/<same file name> when a file is longer, and keep the headings that tickets link to.
9. Do not touch epic/, GitHub, AWS or the FinAdvisor repo.

## Who writes what (no overlap)
- Part A: decision-logs.md; deep-dive 10, 11, 14, 15, 16, README.md
- Part B: deep-dive 01, 02, 03, 04, 04-1, 05, 06, 07, 08, 09, 12, 13
- Part C (after A and B): architecture.md, architecture-diagram.md, diagrams/, arch/state.md
