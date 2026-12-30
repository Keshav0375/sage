# research.md / backend.md validator on a subclass of Settings; the worktree is not edited.
import os, sys
sys.path.insert(0, sys.argv[1])
from pydantic import ValidationError, ValidationInfo, field_validator
from src.config import LOCAL_HTTP_HOSTS, Settings, _http_url
from src import entrypoint

class S(Settings):
    @field_validator("langfuse_host", mode="after")
    @classmethod
    def _langfuse_host_safe(cls, value, info: ValidationInfo):
        if not value or not info.data.get("langfuse_enabled"):
            return value
        return _http_url(value, LOCAL_HTTP_HOSTS.__contains__, "localhost")

os.environ.update(DB_PASSWORD="x", DB_HOST="h", DB_NAME="n", DB_USER="u", DB_POOL_SIZE="5",
                  DB_STATEMENT_TIMEOUT_MS="1000", KONG_LLM_API_KEY="demo-kong-llm-key")
for enabled, host in [("true", "http://langfuse.example.com"), ("true", "https://u:s3cret-pw@host"), ("true", "http://localhost:3000"),
                      ("true", ""), ("true", "REPLACE_ME"), ("false", "REPLACE_ME"), ("true", "https://cloud.langfuse.com")]:
    os.environ.update(LANGFUSE_ENABLED=enabled, LANGFUSE_HOST=host, LANGFUSE_PUBLIC_KEY="demo-p", LANGFUSE_SECRET_KEY="demo-s")
    try:
        S(_env_file=None)
        print(enabled, repr(host), "boots")
    except ValidationError as exc:
        print(enabled, repr(host), entrypoint.config_errors(exc), "names_host=", "LANGFUSE_HOST" in str(exc), "echoes=", bool(host) and host in str(exc) or "s3cret" in str(exc))
