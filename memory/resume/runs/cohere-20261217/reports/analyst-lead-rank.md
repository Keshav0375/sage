# Lead rank report, run cohere-20261217

workflow: wf-20261217-1418-0953  step: rank-gap/rank  attempt: 1

Command: `python3 plugins/gimme-job/scripts/rank.py --run cohere-20261217`
The script has no top-K option. It returned 11 top jobs (`top_k`) and 0 rest. Output: ranking.json.

rules_confidence is not stored in the run files. It was computed with `extract.extract_all` plus `extract.rules_confidence` on each job page (pages/<id>.txt, else the job description).

| id | title | pre-score | rules_confidence |
|---|---|---|---|
| 8f02d986fe7a | Forward Deployed Engineer - Product Infra | 83.8 | 0.556 |
| ac0fa70cf45c | Forward Deployed Engineer - Product Infra - Reliability | 83.4 | 0.556 |
| 2e3cdbb69308 | Forward Deployed Engineer - Product Infra - Performance | 82.9 | 0.556 |
| ab5752c5f6cf | Forward Deployed Engineer, Infrastructure Specialist (Canada) | 77.5 | 0.556 |
| 646219052a89 | Forward Deployed Engineer, Sovereign AI | 70.0 | 0.556 |
| 378248a73db5 | Staff/Senior Staff Software Engineer, Agent Infrastructure | 69.5 | 0.667 |
| 5e95cd2fdfc2 | Software Engineer, ML Workload Platform | 62.0 | 0.556 |
| b2e8fa7997c9 | Forward Deployed Engineer, Inference | 60.8 | 0.667 |
| 4ee21de73865 | Software Engineer, GPU Infrastructure | 52.5 | 0.556 |
| ab6a4246b680 | Software Engineer, Data Infrastructure | 50.0 | 0.556 |
| 8c41204406cb | Staff Software Engineer, Data Infrastructure | 45.5 | 0.667 |
