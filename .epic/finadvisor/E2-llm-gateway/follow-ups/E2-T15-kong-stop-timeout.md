# Choose Kong's stop timeout with a hanging Langfuse in mind

- type: story, epic: E7. Human only: no
- from: E2-T15/review.md note 2 (measured: `docker stop -t 30` ran the full 30 s)

Why: with queued records and a hanging Langfuse, Kong uses the whole stop time and the records are lost. No model call is affected.
Do: set `stopTimeout` of the kong task on AWS on purpose and write the reason beside it.
