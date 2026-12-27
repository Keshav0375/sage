# R6 adoption synthesis: skeptic pass (attempt 2, read 2026-12-27)

Verdicts: OK, WRONG, WEAK, UNSUPPORTED, NOT CHECKED.

## Claim 1: CNCF survey
Checked by the earlier skeptic ab44c85b42f86af67, not re-read by me: CNCF 82%, n=351 (order inferred), 628 and 56% are OK. Correction for the 56% row: question n is 365 for 2025 (inferred from the order in "Q19, Q20, Sample size = 522, 408, 365").

Read methods: Chrome (C), Exa fetch (E, then rate-limited), WebFetch (W), plain HTTP read with tags stripped, nothing saved (H). All read 2026-12-27.
Line numbers refer to adoption.md.

## Claim 2: movers

### 2a Figma: WEAK (reasons OK, one quote misapplied). L34
URL (E, H): https://www.figma.com/blog/migrating-onto-kubernetes/ (2024-08-08)
Quote: "we instead came up with a way to wrap custom code into the etcd container startup to dynamically update cluster membership. This code proved fragile and hard to maintain."
"Fragile" is about that etcd wrapper code, not the ECS setup. Helm, KEDA, CNCF, slow NLB registration, lock-in and hiring are all in the post.
Replacement L34 claim cell: `Figma, ECS to EKS: no StatefulSets on ECS, so custom etcd startup code that "proved fragile and hard to maintain"; Helm, KEDA, CNCF ecosystem, slow NLB registration, lock-in, hiring`

### 2b Plaid: OK, with a missing fact that matters. L35, L27
URL (E): https://engineering.plaid.com/migrating-from-ecs-to-kubernetes-ff265807a393 (2022-06-17)
Quotes: "the operational model of ECS was not a great fit for us"; "it took two years and 1 month"; "(Plaid had only 15 services at the time)" (time of the December 2018 trial); "They brought additional Kubernetes experience to the team".
Replacement L27 last sentence: `Plaid and Duolingo run hundreds of services today; Plaid had 15 when it first tried Kubernetes (Dec 2018), and an acquisition brought Kubernetes experience.`

### 2c Duolingo: OK on substance; date label WEAK. L36
URL (E): https://www.infoq.com/presentations/duolingo-eks-kubernetes/
Quotes: "We are very much still in the middle of this migration."; "We've been actually super happy with ECS over the past year"; "Kubernetes just offers a much more feature-rich ecosystem".
The page shows "Recorded at: Apr 06, 2026", but the talk speaks of "the first half of this year" after work in "the second half of 2024", so it was given in 2025.
Replacement L36 date cell: `talk given 2025 (inferred); InfoQ page dated 2026-04-06`

### 2d More Retail: OK. L46
URL (W): https://more.in/cookbook/recipe/migrating-from-aws-eks-to-aws-ecs-streamlining-devops (2025-03-05)
Quote: "we were maintaining a Ferrari to deliver groceries"
Upgrades, 502s, self-run add-ons and idle spare capacity are reported by the extract. Team size not stated.

### 2e Old Mutual: OK. It was Kubernetes before. L44
URL (C): https://aws.amazon.com/solutions/case-studies/old-mutual-case-study/
Quotes: "Previously, it used a Kubernetes-based solution"; "which took 2–4 weeks"; "Now, we've reduced that to zero days: we no longer have to do any version updates in the service whatsoever."; "The size of a team is less than half of what it needed to be before".
The page does not say the old solution was EKS, and it covers one department ("one of the company's departments").

## Claim 3: Stack Overflow and Datadog (primaries read; UNCONFIRMED can be removed)

### 3a SO 2025: OK. L15, L16
URL (W, H): https://survey.stackoverflow.co/2025/technology
Quote: "All Respondents Docker 71.1% ... Kubernetes 28.5%"; "Responses: 24,473 ( 49.9% )". Professional developers: Docker 73.8%, Kubernetes 30.1%.
Change both label cells to `survey` (drop PENDING and UNCONFIRMED). Population is all respondents, learners included. The 2025-07-29 date was not checked by me.

