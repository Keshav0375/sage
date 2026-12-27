EVIDENCE

# Q2: who runs production on ECS/Fargate vs EKS/Kubernetes, and why (read 2026-12-26/27)

"Old" = published more than 3 years before 2026-12-26. [C] = read in Chrome; [WF] = WebFetch (a small model extracts the text); [EX] = Exa page extract.
"Vendor" = AWS-published case study or blog.

## Kubernetes / EKS

### 1. Figma (ECS -> EKS) [WF] - 2024-08-08, own blog
https://www.figma.com/blog/migrating-onto-kubernetes/
- Quote: "fragile and hard to maintain" (etcd wrapped in custom startup code on ECS, which lacks StatefulSets).
- Other stated reasons (paraphrase): Helm charts, autoscaling (KEDA), CNCF ecosystem, slow NLB target registration, lock-in, hiring. Scale: three EKS clusters; no request or pod totals in the extract.

### 2. Plaid (financial; ECS -> Kubernetes) [C] - 2022-06-17, own blog - OLD
https://engineering.plaid.com/migrating-from-ecs-to-kubernetes-ff265807a393
- Quote: "we soon discovered that the operational model of ECS was not a great fit for us."
- Scale: "We run hundreds of services across tens of thousands of pods on dozens of clusters."
- Cost of the move: "it took two years and 1 month to complete the migration". Later: one cluster per environment was not enough; Prometheus needed Thanos.

### 3. Duolingo (ECS -> EKS) [C] - InfoQ talk, "Recorded at" 2026-04-06, speaker is a Duolingo platform engineer
https://www.infoq.com/presentations/duolingo-eks-kubernetes/
- Quote: "Kubernetes just offers a much more feature-rich ecosystem and open-source platform, as well as specific features that ECS does not give us."
- Also: "We've been actually super happy with ECS". Scale: "over 128 million monthly active users", "more than 500 backend services". Migration still in progress at talk time.

### 4. Coinbase (financial; homegrown on EC2 ASGs -> EKS; not from ECS) [C]
- 2020-06-08 own blog, "Why Kubernetes is not part of our stack" - OLD; now carries a 2022-06 note: "This blog post no longer represents our current stance on container orchestration at Coinbase." https://www.coinbase.com/blog/container-technologies-at-coinbase
- 2022-06-24 (republished on CNCF from the Coinbase blog) - OLD. https://www.cncf.io/blog/2022/06/24/scaling-container-technologies-at-coinbase-with-kubernetes/
- Quote: "managed Kubernetes offerings, such as AWS EKS, can reduce the operational burden without compromising security."
- Scale: largest service grew to "10x" the hosts of mid-2020.

### 5. JPMorgan Chase (financial + LLM; EKS) [C] - 2026-11-16, own blog
https://medium.com/next-at-chase/building-a-faster-more-efficient-platform-for-open-weight-ai-models-eb3d2c5474b0
- Quote: "We built the platform on an open-source, Kubernetes-based stack"
- Also: "AWS EKS provides the Kubernetes environment where the system runs." Stack vLLM, Ray, KubeRay. Reason given is latency and cost of self-hosted open-weight models on GPUs, not an ECS comparison. No scale numbers seen (page read in part).

### 6. Atlassian (LLM; Kubernetes) [EX] - 2025-07-22, own blog
https://www.atlassian.com/blog/how-we-build/inference-engine
- Quote: "fine-grained control over GPU spend, rollout safety, and operational observability"
- Self-hosted LLM and search inference on its internal Kubernetes platform (KITT), with Karpenter, ArgoCD, Helm. Claimed >60% LLM cost reduction versus third-party hosting (not versus ECS).

### 7. OpenAI (LLM research; Kubernetes) [WF] - 2021-01-25, own blog - OLD
https://openai.com/index/scaling-kubernetes-to-7500-nodes/
- Quote: "a simple infrastructure that allows our machine learning research teams to move faster"
- Scale: "Kubernetes clusters to 7,500 nodes". Research training, and not on AWS/EKS as far as this read shows (cloud not checked).

## ECS / Fargate

