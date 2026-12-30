# E2-T10 Which valkey-py version and Valkey 8 image to pin, and how to build the client

## Answer

- Client: `valkey = "6.2.0"` (exact pin, like `pyjwt = "2.15.1"`), no extras. Uploaded 2026-10-12, MIT, `requires_python >=3.11`, not yanked, PyPI lists no vulnerabilities (read 2026-12-30). Its only base dependency is `async-timeout` for Python < 3.11.3, which this project (`>=3.12,<3.14`) never installs.
- Image: `valkey/valkey:8.1.13-alpine@sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1` (multi-arch index, amd64 and arm64, has `valkey-cli`).
- Zero retries is already the default on this version. Pass `retry=Retry(NoBackoff(), 0)` anyway.
- `socket_timeout` defaults to **5 s**. The connect timeout does **not** cover AUTH or CLIENT SETINFO.
- For `rediss://`, hostname checking is **off by default**. Pass `ssl_check_hostname=True`, and only for `rediss://`.
- `except ValkeyError` covers network and server errors but not everything. In `answer_cache`, use `except Exception`.
- A timed-out or cancelled command drops its connection, so the next command does not read the late reply.

```python
from valkey.asyncio import Valkey
from valkey.asyncio.retry import Retry      # NOT valkey.retry (sync)
from valkey.backoff import NoBackoff

def build_valkey(settings: Settings, *, socket_timeout_s: float = 0.05) -> Valkey:
    url = settings.valkey_url.get_secret_value()
    tls: dict[str, bool] = {"ssl_check_hostname": True} if url.lower().startswith("rediss://") else {}
    client: Valkey = Valkey.from_url(   # annotate: from_url returns Any
        url,
        socket_connect_timeout=0.05,
        socket_timeout=socket_timeout_s,
        retry=Retry(NoBackoff(), 0),
        **tls,
    )
    return client
```

## Evidence

`BASE` = https://github.com/valkey-io/valkey-py/blob/v6.2.0/ (tag commit `8328a7149515211958eb424d6a0387bf0a452711`). "Probe" = run today with valkey 6.2.0 on Python 3.12.16 against `valkey:8.1.13-alpine` and small fake servers. Scripts and raw output are in `research/probe/` (`vk_probe.py` -> `probe-out.md`, `vk_probe2.py` -> `probe2-out.md`, uvloop 0.22.1). `research/probe-log.md` is a void first run (wrong script); ignore it.

### Version
- https://pypi.org/pypi/valkey/6.2.0/json: `upload_time_iso_8601 "2026-10-12T10:24:26Z"`, `requires_python ">=3.11"`, license "MIT License", `vulnerabilities: []`; wheel sha256 `94a12c87...beae8` matches the downloaded wheel. https://pypi.org/pypi/valkey/json: 6.2.0 is the latest; extras `libvalkey`, `ocsp`.
- BASE `pyproject.toml`: `'async-timeout>=4.0.3; python_full_version<"3.11.3"'`.
- `backend/poetry.lock` has no `valkey`, `redis`, `libvalkey` or `async-timeout`.

### from_url, schemes, building
- BASE `valkey/asyncio/client.py#L119-L183`: `connection_pool = ConnectionPool.from_url(url, **kwargs)`; `auto_close_connection_pool = True`.
- BASE `valkey/_parsers/url_parser.py#L42`: `supported_schemes = ["valkey", "valkeys", "redis", "rediss", "unix"]`; `#L95`: `if parsed.scheme in ("valkeys", "rediss"):` selects `SSLConnection`. The docstring names only `valkey*`; `redis://` and `rediss://` work (probe A). `http://` raises `ValueError`.
- `url_parser.py#L54-L64` and the `from_url` docstring: "querystring arguments always win". Probe: `?socket_timeout=9` beat `socket_timeout=0.05`.
- Building opens no connection: probe B, `accepts after build 0`.

