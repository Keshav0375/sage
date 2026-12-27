# EVIDENCE: scaling and rollout, ECS Fargate vs EKS

All read 2026-12-27; page dates were not shown unless given. AWS facts: AWS documentation MCP. Other pages: WebFetch (attempt 2; a small model extracts the quotes). Chrome connected in attempt 1 but no page text was read through it (javascript_tool was refused).

## ECS autoscaling
- Target tracking; scale-out fast, scale-in gradual — "the service scales out proportionally to the metric as fast as it can, but scales in more gradually." https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-autoscaling-targettracking.html
- Scale-in is off during deployments — "Application Auto Scaling turns off scale-in processes while Amazon ECS deployments are in progress." (same URL)
- ALBRequestCountPerTarget target is per minute — "the optimal average request count per target during any one-minute interval." https://docs.aws.amazon.com/autoscaling/application/APIReference/API_TargetTrackingScalingPolicyConfiguration.html
- High-resolution 20 s metrics for CPU and memory only (2026-06) — "reducing it from 363 seconds to 86 seconds" (scale-out trigger, AWS benchmark); "from 386 seconds to 109 seconds" (trigger plus new tasks). https://aws.amazon.com/about-aws/whats-new/2026/06/amazon-ecs-faster-autoscaling/
- Predictive and scheduled scaling exist — "predictive scaling for recurring traffic patterns, scheduled scaling for planned events" (same URL)
- Custom metrics — "You can customize a metric... CustomizedMetricSpecification" (TargetTrackingScalingPolicyConfiguration URL above; quote: "You can specify either a predefined metric or a customized metric.")
- Cooldowns are ScaleInCooldown / ScaleOutCooldown (same URL). Default values: UNCONFIRMED.
- What ALBRequestCountPerTarget counts for a 30 s stream: UNCONFIRMED (RequestCountPerTarget definition not read).
- Built-in in-flight request or open-stream scaling signal: UNCONFIRMED.

## Kubernetes autoscaling
- HPA sync period — "the default interval is 15 seconds" https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/
- Per-pod custom, object and external metrics (autoscaling/v2) — "For object metrics and external metrics, a single metric is fetched" (same URL)
- Scale-down stabilization — "For scaling down the stabilization window is 300 seconds" (same URL)
- Scale-up is immediate — "4 pods or a 100% of the currently running replicas may at most be added every 15 seconds" (same URL)
- HPA scale to zero, Beta since v1.37, on by default, object/external metrics only — "It is not available for resource metrics" (same URL)
- KEDA (docs 2.21) scale to zero — "KEDA can scale the deployment to zero." It does 0<->1; HPA does the rest — "the built-in HPA controller will handle all the autoscaling." https://keda.sh/docs/latest/concepts/scaling-deployments/
- KEDA cooldownPeriod and pollingInterval defaults, scaler list: UNCONFIRMED.
- EKS Auto Mode is managed Karpenter — "you do not need to manage the deployment, scaling, and upgrade of the Karpenter pods themselves." https://docs.aws.amazon.com/eks/latest/best-practices/automode.html
- Auto Mode fee and node rotation — "management fee in addition to underlying EC2 instance cost"; "21-day maximum node lifetime" https://docs.aws.amazon.com/eks/latest/userguide/ml-node-pools.html

## Time to add a replica
- Fargate caches no images — "the whole container image needs to be pulled from the container image registry for each Fargate task." https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-pull-behavior.html
- SOCI, platform 1.4.0, X86_64 and ARM64 — "containers only spend a few seconds on the image pull before they can start" https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-tasks-services.html
- SOCI helps mostly large images — "large (> 250 MB) container images see the greatest benefit" https://aws.amazon.com/blogs/containers/under-the-hood-lazy-loading-container-images-with-seekable-oci-and-aws-fargate/ (page date not shown)
- Total Fargate task start seconds, pod on warm node, pod needing a new node: UNCONFIRMED.

