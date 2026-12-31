# finadvisor: architecture diagrams

> Part of [architecture](architecture.md) · deep-dive index: [deep-dive/README.md](deep-dive/README.md)

FinAdvisor on AWS, v3.3 (ADR-040 to ADR-077; [decision-v3.2](../library/research/r5/decision-v3.2.md), [decision-v3.3](../library/research/r6/decision-v3.3.md)). Users never reach Kong: it is a private service that only our code calls. Start with diagram 1: it shows the full system, from the user on the left to OpenAI on the right. Each later diagram opens one part of it.

| # | Diagram | It answers | Detail |
|---|---|---|---|
| 1 | [Big picture](#1-big-picture-the-full-system) | What are the parts of the full system, and how does a question become an answer? | [04](deep-dive/04-components-and-responsibilities.md), [11](deep-dive/11-tech-stack.md) |
| 2 | [Containers and data stores](#2-containers-and-data-stores) | What runs, and what does it talk to? | [04](deep-dive/04-components-and-responsibilities.md) |
| 3 | [Chat request, step by step](#3-chat-request-step-by-step) | In what order do the calls happen? | [04-1](deep-dive/04-1-key-flows.md) |
| 4 | [Document pipeline](#4-document-pipeline-from-the-source-to-the-index) | How does a document get into the index? | [05](deep-dive/05-data-model-and-storage.md) |
| 5 | [AWS deployment, demo](#5-aws-deployment-demo) | Where does each part run in the demo? | [14](deep-dive/14-delivery-workflows.md) |
| 6 | [Retrieval and answer decisions](#6-retrieval-and-answer-decisions) | When does the user get an answer, and when a refusal? | [12](deep-dive/12-ai-system.md) |
| 7 | [Inside Kong](#7-inside-kong) | Which routes, plugins and models exist? | [06](deep-dive/06-interfaces-and-contracts.md) |
| 8 | [When OpenAI fails or the budget ends](#8-when-openai-fails-or-the-budget-ends) | What does the user get then? | [12](deep-dive/12-ai-system.md) |
| 9 | [Traces, metrics and cost](#9-traces-metrics-and-cost) | Where do I see what happened? | [09](deep-dive/09-observability.md) |
| 10 | [Delivery workflows](#10-delivery-workflows) | How is it built, tested, deployed and destroyed? | [14](deep-dive/14-delivery-workflows.md) |
| 11 | [Production on AWS](#11-production-on-aws) | What changes for real users and real money? | [07](deep-dive/07-scaling-failure-modes-and-recovery.md) |
| 12 | [Docker images and rollback](#12-docker-images-and-rollback) | How does a Dockerfile become a running service, and how do I go back? | [15](deep-dive/15-images-and-rollback.md) |
| 13 | [Everything as code](#13-everything-as-code) | Which folder controls which part? | [16](deep-dive/16-everything-as-code.md) |
| 14 | [Frontend and backend: two systems](#14-frontend-and-backend-two-systems) | How are they separate, and where do they meet? | [17](deep-dive/17-frontend.md) |
| 15 | [CI and delivery workflows](#15-ci-and-delivery-workflows) | What must pass before a merge, and what runs after it? | [14](deep-dive/14-delivery-workflows.md) |

"Redis" in the pictures is Valkey, which uses the same commands (D41, ADR-058). It holds only the answer cache, the request limits and the stream for a resumed answer. Money and messages stay in Postgres.

Colours: blue = user and edge, green = our code, orange = Kong, purple = OpenAI (in diagram 1, all outside services), yellow = data, grey = operations, red = refusal or failure. A thick arrow is the main path. A dotted arrow is a side path. Diagram 1 has its own legend.

## 1. Big picture: the full system

![FinAdvisor big picture, left to right: user, React frontend, edge, FastAPI backend, Kong AI gateway, OpenAI, and the databases and storage, with the document pipeline, delivery and monitoring below](diagrams/big-picture.svg)

How to read it, block by block from left to right:

| Block | Job | Main technology | More detail |
|---|---|---|---|
| User | Asks a question, reads a cited answer or a refusal | browser | [01](deep-dive/01-context-and-goals.md) |
| Frontend | Shows login, chat, sources, history | React 19, TypeScript, Vite; files on S3 | [diagram 14](#14-frontend-and-backend-two-systems) |
| Edge | The only way in: HTTPS, firewall, login | CloudFront, WAF, public ALB, Cognito | [08](deep-dive/08-security-and-privacy.md) |
| Backend | Does the 8 steps, and the work after the answer | Python 3.12, FastAPI, ECS Fargate | [diagrams 2](#2-containers-and-data-stores), [3](#3-chat-request-step-by-step) and [6](#6-retrieval-and-answer-decisions) |
| AI gateway | Sends each model call to OpenAI | internal ALB, Kong 3.9 | [diagram 7](#7-inside-kong) |
| Database + storage | Keeps passages, chats, costs and files | Postgres 17 + pgvector, Redis (Valkey), S3, Athena | [05](deep-dive/05-data-model-and-storage.md) |
| OpenAI | Embeds, reranks and writes | 3 models | [diagram 8](#8-when-openai-fails-or-the-budget-ends) |
| Document pipeline | Fills the database before the questions come | ECS job with its own Kong | [diagram 4](#4-document-pipeline-from-the-source-to-the-index) |
| Build and deploy | Creates, updates and rolls back the system | Terraform, GitHub Actions, ECR, SSM | [diagrams 10](#10-delivery-workflows) and [12](#12-docker-images-and-rollback) |
| Watch | Shows what happened, the speed and the cost | CloudWatch, X-Ray, Langfuse | [diagram 9](#9-traces-metrics-and-cost) |

1. **Input (blue):** the question goes from the React app through CloudFront and the public ALB to the api. The api does steps 1 to 8 in order. If the answer is in the cache, the api goes from step 3 to step 8.
2. **Output (teal):** the answer returns on the same path, sentence by sentence. The user gets a sentence only after step 8 verifies it. If the evidence is weak, the user gets a refusal. Steps 2, 7 and 8 can also refuse ([diagram 6](#6-retrieval-and-answer-decisions)).
3. **Model calls (orange):** our code never calls OpenAI directly, and only Kong has an OpenAI key. No user request reaches Kong.
4. **Not in the picture, to keep it clear:** the worker also calls Kong to score answers, clears Redis and writes events to S3; the eval job has its own Kong, like the document pipeline. [Diagram 2](#2-containers-and-data-stores) shows these arrows.

The picture shows the target design. Demo and production have the same blocks, but not the same sizes and networks ([diagram 5](#5-aws-deployment-demo), [diagram 11](#11-production-on-aws)).

To change a diagram, edit its source file (this picture: [big-picture.py](diagrams/big-picture.py), the others: the `.mmd` file below each image). Then run [render.py](diagrams/render.py).

## 2. Containers and data stores

![2. Containers and data stores](diagrams/main-02-containers-and-data-stores.png)

[Diagram source](diagrams/main-02-containers-and-data-stores.mmd)

There are three services: `api`, `kong` and `worker`. The api and the worker call Kong through the internal ALB. In the demo the api, the worker and Redis share one task, and Kong is its own service. The secrets come from SSM Parameter Store. The ingest and eval-probe jobs run a Kong sidecar. The migrate job calls no model and has none.

## 3. Chat request, step by step

![3. Chat request, step by step](diagrams/main-03-chat-request-step-by-step.png)

[Diagram source](diagrams/main-03-chat-request-step-by-step.mmd)

The time budgets for each step are in [12.2](deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9).

## 4. Document pipeline: from the source to the index

![4. Document pipeline: from the source to the index](diagrams/main-04-document-pipeline-from-the-source-to.png)

[Diagram source](diagrams/main-04-document-pipeline-from-the-source-to.mmd)

A publish changes all data for a document in one transaction, so a search sees the old version or the new version, never a mix. Eval arm A3 also adds a context line to each chunk before step 4 (`gpt-6-luna` through `/llm/aux`).

## 5. AWS deployment, demo

![5. AWS deployment, demo](diagrams/main-05-aws-deployment.png)

[Diagram source](diagrams/main-05-aws-deployment.mmd)

The demo uses the real Kong path: the api task calls the Kong service through the internal ALB ([ADR-075](decision-logs.md)). The demo has no NAT gateway and no private app subnets. You apply the bootstrap stack from your computer, the first time and after each change. A scheduled GitHub workflow runs env-down when the time limit is reached. The Reaper Lambda is the second safety layer, and it depends on a spike.

## 6. Retrieval and answer decisions

![6. Retrieval and answer decisions](diagrams/main-06-retrieval-and-answer-decisions.png)

[Diagram source](diagrams/main-06-retrieval-and-answer-decisions.mmd)

The checks run on each sentence during the stream, so good sentences reach the user before the answer is complete.

## 7. Inside Kong

![7. Inside Kong](diagrams/main-07-inside-kong.png)

[Diagram source](diagrams/main-07-inside-kong.mmd)

Kong serves only the `/llm/*` routes. Only the internal ALB (or localhost, for a job sidecar) reaches it. Kong sends each call one time only. `llm_gateway` in the api owns retry, fallback and the tenant budget. The limits per user and per tenant are in the api, after the token check. Spike S-K1 must still prove this Kong design on version 3.9.5 without a licence.

## 8. When OpenAI fails or the budget ends

![8. When OpenAI fails or the budget ends](diagrams/main-08-when-openai-fails-or-the-budget.png)

[Diagram source](diagrams/main-08-when-openai-fails-or-the-budget.mmd)

OpenAI is the only provider. If all of OpenAI is down, search uses full text only and the user gets the source passages. Each tenant has its own budget, so one tenant cannot stop the others.

## 9. Traces, metrics and cost

![9. Traces, metrics and cost](diagrams/main-09-traces-metrics-and-cost.png)

[Diagram source](diagrams/main-09-traces-metrics-and-cost.mmd)

One trace id connects all of them. The api writes the access log. The logs of Kong show model calls only. If Langfuse or X-Ray is down, the user request continues.

## 10. Delivery workflows

![10. Delivery workflows](diagrams/main-10-delivery-workflows.png)

[Diagram source](diagrams/main-10-delivery-workflows.mmd)

You start `env-up`, `eval-run`, `report` and `env-down` by hand in GitHub Actions. `env-down` also runs `sweep`. `keep_on_fail` stops the automatic env-down after a failure. Production gets only the image digests that passed the release gate in the demo and that you approved. The SPA is not an image: it is built one time as a zip, and the same zip goes to each environment. The automatic rollback covers the ECS services, not the SPA, the database schema or the index ([15.6](deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits)).

## 11. Production on AWS

![11. Production on AWS](diagrams/main-11-production-on-aws.png)

[Diagram source](diagrams/main-11-production-on-aws.mmd)

ECR stores the Docker images: `fa-api` runs the api, the worker and the jobs, and `fa-kong` runs Kong ([diagram 12](#12-docker-images-and-rollback) shows build and rollback). Teal arrows: each task gets its image from ECR when it starts. `api`, `kong` and `worker` are separate services with their own roles and deploys. The api and Kong have tasks in both zones and add tasks when the load increases, so the service continues when one task or one zone fails. All outbound calls leave through the NAT gateways (the picture shows the calls to OpenAI only). If Kong fails fully, users get source passages only. If Redis fails, answers continue without the cache. If Postgres fails, the standby takes over in 1 to 2 minutes.

## 12. Docker images and rollback

![12. Docker images and rollback](diagrams/main-12-docker-images-and-rollback.png)

[Diagram source](diagrams/main-12-docker-images-and-rollback.mmd)

An image is built one time and moves by digest, so production runs the bytes that the demo tested. The SPA, the database schema and the search index have their own way back ([15.5](deep-dive/15-images-and-rollback.md#155-rollback-per-object)). This is a design and is not built yet, except `backend/Dockerfile`.

## 13. Everything as code

![13. Everything as code](diagrams/main-13-everything-as-code.png)

[Diagram source](diagrams/main-13-everything-as-code.mmd)

No console or hand change in any environment, except the listed [manual steps](deep-dive/16-everything-as-code.md#164-manual-steps). The picture shows the target layout. Many folders do not exist yet: [16.2](deep-dive/16-everything-as-code.md#162-what-is-code) says which.

## 14. Frontend and backend: two systems

![14. Frontend and backend: two systems](diagrams/main-14-frontend-and-backend.png)

[Diagram source](diagrams/main-14-frontend-and-backend.mmd)

The frontend and the backend are two separate systems. The browser gets the React app from S3 through CloudFront, and the app calls the api on `/v1/*`. They meet in one contract in `docs/contracts`: the api makes it, and the frontend takes its types from it. Inside the app, `app` uses `features`, and `features` use `shared`. Each side has its own CI and deploy path: teal arrows for the frontend, purple arrows for the backend ([17](deep-dive/17-frontend.md)). This is a design and is not built yet.

## 15. CI and delivery workflows

![15. CI and delivery workflows](diagrams/main-15-ci-and-delivery-workflows.png)

[Diagram source](diagrams/main-15-ci-and-delivery-workflows.mmd)

Seven workflows run on a pull request, and each one has its own gate. If one gate is not green, the merge is blocked, for administrators too. After the merge the branch is deleted. Indexing, evaluation, backend deploy and frontend deploy are four separate workflows: you start them, or `env-up` calls them in order, with evaluation only if asked. Both deploys use `_deploy`, and production needs a green gate report from `eval-run` ([14](deep-dive/14-delivery-workflows.md)). This is a design and is not built yet.