### Timeouts and handshake
- `valkey/asyncio/connection.py#L145-L146`: `socket_timeout: Optional[float] = 5,` `socket_connect_timeout: Optional[float] = None,`; `#L187-L188`: None takes `socket_timeout`. Release notes: "Set socket_timeout default value to 5 seconds (#120)".
- Connect timeout, `#L789`: `async with async_timeout(self.socket_connect_timeout):` around `asyncio.open_connection` only (DNS, TCP, TLS).
- Handshake, `#L323-L337` calls `on_connect()` after that. AUTH `#L396`, `CLIENT SETINFO` `#L433-L435` (HELLO only with `protocol=3`; default is 2). Each read and write is bounded by `socket_timeout` (`#L518`, `#L569`), not by one total.
- Probe G: 40 ms per reply with a 50 ms client succeeded in **169 ms**. So 50 ms is per socket operation, not per cache call. Probe E (black hole): `TimeoutError` at 52 ms. Probe F (silent server): `TimeoutError` at 53 ms.

### Retries, health check, decode
- `connection.py#L147-L148,159`: `retry_on_timeout: bool = False`, `retry_on_error` unset, `retry: Optional[Retry] = None`; `#L207`: `self.retry = Retry(NoBackoff(), 0)`.
- Probe A, defaults: `retries 0 retry_on_error [] retry_on_timeout False st 5 ct 5 hc 0`. Probe F: `accepts 1`.
- `valkey/asyncio/retry.py#L60-L64`: on failure `await fail(error)`, then `raise error` when `failures > self._retries`. `valkey/backoff.py#L38-L42`: `NoBackoff` takes no argument.
- One reconnect is not a retry: a pooled socket already closed by the server is reopened before the command is sent (`connection.py#L1119-L1127`). Probe Q: first get after `CLIENT KILL` succeeded.
- `health_check_interval: float = 0` (`#L154`): off. `decode_responses: bool = False` (`#L151`).

### Close and sharing
- `client.py#L589-L605`: `aclose()` calls `await self.connection_pool.disconnect()` for a `from_url` client. `#L607`: `close()` is deprecated.
- A closed pool is **not** an error: the next command reconnects (probe N, `accepts after reuse 2`).
- One client can be shared by tasks: each command takes its own connection (`client.py#L641`, `#L662-L664`). `connection.py#L1045`: `max_connections = max_connections or 2**31`; `#L1090-L1091`: at the limit `raise ConnectionError("Too many connections")`, no waiting (probe O). `BlockingConnectionPool` waits; not needed.

### Exceptions
BASE `valkey/exceptions.py#L4-L76`. `valkey.exceptions.ConnectionError` and `TimeoutError` are **not** the builtins and not `OSError`.

```
ValkeyError
  TimeoutError
  ConnectionError    > AuthenticationError, AuthorizationError, BusyLoadingError, MaxConnectionsError
  ResponseError      > OutOfMemoryError, NoPermissionError, ReadOnlyError, ...
  DataError, InvalidResponse, WatchError, PubSubError, LockError
```

| Case | Class (probe) | Message |
|---|---|---|
| refused | `ConnectionError` | `Error 61 connecting to 127.0.0.1:1. Connect call failed (...)` |
| DNS failure | `ConnectionError` | `Error 8 connecting to nonexistent.invalid:6379. ...` |
| connect timeout | `TimeoutError` | `Timeout connecting to server` |
| read timeout | `TimeoutError` | `Timeout reading from host:port` |
| `-LOADING` | `BusyLoadingError` (a ConnectionError) | |
| OOM | `OutOfMemoryError` (a ResponseError) | |
| wrong password | `AuthenticationError` | no password in it |
| ACL denial | `NoPermissionError` | no key in it |
| closed by server mid-command | `ConnectionError` | `Connection closed by server.` |
| closed pool | none, reconnects | |

What can escape that is not a `ValkeyError`:

