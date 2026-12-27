# P5 skeptic: platform facts (read 2026-12-27)

## Scope problem
`r6/platform-facts.md` did not exist from 00:04 to 00:10 (coordinator reports say the merge was never written). Claims were taken
from its sources P1-P4 and the monthly figures from the boss:researcher hand-back (reports/ in the workflow folder). The real
table, its wording and any "What remains only on EKS" section are NOT checked. Re-check them when the file exists.

URL keys: PL = https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<Offer>/current/us-east-1/ ;
EKS = https://docs.aws.amazon.com/eks/latest/userguide/ ; ECS = https://docs.aws.amazon.com/AmazonECS/latest/developerguide/

## Unit prices
| claim (USD) | verdict | evidence |
|---|---|---|
| EKS control plane 0.10/h | CONFIRMED | PL AmazonEKS: USE1-AmazonEKS-Hours:perCluster 0.1000000000 |
| EKS extended 0.60/h | CONFIRMED | PL AmazonEKS: perCluster 0.10 plus USE1-AmazonEKS-Hours:extendedSupport 0.50 (sum = 0.60, additive reading is mine) |
| Provisioned Control Plane tiers | not re-checked | P1 only |
| Fargate ARM 0.03238 / 0.00356 | CONFIRMED | PL AmazonECS: USE1-Fargate-ARM-vCPU-Hours 0.03238, ARM-GB-Hours 0.00356 |
| Fargate x86 0.04048 / 0.004445 | CONFIRMED | PL AmazonECS and AmazonEKS, same values |
| Fargate Spot x86 and ARM | not re-checked | price moves; P1 only |
| m7g.large 0.0816, m7g.xlarge 0.1632, c7g.large 0.0725, c7g.xlarge 0.1450 | CONFIRMED (xlarge was UNCONFIRMED in P1) | https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US%20East%20%28N.%20Virginia%29/Linux/index.json : "m7g.xlarge 0.1632000000" |
| Auto Mode fee m7g.large 0.0098, m7g.xlarge ~12% | CONFIRMED, no longer an estimate | PL AmazonEKS: m7g.large 0.00979, m7g.xlarge 0.01958, c7g.large 0.0087, c7g.xlarge 0.0174 |
| NAT 0.045/h and 0.045/GB ("Ohio example") | CONFIRMED for us-east-1 | PL AmazonEC2 index.csv: "$0.045 per NAT Gateway Hour", "$0.045 per GB Data Processed by NAT Gateways", us-east-1 |
| ALB 0.0225/h, LCU 0.008; NLB 0.0225, 0.006 | CONFIRMED | PL AWSELB: Application 0.0225 / 0.008; Network 0.0225 / 0.006 |
| Public IPv4 0.005/h | CONFIRMED | PL AmazonVPC: USE1-PublicIPv4:InUseAddress 0.005 |
| Interface endpoint 0.01/h per ENI, 0.01/GB | CONFIRMED | PL AmazonVPC: VpcEndpoint-Hours 0.01, Bytes 0.01 (tiers 0.006, 0.004) |
| ECR 0.10/GB-month | CONFIRMED | PL AmazonECR: TimedStorage-ByteHrs 0.10 |

## Free plan
- "EKS is allowed, paid from credits": CONFIRMED but WEAK. https://aws.amazon.com/pm/eks/ (marketing): "Use credits to access features in both Free and Paid plans." The billing doc https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html names neither EKS, ECS nor Fargate: "Free account plans don't include access to AWS services and features that could possibly deplete your credits". ECS/Fargate and Auto Mode on the free plan: UNSUPPORTED (nobody has a statement).

