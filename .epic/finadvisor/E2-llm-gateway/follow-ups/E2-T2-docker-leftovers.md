# Remove the docker leftovers of the E2-T2 research check

- Type: bug (housekeeping). Epic: E2. Needs a human: yes, the checker's removal was refused.
- Why: 8 stopped containers and 3 networks with label `fa.spike=rc-e2t2-12153` remain.
- Do: remove the containers, then the networks, with that label only.
