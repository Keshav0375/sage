EVIDENCE: AWS compute and edge facts, us-east-1 (all pages/files read 2026-12-25)
Price sources: PL = https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<Offer>/current/us-east-1/index.json (publication date given per line). DG = docs.aws.amazon.com developer guide.
Short URL bases: ECSDG = https://docs.aws.amazon.com/AmazonECS/latest/developerguide ; CFDG = https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide

## Fargate, IPv4, NAT
- Fargate ARM vCPU: $0.03238 per vCPU-hour — "AWS Fargate - ARM - vCPU - US East (N. Virginia)" — PL AmazonECS (pub 2026-12-10)
- Fargate ARM memory: $0.00356 per GB-hour — "AWS Fargate - ARM - Memory - US East (N. Virginia)" — PL AmazonECS (pub 2026-12-10)
- Valid memory: 1 vCPU 2-8 GB; 2 vCPU 4-16 GB; 4 vCPU 8-30 GB, 1 GB steps — "1024 (1 vCPU) - ... 2048 (2 GB) ... 8192 (8 GB)", "Between 4096 (4 GB) and 16384 (16 GB)", "Between 8192 (8 GB) and 30720 (30 GB)" — https://docs.aws.amazon.com/cdk/api/v2/docs/aws-cdk-lib.aws_ecs.FargateTaskDefinitionProps.html
- Savings Plan / Spot: "Compute Savings Plan | 1 Year | Up to ~17–26%", "3 Years | Up to ~52%", "Fargate Spot | No commitment | Up to 70%" — https://aws.amazon.com/ecs/pricing/
- Spot interruption: "interrupted with two minutes of notification" — https://docs.aws.amazon.com/cdk/api/v1/docs/@aws-cdk_aws-batch.ComputeResourceType.html
- Public IPv4: $0.005/hour, in use or idle — "$0.005 per In-use public IPv4 address per hour" — PL AmazonVPC (pub 2026-12-14)
- NAT gateway hour: $0.045 — "$0.045 per NAT Gateway Hour" — PL AmazonEC2 (pub 2026-12-24)
- NAT gateway data: $0.045/GB — "$0.045 per GB Data Processed by NAT Gateways" — PL AmazonEC2 (pub 2026-12-24)

## ECS scaling, task stop, deployments
- Target tracking with several metrics: "scale out the service if any ... will scale in only if all" policies are ready — ECSDG/service-autoscaling-targettracking.html
- Metrics ALBRequestCountPerTarget, ECSServiceAverageCPUUtilization, ECSServiceAverageMemoryUtilization are used as ECS target tracking policies — https://docs.aws.amazon.com/solutions/latest/prebid-server-deployment-on-aws/configurations-for-elastic.html
- ALBRequestCountPerTarget limit: "is not supported for the blue/green deployment type" — ECSDG/service-autoscaling-targettracking.html
- Scale-in during deploys: "turns off scale-in processes while Amazon ECS deployments are in progress" (scale-out continues) — same page
- Cooldown default: "a default value of 300" for ECS services, scale-in and scale-out — https://docs.aws.amazon.com/autoscaling/application/userguide/target-tracking-scaling-policy-overview.html
- Scale-in protection: default 2 hours, "maximum of 2880 minutes (48 hours)"; covers "scale-in events from either service auto scaling or deployments" — ECSDG/task-scale-in-protection.html
- Protection blocks rolling deploys: old tasks "will not be terminated until protectionEnabled is cleared or expires"; CloudFormation "3 hour timeout" — same page
- stopTimeout on Fargate: default 30 s, "maximum value for Fargate is 120 seconds" — https://docs.aws.amazon.com/sdk-for-kotlin/api/latest/batch/aws.sdk.kotlin.services.batch.model/-task-container-details/-builder/stop-timeout.html (Batch SDK page); same 120 s: https://aws.amazon.com/blogs/containers/graceful-shutdowns-with-ecs/
- Stop order: deregister, drain for the delay, then SIGTERM, then SIGKILL after stopTimeout — "Only after deregistration completes does the task move to STOPPING. Amazon ECS sends SIGTERM" — https://aws.amazon.com/blogs/dotnet/deploy-blazor-server-applications-on-amazon-ecs-with-aws-fargate/ (AWS blog, not the DG)
- Circuit breaker: rolling-update mechanism with "an option that will automatically roll back a failed deployment" to the last COMPLETED one — ECSDG/deployment-circuit-breaker.html
- Alarm rollback: deployment fails when "a specified CloudWatch alarm has gone into the ALARM state"; rollback optional — ECSDG/deployment-alarm-failure.html
- Native blue/green: "built-in blue/green deployments and deployment lifecycle hooks" — https://aws.amazon.com/about-aws/whats-new/2025/07/amazon-ecs-built-in-blue-green-deployments/

