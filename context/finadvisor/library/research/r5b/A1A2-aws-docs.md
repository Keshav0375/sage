workflow: wf-20261213-1421-3a8e  step: research-aws  attempt: 1
# A1/A2 AWS official docs: free plan, service map, demo cost ESTIMATE
Read date for every fact: 2026-12-13. The pages showed no "last updated" date unless one is noted. Sources: aws.amazon.com pricing/FAQ pages and docs.aws.amazon.com, read through WebFetch and the AWS Knowledge MCP. Pricing pages often show their rates only inside worked examples. Where that is the case it is marked "(example rate)".

EVIDENCE

## A1 Free Tier / free plan (new accounts)
- New accounts get $100 in credits at signup and can earn up to $100 more — "When you create a new AWS Free Tier account, you get $100 in credits immediately" — https://aws.amazon.com/free/
- The free plan account closes at 6 months or when the credits run out — "The account closes on its own 6 months after you open it or when your credits run out, whichever comes first." — https://aws.amazon.com/free/
- On the free plan there are no charges unless you upgrade — "No charges incurred unless you upgrade to a Paid plan or activate paid-only services." — https://aws.amazon.com/free/
- The free plan restricts some services — "Your Free plan is limited from accessing a subset of AWS services and offerings that would immediately consume the entire Free Tier credit amount or require hardware purchases ... ineligible for other promotional credits ... These limitations are removed by upgrading to a Paid plan" — https://aws.amazon.com/free/free-tier-faqs/ (Q10)
- The new model applies to accounts created after 2025-07-15 — "Starting July 15, 2025, new AWS customers will receive up to $200 in AWS Free Tier credits ... The free plan will be available for 6 months after account creation." — https://aws.amazon.com/secrets-manager/pricing/
- The old 12-month RDS free tier (750 h, 20 GB gp2) applies only to accounts created before 2025-07-15 — https://aws.amazon.com/rds/pricing/
- CONFLICT: the /free page says both "access to over 90 services" and "Limited to select services only". The exact excluded list was not found.
- CloudFront flat-rate plans are not available on Free Tier — "Your account is using AWS Free Tier" (ineligible) — https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html

## Service map (GCP -> AWS)
| GCP | AWS option 1 | AWS option 2 | Limit that matters |
|---|---|---|---|
| Cloud Run (backend SSE, Kong, Next.js, worker) | ECS Fargate (ARM) behind an ALB, or ECS Express Mode | Lambda + function URL streaming | App Runner is CLOSED to new customers. Lambda streams natively on Node only; Python needs the Web Adapter. API GW streaming works on REST APIs only. |
| Cloud SQL PG16 + pgvector | Aurora Serverless v2 PG (scale to 0) | RDS PostgreSQL db.t4g.micro | Aurora takes under 15 s to resume (blog). RDS has pgvector 0.8.1 on PG 17.8. |
| Identity Platform multi-tenancy | Cognito: one pool, tenant custom attribute/groups, or an app client per tenant | Cognito pool per tenant | 10k MAU free on Lite/Essentials |
| GCS | S3 | - | - |
| BigQuery + dbt | Athena + Glue + dbt-athena | Redshift Serverless (4 RPU min) | Athena bills a 10 MB minimum per query |
| Secret Manager | SSM Parameter Store Standard (free) | Secrets Manager $0.40/secret | - |
| Cloud Armor + external LB | ALB + WAF web ACL | - | ALB idle timeout is 60 s by default and can be raised to 4000 s |
| Cloud Trace/Monitoring/Logging | CloudWatch Logs/Metrics + X-Ray (ADOT) | - | 5 GB logs and 100k traces free |
| Model Armor | Bedrock Guardrails | - | $0.15 per 1k text units (content filter) |
| Budget alerts | AWS Budgets + Cost Anomaly Detection | - | Budgets free, CAD free |
| Artifact Registry | ECR private | - | 500 MB free for 1 year |
| (none) | no NAT: public subnets + public IP on tasks, or VPC endpoints | NAT GW | NAT $0.045/h |