## Platform claims
- Identity per task / per pod, never per container: CONFIRMED. ECS task-iam-roles.html "The permissions granted in the IAM role are vended to containers running in the task." (P3 quote); EKS pod-identities.html "maps a role to a service account".
- No Pod Identity on EKS Fargate: CONFIRMED. pod-identities.html "Linux and Windows pods that run on AWS Fargate (Fargate) aren't supported." IRSA DOES work there (EKS fargate.html: "assign them to your Pods using IAM roles for service accounts"); P3 lists this as unread.
- No NetworkPolicy on EKS Fargate: CONFIRMED. EKS cni-network-policy.html "You can't apply the policies to Fargate or Windows nodes." Security groups for pods is still available, so do not read this as "no segmentation".
- No ARM on EKS Fargate: CONFIRMED. EKS fargate.html table "Can run workloads that require Arm processors | No". ARM on ECS Fargate is supported (ECS fargate-tasks-services.html).
- 256 MB overhead: CONFIRMED. EKS fargate-pod-configuration.html "Fargate adds 256 MB to each Pod's memory reservation". So a 1 vCPU/2 GB pod bills 3 GB, 2/4 bills 5 GB.
- ECS native blue/green, linear, canary: CONFIRMED. https://docs.aws.amazon.com/sdk-for-cpp/latest/api/aws-cpp-sdk-ecs/html/class_aws_1_1_e_c_s_1_1_model_1_1_deployment_configuration.html values ROLLING, BLUE_GREEN, LINEAR, CANARY; https://aws.amazon.com/blogs/containers/gradual-deployments-in-amazon-ecs-with-linear-and-canary-strategies/
- Fargate stopTimeout max 120 s: CONFIRMED. https://repost.aws/knowledge-center/fargate-spot-termination-notice "to a maximum of 120 seconds"
- RequestCountPerTarget: SETTLED. https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-cloudwatch-metrics.html "total number of requests received by the target group, divided by the number of healthy targets". It counts requests, not open streams (inference: a 30 s stream is one request and in-flight load is invisible to it).

## Kong
- Latest OSS 3.9.5: CONFIRMED. https://api.github.com/repos/Kong/kong/releases : 3.9.5 published 2026-11-19 (3.9.4 2026-10-12), so OSS 3.9 was still patched last month. Docker Hub not re-checked.
- 3.9 Enterprise EOL dates: conflict is REAL, both read. https://developer.konghq.com/gateway/version-support-policy/ "End of Full Support: 2025-12-12", "End of Sunset Support: 2026-12-12". https://www.konghq.com/blog/product-releases/kong-gateway-enterprise-3-9-eol "The sunset support period will end in January 2027." Use the policy page (maintained table): sunset has ended. P4's "Enterprise 3.9 is EOL" holds either way.
- OSS support/EOL statement for 3.9 or 3.10+ plan: UNSUPPORTED (policy page has none).
- ai-proxy usable without licence in OSS: CONFIRMED (P4 had it open). https://raw.githubusercontent.com/Kong/kong/3.9.1/LICENSE is Apache 2.0 and .../3.9.1/kong/plugins/ai-proxy/handler.lua returns 200.
- Free mode: CONFIRMED with a narrower reading. https://developer.konghq.com/gateway/breaking-changes/ "Free mode is deprecated and will be removed in a future 3.x version of Kong Gateway Enterprise." This is Enterprise, not OSS; it is NOT yet removed. P4's "autoscaling unlicensed 3.10+ is at risk" applies only after removal.

## "Kubernetes only" claims
- Gap a (public IPv4) and gap b (shared task) need EKS: they do not. CONFIRMED (private subnets + NAT; separate services, each with its own task role and SG).
- "Only Kubernetes": PDB, maxSkew DoNotSchedule, preStop, KEDA scalers: UNSUPPORTED as exclusive. P2 says so itself; no ECS-side absence statement was read. Do not publish it as "only on EKS". EKS Fargate also loses some (no DaemonSets, Pod Identity, NetworkPolicy), so "EKS" does not mean one feature set.

## Monthly table (figures from the boss:researcher hand-back, 730 h)
Method: ARM/x86 rates above; ALB 16.43 without LCU; public IPv4 3.65; 2 NAT = 65.70 without GB; EKS 73; EKS Fargate with +1 GB rounding and 4 system pods 0.25/1 GB (my assumption).
| row | L1 | L2 | L3 |
|---|---|---|---|
| ECS now | 89 right (88.7) | 191 conditional | 368 conditional |
| ECS private + NAT | 154 right (154.4) | 254 conditional | 421 conditional |
| EKS Fargate | 291 right (290.9) | 417 conditional | 635 conditional |
| EKS Auto Mode ARM | 303 right (303.2) | 437 WRONG shape, see below | 544 WRONG/UNSUPPORTED |

