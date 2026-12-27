EVIDENCE: security on ECS Fargate vs EKS. All pages read 2026-12-27 (most carry no page date). No recommendation.
Method: AWS Knowledge MCP (official AWS text). Claude in Chrome worked; used for one page (NetworkPolicy).
URL prefixes: ECS = https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ ; EKS = https://docs.aws.amazon.com/eks/latest/userguide/

## Identity (load-bearing)
- ECS task role is per task, shared by its containers: "The permissions granted in the IAM role are vended to containers running in the task." ECS task-iam-roles.html
- "Containers are not a security boundary and the use of task IAM roles does not change this." Same page.
- Execution role is for the agent, not app code: "aren't directly accessible by the containers in the task" ECS task_execution_IAM_role.html
- EKS Pod Identity is per service account, so per pod: "Each EKS Pod Identity association maps a role to a service account"; "Amazon EKS sets environment variables in the containers of the pod." EKS pod-identities.html
- Same on EKS: "Containers are not a security boundary, and the use of Pod Identity does not change this. Pods assigned to the same node will share a kernel" EKS pod-identities.html
- IRSA is also bound to a service account: "trust relationship between an IAM role and service account" https://aws.amazon.com/blogs/containers/amazon-eks-pod-identity-a-new-way-for-applications-on-eks-to-obtain-iam-credentials/
- Pod Identity does not work on EKS Fargate: "Linux and Windows pods that run on AWS Fargate (Fargate) aren't supported." EKS pod-identities.html
- ANSWER: on both, identity is per task / per pod, never per container.

## Network
- ECS awsvpc gives each task its own ENI and SG: "associating security group rules for each Amazon ECS task" https://aws.amazon.com/blogs/compute/introducing-cloud-native-networking-for-ecs-containers/
- Service Connect TLS uses AWS Private CA: "Amazon ECS automatically provisions TLS certificates"; TLS 1.3 only; "Only inbound and outbound traffic passing through the Amazon ECS agent is encrypted" ECS service-connect-tls.html
- VPC Lattice with ECS/EKS: UNCONFIRMED (not read).
- NetworkPolicy (VPC CNI): "you can apply the policies to Amazon EC2 Linux nodes only. You can't apply the policies to Fargate or Windows nodes." EKS cni-network-policy.html (via Chrome). Needs CNI 1.21.0+ (same page).
- Default is open: "By default, there are no restrictions in Kubernetes for IP addresses, ports, or connections between any Pods" (same page).
- EKS Auto Mode supports it: "EKS Auto Mode supports: EKS Network Policies." EKS auto-networking.html. Must be switched on (ConfigMap enable-network-policy) https://docs.aws.amazon.com/eks/latest/best-practices/autosecure.html
- Security groups for pods: "to Pods that you deploy to nodes running on many Amazon EC2 instance types and Fargate"; no t-family; EKS security-groups-for-pods.html. The same page header says "Applies to: Linux nodes with Amazon EC2 instances" (docs wording is inconsistent on Fargate).
- Auto Mode SG per pod needs "Kubernetes version 1.36 or later" EKS auto-networking.html

## Secrets
- ECS injects per container: "use the `secrets` container definition parameter" https://docs.aws.amazon.com/sdk-for-kotlin/api/latest/ecs/aws.sdk.kotlin.services.ecs.model/-secret/index.html
- The fetch uses the task-wide execution role (ECS task_execution_IAM_role.html: needed when "the task definition references sensitive data").
- Rotation needs new tasks: "the container will not receive the updated value automatically" ECS secrets-envvar-secrets-manager.html
- Secrets Store CSI / ASCP does not work on EKS Fargate: "ASCP with the Secrets Store CSI is deployed to your EKS cluster as a daemonset. As of today, daemonsets are not supported on Fargate." https://aws.amazon.com/blogs/containers/leverage-aws-secrets-stores-from-eks-fargate-with-external-secrets-operator/ (older blog); "Daemonsets aren't supported on Fargate." EKS fargate.html
- EKS default envelope encryption: "for all Kubernetes API data in EKS clusters running Kubernetes version 1.28 or higher"; "does not apply to data on nodes or EBS volumes." EKS envelope-encryption.html

## Isolation
- ECS Fargate: "Each task running on Fargate has its own isolation boundary and does not share the underlying kernel, CPU resources, memory resources, or elastic network interface with another task." ECS task-iam-roles.html
- EKS Fargate: same per pod: "Each Pod that runs on Fargate has its own compute boundary." EKS fargate.html
- EKS on EC2 / Auto Mode: pods on one node share a kernel (quote under Identity).