## Confirms
- App Runner is closed to new customers, and AWS points to ECS Express Mode instead — "AWS App Runner is no longer open to new customers ... We recommend that customers explore Amazon Elastic Container Service (Amazon ECS) Express Mode ... There is no additional charge for using Amazon ECS Express Mode." — https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html (the close date was 2026-04-30 per the relnotes banner)
- ALB idle timeout — "By default, Elastic Load Balancing sets the idle timeout value for your load balancer to 60 seconds ... The valid range is 1 through 4000 seconds." "Application Load Balancers do not support HTTP/2 PING frames. These do not reset the connection idle timeout." — https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-load-balancer-attributes.html
- Aurora Serverless v2 scales to 0 ACU — "Aurora serverless writers and readers can scale all the way down to zero ACUs"; the auto-pause timeout is "minimum interval ... 300 seconds ... maximum ... 86,400 seconds" — https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-serverless-v2-auto-pause.html
- Aurora resume latency — "It takes less than 15 seconds to resume so we recommend that you adjust the client timeout settings ... longer than 15 seconds" — https://aws.amazon.com/blogs/database/introducing-scaling-to-0-capacity-with-amazon-aurora-serverless-v2/ (AWS blog, not the user guide)
- RDS PG 17.8 ships pgvector 0.8.1 — "The `pgvector` extension was updated to version 0.8.1." — https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-versions.html
- Aurora PG 17.4+ and 16.8+ support pgvector 0.8.0 — https://aws.amazon.com/blogs/database/running-pgvector-in-production-on-amazon-aurora-postgresql/
- API Gateway response streaming — "Response streaming is only supported for REST APIs." "You can stream your response for up to 15 minutes." "For Regional or private endpoints, the [idle] timeout is 5 minutes. For edge-optimized endpoints, the timeout is 30 seconds." — https://docs.aws.amazon.com/apigateway/latest/developerguide/response-transfer-mode.html
- Lambda streaming — "response streaming functions can return payloads up to 200 MB"; "Lambda supports response streaming on Node.js managed runtimes. For other languages, including Python, you can use a custom runtime ... or use the Lambda Web Adapter."; "Customers are billed for the full function duration" — https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html
- Cognito pool per tenant — "provides maximum isolation ... The development and operation effort to use this approach is high." — https://docs.aws.amazon.com/cognito/latest/developerguide/bp_user-pool-based-multi-tenancy.html. The bridge pattern uses one pool with an app client per tenant plus groups and custom attributes — https://aws.amazon.com/blogs/security/saas-authentication-identity-management-with-amazon-cognito-user-pools/
- Cost Anomaly Detection "comes at no cost to our customers" — https://aws.amazon.com/blogs/aws-cloud-financial-management/announcing-general-availability-of-aws-cost-anomaly-detection/. It needs "10 days of historical service usage data" and up to 24 h to detect — https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html

## Contradicts
- The design cannot use App Runner (see above).
- API Gateway HTTP API cannot stream. Only REST APIs can stream, and the 29 s default integration timeout applies to non-streaming calls — "The default integration timeout quota for API Gateway APIs is 29 seconds" — https://repost.aws/knowledge-center/api-gateway-timeout-limit
- Under the new free plan, the 12-month RDS 750 h micro free tier no longer applies (rds/pricing).

