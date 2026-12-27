# Platform facts: ECS Fargate and EKS

Small streaming chat service, us-east-1. No recommendation. Read dates: 2026-12-26/27 (most pages show no page date).

**Checked by** aef6b892676cff675 (researcher:skeptic), VERDICT pass 2: met with 3 corrections, applied below.
**Belongs at:** context/finadvisor/library/research/r6/platform-facts.md (written here because the coordinator role may not write under context/).
**Access method:** Claude in Chrome (partial), AWS Knowledge MCP, AWS price-list JSON, WebFetch and WebSearch (a small model extracts some quotes). `javascript_tool` was refused to workers and not used after that.
**Detail files** (context/finadvisor/library/research/r6/): P1-prices-freeplan.md, P2-scaling-rollout.md, P3-security.md, P4-kong.md, P5-skeptic.md.

**URL prefixes:** ECS = https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ ; EKS = https://docs.aws.amazon.com/eks/latest/userguide/ ; K8S = https://kubernetes.io/docs/ ; KONG = https://developer.konghq.com/ ; PL = https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{Offer}/current/us-east-1/ ; EC2J = https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US%20East%20%28N.%20Virginia%29/Linux/index.json

## Unit prices (us-east-1, on demand)
| item | unit | USD | source | read |
|---|---|---|---|---|
| EKS control plane, standard / extended support | cluster-h | 0.10 / 0.60 | PL AmazonEKS; https://aws.amazon.com/eks/pricing/ | 12-27 |
| EKS Provisioned Control Plane XL..8XL (extra; not re-checked) | cluster-h | 1.65 to 13.90 | https://aws.amazon.com/eks/pricing/ | 12-27 |
| EKS Auto Mode fee m7g.large / m7g.xlarge | instance-h | 0.00979 / 0.01958 | PL AmazonEKS | 12-27 |
| EKS Auto Mode fee c7g.large / c7g.xlarge | instance-h | 0.0087 / 0.0174 | PL AmazonEKS | 12-27 |
| EC2 m7g.large / m7g.xlarge | h | 0.0816 / 0.1632 | EC2J | 12-27 |
| EC2 c7g.large / c7g.xlarge | h | 0.0725 / 0.1450 | EC2J | 12-27 |
| Fargate ARM, ECS only | vCPU-h / GB-h | 0.03238 / 0.00356 | PL AmazonECS | 12-27 |
| Fargate x86 (ECS and EKS) | vCPU-h / GB-h | 0.04048 / 0.004445 | PL AmazonECS, AmazonEKS | 12-27 |
| Fargate Spot x86, ECS only (moves; not re-checked) | vCPU-h / GB-h | 0.01256 / 0.00138 | https://aws.amazon.com/fargate/pricing/ | 12-27 |
| Fargate Spot ARM, ECS only (moves; not re-checked) | vCPU-h / GB-h | 0.01005 / 0.00110 | same | 12-27 |
| ECS control plane | - | 0 | https://aws.amazon.com/ecs/pricing/ | 12-27 |
| ECS Managed Instances fee | instance-s | m7g/c7g UNCONFIRMED | same | 12-27 |
| NAT gateway (regional NAT is billed per AZ) | h / GB | 0.045 / 0.045 | PL AmazonEC2; https://aws.amazon.com/vpc/pricing/ | 12-27 |
| Interface VPC endpoint | AZ-h / GB | 0.01 / 0.01 | PL AmazonVPC | 12-27 |
| S3 gateway endpoint | - | 0 | https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html | 12-27 |
| ALB | h / LCU-h | 0.0225 / 0.008 | PL AWSELB | 12-27 |
| NLB | h / NLCU-h | 0.0225 / 0.006 | PL AWSELB | 12-27 |
| Public IPv4 | address-h | 0.005 | PL AmazonVPC | 12-27 |
| EBS gp3 | GB-month | UNCONFIRMED | https://aws.amazon.com/ebs/pricing/ | 12-27 |
| ECR private storage | GB-month | 0.10 | PL AmazonECR | 12-27 |

## 1. Cost and required parts
- EKS on Fargate has no rate of its own (vCPU and memory, 1 min minimum). No ARM: "Can run workloads that require Arm processors: No" (EKS fargate.html). No DaemonSets, no Fargate Spot, private subnets only, ALB/NLB IP targets only (same page).
- Private ECS Fargate without internet needs ECR (+ S3 gateway) and, if used, Secrets Manager and Logs endpoints; ECS endpoints are not required (ECS vpc-endpoints.html). Private EKS without internet needs private endpoint access, an in-VPC image registry, and endpoints per feature used (EKS private-clusters.html).
- A call to a public model API needs NAT or a public IP on either (inference).

