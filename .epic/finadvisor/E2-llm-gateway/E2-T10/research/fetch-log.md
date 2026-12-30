# E2-T10 fetch log
## Commands (exit code, saved path)
- curl --create-dirs -o valkeysrc/<path> https://raw.githubusercontent.com/valkey-io/valkey-py/v6.2.0/<path>: exit 0 for valkey/asyncio/client.py, asyncio/connection.py, asyncio/retry.py, asyncio/lock.py, exceptions.py, backoff.py, retry.py, py.typed, _parsers/base.py, resp2.py, resp3.py, socket.py, encoders.py, __init__.py, commands/core.py, typing.py, utils.py, pyproject.toml, LICENSE. setup.py: exit 56 (HTTP 404 at v6.2.0, no file saved). Saved under /private/tmp/claude-501/s/498598513722/scratchpad/valkeysrc/
- curl .../valkey-py/tags > valkeysrc/tags.json: exit 0 (tag v6.2.0 exists)
- curl .../valkey-py/git/ref/tags/v6.2.0 > valkeysrc/ref.json: exit 0. Tag object sha e33a56e0e9dc3deebf58905500ff4b6be68eadef, commit sha 8328a7149515211958eb424d6a0387bf0a452711 (from tags.json)
- curl .../valkey-py/releases?per_page=10 > valkeysrc/py-releases.json: exit 0
- curl https://pypi.org/pypi/valkey/6.2.0/json > valkeysrc/pypi-620.json: exit 0
- curl hub.docker.com/v2/repositories/valkey/valkey/tags?page_size=100&name=8. > image/tags.json: exit 0; next page image/tags2.json: exit 0; no further next page
- curl .../valkey/releases?per_page=40 > image/releases.json: exit 0
- docker buildx imagetools inspect valkey/valkey:8.1.13 > image/inspect-8.1.13.txt: exit 0
- docker buildx imagetools inspect valkey/valkey:8.1.13-alpine > image/inspect-8.1.13-alpine.txt: exit 0
- imagetools inspect --raw | shasum -a 256: image/raw-8.1.13.sha256 and image/raw-8.1.13-alpine.sha256: exit 0
- docker info: exit 0 (daemon up, so no Dockerfile fallback)
- docker run --rm --entrypoint sh valkey/valkey:<tag>@<index digest> -c 'command -v valkey-cli; valkey-cli --version; valkey-server --version': image/cli-8.1.13.txt and image/cli-8.1.13-alpine.txt, exit 0 both

## Digests read
- valkey/valkey:8.1.13 (debian) index digest: sha256:77155c89fcd7fd7a2c129f308630ca0807dc152b913897c7b03e5cfc29197dc0
- valkey/valkey:8.1.13-alpine index digest: sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1
- shasum -a 256 of raw manifest bytes: 8.1.13 77155c89fcd7fd7a2c129f308630ca0807dc152b913897c7b03e5cfc29197dc0; 8.1.13-alpine 082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1

## Tag facts from tags.json and tags2.json
- Highest 8 minor: 8.1; highest 8.1.y: 8.1.13 (alpine 8.1.13-alpine). Other minors' highest: 8.0.14.
- valkey-cli present in both: /usr/local/bin/valkey-cli, valkey-cli 8.1.13, Valkey server v=8.1.13.

## Files
- /private/tmp/claude-501/s/498598513722/scratchpad/valkeysrc/ (valkey/ package files, setup.py missing, pyproject.toml, LICENSE, tags.json, ref.json, py-releases.json, pypi-620.json)
- /private/tmp/claude-501/s/498598513722/scratchpad/image/ (tags.json, tags2.json, releases.json, inspect-8.1.13.txt, inspect-8.1.13-alpine.txt, raw-*.sha256, cli-8.1.13.txt, cli-8.1.13-alpine.txt)