### 3b SO 2026: WRONG label and source (number is right). L17
URL (H): https://survey.stackoverflow.co/2026/technology/data
Quote: "All Respondents · n = 10,889"; "Docker / Docker Compose 6,440 59.1%"; "Kubernetes 2,836 26.0%"
Replacement row: `| Stack Overflow 2026: Kubernetes 26.0% (2,836), Docker 59.1% (6,440), about 2.3x (derived). Population: developers, all respondents. Base: 10,889. Fielding dates not read | [SO 2026](https://survey.stackoverflow.co/2026/technology/data) | 2026 | survey |`

### 3c Datadog current report: numbers OK, date WRONG. L18
URL (C, H): https://www.datadoghq.com/state-of-containers-and-serverless/
Quotes: "Lambda is AWS's most popular serverless offering, used by 65% of AWS customers"; "66% of organizations that use serverless functions also use at least one container orchestration service in the same cloud"; "2025 State of Containers and Serverless report"; "usage data from thousands of companies in Datadog's customer base".
No ECS, Fargate or EKS share appears in the text read. "Container orchestration service" is not a Kubernetes figure.
Replacement row: `| Datadog 2025 report: Lambda used by 65% of AWS customers; 66% of organizations using serverless functions also use at least one container orchestration service in the same cloud (any orchestrator, not Kubernetes only). Population: "thousands of companies" among Datadog customers, biased to cloud adoption; exact n not stated; no ECS/Fargate/EKS share in this report | [Datadog](https://www.datadoghq.com/state-of-containers-and-serverless/) | 2025 | vendor |`
L101: remove "Stack Overflow 2025/2026" from PENDING; Datadog: `no current ECS/Fargate/EKS share found in the 2025 report`.

### 3d Bonus: Datadog 2020 (L19) OK
URL (H): https://www.datadoghq.com/container-report-2020/ ("Updated November 2020")
Quote: "Today, 32 percent of them use Fargate"; "half of organizations running containers use Kubernetes". UNCONFIRMED can be removed; OLD stays. The 46% row (L20) was NOT CHECKED (figure not found by my text match).

## Claim 4: Katori role shares: OK (vendor, WEAK stays). L78, L79
URL (W, H): https://katori.ai/skills/kubernetes ("Data as of 26 December 2026")
Quotes: "17,907 of the 879,821 open postings Katori reads ask for Kubernetes"; table rows "Software Engineer 3,796 23%", "70% 88% Backend Engineer 975 36% 63%", "Site Reliability Engineer 791 71% 82%", "Platform Engineer 627 59% 85%", "AI Engineer 560 17% 64%". 70% is the DevOps Engineer row (1,682 postings).
Small correction to L79 "per-role counts not stated": Replacement: `Kubernetes posting counts per role: SRE 791, DevOps 1,682, platform 627, backend 975, software engineer 3,796, AI engineer 560; per-role total postings not stated`

## Claim 5: upgrade times and Auto Mode lifetime

### 5a Delightroom: WEAK (vendor; not like for like). L59
URL (H): https://aws.amazon.com/ko/blogs/tech/delightroom-eks-auto-mode-with-efficiency-operation/
Quote: "블루-그린 병렬 구성 등을 수반해 클러스터당 약 4~6시간이 소요되었습니다 ... Control Plane 업그레이드 한 번으로 모든 관리형 컴포넌트가 자동 업데이트되어 약 30분 이내에 완료됩니다"
Before: 7 self-managed components, compatibility checks and a parallel blue-green cluster. After: one control plane upgrade.
Replacement L59 claim cell: `Delightroom: about 4-6 h per cluster before (7 self-managed components, blue-green parallel cluster); within about 30 min after (in-place control plane upgrade, managed components follow). Different methods, not like for like; components 7 to 0`

### 5b Delightroom incident (L60): WEAK, omits the outcome
Same URL. Quote: "특정 AMI에서 CoreDNS 부트스트랩이 지연되는 race condition이 원인" and "DNS 관련 간헐적 에러는 0건".
Replacement: `Delightroom incident, soon after moving to Auto Mode: DNS failures on new nodes 1-2 times a week (CoreDNS bootstrap race in one AMI); AWS shipped a fixed AMI and the team added an init container; no errors since`

### 5c Mitene: OK. L61
URL (W, H): https://zenn.dev/mitene/articles/eks-upgrade-rta-in-mitene-2025
Quotes: "1週間程度の工数でアップグレード対応を完了できるようになっていました"; "個人のサイドタスクとして数日で対応できる程度の作業量". Effort, not elapsed time. Drivers: Karpenter, in-place upgrades, and a changed deploy flow.

