# Q3 EKS operations for a 1-5 person team (r6 adoption-operations)

Workflow: wf-20261226-2358-1134, step research, attempt 1. Run date: 2026-12-27.
Browser: Claude in Chrome used (own tab, closed). Reddit blocked for Chrome ("Claude cannot access this site"). Reddit MCP needs API credentials. Exa rate-limited on the last two calls. Fallback: WebSearch and WebFetch (Medium returned 403). SNIPPET-ONLY = seen only in search output, not on the page.

## Operations: upgrades, add-ons, incidents (measured and first-hand)

- [measured, company post] HackerRank: about 14 EKS clusters, upgraded twice a year, n-1 policy. Manual sequential upgrade took "4-5 weeks"; a Bash+AWS CLI+kubectl script cut it to "2 weeks". Control plane upgrade stuck in "Updating" for over an hour, no workload impact. — https://engineering.hackerrank.com/empowering-business-success-through-seamless-eks-upgrades/ (2025-01-02) [Exa highlights]
- [measured, AWS-hosted customer post] Delightroom: 5 self-managed clusters, 7 components upgraded separately, about "4~6시간" per cluster before EKS Auto Mode; after Auto Mode the control plane upgrade takes "약 30분". Quote (KO, translated): "직접 관리해야 하는 컴포넌트는 7개에서 0개가 되었습니다." — https://aws.amazon.com/ko/blogs/tech/delightroom-eks-auto-mode-with-efficiency-operation/ (2026-05-13) [Exa highlights]
- [incident, AWS-hosted customer post] Delightroom: intermittent DNS failures on new nodes, "일주일에 1~2회", CoreDNS bootstrap race on a specific AMI; AWS Support confirmed, a fixed AMI rolled out automatically; team added a wait-for-dns init container. Same URL (2026-05-13).
- [measured, company post] Timee (Japan): Auto Mode; upgrades gated by Upgrade Insights (ERROR/WARNING block), test cluster upgraded first, production by PR merge at 02:00. Quote (JA, translated): "比較的シンプル" (relatively simple). — https://tech.timee.co.jp/entry/2026/02/06/141426 (2026-02-06) [Exa highlights]
- [measured, company post] Mitene (MIXI, Japan): upgrade effort went from about 1 week (Blue/Green, 2024) to "数日" as a side task after in-place upgrades plus Karpenter drift. Quote (JA, translated): "個人のサイドタスクとして数日で対応できる程度の作業量". — https://zenn.dev/mitene/articles/eks-upgrade-rta-in-mitene-2025 (2025-12-04) [Exa highlights]
- [measured, consultancy case study] Nuno: four EKS clusters, 1.32 to 1.33 to 1.34 in May-July 2026; "about 15 to 30 seconds of customer-visible disruption" from a cache node move; extended-support fee "about $1,440 a month" removed. Vendor-authored. — https://nuno.io/cases/two-eks-upgrades-with-seconds-of-disruption (2026-07-01) [Exa highlights]
- [measured, company post] freee (Japan): about 100 clusters consolidated into a multi-tenant platform; upgrades moved from Blue/Green to in-place; app teams stopped upgrading their own clusters; an Istio 1.28 to 1.29 istiod switch caused request failures until a maintenance-window rerun. Not a 1-5 person team. — https://developers.freee.co.jp/entry/consolidating-eks-clusters-into-multi-tenant-platform (2026-12-15) [Exa highlights]
- [measured, consultancy] Develeap: "Eight Clusters, One Month, One Engineer" EKS upgrade with Claude Code; production "in under an hour" inside a two-hour window; about 150 jobs ran with zero restarts. One engineer. — https://www.develeap.com/eks-upgrades-with-claude-code-eight-clusters-one-month-one-engineer/eran-levy/ (2026-12-15) [Exa highlights, partial]
- [opinion, individual] Krishna Fattepurkar (Medium): with Auto Mode, workloads, Kubernetes version upgrade timing, non-core add-ons (Prometheus, Grafana, ArgoCD, Kyverno), NodePool config, VPC networking, observability and cost stay with the user; "it is not free managed infrastructure". — https://medium.com/@krishnafattepurkar/eks-auto-mode-in-production-what-aws-actually-manages-and-what-you-still-own-b4246f1ef60f (2026-05-05) [Exa highlights]
- [opinion, individual, SNIPPET-ONLY] Navanath Jadhav (Medium), "Kubernetes for Small Teams: Is It Worth the Complexity?": fetch returned 403; search summary says a small team adopted Kubernetes too soon and spent its time on YAML and networking. — https://navanathjadhav.medium.com/kubernetes-for-small-teams-is-it-worth-the-complexity-27d66045ba7a (date not shown)
- [opinion, individual, SNIPPET-ONLY] kokil.com.np guide: small teams can "double ops cost" with Kubernetes early; suggests ECS Fargate until multiple microservices or a platform team exist. — https://kokil.com.np/blog/run-kubernetes-on-aws-with-amazon-eks (date not confirmed)
- [opinion, individual, SNIPPET-ONLY] platform write-up on VPC CNI: pod density and subnet sizing become scaling constraints. — https://medium.com/@hrlimaye/building-a-production-ready-kubernetes-platform-on-eks-49c19fca47a8 (date not shown)

