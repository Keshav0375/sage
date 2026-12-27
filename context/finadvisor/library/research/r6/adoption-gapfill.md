# R6 adoption gap-fill (primary sources)

workflow: wf-20261226-2358-1134  step: research  attempt: 1
Read 2026-12-27.

STATUS: targets 1-5 worked. First pass stopped on a refused javascript_tool call; the caller resumed it with WebFetch only.
Method: CNCF announcement via Chrome; CNCF 2025, Fliar and SlashData PDFs read with pdftotext; the rest via WebFetch (a small model extracts the text, so those quotes are less direct than a browser read).

## 1. CNCF Annual Cloud Native Survey 2025 - CONFIRMED
- Figure: 82% run Kubernetes in production (2023: 66%).
- Base: CONTAINER USERS only, not all organizations. PDF Figure 8 footnote: "Q22, Q23 Sample size = 477, 373, 351, shown to end-user organizations based on Q9 and Q10 in 2024 and 2025, Q14 in 2023, DKNS excluded."
- Sample: whole survey 628 respondents. Question n for 2025 = 351 (INFERRED, not stated: assumes the three sizes are in 2023, 2024, 2025 order). DKNS = don't know / not sure.
- Date: fielded September 2025; announced 2026-01-20.
- Quote (announcement): "82% of container users now running Kubernetes in production"
- Quote (PDF p.11): "Among container users, 82% are using Kubernetes in production in 2025, up from 66% in 2023"
- URLs: https://www.cncf.io/announcements/2026/01/20/kubernetes-established-as-the-de-facto-operating-system-for-ai-as-production-use-hits-82-in-2025-cncf-annual-cloud-native-survey/ ; https://www.linuxfoundation.org/hubfs/Research%20Reports/CNCF_Annual_Survey_Report_1.15.26.pdf
- Same report: production use of containers for most or all applications 56% (2023: 41%), end-user organizations.
- Population caveat: a web survey by Linux Foundation Research and partners of organizations (end users, IT vendors, nonprofit, academic, government); cloud-native-leaning, not a random sample of organizations.

### 2024 survey production percentage - UNCONFIRMED
The 2025 PDF text gives only 2023 and 2025 values for Figure 8; the chart labels for 2024 did not extract. The 2024 report itself was not opened.

## 2. Stack Overflow Developer Survey - CONFIRMED (via WebFetch)
2025 (https://survey.stackoverflow.co/2025/technology/), base: respondents to the cloud development question
- All respondents: "Kubernetes28.5%" (Docker 71.1%), "Responses: 24,473 (49.9%)".
- Professional developers: "Kubernetes30.1%" (Docker 73.8%), "Responses: 20,070 (40.9%)".
2026 (https://survey.stackoverflow.co/2026/technology/data; published 2026-10-06)
- All respondents: "Kubernetes | 2,836 | 26.0%", base 10,889 who answered the cloud development question.
- Professionals 2026: UNCONFIRMED (data page as extracted gave only experience-band sizes; /2026/technology/ had no Kubernetes row).
- Meaning: share of responding individuals who did extensive work with the tool in the past year, not share of organizations. Year-on-year question wording not compared.

## 3. Datadog - share using ECS / Fargate / EKS: UNCONFIRMED
Tried (WebFetch), none gave an ECS, Fargate or EKS share:
- https://www.datadoghq.com/state-of-containers-and-serverless/ (newest; (C) 2026, data through Q3/October 2025). Gives HPA, autoscaler and uptime figures only. Base: "usage data from thousands of companies in Datadog's customer base"; "biased by the fact that the data comes from our customer base".
- https://www.datadoghq.com/state-of-serverless/ ("Updated August 2023"): ECS Fargate and EKS Fargate only counted inside serverless adoption.
- https://www.datadoghq.com/container-report/ ("Updated November 2023"): no ECS, Fargate or EKS share.

## 4. SlashData / CNCF State of Cloud Native Development Q1 2026 - CONFIRMED
- Figure: Kubernetes 27%. Base: BACKEND developers, n=2,792 (Q1 2026). Not all developers, not organizations.
- Quote: "Adoption of backend technologies or infrastructure approaches / % of backend developers (Q1 2026 n=2,792)" ... "Kubernetes 27%".
- Quote: "only 27% explicitly state that they are using Kubernetes. This suggests that developers may be deploying microservices on non-Kubernetes deployments or, as previously discussed, platform abstraction may make Kubernetes invisible to developers"
- Date: published March 2026; survey wave December 2025 to January 2026, more than 12,500 respondents from 95 countries (dates and total are SNIPPET-ONLY).
- URL: https://www.cncf.io/wp-content/uploads/2026/03/State-of-Cloud-Native-Development-Q1-2026.pdf

## 5. Fliar job postings PDF - CONFIRMED (read as text)
- Released October 2026; postings published January to June 2026, India and United States only.
- Total: "1,654,294 distinct job postings from 240,895 employers, January to June 2026: 1,320,685 in the United States and 333,609 in India."
- Skill base: "The most requested skills across 458,559 postings that list skills"
- Table (Postings / Employers / India share): aws 18,795 / 6,827 / 92.7%; kubernetes 10,208 / 3,998 / 95.5%; docker 10,009 / 4,253 / 96.3%.
- DERIVED (my arithmetic) over the 458,559 base: aws 4.1%, kubernetes 2.2%, docker 2.2%. This corrects the earlier file, which divided by all 1,654,294 postings.
- Caveat: these three counts are over 90% India postings.
- ECS: no "ecs", "eks", "fargate" or "amazon ecs" word match anywhere in the 8-page PDF text. No ECS count published.
- The PDF says the data file is "a 6% sample"; findings were "computed on the full data".
- URL: https://fliarbi.com/datasets/files/job-postings-2026/report.pdf
