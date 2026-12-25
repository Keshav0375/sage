# E7 tickets for architecture v3.1 (coordinator C4)

E = context/finadvisor/epic/E7-infra-and-delivery

| Step | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| s1 | general-purpose sonnet/medium | rulings, frame, arch 06/04/08/10/14 | E/tickets/E7-T2, E7-T15 | edge-only spike; edge routes on E2-T10's kong/; depends_on of T15 = [E7-T2, E2-T10] | todo |
| s2 | general-purpose sonnet/medium | same | E/tickets/E7-T5, T6, T8 | secret split, sidecars in core, no /llm/* on ALB, routes off in AWS, P2, P3 | todo |
| s3 | general-purpose sonnet/medium | same | E/tickets/E7-T1,T3,T4,T7,T9,T10,T11,T12,T13,T14, E/epic.md | P2, P3, T10 no key; other files only if wrong; anchors resolve (script) | todo |
| s4 | Plan (read-only) | final files, git HEAD | verdict | PASS on done-when | todo |
