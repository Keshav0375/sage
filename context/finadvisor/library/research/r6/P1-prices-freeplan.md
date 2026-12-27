# P1 prices, free plan, create/destroy times (us-east-1)

EVIDENCE. Read 2026-12-26/27 unless noted; pages show no "last updated" date. Access: WebFetch, AWS Knowledge MCP search,
Chrome (EKS page text, Fargate Spot tables). No javascript_tool. EC2 rates come from the JSON behind the AWS EC2 pricing page
(b0.p.awsstatic.com). "r5b" = reused from r5b/A1A2-aws-docs.md (AWS Price List API, read 2026-12-13, not re-checked).

URLs: [EKS] https://aws.amazon.com/eks/pricing/ [FG] https://aws.amazon.com/fargate/pricing/ [ECS] https://aws.amazon.com/ecs/pricing/
[VPC] https://aws.amazon.com/vpc/pricing/ [PL] https://aws.amazon.com/privatelink/pricing/ [ELB] https://aws.amazon.com/elasticloadbalancing/pricing/
[EC2] https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US%20East%20%28N.%20Virginia%29/Linux/index.json

## Unit prices
| item | unit | price USD | source | read |
|---|---|---|---|---|
| EKS control plane, standard support | cluster-h | 0.10 | EKS | 12-27 |
| EKS control plane, extended support | cluster-h | 0.60 | EKS | 12-27 |
| EKS Provisioned Control Plane XL/2XL/4XL/8XL (on top) | cluster-h | 1.65/3.40/6.90/13.90 | EKS | 12-27 |
| EKS Auto Mode fee | per instance, per s (1 min min) | varies by type, on top of EC2 | EKS | 12-27 |
| Auto Mode fee m7g.large / c7g.large / c7g.xlarge | h | ~0.0098 / ~0.0087 / ~0.0174 ESTIMATE (12%) | derived, see below | 12-27 |
| Auto Mode fee m7g.xlarge | h | UNCONFIRMED | - | - |
| EC2 m7g.large | h | 0.0816 | EC2 | 12-27 |
| EC2 c7g.large | h | 0.0725 | EC2 | 12-27 |
| EC2 c7g.xlarge | h | 0.1450 | EC2 | 12-27 |
| EC2 m7g.xlarge | h | UNCONFIRMED (not found in page chunks) | EC2 | 12-27 |
| Fargate Linux ARM (ECS) | vCPU-h / GB-h | 0.03238 / 0.00356 | FG (per-second x3600) | 12-27 |
| Fargate Linux x86 (ECS; EKS pods) | vCPU-h / GB-h | 0.04048 / 0.004445 | FG | 12-27 |
| Fargate Spot x86 (ECS only) | vCPU-h / GB-h | 0.01255888 / 0.00137906 | FG (Chrome; price moves) | 12-27 |
| Fargate Spot ARM (ECS only) | vCPU-h / GB-h | 0.01004586 / 0.00110449 | FG (Chrome; price moves) | 12-27 |
| ECS control plane | - | 0 | ECS | 12-27 |
| ECS Managed Instances fee | per instance, per s | varies; m7g/c7g rate UNCONFIRMED | ECS | 12-27 |
| NAT gateway (Ohio example; us-east-1 row not shown) | h / GB | 0.045 / 0.045 | VPC | 12-27 |
| Regional NAT gateway (Ohio example) | per AZ-h / GB | 0.045 / 0.045 | VPC | 12-27 |
| Interface VPC endpoint | per AZ(ENI)-h / GB (first 1 PB) | 0.01 / 0.01 | PL + r5b | 12-27 |
| S3 gateway endpoint | - | 0 | https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html | 12-27 |
| ALB (worked example) | h / LCU-h | 0.0225 / 0.008 | ELB | 12-27 |
| NLB (worked example) | h / NLCU-h | 0.0225 / 0.006 | ELB | 12-27 |
| Public IPv4, in use or idle | address-h | 0.005 | VPC | 12-27 |
| EBS gp3 | GB-month | UNCONFIRMED (page example says "a region that charges $0.08") | https://aws.amazon.com/ebs/pricing/ | 12-27 |
| ECR private storage | GB-month | 0.10 | r5b price list | 12-13 |

