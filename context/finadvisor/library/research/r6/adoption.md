# R6 Kubernetes adoption: synthesis

workflow: wf-20261226-2358-1134. Sources: the four adoption-*.md evidence files (read 2026-12-26/27); no new reading.
OLD = published before 2023-12-27. "AWS" in a label means AWS-published.

## Q1. Does every organization use Kubernetes?

**No. "Every organization" is false as stated:** named companies run production on ECS (Q2). Kubernetes is common, but the share depends on who is asked. No survey of organizations in general was found.

| Claim | URL | Date | Label |
|---|---|---|---|
| 82% run Kubernetes in production (2023: 66%). Population: end-user organizations that use containers, in a web survey of a cloud-native-leaning, non-random sample. Base: container users, "don't know" excluded. n=351 for 2025 (inferred from the order of the listed sizes); whole survey 628. Fielded Sept 2025 | [CNCF announcement](https://www.cncf.io/announcements/2026/01/20/kubernetes-established-as-the-de-facto-operating-system-for-ai-as-production-use-hits-82-in-2025-cncf-annual-cloud-native-survey/), [PDF](https://www.linuxfoundation.org/hubfs/Research%20Reports/CNCF_Annual_Survey_Report_1.15.26.pdf) | 2026-01-20 | survey |
| Containers in production for most or all applications: 56% (2023: 41%). Population and base: end-user organizations in the same survey; question n=365 for 2025 (inferred from the order of the listed sizes); whole survey 628; fielded Sept 2025 | same PDF | 2026-01-20 | survey |
| CNCF 2024: 750 respondents from the cloud native community (fall 2024); Kubernetes share not read, 2024 production figure UNCONFIRMED | [report page](https://www.cncf.io/reports/cncf-annual-survey-2024/) | 2024 | survey |
| Stack Overflow 2025: Kubernetes 28.5%. Population: all respondents, learners included. Base: 24,473 responses to the cloud-development question (of 49,000+ responses, 177 countries) | [SO 2025](https://survey.stackoverflow.co/2025/technology) | 2025-07-29 | survey |
| Stack Overflow 2025: Docker 71.1% against Kubernetes 28.5%, about 2.5x (derived). Same population, base and date as above | same | 2025-07-29 | survey |
| Stack Overflow 2026: Kubernetes 26.0% (2,836), Docker 59.1% (6,440), about 2.3x (derived). Population: developers, all respondents. Base: 10,889. Fielding dates not read | [SO 2026](https://survey.stackoverflow.co/2026/technology/data) | 2026 | survey |
| Datadog 2025 report: Lambda used by 65% of AWS customers; 66% of organizations using serverless functions also use at least one container orchestration service in the same cloud (any orchestrator, not Kubernetes only). Population: "thousands of companies" among Datadog customers, biased to cloud adoption; exact n not stated; no ECS/Fargate/EKS share in this report | [Datadog](https://www.datadoghq.com/state-of-containers-and-serverless/) | 2025 | vendor |
| Datadog: "Kubernetes runs in half of container environments"; 32% of AWS container environments use Fargate. Population/base: Datadog customers' container environments; sample size not stated | [Datadog 2020](https://www.datadoghq.com/container-report-2020/) | 2020-11 | vendor, OLD |
| Datadog: 46% of container organizations run serverless containers. Base: Datadog customers with containers; sample size not stated | [Datadog 2023](https://www.datadoghq.com/container-report/) | 2023-11 | vendor, OLD, UNCONFIRMED (snippet) |
| SlashData / State of Cloud Native Development: not read | none | none | UNCONFIRMED |

## Q2. Who runs production on ECS and who on Kubernetes, and why?

**Both, including in finance and AI.** The sample is search-selected and shows no market share.
- ECS to Kubernetes: Figma, Plaid, Duolingo (still in progress at the talk). Figma and Duolingo cite ecosystem and features ECS lacks; Plaid says ECS's operational model was not a great fit. Plaid and Duolingo run hundreds of services today; Plaid had 15 when it first tried Kubernetes (Dec 2018), and an acquisition brought Kubernetes experience.
- Coinbase moved from its own EC2 system, not from ECS.
- Kubernetes to ECS: More Retail and Old Mutual, citing maintenance work.
- The two model-serving examples read here use Kubernetes (JPMorgan Chase, Atlassian); this is a search-selected sample, not a trend. OpenAI runs research clusters on it. Octus calls a managed model API from Fargate. Ramp is a counterexample, with GPUs on ECS.
- All finance-on-ECS sources are AWS-published.

| Claim | URL | Date | Label |
|---|---|---|---|
| Figma, ECS to EKS: no StatefulSets on ECS, so custom etcd startup code that "proved fragile and hard to maintain"; Helm, KEDA, CNCF ecosystem, slow NLB registration, lock-in, hiring | [Figma](https://www.figma.com/blog/migrating-onto-kubernetes/) | 2024-08-08 | own blog |
| Plaid, ECS to Kubernetes: hundreds of services, tens of thousands of pods, dozens of clusters; migration took 2 years 1 month | [Plaid](https://engineering.plaid.com/migrating-from-ecs-to-kubernetes-ff265807a393) | 2022-06-17 | own blog, OLD |
| Duolingo, ECS to EKS: "much more feature-rich ecosystem"; also "super happy with ECS"; 500+ backend services | [InfoQ talk](https://www.infoq.com/presentations/duolingo-eks-kubernetes/) | talk given 2025 (inferred); InfoQ page dated 2026-04-06 | own talk |
| Coinbase 2020: "Why Kubernetes is not part of our stack" (since disowned by a 2022-06 note) | [Coinbase](https://www.coinbase.com/blog/container-technologies-at-coinbase) | 2020-06-08 | own blog, OLD |
| Coinbase, own EC2 system to EKS: managed Kubernetes "can reduce the operational burden" | [CNCF repost](https://www.cncf.io/blog/2022/06/24/scaling-container-technologies-at-coinbase-with-kubernetes/) | 2022-06-24 | own blog, OLD |
| JPMorgan Chase: open-weight model serving on EKS (vLLM, Ray, KubeRay) | [Chase](https://medium.com/next-at-chase/building-a-faster-more-efficient-platform-for-open-weight-ai-models-eb3d2c5474b0) | 2026-11-16 | own blog, not rechecked |
| Atlassian: self-hosted LLM inference on internal Kubernetes; claims >60% lower LLM cost than third-party hosting (not against ECS) | [Atlassian](https://www.atlassian.com/blog/how-we-build/inference-engine) | 2025-07-22 | own blog |
| OpenAI: research clusters up to 7,500 nodes (cloud not checked) | [OpenAI](https://openai.com/index/scaling-kubernetes-to-7500-nodes/) | 2021-01-25 | own blog, OLD |
| Ramp: about 50-60 GPU EC2 instances on ECS Managed Instances across production and QA; why not EKS not stated | [AWS](https://aws.amazon.com/blogs/containers/how-ramp-runs-gpu-ai-workloads-at-scale-with-ecs-managed-instances/) | 2026-09-21 | vendor (AWS) |
| Octus: LLM/RAG on ECS Fargate with Bedrock; 78.47% lower monthly infra cost, mostly from dropping GPU hosts | [AWS](https://aws.amazon.com/blogs/machine-learning/transforming-financial-analysis-with-creditai-on-amazon-bedrock-octuss-journey-with-aws/) | 2025-03-10 | vendor (AWS) |
| Old Mutual, Kubernetes-based to ECS Fargate: "less maintenance overhead"; 2-4 week upgrades fell to zero; team under half the size | [AWS case study](https://aws.amazon.com/solutions/case-studies/old-mutual-case-study/) | not shown (in production since end 2022) | vendor (AWS) |
| Sony Bank: core banking on ECS/Fargate and Aurora; no Kubernetes comparison | [AWS Japan](https://aws.amazon.com/jp/blogs/news/casestudy-sonybank-core-banking-migration/) | 2025-05-07 | vendor (AWS) |
| More Retail, EKS to ECS: "maintaining a Ferrari to deliver groceries"; upgrades, 502s, self-run add-ons, spare capacity | [More](https://more.in/cookbook/recipe/migrating-from-aws-eks-to-aws-ecs-streamlining-devops) | 2025-03-05 | own blog |
| Tines: stayed on ECS (Fargate to ECS on EC2), using existing expertise; about 90 clusters | [Tines](https://www.tines.com/blog/migrating-ecs-fargate-ec2/) | 2025-06-03 | own blog |

## Q3. What does running EKS cost a small team in work?

**Reported upgrade effort ranges from hours or days to weeks, and falls with managed nodes and automation.** No source verifies a 1-5 person team's total hours, and most sources do not state team size.
- EKS Auto Mode takes over nodes and core add-ons. The user keeps version timing, workloads, non-core add-ons and network design.
- Fargate removes node work but brings limits such as no DaemonSets.
- Auto Mode node lifetime: 14 days by default, configurable up to a maximum of 21 days.

| Claim | URL | Date | Label |
|---|---|---|---|
| HackerRank: about 14 clusters, twice a year; 4-5 weeks manual, 2 weeks scripted | [HackerRank](https://engineering.hackerrank.com/empowering-business-success-through-seamless-eks-upgrades/) | 2025-01-02 | own blog |
| Delightroom: about 4-6 h per cluster before (7 self-managed components, blue-green parallel cluster); within about 30 min after (in-place control plane upgrade, managed components follow). Different methods, not like for like; components 7 to 0 | [AWS Korea](https://aws.amazon.com/ko/blogs/tech/delightroom-eks-auto-mode-with-efficiency-operation/) | 2026-05-13 | vendor (AWS) |
| Delightroom incident, soon after moving to Auto Mode: DNS failures on new nodes 1-2 times a week (CoreDNS bootstrap race in one AMI); AWS shipped a fixed AMI and the team added an init container; no errors since | same | 2026-05-13 | vendor (AWS) |
| Mitene: about 1 week (2024) down to a few days as a side task, with in-place upgrades and Karpenter | [Zenn](https://zenn.dev/mitene/articles/eks-upgrade-rta-in-mitene-2025) | 2025-12-04 | own blog |
| Timee: upgrades on Auto Mode "relatively simple" | [Timee](https://tech.timee.co.jp/entry/2026/02/06/141426) | 2026-02-06 | own blog |
| Nuno: four clusters, two upgrades with about 15-30 s disruption | [Nuno](https://nuno.io/cases/two-eks-upgrades-with-seconds-of-disruption) | 2026-07-01 | vendor |
| freee: about 100 clusters merged into a platform team's multi-tenant one; request failures during an Istio upgrade | [freee](https://developers.freee.co.jp/entry/consolidating-eks-clusters-into-multi-tenant-platform) | 2026-12-15 | own blog |
| Develeap: one engineer, eight clusters in a month with Claude Code | [Develeap](https://www.develeap.com/eks-upgrades-with-claude-code-eight-clusters-one-month-one-engineer/eran-levy/) | 2026-12-15 | vendor |
| Auto Mode manages VPC CNI, CoreDNS, kube-proxy; no SSH/SSM; by default fully upgraded no later than 14 days after the control plane upgrade | [FAQ](https://aws.amazon.com/eks/faqs/) | not shown | vendor |
| Auto Mode node lifetime cannot exceed 21 days (default 14) | [user guide](https://docs.aws.amazon.com/eks/latest/userguide/automode.html) | not shown | vendor |
| Customer keeps cluster version management | [best practices](https://docs.aws.amazon.com/eks/latest/best-practices/automode.html) | not shown | vendor |
| Non-core add-ons, NodePools, networking, observability and cost stay with the user | [Medium](https://medium.com/@krishnafattepurkar/eks-auto-mode-in-production-what-aws-actually-manages-and-what-you-still-own-b4246f1ef60f) | 2026-05-05 | own blog, WEAK |
| Fargate: no DaemonSets, privileged containers, GPUs or EBS; private subnets only | [Fargate doc](https://docs.aws.amazon.com/eks/latest/userguide/fargate.html) | not shown | vendor |

## Q4. Do job postings ask for Kubernetes?

**For platform and operations roles, often; evidence is WEAK.** In Katori's data it matters most for SRE, DevOps and platform, less for backend, least for AI engineer. No source gives an ECS share.

| Claim | URL | Date | Label |
|---|---|---|---|
| Katori: 17,907 of 879,821 open postings on company career sites ask for Kubernetes (about 2%, derived). Sampling method not stated | [Katori](https://katori.ai/skills/kubernetes) | 2026-12-26 | vendor, WEAK |
| Share of each role's postings (same data): SRE 71%, DevOps 70%, platform 59%, backend 36%, software engineer 23%, AI engineer 17%; Kubernetes posting counts per role: SRE 791, DevOps 1,682, platform 627, backend 975, software engineer 3,796, AI engineer 560; per-role total postings not stated | same | 2026-12-26 | vendor, WEAK |
| Katori totals changed: 31,397 of 1,536,447 in a 14 Dec snippet of the same page | same | 2026-12-14 | vendor, WEAK, UNCONFIRMED (snippet) |
| Fliar: of 458,559 postings listing skills (India and US, Jan-Jun 2026), aws 4.1%, kubernetes 2.2%, docker 2.2% (derived); over 90% of these three are India | [Fliar PDF](https://fliarbi.com/datasets/files/job-postings-2026/report.pdf) | 2026-10 | vendor, WEAK |
| Alion: Kubernetes appears with 67.6% of Docker-requiring postings (29,190 Docker postings of 2,011,798 live, 13 Nov 2026) | [Alion](https://alion.io/data/tech-skills/docker) | 2026-11-13 | vendor, WEAK |
| Apiva: 5,357 US technical postings name Kubernetes; 50.2% software engineer, 27.1% DevOps/SRE/platform; no overall denominator | [Apiva](https://apiva.ai/reports/skills/kubernetes) | 2026-11 | vendor, WEAK, UNCONFIRMED (snippet) |

## Evidence for Kubernetes

- Strongest case is Figma (Helm, KEDA, CNCF ecosystem, StatefulSets, lock-in, hiring) with Duolingo (richer open-source ecosystem, features ECS lacks). These are not small organizations (Duolingo: 500+ services, 400+ engineers; Figma: its own compute platform team), so they do not show the case for a small team.
- 82% of container users in the CNCF 2025 survey run it in production.
- Self-hosted model serving on Kubernetes: JPMorgan Chase (not rechecked), Atlassian (not rechecked).
- A dated, read source from a small team saying it was "worth it" was not found.

## Evidence against

- More Retail and Old Mutual moved to ECS to cut maintenance.
- Finance and AI companies run production on ECS (Ramp, Octus, Sony Bank), though all via AWS publications.
- Upgrades and add-ons are real work, and some of it remains under Auto Mode.
- Small-team cautions exist only as snippets, UNCONFIRMED and WEAK: [Jadhav](https://navanathjadhav.medium.com/kubernetes-for-small-teams-is-it-worth-the-complexity-27d66045ba7a) (date not shown), [kokil](https://kokil.com.np/blog/run-kubernetes-on-aws-with-amazon-eks) (date not confirmed).

## Gaps

- Datadog: no current ECS/Fargate/EKS share found in the 2025 report.
- SlashData: UNCONFIRMED.
- No survey of organizations in general. CNCF 2024 production figure UNCONFIRMED.
- No ECS share in any job-posting data.
- No finance company's own blog on ECS. Vanguard and Capital One: nothing usable.
- No verified total hours for a 1-5 person team. Reddit and Hacker News practitioners not read.
- Fargate pod CPU/memory cap: sources conflict, UNCONFIRMED.
- Several company pages were read through tool extracts, not rechecked in a browser.

## Checks

- Skeptic ab44c85b42f86af67 checked the CNCF claim. Skeptic a376f704fb55d7baa checked the other items listed in adoption-skeptic.md.
- Nobody checked: Atlassian, OpenAI, Sony Bank, Coinbase, Tines, Fliar, Alion, Apiva, the Timee, Nuno, freee and Develeap rows, the best-practices, Medium and Fargate doc rows, the Datadog 2023 46% row, and the Stack Overflow 2025 date (2025-07-29).
- JPMorgan Chase: not rechecked; the checker could not open the source (403).