## Limits / unit prices (us-east-1 unless noted)
- Fargate Linux ARM: $0.03238/vCPU-h and $0.00356/GB-h. x86: $0.040478 and $0.004446. 20 GB ephemeral storage included. 1-minute minimum. — https://aws.amazon.com/fargate/pricing/ (per-second rates converted)
- ALB: "$0.0225" per hour, "$0.008 per LCU" (example rate). Free tier: "750 hours per month ... 15 LCUs" (legacy new-customer tier). — https://aws.amazon.com/elasticloadbalancing/pricing/
- NAT GW: "$0.045 per hour" + $0.045/GB (Ohio example). Public IPv4: $0.005/h per address, all commercial regions. — https://aws.amazon.com/vpc/pricing/
- Aurora Serverless Standard: "$0.12 per ACU-hour", storage "$0.10 per GB-month" (example rate) — https://aws.amazon.com/rds/aurora/pricing/
- RDS PG T4g/T3 CPU credits: "$0.075 per vCPU-Hour". The instance hourly price was not on the page. — https://aws.amazon.com/rds/postgresql/pricing/
- Cognito: 10,000 MAU free per month on Lite/Essentials, and this "does not automatically expire". Essentials "$0.015" per MAU. Plus "$0.020" with no free tier. 50 MAU free for SAML/OIDC. — https://aws.amazon.com/cognito/pricing/
- WAF: "$5.00 per month" per web ACL, "$1.00" per rule or managed rule group, "$0.60 per 1 million requests" (valid through 2027-01-31; the model changes on 2027-02-01). Bot Control is $10/month extra. — https://aws.amazon.com/waf/pricing/
- Bedrock Guardrails: content filters and denied topics "$0.15 per 1,000 text units". PII and contextual grounding "$0.10". "A text unit can contain up to 1000 characters." — https://aws.amazon.com/bedrock/pricing/
- CloudWatch free per month: "5 GB Data (ingestion, archive storage, and data scanned by Logs Insights queries)", 10 custom metrics, 10 alarms, 3 dashboards, and X-Ray's first 100,000 traces recorded. Ingestion is $0.50/GB and custom metrics are $0.30/metric (example rates). — https://aws.amazon.com/cloudwatch/pricing/
- Secrets Manager: "$0.40 / secret / month" and "$0.05/10,000 calls" (example rate) — https://aws.amazon.com/secrets-manager/pricing/
- SSM Parameter Store Standard: storage "No additional charge", API free at standard throughput. Advanced parameters $0.05 each. — https://aws.amazon.com/systems-manager/pricing/
- Athena: "$5/TB" (example rate) with a "10 MB minimum per query" — https://aws.amazon.com/athena/pricing/
- Redshift Serverless: the minimum is 4 RPU at "$0.375/RPU-hour" with a "60-second minimum" per query. Idle time is not billed (billing follows workload). — https://aws.amazon.com/blogs/big-data/amazon-redshift-serverless-at-4-rpus-high-value-analytics-at-low-cost/
- Budgets: "first two action-enabled budgets are free"; "monitor and receive notifications on your budgets free of charge"; each extra action-enabled budget is $0.10/day — https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/
- ECR: "500 MB per month of storage for your private repositories for one year". The private per-GB price was not shown (public is $0.10/GB). — https://aws.amazon.com/ecr/pricing/

## Vendor recommends
- Migrate from App Runner to ECS Express Mode, which builds Fargate + ALB + auto scaling in one API call (apprunner availability page).
- Send at least 1 byte before each idle timeout elapses, and set the app idle timeout higher than the ALB's (ALB attributes page). For SSE, send heartbeats more often than every 60 s or raise the timeout.
- Set client connect timeouts above 15 s and add retry logic when using Aurora auto-pause (Aurora blog).
- For Cognito, AWS recommends pool-per-tenant only when isolation matters most. Otherwise use a shared pool with groups and custom attributes, or an app client per tenant.

## Changes
- App Runner closed to new customers (2026-04-30).
- The Free Tier moved to a credit-based free plan for accounts created after 2025-07-15.
- WAF pricing model changes on 2027-02-01.
- Cognito's legacy 50k Lite free tier applies only to pools created on or before 2024-11-22.

