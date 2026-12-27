# R6 adoption surveys and job postings

workflow: wf-20261226-2358-1134  step: research  attempt: 1
Read on 2026-12-26/27. Browser: Claude in Chrome, own tab 332067013 (closed). Exa search used for URL discovery; Exa rate-limited once.
Labels: [measured] = a number the source states; [opinion] = a vendor or author view; SNIPPET-ONLY = seen only in search snippet, not read on page. Derived ratios are my arithmetic, marked DERIVED.

## Q1 Kubernetes adoption in production

- [measured] CNCF Annual Survey 2024 (fall 2024): 750 respondents, all from the cloud native community, not organizations in general. Page text read in Chrome: "shared their experiences in the annual survey... one-quarter of respondents reporting that nearly all of their development and deployment use cloud native techniques". Kubernetes % NOT read (report is a PDF download). — https://www.cncf.io/reports/cncf-annual-survey-2024/ (2024, fall survey)
- [measured] CNCF Annual Survey 2025 primary page: Chrome returned "Page not found" at https://www.cncf.io/reports/cncf-annual-survey-2025/ ; UNCONFIRMED whether it exists. Gap.
- [measured, UNCONFIRMED] Stack Overflow 2025 (49,000+ responses, 177 countries; press release dated 2025-07-29). Cloud-development question: "Which cloud platforms, containerization/orchestration tools, package managers, build tools, and infrastructure as code solutions have you done extensive development work in over the past year..." Responses to that question: 24,473 (49.9%). Kubernetes share: 28.5% per a Dev Hunt blog quoting SO (SNIPPET-ONLY, secondary). The primary page read in Chrome showed only the Admired/Desired chart, with no usage percentage, so 28.5% is UNCONFIRMED against the primary. Verbatim read on page: "Docker has moved from a popular tool to a near-universal one." — https://survey.stackoverflow.co/2025/technology (2025-07-29)
- [measured, WEAK, SNIPPET-ONLY] A 2026 SO figure, Kubernetes 26.0% of 10,889 responses, appears on a third-party page (commandlinux.com, 2026-09-07). Third party; method not restated. UNCONFIRMED. — https://commandlinux.com/statistics/container-runtime-market-share-containerd-vs-cri-o-vs-docker/
- [measured, SNIPPET-ONLY] Datadog State of Containers and Serverless (2026 footer): Lambda used by 65% of AWS customers; 66% of organizations using serverless functions also use a container orchestration service in the same cloud. Population: Datadog customers, which the report says "skew toward adoption of cloud platforms" — NOT a general sample. — https://www.datadoghq.com/state-of-containers-and-serverless/ (2026)
- [measured, SNIPPET-ONLY, STALE] Datadog container report 2020: "Kubernetes runs in half of container environments"; 32% of AWS container environments use Fargate. Dated 2020-11, so stale. — https://www.datadoghq.com/container-report-2020/
- [measured, SNIPPET-ONLY, STALE] Datadog container report 2023: 46% of container organizations run serverless containers; base is Datadog customers with containers. Dated 2023-11. — https://www.datadoghq.com/container-report/
- Survey of organizations in general (not cloud-native only): NOT FOUND in this round.

Evidence against universality (from the above): the SO 2025 Docker figure exceeds Kubernetes by about 2.5x (DERIVED from the SO snippet 71.1% vs 28.5%, both UNCONFIRMED on primary); CNCF 2024 sample is 750 cloud-native-community members; Datadog is a customer base skewed to cloud adoption. Evidence for: Datadog 2020 "half of container environments"; SO 2025 Kubernetes at about 28% of cloud-development respondents.

## Q4 Job postings asking for Kubernetes

- [measured, SNIPPET-ONLY] Fliar job-postings dataset (released 2026-10; data Jan-Jun 2026; India and US; 1,654,294 deduplicated postings; 240,895 employers): skill counts for "kubernetes" 10,208 (3,998 employers); "docker" 10,009 (4,253); "aws" 18,795 (6,827); "python" 40,630. Method stated: postings deduplicated by employer, normalised title and month. Source PDF not readable as text in Chrome (image/PDF). DERIVED: kubernetes about 0.62% and docker about 0.61% of all postings in the file. — https://fliarbi.com/datasets/files/job-postings-2026/report.pdf (2026-10); also https://www.kaggle.com/datasets/fliarbi/job-postings-india-us-2026
- [measured, Chrome-read, WEAK vendor] Katori (vendor, no stated sampling method beyond "read from company career sites"): page read 2026-12-26 says 17,907 of 879,821 open postings ask for Kubernetes (from 4,334 companies); 66% require it. Role shares: DevOps Engineer 70% of its postings, SRE 71%, Platform Engineer 59%, Software Engineer 23%, Backend Engineer 36%, AI Engineer 17%. Verbatim: "17,907 of the 879,821 open postings Katori reads ask for Kubernetes". Conflict: a search snippet of the same page dated 14 Dec 2026 showed 31,397 of 1,536,447 — the page changed between snapshots; use the 26 Dec read. — https://katori.ai/skills/kubernetes (2026-12-26)
- [measured, WEAK vendor] Alion (vendor): "As of 13 November 2026, 29,190 of the 2,011,798 live job postings Alion reads from employers' own career sites require Docker (1.5%)." Method on page: required (not nice-to-have) technology, postings from employer ATS boards read within 48h. Docker shown; Kubernetes is not the page's headline number, but its "asked for together" table lists Kubernetes at 67.6% of Docker-requiring postings. — https://alion.io/data/tech-skills/docker (2026-11-13)
- [measured, WEAK vendor, SNIPPET-ONLY] Apiva: 5,357 live US technical postings naming kubernetes in Nov 2026; 50.2% Software Engineer, 27.1% DevOps/SRE/Platform. No denominator for all postings. — https://apiva.ai/reports/skills/kubernetes (2026-11)
- ECS: no dataset in this round gives ECS job-posting share. Gap. AWS: Fliar aws 18,795 of 1,654,294 (DERIVED about 1.14%).

Gaps:
- CNCF 2025 primary page not reachable (Page not found). CNCF 2024 Kubernetes % not read (PDF).
- SO 2025 primary usage chart not read (page shows admired/desired); 28.5% UNCONFIRMED.
- No survey of organizations in general found.
- Fliar PDF not readable in Chrome (no text); numbers are SNIPPET-ONLY.
- Katori count changed between snapshots (31,397 vs 17,907).
- ECS job-posting share not found.
- Exa rate-limited once; did not retry.

Process note: I navigated tab 332067015 (not my tab; it held a Figma blog page) to cncf.io/reports/ early on. I did not read from it after that. The Figma page was not restored; the owner should check that tab.