### 8. Ramp (financial + AI; ECS) [EX] - 2026-09-21, AWS blog (vendor)
https://aws.amazon.com/blogs/containers/how-ramp-runs-gpu-ai-workloads-at-scale-with-ecs-managed-instances/
- Quote: "Our infrastructure engineers no longer maintain bespoke EC2 fleet management code for GPU workloads."
- Scale: "approximately 50-60 EC2 instances running GPU workloads" moved to ECS Managed Instances; "more than 26 million decisions across over $10 billion in spend" (Oct 2025). Why ECS over EKS: not stated in the extract.

### 9. Octus CreditAI (financial LLM/RAG; ECS Fargate) [EX] - 2025-03-10, AWS blog (vendor)
https://aws.amazon.com/blogs/machine-learning/transforming-financial-analysis-with-creditai-on-amazon-bedrock-octuss-journey-with-aws/
- Quote: "has simplified our infrastructure management and monitoring" (on ECS on EC2 -> Fargate).
- Scale: "over 10,000 companies". Claimed 78.47% lower monthly infrastructure cost, mostly from dropping GPU hosts for Bedrock.

### 10. Old Mutual (financial; Kubernetes-based -> ECS Fargate) [EX, date checked WF] - no publication date shown (production since end 2022), AWS case study (vendor)
https://aws.amazon.com/solutions/case-studies/old-mutual-case-study/
- Quote: "we wanted a solution with less maintenance overhead, which led us to using Amazon ECS on AWS Fargate"
- Also: upgrades that took 2-4 weeks fell to zero; team "less than half" the size needed before.

### 11. More Retail (grocery; EKS -> ECS) [C, date WF] - 2025-03-05, own blog
https://more.in/cookbook/recipe/migrating-from-aws-eks-to-aws-ecs-streamlining-devops
- Quote: "we were maintaining a Ferrari to deliver groceries"
- Stated reasons: node/upgrade/plugin operations, 502s under load, self-run ingress/monitoring/logging, cost of spare node capacity. Scale: "dozens of microservices".

### 12. Tines (automation; stays on ECS, Fargate -> ECS on EC2) [C, date WF] - 2025-06-03, own blog
https://www.tines.com/blog/migrating-ecs-fargate-ec2/
- Quote: "it leveraged our existing ECS expertise and tooling (versus, say, moving to Kubernetes)"
- Scale: "deploying 20-40 times a day to about 90 ECS clusters". Left Fargate for capacity errors, CPU control, task isolation, 2-minute stopTimeout limit.

### 13. Sony Bank (bank core system; ECS + Fargate) [EX] - 2025-05-07, AWS Japan blog (vendor)
https://aws.amazon.com/jp/blogs/news/casestudy-sonybank-core-banking-migration/
- Quote (Japanese): "AWS のマネージドサービスである Amazon ECS / AWS Fargate、 Amazon Aurora を中核とした" (core of the cloud-native design; goal: scalability and flexibility). No Kubernetes comparison in the extract.

## Movers, both directions
- To Kubernetes: Figma, Plaid, Duolingo (from ECS); Coinbase (from homegrown EC2).
- Away from Kubernetes to ECS: More Retail (own blog), Old Mutual (vendor case study).

## Takeaways (observations from the sample, not recommendations)
- ECS -> Kubernetes movers cite ecosystem and missing ECS features, at hundreds of services (Figma, Duolingo, Plaid).
- Kubernetes -> ECS movers cite operating burden and skills (More Retail, Old Mutual).
- AI/LLM appears on both sides: self-hosted model serving on Kubernetes (Chase, Atlassian, OpenAI); ECS with a managed model API (Octus) and also GPU inference (Ramp).
- The sample is search-selected, not a survey; it says nothing about market share.

## Gaps
- No finance-company own-blog post on ECS found; the ECS finance evidence (Ramp, Octus, Old Mutual, Sony Bank) is all vendor-published.
- Vanguard AWS case study URL now redirects to the case-study index: UNCONFIRMED, not counted.
- Capital One: nothing found on ECS vs EKS (search only).
- [EX]/[WF] entries were not re-read in Chrome; [WF]/[EX] quotes come from tool extracts. Chrome javascript_tool and browser_batch were refused for this worker, and cookbook.more.in did not resolve (more.in URL used). Exa hit its free rate limit partway.
