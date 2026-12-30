# Kong exports to Langfuse even with LANGFUSE_ENABLED=false on the api

- type: story, epic: E8 (E8-T5, which owns the export stop and the Hobby cap). Human only: no
- from: E2-T15/research.md Decision 14b

Why: the plugin exports whenever its host and both keys are real. The api flag does not reach Kong.
Do: in E8-T5 decide how one switch stops both, or state that blank keys on `kong` are the switch.