## ALB
- ALB hour: $0.0225 — "$0.0225 per Application LoadBalancer-hour (or partial hour)" — PL AWSELB (pub 2026-12-10)
- LCU price: $0.008 — "$0.008 per used Application load balancer capacity unit-hour" — PL AWSELB (pub 2026-12-10)
- LCU definition (billed on the highest): "25 new connections per second", "3,000 active connections per minute", "1 GB per hour" (IP/container targets), "1,000 rule evaluations per second" (first 10 rules free) — https://aws.amazon.com/elasticloadbalancing/pricing/
- Deregistration delay default: "waits 300 seconds" — https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html
- Deregistration delay range: "The range is 0-3600 seconds." — https://docs.aws.amazon.com/cdk/api/v2/docs/aws-cdk-lib.aws_elasticloadbalancingv2.AddApplicationTargetsProps.html
- In-flight long responses: when the delay ends "the load balancer closes the remaining connections" — Blazor AWS blog above
- Target closing early: "If a deregistering target terminates the connection before the deregistration delay elapses, the client receives a 500-level error" — edit-target-group-attributes.html
- Idle timeout: default "60 seconds", "valid range is 1 through 4000 seconds"; app keep-alive should be larger than it (else 502) — https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-load-balancer-attributes.html

## CloudFront
- Response timeout default: "the default is 30 seconds" — CFDG/DownloadDistValuesOrigin.html
- Max without quota request: "1-120 seconds Request a higher quota" — CFDG/cloudfront-limits.html
- Max with quota: 180 s — "you can request a higher quota increase up to 180 seconds" — https://repost.aws/knowledge-center/cloudfront-custom-origin-response . CONFLICT: the same article says "default value is 120 seconds" (DG and API say 30); DG states no upper figure.
- Timeout is per packet too: waits "after receiving a packet of a response from the origin and before receiving the next packet" — CFDG/DownloadDistValuesOrigin.html
- Response completion timeout (total): "If you don't set a value ... CloudFront doesn't enforce a maximum value" — same page
- No retry for POST: on PUT/PATCH/POST timeout CloudFront "doesn't try again to contact the origin" — same page
- Streaming: with "Transfer-Encoding: chunked", CloudFront returns the object "as the object is received at the edge location" — CFDG/RequestAndResponseBehaviorCustomOrigin.html
- SSE by name: NOT FOUND (only the chunked and per-packet lines above)
- Keep-alive to origin: default 5 s, range "1-300 seconds" — CFDG/cloudfront-limits.html
- Price per GB (US): "$0.085 per GB - first 10 TB / month data transfer out" — PL AmazonCloudFront global file (pub 2026-12-18)
- Price per 10k HTTPS (US): "$0.0100 per 10,000 HTTPS Requests" — same file
- Always free: "1 TB of data transfer out to the internet per month", "10,000,000 HTTP or HTTPS Requests per month" — https://aws.amazon.com/cloudfront/pricing/pay-as-you-go/
- VPC origins: private-subnet ALB, NLB or EC2 as origin; us-east-1 supported "except AZ use1-az3" — CFDG/private-content-vpc-origins.html
- VPC origins price: "There is no additional cost for using VPC origins with CloudFront." — https://docs.aws.amazon.com/whitepapers/latest/aws-best-practices-ddos-resiliency/protecting-your-origin-bp1-bp5.html
- VPC origin quotas: "VPC origins per AWS account | 25"; "Distributions associated with the same VPC origin | 50" — CFDG/cloudfront-limits.html
- VPC origin limits: no "gRPC traffic", no Lambda@Edge origin request/response triggers; the VPC needs an internet gateway — CFDG/private-content-vpc-origins.html
- HTTPS to origin, certificate: ALB may use an ACM certificate; it must cover the Origin domain or the forwarded Host header; "You can't use a self-signed certificate" — CFDG/using-https-cloudfront-to-custom-origin.html