### Monthly estimate (ESTIMATE, platform parts only, 730 h)
Task-hours from r5/decision-v3.2.md section 4 (scaled): L1 1,460 h of 1 vCPU/2 GB (2 tasks all month); L2 1,988 h and L3 4,100 h of 2 vCPU/4 GB, which is an **average of 2.72 and 5.62 tasks** against peaks of 4 and 12.
Shared: ALB = 730 x 0.0225 = 16.43, plus 2 ALB IPv4 = 7.30, total 23.73. NAT = 2 x 730 x 0.045 = 65.70, plus 2 NAT IPv4 = 7.30, total 73.00. EKS control plane = 730 x 0.10 = 73.00.

| Shape | Arithmetic | L1 | L2 | L3 |
|---|---|---|---|---|
| A. ECS now (ARM, public task IPs) | h x (0.0395 or 0.0790) + h x 0.005 + 23.73 | 88.70 | 190.72 | 368.13 |
| B. ECS private subnets + NAT | h x rate + 23.73 + 73.00 | 154.40 | 253.78 | 420.63 |
| C. EKS Fargate (x86 only) | 73.00 + h x (0.053815 or 0.103185) + 42.53 + 23.73 + 73.00 | 290.83 | 417.39 | 635.32 |
| D. EKS Auto Mode (ARM), one app pod per node | 73.00 + node-h x (EC2 + fee) + 23.73 + 73.00 | 303.16 | 533.10 | 919.14 |

- C: EKS adds 256 MB per pod and rounds up (EKS fargate-pod-configuration.html), so pods bill 3 GB and 5 GB. 4 system pods of 0.25 vCPU/1 GB is an ASSUMPTION (4 x 730 x 0.014565 = 42.53).
- D: L1 1,460 node-h of m7g.large (0.091392/h); L2 1,988 and L3 4,100 node-h of m7g.xlarge (0.182784/h). A 2 vCPU pod leaves no room for a second on a 4 vCPU node (ESTIMATE, node reserve). If CPU requests are cut to about 1.9 so two fit, D becomes 303 / 351 / 544 (L2 is 437 if two nodes are kept for zone spread). **Node packing decides whether D is cheaper or dearer than C.**
- Peak task count held all 730 h (2, 4, 12): A = 88.70 / 269.01 / 759.57; B = 154.40 / 327.41 / 788.77; C = 290.83 / 513.56 / 1,116.16; D = 303.16 / 703.46 / 1,770.92.
- Excluded: LCU, NAT data, logs, control-plane logs, EBS, jobs, data stores, a second environment, Spot, Savings Plans.
- Like for like against C and D is **B**. EKS nodes with public IPs would remove the NAT cost there too (inference).