### 5d HackerRank: OK. L58
URL (W): https://engineering.hackerrank.com/empowering-business-success-through-seamless-eks-upgrades/
Quotes: "taking 4-5 weeks for completion"; "within 2 weeks from 4 weeks" (the post itself gives both 4-5 and 4).

### 5e Auto Mode 14 versus 21 days: WRONG to call it a conflict. L54, L66, L67
URL (W, H): https://aws.amazon.com/eks/faqs/
Quote: "By default, EKS Auto Mode sets a 14-day maximum lifetime for its AWS-managed EC2 instances" ... "up to a maximum of 21 days."
URL (W): https://docs.aws.amazon.com/eks/latest/userguide/automode.html
Quote: "nodes launched by EKS Auto Mode have a maximum lifetime of 21 days (which you can reduce)"
14 is the default, 21 the ceiling.
Replacement L54: `Auto Mode node lifetime: 14 days by default, configurable up to a maximum of 21 days.`
Replacement L66 end: `no SSH/SSM; by default fully upgraded no later than 14 days after the control plane upgrade` with label `vendor`.
Replacement L67: `Auto Mode node lifetime cannot exceed 21 days (default 14)` with label `vendor`.

## Claim 6: finance and AI cases

### 6a Ramp: OK. L42
URL (H): https://aws.amazon.com/blogs/containers/how-ramp-runs-gpu-ai-workloads-at-scale-with-ecs-managed-instances/ (21 SEP 2026)
Quote: "We have migrated approximately 50–60 EC2 instances running GPU workloads to ECS Managed Instances across our production and QA environments."
Precision: add "across production and QA". The move was from ECS on EC2; I saw no EKS comparison.

### 6b JPMorgan Chase on EKS: NOT CHECKED. L39, L29, L89
URL: https://medium.com/next-at-chase/building-a-faster-more-efficient-platform-for-open-weight-ai-models-eb3d2c5474b0
WebFetch returned HTTP 403. I did not use Chrome to get round a site refusal (browser skill rule). A web search found no second source for EKS. Keep the row, label it `own blog, not rechecked`.

### 6c Octus on Fargate: OK (vendor). L43
URL (H): https://aws.amazon.com/blogs/machine-learning/transforming-financial-analysis-with-creditai-on-amazon-bedrock-octuss-journey-with-aws/ (10 MAR 2025)
Quotes: "By moving away from GPU-based clusters to Fargate, our monthly infrastructure costs are now 78.47% lower"; "reducing infrastructure costs by 70% by eliminating GPU instances".
The previous platform was ECS on EC2 ("transition from Amazon ECS on Amazon EC2 to Amazon ECS with Fargate"), so this is not evidence about Kubernetes; the saving came with moving GPU work to Bedrock.

## Conclusion sentences that say more than their rows

1. L29 and L89 "Self-hosted model serving ... OpenAI": the L41 row is research clusters (2021, cloud not checked), not model serving. Replacement L89: `Self-hosted model serving on Kubernetes: JPMorgan Chase (not rechecked), Atlassian (not rechecked).` L29: `The two model-serving examples read here use Kubernetes (JPMorgan Chase, Atlassian); this is a search-selected sample, not a trend. OpenAI runs research clusters on it.` (The OpenAI and Atlassian sources were not opened; this rests on the synthesis rows.)
2. L87 "These are not small estates (... Figma: three EKS clusters)": three clusters is Figma's redundancy layout, not a size measure. Figma says "we're not a microservices company". Replacement: `These are not small organizations (Duolingo: 500+ services, 400+ engineers; Figma: its own compute platform team), so they do not show the case for a small team.`
3. L18 66%: must not be read as Kubernetes adoption (fixed by the 3c row).
4. L54 "UNCONFIRMED" conflict: none exists (5e).
Sony Bank (L45, L95), Coinbase, Atlassian, OpenAI, Tines, Fliar, Alion, Apiva and L62-L65, L68-L70 were outside my claim list: NOT CHECKED.

VERDICT: met. All 4 questions are answered or marked UNCONFIRMED, survey numbers carry population and date, and evidence for and against is present. Apply the corrections above before use; the Datadog date (2025, not 2026) and the false 14/21-day conflict are the factual errors.
