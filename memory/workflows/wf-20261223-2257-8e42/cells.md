# Cell ids, cells package, 421 (E1-T11, origin/master; paths under backend/)

## src/ids.py: ids are `<cell_id>_<ULID>`
- `def new_id(cell_id: str = DEFAULT_HOME_CELL) -> str:` running-app callers pass `settings.home_cell`; monotonic per process; bad cell id: ValueError
- `def parse_id(value: str) -> tuple[str, str]:` returns (cell_id, ulid); malformed: ValueError
- `def to_uuid(value: str) -> uuid.UUID:` the ULID's 128 bits, for uuid DB columns (no cell in them)
- A stored row's cell is its tenant's `home_cell`.

## src/cells/
- `def load_directory(folder: Path | None = None) -> dict[str, Any]:` cells by id, only if the Ed25519 signature verifies
- Files: directory.json (`{"use1-a": {"region": "us-east-1"}}`), directory.sig, directory.pub; signed by scripts/sign_cell_directory.py

## Settings (src/config.py)
- `CELL_ID_PATTERN = r"[a-z0-9-]+"`, `DEFAULT_HOME_CELL = "use1-a"`
- `Settings.home_cell`: env `HOME_CELL`, default DEFAULT_HOME_CELL, must match the pattern

## Errors (src/errors.py, both FinAdvisorError)
- `DirectoryInvalid`: directory does not verify, or HOME_CELL is not in it (src/main.py `lifespan`); startup stops
- `WrongCellError`: HTTP 421, code `WRONG_CELL`, not retryable (mapped in src/main.py `_AUTH_ERRORS`)

## The 421 check
- src/auth/principal.py `get_principal`: `principal.home_cell != auth.home_cell` raises WrongCellError; runs after the principal cache (cached too), before any request session
- `Principal.home_cell` (from `tenants.home_cell`) defaults to "", which is refused
- Only routes that depend on `get_principal` get the check.