## Patch duty
- Fargate: AWS patches the runtime; running tasks are replaced on retirement: "all tasks running on that revision will be stopped by AWS Fargate"; past rate "one to two platform version revisions each month" https://aws.amazon.com/blogs/containers/improving-operational-visibility-with-aws-fargate-task-retirement-notifications/
- You still patch images: "you do need to ensure these are scanned for vulnerabilities and patched" https://aws.amazon.com/blogs/security/cyber-hygiene-and-mas-notice-655/
- Managed node group: AWS publishes AMIs, you apply them: "You can update your EKS managed nodes to the latest versions of the EKS-optimized AMIs" (same blog, older).
- Auto Mode: "14-day maximum lifetime" by default, "up to a maximum of 21 days" https://aws.amazon.com/eks/faqs/
- Auto Mode still leaves you: "Apps and workloads deployed to your cluster. Self-managed add-ons and controllers. Amazon EKS add-ons." EKS auto-upgrade.html
- Kubernetes versions: "standard support ... for the first 14 months", then 12 months extended at "additional cost per cluster hour"; auto-upgrade after that. A new minor "once every four months". EKS kubernetes-versions.html. ECS has no equivalent cluster version (inference, not quoted).

## Audit and detection
- CloudTrail, ECS: "CloudTrail logs show which task the role credentials were vended for." ECS task-iam-roles.html
- CloudTrail, EKS Pod Identity: "Access and event logging is available through AWS CloudTrail" EKS pod-identities.html
- EKS audit logs are opt-in per type: "You can select the exact log types you need"; audit = "record of the individual users, administrators, or system components"; charged CloudWatch rates; "log delivery is best effort." EKS control-plane-logs.html
- GuardDuty: "Runtime Monitoring is available for Amazon EKS resources running on Amazon EC2, Amazon ECS clusters running on Amazon EC2 or AWS Fargate" https://aws.amazon.com/guardduty/faqs
- "doesn't support ... [EKS] running on AWS Fargate" (supports EC2 and Auto Mode) https://docs.aws.amazon.com/guardduty/latest/ug/how-runtime-monitoring-works-eks.html

## Private subnets: what each needs
- ECS Fargate, AWS services without internet: endpoints "ecr.dkr", "ecr.api", "S3 gateway endpoint", "logs", plus Secrets Manager if used https://repost.aws/knowledge-center/ecs-unable-to-pull-secrets
- Public internet (model API): "To run tasks that require internet access in a private subnet, create a NAT gateway." https://repost.aws/knowledge-center/ecs-fargate-tasks-private-subnet
- EKS Fargate is private-only: "only supported on private subnets (with NAT gateway access to AWS services, but not a direct route to an Internet Gateway)" EKS fargate.html
- EKS EC2/Auto private nodes need the same NAT for a public model API (inference from the NAT rule); EKS-specific endpoint list UNCONFIRMED.

## Gap a: tasks have a public IPv4
- Fix on ECS: private subnets, service assignPublicIp DISABLED, NAT gateway for the model API, ALB stays public. Optional endpoints above keep AWS traffic off NAT.
  "deploy them into private subnets and set Assign public IP to TURNED OFF" https://docs.aws.amazon.com/prescriptive-guidance/latest/aws-startup-security-baseline/wkld-10.html
- Cost driver: "a NAT gateway incurs an hourly charge and a per-GB data processing charge" (same page). Prices, and NAT per AZ count: not read.
- Needs EKS: NO.

## Gap b: kong, api, worker share one task (role, network, scaling)
- Fix on ECS: three task definitions and three services (kong, api, worker). Each then has its own:
  role (ECS task-iam-roles.html, per task), ENI and security group (cloud-native networking blog), task count and auto scaling (https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-auto-scaling.html, link only, page not read).
- ALB targets the kong service; api reaches Kong over Service Connect instead of localhost; SGs allow only ALB->kong, kong->api, api->kong.
  (That SG rule set is derived from the per-task SG fact, not a quoted AWS recipe.)
- Encryption of the new network hop: Service Connect TLS (quote under Network). Needs AWS Private CA (price not read) and an infrastructure IAM role (ECS enable-service-connect-tls.html).
- What changes: localhost call becomes a network hop; TLS covers only traffic through the Service Connect agent.
- Needs EKS: NO.

## Gaps
- Not read: VPC Lattice, NAT and Private CA prices, ECS service auto scaling page, upstream kubernetes.io pages, CloudTrail pages for the ECS/EKS APIs, whether IRSA works on EKS Fargate.
- Several sources are older blogs (ASCP on Fargate, patching); check before relying on them as 2026 behavior.