## ESTIMATE (demo month, us-east-1, 8 h/day x 20 days = 160 h active; ARM Fargate; destroy between sessions)
Assumed sizing: backend 0.5 vCPU/1 GB, Kong 0.25/0.5, frontend 0.25/0.5, worker 0.25/0.5. That totals 1.25 vCPU and 2.5 GB.
| Item | Unit price used | 160 h (destroy when idle) | 730 h (left up 24/7) |
|---|---|---|---|
| Fargate vCPU | $0.03238/vCPU-h | $6.5 | $29.5 |
| Fargate memory | $0.00356/GB-h | $1.4 | $6.5 |
| ALB | $0.0225/h + ~1 LCU $0.008/h | $4.9 | $22.3 |
| Public IPv4 (~4 tasks + 2 ALB = 6) | $0.005/h each | $4.8 | $21.9 |
| Aurora SLv2 (0.5 ACU active, 0 when paused) + 2 GB | $0.12/ACU-h, $0.10/GB-mo | $9.8 | $9.8 if it auto-pauses / $44 at 0.5 ACU always |
| WAF (1 ACL + 3 managed groups, <1M req) | $5 + $1 each, hourly prorated | $1.8 | $8.6 |
| NAT GW (AVOID) | $0.045/h | $0 (not used) | $0 ($32.9 if used) |
| Cognito | 10k MAU free | $0 | $0 |
| Secrets (5 in Secrets Manager; $0 on SSM Standard) | $0.40/secret-mo | $2 | $2 |
| CloudWatch logs/metrics/X-Ray | inside the free tier | $0 | $0-3 |
| Bedrock Guardrails (2k calls x 2 units x 2 policies) | $0.15/1k units | $1.2 | $1.2 |
| Athena + Glue + S3 | $5/TB, 10 MB minimum | <$1 | <$1 |
| ECR (~2 GB) | ~$0.10/GB (UNCONFIRMED private) | $0.2 | $0.2 |
| **Total** | | **~$33** | **~$103-138** |
LLM and embedding token costs are not included. All of this is drawn from the free plan credits first ($100-200).
Idle after `terraform destroy`: the S3 state bucket (cents), ECR images if kept outside Terraform (~$0.2), a Route53 hosted zone if used ($0.50/month, UNCONFIRMED: not read), Secrets Manager secrets in their recovery window, and CloudWatch log groups if they are not managed by Terraform. Realistic total: under $1/month.
eu-west-2 delta: not read (UNCONFIRMED). It is typically higher than us-east-1.

Improvements:
- Use ECS Fargate (ARM), or ECS Express Mode, behind an ALB, not App Runner. Set the ALB idle timeout to about 300 s and send SSE heartbeats every 15-30 s.
- Use Aurora Serverless v2 with min 0 ACU so it costs nothing when idle, and set client connect timeouts above 15 s. RDS t4g.micro is the alternative if a predictable price is wanted.
- Skip NAT. Put tasks in public subnets with security groups (public IPv4 costs $0.005/h each), or use VPC endpoints.
- Use SSM Parameter Store Standard instead of Secrets Manager to save about $2/month.
- Use Athena + dbt-athena, not Redshift Serverless.
- Use one Cognito pool with a tenant_id custom attribute and groups. This replaces Identity Platform tenants.