## WAF
- Web ACL: "$5.00 per web ACL created (prorated hourly)" per month — PL awswaf (pub 2026-12-03)
- Rule: "$1.00 per rule created (prorated hourly)" per month — PL awswaf
- Requests: $0.60 per million — "$0.60 per million requests processed (48KB)" — PL awswaf
- Rate-based window: "Valid settings are 60 (1 minute), 120, 300 ..., and 600"; default 300 — https://docs.aws.amazon.com/waf/latest/developerguide/waf-rule-statement-type-rate-based-high-level-settings.html
- Rate-based minimum limit: "The lowest limit setting allowed is 10"; "does not guarantee an exact limit match" — same page

## CloudWatch, snapshot copy, Cognito
- Logs ingest: "$0.50 per GB custom log data ingested in Standard log class" — PL AmazonCloudWatch (pub 2026-12-17)
- Logs storage: "$0.03 per GB-mo of log storage" — same file
- Custom metric: "$0.30 per metric-month for the first 10,000 metrics" — same file
- Alarm: "$0.10 per alarm metric month (standard resolution)"; high resolution $0.30 — same file
- RDS cross-Region snapshot copy: "charged for the data transferred to copy the snapshot data across Regions", plus storage in destination — https://aws.amazon.com/rds/pricing/
- Per GB for that transfer: $0.02 — "Amazon EC2 and Amazon RDS across Regions ... ($0.02/GB out)" (AWS blog, general rate, not snapshot-specific; PL AWSDataTransfer pub 2026-12-16: "$0.02 per GB" to us-west-2, "$0.01 per GB" to us-east-2) — https://aws.amazon.com/blogs/architecture/exploring-data-transfer-costs-for-aws-managed-databases/
- RDS backup storage over free allocation: "$0.095 per additional GB-month" — PL AmazonRDS (pub 2026-12-18)
- Cognito price per MAU: Lite $0.0055 (tier 1), Essentials $0.015, Plus $0.020 — "Cognito Essentials us-east-1 tier 1 pricing" — usage types USE1-CognitoLiteMAU / EssentialsMAU / PlusMAU — PL AmazonCognito (pub 2026-11-19)
- Cognito free: "10,000 monthly active user (MAU) per month per account or per AWS organization" (Lite, Essentials; does not expire; none for Plus; SAML/OIDC only 50) — https://aws.amazon.com/cognito/pricing/

## Account plans
- Free plan end: "ends after six months or when your credits are fully used - whichever occurs first" — https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html
- Then: "your account closes automatically, and you lose access to your resources and data. AWS retains your content for 90 days before permanently deleting" — same page
- Production: "Paid account plan is for customers who are ready to build production applications"; it "doesn't close when credits are depleted" — same page
- Free plan also lacks some services, e.g. "Savings Plans, Reserved Instances" — same page

## NOT FOUND
- CloudFront behaviour for SSE (text/event-stream) by name.
- CloudFront maximum with quota in the Developer Guide (180 s is from re:Post only, which misstates the default).
- A snapshot-copy-specific per-GB price on the RDS price page ($0.02 is the general RDS inter-Region rate).
- ECS Developer Guide statement of the full deregister/SIGTERM/SIGKILL order (order comes from AWS blogs).

Improvements (design): set ALB idle timeout and CloudFront response timeout above the longest silent gap, or send SSE heartbeats; size deregistration delay to the longest response (it happens before SIGTERM); use the Paid plan.
Gaps: AWS Backup copy rates and CloudFront flat-rate plans not examined.