## 2. Scaling and rollout
| topic | ECS | Kubernetes / EKS |
|---|---|---|
| Autoscaling | target tracking incl. custom metrics, predictive, scheduled (ECS service-autoscaling-targettracking.html) | HPA every 15 s, scale-down window 300 s (K8S concepts/workloads/autoscaling/horizontal-pod-autoscale/) |
| Faster signal / zero | 20 s CPU/memory metrics, 2026-06; AWS benchmark trigger 363 s to 86 s (https://aws.amazon.com/about-aws/whats-new/2026/06/amazon-ecs-faster-autoscaling/) | KEDA add-on scales to zero (https://keda.sh/docs/latest/concepts/scaling-deployments/); HPA scale to zero beta since v1.37, object/external metrics only |
| Node scaling | none to run on Fargate | EKS Auto Mode is managed Karpenter; fee on top of EC2 (https://docs.aws.amazon.com/eks/latest/best-practices/automode.html) |
| Add a replica | Fargate caches no image; SOCI on X86_64 and ARM64 (ECS fargate-pull-behavior.html, fargate-tasks-services.html); seconds UNCONFIRMED | warm-node and new-node seconds UNCONFIRMED |
| Drain | stopTimeout 2-120 s on Fargate (default 30); ALB deregistration 300 s default; scale-in protection up to 48 h (ECS task-scale-in-protection.html) | grace period default 30 s, preStop (K8S concepts/workloads/pods/pod-lifecycle/); ALB pod readiness gates (https://kubernetes-sigs.github.io/aws-load-balancer-controller/latest/deploy/pod_readiness_gate/) |
| Zones and disruption | AZ rebalancing default for eligible services since 2025-09-05 (ECS service-rebalancing.html); retirement starts the replacement first (ECS task-maintenance.html) | topologySpreadConstraints, PodDisruptionBudget (K8S); Karpenter respects PDBs (https://karpenter.sh/docs/concepts/disruption/) |
| Rollout | circuit breaker rollback; native blue/green (2025-07), linear and canary (2025-10) (https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-ecs-built-in-linear-canary-deployments/) | rolling, no automatic rollback (K8S concepts/workloads/controllers/deployment/); canary via Argo Rollouts (add-on) or Gateway API weights |

- ALB RequestCountPerTarget is "total number of requests received by the target group, divided by the number of healthy targets" (https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-cloudwatch-metrics.html). It counts requests, not open streams (inference: a 30 s stream is one request).

**Documented for Kubernetes, no ECS equivalent found** (not proof that none exists):
| item | partial ECS counterpart (inference) |
|---|---|
| PodDisruptionBudget | minimumHealthyPercent, scale-in protection |
| hard topology maxSkew (DoNotSchedule) | AZ rebalancing |
| preStop hook | SIGTERM + stopTimeout |
| KEDA event-source scalers (add-on) | custom-metric target tracking; an app-published in-flight count can drive ECS scaling |

**ECS with no add-on:** target tracking (incl. custom metrics), predictive and scheduled scaling, scale-in protection, ALB draining, AZ rebalancing, circuit breaker, blue/green, linear, canary.

## 3. Security
- **Identity is per task (ECS) or per pod (EKS), never per container.** "vended to containers running in the task" (ECS task-iam-roles.html); Pod Identity "maps a role to a service account", "Containers are not a security boundary" (EKS pod-identities.html). One task means one role, so worker and api cannot have different roles while they share a task.
- Isolation: each Fargate task, and each EKS Fargate pod, has its own boundary; pods on an EC2 or Auto Mode node share a kernel (ECS task-iam-roles.html; EKS fargate.html, pod-identities.html).
- EKS Fargate has no Pod Identity (use IRSA, which works there: EKS fargate.html), no NetworkPolicy ("You can't apply the policies to Fargate or Windows nodes", EKS cni-network-policy.html; security groups for pods remain) and no GuardDuty Runtime Monitoring (https://docs.aws.amazon.com/guardduty/latest/ug/how-runtime-monitoring-works-eks.html).
- NetworkPolicy works on EC2 nodes and Auto Mode, and must be switched on; default is open (EKS cni-network-policy.html, auto-networking.html).
- ECS: security group per task (https://aws.amazon.com/blogs/compute/introducing-cloud-native-networking-for-ecs-containers/); Service Connect TLS 1.3 uses AWS Private CA (ECS service-connect-tls.html).
- Secrets: ECS injects per container but fetches with the task-wide execution role; rotation needs new tasks. Secrets Store CSI/ASCP needs a DaemonSet, so not on EKS Fargate (older AWS blog). EKS 1.28+ envelope-encrypts Kubernetes API data by default (EKS envelope-encryption.html).
- Patching: Fargate runtime by AWS, images by you. EKS adds version upgrades (14 months standard + 12 extended; EKS kubernetes-versions.html) and add-ons; Auto Mode nodes live 14 days by default, 21 max (https://aws.amazon.com/eks/faqs/).
- Audit: CloudTrail on both; EKS audit logs are opt-in and charged (EKS control-plane-logs.html). GuardDuty Runtime Monitoring covers ECS on Fargate and EC2, and EKS on EC2 (https://aws.amazon.com/guardduty/faqs).

### Current gaps
| gap | ECS fix | needs EKS |
|---|---|---|
| a. tasks have a public IPv4 | private subnets, assignPublicIp DISABLED, NAT for the model API, ALB stays public (https://docs.aws.amazon.com/prescriptive-guidance/latest/aws-startup-security-baseline/wkld-10.html) | No |
| b. kong, api, worker share role, network, scale | three services, each with its own role, security group and scaling; api to Kong over Service Connect with TLS; SGs allow only ALB to kong, kong to api, api to kong, worker to kong (rule set is inference; ASSUMPTION: the worker makes model calls through Kong) | No |

Only on EKS (EC2 or Auto Mode nodes, not EKS Fargate): Kubernetes NetworkPolicy. On any EKS shape: the Kubernetes API ecosystem. ECS security groups per service cover the same api-to-Kong rule at IP/port level (inference).

## 4. Kong
- Latest OSS release 3.9.5, published 2026-11-19 (https://api.github.com/repos/Kong/kong/releases); official image also 3.9.5 (https://hub.docker.com/_/kong/tags). No official 3.10+ OSS plan found; one unanswered community question (https://github.com/Kong/kong/discussions/14405).
- Kong Gateway **Enterprise** 3.9 is EOL. Kong's policy table gives end of full support 2025-12-12 and end of sunset 2026-12-12 (KONG gateway/version-support-policy/); its blog of 2026-01-20 says sunset ends January 2027 (https://www.konghq.com/blog/product-releases/kong-gateway-enterprise-3-9-eol). The table is the maintained source. An OSS 3.9 EOL statement: UNCONFIRMED.
- Enterprise 3.10+: "Free mode is deprecated and will be removed in a future 3.x version" (KONG gateway/breaking-changes/), not removed yet. An expired licence makes configuration read-only and stops DB-less/KIC restarts (KONG gateway/entities/license/).
- ai-proxy in OSS needs no licence: the repo at 3.9.1 is Apache 2.0 and holds the plugin (https://raw.githubusercontent.com/Kong/kong/3.9.1/LICENSE ; https://github.com/Kong/kong/tree/3.9.1/kong/plugins/ai-proxy). Native llm_format is 3.10+.
- DB-less: admin API entity endpoints are read-only; database-backed cluster rate limiting does not work, so use local or redis (KONG gateway/db-less-mode/ , plugins/rate-limiting/). SSE: set `response_buffering=false` on the route (KONG support article on text/event-stream).
- Topology: Kong's topology page covers only hybrid, traditional and DB-less. No recommendation on sidecar against separate service, or separate edge and egress gateways: UNCONFIRMED.
- KIC 3.5 LTS support ends 2027-12-18 (stated for Kong's standard builds); Kong Operator 2.x includes KIC; OSS support under either is UNCONFIRMED (KONG kubernetes-ingress-controller/support/ , operator/reference/version-compatibility/).

| topology (inference except where cited) | scales apart | provider key isolation | extra hop |
|---|---|---|---|
| sidecar in the app task/pod | no | weak (same role and network) | localhost only |
| separate Kong service (ECS or K8s) | yes | Kong's role only | one |
| KIC or Gateway API via Operator | yes (Kubernetes only) | Kubernetes secret/RBAC | ingress hop |
| separate edge and egress gateways | yes, each | strongest | two Kong passes, about double cost |

A separate Kong service can run on ECS (platform list on KONG gateway/version-support-policy/, an Enterprise list). Kong's benchmarks are 3.17 at max load, not an added-hop figure: per-hop latency UNCONFIRMED.

## 5. Free plan and create/destroy time
- Free account plan excludes services "that could possibly deplete your credits, or hardware purchases" (https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html); it names neither EKS, ECS nor Fargate. EKS is allowed with credits, on a marketing page only (https://aws.amazon.com/pm/eks/), so weak. ECS/Fargate and Auto Mode on the free plan: UNCONFIRMED. The listed free-plan EC2 types do not include m7g/c7g.
- Credits $100 + up to $100; the plan ends at 6 months or when credits are used.
- EKS create: "typically takes 15-20 minutes" with eksctl, cluster and nodes (https://docs.aws.amazon.com/eks/latest/eksctl/tutorial.html). EKS delete time and ECS create/delete time: UNCONFIRMED.
- Terraform default timeouts (limits, not durations): eks_cluster create 30m, delete 15m; node group 60m/60m; Fargate profile 10m/10m; ecs_service 20m/20m (https://github.com/hashicorp/terraform-provider-aws/tree/main/website/docs/r).

## UNCONFIRMED
- Prices: EBS gp3, ECS Managed Instances rate; Spot and Provisioned Control Plane not re-checked.
- Replica start seconds (Fargate task, warm node, new node); ECS create/destroy and EKS delete time.
- A built-in in-flight or open-stream scaling signal; ECS cooldown defaults; KEDA defaults.
- ECS/Fargate and Auto Mode on the free plan.
- OSS 3.9 EOL; 3.10+ OSS plan; Kong topology advice; per-hop latency; VPC Lattice with ECS/EKS (security).