- "conditional": arithmetic reproduces only with an AVERAGE of 2.72 tasks at L2 and 5.62 at L3. frame.md gives peaks of 4 and 12. The duty cycle is not stated. Held at peak 24x7 the figures are: now 269 / 760, private 327 / 789, EKS Fargate 514 / 1,116 (L2 / L3).
- Auto Mode L2 437 = 4 x m7g.large. A 2 vCPU pod cannot fit a 2 vCPU node once kubelet reserves CPU (ESTIMATE from Kubernetes allocatable behaviour, not re-read). Needs larger nodes; one m7g.xlarge also fits only one such pod.
- Auto Mode L3 544 implies about 2.8 m7g.xlarge (11.2 vCPU raw) for 5.62 average 2-vCPU pods: only one such pod fits per node with system reserve, so about 5.6 nodes, about 920 (ESTIMATE). Peak 12 pods would need more. Use 8-vCPU nodes or smaller pods and recompute. This flips Auto Mode from cheaper than EKS Fargate at L3 to dearer.
- All rows omit LCU, NAT data, logs, control-plane logs and data stores. Say so under the table.

## Hidden assumptions
Duty cycle behind L2/L3; two NAT gateways; system pod count on EKS Fargate; node bin-packing on Auto Mode; no Spot or Savings Plans.

VERDICT: not met. platform-facts.md was absent, so the final wording and table are unchecked. Source claims hold apart from the corrections above; fix the Auto Mode cells and state the duty cycle before use.

## Pass 2 (2026-12-27): platform-facts.md
File read: /Users/keshav/Projects/sage/memory/workflows/wf-20261226-2358-1134/platform-facts.md. Pass 1's "table unchecked" is superseded. No new web reading.

Task-hours basis CONFIRMED: r5/decision-v3.2.md lines 97 and 155 (1,460 / 1,988 / 4,100 h). My "duty cycle not stated" remark is resolved.

| row (recomputed) | L1 | L2 | L3 | verdict |
|---|---|---|---|---|
| A | 88.70 | 190.72 | 368.13 | right |
| B | 154.40 | 253.78 | 420.63 | right |
| C | 290.83 | 417.39 | 635.32 | right |
| D one pod per node | 303.16 | 533.10 | 919.14 | right |
| peak A | 88.70 | 269.01 | 759.57 | right |
| peak B | 154.40 | 327.41 | 788.77 | right |
| peak C | 290.83 | 513.56 | 1,116.16 | right |
| peak D | 303.16 | 703.46 | 1,770.92 | right |
| D two pods per node (sentence under the table) | 303.16 | 351.42 | 544.44 | L2 "437" WRONG: E+1,988 x 0.182784/2+96.73 = 351 |

Correction 1: "D becomes 303 / 437 / 544" -> "303 / 351 / 544" (ESTIMATE, perfect packing).

"Only on EKS" line: WRONG as written for shape C. NetworkPolicy does not work on EKS Fargate (the file's own section 3).
Correction 2: "Only on EKS (EC2 or Auto Mode nodes, not EKS Fargate): Kubernetes NetworkPolicy. On any EKS shape: the Kubernetes API ecosystem."

Gap table: gap a right. Gap b "needs EKS: No" right. Its SG rule list is WRONG by omission: it blocks worker to Kong, and the design sends OpenAI calls only through Kong (ASSUMPTION: the worker makes model calls, e.g. ingest embeddings).
Correction 3: "SGs allow only ALB to kong, kong to api, api to kong, worker to kong (rule set is inference)".

Section wording: 1 right (apart from correction 1); 2 right ("not proof that none exists" is kept); 3 right; 4 right (Kong dates, licence, free mode as in pass 1); 5 right.
Still open: no "Checked by" line yet.

VERDICT: met with 3 corrections (above); apply them before use.
