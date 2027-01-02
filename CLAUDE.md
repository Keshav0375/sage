# sage

Sage holds our software factories. A factory is one shared definition that the whole team builds,
measures and improves together.

## Before you create, change or review a factory

Read [factory/PRINCIPLES.md](factory/PRINCIPLES.md) in full first. This applies to each main chat,
boss, scope, coordinator and worker that plans, researches, edits or reviews anything in `factory/`
or `plugins/`, or the policy in `context/policy.json`. When you brief another agent for such work,
put that file in its `inputs:`. An agent that only does a stage of a running factory follows its
blueprint, unless that stage creates, changes or reviews factory files.

The short form:

- **Blueprint.** Each factory is one versioned YAML file with stages, transitions and gates. Each
  stage names its worker: agent, model, effort, harness, tools, environment, MCP servers, skills.
- **Done comes first.** Write the input criteria, the output criteria and what stops the line before
  the work.
- **Written is not done.** A different agent tries to break each change. Its proof is in a file.
- **Guide, do not over-prescribe.** Use the right stages, good skills and a ready, isolated environment.
- **Agents write the prompts** from a person's simple input, for the model that reads them.
- **Central control.** Permissions, limits, model routing, audit trail, cost and quality are in
  shared, versioned files, not on one machine.
- **Remember and improve.** Read past failures and decisions before you plan. Record what happened
  and why. End each factory change with one improvement suggestion from real evidence.
