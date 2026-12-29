workflow: {workflow id}  step: {step id}  attempt: {1}
role: {worker agent type}
model: {haiku | sonnet | opus — pick by the task: haiku fetch/format, sonnet most work, opus hard reasoning; capped by the agent's max_model}
effort: {low | medium | high — by the task}
budget: {usd} usd / {minutes} min
goal: {one sentence: the result, not the method}
why: {what the result is for}
previous: {retry only: what failed and what to change; delete the line on attempt 1}
inputs:
- {path}: {what to take from it}
output: {the one path to write}
method: {numbered steps, only when the way matters}
constraints: {limits}
out-of-scope: {what not to touch}
example: {only when the format is hard to describe}
done-when:
- {check a checker can run}
- {check}
if-unsure: {what to do when an input is missing or facts conflict}
reply: at most 8 lines. Line 1: `DONE <output path>` or `FAILED <one-line reason>`. Then `evidence:` and `open:`.