| Error | When |
|---|---|
| raw `OSError`, `asyncio.TimeoutError` | not seen; wrapped at `connection.py#L314-L321`, `#L524-L536`, `#L594-L605` |
| `UnicodeDecodeError` | only with `decode_responses=True` and non-UTF-8 data (`encoders.py#L43`; probe L) |
| `UnicodeEncodeError` | a `str` key or value with a lone surrogate (probe L); `json.dumps` default escaping avoids it |
| `RuntimeError: Event loop is closed` | a connected client reused on a second event loop, default asyncio loop (probe P) |
| `TypeError` | `ssl_check_hostname` passed for `redis://`, raised at the first command (probe A) |
| `ValueError` | from `from_url` on a malformed URL |
| `CancelledError` | task cancelled; must propagate |

**Messages that hold secrets or data.** Connection errors hold host and port, never the password. Server errors can echo input: `unknown command 'NOSUCH', with args beginning with: 'fa:secretkey' 'secretvalue'` (probe J). Pipeline errors prefix the command with key and arguments (`client.py#L1516-L1517`: `cmd = " ".join(map(safe_str, command))`; probe K shows `(INCRBY fa:list 1)`). Log `type(exc).__name__` only; never `str(exc)` or `log.exception`.

**Password fragment at build.** An unencoded `/`, `#` or `?` in the password gives `ValueError: Port could not be cast to integer value as 'SECRETpart'` (probe2), which prints the start of the password.

### Timeout or cancel: no late reply for the next command
- `connection.py#L599-L601`: on read timeout `await self.disconnect(nowait=True)` then raise. `#L606-L612`: `except BaseException:` disconnects too ("in case of BaseException ... relies on this behaviour"). Same for writes, `#L537-L543`.
- `client.py#L662-L664`: `finally:` releases the (now disconnected) connection.
- Probe M: get `slow:tenantA` timed out, next get returned `v:tenantB` on a new connection; same after `task.cancel()`.
- Stress, asyncio: 3149 ok, 851 cancelled, **0 wrong values**. uvloop with cancels and server-side kills: 807 ok, 3197 timeouts, 3996 connection errors, **0 wrong**.
- Exception: `read_response(timeout=...)` returns None without disconnecting (`#L595-L597`). Only PubSub uses it; do not use PubSub.

### Typing (mypy 2.1.0 `--strict --warn-return-any`, probe `vk_typed.py`)
- `valkey/py.typed` ships. No override or cast is needed.
- `from_url` has no return annotation: `-> Any`. `return Valkey.from_url(...)` fails `[no-any-return]`; assigning to `client: Valkey` passes.
- `client.get(k)` is `Awaitable[Any] | Any` (`valkey/typing.py#L33`). `return await client.get(k)` fails; `raw: bytes | None = await client.get(k)` passes. `await client.set(...)` is `Any`.
- `Valkey` is **not** generic: `Valkey[bytes]` gives `"Valkey" expects no type arguments`.

### Longer timeout for XREAD
- There is no per-call timeout on commands (`client.py#L635-L664`). Use a second client: `build_valkey(settings, socket_timeout_s=...)`.
- Probe R: block 200 ms on a 50 ms client raised `TimeoutError`; `block == socket_timeout` **also raised**; on a 1 s client it returned `[]` (`_parsers/helpers.py#L302-L304`). `socket_timeout_s` must be larger than the block time, with margin.
- On that client the handshake reads also get the long timeout; connect stays 50 ms.

### TLS
- `connection.py#L825,828`: `ssl_cert_reqs: str = "required",` `ssl_check_hostname: bool = False,`; `#L928`: `context.check_hostname = self.check_hostname`.
- Probe A on `rediss://`: `check_hostname=False verify_mode=CERT_REQUIRED`; with the keyword, `True`. Without it, any certificate from a trusted CA is accepted for the Valkey host.

