workflow: {workflow id}
step: {step id}
attempt: {1}
role: {worker agent type}
budget: {usd} usd / {minutes} min
goal: {one sentence: the result, not the method}
inputs:
- {path}
output: {the one path to write}
done-when:
- {check a checker can run}
- {check}
out-of-scope: {what not to touch}
reply: at most 8 lines. Line 1: `DONE <output path>` or `FAILED <one-line reason>`. Then `evidence:` and `open:`.