## Facts
- Version support: "under standard support for the first 14 months", then "extended support for the next 12 months". [EKS]
- Auto Mode: "management fee that varies based on the EC2 instance type launched", "in addition to the Amazon EC2 instance price", independent of purchase option. The page's examples (Oregon) are exactly 12% of EC2 (c6a.2xlarge 0.03672/0.306). Applying 12% to m7g/c7g is an ESTIMATE. [EKS]
- EKS on Fargate has no separate rate: vCPU and memory, "A minimum charge of one minute applies" [EKS].
- ARM NOT supported on EKS Fargate: "Windows Operating System and ARM CPU Architecture are currently only available for Amazon ECS." [FG]; table "Can run workloads that require Arm processors: No" https://docs.aws.amazon.com/eks/latest/userguide/fargate.html
- EKS Fargate limits (same doc): "Daemonsets aren't supported"; "Amazon EKS doesn't support Fargate Spot"; no privileged pods, HostPort/HostNetwork, GPUs, EBS volumes; "only supported on private subnets (with NAT gateway access to AWS services...)", or private-cluster endpoints; ALB/NLB "with IP targets only".

## Secure private networking: what is truly required
EKS without internet egress, https://docs.aws.amazon.com/eks/latest/userguide/private-clusters.html
- Required: "endpoint private access enabled"; images from a registry in the VPC (ecr.api + ecr.dkr interface, s3 gateway).
- Per feature used: sts (+ oidc-eks) for IRSA or eks-auth for Pod Identity; logs (CloudWatch); ec2 (EKS optimized AMI); elasticloadbalancing (load balancer controller); eks; acm (certificate discovery); autoscaling (Cluster Autoscaler); xray/ssm optional.
- With NAT instead of endpoints: endpoints not required (that doc covers only the no-egress case).
ECS Fargate, https://docs.aws.amazon.com/AmazonECS/latest/developerguide/vpc-endpoints.html
- "Tasks using Fargate don't require the interface VPC endpoints for Amazon ECS". Needed without egress: ECR (+ S3 gateway), Secrets Manager if used, CloudWatch Logs if used.
- Both: calls to services outside AWS (an external LLM API) still need internet egress, so NAT or a public IP (inference, not a quoted line).

## Free plan
- "Free account plans don't include access to AWS services and features that could possibly deplete your credits, or hardware purchases." Examples: Savings Plans, Reserved Instances, some Marketplace. EKS/ECS/Fargate not named. https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html
- EKS: ALLOWED, paid from credits. "Use credits to access features in both Free and Paid plans." https://aws.amazon.com/pm/eks/ (marketing page). Same page: ECR likewise; free-plan EC2 types are "T3.micro, T3.small, T4g.micro, T4g.small, C7i-flex.large, M7i-flex.large" (so m7g/c7g are not in that list; whether EKS Auto Mode works on the free plan is UNCONFIRMED).
- ECS and Fargate: no explicit statement read (docs silent); UNCONFIRMED. The list of eligible services is at https://aws.amazon.com/free/ (did not render in r5b).
- Plan: $100 credits + up to $100; ends at 6 months or when credits are used; account then closes (billing doc above).

## Create and destroy time
- EKS (official, rough): "Wait for cluster creation (this typically takes 15-20 minutes)" (eksctl, cluster plus nodes) https://docs.aws.amazon.com/eks/latest/eksctl/tutorial.html ; "Creating a cluster can take up to 10 minutes" https://aws.amazon.com/blogs/containers/managing-kubernetes-control-plane-events-in-amazon-eks/ (AWS blog, date not read).
- EKS delete duration and ECS service create/delete duration: UNCONFIRMED (no official statement found). No measured figures gathered.
- Terraform default timeouts (limits, not durations), hashicorp/terraform-provider-aws main, website/docs/r/*:
  eks_cluster create 30m, update 60m, delete 15m; eks_node_group 60m/60m/60m; eks_fargate_profile create 10m, delete 10m; ecs_service 20m/20m/20m.
  Base URL: https://github.com/hashicorp/terraform-provider-aws/tree/main/website/docs/r