## Drain
- Fargate stopTimeout default 30 s, max 120 s — "The valid values for Fargate are 2-120 seconds." https://docs.aws.amazon.com/sdk-for-python/v4/reference/clients/ecs/structures/ContainerDefinition/
- ALB deregistration delay default 300 s — "waits 300 seconds before completing the deregistration process" https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html
- Early target close breaks the client — "the client receives a 500-level error response." (same URL)
- ECS deregisters before SIGTERM — "Amazon ECS waits for deregistration to finish before it sends SIGTERM" https://aws.amazon.com/blogs/dotnet/deploy-blazor-server-applications-on-amazon-ecs-with-aws-fargate/ (page date not shown)
- Task scale-in protection covers scale-in and deployments; default 2 h, max 48 h — "up to a maximum of 2880 minutes (48 hours)" https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-scale-in-protection.html
- Kubernetes grace period — "defaults to 30 seconds" https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/
- preStop — "this hook runs before the container enters the Terminated state." (same URL)
- Grace period maximum, and endpoint removal order during termination: UNCONFIRMED.
- AWS Load Balancer Controller pod readiness gate (namespace label, IP targets only) — condition True "only when the corresponding target in the ALB/NLB target group" is healthy. https://kubernetes-sigs.github.io/aws-load-balancer-controller/latest/deploy/pod_readiness_gate/

## Zone spread and disruption
- AZ rebalancing on for eligible services since 2025-09-05 — "Amazon ECS enables Availability Zone rebalancing for all services that are eligible" https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-rebalancing.html
- Not available at maximumPercent 100 — "Uses 100% for the maximumPercent value" (same URL)
- Fargate retirement starts the replacement first at the default — "By default, the minimum healthy percent of a service is 100 percent... first schedules a new task" https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-maintenance.html
- Karpenter drain respects PDBs — "using the Kubernetes Eviction API to respect PDBs" https://karpenter.sh/docs/concepts/disruption/
- topologySpreadConstraints — "control how Pods are spread across your cluster among failure-domains such as regions, zones, nodes" https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/
- maxSkew with DoNotSchedule is a hard limit at scheduling — "maximum permitted difference between the number of matching pods" (same URL). Rebalancing after pods are removed: UNCONFIRMED.
- PDB — "limits the number of Pods of a replicated application that are down simultaneously from voluntary disruptions." https://kubernetes.io/docs/concepts/workloads/pods/disruptions/
- PDB gaps — "deleting deployments or pods bypasses Pod Disruption Budgets." (same URL). PDB effect on rolling updates: UNCONFIRMED.

## Rollout
- ECS circuit breaker rolls back — "automatically roll back unhealthy service deployments" https://aws.amazon.com/blogs/containers/announcing-amazon-ecs-deployment-circuit-breaker/ (page date not shown)
- ECS native blue/green launched July 2025 — "what was launched in July 2025" https://aws.amazon.com/blogs/devops/choosing-between-amazon-ecs-blue-green-native-or-aws-codedeploy-in-aws-cdk/
- ECS built-in linear and canary (2025-10), ALB or Service Connect — "support for linear and canary deployment strategies" https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-ecs-built-in-linear-canary-deployments/
- Same for VPC Lattice (2026-10) https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-ecs-vpc-lattice-blue-green-deployments/
- Deployment rolling: maxUnavailable and maxSurge — "The default value is 25%." https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
- No automatic rollback; progressDeadlineSeconds "defaults to 600" — "Kubernetes takes no action on a stalled Deployment other than to report a status condition" (same URL)
- Argo Rollouts, a separate controller to install: canary, blue-green, "Fine-grained, weighted traffic shifting", metric-driven "automated promotion or rollback" https://argo-rollouts.readthedocs.io/en/stable/
- Gateway API weights — "weight indicates a proportional split of traffic (rather than percentage)" https://gateway-api.sigs.k8s.io/guides/traffic-splitting/

## Only Kubernetes can do
"Only" is not proven: these are documented for Kubernetes, and no ECS equivalent was read here.
- PodDisruptionBudget; topology maxSkew with DoNotSchedule
- preStop hook; configurable scale-up/down policies and windows
- KEDA event-source scalers (add-on)

## ECS does with no add-on
- Target tracking (incl. custom metrics), predictive and scheduled scaling; 20 s CPU and memory metrics
- Scale-in protection, ALB draining, AZ rebalancing
- Circuit breaker rollback; native blue/green, linear, canary

## Changes
- 2025-07 native blue/green; 2025-09-05 AZ rebalancing default; 2025-10 linear and canary; 2026-06 20 s scaling metrics.

Improvements: none (no recommendation asked).
Gaps: replica start seconds; in-flight/open-stream signal; ALBRequestCountPerTarget on long streams; ECS cooldown defaults; every other UNCONFIRMED above.