Gaps / UNCONFIRMED:
- RDS db.t4g.micro hourly price and gp3 price (pricing table did not render). Free-plan eligibility of RDS and Aurora.
- The exact list of services excluded on the free plan.
- Interface VPC endpoint hourly price. us-east-1 NAT rate (only the Ohio example was shown). Route53 price.
- The Aurora resume time (<15 s) comes from the AWS blog, not the user guide.
- Several prices are worked-example rates, not table rates.
- eu-west-2 deltas were not read.
- I did not read the FinAdvisor terraform/*.tf or 11-tech-stack.md. I used the component list from the brief.

## Gap-fill (read 2026-12-13)
Prices below come from the AWS Price List API (https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<svc>/current/us-east-1/index.json) and are table rates. publicationDate: RDS 2026-12-11; ECR, SecretsManager, XRay, VPC 2026-12-10.
### Free plan
- The free plan expires at 6 months or when credits run out. After that, access is lost, there is a 90-day window to upgrade, and then the account is deleted — "After expiry of the Free Plan Period, you will no longer be able to access your Free Plan account ... upgrade ... within 90 days ... After 90 days, AWS will permanently close your account and delete the content and resources" — https://aws.amazon.com/free/terms/ (Last Updated July 9, 2025)
- Free Tier credits expire 12 months after the account is opened — "Free Tier Credits expire twelve months from the date you opened your account." — same page
- Restricted services are given only as examples; no full list was found — "Free account plans don't include access to AWS services and features that could possibly deplete your credits, or hardware purchases. Some service examples include Savings Plans, Reserved Instances, and certain AWS Marketplace offers" — https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html. The same page says plans auto-upgrade to paid "if you join AWS Organizations, set up an AWS Control Tower landing zone ..."
- Remaining credits carry over on upgrade — "Any remaining credits from your free account plan are automatically applied to future AWS bills." — same page
- RDS/Aurora availability on the free plan: still UNCONFIRMED. The FAQ and billing guide are silent; both point to the /free list, which did not render a service list.
### us-east-1 table rates
- RDS PG Single-AZ: "$ 0.016 per RDS db.t4g.micro Single-AZ instance hour"; "$ 0.032 per RDS db.t4g.small Single-AZ instance hour". gp3: "$0.115 per GB-month of provisioned GP3 storage running PostgreSQL" (AmazonRDS price list)
- Aurora PG Serverless v2 IO-Optimized: "USD 0.16 per Aurora Capacity Unit hour". The price list also shows "$0.06 per Aurora Capacity Unit hour running Amazon Aurora PostgreSQL Serverless", which is likely v1. The v2 Standard row was not isolated, so I keep $0.12 from the pricing page example (UNCONFIRMED as a table rate).
- Public IPv4: "$0.005 per In-use public IPv4 address per hour" (idle addresses are the same) (AmazonVPC)
- Interface VPC endpoint: "$0.01 per VPC Endpoint Hour" per ENI/AZ, plus "$0.01 per GB for upto 1 PB" (AmazonVPC). The pricing page notes "Each partial VPC endpoint-hour consumed is billed as a full hour." — https://aws.amazon.com/privatelink/pricing/
- Route53: "$0.50 per hosted zone per month for the first 25 hosted zones"; "a hosted zone that is deleted within 12 hours of creation is not charged" — https://aws.amazon.com/route53/pricing/
- ECR: "$0.10 per GB-month of data storage" (AmazonECR)
- Secrets Manager: "$0.40 per Secret"; "$0.05 per 10000 API Requests" (AWSSecretsManager)
- CloudWatch Logs: "$0.50 per GB custom log data ingested in Standard log class"; "$0.03 per GB-mo of log storage" (AmazonCloudWatch)
- X-Ray: traces stored "$0.0000050000" per trace (100,000 free); traces accessed $0.0000005 (1M free) (AWSXRay)
- Transaction Search spans: "$0.00000075 per spans indexed" ($0.75 per million). The price list has no explicit row for span ingestion via Application Signals; Application Signals is "$0.35 per GB ... first 10TB" (AmazonCloudWatch)

### ESTIMATE changes
- The Fargate, public IPv4, Secrets and ECR rates were already table rates and are unchanged. The ALB, WAF and Aurora rates are still pricing-page rates.
- New option: RDS db.t4g.micro + 20 GB gp3 costs 160 h x $0.016 + $2.30 = **$4.9** for 160 h, or 730 h x $0.016 + $2.30 = **$14.0** left up 24/7. This is cheaper than Aurora at 0.5 ACU kept up ($44), but it does not auto-pause. Stop it or destroy it when idle.
- Idle after destroy: a Route53 zone costs $0.50/month if kept. ECR costs $0.10/GB-month.
- Revised totals: about $28 for 160 h with RDS micro instead of Aurora. About $100-130 if everything is left up 24/7.

## GCP terraform inventory (origin/main)
Source: the local origin/main ref, f3a4ede (2026-11-27), read-only. I did not run `git fetch`, so newer remote commits are not included.
| file | GCP resources / providers / backends | AWS replacement | notes |
|---|---|---|---|
| terraform/main.tf | provider hashicorp/google; backend "gcs" | provider hashicorp/aws; backend "s3" (use_lockfile) | the state bucket stays after destroy |
| terraform/cloud_run.tf | 3x google_cloud_run_v2_service | aws_ecs_cluster, aws_ecs_task_definition, aws_ecs_service (Fargate ARM) + aws_lb, aws_lb_target_group, aws_lb_listener | App Runner is closed to new customers. ALB idle timeout ~300 s for SSE |
| terraform/cloud_sql.tf | 2x google_sql_database_instance, 2x google_sql_database, 2x google_sql_user, 2x random_password, 1x google_secret_manager_secret_version | aws_db_instance (db.t4g.micro PG17 + pgvector 0.8.1) or aws_rds_cluster serverless v2 (min 0 ACU) | 2 instances on GCP. Check whether both are needed for the demo |
| terraform/cloud_storage.tf | 2x google_storage_bucket | aws_s3_bucket (+ public access block, encryption) | - |
| terraform/secrets.tf | 6x google_secret_manager_secret | aws_ssm_parameter SecureString (free) or aws_secretsmanager_secret ($0.40 each, $2.40/month for 6) | - |
| terraform/iam.tf | 2x google_service_account, 4x google_project_iam_member, 2x google_cloud_run_v2_service_iam_member | aws_iam_role (task + execution roles) and aws_iam_role_policy | Cloud Run invoker IAM becomes ALB/SG + Cognito auth |
| terraform/artifact_registry.tf | 1x google_artifact_registry_repository | aws_ecr_repository (+ lifecycle policy) | $0.10/GB-month |
| terraform/edge/main.tf + versions.tf | google_compute_network, google_compute_subnetwork, 2x google_dns_managed_zone, 2x google_dns_record_set; backend "gcs" | aws_vpc + public subnets (no NAT), aws_route53_zone, aws_route53_record; backend s3 | Route53 costs $0.50/zone-month. Add aws_wafv2_web_acl + association here |
| outputs.tf, variables.tf | (no resources) | rewrite | - |
These are not in Terraform on main and need new resources: Cognito (Identity Platform), WAF (Cloud Armor), Budgets, Bedrock Guardrails (Model Armor), Athena/Glue (BigQuery), CloudWatch log groups.

### backend/ GCP-specific hits (`git grep` on origin/main)
- pii: backend/src/pii/redactor.py:7 `from google.cloud import dlp_v2`. This is Cloud DLP, which is not in my service map. AWS options are Comprehend PII detection or the Bedrock Guardrails PII filter ($0.10 per 1k text units). UNCONFIRMED: I did not research these.
- lifecycle: backend/src/lifecycle/bq_probe.py:4-5 is the BigQuery time-travel erasure probe. It moves to Athena/S3 (Iceberg time travel or S3 versioning); the erasure ADR needs rework.
- scripts: backend/scripts/spike_bigquery_time_travel.py:5,8,18,59,217 (BigQuery spike)
- tests: test_bq_probe.py:59; test_spike_bigquery_time_travel.py:12,15,16,377,396,397; test_bigquery_time_travel_live.py:4,21; fixtures/bigquery/*.json
- config: backend/pyproject.toml:55 `"google.cloud.*"` (mypy override)
- There are no hits for firebase, secretmanager or storage.Client in backend/.
