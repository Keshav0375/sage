# The compose check uses host ports that Linux gives to other sockets

- type: bug, epic: E2 (or the next ticket that edits `tests/compose/check_compose.sh`). Human only: no
- from: PR 548, run 52999831112 attempt 1: `failed to bind host port for 127.0.0.1:38100 ... address already in use`

Why: the script publishes on 35432, 36379, 38000, 38100, 39092 and 45432 to 49092. These are in the default Linux ephemeral range (32768 to 60999), so any outgoing connection on the runner can hold one, and `compose` goes red at random.
Do: move both port sets in `tests/compose/check_compose.sh` (lines 42 to 46 and 158 to 162) under 32768, for example 15432 and 25432, and check `tests/kong` for the same. No retry in the script.