### Image
```
$ docker buildx imagetools inspect valkey/valkey:8.1.13-alpine
MediaType: application/vnd.oci.image.index.v1+json
Digest:    sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1
  Platform:  linux/amd64
  Platform:  linux/arm64
  Platform:  linux/arm/v7
  Platform:  linux/ppc64le
```
- `shasum -a 256` of the raw index equals that digest.
- `docker run --rm --entrypoint sh <image@digest> -c 'command -v valkey-cli; valkey-cli --version'` -> `/usr/local/bin/valkey-cli`, `8.1.13`. OS: Alpine 3.25.1.
- Debian `8.1.13` for reference: `sha256:77155c89fcd7fd7a2c129f308630ca0807dc152b913897c7b03e5cfc29197dc0`, 186 MB against 64.7 MB.
- Why 8.1: newest 8.x line (highest 8.0 patch is 8.0.14), and ElastiCache offers it: "ElastiCache version 8.1 for Valkey" (https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/engine-versions.html, read 2026-12-30). Arch 11 says "Valkey 8".
- Why 8.1.13: released 2026-12-09, "Upgrade urgency SECURITY" (https://github.com/valkey-io/valkey/releases/tag/8.1.13).
- Why alpine: a third of the size and fewer packages; `valkey-cli` is there for the health check.

## For the plan

- `backend/pyproject.toml` `[tool.poetry.dependencies]`: `valkey = "6.2.0"`, then `poetry lock`. No mypy override.
- `backend/src/cache/valkey.py`: the snippet above. Keep `decode_responses` off; `json.loads` takes bytes.
- Lifespan: `await app.state.valkey.aclose()`. No ping at boot.
- `answer_cache`: wrap each call in `except Exception as exc:  # a broken cache must not fail a turn`, log `valkey_error` with operation and `type(exc).__name__`. This is the repo pattern (`backend/src/retrieval/embeddings.py:287`); ruff here has no BLE rule. A bad stored value is `ValueError` (covers `JSONDecodeError` and `UnicodeDecodeError`) plus whatever shape errors the parser raises.
- `VALKEY_URL` validator: check the scheme **and** read `urlsplit(v).port` in a `try`, raising a fixed message with no `from exc` text. `Settings` already sets `hide_input_in_errors=True` (`backend/src/config.py:64`). Special characters in the password must be percent-encoded.
- The query string of `VALKEY_URL` overrides the builder's arguments, including `ssl_cert_reqs` and `ssl_check_hostname`. Do not put one there.
- Tests: build one client per test and `aclose()` it (function-scoped event loops). A closed port fails within milliseconds with `ConnectionError`.
- Compose and CI image string: `valkey/valkey:8.1.13-alpine@sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1`.
- E2-T11: second client; XREAD `block` shorter than `socket_timeout_s`. Arch 04 4.13 gives "15 s" for XREAD without saying which of the two it is, so T11 must set both.
- E2-T14: `incr` returns int, `expire` returns True. In a pipeline the queueing calls are not awaited, only `execute()`; its error text holds keys.

## Decisions

- Pin valkey 6.2.0 exactly, without `libvalkey`.
- Pin 8.1.13-alpine by index digest.
- `ssl_check_hostname=True` for `rediss://` (the ticket does not ask; arch 4.13 requires TLS in prod and the default skips the name check).
- No outer `asyncio.timeout()` per cache call: the ticket asks for connect and socket timeouts only. A cold connection can take several times 50 ms. If a hard cap is wanted, `async with asyncio.timeout(...)` is safe (cancel probe); it raises the builtin `TimeoutError`.

## Unverified

- No real TLS or ElastiCache run: the hostname check was read from the `SSLContext` flag, and whether 50 ms is enough for DNS, TCP and TLS in the VPC is not measured.
- Pipeline cancellation was read in source (`client.py#L1586-L1592`), not run.
- `poetry lock` was not run.
- No image vulnerability scan (Trivy not installed). The valkey-py issue tracker was not searched.
- CI service container with this digest was not run.
