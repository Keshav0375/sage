# finadvisor: architecture diagrams

> Part of [architecture](architecture.md) · deep-dive index: [deep-dive/README.md](deep-dive/README.md)

FinAdvisor on AWS, v3.2 (D1-D50, ADR-040 to ADR-067; [decision-v3.1](../library/research/r5/decision-v3.1.md), [decision-v3.2](../library/research/r5/decision-v3.2.md)). Start with diagram 1: it shows the full path from the user to the response. Each later diagram opens one part of it.

| # | Diagram | It answers | Detail |
|---|---|---|---|
| 1 | [Big picture](#1-big-picture-from-the-user-to-the-response) | How does a question become an answer? | [12](deep-dive/12-ai-system.md) |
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

"Redis" in the pictures is Valkey, which uses the same commands (D41, ADR-058). It holds only the answer cache, the request limits and the stream for a resumed answer. Money and messages stay in Postgres.

Colours: blue = user and edge, green = our code, orange = Kong, purple = OpenAI, yellow = data, grey = operations, red = refusal or failure. A thick arrow is the main path. A dotted arrow is a side path.

## 1. Big picture: from the user to the response

![FinAdvisor big picture: user, edge, api steps 1 to 8, Postgres, Kong, OpenAI, Langfuse and the document pipeline](diagrams/big-picture.svg)

How to read it:
1. The question goes through CloudFront, the ALB and Kong to the api.
2. The api does steps 1 to 8 in order. There is no agent loop. If the answer is in the cache, the api goes from step 3 to step 8.
3. Each model call goes through Kong. Our code never calls OpenAI directly, and only Kong has the OpenAI key.
4. The user gets a sentence only after step 8 verifies it. If the evidence is weak, the user gets a refusal, not a guess. The picture shows only the refusal of step 6. Steps 2, 7 and 8 can also refuse ([diagram 6](#6-retrieval-and-answer-decisions)).
5. Kong is the API gateway. It appears two times on the question path because it does two jobs: API gateway for users, and AI gateway for model calls. In AWS it is one container. CloudFront and the ALB come first because they are the public HTTPS entry and the load balancer. The document pipeline runs its own Kong next to the job.
6. The document pipeline fills Postgres before the questions come. The api only reads that index.

To change a diagram, edit its source file (this picture: [big-picture.py](diagrams/big-picture.py), the others: the `.mmd` file below each image). Then run [render.py](diagrams/render.py).

## 2. Containers and data stores

![2. Containers and data stores](diagrams/main-02-containers-and-data-stores.png)

[Diagram source](diagrams/main-02-containers-and-data-stores.mmd)

The containers in one task talk on localhost. The secrets come from SSM Parameter Store. The migrate job and the drill jobs run without a Kong sidecar, because they call no model.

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

You apply the bootstrap stack one time from your computer. A scheduled GitHub workflow runs env-down when the time limit is reached. The Reaper Lambda is the second safety layer, and it depends on a spike.

## 6. Retrieval and answer decisions

![6. Retrieval and answer decisions](diagrams/main-06-retrieval-and-answer-decisions.png)

[Diagram source](diagrams/main-06-retrieval-and-answer-decisions.mmd)

The checks run on each sentence during the stream, so good sentences reach the user before the answer is complete.

## 7. Inside Kong

![7. Inside Kong](diagrams/main-07-inside-kong.png)

[Diagram source](diagrams/main-07-inside-kong.mmd)

Kong sends each call one time only. `llm_gateway` in the api owns retry, fallback and the tenant budget. The limits per user and per tenant are in the api, after the token check, because Kong cannot verify the token. Spike S-K1 must still prove this Kong design on version 3.9.5 without a licence.

## 8. When OpenAI fails or the budget ends

![8. When OpenAI fails or the budget ends](diagrams/main-08-when-openai-fails-or-the-budget.png)

[Diagram source](diagrams/main-08-when-openai-fails-or-the-budget.mmd)

OpenAI is the only provider. If all of OpenAI is down, search uses full text only and the user gets the source passages. Each tenant has its own budget, so one tenant cannot stop the others.

## 9. Traces, metrics and cost

![9. Traces, metrics and cost](diagrams/main-09-traces-metrics-and-cost.png)

[Diagram source](diagrams/main-09-traces-metrics-and-cost.mmd)

One trace id connects all of them. If Langfuse or X-Ray is down, the user request continues.

## 10. Delivery workflows

![10. Delivery workflows](diagrams/main-10-delivery-workflows.png)

[Diagram source](diagrams/main-10-delivery-workflows.mmd)

You start `env-up`, `eval-run`, `report` and `env-down` by hand in GitHub Actions. `env-down` also runs `sweep`. `keep_on_fail` stops the automatic env-down after a failure. Production gets only an image that passed the release gate in the demo and that you approved.

## 11. Production on AWS

![11. Production on AWS](diagrams/main-11-production-on-aws.png)

[Diagram source](diagrams/main-11-production-on-aws.mmd)

The picture shows two tasks. More tasks start when the load increases. All tasks are equal, so the service continues when one task or one zone fails. If Redis fails, answers continue without the cache. If Postgres fails, the standby takes over in 1 to 2 minutes.