## EKS Auto Mode: what AWS takes and what stays

- [vendor doc] AWS EKS FAQ: with Auto Mode, AWS manages VPC CNI, CoreDNS, kube-proxy and CloudWatch agent as built-in capabilities; "you cannot connect remotely via SSH or SSM"; "by default, your cluster will be fully and automatically upgraded no later than 14 days after upgrading". — https://aws.amazon.com/eks/faqs/ (date not shown) [Exa highlights]
- [vendor doc] AWS EKS user guide (Auto Mode): "EKS Auto Mode keeps your Kubernetes cluster, nodes, and related components up to date"; "nodes launched by EKS Auto Mode have a maximum lifetime of 21 days". — https://docs.aws.amazon.com/eks/latest/userguide/automode.html (date not shown) [Exa highlights]
- [vendor doc] AWS EKS best practices (Auto Mode): "customers retain responsibility for cluster version management". — https://docs.aws.amazon.com/eks/latest/best-practices/automode.html (date not shown) [Exa highlights]
- CONFLICT, UNCONFIRMED: node max lifetime is 14 days in the FAQ and 21 days in the user guide. Which default applies now is UNCONFIRMED.
- [vendor talk] AWS re:Invent 2025 CNS354: "we move this boundary of the shared responsibility model considerably", AWS takes OS patching, monitoring and repair of EC2 instances. — https://www.youtube.com/watch?v=v9i5L37PmtE (2025-12-06) [transcript snippet]
- [vendor doc] Auto Mode does not support custom AMIs. — https://docs.aws.amazon.com/eks/latest/best-practices/autosecure.html (date not shown) [Exa highlights]

## EKS on Fargate: limits and what stays with the user

- [vendor doc, read] AWS EKS Fargate considerations (page read via WebFetch): "Daemonsets aren't supported on Fargate."; "Privileged containers aren't supported on Fargate."; "GPUs aren't currently available on Fargate."; "You can't mount Amazon EBS volumes to Fargate Pods."; "Amazon EKS doesn't support Fargate Spot."; "Pods must match a Fargate profile at the time that they're scheduled to run on Fargate."; "Pods running on Fargate can't specify HostPort or HostNetwork"; "The Amazon EC2 instance metadata service (IMDS) isn't available to Pods that are deployed to Fargate nodes."; "Pods that run on Fargate are only supported on private subnets". Patching: "Amazon EKS must periodically patch Fargate Pods... there are times when Pods must be deleted". — https://docs.aws.amazon.com/eks/latest/userguide/fargate.html (date not shown)
- [vendor doc, read] Same page, comparison table: "Must secure, maintain, and patch the operating system of Amazon EC2 instances: No"; "Must update node Kubernetes version on your own: No – You don't manage nodes."; "Can use Amazon EFS storage with Pods: Yes"; "Version rollback is not supported for Fargate worker nodes." Same URL.
- [third-party, read] Pod cap: "Max 4 vCPU, 30 GB memory per pod" (timesofcloud list, no date shown). Another search summary cites 16 vCPU / 120 GB. The AWS page read did not state a cap. Cap UNCONFIRMED; verify before sizing. — https://timesofcloud.com/aws/eks/fargate-limitations/ (date not shown)
- [opinion, SNIPPET-ONLY] Search summaries say Fargate can cost several times EC2 for the same workload in one example, and that most teams pick Auto Mode or Karpenter-managed EC2. Not verified; AWS price facts are out of scope.
- What stays with the user on Fargate (from the AWS page): Kubernetes manifests, Fargate profiles (namespace/label selection), control plane version and upgrade timing, private VPC subnets, and pod sizing.

## Case FOR Kubernetes for a small team

- [measured, company post] Mitene and Delightroom: teams running more clusters over time with lower per-cluster effort (see above). Supports the operational-load argument only.
- A small team saying Kubernetes "was worth it" with a dated, read source: NOT found. UNCONFIRMED.
- Standard APIs, Helm/operators, KEDA, GitOps portability, hiring: NOT collected with verified sources. UNCONFIRMED.

## Not found

- Reddit (r/kubernetes, r/aws, r/devops, r/sre): blocked for Chrome; Reddit MCP needs credentials.
- Hacker News, GitHub issues: not searched.

Gaps:
- Reddit and HN practitioner threads not reachable.
- Verified 1-5 person team hour counts: only Mitene ("数日") and Delightroom (7 components, 4-6 h to ~30 min).
- Small-team "worth it" direct statement with a read source: not found.
- Standard APIs, KEDA, GitOps, portability, hiring pro-Kubernetes evidence: not collected.
- Fargate pod CPU/memory cap: conflicting sources; UNCONFIRMED.
- Auto Mode node max lifetime: 14 days (FAQ) vs 21 days (user guide); UNCONFIRMED which is current.
- Several AWS pages show no date; age unknown.
- Page reads this run: 1 Chrome tab (Reddit blocked), 1 WebFetch success (AWS Fargate page), 1 WebFetch success (timesofcloud), 1 WebFetch 403 (Medium). Within the 5-read budget.
